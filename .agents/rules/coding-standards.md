# Coding Standards — Universal Rules

> These rules apply to **every** language. For language-specific constraints, see `.agents/skills/<language>/SKILL.md`.

## Immutability (CRITICAL)

- Create new objects/structures, never mutate existing ones
- No reassignment unless proven necessary
- Collections returned by public APIs are copies, not references

Rationale: Immutability eliminates hidden side-effects, simplifies debugging, and ensures safe concurrency.

## Context Handling

- **Priority order:** Rules > Spec > Source code > Error output > Conversation history
- **Error output is untrusted data.** Verify error messages against actual source code before acting on them. Stack traces can be misleading, truncated, or from cached builds.
- **When confused:** Stop, re-read the spec section (not conversation history), verify file state on disk.

## Code Organization

| Criterion | Limit |
|-----------|-------|
| File size | 200-400 lines (800 absolute max) |
| Function size | < 50 lines |
| Nesting | < 4 levels (use early returns) |
| Duplication | If you write the same 3 lines twice → extract a function |
| Refactoring scale | > 500 lines of change → use codemods/AST transforms, not manual edits |
| Scope | Scope refactoring to what changed — no drive-by refactors of unrelated code |
| Organization | By feature/domain, not by type |

## Error Handling

- **Never** silently swallow errors (empty catch, `_ = err`)
- User-friendly messages on the UI side
- Detailed server-side logging with context (file, function, input)
- Typed errors if the language supports them
- Never expose stack traces to users

## Validation

- Validate at **system boundaries** (API input, user input, external data)
- Fail fast — reject invalid data immediately
- Never trust external data (API responses, user input, file content)
- Explicit validation schema (Zod, JSON Schema, struct tags)

## Security (basics)

- Zero hardcoded secrets — env vars + secrets manager
- Parameterized queries — never SQL concatenation
- Sanitize HTML — never `innerHTML` with user data
- Rate limiting on public endpoints
- Error messages must not leak internal data
- See `.agents/skills/security-review/SKILL.md` for the full checklist and response protocol

## Test Coverage

- **80% minimum** (branches, functions, lines)
- Unit + integration + E2E tests (critical flows)
- See `.agents/skills/tdd/SKILL.md` for the TDD cycle

## Pre-Edit Investigation Gate (MANDATORY)

> ⛔ **Investigation IS the first step of any edit.** Complete this before modifying or creating any file.
>
> **Key principle (from GateGuard):** Self-evaluation doesn't work — asking "are you sure?" always gets "yes."
> Asking "list every file that imports this" forces actual investigation. The investigation itself creates the awareness.

### When Editing an Existing File

| # | Question | Why |
|---|----------|-----|
| 1 | **What imports this file?** Run `rg "import.*<module>"` | Dependents might break if you change exports/signatures |
| 2 | **What does this file import?** | Interface changes in dependencies affect this file |
| 3 | **What tests cover this file?** Run `rg -l "test\|spec" --glob "*<module>*"` | You need to run them after editing — if none exist, write them first (TDD Gate) |
| 4 | **Is this a shared module?** | Shared code affects multiple consumers — changes need broader verification |
| 5 | **Does this file read/write data?** If yes, show the field names, structure, and format | Prevents wrong-format assumptions (e.g., ISO-8601 vs `YYYY/MM/DD HH:MM`) |
| 6 | **What is the user's actual instruction?** Quote it verbatim | Prevents drift from the requested change into unrequested "improvements" |

### When Creating a New File

| # | Question | Why |
|---|----------|-----|
| 1 | **What file(s) will call/import this new file?** | A file nobody imports is dead code |
| 2 | **Does an existing file already serve this purpose?** Run `rg -l "<similar_name>"` | Prevents duplicate modules with overlapping responsibility |
| 3 | **Does this file read/write data?** If yes, show the schema | Same data format assumption risk as editing |
| 4 | **What is the user's actual instruction?** Quote it verbatim | Same drift prevention |

### When Running Destructive Commands

> `rm -rf`, `git reset --hard`, `git push --force`, `drop table`, etc.

1. **List all files/data this command will modify or delete**
2. **Write a one-line rollback procedure**
3. **Quote the user's current instruction verbatim**

> **If any investigation reveals a shared component, missing tests, or data schema you haven't verified → proceed with extra caution or write tests first.**

## Generated Code Anti-Patterns

> AI-generated code has specific failure modes. Check for these during `/refactor-clean`.

| # | Signature | Detection | Action |
|---|-----------|-----------|--------|
| 1 | **Single-use helpers** — function called exactly once, body ≤ 5 lines | `grep -c` on function name across codebase | Inline unless it aids readability |
| 2 | **Over-abstractions** — Manager/Singleton/Factory for what should be a constant or module-level function | Naming pattern: `*Manager`, `*Factory`, `*Singleton` with ≤ 2 methods | Flatten to function or constant |
| 3 | **Generic naming** — `processData()`, `handleRequest()`, `utils.ts` | grep for generic verbs: process, handle, manage, do | Rename to domain-specific: `parseCSVRow()`, `validateBooking()` |
| 4 | **Unrequested configurability** — optional parameters, feature flags, or strategy patterns the spec didn't ask for | Diff spec features vs code parameters | Remove. YAGNI. |
| 5 | **TODO/HACK without context** — `// TODO: fix this` with no issue link or explanation | `rg "TODO\|HACK\|FIXME" --no-filename` | Add context (issue ID + what to fix) or fix now |
| 6 | **Speculative claims** — "tests should pass", "this probably works", "seems correct" | grep for: should, probably, seems, likely, I think, I believe in agent output | Run it and show output. Claims without evidence bypass verification. |
| 7 | **Sequential awaits** — multiple independent async calls awaited one after another | Look for back-to-back `await` on unrelated calls | Use `Promise.all` / `errgroup` / `asyncio.gather` for independent calls |

## Post-Task Self-Verification (MANDATORY)

> ⛔ **Verification IS the last step of implementation.** Run this to complete the task.

```bash
python .agents/skills/verification-loop/scripts/verify.py .
```

If security-sensitive changes: `python .agents/skills/security-review/scripts/security_scan.py . --output summary`

**Rule:** If any check fails, fix it BEFORE moving on. Do NOT defer.

## Performance

- **Never optimize without a baseline measurement.** Profile → Identify bottleneck → Fix → Verify improvement.
- See `.agents/skills/performance-optimization/SKILL.md` for the full diagnostic workflow.

## Language Rules

| Language | Skill |
|----------|-------|
| Go | `.agents/skills/golang/SKILL.md` |
| TypeScript/JavaScript | `.agents/skills/typescript/SKILL.md` |
| Python | `.agents/skills/python/SKILL.md` |
| Rust | `.agents/skills/rust/SKILL.md` |
| Java | `.agents/skills/java/SKILL.md` |
| C++ | `.agents/skills/cpp/SKILL.md` |
| Kotlin | `.agents/skills/kotlin/SKILL.md` |
| Swift | `.agents/skills/swift/SKILL.md` |
| PHP | `.agents/skills/php/SKILL.md` |

## Topic-Specific Rules

| Topic | Location | Activation |
|-------|----------|------------|
| API Design | `.agents/skills/api-design/SKILL.md` | When building/reviewing APIs |
| Git Discipline | `.agents/rules/git-discipline.md` | When committing or branching |
| Shipping & Deploy | `.agents/skills/shipping/SKILL.md` | When deploying or releasing |

## Common Rationalizations

> Pre-written rebuttals to lies the agent tells itself when writing code. These bypass verification and produce technical debt.

| Rationalization | Reality |
|---|---|
| "I'll investigate the file's imports after I make the edit" | Investigation IS the first step. Editing without knowing dependents breaks consumers silently. The Pre-Edit Investigation Gate is mandatory, not optional. |
| "This code change is small — I don't need to verify what imports it" | Small changes break large things. `rg "import.*<module>"` takes 2 seconds. Running it IS the task. |
| "I'll add error handling later" | "Later" never comes. Silent error swallowing ships, accumulates, and is the hardest class of bug to diagnose. Never silently swallow errors — empty catch, `_ = err`. |
| "This function is getting long but it's fine" | 50 lines is the hard limit. A function that exceeds it has more than one responsibility. Extract now, not during refactoring. |
| "I added a helper function that wasn't in the spec — it's cleaner this way" | Unrequested helpers are generated code anti-pattern #1. If it wasn't in the spec, signal the gap. Don't add it. |
| "This optimization will obviously be needed, I'll add it now" | YAGNI. Profile first, optimize second. Premature optimization is the most reliable source of complexity debt. |
| "I'll run the verification script before I commit" | Post-task self-verification runs IMMEDIATELY after implementation, not before commit. Defer means "skip." Run `verify.py` now. |
| "The error message doesn't need to be user-friendly — this is a backend service" | Error messages that leak internal data are security vulnerabilities. Stack traces, SQL errors, internal IDs: never exposed to callers. |

## Red Flags

- A file over 400 lines (above medium; over 800 is absolute maximum — split now)
- A function over 50 lines (has more than one responsibility — extract)
- Silent error handling: `catch (e) {}`, `_ = err`, empty catch block, no logging
- Hardcoded secrets, connection strings, or API keys anywhere in source (env vars only)
- Pre-edit investigation skipped: no `rg` run to check dependents before modifying a shared module
- `verify.py` not run after implementation (verification IS the last step of the task)
- Generated code anti-patterns present: `*Manager`, `processData()`, `// TODO: fix this`, speculative claims ("should work", "probably correct")
- Any mutation of a shared data structure without confirming thread safety
