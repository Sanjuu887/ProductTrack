"""Cohort and D1/D7/D30 retention analysis."""

from __future__ import annotations

import pandas as pd

from src.utils.formatting import safe_rate


def build_cohort_heatmap(cohort_df: pd.DataFrame) -> pd.DataFrame:
    """Pivot mart_cohort_retention into a heatmap matrix (cohort_week x W0..W12).

    Incomplete observation windows remain NaN rather than being filled with 0.
    """
    pivot = cohort_df.pivot_table(
        index="cohort_week",
        columns="weeks_since_signup",
        values="retention_rate",
        aggfunc="first",
    )
    pivot.index = pd.to_datetime(pivot.index).strftime("%Y-%m-%d")
    pivot.columns = [f"W{int(c)}" for c in pivot.columns]
    return pivot.sort_index()


def summarize_retention_curve(cohort_df: pd.DataFrame) -> pd.DataFrame:
    """Compute weighted average retention curve across all mature cohorts per week offset."""
    grouped = (
        cohort_df.groupby("weeks_since_signup", as_index=False)
        .agg(
            mature_cohorts=("cohort_week", "count"),
            total_cohort_users=("cohort_size", "sum"),
            total_active_users=("active_users", "sum"),
        )
        .sort_values("weeks_since_signup")
    )
    grouped["weighted_retention_rate"] = grouped.apply(
        lambda r: safe_rate(r["total_active_users"], r["total_cohort_users"]), axis=1
    )
    return grouped


def summarize_d1_d7_d30(d_df: pd.DataFrame) -> dict[str, float]:
    """Compute aggregate D1, D7, and D30 retention using strictly eligible users."""
    d1_rate = safe_rate(d_df["retained_d1_users"].sum(), d_df["eligible_d1_users"].sum())
    d7_rate = safe_rate(d_df["retained_d7_users"].sum(), d_df["eligible_d7_users"].sum())
    d30_rate = safe_rate(d_df["retained_d30_users"].sum(), d_df["eligible_d30_users"].sum())
    return {
        "d1_retention_rate": round(d1_rate, 4),
        "d7_retention_rate": round(d7_rate, 4),
        "d30_retention_rate": round(d30_rate, 4),
        "eligible_d1_users": int(d_df["eligible_d1_users"].sum()),
        "eligible_d7_users": int(d_df["eligible_d7_users"].sum()),
        "eligible_d30_users": int(d_df["eligible_d30_users"].sum()),
    }
