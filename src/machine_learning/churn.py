"""Time-aware, leakage-free churn prediction pipeline.

Training/Evaluation Cohort:
  - Paid customers whose paid_start_date + 120 days <= dataset end date
    and who remained active past the 30-day feature observation cutoff.
  - Features are aggregated STRICTLY from events on or before
    obs_end = paid_start_date + 30 days (zero future-event leakage).
  - Target = 1 if cancel_date falls in (paid_start_date + 30d, paid_start_date + 120d],
    else 0.
  - Out-of-time temporal split: earliest 75% of cohorts train, latest 25% test.

Active Risk Scoring:
  - Scores all currently active paying customers using their most recent
    30-day behavioral window ending at the dataset snapshot date.
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

import duckdb
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from src.utils.config import PROCESSED_DIR, RAW_DIR

NUMERIC_FEATURES = [
    "events_30d",
    "sessions_30d",
    "active_days_30d",
    "distinct_features_30d",
    "early_events_15d",
    "late_events_15d",
    "engagement_trend_ratio",
    "days_since_last_event",
    "is_enterprise",
    "is_trial_origin",
    "reached_invite",
    "reached_project",
    "reached_core_feature",
]

CATEGORICAL_FEATURES = ["company_size", "acquisition_channel"]


def _build_feature_datasets(raw_dir: Path = RAW_DIR) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Extract time-aware training/test cohort and current active scoring set via DuckDB."""
    con = duckdb.connect(":memory:")
    try:
        users_p = (raw_dir / "dim_users.parquet").as_posix()
        events_p = (raw_dir / "fact_events.parquet").as_posix()
        subs_p = (raw_dir / "fact_subscriptions.parquet").as_posix()

        con.execute(f"CREATE TABLE dim_users AS SELECT * FROM read_parquet('{users_p}')")
        con.execute(f"CREATE TABLE fact_events AS SELECT * FROM read_parquet('{events_p}')")
        con.execute(f"CREATE TABLE fact_subscriptions AS SELECT * FROM read_parquet('{subs_p}')")

        cohort_sql = """
        WITH bounds AS (
            SELECT MAX(CAST(event_ts AS DATE)) AS max_date FROM fact_events
        ),
        eligible_paid AS (
            SELECT
                s.user_id,
                CAST(u.signup_date AS DATE) AS signup_date,
                CAST(s.paid_start_date AS DATE) AS paid_start_date,
                CAST(s.paid_start_date AS DATE) + 30 AS obs_end_date,
                CAST(s.paid_start_date AS DATE) + 120 AS horizon_end_date,
                CAST(s.cancel_date AS DATE) AS cancel_date,
                CASE
                    WHEN s.cancel_date IS NOT NULL
                     AND CAST(s.cancel_date AS DATE) > CAST(s.paid_start_date AS DATE) + 30
                     AND CAST(s.cancel_date AS DATE) <= CAST(s.paid_start_date AS DATE) + 120
                    THEN 1 ELSE 0
                END AS churn_90d_target,
                CASE WHEN s.plan_tier = 'enterprise' THEN 1 ELSE 0 END AS is_enterprise,
                CASE WHEN u.signup_plan = 'trial' THEN 1 ELSE 0 END AS is_trial_origin,
                u.company_size,
                u.acquisition_channel
            FROM fact_subscriptions s
            INNER JOIN dim_users u ON s.user_id = u.user_id
            CROSS JOIN bounds b
            WHERE s.paid_start_date IS NOT NULL
              AND CAST(s.paid_start_date AS DATE) + 120 <= b.max_date
              AND (s.cancel_date IS NULL OR CAST(s.cancel_date AS DATE) > CAST(s.paid_start_date AS DATE) + 30)
        )
        SELECT
            ep.user_id,
            ep.paid_start_date,
            ep.churn_90d_target,
            ep.is_enterprise,
            ep.is_trial_origin,
            ep.company_size,
            ep.acquisition_channel,
            COUNT(CASE WHEN CAST(e.event_ts AS DATE) BETWEEN ep.obs_end_date - 30 AND ep.obs_end_date THEN e.event_id END) AS events_30d,
            COUNT(DISTINCT CASE WHEN CAST(e.event_ts AS DATE) BETWEEN ep.obs_end_date - 30 AND ep.obs_end_date THEN e.session_id END) AS sessions_30d,
            COUNT(DISTINCT CASE WHEN CAST(e.event_ts AS DATE) BETWEEN ep.obs_end_date - 30 AND ep.obs_end_date THEN CAST(e.event_ts AS DATE) END) AS active_days_30d,
            COUNT(DISTINCT CASE
                WHEN CAST(e.event_ts AS DATE) BETWEEN ep.obs_end_date - 30 AND ep.obs_end_date
                 AND e.event_name IN ('dashboard_viewed','feature_used','report_exported','automation_run','integration_connected','settings_changed')
                THEN e.event_name
            END) AS distinct_features_30d,
            SUM(CASE WHEN CAST(e.event_ts AS DATE) BETWEEN ep.obs_end_date - 30 AND ep.obs_end_date - 16 THEN 1 ELSE 0 END) AS early_events_15d,
            SUM(CASE WHEN CAST(e.event_ts AS DATE) BETWEEN ep.obs_end_date - 15 AND ep.obs_end_date THEN 1 ELSE 0 END) AS late_events_15d,
            COALESCE(DATEDIFF('day', MAX(CAST(e.event_ts AS DATE)), ep.obs_end_date), 60) AS days_since_last_event,
            MAX(CASE WHEN e.event_name = 'invite_sent'        THEN 1 ELSE 0 END) AS reached_invite,
            MAX(CASE WHEN e.event_name = 'first_project'      THEN 1 ELSE 0 END) AS reached_project,
            MAX(CASE WHEN e.event_name = 'first_core_feature' THEN 1 ELSE 0 END) AS reached_core_feature
        FROM eligible_paid ep
        LEFT JOIN fact_events e
            ON ep.user_id = e.user_id
           AND CAST(e.event_ts AS DATE) <= ep.obs_end_date
        GROUP BY
            ep.user_id, ep.paid_start_date, ep.churn_90d_target,
            ep.is_enterprise, ep.is_trial_origin, ep.company_size, ep.acquisition_channel, ep.obs_end_date
        ORDER BY ep.paid_start_date, ep.user_id
        """
        cohort_df = con.execute(cohort_sql).fetchdf()

        active_sql = """
        WITH bounds AS (
            SELECT MAX(CAST(event_ts AS DATE)) AS max_date FROM fact_events
        ),
        active_paid AS (
            SELECT
                s.user_id,
                s.plan_tier,
                s.active_mrr,
                CAST(s.paid_start_date AS DATE) AS paid_start_date,
                CASE WHEN s.plan_tier = 'enterprise' THEN 1 ELSE 0 END AS is_enterprise,
                CASE WHEN u.signup_plan = 'trial' THEN 1 ELSE 0 END AS is_trial_origin,
                u.company_size,
                u.acquisition_channel,
                u.industry,
                b.max_date AS snapshot_date
            FROM fact_subscriptions s
            INNER JOIN dim_users u ON s.user_id = u.user_id
            CROSS JOIN bounds b
            WHERE s.paid_start_date IS NOT NULL
              AND s.cancel_date IS NULL
        )
        SELECT
            ap.user_id,
            ap.plan_tier,
            ap.active_mrr,
            ap.paid_start_date,
            ap.is_enterprise,
            ap.is_trial_origin,
            ap.company_size,
            ap.acquisition_channel,
            ap.industry,
            COUNT(CASE WHEN CAST(e.event_ts AS DATE) >= ap.snapshot_date - 30 THEN e.event_id END) AS events_30d,
            COUNT(DISTINCT CASE WHEN CAST(e.event_ts AS DATE) >= ap.snapshot_date - 30 THEN e.session_id END) AS sessions_30d,
            COUNT(DISTINCT CASE WHEN CAST(e.event_ts AS DATE) >= ap.snapshot_date - 30 THEN CAST(e.event_ts AS DATE) END) AS active_days_30d,
            COUNT(DISTINCT CASE
                WHEN CAST(e.event_ts AS DATE) >= ap.snapshot_date - 30
                 AND e.event_name IN ('dashboard_viewed','feature_used','report_exported','automation_run','integration_connected','settings_changed')
                THEN e.event_name
            END) AS distinct_features_30d,
            SUM(CASE WHEN CAST(e.event_ts AS DATE) BETWEEN ap.snapshot_date - 30 AND ap.snapshot_date - 16 THEN 1 ELSE 0 END) AS early_events_15d,
            SUM(CASE WHEN CAST(e.event_ts AS DATE) > ap.snapshot_date - 16 THEN 1 ELSE 0 END) AS late_events_15d,
            COALESCE(DATEDIFF('day', MAX(CAST(e.event_ts AS DATE)), ap.snapshot_date), 60) AS days_since_last_event,
            MAX(CASE WHEN e.event_name = 'invite_sent'        THEN 1 ELSE 0 END) AS reached_invite,
            MAX(CASE WHEN e.event_name = 'first_project'      THEN 1 ELSE 0 END) AS reached_project,
            MAX(CASE WHEN e.event_name = 'first_core_feature' THEN 1 ELSE 0 END) AS reached_core_feature
        FROM active_paid ap
        LEFT JOIN fact_events e ON ap.user_id = e.user_id
        GROUP BY
            ap.user_id, ap.plan_tier, ap.active_mrr, ap.paid_start_date,
            ap.is_enterprise, ap.is_trial_origin, ap.company_size,
            ap.acquisition_channel, ap.industry, ap.snapshot_date
        ORDER BY ap.user_id
        """
        active_df = con.execute(active_sql).fetchdf()
    finally:
        con.close()

    for df in (cohort_df, active_df):
        df["engagement_trend_ratio"] = (df["late_events_15d"] + 1.0) / (df["early_events_15d"] + 1.0)
        df["days_since_last_event"] = df["days_since_last_event"].clip(lower=0, upper=180)

    return cohort_df, active_df


def _build_preprocessor() -> ColumnTransformer:
    return ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), NUMERIC_FEATURES),
            ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL_FEATURES),
        ]
    )


def _evaluate_model(name: str, y_true: np.ndarray, y_pred: np.ndarray, y_prob: np.ndarray) -> dict[str, Any]:
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    roc_auc = roc_auc_score(y_true, y_prob) if len(np.unique(y_true)) > 1 else 0.5
    pr_auc = average_precision_score(y_true, y_prob) if len(np.unique(y_true)) > 1 else float(y_true.mean())
    return {
        "model": name,
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc), 4),
        "pr_auc": round(float(pr_auc), 4),
        "tn": int(tn),
        "fp": int(fp),
        "fn": int(fn),
        "tp": int(tp),
    }


def train_and_score_churn(
    raw_dir: Path = RAW_DIR,
    processed_dir: Path = PROCESSED_DIR,
) -> dict[str, pd.DataFrame]:
    """Train Baseline, Logistic Regression, and Random Forest churn models and score active users."""
    t0 = time.perf_counter()
    cohort_df, active_df = _build_feature_datasets(raw_dir=raw_dir)

    # Temporal split: earliest 75% cohorts for train, latest 25% cohorts for out-of-time test
    cohort_df = cohort_df.sort_values("paid_start_date").reset_index(drop=True)
    split_idx = int(len(cohort_df) * 0.75)
    train_df = cohort_df.iloc[:split_idx]
    test_df = cohort_df.iloc[split_idx:]

    feature_cols = NUMERIC_FEATURES + CATEGORICAL_FEATURES
    x_train, y_train = train_df[feature_cols], train_df["churn_90d_target"].to_numpy()
    x_test, y_test = test_df[feature_cols], test_df["churn_90d_target"].to_numpy()

    models: dict[str, Pipeline] = {
        "Baseline (Majority Class)": Pipeline(
            [("prep", _build_preprocessor()), ("clf", DummyClassifier(strategy="most_frequent"))]
        ),
        "Logistic Regression": Pipeline(
            [
                ("prep", _build_preprocessor()),
                ("clf", LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42)),
            ]
        ),
        "Random Forest": Pipeline(
            [
                ("prep", _build_preprocessor()),
                (
                    "clf",
                    RandomForestClassifier(
                        n_estimators=200,
                        max_depth=7,
                        min_samples_leaf=15,
                        class_weight="balanced",
                        random_state=42,
                        n_jobs=-1,
                    ),
                ),
            ]
        ),
    }

    metrics_rows = []
    fitted_models: dict[str, Pipeline] = {}
    for name, pipe in models.items():
        pipe.fit(x_train, y_train)
        fitted_models[name] = pipe
        y_pred = pipe.predict(x_test)
        y_prob = pipe.predict_proba(x_test)[:, 1]
        row = _evaluate_model(name, y_test, y_pred, y_prob)
        row["train_samples"] = len(train_df)
        row["test_samples"] = len(test_df)
        row["test_positive_rate"] = round(float(y_test.mean()), 4)
        metrics_rows.append(row)

    metrics_df = pd.DataFrame(metrics_rows)

    # Feature importance from Logistic Regression & Random Forest
    prep = fitted_models["Logistic Regression"].named_steps["prep"]
    feature_names = prep.get_feature_names_out()
    lr_coefs = fitted_models["Logistic Regression"].named_steps["clf"].coef_[0]
    rf_imp = fitted_models["Random Forest"].named_steps["clf"].feature_importances_

    imp_df = pd.DataFrame(
        {
            "feature": [f.replace("num__", "").replace("cat__", "") for f in feature_names],
            "lr_coefficient": np.round(lr_coefs, 4),
            "lr_abs_importance": np.round(np.abs(lr_coefs), 4),
            "rf_importance": np.round(rf_imp, 4),
        }
    ).sort_values("rf_importance", ascending=False).reset_index(drop=True)

    # Select best non-baseline model by ROC-AUC for scoring active customers
    non_base = metrics_df[metrics_df["model"] != "Baseline (Majority Class)"]
    best_model_name = non_base.sort_values("roc_auc", ascending=False).iloc[0]["model"]
    scorer = fitted_models[best_model_name]

    scores = active_df.copy()
    scores["churn_probability"] = np.round(scorer.predict_proba(scores[feature_cols])[:, 1], 4)
    scores["scoring_model"] = best_model_name
    scores["risk_tier"] = pd.cut(
        scores["churn_probability"],
        bins=[0.0, 0.35, 0.60, 1.0],
        labels=["low", "medium", "high"],
        include_lowest=True,
    ).astype(str)

    processed_dir.mkdir(parents=True, exist_ok=True)
    scores.to_parquet(processed_dir / "mart_churn_scores.parquet", index=False)
    metrics_df.to_parquet(processed_dir / "mart_churn_model_metrics.parquet", index=False)
    imp_df.to_parquet(processed_dir / "mart_churn_feature_importance.parquet", index=False)

    print(
        f"Churn ML complete in {time.perf_counter() - t0:.2f}s "
        f"(train={len(train_df):,}, test={len(test_df):,}, best={best_model_name})"
    )
    return {
        "metrics": metrics_df,
        "feature_importance": imp_df,
        "scores": scores,
    }


def main() -> None:
    res = train_and_score_churn()
    print("\n── Churn Model Evaluation (Out-of-Time Test Set) ──")
    print(res["metrics"].to_string(index=False))
    print("\n── Top Churn Predictors ──")
    print(res["feature_importance"].head(10).to_string(index=False))
    print("\n── Active Customer Risk Tiers ──")
    print(res["scores"]["risk_tier"].value_counts().to_string())


if __name__ == "__main__":
    main()
