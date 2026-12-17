"""ProductTrack – SaaS Product & Growth Analytics (Root Entry Point)."""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

st.set_page_config(
    page_title="ProductTrack – SaaS Product & Growth Analytics",
    page_icon="📊",
    layout="wide",
)

pages = [
    st.Page("app/Home.py", title="Home", icon="🏠", default=True),
    st.Page("app/pages/01_Executive_Overview.py", title="Executive Overview", icon="📈"),
    st.Page("app/pages/02_Activation_Analysis.py", title="Activation & Onboarding", icon="🚀"),
    st.Page("app/pages/03_Engagement_Analytics.py", title="Engagement Analytics", icon="⚡"),
    st.Page("app/pages/04_Retention_Analysis.py", title="Retention Analytics", icon="🔁"),
    st.Page("app/pages/05_Subscription_Analytics.py", title="Subscription & Revenue", icon="💳"),
    st.Page("app/pages/06_Experiment_Analysis.py", title="Experiment Analysis", icon="🧪"),
    st.Page("app/pages/07_Churn_Analytics.py", title="Churn & Customer Risk", icon="🛡️"),
    st.Page("app/pages/08_Business_Insights.py", title="Business Insights", icon="💡"),
]

pg = st.navigation(pages)
pg.run()
