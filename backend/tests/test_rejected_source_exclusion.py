"""Tests ensuring rejected/superseded sources are excluded from all public APIs
while preserved in the authorized admin audit catalog."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_rejected_sources_excluded_from_public_apis_and_preserved_for_admin(
    monkeypatch,
):
    monkeypatch.setenv("ADMIN_AUTH_MODE", "api_key")
    monkeypatch.setenv("ADMIN_API_KEY", "test-rejected-audit-key")

    from main import app, db_manager

    client = TestClient(app)

    # Create a rejected document and a verified replacement document
    rejected_code = "TEST-REJECTED-LEGACY-1"
    verified_code = "TEST-VERIFIED-REPLACEMENT-1"

    db_manager.create_document(
        {
            "doc_code": rejected_code,
            "title": "مصدر قديم مرفوض للاختبار",
            "authority": "وزارة اختبارية",
            "original_url": "https://example.gov.eg/legacy-rejected",
            "document_type": "html",
            "service_category": "خدمات اختبارية",
            "version": "1.0",
        }
    )
    db_manager.record_source_review(
        doc_code=rejected_code,
        verification_status="rejected",
        reviewer_id="qa-reviewer",
        review_notes="SUPERSEDED_BY_CANONICAL_VERIFIED",
        review_evidence_url="https://example.gov.eg/legacy-rejected",
    )

    db_manager.create_document(
        {
            "doc_code": verified_code,
            "title": "مصدر بديل رسمي موثق للاختبار",
            "authority": "وزارة اختبارية",
            "original_url": "https://example.gov.eg/verified-replacement",
            "document_type": "html",
            "service_category": "خدمات اختبارية",
            "version": "2.0",
        }
    )
    db_manager.record_source_review(
        doc_code=verified_code,
        verification_status="verified",
        reviewer_id="qa-reviewer",
        review_notes="Verified official replacement",
        review_evidence_url="https://example.gov.eg/verified-replacement",
    )

    # 1. Public GET /api/v1/documents must exclude rejected records
    public_res = client.get("/api/v1/documents")
    assert public_res.status_code == 200
    public_codes = {d["doc_code"] for d in public_res.json()}
    assert rejected_code not in public_codes
    assert verified_code in public_codes

    # 2. Public GET /api/v1/documents?verified_only=true returns only verified records
    verified_res = client.get("/api/v1/documents?verified_only=true")
    assert verified_res.status_code == 200
    verified_docs = verified_res.json()
    assert all(d["verification_status"] == "verified" for d in verified_docs)
    assert verified_code in {d["doc_code"] for d in verified_docs}
    assert rejected_code not in {d["doc_code"] for d in verified_docs}

    # 3. Admin audit catalog rejects unauthenticated requests (401)
    unauth_admin = client.get("/api/v1/admin/documents")
    assert unauth_admin.status_code == 401

    # 4. Authorized reviewer/admin sees full catalog including rejected audit record
    auth_admin = client.get(
        "/api/v1/admin/documents",
        headers={"X-Admin-Key": "test-rejected-audit-key"},
    )
    assert auth_admin.status_code == 200
    admin_codes = {d["doc_code"] for d in auth_admin.json()}
    assert rejected_code in admin_codes
    assert verified_code in admin_codes
