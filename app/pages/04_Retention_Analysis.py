"""Page 04: Retention & Cohort Analysis."""

from __future__ import annotations

import sys
from pathlib import Path

import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.components.ui import PALETTE, init_page, render_page_header, style_plotly
from app.utils.data_loader import load_all_dashboard_data
from src.analysis.retention import (
    build_cohort_heatmap,
    summarize_d1_d7_d30,
    summarize_retention_curve,
)

init_page("Retention Analytics – ProductTrack")
render_page_header(
    "Retention & Cohort Analysis",
    "Right-censored D1, D7, and D30 retention and weekly cohort retention heatmaps (immature observation windows excluded).",
)

data = load_all_dashboard_data()
cohort_df = data["mart_cohort_retention"]
d_ret = data["mart_d1_d7_d30_retention"].sort_values("signup_month")

d_summary = summarize_d1_d7_d30(d_ret)
curve = summarize_retention_curve(cohort_df)
heatmap = build_cohort_heatmap(cohort_df)

w1_rate = float(curve[curve["weeks_since_signup"] == 1]["weighted_retention_rate"].iloc[0])
w12_rate = float(curve[curve["weeks_since_signup"] == 12]["weighted_retention_rate"].iloc[0])

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Day 1 Retention", f"{d_summary['d1_retention_rate']:.1%}", f"n={d_summary['eligible_d1_users']:,}")
c2.metric("Day 7 Retention", f"{d_summary['d7_retention_rate']:.1%}", f"n={d_summary['eligible_d7_users']:,}")
c3.metric("Day 30 Retention", f"{d_summary['d30_retention_rate']:.1%}", f"n={d_summary['eligible_d30_users']:,}")
c4.metric("Week 1 Cohort Avg", f"{w1_rate:.1%}")
c5.metric("Week 12 Plateau", f"{w12_rate:.1%}")

st.divider()

with st.sidebar:
    st.subheader("Cohort Display")
    max_cohorts = len(heatmap)
    num_cohorts = st.slider("Recent Weekly Cohorts", 10, max_cohorts, min(28, max_cohorts))

display_hm = heatmap.tail(num_cohorts)
st.subheader(f"Weekly Cohort Retention Heatmap (Latest {num_cohorts} Cohorts, Blank = Incomplete Window)")
fig_hm = px.imshow(
    display_hm.values,
    x=display_hm.columns.tolist(),
    y=display_hm.index.tolist(),
    color_continuous_scale="Blues",
    zmin=0,
    zmax=1,
    text_auto=".0%",
    aspect="auto",
)
fig_hm.update_layout(
    xaxis_title="Weeks Since Signup",
    yaxis_title="Cohort Week",
    height=max(420, num_cohorts * 22),
)
st.plotly_chart(fig_hm, width='stretch')

col1, col2 = st.columns(2)
with col1:
    st.subheader("Weighted Cohort Retention Curve (W0 – W12)")
    fig_curve = px.line(
        curve,
        x="weeks_since_signup",
        y="weighted_retention_rate",
        markers=True,
        color_discrete_sequence=[PALETTE["primary"]],
        labels={"weeks_since_signup": "Weeks Since Signup", "weighted_retention_rate": "Retention Rate"},
    )
    fig_curve.update_yaxes(tickformat=".0%", rangemode="tozero")
    st.plotly_chart(style_plotly(fig_curve, height=340), width='stretch')

with col2:
    st.subheader("Monthly D1 / D7 / D30 Retention Trend")
    melted = d_ret.melt(
        id_vars="signup_month",
        value_vars=["d1_retention_rate", "d7_retention_rate", "d30_retention_rate"],
        var_name="Window",
        value_name="Retention Rate",
    )
    melted["Window"] = melted["Window"].map(
        {"d1_retention_rate": "Day 1", "d7_retention_rate": "Day 7", "d30_retention_rate": "Day 30"}
    )
    fig_d = px.line(
        melted,
        x="signup_month",
        y="Retention Rate",
        color="Window",
        markers=True,
        color_discrete_map={"Day 1": PALETTE["primary"], "Day 7": PALETTE["secondary"], "Day 30": PALETTE["success"]},
    )
    fig_d.update_yaxes(tickformat=".0%", rangemode="tozero")
    st.plotly_chart(style_plotly(fig_d, height=340), width='stretch')
