---
description: Scientific method for architecture, performance, and methodology decisions. Use when comparing approaches with measurable outcomes. Codifies ablation testing as a reusable workflow.
name: experiment
---

# /experiment — Structured Investigation

> Use when a decision can be tested empirically rather than argued theoretically.
> Examples: "Is pattern A faster than B?", "Does this rule prevent bugs?", "Which architecture handles load better?"

## When to Use

- Architecture decisions with measurable trade-offs (ADR needs data, not opinions)
- Performance comparisons (caching strategies, query patterns, framework choices)
- Methodology decisions (does this rule improve code quality?)
- Any decision where "it depends" needs to become "the data shows"

## Process

### Step 1: HYPOTHESIS — State a falsifiable claim

```
"[Specific change] will [measurable outcome] because [mechanism]."
```

**Rules:**
- Must be falsifiable — what result would DISPROVE it?
- Must be measurable — how will you know?
- Must have a mechanism — why do you believe this?

**Example:**
> "Adding the 'Ban Should Work' rule will reduce speculative verification bypasses because it forces agents to provide evidence instead of claims."

### Step 2: DESIGN — Plan the experiment

| Element | Value |
|---------|-------|
| **Independent variable** | [What you're changing] |
| **Dependent variable** | [What you're measuring] |
| **Control** | [Baseline for comparison] |
| **Sample** | [What data/cases you're testing against] |
| **Success criterion** | [Threshold for accepting the hypothesis] |

### Step 3: EXECUTE — Run and collect data

For each test case, record:

| Case | Control Result | Experiment Result | Delta | Notes |
|------|---------------|-------------------|-------|-------|
| [Case 1] | [baseline] | [with change] | [diff] | [observations] |
| [Case 2] | [baseline] | [with change] | [diff] | [observations] |

> **Key:** Record ALL results, including ones that contradict your hypothesis.

### Step 4: ANALYZE — Interpret results

```
Hypothesis: [restate]
Result:     CONFIRMED / PARTIALLY CONFIRMED / REFUTED
Evidence:   [X out of Y cases showed improvement]
Effect:     [magnitude of change]
Confidence: HIGH / MEDIUM / LOW
Caveats:    [limitations, sample size, confounders]
```

### Step 5: DECIDE — Convert to action

| Result | Action |
|--------|--------|
| CONFIRMED (HIGH confidence) | Adopt the change. Document in ADR with experiment reference. |
| PARTIALLY CONFIRMED | Adopt with constraints. Document which contexts it applies to. |
| REFUTED | Do NOT adopt. Document why it failed — prevents re-testing. |
| INCONCLUSIVE | Design a better experiment or accept the uncertainty explicitly. |

## Output

```
EXPERIMENT REPORT
=================
Hypothesis:  [falsifiable claim]
Design:      [IV, DV, control, sample]
Results:     [X/Y cases confirmed]
Conclusion:  CONFIRMED / REFUTED / INCONCLUSIVE
Confidence:  HIGH / MEDIUM / LOW
Action:      [what to do with this finding]
Reference:   [ADR-NNN if applicable]
```

## Anti-Patterns

| ❌ Don't | ✅ Do Instead | Why |
|----------|---------------|-----|
| Cherry-pick supporting cases | Report ALL results | Confirmation bias |
| Test with toy examples | Test against real project data | Ecological validity |
| Change multiple variables at once | Isolate one variable per experiment | Can't attribute cause |
| Skip the control | Always compare against baseline | No baseline = no conclusion |
| Declare "it depends" without data | Run the experiment | "It depends" is the starting point, not the answer |
