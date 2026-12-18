"""Unit tests for JSON-stat flattening."""

from ingest.jsonstat import flatten_jsonstat


def test_flatten_tiny_jsonstat():
    payload = {
        "id": ["geo", "time"],
        "size": [1, 2],
        "dimension": {
            "geo": {"category": {"index": {"DE": 0}}},
            "time": {"category": {"index": {"2020": 0, "2021": 1}}},
        },
        "value": {"0": 10.5, "1": 11.0},
    }
    rows = flatten_jsonstat(payload)
    assert rows == [
        {"geo": "DE", "time": "2020", "value": 10.5},
        {"geo": "DE", "time": "2021", "value": 11.0},
    ]
