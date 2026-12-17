"""Page 02: Activation & Onboarding Funnel."""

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
from src.analysis.funnel import analyze_funnel, get_funnel_segment_comparison

init_page("Activation & Onboarding – ProductTrack")
render_page_header(
    "Activation & Onboarding Funnel",
    "Tracks how new signups progress step-by-step from registration to workspace activation and paid conversion.",
)

data = load_all_dashboard_data()
funnel_raw = data["mart_funnel"]
daily = data["mart_product_growth_daily"].sort_values("metric_date")

with st.sidebar:
    st.subheader("Filter Funnel")
    seg_type_labels = {
        "All Users (Overall)": "overall",
        "Acquisition Channel": "acquisition_channel",
        "Company Size": "company_size",
        "Subscription Plan": "signup_plan",
    }
    selected_dim_label = st.selectbox(
        "Group By",
        list(seg_type_labels.keys()),
        help="Choose a user attribute to filter the onboarding funnel.",
    )
    seg_type = seg_type_labels[selected_dim_label]

    raw_vals = sorted(funnel_raw[funnel_raw["segment_type"] == seg_type]["segment_value"].unique().tolist())
    val_map = {humanize_segment(v, kind=seg_type): v for v in raw_vals}
    selected_val_label = st.selectbox(
        "Segment Selection",
        list(val_map.keys()),
        help="Updates the funnel chart, KPI cards, and step table for the chosen group.",
    )
    selected_val = val_map[selected_val_label]

funnel = analyze_funnel(funnel_raw, segment_type=seg_type, segment_value=selected_val)
slice_meta = funnel_raw[
    (funnel_raw["segment_type"] == seg_type) & (funnel_raw["segment_value"] == selected_val)
].iloc[0]

worst_drop = funnel[funnel["step_order"].between(2, 7)].sort_values("drop_off_rate", ascending=False).iloc[0]

render_page_guide(
    measuring="Strict step-by-step progression from Signup through Workspace Creation, Team Invite, First Project, Core Feature, and Paid Conversion.",
    why_it_matters="Fixing the largest onboarding drop-off increases the pool of active users without spending extra on marketing.",
    takeaway=f"The biggest onboarding drop-off in {selected_val_label} is at {worst_drop['step_label']} ({worst_drop['drop_off_rate']:.1%} of users leave).",
)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Users in Segment", f"{int(slice_meta['total_users']):,}", help="Total registered users matching the selected filter.")
c2.metric("Workspace Activation Rate", f"{slice_meta['signup_to_workspace_rate']:.1%}", help=METRIC_GLOSSARY["activation_rate"])
c3.metric(
    "Strict Funnel Paid Rate",
    f"{slice_meta['overall_paid_conversion_rate']:.1%}",
    help="Users who completed every prior onboarding step and upgraded to a paid plan.",
)
c4.metric(
    "Median Time to Activate",
    f"{slice_meta['median_hours_to_activate']:.1f} hrs",
    delta=f"Top drop: {worst_drop['step_label']}",
    delta_color="off",
    help="Typical hours between user signup and workspace creation.",
)

col_left, col_right = st.columns([0.95, 1.25])

with col_left:
    fig = go.Figure(
        go.Funnel(
            y=funnel["step_label"],
            x=funnel["users"],
            textinfo="value+percent initial",
            marker=dict(
                color=[
                    "#1D4ED8", "#2563EB", "#3B82F6", "#0EA5E9",
                    "#06B6D4", "#10B981", "#059669", "#7C3AED",
                ]
            ),
        )
    )
    st.plotly_chart(
        style_plotly(fig, title=f"Onboarding Funnel — {selected_val_label}", height=430),
        width="stretch",
    )

with col_right:
    st.subheader("Stage-by-Stage Conversion Table")
    display_tbl = funnel[
        ["step_label", "users", "overall_conversion_rate", "step_conversion_rate", "drop_off_rate", "dropped_users"]
    ].copy()
    display_tbl.columns = [
        "Onboarding Stage",
        "Users Reached",
        "Share of Signups",
        "Step Conversion",
        "Step Drop-Off",
        "Users Lost",
    ]
    st.dataframe(
        display_tbl.style.format(
            {
                "Users Reached": "{:,}",
                "Share of Signups": "{:.1%}",
                "Step Conversion": "{:.1%}",
                "Step Drop-Off": "{:.1%}",
                "Users Lost": "{:,}",
            }
        ),
        hide_index=True,
        width="stretch",
    )

st.divider()

comp_dim = seg_type if seg_type != "overall" else "acquisition_channel"
comp_dim_title = humanize_segment(comp_dim)
comp_df = get_funnel_segment_comparison(funnel_raw, comp_dim).copy()
comp_df["Segment"] = comp_df["segment_value"].map(lambda v: humanize_segment(v, kind=comp_dim))

c_seg1, c_seg2 = st.columns(2)
with c_seg1:
    seg_plot = comp_df.rename(
        columns={
            "signup_to_workspace_rate": "Workspace Activation",
            "signup_to_core_rate": "Core Feature Adoption",
            "overall_paid_conversion_rate": "Paid Conversion",
        }
    )
    fig_seg = px.bar(
        seg_plot,
        x="Segment",
        y=["Workspace Activation", "Core Feature Adoption", "Paid Conversion"],
        barmode="group",
        color_discrete_map={
            "Workspace Activation": PALETTE["primary"],
            "Core Feature Adoption": PALETTE["secondary"],
            "Paid Conversion": PALETTE["success"],
        },
        labels={"Segment": comp_dim_title, "value": "Conversion Rate", "variable": "Milestone"},
    )
    fig_seg.update_yaxes(tickformat=".0%")
    st.plotly_chart(
        style_plotly(fig_seg, title=f"Activation & Paid Conversion by {comp_dim_title}", height=360),
        width="stretch",
    )

with c_seg2:
    tta_plot = comp_df.rename(
        columns={
            "median_hours_to_activate": "Median Hours",
            "avg_hours_to_activate": "Average Hours",
        }
    )
    fig_tta = px.bar(
        tta_plot,
        x="Segment",
        y=["Median Hours", "Average Hours"],
        barmode="group",
        color_discrete_map={
            "Median Hours": PALETTE["purple"],
            "Average Hours": PALETTE["slate"],
        },
        labels={"Segment": comp_dim_title, "value": "Hours from Signup", "variable": "Statistic"},
    )
    st.plotly_chart(
        style_plotly(fig_tta, title=f"Time to Workspace Activation by {comp_dim_title}", height=360),
        width="stretch",
    )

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
st.plotly_chart(
    style_plotly(fig_trend, title="Weekly 7-Day Activation Rate Trend (Mature Cohorts)", height=320),
    width="stretch",
)
