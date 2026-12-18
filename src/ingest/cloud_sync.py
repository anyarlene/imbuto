"""
Upload local bronze JSON to GCS and load rows into BigQuery raw tables.

Plain language:
  1) Copy files from ./data/bronze to gs://…/bronze
  2) Insert one envelope row per file (raw.* extract tables)
  3) Flatten Eurostat JSON-stat into observation tables (raw.*_obs)
"""

from __future__ import annotations

import json
import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from google.cloud import bigquery, storage

from ingest.jsonstat import flatten_jsonstat

ENERGY_CHARTS_TABLE = "energy_charts_price"
EUROSTAT_TABLES = {
    "nrg_pc_204": "eurostat_nrg_pc_204",
    "ilc_mdes01": "eurostat_ilc_mdes01",
    "ilc_mdes07": "eurostat_ilc_mdes07",
}
EUROSTAT_OBS_TABLES = {
    "nrg_pc_204": "eurostat_nrg_pc_204_obs",
    "ilc_mdes01": "eurostat_ilc_mdes01_obs",
    "ilc_mdes07": "eurostat_ilc_mdes07_obs",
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
    nrg_obs_schema = [
        bigquery.SchemaField("relative_path", "STRING", mode="REQUIRED"),
        bigquery.SchemaField("dataset_code", "STRING"),
        bigquery.SchemaField("freq", "STRING"),
        bigquery.SchemaField("siec", "STRING"),
        bigquery.SchemaField("nrg_cons", "STRING"),
        bigquery.SchemaField("unit", "STRING"),
        bigquery.SchemaField("tax", "STRING"),
        bigquery.SchemaField("currency", "STRING"),
        bigquery.SchemaField("geo", "STRING"),
        bigquery.SchemaField("time_period", "STRING"),
        bigquery.SchemaField("price_per_kwh", "FLOAT64"),
        bigquery.SchemaField("loaded_at", "TIMESTAMP"),
    ]
    poverty_obs_schema = [
        bigquery.SchemaField("relative_path", "STRING", mode="REQUIRED"),
        bigquery.SchemaField("dataset_code", "STRING"),
        bigquery.SchemaField("freq", "STRING"),
        bigquery.SchemaField("hhcomp", "STRING"),
        bigquery.SchemaField("rskpovth", "STRING"),
        bigquery.SchemaField("unit", "STRING"),
        bigquery.SchemaField("geo", "STRING"),
        bigquery.SchemaField("time_period", "STRING"),
        bigquery.SchemaField("share_pct", "FLOAT64"),
        bigquery.SchemaField("loaded_at", "TIMESTAMP"),
    ]

    tables: list[tuple[str, list[bigquery.SchemaField]]] = [
        (ENERGY_CHARTS_TABLE, energy_schema),
        (EUROSTAT_OBS_TABLES["nrg_pc_204"], nrg_obs_schema),
        (EUROSTAT_OBS_TABLES["ilc_mdes01"], poverty_obs_schema),
        (EUROSTAT_OBS_TABLES["ilc_mdes07"], poverty_obs_schema),
    ]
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
    """Upload every file under local_bronze_root to gs://bucket/gcs_prefix/..."""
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


def _replace_and_insert(
    client: bigquery.Client,
    table_ref: str,
    rows: list[dict[str, Any]],
    *,
    path_key: str = "relative_path",
) -> int:
    if not rows:
        return 0
    paths = sorted({r[path_key] for r in rows})
    delete_sql = f"""
    DELETE FROM `{table_ref}`
    WHERE {path_key} IN UNNEST(@paths)
    """
    job_config = bigquery.QueryJobConfig(
        query_parameters=[bigquery.ArrayQueryParameter("paths", "STRING", paths)]
    )
    client.query(delete_sql, job_config=job_config).result()

    # insert_rows_json wants JSON columns as strings
    insert_rows = []
    for r in rows:
        out = dict(r)
        if isinstance(out.get("payload"), (dict, list)):
            out["payload"] = json.dumps(out["payload"])
        insert_rows.append(out)

    # BQ streaming insert max ~10k; chunk if needed
    chunk_size = 5000
    total = 0
    for i in range(0, len(insert_rows), chunk_size):
        chunk = insert_rows[i : i + chunk_size]
        errors = client.insert_rows_json(table_ref, chunk)
        if errors:
            raise RuntimeError(f"BigQuery insert errors for {table_ref}: {errors[:3]}")
        total += len(chunk)
    print(f"  loaded {total} row(s) → {table_ref}")
    return total


def load_bronze_into_bq(
    *,
    project_id: str,
    dataset_id: str,
    local_bronze_root: Path,
    bucket_name: str,
    gcs_prefix: str = "bronze",
) -> int:
    """Insert envelope rows + flattened Eurostat observations."""
    ensure_raw_tables(project_id, dataset_id)
    client = _bq_client(project_id)
    loaded_at = datetime.now(UTC).isoformat()
    envelope_rows: dict[str, list[dict[str, Any]]] = {}
    obs_rows: dict[str, list[dict[str, Any]]] = {}

    for path in sorted(local_bronze_root.rglob("*.json")):
        rel = path.relative_to(local_bronze_root).as_posix()
        envelope = _load_envelope(path)
        meta = envelope.get("_imbuto") or {}
        payload = envelope.get("payload") or {}
        gcs_uri = f"gs://{bucket_name}/{gcs_prefix.rstrip('/')}/{rel}"
        parts = Path(rel).parts
        source = parts[0] if parts else ""

        if source == "energy_charts":
            envelope_rows.setdefault(ENERGY_CHARTS_TABLE, []).append(
                {
                    "relative_path": rel,
                    "gcs_uri": gcs_uri,
                    "written_at_utc": meta.get("written_at_utc"),
                    "license": payload.get("license"),
                    "bidding_zone": payload.get("bidding_zone"),
                    "payload": payload,
                    "loaded_at": loaded_at,
                }
            )
        elif source == "eurostat":
            dataset_code = parts[1] if len(parts) > 1 else ""
            table_id = EUROSTAT_TABLES.get(dataset_code)
            obs_table = EUROSTAT_OBS_TABLES.get(dataset_code)
            if not table_id or not obs_table:
                print(f"  skip unknown eurostat dataset folder: {rel}")
                continue
            name_parts = path.stem.rsplit("_", 2)
            geo = name_parts[1] if len(name_parts) == 3 else "DE"
            envelope_rows.setdefault(table_id, []).append(
                {
                    "relative_path": rel,
                    "gcs_uri": gcs_uri,
                    "written_at_utc": meta.get("written_at_utc"),
                    "dataset_code": dataset_code,
                    "geo": geo,
                    "payload": payload,
                    "loaded_at": loaded_at,
                }
            )
            flat = flatten_jsonstat(payload)
            if dataset_code == "nrg_pc_204":
                for cell in flat:
                    obs_rows.setdefault(obs_table, []).append(
                        {
                            "relative_path": rel,
                            "dataset_code": dataset_code,
                            "freq": cell.get("freq"),
                            "siec": cell.get("siec"),
                            "nrg_cons": cell.get("nrg_cons"),
                            "unit": cell.get("unit"),
                            "tax": cell.get("tax"),
                            "currency": cell.get("currency"),
                            "geo": cell.get("geo"),
                            "time_period": cell.get("time"),
                            "price_per_kwh": float(cell["value"])
                            if cell.get("value") is not None
                            else None,
                            "loaded_at": loaded_at,
                        }
                    )
            else:
                for cell in flat:
                    obs_rows.setdefault(obs_table, []).append(
                        {
                            "relative_path": rel,
                            "dataset_code": dataset_code,
                            "freq": cell.get("freq"),
                            "hhcomp": cell.get("hhcomp"),
                            "rskpovth": cell.get("rskpovth"),
                            "unit": cell.get("unit"),
                            "geo": cell.get("geo"),
                            "time_period": cell.get("time"),
                            "share_pct": float(cell["value"])
                            if cell.get("value") is not None
                            else None,
                            "loaded_at": loaded_at,
                        }
                    )
        else:
            print(f"  skip unknown source: {rel}")

    total = 0
    for table_id, rows in envelope_rows.items():
        total += _replace_and_insert(
            client, f"{project_id}.{dataset_id}.{table_id}", rows
        )
    for table_id, rows in obs_rows.items():
        total += _replace_and_insert(
            client, f"{project_id}.{dataset_id}.{table_id}", rows
        )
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
    print("loading bronze → BigQuery raw (+ Eurostat obs) …")
    n = load_bronze_into_bq(
        project_id=project_id,
        dataset_id=dataset_id,
        local_bronze_root=local_bronze,
        bucket_name=bucket_name,
    )
    print(f"sync: done ({n} raw row(s))")
