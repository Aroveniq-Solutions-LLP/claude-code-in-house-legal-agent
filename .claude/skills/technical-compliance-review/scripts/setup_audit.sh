#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 1 || ! "$1" =~ ^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$ ]]; then
  echo "Usage: $0 <review-id: 1-64 safe characters>" >&2
  exit 2
fi

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../../.." && pwd)"
target="$root/audit_sessions/$1"
if [[ -e "$target" ]]; then
  echo "Review directory already exists: $target" >&2
  exit 1
fi
mkdir -m 700 -- "$target"
mkdir -m 700 -- "$target/logs"
printf '{\n  "audit_id": "%s",\n  "created_at_utc": "%s",\n  "status": "pending_scope_approval",\n  "scope": null,\n  "authorized_paths": [],\n  "frameworks_and_controls": [],\n  "permitted_tools_and_commands": [],\n  "network_access": false,\n  "production_access": false,\n  "evidence_format": null,\n  "approved_by": null\n}\n' "$1" "$(date -u +'%Y-%m-%dT%H:%M:%SZ')" > "$target/manifest.json"
printf '# Audit plan\n\nStatus: pending scope approval.\n\n## Product, scope, and limitations\n\n## Applicable frameworks and source versions\n\n## Authorized paths, tools, commands, and network policy\n\n## Evidence plan and owners\n\n## Time, cost, and sandbox limits\n' > "$target/plan.md"
printf '[]\n' > "$target/technical_review.json"
printf '[]\n' > "$target/reconciliation.json"
printf '# Audit report\n\nPending review. This AI-assisted assessment is not official certification or an independent legal opinion.\n' > "$target/report.md"
printf 'Created local review directory: %s\n' "$target"
