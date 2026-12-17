"""Page 06: A/B Experimentation Analysis."""

from __future__ import annotations

import sys
from pathlib import Path

import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.components.ui import PALETTE, init_page, render_page_header, style_plotly
from app.utils.data_loader import load_all_dashboard_data
from src.statistics.experiments import analyze_experiment_mart

init_page("Experiment Analysis – ProductTrack")
render_page_header(
    "A/B Experiment Analysis: onboarding_v2",
    "Two-proportion hypothesis testing, Sample Ratio Mismatch (SRM) checks, 95% confidence intervals, statistical power, and segment slicing.",
)

data = load_all_dashboard_data()
exp_raw = data["mart_experiment_results"]

metric_options = {
    "7-Day Workspace Activation (Primary)": "activated_users",
    "14-Day First Project (Secondary)": "project_users",
    "Paid Conversion (Downstream)": "paid_users",
}

with st.sidebar:
    st.subheader("Experiment Controls")
    selected_metric_label = st.selectbox("Outcome Metric", list(metric_options.keys()))
    metric_col = metric_options[selected_metric_label]

    channels = ["all"] + sorted(
        [c for c in exp_raw["acquisition_channel"].unique() if c != "all"]
    )
    selected_channel = st.selectbox("Channel Slice", channels)

results_all = analyze_experiment_mart(exp_raw, metric_col=metric_col)
row = results_all[results_all["acquisition_channel"] == selected_channel].iloc[0]

# SRM & Significance Status Banners
col_banner1, col_banner2 = st.columns(2)
with col_banner1:
    if row["srm_detected"]:
        st.error(f"Sample Ratio Mismatch detected (SRM p = {row['srm_p_value']:.6f}). Do not trust lift!")
    else:
        st.success(f"Randomization Healthy: No SRM detected (Chi-square p = {row['srm_p_value']:.4f}).")

with col_banner2:
    if row["significant"]:
        st.success(
            f"Statistically Significant (p = {row['p_value']:.6f}, Power = {row['achieved_power']:.1%}). "
            f"Lift = {row['absolute_lift']:+.2%} (95% CI [{row['lift_ci_low']:+.2%}, {row['lift_ci_high']:+.2%}])."
        )
    else:
        st.warning(
            f"Insufficient Evidence (p = {row['p_value']:.4f}, Power = {row['achieved_power']:.1%}). "
            f"Observed diff {row['absolute_lift']:+.2%} is not statistically significant at α=0.05."
        )

# KPI Cards
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Control Rate", f"{row['control_rate']:.2%}", f"n = {int(row['control_users']):,}")
c2.metric("Treatment Rate", f"{row['treatment_rate']:.2%}", f"n = {int(row['treatment_users']):,}")
c3.metric("Absolute Lift", f"{row['absolute_lift']:+.2%}", f"Relative: {row['relative_lift']:+.1%}")
c4.metric("Z-Statistic / P-Value", f"{row['z_statistic']:.2f}", f"p = {row['p_value']:.6f}")
c5.metric("Achieved Power", f"{row['achieved_power']:.1%}", "α = 0.05 (two-sided)")

st.divider()

col_left, col_right = st.columns(2)

with col_left:
    st.subheader(f"Control vs Treatment ({selected_metric_label})")
    ctrl_err = max(row["control_ci_high"] - row["control_rate"], row["control_rate"] - row["control_ci_low"])
    treat_err = max(row["treatment_ci_high"] - row["treatment_rate"], row["treatment_rate"] - row["treatment_ci_low"])

    fig_bar = go.Figure(
        go.Bar(
            x=["Control", "Treatment"],
            y=[row["control_rate"], row["treatment_rate"]],
            error_y=dict(type="data", array=[ctrl_err, treat_err], visible=True),
            marker_color=[PALETTE["slate"], PALETTE["primary"]],
            text=[f"{row['control_rate']:.2%}", f"{row['treatment_rate']:.2%}"],
            textposition="outside",
        )
    )
    fig_bar.update_yaxes(tickformat=".0%", rangemode="tozero")
    st.plotly_chart(style_plotly(fig_bar, height=370), width='stretch')

with col_right:
    st.subheader("Absolute Lift & 95% Confidence Interval by Channel")
    chan_rows = results_all[results_all["acquisition_channel"] != "all"].copy()
    chan_rows["err_high"] = chan_rows["lift_ci_high"] - chan_rows["absolute_lift"]
    chan_rows["err_low"] = chan_rows["absolute_lift"] - chan_rows["lift_ci_low"]

    fig_lift = go.Figure(
        go.Scatter(
            x=chan_rows["absolute_lift"],
            y=chan_rows["acquisition_channel"],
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
    fig_lift.update_xaxes(tickformat=".1%", title="Absolute Lift (Treatment - Control)")
    fig_lift.update_yaxes(title="Acquisition Channel")
    st.plotly_chart(style_plotly(fig_lift, height=370), width='stretch')

st.subheader("Detailed Statistical Test Table (All Slices)")
st.dataframe(
    results_all[
        [
            "acquisition_channel", "control_users", "treatment_users",
            "control_rate", "treatment_rate", "absolute_lift", "relative_lift",
            "lift_ci_low", "lift_ci_high", "p_value", "significant", "achieved_power", "srm_p_value",
        ]
    ].style.format(
        {
            "control_users": "{:,}",
            "treatment_users": "{:,}",
            "control_rate": "{:.2%}",
            "treatment_rate": "{:.2%}",
            "absolute_lift": "{:+.2%}",
            "relative_lift": "{:+.1%}",
            "lift_ci_low": "{:+.2%}",
            "lift_ci_high": "{:+.2%}",
            "p_value": "{:.6f}",
            "achieved_power": "{:.1%}",
            "srm_p_value": "{:.4f}",
        }
    ),
    hide_index=True,
    width='stretch',
)
