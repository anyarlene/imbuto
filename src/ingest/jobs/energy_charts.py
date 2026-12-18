"""
Run Energy-Charts wholesale ingest into local bronze.

Flow: split date range → call API per chunk → check license → write JSON files.
"""

from __future__ import annotations

import time
from datetime import date, timedelta
from pathlib import Path

import httpx

from ingest.adapters.energy_charts import fetch_price, iter_date_chunks
from ingest.bronze import bronze_relative_path, write_bronze_json
from ingest.config import AppConfig


def default_date_window() -> tuple[date, date]:
    """If the user omits --start/--end: last 7 complete days ending yesterday."""
    end = date.today() - timedelta(days=1)
    start = end - timedelta(days=6)
    return start, end


def run_energy_charts_ingest(
    cfg: AppConfig,
    *,
    start: date,
    end: date,
    bronze_root: Path,
    dry_run: bool = False,
) -> list[Path]:
    """
    Ingest DE-LU day-ahead prices for [start, end] into bronze_root.

    Returns paths of files written (empty when dry_run=True).
    """
    chunks = iter_date_chunks(start, end, cfg.energy_charts.chunk_days)
    print(
        f"energy-charts: bzn={cfg.energy_charts.bidding_zone} "
        f"start={start.isoformat()} end={end.isoformat()} "
        f"chunks={len(chunks)} dry_run={dry_run}"
    )

    if dry_run:
        for chunk_start, chunk_end in chunks:
            print(f"  would fetch {chunk_start} → {chunk_end}")
        return []

    written: list[Path] = []
    with httpx.Client(timeout=60.0) as client:
        for chunk_start, chunk_end in chunks:
            start_s = chunk_start.isoformat()
            end_s = chunk_end.isoformat()
            print(f"  fetching {start_s} → {end_s} …")
            payload = fetch_price(
                cfg.energy_charts,
                start=start_s,
                end=end_s,
                client=client,
            )
            rel = bronze_relative_path(
                source="energy_charts",
                dataset="price",
                start=start_s,
                path_template=cfg.bronze.path_template,
            )
            filename = f"price_{cfg.energy_charts.bidding_zone}_{start_s}_{end_s}.json"
            path = write_bronze_json(bronze_root, rel, filename, payload)
            print(f"  wrote {path}")
            written.append(path)

            # Gentle pacing between chunks (~2 req/min official guidance)
            if chunk_end < end:
                time.sleep(30)

    print(f"energy-charts: done, {len(written)} file(s)")
    return written
