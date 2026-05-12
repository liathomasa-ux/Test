---
description: Reverse-engineer SC-compatible specs from an existing codebase. Use when onboarding a legacy project, preparing for a migration, or adopting SC on an app that has no documentation.
name: reverse-spec
---

# /reverse-spec — Reverse-Engineer Specs from Code

> "You can't fix what you haven't documented. Document the as-is before designing the to-be."

## When to Use

- Onboarding a legacy/existing project into Stream Coding
- Preparing for a migration (cloud, database, language version, framework)
- Inheriting a codebase with no documentation
- Before running `/strategy` on a project you didn't build

## When NOT to Use

- For new features — use the normal STRATEGY → SPEC pipeline
- If specs already exist — use `/retrocheck` to verify alignment
- For documentation cleanup — use `/audit`

## Process

### 1. Inventory the codebase

Read **every source file** in the project. Not just the top-level structure — every function, every handler, every model.

```
Process:
  1. List all directories recursively
  2. Read EVERY source file (not just entry points)
  3. Track: files read vs files total — report the ratio
  4. If ratio < 100%, you haven't inventoried the codebase

Output:
  - Language(s) and framework(s)
  - Build system
  - Entry points (main, server, CLI)
  - Module/package structure with file count per module
  - External dependencies (APIs, databases, queues, caches)
  - Infrastructure (Terraform, Docker, Kubernetes, CI/CD)
  - Total files read: X / Y source files (must be 100%)
```

> ⛔ Listing the directory tree is NOT reading the codebase. You must open and read every source file to understand what it does.

### 2. Produce one spec per module

For each module/service, produce a spec that follows `spec-writing.md` format.

**Depth requirement:** Every public function gets documented. Every endpoint gets its full request/response schema. Every database query gets its exact fields. If the spec says "handles authentication" without listing every auth flow in the code, the spec is incomplete.

```
Per module, document the AS-IS state (what the code does TODAY):

  ## Purpose
  What this module does — derived from code, not aspiration.

  ## Interfaces
  - EVERY public function/method with exact signature and return type
  - EVERY API endpoint with request/response schemas (not summaries — exact fields)
  - EVERY event emitted/consumed with payload shape
  - EVERY database table read/written with column names used

  ## Behavior
  - Business logic rules (extracted from code line by line, not summarized)
  - State transitions with exact state names and transition conditions
  - Validation rules with exact constraints (regex, min/max, required fields)

  ## Error Handling
  - What errors are caught and how — with exact error types
  - What errors propagate — with exact propagation path

  ## Dependencies
  - Internal: which other modules does this call? Which functions specifically?
  - External: which APIs, databases, services? Which endpoints/tables specifically?

  ## Wiring
  - Is this module connected to the entry point? How? (route, import, DI, etc.)
  - Are all interfaces backed by concrete implementations? Which ones?
  - Are there disconnected components (built but not wired)?

  ## Test Case Specifications
  - Existing test coverage (what's tested today — list every test file and what it covers)
  - Test quality: do tests assert on BEHAVIOR or just existence/registration?
  - Gaps: what has no tests (list every untested function/endpoint)

  ## Anti-Patterns
  - Code smells found during reading (tech debt, duplication, etc.)
  - Stubs, placeholders, or hardcoded return values
  - Interface-only modules with no concrete implementations
  - Include file:line references for each finding

  ## Assumptions
  - Anything inferred from code that isn't explicitly documented
  - Risk-rate each assumption (Low/Medium/High)
```

> ⛔ Document what the code DOES, not what it SHOULD do. Aspirational content belongs in a future migration spec, not in the as-is documentation.
> ⛔ "Handles user authentication" is not a spec. "POST /auth/login accepts {email, password}, validates against bcrypt hash in users.email column, returns JWT with 24h expiry containing {user_id, role}" is a spec.

### 3. Validate specs against code

Run structural checks to verify the specs accurately describe the codebase:

```bash
# Spec structure validation
python .agents/skills/spec-gate/scripts/spec_precheck.py --dir <spec_dir>

# Spec-code conformance (do specs match what's actually in the code?)
python .agents/skills/verification-loop/scripts/spec_conformance.py <project_path>
```

Fix any divergences — the spec must match reality.

### 4. Run Spec Gate

```bash
python .agents/skills/spec-gate/scripts/spec_precheck.py --dir <spec_dir>
```

The specs must pass the structural pre-check. Then self-assess against the 16-item checklist.

> Not all checks will apply to as-is docs (e.g., external API contract verification may not be feasible for undocumented integrations). Mark these as assumptions with risk ratings.

### 5. Produce summary

```
REVERSE-SPEC REPORT
====================

Project:        [name]
Modules found:  [count]
Specs produced: [count]

Per module:
  [module]: [spec file path]
    Interfaces:    [X public functions, Y endpoints]
    Test coverage: [existing: X%, gaps: list]
    Tech debt:     [X anti-patterns found]
    Assumptions:   [X (H: _, M: _, L: _)]

Spec Gate:      [PASS / FAIL — score]
Conformance:    [CONFORMS / DIVERGES — X findings]

Ready for:
  - /strategy + migration spec (if migrating)
  - /retrocheck (if hardening existing code)
  - /tdd (if adding test coverage)
```

## Rationalization Prevention

| If you're thinking... | Reality |
|-----------------------|---------|
| "I'll read the key files to get the gist" | You're skimming, not analyzing. Read EVERY source file. The gist is not a spec. |
| "This module is straightforward, I can summarize" | Summarizing is the opposite of specifying. List every function, every field, every constraint. |
| "I've read enough to understand the architecture" | Architecture ≠ specification. You understand the shape, not the behavior. Keep reading. |
| "The tests tell me what the code does" | Tests tell you what someone thought was worth testing. Read the actual code. |
| "I'll focus on the important parts" | You don't know what's important until you've read everything. That's the whole point. |
| "This is a standard CRUD app, I know the pattern" | Standard patterns have non-standard implementations. Read the code, don't assume the pattern. |
| "I'll come back to the details later" | No you won't. Document it now or it won't exist. |

## Exit Criteria

```
- [ ] 100% of source files read (tracked count: X/Y)
- [ ] Every module has a spec in SC format
- [ ] Every public function documented with exact signature
- [ ] Every endpoint documented with exact request/response schema
- [ ] Specs describe AS-IS state, not aspirations
- [ ] spec_precheck.py passes on the spec directory
- [ ] spec_conformance.py shows no divergence
- [ ] Assumptions are risk-rated
- [ ] Anti-patterns (tech debt) are documented per module with file:line refs
- [ ] Summary report produced with files-read ratio
```

## What Comes Next

| Goal | Next Step |
|------|-----------|
| Migrate to cloud | `/strategy` → write migration spec → `/spec-gate` → BUILD |
| Upgrade language/framework | `/research` target version → write delta spec → BUILD |
| Add test coverage | `/tdd` for each module using the spec's test case section |
| Harden existing code | `/retrocheck` against the new specs |
| Understand before touching | Done — specs are your documentation |
