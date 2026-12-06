"""Verified-only semantic and keyword retrieval for the active RAG flow."""

import math
from collections import Counter
from typing import Any

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database import db_manager
from app.modules.retrieval.embeddings.base import EmbeddingProvider
from app.modules.retrieval.embeddings.model_registry import get_embedding_provider
from app.modules.retrieval.hybrid_search.fusion import reciprocal_rank_fusion
from app.modules.retrieval.legacy_adapter import LegacyRetrievalAdapter
from app.schemas import NLPAnalysisResult
from app.services.authority_routing import chunk_matches_intent_authority
from app.services.cache import query_embedding_cache
from app.services.nlp_integration import normalize_arabic_text
from app.source_provenance import source_metadata_fingerprint


class HybridRetrievalService:
    """Combine canonical database vector search and BM25 with reciprocal rank fusion."""

    def __init__(
        self,
        k1: float = 1.5,
        b: float = 0.75,
        *,
        embedding_provider: EmbeddingProvider | None = None,
        fusion_constant: int = 60,
        candidate_k: int = 20,
        similarity_threshold: float | None = None,
    ) -> None:
        if k1 <= 0 or not math.isfinite(k1):
            raise ValueError("k1 must be a positive finite number")
        if not 0 <= b <= 1 or not math.isfinite(b):
            raise ValueError("b must be between 0 and 1")
        if fusion_constant < 1:
            raise ValueError("fusion_constant must be positive")
        if candidate_k < 1:
            raise ValueError("candidate_k must be positive")
        if similarity_threshold is not None and (
            not math.isfinite(similarity_threshold)
            or not -1 <= similarity_threshold <= 1
        ):
            raise ValueError("similarity_threshold must be between -1 and 1")

        self.k1 = k1
        self.b = b
        self.fusion_constant = fusion_constant
        self.candidate_k = candidate_k
        settings = get_settings()
        self.similarity_threshold = (
            similarity_threshold
            if similarity_threshold is not None
            else settings.semantic_similarity_threshold
        )
        configured_model = settings.embedding_model_id
        self.retrieval_mode = (
            "hybrid"
            if (
                embedding_provider is not None
                or settings.retrieval_mode == "hybrid"
                or bool(configured_model)
            )
            else "bm25"
        )
        self.embedding_provider = embedding_provider or (
            get_embedding_provider(configured_model)
            if (configured_model and self.retrieval_mode == "hybrid")
            else None
        )

    @staticmethod
    def _is_verified_active_source(chunk: dict[str, Any]) -> bool:
        return (
            chunk.get("is_official_verified") is True
            and chunk.get("verification_status") == "verified"
            and chunk.get("doc_status") == "active"
            and (
                not chunk.get("authority_id")
                or chunk.get("authority_status") == "active"
            )
            and bool(chunk.get("reviewer_id"))
            and bool(chunk.get("review_evidence_url"))
            and bool(chunk.get("review_notes"))
            and bool(chunk.get("reviewed_at"))
            and chunk.get("metadata_fingerprint")
            == chunk.get("reviewed_source_fingerprint")
            and chunk.get("metadata_fingerprint")
            == source_metadata_fingerprint(chunk)
            and chunk.get("source_content_sha256")
            == chunk.get("content_sha256")
            and chunk.get("reviewed_content_sha256")
            == chunk.get("content_sha256")
        )

    def retrieve_and_rerank(
        self,
        nlp_result: NLPAnalysisResult,
        service_category_filter: str | None = None,
        top_k: int = 3,
        custom_chunks: list[dict[str, Any]] | None = None,
        db_session: Session | None = None,
    ) -> list[dict[str, Any]]:
        if not 1 <= top_k <= 100:
            raise ValueError("top_k must be between 1 and 100")

        candidates = db_manager.get_all_chunks_with_docs(
            service_category=service_category_filter,
            db_session=db_session,
        )
        if custom_chunks is not None:
            requested_ids = {
                str(chunk.get("chunk_id"))
                for chunk in custom_chunks
                if chunk.get("chunk_id") is not None
            }
            candidates = [
                chunk for chunk in candidates if str(chunk.get("chunk_id")) in requested_ids
            ]
        candidates = [
            chunk
            for chunk in candidates
            if self._is_verified_active_source(chunk)
            and chunk_matches_intent_authority(chunk, nlp_result.extracted_intent)
        ]
        if not candidates:
            return []

        query_text = f"{nlp_result.original_text} {nlp_result.structured_search_query}".strip()
        query_tokens = normalize_arabic_text(query_text).split()
        tokenized_docs = [
            normalize_arabic_text(
                " ".join(
                    [
                        chunk.get("service_name_ar", ""),
                        chunk.get("chunk_text", ""),
                        chunk.get("keywords_ar", ""),
                        " ".join(chunk.get("steps", [])),
                        " ".join(chunk.get("required_documents", [])),
                    ]
                )
            ).split()
            for chunk in candidates
        ]

        avg_dl = sum(map(len, tokenized_docs)) / len(tokenized_docs)
        keyword_scores = [
            self._compute_bm25(
                query_tokens, document_tokens, tokenized_docs, len(tokenized_docs), avg_dl
            )
            for document_tokens in tokenized_docs
        ]
        keyword_ranked = [
            chunk
            for _, chunk in sorted(
                (
                    (score, chunk)
                    for score, chunk in zip(keyword_scores, candidates)
                    if score > 0
                ),
                key=lambda pair: (-pair[0], str(pair[1]["chunk_id"])),
            )[: self.candidate_k]
        ]
        keyword_score_by_id = {
            str(chunk["chunk_id"]): score
            for score, chunk in zip(keyword_scores, candidates)
        }

        semantic_ranked: list[dict[str, Any]] = []
        if (
            self.retrieval_mode == "hybrid"
            and self.embedding_provider is not None
            and query_text
        ):
            try:
                provider = self.embedding_provider
                cache_key = f"{provider.model_id}:{normalize_arabic_text(query_text)}"
                query_vector = query_embedding_cache.get(cache_key)
                if query_vector is None:
                    query_vector = provider.embed_query(query_text)
                    query_embedding_cache.set(cache_key, query_vector)
                dimensions = provider.get_embedding_dimension()
                semantic_ranked = db_manager.search_semantic_chunks(
                    vector=query_vector,
                    embedding_model_id=provider.model_id,
                    dimensions=dimensions,
                    top_k=self.candidate_k,
                    similarity_threshold=self.similarity_threshold,
                    db_session=db_session,
                )
                semantic_ranked = [
                    chunk
                    for chunk in semantic_ranked
                    if self._is_verified_active_source(chunk)
                    and chunk_matches_intent_authority(chunk, nlp_result.extracted_intent)
                ]
            except RuntimeError:
                # Non-PostgreSQL or unconfigured vector backend falls back safely to BM25.
                semantic_ranked = []

        candidate_by_id = {str(chunk["chunk_id"]): chunk for chunk in candidates}
        semantic_score_by_id = {
            str(chunk["chunk_id"]): chunk["semantic_score"] for chunk in semantic_ranked
        }
        semantic_contracts = LegacyRetrievalAdapter.convert_many(semantic_ranked)
        keyword_contracts = LegacyRetrievalAdapter.convert_many(keyword_ranked)
        fused = reciprocal_rank_fusion(
            [semantic_contracts, keyword_contracts],
            fusion_constant=self.fusion_constant,
            top_k=min(self.candidate_k, len(candidates)),
        )

        max_keyword_score = max(keyword_score_by_id.values(), default=0.0)
        results: list[dict[str, Any]] = []
        for result in fused:
            chunk_id = result.metadata["legacy_chunk_id"]
            chunk = candidate_by_id.get(chunk_id)
            if chunk is None or not self._is_verified_active_source(chunk):
                continue
            keyword_score = keyword_score_by_id.get(chunk_id, 0.0)
            semantic_score = semantic_score_by_id.get(chunk_id)
            hybrid_score = float(result.score or 0.0)
            rerank_score = self._cross_encoder_rerank(
                nlp_result, chunk, hybrid_score
            )
            enriched = dict(chunk)
            enriched["keyword_score"] = (
                round(keyword_score / max_keyword_score, 4)
                if max_keyword_score > 0
                else 0.0
            )
            enriched["semantic_score"] = semantic_score
            enriched["hybrid_score"] = hybrid_score
            enriched["rerank_score"] = round(rerank_score, 4)
            enriched["retrieval_rank"] = result.rank
            results.append(enriched)

        results.sort(
            key=lambda result: (
                -result["rerank_score"],
                -(result["hybrid_score"] or 0.0),
                str(result["chunk_id"]),
            )
        )
        return results[:top_k]

    def _compute_bm25(
        self,
        query_tokens: list[str],
        doc_tokens: list[str],
        all_docs: list[list[str]],
        document_count: int,
        average_length: float,
    ) -> float:
        if not query_tokens or not doc_tokens:
            return 0.0
        doc_counts = Counter(doc_tokens)
        score = 0.0
        for token in set(query_tokens):
            document_frequency = sum(1 for document in all_docs if token in document)
            if document_frequency == 0:
                continue
            inverse_frequency = math.log(
                1.0
                + (document_count - document_frequency + 0.5)
                / (document_frequency + 0.5)
            )
            term_frequency = doc_counts.get(token, 0)
            denominator = term_frequency + self.k1 * (
                1.0 - self.b + self.b * (len(doc_tokens) / max(average_length, 1.0))
            )
            score += inverse_frequency * (
                term_frequency * (self.k1 + 1.0) / max(denominator, 1e-6)
            )
        return score

    @staticmethod
    def _cross_encoder_rerank(
        nlp_result: NLPAnalysisResult,
        chunk: dict[str, Any],
        hybrid_score: float,
    ) -> float:
        """Apply the existing intent and subtype alignment adjustment."""
        if nlp_result.is_out_of_scope or nlp_result.is_legal_opinion_request:
            return min(0.18, hybrid_score * 0.25)

        score = hybrid_score
        chunk_intent = chunk.get("intent_tag")
        if chunk_intent == nlp_result.extracted_intent:
            score += 0.30
            if nlp_result.sub_type and chunk.get("sub_type") == nlp_result.sub_type:
                score += 0.20
            elif (
                nlp_result.sub_type
                and chunk.get("sub_type") != nlp_result.sub_type
                and chunk.get("sub_type") != "general"
            ):
                score -= 0.25
        elif (
            nlp_result.extracted_intent
            and nlp_result.extracted_intent != "unknown"
            and chunk_matches_intent_authority(chunk, nlp_result.extracted_intent)
        ):
            score += 0.30
        else:
            score *= 0.45

        return max(0.0, min(1.0, score))


retrieval_service = HybridRetrievalService()
