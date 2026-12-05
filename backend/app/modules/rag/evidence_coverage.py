"""Evidence-only claim-slot coverage analyzer and missing-fact detector.

Distinguishes four states for every requested factual slot:
1. `explicitly_stated` — official evidence states a concrete value or rule.
2. `explicitly_not_applicable` — official evidence explicitly states it does not apply (e.g., free).
3. `not_mentioned_in_source` — official evidence covers the service but omits this requested fact.
4. `no_official_evidence` — no sufficient official evidence was retrieved.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Literal

CoverageState = Literal[
    "explicitly_stated",
    "explicitly_not_applicable",
    "not_mentioned_in_source",
    "no_official_evidence",
]

_SLOT_LABELS_AR: dict[str, str] = {
    "fees": "قيمة الرسوم أو التكلفة",
    "duration": "المدة الزمنية أو مواعيد الإنجاز",
    "documents": "المستندات والأوراق المطلوبة",
    "eligibility": "شروط الاستحقاق والأهلية",
    "income_limit": "حد الدخل أو الحد الأقصى للراتب",
    "benefit_amount": "قيمة الدعم أو مبلغ المعاش",
    "steps": "الخطوات والإجراءات المطلوبة",
    "payment_method": "طرق أو جهات الصرف",
    "contact_or_location": "أماكن التقديم أو بيانات التواصل",
}

_REQUEST_PATTERNS: dict[str, tuple[str, ...]] = {
    "fees": (
        r"رسوم",
        r"تكلف[ةه]",
        r"مصاريف",
        r"مقابل\s+ماد",
        r"غرام[ةه]",
        r"بكام",
        r"كام\s+(?:جنيه|فلوس|السعر)",
        r"\bfees?\b",
        r"\bcost\b",
        r"\bprice\b",
    ),
    "duration": (
        r"المد[ةه]",
        r"مد[ةه]\s+(?:الاستخراج|التقديم|الإنجاز|الانتظار|الصرف)",
        r"يستغرق",
        r"كام\s+يوم",
        r"بعد\s+كام",
        r"وقت\s+(?:الاستخراج|الإنجاز)",
        r"مواعيد\s+التقديم",
        r"\bduration\b",
        r"\bprocessing\s+time\b",
        r"\bhow\s+long\b",
    ),
    "documents": (
        r"مستندات",
        r"أوراق|اوراق",
        r"وثائق",
        r"الأوراق\s+المطلوب",
        r"المستندات\s+المطلوب",
        r"\bdocuments?\b",
        r"\bpapers?\b",
    ),
    "eligibility": (
        r"شروط",
        r"الاستحقاق",
        r"الأهلية|الاهلية",
        r"الفئات\s+المستحق",
        r"مين\s+يستحق",
        r"من\s+يستحق",
        r"\beligib",
        r"\brequirements?\b",
    ),
    "income_limit": (
        r"حد\s+الدخل",
        r"الحد\s+الأقصى\s+للدخل|الحد\s+الاقصى\s+للدخل",
        r"شروط\s+الدخل",
        r"مرتب|راتب",
        r"الدخل\s+الشهري",
        r"\bincome\s+limit\b",
    ),
    "benefit_amount": (
        r"قيمة\s+(?:الدعم|المعاش|المساعدة)",
        r"مبلغ\s+(?:الدعم|المعاش)",
        r"كام\s+(?:معاش|دعم)",
        r"\bbenefit\s+amount\b",
        r"\bpension\s+amount\b",
    ),
    "steps": (
        r"خطوات",
        r"إجراءات|اجراءات",
        r"كيف(?:ية)?\s+(?:التقديم|الاستخراج|الاستعلام|التسجيل|التعديل)",
        r"أقدم\s+إزاي|اقدم\s+ازاي",
        r"طريقة\s+(?:التقديم|الاستعلام|التسجيل)",
        r"\bsteps?\b",
        r"\bprocedure\b",
    ),
    "payment_method": (
        r"جهات\s+(?:صرف|الصرف)",
        r"طرق\s+الصرف",
        r"طريق[ةه]\s+الصرف",
        r"فين\s+(?:أصرف|اصرف)",
        r"كارت\s+ميز[ةه]",
    ),
    "contact_or_location": (
        r"أماكن|اماكن",
        r"مراكز",
        r"فروع",
        r"عنوان",
        r"الخط\s+الساخن",
        r"رقم\s+(?:التليفون|التواصل|الهاتف)",
    ),
}

_EVIDENCE_EXPLICIT_PATTERNS: dict[str, tuple[str, ...]] = {
    "fees": (
        r"(?:\d+|[٠-٩]+)\s*(?:جنيهاً|جنيهًا|جنيه|ج\.م|قرش)",
        r"رسوم\s+(?:قدرها|مقدارها|تبلغ|الخدمة|الاستخراج)\s*(?:\d+|[٠-٩]+)",
        r"بتكلفة\s*(?:\d+|[٠-٩]+)",
    ),
    "duration": (
        r"(?:\d+|[٠-٩]+)\s*(?:يوم|أيام|ايام|ساعة|ساعات|أسبوع|أسابيع|شهر|شهور|أشهر)",
        r"خلال\s+(?:\d+|[٠-٩]+|ثلاثة|خمسة|سبعة|عشرة|أربع|اربع)",
        r"فوري|في\s+نفس\s+اليوم",
    ),
    "documents": (
        r"المستندات|الأوراق|صورة\s+(?:بطاقة|ضوئية|شهادة)|شهادة\s+الميلاد|بطاقة\s+الرقم\s+القوم|سند\s+الصفة|نموذج",
    ),
    "eligibility": (
        r"شروط|يستحق|الفئات|الأسر|المسنين|ذوي\s+الإعاقة|يجوز\s+لصاحب|تقديم\s+صاحب|ألا\s+يكون|الا\s+يكون",
    ),
    "income_limit": (
        r"(?:حد\s+الدخل|الحد\s+الأقصى\s+للدخل|دخل\s+شهري|راتب|أجر)\s*.*?(?:\d+|[٠-٩]+)\s*(?:جنيه|جنيهاً)?",
        r"أجر\s+تأميني\s+(?:أكثر|أقل)\s+من\s*(?:\d+|[٠-٩]+)",
    ),
    "benefit_amount": (
        r"(?:قيمة\s+(?:الدعم|المعاش)|مبلغ\s+(?:الدعم|المعاش))\s*.*?(?:\d+|[٠-٩]+)\s*(?:جنيه|جنيهاً)?",
    ),
    "steps": (
        r"خطوات|التوجه\s+إلى|اختيار\s+خدمة|الضغط\s+على|تقديم\s+طلب|إدخال\s+البيانات|التقدم\s+لأقرب",
    ),
    "payment_method": (
        r"مكاتب\s+هيئة\s+البريد|بنك\s+ناصر|البنوك\s+التجارية|كارت\s+ميز|الحسابات\s+الجارية|المحافظ\s+الإلكترونية",
    ),
    "contact_or_location": (
        r"الخط\s+الساخن|16217|مراكز\s+\"خدمات\s+مصر\"|مكتب\s+تأمينات|الوحدة\s+الاجتماعية|المنطقة\s+التأمينية|محافظة",
    ),
}

_NOT_APPLICABLE_PATTERNS: dict[str, tuple[str, ...]] = {
    "fees": (
        r"مجاناً|مجانا|مجانية|بدون\s+رسوم|دون\s+رسوم|لا\s+توجد\s+رسوم|معفاة\s+من\s+الرسوم|بدون\s+مقابل",
    ),
}

_UNSUPPORTED_FREE_CLAIM_RE = re.compile(
    r"(?:مجاناً|مجانا|مجانية|بدون\s+رسوم|دون\s+رسوم|لا\s+توجد\s+رسوم|الرسوم\s*(?:هي|:)?\s*(?:0|٠|صفر))",
    re.IGNORECASE,
)


@dataclass
class EvidenceCoverageReport:
    """Structured slot-level evidence coverage for a citizen question."""

    requested_slots: list[str] = field(default_factory=list)
    slot_states: dict[str, CoverageState] = field(default_factory=dict)
    supported_slots: list[str] = field(default_factory=list)
    missing_slots: list[str] = field(default_factory=list)
    missing_labels_ar: list[str] = field(default_factory=list)
    missing_notice_ar: str | None = None

    def to_public_dict(self) -> dict[str, object]:
        return {
            "requested_slots": list(self.requested_slots),
            "slot_states": dict(self.slot_states),
            "missing_requested_facts": list(self.missing_labels_ar),
            "missing_notice_ar": self.missing_notice_ar,
        }


class EvidenceCoverageAnalyzer:
    """Checks whether every fact requested by the citizen is actually present in evidence."""

    def extract_requested_slots(self, question: str) -> list[str]:
        requested: list[str] = []
        for slot, patterns in _REQUEST_PATTERNS.items():
            if any(re.search(pat, question, flags=re.IGNORECASE) for pat in patterns):
                requested.append(slot)
        return requested

    def analyze(
        self,
        question: str,
        evidence_chunks: list[dict],
    ) -> EvidenceCoverageReport:
        requested = self.extract_requested_slots(question)
        if not requested:
            return EvidenceCoverageReport()

        if not evidence_chunks:
            return EvidenceCoverageReport(
                requested_slots=requested,
                slot_states={slot: "no_official_evidence" for slot in requested},
                missing_slots=list(requested),
                missing_labels_ar=[_SLOT_LABELS_AR[s] for s in requested],
            )

        combined_evidence = "\n".join(
            " ".join(
                filter(
                    None,
                    [
                        str(chunk.get("chunk_text") or ""),
                        str(chunk.get("fees_text") or ""),
                        str(chunk.get("processing_time") or ""),
                        " ".join(chunk.get("required_documents") or []),
                        " ".join(chunk.get("steps") or []),
                    ],
                )
            )
            for chunk in evidence_chunks
        )

        slot_states: dict[str, CoverageState] = {}
        supported: list[str] = []
        missing: list[str] = []

        for slot in requested:
            na_patterns = _NOT_APPLICABLE_PATTERNS.get(slot, ())
            if any(re.search(pat, combined_evidence, flags=re.IGNORECASE) for pat in na_patterns):
                slot_states[slot] = "explicitly_not_applicable"
                supported.append(slot)
                continue
            ev_patterns = _EVIDENCE_EXPLICIT_PATTERNS.get(slot, ())
            if any(re.search(pat, combined_evidence, flags=re.IGNORECASE) for pat in ev_patterns):
                slot_states[slot] = "explicitly_stated"
                supported.append(slot)
            else:
                slot_states[slot] = "not_mentioned_in_source"
                missing.append(slot)

        missing_labels = [_SLOT_LABELS_AR[s] for s in missing]
        missing_notice = self._build_missing_notice_ar(supported, missing)
        return EvidenceCoverageReport(
            requested_slots=requested,
            slot_states=slot_states,
            supported_slots=supported,
            missing_slots=missing,
            missing_labels_ar=missing_labels,
            missing_notice_ar=missing_notice,
        )

    @staticmethod
    def has_unsupported_free_claim(answer_text: str, evidence_chunks: list[dict]) -> bool:
        """Return True if the answer claims a service is free/zero-fee without evidence."""
        if not _UNSUPPORTED_FREE_CLAIM_RE.search(answer_text or ""):
            return False
        combined_evidence = " ".join(
            str(chunk.get("chunk_text") or "") + " " + str(chunk.get("fees_text") or "")
            for chunk in evidence_chunks
        )
        return not bool(_UNSUPPORTED_FREE_CLAIM_RE.search(combined_evidence))

    @staticmethod
    def _build_missing_notice_ar(
        supported_slots: list[str],
        missing_slots: list[str],
    ) -> str | None:
        if not missing_slots:
            return None
        missing_phrase = " و".join(_SLOT_LABELS_AR[s] for s in missing_slots)
        if supported_slots:
            supported_phrase = " و".join(_SLOT_LABELS_AR[s] for s in supported_slots)
            return (
                f"تنبيه حول المعلومات غير المتوفرة في المصدر: "
                f"المصدر الرسمي الذي تمت مراجعته يوضح {supported_phrase}، "
                f"لكنه لا يحدد {missing_phrase}. "
                f"لذلك لا يمكنني تأكيد {missing_phrase} من المعلومات المتاحة."
            )
        return (
            f"تنبيه حول المعلومات غير المتوفرة في المصدر: "
            f"المصدر الرسمي الذي تمت مراجعته لا يحدد {missing_phrase}. "
            f"لذلك لا يمكنني تأكيد {missing_phrase} من المعلومات المتاحة."
        )


evidence_coverage_analyzer = EvidenceCoverageAnalyzer()
