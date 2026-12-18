"""Tests for local bronze path + JSON writer."""

import json
from pathlib import Path

from ingest.bronze import bronze_relative_path, write_bronze_json


def test_bronze_relative_path():
    rel = bronze_relative_path(
        source="energy_charts",
        dataset="price",
        start="2024-01-15",
        path_template="bronze/{source}/{dataset}/{yyyy}/{mm}/{dd}",
    )
    assert rel == Path("bronze/energy_charts/price/2024/01/15")


def test_write_bronze_json(tmp_path: Path):
    rel = Path("bronze/energy_charts/price/2024/01/01")
    path = write_bronze_json(tmp_path, rel, "sample.json", {"license": "CC BY 4.0", "data": []})
    assert path.exists()
    body = json.loads(path.read_text(encoding="utf-8"))
    assert body["payload"]["license"].startswith("CC BY 4.0")
    assert "_imbuto" in body
