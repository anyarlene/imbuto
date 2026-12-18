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

variable "billing_account_id" {
  type    = string
  default = ""
}

variable "budget_amount_eur" {
  type    = number
  default = 50
}
