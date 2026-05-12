# 🔍 VERIFY Stage — Quality Gates

> 5% of effort. VERIFY is part of completing the task — it is not done without it.

**Mandatory skills:** `verification-loop` (full quality check), `security-review` (security audit)
**Mandatory workflows:** `/verification-loop` → `/code-review` → `/security-review`

## Why This Stage Exists

Verification was previously embedded in BUILD (steps 3-5). In practice, AI agents skip these steps because:
- They're eager to "finish" and commit
- Verification feels like overhead when you're "almost done"
- There's no completion checkpoint — no defined "this IS the next step" like Spec Gate or TDD Gate

**VERIFY is now a hard gate.** Just like you can't BUILD without passing TDD Gate, you can't HARDEN without passing Verify Gate.

## Evaluator Separation Principle

The agent that wrote the code SHOULD NOT be the sole evaluator. Agents reliably praise their own work.

**UI verification → use `browser_subagent`** (genuine separation — fresh context, zero build memory).
Feed it ONLY: spec user stories, URL, Done Definition. Instruct: *"You are QA. Assume ≥3 bugs."*

**Code review → warn the user** before running `/code-review` on your own code:
> ⚠️ I wrote this code and I'm about to review it. For independent review: start a new conversation or switch models. Reply "proceed" for adversarial self-review.

**Adversarial fallback** (if user says proceed): assume ≥3 unfound bugs, never rationalize away findings, cite positive evidence for every APPROVE.


## The Verify Gate

```
⛔ VERIFY GATE — completing these items IS the path to ✅ HARDEN

1. VERIFICATION LOOP: Run verification-loop skill
   - python .agents/skills/verification-loop/scripts/verify.py .
   - Build, typecheck, lint, test, security scan, stub detection, architecture, spec conformance, test quality
   - P8_SpecConformance: Automated spec/code drift detection (exports, routes, files)
   - P9_TestQuality: Flags test files without behavioral assertions (existence-only tests)
   - ALL must PASS. If any fail → fix, re-run
   - If P8 DIVERGENCE → classify each finding individually as TRUE_POSITIVE or FALSE_POSITIVE with a one-line justification. Never batch-dismiss.
   - If P8 DIVERGENCE → fix spec first, then code
   - If P9 FAIL → tests lack assertions. Go back and add real behavioral assertions from the spec's Test Case Specifications.

2. CODE REVIEW: Run /code-review workflow
   - Spec-to-code conformance audit
   - 0 CRITICAL, 0 HIGH required for APPROVE
   - If BLOCK → fix issues, re-run from step 1

3. SECURITY REVIEW: Run /security-review workflow
   - OWASP Top 10, secrets detection, dependency audit
   - 0 CRITICAL required
   - If BLOCK DEPLOY → fix issues, re-run from step 1

4. LINT & ERROR CHECK: Verify @[current_problems]
   - Zero new errors or warnings

If ANY item fails → fix and re-run. The task includes passing all items.
All items pass → the task continues to ✅ HARDEN.
```

> ⛔ **When a gate finding looks like a false positive, the valid responses are:**
> 1. **Fix the code** — the gate is right, your code is wrong
> 2. **Fix the tooling** — the gate regex/logic is too broad → fix `verify.py` so it stops producing this class of FP
> 3. **Escalate to the user** — you're unsure which is wrong
>
> **"Label as ⚠️ known FP and move on" is NOT a valid response.** That's rationalizing a gate failure — same impulse as skipping a gate (L005). If the gate is wrong, fix the gate (L017: structural > process).

> ⛔ **P6_StubDetection is a BUILD-completeness gate, not a quality signal.**
> If P6 finds stubs → BUILD is incomplete. Go back and implement the handler fully.
> No stubs, no placeholders, no 501 handlers. If the spec defines it, the code implements it.

> ⛔ **Interface-only modules are incomplete BUILD.**
> If an interface exists but has zero concrete implementations in the project → BUILD is incomplete.
> Mocking an interface in tests does NOT count as implementing it. Someone has to write the real thing.

> ⛔ **Wiring gaps are incomplete BUILD.**
> If a component works in isolation but the entry point (main, router, server) doesn't connect to it → BUILD is incomplete.
> The app must function end-to-end. Independently-working parts that aren't connected are not a working application.

## Verify Gate Output

```
VERIFY GATE REPORT
==================
Verification Loop:  [PASS/FAIL]
Spec Conformance:   [CONFORMS/DIVERGES] (X divergences)
Code Review:        [APPROVE/WARNING/BLOCK]
Security Review:    [DEPLOY/BLOCK]
Lint/Errors:        [CLEAN/X issues]

Gate: [PASS → proceed to HARDEN] / [FAIL → fix and re-verify]
```

## Common Rationalizations

> Pre-written rebuttals to lies the agent tells itself during VERIFY. Self-policing is unreliable (L003) — these rationalizations cause bugs to reach HARDEN.

| Rationalization | Reality |
|---|---|
| "All tests pass — it's good" | Tests are necessary, not sufficient. They don't catch architecture problems, security issues, readability failures, or spec divergence. All 4 gate items must pass. |
| "I wrote this code — I know it's correct" | Authors are blind to their own assumptions (L003). Agents reliably praise their own work. If the user says "proceed" on self-review, assume ≥3 unfound bugs. |
| "The P8 divergence is obviously a false positive" | "Obviously" is rationalization. Classify every P8 finding individually as TRUE_POSITIVE or FALSE_POSITIVE with a one-line justification. Batch dismissal is gate-skipping (L005). |
| "P6 stubs are placeholders I'll fill in — it's fine to move on" | P6 is a BUILD-completeness gate. Stubs in VERIFY mean BUILD is incomplete. Go back and implement before verifying. |
| "The security review is overkill for this feature" | The security review is not feature-scoped — it's boundary-scoped. Any handler that touches user input, auth, or external data requires it. |
| "I'll run verify.py in HARDEN, not now" | HARDEN reruns verify.py by design — because agents try to skip it in VERIFY. Running it now prevents discovering regressions in HARDEN when the fix cost is higher. |
| "The UI looks right" | "Looks right" is not evidence. Use `browser_subagent` with fresh context, spec user stories, and the instruction "Assume ≥3 bugs." Visual agreement is not functional verification. |
| "This divergence finding is a false positive — I'll label it and move on" | "Label and move on" is not a valid response. Fix the code, fix the tooling, or escalate. Labeled FPs accumulate into a gate with no teeth. |

## Red Flags

- Declaring VERIFY complete without running `verify.py` and seeing ALL items PASS
- Self-reviewing code you wrote without warning the user or switching models
- Batch-dismissing P8 divergences as "false positives" without per-finding justification
- Skipping the security review because the feature "doesn't touch auth"
- UI verification via description ("it looks like it should work") instead of `browser_subagent` with QA instructions
- No evidence in the report (no test output, no build output, no screenshots)
