"""Compatibility adapter between the Arabic NLP pipeline and active HAQI services."""

from typing import Optional

from app.contracts.query import UserQuery
from app.modules.nlp import process_user_query
from app.modules.nlp.dialect import EGYPTIAN_TO_MSA_PHRASES
from app.modules.nlp.normalizer import normalize_arabic_text
from app.rag_schemas import NLPAnalysisResult

SERVICE_ENTITY_TO_INTENT: dict[str, str] = {
    "بطاقة الرقم القومي": "national_id_application",
    "شهادة ميلاد مميكنة": "birth_certificate",
    "شهادة الميلاد": "birth_certificate",
    "شهادة ميلاد": "birth_certificate",
    "وثيقة ميلاد": "birth_certificate",
    "قيد عائلي مميكن": "family_record",
    "القيد العائلي": "family_record",
    "قيد عائلي": "family_record",
    "توكيل رسمي عام": "notary_power_of_attorney",
    "توكيل رسمي": "notary_power_of_attorney",
    "توكيل عام": "notary_power_of_attorney",
    "توكيل": "notary_power_of_attorney",
    "تكافل وكرامة": "social_pension_support",
    "الدعم النقدي المشروط": "social_pension_support",
    "برنامج كرامة": "social_pension_support",
    "معاش كرامة": "social_pension_support",
    "كارت كرامة": "social_pension_support",
    "برنامج تكافل": "social_pension_support",
    "معاش تكافل": "social_pension_support",
    "كرامة": "social_pension_support",
    "تكافل": "social_pension_support",
    "جواز السفر المصري المميكن": "passport_service",
    "جواز السفر": "passport_service",
    "جواز سفر": "passport_service",
    "الباسبور": "passport_service",
    "باسبور": "passport_service",
    "كعب العمل": "employment_certificate",
    "كعب عمل": "employment_certificate",
    "شهادة القيد": "employment_certificate",
    "مدد الاشتراك في التأمين الاجتماعي": "insurance_periods",
    "المعاش المنصرف": "pension_payment_lookup",
    "الاستعلام عن المعاش": "pension_payment_lookup",
    "استعلام معاشات": "pension_payment_lookup",
    "تعديل جهة صرف المعاش": "pension_payment_channel",
    "صرف المعاش": "pension_payment_channel",
    "رخصة القيادة": "driving_license",
    "رخصة قيادة": "driving_license",
    "المخالفات المرورية": "driving_license",
    "مخالفات المرور": "driving_license",
    "براءة الذمة": "driving_license",
    "فيش جنائي": "criminal_record",
    "فيش وتشبيه": "criminal_record",
    "صحيفة الحالة الجنائية": "criminal_record",
    "مصلحة الضرائب": "tax_services",
    "البطاقة الضريبية": "tax_services",
    "الضريبة على الدخل": "tax_services",
    "القيمة المضافة": "tax_services",
    "جهاز حماية المستهلك": "consumer_protection",
    "حماية المستهلك": "consumer_protection",
    "تأمين صحي": "health_insurance",
    "التأمين الصحي": "health_insurance",
}

INTENT_META: dict[str, tuple[str, str]] = {
    "national_id_application": (
        "National ID Application (إصدار بطاقة رقم قومي)",
        "قطاع الأحوال المدنية",
    ),
    "birth_certificate": (
        "Birth Certificate Issuance (استخراج شهادة ميلاد مميكنة)",
        "قطاع الأحوال المدنية",
    ),
    "family_record": (
        "Family Record Issuance (استخراج قيد عائلي مميكن)",
        "قطاع الأحوال المدنية",
    ),
    "notary_power_of_attorney": (
        "Notary Power of Attorney (توكيل رسمي بالشهر العقاري)",
        "مصلحة الشهر العقاري والتوثيق",
    ),
    "social_pension_support": (
        "Social Solidarity Pension (تكافل وكرامة)",
        "وزارة التضامن الاجتماعي",
    ),
    "passport_service": (
        "Passport Issuance/Renewal (استخراج أو تجديد جواز السفر)",
        "الإدارة العامة للجوازات والهجرة والجنسية",
    ),
    "employment_certificate": ("إصدار شهادة القيد كعب العمل", "وزارة العمل"),
    "insurance_periods": (
        "الاستعلام عن مدد الاشتراك في التأمين الاجتماعي",
        "الهيئة القومية للتأمين الاجتماعي",
    ),
    "pension_payment_lookup": (
        "الاستعلام عن المعاش المنصرف للقائم بالصرف",
        "الهيئة القومية للتأمين الاجتماعي",
    ),
    "pension_payment_channel": (
        "طلب تعديل جهة صرف المعاش",
        "الهيئة القومية للتأمين الاجتماعي",
    ),
    "insurance_number_lookup": (
        "الاستعلام عن الرقم التأميني",
        "الهيئة القومية للتأمين الاجتماعي",
    ),
    "insurance_number_registration": (
        "تسجيل رقم تأميني لأول مرة",
        "الهيئة القومية للتأمين الاجتماعي",
    ),
    "driving_license": (
        "خدمات رخصة القيادة والمرور",
        "الإدارة العامة للمرور",
    ),
    "criminal_record": (
        "إصدار صحيفة الحالة الجنائية (الفيش الجنائي)",
        "الأدلة الجنائية — وزارة الداخلية",
    ),
    "tax_services": (
        "الخدمات الضريبية والمأموريات",
        "مصلحة الضرائب المصرية — وزارة المالية",
    ),
    "consumer_protection": (
        "تقديم ومتابعة شكاوى المستهلكين",
        "جهاز حماية المستهلك المصري",
    ),
    "health_insurance": (
        "خدمات التأمين الصحي",
        "مركز خدمات مصر — التأمين الصحي",
    ),
}

ASPECT_KEYWORDS: dict[str, tuple[str, ...]] = {
    "documents": ("مستند", "ورق", "اوراق", "وثايق", "وثائق"),
    "fees_duration": ("رسوم", "تكلف", "بكام", "فلوس", "مصاريف", "مده", "تستغرق", "هيخلص", "كام يوم"),
    "steps": ("خطوات", "خطوه", "ازاي", "كيف", "طريقه"),
    "authority": ("الجهه", "اروح فين", "فين اقدم", "مكتب"),
}

FOLLOW_UP_CONTEXT_KEYWORDS: tuple[str, ...] = (
    "شروط",
    "شرط",
    "نسبة",
    "حضور",
    "المدارس",
    "مدارس",
    "موانع",
    "استبعاد",
    "الاستبعاد",
    "دخل",
    "التقديم",
    "الاطفال",
    "اطفال",
    "الابناء",
    "ابناء",
    "تعليم",
    "التعليم",
    "سفر",
    "السفر",
    "تظلم",
    "ايقاف",
    "معاش",
    "المطلوبة",
    "المطلوب",
)


UNRELATED_TOPIC_CUES: tuple[str, ...] = (
    "رخصة",
    "رخصه",
    "قيادة",
    "قياده",
    "المرور",
    "مرور",
    "مخالفات",
    "سيارة",
    "سياره",
    "عربية",
    "عربيه",
    "تموين",
    "بطاقة التموين",
    "ضرائب",
    "ضرايب",
    "كهرباء",
    "غاز",
    "مياه",
    "ميه",
    "فيزا",
    "تأشيرة",
    "تاشيره",
    "جمرك",
    "جمارك",
    "تأمين صحي",
    "تامين صحي",
    "حساب بنكي",
    "حساب بنكى",
    "بنك",
    "سويسرا",
    "كرة القدم",
    "الاهلي",
    "الزمالك",
    "ماتش",
    "بايثون",
    "برمجة",
    "كود",
    "فيلم",
    "مسلسل",
    "اسهم",
    "الطقس",
    "وصفة اكل",
)

OUT_OF_SCOPE_NON_GOV_TERMS: tuple[str, ...] = (
    "كرة القدم",
    "الاهلي",
    "الزمالك",
    "ماتش",
    "بايثون",
    "برمجة",
    "كود برمجي",
    "فيلم",
    "مسلسل",
    "توقعات الاسهم",
    "سعر السهم",
    "الطقس",
    "وصفة اكل",
    "حساب بنكي في سويسرا",
    "سويسرا",
    "امريكا",
)


def _has_unrelated_topic_cue(norm: str) -> bool:
    return any(normalize_arabic_text(word) in norm for word in UNRELATED_TOPIC_CUES)


def _has_follow_up_context_cue(norm: str) -> bool:
    return any(normalize_arabic_text(word) in norm for word in FOLLOW_UP_CONTEXT_KEYWORDS)


def detect_requested_aspect(norm: str) -> Optional[str]:
    """Return one uniquely requested answer aspect, if present."""
    found = [
        aspect
        for aspect, words in ASPECT_KEYWORDS.items()
        if any(normalize_arabic_text(word) in norm for word in words)
    ]
    return found[0] if len(found) == 1 else None


class ArabicNLPService:
    """Adapt pipeline output to the schema and service taxonomy used by active RAG."""

    def analyze_query(
        self,
        user_query: str,
        pending_intent: Optional[str] = None,
        awaiting_clarification: bool = False,
        last_intent: Optional[str] = None,
        last_sub_type: Optional[str] = None,
    ) -> NLPAnalysisResult:
        raw = user_query.strip()
        pipeline_output = process_user_query(UserQuery(text=raw or " "))
        norm = pipeline_output.normalized_query
        extracted_entities = pipeline_output.entities
        services = [
            entity.text
            for entity in extracted_entities
            if entity.label == "government_service"
        ]
        actions = {
            entity.text
            for entity in extracted_entities
            if entity.label == "action_type"
        }

        service_intents = {
            SERVICE_ENTITY_TO_INTENT[service]
            for service in services
            if service in SERVICE_ENTITY_TO_INTENT
        }
        if "الرقم التأميني" in services:
            insurance_intent = (
                "insurance_number_registration"
                if actions.intersection({"تسجيل", "لأول مرة"})
                or any(w in norm for w in ("تسجيل", "جديد", "اعمل", "اطلع", "استخراج"))
                else "insurance_number_lookup"
            )
            service_intents.add(insurance_intent)
        elif not service_intents:
            # Handle common Egyptian dialect synonyms and spelling variants
            if any(term in norm for term in ("باسبور", "بسبور", "جواز سفر", "جواز السفر", "جواز سافر")):
                service_intents.add("passport_service")
            elif any(term in norm for term in ("توكيل", "الشهر العقاري", "شهر عقاري")):
                service_intents.add("notary_power_of_attorney")
            elif any(term in norm for term in ("رقم تاميني", "الرقم التاميني")):
                service_intents.add(
                    "insurance_number_registration"
                    if any(w in norm for w in ("تسجيل", "جديد", "اعمل", "اطلع", "استخراج"))
                    else "insurance_number_lookup"
                )
            elif any(term in norm for term in ("تكافل", "كرامه", "كرامة")):
                service_intents.add("social_pension_support")
            elif any(term in norm for term in ("شهاده ميلاد", "شهادة ميلاد", "وثيقه ميلاد", "وثيقة ميلاد")):
                service_intents.add("birth_certificate")
            elif any(term in norm for term in ("رخصه القياده", "رخصة القيادة", "رخصه قياده", "رخصة قيادة", "مخالفات المرور", "المخالفات المروريه")):
                service_intents.add("driving_license")
            elif any(term in norm for term in ("كعب عمل", "كعب العمل", "شهاده القيد", "شهادة القيد")):
                service_intents.add("employment_certificate")
            elif any(term in norm for term in ("فيش", "الحاله الجنائيه", "الحالة الجنائية")):
                service_intents.add("criminal_record")
            elif any(term in norm for term in ("الاستعلام عن المعاش", "استعلام عن المعاش", "استعلام معاشات")):
                service_intents.add("pension_payment_lookup")
            elif any(term in norm for term in ("صرف المعاش", "جهه صرف المعاش", "جهة صرف المعاش")):
                service_intents.add("pension_payment_channel")
            elif any(normalize_arabic_text(term) in norm for term in ("حماية المستهلك", "شكوى مستهلك", "تقديم شكوى")):
                service_intents.add("consumer_protection")
            elif any(normalize_arabic_text(term) in norm for term in ("الضرائب", "الضرايب", "البطاقة الضريبية", "الضريبة", "القيمة المضافة", "المأموريات")):
                service_intents.add("tax_services")
            elif any(normalize_arabic_text(term) in norm for term in ("تأمين صحي", "التأمين الصحي")):
                service_intents.add("health_insurance")

        intent = next(iter(service_intents)) if len(service_intents) == 1 else "unknown"
        intent_ar = "غير محدد (Unknown Intent)"
        sector = "غير محدد"
        if intent in INTENT_META:
            intent_ar, sector = INTENT_META[intent]

        sub_type: Optional[str] = (
            self._detect_nid_subtype(raw, norm, actions)
            if intent == "national_id_application"
            else "general"
        )

        is_legal = pipeline_output.intent == "legal_opinion_request"
        is_out_of_scope = pipeline_output.intent == "out_of_scope"
        is_out_of_scope = is_out_of_scope or (
            "معاش" in norm
            and any(term in norm for term in ("احسب", "حساب قيمة", "هقبض كام", "هاقبض كام"))
        ) or (
            intent == "unknown"
            and any(normalize_arabic_text(t) in norm for t in OUT_OF_SCOPE_NON_GOV_TERMS)
        )

        requested_aspect = detect_requested_aspect(norm)
        used_context = False
        if last_intent:
            if (
                intent == "unknown"
                and not services
                and not _has_unrelated_topic_cue(norm)
                and (requested_aspect or _has_follow_up_context_cue(norm))
                and not is_legal
                and not is_out_of_scope
            ):
                intent = last_intent
                intent_ar, sector = INTENT_META.get(last_intent, (intent_ar, sector))
                sub_type = last_sub_type or "general"
                used_context = True
            elif intent == last_intent and sub_type is None and last_sub_type:
                sub_type = last_sub_type
                used_context = True

        if (
            awaiting_clarification
            and pending_intent == "national_id_application"
            and (pending_sub_type := self._detect_nid_subtype(raw, norm, actions))
        ):
            sub_type = pending_sub_type
            intent = pending_intent
            intent_ar, sector = INTENT_META[intent]
            used_context = True

        if len(service_intents) > 1:
            needs_clarification = True
            clarification_question = (
                "سؤالك فيه أكتر من خدمة. اكتب خدمة واحدة في كل سؤال عشان أقدر أجيب لك خطواتها ومصدرها."
            )
            clarification_options: list[str] = []
        elif intent == "national_id_application" and sub_type is None and not is_legal:
            needs_clarification = True
            clarification_question = (
                "أقدر أساعدك في معرفة الإجراءات والمستندات الرسمية لبطاقة الرقم القومي. "
                "هل دي أول مرة تستخرج بطاقة، ولا تجديد، ولا بدل فاقد/تالف؟"
            )
            clarification_options = [
                "أول مرة (بلوغ سن 15 عاماً)",
                "تجديد بطاقة منتهية أو تحديث بيانات",
                "بدل فاقد أو تالف",
            ]
        elif is_legal or is_out_of_scope:
            needs_clarification = False
            clarification_question = None
            clarification_options = []
        elif used_context:
            needs_clarification = False
            clarification_question = None
            clarification_options = []
        elif len(service_intents) == 1 and intent in INTENT_META and intent != "national_id_application":
            needs_clarification = False
            clarification_question = None
            clarification_options = []
        else:
            needs_clarification = pipeline_output.clarification_needed
            clarification_question = pipeline_output.clarification_question
            clarification_options = []

        focus = (
            requested_aspect
            if (
                used_context
                or requested_aspect == "fees_duration"
                or intent == last_intent
            )
            else None
        )
        entities: dict[str, str] = {
            "intent": intent,
            "sub_type": sub_type or "unspecified",
            "sector": sector,
        }
        if focus:
            entities["requested_aspect"] = focus
        if used_context:
            entities["used_conversation_context"] = "yes"

        structured_query = pipeline_output.retrieval_query
        if (
            intent not in INTENT_META
            or structured_query is None
            or (intent == "national_id_application" and sub_type is None)
        ):
            structured_query = self._build_structured_query(
                intent, sub_type, sector, norm
            )

        detected_dialect = {
            phrase: formal
            for phrase, formal in EGYPTIAN_TO_MSA_PHRASES
            if phrase in raw or phrase in norm
        }

        return NLPAnalysisResult(
            original_text=raw,
            normalized_text=norm,
            detected_dialect_terms=detected_dialect,
            extracted_intent=intent,
            extracted_intent_ar=intent_ar,
            sub_type=sub_type,
            entities=entities,
            structured_search_query=structured_query,
            needs_clarification=needs_clarification,
            clarification_question=clarification_question,
            clarification_options=clarification_options,
            is_legal_opinion_request=is_legal,
            is_out_of_scope=is_out_of_scope
            or (intent == "unknown" and not is_legal and not needs_clarification),
        )

    def _detect_nid_subtype(
        self, raw: str, norm: str, actions: set[str]
    ) -> Optional[str]:
        terms = f"{raw} {norm} {' '.join(actions)}"
        if any(
            term in terms
            for term in ("لأول مرة", "اول مره", "15 سنة", "15 عام", "طالب", "سن 15")
        ):
            return "first_time"
        if any(
            term in terms
            for term in (
                "تجديد",
                "أجدد",
                "منتهية",
                "قديمة",
                "تغيير المهنة",
                "تغيير الحالة",
                "تحديث",
            )
        ):
            return "renewal"
        if any(
            term in terms
            for term in ("بدل فاقد", "بدل تالف", "ضاعت", "اتسرقت", "اتكسرت", "مفقودة", "باظت", "فاقد", "تالف")
        ):
            return "replacement"
        return None

    def _build_structured_query(
        self, intent: str, sub_type: Optional[str], sector: str, fallback_norm: str
    ) -> str:
        if intent == "national_id_application":
            if sub_type == "first_time":
                return "إجراءات ومستندات استخراج بطاقة الرقم القومي لأول مرة – قطاع الأحوال المدنية"
            if sub_type == "renewal":
                return "إجراءات ومستندات تجديد بطاقة الرقم القومي – قطاع الأحوال المدنية"
            if sub_type == "replacement":
                return "إجراءات ومستندات بدل فاقد أو تالف بطاقة الرقم القومي – قطاع الأحوال المدنية"
            return "إجراءات ومستندات استخراج بطاقة الرقم القومي – قطاع الأحوال المدنية"
        if intent == "birth_certificate":
            return "إجراءات ومستندات استخراج شهادة ميلاد مميكنة – قطاع الأحوال المدنية"
        if intent == "family_record":
            return "إجراءات ومستندات استخراج قيد عائلي مميكن – قطاع الأحوال المدنية"
        if intent == "notary_power_of_attorney":
            return "إجراءات ومستندات تحرير توكيل رسمي – مصلحة الشهر العقاري والتوثيق"
        if intent == "social_pension_support":
            return "إجراءات ومستندات التقديم على معاش تكافل وكرامة – وزارة التضامن الاجتماعي"
        if intent == "passport_service":
            return "إجراءات ومستندات استخراج وتجديد جواز السفر المميكن – الإدارة العامة للجوازات"
        if intent in INTENT_META:
            service, authority = INTENT_META[intent]
            return f"{service} – {authority}"
        return fallback_norm


nlp_service = ArabicNLPService()
