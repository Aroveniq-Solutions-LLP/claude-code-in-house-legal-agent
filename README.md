# In-house Legal Counsel Agent

Local-first Claude Code project scaffold for legal-source-grounded Q&A, compliance planning, and authorized technical reviews. It organizes legal-source records, agent handoffs, audit sessions, tests, and a plugin build path. It is **not** a lawyer, legal opinion, independent auditor, certification body, or compliance guarantee.

> **Current implementation status:** This repository is a local-first Claude Code scaffold, not a deployed legal research or audit service. Its local `legal_sources` stdio MCP provides registry inventory, official URL checks, PDF candidate retrieval, retrieval status, repository staging, and an approval-gated Docker command runner. Claude Code `WebSearch`/`WebFetch` are used for official-source discovery when available; neither web research nor an HTTP/hash check guarantees all amendments were found. The approved legal PDF library is empty; five retrieved PDFs remain unapproved candidates. Activity is recorded in minimal JSONL logs, which are not tamper-evident. No Anthropic model, Managed Agent, Vault client, live database/API integration, cost meter, or production deployment is configured. Use public/de-identified inputs until data flows are approved.

## At a glance

- **Three agents only:** Orchestrator, Technical Review, Information Reconciliation.
- **Three modes:** Q&A, Planning, Full Audit. Direct legal questions do not start a technical audit.
- **Primary sources:** India legislation, SOC 2 / ISO security and privacy standards, HIPAA, OWASP, and NIST references.
- **Legal library:** `legal_knowledge/pdfs/` contains only reviewer-approved sources. `legal_knowledge/staging/` is for hash-named, unapproved download candidates and is Git-ignored. Registry entries remain `pending` until an authorized reviewer approves them.
- **Local MCP:** `scripts/setup_environment.py --configure-mcp` generates a machine-local `.mcp.json` using a platform Python command (`py`, `python`, or `python3`). The file is Git-ignored and the generator preserves other configured MCP servers.
- **Code intake:** Put sanitized repositories in `repositories/incoming/`, or select another local directory. Only a source directory explicitly listed in an `approved` audit manifest may be copied into that audit's sandbox.
- **Activity logs:** Source/MCP operations write minimal JSONL events under `legal_knowledge/metadata/` or the matching audit session's `logs/`; this is not an immutable audit log.
- **Audit evidence:** Each Full Audit gets a unique `audit_sessions/<AUDIT_ID>/` directory and a pending manifest before authorization.
- **Models:** No model IDs or model selection settings have been added. See [Model, region, latency, and cost](#model-region-latency-and-cost).
- **Tests:** Python 3.11+ with `requirements-mcp.txt` installed; run `python -m unittest discover -s tests -v` (or `python3` on Linux/macOS).

## 1. Functional requirements and use cases

The product is intended to help in-house legal, privacy, security, and engineering teams organize evidence and review work. It does not automate legal judgment or assurance.

| Requirement / use case | Typical user and situation | Agent behavior | Expected output |
|---|---|---|---|
| Legal and standards Q&A | Counsel or product owner asks what a specific provision or control says | Orchestrator uses approved, versioned local sources and, for current/latest questions, checks official publisher sources with `WebSearch`/`WebFetch` when available; it does not launch a code audit | Concise answer, exact citation, source check date, effective-date status, assumptions, uncertainty, and counsel escalation if needed |
| Product/design planning | Product/security team shares a sanitized architecture or data flow before launch | Product Description skill structures facts; Orchestrator maps candidate obligations and asks for missing facts | Applicability questions, assumptions, control map, evidence request, and scoped plan |
| Full technical audit | Authorized engineering/security reviewer requests code, schema, API, or infrastructure review | Orchestrator creates an approved scope/manifest; Technical Review collects evidence; Information Reconciliation checks evidence and mappings | Session report with findings, compliant controls supported by evidence, gaps, limitations, and remediation |
| Routine review | Counsel, privacy, or security team performs periodic intake | Use the normal-review checklist and Q&A starter set | Completed checklist with evidence links and disposition; not a legal conclusion by itself |
| Legal-source update | Legal knowledge owner asks whether a law/standard changed | Use official publisher research plus the local MCP's exact registered-URL check/download; compare versions and prepare a change report. Neither mechanism auto-approves or proves completeness. | Staged version, hashes/provenance, changed provisions, effective-date questions, and approval request |
| Certification planning | Organization is deciding how to obtain independent assurance | Explain assessment/certification routes and scope limitations from registered sources | Candidate provider/accreditation route and procurement questions; no certificate or promise of eligibility |

### Source families in scope for assessment

- **India:** Information Technology Act, 2000; Digital Personal Data Protection Act, 2023; DPDP Rules, 2025; applicable IT Rules; CERT-In directions.
- **Security/privacy:** SOC 2 Trust Services Criteria, ISO/IEC 27001, ISO/IEC 27701.
- **Healthcare:** HIPAA Privacy, Security, and Breach Notification Rules.
- **Application security:** OWASP ASVS, OWASP Top 10, and NIST frameworks.

These are candidate source families, not a finding that they apply to every platform. Applicability, versions, commencement, territorial scope, transition periods, contractual adoption, and licensing must be verified for each review. For current/latest questions, the orchestrator must search official publishers and fetch the actual notice/text when Claude Code supplies the tools; otherwise it must explicitly say currentness was not verified. Certification discovery links and distinctions are in `legal_knowledge/metadata/certification_sources.json` (for example: SOC 2 is an independent CPA attestation report, HIPAA has no official HHS-issued certificate, and ISO certification depends on an appropriately accredited certification body and a defined scope).

### Current source retrieval snapshot

On 2026-12-31 at 18:02 UTC, the updater rechecked the registered official PDF URLs; all five configured candidates returned `already_staged` with hashes matching the staged files:

- MeitY DPDP Rules, 2025 and its separately recorded corrigendum.
- CERT-In Directions dated 28 April 2022.
- OWASP ASVS 5.0.0 (the official release page identifies CC BY-SA 4.0).
- NIST Cybersecurity Framework 2.0.

All five are unreviewed candidates under `legal_knowledge/staging/`; none is approved for legal answers or redistribution. Their retrieval timestamps, sizes, and SHA-256 values are in the ignored `legal_knowledge/metadata/download_results.json`. A matching URL/hash only confirms the downloaded bytes match the existing staged candidate; it does not prove that the edition remains the latest or applies to a particular system.

No PDF URL is currently configured for the IT Act, DPDP Act, broad applicable IT Rules, HIPAA eCFR text, or OWASP Top 10 (the official 2025 publication is web-based). SOC 2 and ISO PDFs are not fetched because they are restricted/licensed materials. Use the official links in the registry and licensed copies where required; do not treat these gaps as proof that a requirement does not apply.

## 2. Agent architecture and why it is divided this way

```text
Reviewer
  └─ Orchestrator (Q&A | Planning | Full Audit)
       ├─ Local approved legal knowledge and product context
       ├─ Local legal_sources MCP + Claude Code WebSearch/WebFetch (when available)
       └─ Full Audit only
            ├─ Technical Review (authorized code/API/schema/infrastructure evidence)
            └─ Information Reconciliation (independent source/evidence validation)
                 └─ Human-reviewed report in audit_sessions/<AUDIT_ID>/
```

| Component | Responsibility | Why it exists / current boundary |
|---|---|---|
| Orchestrator — `.claude/agents/orchestrator.md` | Owns the conversation, scope, source use, task decomposition, delegation, reconciliation, and final report | One decision-making layer prevents mode-specific agents from making inconsistent legal decisions. It must not start a technical audit for direct Q&A. |
| Technical Review — `.claude/agents/technical_review.md` | Reviews only authorized repository/API/database-schema/infrastructure evidence; runs only specifically approved commands | Separates implementation observations from legal interpretation. Live API/database/infrastructure MCPs and scanners are not configured here. |
| Information Reconciliation — `.claude/agents/information_reconciliation.md` | Independently validates evidence, legal/control mapping, product claims, false positives, conflicts, and missing evidence | Prevents a technical observation or model conclusion from becoming a legal finding without independent checks. |
| Skills — `.claude/skills/*/SKILL.md` | Reusable procedures for legal knowledge, legal updates, product intake, technical review, and reconciliation | Keep repeated workflows consistent without creating extra agents. Read the relevant skill before specialized work. |
| `CLAUDE.md` and product specs | Project policy, priorities, product goals, architecture, data inventory, security rules, and scope template | Agent prompts are subordinate to runtime permissions, authorized scope, applicable law/contracts, and the project instructions. Specifications are claims to compare with implementation—not unquestionable evidence. |
| `.claude/settings.json`, `.mcp.json`, and `scripts/guard_command.py` | Apply allow/ask/deny permissions and a fail-closed `PreToolUse` host-command allowlist; configure the local source MCP separately | Defense-in-depth, not an OS sandbox. The approved audit command runs in the separate Docker container. |
| `.githooks/` and `scripts/repository_safety.py` | Statically check staged/committed paths, credential patterns, JSON, and Python syntax; record post-commit status locally | Hooks never execute reviewed code. Post-commit is advisory and cannot undo a commit. |
| `schemas/*.schema.json` | Define typed JSON contracts for manifests, handoffs, and findings | Reduce ambiguity between subagents and make review outputs testable. Validate before using records in an audit or report. |
| `legal_knowledge/` | Holds source registry, version history, update log, certification references, and licensed local PDFs when approved | Traceability, version pinning, rights tracking, and citation grounding. PDFs are excluded from plugin packaging by design. |
| `audit_sessions/<AUDIT_ID>/` | Holds that audit’s manifest, plan, staged read-only code snapshot, technical review, reconciliation, report, and logs | Isolates scope/evidence, preserves provenance, and avoids overwriting previous audit results. Commands run in a disposable no-network container. |
| `tests/` and `evals/` | Deterministic engineering tests plus model behavior cases | Tests catch regressions without model cost; model evaluations are separate and must record model/prompt/source versions, latency, and cost. An eval runner is not configured. |
| HashiCorp Vault paths in the specs | Intended location for credentials and short-lived tokens | Paths are documented only; no Vault client or secret injection is implemented. Never replace this with committed `.env` values. |

### Finding classifications

Every final finding uses exactly one classification from `CLAUDE.md`:

- `CONFIRMED_FAILURE` — evidence supports a specific failure against an applicable requirement.
- `POTENTIAL_FAILURE` — evidence indicates a plausible issue, but verification or applicability is incomplete.
- `MISSING_EVIDENCE` — required evidence was unavailable; this is not automatically proof of violation or compliance.
- `COMPLIANT_WITH_EVIDENCE` — affirmative evidence supports the specific control; absence of a defect is insufficient.
- `NOT_APPLICABLE` — documented facts and rationale support non-applicability.
- `REVIEW_BLOCKED` — authorization, source, tool, or other prerequisite prevented review.

Reconciliation state (`validated`, `needs_counsel`, `rejected`, `duplicate`) is a separate field and never replaces the classification.

## 3. Agent Development Lifecycle (ADLC)

Use the following lifecycle to move from functional requirements to an approved, maintained agent. A phase does not grant authorization for the next one.

### Phase 1 — Define use cases and acceptance criteria

1. Select the use case: legal Q&A, product planning, Full Audit, routine review, or source update.
2. Identify the users, jurisdictions, product roles, data categories, output consumers, and human approvers.
3. Decide what counts as an acceptable citation, finding, coverage statement, and handoff.
4. Record non-functional targets: local processing preference, under 2–3 second routine chat target, 3–4 minute bounded analysis target, USD 5 initial per-run budget ceiling, and the fail-closed reliability floor.
5. Keep targets distinct from guarantees. The current scaffold does not enforce latency, provider spend, or token ceilings.

### Phase 2 — Establish legal and product scope

1. Start from `COMPLIANCE_SCOPE.md` and relevant product specifications.
2. Identify the exact entities, product version, geography, roles, data flows, contracts, review dates, and exclusions.
3. Decide which requirements are binding law, subordinate rules/directions, contract terms, adopted standards, or recommendations.
4. Ask counsel to resolve unclear applicability or legal interpretation.
5. Do not silently rewrite approved product requirements; record proposed changes and request approval.

### Phase 3 — Curate legal knowledge

1. Populate `legal_knowledge/metadata/document_registry.json` with official publisher links and exact document identity.
2. Check the official publisher page/notices for the current edition and changes. In Claude Code, use built-in `WebSearch` scoped to official publishers and `WebFetch` for the actual notice/text when available. Disclose when this check was not possible; a search snippet is not authoritative.
3. If the exact official PDF URL is registered and rights permit retrieval, use MCP `refresh_pdf_candidates` or run `python scripts/update_documents.py --download --source <document-id>`. The script saves a candidate into `legal_knowledge/staging/`, checks that the HTTPS host is in both the code allowlist and that document's registry entry, validates content type/PDF markers/size, computes SHA-256, and writes the latest retrieval summary to ignored `legal_knowledge/metadata/download_results.json`. It does not replace or promote approved files.
4. Verify the document identity, edition, integrity/hash, publication and effective dates, amendments, corrigenda, transitional provisions, scope, and rights. A successful download is not evidence that the file is current or legally applicable.
5. Compare old/new versions and prepare the change report. A search snippet, HTTP header, or model response is not proof of a legal change.
6. Obtain human reviewer/counsel approval before copying an approved version under `legal_knowledge/pdfs/` and updating the registry, `version_history.json`, and `update_log.md`. Keep approved prior versions and audit history.
7. Run retrieval/citation tests; only then may a source be treated as approved for answers.

### Phase 4 — Capture product context and plan controls

1. Use the Product Description skill to capture architecture, services/APIs, users/permissions, data categories, processing, storage/sharing, retention/deletion, dependencies, regions, and security controls.
2. Label facts as provided, verified, assumption, or unknown and cite evidence/date.
3. Compare claims in documentation with authorized code, schemas, and configuration. Do not request real customer records or secrets.
4. Map only applicable, versioned requirements to controls and identify evidence owners.
5. Generate a prioritized plan, list of unknowns, and proposed test strategy.

### Phase 5 — Authorize an isolated audit session

1. Agree on a unique `AUDIT_ID` and initialize the session (see [Full Audit instructions](#full-audit-workflow)).
2. Complete `audit_sessions/<AUDIT_ID>/manifest.json` to the schema in `schemas/audit-manifest.schema.json`: scope, product/review period, authorized paths/resources, frameworks and versions, tools/commands, network destinations, evidence format, deadline, budget, sandbox, and approver.
3. Keep the status `pending_scope_approval` until the accountable reviewer approves it. The generated manifest is a template, not authorization.
4. Add the exact canonical source directory to `authorized_paths` and obtain approval before staging it (see [Upload and stage a repository](#upload-and-stage-a-repository)). The staging tool copies an inventory into the audit session; it does not execute code.
5. Mount only authorized sources read-only in a disposable, unprivileged sandbox. Keep separate restricted output storage. Do not mount home folders, SSH keys, Docker sockets, credentials, or production secrets.
6. Inspect any proposed test/scanner command and add the exact command to the approved manifest. Execute it only through the confirmation-gated `run_sandbox_command` MCP; the manifest, MCP confirmation, and container checks are independent controls.

### Phase 6 — Execute technical review

1. The Technical Review Agent reads only the approved snapshot at `audit_sessions/<AUDIT_ID>/sandbox/input/repository` and other authorized evidence; it must not continue reading the original upload path.
2. Inspect untrusted scripts and dependencies before any approved execution. Do not run setup, migrations, deployment, or arbitrary repository code automatically.
3. Use only tests/scanners and MCPs named in the approved manifest and available in the sandbox. This scaffold has no live database/API/cloud access and installs no scanners.
4. Save candidate records as a JSON array in `technical_review.json`, conforming to `schemas/finding.schema.json`. Record exact excerpts/locations, validation performed, coverage, excluded paths, limitations, and candidate classification.
5. A test pass or absence of findings is not a compliance conclusion.

### Phase 7 — Reconcile and validate

1. The Information Reconciliation Agent independently checks the evidence and exact approved source edition.
2. Validate every legal citation, control mapping, effective date, product assumption, severity, and evidence excerpt.
3. Detect unsupported claims, duplicates, contradictions, false positives, missing evidence, and scope gaps.
4. Use the six canonical classifications and a separate reconciliation state. Preserve disagreements and route legal interpretation to counsel.
5. Save the reconciled JSON array to `reconciliation.json`; use `schemas/finding.schema.json`.

### Phase 8 — Report and obtain human sign-off

The readable `report.md` in the audit session should include:

1. Executive summary, purpose, scope, limitations, and methodology.
2. Applicable frameworks and exact approved legal provisions/editions.
3. Product/architecture context and reviewed components.
4. Confirmed and potential failures, missing evidence, and controls compliant with evidence.
5. Severity/risk rationale, affected component, remediation, owner, and retest criteria.
6. Unresolved questions, disagreements, excluded paths, and source references.
7. Coverage, elapsed time, cost/token data if available, reviewer, and disposition.

Counsel approves legal interpretation; security/privacy and system owners approve technical risk and remediation. State that this is an AI-assisted assessment—not official certification or an independent legal opinion. Never delete or overwrite a prior audit session. Export only approved, sanitized reports to root `reports/`.

### Phase 9 — Evaluate, release, and maintain

1. Run unit, functional, integration, retrieval, and end-to-end tests.
2. Evaluate model cases in `evals/cases/` against expected behavior, including refusal to invent citations, prompt-injection handling, conflicts, and unrelated prompts.
3. Record exact agent/skill versions, prompt hashes, model ID/region, source versions, inputs, outputs, latency, and cost for any model evaluation. Do not use real confidential evidence in evals.
4. Review security permissions, MCP data flows, source licensing, plugin behavior, failure handling, and accessibility before release.
5. Version and date agent/prompt/spec changes; rerun tests/evals and retain release notes. Do not auto-update models or legal sources.

### Phase 10 — Operate and respond to failures

- Stop on missing authority, invalid path, failed security check, unknown provider price, budget overrun, authorization failure, or deadline; report `REVIEW_BLOCKED` or partial coverage as appropriate.
- Retry only transient, read-only service failures with a small bounded retry count and backoff (for example, provider overload/5xx where supported). Do not retry side effects. Treat authentication, permission, invalid-request, and not-found failures as terminal until corrected; provider status semantics vary.
- Preserve minimal non-sensitive diagnostics. Never turn a network/tool failure into a pass or an unchanged/current-source claim.
- Successful source/MCP operations write minimal timestamped JSONL events under the central metadata folder or the matching audit session's `logs/`. Events exclude prompts and source contents. These ordinary local files are not immutable or tamper-evident; failed operations are not guaranteed to be recorded.
- Follow the organization's incident process for credential exposure or data egress; revoke affected credentials through Vault.

## 4. Step-by-step: implement and run in Claude Code

### Prerequisites

- Windows with VS Code and Claude Code installed/authenticated; use the installed version’s documented plugin support.
- Python 3.11+ installed; `python` must resolve to it on Claude Code's `PATH` for the PreToolUse hook. The setup helper does not store a machine-specific interpreter path.
- Git available if you want to install the local pre-commit/post-commit hooks.
- Git Bash or WSL for the provided `.sh` helpers. They are Bash scripts; PowerShell does not execute them directly.
- Docker Compose v2 with Docker Desktop (Windows/macOS) or Docker Engine (Linux) to run audit commands.
- A reviewer-approved local directory for licensed source documents and restricted audit artifacts.
- Before real audit data, a security-approved sandbox, retention policy, and data-flow decision for any hosted model/MCP.

### A. Open and verify this project

Open a terminal rooted at this project folder and check Python:

```powershell
python --version
```

Use `py -3 --version` if you use the Windows Python launcher, or `python3 --version` on Linux/macOS. If the command is missing or resolves to an OS app-store alias, install Python 3.11+ and put its command on `PATH` using your organization's approved method. Review `.gitignore` and confirm no secrets, licensed PDFs, real audit artifacts, or confidential repository exports will be committed.

### B. Install and start the local source MCP

Run the setup helper with a Python 3.11+ interpreter. It checks the Python/MCP/Docker state, installs only the pinned MCP SDK to that Python user's site packages when requested, and writes the local MCP configuration for the current platform. The project hook itself invokes `python`, so that command must resolve on Claude Code's `PATH` even if setup was run with `py -3` or `python3`. The helper does **not** install Python or Docker, create a workspace `.venv`, or change system PATH. No `.env.example` is needed: the project has no application secrets or user-defined environment variables.

```powershell
python scripts/setup_environment.py --install-mcp --configure-mcp
python -m unittest discover -s tests -v
claude
```

If this is a Git checkout and you want the local commit checks, install them with `python scripts/install_git_hooks.py` (or `py -3 scripts/install_git_hooks.py` / `python3 scripts/install_git_hooks.py`). The installer refuses to overwrite a different local `core.hooksPath`; it does not initialize a Git repository. The pre-commit hook rejects restricted data paths, high-confidence credential patterns, invalid JSON/Python, binary files, and files over 4 MiB. The post-commit hook repeats static checks and records paths/status in `.git/legal-agent-hook-audit.jsonl`. It cannot block or undo the commit. If the hook reports a finding, stop release/push and review the commit.

On Windows with the Python launcher, use `py -3 scripts/setup_environment.py --install-mcp --configure-mcp` and `py -3 -m unittest discover -s tests -v`. On Linux/macOS, use `python3` for those commands. The generated config selects the matching command form (`py -3.<version>`, `python`, or `python3`); make sure that command resolves to the Python installation with the MCP SDK. Restart Claude Code after generating the file.

The helper cannot install Python or Docker itself; install Python 3.11+ and Docker Desktop/Engine using your organization's approved method. Docker is optional for Q&A and source tools, but required for `run_sandbox_command`. When Docker Desktop/Engine is running, prepare the image with `python scripts/setup_environment.py --pull-sandbox-image` (or `python3 scripts/setup_environment.py --pull-sandbox-image`). The script checks the daemon first and never attempts a pull without this explicit flag. Review any package-manager or image download before approving it.

The local `legal_sources` MCP itself runs as a Python process with your user permissions; Claude Code's built-in Bash sandbox does not contain MCP servers. The MCP stages files only under the approved audit session and launches audit commands in a separate Docker container. Confirm the MCP appears in Claude Code's status before relying on it. Its network/write/execute tools require confirmation. This local server is not reachable by a hosted Managed Agent.

### C. Platform and sandbox behavior

- `scripts/setup_environment.py` creates a host-appropriate `.mcp.json` using a Python command name; before writing it, the helper verifies that the selected command is runnable and exposes the pinned SDK (and rejects the Windows Store execution alias). It works on Windows, macOS, and Linux when the selected Python command and SDK are on the launching process's `PATH`. The generated file is ignored by Git and can be regenerated on another platform. Docker Compose v2 runs the audit container on Windows, macOS, and Linux when Docker Desktop/Engine is installed and running.
- Claude Code's built-in Bash sandbox is supported on macOS, Linux, and WSL2. It is not supported by native Windows Claude Code; use WSL2 or the Docker audit runner. The Bash sandbox does not isolate MCP servers or built-in Read/Edit/Write tools.
- The project `PreToolUse` hook denies Bash/PowerShell commands outside the exact host setup allowlist. Run uploaded repository code only through the confirmation-gated `run_sandbox_command` MCP tool, which executes the exact command approved in the audit manifest. The Claude hook is not an OS sandbox, and the Git hooks perform static checks only.
- The Compose container runs as non-root with no network, read-only source, writable `sandbox/output`, CPU/memory/process limits, and a four-minute host timeout. It creates a disposable Python venv under container `/tmp`; nothing is created in the project or host filesystem for that venv. Container output is capped and treated as untrusted. Docker still shares the host kernel, so this is not a VM.
- The runner uses `--pull never`. Pre-pull the image or arrange a security-reviewed local image before the audit. Dependencies are not installed from untrusted repository manifests. If the test suite needs extra packages/tools, use a separately reviewed image already containing them.

Claude Code's built-in `WebSearch`/`WebFetch` are separate from the MCP. Use them for official-source discovery and current-law questions when the selected runtime exposes them. Do not treat URL checks or the registered-PDF updater as a legal-change detector. If official browsing is unavailable, state that currentness was not verified.

### D. Load the agents and skills

For day-to-day project-local development, Claude Code loads the project `.claude/` settings, agents, and skills when started in this directory. To test the static plugin bundle (top-level `agents/`, `skills/`, and hook layout), build and launch it:

```powershell
python scripts/package_plugin.py
Set-Location '.\dist\in-house-legal-counsel-agent'
claude --plugin-dir .
```

Use `--plugin-dir` only if supported by the installed Claude Code version. The packager refuses to overwrite an existing output. It includes static agent/skill files, schemas, specs, checklists, and source index, and deliberately does **not** include legal PDFs, project settings, or a runnable MCP server. The local MCP is configured by the original project's `.mcp.json`; installing only the static bundle does not provide MCP staging/update tools. Test the generated bundle with the installed Claude Code version before sharing.

Check Claude Code’s available agent/skill listing or autocomplete. The skill names are `environment-setup`, `legal-knowledge`, `legal-document-updater`, `product-description`, `technical-compliance-review`, and `information-reconciliation`. Use `/environment-setup` to check or configure local prerequisites, or ask the Orchestrator to follow that skill before the first workflow needing the MCP or Docker runner. Other skills can be invoked directly if exposed by that Claude Code version. For a Full Audit, invoke the Orchestrator and name the approved audit ID; do not ask a specialist to expand scope.

### E. Ask a grounded legal question

Example:

> Use `legal-knowledge`. For the supplied jurisdiction and review date, explain the verified source text relevant to this question. Cite only an approved local source by ID, version, provision/page, and effective date. If the registry has no approved copy or applicability is uncertain, say so and list what counsel must verify. Do not perform a code audit.

Currently the registry records are pending and there are no approved PDFs, so the agent must not answer substantive questions as if it had verified local authority. For current-law questions it must use official web sources when available and label any remaining uncertainty; otherwise it should report that currency could not be verified and point to the official publisher lead for counsel review.

### F. Request product planning

Provide a sanitized architecture/data-flow description and ask the Orchestrator to use `product-description` and `COMPLIANCE_SCOPE.md`. Ask for facts separated into verified/provided/assumption/unknown, candidate obligations separated from binding requirements, and a prioritized evidence request. Do not provide production data, credentials, or unredacted logs.

### G. Start a Full Audit

Run this in Git Bash or WSL from the project:

```bash
bash ".claude/skills/technical-compliance-review/scripts/setup_audit.sh" "AUDIT-2026-001"
```

The script validates the ID, refuses an existing session, creates a private directory, initializes `manifest.json` with `pending_scope_approval`, and creates empty evidence/report files. It does **not** authorize access or execute code.

1. Open `audit_sessions/AUDIT-2026-001/manifest.json`.
2. Fill the manifest according to `schemas/audit-manifest.schema.json`; document exact paths/resources, framework versions, allowed tools/commands, network permissions, sandbox, evidence format, budget, deadline, and approver.
3. Obtain explicit owner/security approval and only then change the manifest state to approved. Leave `production_access` false unless separately authorized.
4. Use the `get_code_upload_location` MCP tool to identify the ignored `repositories/incoming/` drop-folder, then put a sanitized repository subdirectory there (or use another selected local path). Keep secrets, customer data, build output, and licensed documents out. The script skips common secret names and binaries, but it is not a secret scanner or a guarantee that files are safe.
5. Add the source directory's exact canonical absolute path to the approved manifest's `authorized_paths`, and add `{ "tool": "stage_repository", "command": null, "justification": "Copy the approved repository snapshot" }` to `permitted_tools_and_commands`. After approval, call `stage_repository_snapshot`. The tool checks both approvals and the exact path, copies bounded source/text files to `sandbox/input/repository`, excludes common secrets/artifacts, makes copied files read-only, writes `staging_manifest.json`, and never executes repository code. Create a new audit ID for a different source snapshot.
6. Review the staging manifest and source list. Add each exact approved test command as `{ "tool": "run_sandbox_command", "command": "python -m unittest -v", "justification": "Run the reviewed unit suite" }` to `permitted_tools_and_commands`. Counsel/security must approve the command and dependency strategy; the command may not use shell operators or inline shell interpreters.
7. Ask the Orchestrator to execute Full Audit **using only** this session and its manifest. It should call `run_sandbox_command` for the exact approved command, then delegate `technical_review`, then `information_reconciliation`.
8. Review command output and `technical_review.json`, `reconciliation.json`, and `report.md` inside the session. Validate source/version and schema conformance. Have counsel/security review before distribution.

The MCP runner invokes `docker compose run --pull never` with the audit session's copied Compose file. It will not download an image or dependencies. The Compose service mounts the repository read-only, disables container networking, writes only to `sandbox/output`, applies resource limits, creates an ephemeral venv in container `/tmp`, and overrides the idle default command with the approved argv. The host-side Docker daemon remains a privileged dependency; approve its use and keep it inaccessible to untrusted repository code. The container shares the host kernel and is not a VM.

Project permission rules do not make a host shell an execution sandbox. The runner is invoked through the confirmation-gated MCP, not by running uploaded code from Claude's shell. Do not approve unsandboxed command retries.

### H. Update a legal/standards source

1. Ask for the `legal-document-updater` skill and identify the source ID and official publisher. First search the official publisher and fetch its current edition, errata, amendments, and effective dates with `WebSearch`/`WebFetch` when available. If unavailable, do not claim a currentness check.
2. The registered downloader is available for exact PDF URLs. From the project root, explicitly authorize retrieval and optionally select one source:

   ```powershell
   python scripts/update_documents.py --download --source india-dpdp-rules-2025
   ```

   To retrieve all configured candidate PDFs, omit `--source <ID>`. The script fetches only exact HTTPS hosts approved both in its code allowlist and the document record, refuses redirects to unlisted hosts, caps responses at 25 MiB, checks PDF media type/magic/EOF markers, computes SHA-256, and stores content-addressed candidates in `legal_knowledge/staging/<source-id>/`. Re-running it reuses an identical staged file and does not overwrite different content. Restricted and web-only entries are skipped with their acquisition status.
3. Inspect `legal_knowledge/metadata/download_results.json` and each staged candidate. This is retrieval evidence only: verify source identity, edition, rights, legal status, amendments/corrigenda, applicability, and prior-version differences. The downloader does not discover changed publisher URLs, interpret legal changes, or mark a source approved.
4. If only checking URL availability is needed, the separate checker supports a metadata-only explicit request:

   ```powershell
   python scripts/check_sources.py --check
   ```

   This sends HTTPS HEAD requests only to official publisher domains in the registry; `--write` additionally saves response metadata. It does not search for amendments, retrieve PDFs, compare legal text, or determine whether the law changed.
5. The legal update skill documents verification, comparison, reporting, and counsel approval. Only after approval should an authorized owner copy the versioned PDF into `legal_knowledge/pdfs/` and update its hash, registry, history, and update log. Preserve prior sources and audit records. Restricted SOC 2 and ISO criteria are never fetched by the bundled downloader; use authorized licensed copies only.

### I. Use checklists and certification references

- Routine intake: `checklists/QUESTIONS_AND_ANSWERS.md`.
- Periodic platform review: `checklists/NORMAL_REVIEW.md`.
- Certification/assurance discovery: `legal_knowledge/metadata/certification_sources.json`.

Use these as review aids. SOC 2 is an attestation report, ISO certification is scoped and issued by a certification body, HIPAA has no official HHS-issued certificate, and OWASP/NIST references are not themselves compliance certificates. Verify the current issuer, accreditation, scope, and terms independently.

## 5. Model, region, latency, and cost

**No Claude models were added to `.claude/settings.json` or to individual agent frontmatter.** The settings file contains tool permissions; `.claude-plugin/plugin.json` contains plugin metadata. Neither selects a model. No Anthropic API key, model ID, API endpoint, Claude Agent SDK, or Claude Managed Agent is configured.

When implementing model access:

1. Choose a provider integration and pin its approved model ID/version in runtime deployment configuration—not by guessing a model in the agent prompt.
2. Select the model through the Claude Code model selector or provider-supported deployment configuration for the installed version. Verify the selected model and region at runtime.
3. The requested US-region Claude Managed Agents and AP-region Claude models are distinct hosted options. Their regions conflict with a strict local-only processing goal and may conflict with data commitments. Obtain legal/security/data-owner approval and choose a single documented data path before using confidential or regulated evidence.
4. A local Claude Code/plugin process does **not** mean model inference is local. Until approval, use public/de-identified content and do not configure hosted inference.
5. Treat under 2–3 second routine chat and 3–4 minute bounded analysis as targets only. Record measured latency and coverage.
6. Enforce the requested USD 5 per-run budget with provider-specific price tables, token estimates, per-call ceilings, and stop conditions before enabling API calls. **No budget meter is implemented in this scaffold.** If the price/model/token data is missing, disable hosted calls for that run.
7. Optimize by using local retrieval and the smallest adequate approved model; use a larger model only for bounded synthesis. Do not silently substitute model versions. Do not cache confidential prompts/evidence.

## 6. Security, data, and operational boundaries

### Data and secrets

- Treat source code, schemas, logs, prompts, and audit evidence as confidential. Redact and minimize.
- Store credentials in HashiCorp Vault using short-lived, least-privilege identities. Documented logical paths include `secret/legal-agent/anthropic`, `secret/legal-agent/web-search`, `secret/audit-agent/{aws,database,monitoring}`, and `secret/infrastructure/{staging,production}`.
- Vault paths are examples only; there is no Vault integration. Never commit secrets, place them in prompts/CLI arguments/logs, or treat `.env` ignore rules as a secret manager.
- No production credentials or live database connections are configured. Default database work is sanitized schemas/mocks, read-only.
- Place sanitized repository copies under `repositories/incoming/` or select a specific local folder. The staging tool requires the exact canonical path in an approved audit manifest, then copies a bounded inventory into `audit_sessions/<AUDIT_ID>/sandbox/input/repository`. It is not a scanner and does not guarantee every secret or sensitive file is filtered.

### Sandbox and tools

- Run untrusted repository code only in an authorized disposable sandbox/VM/container using non-root identity, read-only mounts, no network by default, resource limits, and no persistent credentials.
- `.claude/settings.json` permissions and `PreToolUse` hook are guardrails, not a sandbox boundary. The hook requires a working `python` command on `PATH` and fails closed if it cannot start. OS, MCP server, and provider permissions must independently enforce scope.
- The project has one local `legal_sources` stdio MCP. It can list registry records, check exact registered URLs, retrieve registered PDFs as candidates, read the latest retrieval summary, report the upload folder, and stage a manifest-authorized local source snapshot. It is not a general filesystem/shell/database MCP or a web search service; it inherits the local user's permissions. Network and staging tools require confirmation.
- `WebSearch`/`WebFetch` are Claude Code built-in tools, not this project's MCP. They are used for official current-source checks when available; do not send confidential inputs in queries.
- The Compose profile is a defense-in-depth container, not a VM: Docker shares the host kernel, its default image tag is mutable, and runtime availability may vary. Pre-pull and security-review the image, and validate Docker before executing untrusted code.
- The helper `setup_tunnel.sh` is intentionally disabled. No private infrastructure tunnel is created by the project.
- Minimal successful source/MCP operation outcomes are logged in ordinary JSONL files under metadata or the audit ID; no raw prompts or content are logged. Protect logs using OS permissions and use an approved immutable backend for production evidence.

### Current scripts and what they do

| Script | Purpose | Important limit |
|---|---|---|
| `.claude/skills/technical-compliance-review/scripts/setup_audit.sh` | Creates a unique audit-session skeleton and pending manifest | Does not authorize the audit, fetch code, or set credentials |
| `inspect_repository.sh` | Lists Git status and tracked paths | Inventory only; not a code/security assessment |
| `collect_logs.sh` | Copies explicitly selected operator-attested sanitized files | Do not use with raw production logs; no automatic redaction |
| `run_tests.sh` | Fails closed and directs users to the sandbox MCP runner | Does not run repository code on the host |
| `setup_tunnel.sh` | Fails closed | Tunnel functionality is intentionally absent |
| `scripts/check_sources.py` | Checks allowlisted source URL HTTP metadata with explicit opt-in | No web search, legal change detection, or PDF downloads |
| `scripts/setup_environment.py` | Checks Python/MCP/Docker readiness; optionally installs the pinned user-level MCP SDK, configures `.mcp.json`, or pulls the sandbox image | Does not install Python or Docker system-wide; image pull requires an explicit flag and available daemon |
| `scripts/update_documents.py` | Retrieves exact registered official PDF URLs into content-addressed staging with explicit opt-in | No amendment discovery, legal comparison, rights clearance, or approval; never overwrites approved sources |
| `scripts/legal_sources_mcp.py` | Local stdio MCP for registry, URL checks, PDF candidates, retrieval results, upload location, repository staging, and sandbox command execution | Requires the pinned MCP package in user Python; host process has user permissions; confirmations and approved manifest required |
| `scripts/stage_repository.py` | Copies one exact manifest-authorized local tree into an audit sandbox and records hashes/exclusions | Never executes code; common secret filters are not a secret scanner; has file/count/size bounds |
| `scripts/operation_log.py` | Writes minimal JSONL operation events centrally or per audit | Ordinary append-mode logs, not tamper-evident; successful operations only are guaranteed |
| `sandbox/compose.yaml` | Defines a no-network, read-only-source Docker execution container with resource limits | Not a VM; mutable image tag and Docker runtime need security approval/validation |
| `scripts/guard_command.py` | Enforces the exact host-command allowlist for project and packaged-plugin `PreToolUse` hooks | Not an OS sandbox; hook requires Python on `PATH` |
| `scripts/install_git_hooks.py` | Sets local `core.hooksPath` to `.githooks` without replacing an existing custom path | Requires an existing Git checkout; does not initialize one |
| `scripts/repository_safety.py` | Scans Git index/commit blobs for restricted paths, likely secrets, invalid JSON, and Python syntax errors | Static checks only; no reviewed code executes; heuristic scanning is not a guarantee |
| `scripts/package_plugin.py` | Packages plugin files without legal PDFs | Refuses to overwrite output; test the resulting plugin before distribution |

## 7. Repository map

```text
.
├── README.md                         # This full project guide
├── CLAUDE.md                         # Agent policy and instruction priority
├── PRODUCT_REQUIREMENTS.md           # Goals, functions, targets, exclusions
├── SYSTEM_ARCHITECTURE.md            # Trust boundaries, handoffs, update flow
├── DATA_INVENTORY.md                 # Data classes, locations, egress, retention
├── SECURITY_REQUIREMENTS.md          # Threats, sandbox, approvals, incident handling
├── COMPLIANCE_SCOPE.md               # Applicability and per-audit manifest checklist
├── LICENSE                           # Current IP/license notice
├── .gitignore                        # Excludes secrets, PDFs, sessions, reports, eval output
├── .claude/
│   ├── settings.json                 # Permissions plus PreToolUse hook
│   ├── agents/                       # Exactly the three agent roles
│   └── skills/                       # Procedures; technical review includes Bash helpers
├── .mcp.json                         # Generated per-machine MCP configuration (Git-ignored)
├── .claude-plugin/plugin.json        # Plugin name/version/license metadata; no model setting
├── requirements-mcp.txt              # Pinned MCP SDK dependency
├── legal_knowledge/
│   ├── pdfs/{india,international,application_security}/
│   ├── staging/                      # Local unapproved download candidates; Git-ignored
│   └── metadata/                     # Registry, versions, update log, certification sources
├── schemas/                          # Audit manifest, agent handoff, finding JSON schemas
├── checklists/                       # Normal review checklist and Q&A starter set
├── .githooks/                        # Static pre-commit and advisory post-commit hooks
├── scripts/                          # Setup, MCP, repository safety, Git hook install, staging, updater, runner
├── tests/
│   ├── unit/                         # JSON/frontmatter/guard/packaging checks
│   ├── functional/                   # Agent, skill, certification, scope contracts
│   ├── integration/                  # Source registry and allowlist checks
│   ├── retrieval/                    # Source approval/grounding checks
│   └── e2e/                          # Report/session path checks
├── evals/cases/                      # Model behavior evaluation cases (runner not configured)
├── evals/results/                    # Ignored evaluation outputs
├── repositories/incoming/             # Sanitized code drop-folder; contents ignored by Git
├── sandbox/compose.yaml               # Unprivileged no-network command-runner template
├── database_schemas/                 # Sanitized schemas/mocks; ignored
├── audit_sessions/                   # Per-audit restricted evidence; ignored
└── reports/                          # Approved sanitized report exports; ignored
```

## 8. Testing, release, and ownership

Run the deterministic suite from a trusted maintainer shell:

```powershell
python -m unittest discover -s tests -v
```

The Claude `PreToolUse` hook intentionally blocks running this suite from Claude's host shell. For an audit of uploaded code, run only the exact manifest-approved test command through `run_sandbox_command`; do not use this maintainer test command as a substitute for isolation.

The suite checks agent/skill contracts, approved-source state, download host/redirect and PDF validation, safe content-addressed staging, manifest-gated sandbox command validation, repository safety-hook rules, JSON parse/contract expectations, command-hook policy, package layout, and audit/report conventions. It does not prove legal correctness, full JSON Schema conformance with an external validator, container escape resistance, Claude plugin runtime compatibility, model quality, or certification readiness.

Model eval cases live under `evals/cases/` and cover legal citation discipline, technical triage, reconciliation conflicts, and unrelated prompts. A real eval harness should compare with/without plugin behavior and capture model ID/version, region, prompt/source versions, expected/prohibited behavior, latency, tokens, cost, and redacted results. `evals/results/` is gitignored.

Before release, require: passing deterministic tests; plugin load test against the target Claude Code version; model/source version pinning; legal-source and licensing review; security/MCP/data-flow approval; command allowlist and sandbox validation; cost/latency measurement; incident/retention plan; and human legal/security sign-off.

The current `LICENSE` is All Rights Reserved. It does not grant an accelerator, contributor, redistribution, or derivative-work license. Obtain written IP and contribution terms before accepting external contributions or distributing the plugin. Third-party statutes, standards, documents, and trademarks retain their owners' rights; this repository does not grant rights to reproduce them.
