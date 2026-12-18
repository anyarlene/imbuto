"""
Energy-Charts adapter for day-ahead prices (bidding zone DE-LU).

Public API docs: https://api.energy-charts.info/
We use GET /v2/price, check the license field, and honour HTTP 429 slowdowns.
"""

from __future__ import annotations

import time
from datetime import date, timedelta
from typing import Any

import httpx

from ingest.config import EnergyChartsConfig


class LicenseError(RuntimeError):
    """Raised when the API license is missing or not CC BY (not safe to store/publish)."""


class EnergyChartsError(RuntimeError):
    """Raised when the API returns an unexpected error after retries."""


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


def iter_date_chunks(start: date, end: date, chunk_days: int) -> list[tuple[date, date]]:
    """
    Split [start, end] into inclusive chunks of at most chunk_days calendar days.

    Example: chunk_days=7 → week-sized API calls (helps with rate limits).
    """
    if chunk_days < 1:
        raise ValueError("chunk_days must be >= 1")
    if end < start:
        raise ValueError("end must be on or after start")

    chunks: list[tuple[date, date]] = []
    cursor = start
    while cursor <= end:
        chunk_end = min(cursor + timedelta(days=chunk_days - 1), end)
        chunks.append((cursor, chunk_end))
        cursor = chunk_end + timedelta(days=1)
    return chunks


def fetch_price(
    cfg: EnergyChartsConfig,
    *,
    start: str,
    end: str,
    client: httpx.Client | None = None,
    max_retries: int = 5,
) -> dict[str, Any]:
    """
    Download one day-ahead price chunk and return the JSON body.

    - Retries on HTTP 429 using Retry-After when present.
    - Fails hard if license is not the required CC BY prefix.
    """
    url = price_url(cfg, start=start, end=end)
    owns_client = client is None
    http = client or httpx.Client(timeout=60.0)

    try:
        last_error: Exception | None = None
        for _attempt in range(max_retries):
            response = http.get(url)
            if response.status_code == 429:
                # Too many requests — wait, then try again
                wait_s = float(response.headers.get("Retry-After", "30"))
                time.sleep(wait_s)
                last_error = EnergyChartsError(f"rate limited on {url}")
                continue
            if response.status_code >= 400:
                raise EnergyChartsError(
                    f"Energy-Charts HTTP {response.status_code} for {url}: {response.text[:300]}"
                )

            payload = response.json()
            license_field = payload.get("license")
            if not license_ok(license_field, cfg.require_license_prefix):
                raise LicenseError(
                    f"Refusing to store payload: license={license_field!r} "
                    f"(need prefix {cfg.require_license_prefix!r})"
                )
            return payload

        raise EnergyChartsError(f"Gave up after {max_retries} retries: {last_error}")
    finally:
        if owns_client:
            http.close()
