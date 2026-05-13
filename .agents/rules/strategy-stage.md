# 🎯 STRATEGY Stage — Strategic Product Thinking

> 40% of effort. WHAT and WHY — before any implementation.

**Mandatory workflows:** `/strategy`, `/audit` (if existing docs)
**Templates:** `STRATEGIC_BLUEPRINT.md`, `ADR_TEMPLATE.md`

## Decision Tree

```
🎯 STRATEGY: Strategic Product Thinking
│
├─ Have existing documentation?
│   └─ YES → Start with Documentation Audit → then 7 Questions
│
└─ Starting fresh?
    └─ Skip to 7 Questions
```

## Documentation Audit (Conditional)

**Skip if starting from scratch.** Only applies when you have existing documentation.
**Run:** `/audit` workflow.

Apply the Clarity Test:

| Check | Question |
|-------|----------|
| **Actionable** | Can AI act on this? If aspirational, delete it. |
| **Current** | Is this still the decision? If changed, update or remove. |
| **Single Source** | Is this said elsewhere? Consolidate to one place. |
| **Decision** | Is this decided? If not, don't include it. |
| **Prompt-Ready** | Would you put this in an AI prompt? If not, delete. |

**Audit Checklist:**
- [ ] Remove all "vision" and "future state" language
- [ ] Delete motivational conclusions and preambles
- [ ] Consolidate duplicate information to single source
- [ ] Update all outdated architectural decisions
- [ ] Remove speculative features not in current scope

**Target:** 40-50% reduction in volume without losing actionable information.

## The 7 Questions Framework

| # | Question | ❌ Reject | ✅ Require |
|---|----------|-----------|------------|
| 1 | What exact problem are you solving? | "Help users manage tasks" | "Help [specific persona] achieve [measurable outcome] in [specific context]" |
| 2 | What are your success metrics? | "Users save time" | Numbers + timeline: "100 users, 25% conversion, 3 months" |
| 3 | Why will you win? | "Better UI and features" | Structural advantage: architecture, data moat, business model |
| 4 | What's the core architecture decision? | "Let AI decide" | Human decides based on explicit trade-off analysis |
| 5 | What's the tech stack rationale? | "Node.js because I like it" | Business rationale: "Node—team expertise, ship fast" |
| 6 | What are the features? | Vague list without ordering or dependencies | Complete feature list, ordered by implementation dependency |
| 7 | What are you NOT building? | "We'll see what users want" | Explicit exclusions with rationale |

## 🎯 STRATEGY Exit Criteria

- [ ] All 7 questions answered at "Require" level
- [ ] Strategic Blueprint document created
- [ ] Architecture Decision Records (ADRs) for major choices
- [ ] Zero ambiguity about WHAT you're building
- [ ] **Assumption audit completed** — run Behavior #2 (Surface Assumptions) with the full template. Every assumption is VERIFIED (SHOW evidence exists), ASSUMED (risk-rated default), or BLOCKED (needs resolution before SPEC). If any HIGH-risk assumptions are still ASSUMED, resolve them before leaving STRATEGY. (L079)
- [ ] If `.sentrux/rules.toml` exists with commented-out layers: customize it to reflect the decided architecture (Q4). Define `[[layers]]` with paths and ordering matching the project's package layout, and `[[boundaries]]` for dependency direction constraints. Run `sentrux check .` to validate, then `sentrux gate --save .` to set the baseline.

## Common Rationalizations

> Pre-written rebuttals to lies the agent tells itself during STRATEGY. Skipping this stage guarantees spec ambiguity and BUILD rework.

| Rationalization | Reality |
|---|---|
| "The user has a clear idea — I can skip straight to the spec" | Even clear requests have implicit assumptions. The 7 Questions surface those assumptions before they become bugs. |
| "We'll figure out the architecture later" | Architecture decisions made during BUILD become structural debt. Once code exists, changing architecture costs 5x more. |
| "Success metrics are fluff — we just want it to work" | Without concrete metrics ("100 users, 25% conversion, 3 months"), the spec has no acceptance criteria. "It works" means nothing. |
| "The feature list is obvious from the requirements" | The 7 Questions require ordering features by implementation dependency. An unordered feature list generates circular BUILD dependencies. |
| "We'll add the 'Not Building' list later" | Scope creep starts the moment "Not Building" is undefined. Every implicit assumption becomes an argument during BUILD. |
| "ADRs are overhead for a small project" | An ADR takes 10 minutes. Re-deciding the same architecture question 3 months later takes 3 hours plus the rework. |
| "The existing docs are probably fine, let's skip the audit" | Aspirational and outdated docs silently corrupt SPEC. The audit targets 40-50% volume reduction — that's dead context poisoning AI prompts. |
| "Q3 (why will you win?) is too early to think about" | Skipping competitive differentiation produces a spec for a generic product. The AI generates the same solution as every tutorial. |

## Red Flags

- Starting SPEC without all 7 questions answered at "Require" level (concrete, measurable, not vague)
- Strategic Blueprint missing the "What are you NOT building?" section
- Architecture decision made during BUILD because it "wasn't clear yet" in STRATEGY
- No ADRs for major architectural choices (DB choice, auth pattern, deployment model)
- Feature list with no dependency ordering
- Success criteria that can't be measured (no numbers, no timeline)
- Leaving STRATEGY without an explicit assumption audit — assumptions accumulate silently across phases and compound into blockers during BUILD (L079)
