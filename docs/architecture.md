# Architecture

v1 platform for Imbuto: reliable pipelines, Kimball marts, cost-aware GCP, recruiter-readable docs.

## End-to-end flow

```mermaid
flowchart TB
  subgraph src [Sources]
    EC[Energy-Charts v2]
    EU[Eurostat]
  end
  subgraph run [Runtime]
    SCH[Cloud Scheduler]
    CRJ[Cloud Run Job]
    PY[Python ingest]
  end
  subgraph data [Data]
    GCS[GCS bronze]
    RAW[BigQuery raw]
    DBT[dbt staging / int / marts]
  end
  subgraph serve [Serve]
    ST[Streamlit]
  end
  SCH --> CRJ --> PY
  EC --> PY
  EU --> PY
  PY --> GCS --> RAW --> DBT --> ST
```

**Dev:** Makefile + local venv; optional Compose later.  
**Infra as code:** Terraform lives in **`infra/`**.  
**Not in v1:** Cloud Composer, Dataproc, Databricks, Spark, multi-cloud.

## GCP layout

| Piece | Choice |
|-------|--------|
| Region | `europe-west3` (Frankfurt) |
| Project | `imbuto` or `imbuto-analytics` |
| Naming | `imbuto-dev-*` prefixes; `prd` via tfvars later |
| Bronze | GCS, private, uniform bucket-level access |
| Warehouse | BigQuery datasets (`raw` + dbt schemas) |
| Orchestration | Cloud Scheduler → Cloud Run Job |
| Secrets | Secret Manager (pattern ready; v1 APIs are keyless) |
| Cost | Budget alert; on-demand BQ; partition/cluster facts |

## Ingestion

- Config-driven adapters under `src/ingest/` reading `config/sources.yaml`.  
- Write **immutable** bronze objects, then load to `raw.*`.  
- Cadence: wholesale **daily**; Eurostat **weekly**; historical backfill as a one-shot job with rate-limit pacing.

Bronze path idea:

`gs://{bucket}/bronze/{source}/{dataset}/{yyyy}/{mm}/{dd}/...`

## Dimensional model (Kimball)

Separate **facts per grain**. Conformed `dim_country`, `dim_market`, `dim_date`. No `germany_*` table names.

```mermaid
erDiagram
  dim_date ||--o{ fct_wholesale_price_interval : date
  dim_market ||--o{ fct_wholesale_price_interval : market
  dim_market ||--o{ fct_wholesale_price_day : market
  dim_market ||--o{ fct_wholesale_price_month : market
  dim_country ||--o{ fct_household_electricity_price : country
  dim_country ||--o{ fct_energy_poverty_indicator : country
  dim_date ||--o{ fct_wholesale_price_day : date
```

| Fact | Grain |
|------|-------|
| `fct_wholesale_price_interval` | market × timestamp (hour / 15-min) |
| `fct_wholesale_price_day` | market × date |
| `fct_wholesale_price_month` | market × year-month |
| `fct_household_electricity_price` | country × semester × band × tax × currency |
| `fct_energy_poverty_indicator` | country × year × indicator |

dbt project lives in **`transform/`** (`staging` → `intermediate` → `marts`).

## Dashboard

Streamlit reads marts (or thin views). v1 stories: DE wholesale evolution/volatility; DE household price + both poverty indicators over time — **not** multi-country ranks until the allowlist grows.

## Infrastructure as code

Terraform under `infra/`: GCS, BigQuery, IAM least-privilege service account, Cloud Run Job, Scheduler (OIDC invoker), Secret Manager placeholders, budget alert. Remote state backend ready. Same code, `dev.tfvars` / `prd.tfvars`.

See [decisions.md](decisions.md) for why these choices.

## Definition of done

Listed in the root [README](../README.md#definition-of-done-v1).
