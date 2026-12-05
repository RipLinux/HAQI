"""OpenAI implementation of the provider-independent HAQI LLM interface."""

import os
from typing import Any

from app.core.config import get_settings
from app.modules.rag.llm.base import LLMProvider
from app.modules.rag.llm.config import (
    GenerationConfig,
    LLMConfigurationError,
    LLMProviderError,
    LLMTimeoutError,
)


class OpenAIProvider:
    """Generate responses using an explicitly configured OpenAI model."""

    provider_id = "openai"

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        timeout: float | None = None,
        client: Any | None = None,
        *,
        config: GenerationConfig | None = None,
    ) -> None:
        settings = get_settings()
        if config is None:
            model_id = model or settings.llm_model_id
            if not model_id:
                raise LLMConfigurationError(
                    "An explicit HAQI_LLM_MODEL is required for the OpenAI provider"
                )
            config = GenerationConfig(
                provider_id=self.provider_id,
                model_id=model_id,
                timeout_seconds=(
                    timeout if timeout is not None else settings.llm_timeout_seconds
                ),
                max_output_tokens=settings.llm_max_output_tokens,
            )
        if config.provider_id != self.provider_id:
            raise LLMConfigurationError("Generation config does not match OpenAI provider")

        self.config = config
        self.model_id = config.model_id
        self.model_version: str | None = None
        self._api_error_types: tuple[type[Exception], ...] = ()
        self._api_timeout_types: tuple[type[Exception], ...] = ()

        resolved_key = api_key or os.getenv("OPENAI_API_KEY")
        if client is None and not resolved_key:
            raise LLMConfigurationError("OPENAI_API_KEY is not configured")

        if client is None:
            try:
                from openai import APIError, APITimeoutError, OpenAI
            except ImportError as exc:
                raise LLMConfigurationError(
                    "The OpenAI package is required for the configured provider"
                ) from exc
            self._api_error_types = (APIError,)
            self._api_timeout_types = (APITimeoutError,)

            client = OpenAI(
                api_key=resolved_key,
                timeout=config.timeout_seconds,
                max_retries=0,
            )

        self.client = client

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        """Generate a response without exposing provider exception details."""

        if not system_prompt.strip() or not user_prompt.strip():
            raise ValueError("System and user prompts must not be empty")

        try:
            response = self.client.chat.completions.create(
                model=self.model_id,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                max_tokens=self.config.max_output_tokens,
            )
        except TimeoutError as exc:
            raise LLMTimeoutError("LLM provider request timed out") from exc
        except self._api_timeout_types as exc:
            raise LLMTimeoutError("LLM provider request timed out") from exc
        except self._api_error_types as exc:
            raise LLMProviderError("LLM provider request failed") from exc

        try:
            content = response.choices[0].message.content
            reported_model = response.model
        except (AttributeError, IndexError, TypeError) as exc:
            raise LLMProviderError("LLM provider returned an invalid response") from exc

        self.model_version = (
            reported_model.strip()
            if isinstance(reported_model, str) and reported_model.strip()
            else None
        )
        if not isinstance(content, str) or not content.strip():
            raise LLMProviderError("LLM provider returned an empty response")
        return content.strip()


def create_llm_provider() -> LLMProvider | None:
    """Create only the provider explicitly enabled by canonical settings.

    Never falls back from local mode to an external API provider.
    """
    from app.modules.rag.llm.openai_compatible import (
        OllamaLocalProvider,
        OpenAICompatibleAPIProvider,
    )

    settings = get_settings()

    if settings.llm_mode == "local":
        return OllamaLocalProvider(
            base_url=settings.llm_base_url or "http://127.0.0.1:11434/v1",
            model_id=settings.llm_model_id or "qwen3.5:2b-q4_K_M",
            timeout_seconds=settings.llm_timeout_seconds,
            max_output_tokens=settings.llm_max_output_tokens,
            context_length=settings.llm_context_length,
        )

    if settings.llm_mode == "api":
        return OpenAICompatibleAPIProvider(
            base_url=settings.llm_base_url or "",
            model_id=settings.llm_model_id or "",
            api_key=settings.llm_api_key or "",
            timeout_seconds=settings.llm_timeout_seconds,
            max_output_tokens=settings.llm_max_output_tokens,
            context_length=settings.llm_context_length,
        )

    # Legacy Phase 5 HAQI_LLM_PROVIDER compatibility when LLM_MODE=disabled
    if settings.llm_provider == "disabled":
        return None

    config = GenerationConfig(
        provider_id=settings.llm_provider,
        model_id=settings.llm_model_id or "",
        timeout_seconds=settings.llm_timeout_seconds,
        max_output_tokens=settings.llm_max_output_tokens,
    )
    if settings.llm_provider == "openai":
        return OpenAIProvider(config=config)
    raise LLMConfigurationError("Configured LLM provider is unsupported")
