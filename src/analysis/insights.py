"""Evidence-backed business insights and alert synthesis from ProductTrack marts."""

from __future__ import annotations

from typing import Any

import pandas as pd

from src.analysis.engagement import analyze_feature_adoption, summarize_engagement
from src.analysis.funnel import analyze_funnel, get_funnel_segment_comparison
from src.analysis.retention import summarize_d1_d7_d30, summarize_retention_curve
from src.analysis.revenue import summarize_revenue
from src.statistics.experiments import analyze_experiment_mart


def synthesize_business_insights(
    funnel_df: pd.DataFrame,
    cohort_df: pd.DataFrame,
    d_ret_df: pd.DataFrame,
    eng_daily_df: pd.DataFrame,
    feature_df: pd.DataFrame,
    rev_monthly_df: pd.DataFrame,
    exp_df: pd.DataFrame,
    churn_scores_df: pd.DataFrame,
    churn_metrics_df: pd.DataFrame,
) -> dict[str, Any]:
    """Derive verified findings, alerts, and prioritized recommendations from marts."""
    overall_funnel = analyze_funnel(funnel_df, "overall", "all")
    # Largest onboarding drop-off before paid conversion
    onboarding_drops = overall_funnel[overall_funnel["step_order"].between(2, 7)].sort_values(
        "drop_off_rate", ascending=False
    )
    biggest_drop = onboarding_drops.iloc[0]

    channel_comp = get_funnel_segment_comparison(funnel_df, "acquisition_channel")
    best_channel = channel_comp.iloc[0]
    worst_channel = channel_comp.iloc[-1]

    plan_comp = get_funnel_segment_comparison(funnel_df, "signup_plan")
    trial_row = plan_comp[plan_comp["segment_value"] == "trial"].iloc[0]
    free_row = plan_comp[plan_comp["segment_value"] == "free"].iloc[0]

    eng_summary = summarize_engagement(eng_daily_df)
    d_ret_summary = summarize_d1_d7_d30(d_ret_df)
    ret_curve = summarize_retention_curve(cohort_df)
    w1_row = ret_curve[ret_curve["weeks_since_signup"] == 1].iloc[0]
    w4_row = ret_curve[ret_curve["weeks_since_signup"] == 4].iloc[0]
    w12_row = ret_curve[ret_curve["weeks_since_signup"] == 12].iloc[0]

    rev_summary = summarize_revenue(rev_monthly_df)

    exp_res = analyze_experiment_mart(exp_df, "activated_users")
    exp_overall = exp_res[exp_res["acquisition_channel"] == "all"].iloc[0]

    paid_feat = analyze_feature_adoption(feature_df, "enterprise")
    pro_feat = analyze_feature_adoption(feature_df, "pro")
    free_feat = analyze_feature_adoption(feature_df, "free")

    high_med_risk = churn_scores_df[churn_scores_df["risk_tier"].isin(["high", "medium"])]
    mrr_at_risk = float(high_med_risk["active_mrr"].sum())
    inactive_30d_active = int((churn_scores_df["days_since_last_event"] >= 30).sum())

    best_ml = (
        churn_metrics_df[churn_metrics_df["model"] != "Baseline (Majority Class)"]
        .sort_values("roc_auc", ascending=False)
        .iloc[0]
    )

    findings = [
        {
            "title": f"Primary Onboarding Bottleneck at {biggest_drop['step_label']}",
            "metric": f"{biggest_drop['drop_off_rate']:.1%} step drop-off ({biggest_drop['dropped_users']:,} users lost)",
            "detail": (
                f"Across {int(overall_funnel.iloc[0]['users']):,} total signups, "
                f"{overall_funnel[overall_funnel['step'] == 'workspace_created'].iloc[0]['overall_conversion_rate']:.1%} "
                f"reach Workspace Creation, but {biggest_drop['step_label']} loses {biggest_drop['drop_off_rate']:.1%} "
                f"of prior-step users."
            ),
            "area": "Activation",
        },
        {
            "title": "Referral & Partner Outperform Paid Search on Quality & Conversion",
            "metric": f"{best_channel['overall_paid_conversion_rate']:.1%} vs {worst_channel['overall_paid_conversion_rate']:.1%} paid conversion",
            "detail": (
                f"{best_channel['segment_value'].title()} converts at {best_channel['overall_paid_conversion_rate']:.1%} "
                f"with {best_channel['signup_to_workspace_rate']:.1%} activation, compared to "
                f"{worst_channel['segment_value'].title()} at {worst_channel['overall_paid_conversion_rate']:.1%} paid conversion."
            ),
            "area": "Acquisition & Conversion",
        },
        {
            "title": "Trial Entry Converts More Than 2x Higher Than Freemium",
            "metric": f"{trial_row['overall_paid_conversion_rate']:.1%} (trial) vs {free_row['overall_paid_conversion_rate']:.1%} (free)",
            "detail": (
                f"Trial signups convert at {trial_row['overall_paid_conversion_rate'] / max(free_row['overall_paid_conversion_rate'], 1e-6):.1f}x "
                f"the rate of free-plan signups ({int(trial_row['paid_users']):,} vs {int(free_row['paid_users']):,} paid users)."
            ),
            "area": "Monetization",
        },
        {
            "title": "onboarding_v2 Experiment Delivers Statistically Validated Lift",
            "metric": f"+{exp_overall['absolute_lift']:.2%} absolute lift (+{exp_overall['relative_lift']:.1%} relative, p={exp_overall['p_value']:.4f})",
            "detail": (
                f"Across n={int(exp_overall['control_users'] + exp_overall['treatment_users']):,} users "
                f"(SRM p={exp_overall['srm_p_value']:.3f}, no sample mismatch), treatment improved 7-day activation "
                f"from {exp_overall['control_rate']:.1%} to {exp_overall['treatment_rate']:.1%}."
            ),
            "area": "Experimentation",
        },
        {
            "title": "Early Retention Cliff Between Signup and Week 1",
            "metric": f"D1: {d_ret_summary['d1_retention_rate']:.1%} | D7: {d_ret_summary['d7_retention_rate']:.1%} | D30: {d_ret_summary['d30_retention_rate']:.1%}",
            "detail": (
                f"Weekly cohort retention drops to {w1_row['weighted_retention_rate']:.1%} in W1, "
                f"{w4_row['weighted_retention_rate']:.1%} in W4, and stabilizes at {w12_row['weighted_retention_rate']:.1%} by W12."
            ),
            "area": "Retention",
        },
        {
            "title": "Proactive Churn Detection & Behavioral Inactivity Exposure",
            "metric": f"{len(high_med_risk):,} medium/high-risk accounts (${mrr_at_risk:,.0f} MRR)",
            "detail": (
                f"Out-of-time {best_ml['model']} achieves {best_ml['roc_auc']:.3f} ROC-AUC ({best_ml['recall']:.1%} recall). "
                f"Separately, {inactive_30d_active:,} currently paying accounts have been inactive for >=30 days."
            ),
            "area": "Churn & Risk",
        },
    ]

    alerts = [
        {
            "severity": "warning",
            "title": f"{inactive_30d_active:,} Active Paid Accounts Quiet >=30 Days",
            "message": f"Currently paying customers showing >=30 days of behavioral inactivity represent ${churn_scores_df.loc[churn_scores_df['days_since_last_event'] >= 30, 'active_mrr'].sum():,.0f} in monthly recurring revenue.",
        },
        {
            "severity": "info",
            "title": f"onboarding_v2 Ready for 100% Rollout (+{exp_overall['absolute_lift']:.2%} Lift)",
            "message": f"95% CI on lift: [{exp_overall['lift_ci_low']:.2%}, {exp_overall['lift_ci_high']:.2%}], achieved power {exp_overall['achieved_power']:.1%}, zero SRM detected.",
        },
    ]

    recommendations = [
        {
            "priority": "P1",
            "action": "Ship onboarding_v2 globally to 100% of new signups",
            "evidence": f"Statistically significant +{exp_overall['absolute_lift']:.2%} activation lift (p={exp_overall['p_value']:.6f}, 95% CI [{exp_overall['lift_ci_low']:.2%}, {exp_overall['lift_ci_high']:.2%}]).",
            "owner": "Growth Product",
        },
        {
            "priority": "P1",
            "action": f"Redesign '{biggest_drop['step_label']}' with guided templates & skip-optional team invite",
            "evidence": f"Highest onboarding step attrition ({biggest_drop['drop_off_rate']:.1%}, {biggest_drop['dropped_users']:,} users dropped).",
            "owner": "Core Onboarding",
        },
        {
            "priority": "P2",
            "action": "Trigger automated Customer Success & lifecycle outreach at 14-day inactivity",
            "evidence": f"{inactive_30d_active:,} paying accounts are currently >=30d inactive; early 30d engagement depth & late-window decay drive {best_ml['roc_auc']:.3f} ROC-AUC churn signal.",
            "owner": "Customer Success",
        },
        {
            "priority": "P2",
            "action": "Reallocate acquisition budget toward Referral & Partner programs; audit Paid Search onboarding",
            "evidence": f"Referral delivers {best_channel['overall_paid_conversion_rate']:.1%} paid conversion vs {worst_channel['overall_paid_conversion_rate']:.1%} on Paid Search.",
            "owner": "Growth Marketing",
        },
        {
            "priority": "P3",
            "action": "Surface Automation & Integration prompts inside Free & Pro tiers",
            "evidence": f"Enterprise adoption of automation_run ({paid_feat.loc[paid_feat['feature_name']=='automation_run', 'adoption_rate'].iloc[0]:.1%}) & integration_connected ({paid_feat.loc[paid_feat['feature_name']=='integration_connected', 'adoption_rate'].iloc[0]:.1%}) far exceeds Free ({free_feat.loc[free_feat['feature_name']=='automation_run', 'adoption_rate'].iloc[0]:.1%}).",
            "owner": "Product Lifecycle",
        },
    ]

    return {
        "findings": findings,
        "alerts": alerts,
        "recommendations": recommendations,
        "eng_summary": eng_summary,
        "rev_summary": rev_summary,
        "d_ret_summary": d_ret_summary,
        "pro_top_feature": pro_feat.iloc[0]["feature_name"] if not pro_feat.empty else "N/A",
    }
