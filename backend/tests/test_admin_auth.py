"""Admin routes need the X-Admin-Key header that matches ADMIN_API_KEY."""

import main
from fastapi.testclient import TestClient
from app.modules.ingestion.ingestor import IngestionResult

from main import app

client = TestClient(app)
ADMIN_ROUTES = [
    ("post", "/api/v1/authorities", {
        "authority_id": "auth-test-authority",
        "name": "Test authority",
        "official_domains": ["example.gov.eg"],
        "official_portal_url": "https://example.gov.eg/",
        "category": "test",
        "verification_evidence_urls": ["https://example.gov.eg/about"],
        "status": "inactive",
    }),
    ("post", "/api/v1/documents", {
        "doc_code": "AUTH-TEST",
        "title": "Auth test",
        "authority": "Test authority",
        "original_url": "https://example.org/auth-test",
        "publication_date": "2026-01-01",
        "last_updated": "2026-01-01",
        "service_category": "test",
        "verification_date": "2026-01-01",
    }),
    ("post", "/api/v1/documents/AUTH-TEST/reviews", {
        "verification_status": "verified",
        "reviewer_id": "test-reviewer",
        "review_evidence_url": "https://example.org/auth-test",
        "review_notes": "Test review record.",
    }),
    ("post", "/api/v1/documents/AUTH-INGEST/ingest", None),
    ("post", "/api/v1/validate", {"question": "إجراءات بطاقة الرقم القومي؟"}),
    ("get", "/api/v1/contradictions", None),
    ("post", "/api/v1/contradictions/1/resolve", {
        "resolution_notes": "Reviewed",
        "preferred_doc_code": "AUTH-TEST",
    }),
    ("post", "/api/v1/evaluation/run", None),
    ("get", "/api/v1/evaluation/report", None),
]


def _request(method, path, payload=None, headers=None):
    kwargs = {}
    if payload is not None:
        kwargs["json"] = payload
    if headers is not None:
        kwargs["headers"] = headers
    return client.request(method.upper(), path, **kwargs)


def test_admin_routes_reject_missing_and_invalid_keys(monkeypatch):
    monkeypatch.setenv("ADMIN_API_KEY", "secret")
    for method, path, payload in ADMIN_ROUTES:
        assert _request(method, path, payload).status_code == 401
        assert _request(
            method, path, payload, headers={"X-Admin-Key": "wrong"}
        ).status_code == 401


def test_all_admin_routes_work_with_valid_key(monkeypatch):
    monkeypatch.setenv("ADMIN_API_KEY", "secret")
    monkeypatch.setattr(main.db_manager, "create_document", lambda data, **kwargs: data)
    monkeypatch.setattr(
        main.db_manager,
        "register_authority",
        lambda data, **kwargs: {
            **data,
            "verification_fingerprint": "a" * 64,
            "created_at": None,
        },
    )
    monkeypatch.setattr(
        main,
        "ingest_registered_source",
        lambda database, doc_code: IngestionResult(
            doc_code=doc_code,
            source_content_sha256="b" * 64,
            chunk_ids=("c" * 64,),
            chunks_inserted=1,
            embeddings_persisted=0,
            extraction_quality={},
        ),
    )
    monkeypatch.setattr(
        main.db_manager,
        "record_source_review",
        lambda **kwargs: {
            "doc_code": kwargs["doc_code"],
            "title": "Auth test",
            "authority": "Test authority",
            "original_url": "https://example.org/auth-test",
            "publication_date": "2026-01-01",
            "last_updated": "2026-01-01",
            "service_category": "test",
            "verification_status": "verified",
            "is_official_verified": True,
            "reviewed_at": "2026-01-01T00:00:00Z",
            "reviewer_id": kwargs["reviewer_id"],
            "review_evidence_url": kwargs["review_evidence_url"],
            "review_notes": kwargs["review_notes"],
            "verification_date": "2026-01-01T00:00:00Z",
            "version": "1.0",
            "status": "active",
        },
    )
    monkeypatch.setattr(
        main.db_manager, "list_contradiction_flags", lambda **kwargs: []
    )
    monkeypatch.setattr(
        main.db_manager,
        "resolve_contradiction_flag",
        lambda **kwargs: {"id": kwargs["flag_id"], "status": "resolved_by_human"},
    )
    monkeypatch.setattr(
        main.db_manager, "get_latest_evaluation_run", lambda **kwargs: None
    )
    monkeypatch.setattr(
        main.retrieval_service, "retrieve_and_rerank", lambda **kwargs: []
    )
    metrics = {
        "run_id": "auth-test",
        "dataset_version": "test",
        "total_cases": 0,
        "recall_at_k": 0,
        "mrr": 0,
        "ndcg_at_k": 0,
        "faithfulness": 0,
        "answer_accuracy": 0,
        "citation_precision": 0,
        "abstention_quality": 0,
        "unsupported_claim_rate": 0,
        "avg_retrieval_time_ms": 0,
        "avg_response_latency_ms": 0,
    }
    monkeypatch.setattr(
        main.evaluator, "run_benchmark", lambda top_k, **kwargs: metrics
    )

    for method, path, payload in ADMIN_ROUTES:
        response = _request(
            method,
            path,
            payload,
            headers={"X-Admin-Key": "secret"},
        )
        assert response.status_code == 200, (method, path, response.text)


def test_admin_routes_disabled_when_key_not_set(monkeypatch):
    monkeypatch.delenv("ADMIN_API_KEY", raising=False)
    for method, path, payload in ADMIN_ROUTES:
        assert _request(
            method, path, payload, headers={"X-Admin-Key": "anything"}
        ).status_code == 503


def test_public_routes_need_no_key(monkeypatch):
    monkeypatch.setenv("ADMIN_API_KEY", "secret")
    assert client.get("/api/v1/health").status_code == 200
    assert client.get("/api/v1/documents").status_code == 200
    assert client.get("/api/v1/authorities").status_code == 200
    assert client.get("/api/v1/services").status_code == 200
