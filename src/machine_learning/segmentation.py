"""RFM & behavioral customer segmentation via K-Means clustering."""

from __future__ import annotations

import time
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

from src.utils.config import PROCESSED_DIR, RAW_DIR


def _extract_user_rfm(raw_dir: Path = RAW_DIR) -> pd.DataFrame:
    """Compute per-user RFM and engagement features via DuckDB."""
    con = duckdb.connect(":memory:")
    try:
        users_p = (raw_dir / "dim_users.parquet").as_posix()
        events_p = (raw_dir / "fact_events.parquet").as_posix()
        subs_p = (raw_dir / "fact_subscriptions.parquet").as_posix()

        sql = f"""
        WITH dim_users AS (SELECT * FROM read_parquet('{users_p}')),
             fact_events AS (SELECT * FROM read_parquet('{events_p}')),
             fact_subscriptions AS (SELECT * FROM read_parquet('{subs_p}')),
             bounds AS (SELECT MAX(CAST(event_ts AS DATE)) AS max_date FROM fact_events)
        SELECT
            u.user_id,
            u.company_size,
            u.acquisition_channel,
            s.plan_tier,
            s.plan_mrr,
            CASE WHEN s.paid_start_date IS NOT NULL THEN 1 ELSE 0 END AS is_paid,
            CASE WHEN s.cancel_date IS NOT NULL THEN 1 ELSE 0 END AS is_churned,
            DATEDIFF('day', MAX(CAST(e.event_ts AS DATE)), b.max_date) AS recency_days,
            COUNT(DISTINCT CAST(e.event_ts AS DATE)) AS active_days,
            COUNT(DISTINCT e.session_id) AS total_sessions,
            COUNT(e.event_id) AS total_events,
            COUNT(DISTINCT CASE
                WHEN e.event_name IN ('dashboard_viewed','feature_used','report_exported','automation_run','integration_connected','settings_changed')
                THEN e.event_name
            END) AS distinct_features
        FROM dim_users u
        INNER JOIN fact_subscriptions s ON u.user_id = s.user_id
        INNER JOIN fact_events e        ON u.user_id = e.user_id
        CROSS JOIN bounds b
        GROUP BY
            u.user_id, u.company_size, u.acquisition_channel,
            s.plan_tier, s.plan_mrr, s.paid_start_date, s.cancel_date, b.max_date
        """
        return con.execute(sql).fetchdf()
    finally:
        con.close()


def run_customer_segmentation(
    raw_dir: Path = RAW_DIR,
    processed_dir: Path = PROCESSED_DIR,
    k_range: tuple[int, ...] = (2, 3, 4, 5, 6),
    selected_k: int = 4,
) -> dict[str, pd.DataFrame]:
    """Evaluate K-Means k=2..6 via silhouette & inertia, then profile segments."""
    t0 = time.perf_counter()
    df = _extract_user_rfm(raw_dir=raw_dir)

    x_raw = np.column_stack(
        [
            np.log1p(df["recency_days"].clip(lower=0).to_numpy()),
            np.log1p(df["active_days"].clip(lower=0).to_numpy()),
            np.log1p(df["total_sessions"].clip(lower=0).to_numpy()),
            df["distinct_features"].to_numpy(),
            np.log1p(df["plan_mrr"].clip(lower=0).to_numpy()),
        ]
    )
    scaler = StandardScaler()
    x_scaled = scaler.fit_transform(x_raw)

    # Deterministic 5K sample for fast exact silhouette computation across k
    rng = np.random.default_rng(42)
    sample_idx = rng.choice(len(x_scaled), size=min(5_000, len(x_scaled)), replace=False)
    x_sample = x_scaled[sample_idx]

    eval_rows = []
    for k in k_range:
        km = KMeans(n_clusters=k, n_init=10, random_state=42)
        labels = km.fit_predict(x_scaled)
        sil = float(silhouette_score(x_sample, labels[sample_idx]))
        eval_rows.append(
            {
                "k": k,
                "inertia": round(float(km.inertia_), 1),
                "silhouette_score": round(sil, 4),
            }
        )
    eval_df = pd.DataFrame(eval_rows)

    final_km = KMeans(n_clusters=selected_k, n_init=10, random_state=42)
    df["cluster_id"] = final_km.fit_predict(x_scaled)

    profiles = (
        df.groupby("cluster_id", as_index=False)
        .agg(
            users=("user_id", "count"),
            avg_recency_days=("recency_days", "mean"),
            avg_active_days=("active_days", "mean"),
            avg_sessions=("total_sessions", "mean"),
            avg_events=("total_events", "mean"),
            avg_distinct_features=("distinct_features", "mean"),
            paid_rate=("is_paid", "mean"),
            churn_rate=("is_churned", lambda s: s[df.loc[s.index, "is_paid"] == 1].mean() if (df.loc[s.index, "is_paid"] == 1).any() else 0.0),
            avg_plan_mrr=("plan_mrr", "mean"),
        )
        .sort_values(["avg_plan_mrr", "avg_sessions"], ascending=[False, False])
        .reset_index(drop=True)
    )
    profiles["user_share"] = (profiles["users"] / len(df)).round(4)

    # Assign descriptive business names dynamically ordered by engagement, recency & monetization
    names = []
    for _, r in profiles.iterrows():
        if r["paid_rate"] >= 0.70 and r["avg_sessions"] >= 15:
            names.append("Power Paid Champions")
        elif r["paid_rate"] >= 0.40:
            names.append("Monetized Growth Users")
        elif r["avg_sessions"] >= 6.0:
            names.append("Engaged Free/Trial Evaluators")
        elif r["avg_recency_days"] <= 75:
            names.append("Recent New / Early Evaluators")
        else:
            names.append("Dormant / Inactive Accounts")
    # Ensure uniqueness if two clusters share heuristic bucket
    seen: dict[str, int] = {}
    unique_names = []
    for nm in names:
        cnt = seen.get(nm, 0) + 1
        seen[nm] = cnt
        unique_names.append(nm if cnt == 1 else f"{nm} ({cnt})")
    profiles["segment_name"] = unique_names

    for col in ["avg_recency_days", "avg_active_days", "avg_sessions", "avg_events", "avg_distinct_features", "avg_plan_mrr"]:
        profiles[col] = profiles[col].round(2)
    for col in ["paid_rate", "churn_rate"]:
        profiles[col] = profiles[col].round(4)

    cluster_name_map = profiles.set_index("cluster_id")["segment_name"].to_dict()
    df["segment_name"] = df["cluster_id"].map(cluster_name_map)

    seg_by_size = (
        df.groupby(["segment_name", "company_size"], as_index=False)
        .agg(users=("user_id", "count"))
    )

    processed_dir.mkdir(parents=True, exist_ok=True)
    profiles.to_parquet(processed_dir / "mart_customer_segments.parquet", index=False)
    eval_df.to_parquet(processed_dir / "mart_segmentation_k_eval.parquet", index=False)
    seg_by_size.to_parquet(processed_dir / "mart_segmentation_by_size.parquet", index=False)

    print(f"Customer segmentation (k={selected_k}) complete in {time.perf_counter() - t0:.2f}s")
    return {
        "profiles": profiles,
        "k_eval": eval_df,
        "by_size": seg_by_size,
    }


def main() -> None:
    res = run_customer_segmentation()
    print("\n── K-Means Evaluation (k=2..6) ──")
    print(res["k_eval"].to_string(index=False))
    print("\n── Customer Segment Profiles ──")
    print(res["profiles"].to_string(index=False))


if __name__ == "__main__":
    main()
