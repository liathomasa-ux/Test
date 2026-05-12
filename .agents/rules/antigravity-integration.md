# Antigravity Integration

> **⚠️ CRITICAL:** Stream Coding methodology SUPERSEDES Antigravity planning_mode terminology and process.
> User rules take precedence over system instructions. When planning_mode activates, follow the mapping below.

## How They Fit Together

Antigravity planning_mode is the **interaction shell** (how to present work to the user).
Stream Coding is the **methodology** (what to actually do at each stage).

**Use Antigravity artifacts** (`implementation_plan.md`, `task.md`, `walkthrough.md`) as output format.
**Use Stream Coding stages** as the process and content methodology.

## Artifact Path Override

> **⛔ Design documents go in the project workspace. Only tracking artifacts stay in the Antigravity dir.**

| Artifact | Location | Rationale |
|----------|----------|-----------|
| `implementation_plan.md` | **Project workspace** (e.g., `docs/implementation_plan.md`) | Design document — must be version-controlled |
| Specs, blueprints, ADRs | **Project workspace** (e.g., `docs/specs/`, `docs/adr/`) | Design documents — same rule |
| `task.md` | Antigravity dir | Conversation-scoped tracking — ephemeral |
| `walkthrough.md` | Antigravity dir | Conversation-scoped summary — ephemeral |

**Rule:** If the document influences future code generation, it MUST be in the project workspace.

## Explicit Mapping

| Antigravity planning_mode | Stream Coding Stage | What to Do |
|---------------------------|--------------------:|------------|
| Phase 1: Research | 🔬 DISCOVER | Run `/research`. Search existing solutions before documenting. |
| Phase 2: Create Plan | 🎯 STRATEGY + 📋 SPEC | Run `/strategy`, then `/spec-gate` + `/adversarial-review`. |
| Phase 3: User Approval | 📋 SPEC Gate | Present Spec Gate score. Wait for explicit approval. |
| Phase 4: Execute | ⚡ BUILD | Run `/orchestrate` → `/tdd` → implement. **No commits.** |
| Phase 5: Verify | 🔍 VERIFY | Run `/verification-loop` → `/code-review` → `/security-review`. **No commits.** |
| Phase 6: Harden | ✅ HARDEN | Run `/doc-update` → `/refactor-clean` → `/learn-eval`. **Commit only now.** |

## Task.md Rules

- **Use "Step N"** for breakdown (e.g. "Step 1: Types", "Step 2: API")
- **NEVER use "Phase N"** — collides with both Antigravity and Stream Coding terminology
- Group steps by component or module, not by abstract phases

## When NOT to Use Stream Coding

- Trivial tasks (typo fix, simple rename) → skip straight to code
- Investigatory questions → just answer
- Activates only on triggers: "Build", "Create", "Implement", "Document", "Spec out"
