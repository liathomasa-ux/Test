---
name: cross-spec-validator
description: Validate coherence across multiple specs in a multi-spec project. Detects contradictions, phantom references, and broken conventions that spec-gate cannot see. Activate when a project has 3+ module specs in docs/specs/, when running /validate-cross-spec, before the final /spec-gate that precedes BUILD in any multi-spec project, or when the user mentions cross-spec, spec consistency, spec coherence, inter-spec validation, specs contradict each other, specs are drifting, which spec defines X, or is this constant declared anywhere. Also activate during the SPEC stage when 3+ module specs exist. If the project has fewer than 3 specs or no Master Spec, this skill does not activate. Supports Python, Rust, C++, PHP, Java, Kotlin, Go, GDScript, TypeScript, Swift, and Terraform.
---

# /validate-cross-spec — Cross-Spec Validation

**Problem:** A pack of individually spec-gate-passing specs can be globally incoherent. Naming drift, singleton mismatches, bitfield collisions, coverage gaps, and dependency cycles only surface at BUILD time, where they cost 10x more to fix.

**Solution:** Six deterministic checks that validate cross-spec coherence, each backed by an enforcement script. Language-agnostic — all patterns are configurable via `.agents/cross-spec.config.yml`.

---

## When to Run

| Trigger | Condition |
|---------|-----------|
| **Automatic** | During 📋 SPEC stage, when ≥3 module specs exist in `docs/specs/` (or equivalent structure) |
| **Manual** | User says `/validate-cross-spec` |
| **Mandatory** | Before the final `/spec-gate` that precedes ⚡ BUILD |
| **Skip** | Project has <3 specs or no Master Spec → standard spec-gate suffices |

---

## Step 0: Configuration

The skill reads `.agents/cross-spec.config.yml`. If it doesn't exist, bootstrap defaults from the detected project language.

**Detection heuristic:** `Cargo.toml` → Rust, `composer.json` → PHP, `go.mod` → Go, `project.godot` → GDScript, `pyproject.toml`/`requirements.txt` → Python, `package.json` → TypeScript, `pom.xml`/`build.gradle` → Java, `build.gradle.kts` → Kotlin, `Package.swift` → Swift, `main.tf` → Terraform, `CMakeLists.txt` → C++. If mixed or unknown → `mixed`.

Read `references/default_config.yml` for the full default config structure. The key sections are:

```yaml
language: auto  # auto-detect or explicit
spec_root: docs/specs/
master_spec: docs/specs/00_MASTER.md
patterns: { ... }        # regex patterns per detection category
canonical: { ... }       # which spec is source-of-truth for what
critical_mappings: [...]  # bitfield/enum namespaces to validate
```

---

## Step 1: Run the Validator

```bash
python3 .agents/skills/cross-spec-validator/scripts/run_all.py [--config .agents/cross-spec.config.yml]
```

If no config file exists, the script auto-creates one with sensible defaults. The script:

1. Loads or bootstraps config
2. Discovers all spec files
3. Runs all 6 checks
4. Produces a consolidated report → stdout (JSON) + `.agents/cross_spec_report.md` (markdown)

---

## The 6 Checks

Each check has a clear purpose, a skip condition, and a dedicated script in `scripts/checks/`.

### Check 1 — Singleton/Global Consistency

**What it catches:** A class used in singleton notation (`FooBar.method()`) across specs but never declared as globally accessible.

**Why it matters:** At BUILD time, the implementing agent will either invent a global registration that wasn't specified, or crash. Both outcomes waste time.

**Skip condition:** No singleton-style calls detected in any spec.

**How it works:**
- Identifies the canonical globals registry (config `canonical.globals`)
- Parses all code blocks for `patterns.singleton_call`
- For each class used in singleton form: is it (a) in the canonical registry, (b) a data/value type, or (c) locally instantiated? If none → FAIL

### Check 2 — Constant Naming Consistency

**What it catches:** A constant referenced as `DECAY` in one spec but declared as `SCREEN_SHAKE_DECAY` in another. Or a constant used in code that was never declared anywhere.

**Why it matters:** Naming drift between specs is invisible until the code won't compile. Levenshtein similarity catches typos that eyeballs miss.

**Skip condition:** Always runs (constants exist in virtually every project).

**How it works:**
- Identifies canonical constant source (config `canonical.constants`)
- Extracts declarations from tables and code blocks
- Cross-references usages → declarations
- WARN on similar names (Levenshtein ratio > 0.7), FAIL on undeclared references

### Check 3 — Bitfield/Enum Consistency

**What it catches:** A shared numeric mapping (collision layers, status codes, permission bits) documented with conflicting values in different specs.

**Why it matters:** When bit 4 means "wall" in one spec and "enemy" in another, you don't find out until runtime. This is the most insidious class of multi-spec bug.

**Skip condition:** No numeric mapping tables detected.

**How it works:**
- Detects tables with `| N | name |` or `| name | N |` patterns (integer values)
- Assigns each to a namespace (section title or filename)
- Cross-references namespaces that appear in multiple specs
- FAIL on any value mismatch in `critical_mappings`, WARN on extension

### Check 4 — Event/Callback Reentrancy

**What it catches:** A spec showing code that emits an event from inside a callback, violating the project's event reentrancy contract.

**Why it matters:** Reentrancy bugs are subtle — they pass unit tests and fail in production when callback ordering matters. If the project has a "no direct emit from callback" rule, enforce it in the specs too.

**Skip condition:** No event reentrancy contract detected in the project.

**How it works:**
- Searches for reentrancy rules in `canonical.events_contract`
- Parses code blocks for `patterns.callback_naming` methods
- Inside each callback, detects `patterns.event_emit` calls that aren't `patterns.event_emit_deferred`
- FAIL on direct emit inside callback

### Check 5 — Coverage Matrix Integrity

**What it catches:** A feature listed in the Master Spec's Coverage Matrix that isn't mentioned in the assigned module spec's `Covers:` header. Or vice versa.

**Why it matters:** Orphan features mean something was planned but never specified, or specified but never tracked. Either way, it's a gap that surfaces at BUILD.

**Skip condition:** No Coverage Matrix found in Master Spec.

**How it works:**
- Parses the Coverage Matrix table (columns: Feature ID | Spec file | Status)
- Parses each module spec's `Covers:` header
- Bi-directional check: matrix → covers, covers → matrix
- FAIL on any orphan in either direction

### Check 6 — Dependency Graph Acyclicity

**What it catches:** Spec A depends on B, B depends on C, C depends on A → cycle. No valid implementation order exists.

**Why it matters:** A cycle in spec dependencies means the design itself is circular. The implementing agent will have to break the cycle by guessing which spec to implement first — that's a decision the spec author should make.

**Skip condition:** No `Depends on:` / `Dépend de:` headers in module specs.

**How it works:**
- Parses dependency headers from all specs
- Builds a directed graph
- Runs cycle detection (DFS-based)
- FAIL on any cycle, with full cycle path
- Bonus: checks that Master Spec ordering respects the DAG

---

## Step 2: Read the Report

The script produces a markdown report at `.agents/cross_spec_report.md`:

```markdown
# Cross-Spec Validation Report

**Project:** [from Master Spec title]
**Language:** [from config]
**Specs validated:** N modules + 1 Master
**Date:** YYYY-MM-DD

## Summary

| Check | Status | Issues |
|---|---|---|
| 1. Singleton consistency | ❌ FAIL | 3 |
| 2. Constant naming | ⚠️ WARN | 1 |
| ...etc |

**Total: N issues, M critical**

## Detailed Issues
[per-issue details with spec references and suggested fixes]
```

---

## Step 3: Fix and Re-run

For each issue:
1. Fix the spec (not the code — Golden Rule)
2. Re-run the validator
3. Continue until all checks pass or are explicitly skipped with reason

---

## Integration with Spec Gate

When `spec_precheck.py` runs on a project with ≥3 specs, it should invoke `cross_spec_validator/run_all.py`. If any check category returns FAIL, the Spec Gate fails.

The agent running `/spec-gate` should:
1. Run `spec_precheck.py` (per-spec structural checks)
2. Run `run_all.py` (cross-spec coherence checks)
3. Both must pass before proceeding to BUILD

---

## Common Rationalizations

| Rationalization | Reality |
|---|---|
| "Each spec is reviewed individually, cross-spec doesn't need automation" | A pack of internally-consistent specs can be globally incoherent. Naming drift, singleton mismatches, bitfield collisions — these only show at BUILD time, where they cost 10x more to fix. |
| "Master Spec is the source of truth, modules will follow" | LLMs writing module specs hour by hour drift from the Master without noticing. Without a script that checks, the drift accumulates silently. |
| "The dependency declaration is documentation, not enforcement" | A cycle in spec dependencies (A→B→C→A) means there's no valid order to write or implement them. The cycle exists in the design, not in the docs. |
| "My language doesn't have this problem, this skill is for game engines" | Every multi-spec project has the same drift problem regardless of language. The patterns differ (`.emit()` in Godot, `.publish()` in Java, `.fire()` in TypeScript) but the issue is identical. |

## Red Flags

- Coverage Matrix exists in Master Spec, but specs are written without `Covers:` headers
- Multiple specs each declare their own constants table without referencing a canonical source
- Code patterns appear consistently (e.g. `SystemX.method()`) without `SystemX` being declared globally
- `Depends on:` header missing from module specs
- Master Spec has no "globals" section (autoloads, constants, layers, registry) — checks have no anchor
- The same numeric mapping (bit, code, ID) is redefined in multiple specs without cross-reference

## Self-Assessment Questions

When this skill is active, add these to `/spec-gate` self-assessment:

- **Singleton coverage:** "Have I declared every globally-accessed class somewhere a script can find?"
- **Constant authority:** "If I rename a constant in one spec, does another spec break? Is the canonical source clear?"
- **Bitfield authority:** "If I had to look up what bit 5 means, would I find one answer or multiple?"
