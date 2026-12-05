"""Provider-independent generation settings and response metadata."""

import math
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class GenerationConfig:
    provider_id: str
    model_id: str
    timeout_seconds: float = 30.0
    max_output_tokens: int = 800

    def __post_init__(self) -> None:
        if not self.provider_id.strip() or not self.model_id.strip():
            raise ValueError("Provider and model identifiers must not be empty")
        if not math.isfinite(self.timeout_seconds) or self.timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be positive")
        if self.max_output_tokens < 1:
            raise ValueError("max_output_tokens must be positive")


@dataclass(frozen=True, slots=True)
class GenerationIdentity:
    provider_id: str
    model_id: str
    model_version: str | None = None


class LLMProviderError(RuntimeError):
    """Safe provider-boundary failure without request or credential details."""

    error_code = "provider_error"


class LLMTimeoutError(LLMProviderError):
    """Provider request exceeded its configured timeout."""

    error_code = "timeout"


class LLMConfigurationError(LLMProviderError):
    """Provider configuration is incomplete or invalid."""

    error_code = "configuration_error"
