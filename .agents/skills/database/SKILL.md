---
name: database
description: Database patterns and constraints. Load when the spec involves database operations, migrations, or data modeling. Default PostgreSQL.
---

# Database Rules

> Load this rule when implementing database operations. Default patterns target PostgreSQL but principles apply broadly.

## Query Patterns

### CTE (Common Table Expressions)

- Prefer CTEs over subqueries for readability
- Name CTEs descriptively (`filtered_users`, not `cte1`)
- One CTE per logical step

### JSONB Patterns (PostgreSQL)

- Use `jsonb` not `json` (indexable, comparable)
- Access with `->` (returns jsonb) and `->>` (returns text)
- Index frequently queried keys: `CREATE INDEX idx_data_type ON table ((data->>'type'))`
- Do NOT store relational data in JSONB — use proper columns

### Timezone Handling

- **Store in UTC** always (`TIMESTAMP WITH TIME ZONE`)
- **Display in local** timezone at the application layer
- Never use `TIMESTAMP WITHOUT TIME ZONE` for user-facing dates

## Access Patterns

- **Read-only by default** — use read replicas or read-only transactions where possible
- **Explicit transactions** for multi-step writes
- **Connection pooling** — never open connections per request

## Performance

### EXPLAIN Workflow

Before optimizing, always run:

```sql
EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT) <your query>;
```

Check for: Seq Scan on large tables, Nested Loop with high row counts, Sort with high memory.

### Indexing Fundamentals

| When | Index Type |
|------|-----------|
| Equality lookups (`WHERE x = ?`) | B-tree (default) |
| Range queries (`WHERE x > ?`) | B-tree |
| Full-text search | GIN |
| JSONB field access | GIN or B-tree on expression |
| Array contains (`@>`) | GIN |

## Migrations

- **One migration per change** — never combine unrelated schema changes
- **Always reversible** — every `up` has a `down`
- **Test migrations** on a copy of production data before applying
- **Never modify a deployed migration** — create a new one

## Anti-Patterns

| ❌ Don't | ✅ Do Instead | Why |
|----------|---------------|-----|
| Use `SELECT *` in production code | List specific columns | Schema changes break queries |
| Store timestamps without timezone | Use `TIMESTAMPTZ` | Timezone bugs are invisible until production |
| Use `json` type | Use `jsonb` | `json` is not indexable or comparable |
| Modify deployed migrations | Create new migration | Breaks environments that already ran it |
| Skip `EXPLAIN` before optimizing | Always `EXPLAIN ANALYZE` first | Guessing at performance is wrong 80% of the time |
