"""Subscription conversion, MRR, and ARPU analysis."""

from __future__ import annotations

import pandas as pd

from src.utils.formatting import safe_rate


def summarize_revenue(monthly_df: pd.DataFrame) -> dict[str, float]:
    """Summarize latest ending MRR, ARPU, MoM MRR growth, and cumulative conversions."""
    ordered = monthly_df.sort_values("metric_month").reset_index(drop=True)
    if ordered.empty:
        return {}

    latest = ordered.iloc[-1]
    prev = ordered.iloc[-2] if len(ordered) >= 2 else latest

    total_signups = int(ordered["new_signups"].sum())
    total_paid = int(ordered["new_paid_users"].sum())
    total_churned = int(ordered["churned_users"].sum())

    return {
        "latest_month": str(pd.Timestamp(latest["metric_month"]).date()),
        "ending_mrr": float(latest["ending_mrr"]),
        "arr_run_rate": float(latest["ending_mrr"]) * 12.0,
        "mom_mrr_growth": safe_rate(
            float(latest["ending_mrr"]) - float(prev["ending_mrr"]),
            float(prev["ending_mrr"]),
        ),
        "active_paying_users": int(latest["active_paying_users"]),
        "arpu": float(latest["arpu"]) if pd.notna(latest["arpu"]) else 0.0,
        "net_new_mrr_latest_month": float(latest["net_new_mrr"]),
        "overall_paid_conversion_rate": safe_rate(total_paid, total_signups),
        "cumulative_paid_users": total_paid,
        "cumulative_churned_users": total_churned,
        "cumulative_paid_churn_rate": safe_rate(total_churned, total_paid),
    }
