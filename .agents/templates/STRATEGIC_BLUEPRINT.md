# STRATEGIC BLUEPRINT: [Project Name]

> **Phase 1 Deliverable** — This document must be 100% complete before writing any code.
> Use with the [7 Phase 1 Questions](../manifesto/Appendix_A_The_Toolkit.md#4-the-7-phase-1-questions) to validate completion.

---

## 1. THE CORE

* **Problem:** [Specific, painful, measurable problem]
* **User:** [Precise persona—e.g., "Solo SaaS Founders," not "Developers"]
* **Value Prop:** [One sentence: How you solve it differently]

**Implementation Implication:** [How this constrains technical decisions]

---

## 2. ECONOMIC ENGINE

* **Pricing Model:** [e.g., Freemium / Seat-based / Usage-based]
* **Unit Economics:** [Cost per user vs. Revenue per user]
* **Distribution:** [How you get your first 10 and first 100 users]

### Success Metrics

| Metric | Type | Target | Timeline |
|--------|------|--------|----------|
| [e.g., Weekly active users] | Leading | [number] | [date] |
| [e.g., Conversion rate] | Lagging | [number] | [date] |

> **Leading** = predictive (daily signups, feature adoption). **Lagging** = outcome (revenue, retention). Always have both.

**Implementation Implication:** [How this affects architecture—e.g., "Client-side processing to minimize server costs"]

---

## 3. TECHNICAL ARCHITECTURE

* **The "Big Decision":** [The one architectural choice that defines the system]
* **Stack Rationale:** [Why these tools specifically?]
* **Data Model:** [Core entities and their relationships]

**Implementation Implication:** [Specific technical constraints this creates]

---

## 4. EXECUTION SCOPE

* **Features:** [Complete feature list, ordered by implementation dependency]
  1. [Feature 1] — [dependency: none]
  2. [Feature 2] — [dependency: Feature 1]
  3. [Feature 3] — [dependency: none]
  4. ...

> **INVEST check** per feature: **I**ndependent (deliverable alone), **N**egotiable (not over-specified), **V**aluable (user benefit clear), **E**stimable (effort known), **S**mall (≤1 sprint), **T**estable (acceptance criteria exist).
> For complex implementations, split by module — but build everything. No feature is "deferred" unless explicitly excluded.

* **Explicitly Excluded:** [What you are NOT building — and why]
  - [Excluded item 1]: [Rationale]
  - [Excluded item 2]: [Rationale]

* **Risks:** [Top 3 risks and mitigation strategies]
  1. [Risk]: [Mitigation]
  2. [Risk]: [Mitigation]
  3. [Risk]: [Mitigation]

**Implementation Implication:** [What this means for Phase 2 specifications]

---

## 5. REFERENCES

### Implementation Details Location

| Content Type | Location |
|--------------|----------|
| Anti-patterns | [Technical Spec, Section #] |
| Test Case Specifications | [Testing Doc, Section #] |
| Error Handling Matrix | [Error Handling Doc, Section #] |

*Replace with actual section numbers and add markdown anchor links.*

### Schema References

| Topic | Location | Anchor |
|-------|----------|--------|
| [Topic] | [Path] | [Anchor] |

---

## VALIDATION CHECKLIST

Before proceeding to Phase 2, verify:

- [ ] All 7 Phase 1 Questions answered at "Require" level
- [ ] Every section has an Implementation Implication
- [ ] All features listed with implementation dependencies
- [ ] Exclusions are explicit with rationale
- [ ] References point to (not duplicate) implementation details

---

*Template from [Stream Coding](https://github.com/frmoretto/stream-coding) by Francesco Marinoni Moretto — CC BY 4.0*
