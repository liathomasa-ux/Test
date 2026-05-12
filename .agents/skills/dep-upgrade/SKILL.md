---
name: dep-upgrade
description: Systematic dependency upgrade and library migration — from research to verified rollout. Activate when the user wants to upgrade a package to a major version, migrate from one library to another, update a framework, or handle breaking changes after a dependency update. Trigger phrases include "upgrade X to Y", "migrate from A to B", "update React/Vue/Django/Go/etc", "move off of [library]", "we need to update our dependencies", "breaking changes after upgrade", "how do I upgrade without breaking things". This is NOT just running `npm update` or `go get` — use this skill any time a dependency change could introduce breaking changes or requires a migration strategy. Also activate after /reverse-spec when the user wants to modernize an existing codebase's dependencies.
---

# /dep-upgrade — Dependency Upgrade & Library Migration

> "The changelog tells you what changed. The migration guide tells you what breaks. They're not the same document."

Dependency upgrades fail in predictable ways: someone reads the release notes (not the migration guide), misses an indirect breaking change, does a big-bang upgrade, and spends a week firefighting. This skill prevents that by making the impact visible before the first line changes.

**This is different from just running `/research`** — research finds *what exists*. This skill drives *what breaks in your specific code* and how to move safely from here to there.

---

## The Five Phases

### Phase 1 — IDENTIFY: Read the right documents

The release notes say "deprecated X". The migration guide says "X is removed, here's the replacement". These are different documents. Read the migration guide.

**Step 1: Find the official migration guide** (not the changelog, not release notes)

Search priority:
1. Official docs: `[library] migration guide [old version] to [new version]`
2. Official CHANGELOG.md in the repo (the migration section, not the full log)
3. GitHub releases page (sometimes migration notes are there)
4. For major framework upgrades: dedicated migration repos (e.g., React's react-codemod, Vue's migration build)

> ⛔ StackOverflow answers, blog posts, and AI training data are NOT acceptable sources for breaking changes. They lag behind, contain errors, and reflect one person's experience. Official docs only.

**Step 2: Extract the breaking change inventory**

Go through the migration guide and build this table for every breaking change:

| # | Change | Old API | New API | Change type | Risk |
|---|--------|---------|---------|-------------|------|
| 1 | [what changed] | [old code] | [new code] | API removal / behavior change / config change / type change | High/Med/Low |

Change types matter because they require different responses:
- **API removal**: direct callsites fail at compile/runtime — findable by grep/search
- **Behavior change**: code runs but produces different results — requires tests to detect
- **Config change**: build/runtime config breaks — check config files
- **Transitive change**: your dep's dep changed, affects you indirectly — harder to find

**Step 3: Check transitive breaking changes**

Does the upgrade pull in new versions of other libraries? Check:
```bash
# npm/yarn
npm install [dep]@[new-version] --dry-run

# Go
go get [module]@[version] && go mod tidy

# Python
pip install [package]==[version] --dry-run
```

Look for version bumps in indirect dependencies that also have breaking changes.

**Output a BREAKING CHANGE INVENTORY** before moving to Phase 2. If the inventory is empty or all Low risk → you may be able to proceed without a formal migration strategy (direct upgrade). If it's non-trivial → Phase 2.

---

### Phase 2 — AUDIT: Find every affected callsite

Now that you know what's breaking, find every place in your code that uses the changed APIs. Don't estimate — find them.

**Approach by change type:**

*API removal / rename:*
```bash
# Find all usages of the old API
grep -rn "oldMethodName\|OldClass\|oldConfig" src/ --include="*.ts" --include="*.go" --include="*.py"

# Or use language-aware search if available
# TypeScript: use find-usages in tsserver / ts-morph
# Go: gopls references
# Python: rope or jedi
```

*Config changes:* Read every config file that touches the library (webpack.config.js, pyproject.toml, go.mod, tsconfig.json, etc.)

*Behavior changes:* These don't show up in grep. For each behavior change in your inventory, answer: "Does my code rely on the old behavior?" Look for code patterns that depend on the changed semantics.

**Build an IMPACT TABLE:**

| File | Line | Usage | Breaking change # | Effort to fix | Notes |
|------|------|-------|-------------------|---------------|-------|
| `src/auth/login.ts` | 47 | `oldMethod()` | #1 | Low — rename | — |
| `src/api/client.ts` | 103 | `new OldClass()` | #3 | Med — refactor | Has 3 callers |
| Config behavior | runtime | implicit behavior | #7 | High — logic change | Tests needed |

Count: X files, Y callsites, Z behavior changes to verify.

> If the impact table has 0 affected files: double-check you searched correctly before concluding it's safe. False negatives (missed callsites) are worse than false positives.

---

### Phase 3 — STRATEGY: Choose your migration approach

Based on the impact table, choose one:

| Strategy | When to use | What it means |
|---|---|---|
| **Direct upgrade** | Few callsites (< ~10), all API removals (no behavior changes), strong test coverage | Upgrade the dep, fix all callsites in one go |
| **Shim / adapter layer** | Many callsites, or you want to abstract the dep from your code | Wrap the new API in an adapter that looks like the old API; migrate callsites over time |
| **Progressive** | Monorepo / micro-services / micro-frontends, or can run old+new in parallel | Upgrade one service/package at a time; use dual compatibility if the dep supports it |

**The shim approach** is underused and often the right call for large codebases:

```
Today:                        With shim:                    After migration:
callsite → old library        callsite → shim → new lib     callsite → new library
(many callsites)              (shim absorbs the diff)       (shim removed, callsites updated)
```

The shim translates the old API surface to the new one. You fix one place (the shim), not 50 callsites. Then you migrate callsites to the new API at your own pace. Then delete the shim.

**Make a recommendation.** Don't just list options. Say:

> "Given X callsites and the presence of behavior changes in #7 and #12, I recommend the progressive approach. Direct upgrade would require simultaneously fixing X files and writing tests for behavioral correctness — high risk of missing something."

**Write an ADR** if the choice is non-obvious. See `/refactor`'s `references/adr-template.md` for the format.

---

### Phase 4 — MIGRATE: Behavior tests first, then upgrade

**Before touching the dependency version:**

Write **behavior characterization tests** for every affected area. These are different from TDD tests:
- You're not designing behavior — you're *locking in* what the code does TODAY
- The tests will be your regression safety net during the upgrade
- They pass now (green). After upgrade, failing ones reveal regressions.

```
For each behavioral change in your inventory:
  1. Write a test that exercises the old behavior
  2. Run it → must pass (it documents what you have now)
  3. Keep these tests — they'll catch behavior regressions
```

For API removals (no behavior change): characterization tests are optional if you have existing test coverage. Write them anyway if coverage is thin.

**Then: execute the migration**

Follow this order regardless of strategy:
1. Upgrade the dependency version
2. Fix compilation errors first (API removals show up here)
3. Fix test failures (behavior changes show up here)
4. Fix config changes
5. Run your full test suite — characterization tests + existing tests must all pass

Commit atomically. If using direct upgrade:
```
chore(deps): upgrade [dep] from [old] to [new]
fix([scope]): update callsites after [dep] upgrade — [N] files
```

If using shim: the shim creation and callsite migration are separate commits.

> If you're stuck on a specific callsite — go back to the migration guide. 9 times out of 10, the guide has the exact recipe for the change you're trying to make. Read it again.

---

### Phase 5 — VERIFY: Confirm nothing silently broke

Run the full verification suite:
```bash
# Build must pass
[build command]

# Full test suite — including your new characterization tests
[test command]

# Type checking (for typed languages)
[typecheck command]

# If security-sensitive: check for new CVEs introduced by the upgrade
[audit command]  # npm audit, pip-audit, govulncheck, etc.
```

Then do a **breaking change checklist** — go back to your breaking change inventory and for each item, verify it's handled:

| # | Breaking change | Status | Evidence |
|---|----------------|--------|---------|
| 1 | [change] | ✅ Fixed — [how] | tests pass / grep shows no old usage |
| 7 | [behavior change] | ✅ Tested — behavior preserved | characterization test green |

If any item is unverified → don't ship.

**Check for silent regressions** — behavior changes are the sneaky ones. If a behavior change exists in the inventory and you don't have a test for it, that's a gap. Write the test. Don't ship unverified behavior changes.

---

## What "done" looks like

```
- [ ] Official migration guide read (not just release notes)
- [ ] Breaking change inventory produced
- [ ] Impact table produced (X files, Y callsites, Z behavior changes)
- [ ] Strategy chosen and justified
- [ ] Behavior characterization tests written and GREEN before upgrade
- [ ] Upgrade executed per strategy
- [ ] Full test suite passes (including characterization tests)
- [ ] Breaking change checklist complete — every item verified
- [ ] No new CVEs introduced (if security-sensitive dep)
- [ ] Docs/config files updated (README, CI config, local setup guides)
```

## Rationalization Prevention

| If you're thinking... | Reality |
|---|---|
| "The release notes say it's a minor change, I'll just upgrade" | Minor to the library author may be breaking to your usage. Always check the migration guide for your actual version pair. |
| "I'll run the tests and see what breaks" | Tests only catch what they cover. Behavior changes in uncovered code are invisible without characterization tests. |
| "I'll fix things as they come up" | "As they come up" in prod is incident response. Fix them before upgrading. |
| "The impact is small, I don't need a strategy" | Small means direct upgrade is safe. Write that down as the strategy and move on. Don't skip the step — skip the overhead. |
| "I've done this upgrade before, I know the breaking changes" | For your current version pair, in your current codebase. The impact table takes 20 minutes and eliminates guessing. |
| "The shim adds complexity" | 50 scattered callsites is more complexity than 1 shim. Shims are deleted when migration is complete. |

## Red Flags

- Migration guide not found or not read (release notes are not a substitute)
- Impact table based on memory, not actual search results
- Upgrade committed without characterization tests for behavior changes
- Breaking change checklist items marked as "assumed handled" without evidence
- New CVE introduced by the upgrade and not documented
- Config changes forgotten (they don't show up in grep)
- Transitive dependency bumps not checked
