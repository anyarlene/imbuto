"""
Cloud / batch pipeline: ingest → local temp bronze → GCS + BigQuery raw.

Used by the Cloud Run Job so production does not depend on a local `data/` folder.
"""

from __future__ import annotations

import os
from pathlib import Path

from ingest.cloud_sync import sync_bronze_to_gcp
from ingest.config import load_config
from ingest.jobs.energy_charts import default_date_window, run_energy_charts_ingest
from ingest.jobs.eurostat import run_eurostat_ingest


def run_pipeline(
    *,
    mode: str = "all",
    config_path: Path = Path("config/sources.yaml"),
    work_root: Path | None = None,
) -> None:
    """
    Run selected ingest jobs, then sync bronze to GCS/BigQuery.

    mode: "wholesale" | "eurostat" | "all"
    work_root: folder that will contain bronze/ (default /tmp/imbuto-data in cloud)
    """
    cfg = load_config(config_path)
    root = work_root or Path(os.environ.get("IMBUTO_WORK_ROOT", "/tmp/imbuto-data"))
    root.mkdir(parents=True, exist_ok=True)

    print(f"pipeline: mode={mode} work_root={root}")

    if mode in ("wholesale", "all"):
        start, end = default_date_window()
        run_energy_charts_ingest(
            cfg,
            start=start,
            end=end,
            bronze_root=root,
            dry_run=False,
        )

    if mode in ("eurostat", "all"):
        run_eurostat_ingest(
            cfg,
            dataset_selection="all",
            bronze_root=root,
            dry_run=False,
        )

    # Always push whatever we wrote under work_root/bronze to GCP
    sync_bronze_to_gcp(
        project_id=os.environ.get("GCP_PROJECT_ID"),
        dataset_id=os.environ.get("BQ_RAW_DATASET"),
        bucket_name=os.environ.get("GCS_BRONZE_BUCKET"),
        local_data_root=root,
    )
    print("pipeline: complete")
