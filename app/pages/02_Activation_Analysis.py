"""Page 02: Activation & Onboarding Funnel Analysis."""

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
from src.analysis.funnel import analyze_funnel, get_funnel_segment_comparison

init_page("Activation Funnel – ProductTrack")
render_page_header(
    "Activation & Onboarding Funnel",
    "Strict sequential 7-stage onboarding + paid conversion analysis (timestamps must progress monotonically stage-by-stage).",
)

data = load_all_dashboard_data()
funnel_raw = data["mart_funnel"]
daily = data["mart_product_growth_daily"].sort_values("metric_date")

with st.sidebar:
    st.subheader("Segment Filter")
    seg_type_labels = {
        "Overall": "overall",
        "Acquisition Channel": "acquisition_channel",
        "Company Size": "company_size",
        "Signup Plan": "signup_plan",
    }
    selected_dim_label = st.selectbox("Segment Dimension", list(seg_type_labels.keys()))
    seg_type = seg_type_labels[selected_dim_label]

    available_vals = sorted(
        funnel_raw[funnel_raw["segment_type"] == seg_type]["segment_value"].unique().tolist()
    )
    selected_val = st.selectbox("Segment Value", available_vals)

funnel = analyze_funnel(funnel_raw, segment_type=seg_type, segment_value=selected_val)
slice_meta = funnel_raw[
    (funnel_raw["segment_type"] == seg_type) & (funnel_raw["segment_value"] == selected_val)
].iloc[0]

# Top KPIs
worst_drop = funnel[funnel["step_order"].between(2, 7)].sort_values("drop_off_rate", ascending=False).iloc[0]
c1, c2, c3, c4 = st.columns(4)
c1.metric("Cohort Signups", f"{int(slice_meta['total_users']):,}")
c2.metric("Activation Rate (Workspace)", f"{slice_meta['signup_to_workspace_rate']:.1%}")
c3.metric("Paid Conversion Rate", f"{slice_meta['overall_paid_conversion_rate']:.1%}")
c4.metric(
    "Median Time to Activate",
    f"{slice_meta['median_hours_to_activate']:.1f} hrs",
    f"Biggest drop: {worst_drop['step_label']} ({worst_drop['drop_off_rate']:.1%})",
)

# Funnel visualization + Step Table
col_left, col_right = st.columns([1.2, 1.0])

with col_left:
    st.subheader(f"Conversion Funnel ({selected_dim_label}: {selected_val})")
    fig = go.Figure(
        go.Funnel(
            y=funnel["step_label"],
            x=funnel["users"],
            textinfo="value+percent initial+percent previous",
            marker=dict(
                color=[
                    "#1D4ED8", "#2563EB", "#3B82F6", "#0EA5E9",
                    "#06B6D4", "#10B981", "#059669", "#7C3AED",
                ]
            ),
        )
    )
    st.plotly_chart(style_plotly(fig, height=430), width='stretch')

with col_right:
    st.subheader("Stage Conversion & Drop-Off Breakdown")
    display_tbl = funnel[
        ["step_label", "users", "overall_conversion_rate", "step_conversion_rate", "drop_off_rate", "dropped_users"]
    ].copy()
    display_tbl.columns = ["Stage", "Users", "Cumulative %", "Step %", "Drop-off %", "Dropped"]
    st.dataframe(
        display_tbl.style.format(
            {
                "Users": "{:,}",
                "Cumulative %": "{:.1%}",
                "Step %": "{:.1%}",
                "Drop-off %": "{:.1%}",
                "Dropped": "{:,}",
            }
        ),
        hide_index=True,
        width='stretch',
    )

st.divider()

# Segment comparison & Time-to-Activation
comp_dim = seg_type if seg_type != "overall" else "acquisition_channel"
comp_df = get_funnel_segment_comparison(funnel_raw, comp_dim)

c_seg1, c_seg2 = st.columns(2)
with c_seg1:
    st.subheader(f"Activation vs Paid Conversion by {comp_dim.replace('_', ' ').title()}")
    fig_seg = px.bar(
        comp_df,
        x="segment_value",
        y=["signup_to_workspace_rate", "signup_to_core_rate", "overall_paid_conversion_rate"],
        barmode="group",
        color_discrete_map={
            "signup_to_workspace_rate": PALETTE["primary"],
            "signup_to_core_rate": PALETTE["secondary"],
            "overall_paid_conversion_rate": PALETTE["success"],
        },
        labels={"segment_value": "Segment", "value": "Rate", "variable": "Milestone"},
    )
    fig_seg.update_yaxes(tickformat=".0%")
    st.plotly_chart(style_plotly(fig_seg, height=360), width='stretch')

with c_seg2:
    st.subheader(f"Time to Activation (Hours) by {comp_dim.replace('_', ' ').title()}")
    fig_tta = px.bar(
        comp_df,
        x="segment_value",
        y=["median_hours_to_activate", "avg_hours_to_activate"],
        barmode="group",
        color_discrete_map={
            "median_hours_to_activate": PALETTE["purple"],
            "avg_hours_to_activate": PALETTE["slate"],
        },
        labels={"segment_value": "Segment", "value": "Hours from Signup", "variable": "Statistic"},
    )
    st.plotly_chart(style_plotly(fig_tta, height=360), width='stretch')

# Activation trend over time
st.subheader("Weekly Cohort 7-Day Activation Trend (Mature Cohorts)")
mature_daily = daily.dropna(subset=["activation_rate"]).copy()
weekly_act = (
    mature_daily.set_index("metric_date")
    .resample("W")
    .agg({"new_signups": "sum", "cohort_7d_activated": "sum"})
    .reset_index()
)
weekly_act["activation_rate"] = weekly_act["cohort_7d_activated"] / weekly_act["new_signups"].replace(0, 1)
fig_trend = px.line(
    weekly_act,
    x="metric_date",
    y="activation_rate",
    markers=True,
    color_discrete_sequence=[PALETTE["primary"]],
    labels={"metric_date": "Signup Week", "activation_rate": "7-Day Activation Rate"},
)
fig_trend.update_yaxes(tickformat=".1%", rangemode="tozero")
st.plotly_chart(style_plotly(fig_trend, height=320), width='stretch')
