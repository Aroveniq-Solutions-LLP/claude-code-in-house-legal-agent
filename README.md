# Simple In-house Legal Counsel Agent

A small Claude Code starter for legal-source questions, product planning, and first-pass code/schema reviews. It keeps the main workflow in one `CLAUDE.md`, three short agent definitions, and one skill. It does **not** make legal decisions, certify systems, or guarantee compliance.

## Quick start

1. Install Claude Code and open this folder as the project.
2. Use a Claude model available to your account. This project has no custom model or provider setting.
3. Install Python 3.10+ and make `python` available on `PATH` for the fail-closed Claude hook and dependency-free project checks.
4. Install Git if you want to enable the local pre-commit/post-commit hooks.
5. Ask the Orchestrator a focused question, for example:

   > Use the legal-review skill. Check the official source for the named law, cite the relevant section and date checked, and tell me what facts are still needed. Do not review code.

For code review, provide a specific local path and question. Use sanitized code/schema files; never provide passwords, customer records, or production data.

## What it does

| Mode | Use it for | Typical result |
|---|---|---|
| Question | Understand a law, standard, or control | Short explanation, official citation, date checked, uncertainty |
| Plan | Consider an early product design or data flow | Likely requirements, assumptions, questions, evidence to collect |
| Review | Inspect a selected codebase or sanitized database schema | File/line observations, possible impact, confidence, next steps |

Claude Code's built-in `WebSearch` and `WebFetch` may be available for current official-source checks. If not, the agent should say that it could not verify currentness. The source registry contains official links, not approved legal text. The starter includes no approved PDFs and no automatic source downloader.

## Simple architecture

- [CLAUDE.md](./CLAUDE.md) sets the basic behavior and boundaries.
- `.claude/agents/` contains the Orchestrator, Technical Review, and Information Reconciliation roles.
- `.claude/skills/legal-review/SKILL.md` gives the shared short workflow and normal review checklist.
- `.claude/settings.json` asks before shell commands and runs a fail-closed `PreToolUse` allowlist for Bash/PowerShell.
- `legal_knowledge/metadata/` contains source and certification discovery links.
- `repositories/incoming/` is a convenient location for a sanitized code copy; you may also give the agent another specific local path.
- `reports/` is for human-reviewed, sanitized outputs.
- `tests/` contains a few dependency-free project checks. `evals/cases.json` contains three small manual behavior checks.

There is no required audit manifest, schema contract, MCP server, Docker service, Vault integration, or automated evaluator. For a small, read-only review, state the path and scope in the prompt rather than filling out a formal workflow. The pre-tool hook permits only exact starter test and read-only Git commands plus hook installation; reviewed code execution is blocked. This is simpler, **not more isolated**: it has no sandbox for uploaded code.

## Claude and Git safety hooks

The project `PreToolUse` hook in `.claude/settings.json` calls `scripts/guard_command.py` before Bash/PowerShell tools. It allows only the exact starter test command, read-only Git status/diff checks, and the Git hook installer; other shell commands are denied. The hook needs a working `python` command on the Claude Code process's `PATH`. If it cannot start, it fails closed and shell tools remain unavailable until Python is fixed.

Enable the local Git checks from an initialized/cloned repository:

```powershell
python scripts/install_git_hooks.py
```

Use `py -3 scripts/install_git_hooks.py` or `python3 scripts/install_git_hooks.py` when that is the Python command on your platform. The installer does not initialize Git and will not replace a different local `core.hooksPath`.

- **Pre-commit:** inspects staged text only; blocks credential/private-key patterns, restricted upload/report/secret paths, PDFs, invalid JSON/Python, binary files, and files over 4 MiB. It never executes reviewed code.
- **Post-commit:** repeats the static check and records the commit, changed paths, and status in `.git/legal-agent-hook-audit.jsonl`. It runs after the commit, so it cannot prevent or undo one. If it reports a problem, stop release/push and review the commit.

These are local guardrails and can be bypassed or disabled. Use protected CI/branch policies for enforcement. The simple project has no isolated runner: do not run uploaded or reviewed code, even when a command is approved.

## Normal review checklist

The `legal-review` skill includes a short checklist. Before concluding, check:

- Scope, product version, jurisdiction, and review date.
- Data collected, processing/storage locations, access, retention, and deletion.
- Access control, encryption, logging, backups, and change-management evidence.
- Official sources and applicable sections.
- Unknown, untested, or excluded areas.
- Questions for counsel and the technical owner.

## Tests and simple evals

No third-party packages are needed for the project checks:

```powershell
python -m unittest discover -s tests -v
```

On systems where Python is named `python3`, use `python3 -m unittest discover -s tests -v`.

The tests only check that basic project configuration, source records, agent files, and eval cases are present and readable. They do not test model quality or legal correctness.

To try the manual eval cases:

1. Give each prompt in `evals/cases.json` to the agent in a fresh conversation.
2. Compare the reply with the expected behavior.
3. Record whether it passed and a short note outside this project; do not put confidential prompts or outputs in the repo.

These are starter examples, not a statistically meaningful evaluation.

## Legal knowledge and source updates

The source list is at `legal_knowledge/metadata/document_registry.json`; certification discovery references are at `legal_knowledge/metadata/certification_sources.json`. Treat each entry as a lead until a reviewer checks the current official text, version, effective date, scope, and rights.

For a current-law question, search the official publisher and open the actual notice or text. If counsel approves a source for local use, add its exact edition and review details to the registry and store any permitted copy in `legal_knowledge/pdfs/`. Keep licensed standards private. This starter has no PDF fetcher, version diff, approval workflow, or automatic update process.

## What is intentionally missing

| Capability | Simple starter | Where the full project handles it | Additional work still needed |
|---|---|---|---|
| Detailed policies and threat model | Short `CLAUDE.md` and basic settings | [Full project policy](<../In-house Legal Counsel Agent/CLAUDE.md>) and [security requirements](<../In-house Legal Counsel Agent/SECURITY_REQUIREMENTS.md>) | Tailor, review, and enforce policies for your environment |
| Source downloading/version history | Official links and manual updates | [Source updater](<../In-house Legal Counsel Agent/scripts/update_documents.py>) and `legal_knowledge/metadata/` | Review source rights/currentness; approve changes with counsel |
| Sandboxed command execution | No sandbox; shell requires confirmation | [Docker runner](<../In-house Legal Counsel Agent/scripts/run_sandbox.py>) and [Compose profile](<../In-house Legal Counsel Agent/sandbox/compose.yaml>) | Verify Docker daemon, image, isolation, limits, and host policy |
| Formal audit sessions and evidence schemas | Prompt-defined scope and report folder | [Audit schemas](<../In-house Legal Counsel Agent/schemas/>) and [full workflow](<../In-house Legal Counsel Agent/README.md>) | Connect storage, approvals, retention, and audit logging |
| MCP/Vault/model integrations | None configured | [Full project README](<../In-house Legal Counsel Agent/README.md>) and [architecture](<../In-house Legal Counsel Agent/SYSTEM_ARCHITECTURE.md>) | Implement and security-review authentication, region, data flows, and operations |
| Automated retrieval/evaluation suite | Three manual cases and a few unit checks | `tests/`, `evals/`, and `schemas/` in the full project | Add runtime integration tests and model/source-specific evaluations |

### Full project reference

The detailed reference project is a sibling directory:

`../In-house Legal Counsel Agent/`

Start with its [README](<../In-house Legal Counsel Agent/README.md>) and [architecture](<../In-house Legal Counsel Agent/SYSTEM_ARCHITECTURE.md>). It contains the fuller requirements, controls, source tooling, Docker runner, audit workflow, and test structure.

**Important:** The full project is a more complete hardening/reference scaffold, not a production-ready deployed service. Its own documentation lists integrations and deployment validation that are still absent. A production rollout needs approved legal content, human/legal review, threat modeling, tested isolation, identity/access controls, retention and incident handling, provider/data-residency approval, monitoring, and operational validation.

## Source categories

The registry covers Indian legislation (IT Act, DPDP Act/Rules, IT Rules, CERT-In directions), security/privacy (SOC 2, ISO 27001/27701), healthcare (HIPAA), and application security (OWASP ASVS/Top 10, NIST). Inclusion does not mean a source applies to a particular product. Verify jurisdiction, dates, contracts, scope, and standards licensing.
