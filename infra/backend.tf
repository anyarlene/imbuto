# Where Terraform remembers “what already exists in the cloud” (its state file).
# For a team/prod setup: use a GCS bucket (uncomment below) so state is shared + locked.
# terraform {
#   backend "gcs" {
#     bucket = "imbuto-tfstate"
#     prefix = "infra/dev"
#   }
# }

# Local file for early scaffold / solo work (do not commit the .tfstate file).
terraform {
  backend "local" {
    path = "terraform.tfstate"
  }
}
