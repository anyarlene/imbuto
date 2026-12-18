# Imbuto — Electricity price & affordability analytics

Financial analytics for **clean energy affordability and access**: wholesale price level and volatility in Germany, plus household electricity prices and energy-poverty indicators — so gaps are visible and actionable.

Independent portfolio project (own repo, own GCP project). Not coupled to any registry/MaStR or private Imbuto platform work.

---

## Business questions (v1)

1. **Wholesale (Germany):** How have day-ahead wholesale electricity prices in Germany evolved, and when was electricity most expensive or most volatile?
2. **Affordability (Germany first):** How have household electricity prices and energy-poverty / affordability indicators evolved in Germany, and what does that say about affordability over time?

Cross-country peer ranks are a later config change (country allowlist), not v1 scope.

---

## What a Data Engineer delivers here

| Problem | DE-owned solution | Who uses it |
|---------|-------------------|-------------|
| Ad-hoc spreadsheet pulls of market prices | Scheduled Energy-Charts ingest → tested wholesale marts | Procurement, risk, leadership |
| Fuzzy “expensive vs unaffordable” definitions | Eurostat-backed household + poverty facts with fixed metric cuts | Product, ESG / policy, finance |
| Silent pipeline failure | Tests, freshness checks, operations notes | Anyone trusting the dashboard |

See [docs/de-value.md](docs/de-value.md) and [docs/metrics.md](docs/metrics.md).

---

## High-level flow

```mermaid
flowchart LR
  subgraph sources [Sources]
    EC[Energy-Charts v2]
    EU[Eurostat API]
  end
  subgraph ingest [Ingest]
    PY[Python adapters]
  end
  subgraph cloud [GCP europe-west3]
    GCS[GCS bronze]
    BQ[BigQuery]
    DBT[dbt transform]
    ST[Streamlit]
  end
  EC --> PY
  EU --> PY
  PY --> GCS --> BQ --> DBT --> ST
```

Details: [docs/architecture.md](docs/architecture.md) · Source choices: [docs/sources.md](docs/sources.md) · Decisions: [docs/decisions.md](docs/decisions.md)

---

## Stack (v1)

- **SQL + Python** ingest adapters  
- **GCS** (bronze) → **BigQuery** → **dbt** (`transform/`)  
- **Cloud Scheduler + Cloud Run Job** (not Composer)  
- **Terraform** in `infra/` (dev now, `prd` tfvars ready later)  
- **Streamlit** dashboard  
- **GitHub Actions** CI  

Region: `europe-west3`. GCP project: **`imbuto-analytics`**. Allowlist: `DE` / market `DE-LU`.

---

## Repo map

| Path | Role |
|------|------|
| `config/` | Country/market allowlist and source settings |
| `src/ingest/` | Python source adapters |
| `transform/` | dbt project (staging → intermediate → marts) |
| `dashboard/` | Streamlit app |
| `infra/` | Infrastructure as code (Terraform) |
| `docs/` | Sources, architecture, decisions, metrics, ops |
| `tests/` | Python tests |

---

## Local quickstart (scaffold)

```bash
cp .env.example .env
make install
make lint
make test
make ingest-help
```

GCP apply and full backfill come in later implementation steps — see [docs/operations.md](docs/operations.md).

---

## Definition of done (v1)

- [ ] Both business questions answerable from tested marts (DE wholesale + DE household/poverty)
- [ ] Bronze → BigQuery → dbt star on GCP
- [ ] Scheduler + Cloud Run Job for wholesale incremental
- [ ] dbt tests + CI on feature branches
- [ ] Terraform for core infra + budget alert
- [ ] Streamlit shows both stories
- [ ] `docs/de-value.md` and metrics published

---

## Roadmap (not v1)

- Add peer countries via allowlist + adapters  
- Retail vs wholesale pass-through  
- Deeper regional grain where quality allows  
- Macro overlays (inflation, FX)  

---

## License & attribution

Upstream data licenses (CC BY 4.0 Energy-Charts/SMARD; Eurostat open data) require attribution in published outputs. See `docs/sources.md`.
