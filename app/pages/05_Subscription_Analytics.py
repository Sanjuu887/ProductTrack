"""Page 05: Subscription & Revenue Analytics."""

from __future__ import annotations

import sys
from pathlib import Path

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.components.ui import (
    METRIC_GLOSSARY,
    PALETTE,
    humanize_segment,
    init_page,
    render_page_guide,
    render_page_header,
    style_plotly,
)
from app.utils.data_loader import load_all_dashboard_data
from src.analysis.funnel import get_funnel_segment_comparison
from src.analysis.revenue import summarize_revenue

init_page("Subscription & Revenue – ProductTrack")
render_page_header(
    "Subscription & Revenue Analytics",
    "Shows how free and trial accounts convert to paid plans and how Monthly Recurring Revenue evolves over time.",
)

data = load_all_dashboard_data()
rev_m = data["mart_revenue_monthly"].sort_values("metric_month").copy()
active_paid = data["mart_churn_scores"].copy()
funnel_raw = data["mart_funnel"].copy()

rev = summarize_revenue(rev_m)
plan_comp = get_funnel_segment_comparison(funnel_raw, "signup_plan")
trial_rate = float(plan_comp.loc[plan_comp["segment_value"] == "trial", "overall_paid_conversion_rate"].iloc[0])
free_rate = float(plan_comp.loc[plan_comp["segment_value"] == "free", "overall_paid_conversion_rate"].iloc[0])

render_page_guide(
    measuring="Free-to-paid and trial-to-paid conversions, Monthly Recurring Revenue (MRR) movements, Annual Recurring Revenue (ARR), and Average Revenue Per Paying User (ARPU).",
    why_it_matters="Shows whether revenue grows mainly from new customers or plan upgrades, and which segments generate the highest recurring value.",
    takeaway=f"Active MRR reached ${rev['ending_mrr']:,.0f} (${rev['arpu']:,.2f} ARPU), and 14-day trials convert at {trial_rate:.1%} vs {free_rate:.1%} for free plans.",
)

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Monthly Recurring Revenue", f"${rev['ending_mrr']:,.0f}", delta=f"+{rev['mom_mrr_growth']:.1%} MoM", help=METRIC_GLOSSARY["mrr"])
c2.metric("Annual Run Rate (ARR)", f"${rev['arr_run_rate']:,.0f}", help=METRIC_GLOSSARY["arr"])
c3.metric("Active Paying Customers", f"{rev['active_paying_users']:,}", help="Currently active Pro and Enterprise paying accounts.")
c4.metric("Avg Revenue Per Paying User", f"${rev['arpu']:,.2f}", help=METRIC_GLOSSARY["arpu"])
c5.metric("Overall Paid Conversion", f"{rev['overall_paid_conversion_rate']:.1%}", help="12,093 total paid conversions out of 100,000 signups.")

st.info(
    "**Metric Denominator Note:** Overall Paid Conversion (**12.1%**, `12,093 / 100,000`) includes all paying customers in subscription billing, "
    "whereas the Activation Funnel page's Strict Paid Rate (**10.8%**, `10,779 / 100,000`) counts only users who fired every intermediate onboarding milestone event (`1,314` accounts upgraded after First Project without a separate `first_core_feature` event)."
)

st.divider()

col1, col2 = st.columns(2)
with col1:
    fig_wf = go.Figure()
    fig_wf.add_trace(go.Bar(x=rev_m["metric_month"], y=rev_m["new_mrr"], name="New Subscriptions", marker_color=PALETTE["primary"]))
    fig_wf.add_trace(go.Bar(x=rev_m["metric_month"], y=rev_m["expansion_mrr"], name="Plan Upgrades", marker_color=PALETTE["success"]))
    fig_wf.add_trace(go.Bar(x=rev_m["metric_month"], y=-rev_m["contraction_mrr"], name="Plan Downgrades", marker_color=PALETTE["warning"]))
    fig_wf.add_trace(go.Bar(x=rev_m["metric_month"], y=-rev_m["churned_mrr"], name="Cancelled MRR", marker_color=PALETTE["danger"]))
    fig_wf.update_layout(barmode="relative", yaxis_tickprefix="$", yaxis_title="Monthly Revenue Change ($)", xaxis_title="Month")
    st.plotly_chart(style_plotly(fig_wf, title="Monthly MRR Waterfall (Growth vs Churn)", height=360), width="stretch")

with col2:
    fig_mrr = px.area(
        rev_m,
        x="metric_month",
        y="ending_mrr",
        color_discrete_sequence=[PALETTE["primary"]],
        labels={"metric_month": "Month", "ending_mrr": "Active MRR ($)"},
    )
    fig_mrr.update_yaxes(tickprefix="$", separatethousands=True)
    st.plotly_chart(style_plotly(fig_mrr, title="Cumulative Monthly Recurring Revenue", height=360), width="stretch")

st.divider()

col_s1, col_s2, col_s3 = st.columns(3)

with col_s1:
    tier_rev = active_paid.groupby("plan_tier", as_index=False).agg(
        customers=("user_id", "count"),
        active_mrr=("active_mrr", "sum"),
    )
    tier_rev["Plan Tier"] = tier_rev["plan_tier"].map(lambda v: humanize_segment(v, kind="plan"))
    fig_tier = px.pie(
        tier_rev,
        names="Plan Tier",
        values="active_mrr",
        hole=0.45,
        color="plan_tier",
        color_discrete_map={"pro": PALETTE["secondary"], "enterprise": PALETTE["primary"]},
    )
    st.plotly_chart(style_plotly(fig_tier, title="Revenue Share by Plan Tier", height=340), width="stretch")

with col_s2:
    size_rev = (
        active_paid.groupby("company_size", as_index=False)
        .agg(active_mrr=("active_mrr", "sum"), customers=("user_id", "count"))
        .sort_values("active_mrr", ascending=False)
    )
    size_rev["Company Size"] = size_rev["company_size"].map(humanize_segment)
    fig_size = px.bar(
        size_rev,
        x="Company Size",
        y="active_mrr",
        text_auto="$,.0f",
        color="Company Size",
        labels={"active_mrr": "Active MRR ($)"},
    )
    fig_size.update_layout(showlegend=False)
    fig_size.update_yaxes(tickprefix="$")
    st.plotly_chart(style_plotly(fig_size, title="Active MRR by Company Size", height=340), width="stretch")

with col_s3:
    chan_comp = get_funnel_segment_comparison(funnel_raw, "acquisition_channel").copy()
    chan_comp["Acquisition Channel"] = chan_comp["segment_value"].map(humanize_segment)
    fig_conv = px.bar(
        chan_comp,
        x="Acquisition Channel",
        y="overall_paid_conversion_rate",
        text_auto=".1%",
        color_discrete_sequence=[PALETTE["success"]],
        labels={"overall_paid_conversion_rate": "Paid Conversion Rate"},
    )
    fig_conv.update_yaxes(tickformat=".0%")
    st.plotly_chart(style_plotly(fig_conv, title="Paid Conversion Rate by Channel", height=340), width="stretch")
