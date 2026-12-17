"""ProductTrack – Product Landing Page & Analytical Guide."""

from __future__ import annotations

import contextlib
import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.components.ui import (
    METRIC_GLOSSARY,
    PRODUCT_NAME,
    PRODUCT_SUBTITLE,
    PRODUCT_TAGLINE,
    apply_custom_css,
    init_page,
)
from app.utils.data_loader import load_all_dashboard_data
from src.analysis.funnel import analyze_funnel
from src.analysis.retention import summarize_d1_d7_d30
from src.analysis.revenue import summarize_revenue
from src.utils.formatting import format_compact_number

init_page(f"{PRODUCT_NAME} – {PRODUCT_SUBTITLE}")
apply_custom_css()

# ── A. ProductTrack Branding & Introduction ───────────────────────────────────
st.markdown(
    f"""
    <div class="pt-hero">
        <div style="font-size:0.85rem; font-weight:700; letter-spacing:0.06em; text-transform:uppercase; color:#2563EB;">
            {PRODUCT_SUBTITLE}
        </div>
        <h1>{PRODUCT_NAME}</h1>
        <div class="pt-tagline">{PRODUCT_TAGLINE}</div>
        <p style="margin:0; color:#334155; font-size:0.98rem; line-height:1.55;">
            ProductTrack is an interactive analytics platform that helps SaaS businesses understand how users
            discover, adopt, engage with, and pay for a product. It uses Python, SQL, statistical analysis and
            machine learning to identify growth opportunities and product improvement areas.
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    '<div class="pt-banner"><strong>Synthetic Data Notice:</strong> All figures in ProductTrack are generated from a deterministic synthetic B2B SaaS dataset (100,000 accounts, 1.46M+ events, Jan 2024 – Jun 2025) built for portfolio, analytics, and educational purposes.</div>',
    unsafe_allow_html=True,
)

data = load_all_dashboard_data()
funnel_overall = analyze_funnel(data["mart_funnel"], "overall", "all")
rev = summarize_revenue(data["mart_revenue_monthly"])
ret = summarize_d1_d7_d30(data["mart_d1_d7_d30_retention"])
eng_total_events = int(data["mart_engagement_daily"]["daily_events"].sum())
total_sessions = int(data["mart_engagement_daily"]["daily_sessions"].sum())
activation_rate = float(
    funnel_overall[funnel_overall["step"] == "workspace_created"].iloc[0]["overall_conversion_rate"]
)

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Simulated Accounts", f"{int(funnel_overall.iloc[0]['users']):,}", help="Total registered user accounts in the dataset.")
k2.metric("Product Events", format_compact_number(eng_total_events), help="Total tracked onboarding and feature usage actions.")
k3.metric("Workspace Activation", f"{activation_rate:.1%}", help=METRIC_GLOSSARY["activation_rate"])
k4.metric("Monthly Recurring Revenue", f"${rev['ending_mrr']:,.0f}", help=METRIC_GLOSSARY["mrr"])
k5.metric("30-Day User Retention", f"{ret['d30_retention_rate']:.1%}", help=METRIC_GLOSSARY["d30_retention"])

st.divider()

# ── B. What Does ProductTrack Do? ─────────────────────────────────────────────
st.subheader("What Does ProductTrack Do?")
pillars = [
    ("1. Understand User Activation", "Find how many users successfully start using the product and pinpoint where new signups drop off during onboarding."),
    ("2. Measure User Engagement", "See how frequently users return each day, week, and month, and discover which product features drive adoption."),
    ("3. Track User Retention", "Measure how many users return over time and compare weekly signup cohorts fairly without incomplete-window bias."),
    ("4. Analyze Subscription Growth", "Track how free and trial accounts convert to paid plans and monitor Monthly Recurring Revenue movements."),
    ("5. Evaluate Product Experiments", "Compare control and treatment groups using statistical hypothesis tests to verify whether onboarding changes truly work."),
    ("6. Understand Customer Churn", "Separate cancelled accounts from quiet active payers, score churn risk without data leakage, and profile customer segments."),
]
for row_start in (0, 3):
    cols = st.columns(3)
    for col, (title, desc) in zip(cols, pillars[row_start : row_start + 3], strict=True):
        with col, st.container(border=True):
            st.markdown(f"**{title}**")
            st.caption(desc)

st.divider()

# ── C. Dataset Overview & D. Analytical Workflow ──────────────────────────────
col_ds, col_wf = st.columns([1.0, 1.35])

with col_ds:
    st.subheader("Dataset Overview")
    with st.container(border=True):
        st.markdown(
            f"""
            - **100,000** simulated B2B SaaS user accounts
            - **1.46M+** tracked product events (`{eng_total_events:,}`)
            - **799K+** grouped user sessions (`{total_sessions:,}`)
            - **18 months** of activity (**January 2024 – June 2025**)
            - **Deterministic synthetic dataset** (`SEED = 42`) for reproducible learning and portfolio review
            """
        )

with col_wf:
    st.subheader("How to Explore ProductTrack")
    with st.container(border=True):
        st.markdown(
            """
            1. **User Data** — Simulate realistic B2B signups, onboarding milestones, sessions, and subscriptions.
            2. **Data Preparation** — Run 11 automated quality checks to verify dates, IDs, and event ordering.
            3. **SQL Analysis** — Build clean DuckDB staging views and analytical summary tables.
            4. **Statistical Analysis** — Test A/B experiment results with Sample Ratio checks and confidence intervals.
            5. **Machine Learning** — Train time-aware churn risk models and RFM customer clusters.
            6. **Interactive Dashboard** — Explore trends, filters, and charts across eight focused pages.
            7. **Business Recommendations** — Turn validated metrics into clear, prioritized actions.
            """
        )

st.divider()

# ── E. Explore the Dashboard ──────────────────────────────────────────────────
st.subheader("Explore the Dashboard")
st.caption("Choose any analytical section below or use the sidebar navigation at any time.")

nav_cards = [
    ("app/pages/01_Executive_Overview.py", "1. Executive Overview", "📈", "Overall business performance, headline KPIs, revenue growth, and alerts."),
    ("app/pages/02_Activation_Analysis.py", "2. Activation & Onboarding", "🚀", "Step-by-step onboarding funnel showing where new users drop off."),
    ("app/pages/03_Engagement_Analytics.py", "3. Engagement Analytics", "⚡", "How often users return and which product features they adopt most."),
    ("app/pages/04_Retention_Analysis.py", "4. Retention Analytics", "🔁", "How many users stay active 1, 7, and 30 days—and 12 weeks—after signup."),
    ("app/pages/05_Subscription_Analytics.py", "5. Subscription & Revenue", "💳", "How free and trial users convert to paid plans and grow recurring revenue."),
    ("app/pages/06_Experiment_Analysis.py", "6. Experiment Analysis", "🧪", "Statistical evaluation of whether the new onboarding flow improves activation."),
    ("app/pages/07_Churn_Analytics.py", "7. Churn & Customer Risk", "🛡️", "Which customers cancelled, who is inactive, and machine-learning risk tiers."),
    ("app/pages/08_Business_Insights.py", "8. Business Insights", "💡", "Plain-English summary of key findings and what the company should do next."),
]

for row_idx in range(0, 8, 2):
    c_left, c_right = st.columns(2)
    for col, (path, label, icon, summary) in zip((c_left, c_right), nav_cards[row_idx : row_idx + 2], strict=True):
        with col, st.container(border=True):
            try:
                st.page_link(path, label=label, icon=icon)
            except st.errors.StreamlitAPIException:
                with contextlib.suppress(st.errors.StreamlitAPIException):
                    st.page_link(path.removeprefix("app/"), label=label, icon=icon)
            st.caption(summary)

st.divider()
st.caption("ProductTrack · SaaS Product & Growth Analytics · Built with Python, DuckDB SQL, Statsmodels, Scikit-learn, Plotly & Streamlit")
