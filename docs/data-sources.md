# Official source register

The register is a catalogue of candidate documents, not proof that a source has
been reviewed. At present, no source has a completed human verification record;
seeded and legacy records must therefore be treated as `pending_review`.

For each candidate, record its authority, title, official URL, source type,
language, publication/update dates when stated by the source, access date,
licensing/reuse terms, and verification owner. Do not infer publication dates,
approval, or source verification from a seed value or an official-looking URL.

The Phase 6A pilot candidates are recorded in
[`backend/app/data/authority_pilot.json`](../backend/app/data/authority_pilot.json).
They are discovery leads only: all authority entries are inactive and every
candidate document remains `pending_review`. The Ministry of Interior Civil
Status page returned only an SPA shell during discovery and requires manual
inspection. No pilot document has been downloaded or ingested.

The canonical database registry is managed through the admin-protected
`POST /api/v1/authorities` and `POST /api/v1/documents` endpoints. Activating an
authority enables fetches only from its HTTPS hostname allowlist; it does not
verify any of its documents. Ingestion starts from a registered document code
through `POST /api/v1/documents/{doc_code}/ingest`, not a caller-supplied URL.
Redirects, DNS results, response type, timeout, and the 25 MiB limit are checked
before the content enters the existing ingestion path.

See [source-verification.md](./source-verification.md) for the review procedure,
state definitions, and API workflow.
