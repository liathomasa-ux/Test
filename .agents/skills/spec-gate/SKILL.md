---
name: spec-gate
description: Verify specification completeness before coding. Runs deterministic pre-check then LLM scoring. Use when about to start BUILD on any implementation spec, running the spec gate, checking spec readiness, or validating AI-readiness of documentation.
---

# /spec-gate — 📋 SPEC: Spec Gate

**⛔ The Spec Gate IS the work.** A spec that passes this gate produces correct code. A spec that doesn't produces rework. This is the difference between stream coding and vibe coding.

> **⛔ Never silently fill a spec gap with your best guess.** If the spec doesn't say it, ask — don't guess. Guesses survive every gate because every check uses the same fabricated data. Only reality breaks the illusion. (L038)

---

## Step 0: Deterministic Pre-Check

Before LLM scoring, run the deterministic pre-check for a reproducible baseline:

```bash
python .agents/skills/spec-gate/scripts/spec_precheck.py <spec-file.md>
# Or for an entire specs directory:
python .agents/skills/spec-gate/scripts/spec_precheck.py --dir ./docs/specs/
```

The script outputs a JSON report with:
- **Structural checks**: document type labels, anti-pattern counts, test case IDs, error matrix columns, deep link anchors
- **Cross-file consistency**: value conflicts, schema field coverage, orphan consumer-provider references
- **SC mode detection**: whether the spec follows Stream Coding conventions

> **Separation warning:** If you wrote this spec in this session, your LLM scoring is biased. The deterministic pre-check provides an objective baseline regardless.

Use the JSON report to inform your scoring in Step 1.

> **Principle:** Structural enforcement (scripts) > process enforcement (self-assessment).
> When adding a new check, first ask: "Can this be automated as regex/AST on markdown + code?"
> If YES → add to `spec_precheck.py` (~100% compliance). If NO → add as self-assessment question (~70% compliance).

---

## Step 1: 16-Item Checklist

### Foundation Checks (10)

| # | Check | Question |
|---|-------|----------|
| 1 | **Actionable** | Can AI act on every section? (No aspirational content) |
| 2 | **Current** | Is everything up-to-date? (No outdated decisions) |
| 3 | **Single Source** | No duplicate information across docs? |
| 4 | **Decision, Not Wish** | Every statement is a decision, not a hope? |
| 5 | **Prompt-Ready** | Would you put every section in an AI prompt? |
| 6 | **No Future State** | All "will eventually," "might," "ideally" language removed? |
| 7 | **No Fluff** | All motivational/aspirational content removed? |
| 8 | **Assumptions Table** | Implementation docs include `## Assumptions` with ≥3 risk-rated entries? Every cross-system data mapping (email, ID, username) is an assumption until verified. |
| 9 | **External API Contract** | For every external API/service integration, does the spec include a verified API Contract section citing the official documentation URL? Source code from other clients is NOT valid verification. |
| 10 | **Clarifications Resolved** | Zero `[NEEDS CLARIFICATION]` markers remain? During spec writing, max 3 markers (triage by impact: scope > security > UX > technical); all others resolved as risk-rated defaults in Assumptions. At Spec Gate time, ALL markers must be resolved. |

### Document Architecture Checks (6)

| # | Check | Question |
|---|-------|----------|
| 11 | **Type Identified** | Document type clearly marked? (Strategic vs Implementation vs Reference) |
| 12 | **Anti-patterns Placed** | Anti-patterns in implementation docs only? (Strategic docs have pointers) |
| 13 | **Test Cases Placed** | Test cases in implementation docs only? |
| 14 | **Error Handling Placed** | Error handling matrix in implementation docs only? |
| 15 | **Deep Links Present** | Deep links in ALL documents? (No vague "see elsewhere") |
| 16 | **No Duplicates** | Strategic docs use pointers, not duplicate content? |

### Learnings Cross-Check
- [ ] **Learnings loaded**: If `.agents/learnings.md` exists, verify the spec doesn't repeat known anti-patterns.
- [ ] **No known ambiguities**: Spec addresses ambiguity classes previously flagged by `/learn-eval`.

---

## Step 1b: Language-Specific Constraints Gate

Before validating a Spec Gate for an implementation document:

1. **Identify** the project language(s)
2. **Load** the corresponding language-specific skill (golang, typescript, python, etc.)
3. **Load** the universal coding standards
4. **Verify** the spec covers the constraints listed in those files
5. If constraints are not covered → **the spec does NOT pass the Spec Gate**

---

## Step 1c: Frontend Design Token Gate (conditional)

**Skip if** the spec has no UI/frontend components.

**Check:** Does the spec include (or reference) a design token dictionary with concrete values?
- Color palette (hex/HSL values, not descriptions like "dark sidebar")
- Typography (font family, weights, sizes in px/rem)
- Spacing scale (values in px/rem)

If NO → the spec does NOT pass the Spec Gate. Add the dictionary to the spec or to a referenced `MASTER.md` design system doc.

**Best practice:** For custom UI components, eliminate visual ambiguity by combining: (1) ASCII wireframe showing layout, (2) concrete dimensions table (Width × Height per type), (3) exact color values in HSL.

---

## Step 2: Gate Enforcement

```
STEP 1: Run structural pre-check (deterministic, ~100% compliance)
  python3 .agents/skills/spec-gate/scripts/spec_precheck.py --dir <spec_dir> [--migrations <migrations_dir>]
  → ALL checks PASS? Proceed to Step 2.
  → Any FAIL or PARTIAL? Fix before continuing.

STEP 2: Self-assessment (semantic, ~70% compliance)
  - [ ] All 10 Foundation Checks pass
  - [ ] All 6 Document Architecture Checks pass
  - [ ] Language-specific constraints covered
  - [ ] AI Coder Understandability Score = 10/10

If ANY item fails → Fix it now. The spec is ready for ⚡ BUILD when all items pass.
```

---

## Step 3: AI Coder Understandability Scoring

| Criterion | Weight | 10/10 Requirement |
|-----------|--------|-------------------|
| **Actionability** | 25% | Every section has Implementation Implication |
| **Specificity** | 20% | All numbers concrete, all thresholds explicit |
| **Consistency** | 15% | Single source of truth, no duplicates across docs |
| **Structure** | 15% | Tables over prose, clear hierarchy, predictable format |
| **Disambiguation** | 15% | Anti-patterns present (5+ per impl doc), edge cases explicit |
| **Reference Clarity** | 10% | Deep links only, no vague references |

| Score | Meaning | Action |
|-------|---------|--------|
| 10/10 | AI can implement with zero clarifying questions | Proceed to ⚡ BUILD |
| 9/10 | 1 minor clarification needed | Fix before proceeding |
| 7-8/10 | 3-5 ambiguities exist | Major revision required |
| <7/10 | Not AI-ready, fundamental issues | Revise in 📋 SPEC until score reaches 10/10 |

Cross-reference against the pre-check JSON report from Step 0.

---

## Step 4: Self-Assessment Questions

Before ⚡ BUILD, ask yourself:

1. **Actionability:** "Does every section tell AI exactly what to do?"
2. **Specificity:** "Are there any numbers I left vague?"
3. **Consistency:** "Is any information stated in more than one place?"
4. **Structure:** "Could I convert any prose paragraphs to tables?"
5. **Disambiguation:** "Have I listed at least 5 anti-patterns per implementation doc?"
6. **Reference Clarity:** "Do any references say 'see elsewhere' without exact location?"
7. **Data Flow Traceability:** For every component displaying data, does the spec trace full path: source → fields available → fields shown? Does the source actually provide those exact fields (not just a foreign key)?
8. **Algorithm Specificity:** For scoring/ranking logic, is the formula expressed as math (`factor_a * weight_a + factor_b * weight_b`), not prose? Are tie-breaking rules explicit?
9. **Pipeline Seam Coverage:** For every multi-step pipeline, does the Test Case section include at least one integration test exercising full entry→exit chain? Unit tests prove pieces work IF called — seam tests prove they ARE called.
10. **DDL-Spec Column Parity:** Do column names in field mapping tables match the actual CREATE TABLE migration exactly — not shorthand, not aliases?
11. **Decision Point Audit:** For every spec behavior, mentally write the first 5 lines of implementation. At every if/else or magic number — unresolved decision. Check: (a) data semantics/tie-breaking, (b) state defaults and terminal values, (c) rendering coordinate/unit systems, (d) lifecycle/wiring order.
12. **Error Surface Traceability:** For every exception type named, can it be traced to code that actually raises it? Phantom exceptions create false confidence. Catch at the right hierarchy level (parent class may cover more failure modes).
13. **Function Return Type Contract:** For every function with non-trivial return type, does every consumer's access pattern (`.get()`, destructuring, indexing) match the declared type exactly?
14. **External Interface Verification:** Can I cite official docs URL + exact location for every API field name, endpoint, SDK signature? "Inferred from client code / README examples" = fabricated. Verify via official docs or real API call. Official docs win on discrepancies.
15. **Clarification Markers:** Zero `[NEEDS CLARIFICATION]` markers remaining? All resolved as concrete defaults in Assumptions with risk ratings (Low/Medium/High).
16. **Wiring Completeness:** Every interface has a named concrete implementation. Every handler connects to a route. No disconnected components (built but not called).
17. **Client-Side Error Rendering:** Every data-fetching component specifies: (a) loading state, (b) error state with user message, (c) empty state. Fetch checks `response.ok` before `.json()`.

---

## Adversarial Review (part of 📋 SPEC stage)

After Spec Gate passes (10/10), before any code generation:
run `/adversarial-review` workflow with a **different AI model** than your primary workflow.

The workflow includes a **3-point epistemic pre-scan** (Step 0) that checks for cross-document data consistency, externally verifiable claims, and hidden assumptions.

- [ ] Pre-scan: cross-doc consistency, verifiable claims, hidden assumptions
- [ ] Zero CRITICAL issues remaining
- [ ] All HIGH issues documented with explicit decision: fix now / accept risk / defer
- [ ] Spec Gate re-run if any CRITICAL was fixed

---

## Common Rationalizations

| Rationalization | Reality |
|---|---|
| "The spec is good enough — I'll catch ambiguities during BUILD" | Every ambiguity in the spec becomes an unresolved decision during BUILD. The agent will guess. Guesses produce rework. Run the gate. |
| "The adversarial review passed — I don't need to re-run the Spec Gate after fixing CRITICALs" | Any CRITICAL fix can invalidate other checks (e.g., a data-flow change breaks consistency). Re-run the gate. |
| "I know the external API — I've used it before" | Training data is a hallucination source for API field names, CLI flags, and SDK signatures. 6 external facts were wrong after 4 adversarial review runs in a prior project (L038, L049). Only a real POC call breaks the loop. |
| "Multi-model adversarial review verified the external API facts" | Adversarial review tests logical consistency, not factual accuracy. All models share the same training data blind spots. A wrong flag confirmed by 4 models is still wrong (L049). |
| "The `spec_conformance.py` finding is obviously a false positive" | "Obviously" is rationalization — the same impulse as skipping the gate (L005 variant #5). Classify every finding individually: TRUE_POSITIVE or FALSE_POSITIVE with a one-line justification. Never batch-dismiss. |
| "I deferred this research question to the spec stage" | "Deferred to spec" is not a valid research exit state (L047). DISCOVER exists to kill uncertainty. A feasibility question that survives research contaminates the spec with unvalidated assumptions. |
| "This spec section is self-explanatory — it doesn't need an anti-patterns section" | AI generates the most common wrong approach when anti-patterns aren't listed. 5 minimum per implementation doc is not negotiable. |
| "I'll do a self-assessment instead of running `spec_precheck.py`" | Self-assessment has ~70% compliance. The script has ~100% compliance (L017). Run both — the script catches structural issues the self-assessment misses. |

## Red Flags

- `spec_precheck.py` hasn't been run (any FAIL or PARTIAL blocks BUILD)
- Any `[NEEDS CLARIFICATION]` marker remaining when BUILD begins
- External API field names, CLI flags, or SDK signatures with no citation to official docs URL (not README examples, not client source code — L038)
- Adversarial review used as the verification mechanism for CLI flag syntax or JSON response schemas (L049)
- Spec score < 10/10 with a plan to "fix it during BUILD"
- Batch-dismissal of `spec_conformance.py` findings as FP without per-finding justification (L005 variant #5)
- CRITICAL issue from adversarial review marked as "accepted risk" without explicit user sign-off
- Implementation doc missing any of the 4 mandatory sections (Anti-patterns, Test Cases, Error Handling, Deep Links)
