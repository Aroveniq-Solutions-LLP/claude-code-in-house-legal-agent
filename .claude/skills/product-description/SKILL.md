---
name: product-description
description: Capture platform architecture, roles, data flows, and deployment facts required for a scoped legal/technical review.
---

# Platform description intake

Collect only what is needed: product/service purpose; entities and jurisdictions; controller/processor or business-associate roles where relevant; user/customer categories; personal/sensitive/health data types; purposes and lawful basis asserted; collection, transfer, storage, retention, deletion and subprocessors; user rights and notices; identity/access controls; encryption/key management; logging/monitoring; incident response; hosting regions; integrations; architecture/data-flow diagram; release/version; and evidence owner.

Mark every item as `provided`, `verified`, `assumption`, or `unknown`, with evidence reference and date. Do not request real records or credentials. Ask for sanitized diagrams/configuration and synthetic examples. Do not presume that a law applies solely because a product is healthcare-related or handles data.

Compare supplied context with approved product specifications and authorized repository/schema evidence. Keep declared product claims separate from observed implementation. Record contradictions and proposed context changes with evidence and approval owner; never silently overwrite an approved product description. For an audit, store the version/reference and observed changes in that audit's `audit_sessions/<AUDIT_ID>/` artifacts.
