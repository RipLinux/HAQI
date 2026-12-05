# Source verification procedure

## Statuses

- `pending_review`: no current review decision is bound to the document metadata.
- `verified`: a reviewer recorded evidence and a review note for the current
  source metadata.
- `rejected`: review found that the source should not be treated as authoritative.
- `outdated`: review found that the source is no longer current.

All seeded and pre-existing documents are pending unless the new review log has
a valid record. The legacy `is_official_verified` flag and `verification_date`
are not evidence and are not used to determine current status. Existing rows are
preserved; their API representation reports pending review until reviewed.

## Review workflow

1. Confirm the issuing authority and that the URL is an authoritative source.
2. Compare the source content with the registered title, authority, URL,
   publication/update dates, service category, and version. Record the evidence
   URL and a concise review note.
3. Use the admin-protected endpoint
   `POST /api/v1/documents/{doc_code}/reviews` with a status, reviewer ID, and
   review note. A `verified` decision additionally requires
   `review_evidence_url`.
4. The service records `reviewed_at` when the decision is submitted. This is the
   time of the review action, not an official publication or approval date.
5. Re-review after a source change. Changing the registered title, authority,
   original URL, publication/update dates, service category, or version
   invalidates the previous decision and returns the effective status to
   `pending_review`.

The Phase 6A source registry also binds a review to the current extracted
content SHA-256. A changed content snapshot immediately returns the effective
status to `pending_review`, without adding a synthetic human review event.
Chunks from older content snapshots remain stored for provenance but are
excluded from semantic and keyword evidence after the current content changes.
An identical document hash already registered under another document code is
rejected as an exact duplicate.

The document fingerprint also includes the authority registry fingerprint.
Changes to an authority's name, domains, portal, category, evidence URLs, or
active status invalidate its linked documents' previous review decisions.

Review events are append-only. A later decision supersedes the earlier decision
for current status while keeping the previous event in the database.

The current admin API authenticates with a shared key, and `reviewer_id` is
provided in the request. It is an audit label, not independently authenticated
identity. Do not treat it as non-repudiable reviewer attribution. Do not mark a
source verified without conducting the human review and recording evidence.

`POST /api/v1/authorities` registers an authority with one or more exact DNS
hostnames, a portal URL, category, evidence URLs, and active/inactive status.
The default status is inactive; portal and evidence URLs must use HTTPS and
match the allowlist. An active authority only permits fetching its registered
documents—it does not confer document verification. Newly registered documents
remain pending, and fetched documents require a separate human review after
ingestion. HTML extraction flags UTF-8 replacement characters and RTL reading
order for review; PDF extraction records empty pages as possible OCR candidates.
