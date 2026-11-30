"""Checks for the async DB session and the embedding column (no database needed)."""

import asyncio

import pytest
from sqlalchemy import text

from app.db.session import engine, get_db_session
from app.models import EMBEDDING_DIMENSION, ServiceChunkORM


def test_engine_uses_async_driver():
    assert engine.dialect.is_async


def test_embedding_column_is_vector_384():
    columns = ServiceChunkORM.__table__.c
    assert EMBEDDING_DIMENSION == 384
    assert columns.embedding.type.dim == 384
    assert columns.embedding.nullable
    assert "embedding_model" in columns


def test_get_db_session_runs_a_query_when_postgres_is_up():
    async def run() -> int:
        sessions = get_db_session()
        session = await anext(sessions)
        try:
            return (await session.execute(text("SELECT 1"))).scalar_one()
        finally:
            await sessions.aclose()

    try:
        assert asyncio.run(run()) == 1
    except OSError:
        pytest.skip("PostgreSQL is not running")