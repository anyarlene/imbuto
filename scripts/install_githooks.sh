#!/usr/bin/env bash
# Install repo hooks into .git/hooks (no git config changes).
set -euo pipefail
root="$(git rev-parse --show-toplevel)"
install -m 0755 "${root}/.githooks/commit-msg" "${root}/.git/hooks/commit-msg"
echo "Installed commit-msg hook to .git/hooks/commit-msg"
