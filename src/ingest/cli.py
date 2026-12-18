"""
Command-line entry for ingest jobs.

Examples:
  python -m ingest energy-charts --dry-run
  python -m ingest eurostat --dataset all
  python -m ingest sync-gcp --data-root data
"""

from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path

from ingest.cloud_sync import sync_bronze_to_gcp
from ingest.config import load_config
from ingest.jobs.energy_charts import default_date_window, run_energy_charts_ingest
from ingest.jobs.eurostat import run_eurostat_ingest
from ingest.jobs.pipeline import run_pipeline


def _parse_iso_date(value: str) -> date:
    return date.fromisoformat(value)


def main(argv: list[str] | None = None) -> int:
    """Parse CLI args, load YAML config, dispatch to a subcommand. Returns exit code."""
    parser = argparse.ArgumentParser(
        prog="imbuto-ingest",
        description="Imbuto data ingest (Energy-Charts, Eurostat, GCS/BQ sync)",
    )
    parser.add_argument(
        "--config",
        default="config/sources.yaml",
        help="Path to sources config YAML",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # Wholesale day-ahead prices (Germany bidding zone DE-LU)
    p_ec = sub.add_parser("energy-charts", help="Ingest DE-LU day-ahead prices")
    p_ec.add_argument("--start", type=_parse_iso_date, help="Start date YYYY-MM-DD")
    p_ec.add_argument("--end", type=_parse_iso_date, help="End date YYYY-MM-DD")
    p_ec.add_argument(
        "--bronze-root",
        type=Path,
        default=Path("data"),
        help="Local folder for bronze files (default: ./data)",
    )
    p_ec.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the chunk plan only; do not call the API",
    )

    # Household prices + energy-poverty indicators
    p_eu = sub.add_parser("eurostat", help="Ingest Eurostat affordability datasets")
    p_eu.add_argument(
        "--dataset",
        choices=["nrg_pc_204", "ilc_mdes01", "ilc_mdes07", "all"],
        default="all",
        help="Which Eurostat table(s) to fetch (default: all three)",
    )
    p_eu.add_argument(
        "--bronze-root",
        type=Path,
        default=Path("data"),
        help="Local folder for bronze files (default: ./data)",
    )
    p_eu.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the fetch plan only; do not call the API",
    )

    # Upload local bronze → GCS and load into BigQuery raw
    p_sync = sub.add_parser(
        "sync-gcp",
        help="Upload ./data/bronze to GCS and load into BigQuery raw tables",
    )
    p_sync.add_argument(
        "--data-root",
        type=Path,
        default=Path("data"),
        help="Local data root that contains bronze/ (default: ./data)",
    )
    p_sync.add_argument("--project-id", default=None, help="Override GCP_PROJECT_ID")
    p_sync.add_argument("--bucket", default=None, help="Override GCS_BRONZE_BUCKET")
    p_sync.add_argument("--raw-dataset", default=None, help="Override BQ_RAW_DATASET")

    # Full cloud-style pipeline (Cloud Run Job entrypoint)
    p_pipe = sub.add_parser(
        "run-pipeline",
        help="Ingest then sync to GCS/BigQuery (Cloud Run Job)",
    )
    p_pipe.add_argument(
        "--mode",
        choices=["wholesale", "eurostat", "all"],
        default="all",
        help="Which ingest steps to run before sync",
    )
    p_pipe.add_argument(
        "--work-root",
        type=Path,
        default=None,
        help="Temp data root (default: /tmp/imbuto-data or IMBUTO_WORK_ROOT)",
    )

    args = parser.parse_args(argv)

    if args.command == "sync-gcp":
        sync_bronze_to_gcp(
            project_id=args.project_id,
            dataset_id=args.raw_dataset,
            bucket_name=args.bucket,
            local_data_root=args.data_root,
        )
        return 0

    if args.command == "run-pipeline":
        run_pipeline(
            mode=args.mode,
            config_path=Path(args.config),
            work_root=args.work_root,
        )
        return 0

    cfg = load_config(Path(args.config))

    if args.command == "energy-charts":
        if (args.start is None) ^ (args.end is None):
            parser.error("Provide both --start and --end, or neither for the default window")
        if args.start is None:
            start, end = default_date_window()
        else:
            start, end = args.start, args.end
        if end < start:
            parser.error("--end must be on or after --start")

        run_energy_charts_ingest(
            cfg,
            start=start,
            end=end,
            bronze_root=args.bronze_root,
            dry_run=args.dry_run,
        )
        return 0

    if args.command == "eurostat":
        run_eurostat_ingest(
            cfg,
            dataset_selection=args.dataset,
            bronze_root=args.bronze_root,
            dry_run=args.dry_run,
        )
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
