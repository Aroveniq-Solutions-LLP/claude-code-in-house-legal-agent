# Data inventory

| Data class | Examples | Default location | Default handling |
|---|---|---|---|
| Public legal/standards source | Official act, publisher landing page, approved licensed standard | `legal_knowledge/pdfs/`, `legal_knowledge/metadata/` | Record source, version, rights, hash, and review status. Keep licensed material access-restricted. |
| User question | Legal or engineering query | Local session only | Minimize and redact. Do not persist by default. |
| Source code | Sanitized local repository snapshot | User-selected source path; drop-folder `repositories/incoming/`; copied snapshot `audit_sessions/<AUDIT_ID>/sandbox/input/repository` | Exact canonical path must be in an approved manifest. Staging filters common secret names and binaries, hashes files, and does not execute code. It is not a secret scanner. Treat source and path metadata as confidential. |
| Database evidence | Sanitized schema, migration, synthetic/mock metadata | `database_schemas/` | Schema-only by default; no records, credentials, or live connections. |
| Audit findings | Plan, manifest, technical review, reconciliation, report, logs | `audit_sessions/<AUDIT_ID>/` | Restricted, access-controlled, retention approved by owner. Root `reports/` is for explicitly approved sanitized exports only. |
| Sandboxed command output | Test/scanner stdout and stderr, exit status, timeout status | Returned by local MCP; generated files only in `audit_sessions/<AUDIT_ID>/sandbox/output/` | Output is untrusted evidence, bounded, and must be reviewed. Commands execute in a no-network Docker container; do not include credentials. Python venv is ephemeral in container `/tmp`, not in the project or host filesystem. |
| Secrets | API keys, Vault tokens, DB credentials | HashiCorp Vault only | Short-lived and least privilege; never copy into prompts, files, shell history, or logs. |
| Operational metadata | Source checks, retrieval results, MCP tool status/timestamps | `legal_knowledge/metadata/source_tool_events.jsonl`, `download_results.json`; per-audit `logs/tool_events.jsonl` | Minimal metadata only; no prompts or source contents. Files are append-mode/ordinary local files, not tamper-evident. Protect with OS access controls and approved retention. |

Versioned product context and observed changes belong in the relevant audit session unless an owner approves a separate restricted context store. Never replace approved product context without an explicit change approval.

## Egress and retention

The local source MCP can make HTTPS requests only to allowlisted registry URLs when a user confirms the tool. Its Docker command runner sends no container network traffic, although Docker uses the host daemon and the MCP host process remains outside the container. Claude Code built-in WebSearch/WebFetch may send search terms to the selected provider; use generic legal/source terms and never include confidential code or personal data. Hosted inference, remote MCP, telemetry, analytics, remote repositories, and support uploads are separate data flows requiring approval. Confirm provider region, retention, training use, subprocessors, and contractual safeguards before enabling.

Define retention, deletion, backup, access logging, and incident-response periods with the data owner before collecting real audit evidence. The scaffold's `.gitignore` is not a data-loss-prevention control.
