---
description: Periodic review of SC methodology. Tests whether each gate, workflow, and rule is still load-bearing as models improve. Remove what's redundant, simplify what's heavy, keep what still earns its tokens.
name: methodology-review
---

# /methodology-review — Harness Ablation

> "Every component encodes an assumption about what the model can't do on its own.
> Those assumptions go stale as models improve." — Anthropic, March 2026

## When to Use

- When adopting a new model generation (e.g., Sonnet → Opus)
- Quarterly, to prevent methodology bloat
- When a workflow consistently produces zero findings across 3+ runs

## Process

### 1. Inventory assumptions

**First:** Pull ALL cross-workspace learnings to inform the review. If `learnings-hub` MCP is connected:

```
pull_learnings(format: "json")              # ALL entries — no tag filter
search_learnings(query: "gate skipped")     # supplementary: find gate-skip evidence
search_learnings(query: "spec conformance") # supplementary: find spec-quality evidence
```

> ⛔ Do NOT use tag filters on `pull_learnings` — most entries have sparse/empty tags and AND-filtering silently hides relevant data. Pull everything, analyze in context.

If the server is unavailable, **report it to the user** — do not skip silently.

For each gate, workflow, and rule, state the model limitation it compensates for:

| Component | Compensates For | Last Validated |
|-----------|----------------|----------------|
| TDD Gate | Models skip tests without enforcement | |
| Spec Gate (13 items) | Models produce poor code from vague specs | |
| `/adversarial-review` | Same agent won't find its own spec flaws | |
| Handoff documents | Models lose context between steps | |
| `/orchestrate` sprints | Models lose coherence on long tasks | |
| Done Definitions | Models skip integration verification | |
| Evaluator Separation | Models praise their own work | |

### 2a. Ablation test (for existing components)

> **Process:** Follow `/experiment` workflow. The hypothesis is: "Removing [component] will NOT degrade output quality."

Pick ONE component suspected of being least load-bearing.

1. Run a representative task WITHOUT that component
2. Run the same task WITH it (or use a recent run as baseline)
3. Compare output quality on: correctness, completeness, spec conformance
4. ⛔ Never remove more than one component per test — you lose visibility into what matters

### 2b. Fix evaluation (when gap found)

> **Process:** Follow `/experiment` workflow. Each candidate fix is an independent experiment.

When the review identifies a **gap** (missing check, not a bloated component):

1. **Generate candidates** — list all possible fixes with type (structural / process / prevention)
2. **Prototype testable fixes** — write minimal scripts to test structural fixes
3. **Run A/B on real data** — test each candidate against the actual project that exposed the gap:
   - **Test A (baseline):** Run current tooling, confirm it misses the problem
   - **Test B (each candidate):** Run modified tooling, check if it catches the problem
4. **Score each candidate:**

| Criterion | Question |
|-----------|----------|
| Detection | Does it catch the actual problem? (binary — from real test) |
| False positives | Does it flag things that aren't problems? |
| Complexity | How many lines / new dependencies? |
| Maintenance | Will this break when formats change? |
| Enforcement type | Structural (script) vs process (self-enforced)? |

5. **Prefer structural over process** — process fixes have ~70% compliance; structural is ~100%
6. **Prefer narrow scope** — fix should be additive to existing scripts, not new surfaces

⛔ Never implement a fix without testing it on the actual data that exposed the gap.

### 3. Verdict

| Verdict | Action |
|---------|--------|
| **LOAD-BEARING** | Keep. Note evidence in the table above. |
| **PARTIALLY REDUNDANT** | Simplify — create a lighter version. |
| **NOT NEEDED** | Remove. Document rationale in an ADR. |
| **UNCERTAIN** | Keep for now, re-test next quarter. |

### 4. Update methodology

- If removing: update rules, workflows, docs
- If simplifying: create lighter version, deprecate heavy one
- Log the finding in `.agents/learnings.md`
- **Submit to Learnings Hub:** If `learnings-hub` MCP is connected, call `submit_learning` for each finding that is **universal and methodology-applicable** (not project-specific). If the server is unavailable, **report it to the user** — do not skip silently.

## Output

```
METHODOLOGY REVIEW
==================

Model:       [model name and version]
Date:        [YYYY-MM-DD]
Components:  [N tested]

Findings:
- [Component]: [LOAD-BEARING / PARTIALLY REDUNDANT / NOT NEEDED / UNCERTAIN]
  Evidence: [one sentence]

Actions taken:
- [Removed/Simplified/Kept] [component] — [reason]
```

## Anti-Patterns

| ❌ Don't | ✅ Do Instead | Why |
|----------|---------------|-----|
| Remove multiple components at once | One at a time, measure each | You can't tell what broke |
| Assume a component is useless without testing | Run the ablation test | Intuition is unreliable here |
| Only test removal | Also test simplification | A lighter version may be enough |
| Skip this because "it's working fine" | Run quarterly regardless | Bloat accumulates silently |

## Surface Routing (when adding new capabilities)

When the review identifies a gap that requires a new component, route it to the narrowest surface:

| Question (ask in order) | Surface |
|------------------------|---------|
| Should this apply every time, with no judgment? | **Rule** (`.agents/rules/`) |
| Is this an on-demand playbook with companion scripts? | **Skill** (`.agents/skills/`) |
| Is this a step-by-step process invoked by slash command? | **Skill** (`.agents/skills/<name>/SKILL.md`) |
| Is this a deterministic one-shot action? | **Script** (inside a skill's `scripts/`) |

**Cost bias:** When two surfaces are viable, prefer smaller token overhead (rule < workflow < skill) and narrower scope (add to existing > create new).

| ❌ Don't | ✅ Do Instead |
|----------|---------------|
| Put situational knowledge in a rule | Create an on-demand skill or discover during `/research` |
| Create a skill that wraps a single script | Put the script in an existing skill's `scripts/` |
| Create a workflow for static guidance | Make it a skill (loaded on demand by context) |
| Duplicate rule content in a skill | Reference the rule with a deep link |
| Add a new surface before checking existing ones | Search existing rules/skills/workflows first |

## Rationalization Prevention

| If you're thinking... | Reality |
|-----------------------|---------|
| "Every gate is still useful, nothing to remove" | If a gate produces zero findings across 3+ projects, it's dead weight. |
| "This workflow is too complex but I can't simplify it" | Complexity is the disease. Simplification IS the methodology review. |
| "I'll keep this gate just in case" | "Just in case" = no evidence. Remove or get evidence. |
| "The methodology is working, no need to review" | Working ≠ optimal. Models improve; gates go stale. |
| "Removing a gate feels risky" | That's why you test the removal on one project first. |

## Red Flags

- Gate that has produced zero findings across 3+ projects
- Workflow that takes 10+ minutes but adds no value
- New surface created without checking if an existing one covers it
- Methodology review not done in 3+ months
- Same rationalization appearing across multiple project retros
- Rule/skill/workflow with no test or usage in any recent project
