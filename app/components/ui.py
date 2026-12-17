"""Shared UI styling, layout helpers, and synthetic data banner for ProductTrack."""

from __future__ import annotations

import contextlib

import streamlit as st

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

PLOTLY_LAYOUT_DEFAULTS = dict(
    font=dict(family="Inter, -apple-system, BlinkMacSystemFont, sans-serif", size=12, color="#0F172A"),
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(255,255,255,0.9)",
    margin=dict(l=20, r=20, t=36, b=24),
    hovermode="x unified",
)


def init_page(page_title: str, page_icon: str = "📊") -> None:
    """Configure page layout safely for both standalone and st.navigation execution."""
    with contextlib.suppress(st.errors.StreamlitAPIException):
        st.set_page_config(page_title=page_title, page_icon=page_icon, layout="wide")


def apply_custom_css() -> None:
    """Inject clean SaaS dashboard CSS for metric cards, spacing, and headers."""
    st.markdown(
        """
        <style>
        .block-container {
            padding-top: 1.5rem;
            padding-bottom: 2.5rem;
            max-width: 1380px;
        }
        [data-testid="stMetric"] {
            background-color: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 10px;
            padding: 14px 16px;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
        }
        [data-testid="stMetricLabel"] {
            font-size: 0.82rem;
            color: #475569;
            font-weight: 600;
        }
        [data-testid="stMetricValue"] {
            font-size: 1.55rem;
            color: #0F172A;
            font-weight: 700;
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
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_page_header(title: str, subtitle: str) -> None:
    """Render consistent page title, subtitle, and synthetic data disclosure."""
    apply_custom_css()
    st.title(title)
    st.caption(subtitle)
    st.markdown(
        '<div class="pt-banner"><strong>Synthetic Data Notice:</strong> ProductTrack metrics are computed from a deterministic synthetic B2B SaaS dataset (100,000 accounts, 1.46M+ events, Jan 2024 – Jun 2025, <code>SEED=42</code>) modeled for portfolio analytics.</div>',
        unsafe_allow_html=True,
    )


def style_plotly(fig, height: int = 380, **kwargs):
    """Apply consistent ProductTrack Plotly layout defaults."""
    layout = {**PLOTLY_LAYOUT_DEFAULTS, "height": height, **kwargs}
    fig.update_layout(**layout)
    fig.update_xaxes(showgrid=False, linecolor="#E2E8F0")
    fig.update_yaxes(gridcolor="#F1F5F9", linecolor="#E2E8F0")
    return fig
