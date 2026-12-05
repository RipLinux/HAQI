import os
import sqlite3
import subprocess
import sys
from pathlib import Path

from app.source_provenance import source_metadata_fingerprint


BACKEND_ROOT = Path(__file__).resolve().parents[1]


def _upgrade(database_url: str) -> None:
    environment = os.environ.copy()
    environment["DATABASE_URL"] = database_url
    environment["ENVIRONMENT"] = "test"
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "alembic",
            "-c",
            "alembic.ini",
            "upgrade",
            "head",
        ],
        cwd=BACKEND_ROOT,
        env=environment,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert result.returncode == 0, result.stderr


def test_fresh_sqlite_database_migrates_with_model_agnostic_vector_column(tmp_path):
    database_path = (tmp_path / "fresh.db").as_posix()
    database_url = f"sqlite:///{database_path}"

    _upgrade(database_url)

    with sqlite3.connect(database_path) as connection:
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
        embedding_sql = connection.execute(
            "SELECT sql FROM sqlite_master WHERE name = 'document_embeddings'"
        ).fetchone()[0]
        revision = connection.execute(
            "SELECT version_num FROM alembic_version"
        ).fetchone()[0]

    assert {
        "official_documents",
        "service_chunks",
        "source_review_events",
        "anonymous_identities",
        "chat_sessions",
        "document_embeddings",
        "government_authorities",
        "document_content_versions",
    }.issubset(tables)
    assert "VECTOR" in embedding_sql.upper()
    assert "384" not in embedding_sql
    assert revision == "9e2f4a7c8b10"
    assert {
        row[1]
        for row in connection.execute("PRAGMA table_info(chat_messages)")
    }.issuperset({"generation_metadata_json"})
    assert {
        row[1]
        for row in connection.execute("PRAGMA table_info(service_chunks)")
    }.issuperset({"page_number", "source_content_sha256"})
    assert {
        row[1]
        for row in connection.execute("PRAGMA table_info(official_documents)")
    }.issuperset(
        {
            "authority_id",
            "authority_fingerprint",
            "document_type",
            "discovered_at",
            "content_sha256",
            "raw_response_sha256",
            "extracted_content_sha256",
            "extraction_quality_json",
        }
    )
    assert {
        row[1]
        for row in connection.execute("PRAGMA table_info(document_content_versions)")
    }.issuperset({"raw_response_sha256", "extracted_content_sha256"})


def test_existing_schema_upgrade_preserves_documents_chunks_and_reviews(tmp_path):
    database_path = tmp_path / "legacy.db"
    database_url = f"sqlite:///{database_path.as_posix()}"
    document = {
        "doc_code": "PRESERVE-1",
        "title": "Existing title",
        "authority": "Existing authority",
        "original_url": "https://example.gov.eg/source",
        "publication_date": "2025-01-01",
        "last_updated": "2025-02-01",
        "service_category": "existing",
        "version": "2",
    }
    fingerprint = source_metadata_fingerprint(document)

    with sqlite3.connect(database_path) as connection:
        connection.executescript(
            """
            CREATE TABLE official_documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                doc_code TEXT UNIQUE NOT NULL,
                title TEXT NOT NULL,
                authority TEXT NOT NULL,
                original_url TEXT NOT NULL,
                publication_date TEXT NOT NULL,
                last_updated TEXT NOT NULL,
                service_category TEXT NOT NULL,
                verification_date TEXT NOT NULL,
                version TEXT NOT NULL DEFAULT '1.0',
                is_official_verified INTEGER NOT NULL DEFAULT 0,
                status TEXT NOT NULL DEFAULT 'active',
                created_at TEXT NOT NULL
            );
            CREATE TABLE service_chunks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chunk_id TEXT UNIQUE NOT NULL,
                document_id INTEGER NOT NULL,
                service_slug TEXT NOT NULL,
                service_name_ar TEXT NOT NULL,
                sub_type TEXT NOT NULL DEFAULT 'general',
                intent_tag TEXT NOT NULL,
                chunk_text TEXT NOT NULL,
                steps_json TEXT NOT NULL,
                required_documents_json TEXT NOT NULL,
                eligibility_criteria_json TEXT NOT NULL,
                fees_text TEXT,
                processing_time TEXT,
                keywords_ar TEXT,
                created_at TEXT NOT NULL
            );
            CREATE TABLE users (
                user_id TEXT PRIMARY KEY,
                role TEXT NOT NULL,
                preferred_dialect TEXT NOT NULL,
                created_at TEXT NOT NULL,
                last_active_at TEXT NOT NULL
            );
            CREATE TABLE chat_sessions (
                session_id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                pending_intent TEXT,
                pending_service_slug TEXT,
                awaiting_clarification INTEGER NOT NULL DEFAULT 0,
                clarification_options_json TEXT DEFAULT '[]',
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            CREATE TABLE chat_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                role TEXT NOT NULL,
                message_text TEXT NOT NULL,
                detected_intent TEXT,
                rewritten_query TEXT,
                decision_type TEXT,
                confidence_score REAL,
                citations_json TEXT,
                retrieval_time_ms REAL,
                total_latency_ms REAL,
                created_at TEXT NOT NULL
            );
            CREATE TABLE user_feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                message_id INTEGER,
                rating INTEGER NOT NULL,
                is_helpful INTEGER NOT NULL DEFAULT 1,
                comment TEXT,
                created_at TEXT NOT NULL
            );
            CREATE TABLE source_review_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                doc_code TEXT NOT NULL,
                verification_status TEXT NOT NULL,
                reviewer_id TEXT,
                review_evidence_url TEXT,
                review_notes TEXT,
                reviewed_source_fingerprint TEXT NOT NULL,
                reviewed_at TEXT NOT NULL
            );
            CREATE TABLE contradiction_flags (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                query_text TEXT NOT NULL,
                doc_code_a TEXT NOT NULL,
                doc_code_b TEXT NOT NULL,
                conflict_description TEXT NOT NULL,
                status TEXT NOT NULL,
                resolution_notes TEXT,
                created_at TEXT NOT NULL,
                resolved_at TEXT
            );
            CREATE TABLE evaluation_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id TEXT UNIQUE NOT NULL,
                dataset_version TEXT NOT NULL,
                total_cases INTEGER NOT NULL,
                recall_at_k REAL NOT NULL,
                mrr REAL NOT NULL,
                ndcg_at_k REAL NOT NULL,
                faithfulness REAL NOT NULL,
                answer_accuracy REAL NOT NULL,
                citation_precision REAL NOT NULL,
                abstention_quality REAL NOT NULL,
                unsupported_claim_rate REAL NOT NULL,
                avg_retrieval_time_ms REAL NOT NULL,
                avg_response_latency_ms REAL NOT NULL,
                detailed_results_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            """
        )
        connection.execute(
            """
            INSERT INTO official_documents
            (doc_code, title, authority, original_url, publication_date, last_updated,
             service_category, verification_date, version, is_official_verified, status,
             created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1, 'active', '2025-01-01')
            """,
            (
                document["doc_code"],
                document["title"],
                document["authority"],
                document["original_url"],
                document["publication_date"],
                document["last_updated"],
                document["service_category"],
                "legacy-date",
                document["version"],
            ),
        )
        connection.execute(
            """
            INSERT INTO service_chunks
            (chunk_id, document_id, service_slug, service_name_ar, sub_type, intent_tag,
             chunk_text, steps_json, required_documents_json, eligibility_criteria_json,
             fees_text, processing_time, keywords_ar, created_at)
            VALUES ('KEEP-CHUNK', 1, 'keep', 'Keep', 'general', 'keep', 'Keep text',
                    '[]', '[]', '[]', '', '', '', '2025-01-01')
            """
        )
        connection.execute(
            """
            INSERT INTO source_review_events
            (doc_code, verification_status, reviewer_id, review_evidence_url,
             review_notes, reviewed_source_fingerprint, reviewed_at)
            VALUES (?, 'verified', 'reviewer-1', 'https://example.gov.eg/evidence',
                    'Reviewed', ?, '2025-02-02T00:00:00+00:00')
            """,
            (document["doc_code"], fingerprint),
        )
        connection.execute(
            """
            INSERT INTO users
            (user_id, role, preferred_dialect, created_at, last_active_at)
            VALUES ('legacy-owner', 'citizen', 'ar-EG', '2025-01-01', '2025-01-01')
            """
        )
        connection.execute(
            """
            INSERT INTO chat_sessions
            (session_id, user_id, created_at, updated_at)
            VALUES ('legacy-session', 'legacy-owner', '2025-01-01', '2025-01-01')
            """
        )
        connection.execute(
            """
            INSERT INTO user_feedback
            (session_id, rating, is_helpful, created_at)
            VALUES ('legacy-session', 5, 1, '2025-01-01')
            """
        )

    _upgrade(database_url)
    _upgrade(database_url)

    with sqlite3.connect(database_path) as connection:
        document_row = connection.execute(
            "SELECT id, doc_code, title, verification_date, is_official_verified "
            "FROM official_documents WHERE doc_code = 'PRESERVE-1'"
        ).fetchone()
        chunk_row = connection.execute(
            "SELECT id, chunk_id, document_id, chunk_text FROM service_chunks"
        ).fetchone()
        review_row = connection.execute(
            "SELECT doc_code, verification_status, reviewer_id, "
            "reviewed_source_fingerprint FROM source_review_events"
        ).fetchone()
        feedback_owner = connection.execute(
            "SELECT owner_user_id FROM user_feedback WHERE session_id = 'legacy-session'"
        ).fetchone()[0]
        session_columns = {
            row[1] for row in connection.execute("PRAGMA table_info(chat_sessions)")
        }
        feedback_columns = {
            row[1] for row in connection.execute("PRAGMA table_info(user_feedback)")
        }

    assert document_row == (1, "PRESERVE-1", "Existing title", "legacy-date", 1)
    assert chunk_row == (1, "KEEP-CHUNK", 1, "Keep text")
    assert review_row == ("PRESERVE-1", "verified", "reviewer-1", fingerprint)
    assert feedback_owner == "legacy-owner"
    assert {"last_intent", "last_sub_type"}.issubset(session_columns)
    assert "owner_user_id" in feedback_columns
