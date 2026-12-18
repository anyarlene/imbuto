# Docker image for the Cloud Run Job.
# Plain language: pack our Python ingest app so the cloud can run it on a schedule.
FROM python:3.12-slim

WORKDIR /app

COPY pyproject.toml README.md ./
COPY src ./src
COPY config ./config

RUN pip install --no-cache-dir .

ENV PYTHONUNBUFFERED=1
ENTRYPOINT ["python", "-m", "ingest"]
CMD ["energy-charts", "--dry-run"]
