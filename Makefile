# Shortcut commands for local work.
# Usage: make <target>   e.g. make test   or   make ingest-help

.PHONY: help install lint test dbt-deps dbt-parse dbt-test ingest-help dashboard fmt

help:
	@echo "Imbuto — common targets"
	@echo "  make install       Create venv and install Python deps"
	@echo "  make lint          Ruff check"
	@echo "  make test          Pytest"
	@echo "  make dbt-deps      dbt deps in transform/"
	@echo "  make dbt-parse     dbt parse"
	@echo "  make dbt-test      dbt test"
	@echo "  make dashboard     Run Streamlit locally"
	@echo "  make ingest-help   Show ingest CLI help"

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

dbt-deps:
	cd transform && dbt deps

dbt-parse:
	cd transform && dbt parse

dbt-test:
	cd transform && dbt test

ingest-help:
	.venv/bin/python -m ingest --help

dashboard:
	.venv/bin/streamlit run dashboard/app.py
