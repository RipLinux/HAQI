"""Authority Routing Matrix (Section B) and Strict Missing-Fact (Section D) regression tests."""

from __future__ import annotations

import pytest

from app.modules.rag.evidence_coverage import EvidenceCoverageAnalyzer
from app.services.authority_routing import (
    authority_matches_intent,
    chunk_matches_intent_authority,
)
from app.services.nlp_integration import ArabicNLPService


def _make_chunk(
    *,
    doc_code: str,
    authority_id: str,
    authority: str,
    title: str,
    url: str,
    intent_tag: str = "official_source",
    chunk_text: str = "",
) -> dict:
    return {
        "doc_code": doc_code,
        "authority_id": authority_id,
        "authority": authority,
        "doc_title": title,
        "service_name_ar": title,
        "service_slug": doc_code.lower(),
        "original_url": url,
        "intent_tag": intent_tag,
        "chunk_text": chunk_text,
    }


def _sample_corpus() -> list[dict]:
    return [
        _make_chunk(
            doc_code="PILOT-MOSS-1",
            authority_id="moss",
            authority="Ministry of Social Solidarity",
            title="برنامج الدعم النقدي المشروط تكافل وكرامة",
            url="https://www.moss.gov.eg/takaful",
            chunk_text="شروط الاستحقاق لبرنامج تكافل وكرامة وحضور الأطفال 80%.",
        ),
        _make_chunk(
            doc_code="MOI-PASSPORT-2025-V2",
            authority_id="moi",
            authority="Ministry of Interior",
            title="دليل استخراج وتجديد جواز السفر المصري المميكن",
            url="https://www.moi.gov.eg/passports/home/GetPassport",
            chunk_text="نموذج 29 جوازات ورسوم استخراج الجواز.",
        ),
        _make_chunk(
            doc_code="MOJ-NOTARY-2025-V1",
            authority_id="khadamatmisr",
            authority="مركز خدمات مصر — الشهر العقاري والتوثيق",
            title="توكيل رسمي عام — مركز خدمات مصر",
            url="https://www.khadamatmisr.gov.eg/node/37",
            chunk_text="المستندات المطلوبة: صورة ضوئية لبطاقة المواطن.",
        ),
        _make_chunk(
            doc_code="NOSI-INSURANCE-NUMBER-REGISTRATION",
            authority_id="nosi",
            authority="الهيئة القومية للتأمين الاجتماعي",
            title="تسجيل رقم تأميني",
            url="https://www.nosi.gov.eg/ar/Services/Pages/Info/تسجيل-رقم-تأمينى.aspx",
            chunk_text="التقدم لأقرب مكتب تأمينات بأصل شهادة الميلاد المميكنة للاطلاع وصورة ضوئية.",
        ),
        _make_chunk(
            doc_code="NOSI-INSURANCE-NUMBER-LOOKUP",
            authority_id="nosi",
            authority="الهيئة القومية للتأمين الاجتماعي",
            title="الاستعلام عن الرقم التأميني بالرقم القومي",
            url="https://www.nosi.gov.eg/ar/Services/Pages/Info/GetInsuredDetails.aspx",
            chunk_text="اختيار خدمة الاستعلام عن الرقم التأميني بالرقم القومي.",
        ),
    ]


# ============================================================================
# Section A & B: Authority Routing Test Matrix
# ============================================================================


def test_birth_certificate_for_child_routes_to_civil_status_and_never_matches_nosi_or_passport() -> None:
    """Critical regression: 'إزاي أطلع شهادة ميلاد لابني؟' MUST NOT match NOSI or MOI Passport."""
    nlp = ArabicNLPService()
    analysis = nlp.analyze_query("إزاي أطلع شهادة ميلاد لابني؟")
    assert analysis.extracted_intent == "birth_certificate"

    corpus = _sample_corpus()
    matched = [c for c in corpus if chunk_matches_intent_authority(c, analysis.extracted_intent)]
    # No verified birth certificate source exists in corpus -> MUST return empty (triggers safe abstention),
    # NEVER NOSI-INSURANCE-NUMBER-REGISTRATION or MOI-PASSPORT-2025-V2!
    assert matched == []

    # Authority filter for official search allows MOI/CSO, rejects NOSI/MOSS/khadamatmisr
    assert authority_matches_intent({"authority_id": "moi", "official_domains": ["moi.gov.eg"]}, "birth_certificate")
    assert not authority_matches_intent({"authority_id": "nosi", "official_domains": ["nosi.gov.eg"]}, "birth_certificate")
    assert not authority_matches_intent({"authority_id": "moss", "official_domains": ["moss.gov.eg"]}, "birth_certificate")


def test_passport_routes_only_to_moi_passport() -> None:
    nlp = ArabicNLPService()
    analysis = nlp.analyze_query("ما هي المستندات المطلوبة لاستخراج جواز السفر؟")
    assert analysis.extracted_intent == "passport_service"
    matched = [c["doc_code"] for c in _sample_corpus() if chunk_matches_intent_authority(c, analysis.extracted_intent)]
    assert matched == ["MOI-PASSPORT-2025-V2"]


def test_insurance_number_routes_only_to_nosi() -> None:
    nlp = ArabicNLPService()
    analysis = nlp.analyze_query("إزاي أسجل رقم تأميني جديد؟")
    assert analysis.extracted_intent in {"insurance_number_registration", "insurance_number_lookup"}
    matched = [c["doc_code"] for c in _sample_corpus() if chunk_matches_intent_authority(c, analysis.extracted_intent)]
    assert set(matched) == {"NOSI-INSURANCE-NUMBER-REGISTRATION", "NOSI-INSURANCE-NUMBER-LOOKUP"}


def test_takaful_karama_routes_only_to_moss() -> None:
    nlp = ArabicNLPService()
    analysis = nlp.analyze_query("ما هي شروط التقديم في برنامج تكافل وكرامة؟")
    assert analysis.extracted_intent == "social_pension_support"
    matched = [c["doc_code"] for c in _sample_corpus() if chunk_matches_intent_authority(c, analysis.extracted_intent)]
    assert matched == ["PILOT-MOSS-1"]


def test_notarization_routes_only_to_notary_authority() -> None:
    nlp = ArabicNLPService()
    analysis = nlp.analyze_query("ما هي المستندات المطلوبة لعمل توكيل رسمي عام؟")
    assert analysis.extracted_intent == "notary_power_of_attorney"
    matched = [c["doc_code"] for c in _sample_corpus() if chunk_matches_intent_authority(c, analysis.extracted_intent)]
    assert matched == ["MOJ-NOTARY-2025-V1"]


def test_single_character_query_asks_for_clarification() -> None:
    nlp = ArabicNLPService()
    analysis = nlp.analyze_query("ح")
    assert analysis.needs_clarification is True
    assert analysis.extracted_intent == "unknown"
    assert analysis.clarification_question


def test_ambiguous_multi_service_query_asks_for_clarification() -> None:
    nlp = ArabicNLPService()
    analysis = nlp.analyze_query("عايز أعرف عن جواز السفر وتكافل وكرامة")
    assert analysis.needs_clarification is True
    assert analysis.clarification_question


def test_unrelated_query_after_another_authority_has_no_cross_session_leakage() -> None:
    """Asking about driving license right after MOSS must NOT inherit social_pension_support."""
    nlp = ArabicNLPService()
    analysis = nlp.analyze_query(
        "ما هي شروط تجديد رخصة القيادة؟",
        last_intent="social_pension_support",
        last_sub_type="general",
    )
    assert analysis.extracted_intent == "driving_license"
    assert analysis.extracted_intent != "social_pension_support"
    assert analysis.entities.get("used_conversation_context") != "yes"


# ============================================================================
# Section D: Missing Information Regression Tests (All 8 Fact Categories)
# ============================================================================


@pytest.mark.parametrize(
    ("question", "expected_missing_slot"),
    [
        ("ما هي رسوم عمل توكيل رسمي عام؟", "fees"),
        ("كم غرامة التأخير في تسجيل الرقم التأميني؟", "fees"),
        ("ما هي المدة الزمنية لاستخراج توكيل رسمي عام؟", "duration"),
        ("ما هي المستندات المطلوبة للاستعلام عن المعاش المنصرف؟", "documents"),
        ("ما هي شروط الأهلية لعمل توكيل رسمي عام؟", "eligibility"),
        ("ما هو حد الدخل الشهري لتعديل جهة صرف المعاش؟", "income_limit"),
        ("ما هي قيمة الدعم النقدي الشهري في تكافل وكرامة؟", "benefit_amount"),
        ("ما هو عنوان مكتب الشهر العقاري وأماكن التقديم؟", "contact_or_location"),
    ],
)
def test_missing_fact_categories_never_marked_stated_when_absent(
    question: str,
    expected_missing_slot: str,
) -> None:
    analyzer = EvidenceCoverageAnalyzer()
    minimal_evidence = [
        {
            "chunk_text": "هذه الصفحة تعرض نبذة تعريفية عامة عن الخدمة الحكومية فقط.",
            "fees_text": "",
            "processing_time": "",
            "required_documents": [],
            "steps": [],
        }
    ]
    report = analyzer.analyze(question, minimal_evidence)
    assert expected_missing_slot in report.requested_slots
    assert report.slot_states[expected_missing_slot] == "not_mentioned_in_source"
    assert expected_missing_slot in report.missing_slots
    assert report.missing_notice_ar is not None
    assert "لا يحدد" in report.missing_notice_ar
