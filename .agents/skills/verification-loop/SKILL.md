---
name: verification-loop
description: Activate after completing a feature, before creating a PR, after refactoring, when writing TDD tests before implementation, running the TDD gate, or checking test-first compliance. Runs build, typecheck, lint, tests, security scans, spec-conformance checks, and silent-failure hunting to verify quality gates.
---

# Verification Loop Skill

The **Verify** step in Stream Coding's "Generate → Verify → Integrate" loop. This is not a passive checklist — it is an active audit that reasons about spec conformance, hunts silent failures, and flags AI-generated code patterns.

> If verification reveals spec non-conformance → fix the spec first, then regenerate.

## When to Activate

- After completing a feature or significant code change
- Before creating a PR or merging
- After refactoring
- On every `/orchestrate` cycle between TDD and code-review

## Automated Scripts

> **This skill includes executable scripts** following the [agentskills.io](https://agentskills.io) standard.
> Scripts auto-detect the project's build system and produce structured output.

### Quick Run (replaces manual Phases 1-5)

```bash
# Run all verification checks (auto-detects build system)
python .agents/skills/verification-loop/scripts/verify.py .

# JSON output for programmatic consumption
python .agents/skills/verification-loop/scripts/verify.py . --json

# Security + Build only (P0 + P1, stop on first CRITICAL)
python .agents/skills/verification-loop/scripts/verify.py . --priority P0,P1 --stop-on-fail

# Spec conformance check (Phase 6)
python .agents/skills/verification-loop/scripts/spec_conformance.py .
python .agents/skills/verification-loop/scripts/spec_conformance.py . --spec docs/api-spec.md
```

### Script Reference

| Script | Covers | Priority |
|--------|--------|----------|
| `scripts/verify.py` | P0 Security → P1 Build → P2 Types → P3 Lint → P4 Tests → P5 Debug → P6 Stubs → P7 Arch → P9 Test Quality → P10 TDD Sequence | CRITICAL→HIGH |
| `scripts/spec_conformance.py` | Exports, API routes, file references vs spec | Spec drift |
| `scripts/tdd_check.py` | Test file existence per module, `--lock` creates hash snapshot for P10 | TDD Gate |
| `scripts/spec_test_trace.py` | Cross-references spec test IDs (UT-XXX) with test file implementations | Traceability |

> Use `--help` on any script for full usage. All produce exit code 0 (pass) or 1 (fail).
> Spec Gate pre-check script is in `skills/spec-gate/scripts/spec_precheck.py`.

### TDD Lock Flow (L005 prevention)

```bash
# Step 1: Write tests, then lock them
python .agents/skills/verification-loop/scripts/tdd_check.py . --lock

# Step 2: Write implementation code
# (do NOT modify test files after this point)

# Step 3: Verify — P10 checks the lock
python .agents/skills/verification-loop/scripts/verify.py . --priority P9,P10
```

> **If you skip `--lock`, P10 will FAIL.** If you modify tests after locking, P10 will FAIL.
> This makes gate-skipping structurally detectable.

---

## The TDD Gate

**⛔ Writing tests IS step 1 of implementation.** Implementation code starts with RED tests. Tests come from the spec, not improvisation.

> **⛔ Tests come FROM the spec, not from the implementation.** If you write code first, your tests will validate what you wrote — not what the spec says.

> **⛔ Delete means delete.** Code written before tests carries confirmation bias. Delete it and re-implement from spec-driven tests.

> Spec Gate ensures docs are AI-ready before coding.
> TDD Gate ensures tests exist as the first implementation step.
> Skip either one → you're vibe coding.

### TDD Gate Checklist

Before writing ANY implementation code for a module:

```
- [ ] Test files exist for the module being implemented
- [ ] Tests are written from the spec's Test Case Specifications
- [ ] Tests are RED (failing) — they define what to build
- [ ] Edge cases from the spec's mandatory edge case table are covered
- [ ] Test framework and conventions match the language-specific skill

All items checked → proceed to implementation. Any item unchecked → complete it now.
```

### TDD Structural Check

```bash
python .agents/skills/verification-loop/scripts/tdd_check.py . --module <module-path> --lock
```

This produces PASS/FAIL. If FAIL → write the missing test files now (run `/tdd`). If PASS → implementation can begin.

**The `--lock` flag** creates a `.tdd_lock` file containing SHA256 hashes of all test files. This lock is verified by `verify.py` P10 at VERIFY time:
- **No lock** → P10 FAIL ("TDD Gate was never run")
- **Lock exists, hashes changed** → P10 FAIL ("tests modified after implementation — confirmation bias")
- **Lock exists, hashes match** → P10 PASS

> **This makes gate-skipping structurally detectable.** The agent cannot pass verify.py without having run `tdd_check.py --lock` before implementation.

**Sequencing:** Step 1 (tests) completes fully before step 2 (implementation) begins. All test files are written and verified RED before any production source file is created or modified.

> **`.tdd_lock` is a runtime artifact.** Add `.tdd_lock` to your project's `.gitignore`. It should not be committed — it exists only to bridge tdd_check.py → verify.py P10 within a single session.

### TDD Gate Enforcement

The TDD Gate triggers at the boundary between `/tdd` (step 1) and implementation (step 2) in the Spec-Test-Implement Loop.

```
⚡ BUILD Loop:
  0. READ SPEC
  1. /tdd → Write tests from spec (RED)

  ⛔ TDD GATE — this IS step 1.5 of implementation:
     → Run: python .agents/skills/verification-loop/scripts/tdd_check.py . --module <path> --lock
     → PASS? → .tdd_lock created → proceed to step 2
     → FAIL? → write the missing test files now

  2. IMPLEMENT → Write code to pass tests (GREEN)
     ⚠️ Do NOT modify test files after this point (lock hash will mismatch)
  3. VERIFY → verification-loop
     → P9 checks assertion density + delegation
     → P10 checks .tdd_lock exists + hashes match
```

### TDD Self-Check Questions

Before writing implementation code, ask yourself:

1. **"Do test files exist for this module?"** — If no → run `/tdd` first.
2. **"Are tests currently RED?"** — If they pass already → tests are trivial or wrong.
3. **"Did I translate ALL the spec's Test Case Specifications?"** — If not → incomplete coverage.
4. **"Did I cover the mandatory edge cases?"** — Null, empty, invalid, boundaries, I/O errors.
5. **"Do my tests assert on OUTPUT, not just existence?"** — A test that only checks a route is registered, or a function exists, is not a behavioral test. Tests must assert on return values, response bodies, or side effects.
6. **"Do my tests verify DELEGATION, not just type-correct returns?"** — If a handler should call a service, the test must verify the service was called with the right arguments. A handler that returns `{status: "ok"}` without calling anything passes type checks but is a semantic stub.
7. **"Do my tests cover the WIRING, not just the parts?"** — Unit tests prove each piece works IF called. At least one integration test must prove the pieces are actually connected: request enters the app → hits the handler → calls the service → returns a real result.

### TDD Rationalization Prevention

| If you're thinking... | Reality |
|-----------------------|---------|
| "This code is too simple to test" | Simple code has the most surprising bugs |
| "I'll just quickly prototype first" | Delete means delete (see Recovery Protocol) |
| "I already tested it mentally" | Mental models miss edge cases. Run the test. |
| "The test would be trivial" | Trivial tests catch regressions. Write it. |
| "The handler just delegates to the service" | Then test that it CALLS the service. A handler that returns the right type without calling anything is a semantic stub. |
| "The interface is tested via mocks" | Mocks prove the CALLER works. Who tests the IMPLEMENTATION? If there's no concrete implementation, there's nothing behind the mock. |
| "Integration tests are VERIFY's job" | At least one wiring test belongs in TDD. Unit tests prove parts work in isolation; seam tests prove they're connected. |
| "It renders correctly" | "It renders" ≠ "it works." Does the test verify real data flows through? Hardcoded strings, fake data, and missing WebSocket connections all "render." Assert on the actual data source, not visual output. |

### What Counts as "Implementation Code"

Any code that:
- Creates or modifies production source files (not test files)
- Implements business logic, API handlers, data models
- Adds routes, middleware, services, utilities

What does NOT require the TDD Gate:
- Configuration files (`.env`, `tsconfig.json`, `go.mod`)
- Build scripts, CI/CD files
- Documentation, specs, templates
- Type definitions without logic (pure interfaces/types)
- Scaffolding (project init, directory creation)

### TDD Recovery Protocol

If you catch yourself writing implementation code without RED tests:

1. **Pause** — you skipped step 1 of implementation
2. **Delete the implementation code** — "Delete means delete." Code written before tests carries confirmation bias: your tests will validate what you wrote, not what the spec says. Delete it.
3. **State explicitly:** "⛔ Course-correcting — deleting pre-test code, writing RED tests from spec"
4. **Run `/tdd`** — write tests from the spec's Test Case Specifications (not from the deleted code)
5. **Verify RED** — tests must fail
6. **Re-implement from scratch** — now write the code to pass the spec-driven tests

### TDD Red Flags

- Any production source file created before `tdd_check.py --lock` was run for that module
- Tests that pass on the very first run before any implementation exists (tests aren't RED — they're not testing behavior)
- Test file that imports no production code (inline-data-only test — caught by P9 Layer 1)
- Test functions with zero or one assertion — existence checks, not behavior checks (caught by P9 Layer 2)
- The same test command run twice with no code change between them
- A test that asserts on a hardcoded string or static array returned by the function under test
- Test file written AFTER implementation, back-filled to describe what was built (confirmation bias — tests validate the implementation, not the spec)
- Handler test that mocks the service and never verifies the mock was called with the right arguments
- Zero integration tests in the test suite — only unit tests prove parts work in isolation, not that they're connected (L005, L015)

---

## Verification Phases

> **Prefer scripts:** Run `verify.py` to execute Phases 1-5 automatically.
> Fall back to manual commands only when scripts are unavailable or you need granular control.

### Phase 1: Build Verification

```bash
# Automated (preferred)
python .agents/skills/verification-loop/scripts/verify.py . --priority P1

# Manual fallback — detect build system and run
npm run build 2>&1 | tail -20
# OR: cargo build, go build ./..., ./gradlew build, terraform validate, etc.
```

If build fails → **STOP**. Fix before continuing. Use `/build-fix` if needed.

### Phase 2: Type Check

```bash
# Automated (preferred)
python .agents/skills/verification-loop/scripts/verify.py . --priority P2

# Manual fallback
npx tsc --noEmit 2>&1 | head -30      # TypeScript
pyright . 2>&1 | head -30              # Python
go vet ./...                            # Go
cargo check                             # Rust
```

Report all type errors. Fix critical ones before continuing.

### Phase 3: Lint Check

```bash
# Automated (preferred)
python .agents/skills/verification-loop/scripts/verify.py . --priority P3

# Manual fallback
npm run lint 2>&1 | head -30           # JavaScript/TypeScript
ruff check . 2>&1 | head -30           # Python
golangci-lint run                       # Go
cargo clippy                            # Rust
tflint --recursive                      # Terraform
```

### Phase 4: Test Suite

```bash
# Automated (preferred)
python .agents/skills/verification-loop/scripts/verify.py . --priority P4

# Manual fallback
npm run test -- --coverage 2>&1 | tail -50
# OR: go test ./... -coverprofile=cover.out
# OR: pytest --cov
# Target: 80% minimum
```

Report: Total tests, Passed, Failed, Coverage %.

> **Fresh > Stale.** After ANY code change, re-run the relevant checks. Never report results from a previous run as current — stale evidence compounds errors in long fix chains.

### Phase 5: Security Scan

```bash
# Automated (preferred — uses the security-review skill's scanner)
python .agents/skills/security-review/scripts/security_scan.py .
# OR via verify.py:
python .agents/skills/verification-loop/scripts/verify.py . --priority P0

# Manual fallback
rg -n "sk-|api_key|password|secret" --type-add 'code:*.{ts,js,py,go,tf}' -t code . | head -10
rg -n "console\.log|print\(|fmt\.Print" --type-add 'code:*.{ts,js,py,go}' src/ | head -10
rg -n "TODO|FIXME|HACK|XXX" --type-add 'code:*.{ts,js,py,go,tf}' -t code . | head -10
```

### Phase 6: Spec Conformance Audit

**This is the phase that separates this skill from a generic CI pipeline.**

For each changed file/module, actively verify against the source spec:

1. **Behavioral match** — Does the code do exactly what the spec describes? Not more, not less.
2. **Error handling match** — Does error handling match the Error Handling Matrix from the spec?
3. **Edge case coverage** — Are all documented edge cases implemented?
4. **Anti-pattern avoidance** — Did the code violate any anti-pattern listed in the spec?
5. **Interface conformance** — Do function signatures, types, and API contracts match the spec?

**If divergence detected:**

```
⚠️ DIVERGENCE: [file:line] does [X] but spec specifies [Y].
Action: Check if spec is incomplete → update spec → regenerate code.
```

> Do NOT silently fix the code. Divergence means either the spec or the code is wrong. Determine which, and fix the source of truth first.

### Phase 7: Silent Failure Hunting

Actively scan the changed code for patterns that hide real failures:

| Hunt Target | What to Look For | Why It's Dangerous |
|---|---|---|
| **Empty catch blocks** | `catch {}`, `catch (e) {}`, `except: pass` | Errors vanish — impossible to debug |
| **Dangerous fallbacks** | `.catch(() => [])`, `?? []`, `|| {}` | Returns look valid but data is missing |
| **Log-and-forget** | `console.error(e)` then continue | Error is noted but never acted on |
| **Lost stack traces** | `throw new Error(e.message)` | Original cause vanishes |
| **Missing async handling** | `async` without `try/catch` or `.catch()` | Unhandled rejection crashes at runtime |
| **Missing timeouts** | HTTP/DB calls without timeout config | Hangs indefinitely under failure |
| **Missing rollback** | Multi-step writes without transaction/rollback | Partial writes corrupt state |

For each finding, report:
- **Location**: file:line
- **Severity**: CRITICAL / HIGH / MEDIUM
- **Issue**: What fails silently
- **Impact**: What downstream effect this causes
- **Fix**: Concrete recommendation

### Phase 8: AI-Generated Code Audit

When reviewing code that was generated by an AI agent (which in Stream Coding is always), additionally check:

| Check | What to Look For |
|---|---|
| **Behavioral regressions** | Did the AI preserve existing behavior, or did it subtly change semantics? |
| **Trust boundary assumptions** | Did the AI assume internal callers are always trusted? |
| **Architecture drift** | Did the AI introduce coupling or patterns inconsistent with the codebase? |
| **Over-engineering** | Did the AI add unnecessary abstractions, unused generics, or defensive code that the spec didn't ask for? |
| **Under-engineering** | Did the AI implement the happy path but skip error paths listed in the spec? |
| **Hallucinated APIs** | Did the AI call functions, methods, or libraries that don't exist? |

### Phase 9: Live Interaction Audit (Frontend/Full-Stack Only)

**Skip if:** backend-only change with no UI impact.

Uses `browser_subagent` as an independent evaluator (see `GEMINI.md` → Evaluator Separation Principle).

1. Ensure dev server is running
2. For each changed feature, create a `browser_subagent` with:
   - Spec user stories (verbatim) + Done Definition + URL
   - **No build context** — don't describe how the code was written
   - Instruct: *"You are QA. Test each behavior. Screenshot. PASS/FAIL. Assume ≥3 bugs."*
3. Subagent checks: broken layouts, dead buttons, missing feedback, navigation failures, empty data
4. For each FAIL: DIVERGENCE (fix spec first) or BUG (fix code)

### Circuit Breaker (3-Failure Rule)

If the same error fingerprint (file path + error message) persists across 3 consecutive fix-and-verify cycles:

1. **STOP** the verification loop
2. **Escalate:** The error is architectural, not fixable by patching code
3. **Action:** Review the spec — does it specify an approach that structurally cannot produce correct code?
4. **Signal:** "⛔ Circuit breaker: [error fingerprint] persisted across 3 cycles. This is a spec/architecture issue, not a code bug."

> **Why:** Without a circuit breaker, the agent loops indefinitely on unfixable errors (see L022). The 3-failure threshold distinguishes "needs another iteration" from "needs a different approach."

## Output Format

```
VERIFICATION REPORT
==================

Build:       [PASS/FAIL]
Types:       [PASS/FAIL] (X errors)
Lint:        [PASS/FAIL] (X warnings)
Tests:       [PASS/FAIL] (X/Y passed, Z% coverage)
Security:    [PASS/FAIL] (X issues)
Spec:        [CONFORMS/DIVERGES] (X divergences)
Silent:      [CLEAN/X findings] (X silent failure patterns)
AI-Audit:    [CLEAN/X findings]
Interaction: [PASS/FAIL/SKIPPED] (X/Y flows tested, Z issues found)

Overall:     [READY/NOT READY] for PR

Issues to Fix:
1. [CRITICAL] ...
2. [HIGH] ...

Divergences (fix spec first):
1. ...
```

## Continuous Mode

For long sessions, run verification at natural checkpoints:
- After completing each function or module
- After finishing a component
- Before moving to the next task in `/orchestrate`
- Before hitting context limits (save state before it's lost)

---

**Remember**: Verification is not optional. It's the feedback loop that makes Stream Coding work. Phases 1-5 catch mechanical issues. Phases 6-8 catch semantic issues that CI pipelines miss.
