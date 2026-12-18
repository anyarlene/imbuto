"""
Load config/sources.yaml into typed Python objects.

Why: plain dicts are easy to typo. Pydantic models check required fields
and give clear errors if the YAML shape is wrong.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field


class Allowlist(BaseModel):
    """Which countries/markets we load in v1 (start with Germany only)."""

    countries: list[str]  # e.g. ["DE"] — ISO country codes
    markets: list[str]  # e.g. ["DE-LU"] — electricity bidding zones


class EnergyChartsConfig(BaseModel):
    """Settings for the Energy-Charts day-ahead price API."""

    base_url: str
    endpoint: str
    bidding_zone: str
    chunk_days: int = 7  # how many days per request when backfilling
    # We only keep/publish data that starts with this license text
    require_license_prefix: str = "CC BY 4.0"


class EurostatDataset(BaseModel):
    """One Eurostat table (e.g. household prices or a poverty indicator)."""

    code: str  # Eurostat dataset code, e.g. nrg_pc_204
    defaults: dict[str, Any] | None = None  # optional default filters (band, tax, …)


class EurostatConfig(BaseModel):
    """Eurostat Statistics API settings and the three v1 datasets."""

    base_url: str
    datasets: dict[str, EurostatDataset]
    # If true, only request geos listed in allowlist.countries
    geo_from_allowlist: bool = True


class BronzeConfig(BaseModel):
    """How we name folders for raw files in cloud storage (GCS)."""

    path_template: str


class ProjectConfig(BaseModel):
    """Light project metadata."""

    name: str = "imbuto"
    timezone: str = "Europe/Berlin"


class AppConfig(BaseModel):
    """Root config object — mirrors the whole sources.yaml file."""

    project: ProjectConfig = Field(default_factory=ProjectConfig)
    allowlist: Allowlist
    energy_charts: EnergyChartsConfig
    eurostat: EurostatConfig
    bronze: BronzeConfig


def load_config(path: Path) -> AppConfig:
    """Read YAML from disk and validate it into AppConfig."""
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    return AppConfig.model_validate(raw)
