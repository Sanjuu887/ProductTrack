"""Page 03: Product Engagement Analytics."""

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
from src.analysis.engagement import analyze_feature_adoption, summarize_engagement

init_page("Engagement Analytics – ProductTrack")
render_page_header(
    "Product Engagement & Feature Adoption",
    "Daily, weekly, and monthly active users (DAU/WAU/MAU), stickiness, session depth, and feature adoption by subscription tier.",
)

data = load_all_dashboard_data()
eng_daily = data["mart_engagement_daily"].sort_values("metric_date").copy()
feat_df = data["mart_feature_adoption"].copy()

min_d = eng_daily["metric_date"].min().date()
max_d = eng_daily["metric_date"].max().date()

with st.sidebar:
    st.subheader("Engagement Filters")
    date_win = st.date_input("Date Window", value=(min_d, max_d), min_value=min_d, max_value=max_d)
    selected_tier = st.selectbox("Feature Adoption Tier", ["overall", "enterprise", "pro", "trial", "free"])

if isinstance(date_win, tuple) and len(date_win) == 2:
    s_d, e_d = pd.Timestamp(date_win[0]), pd.Timestamp(date_win[1])
else:
    s_d, e_d = pd.Timestamp(min_d), pd.Timestamp(max_d)

eng_f = eng_daily[(eng_daily["metric_date"] >= s_d) & (eng_daily["metric_date"] <= e_d)]
if eng_f.empty:
    st.warning("No engagement data in selected range.")
    st.stop()

summary = summarize_engagement(eng_f)

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Latest DAU", f"{summary['latest_dau']:,}", f"30d Avg: {summary['avg_dau_30d']:,.0f}")
c2.metric("Latest WAU", f"{summary['latest_wau']:,}")
c3.metric("Latest MAU", f"{summary['latest_mau']:,}")
c4.metric("Stickiness (DAU/MAU)", f"{summary['avg_stickiness_30d']:.1%}")
c5.metric(
    "Events / DAU (30d Avg)",
    f"{summary['avg_events_per_dau_30d']:.2f}",
    f"Sessions/DAU: {summary['avg_sessions_per_dau_30d']:.2f}",
)

st.divider()

col1, col2 = st.columns(2)
with col1:
    st.subheader("DAU, WAU, and MAU Trends")
    fig_active = px.line(
        eng_f,
        x="metric_date",
        y=["dau", "wau", "mau"],
        color_discrete_map={"dau": PALETTE["primary"], "wau": PALETTE["purple"], "mau": PALETTE["success"]},
        labels={"metric_date": "Date", "value": "Unique Active Users", "variable": "Window"},
    )
    st.plotly_chart(style_plotly(fig_active, height=350), width='stretch')

with col2:
    st.subheader("DAU / MAU Stickiness Ratio")
    # Exclude initial 29-day MAU ramp-up when full range is selected for cleaner steady-state reading
    fig_stick = px.line(
        eng_f,
        x="metric_date",
        y="dau_mau_ratio",
        color_discrete_sequence=[PALETTE["warning"]],
        labels={"metric_date": "Date", "dau_mau_ratio": "DAU / MAU"},
    )
    fig_stick.update_yaxes(tickformat=".1%")
    st.plotly_chart(style_plotly(fig_stick, height=350), width='stretch')

st.subheader("Events & Sessions per Daily Active User")
fig_depth = px.line(
    eng_f,
    x="metric_date",
    y=["events_per_dau", "sessions_per_dau"],
    color_discrete_map={"events_per_dau": PALETTE["primary"], "sessions_per_dau": PALETTE["secondary"]},
    labels={"metric_date": "Date", "value": "Average per DAU", "variable": "Intensity"},
)
st.plotly_chart(style_plotly(fig_depth, height=310), width='stretch')

st.divider()

col_f1, col_f2 = st.columns([1.15, 1.0])
tier_feat = analyze_feature_adoption(feat_df, selected_tier)

with col_f1:
    st.subheader(f"Feature Adoption Rate ({selected_tier.title()} Tier)")
    fig_feat = px.bar(
        tier_feat,
        x="adoption_rate",
        y="feature_name",
        orientation="h",
        text_auto=".1%",
        color="adoption_rate",
        color_continuous_scale="Blues",
        labels={"adoption_rate": "Adoption Rate", "feature_name": "Feature"},
    )
    fig_feat.update_xaxes(tickformat=".0%")
    fig_feat.update_layout(coloraxis_showscale=False, yaxis=dict(autorange="reversed"))
    st.plotly_chart(style_plotly(fig_feat, height=370), width='stretch')

with col_f2:
    st.subheader("Feature Adoption by Plan Tier")
    tier_comp = feat_df[feat_df["plan_tier"].isin(["free", "trial", "pro", "enterprise"])].copy()
    fig_comp = px.bar(
        tier_comp,
        x="feature_name",
        y="adoption_rate",
        color="plan_tier",
        barmode="group",
        labels={"feature_name": "Feature", "adoption_rate": "Adoption Rate", "plan_tier": "Tier"},
    )
    fig_comp.update_yaxes(tickformat=".0%")
    st.plotly_chart(style_plotly(fig_comp, height=370), width='stretch')

st.dataframe(
    tier_feat[["feature_name", "adopted_users", "eligible_users", "adoption_rate", "total_events", "events_per_adopter"]].style.format(
        {
            "adopted_users": "{:,}",
            "eligible_users": "{:,}",
            "adoption_rate": "{:.1%}",
            "total_events": "{:,}",
            "events_per_adopter": "{:.2f}",
        }
    ),
    hide_index=True,
    width='stretch',
)
