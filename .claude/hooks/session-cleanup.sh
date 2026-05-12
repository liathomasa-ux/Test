#!/bin/bash
# SC Session Cleanup — removes stale verify marker on session start.
# Each session must earn its own verify pass.

rm -f "${CLAUDE_PROJECT_DIR:-.}/.sc-verify-passed"
exit 0
