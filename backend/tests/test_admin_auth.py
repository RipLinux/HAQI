"""Admin routes need the X-Admin-Key header that matches ADMIN_API_KEY."""

from fastapi.testclient import TestClient

from main import app

client = TestClient(app)
ADMIN_ROUTES = [
    ("get", "/api/v1/contradictions"),
    ("post", "/api/v1/evaluation/run"),
    ("get", "/api/v1/evaluation/report"),
]


def test_admin_routes_return_401_without_key(monkeypatch):
    monkeypatch.setenv("ADMIN_API_KEY", "secret")
    for method, path in ADMIN_ROUTES:
        assert getattr(client, method)(path).status_code == 401
        assert getattr(client, method)(path, headers={"X-Admin-Key": "wrong"}).status_code == 401


def test_admin_route_works_with_key(monkeypatch):
    monkeypatch.setenv("ADMIN_API_KEY", "secret")
    res = client.get("/api/v1/contradictions", headers={"X-Admin-Key": "secret"})
    assert res.status_code == 200


def test_admin_routes_disabled_when_key_not_set(monkeypatch):
    monkeypatch.delenv("ADMIN_API_KEY", raising=False)
    res = client.get("/api/v1/contradictions", headers={"X-Admin-Key": "anything"})
    assert res.status_code == 503


def test_public_routes_need_no_key(monkeypatch):
    monkeypatch.setenv("ADMIN_API_KEY", "secret")
    assert client.get("/api/v1/health").status_code == 200
    assert client.get("/api/v1/documents").status_code == 200
