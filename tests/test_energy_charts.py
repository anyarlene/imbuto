"""Unit tests for Energy-Charts URL builder and license gate (no network)."""

from ingest.adapters.energy_charts import license_ok, price_url
from ingest.config import EnergyChartsConfig


def test_price_url():
    cfg = EnergyChartsConfig(
        base_url="https://api.energy-charts.info",
        endpoint="/v2/price",
        bidding_zone="DE-LU",
    )
    assert (
        price_url(cfg, start="2024-01-01", end="2024-01-07")
        == "https://api.energy-charts.info/v2/price?bzn=DE-LU&start=2024-01-01&end=2024-01-07"
    )


def test_license_ok():
    assert license_ok("CC BY 4.0 from Bundesnetzagentur", "CC BY 4.0")
    assert not license_ok("private and internal use only", "CC BY 4.0")
    assert not license_ok(None, "CC BY 4.0")
