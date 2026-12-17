"""ProductTrack – Landing Page & Analytical Architecture Overview."""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.components.ui import init_page, render_page_header
from app.utils.data_loader import load_all_dashboard_data
from src.analysis.funnel import analyze_funnel
from src.analysis.retention import summarize_d1_d7_d30
from src.analysis.revenue import summarize_revenue
from src.utils.formatting import format_compact_number

init_page("ProductTrack – Home")
render_page_header(
    "ProductTrack – SaaS Product & Growth Analytics",
    "End-to-end B2B SaaS analytics covering onboarding activation, feature engagement, cohort retention, revenue, A/B experimentation, and churn ML.",
)

data = load_all_dashboard_data()
funnel_overall = analyze_funnel(data["mart_funnel"], "overall", "all")
rev = summarize_revenue(data["mart_revenue_monthly"])
ret = summarize_d1_d7_d30(data["mart_d1_d7_d30_retention"])
eng_total_events = int(data["mart_engagement_daily"]["daily_events"].sum())

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Registered Users", f"{int(funnel_overall.iloc[0]['users']):,}")
c2.metric("Product Events", format_compact_number(eng_total_events))
c3.metric(
    "Activation Rate",
    f"{funnel_overall[funnel_overall['step'] == 'workspace_created'].iloc[0]['overall_conversion_rate']:.1%}",
)
c4.metric("Current Active MRR", f"${rev['ending_mrr']:,.0f}")
c5.metric("D30 Retention", f"{ret['d30_retention_rate']:.1%}")

st.subheader("Analytical Modules")

col_a, col_b = st.columns(2)
with col_a:
    st.markdown(
        """
        - **01 Executive Overview** — Top-line SaaS KPIs, growth & MRR trajectories, and automated operational alerts.
        - **02 Activation Funnel** — Strict 7-stage onboarding + paid conversion funnel, drop-off bottlenecks, and time-to-activation.
        - **03 Engagement Analytics** — DAU, WAU, MAU, DAU/MAU stickiness, session intensity, and feature adoption by plan tier.
        - **04 Retention Analytics** — Right-censored D1/D7/D30 retention and W0–W12 weekly cohort retention heatmap.
        """
    )
with col_b:
    st.markdown(
        """
        - **05 Subscription & Revenue** — Monthly MRR waterfall (New, Expansion, Contraction, Churned), ARPU, and plan conversion.
        - **06 Experiment Analysis** — `onboarding_v2` A/B test with SRM validation, two-proportion z-test, 95% CIs, and statistical power.
        - **07 Churn & Customer Risk** — Time-aware out-of-time ML churn evaluation (Baseline vs LogReg vs RF) + RFM K-Means segments.
        - **08 Business Insights** — Evidence-backed findings, root causes, and prioritized growth recommendations.
        """
    )

st.divider()
st.caption("Stack: Python · DuckDB SQL · pandas · statsmodels · scikit-learn · Plotly · Streamlit")
