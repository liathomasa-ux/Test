---
description: Retroactive alignment check. Scans existing code against current specs, methodology, anti-patterns, and test requirements. Use after methodology changes, major builds, or when you suspect earlier work skipped gates that were fixed later.
name: retrocheck
---

# /retrocheck — Retroactive Alignment Check

> "The methodology evolved during the build. Did earlier work get left behind?"

## When to Use

- After a body of work is complete and you want a final alignment pass
- After methodology changes (new anti-patterns, gate fixes, rule updates)
- When you suspect earlier modules skipped gates that were later enforced
- When resuming work after a long pause — verify nothing drifted
- After a `/learn-eval` produced new learnings that apply to existing code

## When NOT to Use

- During active BUILD — use the normal gate pipeline instead
- For new code — use `/tdd` → implement → `/code-review`
- For spec quality only — use `/spec-gate`

## ⛔ Findings Are Non-Negotiable

When retrocheck finds divergence, the response is **FIX IT** — not classify it as acceptable debt.

| ❌ Don't | ✅ Do Instead |
|----------|---------------|
| "This pre-dates the gate fix" | A gate miss is a gate miss regardless of when the code was built |
| "Transitive coverage is enough" | If the gate requires a test file, write the test file |
| "Known debt, non-critical" | You don't decide criticality — the gate does |
| "Handler tests cover the logic" | If the spec says unit test, a handler test is not a unit test |

> Evidence: Agent rationalized 36% TDD coverage and 25 missing features as "historical debt" on first Office retrocheck. User correction: "If a gate hasn't been covered, IT IS an issue."

## Process

### 0. Scope

Determine what to check:

```
Scope Options:
  (a) Full project — all modules against all specs
  (b) Specific modules — list which modules to check
  (c) Since last retrocheck — only modules modified since last run
```

Identify:
- **Spec directory:** where do the specs live? (`docs/`, `specs/`, etc.)
- **Code directories:** where does the implementation live?
- **Learnings file:** `.agents/learnings.md` — which anti-patterns apply?

### 1. Structural fast-pass (scripts)

Run all three structural checks. These are fast and deterministic — they catch obvious drift.

```bash
# Spec-code structural conformance (exports, routes, files)
python .agents/skills/verification-loop/scripts/spec_conformance.py <project_path>

# Test coverage conformance (do test files exist for each module?)
python .agents/skills/verification-loop/scripts/tdd_check.py <project_path> --module <each_module>

# Design token cross-doc consistency (if UI/frontend specs exist)
python .agents/skills/spec-gate/scripts/spec_precheck.py <project_path> --dir
```

Record results:

```
STRUCTURAL FAST-PASS
====================
Spec conformance:    [CONFORMS / DIVERGES — X findings]
TDD coverage:        [PASS / FAIL — X modules missing tests]
Design tokens:       [CONSISTENT / X conflicts] (or SKIPPED if no UI)
```

If any FAIL → note findings but continue. The full picture matters more than stopping early.

> ⛔ **Classify each finding individually.** If the structural scripts report divergence, classify EVERY finding as TRUE_POSITIVE or FALSE_POSITIVE with a one-line justification. Never batch-dismiss (e.g., "many are false positives from tooling limitations"). If a tool produces systematic false positives, document the pattern — but still triage each finding.

### 2. Semantic spec-code review (AI deep-dive)

For each module in scope, perform a section-by-section conformance audit.

> ⛔ **Read EVERY source file in the module, not just the key files.** Track files read vs files total per module. If the ratio is < 100%, the review is incomplete.

```
For each spec module:
  1. Read the full spec document
  2. Read EVERY implementation file for that module (track count: X/Y files)
  3. For each functional requirement in the spec:
     - Does the code implement it? [YES / NO / PARTIAL]
     - If PARTIAL: what's missing? Cite the exact file:line where implementation stops.
  4. For each anti-pattern in the spec:
     - Does the code violate it? [YES / NO]
     - If YES: cite file:line
  5. For each error handling entry in the spec:
     - Is it implemented? [YES / NO / PARTIAL]
  6. For each test case specification:
     - Does a test exist for it? [YES / NO]
     - Does the test match the spec (inputs, expected outputs, edge cases)? [YES / PARTIAL / NO]
     - Does the test assert on BEHAVIOR, not just existence? [YES / NO]
  7. Wiring check:
     - Is this module wired to the entry point? [YES / NO]
     - Are all interfaces backed by concrete implementations? [YES / NO]
```

### 3. Learnings conformance

Read `.agents/learnings.md` and check each learning against the scoped modules:

```
For each learning with status ✅ (applied fix):
  - Does the fix apply to any scoped module?
  - If yes: does the module's code reflect the fix?
  - If no: flag as DRIFT — "Learning [ID] fix not applied to [module]"

For each anti-pattern in learnings:
  - Does any scoped module exhibit the anti-pattern?
  - If yes: flag as VIOLATION — "[module] exhibits anti-pattern [ID]"
```

### 4. Methodology gate check

Check whether each module would pass the current gates if built today:

```
Per module:
  - Spec Gate:     Would the spec pass the current 13-item checklist?
  - TDD Gate:      Do RED tests exist that cover spec test cases?
  - Verify Gate:   Does the code build, pass tests, pass lint?
  - Security:      Any obvious OWASP violations visible?
```

This is NOT a full re-run of every gate — it's a quick assessment of whether the module was built under weaker gates than currently exist.

### 5. Report

```
RETROCHECK REPORT
=================

Scope:          [full project / modules X, Y, Z]
Date:           [date]
Trigger:        [methodology change / end of build / user request]

STRUCTURAL FAST-PASS
  Spec conformance:    [CONFORMS / DIVERGES]
  TDD coverage:        [PASS / FAIL]
  Design tokens:       [CONSISTENT / CONFLICTS]

SEMANTIC REVIEW
  Module: [name]
    Requirements:  X/Y implemented (Z partial, W missing)
    Anti-patterns: X violations
    Error handling: X/Y implemented
    Test coverage:  X/Y spec test cases covered

LEARNINGS CONFORMANCE
  Applied fixes not reflected in code: [list]
  Anti-patterns still present: [list]

GATE ASSESSMENT
  Module: [name]
    Would pass current Spec Gate?    [YES / NO — reason]
    Would pass current TDD Gate?     [YES / NO — reason]
    Would pass current Verify Gate?  [YES / NO — reason]

DIVERGENCES FOUND: [total count]

Action Items:
  1. [Fix spec / Fix code] — [description] — [module] — [severity]
  2. ...

Golden Rule reminder: If code diverges from spec, fix the SPEC first,
then re-implement. Do not patch code without updating the spec.

⛔ DO NOT soften findings. DO NOT add "Known debt" or "Non-critical" to
diverging items. Every divergence gets an action item. No exceptions.
```

## Rationalization Prevention

| If you're thinking... | Reality |
|-----------------------|---------|
| "I'll check the key modules and extrapolate" | Extrapolation is guessing. Check every module in scope. |
| "This module looks fine from the interface" | Interfaces can hide empty implementations. Read the function bodies. |
| "The tests pass, so the code is correct" | Tests passing proves the tests pass. It doesn't prove spec conformance. |
| "This divergence is minor" | You don't decide severity — the gate does. Document it. |
| "I read the main files for this module" | Did you read EVERY file? If not, your review is incomplete. |
| "The structural scripts already caught this" | Scripts catch patterns. You catch semantics. Both are needed. |
| "That's a lot of divergences, should we scope down?" | The gate found N divergences. Fix all N. You don't negotiate scope with the gate. Never offer to reduce the work — the spec defines the scope, not the token budget. |
| "Many of these are false positives from the tool" | Triage each one individually. 'Many are FPs' is batch-dismissal. If the tool has a systematic FP pattern, document it — but still classify every finding. |

## Exit Criteria

```
- [ ] All structural scripts ran
- [ ] Every module in scope reviewed against its spec
- [ ] Every source file in scoped modules read (tracked count: X/Y per module)
- [ ] Learnings checked against scoped modules
- [ ] Gate assessment completed per module
- [ ] Wiring verified: all components connected to entry point
- [ ] Report generated with actionable fix list
- [ ] Divergences categorized: fix spec vs. fix code
```

## Integration with Stream Coding

| If retrocheck finds... | Then... |
|------------------------|---------|
| Missing code for spec requirements | Fix spec if requirement changed, re-implement if not |
| Anti-pattern violations from learnings | Update code, then run `/doc-update` |
| Missing tests for spec test cases | Run `/tdd` for the affected module |
| Design token conflicts | Fix spec (single source of truth), regenerate |
| Module wouldn't pass current gates | Prioritize by severity, fix highest-risk first |
