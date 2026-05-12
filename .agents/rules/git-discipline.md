# Git Discipline Rules

> Apply when committing, branching, or managing version control.

## Commit Format

Conventional commit format:

```
<type>(scope): <description>

Types: feat, fix, refactor, docs, test, chore, perf, ci
```

## Rules

| Rule | Detail |
|------|--------|
| Commit granularity | One logical change per commit — reviewable, revertible, debuggable |
| Commit messages | Conventional format: `type(scope): description`. Messages are documentation. |
| Branch hygiene | Short-lived branches (<3 days). Long-lived branches create merge conflicts. |
| .gitignore | Set up immediately. Secrets committed once are compromised forever. |

## Rationalization Prevention

| If you're thinking... | Reality |
|-----------------------|---------|
| "I'll commit when the feature is done" | One giant commit is impossible to review, debug, or revert. Commit each slice. |
| "The message doesn't matter" | Messages are documentation. Future you will need to understand what changed and why. |
| "I'll squash it all later" | Squashing destroys the development narrative. Prefer clean incremental commits from the start. |
| "I don't need a .gitignore" | Until `.env` with production secrets gets committed. Set it up immediately. |
| "I'll split this change later" | Large changes are harder to review, riskier to deploy, and harder to revert. Split before submitting. |

## Safety Rules

> **⛔ Commit messages go to a temp file, then `git commit -F`.** Direct terminal messages cause escaping issues.

1. **Never force push** to main/master/develop
2. **Never skip hooks** (`--no-verify`) unless the user explicitly asks
3. **Never amend** after a hook failure — amend modifies the PREVIOUS commit silently
4. **Prefer specific staging** (`git add src/file.ts`) over `git add -A` — prevents accidental secrets/binaries
5. **Never run destructive commands** (`reset --hard`, `clean -f`, `push --force`) unless explicitly asked
6. **Never commit `.agents/`** to project repos — installed from `agy-stream-coding` via `install.sh`, should be in `.gitignore`

> **Each commit must be independently revertable without breaking the build.** If a commit mixes backend + frontend + migration, split by concern. Initial scaffolding is exempt.

## Commit Protocol

1. **Write message to temp file:** `/tmp/commit_msg.txt`
2. **Commit with `-F`:** `git commit -F /tmp/commit_msg.txt`
3. **Clean up:** `rm /tmp/commit_msg.txt`

| Method | Risk |
|--------|------|
| `git commit -m "msg"` | Quotes, accents, `$variables` interpreted by shell |
| `git commit -m 'msg'` | Cannot include apostrophes |
| `git commit -F file` | ✅ Zero escaping risk, native multi-line |
| `git add -A` | ⚠️ May stage secrets, binaries, or unintended files |

## Red Flags

- `.env`, secrets, or API keys in version control (even in test files or `.agents/` config)
- Commit message is "fix" or "update" with no context
- Branch alive for >1 week with no merge
- Single commit touching 10+ files across unrelated modules
- Force-push to shared branches
