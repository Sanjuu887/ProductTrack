"""Page 04: Retention Analytics."""

from __future__ import annotations

import sys
from pathlib import Path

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
from src.analysis.retention import (
    build_cohort_heatmap,
    summarize_d1_d7_d30,
    summarize_retention_curve,
)

init_page("Retention Analytics – ProductTrack")
render_page_header(
    "User Retention & Cohort Analysis",
    "Shows how many users return after 1, 7, and 30 days—and across 12 weeks—excluding cohorts too new to observe.",
)

data = load_all_dashboard_data()
cohort_df = data["mart_cohort_retention"]
d_ret = data["mart_d1_d7_d30_retention"].sort_values("signup_month")

d_summary = summarize_d1_d7_d30(d_ret)
curve = summarize_retention_curve(cohort_df)
heatmap = build_cohort_heatmap(cohort_df)

w1_rate = float(curve[curve["weeks_since_signup"] == 1]["weighted_retention_rate"].iloc[0])
w12_rate = float(curve[curve["weeks_since_signup"] == 12]["weighted_retention_rate"].iloc[0])

render_page_guide(
    measuring="Percentage of users returning on Day 1, Day 7, Day 30, and Weeks 0–12 after signup (with incomplete recent windows excluded).",
    why_it_matters="Sustainable SaaS growth requires users to keep coming back; early drop-offs reveal whether onboarding builds lasting habits.",
    takeaway=f"Retention drops from {d_summary['d1_retention_rate']:.1%} on Day 1 to {d_summary['d30_retention_rate']:.1%} on Day 30, and stabilizes near {w12_rate:.1%} by Week 12.",
)

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("1-Day User Retention", f"{d_summary['d1_retention_rate']:.1%}", delta=f"{d_summary['eligible_d1_users']:,} eligible", delta_color="off", help=METRIC_GLOSSARY["d1_retention"])
c2.metric("7-Day User Retention", f"{d_summary['d7_retention_rate']:.1%}", delta=f"{d_summary['eligible_d7_users']:,} eligible", delta_color="off", help=METRIC_GLOSSARY["d7_retention"])
c3.metric("30-Day User Retention", f"{d_summary['d30_retention_rate']:.1%}", delta=f"{d_summary['eligible_d30_users']:,} eligible", delta_color="off", help=METRIC_GLOSSARY["d30_retention"])
c4.metric("Week 1 Cohort Avg", f"{w1_rate:.1%}", help="Weighted average share of users returning during Week 1 after signup.")
c5.metric("Week 12 Plateau", f"{w12_rate:.1%}", help="Weighted average share of mature cohort users still active 12 weeks post-signup.")

st.divider()

with st.sidebar:
    st.subheader("Cohort Settings")
    max_cohorts = len(heatmap)
    num_cohorts = st.slider(
        "Number of Recent Weekly Cohorts",
        min_value=10,
        max_value=max_cohorts,
        value=min(24, max_cohorts),
        help="Controls how many recent weekly signup cohorts appear in the heatmap.",
    )

display_hm = heatmap.tail(num_cohorts)
fig_hm = px.imshow(
    display_hm.values,
    x=display_hm.columns.tolist(),
    y=display_hm.index.tolist(),
    color_continuous_scale="Blues",
    zmin=0,
    zmax=1,
    text_auto=".0%",
    aspect="auto",
    labels=dict(x="Weeks Since Signup", y="Signup Cohort Week", color="Retention Rate"),
)
fig_hm.update_layout(
    title=dict(text=f"Weekly Cohort Retention Heatmap (Latest {num_cohorts} Cohorts; Blank = Incomplete Window)", x=0),
    height=max(420, num_cohorts * 22),
)
st.plotly_chart(fig_hm, width="stretch")

col1, col2 = st.columns(2)
with col1:
    fig_curve = px.line(
        curve,
        x="weeks_since_signup",
        y="weighted_retention_rate",
        markers=True,
        color_discrete_sequence=[PALETTE["primary"]],
        labels={"weeks_since_signup": "Weeks Since Signup", "weighted_retention_rate": "Retention Rate"},
    )
    fig_curve.update_yaxes(tickformat=".0%", rangemode="tozero")
    st.plotly_chart(style_plotly(fig_curve, title="Average Retention Curve (Weeks 0–12)", height=350), width="stretch")

with col2:
    melted = d_ret.melt(
        id_vars="signup_month",
        value_vars=["d1_retention_rate", "d7_retention_rate", "d30_retention_rate"],
        var_name="Retention Window",
        value_name="Retention Rate",
    )
    melted["Retention Window"] = melted["Retention Window"].map(
        {
            "d1_retention_rate": "1-Day Retention",
            "d7_retention_rate": "7-Day Retention",
            "d30_retention_rate": "30-Day Retention",
        }
    )
    fig_d = px.line(
        melted,
        x="signup_month",
        y="Retention Rate",
        color="Retention Window",
        markers=True,
        labels={"signup_month": "Signup Month"},
        color_discrete_map={
            "1-Day Retention": PALETTE["primary"],
            "7-Day Retention": PALETTE["secondary"],
            "30-Day Retention": PALETTE["success"],
        },
    )
    fig_d.update_yaxes(tickformat=".0%", rangemode="tozero")
    st.plotly_chart(style_plotly(fig_d, title="1-Day, 7-Day & 30-Day Retention by Cohort Month", height=350), width="stretch")
