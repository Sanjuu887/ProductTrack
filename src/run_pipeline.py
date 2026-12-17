"""End-to-end pipeline runner: generate -> quality -> SQL marts -> ML -> segmentation."""

from __future__ import annotations

import time

from src.data.generator import generate_all
from src.data.quality import load_raw_tables, run_quality_checks, write_quality_report
from src.data.run_sql_models import export_marts
from src.machine_learning.churn import train_and_score_churn
from src.machine_learning.segmentation import run_customer_segmentation


def run_full_pipeline() -> None:
    t0 = time.perf_counter()
    print("=" * 64)
    print("ProductTrack — Full Analytics Pipeline Execution")
    print("=" * 64)

    print("\n[1/5] Generating synthetic SaaS dataset...")
    generate_all()

    print("\n[2/5] Running data quality checks...")
    tables = load_raw_tables()
    dq = run_quality_checks(tables)
    write_quality_report(dq)
    s = dq["summary"]
    print(f"  Quality summary: {s['passed']} PASS, {s['warned']} WARN, {s['failed']} FAIL")
    if s["failed"] > 0:
        raise RuntimeError("Data quality gate failed!")

    print("\n[3/5] Running DuckDB SQL staging views and analytical marts...")
    export_marts()

    print("\n[4/5] Training & evaluating time-aware churn prediction models...")
    train_and_score_churn()

    print("\n[5/5] Running RFM & behavioral K-Means customer segmentation...")
    run_customer_segmentation()

    print(f"\nFull ProductTrack pipeline completed successfully in {time.perf_counter() - t0:.2f}s")


if __name__ == "__main__":
    run_full_pipeline()
