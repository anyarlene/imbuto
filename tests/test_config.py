"""Check that config/sources.yaml loads and matches our v1 allowlist choices."""

from pathlib import Path

from ingest.config import load_config

# Repo root (parent of tests/)
ROOT = Path(__file__).resolve().parents[1]


def test_load_sources_yaml():
    cfg = load_config(ROOT / "config" / "sources.yaml")
    assert cfg.allowlist.countries == ["DE"]
    assert cfg.allowlist.markets == ["DE-LU"]
    assert cfg.energy_charts.bidding_zone == "DE-LU"
    assert cfg.eurostat.datasets["household_prices"].code == "nrg_pc_204"
    assert cfg.eurostat.datasets["inability_keep_warm"].code == "ilc_mdes01"
    assert cfg.eurostat.datasets["utility_arrears"].code == "ilc_mdes07"
