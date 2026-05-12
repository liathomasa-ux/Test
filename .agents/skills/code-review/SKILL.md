---
description: Code-to-spec conformance audit. Verifies generated code matches the spec, security rules, and language standards. If divergence → flag the spec, not the code.
name: code-review
---

# /code-review — Conformance Audit

> **Stream Coding reminder:** This is not a classic code review. It is a **conformance audit**: does the code match the spec? If not, the spec is corrected first (Golden Rule). **Do NOT modify code during review** — read, assess, report.

## Process

### 0. Evaluator Separation Check

If you wrote the code being reviewed → follow `GEMINI.md` → Evaluator Separation Principle.
Display the bias warning, wait for user response. If proceeding: adopt adversarial framing.

> **Model diversity:** For high-stakes reviews, use a **different model** than the one that generated the code. Two instances of the same model share the same hallucination blind spots — correlated failures pass every review.

### 0b. Automated conformance (already handled)

P8_SpecConformance in `verify.py` covers structural drift (routes, exports, files). This step handles the **semantic** conformance that scripts can't catch.

### 1. Establish review scope

Before reviewing anything, determine what changed:

```bash
# PR review — detect actual base branch
gh pr view --json baseRefName,mergeStateStatus,statusCheckRollup 2>/dev/null

# Local review — prefer staged, then unstaged
git diff --staged --stat
git diff --stat

# Fallback if shallow history
git show --patch HEAD --stat
```

**If PR metadata available**, check merge readiness first:
- If required checks are **failing or pending** → report "review should wait for green CI" — resolve before continuing
- If PR shows **merge conflicts** → report "conflicts must be resolved first" — resolve before continuing
- If merge readiness cannot be verified → state this explicitly before continuing

### 2. Gather sources of truth

Before reviewing, read:
1. **The implementation spec** — code must match it exactly
2. **Security rules:** `.agents/skills/security-review/SKILL.md`
3. **Language rules:** `.agents/skills/<language>/SKILL.md` (includes the Review Checklist)

### 3. Run diagnostic commands

Run the project's canonical check commands before starting the review:

```bash
# Type checking (language-dependent)
# TypeScript: prefer project's typecheck script, use relevant tsconfig
npm run typecheck --if-present || tsc --noEmit -p <relevant-config>

# Linting
eslint . --ext .ts,.tsx,.js,.jsx  # or ruff check . / golangci-lint run / etc.
```

If typecheck or linting **fails** → report the errors and resolve them first. Reviewing code that doesn't build wastes effort.

### 4. Apply the language-specific review checklist

Load the Review Checklist from `.agents/skills/<language>/SKILL.md` and apply it to the diff. The checklist is organized by severity (CRITICAL → HIGH → MEDIUM).

Additionally, check these universal items:

#### CRITICAL — Blocking, fix immediately

- [ ] Hardcoded secrets (API keys, passwords, tokens)
- [ ] SQL injection (string concatenation in queries)
- [ ] XSS (unescaped user input rendered in HTML)
- [ ] Path traversal (user-controlled file paths)
- [ ] CSRF (state-changing endpoints without protection)
- [ ] Auth bypass (protected routes without verification)
- [ ] Secrets in logs (tokens, PII)

#### HIGH — Fix before merge

- [ ] Functions > 50 lines
- [ ] Files > 800 lines
- [ ] Nesting > 4 levels
- [ ] Missing error handling (empty catches, unhandled rejections)
- [ ] Direct mutations (instead of immutable copies)
- [ ] `console.log` / print debug in production
- [ ] New code without tests
- [ ] Dead code (commented out, unused imports, unreachable branches)

#### MEDIUM — Note

- [ ] O(n^2) algorithms when O(n) or O(n log n) is possible
- [ ] Unnecessary re-renders (non-memoized components)
- [ ] Full library imports instead of specific modules
- [ ] Repeated computations without cache
- [ ] Synchronous I/O in an async context

#### LOW — Suggestion

- [ ] TODO/FIXME without ticket number
- [ ] Public APIs without documentation
- [ ] Unexplained magic numbers
- [ ] Variables named `x`, `tmp`, `data` in non-trivial code

#### Framework-Specific: React / Next.js (HIGH)

When the project uses React or Next.js, also check:

- [ ] Missing dependency arrays — `useEffect`/`useMemo`/`useCallback` with incomplete deps
- [ ] State updates in render — calling setState during render causes infinite loops
- [ ] Missing keys in lists — using array index as key when items can reorder
- [ ] Prop drilling — props passed through 3+ levels (use context or composition)
- [ ] Client/server boundary — using `useState`/`useEffect` in Server Components
- [ ] Missing loading/error states — data fetching without fallback UI
- [ ] Stale closures — event handlers capturing stale state values

#### Framework-Specific: Backend / API (HIGH)

When reviewing backend or API code, also check:

- [ ] Unvalidated input — request body/params used without schema validation
- [ ] Missing rate limiting — public endpoints without throttling
- [ ] Unbounded queries — `SELECT *` or queries without LIMIT on user-facing endpoints
- [ ] N+1 queries — fetching related data in a loop instead of a join/batch
- [ ] Missing timeouts — external HTTP calls without timeout configuration
- [ ] Error message leakage — sending internal error details to clients
- [ ] Missing CORS configuration — APIs accessible from unintended origins
- [ ] **Pipeline seam coverage** — every spec multi-step pipeline has at least one test exercising full entry→exit
- [ ] **Spec timeout enforcement** — every row in the spec's Timeouts/Rate-Limit table has a matching timeout implementation in code
- [ ] **DDL column parity** — every column in INSERT/UPDATE matches a column in the migration CREATE TABLE, not spec shorthand

#### Silent Failure Hunting (HIGH)

Actively scan the diff for patterns that hide real failures:

- [ ] Empty catch blocks — `catch {}` or `except: pass`
- [ ] Dangerous fallbacks — `.catch(() => [])`, `?? []`, `|| {}` that return valid-looking data
- [ ] Log-and-forget — `console.error(e)` then continue as if nothing happened
- [ ] Lost stack traces — `throw new Error(e.message)` discards original cause
- [ ] Missing async handling — `async` without `try/catch` or `.catch()`
- [ ] Missing rollback — multi-step writes without transaction/rollback

#### AI-Generated Code Addendum (MEDIUM)

When reviewing code generated by an AI agent (which in Stream Coding is always):

- [ ] Behavioral regressions — did the AI subtly change existing semantics?
- [ ] Trust boundary assumptions — did the AI skip auth/validation on internal callers?
- [ ] Architecture drift — did the AI introduce patterns inconsistent with the codebase?
- [ ] Over-engineering — unnecessary abstractions the spec didn't ask for?
- [ ] Hallucinated APIs — calls to functions, methods, or libraries that don't exist?

### 5. Confidence-based filtering

- **Report** only if > 80% confident it is a real problem
- **Ignore** stylistic preferences unless they violate project conventions
- **Consolidate** similar issues ("5 functions without error handling" not 5 separate findings)
- **Ignore** unmodified code except CRITICAL security issues

### 6. Spec-to-code semantic conformance (the gap scripts can't fill)

> ⛔ **This is what separates VERIFY from retrocheck.** P8 catches structural drift. This step catches semantic drift — logic that compiles, routes that exist, but behavior that doesn't match the spec.

**Read every source file in the module being reviewed.** Track files read vs total. If the ratio is < 100%, the review is incomplete.

For each module in scope:

```
1. Read the spec's functional requirements for this module
2. Read EVERY implementation file (track count: X/Y files)
3. For each requirement in the spec:
   - Does the code implement it? [YES / NO / PARTIAL]
   - If PARTIAL: cite exact file:line where implementation stops
4. Wiring check:
   - Is every handler/service connected to the entry point? [YES / NO]
   - Are all interfaces backed by concrete implementations? [YES / NO]
   - Are there disconnected components (built but not called)? [YES / NO]
5. Test quality:
   - Do tests assert on BEHAVIOR, not just existence? [YES / NO]
   - Do tests verify DELEGATION (handler calls service)? [YES / NO]
   - Is there at least one integration test proving end-to-end wiring? [YES / NO]
```

**If any requirement is PARTIAL or NO → DIVERGENCE.** Apply the Golden Rule: fix spec first, then code.

### 7. Produce the report

Use the following format:

```
[SEVERITY] Issue title
File: path/to/file.ext:42
Issue: Problem description
Fix: Concrete suggestion

## Review Summary
| Severity | Count | Status |
|----------|-------|--------|
| CRITICAL | 0     | pass   |
| HIGH     | 2     | warn   |
| MEDIUM   | 3     | info   |
| LOW      | 1     | note   |

Positive Observations:
- [Pattern or decision worth reusing in other modules]
- [Good error handling, clean abstraction, spec-conformant edge case coverage]

Verdict: APPROVE / WARNING / BLOCK
```

## Verdict Criteria

| Verdict | Condition |
|---------|-----------|
| **APPROVE** | 0 CRITICAL, 0 HIGH |
| **WARNING** | 0 CRITICAL, HIGH > 0 (merge with caution) |
| **BLOCK** | CRITICAL > 0 (mandatory fix before merge) |

### Divergence Rule

If the review detects behavior that does not match the spec:

> ⚠️ **DIVERGENCE**: Code does [X] but spec specifies [Y].
> **Action**: First check if the spec is incomplete → update the spec → regenerate the code.

## Rationalization Prevention

| If you're thinking... | Reality |
|-----------------------|---------|
| "I wrote this code, I know it's correct" | You also wrote the bugs. Show the bias warning. |
| "The build passes, that's enough" | Builds catch syntax, not logic. Run the full checklist. |
| "This divergence is minor, I'll note it" | Golden Rule: fix the spec, then fix the code. "Noting" divergence is how specs become fiction. |
| "80% confidence is too strict a threshold" | Lowering the bar floods the review with noise. Hold the line. |
| "Lint warnings aren't worth fixing" | Warnings compound. Fix them now or they become permanent. |
| "AI-generated code is probably fine" | AI code needs MORE scrutiny, not less. It's confident and plausible, even when wrong. |
| "I'll check the key files for this module" | Read EVERY file. If you didn't read it, you didn't review it. |
| "The tests pass so the logic is correct" | Tests passing proves the tests pass. It doesn't prove spec conformance. |
| "The handler exists so the feature works" | Does the handler call the service? Does the service do anything? Existence ≠ implementation. |

## Red Flags

- "LGTM" without evidence of actual review
- Spec divergence noted but not resolved (noted ≠ fixed)
- Review that only checks if tests pass (ignoring architecture, security, readability)
- Self-review without the bias warning shown to user
- Code merged without any review process
- Confidence threshold lowered because "it's mostly fine"
