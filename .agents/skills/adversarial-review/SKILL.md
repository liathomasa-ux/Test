---
description: Epistemic pre-scan + adversarial stress-test. Runs a 3-point epistemic check (cross-doc consistency, externally verifiable claims, hidden assumptions), then stress-tests the spec with a hostile critic.
name: adversarial-review
---

# /adversarial-review — 📋 SPEC: Epistemic Pre-Scan + Adversarial Review

## Step 0: Epistemic Pre-Scan

Before applying the adversarial prompt, scan for three epistemic concerns that adversarial review does NOT naturally catch:

### 0.1 Cross-Document Data Consistency

Compare schemas, types, FK references, and shared table structures across all specs the current module depends on or is consumed by. Flag:
- Value conflicts (same field, different defaults or types across docs)
- Incompatible FK references (table used by multiple modules with conflicting column semantics)
- Orphan consumer-provider references (module claims to use a table/endpoint that doesn't exist in the source spec)

→ If found: fix BEFORE running the adversarial prompt.

### 0.2 Externally Verifiable Claims

Flag any specific numbers, API behaviors, pricing, rate limits, or service capabilities cited from external sources (Google APIs, third-party services, official documentation).

→ Route to USER for confirmation. Mark with `[verified YYYY-MM-DD]` or `[unverified — assumed correct as of YYYY-MM-DD]`.

### 0.3 Hidden Assumptions

Scan for stated assumptions (look for `[assumption: ...]` markers) and verify each has either:
- (a) An explicit handling mechanism in the spec (config, default, migration path), or
- (b) An explicit "deferred" note with version target

Also scan for UNmarked assumptions — values or behaviors that look like decisions but are actually guesses (magic numbers, default thresholds, implicit behaviors).

→ If unmarked assumption found: add `[assumption: ...]` marker + handling decision.

### Pre-Scan Exit Criteria

- [ ] Zero cross-document inconsistencies (or all fixed)
- [ ] All externally verifiable claims flagged and routed to user
- [ ] All assumptions explicitly marked with handling decision
- [ ] Step 0.4 POC classification complete (see below)

### 0.4 POC Gate — External API/CLI Fact Verification

For every external fact in the spec — CLI flag syntax, JSON response field names, env var behavior, SDK method signatures, API endpoints — classify each as:

| Classification | Criteria | Action |
|----------------|----------|--------|
| **VERIFIED** | Real call made, output captured in spec as `[verified via POC YYYY-MM-DD]` | Proceed |
| **CITED** | Official doc URL in spec, not yet tested | Acceptable for LOW risk only |
| **ASSUMED** | From research doc, adversarial review, or training knowledge | Block if HIGH/MEDIUM risk |

**Concrete checks:**
- [ ] For every CLI tool: has `--help` output been captured and compared against spec flag claims?
- [ ] For every JSON/API response schema in the spec: was it produced by an actual API call, or guessed?
- [ ] For every env var: was its behavior tested (not just cited from docs)?

**Any ASSUMED item with HIGH or MEDIUM risk** → block the review, run the POC first, update the spec.

**Protocol Radical Honesty — invoke explicitly for each classification:**
> "Do I KNOW this — I have seen the actual output of this tool, this JSON schema,
> this env var behavior — or am I GENERATING something plausible that sounds like
> what it should be?"

Critical mode does not protect against this bias. A model can reject an architectural
decision and simultaneously confirm an invented CLI flag with full confidence.
Only the honest answer to the above question determines the classification.



---

## Step 0.5: Pre-Commitment Predictions

Before reading the spec in detail, write 3-5 predictions about likely problem areas based ONLY on:
- The module's domain (auth? data pipeline? UI?)
- The tech stack (ADK? Next.js? Go?)
- Common failure modes for this type of system

**Format:**
1. [Prediction]: [Why you expect this to be a problem]

After the adversarial review completes, compare predictions vs. actual findings:
- **Predictions confirmed** → expected, but verify they weren't overlooked due to anchoring
- **Predictions NOT confirmed** → good sign, or did the review miss them? Re-check.
- **Findings NOT predicted** → these are the high-value discoveries (genuine blind spots)

> **Why:** Pre-commitment forces explicit expectations. Without it, reviewers confirm what they already believe and miss genuine blind spots.

---

## Step 1: Adversarial Prompt

Copy and paste the following into a NEW chat with a DIFFERENT AI model:

```markdown
You are a skeptical senior developer reviewing this specification
before it goes to an AI agent for execution.

## Your Mission
Find REAL flaws that would cause incorrect code generation.
Do NOT invent theoretical issues or stylistic preferences.

## What to Look For
1. LOGICAL CONTRADICTIONS: Conflicts within the spec.
2. IMPLICIT DEGREES OF FREEDOM: Where the AI agent must CHOOSE interpretation.
3. MISSING ERROR STATES: Unhandled failure modes with concrete impact.
4. AMBIGUOUS REQUIREMENTS: Statements that two developers would interpret differently.

## What NOT to Flag (Hard Exclusions)
- Stylistic preferences (naming, formatting, prose quality)
- "Could be more detailed" without specifying WHAT is missing
- Best practices the spec didn't claim to follow
- Theoretical edge cases without concrete exploitation scenario
- Performance concerns without measurable thresholds
- "Consider adding" suggestions — this is a review, not a feature request
- Redundancy that aids clarity (intentional repetition for readability)
- Missing features that are explicitly out of scope
- Security concerns already covered by the security review workflow

## Confidence Requirement
Only report findings where you are ≥ 80% confident that an AI coder
would generate INCORRECT code because of this issue. If the AI would
probably get it right despite the ambiguity — do not report it.

## Output Format
[SEVERITY] — Issue title
Location: Section/Line
Problem: What SPECIFIC incorrect code would result
Fix: Specific rewrite needed (exact text, not vague direction)

Severity: CRITICAL / HIGH / MEDIUM / LOW
```

## Hard Exclusions — Do NOT Accept These as Findings

| # | Exclusion | Why |
|---|-----------|-----|
| 1 | "Could be more detailed" without specifics | Not actionable |
| 2 | Stylistic or formatting suggestions | Not a spec failure |
| 3 | Feature requests disguised as findings | Review ≠ ideation |
| 4 | Theoretical concerns without concrete code impact | Speculation |
| 5 | "Industry best practice" the spec never claimed to follow | Scope creep |
| 6 | Security concerns (handled by `/security-review`) | Wrong workflow |
| 7 | Performance concerns without measurable criteria | Not actionable |
| 8 | Redundancy that aids clarity | Intentional |

---

## Step 2: Feature-Specific Requirements Quality Check

> **"Unit Tests for Prose."** Generic Self-Assessment questions ask "are numbers vague?" Feature-specific questions ask "is the discount applied before or after tax?" The difference: 0% vs 100% detection rate on field-level gaps (validated by ablation test).

For each functional requirement (FR-### / REQ-###) in the spec, generate and answer these 4 questions:

### 2.1 Completeness

"Is every aspect of **FR-###** fully specified? What fields, values, or sub-behaviors does it produce — and are all of them defined?"

- Name the specific outputs/fields the requirement produces
- Check: does the spec actually define each one?
- Flag any field referenced by name but never defined

### 2.2 Testability

"Can **FR-###** be verified with a concrete test? Write the test assertion in one sentence."

- If you can't write the assertion, the requirement is ambiguous
- Check: does the test in the Test Case Specifications actually assert the right thing?

### 2.3 Cross-Requirement Consistency

"Does **FR-###** conflict with, depend on, or overlap any other FR-###?"

- Check ordering dependencies (does FR-002 assume FR-001 ran first?)
- Check transactional boundaries (if FR-A succeeds but FR-B fails, what state are we in?)
- Check shared resources (two FRs modifying the same data — who wins?)

### 2.4 Edge Cases

"For **FR-###**, what happens at boundaries? (empty input, max values, concurrent access, partial failure)"

- Check: are these edge cases in the Test Case Specifications?
- Check: are they in the Error Handling Matrix?

### Output Format

| FR-### | Dimension | Finding | Tag | Severity |
|--------|-----------|---------|-----|----------|
| FR-001 | Completeness | Tax calculation referenced in anti-patterns but missing from requirements | [Gap] | HIGH |
| FR-002 | Completeness | "Apply discount" — before or after tax? Before or after shipping? | [Ambiguity] | HIGH |

Tags: `[Gap]`, `[Ambiguity]`, `[Conflict]`, `[Assumption]`

### Integration with Convergence

- Feature-specific findings feed into the same fix→re-run loop as adversarial findings
- Any `[Gap]` or `[Ambiguity]` at CRITICAL/HIGH severity → fix before BUILD
- Findings that reveal recurring patterns → promote to new Self-Assessment Questions via `/learn-eval`

---

## Convergence Protocol

The adversarial review MUST converge. Follow this protocol:

1. **Run 1:** Apply the adversarial prompt. Collect findings.
2. **Fix:** Address all CRITICAL and HIGH findings in the spec.
3. **Run 2 (if CRITICALs were fixed):** Re-run the review on the UPDATED spec.
4. **Convergence check:** If Run 2 produces NEW findings that were NOT present in Run 1:
   - Apply Hard Exclusions — exclude any finding matching the table above
   - Apply Confidence filter — exclude findings < 80% confidence
   - If remaining new findings = 0 → **CONVERGED**
   - If remaining new findings > 0 → fix and do ONE more run (max)
5. **Maximum 5 runs.** Stop early if a run produces zero new findings after filtering. After 5 runs, accept the spec as reviewed. Document any remaining MEDIUM/LOW issues as known limitations.

## Exit Criteria

- [ ] **Pre-scan:** Zero cross-document inconsistencies remaining.
- [ ] **Pre-scan:** Externally verifiable claims confirmed by user or marked with uncertainty.
- [ ] **Pre-scan:** All assumptions explicitly marked with handling decision.
- [ ] **Feature-specific:** Zero HIGH/CRITICAL `[Gap]` or `[Ambiguity]` findings remaining.
- [ ] ZERO **CRITICAL** issues remaining.
- [ ] All **HIGH** issues have a documented decision (fix/accept/defer).
- [ ] Review has **converged** (no new findings after filtering, or 3 runs reached).
- [ ] Re-score with Spec Gate if criticals were fixed.

## Rationalization Prevention

| If you're thinking... | Reality |
|-----------------------|---------|
| "The pre-scan is redundant if I wrote the spec carefully" | You also wrote the bugs. Pre-scan catches cross-doc drift you can't see. |
| "This finding is theoretical, I'll skip it" | Apply the Hard Exclusions table — don't use gut feel. |
| "One run is enough, the spec is solid" | If CRITICALs were fixed, a re-run is mandatory. |
| "I'll run the adversarial review on my own model" | Use a DIFFERENT model. Same model = same blind spots. |
| "The review found nothing — the spec is perfect" | Zero findings on first run is suspicious. Did you use a hostile enough prompt? |
| "Feature-specific questions are redundant with the SAs" | SAs ask template questions. Feature-specific asks "is discount before or after tax?" 0% vs 100% detection on field-level gaps. |

## Red Flags

- Zero findings on first adversarial run
- All findings dismissed as "theoretical"
- Same model used for spec authoring and adversarial review
- CRITICALs fixed without re-running the review
- Pre-scan skipped ("I already checked consistency")
- Feature-specific quality check skipped ("the SAs already cover this")
- Spec Gate not re-scored after fixing adversarial findings

