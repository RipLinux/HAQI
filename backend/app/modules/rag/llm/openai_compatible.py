"""Local Ollama and generic OpenAI-compatible HTTP LLM providers for HAQI."""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlparse

import httpx

from app.modules.rag.llm.config import (
    GenerationConfig,
    LLMConfigurationError,
    LLMProviderError,
    LLMTimeoutError,
)


class LLMAuthError(LLMProviderError):
    """External API rejected the configured credentials."""

    error_code = "authentication_error"


class LLMConnectionError(LLMProviderError):
    """Unable to reach the configured LLM server."""

    error_code = "connection_error"


@dataclass(frozen=True, slots=True)
class LLMHealthStatus:
    reachable: bool
    model_available: bool | None
    available_models_count: int
    latency_ms: float | None
    error_code: str | None = None
    message: str = ""


def sanitize_base_url(url: str | None) -> str | None:
    """Return scheme://host[:port]/path without embedded credentials or query strings."""
    if not url or not url.strip():
        return None
    parsed = urlparse(url.strip())
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        return None
    port = f":{parsed.port}" if parsed.port else ""
    path = parsed.path.rstrip("/")
    return f"{parsed.scheme}://{parsed.hostname}{port}{path}"


class _OpenAICompatibleBaseProvider:
    """Shared HTTP Chat Completions client for Ollama local and OpenAI-compatible APIs."""

    provider_id: str = "openai_compatible"

    def __init__(
        self,
        *,
        base_url: str,
        model_id: str,
        api_key: str | None = None,
        timeout_seconds: float = 60.0,
        max_output_tokens: int = 512,
        context_length: int = 4096,
        require_api_key: bool = False,
        max_retries: int = 1,
        retry_backoff_seconds: float = 0.25,
        http_client: httpx.Client | None = None,
    ) -> None:
        cleaned_url = (base_url or "").strip().rstrip("/")
        if not cleaned_url.startswith(("http://", "https://")):
            raise LLMConfigurationError("LLM base URL must start with http:// or https://")
        if require_api_key and not (api_key and api_key.strip()):
            raise LLMConfigurationError("LLM_API_KEY is required for external API mode")

        self.config = GenerationConfig(
            provider_id=self.provider_id,
            model_id=model_id,
            timeout_seconds=timeout_seconds,
            max_output_tokens=max_output_tokens,
        )
        self.base_url = cleaned_url
        self.model_id = self.config.model_id
        self.model_version: str | None = None
        self.context_length = context_length
        self._api_key = api_key.strip() if (api_key and api_key.strip()) else None
        self._require_api_key = require_api_key
        self._max_retries = max(0, min(int(max_retries), 3))
        self._retry_backoff_seconds = max(0.0, float(retry_backoff_seconds))
        self._injected_client = http_client
        self.last_token_usage: dict[str, int] | None = None
        self.cumulative_token_usage: dict[str, int] = {
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "total_tokens": 0,
            "requests_count": 0,
        }

    def _record_usage(self, prompt_tokens: int, completion_tokens: int) -> None:
        p = max(0, int(prompt_tokens))
        c = max(0, int(completion_tokens))
        t = p + c
        self.last_token_usage = {
            "prompt_tokens": p,
            "completion_tokens": c,
            "total_tokens": t,
        }
        self.cumulative_token_usage["prompt_tokens"] += p
        self.cumulative_token_usage["completion_tokens"] += c
        self.cumulative_token_usage["total_tokens"] += t
        self.cumulative_token_usage["requests_count"] += 1

    def _headers(self) -> dict[str, str]:
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        if self._api_key and self._require_api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"
            if ".openai.azure.com" in self.base_url or ".cognitiveservices.azure.com" in self.base_url:
                headers["api-key"] = self._api_key
        return headers

    def _request(
        self,
        method: str,
        path: str,
        *,
        json_body: dict[str, Any] | None = None,
        timeout: float | None = None,
    ) -> httpx.Response:
        url = f"{self.base_url}/{path.lstrip('/')}"
        effective_timeout = timeout if timeout is not None else self.config.timeout_seconds
        try:
            if self._injected_client is not None:
                return self._injected_client.request(
                    method,
                    url,
                    headers=self._headers(),
                    json=json_body,
                    timeout=effective_timeout,
                )
            with httpx.Client(timeout=effective_timeout) as client:
                return client.request(
                    method,
                    url,
                    headers=self._headers(),
                    json=json_body,
                )
        except httpx.TimeoutException as exc:
            raise LLMTimeoutError("LLM provider request timed out") from exc
        except httpx.ConnectError as exc:
            raise LLMConnectionError("Unable to connect to the configured LLM server") from exc
        except httpx.HTTPError as exc:
            raise LLMProviderError("LLM provider HTTP transport error") from exc

    def _extra_chat_payload(self) -> dict[str, Any]:
        """Provider-specific optional request fields (none by default for external APIs)."""
        return {}

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        """Generate grounded text via OpenAI-compatible /chat/completions."""
        if not system_prompt.strip() or not user_prompt.strip():
            raise ValueError("System and user prompts must not be empty")

        payload: dict[str, Any] = {
            "model": self.model_id,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "max_tokens": self.config.max_output_tokens,
            "temperature": 0.1,
            **self._extra_chat_payload(),
        }

        response: httpx.Response | None = None
        last_exc: Exception | None = None
        for attempt in range(self._max_retries + 1):
            try:
                response = self._request("POST", "/chat/completions", json_body=payload)
            except (LLMTimeoutError, LLMConnectionError) as exc:
                last_exc = exc
                if attempt < self._max_retries:
                    if self._retry_backoff_seconds > 0:
                        time.sleep(self._retry_backoff_seconds * (attempt + 1))
                    continue
                raise
            if response.status_code in {429, 502, 503, 504} and attempt < self._max_retries:
                if self._retry_backoff_seconds > 0:
                    time.sleep(self._retry_backoff_seconds * (attempt + 1))
                continue
            break

        if response is None:
            raise last_exc or LLMProviderError("LLM provider returned no response")
        if response.status_code in {401, 403}:
            raise LLMAuthError("LLM provider rejected authentication credentials")
        if response.status_code >= 400:
            raise LLMProviderError(
                f"LLM provider returned HTTP status {response.status_code}"
            )

        try:
            data = response.json()
        except ValueError as exc:
            raise LLMProviderError("LLM provider returned invalid JSON") from exc

        usage = data.get("usage")
        if isinstance(usage, dict):
            self._record_usage(
                usage.get("prompt_tokens", 0),
                usage.get("completion_tokens", 0),
            )

        try:
            choices = data["choices"]
            if not isinstance(choices, list) or not choices:
                raise KeyError("choices")
            content = choices[0]["message"]["content"]
            reported_model = data.get("model")
        except (KeyError, IndexError, TypeError) as exc:
            raise LLMProviderError("LLM provider returned a malformed response payload") from exc

        if "prompt_eval_count" in data or "eval_count" in data:
            self._record_usage(
                data.get("prompt_eval_count", 0),
                data.get("eval_count", 0),
            )
        self.model_version = (
            reported_model.strip()
            if isinstance(reported_model, str) and reported_model.strip()
            else None
        )
        if not isinstance(content, str) or not content.strip():
            raise LLMProviderError("LLM provider returned an empty response")
        return content.strip()

    def health_check(self, timeout_seconds: float = 5.0) -> LLMHealthStatus:
        """Check connectivity and model availability via GET /models."""
        started = time.perf_counter()
        try:
            response = self._request("GET", "/models", timeout=timeout_seconds)
        except LLMTimeoutError:
            return LLMHealthStatus(
                reachable=False,
                model_available=None,
                available_models_count=0,
                latency_ms=round((time.perf_counter() - started) * 1000, 1),
                error_code="timeout",
                message="Timed out while connecting to the LLM server.",
            )
        except LLMConnectionError:
            return LLMHealthStatus(
                reachable=False,
                model_available=None,
                available_models_count=0,
                latency_ms=round((time.perf_counter() - started) * 1000, 1),
                error_code="connection_error",
                message="Could not reach the configured LLM server.",
            )
        except LLMProviderError as exc:
            return LLMHealthStatus(
                reachable=False,
                model_available=None,
                available_models_count=0,
                latency_ms=round((time.perf_counter() - started) * 1000, 1),
                error_code=exc.error_code,
                message="LLM server health check failed.",
            )

        elapsed_ms = round((time.perf_counter() - started) * 1000, 1)
        if response.status_code in {401, 403}:
            return LLMHealthStatus(
                reachable=True,
                model_available=None,
                available_models_count=0,
                latency_ms=elapsed_ms,
                error_code="authentication_error",
                message="LLM server reachable, but authentication failed.",
            )
        if response.status_code >= 400:
            return LLMHealthStatus(
                reachable=True,
                model_available=None,
                available_models_count=0,
                latency_ms=elapsed_ms,
                error_code="provider_error",
                message=f"LLM server returned HTTP {response.status_code}.",
            )

        try:
            data = response.json()
            models_raw = data.get("data", []) if isinstance(data, dict) else []
            model_ids = {
                str(item.get("id", "")).strip()
                for item in models_raw
                if isinstance(item, dict) and item.get("id")
            }
        except ValueError:
            return LLMHealthStatus(
                reachable=True,
                model_available=None,
                available_models_count=0,
                latency_ms=elapsed_ms,
                error_code="invalid_json",
                message="LLM server returned invalid JSON from /models.",
            )

        available = self.model_id in model_ids or f"{self.model_id}:latest" in model_ids
        return LLMHealthStatus(
            reachable=True,
            model_available=available,
            available_models_count=len(model_ids),
            latency_ms=elapsed_ms,
            error_code=None if available else "model_not_found",
            message=(
                f"Connected; model '{self.model_id}' is available."
                if available
                else f"Connected, but model '{self.model_id}' was not found on the server."
            ),
        )


class OllamaLocalProvider(_OpenAICompatibleBaseProvider):
    """Local Ollama provider using native /api/chat for bounded num_ctx and no API keys."""

    provider_id = "ollama"
    _THINKING_MODEL_PREFIXES: tuple[str, ...] = ("qwen3", "deepseek-r1")

    def _native_ollama_base_url(self) -> str:
        if self.base_url.endswith("/v1"):
            return self.base_url[:-3].rstrip("/")
        return self.base_url

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        """Generate grounded text via Ollama /api/chat enforcing context_length and think=false."""
        if not system_prompt.strip() or not user_prompt.strip():
            raise ValueError("System and user prompts must not be empty")

        payload: dict[str, Any] = {
            "model": self.model_id,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "stream": False,
            "options": {
                "num_ctx": self.context_length,
                "num_predict": self.config.max_output_tokens,
                "temperature": 0.1,
            },
        }
        if self.model_id.lower().startswith(self._THINKING_MODEL_PREFIXES):
            payload["think"] = False

        url = f"{self._native_ollama_base_url()}/api/chat"
        try:
            if self._injected_client is not None:
                response = self._injected_client.request(
                    "POST",
                    url,
                    headers=self._headers(),
                    json=payload,
                    timeout=self.config.timeout_seconds,
                )
            else:
                with httpx.Client(timeout=self.config.timeout_seconds) as client:
                    response = client.request(
                        "POST",
                        url,
                        headers=self._headers(),
                        json=payload,
                    )
        except httpx.TimeoutException as exc:
            raise LLMTimeoutError("LLM provider request timed out") from exc
        except httpx.ConnectError as exc:
            raise LLMConnectionError("Unable to connect to the configured LLM server") from exc
        except httpx.HTTPError as exc:
            raise LLMProviderError("LLM provider HTTP transport error") from exc

        if response.status_code in {401, 403}:
            raise LLMAuthError("LLM provider rejected authentication credentials")
        if response.status_code >= 400:
            raise LLMProviderError(
                f"LLM provider returned HTTP status {response.status_code}"
            )

        try:
            data = response.json()
        except ValueError as exc:
            raise LLMProviderError("LLM provider returned invalid JSON") from exc

        try:
            message = data["message"]
            if not isinstance(message, dict):
                raise TypeError("message")
            content = message.get("content")
            reported_model = data.get("model")
        except (KeyError, TypeError) as exc:
            raise LLMProviderError("LLM provider returned a malformed response payload") from exc

        if "prompt_eval_count" in data or "eval_count" in data:
            self._record_usage(
                data.get("prompt_eval_count", 0),
                data.get("eval_count", 0),
            )
        self.model_version = (
            reported_model.strip()
            if isinstance(reported_model, str) and reported_model.strip()
            else None
        )
        if not isinstance(content, str) or not content.strip():
            raise LLMProviderError("LLM provider returned an empty response")
        return content.strip()

    def __init__(
        self,
        *,
        base_url: str = "http://127.0.0.1:11434/v1",
        model_id: str = "qwen3.5:2b-q4_K_M",
        timeout_seconds: float = 60.0,
        max_output_tokens: int = 512,
        context_length: int = 4096,
        http_client: httpx.Client | None = None,
    ) -> None:
        super().__init__(
            base_url=base_url,
            model_id=model_id,
            api_key=None,
            timeout_seconds=timeout_seconds,
            max_output_tokens=max_output_tokens,
            context_length=context_length,
            require_api_key=False,
            http_client=http_client,
        )


class OpenAICompatibleAPIProvider(_OpenAICompatibleBaseProvider):
    """Optional external OpenAI-compatible Chat Completions API provider."""

    provider_id = "openai_compatible"

    def __init__(
        self,
        *,
        base_url: str,
        model_id: str,
        api_key: str,
        timeout_seconds: float = 60.0,
        max_output_tokens: int = 512,
        context_length: int = 4096,
        max_retries: int = 1,
        retry_backoff_seconds: float = 0.25,
        http_client: httpx.Client | None = None,
    ) -> None:
        super().__init__(
            base_url=base_url,
            model_id=model_id,
            api_key=api_key,
            timeout_seconds=timeout_seconds,
            max_output_tokens=max_output_tokens,
            context_length=context_length,
            require_api_key=True,
            max_retries=max_retries,
            retry_backoff_seconds=retry_backoff_seconds,
            http_client=http_client,
        )
