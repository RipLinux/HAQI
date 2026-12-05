"""API contract (owner: Maha). Request/Response models used by FastAPI endpoints and the Frontend.
Moved from app/schemas.py; app/schemas.py now re-exports everything so old imports keep working."""

from typing import Any, Literal

from pydantic import BaseModel, Field, HttpUrl

from app.source_provenance import SourceVerificationStatus


class HaqiBaseModel(BaseModel):
    """Base schema providing unified `.model_dump()` across Pydantic v1 and v2."""

    def model_dump(self, *args, **kwargs) -> dict[str, Any]:
        if hasattr(super(), "model_dump"):
            return super().model_dump(*args, **kwargs)
        return self.dict(*args, **kwargs)


# ============================================================================
# 1. Source Registry & Verification Schemas (Slide 13)
# ============================================================================
class DocumentMetadataSchema(HaqiBaseModel):
    doc_code: str = Field(..., description="Unique document identifier code")
    authority_id: str | None = None
    authority_fingerprint: str | None = None
    title: str = Field(..., description="1. عنوان الوثيقة (Title)")
    authority: str = Field(..., description="2. الجهة الحكومية (Authority)")
    original_url: str = Field(..., description="3. الرابط الأصلي (Original URL)")
    document_type: Literal["pdf", "html", "unknown"] = "unknown"
    discovered_at: str | None = None
    content_sha256: str | None = None
    raw_response_sha256: str | None = None
    extracted_content_sha256: str | None = None
    extraction_quality: dict[str, Any] = Field(default_factory=dict)
    publication_date: str = Field(..., description="4. تاريخ النشر (Publication Date)")
    last_updated: str = Field(..., description="5. تاريخ التحديث (Last Updated)")
    service_category: str = Field(..., description="6. فئة الخدمة (Service Category)")
    verification_date: str | None = Field(
        default=None,
        description="Deprecated legacy field; always null. Use reviewed_at.",
    )
    version: str = Field(
        default="unreported", description="8. إصدار الوثيقة (Version)"
    )
    verification_status: SourceVerificationStatus = SourceVerificationStatus.PENDING_REVIEW
    is_official_verified: bool = False
    reviewed_at: str | None = None
    reviewer_id: str | None = None
    review_evidence_url: str | None = None
    review_notes: str | None = None
    reviewed_content_sha256: str | None = None
    status: str = Field(default="active")


class AuthorityMetadataSchema(HaqiBaseModel):
    authority_id: str
    name: str
    official_domains: list[str]
    official_portal_url: str
    category: str
    verification_evidence_urls: list[str]
    verification_fingerprint: str
    status: Literal["active", "inactive"]
    created_at: str | None = None


class CreateAuthorityRequest(HaqiBaseModel):
    authority_id: str = Field(..., min_length=1, max_length=64)
    name: str = Field(..., min_length=1, max_length=255)
    official_domains: list[str] = Field(..., min_length=1)
    official_portal_url: str = Field(..., min_length=1)
    category: str = Field(..., min_length=1, max_length=100)
    verification_evidence_urls: list[str] = Field(..., min_length=1)
    status: Literal["active", "inactive"] = "inactive"


class CreateDocumentRequest(HaqiBaseModel):
    doc_code: str = Field(..., min_length=1, max_length=64)
    authority_id: str | None = Field(default=None, max_length=64)
    title: str = Field(..., min_length=1)
    authority: str = Field(..., min_length=1)
    original_url: str = Field(..., min_length=1)
    document_type: Literal["pdf", "html", "unknown"] = "unknown"
    publication_date: str = ""
    last_updated: str = ""
    service_category: str = Field(..., min_length=1)
    version: str = "unreported"
    status: str = "active"


class SourceReviewRequest(HaqiBaseModel):
    verification_status: SourceVerificationStatus
    reviewer_id: str = Field(..., min_length=1, max_length=255)
    review_evidence_url: HttpUrl | None = None
    review_notes: str = Field(..., min_length=1)
    expected_content_sha256: str | None = Field(
        default=None,
        description="Optional content fingerprint observed by the reviewer; rejects stale reviews with HTTP 409.",
    )


# ============================================================================
# 2. Structured Answer & Citation Schemas (Slide 10, 12, 16)
# ============================================================================
class SourceCitation(HaqiBaseModel):
    doc_code: str
    title: str
    authority: str
    original_url: str
    last_updated: str
    verification_date: str | None = None
    reviewed_at: str | None = None
    verification_status: SourceVerificationStatus = SourceVerificationStatus.PENDING_REVIEW
    reviewer_id: str | None = None
    review_evidence_url: str | None = None
    version: str
    relevance_score: float = 0.0
    document_id: str | None = None
    chunk_id: str | None = None
    page_number: int | None = None
    supporting_passage: str | None = None
    evidence_id: str | None = None


class GenerationInfo(HaqiBaseModel):
    status: Literal[
        "not_attempted", "disabled", "generated", "rejected", "failed"
    ] = "not_attempted"
    provider_id: str | None = None
    model_id: str | None = None
    model_version: str | None = None
    error_code: str | None = None


class StructuredGuidance(HaqiBaseModel):
    """Matches Slide 16: إجابة حقي المهيكلة."""

    specific_service: str = Field(..., description="الخدمة المحددة")
    procedural_steps: list[str] = Field(
        default_factory=list, description="الخطوات الإجرائية"
    )
    required_documents: list[str] = Field(
        default_factory=list, description="قائمة المستندات"
    )
    responsible_authority: str = Field(..., description="الجهة المسؤولة")
    fees_and_duration: str | None = Field(
        default=None, description="الرسوم والمدة الزمنية"
    )
    reference_and_verification: str = Field(..., description="المرجع وحالة التحقق")
    methodological_note: str = Field(
        default="تنبيه منهجي: يجب دائماً التحقق من المتطلبات الدقيقة والرسوم مقابل أحدث المصادر الرسمية وقت طلب الخدمة.",
        description="Slide 6 & 19 methodological disclaimer",
    )


# ============================================================================
# 3. Chat & User Journey Schemas (Slide 7, 9, 10, 16)
# ============================================================================
class ChatRequest(HaqiBaseModel):
    question: str = Field(
        ..., description="سؤال المواطن باللغة العربية الفصحى أو العامية المصرية"
    )
    user_id: str = Field(
        default="guest_user",
        json_schema_extra={"deprecated": True},
        description="Legacy compatibility field; public API ownership comes from the HttpOnly cookie.",
    )
    session_id: str | None = Field(
        default=None,
        min_length=1,
        max_length=100,
        description="Conversation resource identifier; not an authentication credential.",
    )
    service_category: str | None = Field(
        default=None, description="تصفية اختيارية حسب فئة الخدمة"
    )


class NLPAnalysisResult(HaqiBaseModel):
    """Slide 9: وحدة فهم اللغة العربية واللهجة المصرية."""

    original_text: str
    normalized_text: str
    detected_dialect_terms: dict[str, str] = Field(default_factory=dict)
    extracted_intent: str
    extracted_intent_ar: str
    sub_type: str | None = None
    entities: dict[str, Any] = Field(default_factory=dict)
    structured_search_query: str
    needs_clarification: bool = False
    clarification_question: str | None = None
    clarification_options: list[str] = Field(default_factory=list)
    is_legal_opinion_request: bool = False
    is_out_of_scope: bool = False


class EvidenceValidationReport(HaqiBaseModel):
    """Slide 12: آلية ضمان الموثوقية والامتناع الآمن."""

    is_sufficient: bool
    decision_path: str = Field(
        ...,
        description="path_1_verified_context | path_2_clarification | path_2_safe_abstention",
    )
    source_identity_verified: bool
    relevance_passed: bool
    max_relevance_score: float
    grounding_score: float
    freshness_status: str
    contradiction_detected: bool = False
    contradiction_details: str | None = None
    abstention_reason: str | None = None


class OfficialSearchInfo(HaqiBaseModel):
    """Citizen-facing transparency metadata when official government web search runs."""

    search_performed: bool = False
    authorities_searched: list[str] = Field(default_factory=list)
    domains_searched: list[str] = Field(default_factory=list)
    candidate_urls_count: int = 0
    ingested_doc_codes: list[str] = Field(default_factory=list)
    searched_at: str | None = None


class EvidenceCoverageInfo(HaqiBaseModel):
    """Slot-level evidence coverage report for strict evidence-only answering."""

    requested_slots: list[str] = Field(default_factory=list)
    slot_states: dict[str, str] = Field(default_factory=dict)
    missing_requested_facts: list[str] = Field(default_factory=list)
    missing_notice_ar: str | None = None


class ChatResponse(HaqiBaseModel):
    status: str = "success"
    session_id: str
    user_id: str
    received_question: str
    decision_type: str = Field(
        ..., description="answered | clarification_needed | safe_abstention"
    )
    focus: str | None = Field(
        default=None,
        description="documents | steps | fees_duration | authority (follow-up focus), else null",
    )
    answer: str
    structured_guidance: StructuredGuidance | None = None
    clarification_question: str | None = None
    clarification_options: list[str] = Field(default_factory=list)
    sources: list[str] = Field(default_factory=list)
    citations: list[SourceCitation] = Field(default_factory=list)
    nlp_analysis: NLPAnalysisResult
    evidence_validation: EvidenceValidationReport
    metrics: dict[str, float] = Field(default_factory=dict)
    generation: GenerationInfo = Field(default_factory=GenerationInfo)
    official_search: OfficialSearchInfo | None = None
    evidence_coverage: EvidenceCoverageInfo | None = None


# ============================================================================
# 4. Eligibility & Missing Documents Checker (Slide 8 Item 7)
# ============================================================================
class EligibilityCheckRequest(HaqiBaseModel):
    sub_type: str = Field(
        default="general",
        description="نوع الإجراء الفرعي (first_time, renewal, replacement, general)",
    )
    age: int | None = Field(default=None, description="عمر المتقدم بالسنوات")
    available_documents: list[str] = Field(
        default_factory=list, description="قائمة المستندات المتوفرة لدى المواطن حالياً"
    )


class EligibilityCheckResponse(HaqiBaseModel):
    service_slug: str
    service_name_ar: str
    sub_type: str
    is_eligible: bool
    eligibility_notes: list[str]
    required_documents: list[str]
    matched_documents: list[str]
    missing_documents: list[str]
    readiness_percentage: float
    official_reference: SourceCitation


# ============================================================================
# 5. Standalone Evidence Validation Request (Slide 12)
# ============================================================================
class StandaloneValidationRequest(HaqiBaseModel):
    question: str
    candidate_chunk_ids: list[str] | None = None
    proposed_answer: str | None = None


# ============================================================================
# 6. Contradiction Resolution & User Feedback Schemas (Slide 14 & 19)
# ============================================================================
class ContradictionResolveRequest(HaqiBaseModel):
    resolution_notes: str
    preferred_doc_code: str


class FeedbackRequest(HaqiBaseModel):
    session_id: str
    message_id: int | None = None
    rating: int = Field(..., ge=1, le=5)
    is_helpful: bool = True
    comment: str | None = None


# ============================================================================
# 7. Benchmark Evaluation Report Schema (Slide 18)
# ============================================================================
class EvaluationMetricsSummary(HaqiBaseModel):
    run_id: str
    dataset_version: str
    total_cases: int
    # 1. كفاءة الاسترجاع (Retrieval Efficiency)
    recall_at_k: float
    mrr: float
    ndcg_at_k: float
    # 2. جودة الإجابة (Answer Quality)
    faithfulness: float
    answer_accuracy: float
    citation_precision: float
    # 3. الأمان والموثوقية (Safety & Reliability)
    abstention_quality: float
    unsupported_claim_rate: float
    # 4. الأداء الزمني (Temporal Performance)
    avg_retrieval_time_ms: float
    avg_response_latency_ms: float
    case_results: list[dict[str, Any]] = Field(default_factory=list)
