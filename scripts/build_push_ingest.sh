#!/usr/bin/env bash
# Build the ingest image (Cloud Build), push to Artifact Registry, update Cloud Run Job.
# Uses Cloud Build so a local Docker daemon is not required (e.g. WSL without Docker Desktop).
set -euo pipefail

PROJECT_ID="${GCP_PROJECT_ID:-imbuto-analytics}"
REGION="${GCP_REGION:-europe-west3}"
REPO="${ARTIFACT_REPO:-imbuto-dev-ingest}"
IMAGE="${REGION}-docker.pkg.dev/${PROJECT_ID}/${REPO}/ingest"
TAG="${IMAGE_TAG:-latest}"
JOB_NAME="${JOB_NAME:-imbuto-dev-ingest}"

echo "Building ${IMAGE}:${TAG} via Cloud Build…"
gcloud builds submit \
  --project="${PROJECT_ID}" \
  --tag="${IMAGE}:${TAG}" \
  .

echo "Updating Cloud Run Job ${JOB_NAME}…"
gcloud run jobs update "${JOB_NAME}" \
  --project="${PROJECT_ID}" \
  --region="${REGION}" \
  --image="${IMAGE}:${TAG}"

echo "Done. Smoke-run with:"
echo "  gcloud run jobs execute ${JOB_NAME} --project=${PROJECT_ID} --region=${REGION} --wait"
