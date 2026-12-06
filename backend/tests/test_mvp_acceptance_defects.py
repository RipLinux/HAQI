"""Regression tests for the 4 confirmed HAQI MVP acceptance defects."""

from __future__ import annotations

import httpx
import pytest

from app.core.config import get_settings
from app.database import DatabaseManager
from app.modules.rag.llm import (
    LLMProviderError,
    LLMTimeoutError,
    OllamaLocalProvider,
    OpenAICompatibleAPIProvider,
    create_llm_provider,
)
from app.services.evidence_validator import evidence_validator
from app.services.nlp_integration import nlp_service


# ---------------------------------------------------------------------------
# Defect 1: Registered Government Authority Validation
# ---------------------------------------------------------------------------
def _base_moss_chunk(**overrides: object) -> dict[str, object]:
    chunk: dict[str, object] = {
        "doc_code": "PILOT-MOSS-1",
        "authority_id": "moss",
        "authority_status": "active",
        "authority_name": "Ministry of Social Solidarity",
        "authority_official_domains": ["moss.gov.eg"],
        "authority": "Ministry of Social Solidarity",
        "original_url": "https://www.moss.gov.eg/takaful-karama",
        "is_official_verified": True,
        "verification_status": "verified",
    }
    chunk.update(overrides)
    return chunk


def test_registered_active_official_authority_is_accepted() -> None:
    assert evidence_validator._verify_source_authority(_base_moss_chunk()) is True


def test_inactive_or_unregistered_authority_is_rejected() -> None:
    inactive = _base_moss_chunk(authority_status="inactive")
    assert evidence_validator._verify_source_authority(inactive) is False

    unregistered = {
        "doc_code": "UNREG-1",
        "authority": "Unofficial Portal",
        "original_url": "https://unofficial.example.org/doc",
        "is_official_verified": True,
    }
    assert evidence_validator._verify_source_authority(unregistered) is False


def test_lookalike_malicious_hostname_is_rejected() -> None:
    lookalike = _base_moss_chunk(
        original_url="https://moss.gov.eg.attacker.example/takaful-karama"
    )
    assert evidence_validator._verify_source_authority(lookalike) is False


def test_incorrect_source_domain_for_registered_authority_is_rejected() -> None:
    wrong_domain = _base_moss_chunk(original_url="https://moi.gov.eg/takaful-karama")
    assert evidence_validator._verify_source_authority(wrong_domain) is False


# ---------------------------------------------------------------------------
# Defect 2: Ingested Document Intent Association & Relevance Thresholds
# ---------------------------------------------------------------------------
def test_ingested_moss_document_infers_supported_intent_not_blanket() -> None:
    assert (
        DatabaseManager._infer_document_intent(
            "برنامج الدعم النقدي المشروط تكافل وكرامة",
            "نسبة حضور الأطفال في المدارس لا تقل عن 80%",
        )
        == "social_pension_support"
    )
    assert (
        DatabaseManager._infer_document_intent(
            "تقرير إحصائي عام",
            "بيانات إدارية داخلية غير مرتبطة بخدمة مواطن محددة.",
        )
        == "source_document"
    )


def test_relevant_moss_query_passes_validation_while_low_score_and_unrelated_fail() -> None:
    nlp_moss = nlp_service.analyze_query(
        "ما هي شروط تعليم الأبناء وسنهم في برنامج تكافل وكرامة؟"
    )
    verified_chunk = _base_moss_chunk(
        chunk_id="c1",
        intent_tag="social_pension_support",
        sub_type="general",
        rerank_score=0.52,
        last_updated="",
        chunk_text="الأطفال بعد سن 6 سنوات تكون ملتحقة بالتعليم وتحضر بنسبة 80%",
        steps=[],
        required_documents=[],
    )
    report_ok = evidence_validator.validate_evidence(nlp_moss, [verified_chunk])
    assert report_ok.is_sufficient is True
    assert report_ok.source_identity_verified is True
    assert report_ok.relevance_passed is True

    # Relevance threshold remains active
    low_score_chunk = dict(verified_chunk, rerank_score=0.10)
    report_low = evidence_validator.validate_evidence(nlp_moss, [low_score_chunk])
    assert report_low.is_sufficient is False
    assert report_low.relevance_passed is False

    # Unverified chunk remains rejected
    unverified_chunk = dict(verified_chunk, is_official_verified=False)
    report_unverified = evidence_validator.validate_evidence(nlp_moss, [unverified_chunk])
    assert report_unverified.is_sufficient is False
    assert report_unverified.source_identity_verified is False

    # Unrelated driving-license query safely abstains
    nlp_unrelated = nlp_service.analyze_query(
        "ما هي خطوات ورسوم تجديد رخصة القيادة الخاصة؟"
    )
    report_unrelated = evidence_validator.validate_evidence(nlp_unrelated, [verified_chunk])
    assert report_unrelated.is_sufficient is False
    assert report_unrelated.decision_path == "path_2_safe_abstention"


# ---------------------------------------------------------------------------
# Defect 3: Arabic NLP Intent Resolution & Conversational Follow-ups
# ---------------------------------------------------------------------------
def test_single_word_karama_resolves_to_social_pension_support() -> None:
    result = nlp_service.analyze_query("كرامة")
    assert result.extracted_intent == "social_pension_support"
    assert not result.is_out_of_scope


@pytest.mark.parametrize(
    "query",
    [
        "شروط كرامة",
        "ما هو شرط الدخل الشهري في برنامج كرامة؟",
        "شروط معاش كرامه ايه؟",
        "ما هي شروط برنامج تكافل؟",
        "شروط الدعم النقدي المشروط",
    ],
)
def test_karama_and_takaful_variants_resolve_to_social_pension_support(query: str) -> None:
    result = nlp_service.analyze_query(query)
    assert result.extracted_intent == "social_pension_support"
    assert not result.needs_clarification
    assert not result.is_out_of_scope


def test_relevant_moss_followups_inherit_context_while_unrelated_do_not() -> None:
    followup_q2 = nlp_service.analyze_query(
        "ما هي نسبة حضور الأطفال في المدارس المطلوبة؟",
        last_intent="social_pension_support",
        last_sub_type="general",
    )
    assert followup_q2.extracted_intent == "social_pension_support"
    assert not followup_q2.needs_clarification
    assert followup_q2.entities.get("used_conversation_context") == "yes"

    followup_q5 = nlp_service.analyze_query(
        "ما هي موانع الاستبعاد المتعلقة بالتعليم الخاص والسفر؟",
        last_intent="social_pension_support",
        last_sub_type="general",
    )
    assert followup_q5.extracted_intent == "social_pension_support"
    assert not followup_q5.needs_clarification

    # Unrelated driving-license question after MOSS must NOT inherit MOSS intent
    unrelated_driving = nlp_service.analyze_query(
        "ما هي خطوات ورسوم تجديد رخصة القيادة الخاصة؟",
        last_intent="social_pension_support",
        last_sub_type="general",
    )
    assert unrelated_driving.extracted_intent != "social_pension_support"
    assert unrelated_driving.entities.get("used_conversation_context") != "yes"

    # Generic off-topic question after MOSS must NOT inherit MOSS intent
    unrelated_weather = nlp_service.analyze_query(
        "الطقس عامل ايه النهارده؟",
        last_intent="social_pension_support",
        last_sub_type="general",
    )
    assert unrelated_weather.extracted_intent == "unknown"


def test_new_session_without_context_still_asks_clarification() -> None:
    fresh_q2 = nlp_service.analyze_query("ما هي نسبة حضور الأطفال في المدارس المطلوبة؟")
    assert fresh_q2.extracted_intent == "unknown"
    assert fresh_q2.needs_clarification is True


# ---------------------------------------------------------------------------
# Defect 4: Qwen 3.5 Thinking Tokens & Local Ollama Provider Safety
# ---------------------------------------------------------------------------
def test_ollama_qwen3_sends_bounded_num_ctx_and_think_false() -> None:
    captured_payload: dict[str, object] = {}
    captured_url: str = ""

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal captured_payload, captured_url
        import json

        captured_url = str(request.url)
        captured_payload = json.loads(request.content.decode("utf-8"))
        return httpx.Response(
            200,
            json={
                "model": "qwen3.5:4b",
                "message": {"role": "assistant", "content": "نسبة الحضور 80% [E1]."},
            },
        )

    client = httpx.Client(transport=httpx.MockTransport(handler))
    provider = OllamaLocalProvider(
        base_url="http://127.0.0.1:11434/v1",
        model_id="qwen3.5:4b",
        context_length=4096,
        http_client=client,
    )
    answer = provider.generate("system prompt", "user prompt")
    assert answer == "نسبة الحضور 80% [E1]."
    assert captured_url == "http://127.0.0.1:11434/api/chat"
    assert captured_payload.get("think") is False
    assert captured_payload.get("stream") is False
    assert (captured_payload.get("options") or {}).get("num_ctx") == 4096


def test_ollama_empty_content_with_thinking_raises_and_never_leaks_thinking() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "model": "qwen3.5:4b",
                "message": {
                    "role": "assistant",
                    "content": "",
                    "thinking": "internal chain of thought that must never be returned",
                },
            },
        )

    client = httpx.Client(transport=httpx.MockTransport(handler))
    provider = OllamaLocalProvider(
        base_url="http://127.0.0.1:11434/v1",
        model_id="qwen3.5:2b-q4_K_M",
        http_client=client,
    )
    with pytest.raises(LLMProviderError, match="empty response"):
        provider.generate("system prompt", "user prompt")


def test_ollama_timeout_raises_llm_timeout_error() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timed out", request=request)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    provider = OllamaLocalProvider(
        base_url="http://127.0.0.1:11434/v1",
        model_id="qwen3.5:2b-q4_K_M",
        timeout_seconds=1.0,
        http_client=client,
    )
    with pytest.raises(LLMTimeoutError):
        provider.generate("system prompt", "user prompt")


def test_external_openai_compatible_provider_omits_reasoning_effort() -> None:
    captured_payload: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal captured_payload
        import json

        captured_payload = json.loads(request.content.decode("utf-8"))
        assert request.headers.get("Authorization") == "Bearer test-secret-key"
        return httpx.Response(
            200,
            json={
                "model": "qwen3.5:2b-q4_K_M",
                "choices": [{"message": {"role": "assistant", "content": "OK [E1]"}}],
            },
        )

    client = httpx.Client(transport=httpx.MockTransport(handler))
    provider = OpenAICompatibleAPIProvider(
        base_url="https://api.example.com/v1",
        model_id="qwen3.5:2b-q4_K_M",
        api_key="test-secret-key",
        http_client=client,
    )
    assert provider.generate("system", "user") == "OK [E1]"
    assert "reasoning_effort" not in captured_payload


def test_local_mode_factory_never_falls_back_to_external_api(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_MODE", "local")
    monkeypatch.setenv("LLM_BASE_URL", "http://127.0.0.1:11434/v1")
    monkeypatch.setenv("LLM_MODEL", "qwen3.5:2b-q4_K_M")
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    get_settings.cache_clear()
    try:
        provider = create_llm_provider()
        assert isinstance(provider, OllamaLocalProvider)
        assert provider.provider_id == "ollama"
        assert provider.base_url == "http://127.0.0.1:11434/v1"
    finally:
        get_settings.cache_clear()


# ---------------------------------------------------------------------------
# Section 3 & 4 & 5: Arabic Grounding, Numeric/Metadata Separation, Citations, Hybrid & Multi-Source
# ---------------------------------------------------------------------------
def test_arabic_grounding_accepts_morphological_inflections_and_rejects_fabricated_numbers() -> None:
    chunk = _base_moss_chunk(
        chunk_id="c-ar-1",
        service_name_ar="برنامج الدعم النقدي المشروط تكافل وكرامة",
        chunk_text=(
            "الأطفال بعد سن 6 سنوات تكون ملتحقة بالتعليم ومسجلة فى مدارس "
            "وتحضر أيام الدراسة بانتظام بنسبة لا تقل عن 80% من إجمالى أيام المدرسة."
        ),
        fees_text="",
        processing_time="",
        steps=[],
        required_documents=[],
        # Runtime metadata must never affect factual numeric validation
        retrieval_time_ms=12.4,
        total_latency_ms=4250.0,
    )
    valid_inflected = (
        "يجب على الأطفال بعد سن السادسة حضور المدرسة بنسبة لا تقل عن 80% "
        "من إجمالي أيام الدراسة [E1]."
    )
    assert evidence_validator.validate_generated_answer(chunk, valid_inflected, [chunk]) is True

    fabricated_percent = (
        "يجب على الأطفال بعد سن 6 سنوات حضور المدرسة بنسبة لا تقل عن 95% [E1]."
    )
    assert evidence_validator.validate_generated_answer(chunk, fabricated_percent, [chunk]) is False

    fabricated_fee = (
        "تبلغ رسوم التقديم 500 جنيه وتكون نسبة الحضور 80% [E1]."
    )
    assert evidence_validator.validate_generated_answer(chunk, fabricated_fee, [chunk]) is False


def test_evidence_validator_accepts_trailing_citation_but_rejects_uncited_sentence() -> None:
    from uuid import uuid4

    from app.contracts.retrieval import RetrievedChunk
    from app.modules.rag.context_builder import ContextBuilder
    from app.modules.rag.evidence_validator import EvidenceValidator

    ctx = ContextBuilder().build(
        [
            RetrievedChunk(
                chunk_id=uuid4(),
                document_id=uuid4(),
                text="جواز السفر المميكن صالح لمدة سبع سنوات.",
                source_url="https://www.moi.gov.eg/passports/home/GetPassport",
                retrieval_method="hybrid",
            )
        ]
    )
    validator = EvidenceValidator()

    ok = validator.validate("جواز السفر المميكن صالح لمدة سبع سنوات. [E1]", ctx)
    assert ok.valid is True
    assert len(ok.answer.citations) == 1

    missing_first = validator.validate(
        "جملة بدون مرجع. جواز السفر المميكن صالح لمدة سبع سنوات [E1].", ctx
    )
    assert missing_first.valid is False


def test_moi_authority_accepted_and_lookalike_rejected() -> None:
    moi_chunk = {
        "doc_code": "MOI-PASSPORT-2025-V2",
        "authority_id": "moi",
        "authority_status": "active",
        "authority_name": "Ministry of Interior",
        "authority_official_domains": ["moi.gov.eg"],
        "authority": "Ministry of Interior",
        "original_url": "https://www.moi.gov.eg/passports/home/GetPassport",
        "is_official_verified": True,
        "verification_status": "verified",
    }
    assert evidence_validator._verify_source_authority(moi_chunk) is True
    deceptive = dict(
        moi_chunk,
        original_url="https://moi.gov.eg.attacker.example/passports/home/GetPassport",
    )
    assert evidence_validator._verify_source_authority(deceptive) is False


def test_sentence_transformer_e5_prefixes_queries_and_passages() -> None:
    from app.modules.retrieval.embeddings.embedding_model import SentenceTransformerProvider

    captured: list[list[str]] = []

    class _FakeST:
        def encode(self, texts, **_kwargs):
            captured.append(list(texts))
            return [[0.5, 0.5] for _ in texts]

        def get_sentence_embedding_dimension(self):
            return 2

    provider = SentenceTransformerProvider("intfloat/multilingual-e5-small")
    provider._model = _FakeST()
    provider.embed_documents(["نص رسمي"])
    provider.embed_query("سؤال مواطن")
    assert captured[0] == ["passage: نص رسمي"]
    assert captured[1] == ["query: سؤال مواطن"]
