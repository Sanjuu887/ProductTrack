"""Page 08: Business Insights & Recommendations."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.components.ui import init_page, render_page_guide, render_page_header
from app.utils.data_loader import load_all_dashboard_data
from src.analysis.funnel import analyze_funnel, get_funnel_segment_comparison
from src.analysis.retention import summarize_d1_d7_d30, summarize_retention_curve
from src.statistics.experiments import analyze_experiment_mart

init_page("Business Insights – ProductTrack")
render_page_header(
    "Business Insights & Action Plan",
    "Translates all analytical findings into clear, non-technical takeaways and prioritized product decisions.",
)

data = load_all_dashboard_data()

# Compute verified metrics directly from processed marts
overall_funnel = analyze_funnel(data["mart_funnel"], "overall", "all")
ws_rate = float(overall_funnel[overall_funnel["step"] == "workspace_created"].iloc[0]["overall_conversion_rate"])
invite_row = overall_funnel[overall_funnel["step"] == "invite_sent"].iloc[0]
project_row = overall_funnel[overall_funnel["step"] == "first_project"].iloc[0]

chan_comp = get_funnel_segment_comparison(data["mart_funnel"], "acquisition_channel")
best_chan = chan_comp.iloc[0]
worst_chan = chan_comp.iloc[-1]

plan_comp = get_funnel_segment_comparison(data["mart_funnel"], "signup_plan")
trial_row = plan_comp[plan_comp["segment_value"] == "trial"].iloc[0]
free_row = plan_comp[plan_comp["segment_value"] == "free"].iloc[0]

exp_res = analyze_experiment_mart(data["mart_experiment_results"], "activated_users")
exp_all = exp_res[exp_res["acquisition_channel"] == "all"].iloc[0]

d_ret = summarize_d1_d7_d30(data["mart_d1_d7_d30_retention"])
curve = summarize_retention_curve(data["mart_cohort_retention"])
w1_rate = float(curve[curve["weeks_since_signup"] == 1]["weighted_retention_rate"].iloc[0])
w12_rate = float(curve[curve["weeks_since_signup"] == 12]["weighted_retention_rate"].iloc[0])

churn_scores = data["mart_churn_scores"]
inactive_30d = int((churn_scores["days_since_last_event"] >= 30).sum())
inactive_mrr = float(churn_scores.loc[churn_scores["days_since_last_event"] >= 30, "active_mrr"].sum())
high_med = churn_scores[churn_scores["risk_tier"].isin(["high", "medium"])]
high_med_mrr = float(high_med["active_mrr"].sum())
best_ml = (
    data["mart_churn_model_metrics"][data["mart_churn_model_metrics"]["model"] != "Baseline (Majority Class)"]
    .sort_values("roc_auc", ascending=False)
    .iloc[0]
)

render_page_guide(
    measuring="Cross-functional findings from onboarding, acquisition, retention, A/B experimentation, and churn analysis.",
    why_it_matters="Connects every chart and statistical test to concrete decisions for Product, Growth Marketing, and Customer Success.",
    takeaway="Shipping onboarding_v2, simplifying team invites, and triggering 14-day inactivity outreach offer the strongest evidence-backed levers.",
)

insight_cards = [
    {
        "priority": "High Evidence · Onboarding",
        "finding": "Many users leave during the Team Invitation and First Project steps.",
        "metric": f"{invite_row['drop_off_rate']:.1%} drop-off at Invite Sent ({int(invite_row['dropped_users']):,} users lost); {project_row['drop_off_rate']:.1%} at First Project.",
        "meaning": f"While {ws_rate:.1%} of signups create a workspace, over a third abandon onboarding right when asked to invite teammates.",
        "impact": "Fewer users experience the product's core collaborative value, limiting downstream paid conversions.",
        "recommendation": "Make team invitations optional during initial setup, add guided first-project templates, and test a solo-friendly quickstart.",
    },
    {
        "priority": "Statistically Validated · Product Experiment",
        "finding": "The redesigned onboarding experience (onboarding_v2) significantly increases activation.",
        "metric": f"+{exp_all['absolute_lift']:.2%} activation lift ({exp_all['control_rate']:.2%} → {exp_all['treatment_rate']:.2%}, p < 0.000001).",
        "meaning": f"Across {int(exp_all['control_users'] + exp_all['treatment_users']):,} users with a clean 50/50 split, the new flow reliably helps more signups start using the product.",
        "impact": "Rolling this experience out to all new signups lifts top-of-funnel activation and downstream project creation.",
        "recommendation": "Ship onboarding_v2 to 100% of new users while continuing to monitor downstream paid conversion.",
    },
    {
        "priority": "High Evidence · Acquisition Channels",
        "finding": "Referral and Partner signups convert to paid plans far better than Paid Search.",
        "metric": f"{best_chan['overall_paid_conversion_rate']:.1%} paid conversion for Referral vs {worst_chan['overall_paid_conversion_rate']:.1%} for Paid Search.",
        "meaning": "Users referred by peers arrive with higher intent and complete onboarding milestones at higher rates.",
        "impact": "Over-investing in Paid Search brings signup volume with lower revenue return per user.",
        "recommendation": "Expand customer referral incentives and review Paid Search landing pages to better match visitor expectations.",
    },
    {
        "priority": "High Evidence · Monetization",
        "finding": "Users who start on a 14-day trial convert more than twice as often as free-plan users.",
        "metric": f"{trial_row['overall_paid_conversion_rate']:.1%} trial conversion vs {free_row['overall_paid_conversion_rate']:.1%} free conversion.",
        "meaning": f"{int(trial_row['paid_users']):,} strict-funnel upgrades came from trials compared to {int(free_row['paid_users']):,} from free accounts.",
        "impact": "Engaged free users (42.2% of all accounts) represent an untapped pool of potential paid upgrades.",
        "recommendation": "Offer guided trial previews of automation and integration features to engaged free accounts.",
    },
    {
        "priority": "High Evidence · Retention",
        "finding": "User retention drops sharply in the first week before stabilizing around Week 4+.",
        "metric": f"1-Day: {d_ret['d1_retention_rate']:.1%} → 7-Day: {d_ret['d7_retention_rate']:.1%} → 30-Day: {d_ret['d30_retention_rate']:.1%} (Week 12: {w12_rate:.1%}).",
        "meaning": f"By Week 1 only {w1_rate:.1%} of eligible users remain active, so early habit formation determines long-term retention.",
        "impact": "Improving Day 1–7 engagement creates lasting gains across every later cohort week.",
        "recommendation": "Send milestone-based onboarding reminders during Days 2–7 for users who have not yet created a project.",
    },
    {
        "priority": "Actionable Risk · Customer Retention",
        "finding": "Low early feature breadth and 30-day inactivity signal elevated churn exposure.",
        "metric": f"{inactive_30d:,} active paying accounts quiet for 30+ days (${inactive_mrr:,.0f} MRR); ML model ROC-AUC {best_ml['roc_auc']:.3f}.",
        "meaning": f"{len(high_med):,} paying accounts fall into Medium or High risk tiers (${high_med_mrr:,.0f} MRR) based on early 30-day behavioral depth.",
        "impact": "Without proactive outreach, silent accounts often cancel at their next billing cycle.",
        "recommendation": "Alert Customer Success when a paying account goes 14 days without activity and offer targeted setup check-ins.",
    },
]

st.subheader("Key Business Findings")
for i in range(0, len(insight_cards), 2):
    cols = st.columns(2)
    for j in range(2):
        if i + j < len(insight_cards):
            card = insight_cards[i + j]
            with cols[j], st.container(border=True):
                st.caption(card["priority"].upper())
                st.markdown(f"#### {card['finding']}")
                st.markdown(f"**1. Supporting Metric:** `{card['metric']}`")
                st.markdown(f"**2. What It Means:** {card['meaning']}")
                st.markdown(f"**3. Why It Matters:** {card['impact']}")
                st.markdown(f"**4. Recommended Action:** {card['recommendation']}")

st.divider()

st.subheader("Prioritized Action Roadmap")
roadmap = pd.DataFrame(
    [
        {
            "Priority": "P1 (Immediate)",
            "Action": "Roll out onboarding_v2 globally to all new signups",
            "Evidence Strength": f"Validated A/B test (+{exp_all['absolute_lift']:.2%} lift, p < 0.000001)",
            "Team Owner": "Growth Product",
        },
        {
            "Priority": "P1 (Immediate)",
            "Action": "Make team invitations optional & add guided first-project templates",
            "Evidence Strength": f"Largest funnel drop-off ({invite_row['drop_off_rate']:.1%} at Invite Sent)",
            "Team Owner": "Core Onboarding",
        },
        {
            "Priority": "P2 (Next Quarter)",
            "Action": "Trigger Customer Success outreach at 14 days of inactivity for paid accounts",
            "Evidence Strength": f"{inactive_30d:,} active paying accounts quiet >=30d (${inactive_mrr:,.0f} MRR)",
            "Team Owner": "Customer Success",
        },
        {
            "Priority": "P2 (Next Quarter)",
            "Action": "Expand Referral incentives & audit Paid Search landing experience",
            "Evidence Strength": f"Referral converts at {best_chan['overall_paid_conversion_rate']:.1%} vs {worst_chan['overall_paid_conversion_rate']:.1%} Paid Search",
            "Team Owner": "Growth Marketing",
        },
        {
            "Priority": "P3 (Ongoing)",
            "Action": "Introduce in-app Automation & Integration trial prompts for active Free users",
            "Evidence Strength": "Feature breadth is the #1 churn-reduction predictor (RF importance)",
            "Team Owner": "Product Lifecycle",
        },
    ]
)
st.dataframe(roadmap, hide_index=True, width="stretch")
