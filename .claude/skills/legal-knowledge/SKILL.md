---
name: legal-knowledge
description: Answer compliance questions using approved, versioned legal and standards sources with traceable citations.
---

# Legal knowledge workflow

1. Identify jurisdiction, date, product/service role, data categories, processing purposes, location, and whether the question concerns law, contract, certification, or a voluntary framework. Ask only for facts needed to assess applicability.
2. Consult `legal_knowledge/metadata/document_registry.json`. A record is usable as authoritative evidence only when its `review_status` is `approved`, it has an exact edition/version and a verified local path/hash under `legal_knowledge/pdfs/`, and a qualified reviewer has recorded approval. Registry URLs alone are leads, not reviewed legal text.
3. Retrieve the relevant passage from the approved local source. Cite the source ID, title, edition, provision/section/page, and applicable effective date. Clearly distinguish direct text from interpretation.
4. For questions explicitly asking whether a law, rule, standard, notice, or edition is current/latest, use Claude Code `WebSearch` scoped to the official publisher and `WebFetch` the authoritative notice/text. Use the actual publication/effective dates and report the check date. Do not send confidential user facts in web queries.
5. If the source is missing, unlicensed, stale, not yet effective, conflicting, or official web tools are unavailable, do not fill the gap from model memory. Say what cannot be verified, link the official publisher source, and request counsel review. A failed check is not a pass.
6. Separate binding Indian legislation/rules/directions from international law, contractual commitments, voluntary standards, and engineering recommendations. Explain applicability assumptions and uncertainty.
7. Never present an answer as legal advice, certification, or a guarantee of compliance.

## Updating source material

For registered sources, use `legal_sources` MCP tools to inventory, check exact registered URLs, and retrieve registered PDF candidates only after confirmation. Use the `legal-document-updater` skill for official-source discovery and review. MCP HTTP checks and PDF retrieval do not detect all amendments, establish currency, or approve sources. If `WebSearch`/`WebFetch` is unavailable, identify the currentness check as blocked; do not imply model memory or URL metadata are legal-change searches.

Use MCP `refresh_pdf_candidates` or run `python scripts/update_documents.py --download` only after explicit approval. It retrieves exact registry URLs into ignored `legal_knowledge/staging/`; it does not search or promote. Compare the official publication/amendment notice manually, check rights, review exact text with counsel, compare with the prior approved version, and prepare a change report. Only after approval, publish the versioned file and update `legal_knowledge/metadata/document_registry.json`, `version_history.json`, and `update_log.md`. Preserve prior versions and audit history. Never replace or auto-approve a PDF.
