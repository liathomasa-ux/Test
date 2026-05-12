---
name: sentrux
description: Sentrux architectural structural governance tool. Activate when working with .sentrux/rules.toml, running structural analysis, checking architectural health, configuring layers and boundaries, or using sentrux MCP tools. Covers CLI reference, rules customization, and integration with STRATEGY/BUILD/VERIFY stages.
---

# Sentrux — Architectural Structural Governance

> Sentrux is a pre-installed tool. Do NOT research it. This rule IS the documentation.

## What It Is

Sentrux is a structural analysis tool (Rust, single binary at `~/.local/bin/sentrux`) that scans codebases for architectural health. It uses tree-sitter to parse **52 languages** and computes a quality signal (0–10000) from 5 root-cause metrics: modularity, acyclicity, depth, equality, redundancy.

It is orthogonal to behavioral checks (build, lint, test). Those verify correctness; sentrux verifies structure.

## When It Activates

Sentrux is **opt-in per project.** It activates when `.sentrux/rules.toml` exists.

| Stage | What Happens |
|-------|-------------|
| **STRATEGY** | Customize `.sentrux/rules.toml` layers/boundaries to match the decided architecture (exit criterion in `strategy-stage.md`) |
| **BUILD** | Run `sentrux check .` after tests pass (step 4 in `build-execution.md`) to catch structural drift early |
| **VERIFY** | `verify.py` runs P7_Architecture automatically — `sentrux check` (rules) + `sentrux gate` (regression) |

## CLI Reference

```bash
sentrux check .              # Enforce rules.toml constraints (exit 0/1)
sentrux gate --save .        # Save quality baseline
sentrux gate .               # Compare against baseline (regression detection)
~/.local/bin/sentrux check . # Full path (if not in PATH)
```

## MCP Tools (if configured in Antigravity)

- `sentrux.scan` — full structural scan with quality signal
- `sentrux.check_rules` — rules enforcement
- `sentrux.health` — quick health summary

## Customizing rules.toml

The template at `.agents/templates/sentrux-rules.toml` ships with global constraints only (quality floor, complexity limits). **Layers and boundaries are commented out** because they're project-specific.

### Layer Ordering Convention

```
lower order  = higher level (app/presentation, closer to user)
higher order = foundational (domain, shared types)
```

High layers (low order) MAY depend on foundational layers (high order). **NOT the reverse.**

### Example: Go project with cmd/handler/service/domain

```toml
[constraints]
min_quality = 0.65
max_cycles = 0
max_cc = 20
max_fn_lines = 80
no_god_files = true

[[layers]]
name = "cmd"
paths = ["cmd/**"]
order = 0

[[layers]]
name = "handler"
paths = ["internal/handler/**"]
order = 1

[[layers]]
name = "service"
paths = ["internal/service/**"]
order = 2

[[layers]]
name = "domain"
paths = ["internal/domain/**"]
order = 3

[[boundaries]]
from = "internal/domain/**"
to = "internal/handler/**"
reason = "Domain must not depend on handlers (DIP violation)"
```

### How to Customize for a New Project

1. Read the project's architecture (from specs, Blueprint, or directory structure)
2. Identify layers: what's presentation, what's business logic, what's foundational
3. Define `[[layers]]` with `paths` matching the project's package layout
4. Define `[[boundaries]]` for dependency direction constraints
5. Run `sentrux check .` to validate
6. Run `sentrux gate --save .` to set the baseline

## Anti-Patterns

| ❌ Don't | ✅ Do Instead |
|----------|---------------|
| Research sentrux from the web | Use this rule — it's pre-evaluated and installed |
| Skip layer customization | Define layers matching your architecture in STRATEGY |
| Ignore P7 failures in VERIFY | Fix violations — they compound across sessions |
| Define layers that don't match real directories | Use `find . -type d` to verify paths exist |
| Set min_quality above current score | Start at 0.65, raise as architecture improves |
