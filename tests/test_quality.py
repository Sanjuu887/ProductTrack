"""Tests for data quality validation and edge-case/invalid-data detection."""

from __future__ import annotations

import pandas as pd
import pytest

from src.data.generator import generate_all
from src.data.quality import run_quality_checks, write_quality_report


@pytest.fixture
def clean_tables(tmp_path):
    return generate_all(
        num_users=150,
        seed=42,
        raw_dir=tmp_path / "raw",
        sample_dir=tmp_path / "sample",
    )


def test_clean_data_passes_all_checks(clean_tables, tmp_path):
    report = run_quality_checks(clean_tables)
    assert report["summary"]["failed"] == 0
    out_md = write_quality_report(report, tmp_path / "DATA_QUALITY_REPORT.md")
    assert out_md.exists()
    assert "HEALTHY" in out_md.read_text(encoding="utf-8")


def test_detects_missing_mandatory_values(clean_tables):
    tables = {k: v.copy() for k, v in clean_tables.items()}
    tables["dim_users"].loc[0, "acquisition_channel"] = None
    report = run_quality_checks(tables)
    dq02 = next(c for c in report["checks"] if c.check_id == "DQ-02")
    assert dq02.status == "FAIL"


def test_detects_duplicate_ids_and_orphans(clean_tables):
    tables = {k: v.copy() for k, v in clean_tables.items()}
    dup_row = tables["dim_users"].iloc[[0]].copy()
    tables["dim_users"] = pd.concat([tables["dim_users"], dup_row], ignore_index=True)

    orphan_ev = tables["fact_events"].iloc[[0]].copy()
    orphan_ev["event_id"] = "e_orphan_999"
    orphan_ev["user_id"] = "u_missing_999"
    tables["fact_events"] = pd.concat([tables["fact_events"], orphan_ev], ignore_index=True)

    report = run_quality_checks(tables)
    by_id = {c.check_id: c for c in report["checks"]}
    assert by_id["DQ-03"].status == "FAIL"
    assert by_id["DQ-05"].status == "FAIL"


def test_detects_invalid_event_name_and_pre_signup_timestamp(clean_tables):
    tables = {k: v.copy() for k, v in clean_tables.items()}
    tables["fact_events"].loc[0, "event_name"] = "bogus_event_xyz"
    tables["fact_events"].loc[1, "event_ts"] = pd.Timestamp("2020-01-01")
    report = run_quality_checks(tables)
    by_id = {c.check_id: c for c in report["checks"]}
    assert by_id["DQ-04"].status == "FAIL"
    assert by_id["DQ-06"].status == "FAIL"
