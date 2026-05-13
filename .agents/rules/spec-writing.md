# 📋 SPEC Stage — AI-Ready Documentation

> 40% of effort. Documentation that lets AI execute without asking questions.

**Mandatory skills:** `security-review` (for security spec sections), `spec-gate` (deterministic pre-check + scoring)
**Mandatory workflows:** `/adversarial-review`
**Templates:** `SPEC_GATE_CHECKLIST.md`
**Rules loaded:** `coding-standards.md`, `security-review` skill, `<language>.md`

## Pre-Step: Blueprint Coverage Matrix (L048)

> **⛔ Before writing ANY spec file**, map every feature from the strategic blueprint to a spec file.

1. Read the strategic blueprint's feature list (e.g., `Q6. What are the features?`)
2. Build a coverage table: `Feature ID → Spec file that will cover it`
3. If any feature has no assigned spec → the spec set is incomplete
4. Each spec file must include a `**Covers:** F1, F2, ...` line referencing the feature IDs it implements

This takes 5 minutes and prevents silently dropping feature groups during SPEC decomposition.

## The 4 Mandatory Sections (Implementation Docs)

Every implementation document MUST include these four sections. Without them, AI guesses — and guessing creates the velocity mirage.

### 1. Anti-Patterns Section

**Why:** AI needs to know what NOT to do.
**Rules:** Minimum 5 anti-patterns per implementation document.
→ Format, examples, and gate checks: `.agents/skills/spec-gate/SKILL.md#document-architecture-checks`

### 2. Test Case Specifications

**Why:** AI needs concrete verification criteria.
**Rules:** Minimum 5 unit tests, 3 integration tests per component.
→ Format and examples: `.agents/skills/spec-gate/SKILL.md#document-architecture-checks`

### 3. Error Handling Matrix

**Why:** AI needs to know how to handle every failure mode.
**Rules:** Every external service and user-facing error must be specified.
→ Format and examples: `.agents/skills/spec-gate/SKILL.md#document-architecture-checks`

### 4. Deep Links (All Document Types)

**Why:** AI needs to navigate to exact locations. "See Technical Annexes" is useless.
**Rules:** NEVER use vague references. ALWAYS include document path + section anchor.

## Constraint Tiers (Mandatory in Every Implementation Spec)

> **B6 — from `agent-skills/spec-driven-development`:** Every implementation spec MUST include a constraint tier table. This makes agent behavior boundaries explicit and machine-checkable — no ambiguity about what the agent can do autonomously.

Add this section to every implementation spec before the Anti-Patterns section:

```markdown
## Constraints

| Tier | Examples |
|------|----------|
| **Always do** | Run tests before committing, validate all external inputs at the boundary, use parameterized queries |
| **Ask first** | Schema changes (new columns, type changes), adding new dependencies to package.json/go.mod, changing public API contracts |
| **Never do** | Commit secrets or tokens, remove failing tests without explicit approval, modify files outside the spec's stated scope |
```

**Rules:**
- "Always do" → agent executes without asking
- "Ask first" → agent STOPS, surfaces the decision, waits for user approval before proceeding
- "Never do" → agent refuses, even if instructed (these are non-negotiables)

> ⛔ If a spec has no Constraints table, the Spec Gate does not pass. `spec_precheck.py` checks for this section header.

## Spec Granularity

> **Be exhaustive. When a spec gets long, split into more files — never truncate.**

Exhaustiveness is non-negotiable: every anti-pattern, test case, error state, and edge case MUST be specified. But monolithic specs (800+ lines) hit model output token limits and dilute attention. The fix is **decomposition**, not brevity.

**Rule:** One spec per independently-implementable module. If a spec exceeds ~400 lines, decompose by module boundary — do NOT shorten it.

| Project size | Spec structure | Example |
|-------------|----------------|---------|
| Small (1-2 modules) | Single `implementation_plan.md` with all 4 mandatory sections | `docs/implementation_plan.md` |
| Medium (3-6 modules) | One plan + per-module specs | `docs/plan.md` + `docs/specs/01_auth.md`, `docs/specs/02_api.md` |
| Large (7+ modules) | Strategic blueprint + per-module specs | `docs/MASTER.md` + `docs/specs/XX_MODULE.md` |

**When to split:** If a spec exceeds ~400 lines, decompose by module boundary. Each split spec MUST be self-contained: it includes its own anti-patterns, test cases, error handling matrix, and deep links. A shared types/contracts section can live in the plan or a separate reference doc.

**Cross-references between split specs:** Use deep links (`docs/specs/01_auth.md#jwt-generation`), never "see the auth spec."

## Ambiguity Resolution Protocol

> **⛔ This is a compound directive — deliver as ONE instruction, never split.** The marker cap and defaults directive are synergistic: cap alone produces vague stubs, defaults alone produces 12 markers. Both together produce BUILD-ready specs.

When writing specs, handle unresolved decisions as follows:

**During spec writing:** Use `[NEEDS CLARIFICATION: specific question]` markers — maximum 3, prioritized by impact (scope > security/privacy > UX > technical). For ALL remaining ambiguity, choose a reasonable default, write the requirement concretely, and document the default in the Assumptions section with a risk rating (Low/Medium/High) and validation method.

**At Spec Gate time:** Zero markers must remain. Every `[NEEDS CLARIFICATION]` must be resolved before BUILD. The `spec_precheck.py` script enforces this structurally.

**What NOT to ask about** (use reasonable defaults instead):
- Data retention → industry-standard for the domain
- Performance targets → standard web/mobile expectations
- Error handling → user-friendly messages with fallbacks
- Authentication method → session-based or OAuth2 for web apps
- Integration patterns → REST/GraphQL for web, function calls for libraries

## Common Rationalizations

> Pre-written rebuttals to lies the agent tells itself during SPEC. LLMs are excellent at rationalization — these are the excuses that cause rework.

| Rationalization | Reality |
|---|---|
| "Requirements will change anyway, a rough spec is fine" | An ambiguous spec generates ambiguous code that needs 30% rework. Every hour in SPEC saves 3 in BUILD. |
| "This module is simple — no anti-patterns section needed" | Simple modules have the most surprising bugs. Anti-patterns prevent the patterns YOU know will bite you. The spec gate requires 5 minimum. |
| "I'll specify the error handling later" | Error handling written "later" never covers all paths. Silent catch blocks ship instead (L005: 3rd occurrence across prior project modules). |
| "The test cases are obvious from the requirements" | If they were obvious, AI wouldn't need the spec. Write explicit test IDs with 1:1 mapping to requirements — 27/27 tests passed perfectly when this was done (L009). |
| "I'll use a prose description for the UI — the developer will figure it out" | Prose descriptions generate 10 rounds of visual rework. A design token table (HSL values, rem sizes) produces pixel-perfect CSS on first pass (L008). |
| "This feature will definitely be in scope, I won't mark it as an assumption" | Unverified cross-system field mappings silently fail at integration. Every field from an external system is ASSUMED until verified via a real API call. |
| "The spec is long enough — I'll skip the file tree" | Missing files from the spec file tree cause verification divergence. Every implementation file, including derived lib files, must appear in the tree (L010). |
| "I can infer the coverage — a blueprint coverage matrix is overhead" | Silently dropped feature groups are the most expensive spec gap. 5 minutes mapping features to spec files prevents entire missing modules. |
| "This doc is for context, it doesn't need deep links" | Vague cross-references ("see Technical Annexes") are useless in AI prompts. If you can't deep-link it, the AI can't find it. |

## Red Flags

- Starting to write any implementation doc without first building the Blueprint Coverage Matrix
- An implementation doc that doesn't have `Anti-Patterns`, `Test Case Specifications`, and `Error Handling Matrix` sections
- Prose descriptions of UI layout instead of a design token table with concrete values (HSL, rem, px)
- Test case section that says "test the happy path" without explicit test IDs
- Any `[NEEDS CLARIFICATION]` markers remaining when BUILD begins
- Error handling matrix that only covers server-side errors (missing client-side fetch failures, empty states, loading states)
- File tree that omits files because they're "obviously derived"
- Bug fix spec that corrects a field/constant name without listing affected test fixtures that reference the old name