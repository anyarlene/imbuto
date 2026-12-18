# Dashboard

Streamlit app for the two v1 questions, reading dbt marts in BigQuery.

```bash
# from repo root (needs ADC + marts built)
make sync-gcp && make dbt-build
make dashboard
```

Open the local URL Streamlit prints (usually http://localhost:8501).
