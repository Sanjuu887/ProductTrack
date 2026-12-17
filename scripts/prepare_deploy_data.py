"""Prepare lightweight deployment-ready analytical marts in data/deploy/.

Copies materialized processed Parquet marts (<2 MB total) to data/deploy/
so cloud deployments (e.g., Streamlit Community Cloud) run instantaneously
without needing to regenerate or commit the 1.46M-row raw events table.
"""

from __future__ import annotations

import shutil
from pathlib import Path

from src.utils.config import DEPLOY_DIR, PROCESSED_DIR


def prepare_deploy_marts(processed_dir: Path = PROCESSED_DIR, deploy_dir: Path = DEPLOY_DIR) -> list[Path]:
    """Copy processed Parquet marts to data/deploy/ and report total footprint."""
    if not processed_dir.exists():
        raise FileNotFoundError(f"Processed directory not found: {processed_dir}. Run `python -m src.run_pipeline` first.")

    deploy_dir.mkdir(parents=True, exist_ok=True)
    copied: list[Path] = []
    total_bytes = 0

    for src_file in sorted(processed_dir.glob("*.parquet")):
        dst_file = deploy_dir / src_file.name
        shutil.copy2(src_file, dst_file)
        total_bytes += dst_file.stat().st_size
        copied.append(dst_file)

    print(f"Copied {len(copied)} marts ({total_bytes / 1024:.1f} KB total) -> {deploy_dir}")
    return copied


if __name__ == "__main__":
    prepare_deploy_marts()
