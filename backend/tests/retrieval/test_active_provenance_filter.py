from app.schemas import NLPAnalysisResult
from app.services.retrieval_integration import HybridRetrievalService
from app.source_provenance import source_metadata_fingerprint


def test_active_retrieval_uses_only_currently_verified_active_sources(monkeypatch):
    verified = {
        "chunk_id": "verified",
        "document_id": "doc-1",
        "chunk_text": "renew identity card",
        "service_name_ar": "Identity service",
        "doc_code": "TEST-1",
        "doc_title": "Identity service",
        "authority": "Synthetic Authority",
        "original_url": "https://example.gov.eg/source",
        "publication_date": "2026-01-01",
        "last_updated": "2026-01-01",
        "service_category": "identity",
        "version": "1",
        "verification_status": "verified",
        "is_official_verified": True,
        "doc_status": "active",
        "authority_id": "test-authority",
        "authority_status": "active",
        "reviewer_id": "test-reviewer",
        "review_evidence_url": "https://example.gov.eg/source",
        "review_notes": "Verified synthetic source for this test.",
        "reviewed_at": "2026-01-01T00:00:00Z",
    }
    fingerprint = source_metadata_fingerprint(verified)
    verified["metadata_fingerprint"] = fingerprint
    verified["reviewed_source_fingerprint"] = fingerprint
    candidates = [verified]
    for status in ("pending_review", "rejected", "outdated"):
        candidates.append(
            {
                **verified,
                "chunk_id": status,
                "verification_status": status,
                "is_official_verified": False,
            }
        )
    candidates.append({**verified, "chunk_id": "inactive", "doc_status": "inactive"})
    candidates.append(
        {
            **verified,
            "chunk_id": "inactive-authority",
            "authority_status": "inactive",
        }
    )
    monkeypatch.setattr(
        "app.services.retrieval_integration.db_manager.get_all_chunks_with_docs",
        lambda **kwargs: candidates,
    )
    query = NLPAnalysisResult(
        original_text="renew identity card",
        normalized_text="renew identity card",
        extracted_intent="service_inquiry",
        extracted_intent_ar="استعلام",
        structured_search_query="renew identity card",
    )

    results = HybridRetrievalService().retrieve_and_rerank(query)

    assert [result["chunk_id"] for result in results] == ["verified"]
