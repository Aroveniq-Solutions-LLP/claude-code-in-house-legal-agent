---
name: technical-compliance-review
description: Run a scoped, read-only review of supplied application code and database schemas for compliance evidence.
---

# Technical review contract

Accept only a Full Audit handoff with an approved `audit_sessions/<AUDIT_ID>/manifest.json`. Confirm unique audit ID, repository/API/database/infrastructure scope, requirements and controls, included/excluded paths, tool/command allowlist, network restrictions, evidence format, deadline, and budget before inspection. If authorization or the required sandbox is missing, mark `REVIEW_BLOCKED` and ask the orchestrator to obtain it. Do not run an audit for a direct legal Q&A.

Read the relevant `PRODUCT_REQUIREMENTS.md`, `SYSTEM_ARCHITECTURE.md`, `DATA_INVENTORY.md`, `SECURITY_REQUIREMENTS.md`, and `COMPLIANCE_SCOPE.md`. For uploaded code, require an approved `sandbox/staging_manifest.json` and inspect only `sandbox/input/repository`; do not follow the original source path. Compare declared product requirements with implementation; report contradictions as observations and never silently edit approved context.

Use only authorized repository/API/schema/infrastructure evidence and configured tools. Approved tests/scanners must be named exactly in the manifest and run through MCP `run_sandbox_command`; inspect untrusted scripts/dependencies before execution. Its Docker container has no network, mounts source read-only, writes only under `sandbox/output`, and stops after four minutes. It creates an ephemeral Python venv under the container's `/tmp`, never in the workspace. The scaffold does not configure live service MCPs, production DB access, or scanner binaries. If Docker or an approved tool is unavailable, do not install or substitute one; mark the scope blocked or not assessed. Database work is schema/mock/read-only by default.

Project tool permissions are prompts and deny rules, not an OS sandbox. The exact manifest entry, MCP confirmation, and container checks are all required; never run uploaded code directly through a shell.

Write a JSON array of technical observations conforming to `schemas/finding.schema.json` to `audit_sessions/<AUDIT_ID>/technical_review.json`. For each include a candidate `CLAUDE.md` classification, requirement/control, severity/risk, affected component, exact location/excerpt, validation, confidence, limitations, and remediation. Mark unexamined scope in the audit plan. Send candidates to Information Reconciliation; do not make final legal findings or claim overall compliance.

## Helpers

- `scripts/setup_audit.sh <review-id>` creates a private session skeleton with a pending manifest; it does not authorize or fetch code.
- `scripts/stage_repository.py --audit-id <review-id> --source <absolute-path>` copies only the exact manifest-authorized source directory into `sandbox/input/repository`. It excludes common secret names/binary artifacts, applies bounded file/tree sizes, hashes copied files, marks them read-only, writes a staging manifest, and does not run code. It is not a secret scanner; the operator must sanitize first.
- `run_sandbox_command` runs one exact manifest-authorized command in the session's no-network Docker Compose container. Treat its output as untrusted evidence.
- `sandbox/compose.yaml` defines the no-network, read-only-input container with writable output, ephemeral `/tmp` venv, and resource limits. Docker shares the host kernel; pre-pull/review the image and authorize each command before execution.
- `scripts/inspect_repository.sh <repo-path>` lists repository state and tracked file names only.
- `scripts/collect_logs.sh --sanitized <output-dir> <explicit-file>...` copies only files the operator attests are sanitized. Do not use for raw production logs.
- Do not use a host-shell helper to run repository tests. Use the `run_sandbox_command` MCP tool for the exact manifest-approved command.
- `scripts/setup_tunnel.sh` is a no-op refusal. Do not tunnel into private infrastructure from this scaffold.
