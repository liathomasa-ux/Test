---
description: Dead code detection and removal. Incremental approach by risk (SAFE/CAREFUL/RISKY). Updates spec after cleanup.
name: refactor-clean
---

# /refactor-clean — Dead Code Cleanup

## When to Use

- After a major development effort
- When the codebase grows and accumulates unused code
- Regular maintenance (recommended: 1x per sprint)

## Stream Coding Integration

- **Stage:** ✅ HARDEN
- **Rule:** After cleanup → update the spec if the code surface changes (Rule of Divergence)
- **Golden Rule:** If a refactor reveals a gap in the spec → fix the spec first

Clean refactoring is invisible to the user — it only changes structure, not behavior.

## Rationalization Prevention

| If you're thinking... | Reality |
|-----------------------|---------|
| "I'll refactor this unrelated module while I'm here" | Scope to what changed. Drive-by refactors introduce risk. |
| "This zombie code still works, no need to deprecate" | If nobody owns or tests it, it's a liability. Flag it. |
| "The deprecation lifecycle is too formal for this" | Announce → Migrate → Sunset → Remove prevents broken consumers. |
| "500 lines of manual edits is fine" | Use codemods/AST transforms for large-scale changes. |
| "I'll just delete the old code without migrating callers" | Check callers first. Surprise breakage is worse than zombie code. |
| "The original author must have had a reason for this complexity" | Check git blame — apply Chesterton's Fence. But accumulated complexity often has no reason; it's residue of iteration under pressure. |

## Red Flags

- Refactoring mixed with feature work in the same changeset
- Dead code removed without checking for runtime callers (reflection, dynamic imports)
- Deprecation announced without migration path or sunset date
- Zombie code (imported but unmaintained, untested) left unaddressed
- Spec not updated after code surface changed
- Large-scale manual edits (>500 lines) done without codemods

## When NOT to Use

- During active feature development
- On code you do not fully understand yet
- Without a functioning test suite (no safety net)

## Process

### 0. Understand before removing

#### Chesterton's Fence

> If you find code that seems useless, assume someone put it there for a reason. **Understand WHY before deleting.**

Before removing any code, answer:

| # | Question | If you can't answer → |
|---|----------|-----------------------|
| 1 | **Why does this code exist?** | Read git blame, commit messages, PR descriptions |
| 2 | **What breaks if I remove it?** | Check dependents, search for usage across the codebase |
| 3 | **Is this a workaround?** | Look for comments like `// HACK`, `// workaround for`, linked issues |
| 4 | **Is this tested?** | If tests exist for it, it was important enough to test |

```
⛔ Understanding IS the prerequisite for deletion.

If you can't answer all 4 questions:
→ Mark as CAREFUL or RISKY (not SAFE)
→ Ask the user before removing
```

#### Strangler Fig — Incremental replacement, not big-bang

> Replace old code incrementally: build new alongside old, migrate callers one by one, remove old only when unused.

```
WRONG (Big-bang):
  1. Delete old module
  2. Write new module
  3. Fix everything that breaks (usually many things)

RIGHT (Strangler Fig):
  1. Build new module alongside old
  2. Migrate ONE caller at a time
  3. Verify each migration with tests
  4. Remove old module only when zero callers remain
```

**When to use Strangler Fig:**
- Replacing a module with > 3 callers
- Changing a shared interface or data model
- Migrating to a new library or pattern

**When big-bang is OK:**
- Module has 0-1 callers (isolated)
- You have strong test coverage on ALL callers
- The change is purely internal (no API surface change)

### 0.5. Deprecation Lifecycle

> **Dead code** = unused, nobody calls it. **Zombie code** = used, but nobody owns or maintains it. Both are dangerous — zombie code is harder to detect.

For deprecating modules, APIs, or features, follow the 4-phase lifecycle:

| Phase | Action | Duration |
|-------|--------|----------|
| **Announce** | Mark as `@deprecated` with migration path and sunset date | Immediate |
| **Migrate** | Move all callers to the replacement, one by one (Strangler Fig) | 1-2 sprints |
| **Sunset** | Add `Sunset` header (APIs), emit deprecation warnings at runtime | 1 sprint buffer |
| **Remove** | Delete the code, remove from docs and spec | After sunset date |

**Zombie code detection:** If a module has no recent commits, no clear owner, and no tests — but is still imported — it's zombie code. Flag it for deprecation or adoption.

### 1. Detection

**JavaScript/TypeScript:**
```bash
npx knip                         # Full detection (exports, deps, files)
npx depcheck                     # Unused dependencies
npx ts-prune                     # Unused TypeScript exports
npx eslint --report-unused-disable-directives .
```

**Python:**
```bash
vulture .                        # Dead code detection
pip-audit                        # Dependencies
ruff check . --select F401,F811  # Unused imports
```

**Go:**
```bash
go vet ./...
staticcheck ./...
```

**Rust:**
```bash
cargo clippy -- -W dead_code
cargo udeps                      # Unused dependencies
```

**Java/Kotlin:**
```bash
# Via IDE inspections or:
./gradlew lint                   # Android/Kotlin
```

### 2. Categorize risk

| Level | Criteria | Action |
|-------|----------|--------|
| **SAFE** | Never referenced, no public export, no tests | Delete directly |
| **CAREFUL** | Exported but never imported, or imported in one place only | Check indirect usage (reflection, dynamic imports) |
| **RISKY** | Used via indirection, part of public API | Mark deprecated, remove in next cycle |

### 3. Deletion order

1. **Unused dependencies** (package.json, requirements.txt, Cargo.toml)
2. **Unused exports** (functions, classes, constants exported but never imported)
3. **Entire files** (modules no longer imported anywhere)
4. **Duplicated code** (after extracting the common function)

### 4. Safety checklist before deletion

- [ ] Tests pass before starting
- [ ] Each deletion is followed by `build` + `test`
- [ ] No batch deletions — one type at a time
- [ ] CAREFUL deletions verified with `grep -rn`
- [ ] RISKY deletions documented and reviewed
- [ ] Spec updated if API surface changes

### 5. Post-cleanup

- Update documentation if modules/functions were removed
- Atomic commit: `refactor: remove unused [component]`
- If the spec references deleted code → update the spec (Rule of Divergence)
