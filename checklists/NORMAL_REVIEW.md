# Normal platform compliance review checklist

Use this as an intake and evidence checklist, not as a conclusion that each control is legally required. Tailor it to jurisdiction, role, data, and effective dates. Mark each item `verified`, `gap`, `not applicable (reason)`, or `not evidenced`; cite evidence and owner.

## Scope and applicability

- [ ] Product/service, version, deployment, entities, customer/user locations, and review period documented.
- [ ] Controller/processor, fiduciary/data processor, covered entity/business associate, service organization, and other relevant roles assessed with counsel.
- [ ] Data categories, purposes, collection channels, transfers, locations, subprocessors, retention, and deletion mapped.
- [ ] Applicable laws, regulations, directions, contracts, and voluntary frameworks distinguished; editions and commencement dates confirmed.
- [ ] Assumptions, exclusions, limitations, reviewer, evidence owner, and approval recorded.

## Governance and privacy

- [ ] Notices, consent/other lawful basis, purpose limitation, minimization, retention, and user-rights workflows evidenced where applicable.
- [ ] Data inventory, processing records, vendor/subprocessor contracts, cross-border transfers, and change management reviewed.
- [ ] Privacy/security ownership, policies, risk assessments, training, exceptions, and remediation tracking evidenced.
- [ ] Sensitive/health data access, use, disclosure, and safeguards assessed for applicable rules and contracts.

## Application and infrastructure security

- [ ] Authentication, authorization, privileged access, MFA, service identities, and access review inspected.
- [ ] Encryption in transit/at rest, key custody/rotation, secrets handling, and backup protection evidenced.
- [ ] Secure SDLC, threat modeling, dependency/source scanning, code review, release controls, and vulnerability remediation reviewed.
- [ ] Logging, monitoring, time synchronization, retention, access, and alert response tested with sanitized evidence.
- [ ] Network boundaries, cloud configuration, asset inventory, hardening, backup/restore, and recovery exercises reviewed.
- [ ] Incident response, breach assessment/escalation, notification owners/timelines, and tabletop evidence reviewed.
- [ ] OWASP ASVS version/selected verification level and NIST framework version/outcomes recorded if used.

## Database-specific evidence (schema/config only by default)

- [ ] Schema, migrations, data classification, retention/deletion fields, and referential integrity inspected.
- [ ] Authorization/tenant isolation enforced outside client-controlled inputs and verified with safe tests.
- [ ] Sensitive-field storage, encryption/tokenization, audit trail, backups, and access roles reviewed.
- [ ] Parameterization/input validation and least-privilege service identities checked.
- [ ] No production records, credentials, or live writes used in this review unless separately approved.

## Evidence and reporting

- [ ] Each finding links to exact code path/line, schema object, test output, policy, or interview evidence.
- [ ] Each legal mapping cites approved source ID, exact version, provision/page, and effective-date status.
- [ ] Technical observations and legal conclusions have separate owners/review states.
- [ ] Conflicts, false-positive risks, untested paths, and missing evidence explicitly listed.
- [ ] Remediation owner, priority rationale, target date, and retest criteria agreed.
- [ ] Partial scope, elapsed time, cost, sources, reviewer sign-off, and report retention recorded.

## Closeout

- [ ] Qualified counsel reviews legal interpretations and applicability.
- [ ] Security/privacy owner reviews high-risk gaps and data handling.
- [ ] Findings are not represented as a SOC report, ISO certificate, HIPAA certificate, or legal opinion.
- [ ] Evidence is retained/deleted according to approved policy; secrets and unnecessary personal data are excluded.
