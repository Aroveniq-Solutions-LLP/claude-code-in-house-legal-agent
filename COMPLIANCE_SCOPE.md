# Compliance scope and applicability

This file is a scoping aid, not a legal determination. No framework automatically applies merely because it appears below. For each audit, counsel and the accountable owner must confirm the relevant entity, geography, product role, data, dates, contracts, exclusions, and source edition. Record the approved, audit-specific scope in `audit_sessions/<AUDIT_ID>/manifest.json`; do not silently change this project-level template.

## Source families to assess

| Family | Candidate sources | Applicability questions |
|---|---|---|
| India legislation | IT Act 2000, DPDP Act 2023, DPDP Rules 2025, applicable IT Rules, CERT-In directions | Relevant entities and processing; territorial scope; role; notified provisions and commencement; transitional rules; applicable directions, amendments, and exemptions. |
| Security/privacy | SOC 2 Trust Services Criteria, ISO/IEC 27001, ISO/IEC 27701 | Contract or assurance objective; selected criteria/version; audit period; system and organizational boundary; certificate/report scope and exclusions. These frameworks are not automatically laws. |
| Healthcare | HIPAA Privacy, Security, and Breach Notification Rules | U.S. nexus; covered entity/business associate role; PHI and regulated activity; applicable agreements; specific rule and current provision. |
| Application security | OWASP ASVS, OWASP Top 10, NIST frameworks | Contract/project requirement; version and control/profile selected; system boundary; evidence and verification depth. These are references unless adopted by law/contract/policy. |

## Required audit manifest fields

- Unique `audit_id`; purpose, requester, owner, approver, date, and review period.
- Product and version; entities and jurisdictions; data categories/flows; roles and assumptions.
- Selected frameworks, exact approved editions, requirements/controls, and applicability rationale.
- Repository/API/database/infrastructure targets and explicit included/excluded paths/resources.
- Permitted tools, commands, MCPs, network destinations, access identity, and sandbox settings.
- Evidence format/location, data minimization/redaction rules, retention/deletion, budget, deadline, and stop conditions.
- Approval state. A pending or incomplete manifest does not authorize inspection or execution.

## Review boundaries

The default review is local and read-only with repository and sanitized schema/configuration evidence. No production writes, credential extraction, deployment changes, public exposure, or unapproved network access. Expand only with explicit task-specific authorization and an appropriate sandbox. Report unassessed scope as `MISSING_EVIDENCE` or `REVIEW_BLOCKED`, as supported by the reason; never imply complete coverage.
