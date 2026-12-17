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

from app.components.ui import (
    METRIC_GLOSSARY,
    PALETTE,
    init_page,
    render_page_guide,
    render_page_header,
    style_plotly,
)
from app.utils.data_loader import load_all_dashboard_data
from src.analysis.funnel import analyze_funnel
from src.analysis.insights import synthesize_business_insights
from src.analysis.retention import summarize_d1_d7_d30
from src.analysis.revenue import summarize_revenue
from src.utils.formatting import format_compact_number

init_page("Executive Overview – ProductTrack")
render_page_header(
    "Executive Overview",
    "High-level health check of user growth, product activation, recurring revenue, and customer retention.",
)

data = load_all_dashboard_data()
daily = data["mart_product_growth_daily"].sort_values("metric_date").copy()
eng_daily = data["mart_engagement_daily"].sort_values("metric_date").copy()
rev_monthly = data["mart_revenue_monthly"].sort_values("metric_month").copy()

min_date = daily["metric_date"].min().date()
max_date = daily["metric_date"].max().date()
with st.sidebar:
    st.subheader("Filter Charts")
    date_range = st.date_input(
        "Date Range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
        help="Filters the Revenue, Weekly Signups, and Active Users trend charts below.",
    )

if isinstance(date_range, tuple) and len(date_range) == 2:
    start_d, end_d = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1])
else:
    start_d, end_d = pd.Timestamp(min_date), pd.Timestamp(max_date)

daily_f = daily[(daily["metric_date"] >= start_d) & (daily["metric_date"] <= end_d)]
eng_f = eng_daily[(eng_daily["metric_date"] >= start_d) & (eng_daily["metric_date"] <= end_d)]

if daily_f.empty or eng_f.empty:
    st.warning("No data available for the selected date range. Adjust the date filter in the sidebar.")
    st.stop()

funnel_all = analyze_funnel(data["mart_funnel"], "overall", "all")
total_users = int(funnel_all.iloc[0]["users"])
activated_users = int(funnel_all[funnel_all["step"] == "workspace_created"].iloc[0]["users"])
activation_rate = float(funnel_all[funnel_all["step"] == "workspace_created"].iloc[0]["overall_conversion_rate"])
total_events = int(eng_daily["daily_events"].sum())

rev = summarize_revenue(rev_monthly)
ret = summarize_d1_d7_d30(data["mart_d1_d7_d30_retention"])
latest_mau = int(eng_f.iloc[-1]["mau"])

render_page_guide(
    measuring="Overall business scale: signups, workspace activation, monthly active users, paid conversion, churn, and Monthly Recurring Revenue.",
    why_it_matters="Gives leadership a 30-second health check across acquisition, product adoption, retention, and monetization.",
    takeaway=f"{activation_rate:.1%} of signups activate a workspace, {rev['overall_paid_conversion_rate']:.1%} become paying customers, and active MRR reached ${rev['ending_mrr']:,.0f}.",
)

r1 = st.columns(4)
r1[0].metric("Total Registered Users", f"{total_users:,}", help="All accounts created between Jan 2024 and Jun 2025.")
r1[1].metric("Total Product Events", format_compact_number(total_events), help="Total onboarding and in-product actions recorded.")
r1[2].metric(
    "Activated Users",
    f"{activated_users:,}",
    delta=f"{activation_rate:.1%} rate",
    help=METRIC_GLOSSARY["activation_rate"],
)
r1[3].metric(
    "Monthly Active Users",
    f"{latest_mau:,}",
    delta=f"30d Ret: {ret['d30_retention_rate']:.1%}",
    help=f"{METRIC_GLOSSARY['mau']} {METRIC_GLOSSARY['d30_retention']}",
)

r2 = st.columns(4)
r2[0].metric("Active Paying Customers", f"{rev['active_paying_users']:,}", help="Currently active Pro and Enterprise subscribers.")
r2[1].metric(
    "Paid Conversion Rate",
    f"{rev['overall_paid_conversion_rate']:.1%}",
    help="Share of all 100,000 signups that converted to a paid subscription (12,093 accounts).",
)
r2[2].metric(
    "Subscription Churn Rate",
    f"{rev['cumulative_paid_churn_rate']:.1%}",
    help="Share of all paying customers (12,093) who later cancelled (1,734 accounts).",
)
r2[3].metric(
    "Monthly Recurring Revenue",
    f"${rev['ending_mrr']:,.0f}",
    delta=f"ARPU ${rev['arpu']:,.2f}",
    help=f"{METRIC_GLOSSARY['mrr']} {METRIC_GLOSSARY['arpu']}",
)

st.divider()

col1, col2 = st.columns(2)
with col1:
    fig_mrr = px.area(
        daily_f,
        x="metric_date",
        y="mrr",
        color_discrete_sequence=[PALETTE["primary"]],
        labels={"metric_date": "Date", "mrr": "Active MRR ($)"},
    )
    fig_mrr.update_yaxes(tickprefix="$", separatethousands=True)
    st.plotly_chart(style_plotly(fig_mrr, title="Monthly Recurring Revenue Growth", height=350), width="stretch")

with col2:
    weekly_daily = (
        daily_f.set_index("metric_date")
        .resample("W")
        .agg({"new_signups": "sum"})
        .reset_index()
    )
    fig_act = px.bar(
        weekly_daily,
        x="metric_date",
        y="new_signups",
        color_discrete_sequence=[PALETTE["secondary"]],
        labels={"metric_date": "Signup Week", "new_signups": "New Signups"},
    )
    st.plotly_chart(style_plotly(fig_act, title="Weekly New User Signups", height=350), width="stretch")

col3, col4 = st.columns(2)
with col3:
    eng_plot = eng_f.rename(
        columns={
            "dau": "Daily Active Users",
            "wau": "Weekly Active Users",
            "mau": "Monthly Active Users",
        }
    )
    fig_eng = px.line(
        eng_plot,
        x="metric_date",
        y=["Daily Active Users", "Weekly Active Users", "Monthly Active Users"],
        color_discrete_map={
            "Daily Active Users": PALETTE["primary"],
            "Weekly Active Users": PALETTE["purple"],
            "Monthly Active Users": PALETTE["success"],
        },
        labels={"metric_date": "Date", "value": "Unique Active Users", "variable": "Active Window"},
    )
    st.plotly_chart(style_plotly(fig_eng, title="Active Users Over Time", height=350), width="stretch")

with col4:
    rev_plot = rev_monthly.rename(
        columns={
            "new_paid_users": "New Paid Customers",
            "churned_users": "Cancelled Customers",
        }
    )
    fig_rev = px.bar(
        rev_plot,
        x="metric_month",
        y=["New Paid Customers", "Cancelled Customers"],
        barmode="group",
        color_discrete_map={
            "New Paid Customers": PALETTE["success"],
            "Cancelled Customers": PALETTE["danger"],
        },
        labels={"metric_month": "Month", "value": "Customer Accounts", "variable": "Account Movement"},
    )
    st.plotly_chart(style_plotly(fig_rev, title="Monthly New Paid vs Cancelled Accounts", height=350), width="stretch")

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

st.subheader("Key Business Alerts")
for alert in insights["alerts"]:
    if alert["severity"] == "warning":
        st.warning(f"**{alert['title']}** — {alert['message']}")
    else:
        st.info(f"**{alert['title']}** — {alert['message']}")

st.subheader("Headline Takeaways")
h_cols = st.columns(3)
for idx, finding in enumerate(insights["findings"][:3]):
    with h_cols[idx], st.container(border=True):
        st.markdown(f"**{finding['title']}**")
        st.markdown(f"`{finding['metric']}`")
        st.caption(finding["detail"])
