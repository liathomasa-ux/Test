---
name: api-design
description: REST API design rules and endpoint checklist. Activate when building, modifying, or reviewing API endpoints, designing REST APIs, defining error envelopes, or planning API versioning and migration. Covers endpoint checklist, design principles, and rationalization prevention.
---

# API Design Rules

> Apply when building, modifying, or reviewing API endpoints.

## Endpoint Checklist

Before shipping a new endpoint:

- [ ] Resource URL follows naming conventions (plural, kebab-case, no verbs)
- [ ] Correct HTTP method (GET reads, POST creates, PUT replaces, PATCH updates, DELETE removes)
- [ ] Appropriate status codes (201 Created, 204 No Content, 404/422/409 — not 200 for everything)
- [ ] Input validated with schema (Zod, go-playground/validator, Pydantic)
- [ ] Error responses follow this exact envelope:
  ```json
  { "error": { "code": "RESOURCE_NOT_FOUND", "message": "Human-readable description", "details": {} } }
  ```
  `code` = SCREAMING_SNAKE_CASE machine-readable. `message` = English, user-facing. `details` = optional debug object (no secrets).
- [ ] Pagination for list endpoints (cursor for large/public, offset for admin/small)
- [ ] Authentication required (or explicitly marked as public with rationale)
- [ ] Authorization checked at resource level (user can only access their own resources)
- [ ] Rate limiting configured (tiered: anonymous < authenticated < internal)
- [ ] Response does not leak internals (no stack traces, SQL errors, or internal IDs)
- [ ] Consistent naming with existing endpoints (camelCase vs snake_case — pick one)
- [ ] Versioning: max 2 active versions, `Sunset` header on deprecated, 410 Gone after sunset
- [ ] Documented (OpenAPI/Swagger spec updated)

## Design Principles

| Rule | Detail |
|------|--------|
| Contracts first | Define types and interfaces before implementation. Types ARE documentation. |
| Pagination | Every list endpoint must support pagination from day one |
| Versioning | Design for extension. Breaking changes require versioning. |
| Internal APIs | Internal consumers are still consumers. Contracts prevent coupling. |
| Migration | When changing an API: (1) add new field/version, (2) notify consumers, (3) deprecate old with `Sunset` header, (4) remove after sunset date. Never remove without a sunset period. |

## Rationalization Prevention

| If you're thinking... | Reality |
|-----------------------|---------|
| "We'll document the API later" | The types ARE the documentation. Define them first. |
| "We don't need pagination for now" | You will the moment someone has 100+ items. Add it from the start. |
| "Internal APIs don't need contracts" | Internal consumers are still consumers. Contracts enable parallel work. |
| "We'll version the API when we need to" | Breaking changes without versioning break consumers. Design for extension. |
| "Nobody uses that undocumented behavior" | Hyrum's Law: if it's observable, somebody depends on it. |

## Red Flags

- List endpoint without pagination
- API change that breaks existing consumers without version bump
- No type definitions for request/response schemas
- Undocumented endpoints in production
- PUT used where PATCH is appropriate (forcing full-object replacement)
