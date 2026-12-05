import sqlite3

import pytest
from fastapi.testclient import TestClient

import main
from app.database import DatabaseManager
from app.source_provenance import SourceVerificationStatus


@pytest.fixture
def database(tmp_path):
    database = DatabaseManager(
        db_path=str(tmp_path / "source-provenance.db"),
        initialize_schema=True,
    )
    database.seed_initial_data()
    return database


def review(database, status, *, evidence_url=None):
    return database.record_source_review(
        doc_code="CSO-NID-2025-V3",
        verification_status=status,
        reviewer_id="reviewer-test",
        review_evidence_url=evidence_url,
        review_notes="Test-only review record.",
    )


def test_seeded_sources_start_pending_without_verification_dates(database):
    documents = database.list_documents()

    assert len(documents) == 11
    assert all(doc["verification_status"] == "pending_review" for doc in documents)
    assert all(not doc["is_official_verified"] for doc in documents)
    assert all(doc["verification_date"] is None for doc in documents)


@pytest.mark.parametrize(
    ("status", "evidence_url", "expected_verified"),
    [
        (SourceVerificationStatus.PENDING_REVIEW, None, False),
        (SourceVerificationStatus.VERIFIED, "https://official.gov.eg/source", True),
        (SourceVerificationStatus.REJECTED, None, False),
        (SourceVerificationStatus.OUTDATED, None, False),
    ],
)
def test_review_lifecycle_states(database, status, evidence_url, expected_verified):
    document = review(database, status, evidence_url=evidence_url)
    chunks = [
        chunk
        for chunk in database.get_all_chunks_with_docs()
        if chunk["doc_code"] == "CSO-NID-2025-V3"
    ]

    assert document["verification_status"] == status.value
    assert document["is_official_verified"] is expected_verified
    assert document["reviewer_id"] == "reviewer-test"
    assert document["reviewed_at"]
    assert document["verification_date"] is None
    assert chunks
    assert all(chunk["is_official_verified"] is expected_verified for chunk in chunks)
    assert all(chunk["verification_status"] == status.value for chunk in chunks)


def test_verified_review_requires_evidence(database):
    with pytest.raises(ValueError, match="Review evidence is required"):
        review(database, SourceVerificationStatus.VERIFIED)


def test_source_metadata_changes_invalidate_an_existing_review(database):
    approved = review(
        database,
        SourceVerificationStatus.VERIFIED,
        evidence_url="https://official.gov.eg/source",
    )
    updated = database.create_document(
        {
            "doc_code": approved["doc_code"],
            "title": approved["title"],
            "authority": approved["authority"],
            "original_url": "https://official.gov.eg/revised-source",
            "publication_date": approved["publication_date"],
            "last_updated": approved["last_updated"],
            "service_category": approved["service_category"],
            "version": approved["version"],
        }
    )

    assert updated["verification_status"] == "pending_review"
    assert updated["is_official_verified"] is False
    assert updated["verification_date"] is None

    restored = database.create_document(
        {
            "doc_code": approved["doc_code"],
            "title": approved["title"],
            "authority": approved["authority"],
            "original_url": approved["original_url"],
            "publication_date": approved["publication_date"],
            "last_updated": "2026-01-01",
            "service_category": approved["service_category"],
            "version": approved["version"],
        }
    )
    assert restored["verification_status"] == "pending_review"


def test_legacy_verified_flag_is_preserved_but_not_trusted(tmp_path):
    database_path = tmp_path / "legacy.db"
    database = DatabaseManager(
        db_path=str(database_path), initialize_schema=True
    )
    database.create_document(
        {
            "doc_code": "LEGACY-1",
            "title": "Legacy source",
            "authority": "Legacy authority",
            "original_url": "https://example.gov.eg/source",
            "publication_date": "",
            "last_updated": "",
            "service_category": "test",
            "version": "1.0",
        }
    )
    with sqlite3.connect(database_path) as connection:
        connection.execute(
            "UPDATE official_documents SET verification_date = ?, "
            "is_official_verified = 1 WHERE doc_code = ?",
            ("2026-01-15", "LEGACY-1"),
        )

    database.seed_initial_data()
    legacy = next(doc for doc in database.list_documents() if doc["doc_code"] == "LEGACY-1")
    with sqlite3.connect(database_path) as connection:
        legacy_id = connection.execute(
            "SELECT id FROM official_documents WHERE doc_code = ?",
            ("LEGACY-1",),
        ).fetchone()[0]
        connection.execute(
            """
            INSERT INTO service_chunks
            (chunk_id, document_id, service_slug, service_name_ar, sub_type, intent_tag,
             chunk_text, steps_json, required_documents_json, eligibility_criteria_json,
             fees_text, processing_time, keywords_ar, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "LEGACY-CHUNK",
                legacy_id,
                "legacy-service",
                "Legacy service",
                "general",
                "legacy",
                "Legacy procedure",
                "[]",
                "[]",
                "[]",
                "",
                "",
                "",
                "2026-01-15",
            ),
        )
    legacy_chunk = next(
        chunk
        for chunk in database.get_all_chunks_with_docs()
        if chunk["chunk_id"] == "LEGACY-CHUNK"
    )

    assert legacy["verification_status"] == "pending_review"
    assert legacy["is_official_verified"] is False
    assert legacy["verification_date"] is None
    assert legacy_chunk["verification_status"] == "pending_review"
    assert legacy_chunk["is_official_verified"] is False
    with sqlite3.connect(database_path) as connection:
        stored = connection.execute(
            "SELECT title, verification_date, is_official_verified "
            "FROM official_documents WHERE doc_code = ?",
            ("LEGACY-1",),
        ).fetchone()
    assert stored == ("Legacy source", "2026-01-15", 1)


def test_registration_cannot_mark_source_verified_and_review_requires_evidence(
    database, monkeypatch
):
    monkeypatch.setattr(main, "db_manager", database)
    monkeypatch.setenv("ADMIN_API_KEY", "test-key")
    client = TestClient(main.app, headers={"X-Admin-Key": "test-key"})

    registered = client.post(
        "/api/v1/documents",
        json={
            "doc_code": "API-SOURCE",
            "title": "API source",
            "authority": "Test authority",
            "original_url": "https://example.gov.eg/source",
            "publication_date": "",
            "last_updated": "",
            "service_category": "test",
            "verification_date": "2026-01-15",
            "is_official_verified": True,
        },
    )
    assert registered.status_code == 200
    assert registered.json()["verification_status"] == "pending_review"
    assert registered.json()["is_official_verified"] is False
    assert registered.json()["verification_date"] is None

    review_path = "/api/v1/documents/API-SOURCE/reviews"
    missing_evidence = client.post(
        review_path,
        json={
            "verification_status": "verified",
            "reviewer_id": "reviewer-test",
            "review_notes": "Checked the source.",
        },
    )
    assert missing_evidence.status_code == 422

    blank_reviewer = client.post(
        review_path,
        json={
            "verification_status": "pending_review",
            "reviewer_id": " ",
            "review_notes": " ",
        },
    )
    assert blank_reviewer.status_code == 422

    verified = client.post(
        review_path,
        json={
            "verification_status": "verified",
            "reviewer_id": "reviewer-test",
            "review_evidence_url": "https://example.gov.eg/source",
            "review_notes": "Test-only evidence record.",
        },
    )
    assert verified.status_code == 200
    assert verified.json()["verification_status"] == "verified"
    assert verified.json()["is_official_verified"] is True
    assert verified.json()["reviewed_at"]
    assert verified.json()["verification_date"] is None

    client.close()
