"""Page 07: Churn & Customer Risk."""

from __future__ import annotations

import sys
from pathlib import Path

import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.components.ui import (
    PALETTE,
    RISK_LABELS,
    humanize_segment,
    init_page,
    render_page_guide,
    render_page_header,
    style_plotly,
)
from app.utils.data_loader import load_all_dashboard_data

init_page("Churn & Customer Risk – ProductTrack")
render_page_header(
    "Churn Analytics & Customer Risk",
    "Identifies cancelled subscriptions, quiet paying accounts, predictive churn risk drivers, and behavioral customer segments.",
)

data = load_all_dashboard_data()
scores = data["mart_churn_scores"].copy()
metrics_df = data["mart_churn_model_metrics"].copy()
imp_df = data["mart_churn_feature_importance"].copy()
segments_df = data["mart_customer_segments"].copy()
k_eval_df = data["mart_segmentation_k_eval"].copy()
rev_m = data["mart_revenue_monthly"].sort_values("metric_month")

with st.sidebar:
    st.subheader("Filter Active Accounts")
    tier_raw = ["All"] + sorted(scores["plan_tier"].unique().tolist())
    tier_map = {("All Plans" if t == "All" else humanize_segment(t, kind="plan")): t for t in tier_raw}
    sel_tier_label = st.selectbox(
        "Subscription Plan",
        list(tier_map.keys()),
        help="Filters active paying accounts by Pro or Enterprise plan.",
    )
    sel_tier = tier_map[sel_tier_label]

    size_raw = ["All"] + sorted(scores["company_size"].unique().tolist())
    size_map = {("All Company Sizes" if s == "All" else humanize_segment(s)): s for s in size_raw}
    sel_size_label = st.selectbox(
        "Company Size",
        list(size_map.keys()),
        help="Filters active paying accounts by customer company size.",
    )
    sel_size = size_map[sel_size_label]

filtered = scores.copy()
if sel_tier != "All":
    filtered = filtered[filtered["plan_tier"] == sel_tier]
if sel_size != "All":
    filtered = filtered[filtered["company_size"] == sel_size]

if filtered.empty:
    st.warning("No active paying accounts match the selected filters.")
    st.stop()

high_risk = filtered[filtered["risk_tier"] == "high"]
med_risk = filtered[filtered["risk_tier"] == "medium"]
inactive_30d = filtered[filtered["days_since_last_event"] >= 30]
best_auc = float(metrics_df[metrics_df["model"] != "Baseline (Majority Class)"]["roc_auc"].max())

render_page_guide(
    measuring="Contractual cancellations (1,734 accounts), behavioral inactivity (>=30 days without events), leakage-free 90-day churn prediction, and RFM user clusters.",
    why_it_matters="Retaining an existing customer is far cheaper than acquiring a new one; flagging quiet accounts early enables proactive outreach.",
    takeaway=f"In this slice ({len(filtered):,} active payers), {len(high_risk):,} are High Risk (${high_risk['active_mrr'].sum():,.0f} MRR) and {len(inactive_30d):,} have been quiet for 30+ days.",
)

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Active Paying Accounts", f"{len(filtered):,}", help="Currently paying customers matching the selected filters.")
c2.metric("High-Risk Accounts", f"{len(high_risk):,}", delta=f"${high_risk['active_mrr'].sum():,.0f} MRR", delta_color="inverse", help="Active paying accounts with predicted 90-day churn probability > 60%.")
c3.metric("Medium-Risk Accounts", f"{len(med_risk):,}", delta=f"${med_risk['active_mrr'].sum():,.0f} MRR", delta_color="off", help="Active paying accounts with predicted churn probability between 35% and 60%.")
c4.metric("Inactive 30+ Days", f"{len(inactive_30d):,}", help="Currently paying accounts that have not recorded a product event in the past 30 days.")
c5.metric("Model Accuracy (ROC-AUC)", f"{best_auc:.3f}", help="Out-of-time Random Forest ranking accuracy (0.50 = random guess, 1.00 = perfect separation).")

st.divider()

col1, col2 = st.columns(2)
with col1:
    tier_agg = (
        filtered.groupby("risk_tier", as_index=False)
        .agg(accounts=("user_id", "count"), mrr=("active_mrr", "sum"))
    )
    tier_agg["Risk Level"] = tier_agg["risk_tier"].map(lambda x: RISK_LABELS.get(str(x), str(x)))
    fig_risk = px.bar(
        tier_agg,
        x="Risk Level",
        y="accounts",
        color="Risk Level",
        text_auto=",",
        category_orders={"Risk Level": ["Low Risk", "Medium Risk", "High Risk"]},
        color_discrete_map={
            "Low Risk": PALETTE["success"],
            "Medium Risk": PALETTE["warning"],
            "High Risk": PALETTE["danger"],
        },
        labels={"accounts": "Active Paying Accounts"},
    )
    fig_risk.update_layout(showlegend=False)
    st.plotly_chart(style_plotly(fig_risk, title="Active Paying Accounts by Risk Tier", height=350), width="stretch")

with col2:
    fig_ch = px.bar(
        rev_m,
        x="metric_month",
        y="churned_users",
        color_discrete_sequence=[PALETTE["danger"]],
        labels={"metric_month": "Month", "churned_users": "Cancelled Accounts"},
    )
    st.plotly_chart(style_plotly(fig_ch, title="Monthly Subscription Cancellations", height=350), width="stretch")

st.subheader("Churn Model Evaluation (First 30 Days → Next 90-Day Cancellation)")
st.caption("Models only observe behavior from the first 30 days after paid conversion to prevent future-data leakage, then are tested on the latest 25% of cohorts.")
eval_tbl = metrics_df[
    ["model", "train_samples", "test_samples", "roc_auc", "pr_auc", "precision", "recall", "f1_score"]
].copy()
eval_tbl.columns = [
    "Model",
    "Training Accounts",
    "Test Accounts",
    "ROC-AUC",
    "PR-AUC",
    "Precision",
    "Recall",
    "F1 Score",
]
st.dataframe(
    eval_tbl.style.format(
        {
            "Training Accounts": "{:,}",
            "Test Accounts": "{:,}",
            "ROC-AUC": "{:.3f}",
            "PR-AUC": "{:.3f}",
            "Precision": "{:.1%}",
            "Recall": "{:.1%}",
            "F1 Score": "{:.3f}",
        }
    ),
    hide_index=True,
    width="stretch",
)

col_m1, col_m2 = st.columns(2)
feature_name_map = {
    "distinct_features_30d": "Distinct Features Used (30d)",
    "early_events_15d": "Early Activity (Days 1–15)",
    "engagement_trend_ratio": "Usage Trend (Late vs Early)",
    "is_enterprise": "Enterprise Plan Tier",
    "days_since_last_event": "Days Since Last Event",
    "events_30d": "Total Events (30d)",
    "active_days_30d": "Active Days (30d)",
    "sessions_30d": "Total Sessions (30d)",
    "late_events_15d": "Recent Activity (Days 16–30)",
    "is_trial_origin": "Started on 14-Day Trial",
}
with col_m1:
    top_imp = imp_df.head(10).copy()
    top_imp["Predictor"] = top_imp["feature"].map(lambda f: feature_name_map.get(f, humanize_segment(f)))
    top_imp = top_imp.sort_values("rf_importance", ascending=True)
    fig_imp = px.bar(
        top_imp,
        x="rf_importance",
        y="Predictor",
        orientation="h",
        color_discrete_sequence=[PALETTE["primary"]],
        labels={"rf_importance": "Relative Predictive Importance"},
    )
    st.plotly_chart(style_plotly(fig_imp, title="Top Early Churn Predictors (Random Forest)", height=360), width="stretch")

with col_m2:
    hist_df = filtered.copy()
    hist_df["Subscription Plan"] = hist_df["plan_tier"].map(lambda v: humanize_segment(v, kind="plan"))
    fig_hist = px.histogram(
        hist_df,
        x="churn_probability",
        nbins=30,
        color="Subscription Plan",
        barmode="overlay",
        labels={"churn_probability": "Predicted 90-Day Churn Probability", "count": "Accounts"},
    )
    fig_hist.update_xaxes(tickformat=".0%")
    st.plotly_chart(style_plotly(fig_hist, title="Predicted Churn Risk Distribution", height=360), width="stretch")

st.divider()

st.subheader("Customer Behavior Segments (RFM Clustering)")
col_s1, col_s2 = st.columns([0.9, 1.35])
with col_s1:
    fig_k = px.line(
        k_eval_df,
        x="k",
        y="silhouette_score",
        markers=True,
        color_discrete_sequence=[PALETTE["purple"]],
        labels={"k": "Number of Segments (k)", "silhouette_score": "Cluster Separation (Silhouette)"},
    )
    st.plotly_chart(style_plotly(fig_k, title="Cluster Count Validation (k = 2 to 6)", height=330), width="stretch")
with col_s2:
    seg_tbl = segments_df[
        ["segment_name", "users", "user_share", "avg_recency_days", "avg_sessions", "avg_distinct_features", "paid_rate", "avg_plan_mrr"]
    ].copy()
    seg_tbl.columns = [
        "Customer Segment",
        "Accounts",
        "Share of Users",
        "Avg Days Inactive",
        "Avg Sessions",
        "Avg Features Used",
        "Paid Share",
        "Avg Plan MRR",
    ]
    st.dataframe(
        seg_tbl.style.format(
            {
                "Accounts": "{:,}",
                "Share of Users": "{:.1%}",
                "Avg Days Inactive": "{:.1f}",
                "Avg Sessions": "{:.1f}",
                "Avg Features Used": "{:.2f}",
                "Paid Share": "{:.1%}",
                "Avg Plan MRR": "${:,.2f}",
            }
        ),
        hide_index=True,
        width="stretch",
    )
