output "bronze_bucket_name" {
  value       = module.foundation.bronze_bucket_name
  description = "GCS bronze bucket."
}

output "raw_dataset_id" {
  value       = module.foundation.raw_dataset_id
  description = "BigQuery raw dataset id."
}

output "runtime_service_account_email" {
  value       = module.foundation.runtime_service_account_email
  description = "Service account used by Cloud Run Job."
}

output "ingest_job_name" {
  value       = module.orchestration.ingest_job_name
  description = "Cloud Run Job name."
}

output "ingest_image_base" {
  value       = module.foundation.ingest_image_base
  description = "Base image path in Artifact Registry (append :tag when pushing)."
}
