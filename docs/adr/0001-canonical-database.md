# ADR 0001: Canonical database architecture

- Status: Accepted for the Phase 2/3 foundation
- Date: 2026-12-05

## Context

The application had a synchronous SQLite/raw-SQL implementation and a
separate asynchronous SQLAlchemy implementation. The active FastAPI routes
are synchronous, so retaining both paths would create competing session and
migration behavior. Production also needs PostgreSQL and pgvector, while
tests need isolated disposable databases.

## Decision

- Use one synchronous SQLAlchemy engine and session factory for both FastAPI
  entry points. A request receives one session; it commits on success, rolls
  back on exceptions, and closes in all cases.
- Require PostgreSQL in production. Permit SQLite only through an explicit
  `DATABASE_URL` in development or tests. Never switch database engines after
  a connection error.
- Use Alembic as the schema authority. The initial migration creates the
  schema on a fresh database and additively adopts the existing application
  schema, preserving documents, chunks, source reviews, sessions, and
  feedback.
- Use PostgreSQL's pgvector extension for the future embedding table. Store an
  embedding model identifier and dimension for every embedding; keep the
  vector type unbounded until an embedding model is evaluated and approved.
- Readiness requires a working connection, the required tables, and the
  database revision matching the current Alembic head.

## Consequences

- Synchronous routes and the persistence layer have one consistent session
  strategy; async database sessions are not used by the API.
- PostgreSQL connection failures are startup/readiness failures, not a reason
  to fall back to SQLite.
- SQLite migration tests use temporary databases, never the existing
  `backend/haqi_local.db`.
- The baseline migration refuses downgrade because the migration may have
  adopted pre-existing tables and cannot safely determine which data it owns.
- No production embedding model, vector dimension, similarity index, or
  retrieval strategy is selected by this decision.

## Verification still required

The migration path is tested against fresh SQLite and a disposable database
initialized with the current application schema. PostgreSQL DDL, pgvector
extension privileges, and production connection/readiness still require
validation against a disposable PostgreSQL instance before release.
