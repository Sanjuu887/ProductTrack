"""Page 01: Executive Overview."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.components.ui import PALETTE, init_page, render_page_header, style_plotly
from app.utils.data_loader import load_all_dashboard_data
from src.analysis.funnel import analyze_funnel
from src.analysis.insights import synthesize_business_insights
from src.analysis.retention import summarize_d1_d7_d30
from src.analysis.revenue import summarize_revenue
from src.utils.formatting import format_compact_number

init_page("Executive Overview – ProductTrack")
render_page_header(
    "Executive Overview",
    "Company-wide growth pulse across acquisition, activation, active usage, monetization, and churn.",
)

data = load_all_dashboard_data()
daily = data["mart_product_growth_daily"].sort_values("metric_date").copy()
eng_daily = data["mart_engagement_daily"].sort_values("metric_date").copy()
rev_monthly = data["mart_revenue_monthly"].sort_values("metric_month").copy()

# Sidebar date filter
min_date = daily["metric_date"].min().date()
max_date = daily["metric_date"].max().date()
with st.sidebar:
    st.subheader("Overview Filters")
    date_range = st.date_input(
        "Trend Window",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
    )

if isinstance(date_range, tuple) and len(date_range) == 2:
    start_d, end_d = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1])
else:
    start_d, end_d = pd.Timestamp(min_date), pd.Timestamp(max_date)

daily_f = daily[(daily["metric_date"] >= start_d) & (daily["metric_date"] <= end_d)]
eng_f = eng_daily[(eng_daily["metric_date"] >= start_d) & (eng_daily["metric_date"] <= end_d)]

if daily_f.empty or eng_f.empty:
    st.warning("No data available for the selected date range. Adjust the filter in the sidebar.")
    st.stop()

# Global KPI summary
funnel_all = analyze_funnel(data["mart_funnel"], "overall", "all")
total_users = int(funnel_all.iloc[0]["users"])
activated_users = int(funnel_all[funnel_all["step"] == "workspace_created"].iloc[0]["users"])
activation_rate = float(funnel_all[funnel_all["step"] == "workspace_created"].iloc[0]["overall_conversion_rate"])
total_events = int(eng_daily["daily_events"].sum())

rev = summarize_revenue(rev_monthly)
ret = summarize_d1_d7_d30(data["mart_d1_d7_d30_retention"])
latest_mau = int(eng_f.iloc[-1]["mau"])

r1 = st.columns(4)
r1[0].metric("Total Registered Users", f"{total_users:,}")
r1[1].metric("Total Product Events", format_compact_number(total_events))
r1[2].metric("Activated Users (Workspace)", f"{activated_users:,}", f"{activation_rate:.1%} of signups")
r1[3].metric("Latest MAU (30d)", f"{latest_mau:,}", f"D30 Retention: {ret['d30_retention_rate']:.1%}")

r2 = st.columns(4)
r2[0].metric("Active Paying Customers", f"{rev['active_paying_users']:,}")
r2[1].metric("Paid Conversion Rate", f"{rev['overall_paid_conversion_rate']:.1%}")
r2[2].metric("Paid Subscription Churn", f"{rev['cumulative_paid_churn_rate']:.1%}")
r2[3].metric("Current Active MRR", f"${rev['ending_mrr']:,.0f}", f"ARPU: ${rev['arpu']:,.2f}")

st.divider()

# Growth Trends
col1, col2 = st.columns(2)

with col1:
    st.subheader("Monthly Recurring Revenue (MRR) Trajectory")
    fig_mrr = px.area(
        daily_f,
        x="metric_date",
        y="mrr",
        color_discrete_sequence=[PALETTE["primary"]],
        labels={"metric_date": "Date", "mrr": "Active MRR ($)"},
    )
    fig_mrr.update_yaxes(tickprefix="$", separatethousands=True)
    st.plotly_chart(style_plotly(fig_mrr, height=340), width='stretch')

with col2:
    st.subheader("Daily Signups & Cohort 7d Activation Rate")
    weekly_daily = (
        daily_f.set_index("metric_date")
        .resample("W")
        .agg({"new_signups": "sum", "activation_rate": "mean"})
        .reset_index()
    )
    fig_act = px.bar(
        weekly_daily,
        x="metric_date",
        y="new_signups",
        color_discrete_sequence=[PALETTE["secondary"]],
        labels={"metric_date": "Week", "new_signups": "Weekly Signups"},
    )
    st.plotly_chart(style_plotly(fig_act, height=340), width='stretch')

col3, col4 = st.columns(2)
with col3:
    st.subheader("Active User Growth (DAU vs MAU)")
    fig_eng = px.line(
        eng_f,
        x="metric_date",
        y=["dau", "wau", "mau"],
        color_discrete_map={"dau": PALETTE["primary"], "wau": PALETTE["purple"], "mau": PALETTE["success"]},
        labels={"metric_date": "Date", "value": "Users", "variable": "Metric"},
    )
    st.plotly_chart(style_plotly(fig_eng, height=340), width='stretch')

with col4:
    st.subheader("Monthly Net New MRR & Paid Conversions")
    fig_rev = px.bar(
        rev_monthly,
        x="metric_month",
        y=["new_paid_users", "churned_users"],
        barmode="group",
        color_discrete_map={"new_paid_users": PALETTE["success"], "churned_users": PALETTE["danger"]},
        labels={"metric_month": "Month", "value": "Accounts", "variable": "Movement"},
    )
    st.plotly_chart(style_plotly(fig_rev, height=340), width='stretch')

# Key Insights & Automated Alerts
insights = synthesize_business_insights(
    funnel_df=data["mart_funnel"],
    cohort_df=data["mart_cohort_retention"],
    d_ret_df=data["mart_d1_d7_d30_retention"],
    eng_daily_df=data["mart_engagement_daily"],
    feature_df=data["mart_feature_adoption"],
    rev_monthly_df=data["mart_revenue_monthly"],
    exp_df=data["mart_experiment_results"],
    churn_scores_df=data["mart_churn_scores"],
    churn_metrics_df=data["mart_churn_model_metrics"],
)

st.subheader("Automated Business Alerts")
for alert in insights["alerts"]:
    if alert["severity"] == "warning":
        st.warning(f"**{alert['title']}** — {alert['message']}")
    else:
        st.info(f"**{alert['title']}** — {alert['message']}")

st.subheader("Top Executive Highlights")
h_cols = st.columns(3)
for idx, finding in enumerate(insights["findings"][:3]):
    with h_cols[idx]:
        st.markdown(f"**{finding['title']}**")
        st.markdown(f"*{finding['metric']}*")
        st.caption(finding["detail"])
