"""Canonical synchronous SQLAlchemy engine and request-scoped sessions."""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import NullPool, StaticPool

from app.core.config import get_settings


def create_database_engine(database_url: str):
    """Create an engine for an explicitly configured PostgreSQL or SQLite URL."""
    url = make_url(database_url)
    if url.get_backend_name() not in {"postgresql", "sqlite"}:
        raise ValueError("DATABASE_URL must use PostgreSQL or SQLite")
    expected_driver = (
        "psycopg2" if url.get_backend_name() == "postgresql" else "pysqlite"
    )
    if url.get_driver_name() != expected_driver:
        raise ValueError("The synchronous API requires a synchronous database driver")

    if url.get_backend_name() == "sqlite":
        connect_args = {"check_same_thread": False}
    else:
        connect_args = {
            "connect_timeout": get_settings().database_connect_timeout_seconds
        }
    engine_options: dict[str, object] = {"pool_pre_ping": True, "connect_args": connect_args}
    if url.get_backend_name() == "sqlite" and url.database == ":memory:":
        engine_options["poolclass"] = StaticPool
    elif (
        url.get_backend_name() == "sqlite"
        and get_settings().environment.lower() == "test"
    ):
        engine_options["poolclass"] = NullPool
    return create_engine(database_url, **engine_options)


settings = get_settings()
engine = create_database_engine(settings.database_url)
SessionFactory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db_session() -> Generator[Session, None, None]:
    """Yield one transaction-scoped SQLAlchemy session per synchronous request."""
    session = SessionFactory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
