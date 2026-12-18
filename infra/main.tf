# Root wiring: call the two modules and pass shared settings into them.
# Think of this file as the "table of contents" for our cloud setup.

locals {
  # e.g. imbuto-dev — used in almost every resource name
  prefix = "${var.name_prefix}-${var.env}"
  labels = {
    project     = var.name_prefix
    environment = var.env
    managed_by  = "terraform" # tool that created the resource (not the folder name)
  }
}

# Storage, BigQuery, service account, APIs, budget
module "foundation" {
  source = "./modules/foundation"

  project_id         = var.project_id
  region             = var.region
  prefix             = local.prefix
  labels             = local.labels
  billing_account_id = var.billing_account_id
  budget_amount_eur  = var.budget_amount_eur
}

# Cloud Run Job + Cloud Scheduler (the "alarm clock + worker")
module "orchestration" {
  source = "./modules/orchestration"

  project_id               = var.project_id
  region                   = var.region
  prefix                   = local.prefix
  labels                   = local.labels
  runtime_service_account  = module.foundation.runtime_service_account_email
  ingest_image             = var.ingest_image
  scheduler_cron_wholesale = var.scheduler_cron_wholesale
  scheduler_cron_eurostat  = var.scheduler_cron_eurostat
  bronze_bucket_name       = module.foundation.bronze_bucket_name
  raw_dataset_id           = module.foundation.raw_dataset_id
}
