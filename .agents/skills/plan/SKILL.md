---
description: Create a detailed implementation plan from the validated spec. WAIT for confirmation before any code.
name: plan
---

# /plan — Implementation Plan

> **Stream Coding reminder:** The plan is a **document**, not code. It translates the validated spec (Spec Gate = 10/10) into a verifiable sequence of actions. No code is written before explicit confirmation.

## Prerequisites

- [ ] The spec passed the Spec Gate (10/10)
- [ ] The spec passed Adversarial Review (0 CRITICAL)

If prerequisites are not met, **refuse to plan** and redirect to `/spec-gate` or `/adversarial-review`.

## Process

### 1. Read constraints

Before planning:
1. Read the validated implementation spec
2. Identify the project language(s)
3. Read language constraints: `.agents/skills/<language>/SKILL.md`
4. Read universal coding standards: `.agents/rules/coding-standards.md`
5. **Load codemaps:** If `docs/CODEMAPS/` exists, read all `.md` files in it. Use them to scope step 3 (Analyze architecture) — identify affected modules from the map, not by scanning the full codebase.

### 2. Enumerate spec items

**⛔ This step IS how you prevent the plan-to-task translation gap.** Before breaking into steps, build a complete inventory of everything the spec requires:

- List every endpoint/route (method + path)
- List every data model/type
- List every background job/scheduler
- List every UI page/component

Cross-check this inventory against the spec. **Every item must appear in the plan — either as an included step or as explicitly deferred.** Silent omissions are the #1 cause of rework.

### 3. Generate interface contract (conditional)

**Skip if** the build targets a single module with no cross-module communication.

**Run if** 2+ modules communicate (API calls, shared types, event contracts). Before any implementation step, generate the shared interface as a concrete file:

| Project type | Contract artifact | Example |
|-------------|-------------------|---------|
| TypeScript fullstack | Shared types file | `src/types/api-contracts.ts` |
| API-first | OpenAPI spec | `docs/openapi.yaml` |
| Event-driven | Event schema | `src/events/schemas.ts` |
| Monorepo | Shared package | `packages/shared/types.ts` |

**The contract MUST include:**
- All request/response shapes between modules
- All shared entity types (IDs, enums, status codes)
- All error response formats

**The contract MUST NOT include:**
- Implementation details (how a module stores data internally)
- Module-internal types that don't cross boundaries

> **Why:** When back and front are coded separately (by different agents or in different steps), each side will hallucinate its own type definitions if no shared contract exists. This caused 4/11 rework items in the Office build.

The contract becomes **Step 0 of the implementation plan** — it is coded first, before any module-specific work.

### 4. Restate requirements

Rewrite in clear language what the code must do. The developer must be able to read it and say "yes, that is exactly right". If it is not crystal clear → the spec is incomplete, return to 📋 SPEC.

### 5. Analyze architecture

List every affected component:
- Exact file path
- What changes (new, modified, deleted)
- Impacted dependencies

### 6. Break into steps

For each step:

```markdown
### Step N: [Name]

**Files:**
| File | Action | Description |
|------|--------|-------------|
| `path/to/file.ext` | Create/Modify | What changes |

**Dependencies:** What must be done before this step
**Risks:** H(igh), M(edium), L(ow) + mitigation (not just a label)
**Tests:** Which spec test cases cover this step
**Acceptance criteria:** How to verify this step succeeded
```

### 6b. Slice Vertically

> **⛔ Horizontal slicing is the most common plan anti-pattern.** It produces integration failures that only surface when all layers are "done." Vertical slices deliver working software at every step.

**BAD (horizontal — don't do this):**
```
Step 1: All DB schema → Step 2: All API → Step 3: All UI → Step 4: Connect everything
```
Problems: Step 4 is always the hardest. Integration failures surface at the end. Nothing works until everything is "done."

**GOOD (vertical — one slice per user-visible feature):**
```
Step 1: User can create account (schema + API + UI for registration)
Step 2: User can log in (schema + API + UI for auth)
Step 3: User can view dashboard (schema + API + UI for listing)
```
Each step is: testable end-to-end, deliverable independently, and fails fast when integration is wrong.

**The "And Rule":** If a step title contains "and" → it's two steps. Split it.

> **Applies even to backend-only work.** "Add user table and populate from API" → Step 1: table + migration. Step 2: API handler. Never batch layers into a single step.

### 7. Test strategy

Map the Test Case Specifications from the spec to steps:
- Which unit tests per step
- Which integration tests per step
- Which E2E tests once all steps are completed

### 8. Request confirmation

Present the complete plan. **WAIT for "yes" or explicit confirmation.** Never start coding based on an unconfirmed plan.

## Plan Exit Gate

> ⛔ **A plan is ready when ALL items pass.** An incomplete plan produces an ambiguous task.md, which produces missed requirements — the exact failure cascade that caused 11 rework items in the Office build.

| # | Gate Item | Test |
|---|-----------|------|
| 1 | **Spec items enumerated** | Can you map every plan step back to the spec inventory from step 2? Are deferred items explicitly listed? |
| 2 | **Every step has acceptance criteria** | If you removed the code and re-read the plan, could you tell if each step succeeded? |
| 3 | **Dependencies are explicit** | Can AI determine the build order without asking? |
| 4 | **Risks have mitigations, not just labels** | "HIGH risk" alone is useless — what's the mitigation? |
| 5 | **No step has > 5 sub-items** | If it does, split it. Large steps hide complexity and cause missed work. |
| 6 | **File paths are concrete** | `src/handlers/auth.go`, not "the auth handler file" |
| 7 | **Scope is bounded** | Can you list what is explicitly NOT included? If not, scope will creep during BUILD. |
| 8 | **Interface contract exists** (if multi-module) | Do 2+ modules communicate? If yes, is there a shared contract file listed as Step 0? Does it cover all cross-boundary types? |

```
- [ ] All 8 gate items pass (item 8 is conditional — skip if single-module build)
- [ ] Plan reviewed with user (if scope > 3 steps)

If ANY item fails → Fix the plan. The plan is ready for BUILD when all items pass.
```

## Red flags in a plan

Before submitting, verify:
- [ ] No function should exceed 50 lines
- [ ] No file should exceed 800 lines
- [ ] No planned nesting > 4 levels
- [ ] No duplicated code between steps
- [ ] Each step has a test strategy
- [ ] All file paths are exact and verified

## Golden Rule

> If the plan changes during execution → update the plan first, THEN regenerate the code. Never the reverse.

---

**Remember**: A plan is not a spec. A plan decides WHAT to do. The spec decides HOW to do it in enough detail for code generation.

## Rationalization Prevention

| If you're thinking... | Reality |
|-----------------------|---------|
| "I can enumerate spec items as I go" | Silent omissions are the #1 cause of rework. Enumerate first. |
| "This step is self-explanatory, no acceptance criteria needed" | If you can't write criteria, you don't understand the step. |
| "The interface contract is overkill for this project" | Cross-module hallucination caused 4/11 rework items. Write it. |
| "I'll start coding while waiting for confirmation" | Unconfirmed plans produce wasted code. Wait. |
| "This plan has 8 sub-items per step, but they're small" | Split at 5. Large steps hide complexity. |
| "I'll do all the DB schema first, then all the API" | Horizontal slicing. Integration failures surface at the end. Slice vertically — one feature end-to-end per step. |

## Red Flags

- Steps without acceptance criteria ("implement the auth module")
- No interface contracts between modules
- Plan that can't be executed in dependency order
- Spec items enumerated during BUILD instead of during planning
- Single monolithic step that covers 3+ modules
- Plan approved without user confirmation
- Step title contains "and" ("Add schema and implement API handler") — split it
- Steps organized as schema→API→UI→connect (horizontal layers) instead of feature→feature→feature (vertical slices)
