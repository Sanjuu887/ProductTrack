"""Statistical hypothesis testing, SRM checks, confidence intervals, and power analysis."""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import chisquare
from statsmodels.stats.power import NormalIndPower
from statsmodels.stats.proportion import (
    proportion_confint,
    proportion_effectsize,
    proportions_ztest,
)


def check_sample_ratio_mismatch(
    control_n: int,
    treatment_n: int,
    expected_treatment_share: float = 0.5,
    alpha: float = 0.01,
) -> dict[str, float | bool]:
    """Run a Chi-square goodness-of-fit test for Sample Ratio Mismatch (SRM)."""
    total = control_n + treatment_n
    if total == 0:
        return {"chi2_stat": 0.0, "srm_p_value": 1.0, "srm_detected": False}

    expected = np.array([(1.0 - expected_treatment_share) * total, expected_treatment_share * total])
    observed = np.array([control_n, treatment_n])
    chi2_stat, p_val = chisquare(f_obs=observed, f_exp=expected)
    return {
        "chi2_stat": round(float(chi2_stat), 4),
        "srm_p_value": round(float(p_val), 6),
        "srm_detected": bool(p_val < alpha),
    }


def two_proportion_ab_test(
    control_success: int,
    control_n: int,
    treatment_success: int,
    treatment_n: int,
    alpha: float = 0.05,
) -> dict[str, float | int | bool]:
    """Perform a two-proportion z-test with Wilson CIs, lift CI, and achieved power."""
    if control_n <= 0 or treatment_n <= 0:
        raise ValueError("Both control_n and treatment_n must be positive.")

    p_ctrl = control_success / control_n
    p_treat = treatment_success / treatment_n
    abs_lift = p_treat - p_ctrl
    rel_lift = abs_lift / p_ctrl if p_ctrl > 0 else 0.0

    z_stat, p_value = proportions_ztest(
        np.array([treatment_success, control_success]),
        np.array([treatment_n, control_n]),
    )

    ctrl_ci_low, ctrl_ci_high = proportion_confint(control_success, control_n, alpha=alpha, method="wilson")
    treat_ci_low, treat_ci_high = proportion_confint(treatment_success, treatment_n, alpha=alpha, method="wilson")

    # 95% Wald confidence interval for difference in proportions (valid at large n)
    se_diff = float(np.sqrt((p_ctrl * (1 - p_ctrl) / control_n) + (p_treat * (1 - p_treat) / treatment_n)))
    z_crit = 1.959963984540054
    lift_ci_low = abs_lift - z_crit * se_diff
    lift_ci_high = abs_lift + z_crit * se_diff

    # Post-hoc achieved statistical power for observed effect size
    effect = abs(float(proportion_effectsize(p_treat, p_ctrl)))
    ratio = treatment_n / control_n
    power = (
        float(NormalIndPower().solve_power(effect_size=effect, nobs1=control_n, alpha=alpha, ratio=ratio))
        if effect > 0
        else alpha
    )

    srm = check_sample_ratio_mismatch(control_n, treatment_n)

    return {
        "control_users": int(control_n),
        "treatment_users": int(treatment_n),
        "control_success": int(control_success),
        "treatment_success": int(treatment_success),
        "control_rate": round(p_ctrl, 4),
        "treatment_rate": round(p_treat, 4),
        "control_ci_low": round(float(ctrl_ci_low), 4),
        "control_ci_high": round(float(ctrl_ci_high), 4),
        "treatment_ci_low": round(float(treat_ci_low), 4),
        "treatment_ci_high": round(float(treat_ci_high), 4),
        "absolute_lift": round(abs_lift, 4),
        "relative_lift": round(rel_lift, 4),
        "lift_ci_low": round(lift_ci_low, 4),
        "lift_ci_high": round(lift_ci_high, 4),
        "z_statistic": round(float(z_stat), 4),
        "p_value": round(float(p_value), 6),
        "significant": bool(p_value < alpha),
        "achieved_power": round(min(power, 1.0), 4),
        "srm_p_value": srm["srm_p_value"],
        "srm_detected": srm["srm_detected"],
    }


def analyze_experiment_mart(
    exp_df: pd.DataFrame,
    metric_col: str = "activated_users",
) -> pd.DataFrame:
    """Run two_proportion_ab_test across all slices (overall + per channel) in mart_experiment_results."""
    rows = []
    for (exp_name, channel), grp in exp_df.groupby(["experiment_name", "acquisition_channel"]):
        ctrl_row = grp[grp["variant"] == "control"]
        treat_row = grp[grp["variant"] == "treatment"]
        if ctrl_row.empty or treat_row.empty:
            continue
        c = ctrl_row.iloc[0]
        t = treat_row.iloc[0]
        res = two_proportion_ab_test(
            control_success=int(c[metric_col]),
            control_n=int(c["users"]),
            treatment_success=int(t[metric_col]),
            treatment_n=int(t["users"]),
        )
        rows.append({"experiment_name": exp_name, "acquisition_channel": channel, "metric": metric_col, **res})

    return pd.DataFrame(rows).sort_values(["experiment_name", "acquisition_channel"]).reset_index(drop=True)
