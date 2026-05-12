# ✅ HARDEN Stage — Quality & Iteration

> 5% of effort. HARDEN is the ONLY stage where commits happen. Code has already passed 🔍 VERIFY.

**Mandatory skills:** `doc-updater` (drift detection), `ci-cd` (if deploying or setting up pipeline)
**Mandatory workflows:** `/doc-update` (sync docs <-> code), `/refactor-clean` (cleanup), `/learn-eval` (pattern extraction)

## HARDEN Entry Check

The first step of HARDEN is running `verify.py`. Even if VERIFY was done, re-running confirms nothing regressed during fixes:

```bash
python .agents/skills/verification-loop/scripts/verify.py .
```

If this fails → fix before proceeding. If it passes → continue to Commit Gate.

## Commit Gate

```
⛔ COMMIT GATE — a commit includes verifying these items:

1. verify.py passed?            → If NO → run it now (see above)
2. /doc-update completed?       → If NO → run it now
3. /refactor-clean completed?   → If NO → run it now
4. /learn-eval completed?       → If NO → run it now

All YES → commit is allowed.
```

## The Rule of Divergence

> **Every time you manually edit AI-generated code without updating the spec, you create Divergence. Divergence is technical debt.**

**Why Divergence is Dangerous:**
- If you fix a bug in code but not spec, you can never regenerate that module
- Future AI iterations will reintroduce the bug
- You've broken the stream

## Preventing Divergence

| Scenario | ❌ Wrong | ✅ Right |
|----------|----------|---------|
| Bug in generated code | Fix code manually | Fix spec, regenerate |
| Missing edge case | Add code patch | Add to spec, regenerate |
| Performance issue | Optimize code | Document constraint, regenerate |
| "Quick fix" needed | "Just this once..." | No. Fix spec. |

## The "Day 2" Workflow

1. **Isolate the Module:** Target the specific module, not the whole app
2. **Update the Spec:** Add the new edge case, requirement, or fix
3. **Regenerate the Module:** Feed updated spec to AI
4. **Run `/doc-update`:** Detect and fix any remaining drift
5. **Run `verification-loop`:** Ensure quality gates pass
6. **Run `/refactor-clean`:** Remove any dead code from the change

## Continuous Learning

Stream Coding learns from itself — but it learns from **spec patterns**, not code patterns. Code is just the printout.

**When a spec produces perfect code on first pass:**
1. **Identify** the documentation pattern that made the spec zero-ambiguity
2. **Document** the pattern in anti-patterns as "pattern to reproduce"
3. **Reuse** that pattern for similar specs

**When a spec causes rework:**
1. **Analyze** which ambiguity in the spec caused the divergence
2. **Add** the ambiguity to anti-patterns
3. **Strengthen** the Spec Gate with an additional check if it's a recurring pattern

**Run `/learn-eval` after every BUILD→VERIFY→HARDEN cycle** to execute this systematically. The workflow provides a quality gate (SAVE/IMPROVE/ABSORB/DROP) to prevent knowledge bloat.

```
Spec → Code (1st pass) → Review → /learn-eval
  ├─ Perfect? → Extract PATTERN to reproduce → Save to spec anti-patterns
  └─ Rework?  → Extract AMBIGUITY that caused it → Add anti-pattern → Strengthen Spec Gate
```

> **What improves:** the quality of specs, not the quality of code. Code follows automatically.
> See: `.agents/skills/learn-eval/SKILL.md` for the full process.

## When to Write an ADR

> Template: `.agents/templates/ADR_TEMPLATE.md`
> ADRs document *why* a decision was made, not *what* was built. They prevent future agents from re-litigating decided questions.

Write an ADR when:

| Trigger | Example |
|---------|---------|
| A non-obvious architectural choice was made | "We chose polling over WebSocket for the dashboard" |
| An obvious approach was explicitly rejected | "We considered BQ streaming insert but chose standard INSERT for mutability" |
| A significant external dependency was adopted | "We use Terraform for GCP instead of gcloud CLI scripts" |
| A decision is likely to be revisited in 6+ months | "We defer multi-tenancy until user count > 1000" |

**Do NOT write an ADR for:** naming conventions, minor refactors, bug fixes, or decisions fully specified in the implementation spec.

## Common Rationalizations

> Pre-written rebuttals to lies the agent tells itself during HARDEN. This stage has the highest rate of rationalized skipping because "the work feels done."

| Rationalization | Reality |
|---|---|
| "I already ran verify.py in VERIFY — I don't need to run it again in HARDEN" | HARDEN reruns verify.py by design. Fixes applied after VERIFY can regress other checks. The entry re-run catches exactly this. |
| "The docs are close enough — /doc-update is overhead" | Spec/code drift discovered in the next BUILD cycle costs 3x more to fix. `/doc-update` takes 5 minutes. Divergence compounds. |
| "/refactor-clean is only for big projects" | Dead code from this cycle poisons the next AI context window. Remove it now, when its origin is known. |
| "I'll do /learn-eval next time — I need to commit now" | The learn-eval report for THIS cycle is lost if you skip it. Pattern extraction from a past session is unreliable. Run it now. |
| "The learn-eval report looks good — methodology compliance was fine" | The first learn-eval in a prior project omitted ALL methodology failures and only listed comfortable technical learnings (L004). The highest-value learnings are the ones where the human had to intervene. Report those first. |
| "I fixed the bug in the code — the spec can be updated separately" | That's Divergence. The spec is now fiction. Fix the spec first, then re-implement. "Separately" means "never" in practice. |
| "This 'quick fix' is too small to spec" | Every undocumented patch breaks the reproducibility of that module. Future AI generations will reintroduce the same bug. No exceptions to the Rule of Divergence. |
| "Commits can happen during BUILD if I'm confident in the code" | ⛔ Commits happen in HARDEN only. Code produced in BUILD is unverified. Committing unverified code bypasses every gate that follows. |

## Red Flags

- Any of the 4 Commit Gate items answered NO and the commit happening anyway
- learn-eval report that contains only technical learnings with no methodology failures — either the BUILD was flawless (unlikely) or the report has sanitization bias (L004)
- Spec files that diverge from the implementation with no `/doc-update` run
- A "quick fix" code patch with no corresponding spec update (this IS Divergence)
- Dead code from this cycle still present after `/refactor-clean`
- Commit message describing work that wasn't spec-gated
