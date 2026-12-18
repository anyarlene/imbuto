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

variable "raw_dataset_id" {
  type        = string
  description = "BigQuery raw dataset id passed into the job as BQ_RAW_DATASET."
}
