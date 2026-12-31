# Product requirements

## Purpose and boundaries

Provide an in-house counsel and engineering team with a local-first assistant for locating and explaining verified compliance sources, planning reviews, and producing traceable technical findings. The assistant is decision support only, not a lawyer, auditor, certification body, or substitute for counsel approval. It must distinguish legal requirements from voluntary frameworks, contract commitments, and engineering recommendations.

## Supported work modes

1. **Q&A:** Answer direct questions from approved, versioned sources with pinpoint citations, jurisdiction, effective date, and uncertainty. If evidence is missing or stale, say so and direct the reviewer to counsel/source verification.
2. **Planning:** Interpret a supplied platform description, map obligations and controls, identify unknowns, and produce a scoped evidence request/checklist. Separate assumptions from verified facts.
3. **Audit orchestration:** Plan a bounded review, delegate repository/database inspection to the Technical Review Agent, validate evidence and legal mapping with the Information Reconciliation Agent, and issue a human-reviewable report.

## Initial source families

- India: Information Technology Act, 2000; Digital Personal Data Protection Act, 2023; Digital Personal Data Protection Rules, 2025; applicable IT Rules; CERT-In directions.
- Security/privacy: SOC 2 Trust Services Criteria; ISO/IEC 27001; ISO/IEC 27701.
- Healthcare: HIPAA Privacy, Security, and Breach Notification Rules.
- Application security: OWASP ASVS, OWASP Top 10, and NIST security frameworks.

The source registry is a starting index, not a claim that every instrument applies or that a particular edition is current. Confirm applicability, amendments, commencement, transition periods, and licensing for each review.

## Functional requirements

- Maintain an evidence registry with official/publisher source URL, title, jurisdiction, edition/version, publication/effective dates where known, retrieval/check date, local file path, SHA-256, license/access notes, and reviewer verification.
- For current/latest legal questions, check official publisher notices using available Claude Code web tools; for registered sources, use the local source MCP only for bounded URL checks and PDF candidate retrieval. State when currentness could not be verified; URL/hash checks alone do not prove a source is current.
- Store legal PDFs in `legal_knowledge/pdfs/` and their registry, version history, and update log in `legal_knowledge/metadata/`; preserve prior approved versions and audit history.
- Monitor source URLs for change signals; never replace a legal PDF or assert a legal change solely from an HTTP header, search result, or model output.
- Produce findings with requirement/control reference, scope, evidence path and excerpt, observed condition, risk/impact, confidence, recommendation, and reviewer disposition.
- Use only the six finding classifications in `CLAUDE.md`; reports must include the complete required evidence and risk fields.
- Inspect only explicitly selected local repositories and schema exports. No production database connections or writes by default.
- Stage local code only after the exact canonical source directory is added to an approved audit manifest. Copy it into that audit's isolated input directory, record hashes/exclusions, and never execute it automatically.
- For a Full Audit, create a unique ID, scoped execution manifest, and plan, technical review, reconciliation, report, and logs under `audit_sessions/<AUDIT_ID>/`; do not overwrite prior sessions.
- Support reusable Q&A, review questionnaires, evidence requests, and checklists.
- Separate Technical Review Agent observations from Information Reconciliation Agent conclusions; preserve provenance and disagreements.
- Provide update records and repeatable tests for source integrity, citation grounding, script safety, and report shape.

## Non-functional requirements and targets

- Local orchestration and local file processing by default. Hosted Claude inference is an explicit opt-in and must be reviewed against data residency, confidentiality, retention, and contractual requirements.
- Desired chat response latency: under 2–3 seconds for routine, cache-warm requests. This is a target, not a guarantee; legal retrieval quality must not be sacrificed to meet it.
- Analysis workflow target: 3–4 minutes for a bounded codebase. Report actual elapsed time and scope; stop or request a narrower scope rather than implying full coverage.
- Initial maximum model/API spend: USD 5 per run. Enforce a preflight estimated budget, per-call/token ceilings, and a stop threshold; if provider pricing or token usage cannot be established, disable hosted inference for that run.
- Reliability floor: fail closed on missing source provenance, invalid evidence paths, budget overruns, or failed security checks. Never turn tool failure into a pass.
- Minimize collection, redact identifiers and secrets, and retain audit artifacts only under an approved retention policy.

## Out of scope

Automated legal advice, guaranteed compliance, external certification, legal-source redistribution, production penetration testing, database mutation, internet-wide crawling, and automatic legal-PDF replacement are not initial capabilities.
