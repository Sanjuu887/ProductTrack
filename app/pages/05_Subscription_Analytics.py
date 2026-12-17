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

from app.components.ui import PALETTE, init_page, render_page_header, style_plotly
from app.utils.data_loader import load_all_dashboard_data
from src.analysis.funnel import get_funnel_segment_comparison
from src.analysis.revenue import summarize_revenue

init_page("Subscription & Revenue – ProductTrack")
render_page_header(
    "Subscription & Revenue Analytics",
    "Free-to-paid and trial-to-paid conversion, Monthly Recurring Revenue (MRR) waterfall, ARPU, and segment revenue mix.",
)

data = load_all_dashboard_data()
rev_m = data["mart_revenue_monthly"].sort_values("metric_month").copy()
active_paid = data["mart_churn_scores"].copy()
funnel_raw = data["mart_funnel"].copy()

rev = summarize_revenue(rev_m)

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Ending MRR", f"${rev['ending_mrr']:,.0f}", f"MoM: {rev['mom_mrr_growth']:.1%}")
c2.metric("Implied ARR", f"${rev['arr_run_rate']:,.0f}")
c3.metric("Active Paying Customers", f"{rev['active_paying_users']:,}")
c4.metric("ARPU", f"${rev['arpu']:,.2f}")
c5.metric("Overall Paid Conversion", f"{rev['overall_paid_conversion_rate']:.1%}")

st.divider()

col1, col2 = st.columns(2)
with col1:
    st.subheader("Monthly MRR Movements (New, Expansion, Contraction, Churned)")
    fig_wf = go.Figure()
    fig_wf.add_trace(go.Bar(x=rev_m["metric_month"], y=rev_m["new_mrr"], name="New MRR", marker_color=PALETTE["primary"]))
    fig_wf.add_trace(go.Bar(x=rev_m["metric_month"], y=rev_m["expansion_mrr"], name="Expansion MRR", marker_color=PALETTE["success"]))
    fig_wf.add_trace(go.Bar(x=rev_m["metric_month"], y=-rev_m["contraction_mrr"], name="Contraction MRR", marker_color=PALETTE["warning"]))
    fig_wf.add_trace(go.Bar(x=rev_m["metric_month"], y=-rev_m["churned_mrr"], name="Churned MRR", marker_color=PALETTE["danger"]))
    fig_wf.update_layout(barmode="relative", yaxis_tickprefix="$", yaxis_title="MRR Change ($)")
    st.plotly_chart(style_plotly(fig_wf, height=360), width='stretch')

with col2:
    st.subheader("Ending MRR & ARPU Trajectory")
    fig_mrr = px.area(
        rev_m,
        x="metric_month",
        y="ending_mrr",
        color_discrete_sequence=[PALETTE["primary"]],
        labels={"metric_month": "Month", "ending_mrr": "Ending MRR ($)"},
    )
    fig_mrr.update_yaxes(tickprefix="$", separatethousands=True)
    st.plotly_chart(style_plotly(fig_mrr, height=360), width='stretch')

st.divider()

col_s1, col_s2, col_s3 = st.columns(3)

with col_s1:
    st.subheader("Active MRR by Plan Tier")
    tier_rev = active_paid.groupby("plan_tier", as_index=False).agg(
        customers=("user_id", "count"),
        active_mrr=("active_mrr", "sum"),
    )
    fig_tier = px.pie(
        tier_rev,
        names="plan_tier",
        values="active_mrr",
        hole=0.45,
        color="plan_tier",
        color_discrete_map={"pro": PALETTE["secondary"], "enterprise": PALETTE["primary"]},
    )
    st.plotly_chart(style_plotly(fig_tier, height=330), width='stretch')

with col_s2:
    st.subheader("Active MRR by Company Size")
    size_rev = (
        active_paid.groupby("company_size", as_index=False)
        .agg(active_mrr=("active_mrr", "sum"), customers=("user_id", "count"))
        .sort_values("active_mrr", ascending=False)
    )
    fig_size = px.bar(
        size_rev,
        x="company_size",
        y="active_mrr",
        text_auto="$,.0f",
        color="company_size",
        labels={"company_size": "Company Size", "active_mrr": "Active MRR ($)"},
    )
    fig_size.update_layout(showlegend=False)
    fig_size.update_yaxes(tickprefix="$")
    st.plotly_chart(style_plotly(fig_size, height=330), width='stretch')

with col_s3:
    st.subheader("Paid Conversion by Signup Plan & Channel")
    plan_comp = get_funnel_segment_comparison(funnel_raw, "signup_plan")
    chan_comp = get_funnel_segment_comparison(funnel_raw, "acquisition_channel")
    fig_conv = px.bar(
        chan_comp,
        x="segment_value",
        y="overall_paid_conversion_rate",
        text_auto=".1%",
        color_discrete_sequence=[PALETTE["success"]],
        labels={"segment_value": "Channel", "overall_paid_conversion_rate": "Paid Conv. Rate"},
    )
    fig_conv.update_yaxes(tickformat=".0%")
    st.plotly_chart(style_plotly(fig_conv, height=330), width='stretch')

st.caption(
    f"Trial signups convert at {plan_comp.loc[plan_comp['segment_value']=='trial', 'overall_paid_conversion_rate'].iloc[0]:.1%} "
    f"vs {plan_comp.loc[plan_comp['segment_value']=='free', 'overall_paid_conversion_rate'].iloc[0]:.1%} for free signups."
)
