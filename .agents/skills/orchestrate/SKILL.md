---
description: Multi-step pipeline for complex tasks. Chains plan, tdd, review, security in sequence with structured handoffs.
name: orchestrate
---

# /orchestrate — Multi-Step Pipeline

## When to Use

This workflow orchestrates multiple steps in sequence for complex tasks requiring planning, implementation, review, and verification.

## Stream Coding Integration

- **Stage:** ⚡ BUILD — structures the Generate-Verify-Integrate loop
- **Golden rule:** If code diverges from spec → fix the spec, not the code
- **Each handoff** MUST reference the source spec

## Workflow Types

| Type | Pipeline | Use Case |
|------|----------|----------|
| `feature` | plan → tdd → review → security | New feature |
| `bugfix` | diagnose → tdd → fix → review | Bug fix |
| `refactor` | analyze → plan → refactor → review | Refactoring |
| `security` | audit → plan → fix → verify | Security fix |

## Process

### 1. Select the type

```
/orchestrate feature "Feature description"
/orchestrate bugfix "Bug description"
```

### 1.5. Define Done

Before starting implementation, write a Done Definition that bridges spec → testable implementation:

```markdown
## Done Definition: [Feature/Task Name]
**Spec source:** [link to spec section]

### Testable Behaviors (→ feeds TDD Gate)
1. [User action] → [Expected result]
2. [API call] → [Expected response]
3. [Edge case] → [Expected handling]

### Verifiable States (→ feeds Phase 9 Live Interaction Audit)
- [ ] [Page/component/endpoint] exists and is accessible
- [ ] [Data] flows from [source] to [destination]
- [ ] [Error case] returns [specific feedback]

### Out of Scope
- [Explicitly deferred items]
```

**Gate:** Compare against spec. Trim anything not in spec. Add anything spec requires but is missing.

### 2. Run each step

**⛔ Pre-implementation gate (mandatory before ANY implementation step):**
```bash
python .agents/skills/verification-loop/scripts/tdd_check.py . --module <path> --lock
```
If FAIL → write tests now (run `/tdd`). Do NOT proceed to implementation until PASS.

The `--lock` flag creates a `.tdd_lock` file with SHA256 hashes of all test files.
`verify.py` P10 checks this lock:
- **No lock file** → TDD Gate was never run → P10 FAIL (blocks commit)
- **Lock exists, hashes differ** → tests modified after implementation → P10 FAIL
- **Lock exists, hashes match** → TDD sequence was followed → P10 PASS

**Step: Plan**
- If `docs/CODEMAPS/` exists, read all `.md` files in it to scope the affected modules
- Run `/plan` or `/strategy` depending on complexity
- **Output:** Implementation plan conforming to the spec
- **Gate:** Plan validated before continuing

**Step: TDD (if applicable)**
- Run `/tdd` to write tests first
- **Output:** RED tests defining expected behavior
- **Gate:** Tests written and runnable (they fail — that is expected)

**Step: Review**
- Run `/code-review` to verify spec-to-code conformance
- **Output:** Conformance report
- **Gate:** Zero CRITICAL, all HIGH addressed

**Step: Security (if applicable)**
- Run `/security-review` for security audit
- **Output:** Security report
- **Gate:** Zero CRITICAL security issues

### 3. Between Steps — Handoff Protocol

Between steps, produce a structured handoff:

| Field | Content |
|-------|---------|
| **What done** | Artifact path + 1-sentence summary of what was produced |
| **Gate result** | PASS/FAIL + evidence (test count, lint output, review verdict) |
| **What's open** | Unresolved questions, deferred items, known gaps |
| **Expected output** | What the next step should produce and where to save it |

**Example:**
> Plan → TDD: Plan saved to `docs/specs/01_auth.md`. Gate: Spec Gate 10/10.
> Open: OAuth provider choice deferred to user.
> Expected: RED tests in `tests/test_auth.py` covering §3 Test Cases + §4 edge cases.

**Regression check:** After completing each major task, run build to verify no regression before starting the next task.

## Parallel Execution

- Review and Security can run in parallel (no dependency)
- Plan and TDD are sequential (TDD depends on the plan)
- Plan is always the first step

## Synthesis Obligation

When a research step completes, you MUST synthesize before delegating follow-up work.

**Anti-pattern (lazy delegation):**
> "Based on your findings, fix the auth bug"
> "The research found an issue. Please fix it."

**Required pattern (synthesized spec):**
> "Fix the null pointer in src/auth/validate.ts:42. The user field on Session is
> undefined when sessions expire but the token remains cached. Add a null check
> before user.id access — if null, return 401 with 'Session expired'."

A well-synthesized handoff gives ALL specifics: file paths, line numbers, exact behavior expected. If you write "based on your findings" or "based on the research", you have failed to synthesize.

## Browser Subagent Context Reuse

When using `browser_subagent` for UI verification, decide whether to reuse a previous subagent's context (`ReusedSubagentId`) or start fresh:

| Situation | Decision | Why |
|-----------|----------|-----|
| Previous subagent navigated to the exact page needed | **Reuse** | Page state already loaded |
| Previous subagent was exploring broadly | **Fresh** | Avoid noise from unrelated pages |
| Correcting a failed browser interaction | **Reuse** | Error context helps debug |
| Verifying a different page or flow | **Fresh** | Clean state avoids interference |

## Parallel Tool Calls

In Antigravity, parallelism means issuing multiple tool calls in a single turn (not multi-agent workers).

| Task Type | Execution | How |
|-----------|-----------|-----|
| Reading multiple files | **Parallel** | Multiple `view_file` / `grep_search` in one turn |
| Running independent commands | **Parallel** | Multiple `run_command` in one turn |
| File edits | **Sequential** | One edit tool per file at a time |
| Research + file reading | **Parallel** | `search_web` + `view_file` in one turn |

**Maximize parallelism on research.** Issue all independent reads and searches in a single turn.

When using `browser_subagent`, always include a purpose statement in the Task:
- "This research will inform a PR description — focus on user-facing changes."
- "I need this to plan an implementation — report file paths, line numbers, and type signatures."
- "This is a quick check before we merge — just verify the happy path."

## Rationalization Prevention

| If you're thinking... | Reality |
|-----------------------|---------|
| "Based on the research findings, fix it" | That's lazy delegation. Synthesize: file, line, exact fix. |
| "The handoff is obvious, I'll skip it" | Without structured handoffs, context leaks between steps. |
| "I'll skip the TDD gate, the change is small" | Small changes have the most surprising regressions. |
| "Review and security can wait until the end" | They run in parallel — no reason to defer. |
| "The Done Definition is the same as the spec" | Done Definition bridges spec → testable behaviors. Write it. |

## Red Flags

- Delegation without file paths, line numbers, or type signatures
- "Based on the research, fix it" — no synthesis step
- Handoff that says "see above" instead of structured context
- Skipping TDD Gate for "small changes"
- Review and security deferred to end instead of running in parallel
- Done Definition missing or identical to spec text

