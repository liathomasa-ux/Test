---
name: terraform-gcp
description: >-
  Terraform patterns and constraints for Google Cloud Platform. Activate when working with
  .tf files, google or google-beta provider blocks, terraform plan/apply, GCP modules
  (VPC, GKE, Cloud Run, IAM, Cloud SQL), or infrastructure-as-code for GCP projects.
  Covers module structure, state management, IAM patterns, YAML-driven config, and
  Terraform-specific spec writing constraints.
---

# Terraform (GCP) — Documentation Constraints

> The spec for a Terraform/GCP project MUST cover these points.

## Project Structure

- **Modular architecture:** `modules/` for reusable components, `environments/` for env-specific configs
- Group resources by purpose per file (`network.tf`, `iam.tf`, `storage.tf`), not one-resource-per-file
- Every module follows Standard Module Structure: `main.tf`, `variables.tf`, `outputs.tf`, `versions.tf`, `README.md`
- Separate state per environment — never share a state file between dev/staging/prod

```
infra/
├── modules/
│   ├── vpc/
│   │   ├── main.tf
│   │   ├── variables.tf
│   │   ├── outputs.tf
│   │   └── versions.tf
│   ├── gke/
│   └── cloud-run/
├── environments/
│   ├── dev/
│   │   ├── main.tf          # References modules, reads config.yml
│   │   ├── backend.tf       # GCS backend config for this env
│   │   └── config.yml       # All user inputs — human-readable, no HCL
│   ├── staging/
│   └── prod/
└── versions.tf
```

## Configuration via YAML

All user inputs come from **YAML files**, read by Terraform via `yamldecode()`. Never use `.tfvars` for user-facing configuration. YAML is human-readable, version-controllable, and CI/CD friendly (no `-var-file` flags).

### Pattern

```yaml
# environments/prod/config.yml
project:
  id: my-gcp-project-prod
  region: europe-west1
  zone: europe-west1-b
labels:
  environment: prod
  team: platform
  managed_by: terraform
network:
  vpc_name: main-vpc
  subnets:
    - name: app-subnet
      cidr: 10.0.1.0/24
cloud_run:
  services:
    api:
      image: gcr.io/my-project/api:latest
      cpu: 2
      memory: 1Gi
      min_instances: 1
      max_instances: 10
```

```hcl
# environments/prod/main.tf
locals {
  config = yamldecode(file("${path.module}/config.yml"))
}

module "vpc" {
  source = "../../modules/vpc"

  project_id = local.config.project.id
  vpc_name   = local.config.network.vpc_name
  subnets    = local.config.network.subnets
  labels     = local.config.labels
}

module "cloud_run" {
  source   = "../../modules/cloud-run"
  for_each = local.config.cloud_run.services

  project_id    = local.config.project.id
  service_name  = each.key
  image         = each.value.image
  cpu           = each.value.cpu
  memory        = each.value.memory
  min_instances = each.value.min_instances
  max_instances = each.value.max_instances
  labels        = local.config.labels
}
```

### Rules

- **One `config.yml` per environment** — the single source of truth for that env
- **No secrets in YAML** — use Secret Manager + ephemeral values for passwords/keys
- **Modules accept typed variables** — `yamldecode` feeds into module variables, modules never read YAML directly
- **Validate YAML shape** — use `precondition` blocks to catch missing keys early (`can(local.config.project.id)` pattern)

## Version Pinning

Always pin Terraform (`~> 1.11`), providers (`google ~> 6.5`, `google-beta ~> 6.5`), and module versions. Use pessimistic constraint `~>` for minor version flexibility.

## State Management (GCS)

- **Remote backend** on GCS — never local state
- **Enable versioning** on the state bucket (safety net for corruption/deletion)
- **Enable state locking** (GCS supports natively)
- **Restrict IAM** — only deployment service accounts get read/write
- **Separate bucket or prefix** per environment

```hcl
terraform {
  backend "gcs" {
    bucket = "myproject-terraform-state"
    prefix = "env/prod"
  }
}
```

The spec MUST define:
- State bucket name and location
- Per-environment prefix strategy
- Who/what has access (service accounts only)

## Authentication

- **CI/CD:** Workload Identity Federation — **never download service account keys**
- **Local dev:** `gcloud auth application-default login`
- **Fail fast** if credentials missing — use `precondition` blocks

```hcl
# ❌ NEVER
provider "google" {
  credentials = file("service-account-key.json")
}

# ✅ ALWAYS — Workload Identity or ADC (no explicit credentials)
provider "google" {
  project = var.project_id
  region  = var.region
}
```

## IAM — The Critical Pattern

The spec MUST specify which IAM resource type to use and why.

| Resource | Scope | Authoritative? | Use When |
|----------|-------|----------------|----------|
| `*_iam_member` | Single member + role | **No** | Default — safe, additive. Multiple teams can coexist. |
| `*_iam_binding` | All members of a role | **Yes** | You own ALL members of that role. Removes unlisted members. |
| `*_iam_policy` | Entire resource policy | **Yes** | Greenfield only. Removes ALL unlisted roles + members. |

```hcl
# ✅ Default: _iam_member (safe, additive)
resource "google_project_iam_member" "cloud_run_invoker" {
  project = var.project_id
  role    = "roles/run.invoker"
  member  = "serviceAccount:${google_service_account.app.email}"
}
# ⚠️ Authoritative: _iam_binding — only if you own the entire role
# ❌ Almost never: _iam_policy — replaces EVERYTHING
```

**Rules:**
- Default to `_iam_member` — always
- Never use `_iam_binding` or `_iam_policy` in reusable modules
- Grant roles to **Google Groups**, not individual users
- Prefer resource-level IAM over project-level when possible
- Follow **least privilege** — never `roles/owner` or `roles/editor` for automation

## Modern Terraform Features (2025-2026)

### Ephemeral Values (v1.10+)

Use for secrets that should **never** persist in state or plan files:

```hcl
ephemeral "google_secret_manager_secret_version" "db_password" {
  secret = "projects/${var.project_id}/secrets/db-password"
}

resource "google_sql_database_instance" "main" {
  # write_only argument — value never stored in state
  root_password = ephemeral.google_secret_manager_secret_version.db_password.secret_data
}
```

### `moved` Blocks (Refactoring)

Use to rename or restructure resources **without destroy/recreate**:

```hcl
moved {
  from = google_compute_instance.web
  to   = module.compute.google_compute_instance.web
}
```

- Always `terraform plan` first — verify 0 destructions
- Keep `moved` blocks for ≥1 full deployment cycle across all envs
- Add a comment with date and reason

### `import` Blocks (Adopting Existing Resources)

Use `import { to = <resource> id = "<gcp-id>" }` + `terraform plan -generate-config-out=generated.tf`. Review generated code before committing.

### `check` Blocks (Continuous Validation)

Use `check "name" { data "http" "health" { url = "..." } assert { condition = ... } }` for post-deployment health checks. Non-blocking (warnings, not errors).

### `for_each` > `count`

- **Always `for_each`** for multiple instances — stable keys, no index shifting
- `count` only for conditional creation (`count = var.enable_x ? 1 : 0`)

```hcl
# ✅ for_each — stable addresses
resource "google_compute_instance" "workers" {
  for_each     = toset(var.worker_names)
  name         = each.value
  machine_type = var.machine_type
  zone         = var.zone
}
# ❌ Never count for collections — index shifting destroys resources
```

## Naming & Labeling

Resource names: `lowercase-with-hyphens`. Use `locals { common_labels = { environment, managed_by="terraform", team, project } }` on all billable resources. The spec MUST define the labeling strategy.

## Mandatory Anti-Patterns

The spec MUST list as forbidden:

| ❌ Don't | ✅ Do Instead | Why |
|----------|---------------|-----|
| Local state files | GCS remote backend with locking | Team collaboration, safety |
| Download SA keys (`credentials = file(...)`) | Workload Identity Federation / ADC | Key rotation, security |
| `roles/owner` or `roles/editor` for automation | Granular least-privilege roles | Blast radius |
| `_iam_binding` / `_iam_policy` in modules | `_iam_member` (non-authoritative) | Clobbers other team's permissions |
| `count` for collections | `for_each` with stable keys | Index shifting destroys resources |
| Hardcoded project IDs, regions, zones | `config.yml` + `yamldecode()` | Environment portability |
| `.tfvars` for user inputs | `config.yml` per environment | Human-readable, no HCL knowledge needed |
| Secrets in `.tf`, `.tfvars`, or YAML | Secret Manager + ephemeral values | Secrets leak into state |
| Manual `terraform import` command | Declarative `import {}` blocks | Reviewable, version-controlled |
| Monolithic single-state for entire org | Module per component, state per env | Plan time, blast radius |
| Console changes without IaC follow-up | All changes via Terraform + CI/CD | Configuration drift |

## Security

- No secrets in `.tf`, `.tfvars`, or state — use Secret Manager + ephemeral values
- Workload Identity Federation for CI/CD — zero downloaded keys
- Enable Audit Logging on the state bucket
- Run `checkov` or `tfsec` in CI pipeline
- Validate provider signatures (Terraform does this by default)

## Testing

The spec MUST define the testing strategy:

| Level | Tool | What It Tests |
|-------|------|---------------|
| **Format** | `terraform fmt -check` | Code style consistency |
| **Validate** | `terraform validate` | Syntax and internal consistency |
| **Static analysis** | `checkov`, `tfsec`, `trivy` | Security misconfigurations |
| **Unit test** | `terraform test` (native, v1.6+) | Module logic without deploy |
| **Integration / E2E** | Terratest, Google Blueprint Test | Real deployment in isolated project |
| **Cost** | `infracost` | Cost impact before apply |

```bash
# CI pipeline: fmt → validate → checkov → test → infracost
terraform fmt -check -recursive && terraform validate && checkov -d . && terraform test
```

## Review Checklist (`/code-review`)

- ⛔ SA keys in code or `.tfvars`
- ⛔ `_iam_policy` or `_iam_binding` in a reusable module
- ⛔ `roles/owner` or `roles/editor` for automation
- ⛔ Secrets hardcoded (passwords, API keys, tokens)
- ⛔ State bucket without restricted IAM
- ⚠️ Missing version pins (Terraform, providers, modules)
- ⚠️ `count` for collections instead of `for_each`
- ⚠️ Local backend (no `backend "gcs"` block)
- ⚠️ `google_*_iam_binding` without justification comment
- ⚠️ Missing labels on billable resources
- ⚠️ Hard-coded project IDs, regions, or zones
- ℹ️ Variables/outputs without `description`
- ℹ️ No `check` blocks for post-deployment validation
- ℹ️ Missing `.gitignore` for `.terraform/`, `*.tfstate`

## Build & Lint Commands (`/build-fix`)

```bash
terraform fmt -check -recursive -diff  # Format
terraform init -backend=false           # Init (validate only)
terraform validate                      # Validate
checkov -d . --framework terraform      # Static analysis
terraform plan -out=tfplan              # Plan (always before apply)
terraform apply tfplan                  # Apply (from plan file only)
terraform test                          # Test (native)
infracost breakdown --path .            # Cost estimation
```

### Common Errors

| Error | Cause | Fix |
|-------|-------|-----|
| `Error acquiring the state lock` | Concurrent `apply` or crashed run | `terraform force-unlock <LOCK_ID>` (verify no other run first) |
| `Provider produced inconsistent result` | Provider bug or API race | Pin provider version, retry, or file issue |
| `Cycle detected` | Circular resource dependency | Break cycle with `depends_on` or restructure |
| `Error: Unsupported attribute` | Wrong resource type or API version | Check provider docs for correct attribute name |
| `google: could not find default credentials` | Missing ADC setup | Run `gcloud auth application-default login` |
| `Resource already exists` | Resource created outside Terraform | Use `import {}` block to adopt it |
| `moved block ... does not match` | Moved block references wrong source | Verify the `from` address exists in current state |
