
"""Build a deterministic, source-aware context from retrieved chunks."""

import json
from collections.abc import Sequence
from dataclasses import dataclass

from app.contracts.retrieval import RetrievedChunk


@dataclass(frozen=True, slots=True)
class ContextBuildResult:
    """Context text and the exact evidence chunks used to build it."""

    context_text: str
    chunks: tuple[RetrievedChunk, ...]


class ContextBuilder:
    """Prepare ranked retrieval results for grounded answer generation."""

    def __init__(self, max_chunks: int = 8, max_context_chars: int = 3600) -> None:
        if max_chunks < 1:
            raise ValueError("max_chunks must be positive")
        if max_context_chars < 200:
            raise ValueError("max_context_chars must be at least 200")

        self.max_chunks = max_chunks
        self.max_context_chars = max_context_chars

    def build(self, chunks: Sequence[RetrievedChunk]) -> ContextBuildResult:
        """Filter invalid chunks, remove duplicates, and format evidence within context budget."""

        selected: list[RetrievedChunk] = []
        seen_chunk_ids: set[str] = set()
        total_passage_chars = 0

        for chunk in chunks:
            chunk_id = str(chunk.chunk_id)

            if chunk_id in seen_chunk_ids:
                continue

            if not chunk.text or not chunk.text.strip():
                continue

            passage_len = len(chunk.text.strip())
            if selected and (total_passage_chars + passage_len) > self.max_context_chars:
                continue

            selected.append(chunk)
            seen_chunk_ids.add(chunk_id)
            total_passage_chars += passage_len

            if len(selected) >= self.max_chunks:
                break

        context_parts: list[dict[str, str | None]] = []

        for index, chunk in enumerate(selected, start=1):
            metadata = chunk.metadata
            display_url = chunk.source_url
            if display_url and len(display_url) > 140:
                display_url = display_url[:140] + "..."
            passage = (chunk.text or "").strip()
            if passage:
                passage = (
                    passage.replace("تجاوز إلى المحتوى الرئيسي", "")
                    .replace("قنوات الخدمة و مراكز \"خدمات مصر\"", "قنوات الخدمة:")
                    .strip()
                )
            context_parts.append(
                {
                    "evidence_id": f"[E{index}]",
                    "chunk_id": metadata.get("legacy_chunk_id", str(chunk.chunk_id)),
                    "document_id": metadata.get(
                        "legacy_document_id", str(chunk.document_id)
                    ),
                    "document_title": metadata.get("doc_title"),
                    "source_url": display_url,
                    "page_number": metadata.get("page_number"),
                    "verification_status": metadata.get("verification_status"),
                    "passage": passage or None,
                }
            )

        return ContextBuildResult(
            context_text=(
                json.dumps(context_parts, ensure_ascii=False) if context_parts else ""
            ),
            chunks=tuple(selected),
        )
