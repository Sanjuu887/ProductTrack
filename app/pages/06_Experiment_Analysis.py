"""Page 06: Experiment Analysis."""

from __future__ import annotations

import sys
from pathlib import Path

import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.components.ui import (
    PALETTE,
    humanize_segment,
    init_page,
    render_page_guide,
    render_page_header,
    style_plotly,
)
from app.utils.data_loader import load_all_dashboard_data
from src.statistics.experiments import analyze_experiment_mart

init_page("Experiment Analysis – ProductTrack")
render_page_header(
    "A/B Experiment Analysis: New Onboarding Flow",
    "Tests whether the redesigned onboarding experience (onboarding_v2) statistically improves user activation.",
)

data = load_all_dashboard_data()
exp_raw = data["mart_experiment_results"]

metric_options = {
    "7-Day Workspace Activation": "activated_users",
    "14-Day First Project Created": "project_users",
    "Paid Subscription Conversion": "paid_users",
}

with st.sidebar:
    st.subheader("Experiment Filters")
    selected_metric_label = st.selectbox(
        "Outcome Metric",
        list(metric_options.keys()),
        help="Choose which conversion outcome to test between Control and Treatment.",
    )
    metric_col = metric_options[selected_metric_label]

    raw_channels = ["all"] + sorted([c for c in exp_raw["acquisition_channel"].unique() if c != "all"])
    channel_map = {humanize_segment(c): c for c in raw_channels}
    selected_channel_label = st.selectbox(
        "Acquisition Channel",
        list(channel_map.keys()),
        help="Inspect experiment performance overall or within a single acquisition channel.",
    )
    selected_channel = channel_map[selected_channel_label]

results_all = analyze_experiment_mart(exp_raw, metric_col=metric_col)
row = results_all[results_all["acquisition_channel"] == selected_channel].iloc[0]

render_page_guide(
    measuring="Conversion difference between Control (original onboarding) and Treatment (new onboarding_v2) across 23,002 randomized users.",
    why_it_matters="Prevents shipping product changes based on luck; checks both randomization balance and statistical confidence.",
    takeaway=f"In {selected_channel_label}, Treatment lifted {selected_metric_label} by {row['absolute_lift']:+.2%} (p = {row['p_value']:.4f}, {'statistically significant' if row['significant'] else 'not statistically significant'}).",
)

col_banner1, col_banner2 = st.columns(2)
with col_banner1:
    if row["srm_detected"]:
        st.error(f"Randomization Warning: Imbalanced group split detected (SRM p = {row['srm_p_value']:.4f}).")
    else:
        st.success(f"Randomization Verified: Clean 50/50 split with no sample imbalance (SRM p = {row['srm_p_value']:.4f}).")

with col_banner2:
    if row["significant"]:
        st.success(
            f"Statistically Significant Improvement (p = {row['p_value']:.6f}). "
            f"95% confidence range for lift: [{row['lift_ci_low']:+.2%}, {row['lift_ci_high']:+.2%}]."
        )
    else:
        st.warning(
            f"No Statistically Significant Difference Yet (p = {row['p_value']:.4f}). "
            "Do not treat the observed difference as conclusive evidence."
        )

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Control Group Rate", f"{row['control_rate']:.2%}", delta=f"{int(row['control_users']):,} users", delta_color="off", help="Conversion rate for users who saw the existing onboarding flow.")
c2.metric("Treatment Group Rate", f"{row['treatment_rate']:.2%}", delta=f"{int(row['treatment_users']):,} users", delta_color="off", help="Conversion rate for users who saw the redesigned onboarding_v2 flow.")
c3.metric("Absolute Improvement", f"{row['absolute_lift']:+.2%}", delta=f"{row['relative_lift']:+.1%} relative", help="Percentage-point difference between Treatment and Control.")
c4.metric("Statistical P-Value", f"{row['p_value']:.6f}", delta=f"z = {row['z_statistic']:.2f}", delta_color="off", help="Probability of seeing this difference by chance (< 0.05 indicates strong evidence).")
c5.metric("Statistical Power", f"{row['achieved_power']:.1%}", help="Likelihood the test reliably detects an effect of this size at α = 0.05.")

st.divider()

col_left, col_right = st.columns(2)

with col_left:
    ctrl_err = max(row["control_ci_high"] - row["control_rate"], row["control_rate"] - row["control_ci_low"])
    treat_err = max(row["treatment_ci_high"] - row["treatment_rate"], row["treatment_rate"] - row["treatment_ci_low"])

    fig_bar = go.Figure(
        go.Bar(
            x=["Control (Original)", "Treatment (Onboarding V2)"],
            y=[row["control_rate"], row["treatment_rate"]],
            error_y=dict(type="data", array=[ctrl_err, treat_err], visible=True),
            marker_color=[PALETTE["slate"], PALETTE["primary"]],
            text=[f"{row['control_rate']:.2%}", f"{row['treatment_rate']:.2%}"],
            textposition="outside",
        )
    )
    fig_bar.update_yaxes(tickformat=".0%", rangemode="tozero", title="Conversion Rate")
    fig_bar.update_xaxes(title="Experiment Group")
    st.plotly_chart(
        style_plotly(fig_bar, title=f"Control vs Treatment — {selected_metric_label}", height=370),
        width="stretch",
    )

with col_right:
    chan_rows = results_all[results_all["acquisition_channel"] != "all"].copy()
    chan_rows["Channel Label"] = chan_rows["acquisition_channel"].map(humanize_segment)
    chan_rows["err_high"] = chan_rows["lift_ci_high"] - chan_rows["absolute_lift"]
    chan_rows["err_low"] = chan_rows["absolute_lift"] - chan_rows["lift_ci_low"]

    fig_lift = go.Figure(
        go.Scatter(
            x=chan_rows["absolute_lift"],
            y=chan_rows["Channel Label"],
            mode="markers",
            marker=dict(size=10, color=PALETTE["primary"]),
            error_x=dict(
                type="data",
                symmetric=False,
                array=chan_rows["err_high"],
                arrayminus=chan_rows["err_low"],
            ),
        )
    )
    fig_lift.add_vline(x=0, line_dash="dash", line_color=PALETTE["danger"])
    fig_lift.update_xaxes(tickformat=".1%", title="Absolute Conversion Lift (95% Confidence Interval)")
    fig_lift.update_yaxes(title="Acquisition Channel")
    st.plotly_chart(
        style_plotly(fig_lift, title="Treatment Lift & 95% Confidence Range by Channel", height=370),
        width="stretch",
    )

st.subheader("Full Hypothesis Test Results by Channel")
tbl = results_all[
    [
        "acquisition_channel", "control_users", "treatment_users",
        "control_rate", "treatment_rate", "absolute_lift", "relative_lift",
        "lift_ci_low", "lift_ci_high", "p_value", "significant", "achieved_power", "srm_p_value",
    ]
].copy()
tbl["acquisition_channel"] = tbl["acquisition_channel"].map(humanize_segment)
tbl.columns = [
    "Channel",
    "Control Users",
    "Treatment Users",
    "Control Rate",
    "Treatment Rate",
    "Absolute Lift",
    "Relative Lift",
    "95% CI Low",
    "95% CI High",
    "P-Value",
    "Significant?",
    "Power",
    "SRM P-Value",
]
st.dataframe(
    tbl.style.format(
        {
            "Control Users": "{:,}",
            "Treatment Users": "{:,}",
            "Control Rate": "{:.2%}",
            "Treatment Rate": "{:.2%}",
            "Absolute Lift": "{:+.2%}",
            "Relative Lift": "{:+.1%}",
            "95% CI Low": "{:+.2%}",
            "95% CI High": "{:+.2%}",
            "P-Value": "{:.6f}",
            "Power": "{:.1%}",
            "SRM P-Value": "{:.4f}",
        }
    ),
    hide_index=True,
    width="stretch",
)
