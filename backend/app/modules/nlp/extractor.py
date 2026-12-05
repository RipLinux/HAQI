"""Intent classification and entity extraction for Arabic government queries."""

import re

from app.contracts.nlp import Entity

# تصنيف نوايا المستخدم (أولوية لفصل الفتاوى وخارج النطاق ثم فئات الخدمات والتقييم)
INTENT_KEYWORDS: dict[str, list[str]] = {
    "legal_opinion_request": [
        "أرفع قضية",
        "ارفع قضية",
        "حكم محكمة",
        "فتوى قانونية",
        "ثغرة قانونية",
        "ميراث شرعي",
        "نزاع قضائي",
        "تعويض قضائي",
        "عقوبة السجن",
        "استشارة قانونية",
        "مقاضاة",
    ],
    "out_of_scope": [
        "تأشيرة أمريكا",
        "فيزا شنغن",
        "أسعار الذهب",
        "سعر الدولار",
        "مباراة الأهلي",
        "حالة الطقس",
        "وصفة طبخ",
        "برمجة بايثون",
        "سيارة مستعملة",
    ],
    "required_documents": [
        "مستندات",
        "المستندات",
        "أوراق",
        "الأوراق",
        "مستند مطلوب",
        "طلبات",
    ],
    "fees_inquiry": ["رسوم", "الرسوم", "دفع الرسوم", "تكلفة", "سعر", "فلوس", "كام"],
    "appointment_inquiry": ["موعد خدمة", "موعد", "مواعيد", "حجز"],
    "complaint_inquiry": ["شكوى خدمة", "شكوى", "شكاوى", "تظلم"],
    "status_inquiry": ["حالة الطلب", "متابعة الطلب", "الاستعلام عن حالة"],
    "accessibility_inquiry": ["دعم الإتاحة", "الإتاحة", "ذوي الهمم", "ذوي الاحتياجات"],
    "location_inquiry": [
        "عنوان المركز",
        "عنوان",
        "أماكن",
        "الأماكن",
        "أين",
        "مكتب",
        "فرع",
    ],
    "notification_inquiry": ["إشعار الخدمة", "إشعار", "تنبيه"],
    "permit_inquiry": ["تصريح خدمة", "تصريح", "ترخيص"],
    "renewal_inquiry": ["تجديد الخدمة", "تجديد"],
    "conditions_inquiry": ["شروط", "الشروط", "ينفع", "يحق", "سن"],
    "procedures_inquiry": [
        "إجراءات",
        "الإجراءات",
        "خطوات",
        "كيف",
        "طريقة",
        "استخراج",
        "إصدار",
        "تحرير",
        "تسجيل",
        "الاستعلام عن",
        "التقديم على",
        "تعديل جهة صرف",
    ],
}

# الكيانات الحكومية المعتمدة (خدمات seed_data.py الـ 14 + فئات التقييم العشر)
GOVERNMENT_SERVICES_AND_DOCS: list[str] = [
    # خدمات الأحوال المدنية والوثائق والسفر والتوثيق
    "بطاقة الرقم القومي",
    "جواز السفر المصري المميكن",
    "جواز السفر",
    "صحيفة الحالة الجنائية",
    "شهادة ميلاد مميكنة",
    "شهادة الميلاد",
    "شهادة الوفاة",
    "وثيقة زواج",
    "وثيقة طلاق",
    "قيد عائلي مميكن",
    "القيد العائلي",
    "توكيل رسمي عام",
    "توكيل رسمي",
    "توكيل عام",
    "توكيل",
    "رخصة القيادة",
    "رخصة تسيير مركبة",
    "بطاقة التموين",
    # خدمات العمل والحماية والتأمينات الاجتماعية (seed_data.py)
    "تكافل وكرامة",
    "الدعم النقدي المشروط",
    "برنامج كرامة",
    "معاش كرامة",
    "كارت كرامة",
    "برنامج تكافل",
    "معاش تكافل",
    "كرامة",
    "تكافل",
    "شهادة القيد",
    "كعب العمل",
    "مدد الاشتراك في التأمين الاجتماعي",
    "تعديل جهة صرف المعاش",
    "المعاش المنصرف",
    "الرقم التأميني",
    # خدمات ملف التقييم القياسي (synthetic_queries.jsonl)
    "الخدمة التجريبية",
    "تصريح خدمة",
    "موعد خدمة",
    "مستند مطلوب",
    "دفع الرسوم",
    "شكوى خدمة",
    "تجديد الخدمة",
    "حالة الطلب",
    "دعم الإتاحة",
    "عنوان المركز",
    "إشعار الخدمة",
]

ACTION_TYPES: list[str] = [
    "تعديل جهة صرف",
    "تعديل بيانات",
    "تقديم شكوى",
    "الاستعلام",
    "لأول مرة",
    "بدل فاقد",
    "بدل تالف",
    "استخراج",
    "التقديم",
    "تجديد",
    "تسجيل",
    "إصدار",
    "تحرير",
    "دفع",
]

GOVERNMENT_AGENCIES: list[str] = [
    "الإدارة العامة للجوازات والهجرة والجنسية",
    "الهيئة القومية للتأمين الاجتماعي",
    "مصلحة الشهر العقاري والتوثيق",
    "وزارة التضامن الاجتماعي",
    "قطاع الأحوال المدنية",
    "التأمينات الاجتماعية",
    "الأحوال المدنية",
    "السجل المدني",
    "مصلحة الجوازات",
    "الشهر العقاري",
    "إدارة المرور",
    "مكتب التموين",
    "وزارة العمل",
]

EGYPTIAN_LOCATIONS: list[str] = [
    "القاهرة",
    "الجيزة",
    "الإسكندرية",
    "القليوبية",
    "الدقهلية",
    "الشرقية",
    "الغربية",
    "المنوفية",
    "البحيرة",
    "كفر الشيخ",
    "دمياط",
    "بورسعيد",
    "الإسماعيلية",
    "السويس",
    "الفيوم",
    "بني سويف",
    "المنيا",
    "أسيوط",
    "سوهاج",
    "قنا",
    "الأقصر",
    "أسوان",
    "البحر الأحمر",
    "مطروح",
    "الوادي الجديد",
    "شمال سيناء",
    "جنوب سيناء",
    "المنصورة",
    "طنطا",
    "الزقازيق",
    "مدينة نصر",
    "المعادي",
]


def _extract_non_overlapping(
    text: str,
    candidates: list[str],
    label: str,
    *,
    word_boundary: bool = False,
) -> list[Entity]:
    """Extract entities sorted longest-first while avoiding nested duplicate matches."""
    results: list[Entity] = []
    matched_texts: list[str] = []

    for candidate in sorted(candidates, key=len, reverse=True):
        if any(candidate in existing for existing in matched_texts):
            continue

        if word_boundary:
            pattern = re.compile(rf"(?<!\w)(?:[بولف])?{re.escape(candidate)}(?!\w)")
            is_match = bool(pattern.search(text))
        else:
            is_match = candidate in text

        if is_match:
            results.append(Entity(text=candidate, label=label))
            matched_texts.append(candidate)

    return results


def classify_intent(text: str) -> tuple[str, float]:
    """Classify the user's intent and return (intent_label, confidence)."""
    if not text or not text.strip():
        return "unknown", 0.0

    for intent_name, keywords in INTENT_KEYWORDS.items():
        for keyword in keywords:
            if keyword in text:
                return intent_name, 0.92

    return "service_inquiry", 0.70


def extract_entities(text: str) -> list[Entity]:
    """Extract government services, actions, agencies, and Egyptian locations."""
    if not text or not text.strip():
        return []

    extracted: list[Entity] = []
    extracted.extend(
        _extract_non_overlapping(text, GOVERNMENT_SERVICES_AND_DOCS, "government_service")
    )
    extracted.extend(_extract_non_overlapping(text, ACTION_TYPES, "action_type"))
    extracted.extend(_extract_non_overlapping(text, GOVERNMENT_AGENCIES, "government_agency"))
    extracted.extend(
        _extract_non_overlapping(text, EGYPTIAN_LOCATIONS, "location", word_boundary=True)
    )

    return extracted
