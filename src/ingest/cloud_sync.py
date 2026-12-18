"""
Upload local bronze JSON to GCS and load rows into BigQuery raw tables.

Plain language:
  1) Copy files from ./data/bronze to gs://…/bronze
  2) Read each file and insert one row per file into the matching raw table
"""

from __future__ import annotations

import json
import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from google.cloud import bigquery, storage

# Map bronze folder → BigQuery raw table (dataset comes from env / arg)
ENERGY_CHARTS_TABLE = "energy_charts_price"
EUROSTAT_TABLES = {
    "nrg_pc_204": "eurostat_nrg_pc_204",
    "ilc_mdes01": "eurostat_ilc_mdes01",
    "ilc_mdes07": "eurostat_ilc_mdes07",
}


def _bq_client(project_id: str) -> bigquery.Client:
    return bigquery.Client(project=project_id)


def _gcs_client() -> storage.Client:
    return storage.Client()


def ensure_raw_tables(project_id: str, dataset_id: str) -> None:
    """Create raw tables if they do not exist yet (idempotent)."""
    client = _bq_client(project_id)
    dataset_ref = f"{project_id}.{dataset_id}"

    energy_schema = [
        bigquery.SchemaField("relative_path", "STRING", mode="REQUIRED"),
        bigquery.SchemaField("gcs_uri", "STRING"),
        bigquery.SchemaField("written_at_utc", "TIMESTAMP"),
        bigquery.SchemaField("license", "STRING"),
        bigquery.SchemaField("bidding_zone", "STRING"),
        bigquery.SchemaField("payload", "JSON"),
        bigquery.SchemaField("loaded_at", "TIMESTAMP"),
    ]
    euro_schema = [
        bigquery.SchemaField("relative_path", "STRING", mode="REQUIRED"),
        bigquery.SchemaField("gcs_uri", "STRING"),
        bigquery.SchemaField("written_at_utc", "TIMESTAMP"),
        bigquery.SchemaField("dataset_code", "STRING"),
        bigquery.SchemaField("geo", "STRING"),
        bigquery.SchemaField("payload", "JSON"),
        bigquery.SchemaField("loaded_at", "TIMESTAMP"),
    ]

    tables = [(ENERGY_CHARTS_TABLE, energy_schema)]
    for table_id in EUROSTAT_TABLES.values():
        tables.append((table_id, euro_schema))

    for table_id, schema in tables:
        table = bigquery.Table(f"{dataset_ref}.{table_id}", schema=schema)
        client.create_table(table, exists_ok=True)


def upload_bronze_tree(
    *,
    local_bronze_root: Path,
    bucket_name: str,
    gcs_prefix: str = "bronze",
) -> list[str]:
    """
    Upload every file under local_bronze_root to gs://bucket/gcs_prefix/...

    local_bronze_root should be the folder that *contains* energy_charts/ and eurostat/
    (usually ./data/bronze).
    """
    client = _gcs_client()
    bucket = client.bucket(bucket_name)
    uploaded: list[str] = []

    for path in sorted(local_bronze_root.rglob("*.json")):
        rel = path.relative_to(local_bronze_root).as_posix()
        blob_name = f"{gcs_prefix.rstrip('/')}/{rel}"
        blob = bucket.blob(blob_name)
        blob.upload_from_filename(str(path))
        uri = f"gs://{bucket_name}/{blob_name}"
        uploaded.append(uri)
        print(f"  uploaded {uri}")

    return uploaded


def _load_envelope(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def load_bronze_into_bq(
    *,
    project_id: str,
    dataset_id: str,
    local_bronze_root: Path,
    bucket_name: str,
    gcs_prefix: str = "bronze",
) -> int:
    """
    Insert one BigQuery row per local bronze JSON file.

    Replaces existing rows with the same relative_path (simple idempotent reload).
    """
    ensure_raw_tables(project_id, dataset_id)
    client = _bq_client(project_id)
    loaded_at = datetime.now(UTC).isoformat()
    rows_by_table: dict[str, list[dict[str, Any]]] = {}

    for path in sorted(local_bronze_root.rglob("*.json")):
        rel = path.relative_to(local_bronze_root).as_posix()
        envelope = _load_envelope(path)
        meta = envelope.get("_imbuto") or {}
        payload = envelope.get("payload") or {}
        gcs_uri = f"gs://{bucket_name}/{gcs_prefix.rstrip('/')}/{rel}"

        parts = Path(rel).parts  # e.g. energy_charts / price / 2024 / ...
        source = parts[0] if parts else ""

        if source == "energy_charts":
            table_id = ENERGY_CHARTS_TABLE
            row = {
                "relative_path": rel,
                "gcs_uri": gcs_uri,
                "written_at_utc": meta.get("written_at_utc"),
                "license": payload.get("license"),
                "bidding_zone": payload.get("bidding_zone"),
                "payload": payload,
                "loaded_at": loaded_at,
            }
        elif source == "eurostat":
            dataset_code = parts[1] if len(parts) > 1 else ""
            table_id = EUROSTAT_TABLES.get(dataset_code)
            if not table_id:
                print(f"  skip unknown eurostat dataset folder: {rel}")
                continue
            # Filename like nrg_pc_204_DE_2026-12-18.json → geo = DE
            name_parts = path.stem.rsplit("_", 2)
            geo = name_parts[1] if len(name_parts) == 3 else "DE"
            row = {
                "relative_path": rel,
                "gcs_uri": gcs_uri,
                "written_at_utc": meta.get("written_at_utc"),
                "dataset_code": dataset_code,
                "geo": geo,
                "payload": payload,
                "loaded_at": loaded_at,
            }
        else:
            print(f"  skip unknown source: {rel}")
            continue

        rows_by_table.setdefault(table_id, []).append(row)

    total = 0
    for table_id, rows in rows_by_table.items():
        table_ref = f"{project_id}.{dataset_id}.{table_id}"
        paths = [r["relative_path"] for r in rows]
        # Delete same paths then insert (idempotent for re-runs)
        delete_sql = f"""
        DELETE FROM `{table_ref}`
        WHERE relative_path IN UNNEST(@paths)
        """
        job_config = bigquery.QueryJobConfig(
            query_parameters=[
                bigquery.ArrayQueryParameter("paths", "STRING", paths),
            ]
        )
        client.query(delete_sql, job_config=job_config).result()

        # JSON fields must be serialized strings for insert_rows_json
        insert_rows = []
        for r in rows:
            insert_rows.append(
                {
                    **r,
                    "payload": json.dumps(r["payload"]),
                }
            )
        errors = client.insert_rows_json(table_ref, insert_rows)
        if errors:
            raise RuntimeError(f"BigQuery insert errors for {table_ref}: {errors}")
        print(f"  loaded {len(insert_rows)} row(s) → {table_ref}")
        total += len(insert_rows)

    return total


def sync_bronze_to_gcp(
    *,
    project_id: str | None = None,
    dataset_id: str | None = None,
    bucket_name: str | None = None,
    local_data_root: Path = Path("data"),
) -> None:
    """Upload ./data/bronze and load into BigQuery raw (defaults from env)."""
    project_id = project_id or os.environ.get("GCP_PROJECT_ID", "imbuto-analytics")
    dataset_id = dataset_id or os.environ.get("BQ_RAW_DATASET", "imbuto_dev_raw")
    bucket_name = bucket_name or os.environ.get("GCS_BRONZE_BUCKET", "imbuto-dev-bronze")
    local_bronze = local_data_root / "bronze"

    if not local_bronze.exists():
        raise FileNotFoundError(f"No local bronze folder at {local_bronze}")

    print(f"sync: project={project_id} bucket={bucket_name} dataset={dataset_id}")
    print("uploading bronze → GCS …")
    upload_bronze_tree(local_bronze_root=local_bronze, bucket_name=bucket_name)
    print("loading bronze → BigQuery raw …")
    n = load_bronze_into_bq(
        project_id=project_id,
        dataset_id=dataset_id,
        local_bronze_root=local_bronze,
        bucket_name=bucket_name,
    )
    print(f"sync: done ({n} raw row(s))")
