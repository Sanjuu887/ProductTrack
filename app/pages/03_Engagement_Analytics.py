"""Page 03: Engagement Analytics."""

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
    FEATURE_LABELS,
    METRIC_GLOSSARY,
    PALETTE,
    PLAN_LABELS,
    init_page,
    render_page_guide,
    render_page_header,
    style_plotly,
)
from app.utils.data_loader import load_all_dashboard_data
from src.analysis.engagement import analyze_feature_adoption, summarize_engagement

init_page("Engagement Analytics – ProductTrack")
render_page_header(
    "Engagement & Feature Adoption",
    "Measures how consistently users return and which product capabilities generate the deepest engagement.",
)

data = load_all_dashboard_data()
eng_daily = data["mart_engagement_daily"].sort_values("metric_date").copy()
feat_df = data["mart_feature_adoption"].copy()

min_d = eng_daily["metric_date"].min().date()
max_d = eng_daily["metric_date"].max().date()

with st.sidebar:
    st.subheader("Engagement Filters")
    date_win = st.date_input(
        "Date Window",
        value=(min_d, max_d),
        min_value=min_d,
        max_value=max_d,
        help="Filters the active-user and stickiness trend charts.",
    )
    tier_codes = ["overall", "enterprise", "pro", "trial", "free"]
    tier_map = {PLAN_LABELS[c]: c for c in tier_codes}
    selected_tier_label = st.selectbox(
        "Subscription Plan",
        list(tier_map.keys()),
        help="Filters the Feature Adoption bar chart and summary table below.",
    )
    selected_tier = tier_map[selected_tier_label]

if isinstance(date_win, tuple) and len(date_win) == 2:
    s_d, e_d = pd.Timestamp(date_win[0]), pd.Timestamp(date_win[1])
else:
    s_d, e_d = pd.Timestamp(min_d), pd.Timestamp(max_d)

eng_f = eng_daily[(eng_daily["metric_date"] >= s_d) & (eng_daily["metric_date"] <= e_d)]
if eng_f.empty:
    st.warning("No engagement data available in the selected date range.")
    st.stop()

summary = summarize_engagement(eng_f)

render_page_guide(
    measuring="Daily, Weekly, and Monthly Active Users, Daily User Engagement (DAU / MAU), session frequency, and feature adoption rates.",
    why_it_matters="High daily engagement and broad feature adoption strongly separate retained paying customers from churned accounts.",
    takeaway=f"Users average {summary['avg_stickiness_30d']:.1%} daily engagement over the latest 30 days, with {summary['avg_events_per_dau_30d']:.2f} events per active day.",
)

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Daily Active Users", f"{summary['latest_dau']:,}", delta=f"30d avg: {summary['avg_dau_30d']:,.0f}", delta_color="off", help=METRIC_GLOSSARY["dau"])
c2.metric("Weekly Active Users", f"{summary['latest_wau']:,}", help=METRIC_GLOSSARY["wau"])
c3.metric("Monthly Active Users", f"{summary['latest_mau']:,}", help=METRIC_GLOSSARY["mau"])
c4.metric("Daily User Engagement", f"{summary['avg_stickiness_30d']:.1%}", help=METRIC_GLOSSARY["stickiness"])
c5.metric(
    "Events per Active User",
    f"{summary['avg_events_per_dau_30d']:.2f}",
    delta=f"{summary['avg_sessions_per_dau_30d']:.2f} sessions",
    delta_color="off",
    help="Average tracked product events and sessions per daily active user.",
)

st.divider()

col1, col2 = st.columns(2)
with col1:
    eng_plot = eng_f.rename(
        columns={
            "dau": "Daily Active Users",
            "wau": "Weekly Active Users",
            "mau": "Monthly Active Users",
        }
    )
    fig_active = px.line(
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
    st.plotly_chart(style_plotly(fig_active, title="Active Users (Daily, Weekly & Monthly)", height=350), width="stretch")

with col2:
    fig_stick = px.line(
        eng_f,
        x="metric_date",
        y="dau_mau_ratio",
        color_discrete_sequence=[PALETTE["warning"]],
        labels={"metric_date": "Date", "dau_mau_ratio": "Daily Engagement (DAU / MAU)"},
    )
    fig_stick.update_yaxes(tickformat=".1%")
    st.plotly_chart(style_plotly(fig_stick, title="Daily User Engagement Ratio (DAU / MAU)", height=350), width="stretch")

depth_plot = eng_f.rename(
    columns={
        "events_per_dau": "Events per Active User",
        "sessions_per_dau": "Sessions per Active User",
    }
)
fig_depth = px.line(
    depth_plot,
    x="metric_date",
    y=["Events per Active User", "Sessions per Active User"],
    color_discrete_map={
        "Events per Active User": PALETTE["primary"],
        "Sessions per Active User": PALETTE["secondary"],
    },
    labels={"metric_date": "Date", "value": "Daily Average per User", "variable": "Activity Metric"},
)
st.plotly_chart(style_plotly(fig_depth, title="Daily Activity Depth per User", height=320), width="stretch")

st.divider()

col_f1, col_f2 = st.columns([1.1, 1.0])
tier_feat = analyze_feature_adoption(feat_df, selected_tier).copy()
tier_feat["Feature"] = tier_feat["feature_name"].map(lambda x: FEATURE_LABELS.get(x, x))

with col_f1:
    fig_feat = px.bar(
        tier_feat,
        x="adoption_rate",
        y="Feature",
        orientation="h",
        text_auto=".1%",
        color="adoption_rate",
        color_continuous_scale="Blues",
        labels={"adoption_rate": "Adoption Rate", "Feature": "Product Feature"},
    )
    fig_feat.update_xaxes(tickformat=".0%")
    fig_feat.update_layout(coloraxis_showscale=False, yaxis=dict(autorange="reversed"))
    st.plotly_chart(
        style_plotly(fig_feat, title=f"Feature Adoption — {selected_tier_label}", height=380),
        width="stretch",
    )

with col_f2:
    tier_comp = feat_df[feat_df["plan_tier"].isin(["free", "trial", "pro", "enterprise"])].copy()
    tier_comp["Feature"] = tier_comp["feature_name"].map(lambda x: FEATURE_LABELS.get(x, x))
    tier_comp["Subscription Plan"] = tier_comp["plan_tier"].map(lambda x: PLAN_LABELS.get(x, x))
    fig_comp = px.bar(
        tier_comp,
        x="Feature",
        y="adoption_rate",
        color="Subscription Plan",
        barmode="group",
        labels={"Feature": "Product Feature", "adoption_rate": "Adoption Rate"},
    )
    fig_comp.update_yaxes(tickformat=".0%")
    st.plotly_chart(
        style_plotly(fig_comp, title="Feature Adoption Comparison by Subscription Plan", height=380),
        width="stretch",
    )

st.subheader(f"Feature Usage Breakdown ({selected_tier_label})")
tbl = tier_feat[["Feature", "adopted_users", "eligible_users", "adoption_rate", "total_events", "events_per_adopter"]].copy()
tbl.columns = [
    "Product Feature",
    "Users Adopted",
    "Eligible Users",
    "Adoption Rate",
    "Total Events",
    "Events per Adopter",
]
st.dataframe(
    tbl.style.format(
        {
            "Users Adopted": "{:,}",
            "Eligible Users": "{:,}",
            "Adoption Rate": "{:.1%}",
            "Total Events": "{:,}",
            "Events per Adopter": "{:.2f}",
        }
    ),
    hide_index=True,
    width="stretch",
)
