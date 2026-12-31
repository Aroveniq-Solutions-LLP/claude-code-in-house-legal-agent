# Legal source update log

Record one entry per reviewed source change. An HTTP `ETag`, `Last-Modified`, status code, search snippet, or model suggestion is only a signal; it is not proof of a change in law or standards.

| Date (UTC) | Source ID | Previous edition/hash | New edition/hash | Official change notice | Rights checked by | Counsel/reviewer approval | Summary |
|---|---|---|---|---|---|---|---|
| — | — | — | — | — | — | — | No source documents have been reviewed or bundled yet. |

Unreviewed retrieval attempts and candidate hashes are recorded separately in the ignored `download_results.json`; they are not approvals or entries in this legal change log.

## Required update steps

1. Find the official amendment/release notice and the exact authoritative text.
2. Verify jurisdiction, notification/publication date, commencement, transitional periods, errata, and whether the change applies to the review.
3. Check copyright/license and access terms; store only authorized copies.
4. Compute SHA-256, update `document_registry.json` and `version_history.json`, and record reviewer/counsel approval above.
5. Re-run retrieval/citation tests. Keep superseded editions with clear status if retention and rights permit; never silently replace a citation's source.
