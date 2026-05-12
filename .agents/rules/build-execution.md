# ⚡ BUILD Stage — Execution

> 5% of effort. Code generation from spec. Production-grade, fully implemented, spec-conformant.

**Mandatory skills:** `security-review` (for auth/API code), `doc-updater` (if API surface changed), `performance-optimization` (if spec has perf requirements)
**Mandatory workflows:** `/orchestrate` (structured pipeline with handoffs), `/tdd` (tests from spec), `/build-fix` (if build breaks)
**Rules enforced:** `coding-standards.md` (immutability, file size, error handling), `security-review` skill (pre-commit checklist), `<language>.md` (language-specific lint/build)
**Structural governance:** If `.sentrux/rules.toml` exists, use the Sentrux MCP tools (`sentrux.scan`, `sentrux.check_rules`) during implementation for real-time structural feedback.

> ⛔ **Commits happen in ✅ HARDEN only.** BUILD produces code; 🔍 VERIFY validates it; ✅ HARDEN ships it.

## The Spec-Test-Implement Loop

```
0. READ SPEC: Re-read the full spec before any code or test
   - Load the implementation spec for this module
   - Verify you understand every requirement, edge case, and anti-pattern
   - If anything is unclear → ASK, do not assume
   - If this module CALLS or IS CALLED BY existing code, read 2-3 of those files first (contracts, signatures, response formats)

   ⛔ EXTERNAL CONTRACT GATE (mandatory before step 1):
   For every external fact in the spec — CLI flag syntax, JSON response field names,
   env var behavior, SDK method signatures, API endpoints — classify each as:
     VERIFIED = real call was made, output in spec as [verified via POC YYYY-MM-DD]
     ASSUMED  = from docs, research, or review — not tested

   Any ASSUMED item with HIGH or MEDIUM risk → run the POC now. Do NOT proceed to tests.

   Protocol Radical Honesty — invoke explicitly for each classification:
   "Do I KNOW this (I have seen the actual API output / --help / response),
    or am I GENERATING something plausible that sounds like what it should be?"
   The failure mode is confidence, not ignorance. Only a real call breaks that loop.


1. TESTS FIRST: Run /tdd → Write tests from spec (RED)
   - Tests define expected behavior from spec
   - Tests MUST fail initially (they define what to build)

   ⛔ TDD GATE — this IS step 1.5 (see verification-loop skill → TDD Gate)
   - Run: python .agents/skills/verification-loop/scripts/tdd_check.py . --module <path>
   - PASS? → proceed to step 2
   - FAIL? → write the missing test files now
   - Implementation starts once the check passes

2. IMPLEMENT: Write code to pass tests (GREEN)
   - Load rules: coding-standards.md + <language>.md
   - Every decision MUST trace back to a spec section
   - Do NOT add features, helpers, or abstractions not in the spec — if something is missing, stop and signal the gap (Golden Rule: fix the spec, then implement)
   - Do NOT start coding before spec and tests exist (doc-first)

   > **Full production implementation.** Every handler, endpoint, and function defined in the spec
   > gets a complete, working implementation. No stubs. No placeholders. No 501 handlers. No `return nil`
   > with a TODO comment. If the spec defines it, the code implements it — fully.
   >
   > **Scope discipline.** The spec defines the scope. Do NOT add helpers, abstractions,
   > or improvements not in the spec. If a field, parameter, or feature is not in the spec, it does not exist.
   > But everything that IS in the spec gets implemented to production-grade quality.
   >
   > **Recovery — spec gap discovered during BUILD:**
   > 1. **STOP** implementation of the missing part (do NOT improvise)
   > 2. **SIGNAL** the gap to the user: *"The spec doesn't cover [X]. I need [specific decision] to proceed."*
   > 3. **User decides:** (a) update the spec → re-read → implement, or (b) explicitly remove from spec
   >
   > ⛔ Never silently fill a spec gap with your best guess. That's how phantom fields happen.
   > ⛔ Never defer implementation with a stub. If you can't implement it, signal the gap — don't ship a placeholder.

3. SMOKE TEST: Does the app actually RUN?
   - Build the binary / compile the project
   - If build breaks → /build-fix
   - For server apps: START the binary. Verify it accepts connections on the expected port. Stop it.
   - For CLI apps: run with --help or a basic command. Verify output.
   - For libraries: import and call at least one public function.
   - "It compiles" is NOT a smoke test. "It starts, accepts a request, and returns a response" is.
   - Do NOT run full verification here — that's 🔍 VERIFY's job

3.5. WIRING CHECK: Are components connected?
   - For every component built in isolation, verify it's wired to the entry point
   - If a handler exists but the router points to a stub → BUILD is incomplete
   - If an interface exists but has no concrete implementation → BUILD is incomplete
   - If a service exists but the entry point doesn't instantiate it → BUILD is incomplete
   - The app must function end-to-end, not just compile with disconnected parts

4. STRUCTURAL HEALTH (if .sentrux/rules.toml exists):
   - After tests pass, run sentrux via MCP tool `sentrux.scan` or CLI: `sentrux check .`
   - Catch layer violations, circular deps, and quality regressions EARLY
   - Fix violations now — they compound. Don't defer to VERIFY.
   - This is a fast check (~1-2ms), not a full verification
```

## Implementation Slicing Strategies

Before starting step 2 (IMPLEMENT), decide how to slice the work. Pick the strategy that fits the task — do not default to \"implement everything at once.\"

| Strategy | When to use | How |
|----------|-------------|-----|
| **Vertical Slice** *(default)* | Single-team, one frontend + one backend feature | Build one thin slice end-to-end (route → handler → service → DB → response), working and tested, before adding the next slice |
| **Contract-First** | Frontend and backend can be built in parallel | Define the API contract (endpoint + request/response schema) first. Both sides implement against the contract simultaneously using mocks |
| **Risk-First** | One part of the spec has high uncertainty or external dependencies | Implement the riskiest piece first. If it fails, you fail fast before investing in low-risk work |

> **Default to Vertical Slice.** Only switch strategies when there's a specific reason (parallel teams → Contract-First, unknown feasibility → Risk-First).

### Structural red flag during IMPLEMENT

> ⛔ **100 lines without a passing test = red flag.**
> If you've written more than ~100 lines of implementation code since the last test run, stop. Run the tests. If they don't pass, you've drifted from the spec.

This is not a hard gate — it's a rhythm check. The Spec-Test-Implement loop is tight by design. Long stretches of untested code compound errors silently.

---

## The Golden Rule of ⚡ BUILD

> **"When code fails, fix the spec — not the code."**

If code doesn't match spec:
1. ❌ Don't patch the code manually
2. ✅ Ask: "What was unclear in my spec?"
3. ✅ If in doubt → **ask the user** before assuming
4. ✅ Fix the spec
5. ✅ Re-implement from spec

**Why:** Manual code patches create divergence between spec and reality. Divergence compounds. Eventually your spec is fiction and you're back to manual development.

## Scope Is Not Negotiable

> ⛔ **Never offer to scope down spec-defined work.** If the spec defines 20 endpoints, implement 20 endpoints. Not 4 "to get it running first." Not "minimum viable." The spec defines the scope — the agent executes it.

The agent does not decide what's important. The agent does not offer "priority tiers" or "phased approaches" for work that the spec already defines as in-scope. If the scope is too large for one session, say so — but the answer is "continue in the next session," not "skip half the requirements."

## Common Rationalizations

> Pre-written rebuttals to lies the agent tells itself during BUILD. These rationalizations have caused verified rework in production (L001–L003).

| Rationalization | Reality |
|---|---|
| "I'll write tests after I get the code working first" | The TDD Gate skip is the **default agent behavior** — it happened twice in a prior project (L001). Tests written after code validate the implementation, not the spec. Delete the implementation and start with RED tests. |
| "The TDD Gate is a formality — I already know it passes" | Self-assessment is insufficient (L003). Run `tdd_check.py --module <path>`. The lock file is structural proof. "I'm confident" is not. |
| "It renders — that means it's working" | Hardcoded agent names, fake data, no WebSocket connections all "render" (L002). "It renders" ≠ "it works." Assert on real data sources, not visual output. |
| "This stub is temporary — I'll fill it in later" | Stubs shipped as implementations were the #1 failure mode in a prior project (L002). There is no later. If the spec defines it, implement it fully now or signal a spec gap. |
| "This part isn't in the spec, but it obviously needs to exist" | Do NOT add features not in the spec. Signal the gap: "The spec doesn't cover [X]. I need [specific decision] to proceed." Fix the spec — then implement. |
| "This external API behavior is probably what the docs say" | "Probably" is a fabrication. Run the POC. Every ASSUMED item with MEDIUM or HIGH risk requires a real call before tests. Confidence is the failure mode, not ignorance. |
| "The handler just delegates to the service — no need to test that" | A handler that returns the right type without calling the service is a semantic stub. The test must verify the service WAS called with the right arguments. |
| "Integration tests are VERIFY's job, not BUILD's" | Unit tests prove parts work IF called. At least one wiring test must prove the parts ARE connected. |
| "The build compiles — that's the smoke test" | "It compiles" is not a smoke test. "It starts, accepts a request, returns a response" is. Start the binary before declaring BUILD complete. |
| "I'll scope down to get something working first" | ⛔ Never. The spec defines the scope. Implement 20 endpoints, not 4. If scope is too large for one session, say so — the answer is "continue next session," not "skip requirements." |

## Red Flags

- Implementation files created before `tdd_check.py --lock` was run
- Test files that only check existence (a route is registered) without behavioral assertions
- Any function returning hardcoded/fake data presented as a working implementation
- Components that "render" but don't assert on actual data sources
- A handler that returns the correct type but never calls the service it's supposed to delegate to
- Running the same test command twice in a row without any intervening code change
- Adding helpers, abstractions, or features not explicitly defined in the spec
- Modified files not in the current spec task (`git diff --stat` before every commit — see GEMINI.md Behavior 5)
- "Quick fix" code patches instead of spec updates (creates Divergence — see harden-stage.md)
