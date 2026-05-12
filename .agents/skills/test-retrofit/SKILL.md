---
name: test-retrofit
description: Add tests retroactively to existing code that has no test coverage — the "legacy safety net" workflow. Activate when the user says "we have no tests for this module", "I want to add tests before touching this code", "we need a safety net before refactoring", "this code has no coverage and I'm scared to change it", "how do I test code I didn't write", "I need tests before this upgrade", or when sentrux test_gaps returns high-risk untested files. Also activate after /reverse-spec when the user wants to lock down existing behavior, or when /dep-upgrade Phase 4 calls for behavior characterization tests. This is NOT /tdd (which writes RED tests before new code exists) — use /test-retrofit specifically when the code exists and you need to add tests retroactively. Also activate when the user says "characterize the behavior of this module" or "I want to understand what this code actually does".
---

# /test-retrofit — Retroactive Test Coverage for Legacy Code

> "Don't read the code first and write tests to match. That's just documenting bugs."

The trap every developer falls into: read the existing code, write tests that pass against it, commit. You've just locked in whatever the code does — including its bugs. The tests will protect you from accidental changes, but they'll never tell you whether the code is correct.

The right approach is the opposite: find out what the code is *supposed* to do, then write tests for that. If the code doesn't match — you've found a bug. Now you have a choice, instead of a false sense of security.

**This skill is different from `/tdd`** in one fundamental way: `/tdd` defines behavior (you're the author). `/test-retrofit` discovers behavior (someone else was the author, or you were but it was years ago). The test you write passes immediately — and if it doesn't, that's information, not an error.

---

## The Five Phases

### Phase 1 — SCOPE: Prioritize what to test first

You rarely have time to retrofit tests on everything at once. Start with the highest-risk untested code.

**Run sentrux if available:**
```bash
# Find high-risk untested files (high complexity × no test coverage)
sentrux test_gaps --limit 20
```

This gives you a ranked list. If sentrux isn't available, assess manually:

| Priority | Criteria |
|---|---|
| **P0 — Test now** | Core business logic, frequently modified, or about to be changed (refactor/upgrade/feature) |
| **P1 — Test soon** | Shared utilities, error-handling paths, security-sensitive code |
| **P2 — Deprioritize** | Glue code, generated code, framework integration points with few decisions |

**Output a SCOPE TABLE** before writing a single test:

| File / Module | Risk | Why it matters | Coverage target |
|---|---|---|---|
| `billing/calculator.go` | High | All money math flows through here | Full unit coverage |
| `auth/middleware.ts` | High | Security boundary | Full unit + integration |
| `utils/format.py` | Med | Used everywhere, rarely changed | Core paths only |

Pick one module to start. Don't try to retrofit the entire codebase in one session.

---

### Phase 2 — DISCOVER: Find the intended behavior (not the actual behavior)

This is where most test retrofits go wrong. The temptation is to open the code, read what it does, and write tests that match it. Resist this.

**Read these sources in order, stopping when you have enough clarity:**

1. **Spec or design doc** — Does a spec exist for this module? Check `docs/`, README sections, old tickets. Even a partial spec is better than reading the code.

2. **The callers** — How is this code actually used? What does the call site assume about the return value, error behavior, side effects? Grep for usages:
   ```bash
   grep -rn "ModuleName\|functionName" src/ --include="*.ts"
   ```
   A caller that does `result.user.email` is telling you the function is supposed to return an object with a user with an email. That's a behavioral contract.

3. **Comments in the code** — Especially comments that contradict the implementation. A comment that says "// Returns nil if not found" next to code that panics is a bug you've just found.

4. **Historical commits** — What did this code look like originally? What was the intent when it was written?
   ```bash
   git log --oneline --follow src/billing/calculator.go
   git show <early-commit>:src/billing/calculator.go
   ```

5. **Integration or E2E tests** (if any) — These often encode business-level expectations that unit tests miss. Read them for implicit behavioral contracts.

6. **The code itself** — Last resort. Read the code to understand *how* it implements behavior, after you know *what* behavior it's supposed to have.

**Document what you found:**

For each function/method in scope, write a behavioral contract before writing any test:

```
## calculateTax(amount, region)
Intended: Returns the tax amount for a purchase based on region config.
Known edge cases: amount=0 should return 0. Unknown region should... [unclear — see Phase 3]
Sources: billing_spec.md §3.2, caller in checkout.go:47
```

---

### Phase 3 — DISTINGUISH: Intended vs. Actual vs. Unknown

For each behavior you found in Phase 2, categorize it:

| Category | Definition | Action |
|---|---|---|
| **Intended behavior** | Matches the spec/docs/caller expectations | Write a characterization test that passes |
| **Known bug** | Code does something wrong, you can prove it | Write a failing test + TODO comment + open a bug ticket. Don't fix it yet — fixing untested code creates risk |
| **Unclear / ambiguous** | You can't tell from sources whether the behavior is correct | Write the test, add a comment flagging the uncertainty, and note it as an assumption |

The "known bug" category is the most important one people skip. When you find code that provably does the wrong thing:
- Don't change the code yet — you don't have test coverage yet, so any fix is risky
- Write a test that documents the bug (it will fail — that's correct)
- Mark it `// TODO: known bug — [description]. Fix in [ticket-ref]` or use your language's skip/todo annotation
- Now you have a record that this is a known issue, not an undiscovered assumption

---

### Phase 4 — WRITE: Characterization tests that tell the truth

**The core rule:** write tests against intended behavior (from Phase 2/3), not against what the code does.

**A test that fails when you first write it is a discovery.** Stop. Don't change the test to match the code. Instead:
1. Read the failure — does it match a known bug from Phase 3?
2. If yes → mark as known bug (skip/todo), move on
3. If no → re-examine: did you misread the spec? Is the code right and the spec wrong? Is there a hidden assumption?
4. Only change the code if you're certain the code is wrong and you understand the fix

**Mocking strategy** — choose before writing, not while writing:

| Strategy | When to use |
|---|---|
| **Full unit (mock everything)** | Pure logic, no side effects, dependency-injected |
| **Integration (mock external only)** | DB calls OK, but mock HTTP/external APIs |
| **Characterization (minimal mocking)** | When you don't understand the dependencies well enough to mock correctly — use real implementations to capture behavior first, refactor later |

If the code is too coupled to test without hitting real infrastructure → you have a testability problem. Note it in the scope table, and either: (a) do minimal targeted refactoring to introduce an interface (see `/refactor`), or (b) write integration tests that require the infrastructure and mark them as such.

**Test structure that communicates intent:**

```python
# ✅ Good — the test name describes the behavior, not the implementation
def test_calculateTax_returns_zero_for_zero_amount():
    assert calculate_tax(amount=0, region="FR") == 0

# ✅ Good — notes uncertainty when present
def test_calculateTax_unknown_region_returns_default_rate():
    # ASSUMPTION: spec is silent on unknown regions.
    # Observed behavior: returns default rate (0.2). May be a bug if regions should be validated.
    result = calculate_tax(amount=100, region="XX")
    assert result == 20.0

# ❌ Bad — name describes implementation, not behavior
def test_calculateTax_calls_region_lookup_and_multiplies():
    ...
```

**Coverage target** — don't aim for 100% line coverage. Aim for:
- 100% of the behavioral contracts you identified in Phase 2
- 100% of the edge cases you identified (especially the ones that touch money, security, or user data)
- The happy path + at least 2-3 failure paths per function

---

### Phase 5 — GUARD: Make the safety net permanent

The tests you've written are only useful if they run automatically.

**Verify the tests run clean:**
```bash
[test command] -- [test file pattern]
```

- Tests for intended behavior: should pass
- Tests for known bugs: should fail (that's correct — they document bugs)
- If an "intended" test fails: go back to Phase 3 — you've found a bug or a misunderstanding

**Integrate into CI** — if characterization tests require special setup (DB, external service), mark them with a tag and configure CI to run them in the appropriate environment. A test that can't run in CI doesn't guard anything.

**Update the scope table** — mark the module as covered with date and what was covered:

| File / Module | Coverage status | Known bugs found | Notes |
|---|---|---|---|
| `billing/calculator.go` | ✅ Covered 2024-01-15 | 2 (see tickets) | Edge case for region=null unclear |

**What to do with the known bugs you found:**
- They're now documented as failing tests with ticket references
- Don't fix them yet unless they're critical and you understand the full blast radius
- When you're ready to fix a bug: the failing test is your TDD starting point (it's already RED — now make it GREEN)

---

## When to stop and call `/refactor` first

Some code is genuinely impossible to test without restructuring it. Signs:

- Every function has 5+ dependencies that must be initialized to write any test
- There's no way to test a function without hitting a real database or making a real HTTP call
- The function is 200+ lines with multiple responsibilities — you can't write a focused test for it
- Global state is mutated inside the function

In these cases: do the minimum refactoring needed to introduce testability (extract an interface, inject the dependency, split the function), then come back to test-retrofit. `/refactor` has patterns for this — specifically Dependency Inversion. Don't try to retrofit tests onto untestable code. Make it testable first.

---

## Rationalization Prevention

| If you're thinking... | Reality |
|---|---|
| "I'll just read the code and write tests that pass — that's faster" | You're documenting bugs. The tests will protect the wrong behavior. The whole point of characterization tests is to find the gap between what the code *does* and what it *should* do. |
| "This function is too complex to test without a full integration setup" | That's a testability problem, not a test problem. Stop here and do minimal refactoring to introduce a testable interface. |
| "I can't find a spec, so I'll just trust the code" | Callers encode behavioral contracts. Git history encodes intent. Domain experts encode requirements. The spec doesn't have to be a document. |
| "A test that fails when I write it means I made a mistake" | It means you found a discrepancy. That's the job. Don't change the test to make it pass — understand why it fails. |
| "100% coverage means the code is safe to change" | Coverage measures which lines were *executed*, not which *behaviors* were *verified*. A test that executes every line but only asserts `assert result is not None` gives you fake confidence. |
| "These tests are too slow / require too much setup, I'll skip them" | Tests that don't run don't guard. Either fix the setup cost or write them as integration tests with the right tags. Skipping them means you have no safety net. |

## Red Flags

- Test names that describe implementation ("test_calls_lookupTable_and_multiplies") rather than behavior
- Test suite passes 100% immediately without a single known-bug case — suspicious; are you sure you found all the discrepancies?
- Tests that require copy-pasting the implementation to understand what they're testing
- No tests for failure paths or edge cases — only happy path coverage
- Known bug found, code immediately changed without the failing test as a guide
- Mocking so heavily that the test doesn't exercise real logic (mock everything → test verifies nothing)
- Tests in CI = "pending" because "we'll fix the setup later"
