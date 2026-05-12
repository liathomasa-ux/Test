---
description: Mandatory research before implementation. GitHub/registries → docs → web. Adopt > Adapt > Build-New.
name: research
---

# /research — Research Before Implementation

## When to Use

**ALWAYS** before coding a feature or component. This workflow is the first step of the 🔬 DISCOVER stage.

## Stream Coding Integration

- **Stage:** 🔬 DISCOVER — before the 7 Questions
- **Principle:** Never reinvent what already exists. Research informs the spec, not the code.
- **Discipline:** Read broadly AND deeply — do not form opinions from a single source or shallow scan.
- **Depth:** For every sub-question, read the FULL reference documentation, not overviews or summaries.
- **Output:** Results feed the spec, not the implementation directly

## Search Hierarchy

### 0. Decompose the question BEFORE searching

> ⛔ Do NOT start searching until you've decomposed the topic. Searching without sub-questions leads to surface-level skimming.

```
1. Break down the research topic into specific sub-questions
2. For each sub-question:
   - Why is this sub-question necessary?
   - What source types are appropriate? (official docs, academic papers, reference specs, etc.)
   - What specific terms/keywords will you search for?
3. List which perspectives are relevant (security, performance, cost, migration risk, etc.)
```

This decomposition becomes the research plan. Each sub-question gets its own search, its own sources, and its own section in the output.

### 0.5. Load project context (BEFORE searching)

If `docs/CODEMAPS/` exists, read all codemaps **before** any search:
1. Read every `.md` file in `docs/CODEMAPS/`
2. Use them to **scope your search** — target specific modules and paths instead of grepping the entire codebase

> If no codemaps exist, skip to step 1. Consider running `/update-codemaps` after research completes.

### 1. Search existing code (scoped by codemaps)

```bash
# Search in the current project
rg -n "search_pattern" --include="*.ts" --include="*.py"

# Search on GitHub (public repos)
gh search repos "topic:keyword" --sort=stars --limit=5
gh search code "function_name language:typescript" --limit=10

# Search in package registries
npm search <keyword>
pip search <keyword>  # or pip index versions <package>
cargo search <keyword>
```

### ⚠️ 1.5. External API documentation (MANDATORY if integrating with an external service)

> **⛔ This step overrides the "web search is last resort" default.** When integrating with an external API, the official documentation is the PRIMARY source of truth — not existing code, not client libraries, not READMEs.

**Trigger:** The task involves calling, receiving from, or mapping data to/from an external service (REST API, GraphQL, SOAP, webhook, etc.)

**Actions (in order):**
1. **Web search** for official API documentation: `"{service name} api documentation"`
2. **Read** the official docs (OpenAPI/Swagger, RAML, or HTML reference)
3. **Verify** every field name, endpoint path, query parameter, and enum value against the official source
4. **Cross-check** if existing client code is available: compare field names, endpoints, and enums between official docs and existing code. Document every discrepancy — official docs win, but discrepancies may reveal undocumented behavior or API versioning issues
5. **If no docs exist:** make ONE real API call during DISCOVER and save the response
6. **Document** an API Contract artifact (see Spec Gate Foundation Check #9)
7. **Cite inline** — in the spec, every framework-specific decision must include an inline citation: `[source: <URL>#<section>]`. This makes Spec Gate Q14 (External Interface Verification) verifiable by pattern match.

**Why this is mandatory:**
> When the AI has any reference material (even wrong), it stops looking. Existing client code from other projects is "close enough" to feel confident — the AI will infer plausible field names and the entire pipeline (Spec Gate, adversarial review, TDD, 38 unit tests) will never catch fabricated schemas because every check uses the same fabricated data.
>
> The kill chain: **fabricated spec → fabricated test mocks → fabricated code → all agree → all pass.** Only reality (a real API call) breaks the illusion. (L038)

| ❌ Don't | ✅ Do Instead | Why |
|----------|---------------|-----|
| Infer API field names from another project's source code | Read the official API documentation | Client code shows how ONE consumer uses the API — it can be outdated, partial, or wrong |
| Skip web search because you have a `.java` or `.py` file that calls the API | Search for official docs FIRST, then compare | Existing code is a secondary source, never primary |
| Trust field names that "sound right" (`absenceType`, `status`) | Verify every field against the official schema | Plausible ≠ correct — the AI hallucinates confident field names |

### 2. Library and framework documentation (SECOND)

- Consult official framework/library **reference docs** (not just the getting-started guide)
- Read the FULL API reference section relevant to your sub-question — parameters, return types, error modes, edge cases
- Check migration guides and changelogs for breaking changes between versions
- Look for recommended patterns in official guides

> ⛔ "I read the overview" is not research. Read the reference section with exact parameters, constraints, return types, and error modes.

### 3. Web search (LAST RESORT for non-API research)

- Use only if the first two steps were insufficient
- Prioritize official sources and recent technical articles
- Verify publication date (< 2 years preferred)
- For every web source: evaluate credibility (official docs > technical blog > forum post > AI-generated content)

## Decision Matrix

| Situation | Approach | Justification |
|-----------|----------|---------------|
| Existing solution in the project | **Reuse** | Consistency, no duplication |
| Well-maintained package available | **Adopt** | Do not reinvent the wheel |
| Close but imperfect package | **Adapt** | Fork/extend > build from scratch |
| Nothing exists | **Build** | Only case where new code is justified |

## Adaptation Gate (for external patterns)

When research finds an external pattern (from ECC, antigravity-kit, community repos, or other sources) worth adopting into our methodology, apply this gate **before** integrating:

### 5 Review Questions

| # | Question | If answer is weak → |
|---|----------|---------------------|
| 1 | Is this a **real reusable surface** in our methodology, or just documentation for another tool? | Do not adopt — it's a reference, not a capability |
| 2 | Does the name match **our vocabulary**? (rules/skills/workflows, Stream Coding stages) | Rename to fit our terminology |
| 3 | Do we **already own** this behavior in an existing rule/skill/workflow? | Absorb into existing surface — don't create a new one |
| 4 | Are we importing a **concept**, or importing someone else's **product identity**? | Strip external branding, keep the idea |
| 5 | Would a Stream Coding user understand the purpose **without knowing the upstream repo**? | Reframe in our methodology's language |

### Compliance Check

Before adopting, verify against the 4 core mantras:

| Mantra | Test |
|--------|------|
| M1: "Documentation IS the work" | Does this improve specs/docs, not just add domain knowledge? |
| M2: "Fix the spec, not the code" | Does this respect the spec→code direction? |
| M3: "A 7/10 spec generates 7/10 code" | Does this reduce ambiguity in the methodology? |
| M4: "No routing ambiguity" | Does this reduce (not increase) where the agent looks for information? |

### Surface Routing

Decide where the adopted pattern lives:
- Always-on constraint → **rule**
- On-demand playbook → **skill**
- Step-by-step process → **workflow**
- Deterministic script → **script** inside a skill

> **Anti-pattern:** Hardcoding framework-specific domain knowledge into always-on rules. The agent should discover framework patterns during `/research`, not pre-load them.

## Expected Output

Research results must include:

```markdown
## Research Results: [topic]

### Topic Decomposition
| # | Sub-Question | Why Necessary | Source Types |
|---|-------------|---------------|-------------|
| 1 | [question]  | [justification] | [official docs, papers, etc.] |

### Source Evaluation
| Source | Type | Date | Credibility | Key Findings | Conflicts? |
|--------|------|------|-------------|-------------|------------|
| [name + URL] | [official/blog/paper] | [date] | [High/Med/Low + why] | [findings] | [Yes/No] |

### Conflict Analysis
(For each conflict between sources)
| Sources | Claim A | Claim B | Reason for Discrepancy | Resolution |
|---------|---------|---------|----------------------|------------|
| [src1 vs src2] | [what src1 says] | [what src2 says] | [why they differ] | [which is correct + evidence] |

### Gaps Identified
| Gap | Why It Matters | What Research Would Fill It |
|-----|---------------|---------------------------|
| [what's unknown] | [impact on spec/implementation] | [type of research needed] |

### Recommendation
- **Chosen approach:** [Adopt/Adapt/Build]
- **Justification:** [why this approach — must reference specific sources]
- **Impact on spec:** [how it modifies the spec]

### Discovered Patterns
- [pattern 1 to integrate into the spec — with source citation]
- [pattern 2 to integrate into the spec — with source citation]
```

## Checklist

- [ ] Topic decomposed into sub-questions before searching
- [ ] Existing codebase search performed
- [ ] Package registries consulted
- [ ] Official **reference** documentation read (not just overviews)
- [ ] External API documentation searched and verified (if integrating with external service)
- [ ] At least 3 sources compared (if available)
- [ ] Source credibility evaluated for each source
- [ ] Conflicts between sources analyzed (not just noted)
- [ ] Gaps explicitly identified with impact assessment
- [ ] Adopt/Adapt/Build decision taken and justified with source references
- [ ] Results documented for spec integration
- [ ] No prototyping done during research (explore only, no code)
- [ ] Every conclusion supported by multiple sources (never a single source)
- [ ] **Zero deferred items** — every feasibility question exits as VALIDATED, CONSTRAINED, or BLOCKED (L047)

## Rationalization Prevention

| If you're thinking... | Reality |
|-----------------------|---------|
| "The existing client code is good enough" | Client code is ONE consumer's view — it can be outdated, partial, or wrong. |
| "I can infer the API schema from the SDK" | Inferred schemas survive every gate. Only a real API call breaks the illusion. |
| "Official docs are too long to read" | Read the section you need. Skipping → fabricated field names. |
| "I'm confident about this API" | Confidence is not evidence. Training data contains outdated patterns that look correct but break against current versions. |
| "Adding citations slows me down" | Uncited claims become unverifiable specs. `[source: URL#section]` takes 5 seconds. |
| "I searched and found the answer" | One search result is not research. Read the official docs, compare with 2+ sources, verify claims. |
| "I read the README, that covers it" | READMEs are marketing. Read the actual reference docs, API specs, and migration guides. |
| "I'll defer this to spec" | DISCOVER exists to kill uncertainty. Defer = pass unvalidated assumptions downstream. Resolve it now or mark BLOCKED. (L047) |

## Red Flags

- Spec references an API field name with no official doc citation
- Single source used for a decision (minimum: 2-3 sources)
- "Inferred from SDK source" listed as verification method
- No API Contract artifact for external service integrations
- Research output is a URL dump with no evaluation or comparison
- Prototyping during research (explore only, no code)
