"""Project-wide paths, constants, and configuration."""

from __future__ import annotations

from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
SAMPLE_DIR = DATA_DIR / "sample"
DEPLOY_DIR = DATA_DIR / "deploy"
SQL_DIR = ROOT_DIR / "sql"
REPORTS_DIR = ROOT_DIR / "reports"
SCREENSHOTS_DIR = ROOT_DIR / "screenshots"

SEED = 42
DEFAULT_NUM_USERS = 100_000
START_DATE = "2024-01-01"
END_DATE = "2025-06-30"

FUNNEL_STAGES = [
    "signup",
    "email_verified",
    "first_login",
    "workspace_created",
    "invite_sent",
    "first_project",
    "first_core_feature",
]

CORE_FEATURES = [
    "dashboard_viewed",
    "feature_used",
    "report_exported",
    "automation_run",
    "integration_connected",
    "settings_changed",
    "page_view",
]

MRR_BY_TIER = {
    "free": 0.0,
    "trial": 0.0,
    "pro": 29.0,
    "enterprise": 199.0,
}

COMPANY_SIZES = ["startup", "smb", "mid-market", "enterprise"]
INDUSTRIES = [
    "Technology",
    "Healthcare",
    "Finance",
    "Education",
    "Retail",
    "Manufacturing",
    "Media",
    "Professional Services",
]
CHANNELS = ["organic", "paid_search", "referral", "partner"]
COUNTRIES = ["US", "UK", "CA", "DE", "IN", "AU", "FR", "Other"]
DEVICES = ["desktop", "mobile", "tablet"]
