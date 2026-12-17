"""Tests for Python analytical modules and formatting helpers."""

from __future__ import annotations

import pandas as pd
import pytest

from src.analysis.engagement import analyze_feature_adoption, summarize_engagement
from src.analysis.funnel import analyze_funnel, get_funnel_segment_comparison
from src.analysis.retention import (
    build_cohort_heatmap,
    summarize_d1_d7_d30,
    summarize_retention_curve,
)
from src.analysis.revenue import summarize_revenue
from src.utils.formatting import (
    compute_rolling_avg,
    format_compact_number,
    format_currency,
    format_pct,
    safe_rate,
)


@pytest.fixture
def funnel_df() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "segment_type": "overall",
                "segment_value": "all",
                "total_users": 1000,
                "signup_users": 1000,
                "verified_users": 900,
                "login_users": 840,
                "workspace_users": 600,
                "invite_users": 400,
                "project_users": 280,
                "core_feature_users": 240,
                "paid_users": 120,
                "signup_to_workspace_rate": 0.60,
                "signup_to_core_rate": 0.24,
                "overall_paid_conversion_rate": 0.12,
                "median_hours_to_activate": 26.0,
                "avg_hours_to_activate": 28.0,
            },
            {
                "segment_type": "acquisition_channel",
                "segment_value": "referral",
                "total_users": 200,
                "signup_users": 200,
                "verified_users": 190,
                "login_users": 180,
                "workspace_users": 140,
                "invite_users": 100,
                "project_users": 70,
                "core_feature_users": 60,
                "paid_users": 30,
                "signup_to_workspace_rate": 0.70,
                "signup_to_core_rate": 0.30,
                "overall_paid_conversion_rate": 0.15,
                "median_hours_to_activate": 24.0,
                "avg_hours_to_activate": 25.0,
            },
        ]
    )


def test_analyze_funnel_overall_and_segment_filter(funnel_df):
    overall = analyze_funnel(funnel_df, "overall", "all")
    assert len(overall) == 8
    assert overall.iloc[0]["users"] == 1000
    assert overall.iloc[-1]["users"] == 120
    assert overall.iloc[-1]["overall_conversion_rate"] == pytest.approx(0.12)

    referral = analyze_funnel(funnel_df, "acquisition_channel", "referral")
    assert referral.iloc[0]["users"] == 200
    assert referral.iloc[3]["step_conversion_rate"] == pytest.approx(140 / 180)
    assert referral.iloc[3]["drop_off_rate"] == pytest.approx(1.0 - 140 / 180)

    comp = get_funnel_segment_comparison(funnel_df, "acquisition_channel")
    assert len(comp) == 1
    assert comp.iloc[0]["segment_value"] == "referral"


def test_analyze_funnel_missing_slice_raises(funnel_df):
    with pytest.raises(ValueError):
        analyze_funnel(funnel_df, "acquisition_channel", "nonexistent")


def test_retention_helpers():
    cohort_df = pd.DataFrame(
        [
            {"cohort_week": "2024-01-01", "weeks_since_signup": 0, "active_users": 100, "cohort_size": 100, "retention_rate": 1.0},
            {"cohort_week": "2024-01-01", "weeks_since_signup": 1, "active_users": 50, "cohort_size": 100, "retention_rate": 0.5},
            {"cohort_week": "2024-01-08", "weeks_since_signup": 0, "active_users": 120, "cohort_size": 120, "retention_rate": 1.0},
        ]
    )
    hm = build_cohort_heatmap(cohort_df)
    assert hm.shape == (2, 2)
    assert pd.isna(hm.loc["2024-01-08", "W1"])

    curve = summarize_retention_curve(cohort_df)
    assert curve.loc[curve["weeks_since_signup"] == 0, "weighted_retention_rate"].iloc[0] == pytest.approx(1.0)
    assert curve.loc[curve["weeks_since_signup"] == 1, "weighted_retention_rate"].iloc[0] == pytest.approx(0.5)

    d_df = pd.DataFrame(
        [
            {"eligible_d1_users": 100, "retained_d1_users": 40, "eligible_d7_users": 100, "retained_d7_users": 25, "eligible_d30_users": 80, "retained_d30_users": 16},
            {"eligible_d1_users": 50, "retained_d1_users": 20, "eligible_d7_users": 50, "retained_d7_users": 10, "eligible_d30_users": 0, "retained_d30_users": 0},
        ]
    )
    res = summarize_d1_d7_d30(d_df)
    assert res["d1_retention_rate"] == pytest.approx(60 / 150)
    assert res["d30_retention_rate"] == pytest.approx(16 / 80)


def test_engagement_and_revenue_summaries():
    daily = pd.DataFrame(
        {
            "metric_date": pd.date_range("2025-01-01", periods=5),
            "dau": [100, 110, 120, 130, 140],
            "wau": [300, 310, 320, 330, 340],
            "mau": [1000, 1020, 1040, 1060, 1080],
            "dau_mau_ratio": [0.10, 0.108, 0.115, 0.123, 0.130],
            "daily_events": [200, 220, 240, 260, 280],
            "daily_sessions": [110, 120, 130, 140, 150],
            "events_per_dau": [2.0, 2.0, 2.0, 2.0, 2.0],
            "sessions_per_dau": [1.1, 1.09, 1.08, 1.08, 1.07],
        }
    )
    eng = summarize_engagement(daily)
    assert eng["latest_dau"] == 140
    assert eng["total_events_all_time"] == 1200

    feat_df = pd.DataFrame(
        [
            {"feature_name": "a", "plan_tier": "overall", "adopted_users": 10, "eligible_users": 100, "adoption_rate": 0.1, "total_events": 20, "events_per_adopter": 2.0},
            {"feature_name": "b", "plan_tier": "overall", "adopted_users": 50, "eligible_users": 100, "adoption_rate": 0.5, "total_events": 150, "events_per_adopter": 3.0},
        ]
    )
    fa = analyze_feature_adoption(feat_df, "overall")
    assert fa.iloc[0]["feature_name"] == "b"

    rev_df = pd.DataFrame(
        [
            {"metric_month": "2025-01-01", "new_signups": 100, "new_paid_users": 10, "churned_users": 1, "net_new_mrr": 1000.0, "ending_mrr": 1000.0, "active_paying_users": 9, "arpu": 111.11},
            {"metric_month": "2025-02-01", "new_signups": 100, "new_paid_users": 12, "churned_users": 2, "net_new_mrr": 1200.0, "ending_mrr": 2200.0, "active_paying_users": 19, "arpu": 115.79},
        ]
    )
    rev = summarize_revenue(rev_df)
    assert rev["ending_mrr"] == 2200.0
    assert rev["mom_mrr_growth"] == pytest.approx(1.2)
    assert rev["overall_paid_conversion_rate"] == pytest.approx(22 / 200)


def test_formatting_helpers():
    assert safe_rate(5, 20) == pytest.approx(0.25)
    assert safe_rate(5, 0) == 0.0
    assert format_pct(0.7265) == "72.7%"
    assert format_currency(1234.56) == "$1,235"
    assert format_compact_number(1_459_403) == "1.46M"
    assert format_compact_number(42_300) == "42.3K"
    s = compute_rolling_avg(pd.Series([10, 20, 30]), window=2)
    assert list(s) == [10.0, 15.0, 25.0]
