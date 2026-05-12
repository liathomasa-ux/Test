---
name: Skill Submission
about: Submit a new skill for inclusion
title: "[SKILL] "
labels: skill, enhancement
assignees: ''
---

## Skill Name

`your-skill-name`

## Description

One-line description (under 200 characters, YAML-safe — no colons or special characters).

## What Problem Does This Solve?

Describe the gap this skill fills.

## Skill Structure

```
.agents/skills/your-skill-name/
├── SKILL.md          # Required — frontmatter + instructions
├── scripts/          # Optional — helper scripts
├── examples/         # Optional — usage examples
└── resources/        # Optional — templates, data files
```

## Checklist

- [ ] `SKILL.md` has valid YAML frontmatter (`name`, `description`)
- [ ] Description is under 200 characters
- [ ] Description is YAML-safe (no colons, quotes, special characters in value)
- [ ] Skill follows existing patterns (reference similar skills)
- [ ] Tested with at least one AI agent (Antigravity / Claude / Gemini CLI)
- [ ] Does not duplicate existing skill functionality

## Testing Evidence

How did you verify this skill works? Include agent output or screenshots.
