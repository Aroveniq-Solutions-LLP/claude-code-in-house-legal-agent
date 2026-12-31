# System architecture

## Deployment and trust boundaries

The initial deliverable is a local Claude Code plugin scaffold: prompts, skills, settings, scripts, metadata, and tests. Local execution is not equivalent to fully local inference. Anthropic Claude Managed Agents in a US region and Claude models via an APAC region are separate hosted deployment options; neither is enabled by these files. Choose one only after provider availability, regional processing, retention, contractual terms, and the legal basis for the data have been approved. Do not route the same workload through both regions implicitly.

Project-local Claude `PreToolUse` hooks apply a fail-closed host-command allowlist. Per-checkout Git hooks scan staged and committed content statically; they do not execute the reviewed code. They are client-side guardrails only, must be installed with `scripts/install_git_hooks.py`, and do not replace protected CI. The post-commit hook is advisory and cannot prevent a commit that already completed.

**Residency conflict:** The US-managed-agent requirement and APAC model requirement conflict with strict local processing and may conflict with India data handling or customer commitments. Until resolved, use only public/de-identified inputs and local tools. Never send sensitive or regulated data to a model or MCP server without a documented approval and data-flow assessment.

```text
User / reviewer
  -> local Claude Code plugin (permissions, hooks, bounded skills)
     -> legal-knowledge retrieval (`legal_knowledge/pdfs/` + registry)
     -> local `legal_sources` stdio MCP (registered URL checks, PDF candidates, scoped code staging)
     -> Claude Code built-in WebSearch/WebFetch for official current-source discovery (when available)
     -> audit orchestrator
        -> Technical Review Agent (read-only repo/schema evidence)
        -> Information Reconciliation Agent (evidence and mapping validation)
     -> audit artifacts in `audit_sessions/<AUDIT_ID>/`
     -> optional reviewer-approved sanitized export in `reports/`

Optional, separately approved:
local plugin -> provider/model endpoint -> hosted inference (region + retention controls)
local source monitor -> official publisher URLs (metadata-only checks)
```

## Agent handoffs

- **Orchestrator:** Q&A, Planning, and Full Audit are modes of this one agent. Do not start a technical audit for direct legal Q&A. A Full Audit reads the product specs, defines scope, makes a unique audit ID and manifest, delegates technical review, reconciles, and reports.
- **Technical Review Agent:** inspect only authorized repository/API/schema/infrastructure evidence; run only manifest-authorized tests/scanners in the approved sandbox; return exact evidence, validation results, limitations, and candidate mappings. Do not execute arbitrary repository scripts or access live systems without explicit authorization.
- **Information Reconciliation Agent:** independently verify each candidate against the cited source edition, approved product requirements, and evidence; detect missing, contradictory, stale, duplicate, or unsupported claims. Use the exact final classifications in `CLAUDE.md`; do not infer `COMPLIANT_WITH_EVIDENCE` from absence of a defect.

Subagents receive only the minimum scoped context and no secrets. Handoff payload: audit ID, approved manifest/scope, product requirements/context, source IDs/versions, budget/time remaining, allowed paths and tools, evidence references, and expected structured output. Skills or plans never expand the manifest's permissions.

## Knowledge and update pipeline

1. Maintain official publisher pages and exact downloadable PDF URLs in `legal_knowledge/metadata/document_registry.json`. Mark licensed/restricted or web-only sources as non-downloadable.
2. Discover amendments/releases by using Claude Code `WebSearch` scoped to official publishers and `WebFetch` on the authoritative notice/text for currentness questions, when available. Do not include private user data in searches. If web tools are unavailable, mark currentness unverified. `scripts/check_sources.py` and the MCP's URL check only report HTTP metadata; they do not detect legal changes.
3. For registered PDF URLs, explicitly call local MCP `refresh_pdf_candidates` or run `python scripts/update_documents.py --download [--source <ID>]`. The downloader requires the exact HTTPS host to appear in both a code-level allowlist and the per-document registry, bounds response size, validates PDF markers, hashes the bytes, and saves content-addressed candidates to ignored `legal_knowledge/staging/`. It records the last retrieval result in ignored `legal_knowledge/metadata/download_results.json`. It does not update the registry or approved library.
4. Verify source identity, edition, publication/effective dates, errata, rights, and applicability. Compare the candidate with the approved version and prepare a change report.
5. Obtain reviewer/counsel approval before publication. Copy the approved version to `legal_knowledge/pdfs/`, update its hash and version history, and record the decision in `legal_knowledge/metadata/update_log.md`. Preserve prior versions and audit artifacts.
6. Run retrieval/citation tests and counsel review before relying on the new version. A successful download/hash check does not establish that a document is current or legally applicable.

No automatic crawler, model, or HTTP metadata signal may overwrite PDFs or promote a source version. The local MCP is stdio and operates only for local Claude Code; a hosted Managed Agent requires a separate authenticated remote MCP deployment. Built-in web tools are not an MCP and may not be available in every runtime.

## Security, sandboxing, and MCP

- Keep the working copy and source PDFs on approved local storage; use OS account permissions and encrypted disks. Upload sanitized code to `repositories/incoming/` or authorize one exact local path in the audit manifest. `scripts/stage_repository.py` requires both the exact path and the `stage_repository` tool in an approved manifest, then copies that tree into `audit_sessions/<ID>/sandbox/input/repository`, filters common secrets/binaries and symlinks, enforces size/count limits, hashes copied files, and does not execute them. The filter is not a secret scanner.
- The MCP `run_sandbox_command` accepts only an exact command included in the approved audit manifest, after source staging and review. It rejects shell operators and shell interpreters, then invokes Docker Compose with `--pull never`, a four-minute host timeout, bounded output, and a generated container name. The Compose profile uses an unprivileged, no-network container with read-only source, restricted writable output, resource limits, and no added Linux capabilities. Its Python venv is ephemeral inside container `/tmp`, not the project filesystem.
- This runner requires Docker Compose v2 and a locally available, security-reviewed image. It does not fetch images or install untrusted dependencies. Windows uses Docker Desktop; Linux uses Docker Engine; macOS uses Docker Desktop. Docker shares the host kernel, so this is not a VM; its default image tag is mutable and the environment has not been verified against a running Docker daemon. Review/pin the image and validate the runtime before untrusted commands. Claude Code permission rules/hooks are guardrails, not a substitute for OS sandboxing.
- Claude Code's built-in Bash sandbox is available on macOS, Linux, and WSL2, not native Windows. It does not sandbox MCP servers or built-in file tools. The project's local MCP runs as a Python host process with the user's permissions; only the audit command runs inside the Docker container. `scripts/setup_environment.py --configure-mcp` writes a local `.mcp.json` using a platform-appropriate Python command (`py`, `python`, or `python3`), without storing a machine-specific interpreter path. Ensure the command resolves to the Python installation with the MCP SDK. Python and Docker themselves must be installed by the operator.
- Permit only explicitly selected repository/schema paths. Deny network, shell, writes, and production credentials unless an approved task requires them.
- The project configures one local `legal_sources` stdio MCP, pinned with `requirements-mcp.txt`. It exposes registered-source metadata, an explicit allowlisted URL check, bounded PDF candidate retrieval, retrieval summaries, the upload-folder location, manifest-approved repository staging, and the approval-gated container command runner. It is not a general filesystem, database, or web-search MCP. Claude Code asks before network, staging, and execution tools. The server has the local user's OS permissions; use only in the trusted project workspace.
- Record minimal source/MCP operation decisions and results in `legal_knowledge/metadata/source_tool_events.jsonl` or the matching audit session's `logs/tool_events.jsonl`. Events omit prompts, source content, and raw errors, but logs are ordinary append-mode files—not immutable, access-isolated, or tamper-evident. Use OS protections and a separately approved audit-log backend for production.
- Vault paths are references only: `secret/legal-agent/anthropic`, `secret/legal-agent/web-search`, `secret/audit-agent/aws`, `secret/audit-agent/database`, `secret/audit-agent/monitoring`, and `secret/infrastructure/{staging,production}`. No secret values belong in this repository.

## Reliability, latency, cost, and recovery

- Preflight: verify scope/path allowlist, source availability, model/region approval, test command safety, estimated tokens/cost, USD 5 cap, and 3–4 minute deadline.
- Optimize by using local retrieval, small/fast models for classification, and a stronger approved model only for bounded synthesis. Pin model IDs and record them; do not silently substitute models.
- Cache only non-sensitive, version-keyed retrieval results. Do not cache prompts/evidence containing personal or confidential data.
- Retry transient read-only network calls at most twice with bounded exponential backoff; never retry a write or side-effecting operation automatically. Surface timeout, denial, and partial results.
- On budget/time limit, stop analysis, preserve a clearly marked partial report, identify unexamined paths, and request a narrower scope. Do not label partial coverage as complete.

## Validation and release

Run unit, functional, integration (mock fixtures), retrieval, and end-to-end checks from `tests/`. Validate agent handoffs, audit manifests, and findings against `schemas/` before use. Model evaluations in `evals/cases/` are separate from deterministic tests and must record model/prompt/source versions, inputs, outputs, latency, and cost. Eval outputs are ignored and may contain sensitive data. Release requires security review, legal-source review, passing deterministic tests, and a Claude Code MCP/plugin smoke test.

Build the installable Claude Code plugin layout with `python scripts/package_plugin.py`. The packager copies the project-local `.claude/agents` and `.claude/skills` into the plugin's `agents/` and `skills/` directories, includes policy/schema/checklist and source-index files, deliberately excludes PDFs, and creates its hook manifest; it refuses to overwrite an existing bundle. Review and test that generated bundle with the actual Claude Code version before distribution. Project settings remain separate from plugin components.
