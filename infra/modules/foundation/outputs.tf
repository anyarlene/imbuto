output "bronze_bucket_name" {
  value = google_storage_bucket.bronze.name
}

output "raw_dataset_id" {
  value = google_bigquery_dataset.raw.dataset_id
}

output "dbt_dataset_id" {
  value = google_bigquery_dataset.dbt.dataset_id
}

output "runtime_service_account_email" {
  value = google_service_account.runtime.email
}

output "artifact_registry_repo" {
  value       = google_artifact_registry_repository.ingest.name
  description = "Artifact Registry repository id for ingest images."
}

output "ingest_image_base" {
  value = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.ingest.repository_id}/ingest"
}
