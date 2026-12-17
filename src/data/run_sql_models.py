"""Execute DuckDB staging views and analytical mart tables.

Reads raw Parquet files from data/raw/, executes staging and mart SQL files,
and exports materialized marts to data/processed/.
"""

from __future__ import annotations

import time
from pathlib import Path

import duckdb

from src.utils.config import PROCESSED_DIR, RAW_DIR, SQL_DIR

RAW_TABLES = {
    "raw_dim_users": "dim_users.parquet",
    "raw_fact_events": "fact_events.parquet",
    "raw_fact_subscriptions": "fact_subscriptions.parquet",
    "raw_fact_experiments": "fact_experiments.parquet",
}

STAGING_ORDER = [
    "stg_users",
    "stg_events",
    "stg_subscriptions",
    "stg_experiments",
]

MART_ORDER = [
    "mart_funnel",
    "mart_cohort_retention",
    "mart_d1_d7_d30_retention",
    "mart_engagement_daily",
    "mart_feature_adoption",
    "mart_product_growth_daily",
    "mart_experiment_results",
    "mart_revenue_monthly",
]


def build_duckdb_connection(raw_dir: Path = RAW_DIR, sql_dir: Path = SQL_DIR) -> duckdb.DuckDBPyConnection:
    """Create an in-memory DuckDB connection with raw tables, staging views, and marts."""
    con = duckdb.connect(":memory:")

    for table_name, filename in RAW_TABLES.items():
        path = raw_dir / filename
        if not path.exists():
            raise FileNotFoundError(f"Missing raw data: {path}. Run `python -m src.data.generator` first.")
        posix_path = path.as_posix()
        con.execute(f"CREATE OR REPLACE TABLE {table_name} AS SELECT * FROM read_parquet('{posix_path}')")

    for name in STAGING_ORDER:
        sql = (sql_dir / "staging" / f"{name}.sql").read_text(encoding="utf-8")
        con.execute(sql)

    for name in MART_ORDER:
        sql = (sql_dir / "marts" / f"{name}.sql").read_text(encoding="utf-8")
        con.execute(sql)

    return con


def export_marts(
    raw_dir: Path = RAW_DIR,
    processed_dir: Path = PROCESSED_DIR,
    sql_dir: Path = SQL_DIR,
) -> dict[str, int]:
    """Run all staging + mart SQL models and export marts to Parquet."""
    t0 = time.perf_counter()
    processed_dir.mkdir(parents=True, exist_ok=True)
    con = build_duckdb_connection(raw_dir=raw_dir, sql_dir=sql_dir)
    row_counts: dict[str, int] = {}

    try:
        for mart in MART_ORDER:
            out_path = processed_dir / f"{mart}.parquet"
            con.execute(f"COPY {mart} TO '{out_path.as_posix()}' (FORMAT PARQUET)")
            count = int(con.execute(f"SELECT COUNT(*) FROM {mart}").fetchone()[0])
            row_counts[mart] = count
            print(f"  Exported {mart}: {count:,} rows")
    finally:
        con.close()

    print(f"SQL models built and exported in {time.perf_counter() - t0:.2f}s -> {processed_dir}")
    return row_counts


def main() -> None:
    print("Building ProductTrack DuckDB SQL models...")
    export_marts()


if __name__ == "__main__":
    main()
