---
name: self-debug
description: Structured agent failure recovery. Capture failure state, diagnose pattern, apply minimal recovery, report. Use when looping, burning tokens, or drifting from the task. Load when the user says "you're looping" or "stop and think about what you're doing."
---

# /self-debug — Agent Failure Recovery

> This skill handles **agent failures**, not code failures.
> Code failures → Golden Rule: fix spec, regenerate.
> Agent failures → this skill: capture, diagnose, recover, report.

> ⚠️ **This is a user-directed tool.** A model that is looping lacks the metacognitive capacity to recognize its own loop. If you notice 3+ retries or token burn, **the user will tell you to stop** — that's when this skill activates.

## When to Use

- Agent is looping (same tool/command retried 3+ times)
- Token burn without forward progress
- Context drift (agent optimizing wrong subtask)
- Environment state mismatch (files missing, wrong branch, service down)
- `/orchestrate` step fails 2+ times consecutively
- **User says:** "you're looping", "stop", "think about what you're doing", "you're stuck"

## Scope Boundaries

**Use this skill for:**
- Capturing failure state before retrying blindly
- Diagnosing common agent-specific failure patterns
- Applying contained recovery actions
- Producing a structured debug report

**Do NOT use this skill for:**
- Code verification after changes → use `verification-loop`
- Build errors → use `/build-fix`
- Spec-code divergence → use Golden Rule (fix spec, regenerate)
- Framework-specific debugging → use language-specific rules

## Stream Coding Integration

- **Stage:** ⚡ BUILD — escalation path when the Spec-Test-Implement loop is blocked by agent-level failure
- **Not for:** Code bugs (→ fix spec), Build errors (→ `/build-fix`), Spec gaps (→ Spec Gate)

## Process

### 1. Detect (automatic or manual)

Triggers:
- Same tool call repeated 3+ times → automatic escalation
- User invokes `/self-debug` → manual escalation
- `/orchestrate` detects step failure 2+ times → suggests `/self-debug`

### 2. Capture

Freeze the failure state before attempting recovery:

```markdown
## Failure Capture
- Task in progress:
- Goal at time of failure:
- Error:
- Last successful step:
- Last failed tool/command:
- Repeated pattern observed:
- Environment assumptions to verify:
```

### 3. Diagnose

Match to known patterns:

| Pattern | Likely Cause | First Check |
|---------|-------------|-------------|
| Tool loop | No-exit path | List last 5 tool calls |
| Context overflow / degraded reasoning | Unbounded notes, repeated plans, oversized logs | Inspect recent context for duplication and low-signal bulk |
| File state mismatch | Wrong cwd or branch | `git status`, `ls` the expected path |
| Service down / timeout | Process not running or URL stale | Health check the expected URL/port |
| Rate limit / quota exhaustion | Retry storm or missing backoff | Count repeated calls, inspect retry spacing |
| Wrong hypothesis | Spec misread or assumption | Re-read the spec section for this task |
| Objective drift | Agent optimizing the wrong subtask — work no longer relates to original goal | Re-read the spec. Compare current work to the original objective in one sentence. |

**Key question:** Is this an **agent** failure or a **spec** failure?
- If spec failure → stop `/self-debug`, fix the spec (Golden Rule)
- If agent failure → continue to recovery

### 4. Recover

Apply the smallest action that changes the diagnosis surface:

1. Restate the objective in one sentence
2. Verify the world state (don't trust memory)
3. Shrink scope to one file/test/command
4. Run one discriminating check
5. Only then retry

### 5. Report

```markdown
## Self-Debug Report
- Failure: [pattern name]
- Root cause: [diagnosis]
- Recovery action: [what was done]
- Result: success | partial | blocked
- Spec change needed: [yes/no — if yes, describe]
- Follow-up: [next action]
```

## Escalation

If recovery does not resolve the issue after **one cycle** (Capture → Diagnose → Recover):
- **Do NOT loop.** Repeating recovery is the same anti-pattern as repeating the original failure.
- **Escalate to the user** with the Self-Debug Report
- Let the user decide: change approach, change scope, or abandon the task

## Integration with Stream Coding

| After recovery... | Then... |
|---|---|
| Code was changed during recovery | Run `verification-loop` |
| Spec gap was discovered | Fix the spec first (Golden Rule), then regenerate |
| Pattern is worth encoding | Run `/learn-eval` to extract the anti-pattern |
| Build is broken | Run `/build-fix` |
| Agent is still stuck after recovery | **Escalate to user** — do not loop |

## Checklist

- [ ] Failure state captured (not just "it failed")
- [ ] Pattern matched from diagnosis table
- [ ] Spec-vs-agent failure classification made
- [ ] Recovery action is the **smallest** possible (not "try everything")
- [ ] Report produced with evidence
- [ ] If blocked: escalated to user (not looped)

## Rationalization Prevention

| If you're thinking... | Reality |
|-----------------------|---------|
| "One more retry should fix it" | If you've retried 3 times, you're looping. Escalate. |
| "The environment is wrong, not my approach" | Capture the mismatch as evidence, then escalate — don't assume. |
| "I'll try a completely different approach" | That's a new task, not a recovery. Escalate for scope change. |
| "The failure is transient, it'll work next time" | Capture the failure state first. Transient failures need evidence too. |
| "I know the root cause, I don't need to diagnose" | If you knew, you wouldn't be in /self-debug. Follow the process. |
| "It works on my machine" | Environments differ. Check CI, check config, check dependencies. |
| "This is a flaky test, ignore it" | Flaky tests mask real bugs. Fix the flakiness or understand why it's intermittent. |

## Red Flags

- 3+ retries of the same approach with no change in evidence
- "The environment is wrong" stated without evidence
- Scope creep: trying a completely different approach instead of escalating
- No failure state captured before attempting recovery
- Fix attempted without reproducing the failure first
- Error messages acted on without verifying against source code
