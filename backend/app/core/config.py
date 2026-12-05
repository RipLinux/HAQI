"""Canonical application configuration."""

from functools import lru_cache
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url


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
    semantic_similarity_threshold: float | None = Field(default=None, ge=-1, le=1)
    llm_provider: str = Field(
        default="disabled", validation_alias="HAQI_LLM_PROVIDER"
    )
    llm_model_id: str | None = Field(default=None, validation_alias="HAQI_LLM_MODEL")
    llm_timeout_seconds: float = Field(
        default=30.0, gt=0, le=120, validation_alias="HAQI_LLM_TIMEOUT_SECONDS"
    )
    llm_max_output_tokens: int = Field(
        default=800, ge=1, le=4096, validation_alias="HAQI_LLM_MAX_OUTPUT_TOKENS"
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
        if self.llm_provider != "disabled" and not (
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
