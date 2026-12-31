#!/usr/bin/env bash
set -euo pipefail

echo "This helper intentionally does not execute repository code on the host." >&2
echo "Stage the reviewed source and invoke the exact approved command with the run_sandbox_command MCP tool." >&2
exit 2
