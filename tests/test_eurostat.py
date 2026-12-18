"""Unit tests for Eurostat helpers (network mocked where needed)."""

from unittest.mock import MagicMock

import httpx
import pytest

from ingest.adapters.eurostat import (
    EurostatError,
    dataset_url,
    fetch_dataset,
    resolve_dataset_code,
)
from ingest.config import EurostatConfig, EurostatDataset
from ingest.jobs.eurostat import codes_for_selection


def _cfg() -> EurostatConfig:
    return EurostatConfig(
        base_url="https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data",
        datasets={
            "household_prices": EurostatDataset(code="nrg_pc_204"),
            "inability_keep_warm": EurostatDataset(code="ilc_mdes01"),
            "utility_arrears": EurostatDataset(code="ilc_mdes07"),
        },
    )


def test_resolve_and_url():
    assert resolve_dataset_code("household_prices") == "nrg_pc_204"
    assert resolve_dataset_code("ilc_mdes01") == "ilc_mdes01"
    url = dataset_url(_cfg(), "nrg_pc_204", geo="DE")
    assert url.endswith("/nrg_pc_204?format=JSON&lang=en&geo=DE")


def test_codes_for_selection():
    assert codes_for_selection("all") == ["nrg_pc_204", "ilc_mdes01", "ilc_mdes07"]
    assert codes_for_selection("nrg_pc_204") == ["nrg_pc_204"]


def test_fetch_dataset_ok():
    payload = {"class": "dataset", "value": {"0": 0.4}, "id": ["geo"]}

    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = payload

    mock_client = MagicMock(spec=httpx.Client)
    mock_client.get.return_value = mock_response

    out = fetch_dataset(_cfg(), "nrg_pc_204", geo="DE", client=mock_client)
    assert out["value"]["0"] == 0.4


def test_fetch_dataset_http_error():
    mock_response = MagicMock()
    mock_response.status_code = 500
    mock_response.text = "boom"

    mock_client = MagicMock(spec=httpx.Client)
    mock_client.get.return_value = mock_response

    with pytest.raises(EurostatError):
        fetch_dataset(_cfg(), "nrg_pc_204", geo="DE", client=mock_client)
