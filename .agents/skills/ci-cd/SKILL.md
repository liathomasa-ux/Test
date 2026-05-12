---
name: ci-cd
description: Automates CI/CD pipeline setup and deployment strategy. Use when setting up build pipelines, configuring quality gates, establishing deployment strategies, or debugging CI failures. Enforces the quality gates defined in the SC verification loop.
---

# CI/CD and Automation

## Overview

Automate quality gates so that no change reaches production without passing tests, lint, type checking, and build. CI/CD is the enforcement mechanism for the 🔍 VERIFY stage — it catches what humans and agents miss, consistently on every single change.

> **SC Integration:** CI/CD is the structural enforcement layer for the Verify Gate. What `verify.py` does locally, CI does on every push. The quality gate pipeline below mirrors the Verify Gate checklist.

**Shift Left:** Catch problems as early in the pipeline as possible. A bug caught in linting costs minutes; the same bug caught in production costs hours.

**Faster is Safer:** Smaller batches and more frequent releases reduce risk, not increase it. A deployment with 3 changes is easier to debug than one with 30.

## When to Use

- Setting up a new project's CI pipeline
- Adding or modifying automated checks
- Configuring deployment pipelines
- When a change should trigger automated verification
- Debugging CI failures

## The Quality Gate Pipeline

Every change goes through these gates before merge:

```
Pull Request Opened
    │
    ▼
┌─────────────────┐
│   LINT CHECK     │  Language-specific linter
│   ↓ pass         │
│   TYPE CHECK     │  Static type analysis
│   ↓ pass         │
│   UNIT TESTS     │  Fast, isolated tests
│   ↓ pass         │
│   BUILD          │  Production build
│   ↓ pass         │
│   INTEGRATION    │  API/DB tests
│   ↓ pass         │
│   E2E (optional) │  Browser/API end-to-end
│   ↓ pass         │
│   SECURITY AUDIT │  Dependency + secrets scan
│   ↓ pass         │
│   BUNDLE SIZE    │  Size budget check (if frontend)
└─────────────────┘
    │
    ▼
  Ready for review
```

**No gate can be skipped.** If lint fails, fix lint — don't disable the rule. If a test fails, fix the code — don't skip the test.

## Pipeline Configuration

### Minimal CI (GitHub Actions)

```yaml
# .github/workflows/ci.yml
name: CI

on:
  pull_request:
    branches: [main]
  push:
    branches: [main]

jobs:
  quality:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - uses: actions/setup-node@v4
        with:
          node-version: '22'
          cache: 'npm'

      - name: Install dependencies
        run: npm ci

      - name: Lint
        run: npm run lint

      - name: Type check
        run: npx tsc --noEmit

      - name: Test
        run: npm test -- --coverage

      - name: Build
        run: npm run build

      - name: Security audit
        run: npm audit --audit-level=high
```

### With Database Integration Tests

```yaml
  integration:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:16
        env:
          POSTGRES_DB: testdb
          POSTGRES_USER: ci_user
          POSTGRES_PASSWORD: ${{ secrets.CI_DB_PASSWORD }}
        ports:
          - 5432:5432
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5

    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: '22', cache: 'npm' }
      - run: npm ci
      - name: Run migrations
        run: npx prisma migrate deploy
        env:
          DATABASE_URL: postgresql://ci_user:${{ secrets.CI_DB_PASSWORD }}@localhost:5432/testdb
      - name: Integration tests
        run: npm run test:integration
        env:
          DATABASE_URL: postgresql://ci_user:${{ secrets.CI_DB_PASSWORD }}@localhost:5432/testdb
```

> **Note:** Even for CI-only test databases, use GitHub Secrets for credentials — not hardcoded values.

### Cloud Run Deployment (GCP)

```yaml
  deploy:
    needs: [quality, integration]
    runs-on: ubuntu-latest
    if: github.ref == 'refs/heads/main'
    steps:
      - uses: actions/checkout@v4
      - uses: google-github-actions/auth@v2
        with:
          credentials_json: ${{ secrets.GCP_SA_KEY }}
      - uses: google-github-actions/setup-gcloud@v2
      - name: Deploy to Cloud Run
        run: |
          gcloud run deploy $SERVICE_NAME \
            --source . \
            --region $REGION \
            --allow-unauthenticated
```

## Deployment Strategies

### Preview Deployments

Every PR gets a preview deployment for manual testing:

```yaml
deploy-preview:
  runs-on: ubuntu-latest
  if: github.event_name == 'pull_request'
  steps:
    - uses: actions/checkout@v4
    - name: Deploy preview
      run: npx vercel --token=${{ secrets.VERCEL_TOKEN }}
```

### Feature Flag Lifecycle

Feature flags decouple deployment from release:

```
Create → Enable for testing → Canary (1%) → Rollout (10%, 50%, 100%) → Remove flag + dead code
```

| Phase | Action |
|-------|--------|
| Create | Add flag with default OFF. Set cleanup date. |
| Test | Enable for internal team |
| Canary | Enable for 1% of users, monitor |
| Rollout | Gradual increase: 10% → 50% → 100% |
| Cleanup | Remove flag, remove dead code branch. **Flags that live forever become tech debt.** |

### Staged Rollouts

```
PR merged to main
    │
    ▼
  Staging deployment (auto)
    │ Manual verification / smoke test
    ▼
  Production deployment (manual trigger or auto after staging)
    │
    ▼
  Monitor for errors (15-minute window)
    │
    ├── Errors detected → Rollback
    └── Clean → Done
```

### Rollback Decision Thresholds

Within the 15-minute monitoring window, rollback immediately if ANY threshold is breached:

| Signal | Threshold | Action |
|--------|-----------|--------|
| Error rate | > 2× baseline | Rollback immediately |
| P95 latency | > +50% vs baseline | Rollback immediately |
| Memory usage | > 90% for 5 min | Rollback immediately |
| 5xx rate | > 1% of requests | Rollback immediately |
| Smoke test | Any endpoint fails | Rollback immediately |

If no threshold breached after 15 min → declare stable. If uncertain → rollback. **Rollback is responsible engineering, not failure.**

### Rollback Plan

Every deployment MUST have a documented rollback path:

```yaml
# Manual rollback workflow
name: Rollback
on:
  workflow_dispatch:
    inputs:
      version:
        description: 'Version to rollback to'
        required: true

jobs:
  rollback:
    runs-on: ubuntu-latest
    steps:
      - name: Rollback deployment
        run: |
          # Platform-specific rollback command
          gcloud run services update-traffic $SERVICE --to-revisions=${{ inputs.version }}=100
```

## Environment Management

```
.env.example       → Committed (template for developers)
.env                → NOT committed (local development)
.env.test           → Committed (test environment, no real secrets)
CI secrets          → Stored in GitHub Secrets / vault
Production secrets  → Stored in deployment platform / vault
```

⛔ CI should never have production secrets. Use separate secrets for CI testing.

## CI Optimization

When the pipeline exceeds 10 minutes, apply in order of impact:

```
Slow CI pipeline?
├── Cache dependencies
│   └── Use actions/cache or setup-node cache option
├── Run jobs in parallel
│   └── Split lint, typecheck, test, build into separate parallel jobs
├── Only run what changed
│   └── Use path filters to skip unrelated jobs (e.g., skip e2e for docs-only PRs)
├── Use matrix builds
│   └── Shard test suites across multiple runners
├── Optimize the test suite
│   └── Remove slow tests from the critical path, run on schedule instead
└── Use larger runners
    └── Larger runners or self-hosted for CPU-heavy builds
```

## Branch Protection Rules

| Rule | Setting |
|------|---------|
| Required reviews | ≥ 1 approval before merge |
| Required status checks | CI must pass before merge |
| Branch protection | No force-pushes to main |
| Auto-merge | If all checks pass and approved, merge automatically |

## Feeding CI Failures Back to Agents

The power of CI with AI agents is the feedback loop:

```
CI fails → Copy failure output → Feed to agent with context → Agent fixes → Push → CI re-runs
```

| Failure Type | Agent Action |
|---|---|
| Lint failure | Run linter with `--fix`, commit |
| Type error | Read error location, fix the type |
| Test failure | Follow `/self-debug` or `/trace` workflow |
| Build error | Check config and dependencies |
| Security audit | Update vulnerable dependency |

## Rationalization Prevention

| If you're thinking... | Reality |
|-----------------------|---------|
| "CI is too slow" | Optimize the pipeline (see CI Optimization), don't skip it. A 5-minute pipeline prevents hours of debugging. |
| "This change is trivial, skip CI" | Trivial changes break builds. CI is fast for trivial changes anyway. |
| "The test is flaky, just re-run" | Flaky tests mask real bugs and waste everyone's time. Fix the flakiness. |
| "We'll add CI later" | Projects without CI accumulate broken states. Set it up on day one. |
| "Manual testing is enough" | Manual testing doesn't scale and isn't repeatable. Automate what you can. |
| "We don't need staging" | Production has different data, traffic, and edge cases. Staging catches issues before users do. |

## Red Flags

- No CI pipeline in the project
- CI failures ignored or silenced
- Tests disabled in CI to make the pipeline pass
- Production deploys without staging verification
- No rollback mechanism
- Secrets stored in code or CI config files (not secrets manager)
- Long CI times (>10 min) with no optimization effort
- Force-pushes to shared/protected branches
- Feature flags without cleanup dates

## Verification

After setting up or modifying CI:

- [ ] All quality gates present (lint, types, tests, build, security audit)
- [ ] Pipeline runs on every PR and push to main
- [ ] Failures block merge (branch protection configured)
- [ ] CI results feed back into the development loop
- [ ] Secrets stored in secrets manager, not in code
- [ ] Deployment has a documented rollback mechanism
- [ ] Pipeline runs in under 10 minutes
- [ ] Feature flags have cleanup dates
