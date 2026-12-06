
"""
End-to-End RAG Orchestrator & User Journey Service (Slide 7, 10, 16).
Coordinates:
Step 1: User Query
Step 2: Query Understanding
Step 3: Document Retrieval
Step 4: Context Selection & Reranking
Step 5: Evidence Validation & Safe Abstention
Step 6: Grounded Answer Generation
Step 7: Source Citation & Session Logging
"""

import logging
import time
from typing import Literal, Optional

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database import db_manager
from app.schemas import (
    ChatRequest,
    ChatResponse,
    EvidenceCoverageInfo,
    GenerationInfo,
    OfficialSearchInfo,
    SourceCitation,
    StructuredGuidance,
)
from app.services.evidence_validator import evidence_validator
from app.services.cache import public_answer_cache
from app.services.nlp_integration import nlp_service, normalize_arabic_text
from app.services.retrieval_integration import retrieval_service

# Modular RAG imports
from app.contracts.query import UserQuery
from app.modules.retrieval.legacy_adapter import LegacyRetrievalAdapter
from app.modules.rag.context_builder import ContextBuilder
from app.modules.rag.answer_generator import AnswerGenerator
from app.modules.rag.evidence_coverage import evidence_coverage_analyzer
from app.modules.rag.evidence_validator import (
    EvidenceValidator as ModularEvidenceValidator,
)
from app.modules.rag.llm import (
    GenerationIdentity,
    LLMProviderError,
    create_llm_provider,
)
from app.modules.search.service import OfficialGovernmentSearchService, OfficialSearchOutcome

logger = logging.getLogger(__name__)


class RAGOrchestratorService:
    """Orchestrates the RAG pipeline and citizen user journey."""

    def process_citizen_query(
        self,
        request: ChatRequest,
        owner_id: str | None = None,
        db_session: Session | None = None,
    ) -> ChatResponse:
        start_total = time.perf_counter()
        current_owner_id = owner_id or request.user_id

        # 1. User & Multi-turn Session Resolution
        session = db_manager.get_or_create_session(
            user_id=current_owner_id,
            session_id=request.session_id,
            db_session=db_session,
            allow_create_session_id=owner_id is None,
        )
        session_id = session["session_id"]

        # Log incoming citizen message
        db_manager.log_chat_message(
            session_id=session_id,
            role="user",
            message_text=request.question,
            owner_id=current_owner_id,
            db_session=db_session,
        )

        # 2. Arabic NLP & Query Understanding
        nlp_result = nlp_service.analyze_query(
            user_query=request.question,
            pending_intent=session.get("pending_intent"),
            awaiting_clarification=session.get("awaiting_clarification", False),
            last_intent=session.get("last_intent"),
            last_sub_type=session.get("last_sub_type"),
        )

        # 3 & 4. Hybrid Retrieval & Reranking
        t_ret_start = time.perf_counter()

        skip_retrieval = (
            nlp_result.needs_clarification
            or nlp_result.is_legal_opinion_request
            or nlp_result.is_out_of_scope
        )
        retrieved_chunks = (
            []
            if skip_retrieval
            else retrieval_service.retrieve_and_rerank(
                nlp_result=nlp_result,
                service_category_filter=request.service_category,
                top_k=3 if retrieval_service.retrieval_mode == "hybrid" else 5,
                db_session=db_session,
            )
        )
        retrieved_chunks = [
            chunk
            for chunk in retrieved_chunks
            if retrieval_service._is_verified_active_source(chunk)
        ]

        retrieval_time_ms = round(
            (time.perf_counter() - t_ret_start) * 1000.0,
            3,
        )

        # 5. Initial Evidence Validation & Safe Abstention
        validation_report = evidence_validator.validate_evidence(
            nlp_result=nlp_result,
            retrieved_chunks=retrieved_chunks,
            db_session=db_session,
        )
        official_search_outcome: OfficialSearchOutcome | None = None
        if (
            not skip_retrieval
            and (not retrieved_chunks or not validation_report.is_sufficient)
            and self._official_web_search_enabled()
        ):
            official_search_outcome = self._run_official_web_search(
                question=request.question,
                extracted_intent=nlp_result.extracted_intent,
            )
            if official_search_outcome.ingested_doc_codes:
                retrieved_chunks = retrieval_service.retrieve_and_rerank(
                    nlp_result=nlp_result,
                    service_category_filter=request.service_category,
                    top_k=3 if retrieval_service.retrieval_mode == "hybrid" else 5,
                    db_session=db_session,
                )
                retrieved_chunks = [
                    chunk
                    for chunk in retrieved_chunks
                    if retrieval_service._is_verified_active_source(chunk)
                ]
                validation_report = evidence_validator.validate_evidence(
                    nlp_result=nlp_result,
                    retrieved_chunks=retrieved_chunks,
                    db_session=db_session,
                )
        official_search_info = (
            OfficialSearchInfo(**official_search_outcome.to_public_dict())
            if official_search_outcome and official_search_outcome.search_performed
            else None
        )
        if not skip_retrieval and not retrieved_chunks:
            validation_report = validation_report.model_copy(
                update={
                    "is_sufficient": False,
                    "decision_path": "path_2_safe_abstention",
                    "source_identity_verified": False,
                    "relevance_passed": False,
                    "max_relevance_score": 0.0,
                    "grounding_score": 0.0,
                    "freshness_status": "not_applicable",
                    "abstention_reason": (
                        "امتناع آمن: لا تتوفر وثيقة رسمية موثقة للإجابة على هذا السؤال."
                    ),
                }
            )

        # Handle Path 2a: Clarification Needed
        if validation_report.decision_path == "path_2_clarification":
            db_manager.update_session_clarification(
                session_id=session_id,
                awaiting=nlp_result.extracted_intent == "national_id_application",
                pending_intent=nlp_result.extracted_intent if nlp_result.clarification_options else None,
                pending_service_slug="national-id" if nlp_result.clarification_options else None,
                options=nlp_result.clarification_options,
                owner_id=current_owner_id,
                db_session=db_session,
            )

            total_latency_ms = round(
                (time.perf_counter() - start_total) * 1000.0,
                3,
            )

            answer_text = (
                nlp_result.clarification_question
                or "يرجى توضيح نوع الإجراء المطلوب."
            )

            db_manager.log_chat_message(
                session_id=session_id,
                role="assistant",
                message_text=answer_text,
                detected_intent=nlp_result.extracted_intent,
                rewritten_query=nlp_result.structured_search_query,
                decision_type="clarification_needed",
                confidence_score=validation_report.max_relevance_score,
                citations=[],
                generation_metadata={"status": "not_attempted"},
                retrieval_time_ms=retrieval_time_ms,
                total_latency_ms=total_latency_ms,
                owner_id=current_owner_id,
                db_session=db_session,
            )

            return ChatResponse(
                status="success",
                session_id=session_id,
                user_id=current_owner_id,
                received_question=request.question,
                decision_type="clarification_needed",
                answer=answer_text,
                structured_guidance=None,
                clarification_question=nlp_result.clarification_question,
                clarification_options=nlp_result.clarification_options,
                sources=["قطاع الأحوال المدنية - وزارة الداخلية"] if nlp_result.clarification_options else [],
                citations=[],
                nlp_analysis=nlp_result,
                evidence_validation=validation_report,
                metrics={
                    "retrieval_time_ms": retrieval_time_ms,
                    "response_latency_ms": total_latency_ms,
                },
            )

        # Clear pending clarification state
        db_manager.update_session_clarification(
            session_id=session_id,
            awaiting=False,
            owner_id=current_owner_id,
            db_session=db_session,
        )

        # Handle Path 2b: Safe Abstention
        if not validation_report.is_sufficient:
            total_latency_ms = round(
                (time.perf_counter() - start_total) * 1000.0,
                3,
            )

            abstention_msg = (
                validation_report.abstention_reason
                or "امتناع آمن: لا تتوفر وثيقة رسمية موثقة للإجابة على هذا السؤال."
            )

            db_manager.log_chat_message(
                session_id=session_id,
                role="assistant",
                message_text=abstention_msg,
                detected_intent=nlp_result.extracted_intent,
                rewritten_query=nlp_result.structured_search_query,
                decision_type="safe_abstention",
                confidence_score=validation_report.max_relevance_score,
                citations=[],
                generation_metadata={"status": "not_attempted"},
                retrieval_time_ms=retrieval_time_ms,
                total_latency_ms=total_latency_ms,
                owner_id=current_owner_id,
                db_session=db_session,
            )

            abstention_coverage = evidence_coverage_analyzer.analyze(
                request.question, []
            )
            return ChatResponse(
                status="abstention",
                session_id=session_id,
                user_id=current_owner_id,
                received_question=request.question,
                decision_type="safe_abstention",
                answer=abstention_msg,
                structured_guidance=None,
                sources=[],
                citations=[],
                nlp_analysis=nlp_result,
                evidence_validation=validation_report,
                official_search=official_search_info,
                evidence_coverage=(
                    EvidenceCoverageInfo(**abstention_coverage.to_public_dict())
                    if abstention_coverage.requested_slots
                    else None
                ),
                metrics={
                    "retrieval_time_ms": retrieval_time_ms,
                    "response_latency_ms": total_latency_ms,
                },
            )

        # Handle Path 1: Verified Context
        primary_chunk = retrieved_chunks[0]
        reviewed_at = primary_chunk.get("reviewed_at")

        citations = [self._source_citation(primary_chunk)]

        ref_summary = (
            f"{primary_chunk['doc_title']} "
            f"({primary_chunk['original_url']}) — "
            f"آخر تحديث: {primary_chunk['last_updated'] or 'غير مذكور'} | "
            f"تاريخ مراجعة المصدر: {reviewed_at or 'غير مسجل'}"
        )

        structured_guidance = StructuredGuidance(
            specific_service=primary_chunk["service_name_ar"],
            procedural_steps=primary_chunk["steps"],
            required_documents=primary_chunk["required_documents"],
            responsible_authority=primary_chunk["authority"],
            fees_and_duration=(
                f"الرسوم: {primary_chunk['fees_text'] or 'غير مذكورة في المصدر'} | "
                f"المدة: {primary_chunk['processing_time'] or 'غير مذكورة في المصدر'}"
            ),
            reference_and_verification=ref_summary,
        )

        # Follow-up questions: return ONLY the requested aspect
        focus = (nlp_result.entities or {}).get("requested_aspect")

        structured_guidance = self._focus_guidance(
            structured_guidance,
            focus,
        )

        # 5b. Strict Evidence-Only Claim-Slot Coverage Analysis
        coverage_report = evidence_coverage_analyzer.analyze(
            request.question, retrieved_chunks
        )
        evidence_coverage_info = (
            EvidenceCoverageInfo(**coverage_report.to_public_dict())
            if coverage_report.requested_slots
            else None
        )

        # Deterministic fallback answer
        language = self._question_language(request.question)
        formatted_answer = (
            self._format_english_answer(structured_guidance)
            if language == "en"
            else self._format_arabic_answer(
                structured_guidance,
                focus,
                evidence_excerpt=primary_chunk.get("chunk_text"),
            )
        )

        # 6. Optional provider-backed generation over all verified retrieved evidence.
        llm_ms = 0.0
        cache_hit = False
        if coverage_report.missing_slots and not coverage_report.supported_slots:
            # Every explicitly requested fact (e.g., fees or income limit) is absent from
            # the reviewed official source: state this transparently without guessing.
            formatted_answer = (
                f"{coverage_report.missing_notice_ar}\n"
                f"• المرجع الرسمي الذي تمت مراجعته: {ref_summary}"
            )
            generation_info = GenerationInfo(status="not_attempted")
        else:
            cache_key = None
            settings = get_settings()
            if (
                settings.llm_mode in {"api", "local"}
                and getattr(self, "llm_provider", None) is None
                and not (nlp_result.entities or {}).get("used_conversation_context")
                and retrieved_chunks
            ):
                chunk_sig = ",".join(str(c.get("chunk_id"))[:12] for c in retrieved_chunks[:4])
                cache_key = f"{settings.llm_mode}:{settings.llm_model_id}:{language}:{normalize_arabic_text(request.question)}:{chunk_sig}"
            cached_gen = public_answer_cache.get(cache_key) if cache_key else None
            if cached_gen is not None:
                formatted_answer, citations, generation_info = cached_gen
                cache_hit = True
            else:
                t_llm = time.perf_counter()
                llm_answer, generated_citations, generation_info = self._generate_llm_answer(
                    question=request.question,
                    language=language,
                    retrieved_chunks=retrieved_chunks,
                )
                llm_ms = round((time.perf_counter() - t_llm) * 1000.0, 2)

                if llm_answer:
                    formatted_answer = llm_answer
                    citations = generated_citations
                    if cache_key and generation_info.status == "generated" and citations:
                        public_answer_cache.set(cache_key, (formatted_answer, citations, generation_info))

            if coverage_report.missing_notice_ar:
                if not any(
                    marker in formatted_answer
                    for marker in ("لا يحدد", "غير مذكورة في المصدر", "لا تتوفر")
                ):
                    formatted_answer = (
                        f"{formatted_answer}\n\n{coverage_report.missing_notice_ar}"
                    )

        total_latency_ms = round(
            (time.perf_counter() - start_total) * 1000.0,
            3,
        )

        # 7. Source Citation & Session Logging
        db_manager.log_chat_message(
            session_id=session_id,
            role="assistant",
            message_text=formatted_answer,
            detected_intent=nlp_result.extracted_intent,
            rewritten_query=nlp_result.structured_search_query,
            decision_type="answered",
            confidence_score=validation_report.max_relevance_score,
            citations=[citation.model_dump() for citation in citations],
            generation_metadata=generation_info.model_dump(),
            retrieval_time_ms=retrieval_time_ms,
            total_latency_ms=total_latency_ms,
            owner_id=current_owner_id,
            db_session=db_session,
        )

        # Remember answered service for follow-up questions
        if (
            nlp_result.extracted_intent
            and nlp_result.extracted_intent != "unknown"
        ):
            db_manager.set_session_context(
                session_id=session_id,
                intent=nlp_result.extracted_intent,
                sub_type=nlp_result.sub_type,
                owner_id=current_owner_id,
                db_session=db_session,
            )

        return ChatResponse(
            status="success",
            session_id=session_id,
            user_id=current_owner_id,
            received_question=request.question,
            decision_type="answered",
            focus=focus,
            answer=formatted_answer,
            structured_guidance=structured_guidance,
            sources=[
                f"{citation.authority} — {citation.title} ({citation.original_url})"
                for citation in citations
            ],
            citations=citations,
            nlp_analysis=nlp_result,
            evidence_validation=validation_report,
            generation=generation_info,
            official_search=official_search_info,
            evidence_coverage=evidence_coverage_info,
            metrics={
                "retrieval_time_ms": retrieval_time_ms,
                "llm_time_ms": llm_ms,
                "response_latency_ms": total_latency_ms,
                "cache_hit": cache_hit,
            },
        )

    def _generate_llm_answer(
        self,
        question: str,
        language: str,
        retrieved_chunks: list[dict],
    ) -> tuple[str | None, list[SourceCitation], GenerationInfo]:
        """Generate only from verified retrieval records and validate every citation."""
        try:
            provider = create_llm_provider()
        except LLMProviderError as exc:
            logger.warning(
                "LLM generation unavailable (error_code=%s)", exc.error_code
            )
            return None, [], GenerationInfo(
                status="failed", error_code=exc.error_code
            )

        if provider is None:
            return None, [], GenerationInfo(status="disabled")

        identity = GenerationIdentity(
            provider_id=str(getattr(provider, "provider_id", type(provider).__name__)),
            model_id=str(getattr(provider, "model_id", "unreported")),
            model_version=getattr(provider, "model_version", None),
        )
        try:
            primary_doc_code = retrieved_chunks[0].get("doc_code") if retrieved_chunks else None
            primary_authority = retrieved_chunks[0].get("authority") if retrieved_chunks else None
            trusted_chunks = [
                chunk
                for chunk in retrieved_chunks
                if retrieval_service._is_verified_active_source(chunk)
                and (
                    chunk.get("doc_code") == primary_doc_code
                    or (primary_authority and chunk.get("authority") == primary_authority)
                )
            ]
            context = ContextBuilder(max_chunks=4, max_context_chars=2400).build(
                LegacyRetrievalAdapter.convert_many(trusted_chunks)
            )
            if not context.chunks:
                return None, [], self._generation_info(identity, "rejected", "no_evidence")

            query = UserQuery(text=question, language=language)
            answer_text, generated_identity = AnswerGenerator(
                provider=provider
            ).generate_with_metadata(query=query, context=context)
            identity = generated_identity

            validation = ModularEvidenceValidator().validate(
                answer_text=answer_text, context=context
            )
            if (not validation.valid or validation.answer.abstained) and "[E" in answer_text:
                # One bounded citation-placement repair pass (never weakens EvidenceValidator).
                try:
                    repaired = provider.generate(
                        system_prompt=(
                            "أعد كتابة الإجابة التالية كما هي تماماً دون إضافة أي معلومة جديدة، "
                            "مع وضع الرمز [E1] قبل النقطة في نهاية كل جملة."
                        ),
                        user_prompt=answer_text,
                    )
                    repaired_val = ModularEvidenceValidator().validate(
                        answer_text=repaired, context=context
                    )
                    if repaired_val.valid and not repaired_val.answer.abstained:
                        validation = repaired_val
                except Exception:
                    pass

            if not validation.valid or validation.answer.abstained:
                logger.warning("LLM answer rejected (reason=invalid_citations)")
                return None, [], self._generation_info(
                    identity, "rejected", "invalid_citations"
                )

            records_by_id = {str(chunk["chunk_id"]): chunk for chunk in trusted_chunks}
            ordered_records = [
                records_by_id.get(str(chunk.metadata.get("legacy_chunk_id")))
                for chunk in context.chunks
            ]
            citations: list[SourceCitation] = []
            cited_records: list[dict] = []
            for citation in validation.answer.citations:
                if not citation.label or not citation.label.startswith("E"):
                    logger.warning("LLM answer rejected (reason=invalid_citations)")
                    return None, [], self._generation_info(
                        identity, "rejected", "invalid_citations"
                    )
                evidence_index = int(citation.label[1:]) - 1
                if not 0 <= evidence_index < len(ordered_records):
                    logger.warning("LLM answer rejected (reason=invalid_citations)")
                    return None, [], self._generation_info(
                        identity, "rejected", "invalid_citations"
                    )
                record = ordered_records[evidence_index]
                if (
                    record is None
                    or not retrieval_service._is_verified_active_source(record)
                    or citation.source_url != record.get("original_url")
                ):
                    logger.warning("LLM answer rejected (reason=invalid_citations)")
                    return None, [], self._generation_info(
                        identity, "rejected", "invalid_citations"
                    )
                cited_records.append(record)
                citations.append(
                    self._source_citation(record, evidence_id=citation.label)
                )

            if (
                not cited_records
                or evidence_coverage_analyzer.has_unsupported_free_claim(
                    validation.answer.text, cited_records
                )
                or not evidence_validator.validate_generated_answer(
                    top_chunk=cited_records[0],
                    proposed_answer=validation.answer.text,
                    evidence_chunks=cited_records,
                )
            ):
                logger.warning("LLM answer rejected (reason=unsupported_claims)")
                return None, [], self._generation_info(
                    identity, "rejected", "unsupported_claims"
                )

            return (
                validation.answer.text,
                citations,
                self._generation_info(identity, "generated"),
            )
        except LLMProviderError as exc:
            logger.warning(
                "LLM generation failed (error_code=%s)", exc.error_code
            )
            return None, [], self._generation_info(
                identity, "failed", exc.error_code
            )

    def _official_web_search_enabled(self) -> bool:
        try:
            return bool(get_settings().official_web_search_enabled)
        except Exception:
            return False

    def _run_official_web_search(
        self,
        *,
        question: str,
        extracted_intent: str | None,
    ) -> OfficialSearchOutcome:
        settings = get_settings()
        service = OfficialGovernmentSearchService.from_settings(
            database=db_manager,
            settings=settings,
        )
        embedding_provider = None
        if getattr(retrieval_service, "retrieval_mode", "bm25") == "hybrid":
            embedding_provider = getattr(retrieval_service, "_embedding_provider", None)
        return service.search_and_ingest(
            question=question,
            extracted_intent=extracted_intent,
            embedding_provider=embedding_provider,
            allow_provisional_review=True,
        )

    @staticmethod
    def _generation_info(
        identity: GenerationIdentity,
        status: Literal["not_attempted", "disabled", "generated", "rejected", "failed"],
        error_code: str | None = None,
    ) -> GenerationInfo:
        return GenerationInfo(
            status=status,
            provider_id=identity.provider_id,
            model_id=identity.model_id,
            model_version=identity.model_version,
            error_code=error_code,
        )

    @staticmethod
    def _source_citation(
        chunk: dict,
        evidence_id: str | None = None,
    ) -> SourceCitation:
        return SourceCitation(
            doc_code=chunk["doc_code"],
            title=chunk["doc_title"],
            authority=chunk["authority"],
            original_url=chunk["original_url"],
            last_updated=chunk.get("last_updated") or "",
            verification_date=None,
            reviewed_at=chunk.get("reviewed_at"),
            verification_status=chunk["verification_status"],
            reviewer_id=chunk.get("reviewer_id"),
            review_evidence_url=chunk.get("review_evidence_url"),
            version=chunk["version"],
            relevance_score=float(chunk.get("rerank_score") or 0.0),
            document_id=str(chunk["document_id"]),
            chunk_id=str(chunk["chunk_id"]),
            page_number=chunk.get("page_number"),
            supporting_passage=chunk["chunk_text"],
            evidence_id=evidence_id,
        )

    @staticmethod
    def _question_language(question: str) -> str:
        has_arabic = any("\u0600" <= character <= "\u06ff" for character in question)
        has_latin = any(character.isascii() and character.isalpha() for character in question)
        if has_arabic and has_latin:
            return "ar-en"
        return "ar" if has_arabic else "en"

    @staticmethod
    def _format_english_answer(guidance: StructuredGuidance) -> str:
        sections = [f"Service: {guidance.specific_service}"]
        if guidance.procedural_steps:
            steps = "\n".join(
                f"{index}. {step}"
                for index, step in enumerate(guidance.procedural_steps, start=1)
            )
            sections.append(f"Steps:\n{steps}")
        if guidance.required_documents:
            documents = "\n".join(f"- {item}" for item in guidance.required_documents)
            sections.append(f"Required documents:\n{documents}")
        sections.extend(
            [
                f"Responsible authority: {guidance.responsible_authority}",
                f"Fees and duration: {guidance.fees_and_duration or 'Not specified in the source.'}",
                f"Source: {guidance.reference_and_verification}",
            ]
        )
        return "\n".join(sections)

    _FOCUS_TITLES = {
        "documents": "قائمة المستندات المطلوبة",
        "steps": "الخطوات الإجرائية",
        "fees_duration": "الرسوم والمدة الزمنية",
        "authority": "الجهة المسؤولة",
    }

    def _focus_guidance(
        self,
        guidance: StructuredGuidance,
        focus: Optional[str],
    ) -> StructuredGuidance:
        """Blank sections the citizen did not ask about."""

        if focus not in self._FOCUS_TITLES:
            return guidance

        data = guidance.model_dump()

        if focus != "steps":
            data["procedural_steps"] = []

        if focus != "documents":
            data["required_documents"] = []

        if focus != "fees_duration":
            data["fees_and_duration"] = ""

        return StructuredGuidance(**data)

    def _format_arabic_answer(
        self,
        guidance: StructuredGuidance,
        focus: Optional[str] = None,
        evidence_excerpt: Optional[str] = None,
    ) -> str:

        if focus in self._FOCUS_TITLES:
            if focus == "steps":
                body = "\n".join(
                    f"  {i + 1}. {step}"
                    for i, step in enumerate(guidance.procedural_steps)
                )

            elif focus == "documents":
                body = "\n".join(
                    f"  - {document}"
                    for document in guidance.required_documents
                )

            elif focus == "fees_duration":
                body = f"  {guidance.fees_and_duration}"

            else:
                body = f"  {guidance.responsible_authority}"

            return (
                f"• الخدمة المحددة: {guidance.specific_service}\n"
                f"• {self._FOCUS_TITLES[focus]}:\n"
                f"{body}\n"
                f"• المرجع وحالة التحقق: "
                f"{guidance.reference_and_verification}\n"
                f"* {guidance.methodological_note}"
            )

        if not guidance.procedural_steps and not guidance.required_documents and evidence_excerpt:
            cleaned = (
                evidence_excerpt.replace("تجاوز إلى المحتوى الرئيسي", "")
                .replace("قنوات الخدمة و مراكز \"خدمات مصر\"", " — قنوات التقديم: مراكز خدمات مصر")
                .strip()
            )
            excerpt = cleaned[:650].rstrip() + ("..." if len(cleaned) > 650 else "")
            return (
                f"**الإجابة ({guidance.specific_service}):**\n"
                f"{excerpt}\n\n"
                f"**الجهة المسؤولة:** {guidance.responsible_authority}\n"
                f"**المصدر الرسمي:** {guidance.reference_and_verification}"
            )

        steps_str = "\n".join(
            f"  {i + 1}. {step}"
            for i, step in enumerate(guidance.procedural_steps)
        )

        docs_str = "\n".join(
            f"  - {document}"
            for document in guidance.required_documents
        ) or "  راجع المصدر الرسمي لمعرفة ما إذا كانت الخدمة تتطلب مستندات."

        return (
            f"• الخدمة المحددة: {guidance.specific_service}\n"
            f"• الخطوات الإجرائية:\n{steps_str}\n"
            f"• قائمة المستندات المطلوبة:\n{docs_str}\n"
            f"• الجهة المسؤولة: {guidance.responsible_authority}\n"
            f"• الرسوم والمدة الزمنية: {guidance.fees_and_duration}\n"
            f"• المرجع وحالة التحقق: "
            f"{guidance.reference_and_verification}\n"
            f"* {guidance.methodological_note}"
        )


rag_service = RAGOrchestratorService()
