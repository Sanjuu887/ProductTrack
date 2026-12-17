"""Page 07: Churn Analytics, ML Evaluation & Customer Segmentation."""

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

init_page("Churn & Customer Risk – ProductTrack")
render_page_header(
    "Churn Analytics, ML Risk Scoring & Customer Segmentation",
    "Distinguishes contractual subscription cancellations from behavioral inactivity, evaluates out-of-time churn ML models, and profiles RFM K-Means segments.",
)

data = load_all_dashboard_data()
scores = data["mart_churn_scores"].copy()
metrics_df = data["mart_churn_model_metrics"].copy()
imp_df = data["mart_churn_feature_importance"].copy()
segments_df = data["mart_customer_segments"].copy()
k_eval_df = data["mart_segmentation_k_eval"].copy()
rev_m = data["mart_revenue_monthly"].sort_values("metric_month")

with st.sidebar:
    st.subheader("Active Risk Filters")
    tiers = ["All"] + sorted(scores["plan_tier"].unique().tolist())
    sel_tier = st.selectbox("Plan Tier", tiers)
    sizes = ["All"] + sorted(scores["company_size"].unique().tolist())
    sel_size = st.selectbox("Company Size", sizes)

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

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Active Paying Scope", f"{len(filtered):,}")
c2.metric("High-Risk Accounts", f"{len(high_risk):,}", f"${high_risk['active_mrr'].sum():,.0f} MRR")
c3.metric("Medium-Risk Accounts", f"{len(med_risk):,}", f"${med_risk['active_mrr'].sum():,.0f} MRR")
c4.metric("Inactive >=30d (Active Paid)", f"{len(inactive_30d):,}", "Behavioral warning")
c5.metric(
    "Best ML ROC-AUC",
    f"{metrics_df[metrics_df['model']!='Baseline (Majority Class)']['roc_auc'].max():.3f}",
    "Out-of-time 90d horizon",
)

st.divider()

col1, col2 = st.columns(2)
with col1:
    st.subheader("Churn Risk Tier Distribution & MRR Exposure")
    tier_agg = (
        filtered.groupby("risk_tier", as_index=False)
        .agg(accounts=("user_id", "count"), mrr=("active_mrr", "sum"))
    )
    tier_agg["risk_tier"] = tier_agg["risk_tier"].astype(str)
    fig_risk = px.bar(
        tier_agg,
        x="risk_tier",
        y="accounts",
        color="risk_tier",
        text_auto=",",
        category_orders={"risk_tier": ["low", "medium", "high"]},
        color_discrete_map={"low": PALETTE["success"], "medium": PALETTE["warning"], "high": PALETTE["danger"]},
        labels={"risk_tier": "Risk Tier", "accounts": "Active Paying Accounts"},
    )
    fig_risk.update_layout(showlegend=False)
    st.plotly_chart(style_plotly(fig_risk, height=340), width='stretch')

with col2:
    st.subheader("Monthly Contractual Churn Trend")
    fig_ch = px.bar(
        rev_m,
        x="metric_month",
        y="churned_users",
        color_discrete_sequence=[PALETTE["danger"]],
        labels={"metric_month": "Month", "churned_users": "Cancelled Subscriptions"},
    )
    st.plotly_chart(style_plotly(fig_ch, height=340), width='stretch')

st.subheader("Out-of-Time Churn Model Evaluation (30-Day Observation → 90-Day Horizon)")
st.dataframe(
    metrics_df[
        ["model", "train_samples", "test_samples", "test_positive_rate", "roc_auc", "pr_auc", "precision", "recall", "f1_score", "tp", "fp", "fn", "tn"]
    ].style.format(
        {
            "train_samples": "{:,}",
            "test_samples": "{:,}",
            "test_positive_rate": "{:.2%}",
            "roc_auc": "{:.4f}",
            "pr_auc": "{:.4f}",
            "precision": "{:.4f}",
            "recall": "{:.4f}",
            "f1_score": "{:.4f}",
        }
    ),
    hide_index=True,
    width='stretch',
)

col_m1, col_m2 = st.columns(2)
with col_m1:
    st.subheader("Top Churn Predictors (Random Forest Importance)")
    top_imp = imp_df.head(10).sort_values("rf_importance", ascending=True)
    fig_imp = px.bar(
        top_imp,
        x="rf_importance",
        y="feature",
        orientation="h",
        color_discrete_sequence=[PALETTE["primary"]],
        labels={"rf_importance": "Importance", "feature": "Feature"},
    )
    st.plotly_chart(style_plotly(fig_imp, height=360), width='stretch')

with col_m2:
    st.subheader("Predicted Churn Probability Distribution")
    fig_hist = px.histogram(
        filtered,
        x="churn_probability",
        nbins=30,
        color="plan_tier",
        barmode="overlay",
        labels={"churn_probability": "Predicted 90-Day Churn Probability"},
    )
    st.plotly_chart(style_plotly(fig_hist, height=360), width='stretch')

st.divider()

st.subheader("RFM & Behavioral Customer Segmentation (K-Means)")
col_s1, col_s2 = st.columns([0.9, 1.3])
with col_s1:
    fig_k = px.line(
        k_eval_df,
        x="k",
        y="silhouette_score",
        markers=True,
        color_discrete_sequence=[PALETTE["purple"]],
        labels={"k": "Number of Clusters (k)", "silhouette_score": "Silhouette Score"},
    )
    st.plotly_chart(style_plotly(fig_k, height=320), width='stretch')
with col_s2:
    st.dataframe(
        segments_df[
            ["segment_name", "users", "user_share", "avg_recency_days", "avg_sessions", "avg_distinct_features", "paid_rate", "avg_plan_mrr"]
        ].style.format(
            {
                "users": "{:,}",
                "user_share": "{:.1%}",
                "avg_recency_days": "{:.1f}",
                "avg_sessions": "{:.1f}",
                "avg_distinct_features": "{:.2f}",
                "paid_rate": "{:.1%}",
                "avg_plan_mrr": "${:,.2f}",
            }
        ),
        hide_index=True,
        width='stretch',
    )
