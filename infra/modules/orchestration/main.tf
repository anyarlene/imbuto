# Orchestration = "when" and "how" the ingest container runs.
# Cloud Scheduler = alarm clock. Cloud Run Job = start container, work, stop.

resource "google_cloud_run_v2_job" "ingest" {
  name     = "${var.prefix}-ingest"
  location = var.region
  project  = var.project_id

  template {
    template {
      service_account = var.runtime_service_account
      timeout         = "1800s" # allow paced Energy-Charts chunks
      max_retries     = 1

      containers {
        image = var.ingest_image

        env {
          name  = "GCS_BRONZE_BUCKET"
          value = var.bronze_bucket_name
        }

        env {
          name  = "GCP_PROJECT_ID"
          value = var.project_id
        }

        env {
          name  = "BQ_RAW_DATASET"
          value = var.raw_dataset_id
        }

        resources {
          limits = {
            cpu    = "1"
            memory = "1Gi"
          }
        }
      }
    }
  }

  labels = var.labels

  # Image tag is updated by build/push (gcloud / CI); Terraform keeps other job config.
  lifecycle {
    ignore_changes = [
      template[0].template[0].containers[0].image,
    ]
  }
}

resource "google_service_account" "scheduler" {
  account_id   = "${var.prefix}-scheduler"
  display_name = "Imbuto scheduler invoker (${var.prefix})"
  project      = var.project_id
}

resource "google_cloud_run_v2_job_iam_member" "scheduler_invoker" {
  project  = var.project_id
  location = var.region
  name     = google_cloud_run_v2_job.ingest.name
  role     = "roles/run.invoker"
  member   = "serviceAccount:${google_service_account.scheduler.email}"
}

# Daily wholesale-focused pipeline (still runs full pipeline mode=all for v1 simplicity)
resource "google_cloud_scheduler_job" "wholesale" {
  name             = "${var.prefix}-wholesale"
  description      = "Daily ingest pipeline (Energy-Charts + sync)"
  schedule         = var.scheduler_cron_wholesale
  time_zone        = "Europe/Berlin"
  attempt_deadline = "1800s"
  region           = var.region
  project          = var.project_id

  http_target {
    http_method = "POST"
    uri         = "https://${var.region}-run.googleapis.com/apis/run.googleapis.com/v1/namespaces/${var.project_id}/jobs/${google_cloud_run_v2_job.ingest.name}:run"

    oauth_token {
      service_account_email = google_service_account.scheduler.email
    }
  }

  depends_on = [google_cloud_run_v2_job_iam_member.scheduler_invoker]
}

resource "google_cloud_scheduler_job" "eurostat" {
  name             = "${var.prefix}-eurostat"
  description      = "Weekly ingest pipeline (includes Eurostat + sync)"
  schedule         = var.scheduler_cron_eurostat
  time_zone        = "Europe/Berlin"
  attempt_deadline = "1800s"
  region           = var.region
  project          = var.project_id

  http_target {
    http_method = "POST"
    uri         = "https://${var.region}-run.googleapis.com/apis/run.googleapis.com/v1/namespaces/${var.project_id}/jobs/${google_cloud_run_v2_job.ingest.name}:run"

    oauth_token {
      service_account_email = google_service_account.scheduler.email
    }
  }

  depends_on = [google_cloud_run_v2_job_iam_member.scheduler_invoker]
}
