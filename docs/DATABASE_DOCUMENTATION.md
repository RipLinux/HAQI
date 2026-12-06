# HAQI (حقي) — Database Documentation

HAQI uses **PostgreSQL 16** with the **`pgvector` (`0.8.7`)** extension, managed via **SQLAlchemy** (`backend/app/models.py`) and **Alembic** migrations (current head: **`9e2f4a7c8b10`**, **13 tables**, **41 indexes**).

---

## 1. Entity-Relationship Diagram

```mermaid
erDiagram
    government_authorities ||--o{ official_documents : "publishes"
    official_documents ||--o{ document_content_versions : "has versions"
    official_documents ||--o{ source_review_events : "audited by"
    official_documents ||--o{ service_chunks : "split into"
    service_chunks ||--o{ document_embeddings : "embedded as (384-d)"
    service_chunks ||--o{ contradiction_flags : "flagged in"
    users ||--o{ chat_sessions : "owns (optional)"
    anonymous_identities ||--o{ chat_sessions : "owns (anonymous)"
    chat_sessions ||--o{ chat_messages : "contains"
    chat_messages ||--o{ user_feedback : "rated by"

    government_authorities {
        int id PK
        string code UK
        string name_ar
        string name_en
        string official_domain
        boolean is_active
    }

    official_documents {
        int id PK
        string doc_code UK
        int authority_id FK
        string title_ar
        string source_url
        string source_status
        string verification_status
        datetime verified_at
    }

    document_content_versions {
        int id PK
        int document_id FK
        int version_number
        string content_sha256
        text extracted_text
        datetime fetched_at
    }

    source_review_events {
        int id PK
        int document_id FK
        string decision
        string reviewer_id
        text review_notes
        datetime created_at
    }

    service_chunks {
        int id PK
        int document_id FK
        int chunk_index
        text content_ar
        json metadata_json
    }

    document_embeddings {
        int id PK
        int chunk_id FK
        string model_id
        vector embedding_384
        datetime created_at
    }

    anonymous_identities {
        int id PK
        string token_hash UK
        datetime expires_at
    }

    chat_sessions {
        int id PK
        string session_id UK
        int anonymous_identity_id FK
        int user_id FK
        datetime created_at
    }

    chat_messages {
        int id PK
        int session_id FK
        string role
        text content
        json citations_json
        datetime created_at
    }
```

---

## 2. Table Catalog (13 Tables)

| # | Table Name | Purpose |
| --- | --- | --- |
| 1 | `government_authorities` | Allowlisted official Egyptian `.gov.eg` ministries and agencies (`khadamatmisr`, `moss`, `moi`, `nosi`, `cairo`, `mol`, `eta`, `cpa`). |
| 2 | `official_documents` | Master catalog of official service pages and regulations (`151` verified/approved, `5` legacy rejected, `0` pending). |
| 3 | `document_content_versions` | Immutable version history of fetched official page content with SHA-256 checksums for change detection. |
| 4 | `source_review_events` | Append-only governance audit trail recording every approve/reject decision, reviewer identity, and disclaimer notes. |
| 5 | `service_chunks` | Arabic text chunks (`248` indexed) derived from official documents for BM25 lexical retrieval and citation spans. |
| 6 | `document_embeddings` | `pgvector` 384-dimensional `intfloat/multilingual-e5-small` embeddings (`234` active verified vectors). |
| 7 | `users` | Optional registered admin/reviewer user accounts. |
| 8 | `anonymous_identities` | Privacy-preserving anonymous citizen cookie tokens (stored hashed with 30-day TTL). |
| 9 | `chat_sessions` | Conversational session records linking multi-turn citizen questions. |
| 10 | `chat_messages` | Individual user and assistant messages, structured `[E#]` citations, abstention flags, and latency metadata. |
| 11 | `contradiction_flags` | Tracks detected conflicts between official documents until resolved by a reviewer. |
| 12 | `user_feedback` | Citizen helpfulness ratings and qualitative comments linked to assistant responses. |
| 13 | `evaluation_runs` | Persisted automated RAG evaluation benchmark results and pass-rate metrics. |

---

## 3. Production Database Metrics (`spaincentral`)

- **Engine**: Azure Database for PostgreSQL Flexible Server 16 (`pg-haqi-demo-esp-grjjly`)
- **Extensions**: `vector` (`pgvector 0.8.7`)
- **Alembic Head**: `9e2f4a7c8b10`
- **Indexes**: `41` total indexes (including primary keys, unique constraints, foreign key indexes, and vector similarity indexes)
- **Active Knowledge Base Counts**:
  - `8` active Egyptian authorities
  - `156` total cataloged `official_documents` (`151` verified & approved, `5` rejected, `0` pending)
  - `248` indexed `service_chunks`
  - `234` active 384-dim `document_embeddings`

---

## 4. Migration & Backup Safety Policy

1. Always verify `alembic current` matches `9e2f4a7c8b10` before deploying schema changes.
2. Never drop or reset production databases (`haqi`, `haqi_dev`, `haqi_acceptance_20261205`).
3. Take a checksum-verified backup (`pg_dump`) prior to any migration in staging or production.
4. All production connections enforce TLS (`sslmode=require`) with credentials stored in Azure Key Vault.
