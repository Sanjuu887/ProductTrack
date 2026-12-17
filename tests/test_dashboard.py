"""Automated Streamlit dashboard tests using streamlit.testing.v1.AppTest."""

from __future__ import annotations

import pytest
from streamlit.testing.v1 import AppTest

from src.utils.config import DEPLOY_DIR, PROCESSED_DIR, ROOT_DIR


@pytest.fixture(scope="module", autouse=True)
def _require_marts():
    has_processed = (PROCESSED_DIR / "mart_funnel.parquet").exists()
    has_deploy = (DEPLOY_DIR / "mart_funnel.parquet").exists()
    if not (has_processed or has_deploy):
        pytest.skip("Analytical marts not found in data/processed or data/deploy.")


def test_root_entrypoint_renders_home_and_navigates():
    at = AppTest.from_file(str(ROOT_DIR / "app.py"), default_timeout=30)
    at.run()
    assert not at.exception, f"app.py failed: {at.exception}"
    assert len(at.metric) == 5

    # Navigate to Executive Overview via st.navigation
    at.switch_page("app/pages/01_Executive_Overview.py").run()
    assert not at.exception
    assert len(at.metric) == 8


@pytest.mark.parametrize(
    "page_path",
    ["app/Home.py"] + sorted(p.relative_to(ROOT_DIR).as_posix() for p in (ROOT_DIR / "app/pages").glob("*.py")),
)
def test_all_dashboard_pages_render_without_exception(page_path):
    at = AppTest.from_file(str(ROOT_DIR / page_path), default_timeout=30)
    at.run()
    assert not at.exception, f"{page_path} failed: {at.exception}"


def test_funnel_page_interactive_filter():
    at = AppTest.from_file(str(ROOT_DIR / "app/pages/02_Activation_Analysis.py"), default_timeout=30)
    at.run()
    initial_signups = at.metric[0].value
    assert initial_signups == "100,000"

    at.selectbox[0].select("Acquisition Channel").run()
    assert not at.exception
    assert at.metric[0].value != "100,000"


def test_engagement_page_interactive_filter():
    at = AppTest.from_file(str(ROOT_DIR / "app/pages/03_Engagement_Analytics.py"), default_timeout=30)
    at.run()
    assert not at.exception
    at.selectbox[0].select("Enterprise Plan ($199/mo)").run()
    assert not at.exception
    assert len(at.metric) == 5


def test_experiment_page_interactive_controls():
    at = AppTest.from_file(str(ROOT_DIR / "app/pages/06_Experiment_Analysis.py"), default_timeout=30)
    at.run()
    assert not at.exception
    at.selectbox[1].select("Customer Referral").run()
    assert not at.exception
    assert len(at.metric) == 5


def test_churn_page_interactive_filters():
    at = AppTest.from_file(str(ROOT_DIR / "app/pages/07_Churn_Analytics.py"), default_timeout=30)
    at.run()
    assert not at.exception
    initial_active = at.metric[0].value
    at.selectbox[0].select("Enterprise Plan ($199/mo)").run()
    assert not at.exception
    assert at.metric[0].value != initial_active
