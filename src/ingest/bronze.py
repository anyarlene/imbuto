"""
Write raw API payloads to the "bronze" landing zone.

Bronze = keep the original JSON almost as received, so we can reprocess later
without calling the API again. v1 default: a local folder under data/.
GCS upload can reuse the same relative path later.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


def bronze_relative_path(
    *,
    source: str,
    dataset: str,
    start: str,
    path_template: str,
) -> Path:
    """
    Build a relative path from the template in sources.yaml.

    Example template: bronze/{source}/{dataset}/{yyyy}/{mm}/{dd}
    start is YYYY-MM-DD → folders for that chunk's start day.
    """
    yyyy, mm, dd = start.split("-", 2)
    filled = path_template.format(
        source=source,
        dataset=dataset,
        yyyy=yyyy,
        mm=mm,
        dd=dd,
    )
    return Path(filled)


def write_bronze_json(
    root: Path,
    relative_dir: Path,
    filename: str,
    payload: dict[str, Any],
) -> Path:
    """
    Write one JSON file under root/relative_dir/filename.

    Adds a small _imbuto envelope (when written) without changing the API body
    stored under key "payload".
    """
    out_dir = root / relative_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / filename

    envelope = {
        "_imbuto": {
            "written_at_utc": datetime.now(UTC).isoformat(),
            "relative_path": str(relative_dir / filename),
        },
        "payload": payload,
    }
    out_path.write_text(json.dumps(envelope, indent=2), encoding="utf-8")
    return out_path
