"""
Flatten Eurostat JSON-stat payloads into observation rows.

JSON-stat stores many cells in a flat `value` map keyed by a linear index.
We turn each cell into a dict of dimension codes + the measure value.
"""

from __future__ import annotations

from typing import Any


def _codes_by_position(dimension: dict[str, Any]) -> list[str]:
    """Map category index {code: position} → list ordered by position."""
    index: dict[str, int] = dimension["category"]["index"]
    by_pos: list[str | None] = [None] * len(index)
    for code, pos in index.items():
        by_pos[pos] = code
    if any(c is None for c in by_pos):
        raise ValueError("JSON-stat category index has gaps")
    return [c for c in by_pos if c is not None]


def _coords_from_flat_index(flat_index: int, sizes: list[int]) -> list[int]:
    """Convert a flat JSON-stat index into per-dimension positions (row-major)."""
    coords: list[int] = []
    rem = flat_index
    for size in reversed(sizes):
        coords.append(rem % size)
        rem //= size
    return list(reversed(coords))


def flatten_jsonstat(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """
    Return one dict per observation: dimension codes + `value`.

    Example keys for nrg_pc_204: freq, siec, nrg_cons, unit, tax, currency, geo, time, value
    """
    dim_ids: list[str] = list(payload["id"])
    sizes: list[int] = list(payload["size"])
    dim_lookup = {
        dim_id: _codes_by_position(payload["dimension"][dim_id]) for dim_id in dim_ids
    }

    rows: list[dict[str, Any]] = []
    for flat_key, measure in (payload.get("value") or {}).items():
        coords = _coords_from_flat_index(int(flat_key), sizes)
        row: dict[str, Any] = {"value": measure}
        for dim_id, pos in zip(dim_ids, coords, strict=True):
            row[dim_id] = dim_lookup[dim_id][pos]
        rows.append(row)
    return rows
