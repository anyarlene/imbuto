output "ingest_job_name" {
  value = google_cloud_run_v2_job.ingest.name
}

output "scheduler_service_account_email" {
  value = google_service_account.scheduler.email
}
