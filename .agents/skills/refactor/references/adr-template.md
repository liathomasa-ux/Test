# ADR Template — Architecture Decision Record

Use this for every refactoring target decision. An ADR is a permanent record of what you decided and why. Future maintainers (and future AI agents) will read this to understand why the code looks the way it does.

---

## ADR-[NNN]: [Short title — e.g., "Extract domain layer from controllers"]

**Date:** [YYYY-MM-DD]  
**Status:** Proposed | Accepted | Superseded by ADR-[NNN]  
**Deciders:** [who confirmed this — e.g., "user + agent"]

---

### Context

What is the problem we're solving? What does the codebase look like right now, and why is that a problem?

Keep this factual — anti-patterns found in the DIAGNOSE phase, measured consequences (e.g., "every feature requires touching UserController which has 800 lines and 12 callers").

---

### Decision

What architectural target are we adopting?

Be specific:
- What modules will exist after the refactor?
- What is the dependency direction?
- What pattern are we using (Hexagonal, Clean Architecture, Repository, etc.)?
- What is explicitly OUT OF SCOPE for this refactor?

---

### Options considered

| Option | Summary | Rejected because |
|--------|---------|-----------------|
| A | [description] | — (this is the chosen one) |
| B | [description] | [reason rejected] |
| C | [description] | [reason rejected] |

---

### Consequences

**Positive:**
- [What gets better]
- [What becomes easier to test]
- [What coupling is eliminated]

**Negative / tradeoffs:**
- [What gets more complex]
- [What has to be migrated]
- [Estimated scope: X files, Y lines moved]

**Risks:**
- [Risk 1] — Mitigation: [how]
- [Risk 2] — Mitigation: [how]

---

### Migration strategy

Which pattern? (Strangler Fig / Branch by Abstraction / Big-bang / Move Module)

Why this strategy for this specific codebase?

Estimated steps: [N steps, each independently verifiable]

Test coverage requirement before starting: [what must exist]

---

### Rollback plan

If the migration goes wrong at step K, how do we get back to a stable state?

```
git revert HEAD~K..HEAD  # if all steps are committed atomically
```
or describe a more complex rollback if needed.

---

*File path convention: `docs/adr/ADR-[NNN]-[slug].md`*
*Link from the relevant spec file's Deep Links section.*
