variable "project_id" {
  type = string
}

variable "region" {
  type = string
}

variable "prefix" {
  type = string
}

variable "labels" {
  type = map(string)
}

variable "runtime_service_account" {
  type = string
}

variable "ingest_image" {
  type = string
}

variable "scheduler_cron_wholesale" {
  type = string
}

variable "scheduler_cron_eurostat" {
  type = string
}

variable "bronze_bucket_name" {
  type = string
}
