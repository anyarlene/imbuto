"""
Energy-Charts adapter helpers (scaffold).

Energy-Charts is a public API for European power data. For Imbuto v1 we use
day-ahead prices for bidding zone DE-LU (Germany–Luxembourg market area).
"""

from __future__ import annotations

from ingest.config import EnergyChartsConfig


def price_url(
    cfg: EnergyChartsConfig, *, start: str | None = None, end: str | None = None
) -> str:
    """
    Build the URL for GET /v2/price.

    Example:
      https://api.energy-charts.info/v2/price?bzn=DE-LU&start=2024-01-01&end=2024-01-07
    """
    base = cfg.base_url.rstrip("/")
    path = cfg.endpoint if cfg.endpoint.startswith("/") else f"/{cfg.endpoint}"
    url = f"{base}{path}?bzn={cfg.bidding_zone}"
    if start:
        url += f"&start={start}"
    if end:
        url += f"&end={end}"
    return url


def license_ok(license_field: str | None, required_prefix: str) -> bool:
    """
    Return True if the API says we may reuse the data under our expected license.

    DE-LU prices should be CC BY 4.0 (via SMARD). Other zones can be
    “private/internal only” — we must not treat those as publishable.
    """
    if not license_field:
        return False
    return license_field.startswith(required_prefix)
