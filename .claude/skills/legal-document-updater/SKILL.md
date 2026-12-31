---
name: legal-document-updater
description: Discover, retrieve, compare, and stage official legal or standards updates without auto-publishing them.
---

# Legal document update workflow

This skill does not replace `legal-knowledge`; use it only to research and prepare a controlled source update. Read `CLAUDE.md`, `SECURITY_REQUIREMENTS.md`, and the applicable source record first.

## Preconditions

- Obtain an audit ID and use `audit_sessions/<AUDIT_ID>/` for the plan, retrieval metadata, comparison, and change report.
- Use only official publisher pages and exact download hosts in `legal_knowledge/metadata/document_registry.json`. For current-source discovery, use Claude Code `WebSearch` scoped to official publishers and `WebFetch` the authoritative notice/text when available. The local MCP/downloader retrieves only registered PDF URLs and does not detect amendments or discover changed URLs. If official web tools are unavailable, state that source discovery was not performed; do not claim the source is unchanged or current.
- Do not transmit confidential product/evidence data to a search provider. Search only for public titles, publisher notices, versions, dates, and official source links.
- Confirm rights/access terms before retrieving or storing a copyrighted standard or publication. Never bypass a publisher paywall.

## Procedure

1. Use `WebSearch` restricted to official government, standards-body, or framework-owner domains and `WebFetch` to read the exact title and any amendment, notification, release, revision, erratum, or effective-date notice. Record the URLs, publisher, retrieval time, and discovery method in the audit session. If those built-in tools are unavailable, mark discovery unverified.
2. Verify the source and document identity. Distinguish enacted/current material from drafts, consultation papers, guidance, and commentary. Do not rely on search snippets or model recall.
3. If a registered PDF is authorized for retrieval, ask for confirmation, then use MCP `refresh_pdf_candidates` or run from the project root in an approved terminal:

   ```powershell
   python scripts/update_documents.py --download --source india-dpdp-rules-2025
   ```

   Omit `--source <ID>` to retrieve all configured PDF candidates. The downloader requires `--download`, uses only HTTPS hosts present in both its code allowlist and the per-document registry entry, limits downloads to 25 MiB, checks content type/PDF markers, hashes the bytes, and saves content-addressed candidates under `legal_knowledge/staging/<source-id>/`. It writes the most recent retrieval result to `legal_knowledge/metadata/download_results.json`. Both locations are ignored by Git. It never writes to the approved PDF library or changes registry approval.
4. Treat each staged PDF as untrusted and unapproved. Verify its identity, date, integrity, rights, commencement/effect, scope, amendments, and applicability against the official notice. A successful download or matching hash is not proof of legal currency.
5. Compare the candidate with the prior approved version. Identify changed/removed/added sections, publication and commencement dates, territorial/application scope, transition periods, and likely control/source mappings. State what could not be verified and include page/section-level references.
6. Prepare the change report with old/new versions and hashes, source provenance, rights status, affected provisions, applicability questions, and a proposed registry update. Route legal interpretation to qualified counsel.
7. Publish only after explicit reviewer/counsel approval: copy the approved version to `legal_knowledge/pdfs/` under a versioned name, retain the prior approved version, update `document_registry.json`, `version_history.json`, and `update_log.md`, then rerun retrieval/citation tests. Record approval and test results.

## Prohibited

- Automatically replacing, deleting, or promoting a legal document based on a search result, HTTP header, model output, or hash change.
- Treating this downloader as a web search, amendment detector, legal comparison tool, or guarantee that a static publisher URL is the latest edition.
- Marking a source approved before identity, edition, rights, integrity, effective date, and reviewer approval are recorded.
- Treating an unreachable source as unchanged/current, or a search failure as a clean result.
- Storing source copies outside approved paths, including plugin bundles or version control when licensing has not been checked.
