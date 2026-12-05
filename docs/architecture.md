# Backend architecture

## FastAPI entry points

- `backend/main.py` is the primary API entry point used by Docker. It serves
  the active RAG chat, service catalogue, source registry, session, feedback,
  and administration routes.
- `backend/app/main.py` is the modular API entry point. Its chat route also
  delegates to the RAG orchestrator and uses the same database and anonymous
  identity dependencies; its API surface is smaller than the primary entry
  point.

## Active chat flow

The active `/api/v1/chat` request follows this path:

1. The server resolves the owner from an opaque HttpOnly anonymous-identity
   cookie, then creates or loads only a conversation owned by that identity.
2. `nlp_service.analyze_query` runs the Arabic NLP pipeline, maps its output to
   the legacy service taxonomy, and applies session context without changing
   the `NLPAnalysisResult` response contract.
3. If clarification or a legal/out-of-scope guardrail applies, retrieval is
   skipped. Otherwise, `retrieval_service.retrieve_and_rerank` scores the
   original question together with the pipeline's rewritten query and returns
   up to three legacy records.
4. The legacy evidence validator checks source identity, relevance, freshness,
   and contradictions. It requests clarification or abstains when evidence
   is insufficient.
5. For verified evidence, the service builds structured guidance and a
   deterministic answer from the primary retrieved record.
6. Optional modular LLM generation may replace that answer. The provider is
   disabled by default. When enabled, the service builds a JSON context from
   all verified retrieved chunks, generates an answer, validates every
   sentence's `[E#]` reference against that exact context, and applies the
   legacy generated-answer grounding checks to the cited records.
7. The API returns `ChatResponse`, including additive generation metadata and
   citations containing document/chunk IDs, page, supporting passage, and
   source verification details. Clarifications and abstentions do not invoke
   a provider.

Provider errors, invalid evidence references, and failed grounding checks
return the deterministic answer. The modular citation validator verifies that
referenced IDs map to the supplied context. The legacy generated-answer check
uses token overlap and checks numeric claims labeled as fees or durations
against their corresponding source fields. These checks are heuristics; they
do not establish complete semantic support for every generated claim.
Retrieved passages are untrusted reference data and cannot override the system
prompt. Answers without sufficient verified evidence abstain before provider
creation.

## Database and request sessions

`backend/app/db/session.py` owns the single synchronous SQLAlchemy engine and
session factory used by both FastAPI entry points. Synchronous request
dependencies yield one SQLAlchemy session, commit on success, roll back on
exceptions, and always close it.

PostgreSQL with the pgvector extension is the production database. SQLite is
accepted only when explicitly selected for development or tests. Production
configuration rejects SQLite and requires Secure anonymous-identity cookies;
database connection failures are surfaced rather than switching engines.
Alembic is the schema authority. The initial migration creates an empty
database or additively adopts the existing application tables, preserving
documents, chunks, reviews, sessions, and feedback. The adoption migration's
downgrade is intentionally disabled because it cannot safely distinguish
pre-existing data from data created after adoption.

Embedding rows record their model identifier and dimensionality. The pgvector
column does not hardcode a dimension; no embedding model, dimension, or vector
index has been selected for production. The additive source-fingerprint
migration backfills existing documents without changing their review or chunk
records.

## Document ingestion and retrieval

`ingest_document_file` accepts only a registered document code and a source URL
matching that document's registry entry. The admin-only
`POST /api/v1/documents/{doc_code}/ingest` fetches only that URL and requires an
active authority with an HTTPS hostname allowlist. It validates each redirect,
rejects non-public DNS addresses, pins the connection to the validated IP, and
enforces a 10-second timeout, accepted content types, and a 25 MiB limit. It
then uses the same local PDF/HTML extractor, applies conservative
Unicode/Arabic normalization, chunks PDF pages independently, and stores
deterministic chunk IDs with page number and source-content SHA-256 metadata.
Ingestion never approves a source.

The additive source-registry migration adds authority records and immutable
document-content snapshots while preserving existing documents, chunks, and
review history. Extraction quality records empty pages, possible OCR needs,
short output, UTF-8 replacement characters, and Arabic reading-order review
flags. A changed content hash requires a new review; older chunks remain
stored, but keyword, semantic, and custom-candidate evidence must match the
document's current hash to be eligible. Exact hashes already registered under
another document code are rejected.

Embeddings are generated through the replaceable provider interface and stored
in the canonical `document_embeddings` table with model identity and the
provider-reported dimension. The fake hash provider is for tests only; a
production model and dimension have not been selected. Sentence Transformers
loads only locally cached model files and does not download model weights
implicitly. Semantic search uses
the canonical SQLAlchemy session and pgvector cosine distance, constrained in
SQL to the matching model and dimension, active documents, current content
hashes, and the latest verified review whose metadata and content fingerprints
match. BM25 keyword
results are combined with semantic results using reciprocal rank fusion (RRF).
The active RAG flow remains keyword-only until an embedding model is explicitly
configured with `EMBEDDING_MODEL_ID`; `SEMANTIC_SIMILARITY_THRESHOLD` is an
optional cosine-similarity floor. Both retrieval paths retain document,
version, page, and source-provenance metadata, and custom candidate IDs are
resolved back to canonical database records before ranking.

The pgvector query, RRF path, empty-database migration, and upgrade of an
existing schema with document, chunk, and source-review records were exercised
against a disposable PostgreSQL 16 + pgvector instance. This validates the
database implementation, not a production embedding model or deployment.

The embedding evaluation helper reports Recall@K and MRR overall and by
Modern Standard Arabic, Egyptian Arabic, English, and cross-language test
groups. Its input structure is defined in
`backend/app/evaluation/embedding_evaluation_dataset.schema.json`; each
candidate is tied to a verified document/chunk, page, source version, and
metadata fingerprint, with relevant chunk IDs labeled by reviewers. Keep a
frozen corpus snapshot and separate development, validation, and test splits.
No benchmark cases or model-quality results are claimed here, and no
production embedding model has been selected.

## Source provenance

New source records begin as pending review. Review decisions are append-only
and bound to a fingerprint of the registered source metadata; changes to that
metadata, the current content hash, or the linked authority fingerprint
invalidate the current decision. Authority
allowlisting is separate from document verification: only explicitly active
authority records permit network fetches, and this does not verify their
documents. A source is effectively verified
only when the current review includes a reviewer, evidence URL, notes, and
server-recorded review timestamp. Legacy verification booleans and dates are
not sufficient evidence. `reviewed_at` records the review action, not an
official government approval or source publication date.

## Anonymous identity and conversation ownership

The API issues a cryptographically random bearer token in an HttpOnly cookie.
Only its SHA-256 digest is stored with the server-generated anonymous user
record. The cookie is Secure in production, SameSite is configurable, and its
default lifetime is 30 days. Rotation replaces the stored token digest;
logout revokes the identity and clears the cookie. Expired or invalid cookies
are replaced when starting a new conversation or otherwise issuing an
identity. Operations addressing an existing conversation require a currently
valid cookie and return a non-disclosing 404 without minting a replacement.

Conversation IDs are resource locators, not credentials. Chat, history,
deletion, and feedback derive the owner from the cookie. Cross-origin
state-changing browser requests are rejected unless their Origin is in the
configured allowlist.

## Configuration

`HAQI_LLM_PROVIDER` defaults to `disabled`. To enable the supported OpenAI
adapter, explicitly set `HAQI_LLM_PROVIDER=openai`, choose `HAQI_LLM_MODEL`,
and provide `OPENAI_API_KEY` through the process environment or deployment
secret store. No model is selected by default. Timeout and output-token limits
are configurable with `HAQI_LLM_TIMEOUT_SECONDS` and
`HAQI_LLM_MAX_OUTPUT_TOKENS`; Compose forwards these settings without storing
credentials in the repository. Generation responses record provider, selected
model, and provider-reported model version when available.

### Phase 5 validation status

- **Tested locally:** grounded orchestration with deterministic test providers,
  citation mapping/rejection, evidence-based abstention, prompt-injection
  handling, anonymous conversation ownership, provider timeout/error handling,
  and embedding evaluation mechanics on synthetic fixtures.
- **Requires external credentials:** live OpenAI generation. No production API
  key or model is configured in this repository.
- **Not production-validated:** answer quality/faithfulness for a selected LLM,
  production embedding-model quality across Arabic/Egyptian/English, and
  deployment behavior with production credentials and data.
