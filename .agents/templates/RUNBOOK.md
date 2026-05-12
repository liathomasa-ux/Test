# Runbook: [Service/Procedure Name]

> Operational procedure template. Each step must have a rollback.

## Trigger

When does this runbook execute?
- [ ] [Condition/event that triggers this procedure]

## Pre-conditions

- [ ] [What must be true before starting]
- [ ] [Access, permissions, environment ready]

## Steps

### Step 1: [Action]

```bash
# Command to execute
```

**Verify:** [How to confirm this step succeeded]
**Rollback:** [How to undo this step if it fails]

### Step 2: [Action]

```bash
# Command to execute
```

**Verify:** [How to confirm this step succeeded]
**Rollback:** [How to undo this step if it fails]

### Step 3: [Action]

```bash
# Command to execute
```

**Verify:** [How to confirm this step succeeded]
**Rollback:** [How to undo this step if it fails]

## Post-Verification

- [ ] [Final check that the entire procedure succeeded]
- [ ] [Monitoring to watch for 15-30 min after]

## Full Rollback Plan

If the procedure fails after multiple steps:

1. Rollback steps in **reverse order** (Step N → Step 1)
2. Verify the system is back to pre-procedure state
3. Document what failed and why

## Contacts

| Role | Who | When to contact |
|------|-----|----------------|
| On-call | | Step failure after rollback |
| Service owner | | Procedure changes needed |
