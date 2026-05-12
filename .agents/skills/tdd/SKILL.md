---
description: TDD cycle from the spec Test Case Specifications. RED → GREEN → REFACTOR. Tests come from the spec, not improvisation.
name: tdd
---

# /tdd — Test-Driven Development

> **Stream Coding reminder:** Tests are not invented — they are the **direct translation** of the Test Case Specifications from the implementation spec. If a test reveals unspecified behavior, the spec is incomplete, not the code buggy.

## Prerequisites

- [ ] The implementation spec contains Test Case Specifications
- [ ] The implementation plan (`/plan`) is confirmed

If no Test Case Specifications → the spec does not pass the Spec Gate. Return to 📋 SPEC.

## Process

### 0. Read testing constraints

1. Read the Testing section of `.agents/skills/<language>/SKILL.md`
2. Identify the test framework, commands, and conventions
3. If `docs/CODEMAPS/` exists, read all `.md` files in it to understand module boundaries and dependencies — this scopes which test files to create and what cross-module interactions to mock

### 1. RED — Write the test (from spec)

For each Test Case in the spec:
1. Create the test file following language conventions
2. Translate the Test Case into a concrete assertion
3. Run the test → **it MUST fail**

If the test passes without implementation → the test is poorly written or trivial.

### 2. GREEN — Implement the minimum

Write only the code needed to pass the test. Nothing more.
- No "while we are at it"
- No optimization
- No refactoring

### 3. REFACTOR — Improve

Tests are green → improve the code:
- Remove duplication
- Improve names
- Extract helpers

**Tests MUST stay green.** If a test breaks during refactoring → revert the refactoring, not the test.

### 4. Verify coverage

Target: **80%+** on branches, functions, lines.

### 5. Divergence check

After each TDD cycle, verify:
- Does the implemented code exactly match the spec?
- Did unspecified behavior emerge?
- If yes → **return to spec** to document it, then continue

### 6. Seam tests (pipeline-through)

> ⛔ **Seam tests ARE part of TDD.** Unit tests prove each piece works IF called. Seam tests prove it IS called.

For every spec section that describes a multi-step pipeline (e.g., "Step 1: fetch, Step 2: resolve, Step 3: upsert"):
1. Write **one test** that exercises the **full pipeline** through the public entry point
2. Verify the **exit point** receives data from the **entry point** (not mocked intermediaries)
3. Use in-memory implementations of dependencies (not full mocks that skip wiring)

### 7. Subagent isolation (complex bugs only)

> **Optional — advanced pattern. Use when the bug's fix is already partially known.**

When debugging a non-trivial bug, an agent that knows the fix writes tests that validate the fix — not the spec. This is confirmation bias at the test-writing stage, upstream of the TDD Gate.

**When to use:** Any bug where you have already formed a hypothesis about the fix before writing the test.

**Pattern:**
1. Open a **fresh subagent context** with zero knowledge of the fix hypothesis
2. Give it: the spec section, the failing symptom, and the reproduction steps
3. The subagent writes the reproduction test from the symptom alone
4. Close the subagent — use only its test file, not its analysis
5. Now fix the bug in the main context; the test is guaranteed to be spec-driven, not fix-driven

> **Why this works:** The subagent's only job is to translate "here is what breaks" into a failing assertion. It cannot bias toward a fix it doesn't know about.

## Mandatory edge cases

The spec MUST cover these cases. If absent, the Spec Gate does not pass:

| Category | Examples |
|----------|----------|
| **Null/undefined** | Null input, missing property |
| **Empty** | Empty array, empty string, empty object |
| **Invalid types** | Wrong type passed, NaN, Infinity |
| **Boundaries** | Min/max, zero, negative, overflow |
| **I/O errors** | Network timeout, DB down, file not found |
| **Race conditions** | Concurrent calls, shared state |
| **Large volumes** | 10k+ items, large payloads |
| **Special characters** | Unicode, emoji, SQL chars, HTML entities |

## E2E Testing (Playwright / Selenium)

E2E tests cover **critical user flows**. They are specified in the spec (Test Cases section → Integration/E2E).

### When to write E2E

- New complete user flows (registration, purchase, onboarding)
- Changes to existing critical flows
- After a production bug on a browser flow

### Patterns

**Semantic locators (no fragile CSS):**
```
❌ page.click('.css-class-xyz')
✅ page.click('button:has-text("Submit")')
✅ page.click('[data-testid="submit-button"]')
```

**Page Object Model:**
```
class LoginPage {
  url = '/login'
  emailInput = '[data-testid="email-input"]'
  passwordInput = '[data-testid="password-input"]'
  submitButton = 'button:has-text("Sign in")'

  async login(page, email, password) {
    await page.goto(this.url)
    await page.fill(this.emailInput, email)
    await page.fill(this.passwordInput, password)
    await page.click(this.submitButton)
  }
}
```

**Explicit waits:**
```
❌ page.waitForTimeout(3000)
✅ page.waitForSelector('[data-testid="result"]')
✅ expect(page.locator('h1')).toContainText('Dashboard')
```

### Flaky Tests

- Retry 2x before declaring a failure
- If a test is flaky > 3 times → investigate root cause
- Capture screenshot + video on failure

### CI/CD

```yaml
- name: E2E Tests
  run: npx playwright test
  env:
    CI: true
- name: Upload Artifacts on Failure
  if: failure()
  uses: actions/upload-artifact@v4
  with:
    name: playwright-report
    path: playwright-report/
```

## Test Anti-Patterns

| ❌ Do Not | ✅ Do |
|-----------|------|
| Test implementation details | Test observable behavior |
| Tests that depend on each other | Independent tests (no shared state) |
| Weak assertions (`toBeTruthy`) | Specific assertions (`toBe(42)`) |
| No mocks on external dependencies | Mock everything outside the tested module |
| Test only the happy path | Test error paths as priority |

## Rationalization Prevention

| If you're thinking... | Reality |
|-----------------------|---------|
| "I'll write tests after the code since I already know how it works" | Tests written after code follow the implementation, not the spec. RED first. |
| "80% coverage is a guideline, not a requirement" | Below 80%, regressions hide in untested branches. Hit the target. |
| "Seam tests are integration tests, I'll do them later" | Seam tests ARE part of TDD. Unit tests prove pieces; seam tests prove wiring. |
| "This edge case is unlikely in practice" | The spec says it's mandatory. Likelihood doesn't override specification. |
| "The test is trivial, it barely tests anything" | Trivial tests catch regressions. Future you will thank present you. |
| "It's just a prototype" | Prototypes become production code. Tests from day one prevent the "test debt" crisis. |
| "I tested it manually" | Manual testing doesn't persist. Tomorrow's change might break it with no way to know. |

## Red Flags

- Implementation code written before any test file exists
- Tests that pass on the first run (they may not be testing what you think)
- "All tests pass" but no tests were actually run
- Bug fixes without reproduction tests
- Test names that don't describe expected behavior ("test1", "testStuff")
- Tests that test framework behavior instead of application behavior
- Skipped tests to make the suite pass
- Reproduction test written after the fix is implemented in working memory (use subagent isolation pattern)
