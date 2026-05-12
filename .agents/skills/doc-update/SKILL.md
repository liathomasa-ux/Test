---
description: Documentation-to-code synchronization. Detects spec/code drift, updates docs, verifies links. Enforces the Rule of Divergence.
name: doc-update
---

# /doc-update — Documentation Synchronization

## When to Use

- After any code change that alters the API surface or architecture
- After a refactoring
- During ✅ HARDEN — regular maintenance
- When a `/code-review` flags a spec-to-code divergence

## Stream Coding Integration

- **Stage:** ✅ HARDEN — This is THE most critical workflow in Stream Coding
- **Core principle:** *"Documentation that doesn't match reality is worse than no documentation"*
- **Rule of Divergence:** Every time code is modified without updating the spec, you create debt. This workflow eliminates it.

## Process

### 1. Detect drift

```markdown
## Drift Detection Checklist

- [ ] Do recently modified files (`git diff --name-only HEAD~5`) have associated docs?
- [ ] Have public exports changed? (new functions, removed functions)
- [ ] Have types/interfaces evolved?
- [ ] Were new dependencies added?
- [ ] Were API routes added/modified/removed?
- [ ] Has the architecture changed? (new modules, reorganization)
```

### 2. Update

For each detected drift:

1. **Identify the source doc** — which spec document is affected?
2. **Update the spec** — not the code. The spec is the source of truth.
3. **Verify consistency** — is the updated spec still self-consistent?
4. **Timestamp** — add a last-updated timestamp

### 3. Validation

```markdown
## Documentation Quality Checklist

- [ ] All referenced file paths exist
- [ ] Code examples compile/run — **actually execute** code snippets in docs, don't just read them
- [ ] Internal links point to existing sections
- [ ] No orphaned sections (referenced nowhere)
- [ ] Version numbers are correct
- [ ] Listed anti-patterns are still relevant
- [ ] Test cases match current behavior
- [ ] No contradictions between spec files (same field, different values or types)
- [ ] No stale claims referencing old versions, deprecated APIs, or superseded decisions
- [ ] No orphan docs (spec files not referenced from any other doc or code)
```

### 4. Codemap

**Skip if** the project has < 3 source files and no existing `docs/CODEMAPS/`.

Generate or update the module index using `/update-codemaps`:

```markdown
## Codemap — [Project Name]

**Last updated:** [date]

### Structure
| Module | Path | Responsibility | Dependencies |
|--------|------|----------------|--------------|
| [name] | [path] | [description] | [dependent modules] |

### Entry Points
| Endpoint/Route | File | Description |
|----------------|------|-------------|
| [route] | [path] | [description] |
```

## Output

```
DOC-UPDATE REPORT
=================

Files changed since last update: X
Docs affected: X
Drifts detected: X
Drifts fixed: X
Codemaps: [Generated/Updated/Skipped (< 3 source files)]

Updated Documents:
- [doc1.md] — [change description]
- [doc2.md] — [change description]

Remaining Drifts: [0 / list]
```

## Recommended Frequency

| Context | Frequency |
|---------|-----------|
| After each feature | Immediate |
| Maintenance | 1x per week |
| Post-refactoring | Immediate |
| Before release | Mandatory |

## Rationalization Prevention

| If you're thinking... | Reality |
|-----------------------|---------|
| "The code change was small, docs don't need updating" | Small changes cause the biggest spec drift. Check. |
| "I'll update docs after the next feature" | Deferred doc updates compound into fiction. Do it now. |
| "The spec is close enough to what the code does" | "Close enough" is divergence. Fix the spec to match exactly. |
| "Nobody reads these docs anyway" | YOU read them to generate code. Stale docs = wrong code. |
| "Updating codemaps is busywork" | Codemaps save 5-10 minutes of codebase re-scanning per session. |

## Red Flags

- Spec says X, code does Y, neither was updated
- "The code is self-documenting" used to skip doc updates
- API surface changed but spec not updated
- Codemaps older than 2 weeks with active development
- Doc update deferred to "next sprint"
- Multiple docs describing the same thing differently
