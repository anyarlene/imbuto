"""Unit tests for Energy-Charts helpers (network mocked where needed)."""

from datetime import date
from unittest.mock import MagicMock

import httpx
import pytest

from ingest.adapters.energy_charts import (
    LicenseError,
    fetch_price,
    iter_date_chunks,
    license_ok,
    price_url,
)
from ingest.config import EnergyChartsConfig


def _cfg() -> EnergyChartsConfig:
    return EnergyChartsConfig(
        base_url="https://api.energy-charts.info",
        endpoint="/v2/price",
        bidding_zone="DE-LU",
        chunk_days=7,
        require_license_prefix="CC BY 4.0",
    )


def test_price_url():
    assert (
        price_url(_cfg(), start="2024-01-01", end="2024-01-07")
        == "https://api.energy-charts.info/v2/price?bzn=DE-LU&start=2024-01-01&end=2024-01-07"
    )


def test_license_ok():
    assert license_ok("CC BY 4.0 from Bundesnetzagentur", "CC BY 4.0")
    assert not license_ok("private and internal use only", "CC BY 4.0")
    assert not license_ok(None, "CC BY 4.0")


def test_iter_date_chunks():
    chunks = iter_date_chunks(date(2024, 1, 1), date(2024, 1, 10), chunk_days=7)
    assert chunks == [
        (date(2024, 1, 1), date(2024, 1, 7)),
        (date(2024, 1, 8), date(2024, 1, 10)),
    ]


def test_fetch_price_accepts_cc_by(monkeypatch: pytest.MonkeyPatch):
    cfg = _cfg()
    payload = {
        "license": "CC BY 4.0 (creativecommons.org/licenses/by/4.0) from SMARD.de",
        "data": [],
    }

    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = payload
    mock_response.headers = {}

    mock_client = MagicMock(spec=httpx.Client)
    mock_client.get.return_value = mock_response

    out = fetch_price(cfg, start="2024-01-01", end="2024-01-01", client=mock_client)
    assert out["license"].startswith("CC BY 4.0")


def test_fetch_price_rejects_bad_license():
    cfg = _cfg()
    payload = {"license": "private and internal use only", "data": []}

    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = payload
    mock_response.headers = {}

    mock_client = MagicMock(spec=httpx.Client)
    mock_client.get.return_value = mock_response

    with pytest.raises(LicenseError):
        fetch_price(cfg, start="2024-01-01", end="2024-01-01", client=mock_client)
