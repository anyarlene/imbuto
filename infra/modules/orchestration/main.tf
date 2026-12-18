# Orchestration = "when" and "how" the ingest container runs.
# Cloud Scheduler = alarm clock. Cloud Run Job = start container, work, stop.

# The worker: a container job that will run our Python ingest (image set later by CI).
resource "google_cloud_run_v2_job" "ingest" {
  name     = "${var.prefix}-ingest"
  location = var.region
  project  = var.project_id

  template {
    template {
      service_account = var.runtime_service_account

      containers {
        image = var.ingest_image

        # Pass bucket name into the container as an environment variable
        env {
          name  = "GCS_BRONZE_BUCKET"
          value = var.bronze_bucket_name
        }

        env {
          name  = "IMBUTO_ENV"
          # last part of prefix, e.g. "dev" from "imbuto-dev"
          value = split("-", var.prefix)[length(split("-", var.prefix)) - 1]
        }
      }
    }
  }

  labels = var.labels

  lifecycle {
    ignore_changes = [
      # CI will bump the image tag; Terraform should not fight that on every apply
      template[0].template[0].containers[0].image,
    ]
  }
}

# Separate robot account used only to *start* the job (least privilege).
resource "google_service_account" "scheduler" {
  account_id   = "${var.prefix}-scheduler"
  display_name = "Imbuto scheduler invoker (${var.prefix})"
  project      = var.project_id
}

# Allow the scheduler SA to invoke (start) the Cloud Run Job.
resource "google_cloud_run_v2_job_iam_member" "scheduler_invoker" {
  project  = var.project_id
  location = var.region
  name     = google_cloud_run_v2_job.ingest.name
  role     = "roles/run.invoker"
  member   = "serviceAccount:${google_service_account.scheduler.email}"
}

# Daily wholesale ingest (Energy-Charts), Europe/Berlin time.
resource "google_cloud_scheduler_job" "wholesale" {
  name             = "${var.prefix}-wholesale"
  description      = "Daily Energy-Charts wholesale ingest"
  schedule         = var.scheduler_cron_wholesale
  time_zone        = "Europe/Berlin"
  attempt_deadline = "320s"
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

# Weekly Eurostat refresh (source data is slower-moving).
resource "google_cloud_scheduler_job" "eurostat" {
  name             = "${var.prefix}-eurostat"
  description      = "Weekly Eurostat affordability ingest"
  schedule         = var.scheduler_cron_eurostat
  time_zone        = "Europe/Berlin"
  attempt_deadline = "320s"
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
