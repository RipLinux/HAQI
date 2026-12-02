from app.services.nlp_integration import nlp_service


def test_active_nlp_adapter_maps_dialect_query_and_subtype() -> None:
    result = nlp_service.analyze_query("ازاي اطلع بطاقه بدل فايد؟")

    assert result.extracted_intent == "national_id_application"
    assert result.sub_type == "replacement"
    assert not result.needs_clarification
    assert result.structured_search_query == (
        "ما إجراءات استخراج بدل فاقد بطاقة الرقم القومي؟"
    )


def test_active_nlp_adapter_uses_pipeline_query_rewriting() -> None:
    result = nlp_service.analyze_query(
        "عايز اقدم على تكافل وكرامه في اسيوط"
    )

    assert result.extracted_intent == "social_pension_support"
    assert not result.needs_clarification
    assert result.structured_search_query == (
        "ما إجراءات التقديم على تكافل وكرامة في أسيوط؟"
    )


def test_active_nlp_adapter_maps_insurance_period_query_variant() -> None:
    result = nlp_service.analyze_query(
        "أعرف مدد الاشتراك بالرقم القومي إزاي؟"
    )

    assert result.extracted_intent == "insurance_periods"
    assert not result.needs_clarification


def test_active_nlp_adapter_preserves_national_id_clarification_contract() -> None:
    result = nlp_service.analyze_query("بطاقة الرقم القومي")

    assert result.extracted_intent == "national_id_application"
    assert result.needs_clarification
    assert result.clarification_question
    assert len(result.clarification_options) == 3


def test_active_nlp_adapter_uses_previous_service_for_follow_up() -> None:
    result = nlp_service.analyze_query(
        "طب ايه المستندات المطلوبة؟",
        last_intent="national_id_application",
        last_sub_type="renewal",
    )

    assert result.extracted_intent == "national_id_application"
    assert result.sub_type == "renewal"
    assert result.entities["requested_aspect"] == "documents"
    assert result.entities["used_conversation_context"] == "yes"
    assert not result.needs_clarification


def test_active_nlp_adapter_keeps_legal_requests_on_abstention_path() -> None:
    result = nlp_service.analyze_query("عايز ارفع قضية ميراث شرعي")

    assert result.is_legal_opinion_request
    assert not result.needs_clarification
