"""Registered-source document extraction, chunking, and optional embedding."""

import hashlib
import re
import tempfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.database import DatabaseManager
from app.modules.ingestion.chunkers.document_chunker import chunk_text
from app.modules.ingestion.cleaners.arabic_cleaner import clean_arabic_text
from app.modules.ingestion.extractors.html_extractor import extract_html
from app.modules.ingestion.extractors.pdf_extractor import extract_pdf
from app.modules.retrieval.embeddings.base import EmbeddingProvider
from app.modules.ingestion.secure_fetcher import download_registered_source
from app.source_provenance import extracted_content_fingerprint

MAX_INGESTION_FILE_BYTES = 25 * 1024 * 1024


@dataclass(frozen=True)
class IngestionResult:
    doc_code: str
    source_content_sha256: str
    chunk_ids: tuple[str, ...]
    chunks_inserted: int
    embeddings_persisted: int
    extraction_quality: dict[str, Any]
    raw_response_sha256: str = ""
    extracted_content_sha256: str = ""


def _extract_pages(
    path: Path, payload: bytes
) -> tuple[list[tuple[int | None, str]], dict[str, Any]]:
    suffix = path.suffix.lower()
    flags: list[str] = []
    suspected_ocr_pages: list[int] = []
    replacement_characters = 0
    if suffix == ".pdf":
        if not payload.startswith(b"%PDF-"):
            raise ValueError("PDF file signature is invalid")
        pages = [
            (page["page_number"], page["text"])
            for page in extract_pdf(str(path), include_empty_pages=True)
        ]
        suspected_ocr_pages = [
            page_number
            for page_number, text in pages
            if page_number is not None and not text.strip()
        ]
    elif suffix in {".html", ".htm"}:
        decoded = payload.decode("utf-8", errors="replace")
        replacement_characters = decoded.count("\ufffd")
        if replacement_characters:
            flags.append("utf8_replacement_characters")
        document = extract_html(str(path), content=decoded)
        pages = [(None, document["text"])]
    else:
        raise ValueError("Only PDF and HTML documents can be ingested")

    extracted_text = "\n".join(text for _, text in pages)
    extracted_replacements = extracted_text.count("\ufffd")
    replacement_characters = max(replacement_characters, extracted_replacements)
    if replacement_characters and "utf8_replacement_characters" not in flags:
        flags.append("utf8_replacement_characters")
    arabic_characters = len(re.findall(r"[\u0600-\u06ff]", extracted_text))
    empty_pages = sum(not text.strip() for _, text in pages)
    if suspected_ocr_pages:
        flags.append("suspected_ocr")
    if empty_pages:
        flags.append("empty_or_unextractable_pages")
    if len(extracted_text.strip()) < 40:
        flags.append("low_extracted_text")
    if arabic_characters:
        flags.append("rtl_reading_order_manual_review")

    quality = {
        "extraction_success": bool(extracted_text.strip()),
        "content_type": "application/pdf" if suffix == ".pdf" else "text/html",
        "page_count": len(pages),
        "pages_with_text": sum(bool(text.strip()) for _, text in pages),
        "empty_pages": empty_pages,
        "character_count": len(extracted_text),
        "arabic_character_count": arabic_characters,
        "replacement_character_count": replacement_characters,
        "suspected_ocr_pages": suspected_ocr_pages,
        "reading_order_review_required": bool(arabic_characters),
        "manual_review_required": bool(flags),
        "quality_flags": flags,
    }
    return pages, quality


def _chunk_id(
    doc_code: str,
    source_content_sha256: str,
    page_number: int | None,
    chunk_index: int,
    text: str,
) -> str:
    identity = "\0".join(
        (
            doc_code,
            source_content_sha256,
            str(page_number or ""),
            str(chunk_index),
            text,
        )
    )
    return hashlib.sha256(identity.encode("utf-8")).hexdigest()


def ingest_document_file(
    database: DatabaseManager,
    doc_code: str,
    file_path: str | Path,
    source_url: str,
    *,
    embedding_provider: EmbeddingProvider | None = None,
    chunk_size: int = 1000,
    overlap: int = 150,
    fetch_metadata: dict[str, Any] | None = None,
    discovered_at: datetime | None = None,
    expected_authority_fingerprint: str | None = None,
) -> IngestionResult:
    """Ingest a local copy only when its URL matches a registered source."""

    path = Path(file_path)
    if not path.is_file():
        raise FileNotFoundError(path)

    if path.stat().st_size > MAX_INGESTION_FILE_BYTES:
        raise ValueError("Document exceeds the 25 MiB ingestion limit")
    with path.open("rb") as document_file:
        payload = document_file.read(MAX_INGESTION_FILE_BYTES + 1)
    if len(payload) > MAX_INGESTION_FILE_BYTES:
        raise ValueError("Document exceeds the 25 MiB ingestion limit")
    raw_response_sha256 = hashlib.sha256(payload).hexdigest()
    pages, extraction_quality = _extract_pages(path, payload)
    extracted_content_sha256 = extracted_content_fingerprint(pages)
    if fetch_metadata:
        extraction_quality.update(fetch_metadata)
    records: list[dict[str, Any]] = []
    for page_number, page_text in pages:
        normalized_text = clean_arabic_text(page_text)
        for index, chunk in enumerate(
            chunk_text(normalized_text, chunk_size=chunk_size, overlap=overlap)
        ):
            records.append(
                {
                    "chunk_id": _chunk_id(
                        doc_code,
                        extracted_content_sha256,
                        page_number,
                        index,
                        chunk,
                    ),
                    "chunk_text": chunk,
                    "page_number": page_number,
                }
            )

    chunks_inserted = database.persist_ingested_chunks(
        doc_code,
        source_url,
        extracted_content_sha256,
        records,
        document_type="pdf" if path.suffix.lower() == ".pdf" else "html",
        extraction_quality=extraction_quality,
        discovered_at=discovered_at or datetime.now(timezone.utc),
        expected_authority_fingerprint=expected_authority_fingerprint,
        raw_response_sha256=raw_response_sha256,
        extracted_content_sha256=extracted_content_sha256,
    )

    embeddings_persisted = 0
    if embedding_provider is not None and records:
        dimension = embedding_provider.get_embedding_dimension()
        vectors = embedding_provider.embed_documents(
            [record["chunk_text"] for record in records]
        )
        if len(vectors) != len(records):
            raise ValueError("The embedding provider must return one vector per chunk")
        embeddings_persisted = database.persist_embeddings(
            embedding_provider.model_id,
            dimension,
            [
                {"chunk_id": record["chunk_id"], "embedding": vector}
                for record, vector in zip(records, vectors, strict=True)
            ],
        )

    return IngestionResult(
        doc_code=doc_code,
        source_content_sha256=extracted_content_sha256,
        chunk_ids=tuple(record["chunk_id"] for record in records),
        chunks_inserted=chunks_inserted,
        embeddings_persisted=embeddings_persisted,
        extraction_quality=extraction_quality,
        raw_response_sha256=raw_response_sha256,
        extracted_content_sha256=extracted_content_sha256,
    )


def ingest_registered_source(
    database: DatabaseManager,
    doc_code: str,
    *,
    embedding_provider: EmbeddingProvider | None = None,
    chunk_size: int = 1000,
    overlap: int = 150,
) -> IngestionResult:
    """Fetch and ingest only the URL attached to an active registered authority."""

    fetched = download_registered_source(database, doc_code)
    source = database.get_registered_source_for_ingestion(doc_code)
    if (
        source["original_url"] != fetched.registered_url
        or source["authority_fingerprint"] != fetched.authority_fingerprint
        or source["document_status"] != "active"
        or source["authority_status"] != "active"
    ):
        raise ValueError("Source registry changed during fetch; ingestion was cancelled")
    suffix = ".pdf" if fetched.content_type == "application/pdf" else ".html"
    with tempfile.TemporaryDirectory(prefix="haqi-ingestion-") as directory:
        path = Path(directory) / f"source{suffix}"
        path.write_bytes(fetched.content)
        return ingest_document_file(
            database,
            doc_code,
            path,
            source["original_url"],
            embedding_provider=embedding_provider,
            chunk_size=chunk_size,
            overlap=overlap,
            fetch_metadata={
                "fetch_final_url": fetched.final_url,
                "fetch_content_type": fetched.content_type,
                "fetch_size_bytes": len(fetched.content),
            },
            discovered_at=fetched.fetched_at,
            expected_authority_fingerprint=fetched.authority_fingerprint,
        )
