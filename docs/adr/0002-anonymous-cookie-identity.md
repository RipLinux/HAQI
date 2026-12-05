# ADR 0002: Anonymous identity and conversation ownership

- Status: Accepted for the Phase 2/3 foundation
- Date: 2026-12-05

## Context

Citizens must be able to use HAQI without creating an account. Previously,
session operations trusted caller-supplied user and session identifiers,
allowing a caller who learned a session ID to attempt access as its owner.

## Decision

- Issue a cryptographically random server-side anonymous identity token in an
  HttpOnly cookie. Store only its SHA-256 digest; keep the corresponding
  server-generated user ID separate from the token.
- Use a 30-day fixed expiration by default. Do not silently extend the
  expiration on every request. Provide explicit token rotation and logout
  revocation endpoints.
- Require Secure cookies in production. Keep Secure configurable for local
  HTTP development, use SameSite=Lax by default, and use an explicit
  `CORS_ORIGINS` allowlist.
- Reject state-changing browser requests without an allowed Origin, or when
  `Sec-Fetch-Site` is `cross-site`.
- Treat conversation IDs only as resource identifiers. Derive ownership from
  the cookie identity for chat, history, deletion, and feedback. Return
  indistinguishable 404 responses for unknown and foreign-owned conversations.
- New-conversation flows may issue a new identity when the cookie is absent,
  expired, or invalid. Operations addressing existing conversations require a
  currently valid cookie and return a non-disclosing 404 without minting a
  replacement. Rotation requires a currently valid identity; logout revokes a
  valid identity if present and clears the cookie.

## Consequences

- The browser never reads or stores the identity token in JavaScript; API
  requests that need identity use cookie credentials.
- Anonymous sessions are tied to the browser cookie and cannot be recovered
  on another device. Registered accounts and cross-device identity transfer
  are out of scope.
- Expired or revoked identity records and conversations are retained; this
  foundation does not add a cleanup/retention job.
- Session IDs remain present in API requests and responses for conversation
  addressing, but are never accepted as authentication.
