# Workflow & Skill Orchestration

> How to route tasks through the right workflows and skills.

## Decision Tree

When the user asks to implement something:

```
1. Existing docs? → /audit (clean them first)
2. Idea vague or half-formed? → /clarify (shape it into a concept; skip if Clarity Score ≥ 4/5)
3. Strategy clear? → /strategy (7 Questions)
4. Spec ready? → /spec-gate (score = 10/10)
5. Spec Gate passed? → /adversarial-review (0 CRITICAL remaining)
6. Adversarial passed? → /plan (detailed implementation plan)
7. Plan confirmed? → /orchestrate (structured pipeline with handoffs)
8. Build broken? → /build-fix (incremental) → 2+ hypotheses? → /trace
9. Code written? → /verification-loop + /code-review + /security-review
10. Verify passed? → /doc-update + /refactor-clean + /learn-eval
11. Harden done? → COMMIT (only now!)
```

## Workflow + Skill Reference

| Situation | Workflow | Skill | Output |
|-----------|----------|-------|--------|
| Research before starting | `/research` | — | Adopt/Adapt/Build decision |
| Decision needs data | `/experiment` | — | Experiment report + ADR evidence |
| Vague or half-formed idea | `/clarify` | — | Concept one-pager in `docs/concepts/` |
| New project/feature | `/strategy` | — | Strategic Blueprint + ADRs |
| Existing docs to clean | `/audit` | — | Docs reduced 40-50% |
| Spec to validate | `/spec-gate` | `spec-gate` | Score = 10/10 |
| Spec epistemic quality | `/adversarial-review` Step 0 | — | 0 CRITICAL, cross-doc consistency |
| Spec to stress-test | `/adversarial-review` | — | 0 CRITICAL issues |
| Feature to plan | `/plan` | — | Step-based plan, confirmed |
| Code to generate | `/orchestrate` | all relevant | Spec-conformant code |
| Tests to write | `/tdd` | — | Tests from spec + E2E |
| Build broken | `/build-fix` | — | Passing build |
| Multi-cause bug | `/trace` | — | Trace report + root cause |
| Agent loop/failure | `/self-debug` | `self-debug` | Recovery report |
| Code to audit | `/code-review` | `security-review` | CRITICAL/HIGH/MEDIUM/LOW |
| Security audit | `/security-review` | `security-review` | OWASP + secrets scan |
| Multi-step task | `/orchestrate` | all relevant | SHIP/NEEDS WORK/BLOCKED |
| Dead code cleanup | `/refactor-clean` | — | Clean codebase |
| Doc/code sync | `/doc-update` | `doc-update` | Zero divergence |
| Spec patterns | `/learn-eval` | — | Documented patterns |
| Quality check | — | `verification-loop` | Build/type/lint/test report |
| Performance issue | — | `performance-optimization` | Measure→Fix→Verify |
| CI/CD setup | — | `ci-cd` | Quality gate pipeline |
| Side question | `/aside` | — | Answer without losing context |
| Architecture map | `/update-codemaps` | — | Token-lean `docs/CODEMAPS/` |
| Context lost | `/reload` | — | Full agent config reload |

## Skill Auto-Invocation

Skills in `.agents/skills/` activate automatically based on context:

| Detected Context | Skill Activated |
|------------------|----------------|
| Auth, secrets, API, payments | `security-review` |
| Feature completion, pre-PR | `verification-loop` |
| Spec validation, spec gate | `spec-gate` |
| New feature, API change | `doc-update` |
| UI/UX, landing page, dashboard | `ui-ux-pro-max` |
| Performance bottleneck | `performance-optimization` |
| CI pipeline, deployment | `ci-cd` |
| Agent loop, repeated failure | `self-debug` |

## Parallel vs Sequential Execution

| Situation | Execution | Justification |
|-----------|-----------|---------------|
| Review + Security Check | **Parallel** | No dependency |
| Plan → TDD → Implementation | **Sequential** | Each depends on previous |
| Multiple independent modules | **Parallel** | Speed without risk |
| Architecture + Risk assessment | **Parallel** | Complementary info |

## Sub-Agent Context Negotiation

When delegating to a sub-agent:

1. **Pass the objective**, not just the query — "Check security BECAUSE this is a payment endpoint"
2. **Pass the spec constraints** — "The spec requires bcrypt for hashing, not SHA"
3. **Never exceed 10 iterative cycles** — accept and document limitations
4. **Protect the main context** — Delegate exploration, keep main session clean
5. **Add a purpose statement** — "This research will inform X" so sub-agent calibrates depth
6. **NEVER delegate understanding** — Synthesize research results yourself before directing follow-up work

## Numbered Step Enforcement

> Every numbered step in a workflow SKILL.md is a checklist item, not a suggestion. (L082)

For each step in a numbered workflow:
1. **Check** if the step's dependent tool/server/MCP is available
2. **If available** → execute the step
3. **If unavailable** → report to user with the exact error (tool name, error message)
4. **Never skip silently** — a skipped step without a reported reason is a gate violation

## Session-Start Protocol

> Multi-project work (e.g., Project-A + Project-B + Project-C in parallel) creates context contamination risk.
> Run this check at the start of every session before writing any code or spec.

1. **Active project** — Which workspace is active? Is there a risk of cross-project contamination?
2. **Current stage** — DISCOVER / STRATEGY / SPEC / BUILD / VERIFY / HARDEN? Load the relevant stage rule.
3. **Spec in scope** — Which spec file is the source of truth for this session? Read it before acting.
4. **Gate status** — Spec Gate passed? TDD Gate passed? `.tdd_lock` present for the current module?
5. **Open items** — What was the last decision or blocker from the previous session?
6. **Pull learnings** — If `learnings-hub` MCP is connected: call `pull_learnings` with relevant tags (e.g., language, framework) to seed context with cross-workspace patterns. If the server is unavailable, **report it to the user** — do not skip silently.

> If any of 1-5 is unknown → ask the user before starting. Contaminated context produces contaminated code.

## Resource Discovery

Each workflow reads its required resources by exact path:
- **Language rules:** `.agents/skills/<language>/SKILL.md`
- **Universal standards:** `.agents/rules/coding-standards.md`
- **Security rules:** `.agents/skills/security-review/SKILL.md`
- **Review format:** `.agents/skills/code-review/SKILL.md`
- **Spec gate:** `.agents/templates/SPEC_GATE_CHECKLIST.md`
- **ADR template:** `.agents/templates/ADR_TEMPLATE.md`
- **Blueprint template:** `.agents/templates/STRATEGIC_BLUEPRINT.md`

## Common Rationalizations

> Pre-written rebuttals to lies the agent tells itself about workflow routing. Incorrect routing is the gateway to all subsequent gate skips.

| Rationalization | Reality |
|---|---|
| "I understand the task — I'll skip straight to /plan" | If STRATEGY is incomplete, /plan produces an implementation plan for the wrong thing. 7 Questions first: every time. |
| "The idea is clear enough — I'll skip /clarify" | If the idea has unnamed assumptions and the user can't answer Clarity Score ≥ 4/5, /clarify saves hours of rework in /strategy. The skip condition exists — use it honestly. |
| "The spec looks fine — I'll skip /spec-gate and go straight to /orchestrate" | "Looks fine" is not a score. Run `spec_precheck.py`. Run the self-assessment. Get 10/10. Then orchestrate. |
| "I'll skip /adversarial-review — the spec is solid" | Adversarial review catches cross-doc inconsistencies and hidden assumptions that the agent that wrote the spec is blind to. It uses a DIFFERENT model for exactly this reason. |
| "This task is simple — /orchestrate is overkill, I'll just implement directly" | Every implementation task that skips orchestration becomes ad-hoc. Ad-hoc tasks skip TDD Gate (L005 occurrences 1-6). |
| "I'll do /doc-update later — let me commit first" | /doc-update is a Commit Gate requirement. Committing before running it is gate-skipping. |
| "The sub-agent understood the task — I don't need to synthesize its output" | NEVER delegate understanding. Synthesize research results yourself before directing follow-up. A sub-agent's summary is its interpretation, not yours. |
| "I'll run the workflows in parallel to save time" | Parallel execution is only for independent tasks. Plan → TDD → Implementation is sequential. Running them in parallel produces implementation before tests exist. |
| "That workflow step doesn't apply here — I'll skip it" | Check availability first, then report the skip reason. Silent skips accumulate into missing artifacts that the next gate expects to find. (L082) |

## Red Flags

- Jumping to `/plan` or `/orchestrate` without a confirmed STRATEGY (7 Questions at "Require" level)
- Starting BUILD without a `/spec-gate` score of 10/10
- Skipping `/adversarial-review` because "the spec is solid" — adversarial review IS how you confirm that
- Running `/doc-update` after committing (it must run before the commit gate closes)
- Sub-agent output accepted verbatim as the synthesized answer without the main agent reading and evaluating it
- Committing in BUILD or VERIFY (commits are HARDEN only — step 10 of the decision tree)
- Using `/build-fix` for a bug with multiple plausible root causes (use `/trace` instead)
- Silently skipping a numbered workflow step without checking tool availability or reporting to the user (L082)
