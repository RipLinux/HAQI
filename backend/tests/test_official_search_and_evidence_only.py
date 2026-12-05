"""Unit and security tests for Official Government Web Search and strict evidence-only answering."""

from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace

from app.modules.ingestion.extractors.html_extractor import extract_html
from app.modules.ingestion.secure_fetcher import _encode_request_target
from app.modules.rag.evidence_coverage import EvidenceCoverageAnalyzer
from app.modules.search.providers import (
    ExternalSearchApiProvider,
    OfficialSearchResult,
    OfficialWebSearchProvider,
    sanitize_search_query,
)
from app.modules.search.service import OfficialGovernmentSearchService
from urllib.parse import urlparse


class _StubSearchProvider(OfficialWebSearchProvider):
    provider_id = "stub_provider"

    def __init__(self, results: list[OfficialSearchResult]) -> None:
        self._results = results
        self.calls: list[dict] = []

    def is_configured(self) -> bool:
        return True

    def search(
        self,
        *,
        query_terms: str,
        allowed_domains: list[str],
        authority_id: str,
        authority_name: str,
        max_results: int = 5,
    ) -> list[OfficialSearchResult]:
        self.calls.append(
            {
                "query_terms": query_terms,
                "allowed_domains": allowed_domains,
                "authority_id": authority_id,
            }
        )
        return self._results[:max_results]


class _FakeDB:
    def __init__(self, authorities: list[dict], documents: list[dict] | None = None) -> None:
        self._authorities = authorities
        self._documents = documents or []
        self.created_docs: list[dict] = []
        self.reviews: list[dict] = []

    def list_authorities(self) -> list[dict]:
        return list(self._authorities)

    def list_documents(self) -> list[dict]:
        return list(self._documents)

    def create_document(self, payload: dict) -> dict:
        self.created_docs.append(payload)
        self._documents.append(payload)
        return payload

    def record_source_review(self, **kwargs) -> dict:
        self.reviews.append(kwargs)
        return kwargs

    def get_all_chunks_with_docs(self) -> list[dict]:
        return []


def test_sanitize_search_query_strips_pii() -> None:
    raw = "الرقم القومي 29901011234567 ورقم الموبايل 01012345678 والبريد user@example.com شروط تكافل وكرامة"
    sanitized = sanitize_search_query(raw)
    assert "29901011234567" not in sanitized
    assert "01012345678" not in sanitized
    assert "user@example.com" not in sanitized
    assert "تكافل" in sanitized
    assert "كرامة" in sanitized


def test_external_search_provider_disabled_with_placeholder_credentials() -> None:
    assert not ExternalSearchApiProvider(None, None).is_configured()
    assert not ExternalSearchApiProvider("https://api.example.com/search", "CHANGE_ME").is_configured()
    assert not ExternalSearchApiProvider("http://insecure.example.com/search", "real-key").is_configured()
    assert ExternalSearchApiProvider("https://api.example.com/search", "valid-api-key-123").is_configured()


def test_arabic_url_percent_encoding_preserves_ascii_and_encodes_arabic() -> None:
    parsed = urlparse("https://www.nosi.gov.eg/ar/Services/Pages/Info/تسجيل-رقم-تأمينى.aspx")
    target = _encode_request_target(parsed)
    assert target.isascii()
    assert target.startswith("/ar/Services/Pages/Info/")
    assert target.endswith(".aspx")


def test_html_extractor_handles_sharepoint_container_and_strips_angular_templates() -> None:
    html = """
    <html><head><title>تسجيل رقم تأمينى</title></head>
    <body>
      <div id="DeltaPlaceHolderMain">
        <div>{{resources.Get("Home")}}</div>
        <div>الرقم التأميني هو المدخل الرئيسي لنظام المعلومات بالهيئة من ميلاد الشخص ويستمر حتى استحقاق المعاش.</div>
        <div>يتم الاستعلام عبر الخط الساخن 16217 أو التقدم لأقرب مكتب تأمينات بأصل شهادة الميلاد المميكنة.</div>
      </div>
    </body></html>
    """
    extracted = extract_html("nosi.html", content=html)
    assert "resources.Get" not in extracted["text"]
    assert "16217" in extracted["text"]
    assert "شهادة الميلاد المميكنة" in extracted["text"]


def test_official_search_rejects_deceptive_domains_and_unapproved_hosts() -> None:
    db = _FakeDB(
        authorities=[
            {
                "authority_id": "moss",
                "name": "وزارة التضامن الاجتماعي",
                "official_domains": ["moss.gov.eg"],
                "status": "active",
                "category": "social_solidarity",
            }
        ]
    )
    now = datetime.now(timezone.utc)
    provider = _StubSearchProvider(
        [
            OfficialSearchResult(
                url="https://moss.gov.eg.evil.com/takaful",
                title="Fake MOSS",
                authority_id="moss",
                authority_name="وزارة التضامن الاجتماعي",
                provider_id="stub",
                discovered_at=now,
            ),
            OfficialSearchResult(
                url="http://www.moss.gov.eg/insecure",
                title="Insecure HTTP MOSS",
                authority_id="moss",
                authority_name="وزارة التضامن الاجتماعي",
                provider_id="stub",
                discovered_at=now,
            ),
        ]
    )
    service = OfficialGovernmentSearchService(
        database=db,  # type: ignore[arg-type]
        providers=[provider],
        min_interval_seconds=0.0,
    )
    outcome = service.search_and_ingest(question="شروط تكافل وكرامة", extracted_intent="takaful_karama")
    assert outcome.search_performed is True
    assert outcome.candidate_urls_count == 0
    assert outcome.ingested_doc_codes == []
    assert "rejected_unapproved_domain" in outcome.skipped_reasons
    assert db.created_docs == []


def test_official_search_rejects_login_wall_in_preliminary_quality_review() -> None:
    db = _FakeDB(authorities=[])
    service = OfficialGovernmentSearchService(database=db)  # type: ignore[arg-type]
    fake_ingestion = SimpleNamespace(
        chunks_inserted=1,
        extraction_quality={
            "extraction_success": True,
            "arabic_character_count": 300,
            "character_count": 400,
            "final_url": "https://authenticator.moi.gov.eg/auth/realms/publicservices/protocol/openid-connect/auth",
        },
    )
    assert service._passes_preliminary_quality_review(fake_ingestion, "CSO-NID") is False


def test_missing_fact_case_a_eligibility_present_fees_absent() -> None:
    analyzer = EvidenceCoverageAnalyzer()
    evidence = [
        {
            "chunk_text": "شروط الاستحقاق: الأسر الفقيرة التي لديها أطفال بانتظام دراسي 80% وكبار السن فوق 65 عاماً.",
            "fees_text": "",
            "processing_time": "",
            "required_documents": ["صورة بطاقة الرقم القومي"],
            "steps": [],
        }
    ]
    report = analyzer.analyze("ما هي شروط الاستحقاق وقيمة الرسوم لبرنامج تكافل وكرامة؟", evidence)
    assert report.slot_states["eligibility"] == "explicitly_stated"
    assert report.slot_states["fees"] == "not_mentioned_in_source"
    assert "fees" in report.missing_slots
    assert report.missing_notice_ar is not None
    assert "لا يحدد" in report.missing_notice_ar


def test_missing_fact_case_b_documents_present_duration_absent() -> None:
    analyzer = EvidenceCoverageAnalyzer()
    evidence = [
        {
            "chunk_text": "المستندات المطلوبة لتوكيل رسمي عام: صورة ضوئية لبطاقة المواطن، صور ضوئية للمحامي، سند الصفة.",
            "fees_text": "",
            "processing_time": "",
            "required_documents": ["صورة ضوئية لبطاقة المواطن"],
            "steps": [],
        }
    ]
    report = analyzer.analyze("ما المستندات المطلوبة والمدة الزمنية لعمل توكيل رسمي عام؟", evidence)
    assert report.slot_states["documents"] == "explicitly_stated"
    assert report.slot_states["duration"] == "not_mentioned_in_source"
    assert "duration" in report.missing_slots


def test_missing_fact_case_c_no_supported_income_limit() -> None:
    analyzer = EvidenceCoverageAnalyzer()
    evidence = [
        {
            "chunk_text": "يجوز لصاحب المعاش تعديل جهة صرف المعاش إلى مكاتب البريد أو بنك ناصر الاجتماعي.",
            "fees_text": "",
            "processing_time": "",
            "required_documents": [],
            "steps": [],
        }
    ]
    report = analyzer.analyze("ما هو حد الدخل الشهري لتعديل جهة صرف المعاش؟", evidence)
    assert report.slot_states["income_limit"] == "not_mentioned_in_source"
    assert report.supported_slots == []
    assert report.missing_slots == ["income_limit"]


def test_missing_fact_case_d_no_evidence_triggers_no_official_evidence_state() -> None:
    analyzer = EvidenceCoverageAnalyzer()
    report = analyzer.analyze("ما هي رسوم وشروط تجديد رخصة القيادة؟", [])
    assert report.slot_states["fees"] == "no_official_evidence"
    assert report.slot_states["eligibility"] == "no_official_evidence"


def test_requirements_only_question_does_not_mention_unasked_fees() -> None:
    analyzer = EvidenceCoverageAnalyzer()
    evidence = [
        {
            "chunk_text": "المستندات المطلوبة: صورة ضوئية لبطاقة المواطن وصور ضوئية للمحامي.",
            "fees_text": "",
            "processing_time": "",
            "required_documents": [],
            "steps": [],
        }
    ]
    report = analyzer.analyze("ما هي المستندات المطلوبة لعمل توكيل رسمي عام؟", evidence)
    assert "fees" not in report.requested_slots
    assert report.missing_slots == []
    assert report.missing_notice_ar is None


def test_unsupported_free_claim_is_detected_and_explicit_free_is_allowed() -> None:
    analyzer = EvidenceCoverageAnalyzer()
    no_fee_evidence = [{"chunk_text": "المستندات المطلوبة: صورة بطاقة الرقم القومي.", "fees_text": ""}]
    assert analyzer.has_unsupported_free_claim("الخدمة مجانية بدون رسوم [E1].", no_fee_evidence) is True
    assert analyzer.has_unsupported_free_claim("الرسوم هي 0 جنيه [E1].", no_fee_evidence) is True

    explicit_free_evidence = [{"chunk_text": "تُقدم هذه الخدمة مجاناً بدون رسوم.", "fees_text": ""}]
    assert analyzer.has_unsupported_free_claim("تُقدم الخدمة مجاناً بدون رسوم [E1].", explicit_free_evidence) is False
