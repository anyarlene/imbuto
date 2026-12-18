"""
Eurostat Statistics API adapter.

Eurostat is the EU statistics office. We download JSON-stat for:
  - nrg_pc_204  → household electricity prices
  - ilc_mdes01  → share unable to keep home warm
  - ilc_mdes07  → share with utility-bill arrears

Docs: https://ec.europa.eu/eurostat/web/user-guides/data-browser/api-data-access
"""

from __future__ import annotations

from typing import Any

import httpx

from ingest.config import EurostatConfig

# Friendly CLI/config names → Eurostat dataset codes
DATASET_ALIASES: dict[str, str] = {
    "nrg_pc_204": "nrg_pc_204",
    "ilc_mdes01": "ilc_mdes01",
    "ilc_mdes07": "ilc_mdes07",
    "household_prices": "nrg_pc_204",
    "inability_keep_warm": "ilc_mdes01",
    "utility_arrears": "ilc_mdes07",
}


class EurostatError(RuntimeError):
    """Raised when Eurostat returns an unexpected HTTP error."""


def resolve_dataset_code(name_or_code: str) -> str:
    """Turn a CLI choice or config key into the official Eurostat code."""
    key = name_or_code.strip().lower()
    if key not in DATASET_ALIASES:
        raise ValueError(f"Unknown Eurostat dataset: {name_or_code!r}")
    return DATASET_ALIASES[key]


def dataset_url(cfg: EurostatConfig, dataset_code: str, *, geo: str) -> str:
    """
    Build a filtered download URL for one dataset and one country (geo).

    Filtering by geo keeps the response small (v1: geo=DE).
    """
    base = cfg.base_url.rstrip("/")
    return f"{base}/{dataset_code}?format=JSON&lang=en&geo={geo}"


def fetch_dataset(
    cfg: EurostatConfig,
    dataset_code: str,
    *,
    geo: str,
    client: httpx.Client | None = None,
) -> dict[str, Any]:
    """
    Download one Eurostat dataset filtered to a single geo.

    Returns the JSON-stat object as a Python dict (stored as-is in bronze).
    """
    url = dataset_url(cfg, dataset_code, geo=geo)
    owns_client = client is None
    http = client or httpx.Client(timeout=120.0)

    try:
        response = http.get(url)
        if response.status_code >= 400:
            raise EurostatError(
                f"Eurostat HTTP {response.status_code} for {url}: {response.text[:300]}"
            )
        payload = response.json()
        if not isinstance(payload, dict):
            raise EurostatError(f"Unexpected Eurostat payload type: {type(payload)}")
        # JSON-stat datasets expose a "value" map of observations
        if "value" not in payload:
            raise EurostatError(f"Eurostat response missing 'value' for {dataset_code} geo={geo}")
        return payload
    finally:
        if owns_client:
            http.close()
