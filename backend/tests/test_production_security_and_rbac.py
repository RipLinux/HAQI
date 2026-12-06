"""Production security, Entra ID OIDC RBAC, unapproved-source blocking, and Phase 2 RAG regression tests."""

from __future__ import annotations

import time
from fastapi.testclient import TestClient

import main as backend_main
from app.modules.ingestion.extractors.html_extractor import extract_html
from app.security.auth import (
    decode_unverified_jwt_segment_for_tests,
    set_oidc_token_verifier,
)
from app.security.middleware import redact_sensitive_text
from app.services.evidence_validator import evidence_validator
from app.services.nlp_integration import ArabicNLPService
from app.services.retrieval_integration import retrieval_service


# ============================================================================
# 1. Entra ID OIDC Authentication & RBAC Separation Tests
# ============================================================================


def test_oidc_rbac_separates_admin_reviewer_and_citizen(monkeypatch) -> None:
    monkeypatch.setenv("ADMIN_AUTH_MODE", "oidc")
    monkeypatch.setenv("OIDC_TENANT_ID", "test-tenant-id")
    monkeypatch.setenv("OIDC_AUDIENCE", "api://haqi-backend")

    def stub_verifier(token: str, issuer: str, audience: str, jwks_uri: str) -> dict:
        import base64
        import json
        payload_b64 = token.split(".")[1]
        padded = payload_b64 + "=" * (-len(payload_b64) % 4)
        return json.loads(base64.urlsafe_b64decode(padded).decode("utf-8"))

    set_oidc_token_verifier(stub_verifier)
    try:
        client = TestClient(backend_main.app)
        now = int(time.time())
        issuer = "https://login.microsoftonline.com/test-tenant-id/v2.0"

        # Citizen token (no admin/reviewer role) -> blocked even if frontend sends forged X-User-Role!
        citizen_jwt = decode_unverified_jwt_segment_for_tests(
            {"sub": "citizen-1", "iss": issuer, "aud": "api://haqi-backend", "exp": now + 300, "roles": []}
        )
        r_cit = client.get(
            "/api/v1/admin/llm/status",
            headers={"Authorization": f"Bearer {citizen_jwt}", "X-User-Role": "admin"},
        )
        assert r_cit.status_code == 403

        # Reviewer token -> allowed on review-package (404 for unknown doc proves auth passed!), blocked on admin LLM status (403)
        reviewer_jwt = decode_unverified_jwt_segment_for_tests(
            {"sub": "reviewer-1", "iss": issuer, "aud": "api://haqi-backend", "exp": now + 300, "roles": ["HAQI.Reviewer"]}
        )
        r_rev_admin = client.get(
            "/api/v1/admin/llm/status",
            headers={"Authorization": f"Bearer {reviewer_jwt}"},
        )
        assert r_rev_admin.status_code == 403

        r_rev_pkg = client.get(
            "/api/v1/documents/NON-EXISTENT-DOC/review-package",
            headers={"Authorization": f"Bearer {reviewer_jwt}"},
        )
        assert r_rev_pkg.status_code == 404

        # Admin token -> allowed on admin LLM status (200)
        admin_jwt = decode_unverified_jwt_segment_for_tests(
            {"sub": "admin-1", "iss": issuer, "aud": "api://haqi-backend", "exp": now + 300, "roles": ["HAQI.Admin"]}
        )
        r_adm = client.get(
            "/api/v1/admin/llm/status",
            headers={"Authorization": f"Bearer {admin_jwt}"},
        )
        assert r_adm.status_code == 200

        # Expired token -> rejected (401)
        expired_jwt = decode_unverified_jwt_segment_for_tests(
            {"sub": "admin-1", "iss": issuer, "aud": "api://haqi-backend", "exp": now - 10, "roles": ["HAQI.Admin"]}
        )
        r_exp = client.get(
            "/api/v1/admin/llm/status",
            headers={"Authorization": f"Bearer {expired_jwt}"},
        )
        assert r_exp.status_code == 401
    finally:
        set_oidc_token_verifier(None)


# ============================================================================
# 2. Production Security Headers, Rate Limiting & Log Redaction Tests
# ============================================================================


def test_security_headers_present_on_api_responses() -> None:
    client = TestClient(backend_main.app)
    resp = client.get("/")
    assert resp.status_code == 200
    assert resp.headers.get("X-Content-Type-Options") == "nosniff"
    assert resp.headers.get("X-Frame-Options") == "DENY"
    assert resp.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"
    assert "geolocation=()" in (resp.headers.get("Permissions-Policy") or "")


def test_rate_limiter_enforces_limit_when_enabled(monkeypatch) -> None:
    monkeypatch.setenv("RATE_LIMIT_ENABLED", "true")
    monkeypatch.setenv("RATE_LIMIT_REQUESTS_PER_MINUTE", "2")
    client = TestClient(backend_main.app)
    headers = {"Origin": "http://localhost:5173", "X-Forwarded-For": "198.51.100.77"}
    r1 = client.post("/api/v1/feedback", json={"session_id": "s1", "rating": 5, "is_helpful": True}, headers=headers)
    r2 = client.post("/api/v1/feedback", json={"session_id": "s1", "rating": 5, "is_helpful": True}, headers=headers)
    r3 = client.post("/api/v1/feedback", json={"session_id": "s1", "rating": 5, "is_helpful": True}, headers=headers)
    assert r1.status_code != 429
    assert r2.status_code != 429
    assert r3.status_code == 429


def test_log_redaction_strips_secrets_and_national_id() -> None:
    raw = (
        "Authorization: Bearer eyJhbGciOiJSUzI1NiJ9.abc.def "
        "X-Admin-Key: supersecretkey123 "
        "postgresql+psycopg2://haqi:MyRealSecret99@db.local:5432/haqi "
        "national_id=29901011234567"
    )
    redacted = redact_sensitive_text(raw)
    assert "eyJhbGciOiJSUzI1NiJ9" not in redacted
    assert "supersecretkey123" not in redacted
    assert "MyRealSecret99" not in redacted
    assert "29901011234567" not in redacted
    assert "[REDACTED]" in redacted
    assert "[REDACTED_NATIONAL_ID]" in redacted


# ============================================================================
# 3. Unapproved Sources Blocked & Phase 2 RAG / Dialect Regression Tests
# ============================================================================


def test_unapproved_or_pending_source_is_never_served_by_retrieval_filter() -> None:
    for status in ("pending_review", "rejected", "outdated"):
        chunk = {
            "is_official_verified": status == "verified",
            "verification_status": status,
            "doc_status": "active",
            "authority_id": "moss",
            "authority_status": "active",
            "reviewer_id": "reviewer-1",
            "review_evidence_url": "https://www.moss.gov.eg/",
            "review_notes": "note",
            "reviewed_at": "2026-12-05T00:00:00Z",
        }
        assert retrieval_service._is_verified_active_source(chunk) is False


def test_drupal_node_content_extractor_skips_footer_chrome() -> None:
    html = """
    <html><head><title>توكيل رسمي عام | مركز خدمات مصر</title></head>
    <body>
      <div class="node__content">
        <div>توكيل رسمي عام</div>
        <div>المستندات المطلوبة: صورة ضوئية لبطاقة المواطن، صور ضوئية للمحامي، سند الصفة التوكيل عن الغير.</div>
        <div>مراكز خدمات مصر في القاهرة والإسكندرية وأسوان.</div>
      </div>
      <div class="region-footer"><ul><li>عن خدمات مصر</li><li>الأسئلة الشائعة</li></ul></div>
    </body></html>
    """
    extracted = extract_html("notary.html", content=html)
    assert "صورة ضوئية لبطاقة المواطن" in extracted["text"]
    assert "سند الصفة" in extracted["text"]
    assert "الأسئلة الشائعة" not in extracted["text"]


def test_egyptian_dialect_and_nosi_notary_validation_regression() -> None:
    nlp = ArabicNLPService()
    assert nlp.analyze_query("إزاي أطلع باسبور جديد؟").extracted_intent == "passport_service"
    assert nlp.analyze_query("إيه الأوراق المطلوبة عشان أعمل توكيل؟").extracted_intent == "notary_power_of_attorney"
    assert nlp.analyze_query("إزاي أعمل رقم تأميني جديد؟").extracted_intent == "insurance_number_registration"
    assert nlp.analyze_query("إزاي أطلع شهادة ميلاد لابني؟").extracted_intent == "birth_certificate"

    from app.source_provenance import source_metadata_fingerprint

    # NOSI chunk with noisy auto-tag 'birth_certificate' MUST pass validation for NOSI registration
    # while still being rejected by authority routing for birth_certificate!
    nosi_chunk = {
        "doc_code": "NOSI-INSURANCE-NUMBER-REGISTRATION",
        "authority_id": "nosi",
        "authority": "الهيئة القومية للتأمين الاجتماعي",
        "authority_status": "active",
        "authority_fingerprint": "fp-nosi",
        "authority_verification_fingerprint": "fp-nosi",
        "authority_official_domains": ["nosi.gov.eg"],
        "doc_title": "تسجيل رقم تأميني",
        "service_name_ar": "تسجيل رقم تأميني",
        "original_url": "https://www.nosi.gov.eg/ar/Services/Pages/Info/تسجيل-رقم-تأمينى.aspx",
        "intent_tag": "birth_certificate",
        "sub_type": "general",
        "chunk_text": "الخط الساخن 16217 والتقدم لأقرب مكتب تأمينات بأصل شهادة الميلاد المميكنة.",
        "rerank_score": 0.3328,
        "last_updated": "",
        "reviewed_at": "2026-12-05T19:16:11+00:00",
        "reviewer_id": "provisional-ai-acceptance-reviewer",
        "review_evidence_url": "https://www.nosi.gov.eg/ar/Services/Pages/Info/تسجيل-رقم-تأمينى.aspx",
        "review_notes": "Provisional AI-assisted test review",
        "is_official_verified": True,
        "verification_status": "verified",
        "doc_status": "active",
        "content_sha256": "abc123",
        "source_content_sha256": "abc123",
        "reviewed_content_sha256": "abc123",
        "steps": [],
        "required_documents": [],
    }
    fp = source_metadata_fingerprint(nosi_chunk)
    nosi_chunk["metadata_fingerprint"] = fp
    nosi_chunk["reviewed_source_fingerprint"] = fp
    nlp_nosi = nlp.analyze_query("ما هي خطوات تسجيل رقم تأميني جديد؟")
    report = evidence_validator.validate_evidence(nlp_nosi, [nosi_chunk])
    assert report.is_sufficient is True
    assert report.decision_path == "path_1_verified_context"


# ============================================================================
# 4. Cloud/Local LLM Retry, Token Tracking & Misspelled Colloquial Tests
# ============================================================================


def test_llm_provider_retries_transient_503_and_tracks_token_usage() -> None:
    import httpx
    from app.modules.rag.llm.openai_compatible import (
        LLMAuthError,
        OpenAICompatibleAPIProvider,
    )

    attempts = {"count": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        attempts["count"] += 1
        if attempts["count"] == 1:
            return httpx.Response(503, json={"error": "temporary overload"})
        return httpx.Response(
            200,
            json={
                "model": "qwen3-serverless",
                "choices": [{"message": {"content": "المستندات المطلوبة هي صورة البطاقة [E1]."}}],
                "usage": {"prompt_tokens": 120, "completion_tokens": 25, "total_tokens": 145},
            },
        )

    client = httpx.Client(transport=httpx.MockTransport(handler))
    provider = OpenAICompatibleAPIProvider(
        base_url="https://foundry.example.com/v1",
        model_id="qwen3-serverless",
        api_key="test-key",
        max_retries=1,
        retry_backoff_seconds=0.0,
        http_client=client,
    )
    out = provider.generate("You are HAQI.", "ما هي المستندات؟")
    assert "[E1]" in out
    assert attempts["count"] == 2
    assert provider.last_token_usage == {
        "prompt_tokens": 120,
        "completion_tokens": 25,
        "total_tokens": 145,
    }
    assert provider.cumulative_token_usage["requests_count"] == 1
    assert provider.cumulative_token_usage["total_tokens"] == 145

    # Auth errors (401) must NEVER be retried
    auth_attempts = {"count": 0}

    def auth_fail_handler(request: httpx.Request) -> httpx.Response:
        auth_attempts["count"] += 1
        return httpx.Response(401, json={"error": "unauthorized"})

    bad_provider = OpenAICompatibleAPIProvider(
        base_url="https://foundry.example.com/v1",
        model_id="qwen3-serverless",
        api_key="bad-key",
        max_retries=2,
        retry_backoff_seconds=0.0,
        http_client=httpx.Client(transport=httpx.MockTransport(auth_fail_handler)),
    )
    import pytest
    with pytest.raises(LLMAuthError):
        bad_provider.generate("You are HAQI.", "سؤال")
    assert auth_attempts["count"] == 1


def test_misspelled_colloquial_queries_and_unsupported_service_handling() -> None:
    nlp = ArabicNLPService()
    passport_typo = nlp.analyze_query("عاوز اطلع جواز سافر جديد")
    assert passport_typo.extracted_intent == "passport_service"
    assert passport_typo.needs_clarification is False
    assert nlp.analyze_query("عايز اعمل بسبور").extracted_intent == "passport_service"
    assert nlp.analyze_query("ازاي اعمل شهاده ميلاد لابني").extracted_intent == "birth_certificate"
    assert nlp.analyze_query("شروط تكافل و كرامه ايه").extracted_intent == "social_pension_support"
    assert nlp.analyze_query("عايز اعرف رقم تاميني").extracted_intent == "insurance_number_lookup"
    assert nlp.analyze_query("ازاي اجدد رخصة القيادة؟").extracted_intent == "driving_license"
    assert nlp.analyze_query("ازاي اقدم شكوى لجهاز حماية المستهلك؟").extracted_intent == "consumer_protection"
    assert nlp.analyze_query("ما هي قوانين الضريبة على الدخل؟").extracted_intent == "tax_services"
    assert nlp.analyze_query("ازاي ادفع تأمين صحي؟").extracted_intent == "health_insurance"
    oos = nlp.analyze_query("ازاي افتح حساب بنكي في سويسرا؟")
    assert oos.extracted_intent == "unknown"
    assert oos.is_out_of_scope is True
    assert nlp.analyze_query("نتيجة ماتش الاهلي والزمالك كام؟").is_out_of_scope is True


def test_infer_document_intent_for_nosi_insurance_number_sources() -> None:
    from app.database import DatabaseManager

    assert (
        DatabaseManager._infer_document_intent(
            "تسجيل رقم تأميني لأول مرة", "تقديم شهادة الميلاد لتسجيل رقم تأميني"
        )
        == "insurance_number_registration"
    )
    assert (
        DatabaseManager._infer_document_intent(
            "الاستعلام عن الرقم التأميني بالرقم القومي", "خدمة الاستعلام عن الرقم التأميني"
        )
        == "insurance_number_lookup"
    )


def test_context_builder_bounds_prompt_chars_and_preserves_full_source_url() -> None:
    from uuid import uuid4

    from app.contracts.retrieval import RetrievedChunk
    from app.modules.rag.context_builder import ContextBuilder

    long_url = "https://www.moss.gov.eg/" + ("%D8%A7" * 80)
    chunks = [
        RetrievedChunk(
            chunk_id=uuid4(),
            document_id=uuid4(),
            text="أ" * 1000,
            source_url=long_url,
            retrieval_method="bm25",
        )
        for _ in range(5)
    ]
    ctx = ContextBuilder(max_chunks=4, max_context_chars=2400).build(chunks)
    assert len(ctx.chunks) == 2
    assert ctx.chunks[0].source_url == long_url
    assert len(ctx.context_text) < 3000
