"""Tests for statistical experimentation, ML churn evaluation, and K-Means segmentation."""

from __future__ import annotations

import pandas as pd
import pytest

from src.statistics.experiments import (
    analyze_experiment_mart,
    check_sample_ratio_mismatch,
    two_proportion_ab_test,
)
from src.utils.config import PROCESSED_DIR


def test_srm_check_passes_balanced_and_flags_imbalance():
    ok = check_sample_ratio_mismatch(5010, 4990)
    assert ok["srm_detected"] is False
    assert ok["srm_p_value"] > 0.05

    bad = check_sample_ratio_mismatch(5500, 4500)
    assert bad["srm_detected"] is True
    assert bad["srm_p_value"] < 0.001


def test_two_proportion_ab_test_calculations():
    res = two_proportion_ab_test(3000, 5000, 3250, 5000)
    assert res["control_rate"] == pytest.approx(0.60)
    assert res["treatment_rate"] == pytest.approx(0.65)
    assert res["absolute_lift"] == pytest.approx(0.05)
    assert res["relative_lift"] == pytest.approx(0.05 / 0.60, abs=0.001)
    assert res["significant"] is True
    assert res["lift_ci_low"] < res["absolute_lift"] < res["lift_ci_high"]
    assert res["achieved_power"] > 0.99

    ns = two_proportion_ab_test(50, 100, 51, 100)
    assert ns["significant"] is False


def test_processed_experiment_and_ml_marts_if_present():
    exp_path = PROCESSED_DIR / "mart_experiment_results.parquet"
    if not exp_path.exists():
        pytest.skip("Processed marts not built yet.")

    exp_df = pd.read_parquet(exp_path)
    res_df = analyze_experiment_mart(exp_df, "activated_users")
    overall = res_df[res_df["acquisition_channel"] == "all"].iloc[0]
    assert overall["srm_detected"] is False or bool(overall["srm_detected"]) is False
    assert bool(overall["significant"]) is True
    assert overall["absolute_lift"] > 0.02

    metrics_df = pd.read_parquet(PROCESSED_DIR / "mart_churn_model_metrics.parquet")
    assert set(metrics_df["model"]) == {"Baseline (Majority Class)", "Logistic Regression", "Random Forest"}
    rf_auc = float(metrics_df.loc[metrics_df["model"] == "Random Forest", "roc_auc"].iloc[0])
    base_auc = float(metrics_df.loc[metrics_df["model"] == "Baseline (Majority Class)", "roc_auc"].iloc[0])
    assert rf_auc > base_auc + 0.10

    scores_df = pd.read_parquet(PROCESSED_DIR / "mart_churn_scores.parquet")
    assert (scores_df["churn_probability"] >= 0).all() and (scores_df["churn_probability"] <= 1).all()
    assert set(scores_df["risk_tier"]).issubset({"low", "medium", "high"})

    seg_df = pd.read_parquet(PROCESSED_DIR / "mart_customer_segments.parquet")
    assert len(seg_df) == 4
    assert seg_df["users"].sum() == 100_000
    assert seg_df["segment_name"].is_unique
