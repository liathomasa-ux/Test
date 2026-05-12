#!/bin/bash
# SC Verify Marker — creates .sc-verify-passed when verify.py completes successfully.
# Called by PostToolUse hook on Bash commands containing verify.py.

INPUT=$(cat)
COMMAND=$(echo "$INPUT" | jq -r '.tool_input.command // ""')

if echo "$COMMAND" | grep -q 'verify\.py'; then
  # PostToolUse only fires on success, so if we're here, verify.py passed
  touch "${CLAUDE_PROJECT_DIR:-.}/.sc-verify-passed"
fi

exit 0
