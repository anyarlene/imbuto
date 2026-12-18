# Operations

Practical runbook notes for local and GCP runs. Expand as jobs go live.

## GCP project (v1)

| Item | Value |
|------|--------|
| Login for `gcloud` | `anyarlene.niyubahwe@gmail.com` |
| Project id | `imbuto-analytics` (`imbuto` was already taken globally) |
| Billing | Free Trial zirikana — `01C18B-D559B0-9A5E20` (linked) |
| Region | `europe-west3` |

```bash
gcloud config set project imbuto-analytics
gcloud auth application-default login   # once per machine
gcloud auth application-default set-quota-project imbuto-analytics
```

Terraform **applied** for `dev` (2026-12-18). Key outputs:

| Resource | Id / name |
|----------|-----------|
| Bronze bucket | `imbuto-dev-bronze` |
| BigQuery raw | `imbuto_dev_raw` |
| BigQuery dbt | `imbuto_dev_dbt` |
| Runtime SA | `imbuto-dev-runtime@imbuto-analytics.iam.gserviceaccount.com` |
| Cloud Run Job | `imbuto-dev-ingest` |
| Artifact Registry | `europe-west3-docker.pkg.dev/imbuto-analytics/imbuto-dev-ingest/ingest` |
| Schedulers | `imbuto-dev-wholesale` (daily), `imbuto-dev-eurostat` (weekly) |
| Budget | `imbuto-dev-monthly` (€20 alert threshold, Free Trial zirikana) |

Re-run from `infra/`:

```bash
cp environments/dev.tfvars.example environments/dev.tfvars   # if missing
terraform plan -var-file=environments/dev.tfvars
terraform apply -var-file=environments/dev.tfvars
```

## Cloud Run pipeline

Job image runs `python -m ingest run-pipeline --mode all` (fetch → `/tmp` bronze → GCS + BQ raw).

```bash
make docker-build-push   # build, push to Artifact Registry, update job image
make cloud-run-execute   # manual smoke-run (waits for completion)
```

Schedulers invoke the same job on cron (wholesale daily, eurostat weekly). Logs: Cloud Run → Jobs → `imbuto-dev-ingest`.

## Local

```bash
cp .env.example .env
make install
make test
make ingest-help
make ingest-ec-dry    # plan Energy-Charts chunks
make ingest-ec        # sample Energy-Charts → ./data/bronze/...
make ingest-eu-dry    # plan Eurostat fetches
make ingest-eu        # Eurostat DE trio → ./data/bronze/...
make sync-gcp         # upload bronze → GCS + load BigQuery raw
```

```bash
cd transform && dbt run --select staging --profiles-dir . && dbt test --select staging --profiles-dir .
```

- Energy-Charts: `data/bronze/energy_charts/price/...` — CC BY 4.0 Bundesnetzagentur | SMARD.de via Energy-Charts  
- Eurostat: `data/bronze/eurostat/{nrg_pc_204|ilc_mdes01|ilc_mdes07}/...` — attribute Eurostat  
- Staging views live in `imbuto_dev_dbt_staging` (e.g. `stg_energy_charts__price`)

## Common failures (planned)

| Symptom | Likely cause | What to do |
|---------|--------------|------------|
| HTTP 429 from Energy-Charts | Rate limit (~2/min on `/price`) | Back off using `Retry-After`; reduce chunk concurrency; rely on bronze cache |
| License check failed | Non–CC BY response for a zone | Do not publish that series; DE-LU should be CC BY — investigate upstream change |
| Eurostat empty geo | Allowlist typo or dataset lag | Confirm `geo=DE` and dataset update calendar |
| dbt test failure on unique/not_null | Duplicate load or null prices | Check raw load for the day; re-run incremental with idempotent keys |
| Scheduler job not starting | IAM invoker / OIDC | Verify Scheduler SA can invoke Cloud Run Job |

## Backfill (wholesale)

1. Prefer bronze objects already on GCS.  
2. Only call the API for missing date chunks.  
3. Pace requests; never parallel-storm `/price`.  

## Cost

- Check the GCP budget alert if spend spikes.  
- Avoid full table scans in Streamlit; read marts with partition filters.  

## Promote toward prd later

1. Fill `infra/environments/prd.tfvars`.  
2. Separate state or workspace.  
3. Tighten IAM; no public buckets.  
4. Same container image tag promoted — do not rebuild ad hoc on the server.
