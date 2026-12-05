"""Automated Device A tests for Ollama local and OpenAI-compatible API LLM providers."""

import json

import httpx
import pytest
from fastapi.testclient import TestClient

import main as main_module
from app.core.config import Settings, get_settings
from app.modules.rag.llm import (
    LLMAuthError,
    LLMConfigurationError,
    LLMConnectionError,
    LLMProviderError,
    LLMTimeoutError,
    OllamaLocalProvider,
    OpenAICompatibleAPIProvider,
    create_llm_provider,
    sanitize_base_url,
)


def _mock_client(handler) -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_ollama_local_provider_generates_without_api_key():
    captured_headers: dict[str, str] = {}
    captured_body: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal captured_headers, captured_body
        captured_headers = dict(request.headers)
        captured_body = json.loads(request.content.decode("utf-8"))
        assert request.url == httpx.URL("http://127.0.0.1:11434/api/chat")
        return httpx.Response(
            200,
            json={
                "model": "qwen3.5:2b-q4_K_M",
                "message": {
                    "role": "assistant",
                    "content": "يشترط حضور الأطفال بنسبة 80% [E1].",
                },
            },
        )

    provider = OllamaLocalProvider(
        base_url="http://127.0.0.1:11434/v1",
        model_id="qwen3.5:2b-q4_K_M",
        max_output_tokens=256,
        http_client=_mock_client(handler),
    )
    output = provider.generate("System prompt", "ما هي نسبة حضور الأطفال؟")

    assert output == "يشترط حضور الأطفال بنسبة 80% [E1]."
    assert provider.model_version == "qwen3.5:2b-q4_K_M"
    assert "authorization" not in {k.lower() for k in captured_headers}
    assert captured_body["model"] == "qwen3.5:2b-q4_K_M"
    assert captured_body["stream"] is False
    assert captured_body["think"] is False
    assert captured_body["options"]["num_predict"] == 256
    assert captured_body["options"]["num_ctx"] == 4096


def test_ollama_health_check_detects_available_and_missing_models():
    def handler_ok(request: httpx.Request) -> httpx.Response:
        assert request.url == httpx.URL("http://127.0.0.1:11434/v1/models")
        return httpx.Response(
            200,
            json={"data": [{"id": "qwen3.5:2b-q4_K_M"}, {"id": "qwen3.5:0.8b"}]},
        )

    provider_ok = OllamaLocalProvider(
        model_id="qwen3.5:2b-q4_K_M",
        http_client=_mock_client(handler_ok),
    )
    status_ok = provider_ok.health_check()
    assert status_ok.reachable is True
    assert status_ok.model_available is True
    assert status_ok.available_models_count == 2
    assert status_ok.error_code is None

    provider_missing = OllamaLocalProvider(
        model_id="qwen3.5:9b-q4_K_M",
        http_client=_mock_client(handler_ok),
    )
    status_missing = provider_missing.health_check()
    assert status_missing.reachable is True
    assert status_missing.model_available is False
    assert status_missing.error_code == "model_not_found"


@pytest.mark.parametrize(
    ("exc_factory", "expected_error"),
    [
        (lambda req: (_ for _ in ()).throw(httpx.ReadTimeout("timed out", request=req)), LLMTimeoutError),
        (lambda req: (_ for _ in ()).throw(httpx.ConnectError("refused", request=req)), LLMConnectionError),
        (lambda req: httpx.Response(200, content=b"{not-valid-json"), LLMProviderError),
        (lambda req: httpx.Response(200, json={"choices": []}), LLMProviderError),
        (lambda req: httpx.Response(200, json={"choices": [{"message": {"content": "   "}}]}), LLMProviderError),
        (lambda req: httpx.Response(503, text="service unavailable"), LLMProviderError),
    ],
)
def test_ollama_error_and_malformed_response_handling(exc_factory, expected_error):
    provider = OllamaLocalProvider(http_client=_mock_client(exc_factory))
    with pytest.raises(expected_error):
        provider.generate("System", "User")


def test_external_api_provider_auth_success_and_secret_redaction():
    secret = "sk-super-secret-do-not-leak-12345"

    def handler_ok(request: httpx.Request) -> httpx.Response:
        assert request.headers.get("Authorization") == f"Bearer {secret}"
        return httpx.Response(
            200,
            json={
                "model": "compatible-model-v1",
                "choices": [{"message": {"content": "Grounded answer [E1]."}}],
            },
        )

    provider = OpenAICompatibleAPIProvider(
        base_url="https://api.example.test/v1",
        model_id="compatible-model-v1",
        api_key=secret,
        http_client=_mock_client(handler_ok),
    )
    assert provider.generate("System", "User") == "Grounded answer [E1]."

    def handler_401(request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"error": {"message": f"Invalid key {secret}"}})

    provider_401 = OpenAICompatibleAPIProvider(
        base_url="https://api.example.test/v1",
        model_id="compatible-model-v1",
        api_key=secret,
        http_client=_mock_client(handler_401),
    )
    with pytest.raises(LLMAuthError) as exc_info:
        provider_401.generate("System", "User")
    assert secret not in str(exc_info.value)


def test_external_api_provider_requires_key():
    with pytest.raises(LLMConfigurationError):
        OpenAICompatibleAPIProvider(
            base_url="https://api.example.test/v1",
            model_id="compatible-model-v1",
            api_key="",
        )


def test_settings_switch_modes_and_no_external_fallback(monkeypatch):
    base_db = "sqlite:///./test_settings_unused.db"
    get_settings.cache_clear()
    try:
        # 1. Local mode defaults
        local_settings = Settings(
            DATABASE_URL=base_db,
            ENVIRONMENT="test",
            LLM_MODE="local",
        )
        assert local_settings.llm_base_url == "http://127.0.0.1:11434/v1"
        assert local_settings.llm_model_id == "qwen3.5:2b-q4_K_M"

        # 2. API mode requires URL, model, and key
        with pytest.raises(ValueError, match="LLM_BASE_URL"):
            Settings(DATABASE_URL=base_db, ENVIRONMENT="test", LLM_MODE="api")
        with pytest.raises(ValueError, match="LLM_API_KEY"):
            Settings(
                DATABASE_URL=base_db,
                ENVIRONMENT="test",
                LLM_MODE="api",
                LLM_BASE_URL="https://api.example.test/v1",
                LLM_MODEL="test-model",
            )

        # 3. Switching local <-> api via env vars only (no code changes)
        monkeypatch.setenv("DATABASE_URL", base_db)
        monkeypatch.setenv("ENVIRONMENT", "test")
        monkeypatch.setenv("LLM_MODE", "local")
        monkeypatch.setenv("LLM_API_KEY", "sk-unused-in-local-mode")
        get_settings.cache_clear()
        local_provider = create_llm_provider()
        assert isinstance(local_provider, OllamaLocalProvider)
        assert local_provider.provider_id == "ollama"

        # Verify local failure does NOT fall back to external API
        monkeypatch.setenv("LLM_MODE", "api")
        monkeypatch.setenv("LLM_BASE_URL", "https://api.example.test/v1")
        monkeypatch.setenv("LLM_MODEL", "external-test-model")
        get_settings.cache_clear()
        api_provider = create_llm_provider()
        assert isinstance(api_provider, OpenAICompatibleAPIProvider)
        assert api_provider.provider_id == "openai_compatible"

        # Switch back to disabled
        monkeypatch.setenv("LLM_MODE", "disabled")
        monkeypatch.setenv("HAQI_LLM_PROVIDER", "disabled")
        get_settings.cache_clear()
        assert create_llm_provider() is None
    finally:
        get_settings.cache_clear()


def test_admin_llm_endpoints_require_auth_and_never_expose_secrets(monkeypatch):
    secret = "sk-never-return-in-http-response-99999"
    monkeypatch.setenv("ADMIN_API_KEY", "test-admin-llm-key")
    monkeypatch.setenv("DATABASE_URL", "sqlite:///./test_llm_admin_unused.db")
    monkeypatch.setenv("ENVIRONMENT", "test")
    monkeypatch.setenv("LLM_MODE", "api")
    monkeypatch.setenv("LLM_BASE_URL", "https://user:pass@api.example.test/v1?debug=1")
    monkeypatch.setenv("LLM_MODEL", "external-test-model")
    monkeypatch.setenv("LLM_API_KEY", secret)
    get_settings.cache_clear()

    try:
        client = TestClient(main_module.app)

        # Unauthorized rejected
        assert client.get("/api/v1/admin/llm/status").status_code == 401
        assert client.post("/api/v1/admin/llm/test-connection").status_code == 401

        # Authorized status returns sanitized metadata only
        resp = client.get(
            "/api/v1/admin/llm/status",
            headers={"X-Admin-Key": "test-admin-llm-key"},
        )
        assert resp.status_code == 200
        body = resp.json()
        raw_text = resp.text
        assert secret not in raw_text
        assert "user:pass" not in raw_text
        assert body["mode"] == "api"
        assert body["provider_id"] == "openai_compatible"
        assert body["base_url"] == "https://api.example.test/v1"
        assert body["api_key_configured"] is True
        assert sanitize_base_url("https://u:p@host:8443/v1?x=1") == "https://host:8443/v1"
    finally:
        get_settings.cache_clear()
