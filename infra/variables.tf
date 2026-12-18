# Inputs you pass in via environments/*.tfvars (or -var on the CLI).

variable "project_id" {
  type        = string
  description = "GCP project id (e.g. imbuto or imbuto-analytics)."
}

variable "region" {
  type        = string
  description = "Primary region (Frankfurt for DE-focused work)."
  default     = "europe-west3"
}

variable "env" {
  type        = string
  description = "Environment name used in resource prefixes (dev|prd)."
  default     = "dev"

  validation {
    condition     = contains(["dev", "prd"], var.env)
    error_message = "env must be dev or prd."
  }
}

variable "name_prefix" {
  type        = string
  description = "Short product prefix for resource names."
  default     = "imbuto"
}

variable "billing_account_id" {
  type        = string
  description = "Billing account id for budget alert (leave empty to skip creating a budget)."
  default     = ""
}

variable "budget_amount_eur" {
  type        = number
  description = "Monthly budget *alert* amount in EUR (warns when spend approaches this; not a spend goal)."
  default     = 20
}

variable "scheduler_cron_wholesale" {
  type        = string
  description = "Cron for wholesale incremental ingest (Europe/Berlin). Default: 06:00 daily."
  default     = "0 6 * * *"
}

variable "scheduler_cron_eurostat" {
  type        = string
  description = "Cron for Eurostat refresh. Default: Monday 07:00."
  default     = "0 7 * * 1"
}

variable "ingest_image" {
  type        = string
  description = "Container image for the Cloud Run Job (Artifact Registry ingest image)."
  # Placeholder until first push; override via tfvars or gcloud run jobs update
  default     = "europe-west3-docker.pkg.dev/imbuto-analytics/imbuto-dev-ingest/ingest:latest"
}
