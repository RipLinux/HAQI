"""Canonical intent-to-authority and service-topic routing guard.

Prevents cross-authority and cross-service misrouting (e.g., returning NOSI
insurance-number registration or MOI passport guides for a Civil Status birth
certificate question).
"""

from __future__ import annotations

from typing import Any
from urllib.parse import urlparse

from app.modules.nlp.normalizer import normalize_arabic_text

INTENT_ROUTING_RULES: dict[str, dict[str, tuple[str, ...]]] = {
    "birth_certificate": {
        "authority_ids": ("moi", "cso", "khadamatmisr"),
        "domains": ("moi.gov.eg", "cso.moi.gov.eg", "khadamatmisr.gov.eg", "digital.gov.eg"),
        "authority_hints": ("الاحوال المدنية", "الداخلية", "خدمات مصر", "cso", "moi", "khadamatmisr"),
        "required_topic_terms": (
            "birth_certificate",
            "شهادة ميلاد",
            "شهادة الميلاد",
            "وثيقة ميلاد",
            "المواليد",
            "cso-cert",
        ),
    },
    "national_id_application": {
        "authority_ids": ("moi", "cso", "khadamatmisr"),
        "domains": ("moi.gov.eg", "cso.moi.gov.eg", "khadamatmisr.gov.eg", "digital.gov.eg"),
        "authority_hints": ("الاحوال المدنية", "الداخلية", "خدمات مصر", "cso", "moi", "khadamatmisr"),
        "required_topic_terms": (
            "national_id",
            "بطاقة الرقم القومي",
            "بطاقة رقم قومي",
            "الرقم القومي",
            "cso-nid",
        ),
    },
    "family_record": {
        "authority_ids": ("moi", "cso", "khadamatmisr"),
        "domains": ("moi.gov.eg", "cso.moi.gov.eg", "khadamatmisr.gov.eg", "digital.gov.eg"),
        "authority_hints": ("الاحوال المدنية", "الداخلية", "خدمات مصر", "cso", "moi", "khadamatmisr"),
        "required_topic_terms": (
            "family_record",
            "قيد عائلي",
            "القيد العائلي",
            "cso-cert",
        ),
    },
    "passport_service": {
        "authority_ids": ("moi", "khadamatmisr"),
        "domains": ("moi.gov.eg", "khadamatmisr.gov.eg"),
        "authority_hints": ("الجوازات", "الداخلية", "خدمات مصر", "moi", "khadamatmisr"),
        "required_topic_terms": (
            "passport",
            "جواز السفر",
            "جواز سفر",
            "جوازات",
            "getpassport",
        ),
    },
    "social_pension_support": {
        "authority_ids": ("moss",),
        "domains": ("moss.gov.eg",),
        "authority_hints": ("التضامن", "moss", "social_solidarity"),
        "required_topic_terms": (
            "social_pension",
            "تكافل",
            "كرامة",
            "الدعم النقدي",
            "pilot-moss",
        ),
    },
    "notary_power_of_attorney": {
        "authority_ids": ("khadamatmisr", "moj"),
        "domains": ("khadamatmisr.gov.eg", "moj.gov.eg", "digital.gov.eg"),
        "authority_hints": ("الشهر العقاري", "التوثيق", "خدمات مصر", "العدل", "khadamatmisr", "moj"),
        "required_topic_terms": (
            "notary",
            "توكيل",
            "الشهر العقاري",
            "التوثيق",
            "moj-notary",
            "اقرار رسمي",
            "عقد بيع",
        ),
    },
    "insurance_number_lookup": {
        "authority_ids": ("nosi", "khadamatmisr"),
        "domains": ("nosi.gov.eg", "khadamatmisr.gov.eg"),
        "authority_hints": ("التامين الاجتماعي", "التامينات", "خدمات مصر", "nosi", "khadamatmisr"),
        "required_topic_terms": (
            "insurance_number",
            "الرقم التاميني",
            "رقم تاميني",
            "مؤمن عليه",
            "getinsureddetails",
            "nosi-insurance-number",
        ),
    },
    "insurance_number_registration": {
        "authority_ids": ("nosi", "khadamatmisr"),
        "domains": ("nosi.gov.eg", "khadamatmisr.gov.eg"),
        "authority_hints": ("التامين الاجتماعي", "التامينات", "خدمات مصر", "nosi", "khadamatmisr"),
        "required_topic_terms": (
            "insurance_number",
            "تسجيل رقم تاميني",
            "الرقم التاميني",
            "رقم تاميني",
            "nosi-insurance-number",
        ),
    },
    "insurance_periods": {
        "authority_ids": ("nosi",),
        "domains": ("nosi.gov.eg",),
        "authority_hints": ("التامين الاجتماعي", "التامينات", "nosi"),
        "required_topic_terms": (
            "insurance_periods",
            "مدد الاشتراك",
            "getallperiods",
            "nosi-insurance-periods",
        ),
    },
    "pension_payment_channel": {
        "authority_ids": ("nosi", "khadamatmisr"),
        "domains": ("nosi.gov.eg", "khadamatmisr.gov.eg"),
        "authority_hints": ("التامين الاجتماعي", "التامينات", "خدمات مصر", "nosi", "khadamatmisr"),
        "required_topic_terms": (
            "pension_payment",
            "جهة صرف المعاش",
            "تعديل جهة صرف",
            "صرف المعاش",
            "معاشات",
            "nosi-pension-payment",
        ),
    },
    "pension_payment_lookup": {
        "authority_ids": ("nosi", "khadamatmisr"),
        "domains": ("nosi.gov.eg", "khadamatmisr.gov.eg"),
        "authority_hints": ("التامين الاجتماعي", "التامينات", "خدمات مصر", "nosi", "khadamatmisr"),
        "required_topic_terms": (
            "pension_payment",
            "المعاش المنصرف",
            "استعلام معاشات",
            "خدمة تامينية",
            "صرف المعاش",
            "nosi-pension-payment",
        ),
    },
    "employment_certificate": {
        "authority_ids": ("mol", "mcit"),
        "domains": ("labour.gov.eg", "manpower.gov.eg", "mcit.gov.eg", "digital.gov.eg"),
        "authority_hints": ("العمل", "القوى العاملة", "كعب العمل", "mol", "mcit"),
        "required_topic_terms": (
            "employment_certificate",
            "كعب العمل",
            "شهادة القيد",
            "العمل",
            "mol-employment",
        ),
    },
    "driving_license": {
        "authority_ids": ("moi", "khadamatmisr", "cairo", "cairo_gov"),
        "domains": ("moi.gov.eg", "traffic.moi.gov.eg", "khadamatmisr.gov.eg", "cairo.gov.eg", "digital.gov.eg"),
        "authority_hints": ("المرور", "رخصة القيادة", "الداخلية", "محافظة القاهرة", "خدمات مصر", "moi", "khadamatmisr", "cairo", "cairo_gov"),
        "required_topic_terms": (
            "driving_license",
            "رخصة قيادة",
            "رخصة القيادة",
            "المخالفات المرورية",
            "مخالفات المرور",
            "براءة الذمة",
            "المرور",
        ),
    },
    "criminal_record": {
        "authority_ids": ("moi", "khadamatmisr"),
        "domains": ("moi.gov.eg", "khadamatmisr.gov.eg"),
        "authority_hints": ("الادلة الجنائية", "الداخلية", "خدمات مصر", "moi", "khadamatmisr"),
        "required_topic_terms": (
            "criminal_record",
            "فيش جنائي",
            "فيش وتشبيه",
            "صحيفة الحالة الجنائية",
        ),
    },
    "tax_services": {
        "authority_ids": ("eta", "khadamatmisr"),
        "domains": ("eta.gov.eg", "khadamatmisr.gov.eg"),
        "authority_hints": ("الضرائب", "المالية", "خدمات مصر", "eta", "khadamatmisr"),
        "required_topic_terms": (
            "tax_services",
            "الضرائب",
            "الضريبة",
            "الماموريات",
            "القيمة المضافة",
            "البطاقة الضريبية",
        ),
    },
    "consumer_protection": {
        "authority_ids": ("cpa",),
        "domains": ("cpa.gov.eg",),
        "authority_hints": ("حماية المستهلك", "cpa"),
        "required_topic_terms": (
            "consumer_protection",
            "حماية المستهلك",
            "شكوى",
            "الشكاوى",
        ),
    },
    "health_insurance": {
        "authority_ids": ("khadamatmisr",),
        "domains": ("khadamatmisr.gov.eg",),
        "authority_hints": ("التامين الصحي", "خدمات مصر", "khadamatmisr"),
        "required_topic_terms": (
            "health_insurance",
            "تامين صحي",
            "التامين الصحي",
        ),
    },
}

_KNOWN_INTENTS = frozenset(INTENT_ROUTING_RULES.keys())


def _host_matches_domains(url: str, allowed_domains: tuple[str, ...]) -> bool:
    host = (urlparse(url or "").hostname or "").lower()
    if not host:
        return False
    return any(host == d or host.endswith(f".{d}") for d in allowed_domains)


def chunk_matches_intent_authority(chunk: dict[str, Any], extracted_intent: str | None) -> bool:
    """Return True iff `chunk` belongs to the authority and service topic of `extracted_intent`."""
    intent = (extracted_intent or "").strip().lower()
    if not intent or intent == "unknown" or intent not in INTENT_ROUTING_RULES:
        return True

    rule = INTENT_ROUTING_RULES[intent]
    chunk_intent = str(chunk.get("intent_tag") or "").strip().lower()

    # 1. Enforce authority/domain ownership FIRST whenever the chunk carries authority or URL metadata.
    chunk_auth_id = str(chunk.get("authority_id") or "").strip().lower()
    chunk_url = str(chunk.get("original_url") or "")
    if chunk_auth_id:
        if chunk_auth_id not in rule["authority_ids"]:
            return False
    elif chunk_url:
        if not _host_matches_domains(chunk_url, rule["domains"]):
            return False

    # 2. If the chunk has an explicit known intent tag that disagrees AND that intent tag
    #    actually belongs to this same authority, reject (prevents cross-service bleed inside MOI).
    #    If the auto-tagged intent_tag contradicts the chunk's own authority (e.g., a NOSI page
    #    auto-tagged 'birth_certificate' because it mentions birth certificate as an attachment),
    #    ignore the noisy auto-tag and validate via header_haystack below.
    if chunk_intent in _KNOWN_INTENTS and chunk_intent != intent:
        sibling_groups = (
            {"insurance_number_lookup", "insurance_number_registration"},
            {"pension_payment_channel", "pension_payment_lookup"},
        )
        if not any(intent in g and chunk_intent in g for g in sibling_groups):
            tag_rule = INTENT_ROUTING_RULES[chunk_intent]
            if not chunk_auth_id or chunk_auth_id in tag_rule["authority_ids"]:
                return False

    # 3. Enforce service-topic alignment on document title/slug/code/URL (NOT body text!)
    #    so a document that merely mentions "شهادة الميلاد" as a supporting paper for
    #    another service (like NOSI insurance registration) can never match birth_certificate.
    if chunk_intent == intent:
        return True

    header_haystack = normalize_arabic_text(
        " ".join(
            [
                str(chunk.get("doc_code") or ""),
                str(chunk.get("doc_title") or ""),
                str(chunk.get("service_name_ar") or ""),
                str(chunk.get("service_slug") or ""),
                chunk_url,
            ]
        )
    ).lower()
    return any(
        normalize_arabic_text(term).lower() in header_haystack
        for term in rule["required_topic_terms"]
    )


def authority_matches_intent(authority: dict[str, Any], extracted_intent: str | None) -> bool:
    """Return True iff a registered authority record is valid for `extracted_intent`."""
    intent = (extracted_intent or "").strip().lower()
    if not intent or intent == "unknown" or intent not in INTENT_ROUTING_RULES:
        return True
    rule = INTENT_ROUTING_RULES[intent]
    auth_id = str(authority.get("authority_id") or "").strip().lower()
    if auth_id in rule["authority_ids"]:
        return True
    domains = [str(d).strip().lower() for d in (authority.get("official_domains") or [])]
    if any(
        d == allowed or d.endswith(f".{allowed}")
        for d in domains
        for allowed in rule["domains"]
    ):
        return True
    return False
