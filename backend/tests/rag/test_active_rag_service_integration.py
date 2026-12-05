"""Integration coverage for the active legacy chat endpoint and RAG service."""

import logging
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.modules.rag.llm.config import LLMProviderError
from app.schemas import ChatRequest, EvidenceValidationReport, NLPAnalysisResult
from app.services import rag_service as rag_service_module
from app.services.rag_service import RAGOrchestratorService
from app.source_provenance import source_metadata_fingerprint
from main import app


QUESTION = "What is required to renew a national ID?"


class StubLLMProvider:
    """Deterministic provider double that never makes a network request."""

    def __init__(
        self,
        response: Any = "submitting the previous card is required [E1].",
        error: Exception | None = None,
    ) -> None:
        self.response = response
        self.error = error
        self.calls = 0

    def generate(self, system_prompt: str, user_prompt: str) -> Any:
        self.calls += 1
        if self.error is not None:
            raise self.error
        return self.response


class FakeAPIError(LLMProviderError):
    """Stand-in for an upstream LLM API exception."""


@pytest.fixture
def active_rag(
    monkeypatch: pytest.MonkeyPatch,
) -> tuple[RAGOrchestratorService, dict[str, Any], Any]:
    """Isolate the active orchestrator from DB, NLP, and retrieval services."""

    chunk = {
        "chunk_id": "test-chunk-1",
        "document_id": "test-document-1",
        "chunk_text": "Submitting the previous card is required for renewal.",
        "doc_code": "TEST-NID-1",
        "doc_title": "National ID renewal guide",
        "authority": "Civil Status Authority",
        "original_url": "https://digital.gov.eg/services/national-id",
        "publication_date": "2025-01-15",
        "last_updated": "2026-01-15",
        "service_category": "identity",
        "doc_status": "active",
        "verification_date": "2026-02-01",
        "reviewed_at": "2026-02-01",
        "verification_status": "verified",
        "is_official_verified": True,
        "reviewer_id": "integration-test",
        "review_notes": "Verified synthetic test fixture.",
        "review_evidence_url": "https://digital.gov.eg/services/national-id",
        "version": "1.0",
        "service_name_ar": "Renew national ID",
        "steps": ["Submit the previous card"],
        "required_documents": ["previous card"],
        "fees_text": "50 pounds",
        "processing_time": "7 days",
        "rerank_score": 0.95,
    }
    fingerprint = source_metadata_fingerprint(chunk)
    chunk["metadata_fingerprint"] = fingerprint
    chunk["reviewed_source_fingerprint"] = fingerprint
    nlp_result = NLPAnalysisResult(
        original_text=QUESTION,
        normalized_text=QUESTION,
        extracted_intent="national_id_application",
        extracted_intent_ar="National ID service",
        sub_type="renewal",
        structured_search_query=QUESTION,
    )
    sufficient_report = EvidenceValidationReport(
        is_sufficient=True,
        decision_path="path_1_verified_context",
        source_identity_verified=True,
        relevance_passed=True,
        max_relevance_score=0.95,
        grounding_score=1.0,
        freshness_status="verified_up_to_date",
    )
    original_evidence_validator = (
        rag_service_module.evidence_validator.validate_evidence
    )

    db_manager = rag_service_module.db_manager
    monkeypatch.setattr(
        db_manager,
        "get_or_create_session",
        lambda **kwargs: {
            "session_id": kwargs.get("session_id") or "test-session",
            "pending_intent": None,
            "awaiting_clarification": False,
            "last_intent": None,
            "last_sub_type": None,
        },
    )
    monkeypatch.setattr(db_manager, "log_chat_message", lambda **kwargs: None)
    monkeypatch.setattr(
        db_manager, "update_session_clarification", lambda **kwargs: None
    )
    monkeypatch.setattr(db_manager, "set_session_context", lambda **kwargs: None)
    monkeypatch.setattr(
        rag_service_module.nlp_service,
        "analyze_query",
        lambda **kwargs: nlp_result,
    )
    monkeypatch.setattr(
        rag_service_module.retrieval_service,
        "retrieve_and_rerank",
        lambda **kwargs: [chunk],
    )
    monkeypatch.setattr(
        rag_service_module.evidence_validator,
        "validate_evidence",
        lambda **kwargs: sufficient_report,
    )

    return RAGOrchestratorService(), chunk, original_evidence_validator


def set_provider(
    monkeypatch: pytest.MonkeyPatch,
    provider: StubLLMProvider,
) -> None:
    monkeypatch.setattr(
        rag_service_module,
        "create_llm_provider",
        lambda: provider,
    )


def assert_deterministic_legacy_answer(
    service: RAGOrchestratorService,
    response,
) -> None:
    assert response.decision_type == "answered"
    language = service._question_language(response.received_question)
    if language == "en":
        expected_answer = service._format_english_answer(response.structured_guidance)
    else:
        expected_answer = service._format_arabic_answer(
            response.structured_guidance,
            response.focus,
        )
    assert response.answer == expected_answer


def test_chat_endpoint_returns_grounded_llm_answer_and_compatible_citation(
    active_rag,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _, chunk, _ = active_rag
    set_provider(monkeypatch, StubLLMProvider())

    response = TestClient(app).post(
        "/api/v1/chat",
        headers={"Origin": "http://testserver"},
        json={"question": QUESTION, "user_id": "rag-integration-test"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["decision_type"] == "answered"
    assert payload["answer"] == "submitting the previous card is required [E1]."
    assert payload["structured_guidance"]["specific_service"] == chunk[
        "service_name_ar"
    ]
    assert len(payload["citations"]) == 1
    citation = payload["citations"][0]
    assert set(citation) == {
        "doc_code",
        "title",
        "authority",
        "original_url",
        "last_updated",
        "verification_date",
        "reviewed_at",
        "verification_status",
        "reviewer_id",
        "review_evidence_url",
        "version",
        "verification_status",
        "relevance_score",
        "document_id",
        "chunk_id",
        "page_number",
        "supporting_passage",
        "evidence_id",
    }
    assert citation["doc_code"] == chunk["doc_code"]
    assert citation["title"] == chunk["doc_title"]
    assert citation["authority"] == chunk["authority"]
    assert citation["original_url"] == chunk["original_url"]
    assert citation["last_updated"] == chunk["last_updated"]
    assert citation["verification_date"] is None
    assert citation["reviewed_at"] == chunk["reviewed_at"]
    assert citation["verification_status"] == "verified"
    assert citation["reviewer_id"] == chunk["reviewer_id"]
    assert citation["review_evidence_url"] == chunk["review_evidence_url"]
    assert citation["version"] == chunk["version"]
    assert citation["verification_status"]
    assert citation["relevance_score"] == chunk["rerank_score"]
    assert citation["document_id"] == chunk["document_id"]
    assert citation["chunk_id"] == chunk["chunk_id"]
    assert citation["page_number"] is None
    assert citation["supporting_passage"] == chunk["chunk_text"]
    assert citation["evidence_id"] == "E1"
    assert payload["generation"]["status"] == "generated"


def test_generated_citations_preserve_each_chunk_document_and_page(
    active_rag,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    service, first_chunk, _ = active_rag
    second_chunk = {
        **first_chunk,
        "chunk_id": "test-chunk-2",
        "document_id": "test-document-2",
        "doc_code": "TEST-NID-2",
        "doc_title": "National ID photo requirements",
        "chunk_text": "Applicants must provide one recent photograph.",
        "page_number": 2,
    }
    fingerprint = source_metadata_fingerprint(second_chunk)
    second_chunk["metadata_fingerprint"] = fingerprint
    second_chunk["reviewed_source_fingerprint"] = fingerprint
    monkeypatch.setattr(
        rag_service_module.retrieval_service,
        "retrieve_and_rerank",
        lambda **kwargs: [first_chunk, second_chunk],
    )
    set_provider(
        monkeypatch,
        StubLLMProvider(
            response=(
                "Submit the previous card for renewal [E1]. "
                "Provide one recent photograph [E2]."
            )
        ),
    )

    response = service.process_citizen_query(ChatRequest(question=QUESTION))

    assert response.generation.status == "generated"
    assert [citation.evidence_id for citation in response.citations] == ["E1", "E2"]
    assert response.citations[0].document_id == first_chunk["document_id"]
    assert response.citations[0].chunk_id == first_chunk["chunk_id"]
    assert response.citations[1].document_id == second_chunk["document_id"]
    assert response.citations[1].chunk_id == second_chunk["chunk_id"]
    assert response.citations[1].page_number == 2
    assert response.citations[1].supporting_passage == second_chunk["chunk_text"]


def test_unverified_candidates_are_excluded_before_generation(
    active_rag,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    service, verified_chunk, _ = active_rag
    unverified_chunk = {
        **verified_chunk,
        "chunk_id": "pending-chunk",
        "document_id": "pending-document",
        "verification_status": "pending_review",
        "is_official_verified": False,
    }
    provider = StubLLMProvider()
    monkeypatch.setattr(
        rag_service_module.retrieval_service,
        "retrieve_and_rerank",
        lambda **kwargs: [unverified_chunk],
    )
    set_provider(monkeypatch, provider)

    response = service.process_citizen_query(ChatRequest(question=QUESTION))

    assert response.decision_type == "safe_abstention"
    assert response.citations == []
    assert provider.calls == 0


def test_clarification_does_not_run_retrieval(
    active_rag,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    service, _, _ = active_rag
    clarification = NLPAnalysisResult(
        original_text="بطاقة الرقم القومي",
        normalized_text="بطاقة الرقم القومي",
        extracted_intent="national_id_application",
        extracted_intent_ar="National ID service",
        structured_search_query="إجراءات بطاقة الرقم القومي",
        needs_clarification=True,
        clarification_question="هل تريد استخراجها لأول مرة أم تجديدها؟",
        clarification_options=["أول مرة", "تجديد", "بدل فاقد"],
    )
    monkeypatch.setattr(
        rag_service_module.nlp_service,
        "analyze_query",
        lambda **kwargs: clarification,
    )
    monkeypatch.setattr(
        rag_service_module.retrieval_service,
        "retrieve_and_rerank",
        lambda **kwargs: pytest.fail("retrieval must be skipped for clarification"),
    )
    monkeypatch.setattr(
        rag_service_module.evidence_validator,
        "validate_evidence",
        lambda **kwargs: EvidenceValidationReport(
            is_sufficient=False,
            decision_path="path_2_clarification",
            source_identity_verified=True,
            relevance_passed=True,
            max_relevance_score=0.75,
            grounding_score=1.0,
            freshness_status="verified_up_to_date",
        ),
    )

    response = service.process_citizen_query(ChatRequest(question="بطاقة الرقم القومي"))

    assert response.decision_type == "clarification_needed"
    assert response.clarification_question == clarification.clarification_question


def test_legal_guardrail_does_not_run_retrieval(
    active_rag,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    service, _, _ = active_rag
    legal_request = NLPAnalysisResult(
        original_text="عايز ارفع قضية",
        normalized_text="عايز ارفع قضية",
        extracted_intent="unknown",
        extracted_intent_ar="غير محدد",
        structured_search_query="عايز ارفع قضية",
        is_legal_opinion_request=True,
    )
    monkeypatch.setattr(
        rag_service_module.nlp_service,
        "analyze_query",
        lambda **kwargs: legal_request,
    )
    monkeypatch.setattr(
        rag_service_module.retrieval_service,
        "retrieve_and_rerank",
        lambda **kwargs: pytest.fail("retrieval must be skipped for guardrail abstention"),
    )
    monkeypatch.setattr(
        rag_service_module.evidence_validator,
        "validate_evidence",
        lambda **kwargs: EvidenceValidationReport(
            is_sufficient=False,
            decision_path="path_2_safe_abstention",
            source_identity_verified=False,
            relevance_passed=False,
            max_relevance_score=0.0,
            grounding_score=0.0,
            freshness_status="not_applicable",
            abstention_reason="امتناع آمن",
        ),
    )

    response = service.process_citizen_query(ChatRequest(question="عايز ارفع قضية"))

    assert response.decision_type == "safe_abstention"


def test_provider_exception_returns_deterministic_legacy_answer(
    active_rag,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    service, _, _ = active_rag
    private_content_marker = "private-user-content-marker"
    caplog.set_level(logging.WARNING, logger=rag_service_module.__name__)
    set_provider(
        monkeypatch,
        StubLLMProvider(
            error=FakeAPIError(f"API failure for {private_content_marker}")
        ),
    )

    response = service.process_citizen_query(
        ChatRequest(question=QUESTION)
    )

    assert_deterministic_legacy_answer(service, response)
    assert "error_code=provider_error" in caplog.text
    assert private_content_marker not in caplog.text


@pytest.mark.parametrize("invalid_response", ["", "   ", None, {"choices": []}])
def test_empty_or_malformed_provider_output_returns_legacy_answer(
    active_rag,
    monkeypatch: pytest.MonkeyPatch,
    invalid_response: Any,
) -> None:
    service, _, _ = active_rag
    set_provider(monkeypatch, StubLLMProvider(response=invalid_response))

    response = service.process_citizen_query(
        ChatRequest(question=QUESTION)
    )

    assert_deterministic_legacy_answer(service, response)


def test_invalid_generated_citation_returns_deterministic_legacy_answer(
    active_rag,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    service, _, _ = active_rag
    caplog.set_level(logging.WARNING, logger=rag_service_module.__name__)
    set_provider(
        monkeypatch,
        StubLLMProvider(response="Submitting the previous card is required [E99]."),
    )

    response = service.process_citizen_query(
        ChatRequest(question=QUESTION)
    )

    assert_deterministic_legacy_answer(service, response)
    assert "reason=invalid_citations" in caplog.text


def test_failed_generated_answer_grounding_returns_legacy_answer(
    active_rag,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    service, _, _ = active_rag
    caplog.set_level(logging.WARNING, logger=rag_service_module.__name__)
    set_provider(
        monkeypatch,
        StubLLMProvider(
            response="A passport is issued on Mars instead of requiring the previous card [E1]."
        ),
    )

    response = service.process_citizen_query(
        ChatRequest(question=QUESTION)
    )

    assert_deterministic_legacy_answer(service, response)
    assert "reason=unsupported_claims" in caplog.text


def test_insufficient_retrieved_evidence_abstains_without_calling_llm(
    active_rag,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    service, _, original_evidence_validator = active_rag
    provider_factory_calls: list[bool] = []
    monkeypatch.setattr(
        rag_service_module.evidence_validator,
        "validate_evidence",
        original_evidence_validator,
    )
    monkeypatch.setattr(
        rag_service_module.retrieval_service,
        "retrieve_and_rerank",
        lambda **kwargs: [],
    )
    monkeypatch.setattr(
        rag_service_module,
        "create_llm_provider",
        lambda: provider_factory_calls.append(True),
    )

    response = service.process_citizen_query(
        ChatRequest(question=QUESTION)
    )

    assert response.decision_type == "safe_abstention"
    assert response.status == "abstention"
    assert response.citations == []
    assert provider_factory_calls == []
