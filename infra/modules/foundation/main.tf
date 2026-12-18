# Foundation = the durable data + identity pieces.
# Plain language: turn on Google APIs, create a robot user, a private file bucket,
# BigQuery datasets, a secret placeholder, and an optional spend alert.

# Look up the numeric project number (needed by some APIs, e.g. budgets).
data "google_project" "current" {
  project_id = var.project_id
}

# Turn on the Google Cloud APIs we need (like enabling features on the project).
resource "google_project_service" "services" {
  for_each = toset([
    "bigquery.googleapis.com",
    "storage.googleapis.com",
    "run.googleapis.com",
    "cloudscheduler.googleapis.com",
    "secretmanager.googleapis.com",
    "iam.googleapis.com",
    "cloudresourcemanager.googleapis.com",
    "artifactregistry.googleapis.com",
    "cloudbuild.googleapis.com",
    "billingbudgets.googleapis.com",
  ])

  project            = var.project_id
  service            = each.key
  disable_on_destroy = false # keep APIs on even if we destroy other resources
}

# Robot account the ingest job will run as (not your personal Google login).
resource "google_service_account" "runtime" {
  account_id   = "${var.prefix}-runtime"
  display_name = "Imbuto ingest runtime (${var.prefix})"
  project      = var.project_id

  depends_on = [google_project_service.services]
}

# Docker image registry for the Cloud Run Job
resource "google_artifact_registry_repository" "ingest" {
  location      = var.region
  repository_id = "${var.prefix}-ingest"
  description   = "Imbuto ingest Cloud Run Job images"
  format        = "DOCKER"
  project       = var.project_id
  labels        = var.labels

  depends_on = [google_project_service.services]
}

# Let the runtime SA pull images from this registry
resource "google_artifact_registry_repository_iam_member" "runtime_reader" {
  project    = var.project_id
  location   = var.region
  repository = google_artifact_registry_repository.ingest.name
  role       = "roles/artifactregistry.reader"
  member     = "serviceAccount:${google_service_account.runtime.email}"
}

# Private landing zone for raw API JSON files ("bronze").
resource "google_storage_bucket" "bronze" {
  name                        = "${var.prefix}-bronze"
  location                    = var.region
  project                     = var.project_id
  uniform_bucket_level_access = true  # simpler, safer IAM model
  public_access_prevention    = "enforced" # never accidentally public
  force_destroy               = false # refuse to delete if objects still exist

  versioning {
    enabled = true # keep old object versions if we overwrite by mistake
  }

  labels = var.labels

  depends_on = [google_project_service.services]
}

# Let the runtime SA create/update/delete objects in bronze only.
resource "google_storage_bucket_iam_member" "runtime_bronze_admin" {
  bucket = google_storage_bucket.bronze.name
  role   = "roles/storage.objectAdmin"
  member = "serviceAccount:${google_service_account.runtime.email}"
}

# Where loaded raw tables live before dbt cleans them.
resource "google_bigquery_dataset" "raw" {
  dataset_id                 = replace("${var.prefix}_raw", "-", "_")
  project                    = var.project_id
  location                   = var.region
  delete_contents_on_destroy = false
  labels                     = var.labels

  depends_on = [google_project_service.services]
}

# Dataset for dbt-managed schemas (staging / marts can live under this project dataset).
resource "google_bigquery_dataset" "dbt" {
  dataset_id                 = replace("${var.prefix}_dbt", "-", "_")
  project                    = var.project_id
  location                   = var.region
  delete_contents_on_destroy = false
  labels                     = var.labels

  depends_on = [google_project_service.services]
}

resource "google_bigquery_dataset_iam_member" "runtime_raw_editor" {
  dataset_id = google_bigquery_dataset.raw.dataset_id
  project    = var.project_id
  role       = "roles/bigquery.dataEditor"
  member     = "serviceAccount:${google_service_account.runtime.email}"
}

# Needed to run load/query jobs in BigQuery (separate from data edit rights).
resource "google_project_iam_member" "runtime_job_user" {
  project = var.project_id
  role    = "roles/bigquery.jobUser"
  member  = "serviceAccount:${google_service_account.runtime.email}"
}

# Placeholder secret so the pattern exists before we need real API keys.
resource "google_secret_manager_secret" "placeholder" {
  secret_id = "${var.prefix}-ingest-config"
  project   = var.project_id

  replication {
    auto {}
  }

  labels = var.labels

  depends_on = [google_project_service.services]
}

resource "google_secret_manager_secret_iam_member" "runtime_secret_accessor" {
  project   = var.project_id
  secret_id = google_secret_manager_secret.placeholder.secret_id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.runtime.email}"
}

# Optional monthly budget (skipped if billing_account_id is empty).
# Uses google-beta; projects filter must be projects/PROJECT_NUMBER.
resource "google_billing_budget" "monthly" {
  provider = google-beta
  count    = var.billing_account_id == "" ? 0 : 1

  billing_account = var.billing_account_id
  display_name    = "${var.prefix}-monthly"

  budget_filter {
    projects = ["projects/${data.google_project.current.number}"]
  }

  amount {
    specified_amount {
      currency_code = "EUR"
      units         = tostring(floor(var.budget_amount_eur))
    }
  }

  # Warn at 50%, 90%, and 100% of the budget
  threshold_rules {
    threshold_percent = 0.5
  }
  threshold_rules {
    threshold_percent = 0.9
  }
  threshold_rules {
    threshold_percent = 1.0
  }
}
