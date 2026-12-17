"""Integration tests for DuckDB SQL staging views, marts, and all 11 domain SQL queries."""

from __future__ import annotations

import pandas as pd
import pytest

from src.data.run_sql_models import build_duckdb_connection
from src.utils.config import RAW_DIR, SQL_DIR


@pytest.fixture(scope="module")
def duckdb_con():
    required = RAW_DIR / "fact_events.parquet"
    if not required.exists():
        pytest.skip(f"Raw data missing at {required}. Run `python -m src.data.generator` first.")
    con = build_duckdb_connection()
    yield con
    con.close()


def test_mart_funnel_invariants(duckdb_con):
    df = duckdb_con.execute("SELECT * FROM mart_funnel").fetchdf()
    overall = df[(df["segment_type"] == "overall") & (df["segment_value"] == "all")].iloc[0]
    cols = [
        "signup_users", "verified_users", "login_users", "workspace_users",
        "invite_users", "project_users", "core_feature_users", "paid_users",
    ]
    vals = [int(overall[c]) for c in cols]
    assert vals[0] == 100_000
    for i in range(1, len(vals)):
        assert vals[i] <= vals[i - 1]
    assert 0 < overall["median_hours_to_activate"] < 100


def test_mart_cohort_retention_censoring_and_bounds(duckdb_con):
    df = duckdb_con.execute("SELECT * FROM mart_cohort_retention").fetchdf()
    assert not df.empty
    assert df["retention_rate"].min() >= 0.0
    assert df["retention_rate"].max() <= 1.0
    # Mature weeks decrease as weeks_since_signup increases
    w0_cohorts = df[df["weeks_since_signup"] == 0]["cohort_week"].nunique()
    w12_cohorts = df[df["weeks_since_signup"] == 12]["cohort_week"].nunique()
    assert w0_cohorts > w12_cohorts


def test_mart_d1_d7_d30_retention_valid(duckdb_con):
    df = duckdb_con.execute("SELECT * FROM mart_d1_d7_d30_retention").fetchdf()
    assert len(df) == 18
    for col in ("d1_retention_rate", "d7_retention_rate", "d30_retention_rate"):
        valid = df[col].dropna()
        assert (valid >= 0).all() and (valid <= 1.0).all()


def test_mart_engagement_daily_and_feature_adoption(duckdb_con):
    eng = duckdb_con.execute("SELECT * FROM mart_engagement_daily").fetchdf()
    assert len(eng) == 547
    assert (eng["dau"] <= eng["wau"]).all()
    assert (eng["wau"] <= eng["mau"]).all()
    assert (eng["dau_mau_ratio"] <= 1.0).all()

    feat = duckdb_con.execute("SELECT * FROM mart_feature_adoption").fetchdf()
    assert not feat.empty
    assert (feat["adoption_rate"] >= 0).all() and (feat["adoption_rate"] <= 1.0).all()


def test_mart_product_growth_daily_and_revenue_monthly(duckdb_con):
    daily = duckdb_con.execute("SELECT * FROM mart_product_growth_daily ORDER BY metric_date").fetchdf()
    assert len(daily) == 547
    assert pd.to_datetime(daily["metric_date"]).is_monotonic_increasing
    assert (daily["mrr"] >= 0).all()
    # Check activation_rate is properly bounded <= 1.0 (fixed denominator bug!)
    valid_act = daily["activation_rate"].dropna()
    assert (valid_act >= 0).all() and (valid_act <= 1.0).all()

    rev = duckdb_con.execute("SELECT * FROM mart_revenue_monthly ORDER BY metric_month").fetchdf()
    assert len(rev) == 18
    # Ending MRR in monthly table matches last day's running MRR
    assert rev.iloc[-1]["ending_mrr"] == pytest.approx(daily.iloc[-1]["mrr"], abs=1.0)


def test_mart_experiment_results(duckdb_con):
    exp = duckdb_con.execute("SELECT * FROM mart_experiment_results WHERE acquisition_channel = 'all'").fetchdf()
    assert set(exp["variant"]) == {"control", "treatment"}
    assert (exp["activation_rate"] >= 0).all() and (exp["activation_rate"] <= 1.0).all()


@pytest.mark.parametrize(
    "sql_relpath",
    [
        "activation/01_onboarding_funnel_by_segment.sql",
        "activation/02_time_to_activation.sql",
        "engagement/01_dau_wau_mau_stickiness.sql",
        "engagement/02_feature_adoption_by_plan.sql",
        "retention/01_d1_d7_d30_retention.sql",
        "retention/02_weekly_cohort_retention.sql",
        "conversion/01_free_and_trial_conversion.sql",
        "revenue/01_monthly_mrr_waterfall_and_arpu.sql",
        "churn/01_churn_by_segment_and_inactivity.sql",
        "experiments/01_onboarding_v2_experiment_outcomes.sql",
        "customer_segmentation/01_user_rfm_features.sql",
    ],
)
def test_all_domain_sql_queries_execute_cleanly(duckdb_con, sql_relpath):
    sql_text = (SQL_DIR / sql_relpath).read_text(encoding="utf-8")
    df = duckdb_con.execute(sql_text).fetchdf()
    assert not df.empty, f"Query {sql_relpath} returned 0 rows"
