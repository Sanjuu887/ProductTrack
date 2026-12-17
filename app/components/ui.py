"""Shared UI styling, plain-English terminology, and layout helpers for ProductTrack."""

from __future__ import annotations

import contextlib

import streamlit as st

PRODUCT_NAME = "ProductTrack"
PRODUCT_SUBTITLE = "SaaS Product & Growth Analytics"
PRODUCT_TAGLINE = "Understand User Behaviour. Discover Growth Opportunities. Make Better Product Decisions."
LIVE_APP_URL = "https://trackerrr.streamlit.app/"

PALETTE = {
    "primary": "#2563EB",
    "secondary": "#0EA5E9",
    "success": "#10B981",
    "warning": "#F59E0B",
    "danger": "#EF4444",
    "purple": "#7C3AED",
    "slate": "#64748B",
    "dark": "#0F172A",
}

CHANNEL_LABELS = {
    "all": "All Channels",
    "organic": "Organic Search",
    "paid_search": "Paid Search",
    "referral": "Customer Referral",
    "partner": "Partner Channel",
}

SIZE_LABELS = {
    "all": "All Company Sizes",
    "startup": "Startup",
    "smb": "Small & Medium Business",
    "mid-market": "Mid-Market",
    "enterprise": "Enterprise",
}

PLAN_LABELS = {
    "all": "All Plans",
    "overall": "All Plans",
    "free": "Free Plan",
    "trial": "14-Day Trial",
    "pro": "Pro Plan ($29/mo)",
    "enterprise": "Enterprise Plan ($199/mo)",
}

FEATURE_LABELS = {
    "dashboard_viewed": "Dashboard Viewed",
    "feature_used": "Core Feature Used",
    "report_exported": "Report Exported",
    "automation_run": "Workflow Automation Run",
    "integration_connected": "Integration Connected",
    "settings_changed": "Settings Customized",
    "page_view": "General Page View",
}

RISK_LABELS = {
    "low": "Low Risk",
    "medium": "Medium Risk",
    "high": "High Risk",
}

METRIC_GLOSSARY = {
    "activation_rate": "Percentage of new signups who create a workspace and start using the product.",
    "dau": "Daily Active Users: unique accounts that use the product on a given day.",
    "wau": "Weekly Active Users: unique accounts active within the past 7 days.",
    "mau": "Monthly Active Users: unique accounts active within the past 30 days.",
    "stickiness": "Daily User Engagement (DAU / MAU): shows how frequently monthly users return each day.",
    "d1_retention": "1-Day User Retention: share of eligible users who return 1 day after signing up.",
    "d7_retention": "7-Day User Retention: share of eligible users who return 7 days after signing up.",
    "d30_retention": "30-Day User Retention: share of eligible users who return 30 days after signing up.",
    "mrr": "Monthly Recurring Revenue: predictable monthly subscription revenue from active paid plans.",
    "arr": "Annual Recurring Revenue: annualized run-rate of current Monthly Recurring Revenue (MRR × 12).",
    "arpu": "Average Revenue Per Paying User: Monthly Recurring Revenue divided by active paying customers.",
    "paid_conversion": "Percentage of registered accounts that upgrade to a paid Pro or Enterprise plan.",
    "churn_rate": "Percentage of paying customers who cancel their subscription.",
}

PLOTLY_LAYOUT_DEFAULTS = dict(
    font=dict(family="Inter, -apple-system, BlinkMacSystemFont, sans-serif", size=12, color="#0F172A"),
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="#FFFFFF",
    margin=dict(l=24, r=24, t=48, b=32),
    hovermode="x unified",
)


def init_page(page_title: str, page_icon: str = "📊") -> None:
    """Configure page layout safely for both standalone and st.navigation execution."""
    with contextlib.suppress(st.errors.StreamlitAPIException):
        st.set_page_config(page_title=page_title, page_icon=page_icon, layout="wide")


def apply_custom_css() -> None:
    """Inject clean SaaS dashboard CSS for cards, typography, guides, and spacing."""
    st.markdown(
        """
        <style>
        .block-container {
            padding-top: 1.4rem;
            padding-bottom: 2.5rem;
            max-width: 1360px;
        }
        [data-testid="stMetric"] {
            background-color: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 10px;
            padding: 14px 16px;
            min-height: 112px;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
        }
        [data-testid="stMetricLabel"],
        [data-testid="stMetricLabel"] > div,
        [data-testid="stMetricLabel"] p {
            font-size: 0.82rem !important;
            color: #334155 !important;
            font-weight: 600 !important;
            white-space: normal !important;
            overflow: visible !important;
            text-overflow: unset !important;
            line-height: 1.28 !important;
        }
        [data-testid="stMetricValue"],
        [data-testid="stMetricValue"] > div {
            font-size: 1.45rem !important;
            color: #0F172A !important;
            font-weight: 700 !important;
            white-space: normal !important;
            overflow: visible !important;
            text-overflow: unset !important;
        }
        .pt-banner {
            background: linear-gradient(90deg, #EFF6FF 0%, #F8FAFC 100%);
            border-left: 4px solid #2563EB;
            border-radius: 6px;
            padding: 10px 14px;
            margin-bottom: 1rem;
            font-size: 0.88rem;
            color: #1E293B;
        }
        .pt-guide-card {
            background-color: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 10px;
            padding: 14px 16px;
            min-height: 122px;
            height: 100%;
        }
        .pt-guide-title {
            font-size: 0.78rem;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            color: #2563EB;
            font-weight: 700;
            margin-bottom: 6px;
        }
        .pt-guide-body {
            font-size: 0.90rem;
            color: #334155;
            line-height: 1.45;
        }
        .pt-hero {
            background: linear-gradient(135deg, #EFF6FF 0%, #FFFFFF 65%, #F0FDF4 100%);
            border: 1px solid #DBEAFE;
            border-radius: 14px;
            padding: 24px 28px;
            margin-bottom: 1.25rem;
        }
        .pt-hero h1 {
            margin: 0 0 0.25rem 0;
            font-size: 2.1rem;
            color: #0F172A;
        }
        .pt-tagline {
            font-size: 1.05rem;
            font-weight: 600;
            color: #1D4ED8;
            margin-bottom: 0.65rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_page_header(title: str, subtitle: str, show_home_link: bool = True) -> None:
    """Render consistent page title, subtitle, synthetic data disclosure, and Home link."""
    apply_custom_css()
    if show_home_link:
        with st.sidebar, contextlib.suppress(st.errors.StreamlitAPIException):
            st.page_link("app/Home.py", label="Back to Home", icon="🏠")
            st.divider()

    st.title(title)
    st.caption(subtitle)
    st.markdown(
        '<div class="pt-banner"><strong>Synthetic Data Notice:</strong> ProductTrack uses a simulated B2B SaaS dataset (100,000 accounts, 1.46M+ events, Jan 2024 – Jun 2025) created for analytics and portfolio demonstration—not real customer records.</div>',
        unsafe_allow_html=True,
    )


def render_page_guide(measuring: str, why_it_matters: str, takeaway: str) -> None:
    """Render the 3-question beginner-friendly orientation cards on each analytical page."""
    c1, c2, c3 = st.columns(3)
    cards = [
        ("1. What Are We Measuring?", measuring),
        ("2. Why Does It Matter?", why_it_matters),
        ("3. What Does the Result Tell Us?", takeaway),
    ]
    for col, (heading, body) in zip((c1, c2, c3), cards, strict=True):
        with col:
            st.markdown(
                f'<div class="pt-guide-card"><div class="pt-guide-title">{heading}</div><div class="pt-guide-body">{body}</div></div>',
                unsafe_allow_html=True,
            )
    st.write("")


def humanize_segment(value: str, kind: str | None = None) -> str:
    """Convert raw channel/size/plan codes into readable labels."""
    kind_map = {
        "channel": CHANNEL_LABELS,
        "acquisition_channel": CHANNEL_LABELS,
        "size": SIZE_LABELS,
        "company_size": SIZE_LABELS,
        "plan": PLAN_LABELS,
        "plan_tier": PLAN_LABELS,
        "signup_plan": PLAN_LABELS,
        "feature": FEATURE_LABELS,
        "risk": RISK_LABELS,
    }
    if kind and kind in kind_map and value in kind_map[kind]:
        return kind_map[kind][value]
    for mapping in (CHANNEL_LABELS, SIZE_LABELS, PLAN_LABELS, FEATURE_LABELS, RISK_LABELS):
        if value in mapping:
            return mapping[value]
    return value.replace("_", " ").title()


def style_plotly(fig, title: str | None = None, height: int = 380, **kwargs):
    """Apply consistent ProductTrack Plotly styling, title, and readable axes."""
    layout = {**PLOTLY_LAYOUT_DEFAULTS, "height": height, **kwargs}
    if title:
        layout["title"] = dict(text=title, font=dict(size=15, color="#0F172A"), x=0, xanchor="left")
    fig.update_layout(**layout)
    fig.update_xaxes(showgrid=False, linecolor="#CBD5E1", title_font=dict(size=12, color="#334155"))
    fig.update_yaxes(gridcolor="#F1F5F9", linecolor="#CBD5E1", title_font=dict(size=12, color="#334155"))
    return fig
