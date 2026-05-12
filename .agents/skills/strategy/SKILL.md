---
description: Clarify the WHAT and WHY before the HOW.
name: strategy
---

# /strategy — 🎯 STRATEGY: Strategic Thinking

Use this to define the project foundations through the "7 Questions" framework.

## Pre-step: Load past learnings

Before answering the 7 Questions, check for existing learnings that could inform this spec:

1. If `.agents/learnings.md` exists, read it — look for universal patterns and anti-patterns relevant to this domain
2. If the project has an existing spec with an Anti-Patterns section, read that too
3. Note any relevant patterns to carry into the spec you're about to write

> **Why:** Learnings from `/learn-eval` are useless if they're never read back. This step closes the feedback loop.

## Pre-step: Request Clarity Score

Score the incoming request on 5 dimensions (1-5 each, 5 = clear):

| Dimension | Score | Question |
|-----------|-------|----------|
| **Domain clarity** | /5 | Do you understand WHAT this is about? |
| **Scope** | /5 | Do you know what is in/out of scope? |
| **Success criteria** | /5 | Do you know what "done" looks like? |
| **Constraints** | /5 | Do you know technical/business limits? |
| **Stakeholders** | /5 | Do you know who cares and what they want? |

**If average ≥ 4:** Proceed directly to the 7 Questions.
**If average < 4:** Ask ONE targeted question per dimension scoring below 4 (max 5 questions). Then proceed.

> **Why:** The 7 Questions assume the request is already clear enough to answer. A vague request ("build me an agent") wastes time on strategic questions that can't be answered yet.

## The 7 Questions

| # | Question | Required level of detail |
|---|----------|--------------------------|
| 1 | What exact problem are you solving? | Specific persona + measurable outcome. |
| 2 | What are your success metrics? | Numbers + timeline (e.g. 25% conversion). |
| 3 | Why will you win? | Architecture, data moat, or structural advantage. |
| 4 | What's the core architecture decision? | Human-made trade-off analysis. |
| 5 | What's the tech stack rationale? | Business-aligned (e.g. "team expertise"). |
| 6 | What are the features? | Complete list, ordered by implementation dependency. |
| 7 | What are you NOT building? | Explicit exclusions with rationale. |

## Post-step: Gap Discovery Output

After answering the 7 Questions, produce a structured gap list — questions that MUST be answered before SPEC can begin.

> **Minimum 3 gaps.** If you found fewer than 3, you haven't looked hard enough. Every project has unknowns.

| # | Gap | Impact if unresolved | Owner (user/team/research) |
|---|-----|---------------------|---------------------------|
| 1 | [Specific unanswered question] | [What breaks or gets guessed] | [Who can answer] |
| 2 | ... | ... | ... |
| 3 | ... | ... | ... |

**Examples of real gaps (from ablation evidence):**
- "What is the field precedence when repo values conflict with locked values?" → led to 3 wizard bugs in portal
- "What happens when the OAuth token is opaque (not a JWT)?" → caused full identity rewrite in conges
- "Does the server wrap API responses in a `{ data: T }` envelope?" → caused client bug in apigee-portal

**Gate:** All gaps must be resolved before proceeding to 📋 SPEC. Research the answer or ask the user — do NOT defer.

## Actions
- Answer all 7 questions.
- Produce Gap Discovery list (minimum 3).
- Create `docs/strategic/blueprint.md`.
- Create Architecture Decision Records (ADRs) in `docs/ADRs/` for major choices.

## Rationalization Prevention

| If you're thinking... | Reality |
|-----------------------|---------|
| "The user already knows what they want" | If they did, the Clarity Score would be 5/5. Ask. |
| "I'll flesh out the gaps during SPEC" | SPEC assumes gaps are closed. Defer = rework. |
| "This is a small project, no need for a blueprint" | Small projects have the most ambiguous scope. |
| "The tech stack is obvious" | Obvious to whom? Document the rationale anyway. |
| "I found only 2 gaps, that's fine" | Minimum 3. If you found fewer, you didn't look hard enough. |

## Red Flags

- Jumping to SPEC without answering all 7 Questions
- Blueprint that reads like a feature list (no problem statement, no success metrics)
- "Let AI decide" for architecture — that's a human decision
- Tech stack chosen without documented rationale
- No ADRs for choices that took more than 5 minutes to decide
- Exclusions section is empty ("we'll figure out scope later")

