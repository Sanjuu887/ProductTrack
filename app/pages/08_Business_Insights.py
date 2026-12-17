"""Page 08: Executive Business Insights & Recommendations."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.components.ui import init_page, render_page_header
from app.utils.data_loader import load_all_dashboard_data
from src.analysis.insights import synthesize_business_insights

init_page("Business Insights – ProductTrack")
render_page_header(
    "Business Insights & Strategic Recommendations",
    "Synthesized analytical findings, identified growth bottlenecks, supporting evidence, and prioritized recommendations.",
)

data = load_all_dashboard_data()
insights = synthesize_business_insights(
    funnel_df=data["mart_funnel"],
    cohort_df=data["mart_cohort_retention"],
    d_ret_df=data["mart_d1_d7_d30_retention"],
    eng_daily_df=data["mart_engagement_daily"],
    feature_df=data["mart_feature_adoption"],
    rev_monthly_df=data["mart_revenue_monthly"],
    exp_df=data["mart_experiment_results"],
    churn_scores_df=data["mart_churn_scores"],
    churn_metrics_df=data["mart_churn_model_metrics"],
)

st.subheader("Key Analytical Findings")
for i in range(0, len(insights["findings"]), 2):
    cols = st.columns(2)
    for j in range(2):
        if i + j < len(insights["findings"]):
            f = insights["findings"][i + j]
            with cols[j], st.container(border=True):
                st.caption(f["area"].upper())
                st.markdown(f"### {f['title']}")
                st.markdown(f"**Supporting Metric:** `{f['metric']}`")
                st.write(f["detail"])

st.divider()

st.subheader("Prioritized Action Roadmap")
rec_df = pd.DataFrame(insights["recommendations"])
rec_df.columns = ["Priority", "Recommended Action", "Supporting Evidence", "Owner"]
st.dataframe(rec_df, hide_index=True, width='stretch')

st.divider()
st.subheader("Methodological Guardrails & Honest Limitations")
st.markdown(
    """
    - **Synthetic Data Scope:** All records (`100,000` users, `1.46M` events) are deterministically generated (`SEED = 42`) to model realistic B2B SaaS dynamics; findings validate analytical methodology rather than live customer telemetry.
    - **Right-Censored Retention:** Recent June 2025 cohorts lack full 30-day or 12-week observation windows and are systematically excluded from mature cohort denominators rather than treated as 0% retained.
    - **Leakage-Free Churn Scoring:** Out-of-time ML models only observe the first 30 days post-paid-start to predict 31–120 day cancellation (`ROC-AUC ~0.70`), avoiding future-event leakage while highlighting meaningful early-signal limits.
    """
)
