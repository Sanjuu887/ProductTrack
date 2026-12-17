"""Activation and onboarding funnel analysis."""

from __future__ import annotations

import pandas as pd

FUNNEL_COLUMNS = [
    ("signup", "Signup", "signup_users"),
    ("email_verified", "Email Verified", "verified_users"),
    ("first_login", "First Login", "login_users"),
    ("workspace_created", "Workspace Created", "workspace_users"),
    ("invite_sent", "Invite Sent", "invite_users"),
    ("first_project", "First Project", "project_users"),
    ("first_core_feature", "First Core Feature", "core_feature_users"),
    ("paid", "Paid Conversion", "paid_users"),
]


def analyze_funnel(
    funnel_df: pd.DataFrame,
    segment_type: str = "overall",
    segment_value: str = "all",
) -> pd.DataFrame:
    """Extract an 8-step conversion funnel table for a specific segment slice.

    Works on mart_funnel.parquet and returns one row per funnel stage with
    user counts, cumulative conversion rate, step-to-step conversion rate,
    drop-off rate, and users dropped at that transition.
    """
    subset = funnel_df[
        (funnel_df["segment_type"] == segment_type)
        & (funnel_df["segment_value"] == segment_value)
    ]
    if subset.empty:
        raise ValueError(f"No funnel slice found for segment_type={segment_type!r}, segment_value={segment_value!r}")

    row = subset.iloc[0]
    total_users = int(row["total_users"])

    rows = []
    for i, (step_key, step_label, col) in enumerate(FUNNEL_COLUMNS):
        users = int(row[col])
        prev_users = int(row[FUNNEL_COLUMNS[i - 1][2]]) if i > 0 else users
        step_rate = users / prev_users if prev_users > 0 else 0.0
        drop_off_rate = 1.0 - step_rate if i > 0 else 0.0
        dropped_users = (prev_users - users) if i > 0 else 0
        rows.append(
            {
                "step_order": i + 1,
                "step": step_key,
                "step_label": step_label,
                "users": users,
                "overall_conversion_rate": users / total_users if total_users > 0 else 0.0,
                "step_conversion_rate": step_rate,
                "drop_off_rate": drop_off_rate,
                "dropped_users": dropped_users,
            }
        )

    return pd.DataFrame(rows)


def get_funnel_segment_comparison(
    funnel_df: pd.DataFrame,
    segment_type: str = "acquisition_channel",
) -> pd.DataFrame:
    """Return segment-level comparison of activation, core feature, paid conversion, and TTA."""
    df = funnel_df[funnel_df["segment_type"] == segment_type].copy()
    return df.sort_values("overall_paid_conversion_rate", ascending=False).reset_index(drop=True)
