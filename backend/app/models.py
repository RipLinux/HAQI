"""
PostgreSQL SQLAlchemy 2.0 ORM Models for HAQI (حقي).
Implements the 8-field Official Document Metadata Schema (Slide 13),
Service Chunks, Users, Multi-turn Chat Sessions, Messages,
Contradiction Flags (Human-in-the-Loop, Slide 12 & 19), User Feedback,
and Benchmark Evaluation Runs (Slide 18).
"""

from datetime import datetime, timezone


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


try:
    from sqlalchemy import (
        Boolean,
        CheckConstraint,
        Column,
        DateTime,
        Float,
        ForeignKey,
        Integer,
        Index,
        String,
        Text,
        UniqueConstraint,
    )
    from sqlalchemy.orm import declarative_base, relationship
    from pgvector.sqlalchemy import Vector

    SQLALCHEMY_AVAILABLE = True
    Base = declarative_base()

    class GovernmentAuthorityORM(Base):
        """Registered publishing authority and its approved host allowlist."""

        __tablename__ = "government_authorities"
        __table_args__ = (
            CheckConstraint("status IN ('active', 'inactive')", name="ck_authority_status"),
        )

        authority_id = Column(String(64), primary_key=True)
        name = Column(String(255), nullable=False)
        official_domains_json = Column(Text, nullable=False)
        official_portal_url = Column(String(1000), nullable=False)
        category = Column(String(100), nullable=False)
        verification_evidence_json = Column(Text, nullable=False)
        status = Column(String(16), nullable=False, default="inactive")
        created_at = Column(DateTime(timezone=True), nullable=False, default=_utcnow)

        documents = relationship("OfficialDocumentORM", back_populates="government_authority")

    class OfficialDocumentORM(Base):
        """Slide 13: Metadata Schema (حقول البيانات الوصفية الثمانية)."""

        __tablename__ = "official_documents"

        id = Column(Integer, primary_key=True, index=True)
        doc_code = Column(String(64), unique=True, nullable=False, index=True)
        authority_id = Column(
            String(64),
            ForeignKey("government_authorities.authority_id", ondelete="RESTRICT"),
            nullable=True,
            index=True,
        )
        authority_fingerprint = Column(String(64), nullable=True)
        title = Column(String(500), nullable=False)               # 1. عنوان الوثيقة
        authority = Column(String(255), nullable=False, index=True)  # 2. الجهة الحكومية
        original_url = Column(String(1000), nullable=False)       # 3. الرابط الأصلي
        document_type = Column(String(16), nullable=False, default="unknown")
        publication_date = Column(String(32), nullable=False)     # 4. تاريخ النشر
        last_updated = Column(String(32), nullable=False)         # 5. تاريخ التحديث
        service_category = Column(String(150), nullable=False, index=True)  # 6. فئة الخدمة
        verification_date = Column(String(32), nullable=False)    # 7. تاريخ التحقق
        version = Column(String(50), nullable=False, default="1.0")  # 8. إصدار الوثيقة
        discovered_at = Column(DateTime(timezone=True), nullable=False, default=_utcnow)
        content_sha256 = Column(String(64), nullable=True)
        raw_response_sha256 = Column(String(64), nullable=True)
        extracted_content_sha256 = Column(String(64), nullable=True)
        extraction_quality_json = Column(Text, nullable=False, default="{}")
        metadata_fingerprint = Column(String(64), nullable=False)
        is_official_verified = Column(Boolean, nullable=False, default=False)
        status = Column(String(50), nullable=False, default="active")
        created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

        chunks = relationship(
            "ServiceChunkORM", back_populates="document", cascade="all, delete-orphan"
        )
        source_reviews = relationship(
            "SourceReviewEventORM",
            back_populates="document",
            cascade="all, delete-orphan",
            order_by="SourceReviewEventORM.id",
        )
        content_versions = relationship(
            "DocumentContentVersionORM",
            back_populates="document",
            cascade="all, delete-orphan",
            order_by="DocumentContentVersionORM.id",
        )

        government_authority = relationship(
            "GovernmentAuthorityORM", back_populates="documents"
        )

    class DocumentContentVersionORM(Base):
        """Immutable content snapshots; only one snapshot is current per source."""

        __tablename__ = "document_content_versions"
        __table_args__ = (
            UniqueConstraint(
                "doc_code", "content_sha256", name="uq_doc_version_content_hash"
            ),
            Index("ix_doc_content_version_current", "doc_code", "is_current"),
        )

        id = Column(Integer, primary_key=True)
        doc_code = Column(
            String(64),
            ForeignKey("official_documents.doc_code", ondelete="CASCADE"),
            nullable=False,
        )
        version = Column(String(50), nullable=False)
        document_type = Column(String(16), nullable=False)
        source_url = Column(String(1000), nullable=False)
        content_sha256 = Column(String(64), nullable=False)
        raw_response_sha256 = Column(String(64), nullable=True)
        extracted_content_sha256 = Column(String(64), nullable=True)
        discovered_at = Column(DateTime(timezone=True), nullable=False)
        ingested_at = Column(DateTime(timezone=True), nullable=False, default=_utcnow)
        extraction_quality_json = Column(Text, nullable=False)
        is_current = Column(Boolean, nullable=False, default=True)

        document = relationship("OfficialDocumentORM", back_populates="content_versions")

    class SourceReviewEventORM(Base):
        """Append-only human source review and evidence history."""

        __tablename__ = "source_review_events"
        __table_args__ = (
            CheckConstraint(
                "verification_status IN "
                "('pending_review', 'verified', 'rejected', 'outdated')",
                name="ck_source_review_status",
            ),
        )

        id = Column(Integer, primary_key=True, index=True)
        doc_code = Column(
            String(64),
            ForeignKey("official_documents.doc_code", ondelete="CASCADE"),
            nullable=False,
            index=True,
        )
        verification_status = Column(String(32), nullable=False)
        reviewer_id = Column(String(255), nullable=True)
        review_evidence_url = Column(Text, nullable=True)
        review_notes = Column(Text, nullable=True)
        reviewed_source_fingerprint = Column(String(64), nullable=False)
        reviewed_content_sha256 = Column(String(64), nullable=True)
        reviewed_at = Column(
            DateTime(timezone=True),
            nullable=False,
            default=lambda: datetime.now(timezone.utc),
        )

        document = relationship("OfficialDocumentORM", back_populates="source_reviews")

    class ServiceChunkORM(Base):
        """Indexed official procedural chunks linked to an OfficialDocumentORM."""

        __tablename__ = "service_chunks"

        id = Column(Integer, primary_key=True, index=True)
        chunk_id = Column(String(64), unique=True, nullable=False, index=True)
        document_id = Column(
            Integer, ForeignKey("official_documents.id", ondelete="CASCADE"), nullable=False
        )
        service_slug = Column(String(100), nullable=False, index=True)
        service_name_ar = Column(String(255), nullable=False)
        sub_type = Column(String(100), default="general")
        intent_tag = Column(String(100), nullable=False, index=True)
        chunk_text = Column(Text, nullable=False)
        steps_json = Column(Text, nullable=False, default="[]")
        required_documents_json = Column(Text, nullable=False, default="[]")
        eligibility_criteria_json = Column(Text, nullable=False, default="[]")
        fees_text = Column(String(500), default="")
        processing_time = Column(String(255), default="")
        keywords_ar = Column(Text, default="")
        page_number = Column(Integer, nullable=True)
        source_content_sha256 = Column(String(64), nullable=True)
        created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

        document = relationship("OfficialDocumentORM", back_populates="chunks")

    class UserORM(Base):
        """User record following Data Minimization principles (Slide 19)."""

        __tablename__ = "users"

        user_id = Column(String(100), primary_key=True, index=True)
        role = Column(String(50), nullable=False, default="citizen")
        preferred_dialect = Column(String(50), nullable=False, default="ar-EG")
        created_at = Column(DateTime(timezone=True), default=_utcnow)
        last_active_at = Column(DateTime(timezone=True), default=_utcnow)

    class AnonymousIdentityORM(Base):
        """Hashed browser identity token; the raw cookie value is never persisted."""

        __tablename__ = "anonymous_identities"

        user_id = Column(
            String(100),
            ForeignKey("users.user_id", ondelete="CASCADE"),
            primary_key=True,
        )
        token_hash = Column(String(64), nullable=False, unique=True, index=True)
        issued_at = Column(DateTime(timezone=True), nullable=False)
        expires_at = Column(DateTime(timezone=True), nullable=False, index=True)
        last_seen_at = Column(DateTime(timezone=True), nullable=False)
        revoked_at = Column(DateTime(timezone=True), nullable=True)

        user = relationship("UserORM")

    class ChatSessionORM(Base):
        """Multi-turn conversation session supporting Clarification state (Slide 7 & 16)."""

        __tablename__ = "chat_sessions"
        __table_args__ = (Index("ix_chat_sessions_user_updated", "user_id", "updated_at"),)

        session_id = Column(String(100), primary_key=True, index=True)
        user_id = Column(
            String(100), ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False
        )
        pending_intent = Column(String(100), nullable=True)
        pending_service_slug = Column(String(100), nullable=True)
        last_intent = Column(String(100), nullable=True)
        last_sub_type = Column(String(100), nullable=True)
        awaiting_clarification = Column(Boolean, nullable=False, default=False)
        clarification_options_json = Column(Text, default="[]")
        is_active = Column(Boolean, nullable=False, default=True)
        created_at = Column(DateTime(timezone=True), default=_utcnow)
        updated_at = Column(DateTime(timezone=True), default=_utcnow)

    class ChatMessageORM(Base):
        """Individual turn message stored with grounding citations and latency."""

        __tablename__ = "chat_messages"

        id = Column(Integer, primary_key=True, index=True)
        session_id = Column(
            String(100),
            ForeignKey("chat_sessions.session_id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        )
        role = Column(String(30), nullable=False)
        message_text = Column(Text, nullable=False)
        detected_intent = Column(String(100), nullable=True)
        rewritten_query = Column(Text, nullable=True)
        decision_type = Column(String(50), nullable=True)
        confidence_score = Column(Float, default=0.0)
        citations_json = Column(Text, default="[]")
        generation_metadata_json = Column(Text, nullable=False, default="{}")
        retrieval_time_ms = Column(Float, default=0.0)
        total_latency_ms = Column(Float, default=0.0)
        created_at = Column(DateTime(timezone=True), default=_utcnow)

    class ContradictionFlagORM(Base):
        """Human-in-the-loop review queue for conflicting official sources (Slide 12 & 19)."""

        __tablename__ = "contradiction_flags"

        id = Column(Integer, primary_key=True, index=True)
        query_text = Column(Text, nullable=False)
        doc_code_a = Column(String(64), nullable=False)
        doc_code_b = Column(String(64), nullable=False)
        conflict_description = Column(Text, nullable=False)
        status = Column(String(50), nullable=False, default="pending_human_review")
        resolution_notes = Column(Text, nullable=True)
        created_at = Column(DateTime(timezone=True), default=_utcnow)
        resolved_at = Column(DateTime(timezone=True), nullable=True)

    class UserFeedbackORM(Base):
        """Citizen feedback on answer quality & citation helpfulness (Slide 14)."""

        __tablename__ = "user_feedback"

        id = Column(Integer, primary_key=True, index=True)
        session_id = Column(String(100), nullable=False, index=True)
        owner_user_id = Column(
            String(100), ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True
        )
        message_id = Column(Integer, nullable=True)
        rating = Column(Integer, nullable=False)
        is_helpful = Column(Boolean, nullable=False, default=True)
        comment = Column(Text, nullable=True)
        created_at = Column(DateTime(timezone=True), default=_utcnow)

    class DocumentEmbeddingORM(Base):
        """Versioned chunk embeddings with an intentionally unbounded pgvector dimension."""

        __tablename__ = "document_embeddings"
        __table_args__ = (
            UniqueConstraint("chunk_id", "embedding_model_id", name="uq_embedding_chunk_model"),
            Index("ix_document_embeddings_model", "embedding_model_id"),
        )

        id = Column(String(36), primary_key=True)
        chunk_id = Column(
            String(64),
            ForeignKey("service_chunks.chunk_id", ondelete="CASCADE"),
            nullable=False,
        )
        embedding_model_id = Column(String(255), nullable=False)
        dimensions = Column(Integer, nullable=False)
        embedding = Column(Vector(), nullable=False)
        created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    class EvaluationRunORM(Base):
        """Stores quantitative & qualitative benchmark evaluation runs (Slide 18)."""

        __tablename__ = "evaluation_runs"

        id = Column(Integer, primary_key=True, index=True)
        run_id = Column(String(64), unique=True, nullable=False, index=True)
        dataset_version = Column(String(50), nullable=False)
        total_cases = Column(Integer, nullable=False)
        recall_at_k = Column(Float, nullable=False)
        mrr = Column(Float, nullable=False)
        ndcg_at_k = Column(Float, nullable=False)
        faithfulness = Column(Float, nullable=False)
        answer_accuracy = Column(Float, nullable=False)
        citation_precision = Column(Float, nullable=False)
        abstention_quality = Column(Float, nullable=False)
        unsupported_claim_rate = Column(Float, nullable=False)
        avg_retrieval_time_ms = Column(Float, nullable=False)
        avg_response_latency_ms = Column(Float, nullable=False)
        detailed_results_json = Column(Text, nullable=False)
        created_at = Column(DateTime(timezone=True), default=_utcnow)

except ImportError:
    SQLALCHEMY_AVAILABLE = False
    Base = None
