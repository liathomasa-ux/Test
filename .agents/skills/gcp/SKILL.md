---
name: gcp
description: Google Cloud Platform conventions and constraints. Activate when working with GCP services, Cloud Run, Cloud SQL, Pub/Sub, IAM, gcloud CLI, or reviewing GCP infrastructure. Covers GCP-specific security, IAM patterns, and service configuration.
---

# Google Cloud Platform — Product Knowledge

> When working on a GCP project, install and reference the official Google Cloud agent skills for product-specific guidance. These supplement (not replace) existing SC skills like `terraform-gcp` and `security-review`.

## Detection

Activate this rule when ANY of these are present:
- Terraform `google` or `google-beta` provider
- `gcloud` CLI commands
- GCP service names (Cloud Run, GKE, BigQuery, Pub/Sub, Cloud SQL, etc.)
- Project references to GCP console, APIs, or SDKs
- `google-cloud-*` dependencies in package files

## Installation

Check if `.agents/skills/` contains `google-cloud-*` or `cloud-run-*` or `gke-*` directories. If not, install:

```bash
npx -y skills add google/skills --agent antigravity --agent gemini-cli -y
```

> ⚠️ **Agent flags are required.** Without `--agent antigravity --agent gemini-cli`, the Skills CLI may install to a `.skills/` directory that Antigravity does not discover. Skills must land in `.agents/skills/` to be visible.

Always install AT LEAST these baseline skills:
- `google-cloud-waf-security` — WAF Security pillar (IAM, VPC Controls, SCC, Binary Auth, zero trust)
- `google-cloud-waf-reliability` — WAF Reliability pillar (SLO/SLI, redundancy, graceful degradation)
- `google-cloud-waf-cost-optimization` — WAF Cost pillar (FinOps, labeling, CUDs, Recommender)
- `google-cloud-recipe-auth` — Full auth taxonomy (ADC, WIF, service accounts, IAP, OIDC)

Then install additional skills based on the project's actual stack:

| If the project uses... | Also install |
|------------------------|-------------|
| Cloud Run | `cloud-run-basics` |
| GKE / Kubernetes | `gke-basics` (includes 17 reference docs) |
| Cloud SQL | `cloud-sql-basics` |
| AlloyDB | `alloydb-basics` |
| BigQuery | `bigquery-basics` |
| Firebase | `firebase-basics` |
| VPC, networking, firewalls | `google-cloud-networking-observability` |
| Gemini API, Vertex AI | `gemini-api-basics` |

> When in doubt, install it. Skills use progressive disclosure — unused skills cost nothing at runtime.

After installation, the Google skills live alongside SC skills in `.agents/skills/`. They are version-controlled with the project (not gitignored) since `install.sh` manages SC skills separately.

Add `skills-lock.json` to `.gitignore` — it's a local Skills CLI cache, not project configuration.

> **Upstream is actively developed.** The `google/skills` repository adds new skills regularly. The lists above may not be exhaustive — browse https://github.com/google/skills for the latest inventory. When installing, also check for skills not listed here that match the project's stack.

## Stage Mapping

| SC Stage | Google Skills to Reference |
|----------|--------------------------|
| 🔬 DISCOVER | All WAF skills (architecture assessment questions), Auth recipe |
| 🎯 STRATEGY | WAF Security + Reliability + Cost (validation checklists inform requirements) |
| 📋 SPEC | Cloud Run, GKE (product-specific implementation patterns and constraints) |
| ⚡ BUILD | Cloud Run, GKE, Auth (deployment commands, IaC references, troubleshooting) |
| 🔍 VERIFY | WAF Security validation checklist, Networking Observability |

## Relationship to Existing Rules

| Existing Rule | Covers | Google Skills Add |
|---------------|--------|-------------------|
| `security-review` skill | Code-level (OWASP, XSS, secrets, injection) | GCP infra security (VPC Service Controls, IAP, Binary Auth, SCC, SAIF) |
| `terraform-gcp` skill | Terraform patterns (modules, state, IAM resources, YAML config) | Runtime product knowledge (deploy commands, golden paths, reference docs) |

> **Boundary:** `terraform-gcp` skill = HOW to write the Terraform. Google skills = WHAT to build and WHY (product best practices, architecture patterns, validation checklists).

## Reading Skills (Progressive Disclosure)

1. Read only the `SKILL.md` YAML frontmatter `description` field first (~1 line)
2. Load full `SKILL.md` when the task matches the description
3. Load specific `references/*.md` files only when the topic requires deep knowledge (e.g., GKE networking, GKE security)

> ⚠️ Never load all reference files at once. GKE alone has 17 — load only the one matching the current task.

## Anti-Patterns

| ❌ Don't | ✅ Do Instead | Why |
|----------|---------------|-----|
| Copy google/skills content into SC rules | Reference installed `.agents/skills/` | Upstream maintenance — Google updates these |
| Load all skill references at session start | Progressive disclosure (description → SKILL.md → specific reference) | Token budget |
| Use google/skills as enforcement gates | Use SC gates (`security-review` skill, `verify.py`, `spec_precheck.py`) | Google skills are knowledge, not enforcement |
| Skip DISCOVER because skills exist | Still web-search for latest API docs | Skills can lag behind API changes |
