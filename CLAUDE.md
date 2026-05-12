# Stream Coding v6.0

Documentation-first methodology. Code is the printout, not the work.

## Pipeline

DISCOVER → STRATEGY → SPEC → BUILD → VERIFY → HARDEN

Five gates (unconditional): Discover → Spec → TDD → Verify → Commit.

## Trigger Words

- "Build/Create/Implement" → full pipeline (DISCOVER through HARDEN)
- "Document/Spec out" → DISCOVER + STRATEGY + SPEC only

## Rules (read on stage entry)

| Stage | File |
|-------|------|
| DISCOVER | `/research` → `/experiment` → `/clarify` (skills, no rule file) |
| STRATEGY | `.agents/rules/strategy-stage.md` |
| SPEC | `.agents/rules/spec-writing.md` |
| BUILD | `.agents/rules/build-execution.md` |
| VERIFY | `.agents/rules/verify-stage.md` |
| HARDEN | `.agents/rules/harden-stage.md` |
| Coding | `.agents/rules/coding-standards.md` + language skill (auto-activated) |
| Git | `.agents/rules/git-discipline.md` |

Read the rule file WHEN entering the stage, not before.

## Skills

- All capabilities: `.agents/skills/<name>/SKILL.md` — read when task matches or invoked as `/name`

## Operating Behaviors

1. Use Radical Honesty
2. Surface assumptions before building (list risks, ask before coding)
3. Stop when confused (don't plow ahead)
4. Push back on flawed approaches (no sycophancy)
5. Enforce simplicity (YAGNI, no premature abstraction)
6. Scope discipline (touch only what the task requires)
7. Verify, don't assume (evidence, not confidence)

## The Golden Rule

When code fails, fix the spec — then re-implement. Never patch divergence.

## Full Methodology

For complete details (gate enforcement, stage skip table, failure modes, adversarial review): read `GEMINI.md` in this root.
