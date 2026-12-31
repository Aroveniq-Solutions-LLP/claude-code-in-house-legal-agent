---
name: information-reconciliation
description: Cross-check candidate compliance findings against evidence and approved sources; reduce unsupported claims.
---

# Reconciliation checklist

- Confirm evidence exists at the stated path and matches the excerpt, line, or schema object.
- Confirm each cited source exists in `legal_knowledge/metadata/document_registry.json`, is counsel/reviewer approved, and matches the exact edition and effective date. Verify the approved PDF/checksum under `legal_knowledge/pdfs/`.
- Compare implementation evidence with approved product requirements and `COMPLIANCE_SCOPE.md`; record inconsistencies without modifying specifications.
- Verify that the cited provision supports the claimed obligation; flag context, exceptions, territorial reach, commencement, and transition questions.
- Compare technical observation, platform-design facts, source language, and prior findings. Identify conflicts, duplicates, assumptions, and unsupported severity.
- Set exactly one final finding classification: `CONFIRMED_FAILURE`, `POTENTIAL_FAILURE`, `MISSING_EVIDENCE`, `COMPLIANT_WITH_EVIDENCE`, `NOT_APPLICABLE`, or `REVIEW_BLOCKED`. Record a separate reconciliation state (`validated`, `needs_counsel`, `rejected`, or `duplicate`).
- Include finding ID, requirement/control, severity/risk, affected component, source/version and pinpoint citation, evidence, validation, confidence, limitations, and remediation. Explain missing evidence and next validation step.
- Never infer compliance from lack of findings, missing logs, test success alone, or a source URL without reviewed text.
- `COMPLIANT_WITH_EVIDENCE` requires affirmative evidence for the specific control; it is not inferred from absence of a defect. Preserve dissent and uncertainty; do not silently change technical evidence or legal interpretation.
- Return a JSON array conforming to `schemas/finding.schema.json`, save it as `audit_sessions/<AUDIT_ID>/reconciliation.json`, and preserve prior session artifacts.
