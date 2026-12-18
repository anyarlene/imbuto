# infra/ — GCP with Terraform

This folder is **Infrastructure as Code**: we describe cloud resources in files, then Terraform creates or updates them. Same code for **dev** now and **prd** later (different `.tfvars`).

## What this provisions

| Resource | Purpose (plain language) |
|----------|--------------------------|
| GCS bronze bucket | Private “landing zone” for raw API files |
| BigQuery datasets | Warehouse tables (`raw` + dbt outputs) |
| Runtime service account | Robot user the ingest job runs as (minimal permissions) |
| Cloud Run Job | Starts a container, runs ingest, then stops |
| Cloud Scheduler | Alarm clock that starts the job on a cron |
| Secret Manager | Safe place for future API keys/secrets |
| Budget alert | Email/warning when spend approaches a limit |

Region: `europe-west3`. Naming: `imbuto-${env}-*`.

```mermaid
flowchart TB
  TF[Terraform in infra/] --> GCS[GCS bronze]
  TF --> BQ[BigQuery]
  TF --> SA[Runtime SA]
  TF --> CRJ[Cloud Run Job]
  TF --> SCH[Cloud Scheduler]
  TF --> SM[Secret Manager]
  TF --> BUD[Budget alert]
  SCH -->|invoke| CRJ
  CRJ --> SA
  SA --> GCS
  SA --> BQ
```

## Layout

```text
infra/
  backend.tf          # where Terraform stores its own state
  providers.tf        # which cloud (Google) we talk to
  versions.tf         # Terraform + provider version pins
  main.tf             # wires the modules together
  variables.tf        # inputs (project id, env, …)
  outputs.tf          # useful values after apply
  modules/
    foundation/       # APIs, SA, GCS, BQ, budget
    orchestration/    # Cloud Run Job + Scheduler
  environments/
    dev.tfvars.example
    prd.tfvars.example
```

## Usage (after a GCP project exists)

```bash
cd infra
cp environments/dev.tfvars.example environments/dev.tfvars
# edit project_id, billing_account_id, etc.

terraform init
terraform plan -var-file=environments/dev.tfvars
# terraform apply -var-file=environments/dev.tfvars   # only when you mean to create resources
```

Do not commit real `*.tfvars` if they hold sensitive IDs; keep examples only in git.
