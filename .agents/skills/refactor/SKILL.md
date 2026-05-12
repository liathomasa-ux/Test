---
name: refactor
description: Deep architectural refactoring of an existing codebase — extraction, restructuring, inversion of dependencies, pattern migration. Use this skill when the user says "refactor", "restructure", "clean up the architecture", "extract modules", "go from MVC to hexagonal", "migrate to a new pattern", "the codebase is a mess and I want to rethink it", or any similar intent. Also activate when the user finishes /reverse-spec and wants to improve what they found. This is NOT /refactor-clean (dead code removal) — this skill moves, restructures, and redesigns. Activate aggressively whenever the user wants to change the shape of their code, not just clean it.
---

# /refactor — Architectural Refactoring

> "You can't refactor what you haven't understood. You can't understand what you haven't mapped."

This skill drives **structural** change: extracting modules, inverting dependencies, migrating patterns, eliminating coupling. It's different from `/refactor-clean` (dead code removal) — this one redesigns the architecture.

**When to use this skill vs. others:**

| User intent | Right tool |
|---|---|
| Remove dead/unused code | `/refactor-clean` |
| Document the as-is before touching anything | `/reverse-spec` |
| Restructure, extract, redesign architecture | **This skill** |
| Clean up spec drift after changes | `/doc-update` |

---

## The Four Phases

### Phase 1 — DIAGNOSE: Map the pain

Before proposing anything, understand what's actually wrong. Don't let the user's description alone drive the diagnosis — read the code.

**Run these in order:**

1. **Dependency structure** — if the project has `sentrux` available:
   ```bash
   # DSM + health score
   mcp_sentrux_scan path=<project_root>
   mcp_sentrux_dsm format=stats
   mcp_sentrux_health
   mcp_sentrux_test_gaps
   ```
   If not available, trace imports manually: which modules depend on which?

2. **Hotspot analysis** — where does complexity concentrate?
   ```bash
   # Git churn × complexity = highest-risk files
   mcp_sentrux_git_stats days=90
   ```
   Or: `git log --format=format: --name-only | sort | uniq -c | sort -rg | head -20`

3. **Anti-pattern inventory** — read the reverse-spec if it exists, or read the code directly. Name each problem concretely:

   | Anti-pattern | Where | Consequence |
   |---|---|---|
   | God class | `src/UserService.ts:1-847` | Every feature touches this file |
   | Circular deps | `auth ↔ users ↔ billing` | Can't test any in isolation |
   | Leaky abstractions | `controllers/` reach into `db/` | Schema changes break UI layer |
   | ... | ... | ... |

**Output a DIAGNOSE REPORT** before moving to Phase 2:

```
DIAGNOSE REPORT
================
Health score: [X/1.0 if available]
Hotspots: [top 3-5 files by churn × complexity]
Circular dependencies: [list]
Architecture violation count: [N]

Named anti-patterns:
  1. [name] at [location] — causes [consequence]
  2. ...

Root cause: [one sentence — what structural decision created most of this?]

Recommended target: [Phase 2 will propose options, but flag the obvious direction here]
```

> ⛔ Don't skip the diagnose phase because "the problem is obvious." The user may think it's obvious but be wrong about the root cause. The diagnose phase surfaces the real leverage points.

---

### Phase 2 — TARGET: Propose and decide

Propose **2 or 3** concrete architectural targets. Not descriptions — targets with named patterns, module boundaries, and dependency direction.

For each target, structure it like this:

```
## Target A: [name — e.g., "Extract domain layer"]

Before:               After:
controllers/          controllers/     ← only HTTP concerns
  UserController        UserController
  BillingController     BillingController
services/ (mixed)     domain/          ← pure business logic, no framework
db/ (leaks up)          UserService
                        BillingService
                      infrastructure/  ← DB, API clients
                        UserRepo
                        StripeClient

Dependency direction: HTTP → Domain ← Infrastructure (inverted from current)

Migration strategy: Strangler Fig (3 callers → migrate one by one)
Estimated scope: 8-12 files touched, 200-300 lines moved
Risk: Medium — existing tests cover controllers but not domain layer
Test gap to fill before starting: UserService unit tests

Tradeoff: More files, clearer boundaries. Worth it if codebase will grow.
Tradeoff: NOT worth it for a 500-line CRUD app that won't evolve.
```

**Make a recommendation.** Don't just list options and ask the user to decide everything. Say:

> "I recommend Target A because [reason]. Target B is valid if [condition]. Target C is overkill for your codebase size."

**Write an ADR** for the chosen target. See `references/adr-template.md`.

**Gate: user must confirm the target before any code moves.** This is the point of no return — structural changes are hard to undo. Get explicit confirmation.

```
⛔ REFACTOR GATE — confirm before proceeding:
Target: [A / B / C]
ADR written: [path]
User confirmed: [yes / no]
→ If no → discuss, revise target, re-confirm
→ If yes → proceed to Phase 3
```

---

### Phase 3 — PLAN: Atomic migration steps

Break the migration into steps small enough that each one:
- Passes all tests before AND after
- Changes one thing at a time (move OR rename OR extract — not all three at once)
- Is independently reviewable

**Step format:**

```
Step N: [verb] [what] [from where] [to where]
  - Files touched: [list]
  - Tests to write first (TDD): [list]
  - Verification: [exact command]
  - Rollback: [git revert StepN or specific inverse action]
```

**Migration strategy selection:**

| Situation | Use |
|---|---|
| Module has ≤ 1 caller, strong test coverage | Big-bang (safe) |
| Module has 2-5 callers, partial coverage | Strangler Fig |
| Module has 5+ callers or is a shared interface | Branch by Abstraction |
| No test coverage at all | Write tests first, then Strangler Fig |

> ⛔ If there's no test coverage for the code being moved: stop. Write tests first (`/tdd`). Refactoring without tests is rewriting with no safety net. You'll think you preserved behavior — you won't know.

Read `references/patterns.md` for detailed recipes for each strategy.

**Output a MIGRATION PLAN** — the complete ordered list of steps. This is what you'll execute in Phase 4.

---

### Phase 4 — EXECUTE: One step at a time

Work through the migration plan **one step at a time**. After each step:

1. Run tests: `[test command]` → must pass
2. Run build: `[build command]` → must pass  
3. Update the spec to reflect the new structure (Rule of Divergence — spec and code must stay in sync)
4. Commit: `refactor(<scope>): <what changed> — step N/M`

**If a step breaks things:**
- Stop. Don't push forward.
- Diagnose: is the spec wrong, or did the migration step create a real regression?
- If regression: revert the step, understand why, fix the plan, retry.
- If spec is wrong: fix the spec first, then retry.

> "When refactoring fails, fix the plan — not the code." Same golden rule as the spec.

**Progress tracking** — maintain a step tracker in the commit log or in a scratch note:

```
Step 1/8: ✅ Extract UserDomain interface — tests pass
Step 2/8: ✅ Move UserService to domain/ — tests pass
Step 3/8: 🔄 In progress — migrating BillingService
Step 4/8: ⬜ Pending
...
```

---

## Rationalization Prevention

| If you're thinking... | Reality |
|---|---|
| "I'll refactor this while I also add the feature" | Structural changes and behavior changes in the same diff are untestable. Do them separately. |
| "The tests are low-quality but I'll refactor anyway" | Low-quality tests won't catch regressions. Fix tests first. |
| "I can see the final architecture, I'll just get there fast" | Big-bang refactors have a ~70% failure rate on medium+ codebases. Use Strangler Fig. |
| "The user just wants it clean, any target is fine" | A wrong target means a second refactor later. Take the time to diagnose properly. |
| "I'll update the spec after everything is done" | The spec is your safety net during refactoring. Update it step by step, not at the end. |
| "This module is simple, no need for an ADR" | If it's simple, the ADR takes 5 minutes. If it turns out not to be simple, you'll wish you had one. |
| "I'll keep the anti-patterns in the parts I'm not touching" | Partial refactors leave an inconsistent codebase — some modules follow the new pattern, others don't. That's harder to reason about than the original mess. Either commit to the target or scope it explicitly. |

## Red Flags

- Starting Phase 4 without user confirmation of the target (Phase 2 gate skipped)
- No test coverage on the code being moved (write tests before moving)
- Steps that mix "move" + "rename" + "change behavior" in one commit
- Spec not updated after each step (Rule of Divergence)
- Circular dependencies in the target architecture (you've traded one mess for another)
- The target looks like the current architecture with different names
- "Refactoring" that adds new features at the same time

## Exit Criteria

```
- [ ] DIAGNOSE REPORT produced with named anti-patterns
- [ ] ADR written for the chosen target
- [ ] User confirmed the target before any code moved
- [ ] MIGRATION PLAN produced with atomic steps
- [ ] Each step: tests pass before AND after
- [ ] Spec updated after each step (no drift)
- [ ] All commits follow format: refactor(<scope>): <what> — step N/M
- [ ] Final state: verify.py passes
- [ ] /doc-update run to sync all documentation
```

## Reference files

- `references/patterns.md` — Strangler Fig, Branch by Abstraction, Anti-Corruption Layer recipes
- `references/adr-template.md` — ADR format for target architecture decisions
