"""Clarification detection for incomplete, ambiguous, or out-of-scope Arabic queries."""

from app.contracts.nlp import Entity


def check_clarification_needed(
    intent: str,
    entities: list[Entity],
    normalized_text: str,
) -> tuple[bool, str | None]:
    """Determine if the user query requires clarification before retrieval."""
    if intent == "legal_opinion_request":
        return (
            True,
            "نظام حقي يقدّم إرشادًا حول إجراءات ومستندات الخدمات الحكومية فقط ولا يقدّم فتاوى أو استشارات قانونية. "
            "هل تستفسر عن إجراء خدمة حكومية محددة؟",
        )

    if intent == "out_of_scope":
        return (
            True,
            "هذا السؤال خارج نطاق الخدمات الحكومية المصرية التي يغطيها نظام حقي. "
            "من فضلك حدد اسم الخدمة أو الوثيقة الحكومية التي تحتاج المساعدة بشأنها.",
        )

    words = normalized_text.replace("؟", "").split()
    if len(words) < 2:
        return (
            True,
            "من فضلك وضّح سؤالك أكثر؛ ما هي الخدمة أو الوثيقة الحكومية التي تستفسر عنها؟",
        )

    has_target_service = any(
        entity.label in ("government_service", "government_agency") for entity in entities
    )

    if not has_target_service:
        actions = [e.text for e in entities if e.label == "action_type"]
        if "تجديد" in actions:
            return (
                True,
                "ما هي الوثيقة أو الخدمة التي تريد تجديدها؟ "
                "(مثل: بطاقة الرقم القومي، جواز السفر، أو رخصة القيادة)",
            )
        if any(act in actions for act in ("استخراج", "بدل فاقد", "بدل تالف")):
            return (
                True,
                "ما هي الوثيقة التي تريد استخراجها؟ "
                "(مثل: بطاقة الرقم القومي، شهادة الميلاد، كعب العمل، أو صحيفة الحالة الجنائية)",
            )
        if intent == "required_documents":
            return (
                True,
                "ما هي الخدمة أو الوثيقة التي تسأل عن مستنداتها المطلوبة؟",
            )
        if intent == "fees_inquiry":
            return (
                True,
                "ما هي الخدمة أو الوثيقة التي تسأل عن رسومها؟",
            )
        return (
            True,
            "من فضلك حدد اسم الوثيقة أو الخدمة الحكومية التي تستفسر عنها "
            "(مثل: بطاقة الرقم القومي، كعب العمل، تكافل وكرامة، أو الرقم التأميني).",
        )

    return False, None
