"""
Eurostat adapter helpers (scaffold).

Eurostat is the EU statistics office. We use their Statistics API (JSON) for:
  - nrg_pc_204  → household electricity prices
  - ilc_mdes01  → share unable to keep home warm
  - ilc_mdes07  → share with utility-bill arrears
"""

from __future__ import annotations

from ingest.config import EurostatConfig


def dataset_url(cfg: EurostatConfig, dataset_code: str, *, geo: str) -> str:
    """
    Build a filtered download URL for one dataset and one country (geo).

    Filtering by geo keeps the response small (v1: geo=DE).
    """
    base = cfg.base_url.rstrip("/")
    return f"{base}/{dataset_code}?format=JSON&lang=en&geo={geo}"
