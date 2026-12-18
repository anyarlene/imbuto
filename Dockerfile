# Cloud Run Job image: ingest APIs → temp bronze → GCS + BigQuery raw.
FROM python:3.12-slim

WORKDIR /app

# Install deps first for better layer caching
COPY pyproject.toml README.md ./
COPY src ./src
COPY config ./config

RUN pip install --no-cache-dir .

ENV PYTHONUNBUFFERED=1
ENV IMBUTO_WORK_ROOT=/tmp/imbuto-data
# Defaults match imbuto-analytics dev; override via Cloud Run env if needed
ENV GCP_PROJECT_ID=imbuto-analytics
ENV BQ_RAW_DATASET=imbuto_dev_raw

ENTRYPOINT ["python", "-m", "ingest"]
# Production default: last-7-days wholesale + Eurostat + sync
CMD ["run-pipeline", "--mode", "all"]
