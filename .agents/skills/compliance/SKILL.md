---
name: compliance
description: Privacy and data protection checklist. Load when the feature handles personal data. Default GDPR framework.
---

# Data Protection & Privacy Rules

> Load this rule when any spec or feature processes personal data (PII, user identifiers, health data, financial data).

## Spec Gate Integration

When validating a spec that handles personal data, verify:

- [ ] Legal basis identified per data type (consent, contract, legitimate interest)
- [ ] Data retention periods specified
- [ ] Data Subject Access Request (DSAR) response path defined
- [ ] Data Processing Agreement (DPA) requirements listed for third-party processors
- [ ] Data minimization: only necessary fields collected

## Legal Basis Per Data Type

| Data Type | Legal Basis | Retention | Justification |
|-----------|------------|-----------|---------------|
| [e.g., email] | [consent/contract/legitimate interest] | [duration] | [why this basis] |

## DSAR Response Checklist

| Right | Implementation | Deadline |
|-------|---------------|----------|
| Access | Export user data in machine-readable format | 30 days (GDPR) |
| Rectification | Allow user to correct their data | 30 days |
| Erasure | Soft-delete + hard-delete after retention | 30 days |
| Portability | JSON/CSV export | 30 days |
| Objection | Opt-out mechanism for processing | 30 days |

## DPA Mandatory Elements

When using third-party data processors (APIs, SaaS, cloud services):

- [ ] Processor identified and documented
- [ ] Data categories shared are specified
- [ ] Processing purposes are limited and documented
- [ ] Sub-processor notification clause present
- [ ] Data transfer mechanism (EU adequacy, SCCs, or equivalent)

## Anti-Patterns

| ❌ Don't | ✅ Do Instead | Why |
|----------|---------------|-----|
| Store PII without legal basis | Document legal basis per field | Legal requirement |
| Log PII in application logs | Redact or pseudonymize in logs | Log access is broader than data access |
| Share data without DPA | Require DPA before integration | Processor liability |
| Retain data indefinitely | Set retention periods, auto-purge | Data minimization principle |
| Use real PII in test/staging | Use synthetic or anonymized data | Test environments have weaker controls |

## Framework Notes

**GDPR (default):** 30-day response deadline, DPO appointment for large-scale processing.
**CCPA:** 45-day response deadline, "Do Not Sell" opt-out required, no DPO requirement.
**LGPD:** Similar to GDPR. DPO equivalent ("Encarregado") required.

> Adapt deadlines and specific requirements based on the applicable jurisdiction.
