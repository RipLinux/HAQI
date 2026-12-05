"""Canonical application configuration."""

from functools import lru_cache
from typing import Literal

from pydantic import AliasChoices, Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url

DEFAULT_LOCAL_OLLAMA_BASE_URL = "http://127.0.0.1:11434/v1"
DEFAULT_LOCAL_OLLAMA_MODEL = "qwen3.5:2b-q4_K_M"


class Settings(BaseSettings):
    """Settings shared by the API, database, and security layers."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
        populate_by_name=True,
    )

    app_name: str = "HAQI API"
    app_version: str = "0.1.0"
    environment: str = "development"
    log_level: str = "INFO"
    database_url: str = Field(..., description="Explicit SQLAlchemy database URL.")
    database_connect_timeout_seconds: int = Field(default=5, ge=1, le=30)
    cors_origins: str = "http://localhost:5173"
    anonymous_cookie_name: str = "haqi_anonymous"
    anonymous_cookie_secure: bool | None = None
    anonymous_cookie_samesite: Literal["lax", "strict", "none"] = "lax"
    anonymous_identity_ttl_days: int = Field(default=30, ge=1, le=365)
    anonymous_cookie_domain: str | None = None
    embedding_model_id: str | None = None
    retrieval_mode: Literal["bm25", "hybrid"] = Field(
        default="bm25",
        validation_alias=AliasChoices("RETRIEVAL_MODE", "HAQI_RETRIEVAL_MODE"),
    )
    semantic_similarity_threshold: float | None = Field(default=None, ge=-1, le=1)
    llm_mode: Literal["disabled", "local", "api"] = Field(
        default="disabled",
        validation_alias=AliasChoices("LLM_MODE", "HAQI_LLM_MODE"),
    )
    llm_provider: str = Field(
        default="disabled", validation_alias="HAQI_LLM_PROVIDER"
    )
    llm_base_url: str | None = Field(
        default=None,
        validation_alias=AliasChoices("LLM_BASE_URL", "HAQI_LLM_BASE_URL"),
    )
    llm_model_id: str | None = Field(
        default=None,
        validation_alias=AliasChoices("LLM_MODEL", "HAQI_LLM_MODEL"),
    )
    llm_api_key: str | None = Field(
        default=None,
        validation_alias=AliasChoices("LLM_API_KEY", "OPENAI_API_KEY"),
    )
    llm_timeout_seconds: float = Field(
        default=60.0,
        gt=0,
        le=300,
        validation_alias=AliasChoices("LLM_TIMEOUT", "HAQI_LLM_TIMEOUT_SECONDS"),
    )
    llm_max_output_tokens: int = Field(
        default=512,
        ge=1,
        le=4096,
        validation_alias=AliasChoices("LLM_MAX_TOKENS", "HAQI_LLM_MAX_OUTPUT_TOKENS"),
    )
    llm_context_length: int = Field(
        default=4096,
        ge=512,
        le=262144,
        validation_alias=AliasChoices("LLM_CONTEXT_LENGTH", "HAQI_LLM_CONTEXT_LENGTH"),
    )
    official_web_search_enabled: bool = Field(
        default=False,
        validation_alias=AliasChoices(
            "OFFICIAL_WEB_SEARCH_ENABLED", "HAQI_OFFICIAL_WEB_SEARCH_ENABLED"
        ),
    )
    official_web_search_provider: Literal["sitemap", "api", "hybrid"] = Field(
        default="sitemap",
        validation_alias=AliasChoices(
            "OFFICIAL_WEB_SEARCH_PROVIDER", "HAQI_OFFICIAL_WEB_SEARCH_PROVIDER"
        ),
    )
    official_web_search_api_url: str | None = Field(
        default=None,
        validation_alias=AliasChoices(
            "OFFICIAL_WEB_SEARCH_API_URL", "HAQI_OFFICIAL_WEB_SEARCH_API_URL"
        ),
    )
    official_web_search_api_key: str | None = Field(
        default=None,
        validation_alias=AliasChoices(
            "OFFICIAL_WEB_SEARCH_API_KEY", "HAQI_OFFICIAL_WEB_SEARCH_API_KEY"
        ),
    )
    official_web_search_max_results: int = Field(
        default=5,
        ge=1,
        le=10,
        validation_alias=AliasChoices(
            "OFFICIAL_WEB_SEARCH_MAX_RESULTS", "HAQI_OFFICIAL_WEB_SEARCH_MAX_RESULTS"
        ),
    )
    official_web_search_max_fetches: int = Field(
        default=3,
        ge=1,
        le=5,
        validation_alias=AliasChoices(
            "OFFICIAL_WEB_SEARCH_MAX_FETCHES", "HAQI_OFFICIAL_WEB_SEARCH_MAX_FETCHES"
        ),
    )
    official_web_search_cache_ttl_seconds: int = Field(
        default=300,
        ge=30,
        le=3600,
        validation_alias=AliasChoices(
            "OFFICIAL_WEB_SEARCH_CACHE_TTL_SECONDS",
            "HAQI_OFFICIAL_WEB_SEARCH_CACHE_TTL_SECONDS",
        ),
    )
    mlflow_tracking_uri: str = "http://localhost:5000"

    min_relevance_score: float = 0.32
    min_grounding_score: float = 0.55
    max_doc_age_days: int = 730
    require_official_authority: bool = True
    trusted_authorities: tuple[str, ...] = (
        "قطاع الأحوال المدنية - وزارة الداخلية",
        "مصلحة الأحوال المدنية - وزارة الداخلية",
        "بوابة مصر الرقمية",
        "وزارة التضامن الاجتماعي",
        "مصلحة الشهر العقاري والتوثيق - وزارة العدل",
        "مركز خدمات مصر — الشهر العقاري والتوثيق",
        "الإدارة العامة للجوازات والهجرة والجنسية",
        "الهيئة القومية للتأمين الاجتماعي",
        "وزارة العمل ووزارة الاتصالات وتكنولوجيا المعلومات",
    )
    trusted_domains: tuple[str, ...] = (
        "digital.gov.eg",
        "khadamatmisr.gov.eg",
        "moi.gov.eg",
        "cso.moi.gov.eg",
        "moss.gov.eg",
        "moj.gov.eg",
        "nosi.gov.eg",
        "mcit.gov.eg",
        "egypt.gov.eg",
    )

    @model_validator(mode="after")
    def validate_database_and_cookie_settings(self) -> "Settings":
        url = make_url(self.database_url)
        backend = url.get_backend_name()
        environment = self.environment.lower()
        if backend not in {"postgresql", "sqlite"}:
            raise ValueError("DATABASE_URL must use PostgreSQL or explicitly configured SQLite")
        allowed_drivers = {
            "postgresql": {"psycopg2"},
            "sqlite": {"pysqlite"},
        }
        if url.get_driver_name() not in allowed_drivers[backend]:
            raise ValueError(
                "DATABASE_URL must use a synchronous PostgreSQL or SQLite driver"
            )
        if environment in {"production", "prod"} and backend != "postgresql":
            raise ValueError("Production requires PostgreSQL; SQLite is local/test only")
        if backend == "sqlite" and environment not in {"development", "dev", "test"}:
            raise ValueError("SQLite is permitted only in development and test environments")
        if environment in {"production", "prod"} and not self.cookie_secure:
            raise ValueError("Production requires Secure anonymous identity cookies")
        if (
            environment in {"production", "prod"}
            and self.embedding_model_id == "fake-hash-v1"
        ):
            raise ValueError("Production cannot use the fake embedding provider")
        if self.llm_mode == "local":
            if not (self.llm_base_url and self.llm_base_url.strip()):
                self.llm_base_url = DEFAULT_LOCAL_OLLAMA_BASE_URL
            if not (self.llm_model_id and self.llm_model_id.strip()):
                self.llm_model_id = DEFAULT_LOCAL_OLLAMA_MODEL
            if not self.llm_base_url.strip().startswith(("http://", "https://")):
                raise ValueError("LLM_BASE_URL must start with http:// or https://")
        elif self.llm_mode == "api":
            if not (self.llm_base_url and self.llm_base_url.strip()):
                raise ValueError("LLM_BASE_URL is required when LLM_MODE=api")
            if not self.llm_base_url.strip().startswith(("http://", "https://")):
                raise ValueError("LLM_BASE_URL must start with http:// or https://")
            if not (self.llm_model_id and self.llm_model_id.strip()):
                raise ValueError("LLM_MODEL is required when LLM_MODE=api")
            if not (self.llm_api_key and self.llm_api_key.strip()):
                raise ValueError("LLM_API_KEY is required when LLM_MODE=api")
        elif self.llm_provider != "disabled" and not (
            self.llm_model_id and self.llm_model_id.strip()
        ):
            raise ValueError("An explicit HAQI_LLM_MODEL is required when LLM is enabled")
        origins = self.allowed_origins
        if not origins or "*" in origins:
            raise ValueError("CORS_ORIGINS must contain explicit origins when cookies are enabled")
        if self.anonymous_cookie_samesite == "none" and not self.cookie_secure:
            raise ValueError("SameSite=None requires a Secure anonymous cookie")
        return self

    @property
    def allowed_origins(self) -> list[str]:
        return [origin.strip().rstrip("/") for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def cookie_secure(self) -> bool:
        if self.anonymous_cookie_secure is not None:
            return self.anonymous_cookie_secure
        return self.environment.lower() in {"production", "prod"}


@lru_cache
def get_settings() -> Settings:
    return Settings()
