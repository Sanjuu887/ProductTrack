"""Cached Parquet data loaders for the ProductTrack Streamlit dashboard.

Reads precomputed analytical marts from data/processed/ (or falls back to
data/deploy/ for lightweight cloud deployments where raw data is omitted).
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

from src.utils.config import DEPLOY_DIR, PROCESSED_DIR


def _resolve_mart(filename: str) -> Path:
    processed_path = PROCESSED_DIR / filename
    if processed_path.exists():
        return processed_path
    deploy_path = DEPLOY_DIR / filename
    if deploy_path.exists():
        return deploy_path
    raise FileNotFoundError(
        f"Could not find {filename} in {PROCESSED_DIR} or {DEPLOY_DIR}. "
        "Run `python -m src.run_pipeline` to build analytical marts."
    )


@st.cache_data(show_spinner=False)
def load_mart(name: str) -> pd.DataFrame:
    """Load a processed mart Parquet table with automatic date parsing."""
    path = _resolve_mart(f"{name}.parquet")
    df = pd.read_parquet(path)
    for col in df.columns:
        if col.endswith("_date") or col in ("metric_month", "cohort_week"):
            df[col] = pd.to_datetime(df[col])
    return df


@st.cache_data(show_spinner=False)
def load_all_dashboard_data() -> dict[str, pd.DataFrame]:
    """Load all dashboard marts once per session cache."""
    mart_names = [
        "mart_funnel",
        "mart_cohort_retention",
        "mart_d1_d7_d30_retention",
        "mart_engagement_daily",
        "mart_feature_adoption",
        "mart_product_growth_daily",
        "mart_experiment_results",
        "mart_revenue_monthly",
        "mart_churn_scores",
        "mart_churn_model_metrics",
        "mart_churn_feature_importance",
        "mart_customer_segments",
        "mart_segmentation_k_eval",
        "mart_segmentation_by_size",
    ]
    return {name: load_mart(name) for name in mart_names}
