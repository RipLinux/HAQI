"""
HAQI | حقي — المساعد الذكي للخدمات والحقوق العامة
FastAPI Backend Application, Database Integration, Evidence Validation & Evaluation API
Lead Developer: Maha — Backend, Database & Evaluation
"""


from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Query, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database import SessionOwnershipError, StaleSourceReviewError, db_manager
from app.db.session import engine, get_db_session
from app.evaluation.evaluator import evaluator
from app.schemas import (
    AuthorityMetadataSchema,
    ChatRequest,
    ChatResponse,
    ContradictionResolveRequest,
    CreateAuthorityRequest,
    CreateDocumentRequest,
    DocumentMetadataSchema,
    EligibilityCheckRequest,
    EligibilityCheckResponse,
    EvaluationMetricsSummary,
    FeedbackRequest,
    SourceCitation,
    SourceReviewRequest,
    StandaloneValidationRequest,
)
from app.source_provenance import SourceVerificationStatus
from app.modules.ingestion.ingestor import ingest_registered_source
from app.modules.ingestion.secure_fetcher import SourceFetchError
from app.modules.rag.llm import (
    LLMProviderError,
    create_llm_provider,
    sanitize_base_url,
)
from app.services.evidence_validator import evidence_validator
from app.services.nlp_integration import nlp_service, normalize_arabic_text
from app.services.rag_service import rag_service
from app.services.retrieval_integration import retrieval_service
from app.security.anonymous import (
    AnonymousPrincipal,
    clear_identity_cookie,
    get_anonymous_identity,
    get_existing_anonymous_identity,
    issue_anonymous_identity,
    require_same_origin,
    revoke_anonymous_identity,
    rotate_anonymous_identity,
    set_rotated_identity_cookie,
)

from app.security.auth import (
    AuthenticatedPrincipal,
    require_admin_principal,
    require_reviewer_principal,
)
from app.security.middleware import (
    SecurityHeadersMiddleware,
    SlidingWindowRateLimitMiddleware,
)

settings = get_settings()

# Server-side RBAC dependencies (Entra ID OIDC JWT or local dev ADMIN_API_KEY)
require_admin = require_admin_principal
require_reviewer = require_reviewer_principal


@asynccontextmanager
async def lifespan(_app: FastAPI):
    db_manager.check_ready()
    db_manager.seed_initial_data()
    yield
    engine.dispose()


app = FastAPI(
    title="Haqi Egypt Service Guide - Backend API",
    description=(
        "حقي (HAQI) — المساعد الذكي للخدمات والحقوق العامة. "
        "FastAPI Backend, PostgreSQL Metadata Registry, Hybrid RAG Integration, "
        "Evidence Validation, Safe Abstention & Benchmark Evaluation."
    ),
    version=settings.app_version,
    lifespan=lifespan,
)

app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(SlidingWindowRateLimitMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization", "X-Admin-Key", "Accept"],
)


# ============================================================================
# 1. Health & System Status Endpoints
# ============================================================================
@app.get("/", tags=["Health & System Status"])
def read_root():
    """Root health-check endpoint preserving backward compatibility with initial contract."""
    return {
        "status": "online",
        "developer": "Maha",
        "project": "HAQI | حقي — المساعد الذكي للخدمات والحقوق العامة",
        "version": settings.app_version,
        "database_engine": db_manager.engine_type,
    }


@app.get("/api/v1/health", tags=["Health & System Status"])
def health_check(db_session: Session = Depends(get_db_session)):
    db_manager.check_ready()
    docs = db_manager.list_documents(db_session=db_session, exclude_rejected=True)
    chunks = db_manager.get_all_chunks_with_docs(
        db_session=db_session, exclude_rejected=True
    )
    return {
        "status": "healthy",
        "developer": "Maha",
        "database_engine": db_manager.engine_type,
        "official_documents_count": len(docs),
        "indexed_chunks_count": len(chunks),
        "modules": {
            "arabic_nlp": "active",
            "hybrid_retrieval": "active",
            "evidence_validation": "active",
            "safe_abstention": "active",
            "evaluation_engine": "active",
        },
    }


@app.get("/api/v1/ready", tags=["Health & System Status"])
def readiness_check():
    db_manager.check_ready()
    return {"status": "ready", "database_engine": db_manager.engine_type}


# ============================================================================
# 2. Core Citizen Chat & Multi-Turn RAG Endpoint (Slide 7, 10, 12, 16)
# ============================================================================
@app.post("/api/v1/chat", response_model=ChatResponse, tags=["Citizen Chat & RAG"])
def process_chat_query(
    request: ChatRequest,
    response: Response,
    _: None = Depends(require_same_origin),
    principal: AnonymousPrincipal | None = Depends(get_existing_anonymous_identity),
    db_session: Session = Depends(get_db_session),
):
    """
    Executes the full 9-step citizen user journey:
    Arabic NLP & Dialect Mapping -> Clarification Check -> Hybrid Retrieval & Reranking ->
    Evidence Validation & Safe Abstention -> Structured Grounded Answer with Official Citations.
    """
    if not request.question or not request.question.strip():
        raise HTTPException(status_code=400, detail="Invalid question: السؤال فارغ")

    if principal is None:
        if request.session_id:
            raise HTTPException(status_code=404, detail="Conversation not found")
        principal = issue_anonymous_identity(response, db_session)

    try:
        return rag_service.process_citizen_query(
            request,
            owner_id=principal.user_id,
            db_session=db_session,
        )
    except SessionOwnershipError as exc:
        raise HTTPException(status_code=404, detail="Conversation not found") from exc


@app.post("/api/v1/chat/stream", tags=["Citizen Chat & RAG"])
def process_chat_query_stream(
    request: ChatRequest,
    response: Response,
    _: None = Depends(require_same_origin),
    principal: AnonymousPrincipal | None = Depends(get_existing_anonymous_identity),
    db_session: Session = Depends(get_db_session),
):
    """Stream validated citizen chat response via Server-Sent Events (SSE)."""
    if not request.question or not request.question.strip():
        raise HTTPException(status_code=400, detail="Invalid question: السؤال فارغ")

    if principal is None:
        if request.session_id:
            raise HTTPException(status_code=404, detail="Conversation not found")
        principal = issue_anonymous_identity(response, db_session)

    try:
        result = rag_service.process_citizen_query(
            request,
            owner_id=principal.user_id,
            db_session=db_session,
        )
    except SessionOwnershipError as exc:
        raise HTTPException(status_code=404, detail="Conversation not found") from exc

    def _event_stream():
        import json as _json

        yield f"event: meta\ndata: {_json.dumps({'decision_type': result.decision_type, 'session_id': result.session_id, 'citations': [c.model_dump() for c in result.citations]}, ensure_ascii=False, default=str)}\n\n"
        text = result.answer or ""
        chunk_size = 48
        for idx in range(0, len(text), chunk_size):
            yield f"event: delta\ndata: {_json.dumps({'text': text[idx:idx + chunk_size]}, ensure_ascii=False)}\n\n"
        yield f"event: done\ndata: {_json.dumps(result.model_dump(), ensure_ascii=False, default=str)}\n\n"

    return StreamingResponse(_event_stream(), media_type="text/event-stream")


# ============================================================================
# 3. User & Session Management Endpoints (Slide 19: Privacy & Data Minimization)
# ============================================================================
@app.post("/api/v1/sessions", tags=["Users & Sessions"])
def create_session(
    _: None = Depends(require_same_origin),
    principal: AnonymousPrincipal = Depends(get_anonymous_identity),
    db_session: Session = Depends(get_db_session),
):
    session = db_manager.get_or_create_session(
        user_id=principal.user_id,
        db_session=db_session,
    )
    return {"status": "success", "session": session}


@app.get("/api/v1/sessions/{session_id}", tags=["Users & Sessions"])
def get_session_details(
    session_id: str,
    principal: AnonymousPrincipal | None = Depends(get_existing_anonymous_identity),
    db_session: Session = Depends(get_db_session),
):
    if principal is None:
        raise HTTPException(status_code=404, detail="Session not found")
    history = db_manager.get_session_history(
        session_id,
        owner_id=principal.user_id,
        db_session=db_session,
    )
    if not history:
        raise HTTPException(status_code=404, detail="Session not found")
    return {"status": "success", "session": history}


@app.delete("/api/v1/sessions/{session_id}", tags=["Users & Sessions"])
def delete_user_session(
    session_id: str,
    _: None = Depends(require_same_origin),
    principal: AnonymousPrincipal | None = Depends(get_existing_anonymous_identity),
    db_session: Session = Depends(get_db_session),
):
    """Deletes session history in compliance with Data Minimization & Privacy (Slide 19)."""
    if principal is None:
        raise HTTPException(status_code=404, detail="Session not found")
    deleted = db_manager.delete_session(
        session_id,
        owner_id=principal.user_id,
        db_session=db_session,
    )
    if not deleted:
        raise HTTPException(status_code=404, detail="Session not found")
    return {
        "status": "deleted",
        "session_id": session_id,
        "message": "تم حذف الجلسة وبيانات المحادثة بنجاح التزاماً بضوابط الخصوصية وتقليل البيانات.",
    }


@app.post("/api/v1/identity/rotate", tags=["Users & Sessions"])
def rotate_identity(
    response: Response,
    _: None = Depends(require_same_origin),
    principal: AnonymousPrincipal | None = Depends(get_existing_anonymous_identity),
    db_session: Session = Depends(get_db_session),
):
    if principal is None:
        raise HTTPException(status_code=401, detail="Anonymous identity required")
    token, expires_at = rotate_anonymous_identity(principal, db_session)
    set_rotated_identity_cookie(response, token, expires_at)
    return {"status": "rotated"}


@app.post("/api/v1/identity/logout", tags=["Users & Sessions"])
def logout_identity(
    response: Response,
    _: None = Depends(require_same_origin),
    principal: AnonymousPrincipal | None = Depends(get_existing_anonymous_identity),
    db_session: Session = Depends(get_db_session),
):
    if principal is not None:
        revoke_anonymous_identity(principal, db_session)
    clear_identity_cookie(response)
    return {"status": "logged_out"}


# ============================================================================
# 4. Government Services Navigator & Eligibility Checker (Slide 8 & 20)
# ============================================================================
@app.get("/api/v1/services", tags=["Government Services Explorer"])
def list_government_services(
    category: str | None = Query(default=None, description="تصفية حسب فئة الخدمة"),
    db_session: Session = Depends(get_db_session),
):
    """Lists all structured government procedures for the Frontend Procedure Navigator."""
    chunks = db_manager.get_all_chunks_with_docs(
        service_category=category,
        db_session=db_session,
        exclude_rejected=True,
    )
    return {
        "status": "success",
        "count": len(chunks),
        "services": [
            {
                "chunk_id": c["chunk_id"],
                "service_slug": c["service_slug"],
                "service_name_ar": c["service_name_ar"],
                "sub_type": c["sub_type"],
                "service_category": c["service_category"],
                "authority": c["authority"],
                "steps": c["steps"],
                "required_documents": c["required_documents"],
                "eligibility_criteria": c["eligibility_criteria"],
                "fees_text": c["fees_text"],
                "processing_time": c["processing_time"],
                "source_url": c["original_url"],
                "last_updated": c["last_updated"],
                "verification_date": c["verification_date"],
                "reviewed_at": c["reviewed_at"],
                "verification_status": c["verification_status"],
                "is_official_verified": c["is_official_verified"],
                "review_evidence_url": c["review_evidence_url"],
            }
            for c in chunks
        ],
    }


@app.get("/api/v1/services/{service_slug}", tags=["Government Services Explorer"])
def get_service_procedure(
    service_slug: str,
    sub_type: str | None = Query(default=None, description="first_time | renewal | replacement | general"),
    db_session: Session = Depends(get_db_session),
):
    matches = db_manager.get_service_by_slug(
        service_slug=service_slug,
        sub_type=sub_type,
        db_session=db_session,
        exclude_rejected=True,
    )
    if not matches:
        raise HTTPException(status_code=404, detail=f"Service '{service_slug}' not found")
    return {"status": "success", "service_slug": service_slug, "procedures": matches}


@app.post(
    "/api/v1/services/{service_slug}/check-eligibility",
    response_model=EligibilityCheckResponse,
    tags=["Government Services Explorer"],
)
def check_service_eligibility_and_documents(
    service_slug: str,
    request: EligibilityCheckRequest,
    db_session: Session = Depends(get_db_session),
):
    """Interactive Eligibility & Missing Documents Checker (Slide 8 Item 7)."""
    matches = db_manager.get_service_by_slug(
        service_slug=service_slug,
        sub_type=request.sub_type,
        db_session=db_session,
    )
    if not matches:
        raise HTTPException(status_code=404, detail=f"Service '{service_slug}' not found")

    target = matches[0]
    req_docs: list[str] = target["required_documents"]
    user_docs_norm = [normalize_arabic_text(d) for d in request.available_documents]

    required_norm = {normalize_arabic_text(doc) for doc in req_docs}
    free_text_docs = [doc for doc in user_docs_norm if doc not in required_norm]
    matched_docs: list[str] = []
    missing_docs: list[str] = []
    for req_doc in req_docs:
        req_norm = normalize_arabic_text(req_doc)
        req_tokens = [t for t in req_norm.split() if len(t) > 2]
        is_present = req_norm in user_docs_norm or any(
            any(tok in u_doc for tok in req_tokens[:3]) for u_doc in free_text_docs
        )
        if is_present:
            matched_docs.append(req_doc)
        else:
            missing_docs.append(req_doc)

    is_eligible = True
    eligibility_notes = list(target["eligibility_criteria"])
    if request.age is not None:
        if service_slug == "national-id" and request.age < 15:
            is_eligible = False
            eligibility_notes.append(
                f"تنبيه أهلية: السن المدخل ({request.age} سنة) أقل من السن القانوني لاستخراج بطاقة الرقم القومي (15 عاماً)."
            )
        elif service_slug == "notary-power-of-attorney" and request.age < 21:
            is_eligible = False
            eligibility_notes.append(
                f"تنبيه أهلية: السن المدخل ({request.age} سنة) أقل من سن الرشد القانوني لتحرير توكيل (21 عاماً)."
            )

    readiness = round((len(matched_docs) / max(len(req_docs), 1)) * 100.0, 1)

    return EligibilityCheckResponse(
        service_slug=service_slug,
        service_name_ar=target["service_name_ar"],
        sub_type=target["sub_type"],
        is_eligible=is_eligible,
        eligibility_notes=eligibility_notes,
        required_documents=req_docs,
        matched_documents=matched_docs,
        missing_documents=missing_docs,
        readiness_percentage=readiness,
        official_reference=SourceCitation(
            doc_code=target["doc_code"],
            title=target["doc_title"],
            authority=target["authority"],
            original_url=target["original_url"],
            last_updated=target["last_updated"],
            verification_date=target["verification_date"],
            reviewed_at=target.get("reviewed_at"),
            verification_status=target.get(
                "verification_status", SourceVerificationStatus.PENDING_REVIEW
            ),
            reviewer_id=target.get("reviewer_id"),
            review_evidence_url=target.get("review_evidence_url"),
            version=target["version"],
            relevance_score=1.0,
        ),
    )


# ============================================================================
# 5. Official Documents & Metadata Registry Endpoints (Slide 13)
# ============================================================================
@app.get(
    "/api/v1/admin/llm/status",
    tags=["Admin LLM Configuration"],
    dependencies=[Depends(require_admin)],
)
def get_admin_llm_status():
    """Return sanitized LLM configuration metadata without ever exposing secrets."""
    current = get_settings()
    if current.llm_mode == "local":
        provider_id = "ollama"
        privacy_note = "Local mode: inference stays on the configured Ollama host; no automatic external fallback."
    elif current.llm_mode == "api":
        provider_id = "openai_compatible"
        privacy_note = "External API mode explicitly enabled: user question and retrieved evidence chunks are sent to the configured API endpoint."
    elif current.llm_provider != "disabled":
        provider_id = current.llm_provider
        privacy_note = "Legacy provider mode configured via HAQI_LLM_PROVIDER."
    else:
        provider_id = "disabled"
        privacy_note = "LLM disabled: deterministic retrieval and safe-abstention mode only."

    return {
        "mode": current.llm_mode,
        "provider_id": provider_id,
        "model_id": current.llm_model_id,
        "base_url": sanitize_base_url(current.llm_base_url),
        "timeout_seconds": current.llm_timeout_seconds,
        "max_output_tokens": current.llm_max_output_tokens,
        "context_length": current.llm_context_length,
        "api_key_configured": bool(current.llm_api_key and current.llm_api_key.strip()),
        "embedding_model_id": current.embedding_model_id,
        "privacy_note": privacy_note,
    }


@app.post(
    "/api/v1/admin/llm/test-connection",
    tags=["Admin LLM Configuration"],
    dependencies=[Depends(require_admin)],
)
def test_admin_llm_connection():
    """Test connectivity and model availability for the currently configured LLM provider."""
    current = get_settings()
    try:
        provider = create_llm_provider()
    except LLMProviderError as exc:
        return {
            "mode": current.llm_mode,
            "reachable": False,
            "model_available": None,
            "available_models_count": 0,
            "latency_ms": None,
            "error_code": exc.error_code,
            "message": str(exc),
        }

    if provider is None:
        return {
            "mode": current.llm_mode,
            "reachable": False,
            "model_available": None,
            "available_models_count": 0,
            "latency_ms": None,
            "error_code": "disabled",
            "message": "LLM generation is currently disabled (LLM_MODE=disabled).",
        }

    health_fn = getattr(provider, "health_check", None)
    if not callable(health_fn):
        return {
            "mode": current.llm_mode,
            "reachable": True,
            "model_available": None,
            "available_models_count": 0,
            "latency_ms": None,
            "error_code": None,
            "message": f"Provider '{provider.provider_id}' is configured (no /models probe supported).",
        }

    status = health_fn(timeout_seconds=min(float(current.llm_timeout_seconds), 10.0))
    return {
        "mode": current.llm_mode,
        "reachable": status.reachable,
        "model_available": status.model_available,
        "available_models_count": status.available_models_count,
        "latency_ms": status.latency_ms,
        "error_code": status.error_code,
        "message": status.message,
    }


@app.get(
    "/api/v1/authorities",
    response_model=list[AuthorityMetadataSchema],
    tags=["Knowledge Base & Metadata Registry"],
)
def list_government_authorities(db_session: Session = Depends(get_db_session)):
    return db_manager.list_authorities(db_session=db_session)


@app.post(
    "/api/v1/authorities",
    response_model=AuthorityMetadataSchema,
    tags=["Knowledge Base & Metadata Registry"],
    dependencies=[Depends(require_admin)],
)
def register_government_authority(
    authority: CreateAuthorityRequest,
    db_session: Session = Depends(get_db_session),
):
    try:
        return db_manager.register_authority(
            authority.model_dump(), db_session=db_session
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get(
    "/api/v1/documents",
    response_model=list[DocumentMetadataSchema],
    tags=["Knowledge Base & Metadata Registry"],
)
def list_official_documents(
    category: str | None = None,
    verified_only: bool = Query(
        default=False,
        description="Return only human-verified active official sources.",
    ),
    db_session: Session = Depends(get_db_session),
):
    """Returns active public source records, excluding rejected/superseded records."""
    return db_manager.list_documents(
        service_category=category,
        db_session=db_session,
        exclude_rejected=True,
        verified_only=verified_only,
    )


@app.get(
    "/api/v1/admin/documents",
    response_model=list[DocumentMetadataSchema],
    tags=["Knowledge Base & Metadata Registry"],
    dependencies=[Depends(require_reviewer)],
)
def list_all_documents_for_review(
    category: str | None = None,
    db_session: Session = Depends(get_db_session),
):
    """Admin/reviewer endpoint returning full catalog including archived/rejected audit records."""
    return db_manager.list_documents(
        service_category=category,
        db_session=db_session,
        exclude_rejected=False,
    )


@app.post(
    "/api/v1/documents",
    response_model=DocumentMetadataSchema,
    tags=["Knowledge Base & Metadata Registry"],
    dependencies=[Depends(require_admin)],
)
def register_official_document(
    doc: CreateDocumentRequest,
    db_session: Session = Depends(get_db_session),
):
    """Registers or updates source metadata without granting verified status."""
    try:
        return db_manager.create_document(doc.model_dump(), db_session=db_session)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post(
    "/api/v1/documents/{doc_code}/ingest",
    tags=["Knowledge Base & Metadata Registry"],
    dependencies=[Depends(require_admin)],
)
def ingest_registered_official_document(doc_code: str):
    try:
        result = ingest_registered_source(db_manager, doc_code)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except SourceFetchError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {
        "doc_code": result.doc_code,
        "source_content_sha256": result.source_content_sha256,
        "raw_response_sha256": result.raw_response_sha256,
        "extracted_content_sha256": result.extracted_content_sha256,
        "chunk_ids": list(result.chunk_ids),
        "chunks_inserted": result.chunks_inserted,
        "embeddings_persisted": result.embeddings_persisted,
        "extraction_quality": result.extraction_quality,
    }


@app.get(
    "/api/v1/documents/{doc_code}/review-package",
    tags=["Knowledge Base & Metadata Registry"],
    dependencies=[Depends(require_reviewer)],
)
def get_document_review_package(
    doc_code: str,
    db_session: Session = Depends(get_db_session),
):
    """Returns full review metadata, current chunks, and review history for a reviewer."""
    package = db_manager.get_document_review_package(doc_code, db_session=db_session)
    if package is None:
        raise HTTPException(status_code=404, detail="Source document not found")
    return package


@app.post(
    "/api/v1/documents/{doc_code}/reviews",
    response_model=DocumentMetadataSchema,
    tags=["Knowledge Base & Metadata Registry"],
)
def review_official_document(
    doc_code: str,
    request: SourceReviewRequest,
    principal: AuthenticatedPrincipal = Depends(require_reviewer),
    db_session: Session = Depends(get_db_session),
):
    """Records a human review decision and its evidence for the current source metadata."""
    if (
        request.verification_status == SourceVerificationStatus.VERIFIED
        and not request.review_evidence_url
    ):
        raise HTTPException(
            status_code=422,
            detail="review_evidence_url is required to verify a source",
        )
    effective_reviewer_id = (
        principal.subject
        if principal.auth_method == "oidc_jwt"
        else request.reviewer_id
    )
    if not effective_reviewer_id.strip() or not request.review_notes.strip():
        raise HTTPException(
            status_code=422,
            detail="reviewer_id and review_notes must not be blank",
        )

    try:
        reviewed_document = db_manager.record_source_review(
            doc_code=doc_code,
            verification_status=request.verification_status.value,
            reviewer_id=effective_reviewer_id,
            review_evidence_url=(
                str(request.review_evidence_url) if request.review_evidence_url else None
            ),
            review_notes=request.review_notes,
            db_session=db_session,
            expected_content_sha256=request.expected_content_sha256,
        )
    except StaleSourceReviewError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if reviewed_document is None:
        raise HTTPException(status_code=404, detail="Source document not found")
    return reviewed_document


# ============================================================================
# 6. Evidence Validation, Safe Abstention & Contradiction Review (Slide 12 & 19)
# ============================================================================
@app.post(
    "/api/v1/validate",
    tags=["Evidence Validation & Safety"],
    dependencies=[Depends(require_admin)],
)
def validate_evidence_endpoint(
    request: StandaloneValidationRequest,
    db_session: Session = Depends(get_db_session),
):
    """Standalone endpoint to test Evidence Validation & Safe Abstention on any query/answer pair."""
    nlp_res = nlp_service.analyze_query(request.question)
    if request.candidate_chunk_ids:
        all_chunks = db_manager.get_all_chunks_with_docs(db_session=db_session)
        selected = [
            c for c in all_chunks if c["chunk_id"] in request.candidate_chunk_ids
        ]
        chunks = retrieval_service.retrieve_and_rerank(
            nlp_result=nlp_res,
            custom_chunks=selected,
            top_k=len(selected) or 1,
            db_session=db_session,
        )
    else:
        chunks = retrieval_service.retrieve_and_rerank(
            nlp_result=nlp_res,
            top_k=3,
            db_session=db_session,
        )

    report = evidence_validator.validate_evidence(
        nlp_result=nlp_res,
        retrieved_chunks=chunks,
        proposed_answer=request.proposed_answer,
        db_session=db_session,
    )
    return {
        "status": "success",
        "nlp_analysis": nlp_res,
        "evidence_validation": report,
        "top_candidate_chunks": [
            {
                "chunk_id": c["chunk_id"],
                "doc_code": c["doc_code"],
                "service_name_ar": c["service_name_ar"],
                "rerank_score": c["rerank_score"],
            }
            for c in chunks
        ],
    }


@app.get(
    "/api/v1/contradictions",
    tags=["Evidence Validation & Safety"],
    dependencies=[Depends(require_admin)],
)
def list_contradictions(db_session: Session = Depends(get_db_session)):
    """Lists source contradictions flagged for human review (Slide 8 Item 10, Slide 12, Slide 19)."""
    flags = db_manager.list_contradiction_flags(db_session=db_session)
    return {"status": "success", "count": len(flags), "contradiction_flags": flags}


@app.post(
    "/api/v1/contradictions/{flag_id}/resolve",
    tags=["Evidence Validation & Safety"],
    dependencies=[Depends(require_admin)],
)
def resolve_contradiction(
    flag_id: int,
    request: ContradictionResolveRequest,
    db_session: Session = Depends(get_db_session),
):
    resolved = db_manager.resolve_contradiction_flag(
        flag_id=flag_id,
        resolution_notes=request.resolution_notes,
        preferred_doc_code=request.preferred_doc_code,
        db_session=db_session,
    )
    if not resolved:
        raise HTTPException(status_code=404, detail="Contradiction flag not found")
    return {"status": "resolved", "flag": resolved}


# ============================================================================
# 7. User Feedback & Benchmark Evaluation Endpoints (Slide 14 & 18)
# ============================================================================
@app.post("/api/v1/feedback", tags=["Evaluation & Monitoring"])
def submit_user_feedback(
    request: FeedbackRequest,
    _: None = Depends(require_same_origin),
    principal: AnonymousPrincipal | None = Depends(get_existing_anonymous_identity),
    db_session: Session = Depends(get_db_session),
):
    if principal is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    saved = db_manager.save_feedback(
        request.model_dump(),
        owner_id=principal.user_id,
        db_session=db_session,
    )
    if saved is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return {"status": "success", "feedback": saved}


@app.post(
    "/api/v1/evaluation/run",
    response_model=EvaluationMetricsSummary,
    tags=["Evaluation & Monitoring"],
    dependencies=[Depends(require_admin)],
)
def run_benchmark_evaluation(db_session: Session = Depends(get_db_session)):
    """Runs the HAQI Benchmark Dataset and computes Retrieval, Quality, Safety & Latency metrics."""
    return evaluator.run_benchmark(top_k=3, db_session=db_session)


@app.get(
    "/api/v1/evaluation/report",
    response_model=EvaluationMetricsSummary,
    tags=["Evaluation & Monitoring"],
    dependencies=[Depends(require_admin)],
)
def get_latest_evaluation_report(db_session: Session = Depends(get_db_session)):
    """Returns the most recent benchmark evaluation report (runs benchmark if none exists yet)."""
    latest = db_manager.get_latest_evaluation_run(db_session=db_session)
    if latest:
        return EvaluationMetricsSummary(**latest)
    return evaluator.run_benchmark(top_k=3, db_session=db_session)
