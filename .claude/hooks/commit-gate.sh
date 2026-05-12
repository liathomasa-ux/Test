#!/bin/bash
# SC Commit Gate — blocks git commit unless verify.py has passed this session.
# Called by PreToolUse hook on all Bash commands; filters to git commit only.

INPUT=$(cat)
COMMAND=$(echo "$INPUT" | jq -r '.tool_input.command // ""' 2>/dev/null)

# Only gate git commit commands — let everything else through
if ! echo "$COMMAND" | grep -qE '^\s*git\s+commit\b'; then
  exit 0
fi

MARKER="${CLAUDE_PROJECT_DIR:-.}/.sc-verify-passed"

if [ ! -f "$MARKER" ]; then
  jq -n '{
    hookSpecificOutput: {
      hookEventName: "PreToolUse",
      permissionDecision: "deny",
      permissionDecisionReason: "⛔ SC Commit Gate: verify.py has not passed this session.\nRun: python3 .agents/skills/verification-loop/scripts/verify.py .\nThen retry the commit."
    }
  }'
else
  exit 0
fi
