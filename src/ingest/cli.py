"""
Command-line entry for ingest jobs.

You run this from the terminal (or Cloud Run). Today it is a scaffold:
it loads config and prints what it *would* do. Real API download comes next.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from ingest.config import load_config


def main(argv: list[str] | None = None) -> int:
    """Parse CLI args, load YAML config, dispatch to a subcommand. Returns exit code."""
    # --- build the command-line interface ---
    parser = argparse.ArgumentParser(
        prog="imbuto-ingest",
        description="Imbuto data ingest (Energy-Charts, Eurostat)",
    )
    parser.add_argument(
        "--config",
        default="config/sources.yaml",
        help="Path to sources config YAML",
    )
    # Subcommands: pick one source family per run
    sub = parser.add_subparsers(dest="command", required=True)

    # Wholesale day-ahead prices (Germany bidding zone DE-LU)
    p_ec = sub.add_parser("energy-charts", help="Ingest DE-LU day-ahead prices")
    p_ec.add_argument("--start", help="Start date YYYY-MM-DD")
    p_ec.add_argument("--end", help="End date YYYY-MM-DD")
    p_ec.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate config / plan only (scaffold)",
    )

    # Household prices + energy-poverty indicators
    p_eu = sub.add_parser("eurostat", help="Ingest Eurostat affordability datasets")
    p_eu.add_argument(
        "--dataset",
        choices=["nrg_pc_204", "ilc_mdes01", "ilc_mdes07", "all"],
        default="all",
    )
    p_eu.add_argument("--dry-run", action="store_true")

    args = parser.parse_args(argv)
    # Read allowlist + source settings from YAML (typed via Pydantic)
    cfg = load_config(Path(args.config))

    if args.command == "energy-charts":
        # Scaffold: show plan only — no HTTP yet
        print(
            f"[scaffold] energy-charts bzn={cfg.energy_charts.bidding_zone} "
            f"start={args.start} end={args.end} dry_run={args.dry_run}"
        )
        print(f"[scaffold] countries={cfg.allowlist.countries} markets={cfg.allowlist.markets}")
        return 0

    if args.command == "eurostat":
        codes = [
            cfg.eurostat.datasets["household_prices"].code,
            cfg.eurostat.datasets["inability_keep_warm"].code,
            cfg.eurostat.datasets["utility_arrears"].code,
        ]
        print(f"[scaffold] eurostat dataset={args.dataset} codes={codes} dry_run={args.dry_run}")
        print(f"[scaffold] geo allowlist={cfg.allowlist.countries}")
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
