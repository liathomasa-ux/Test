---
name: shipping
description: Shipping and deployment rules. Activate when deploying, releasing, setting up feature flags, planning rollbacks, or configuring production monitoring. Covers feature flags, monitoring, rollback plans, and rationalization prevention for deployment decisions.
---

# Shipping & Deploy Rules

> Apply when deploying, releasing, or setting up CI/CD pipelines.

## Rules

| Rule | Detail |
|------|--------|
| Feature flags | Every non-trivial feature gets a kill switch |
| Monitoring | Add monitoring BEFORE launch, not after the first incident |
| Rollback plan | Every deploy must have a documented rollback path |
| Staging ≠ Production | Production has different data, traffic, and edge cases. Monitor after deploy. |

**Full CI/CD pipeline setup:** See `.agents/skills/ci-cd/SKILL.md` for quality gate configuration, deployment strategies, feature flag lifecycle, and rollback workflows.

## Rationalization Prevention

| If you're thinking... | Reality |
|-----------------------|---------|
| "It works in staging, it'll work in production" | Production has different data, traffic patterns, and edge cases. Monitor after deploy. |
| "We don't need feature flags for this" | Every feature benefits from a kill switch. Even "simple" changes can break things. |
| "We'll add monitoring later" | Add it before launch. You can't debug what you can't see. |
| "Rolling back is admitting failure" | Rolling back is responsible engineering. Shipping a broken feature is the failure. |
| "Monitoring is overhead" | Not having monitoring means you discover problems from user complaints instead of dashboards. |

## Red Flags

- Feature deployed without a kill switch or feature flag
- No monitoring/alerting for new production endpoints
- Deploy without a documented rollback plan
- "Works in staging" used as sole verification
- No post-deploy smoke test
