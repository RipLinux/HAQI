import fitz
import pytest
from sqlalchemy import select

from app.database import DatabaseManager
from app.models import DocumentEmbeddingORM
from app.modules.ingestion.cleaners.arabic_cleaner import clean_arabic_text
from app.modules.ingestion.ingestor import ingest_document_file
from app.modules.retrieval.embeddings.embedding_model import FakeEmbeddingProvider


def create_document(database, doc_code="TEST-DOC", source_url="https://example.gov.eg/doc"):
    return database.create_document(
        {
            "doc_code": doc_code,
            "title": "Synthetic document",
            "authority": "Test authority",
            "original_url": source_url,
            "service_category": "test",
        }
    )


def test_arabic_cleaning_is_conservative():
    assert clean_arabic_text("  مُتـاح\u00a0للجميع  ") == "متاح للجميع"


def test_html_ingestion_is_idempotent_and_persists_embedding_provenance(tmp_path):
    source_url = "https://example.gov.eg/doc"
    database = DatabaseManager(
        db_path=str(tmp_path / "ingestion.db"),
        initialize_schema=True,
    )
    create_document(database, source_url=source_url)
    html_path = tmp_path / "synthetic.html"
    html_path.write_text(
        "<html><title>Test</title><main><p>Renew a service using the current card.</p>"
        "</main></html>",
        encoding="utf-8",
    )
    provider = FakeEmbeddingProvider(dimension=7, model_id="synthetic-model-v1")

    first = ingest_document_file(
        database,
        "TEST-DOC",
        html_path,
        source_url,
        embedding_provider=provider,
        chunk_size=32,
        overlap=4,
    )
    second = ingest_document_file(
        database,
        "TEST-DOC",
        html_path,
        source_url,
        embedding_provider=provider,
        chunk_size=32,
        overlap=4,
    )

    assert first.chunk_ids
    assert first.chunk_ids == second.chunk_ids
    assert first.chunks_inserted == len(first.chunk_ids)
    assert second.chunks_inserted == 0
    assert first.embeddings_persisted == len(first.chunk_ids)
    assert second.embeddings_persisted == len(second.chunk_ids)
    chunks = database.get_all_chunks_with_docs()
    assert {chunk["chunk_id"] for chunk in chunks} == set(first.chunk_ids)
    assert all(chunk["page_number"] is None for chunk in chunks)
    assert all(
        chunk["source_content_sha256"] == first.source_content_sha256
        for chunk in chunks
    )
    with database._session_scope() as session:
        embeddings = list(session.scalars(select(DocumentEmbeddingORM)))
    assert len(embeddings) == len(first.chunk_ids)
    assert all(item.embedding_model_id == "synthetic-model-v1" for item in embeddings)
    assert all(item.dimensions == 7 for item in embeddings)


def test_pdf_ingestion_preserves_page_number(tmp_path):
    database = DatabaseManager(
        db_path=str(tmp_path / "pdf-ingestion.db"),
        initialize_schema=True,
    )
    source_url = "https://example.gov.eg/pdf"
    create_document(database, source_url=source_url)
    pdf_path = tmp_path / "synthetic.pdf"
    pdf = fitz.open()
    page = pdf.new_page()
    page.insert_text((72, 72), "A synthetic service document")
    pdf.save(pdf_path)
    pdf.close()

    result = ingest_document_file(database, "TEST-DOC", pdf_path, source_url)

    chunks = database.get_all_chunks_with_docs()
    assert result.chunk_ids
    assert {chunk["page_number"] for chunk in chunks} == {1}
    assert all(chunk["doc_code"] == "TEST-DOC" for chunk in chunks)


def test_ingestion_rejects_unregistered_source_url(tmp_path):
    database = DatabaseManager(
        db_path=str(tmp_path / "unregistered-source.db"),
        initialize_schema=True,
    )
    create_document(database)
    html_path = tmp_path / "synthetic.html"
    html_path.write_text("<main><p>Sample</p></main>", encoding="utf-8")

    with pytest.raises(ValueError, match="must match the registered source"):
        ingest_document_file(
            database,
            "TEST-DOC",
            html_path,
            "https://unregistered.example/doc",
        )


def test_embedding_model_cannot_change_dimensions_under_same_identity(tmp_path):
    database = DatabaseManager(
        db_path=str(tmp_path / "embedding-dimensions.db"),
        initialize_schema=True,
    )
    source_url = "https://example.gov.eg/doc"
    create_document(database, source_url=source_url)
    html_path = tmp_path / "synthetic.html"
    html_path.write_text("<main><p>Sample text</p></main>", encoding="utf-8")
    result = ingest_document_file(database, "TEST-DOC", html_path, source_url)
    chunk_id = result.chunk_ids[0]

    database.persist_embeddings(
        "model-with-fixed-identity",
        2,
        [{"chunk_id": chunk_id, "embedding": [0.1, 0.2]}],
    )
    with pytest.raises(ValueError, match="another dimension"):
        database.persist_embeddings(
            "model-with-fixed-identity",
            3,
            [{"chunk_id": chunk_id, "embedding": [0.1, 0.2, 0.3]}],
        )
