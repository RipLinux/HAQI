import hashlib
import os
import shutil
import subprocess
import sys
import time
import uuid

import pytest
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import SQLAlchemyError

from app.database import DatabaseManager
from app.schemas import NLPAnalysisResult
from app.source_provenance import source_metadata_fingerprint


BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
POSTGRES_USER = "haqi_test"
DATABASE_NAME = "haqi_test"


class SyntheticEmbeddingProvider:
    model_id = "synthetic-8d-v1"

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self.embed_query(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        return [1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]

    def get_embedding_dimension(self) -> int:
        return 8


def _migration(database_url: str, revision: str) -> None:
    environment = {
        **os.environ,
        "DATABASE_URL": database_url,
        "ENVIRONMENT": "test",
    }
    result = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", revision],
        cwd=BACKEND_DIR,
        env=environment,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert result.returncode == 0, f"{result.stdout}\n{result.stderr}"


def _wait_for_postgres(database_url: str) -> None:
    engine = create_engine(database_url, connect_args={"connect_timeout": 2})
    deadline = time.monotonic() + 45
    try:
        while time.monotonic() < deadline:
            try:
                with engine.connect() as connection:
                    connection.execute(text("SELECT 1"))
                return
            except SQLAlchemyError:
                time.sleep(1)
        pytest.fail("Disposable PostgreSQL container did not become ready in 45 seconds")
    finally:
        engine.dispose()


def _document_data(doc_code: str, title: str, source_url: str) -> dict[str, str]:
    return {
        "doc_code": doc_code,
        "title": title,
        "authority": "Synthetic Test Authority",
        "original_url": source_url,
        "publication_date": "2026-01-01",
        "last_updated": "2026-01-01",
        "service_category": "identity",
        "version": "1",
    }


def _insert_chunk(
    manager: DatabaseManager,
    doc_code: str,
    source_url: str,
    content: str,
    page_number: int,
    embedding: list[float],
    model_id: str = "synthetic-8d-v1",
    dimensions: int = 8,
) -> str:
    chunk_id = hashlib.sha256(f"{doc_code}:{content}".encode()).hexdigest()
    content_hash = hashlib.sha256(
        f"synthetic-document:{doc_code}".encode()
    ).hexdigest()
    inserted = manager.persist_ingested_chunks(
        doc_code,
        source_url,
        content_hash,
        [
            {
                "chunk_id": chunk_id,
                "chunk_text": content,
                "page_number": page_number,
            }
        ],
    )
    assert inserted == 1
    manager.persist_embeddings(
        model_id,
        dimensions,
        [{"chunk_id": chunk_id, "embedding": embedding}],
    )
    return chunk_id


def test_real_pgvector_semantic_and_hybrid_retrieval(monkeypatch: pytest.MonkeyPatch):
    docker = shutil.which("docker")
    if docker is None:
        pytest.skip("Docker CLI is unavailable")

    container_name = f"haqi-pgvector-test-{uuid.uuid4().hex[:12]}"
    postgres_password = uuid.uuid4().hex
    docker_command = [
        docker,
        "run",
        "--detach",
        "--rm",
        "--name",
        container_name,
        "--publish",
        "127.0.0.1::5432",
        "--env",
        f"POSTGRES_USER={POSTGRES_USER}",
        "--env",
        f"POSTGRES_PASSWORD={postgres_password}",
        "--env",
        f"POSTGRES_DB={DATABASE_NAME}",
        "pgvector/pgvector:pg16",
    ]

    try:
        subprocess.run(
            docker_command,
            check=True,
            capture_output=True,
            text=True,
            timeout=180,
        )
        port_result = subprocess.run(
            [docker, "port", container_name, "5432/tcp"],
            check=True,
            capture_output=True,
            text=True,
            timeout=10,
        )
        host, port = port_result.stdout.strip().rsplit(":", 1)
        assert host == "127.0.0.1"
        database_url = (
            f"postgresql+psycopg2://{POSTGRES_USER}:{postgres_password}"
            f"@{host}:{port}/{DATABASE_NAME}"
        )
        _wait_for_postgres(database_url)
        _migration(database_url, "head")

        engine = create_engine(database_url, pool_pre_ping=True)
        manager = DatabaseManager(engine=engine)
        try:
            manager.check_ready()
            with engine.connect() as connection:
                vector_extension = connection.execute(
                    text("SELECT extname FROM pg_extension WHERE extname = 'vector'")
                ).scalar_one()
                assert vector_extension == "vector"
                assert "ix_document_embeddings_model" in {
                    index["name"] for index in inspect(engine).get_indexes("document_embeddings")
                }

            verified_url = "https://example.gov.eg/synthetic/verified"
            manager.create_document(
                _document_data("SYNTH-VERIFIED", "Identity card renewal", verified_url)
            )
            verified_chunk_id = _insert_chunk(
                manager,
                "SYNTH-VERIFIED",
                verified_url,
                "Renewing an identity card requires the previous identity card.",
                4,
                [1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
            )
            manager.record_source_review(
                "SYNTH-VERIFIED",
                "verified",
                "integration-test",
                verified_url,
                "Synthetic source accepted for retrieval integration testing.",
            )

            excluded_chunk_ids = []
            for suffix, review_status, document_status in (
                ("PENDING", None, "active"),
                ("REJECTED", "rejected", "active"),
                ("OUTDATED", "outdated", "active"),
                ("INACTIVE", "verified", "inactive"),
            ):
                doc_code = f"SYNTH-{suffix}"
                source_url = f"https://example.gov.eg/synthetic/{suffix.lower()}"
                document_data = _document_data(
                    doc_code, f"Identity renewal {suffix.lower()}", source_url
                )
                document_data["status"] = document_status
                manager.create_document(document_data)
                if review_status:
                    manager.record_source_review(
                        doc_code,
                        review_status,
                        "integration-test",
                        source_url,
                        f"Synthetic {suffix.lower()} source for exclusion testing.",
                    )
                excluded_chunk_ids.append(
                    _insert_chunk(
                        manager,
                        doc_code,
                        source_url,
                        f"Identity card renewal {suffix.lower()} review record.",
                        8,
                        [0.99, 0.01, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
                    )
                )

            other_model_chunk_id = _insert_chunk(
                manager,
                "SYNTH-VERIFIED",
                verified_url,
                "Unrelated synthetic information about archival storage.",
                5,
                [0.95, 0.05, 0.0, 0.0, 0.0, 0.0, 0.0],
                # This record tests dimension filtering, not lexical ranking.
                model_id="synthetic-7d-v1",
                dimensions=7,
            )
            assert verified_chunk_id and other_model_chunk_id and excluded_chunk_ids

            semantic = manager.search_semantic_chunks(
                [1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
                "synthetic-8d-v1",
                8,
                top_k=10,
            )
            assert [row["chunk_id"] for row in semantic] == [verified_chunk_id]
            assert semantic[0]["page_number"] == 4
            assert semantic[0]["doc_code"] == "SYNTH-VERIFIED"
            assert semantic[0]["metadata_fingerprint"] == semantic[0][
                "reviewed_source_fingerprint"
            ]
            assert manager.search_semantic_chunks(
                [1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
                "synthetic-7d-v1",
                8,
            ) == []

            from app.services import retrieval_integration

            monkeypatch.setattr(retrieval_integration, "db_manager", manager)
            hybrid_service = retrieval_integration.HybridRetrievalService(
                embedding_provider=SyntheticEmbeddingProvider(),
                candidate_k=10,
            )
            nlp_result = NLPAnalysisResult(
                original_text="identity card renewal",
                normalized_text="identity card renewal",
                extracted_intent="service_inquiry",
                extracted_intent_ar="استعلام",
                structured_search_query="identity card renewal",
            )
            hybrid = hybrid_service.retrieve_and_rerank(nlp_result, top_k=10)
            assert hybrid[0]["chunk_id"] == verified_chunk_id
            assert hybrid[0]["page_number"] == 4
            assert hybrid[0]["doc_code"] == "SYNTH-VERIFIED"
            assert hybrid[0]["semantic_score"] is not None
            assert hybrid[0]["hybrid_score"] > 0
            other_model_result = next(
                row for row in hybrid if row["chunk_id"] == other_model_chunk_id
            )
            assert other_model_result["semantic_score"] is None
        finally:
            engine.dispose()

        legacy_database = f"haqi_legacy_{uuid.uuid4().hex[:8]}"
        admin_url = database_url.rsplit("/", 1)[0] + "/postgres"
        admin_engine = create_engine(admin_url)
        try:
            with admin_engine.connect().execution_options(
                isolation_level="AUTOCOMMIT"
            ) as connection:
                connection.execute(text(f'CREATE DATABASE "{legacy_database}"'))
        finally:
            admin_engine.dispose()

        legacy_url = database_url.rsplit("/", 1)[0] + f"/{legacy_database}"
        _migration(legacy_url, "6f4a1d2b7c90")
        legacy_document = _document_data(
            "SYNTH-LEGACY",
            "Existing synthetic document",
            "https://example.gov.eg/synthetic/legacy",
        )
        legacy_fingerprint = source_metadata_fingerprint(legacy_document)
        legacy_engine = create_engine(legacy_url)
        try:
            with legacy_engine.begin() as connection:
                legacy_document_id = connection.execute(
                    text(
                        "INSERT INTO official_documents "
                        "(doc_code, title, authority, original_url, publication_date, "
                        "last_updated, service_category, verification_date, version, "
                        "is_official_verified, status) "
                        "VALUES (:doc_code, :title, :authority, :original_url, "
                        ":publication_date, :last_updated, :service_category, '', "
                        ":version, false, 'active') RETURNING id"
                    ),
                    legacy_document,
                ).scalar_one()
                connection.execute(
                    text(
                        "INSERT INTO service_chunks "
                        "(chunk_id, document_id, service_slug, service_name_ar, "
                        "sub_type, intent_tag, chunk_text, steps_json, "
                        "required_documents_json, eligibility_criteria_json, fees_text, "
                        "processing_time, keywords_ar, page_number, source_content_sha256) "
                        "VALUES (:chunk_id, :document_id, 'legacy', 'legacy', 'general', "
                        "'service_inquiry', 'Legacy synthetic passage', '[]', '[]', '[]', "
                        "'', '', '', 3, :content_hash)"
                    ),
                    {
                        "chunk_id": hashlib.sha256(b"legacy-chunk").hexdigest(),
                        "document_id": legacy_document_id,
                        "content_hash": hashlib.sha256(b"legacy-content").hexdigest(),
                    },
                )
                connection.execute(
                    text(
                        "INSERT INTO source_review_events "
                        "(doc_code, verification_status, reviewer_id, review_evidence_url, "
                        "review_notes, reviewed_source_fingerprint, reviewed_at) "
                        "VALUES (:doc_code, 'verified', 'integration-test', "
                        ":original_url, 'Preserve this synthetic review.', "
                        ":fingerprint, now())"
                    ),
                    {**legacy_document, "fingerprint": legacy_fingerprint},
                )

            _migration(legacy_url, "head")
            with legacy_engine.connect() as connection:
                migrated_document = connection.execute(
                    text(
                        "SELECT metadata_fingerprint FROM official_documents "
                        "WHERE doc_code = 'SYNTH-LEGACY'"
                    )
                ).scalar_one()
                preserved_review = connection.execute(
                    text(
                        "SELECT count(*) FROM source_review_events "
                        "WHERE doc_code = 'SYNTH-LEGACY' AND verification_status = 'verified'"
                    )
                ).scalar_one()
                preserved_chunk = connection.execute(
                    text(
                        "SELECT chunk_text, page_number, source_content_sha256 "
                        "FROM service_chunks WHERE service_slug = 'legacy'"
                    )
                ).one()
            assert migrated_document == legacy_fingerprint
            assert preserved_review == 1
            assert tuple(preserved_chunk) == (
                "Legacy synthetic passage",
                3,
                hashlib.sha256(b"legacy-content").hexdigest(),
            )
        finally:
            legacy_engine.dispose()
    finally:
        subprocess.run(
            [docker, "rm", "--force", container_name],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
