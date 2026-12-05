import json

import fitz
import pytest
from sqlalchemy import select

from app.database import DatabaseManager
from app.models import DocumentContentVersionORM
from app.modules.ingestion.ingestor import ingest_document_file
from app.services.retrieval_integration import HybridRetrievalService
from app.source_provenance import SourceVerificationStatus


PORTAL = "https://services.example.gov.eg/"
DOMAIN = ["example.gov.eg"]


def _authority(database, *, status="active"):
    return database.register_authority(
        {
            "authority_id": "test-authority",
            "name": "Synthetic Authority",
            "official_domains": DOMAIN,
            "official_portal_url": PORTAL,
            "category": "test",
            "verification_evidence_urls": [PORTAL],
            "status": status,
        }
    )


def _document(database, code, url):
    return database.create_document(
        {
            "doc_code": code,
            "authority_id": "test-authority",
            "title": f"Synthetic {code}",
            "authority": "Synthetic Authority",
            "original_url": url,
            "document_type": "html",
            "service_category": "test",
            "version": "unreported",
        }
    )


def test_authority_and_document_registration_remain_pending(tmp_path):
    database = DatabaseManager(
        db_path=str(tmp_path / "registry.db"), initialize_schema=True
    )
    authority = _authority(database)

    assert authority["authority_id"] == "test-authority"
    assert authority["status"] == "active"
    assert authority["official_domains"] == DOMAIN
    document = _document(database, "SYNTH-1", "https://example.gov.eg/service")
    assert document["verification_status"] == "pending_review"
    assert document["content_sha256"] is None


@pytest.mark.parametrize(
    "authority_data",
    [
        {
            "official_domains": ["*.example.gov.eg"],
            "official_portal_url": PORTAL,
            "verification_evidence_urls": [PORTAL],
        },
        {
            "official_domains": DOMAIN,
            "official_portal_url": "http://example.gov.eg/",
            "verification_evidence_urls": [PORTAL],
        },
        {
            "official_domains": DOMAIN,
            "official_portal_url": PORTAL,
            "verification_evidence_urls": ["https://unrelated.example/evidence"],
        },
    ],
)
def test_authority_registration_rejects_untrusted_domains(tmp_path, authority_data):
    database = DatabaseManager(
        db_path=str(tmp_path / "invalid-authority.db"), initialize_schema=True
    )
    payload = {
        "authority_id": "test-authority",
        "name": "Synthetic Authority",
        "official_domains": DOMAIN,
        "official_portal_url": PORTAL,
        "category": "test",
        "verification_evidence_urls": [PORTAL],
        "status": "inactive",
    }
    payload.update(authority_data)

    with pytest.raises(ValueError):
        database.register_authority(payload)


def test_document_url_must_match_registered_authority(tmp_path):
    database = DatabaseManager(
        db_path=str(tmp_path / "document-domain.db"), initialize_schema=True
    )
    _authority(database)
    with pytest.raises(ValueError, match="allowlist"):
        _document(database, "SYNTH-1", "https://example.gov.eg.evil.test/source")


def test_authority_registry_changes_invalidate_document_review(tmp_path):
    database = DatabaseManager(
        db_path=str(tmp_path / "authority-fingerprint.db"), initialize_schema=True
    )
    _authority(database)
    source_url = "https://example.gov.eg/service"
    _document(database, "SYNTH-1", source_url)
    approved = database.record_source_review(
        "SYNTH-1",
        SourceVerificationStatus.VERIFIED,
        "reviewer-1",
        source_url,
        "Reviewed synthetic authority source.",
    )
    assert approved["verification_status"] == "verified"

    _authority(database, status="inactive")

    current = database.list_documents()[0]
    assert current["verification_status"] == "pending_review"
    assert current["authority_fingerprint"] != approved["authority_fingerprint"]
    with pytest.raises(ValueError, match="authority is active"):
        database.record_source_review(
            "SYNTH-1",
            SourceVerificationStatus.VERIFIED,
            "reviewer-2",
            source_url,
            "Attempted review while authority is inactive.",
        )


def test_ingestion_rechecks_authority_state_before_persisting(tmp_path):
    database = DatabaseManager(
        db_path=str(tmp_path / "authority-race.db"), initialize_schema=True
    )
    authority = _authority(database)
    source_url = "https://example.gov.eg/service"
    _document(database, "SYNTH-1", source_url)
    _authority(database, status="inactive")

    with pytest.raises(ValueError, match="became inactive"):
        database.persist_ingested_chunks(
            "SYNTH-1",
            source_url,
            "a" * 64,
            [
                {
                    "chunk_id": "b" * 64,
                    "chunk_text": "Synthetic chunk text.",
                    "page_number": 1,
                }
            ],
            expected_authority_fingerprint=authority["verification_fingerprint"],
        )


def test_changed_content_requires_review_and_old_chunks_are_not_trusted(tmp_path):
    database = DatabaseManager(
        db_path=str(tmp_path / "document-versions.db"), initialize_schema=True
    )
    _authority(database)
    source_url = "https://example.gov.eg/service"
    _document(database, "SYNTH-1", source_url)
    html_path = tmp_path / "service.html"
    html_path.write_text(
        "<main><p>تجديد الخدمة يتطلب تقديم المستند الرسمي إلى الجهة المختصة.</p>"
        "<p>يجب مراجعة الشروط المنشورة قبل التقديم.</p></main>",
        encoding="utf-8",
    )

    first = ingest_document_file(database, "SYNTH-1", html_path, source_url)
    approved = database.record_source_review(
        "SYNTH-1",
        SourceVerificationStatus.VERIFIED,
        "reviewer-1",
        source_url,
        "Reviewed synthetic fixture content.",
    )
    assert approved["verification_status"] == "verified"

    html_path.write_text(
        "<main><p>تجديد الخدمة يتطلب تقديم مستندات إضافية إلى الجهة المختصة.</p>"
        "<p>يجب مراجعة الشروط الجديدة المنشورة قبل التقديم.</p></main>",
        encoding="utf-8",
    )
    second = ingest_document_file(database, "SYNTH-1", html_path, source_url)
    assert second.source_content_sha256 != first.source_content_sha256
    assert database.list_documents()[0]["verification_status"] == "pending_review"

    database.record_source_review(
        "SYNTH-1",
        SourceVerificationStatus.VERIFIED,
        "reviewer-2",
        source_url,
        "Reviewed the changed synthetic fixture.",
    )
    chunks = [
        chunk
        for chunk in database.get_all_chunks_with_docs()
        if chunk["doc_code"] == "SYNTH-1"
    ]
    assert {chunk["source_content_sha256"] for chunk in chunks} == {
        first.source_content_sha256,
        second.source_content_sha256,
    }
    eligible = [
        chunk
        for chunk in chunks
        if HybridRetrievalService._is_verified_active_source(chunk)
    ]
    assert [chunk["chunk_id"] for chunk in eligible] == list(second.chunk_ids)

    with database._session_scope() as session:
        versions = list(
            session.scalars(
                select(DocumentContentVersionORM)
                .where(DocumentContentVersionORM.doc_code == "SYNTH-1")
                .order_by(DocumentContentVersionORM.id)
            )
        )
    assert len(versions) == 2
    assert [version.is_current for version in versions] == [False, True]
    assert all(
        json.loads(version.extraction_quality_json)["manual_review_required"]
        for version in versions
    )


def test_exact_duplicate_document_content_is_detected(tmp_path):
    database = DatabaseManager(
        db_path=str(tmp_path / "duplicate.db"), initialize_schema=True
    )
    _authority(database)
    source_one = "https://example.gov.eg/one"
    source_two = "https://example.gov.eg/two"
    _document(database, "SYNTH-1", source_one)
    _document(database, "SYNTH-2", source_two)
    html_path = tmp_path / "same.html"
    html_path.write_text("<main><p>Same synthetic source content.</p></main>", encoding="utf-8")
    ingest_document_file(database, "SYNTH-1", html_path, source_one)

    with pytest.raises(ValueError, match="Exact duplicate content"):
        ingest_document_file(database, "SYNTH-2", html_path, source_two)


def test_html_extraction_reports_encoding_and_arabic_quality(tmp_path):
    database = DatabaseManager(
        db_path=str(tmp_path / "quality.db"), initialize_schema=True
    )
    database.create_document(
        {
            "doc_code": "QUALITY",
            "title": "Synthetic HTML",
            "authority": "Synthetic Authority",
            "original_url": "https://example.gov.eg/quality",
            "service_category": "test",
        }
    )
    html_path = tmp_path / "quality.html"
    html_path.write_bytes(
        b"<main><p>\xd8\xa7\xd9\x84\xd8\xae\xd8\xaf\xd9\x85\xd8\xa9 "
        b"\xff contains an invalid byte and enough supporting text.</p></main>"
    )

    result = ingest_document_file(
        database,
        "QUALITY",
        html_path,
        "https://example.gov.eg/quality",
    )

    assert result.extraction_quality["replacement_character_count"] == 1
    assert result.extraction_quality["arabic_character_count"] > 0
    assert result.extraction_quality["reading_order_review_required"] is True
    assert result.extraction_quality["manual_review_required"] is True


def test_pdf_quality_flags_empty_pages_and_preserves_page_numbers(tmp_path):
    database = DatabaseManager(
        db_path=str(tmp_path / "pdf-quality.db"), initialize_schema=True
    )
    database.create_document(
        {
            "doc_code": "SYNTH-PDF",
            "title": "Synthetic PDF",
            "authority": "Synthetic Authority",
            "original_url": "https://example.gov.eg/pdf",
            "service_category": "test",
        }
    )
    pdf_path = tmp_path / "synthetic.pdf"
    pdf = fitz.open()
    pdf.new_page().insert_text((72, 72), "Official synthetic text for extraction review.")
    pdf.new_page()
    pdf.save(pdf_path)
    pdf.close()

    result = ingest_document_file(
        database, "SYNTH-PDF", pdf_path, "https://example.gov.eg/pdf"
    )

    assert result.extraction_quality["page_count"] == 2
    assert result.extraction_quality["suspected_ocr_pages"] == [2]
    assert {chunk["page_number"] for chunk in database.get_all_chunks_with_docs()} == {1}


def test_oversized_and_mislabeled_files_are_rejected(tmp_path):
    database = DatabaseManager(
        db_path=str(tmp_path / "file-limits.db"), initialize_schema=True
    )
    _authority(database)
    _document(database, "SYNTH-1", "https://example.gov.eg/file")
    oversized = tmp_path / "oversized.html"
    oversized.write_bytes(b"x" * (25 * 1024 * 1024 + 1))
    with pytest.raises(ValueError, match="25 MiB"):
        ingest_document_file(
            database, "SYNTH-1", oversized, "https://example.gov.eg/file"
        )

    mislabeled = tmp_path / "bad.pdf"
    mislabeled.write_text("<main>not a PDF</main>", encoding="utf-8")
    with pytest.raises(ValueError, match="signature"):
        ingest_document_file(
            database, "SYNTH-1", mislabeled, "https://example.gov.eg/file"
        )


def test_dynamic_html_tokens_with_identical_extracted_text_preserve_review(tmp_path):
    database = DatabaseManager(
        db_path=str(tmp_path / "dual-fingerprint-dynamic.db"), initialize_schema=True
    )
    _authority(database)
    source_url = "https://example.gov.eg/takaful"
    _document(database, "MOSS-DYN", source_url)

    html_path = tmp_path / "page.html"
    html_path.write_text(
        "<html><head><meta name='csrf-token' content='token-aaa-111'></head>"
        "<body><script>var ts = 1700000001;</script>"
        "<main><p>القيمة التقديرية لدخل الأسرة 1800 جنية شهريا بتاريخ 2025-01-15.</p></main>"
        "</body></html>",
        encoding="utf-8",
    )
    first = ingest_document_file(database, "MOSS-DYN", html_path, source_url)
    approved = database.record_source_review(
        "MOSS-DYN",
        SourceVerificationStatus.VERIFIED,
        "reviewer-1",
        source_url,
        "Reviewed extracted Arabic text against official page.",
    )
    assert approved["verification_status"] == "verified"

    # Re-fetch with different dynamic HTML token/script, identical extracted text
    html_path.write_text(
        "<html><head><meta name='csrf-token' content='token-bbb-999'></head>"
        "<body><script>var ts = 1799999999;</script>"
        "<main><p>القيمة التقديرية لدخل الأسرة 1800 جنية شهريا بتاريخ 2025-01-15.</p></main>"
        "</body></html>",
        encoding="utf-8",
    )
    second = ingest_document_file(database, "MOSS-DYN", html_path, source_url)

    assert second.raw_response_sha256 != first.raw_response_sha256
    assert second.extracted_content_sha256 == first.extracted_content_sha256
    assert second.chunks_inserted == 0

    current_doc = [d for d in database.list_documents() if d["doc_code"] == "MOSS-DYN"][0]
    assert current_doc["verification_status"] == "verified"
    assert current_doc["raw_response_sha256"] == second.raw_response_sha256
    assert current_doc["extracted_content_sha256"] == first.extracted_content_sha256

    with database._session_scope() as session:
        versions = list(
            session.scalars(
                select(DocumentContentVersionORM)
                .where(DocumentContentVersionORM.doc_code == "MOSS-DYN")
                .order_by(DocumentContentVersionORM.id)
            )
        )
    assert len(versions) == 2
    assert [v.raw_response_sha256 for v in versions] == [
        first.raw_response_sha256,
        second.raw_response_sha256,
    ]
    assert {v.extracted_content_sha256 for v in versions} == {
        first.extracted_content_sha256
    }
    assert [v.is_current for v in versions] == [False, True]


@pytest.mark.parametrize(
    ("label", "updated_paragraph"),
    [
        (
            "monetary_amount",
            "القيمة التقديرية لدخل الأسرة 2000 جنية شهريا بتاريخ 2025-01-15 مع تقديم قيد عائلي مميكن.",
        ),
        (
            "date_change",
            "القيمة التقديرية لدخل الأسرة 1800 جنية شهريا بتاريخ 2026-01-15 مع تقديم قيد عائلي مميكن.",
        ),
        (
            "arabic_requirement",
            "القيمة التقديرية لدخل الأسرة 1800 جنية شهريا بتاريخ 2025-01-15 مع تقديم شهادة دخل معتمدة.",
        ),
    ],
)
def test_semantic_content_changes_invalidate_review_and_exclude_old_chunks(
    tmp_path, label, updated_paragraph
):
    database = DatabaseManager(
        db_path=str(tmp_path / f"semantic-{label}.db"), initialize_schema=True
    )
    _authority(database)
    source_url = "https://example.gov.eg/takaful"
    _document(database, "MOSS-SEM", source_url)

    html_path = tmp_path / "page.html"
    html_path.write_text(
        "<main><p>القيمة التقديرية لدخل الأسرة 1800 جنية شهريا بتاريخ 2025-01-15 مع تقديم قيد عائلي مميكن.</p></main>",
        encoding="utf-8",
    )
    first = ingest_document_file(database, "MOSS-SEM", html_path, source_url)
    approved = database.record_source_review(
        "MOSS-SEM",
        SourceVerificationStatus.VERIFIED,
        "reviewer-1",
        source_url,
        "Initial verified review.",
    )
    assert approved["verification_status"] == "verified"

    html_path.write_text(f"<main><p>{updated_paragraph}</p></main>", encoding="utf-8")
    second = ingest_document_file(database, "MOSS-SEM", html_path, source_url)

    assert second.extracted_content_sha256 != first.extracted_content_sha256
    current_doc = [d for d in database.list_documents() if d["doc_code"] == "MOSS-SEM"][0]
    assert current_doc["verification_status"] == "pending_review"
    eligible = [
        chunk
        for chunk in database.get_all_chunks_with_docs()
        if chunk["doc_code"] == "MOSS-SEM"
        and HybridRetrievalService._is_verified_active_source(chunk)
    ]
    assert eligible == []


def test_document_and_authority_metadata_changes_invalidate_verified_dual_fingerprint(
    tmp_path,
):
    database = DatabaseManager(
        db_path=str(tmp_path / "meta-invalidate.db"), initialize_schema=True
    )
    _authority(database)
    source_url = "https://example.gov.eg/meta"
    _document(database, "MOSS-META", source_url)

    html_path = tmp_path / "page.html"
    html_path.write_text(
        "<main><p>شروط التقديم للخدمة الرسمية وفق الضوابط المعلنة.</p></main>",
        encoding="utf-8",
    )
    ingest_document_file(database, "MOSS-META", html_path, source_url)
    approved = database.record_source_review(
        "MOSS-META",
        SourceVerificationStatus.VERIFIED,
        "reviewer-1",
        source_url,
        "Verified baseline.",
    )
    assert approved["verification_status"] == "verified"

    # 1. Document metadata change (version update) invalidates review
    database.create_document(
        {
            "doc_code": "MOSS-META",
            "authority_id": "test-authority",
            "title": "Synthetic MOSS-META",
            "authority": "Synthetic Authority",
            "original_url": source_url,
            "document_type": "html",
            "service_category": "test",
            "version": "2.0",
        }
    )
    doc_after_meta = [
        d for d in database.list_documents() if d["doc_code"] == "MOSS-META"
    ][0]
    assert doc_after_meta["verification_status"] == "pending_review"

    # Re-verify, then change authority metadata (add another domain) -> invalidates review
    reapproved = database.record_source_review(
        "MOSS-META",
        SourceVerificationStatus.VERIFIED,
        "reviewer-1",
        source_url,
        "Re-verified after version update.",
    )
    assert reapproved["verification_status"] == "verified"

    database.register_authority(
        {
            "authority_id": "test-authority",
            "name": "Synthetic Authority",
            "official_domains": ["example.gov.eg", "alt.example.gov.eg"],
            "official_portal_url": PORTAL,
            "category": "test",
            "verification_evidence_urls": [PORTAL],
            "status": "active",
        }
    )
    doc_after_auth = [
        d for d in database.list_documents() if d["doc_code"] == "MOSS-META"
    ][0]
    assert doc_after_auth["verification_status"] == "pending_review"


def test_review_package_and_stale_fingerprint_conflict(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient
    import main as main_module

    database = DatabaseManager(
        db_path=str(tmp_path / "review-ui.db"), initialize_schema=True
    )
    _authority(database)
    source_url = "https://example.gov.eg/service-review"
    _document(database, "REV-1", source_url)
    html_path = tmp_path / "service.html"
    html_path.write_text(
        "<main><p>شروط التقديم للخدمة الرسمية النسخة الأولى.</p></main>",
        encoding="utf-8",
    )
    first = ingest_document_file(database, "REV-1", html_path, source_url)

    monkeypatch.setenv("ADMIN_API_KEY", "test-secret-review-key")
    monkeypatch.setattr(main_module, "db_manager", database)

    def _override_session():
        yield None

    main_module.app.dependency_overrides[main_module.get_db_session] = _override_session
    try:
        client = TestClient(main_module.app)

        # Review package must require admin key
        unauth = client.get("/api/v1/documents/REV-1/review-package")
        assert unauth.status_code == 401

        # Authorized review package returns document, chunks, and history
        pkg = client.get(
            "/api/v1/documents/REV-1/review-package",
            headers={"X-Admin-Key": "test-secret-review-key"},
        )
        assert pkg.status_code == 200
        payload = pkg.json()
        assert payload["document"]["doc_code"] == "REV-1"
        assert payload["document"]["verification_status"] == "pending_review"
        assert payload["document"]["extracted_content_sha256"] == first.extracted_content_sha256
        assert len(payload["chunks"]) == 1

        # Simulate content change while reviewer had the page open
        html_path.write_text(
            "<main><p>شروط التقديم للخدمة الرسمية النسخة الثانية المعدلة.</p></main>",
            encoding="utf-8",
        )
        second = ingest_document_file(database, "REV-1", html_path, source_url)
        assert second.extracted_content_sha256 != first.extracted_content_sha256

        # Submitting review with stale fingerprint must return HTTP 409 Conflict
        stale_resp = client.post(
            "/api/v1/documents/REV-1/reviews",
            headers={"X-Admin-Key": "test-secret-review-key"},
            json={
                "verification_status": "verified",
                "reviewer_id": "owner-audit-label",
                "review_evidence_url": source_url,
                "review_notes": "Checked first version.",
                "expected_content_sha256": first.extracted_content_sha256,
            },
        )
        assert stale_resp.status_code == 409

        # Submitting with current fingerprint succeeds
        fresh_resp = client.post(
            "/api/v1/documents/REV-1/reviews",
            headers={"X-Admin-Key": "test-secret-review-key"},
            json={
                "verification_status": "verified",
                "reviewer_id": "owner-audit-label",
                "review_evidence_url": source_url,
                "review_notes": "Checked updated version against official page.",
                "expected_content_sha256": second.extracted_content_sha256,
            },
        )
        assert fresh_resp.status_code == 200
        assert fresh_resp.json()["verification_status"] == "verified"
    finally:
        main_module.app.dependency_overrides.clear()
