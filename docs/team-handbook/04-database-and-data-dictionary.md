# 04 — معمارية قواعد البيانات وقاموس البيانات (Database Architecture & Data Dictionary)

المرجع المصدري: `backend/app/models.py`, `backend/app/database.py`, `backend/app/db/session.py`, `backend/alembic/versions/`.

---

## 1. البنية العامة لقواعد البيانات

يستخدم **حقي (HAQI)** **PostgreSQL 16** مع امتداد **pgvector (`0.8.7`)** كقاعدة بيانات قياسية للإنتاج والتكامل المحلي، مع الحفاظ على توافق SQLAlchemy 2.0 + Alembic Batch Mode لقاعدة **SQLite** المحلية (`backend/haqi_local.db`) لأغراض التطوير والاختبار فقط (`backend/app/core/config.py` يرفض SQLite تلقائياً عند `ENVIRONMENT=production`).

---

## 2. قواعد البيانات الأربع المعروفة حالياً على جهاز التطوير

| قاعدة البيانات | المحرك والعنوان | الحاوية / المسار | الحالة الحالية (مُتحقَّق منها) | الغرض |
|---|---|---|---|---|
| **`haqi_acceptance_20261205`** | PostgreSQL 16.15 (`127.0.0.1:5432`) | `haqi-postgres-1` (`haqi_postgres_data`) | Alembic `9e2f4a7c8b10`, `vector 0.8.7`, مصادر `PILOT-MOSS-1` و `MOI-PASSPORT-2025-V2` معتمدة مبدئياً + `7` متجهات E5 | **قاعدة القبول المعزولة الأساسية** لاختبارات الموقع وـ Hybrid RAG |
| **`haqi`** | PostgreSQL 16.15 (`127.0.0.1:5432`) | `haqi-postgres-1` (`haqi_postgres_data`) | Alembic `9e2f4a7c8b10`, `vector 0.8.7`, تحتوي `3` جداول benchmark قديمة (`50` صفاً لكل منها) + `PILOT-MOSS-1` + `MOI-PASSPORT-2025-V2` | القاعدة الافتراضية لـ `compose.yaml` + أرشيف جداول تجارب الاسترجاع |
| **`haqi_dev`** | PostgreSQL 16.15 (`127.0.0.1:5433`) | `haqi-postgres` (`haqi_pgdata`) | Alembic `9e2f4a7c8b10`, `vector 0.8.7`, `PILOT-MOSS-1` + `MOI-PASSPORT-2025-V2` | قاعدة التطوير المحلية المعزولة على المنفذ `5433` |
| **`backend/haqi_local.db`** | SQLite 3 (ملف محلي) | `backend/haqi_local.db` (مُستبعد من Git) | Alembic `9e2f4a7c8b10`, تحتوي `11` وثيقة قديمة + `422` رسالة قديمة + `PILOT-MOSS-1` و `MOI-PASSPORT-2025-V2` معتمدتين مبدئياً | قاعدة SQLite تطويرية تاريخية (تخضع لنفس تصفية الموثوقية) |

*(قواعد غير تابعة لمعرفة HAQI ولا يُعدل عليها: قواعد الصيانة `postgres` وقاعدة تتبّع MLflow في `haqi_mlflow_data`.)*

---

## 3. مخطط العلاقات بين الجداول القياسية (ER Diagram)

```mermaid
erDiagram
    government_authorities ||--o{ official_documents : "owns"
    official_documents ||--o{ document_content_versions : "snapshots"
    official_documents ||--o{ source_review_events : "audited_by"
    official_documents ||--o{ service_chunks : "split_into"
    service_chunks ||--o{ document_embeddings : "embedded_as"
    users ||--o| anonymous_identities : "authenticated_by"
    users ||--o{ chat_sessions : "owns"
    chat_sessions ||--o{ chat_messages : "contains"
    users ||--o{ user_feedback : "submits"

    government_authorities {
        string authority_id PK
        string name
        text official_domains_json
        string status
    }
    official_documents {
        int id PK
        string doc_code UK
        string authority_id FK
        string original_url
        string raw_response_sha256
        string extracted_content_sha256
        string metadata_fingerprint
        bool is_official_verified
    }
    document_content_versions {
        int id PK
        string doc_code FK
        string raw_response_sha256
        string extracted_content_sha256
        datetime captured_at
    }
    source_review_events {
        int id PK
        string doc_code FK
        string verification_status
        string reviewer_id
        string reviewed_source_fingerprint
        string reviewed_content_sha256
        datetime reviewed_at
    }
    service_chunks {
        int id PK
        string chunk_id UK
        int document_id FK
        string intent_tag
        text chunk_text
        string source_content_sha256
    }
    document_embeddings {
        string id PK
        string chunk_id FK
        string embedding_model_id
        int dimensions
        vector embedding
    }
    users {
        string user_id PK
        datetime created_at
    }
    anonymous_identities {
        string user_id PK
        string token_hash UK
        datetime expires_at
        datetime revoked_at
    }
    chat_sessions {
        string session_id PK
        string user_id FK
        string last_intent
        bool awaiting_clarification
    }
    chat_messages {
        int id PK
        string session_id FK
        string role
        text message_text
        string decision_type
        text citations_json
    }
```

---

## 4. قاموس الجداول القياسية الـ 14 (Data Dictionary)

| الجدول | ORM Class (`backend/app/models.py`) | الغرض | الحقول والقيود الأساسية | أين يُستخدم؟ |
|---|---|---|---|---|
| `alembic_version` | (Alembic) | تتبّع رقم الهجرة الحالية | `version_num` (`9e2f4a7c8b10`) | `DatabaseManager.check_ready()` |
| `government_authorities` | `GovernmentAuthorityORM` | سجل الجهات الحكومية ونطاقاتها المسموحة | `authority_id` PK, `official_domains_json`, `status IN ('active','inactive')` | `secure_fetcher`, `evidence_validator`, `/api/v1/authorities` |
| `official_documents` | `OfficialDocumentORM` | البيانات الوصفية الثمانية للمصادر الرسمية وبصماتها | `doc_code` UK, `authority_id` FK (`RESTRICT`), `raw_response_sha256`, `extracted_content_sha256`, `metadata_fingerprint` | `/api/v1/documents`, `ingestor`, `retrieval_service` |
| `document_content_versions` | `DocumentContentVersionORM` | لقطات تاريخية غير قابلة للتعديل لكل عملية جلب | `doc_code` FK, `raw_response_sha256`, `extracted_content_sha256`, `extraction_quality_json` | التدقيق وإبطال المراجعة عند تغيّر المصدر |
| `source_review_events` | `SourceReviewEventORM` | سجل append-only لقرارات المراجعة | `doc_code` FK, `verification_status IN ('pending_review','verified','rejected','outdated')`, `reviewer_id`, `review_evidence_url`, `review_notes`, `reviewed_source_fingerprint`, `reviewed_content_sha256` | `DatabaseManager._apply_source_verification()`, `/reviews` |
| `service_chunks` | `ServiceChunkORM` | المقاطع النصية القابلة للاسترجاع | `chunk_id` UK (SHA-256), `document_id` FK (`CASCADE`), `intent_tag`, `chunk_text`, `page_number`, `source_content_sha256` | `HybridRetrievalService`, `rag_service` |
| `document_embeddings` | `DocumentEmbeddingORM` | المتجهات الدلالية (pgvector) | `chunk_id` FK (`CASCADE`), `embedding_model_id`, `dimensions`, `embedding` (`Vector`), `UNIQUE(chunk_id, embedding_model_id)` | `DatabaseManager.search_semantic_chunks()` |
| `users` | `UserORM` | سجل المستخدم المجهول (دون بيانات شخصية) | `user_id` PK, `created_at`, `last_active_at` | `anonymous.py`, `chat_sessions` |
| `anonymous_identities` | `AnonymousIdentityORM` | رموز الـ HttpOnly Cookie المهشّمة | `user_id` PK/FK, `token_hash` UK (SHA-256), `expires_at`, `revoked_at` | `backend/app/security/anonymous.py` |
| `chat_sessions` | `ChatSessionORM` | حالة المحادثة متعددة الأدوار | `session_id` PK, `user_id` FK, `last_intent`, `last_sub_type`, `awaiting_clarification` | `rag_service`, `/api/v1/sessions` |
| `chat_messages` | `ChatMessageORM` | سجل رسائل المحادثة وبيانات التوليد | `session_id` FK, `role`, `decision_type`, `citations_json`, `generation_status`, `generation_model_id`, `retrieval_time_ms`, `total_latency_ms` | `rag_service.process_citizen_query()` |
| `contradiction_flags` | `ContradictionFlagORM` | أعلام تعارض المصادر للمراجعة البشرية | `doc_code_a`, `doc_code_b`, `conflict_description`, `status` | `evidence_validator._detect_contradictions()`, `/contradictions` |
| `user_feedback` | `UserFeedbackORM` | تقييمات المستخدمين للردود | `session_id`, `owner_user_id` FK (`SET NULL`), `rating`, `is_helpful` | `POST /api/v1/feedback` |
| `evaluation_runs` | `EvaluationRunORM` | نتائج تشغيل التقييم المعياري | `run_id`, `dataset_version`, مقاييس الاسترجاع والجودة | `/api/v1/evaluation/run`, `/report` |

---

## 5. تاريخ هجرات Alembic (Migration History)

| التسلسل | Revision ID | الملف (`backend/alembic/versions/`) | التغيير الأساسي |
|---:|---|---|---|
| 1 | `e9eb0c44a753` | `e9eb0c44a753_create_canonical_schema.py` | إنشاء الجداول القياسية أو تبنّي الجداول القديمة بأمان (`downgrade` معطّل عمداً لحماية البيانات). |
| 2 | `6f4a1d2b7c90` | `6f4a1d2b7c90_add_ingestion_provenance.py` | إضافة رقم الصفحة وبصمة المحتوى للمقاطع المستوعبة. |
| 3 | `2d9a74f1c6b8` | `2d9a74f1c6b8_add_source_metadata_fingerprint.py` | إضافة `metadata_fingerprint` على `official_documents`. |
| 4 | `3b6d2f8a91c4` | `3b6d2f8a91c4_add_generation_metadata.py` | إضافة أعمدة هوية وحالة التوليد على `chat_messages`. |
| 5 | `8d4c2b1f6a90` | `8d4c2b1f6a90_add_government_source_registry.py` | إضافة `government_authorities` و `document_content_versions`. |
| 6 | **`9e2f4a7c8b10`** (HEAD) | `9e2f4a7c8b10_add_dual_content_fingerprints.py` | إضافة البصمتين `raw_response_sha256` و `extracted_content_sha256` لفصل ديناميكية HTML عن ثبات النص المستخرج. |

---

## 6. النسخ الاحتياطي الآمن وحظر العمليات التدميرية

**قواعد إلزامية:** يُمنع منعاً باتاً تشغيل `DROP DATABASE` أو `TRUNCATE` أو `docker compose down -v` أو `alembic downgrade` على أي قاعدة بيانات تحتوي بيانات قائمة. احتفظ دائماً بالنسخ الاحتياطية **خارج مجلد Git**.

### مثال إنشاء نسخة احتياطية والتحقق من قراءتها (PowerShell)

```powershell
$backupDir = "C:\HAQI-backups\manual_$(Get-Date -Format 'yyyyMMdd_HHmm')"
New-Item -ItemType Directory -Path $backupDir -Force | Out-Null

# إنشاء نسخة مضغوطة بصيغة PostgreSQL Custom Format
docker exec haqi-postgres-1 pg_dump -U haqi -Fc -f /tmp/haqi_backup.dump haqi_acceptance_20261205
docker cp haqi-postgres-1:/tmp/haqi_backup.dump "$backupDir\haqi_acceptance.dump"
docker exec haqi-postgres-1 rm -f /tmp/haqi_backup.dump

# التحقق من سلامة الأرشيف وتسجيل SHA-256
docker cp "$backupDir\haqi_acceptance.dump" haqi-postgres-1:/tmp/verify.dump
docker exec haqi-postgres-1 pg_restore --list /tmp/verify.dump | Select-Object -First 15
docker exec haqi-postgres-1 rm -f /tmp/verify.dump
Get-FileHash "$backupDir\haqi_acceptance.dump" -Algorithm SHA256
```

### مثال الاستعادة الآمنة في قاعدة بيانات جديدة معزولة

```powershell
docker exec haqi-postgres-1 psql -U haqi -d postgres -c "CREATE DATABASE haqi_restore_test;"
docker cp "$backupDir\haqi_acceptance.dump" haqi-postgres-1:/tmp/restore.dump
docker exec haqi-postgres-1 pg_restore -U haqi -d haqi_restore_test --no-owner /tmp/restore.dump
docker exec haqi-postgres-1 rm -f /tmp/restore.dump
```
