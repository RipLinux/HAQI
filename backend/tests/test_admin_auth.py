"""Admin routes need the X-Admin-Key header that matches ADMIN_API_KEY."""

import main
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)
ADMIN_ROUTES = [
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
    monkeypatch.setattr(main.db_manager, "create_document", lambda data: data)
    monkeypatch.setattr(main.db_manager, "list_contradiction_flags", lambda: [])
    monkeypatch.setattr(
        main.db_manager,
        "resolve_contradiction_flag",
        lambda **kwargs: {"id": kwargs["flag_id"], "status": "resolved_by_human"},
    )
    monkeypatch.setattr(main.db_manager, "get_latest_evaluation_run", lambda: None)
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
        main.evaluator, "run_benchmark", lambda top_k: metrics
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
    assert client.get("/api/v1/services").status_code == 200
