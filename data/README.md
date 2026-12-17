# ProductTrack Data Directory

> **Synthetic Data Disclaimer:** All datasets in this directory are deterministically generated synthetic B2B SaaS records (`SEED = 42`) created to model product growth analytics without exposing real customer data.

## Subdirectories

| Folder | Tracked in Git? | Purpose |
|---|---|---|
| `data/raw/` | No (gitignored) | Full generated Parquet tables (`100,000` users, `1,459,403` events). Regenerate via `python -m src.data.generator`. |
| `data/processed/` | No (gitignored) | DuckDB analytical marts & ML scoring Parquet exports. Regenerate via `python -m src.run_pipeline`. |
| `data/deploy/` | Yes (<300 KB) | Lightweight precomputed analytical marts copied by `scripts/prepare_deploy_data.py` for zero-build cloud deployment. |
| `data/sample/` | Yes | First 200 rows of each raw table in CSV format for quick inspection. |

See [reports/DATA_DICTIONARY.md](../reports/DATA_DICTIONARY.md) for complete column definitions and [reports/DATA_QUALITY_REPORT.md](../reports/DATA_QUALITY_REPORT.md) for automated validation results.
