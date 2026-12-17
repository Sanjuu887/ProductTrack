"""Product engagement and feature adoption analysis."""

from __future__ import annotations

import pandas as pd

from src.utils.formatting import safe_rate


def summarize_engagement(daily_df: pd.DataFrame) -> dict[str, float]:
    """Summarize DAU, WAU, MAU, stickiness, and session intensity over the latest 30 days."""
    ordered = daily_df.sort_values("metric_date").reset_index(drop=True)
    if ordered.empty:
        return {}

    latest = ordered.iloc[-1]
    last_30 = ordered.tail(30)
    prev_30 = ordered.iloc[-60:-30] if len(ordered) >= 60 else ordered.head(0)

    avg_dau_30 = float(last_30["dau"].mean())
    prev_dau_30 = float(prev_30["dau"].mean()) if not prev_30.empty else avg_dau_30

    return {
        "latest_date": str(pd.Timestamp(latest["metric_date"]).date()),
        "latest_dau": int(latest["dau"]),
        "latest_wau": int(latest["wau"]),
        "latest_mau": int(latest["mau"]),
        "latest_stickiness": float(latest["dau_mau_ratio"]),
        "avg_dau_30d": round(avg_dau_30, 1),
        "dau_30d_growth": safe_rate(avg_dau_30 - prev_dau_30, prev_dau_30),
        "avg_stickiness_30d": float(last_30["dau_mau_ratio"].mean()),
        "avg_events_per_dau_30d": float(last_30["events_per_dau"].mean()),
        "avg_sessions_per_dau_30d": float(last_30["sessions_per_dau"].mean()),
        "total_events_all_time": int(ordered["daily_events"].sum()),
        "total_sessions_all_time": int(ordered["daily_sessions"].sum()),
    }


def analyze_feature_adoption(adoption_df: pd.DataFrame, plan_tier: str = "overall") -> pd.DataFrame:
    """Filter and sort feature adoption metrics for a given plan tier."""
    df = adoption_df[adoption_df["plan_tier"] == plan_tier].copy()
    return df.sort_values("adoption_rate", ascending=False).reset_index(drop=True)
