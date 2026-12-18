"""
Run Eurostat affordability ingest into local bronze.

Flow: for each geo in the allowlist × selected dataset → API → bronze JSON.
"""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import httpx

from ingest.adapters.eurostat import fetch_dataset, resolve_dataset_code
from ingest.bronze import bronze_relative_path, write_bronze_json
from ingest.config import AppConfig

# Order used when --dataset all
ALL_DATASET_CODES = ("nrg_pc_204", "ilc_mdes01", "ilc_mdes07")


def codes_for_selection(selection: str) -> list[str]:
    """Map CLI --dataset value to one or more Eurostat codes."""
    if selection == "all":
        return list(ALL_DATASET_CODES)
    return [resolve_dataset_code(selection)]


def run_eurostat_ingest(
    cfg: AppConfig,
    *,
    dataset_selection: str,
    bronze_root: Path,
    dry_run: bool = False,
) -> list[Path]:
    """
    Ingest selected Eurostat datasets for allowlisted countries.

    Returns paths of files written (empty when dry_run=True).
    """
    codes = codes_for_selection(dataset_selection)
    geos = list(cfg.allowlist.countries) if cfg.eurostat.geo_from_allowlist else ["DE"]
    # Folder date = day of the extract (refresh run), not the statistical period
    extract_day = datetime.now(UTC).date().isoformat()

    print(
        f"eurostat: datasets={codes} geos={geos} "
        f"extract_day={extract_day} dry_run={dry_run}"
    )

    if dry_run:
        for geo in geos:
            for code in codes:
                print(f"  would fetch {code} geo={geo}")
        return []

    written: list[Path] = []
    with httpx.Client(timeout=120.0) as client:
        for geo in geos:
            for code in codes:
                print(f"  fetching {code} geo={geo} …")
                payload = fetch_dataset(cfg.eurostat, code, geo=geo, client=client)
                rel = bronze_relative_path(
                    source="eurostat",
                    dataset=code,
                    start=extract_day,
                    path_template=cfg.bronze.path_template,
                )
                filename = f"{code}_{geo}_{extract_day}.json"
                path = write_bronze_json(bronze_root, rel, filename, payload)
                n_obs = len(payload.get("value") or {})
                print(f"  wrote {path} ({n_obs} observations)")
                written.append(path)

    print(f"eurostat: done, {len(written)} file(s)")
    return written
