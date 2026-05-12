---
description: Causal debugging for multi-hypothesis bugs. Use when a failure has multiple plausible root causes that need parallel investigation. Fills the gap between /self-debug (agent stuck) and /build-fix (build broken).
name: trace
---

# /trace — Causal Debugging

> Use when a bug has **multiple plausible causes** and serial trial-and-error wastes cycles.
> If the cause is obvious → use `/build-fix` instead.
> If the agent is stuck, not the code → use `/self-debug` instead.

## When to Use

**Auto-triggers from `/build-fix`:**
- `/build-fix` Phase B produces 2+ competing hypotheses → switch to `/trace` Step 3
- Same error survives 2 fix attempts with different fixes

**User-invokable:** `/trace` — for any bug where root cause is unclear

**Not for:** Obvious single-cause bugs (→ `/build-fix`), agent loops (→ `/self-debug`)

## Stream Coding Integration

- **Stage:** ⚡ BUILD — escalation from `/build-fix` when simple fixes stall
- **Principle:** Hypothesize in parallel, test independently, converge on evidence
- **Golden Rule still applies:** If root cause is a spec gap → fix spec first

## Process

### Step 1: OBSERVE — Capture the failure precisely

```
What is the exact symptom?
  - Error message (FULL, not first line)
  - When does it occur? (always, intermittent, specific conditions)
  - What was the last known working state?
```

### Step 2: FRAME — State the debugging question

Write ONE clear question that, if answered, resolves the bug:

> "Why does [component] produce [symptom] when [condition]?"

Examples:
- "Why does the watcher mark deploys as COMPLETED before the pipeline runs?"
- "Why does `get_email_from_credential()` return 'Identity Missing'?"

### Step 3: HYPOTHESIZE — List ALL plausible causes (minimum 2)

| # | Hypothesis | Evidence for | Evidence against | Test |
|---|-----------|-------------|-----------------|------|
| H1 | [cause] | [what supports it] | [what contradicts it] | [how to verify] |
| H2 | [cause] | [what supports it] | [what contradicts it] | [how to verify] |
| H3 | [cause] | [what supports it] | [what contradicts it] | [how to verify] |

> **Rule:** If you have only 1 hypothesis, you're not debugging — you're guessing. Find at least one alternative explanation.

### Step 4: EVIDENCE — Test each hypothesis independently

For each hypothesis:
1. Design a test that **distinguishes** it from the others
2. Run the test and record the result
3. Mark: ✅ CONFIRMED / ❌ ELIMINATED / ⚠️ PARTIAL

> **Key:** Test hypotheses in order of cheapest-to-verify first. A `grep` or `git log` check before a full reproduction run.

### Step 5: CONVERGE — Identify the root cause(s)

- If exactly 1 confirmed → fix it
- If multiple confirmed → they may be **stacking** (all contributing). Fix in dependency order.
- If 0 confirmed → your hypotheses were wrong. Back to Step 1 with new observations.

### Circuit Breaker

If Step 5 returns 0 confirmed hypotheses **twice** (2 full cycles with no confirmed root cause):

1. **STOP** — the bug is likely environmental or architectural, not a code defect
2. **Escalate** to the user with the trace report
3. **Do NOT** start a 3rd cycle

## Output

Produce a trace report (see `.agents/templates/TRACE_REPORT.md`) and attach to the fix commit.

## Rationalization Prevention

| If you're thinking... | Reality |
|-----------------------|---------|
| "I only have one hypothesis" | If you have only 1, you're guessing, not debugging. Find an alternative. |
| "I'll skip the evidence phase, the cause is obvious" | Obvious causes are confirmed by evidence in 30 seconds. Skip = guess. |
| "Let me try a third cycle" | Two full cycles with 0 confirmed causes → escalate, don't loop. |
| "This hypothesis is cheap to just fix" | Testing is cheaper than fixing wrong. Verify BEFORE fixing. |
| "The bug is too complex for /trace" | /trace IS for complex bugs. If it were simple, /build-fix would have worked. |

## Red Flags

- Single hypothesis generated (guessing, not debugging)
- Fix applied without testing the hypothesis first
- 3+ cycles with zero confirmed causes (should have escalated at 2)
- Evidence phase skipped ("the cause is obvious")
- Trace report missing or not attached to fix commit
- Hypothesis contradicted by evidence but pursued anyway
