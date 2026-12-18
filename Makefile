# Shortcut commands for local work.
# Usage: make <target>   e.g. make test   or   make ingest-help

.PHONY: help install lint test dbt-deps dbt-parse dbt-run-staging dbt-run dbt-test dbt-build \
	ingest-help dashboard fmt ingest-ec-dry ingest-ec ingest-eu-dry ingest-eu sync-gcp \
	docker-build-push cloud-run-execute

help:
	@echo "Imbuto — common targets"
	@echo "  make install         Create venv and install Python deps"
	@echo "  make lint            Ruff check"
	@echo "  make test            Pytest"
	@echo "  make dbt-deps        dbt deps in transform/"
	@echo "  make dbt-parse       dbt parse"
	@echo "  make dbt-run-staging dbt run --select staging"
	@echo "  make dbt-run         dbt run (all models)"
	@echo "  make dbt-test        dbt test"
	@echo "  make dbt-build       dbt build (run + test)"
	@echo "  make dashboard     Run Streamlit locally"
	@echo "  make ingest-help   Show ingest CLI help"
	@echo "  make ingest-ec-dry Dry-run Energy-Charts chunk plan"
	@echo "  make ingest-ec     Fetch a small Energy-Charts sample into data/"
	@echo "  make ingest-eu-dry Dry-run Eurostat fetch plan"
	@echo "  make ingest-eu     Fetch Eurostat DE datasets into data/"
	@echo "  make sync-gcp      Upload bronze to GCS + load BQ raw"
	@echo "  make docker-build-push  Build/push ingest image + update Cloud Run Job"
	@echo "  make cloud-run-execute  Execute Cloud Run Job and wait"

# Create .venv and install this package + dev tools (pytest, ruff, streamlit)
install:
	python3 -m venv .venv
	.venv/bin/pip install -U pip
	.venv/bin/pip install -e ".[dev]"

lint:
	.venv/bin/ruff check src tests

fmt:
	.venv/bin/ruff format src tests

test:
	.venv/bin/pytest -q

# Use the venv dbt (not a system-wide `dbt` binary)
dbt-deps:
	cd transform && ../.venv/bin/dbt deps --profiles-dir .

dbt-parse:
	cd transform && ../.venv/bin/dbt deps --profiles-dir . && ../.venv/bin/dbt parse --profiles-dir .

dbt-run-staging:
	cd transform && ../.venv/bin/dbt run --select staging --profiles-dir .

dbt-run:
	cd transform && ../.venv/bin/dbt run --profiles-dir .

dbt-test:
	cd transform && ../.venv/bin/dbt test --profiles-dir .

dbt-build:
	cd transform && ../.venv/bin/dbt build --profiles-dir .

ingest-help:
	.venv/bin/python -m ingest --help

# Plan only (no API calls)
ingest-ec-dry:
	.venv/bin/python -m ingest energy-charts --start 2024-01-01 --end 2024-01-14 --dry-run

# Small real fetch → ./data/bronze/... (gitignored)
ingest-ec:
	.venv/bin/python -m ingest energy-charts --start 2024-01-01 --end 2024-01-02 --bronze-root data

ingest-eu-dry:
	.venv/bin/python -m ingest eurostat --dataset all --dry-run

ingest-eu:
	.venv/bin/python -m ingest eurostat --dataset all --bronze-root data

# Upload local bronze → GCS and load BigQuery raw
sync-gcp:
	.venv/bin/python -m ingest sync-gcp --data-root data

docker-build-push:
	bash scripts/build_push_ingest.sh

cloud-run-execute:
	gcloud run jobs execute imbuto-dev-ingest \
		--project=$${GCP_PROJECT_ID:-imbuto-analytics} \
		--region=$${GCP_REGION:-europe-west3} \
		--wait

dashboard:
	.venv/bin/pip install -q db-dtypes >/dev/null || true
	.venv/bin/streamlit run dashboard/app.py
