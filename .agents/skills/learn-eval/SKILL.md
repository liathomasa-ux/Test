---
name: learn-eval
description: Extract spec patterns after BUILD→HARDEN, methodology reviews, or skill improvements. Captures what worked, what caused rework, and feeds learnings back into future specs and skills. Activate when the user says "run /learn-eval", "what did we learn", "capture this pattern", "why did this work", "what went wrong", "extract learnings", after completing a build cycle, after a methodology review produces findings, after a spec causes unexpected rework, or after a spec produces perfect code. Also activate when consolidating learnings across multiple features or when a skill improvement reveals a process gap. This is the mechanism that makes Stream Coding self-improving.
---

# /learn-eval — Pattern Extraction & Methodology Learning

> **Core principle:** "What improves is the quality of specs, not the quality of code. Code follows automatically."
> This workflow IS the mechanism for that improvement.

## When to Use

- After completing a BUILD→HARDEN cycle
- After a spec caused unexpected rework
- After a spec produced perfect code on first pass (capture the pattern)
- After a methodology review produces findings (skill gaps, process improvements)
- After a skill improvement reveals a process gap
- Periodically to consolidate learnings across multiple features

## Stream Coding Integration

- **Stage:** ✅ HARDEN — Continuous Learning (GEMINI.md → Continuous Learning section)
- **Input:** One of: (a) a spec + generated code + review results, (b) a methodology finding, or (c) a skill improvement outcome
- **Output:** Documented learning with L-number ID, integration target, and optionally strengthened Spec Gate

## What Makes a Good Learning

A good learning is the difference between "be more specific in specs" (useless) and "L009: Define `type XRepository interface { ... }` with exact method signatures BEFORE struct definitions — this enabled 12/12 tests to pass with in-memory mocks" (actionable, reproducible).

**Three qualities every learning must have:**
1. **Names the exact structure** — not "the spec was well-written" but "the spec included an interface definition with 4 methods before any struct"
2. **Explains WHY it worked or failed** — the causal mechanism, not just the correlation
3. **Can change a future spec** — if reading this learning doesn't change how you write the next spec, it's not a learning

## Process

### 0. Retrospective (capture the experience)

Before classifying, capture what happened. The source determines the template:

**For BUILD outcomes:**

| Question | Answer |
|----------|--------|
| **What we set out to do** | [1-sentence goal from the spec] |
| **What actually happened** | [1-sentence reality] |
| **What worked** | [specific spec patterns, structures, or decisions that produced correct code] |
| **What didn't** | [specific ambiguities, wrong assumptions, missed error states] |
| **Surprises** | [things nobody predicted — positive or negative] |
| **Human enforcement** | [Did the human have to intervene to enforce methodology compliance?] |

**For methodology/skill findings:**

| Question | Answer |
|----------|--------|
| **What we reviewed** | [skill name, process, or methodology area] |
| **Finding** | [what's missing, broken, or suboptimal] |
| **Evidence** | [concrete impact: iterations wasted, rework caused, user had to intervene] |
| **Proposed fix** | [where to integrate: which skill, rule, or gate] |

> **⛔ Sanitization bias warning (L052):** The agent's instinct is to present a flattering narrative. Methodology failures (gates skipped, stubs shipped, tests written after code) are the HIGHEST-VALUE learnings. If "Human enforcement" is empty, ask: "Did I really follow every gate, or am I omitting the uncomfortable parts?"

### 1. Classify the outcome

| Outcome | Signal | Action |
|---------|--------|--------|
| **Perfect first pass** | Code matches spec, zero rework, all tests pass | Extract the PATTERN — what spec structure caused this? |
| **Minor rework** | 1-2 clarifications needed, small fixes | Extract the AMBIGUITY — what was underspecified? |
| **Major rework** | Significant divergence, code rewritten | Extract the GAP — what was missing from the spec? |
| **Spec was wrong** | Spec needed fundamental correction | Extract the ASSUMPTION — what external fact was wrong? |
| **Methodology gap** | Process/skill/gate was insufficient | Extract the PROCESS FIX — what needs to change in the methodology? |

### 2. Extract the learning

Write each learning using the format from `.agents/learnings.md`. Use L-number IDs continuing from the highest existing ID:

**For patterns (things that worked):**
```markdown
### LXXX: [Short descriptive title]
- **Date:** YYYY-MM-DD
- **Source:** [project name] — [spec or skill name]
- **Evidence:** [concrete proof: test counts, zero-rework files, diff reference]
- **Pattern:** [the EXACT spec structure/language that produced correct code — specific enough that another agent could reproduce it]
```

**For anti-patterns (things that failed):**
```markdown
### LXXX: [Short descriptive title]
- **Date:** YYYY-MM-DD
- **Source:** [project name] — [spec or skill name]
- **Evidence:** [concrete proof: files rewritten, tests changed, iterations wasted]
- **Anti-pattern:** [the EXACT ambiguity or assumption that caused rework]
- **Fix:** [how to write the spec/skill differently next time]
```

**Before writing, check:** Does this connect to an existing learning? Search `.agents/learnings.md` for related entries. If it's a new instance of an existing pattern (e.g., another case of L038 unverified external interfaces), ABSORB it into the existing entry instead of creating a new one.

### 2b. Extract review learnings (if applicable)

If VERIFY missed an issue found later (by user, in production, or during HARDEN):

| Miss Type | What Happened |
|-----------|---------------|
| **False Negative** | Review said APPROVE but code had bug |
| **False Positive** | Review said BLOCK but "issue" was fine |
| **Severity Miss** | Review said MEDIUM, reality was CRITICAL |
| **Scope Miss** | Unit tests pass but feature broken end-to-end |

```markdown
### Review Learning: [short title]
**Workflow:** /code-review | /adversarial-review | /security-review
**Miss type:** [from table above]
**What was missed:** [specific issue]
**Root cause:** [too lenient? wrong checklist? self-eval bias? insufficient context?]
**Fix:** [checklist addition, or calibration example for .agents/calibration/]
```

### 3. Quality gate

Before saving, every learning must pass ALL checks:

| Check | Test | If FAIL → |
|-------|------|-----------|
| **Actionable** | Would reading this change how I write the next spec or skill? | DROP — it's an observation, not a learning |
| **Specific** | Does it name the exact structure (interface, table, template) that worked/failed? | IMPROVE — replace vague language with concrete structure |
| **Evidence-backed** | Is there a test count, file diff, or iteration count proving it? | IMPROVE — add evidence or DROP |
| **Non-duplicate** | Search `.agents/learnings.md` — is this genuinely new? | ABSORB — merge into existing entry |
| **Scoped** | Is this project-specific or universal? Would it apply to a different language/framework? | Fix scope |

**Verdicts:**

| Verdict | Action |
|---------|--------|
| **SAVE** | All checks pass → integrate (Step 4) |
| **IMPROVE** | 1-2 checks fail → rewrite the learning, re-check |
| **ABSORB** | Duplicate → merge new evidence into existing entry, bump occurrence count |
| **DROP** | Not actionable or not evidence-backed → discard |

### 4. Integrate

**Where learnings go depends on scope and type:**

| Learning Type | Project-Specific | Universal |
|---------------|-----------------|-----------|
| **Spec pattern** | Add to relevant spec's "Patterns" section | Add to `.agents/learnings.md` → "✅ Patterns to Reproduce" |
| **Spec anti-pattern** | Add to relevant spec's "Anti-Patterns" section | Add to `.agents/learnings.md` → "❌ Anti-Patterns to Avoid" |
| **Methodology/skill gap** | N/A (methodology is always universal) | Add to `.agents/learnings.md` AND update the relevant skill's SKILL.md |
| **Coding standard** | N/A | Add to `.agents/rules/coding-standards.md` |

**For recurring anti-patterns (2+ occurrences):** Promote to the Ambiguity Classes section and strengthen the Spec Gate:
1. Add a Foundation Check or Self-Assessment question to `.agents/skills/spec-gate/SKILL.md`
2. If automatable (L017): add to `spec_precheck.py` instead

### 4b. Submit to Learnings Hub (universal learnings only)

> **Purpose:** Centralize **universal, methodology-applicable** learnings across all workspaces. Project-specific learnings stay in local `.agents/learnings.md` only — do NOT submit them to the hub.

**Scope filter:** Only submit learnings that would apply to ANY project regardless of language, framework, or domain. Examples: spec-writing patterns, methodology gaps, review calibration findings. Counter-examples: "BigQuery streaming inserts block DML" (infrastructure-specific), "chi router prefix resolution" (Go-specific).

After writing universal learnings to local `.agents/learnings.md`, submit to the Learnings Hub:

1. **Check auth:** Call `auth_status`. If not signed in, call `auth_login` first.
2. **Check for duplicates:** Call `search_learnings` with the learning title to avoid double-submitting.
3. **Submit:** Call `submit_learning` with these fields mapped from the learning:

| Local Field | MCP Field |
|-------------|-----------|
| `type` (pattern / anti-pattern) | `type` |
| Title (from `### LXXX:`) | `title` |
| `Date` | `date` |
| `Source` (project name) | `source_project` |
| `Source` (spec name) | `source_spec` |
| `Evidence` | `evidence` |
| `Pattern` or `Anti-pattern` body | `body` (min 50 chars) |
| `Fix` (anti-patterns only) | `fix` |
| Tags from context | `tags` |

4. **Verify:** The hub returns the assigned L-number. Note: hub L-numbers may differ from local L-numbers — this is expected (the hub has its own sequence).

> ⚠️ **If the learnings-hub MCP server is NOT connected** (tools unavailable), **report it to the user** — do not skip silently.

### 5. Consolidation (periodic)

When running learn-eval across multiple features or during a periodic review:

1. Scan all project specs for undocumented learnings
2. Check `.agents/learnings.md` for entries that should be promoted (2+ occurrences → Ambiguity Classes)
3. Archive promoted entries to the "Promoted (Archived)" table
4. Update occurrence counts on existing entries

## Output

```
LEARN-EVAL REPORT
=================

Source:              [spec name / skill name / methodology area]
Context:             [BUILD outcome / Methodology review / Skill improvement]
Outcome:             [Perfect / Minor Rework / Major Rework / Spec Wrong / Methodology Gap]

Learnings extracted: N
  - Patterns:        N (to reproduce)
  - Anti-patterns:   N (to avoid)
  - Review misses:   N

Quality gate:
  - SAVE:     N → [list L-numbers and titles]
  - IMPROVE:  N
  - ABSORB:   N → [list existing L-numbers merged into]
  - DROP:     N

Integrated into:
  - [target file] — [what was added/updated]

Gate strengthened:   [Yes — added check X / No]
```

## Anti-Patterns for This Workflow

| ❌ Don't | ✅ Do Instead | Why |
|----------|---------------|-----|
| Save every observation as a learning | Apply the quality gate — DROP non-actionable items | Knowledge bloat makes patterns unfindable |
| Write vague learnings ("be more specific") | Name the exact spec structure (interface, table, formula) | Vague = not reproducible |
| Skip evidence | Always cite test counts, file names, or iteration counts | Anecdotal learnings decay |
| Save project patterns as universal | Check: would this apply in a different language/framework? | React patterns don't apply to Terraform |
| Only extract from failures | Perfect first passes contain the highest-value patterns | You need the positive patterns too |
| Present a flattering narrative (L052) | Surface every gate skip, every human intervention | Uncomfortable truths are the best learnings |
| Ignore existing learnings | Search `.agents/learnings.md` before creating new entries | Absorbing strengthens existing patterns |
| Force methodology findings into BUILD framework | Use the methodology retrospective template | Process gaps need different treatment than spec gaps |
