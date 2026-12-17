"""Formatting and safe numeric helpers."""

from __future__ import annotations

import pandas as pd


def safe_rate(numerator: int | float, denominator: int | float) -> float:
    """Compute numerator / denominator, returning 0.0 when denominator is 0 or falsy."""
    return float(numerator / denominator) if denominator else 0.0


def format_pct(value: float, decimals: int = 1) -> str:
    """Format a proportion (0..1) as a percentage string."""
    return f"{value * 100:.{decimals}f}%"


def format_currency(value: float, decimals: int = 0) -> str:
    """Format a dollar amount with thousands separators."""
    return f"${value:,.{decimals}f}"


def format_compact_number(value: int | float) -> str:
    """Format large counts into compact strings (e.g., 1.45M, 42.3K)."""
    abs_val = abs(value)
    if abs_val >= 1_000_000:
        return f"{value / 1_000_000:.2f}M"
    if abs_val >= 1_000:
        return f"{value / 1_000:.1f}K"
    return f"{value:,.0f}"


def compute_rolling_avg(series: pd.Series, window: int = 7) -> pd.Series:
    """Return a rolling average with min_periods=1."""
    return series.rolling(window, min_periods=1).mean()
