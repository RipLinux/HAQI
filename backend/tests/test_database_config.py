import pytest
from pydantic import ValidationError
from sqlalchemy.exc import OperationalError

from app.core.config import Settings
from app.database import DatabaseManager, db_manager
from app.db.session import create_database_engine


def test_sqlite_is_allowed_only_when_explicitly_configured_for_dev_or_test():
    settings = Settings(database_url="sqlite:///:memory:", environment="test")
    assert settings.database_url == "sqlite:///:memory:"

    with pytest.raises(ValidationError, match="Production requires PostgreSQL"):
        Settings(database_url="sqlite:///:memory:", environment="production")

    with pytest.raises(ValidationError, match="synchronous PostgreSQL"):
        Settings(
            database_url="postgresql+asyncpg://haqi:placeholder@db/haqi",
            environment="development",
        )


def test_production_uses_secure_cookie_defaults_and_postgresql(monkeypatch):
    monkeypatch.delenv("ANONYMOUS_COOKIE_SECURE", raising=False)
    settings = Settings(
        database_url="postgresql+psycopg2://haqi:placeholder@db/haqi",
        environment="production",
        cors_origins="https://haqi.example",
    )
    assert settings.cookie_secure is True
    assert settings.allowed_origins == ["https://haqi.example"]

    with pytest.raises(ValidationError, match="Production requires Secure"):
        Settings(
            database_url="postgresql+psycopg2://haqi:placeholder@db/haqi",
            environment="production",
            cors_origins="https://haqi.example",
            anonymous_cookie_secure=False,
        )


def test_production_rejects_fake_embedding_provider():
    with pytest.raises(ValidationError, match="cannot use the fake embedding provider"):
        Settings(
            database_url="postgresql+psycopg2://haqi:placeholder@db/haqi",
            environment="production",
            cors_origins="https://haqi.example",
            anonymous_cookie_secure=True,
            embedding_model_id="fake-hash-v1",
        )


def test_readiness_requires_the_current_schema(tmp_path):
    db_manager.check_ready()

    database = DatabaseManager(db_path=str(tmp_path / "unmigrated.db"))
    try:
        with pytest.raises(RuntimeError, match="Database schema is not migrated"):
            database.check_ready()
    finally:
        database.engine.dispose()


def test_unavailable_postgresql_fails_without_switching_to_sqlite():
    pytest.importorskip("psycopg2")
    engine = create_database_engine(
        "postgresql+psycopg2://test:test@127.0.0.1:1/haqi"
    )
    database = DatabaseManager(engine=engine)
    assert database.engine_type == "postgresql_sqlalchemy"

    with pytest.raises(OperationalError):
        database.check_connection()

    assert database.engine_type == "postgresql_sqlalchemy"
    engine.dispose()
