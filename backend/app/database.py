"""SQLAlchemy repositories for HAQI's canonical PostgreSQL/SQLite schema."""

import json
import math
import re
import uuid
from collections.abc import Generator, Sequence
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import delete, func, inspect, or_, select, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, contains_eager, joinedload, sessionmaker

from app.core.config import get_settings
from app.db.session import SessionFactory, create_database_engine
from app.models import (
    Base,
    ChatMessageORM,
    ChatSessionORM,
    ContradictionFlagORM,
    DocumentEmbeddingORM,
    EvaluationRunORM,
    DocumentContentVersionORM,
    GovernmentAuthorityORM,
    OfficialDocumentORM,
    ServiceChunkORM,
    SourceReviewEventORM,
    UserFeedbackORM,
    UserORM,
)
from app.seed_data import OFFICIAL_DOCUMENTS_SEED, SERVICE_CHUNKS_SEED
from app.source_provenance import (
    SourceVerificationStatus,
    authority_metadata_fingerprint,
    source_metadata_fingerprint,
)
from app.source_registry import normalize_official_domain, validate_official_url


class SessionOwnershipError(Exception):
    """Raised when a caller cannot access the addressed conversation."""


class StaleSourceReviewError(ValueError):
    """Raised when a review targets a content fingerprint that is no longer current."""


class DatabaseManager:
    """Persistence facade using SQLAlchemy sessions for every database operation."""

    def __init__(
        self,
        db_path: str | None = None,
        *,
        engine: Engine | None = None,
        session_factory: sessionmaker[Session] | None = None,
        initialize_schema: bool = False,
    ) -> None:
        if engine is not None:
            self.engine = engine
        elif db_path is not None:
            database_path = Path(db_path).resolve()
            database_path.parent.mkdir(parents=True, exist_ok=True)
            self.engine = create_database_engine(f"sqlite:///{database_path.as_posix()}")
        else:
            self.engine = create_database_engine(get_settings().database_url)

        self.session_factory = session_factory or sessionmaker(
            bind=self.engine, autoflush=False, expire_on_commit=False
        )
        self.engine_type = (
            "postgresql_sqlalchemy"
            if self.engine.dialect.name == "postgresql"
            else "sqlite_sqlalchemy"
        )
        if initialize_schema:
            Base.metadata.create_all(bind=self.engine)

    @contextmanager
    def _session_scope(
        self, db_session: Session | None = None
    ) -> Generator[Session, None, None]:
        if db_session is not None:
            yield db_session
            return

        session = self.session_factory()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def check_connection(self) -> None:
        with self.engine.connect() as connection:
            connection.execute(text("SELECT 1"))

    def check_ready(self) -> None:
        self.check_connection()
        required_tables = {
            "alembic_version",
            "official_documents",
            "government_authorities",
            "document_content_versions",
            "service_chunks",
            "source_review_events",
            "document_embeddings",
            "users",
            "anonymous_identities",
            "chat_sessions",
            "chat_messages",
            "user_feedback",
            "contradiction_flags",
            "evaluation_runs",
        }
        existing_tables = set(inspect(self.engine).get_table_names())
        missing_tables = sorted(required_tables - existing_tables)
        if missing_tables:
            raise RuntimeError(
                "Database schema is not migrated; missing tables: "
                + ", ".join(missing_tables)
            )
        alembic_config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
        expected_revisions = set(
            ScriptDirectory.from_config(alembic_config).get_heads()
        )
        with self.engine.connect() as connection:
            current_revisions = set(
                connection.execute(text("SELECT version_num FROM alembic_version"))
                .scalars()
                .all()
            )
        if current_revisions != expected_revisions:
            raise RuntimeError("Database migrations are not at the current Alembic head")

    def seed_initial_data(self, db_session: Session | None = None) -> None:
        """Insert development catalogue fixtures without replacing existing records."""
        with self._session_scope(db_session) as session:
            now = datetime.now(timezone.utc)
            documents: dict[str, OfficialDocumentORM] = {}
            for seed in OFFICIAL_DOCUMENTS_SEED:
                document = session.scalar(
                    select(OfficialDocumentORM).where(
                        OfficialDocumentORM.doc_code == seed["doc_code"]
                    )
                )
                if document is None:
                    document = OfficialDocumentORM(
                        doc_code=seed["doc_code"],
                        title=seed["title"],
                        authority=seed["authority"],
                        original_url=seed["original_url"],
                        publication_date=seed["publication_date"],
                        last_updated=seed["last_updated"],
                        service_category=seed["service_category"],
                        verification_date="",
                        version=seed["version"],
                        is_official_verified=False,
                        status=seed.get("status", "active"),
                        created_at=now,
                        metadata_fingerprint=source_metadata_fingerprint(seed),
                    )
                    session.add(document)
                    session.flush()
                else:
                    document.metadata_fingerprint = source_metadata_fingerprint(
                        self._document_fingerprint_data(document)
                    )
                documents[document.doc_code] = document

            for seed in SERVICE_CHUNKS_SEED:
                exists = session.scalar(
                    select(ServiceChunkORM.id).where(
                        ServiceChunkORM.chunk_id == seed["chunk_id"]
                    )
                )
                document = documents.get(seed["doc_code"])
                if exists is None and document is not None:
                    session.add(
                        ServiceChunkORM(
                            chunk_id=seed["chunk_id"],
                            document_id=document.id,
                            service_slug=seed["service_slug"],
                            service_name_ar=seed["service_name_ar"],
                            sub_type=seed["sub_type"],
                            intent_tag=seed["intent_tag"],
                            chunk_text=seed["chunk_text"],
                            steps_json=json.dumps(seed["steps"], ensure_ascii=False),
                            required_documents_json=json.dumps(
                                seed["required_documents"], ensure_ascii=False
                            ),
                            eligibility_criteria_json=json.dumps(
                                seed["eligibility_criteria"], ensure_ascii=False
                            ),
                            fees_text=seed["fees_text"],
                            processing_time=seed["processing_time"],
                            keywords_ar=seed["keywords_ar"],
                            created_at=now,
                        )
                    )

    @staticmethod
    def _apply_source_verification(row: dict[str, Any]) -> dict[str, Any]:
        review_status = row.pop("review_status", None)
        reviewed_fingerprint = row.pop("reviewed_source_fingerprint", None)
        reviewed_content_sha256 = row.get("reviewed_content_sha256")
        current_fingerprint = source_metadata_fingerprint(row)
        status = SourceVerificationStatus.PENDING_REVIEW.value

        if review_status and reviewed_fingerprint == current_fingerprint:
            status = review_status
        if (
            row.get("content_sha256") is not None
            and reviewed_content_sha256 != row.get("content_sha256")
        ):
            status = SourceVerificationStatus.PENDING_REVIEW.value

        has_review_evidence = bool(
            row.get("reviewer_id")
            and row.get("review_evidence_url")
            and row.get("review_notes")
            and row.get("reviewed_at")
        )
        if status == SourceVerificationStatus.VERIFIED.value and not has_review_evidence:
            status = SourceVerificationStatus.PENDING_REVIEW.value

        row["verification_status"] = status
        row["is_official_verified"] = status == SourceVerificationStatus.VERIFIED.value
        row["verification_date"] = None
        if isinstance(row.get("reviewed_at"), datetime):
            row["reviewed_at"] = row["reviewed_at"].isoformat()
        return row

    @staticmethod
    def _latest_reviews(
        session: Session, doc_codes: list[str]
    ) -> dict[str, SourceReviewEventORM]:
        if not doc_codes:
            return {}
        reviews = session.scalars(
            select(SourceReviewEventORM)
            .where(SourceReviewEventORM.doc_code.in_(doc_codes))
            .order_by(SourceReviewEventORM.id.asc())
        )
        return {review.doc_code: review for review in reviews}

    @staticmethod
    def _document_dict(
        document: OfficialDocumentORM, review: SourceReviewEventORM | None
    ) -> dict[str, Any]:
        row: dict[str, Any] = {
            "id": document.id,
            "doc_code": document.doc_code,
            "authority_id": document.authority_id,
            "authority_fingerprint": document.authority_fingerprint,
            "title": document.title,
            "authority": document.authority,
            "original_url": document.original_url,
            "document_type": document.document_type,
            "discovered_at": (
                document.discovered_at.isoformat()
                if document.discovered_at
                else None
            ),
            "content_sha256": document.content_sha256,
            "raw_response_sha256": document.raw_response_sha256,
            "extracted_content_sha256": document.extracted_content_sha256,
            "extraction_quality": json.loads(document.extraction_quality_json or "{}"),
            "publication_date": document.publication_date,
            "last_updated": document.last_updated,
            "service_category": document.service_category,
            "verification_date": document.verification_date,
            "version": document.version,
            "metadata_fingerprint": document.metadata_fingerprint,
            "is_official_verified": document.is_official_verified,
            "status": document.status,
            "created_at": document.created_at,
            "review_status": review.verification_status if review else None,
            "reviewer_id": review.reviewer_id if review else None,
            "review_evidence_url": review.review_evidence_url if review else None,
            "review_notes": review.review_notes if review else None,
            "reviewed_source_fingerprint": (
                review.reviewed_source_fingerprint if review else None
            ),
            "reviewed_content_sha256": (
                review.reviewed_content_sha256 if review else None
            ),
            "reviewed_at": review.reviewed_at if review else None,
        }
        return DatabaseManager._apply_source_verification(row)

    @staticmethod
    def _document_fingerprint_data(document: OfficialDocumentORM) -> dict[str, Any]:
        return {
            "doc_code": document.doc_code,
            "authority_id": document.authority_id,
            "authority_fingerprint": document.authority_fingerprint,
            "document_type": document.document_type,
            "title": document.title,
            "authority": document.authority,
            "original_url": document.original_url,
            "publication_date": document.publication_date,
            "last_updated": document.last_updated,
            "service_category": document.service_category,
            "version": document.version,
        }

    def list_documents(
        self,
        service_category: str | None = None,
        db_session: Session | None = None,
        *,
        exclude_rejected: bool = False,
        verified_only: bool = False,
    ) -> list[dict[str, Any]]:
        with self._session_scope(db_session) as session:
            statement = select(OfficialDocumentORM).order_by(OfficialDocumentORM.id.asc())
            if service_category:
                statement = statement.where(
                    OfficialDocumentORM.service_category == service_category
                )
            documents = list(session.scalars(statement))
            reviews = self._latest_reviews(session, [doc.doc_code for doc in documents])
            results = [
                self._document_dict(document, reviews.get(document.doc_code))
                for document in documents
            ]
            if verified_only:
                return [
                    doc for doc in results if doc.get("verification_status") == "verified"
                ]
            if exclude_rejected:
                return [
                    doc
                    for doc in results
                    if doc.get("verification_status")
                    not in {"rejected", "superseded", "invalid"}
                ]
            return results

    def create_document(
        self, doc_data: dict[str, Any], db_session: Session | None = None
    ) -> dict[str, Any]:
        document_type = doc_data.get("document_type", "unknown")
        if document_type not in {"pdf", "html", "unknown"}:
            raise ValueError("document_type must be pdf, html, or unknown")
        with self._session_scope(db_session) as session:
            document = session.scalar(
                select(OfficialDocumentORM).where(
                    OfficialDocumentORM.doc_code == doc_data["doc_code"]
                )
            )
            authority_id = doc_data.get(
                "authority_id", document.authority_id if document else None
            )
            if document is None:
                document = OfficialDocumentORM(
                    doc_code=doc_data["doc_code"],
                    authority_id=authority_id,
                    title=doc_data["title"],
                    authority=doc_data["authority"],
                    original_url=doc_data["original_url"],
                    document_type=document_type,
                    publication_date=doc_data.get("publication_date", ""),
                    last_updated=doc_data.get("last_updated", ""),
                    service_category=doc_data["service_category"],
                    verification_date="",
                    version=doc_data.get("version", "unreported"),
                    is_official_verified=False,
                    status=doc_data.get("status", "active"),
                    created_at=datetime.now(timezone.utc),
                )
                session.add(document)
            else:
                for field in (
                    "authority_id",
                    "title",
                    "authority",
                    "original_url",
                    "document_type",
                    "publication_date",
                    "last_updated",
                    "service_category",
                    "version",
                    "status",
                ):
                    if field in doc_data:
                        setattr(document, field, doc_data[field])
            authority = (
                session.get(GovernmentAuthorityORM, document.authority_id)
                if document.authority_id
                else None
            )
            if document.authority_id and authority is None:
                raise ValueError("authority_id does not identify a registered authority")
            if authority is not None:
                if document.authority != authority.name:
                    raise ValueError("Document authority must match its registered authority")
                validate_official_url(
                    document.original_url,
                    json.loads(authority.official_domains_json),
                )
                document.authority_fingerprint = authority_metadata_fingerprint(
                    self._authority_dict(authority)
                )
            else:
                document.authority_fingerprint = None
            document.metadata_fingerprint = source_metadata_fingerprint(
                self._document_fingerprint_data(document)
            )
            session.flush()
            return self._get_document_row(session, doc_data["doc_code"])

    def register_authority(
        self, authority_data: dict[str, Any], db_session: Session | None = None
    ) -> dict[str, Any]:
        authority_id = str(authority_data["authority_id"]).strip()
        name = str(authority_data["name"]).strip()
        category = str(authority_data["category"]).strip()
        if not authority_id or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}", authority_id):
            raise ValueError("authority_id must be a lowercase identifier")
        if not name or not category:
            raise ValueError("Authority name and category are required")
        domains = sorted(
            {normalize_official_domain(value) for value in authority_data["official_domains"]}
        )
        if not domains:
            raise ValueError("At least one official domain is required")
        validate_official_url(authority_data["official_portal_url"], domains)
        evidence_urls = list(authority_data["verification_evidence_urls"])
        if not evidence_urls:
            raise ValueError("Authority verification evidence is required")
        for evidence_url in evidence_urls:
            validate_official_url(evidence_url, domains)
        status = authority_data.get("status", "inactive")
        if status not in {"active", "inactive"}:
            raise ValueError("Authority status must be active or inactive")

        with self._session_scope(db_session) as session:
            authority = session.get(GovernmentAuthorityORM, authority_id)
            previous_fingerprint = (
                authority_metadata_fingerprint(self._authority_dict(authority))
                if authority is not None
                else None
            )
            if authority is None:
                authority = GovernmentAuthorityORM(authority_id=authority_id)
                session.add(authority)
            authority.name = name
            authority.official_domains_json = json.dumps(domains)
            authority.official_portal_url = authority_data["official_portal_url"]
            authority.category = category
            authority.verification_evidence_json = json.dumps(evidence_urls)
            authority.status = status
            fingerprint = authority_metadata_fingerprint(
                {
                    "authority_id": authority.authority_id,
                    "name": authority.name,
                    "official_domains": domains,
                    "official_portal_url": authority.official_portal_url,
                    "category": authority.category,
                    "verification_evidence_urls": evidence_urls,
                    "status": authority.status,
                }
            )
            documents = session.scalars(
                select(OfficialDocumentORM).where(
                    OfficialDocumentORM.authority_id == authority_id
                )
            )
            for document in documents:
                if (
                    previous_fingerprint != fingerprint
                    or document.authority_fingerprint != fingerprint
                ):
                    document.authority_fingerprint = fingerprint
                    document.metadata_fingerprint = source_metadata_fingerprint(
                        self._document_fingerprint_data(document)
                    )
            session.flush()
            return self._authority_dict(authority)

    @staticmethod
    def _authority_dict(authority: GovernmentAuthorityORM) -> dict[str, Any]:
        return {
            "authority_id": authority.authority_id,
            "name": authority.name,
            "official_domains": json.loads(authority.official_domains_json),
            "official_portal_url": authority.official_portal_url,
            "category": authority.category,
            "verification_evidence_urls": json.loads(
                authority.verification_evidence_json
            ),
            "status": authority.status,
            "verification_fingerprint": authority_metadata_fingerprint(
                {
                    "authority_id": authority.authority_id,
                    "name": authority.name,
                    "official_domains": json.loads(authority.official_domains_json),
                    "official_portal_url": authority.official_portal_url,
                    "category": authority.category,
                    "verification_evidence_urls": json.loads(
                        authority.verification_evidence_json
                    ),
                    "status": authority.status,
                }
            ),
            "created_at": (
                authority.created_at.isoformat() if authority.created_at else None
            ),
        }

    def list_authorities(
        self, db_session: Session | None = None
    ) -> list[dict[str, Any]]:
        with self._session_scope(db_session) as session:
            authorities = session.scalars(
                select(GovernmentAuthorityORM).order_by(
                    GovernmentAuthorityORM.authority_id
                )
            )
            return [self._authority_dict(authority) for authority in authorities]

    def get_registered_source_for_ingestion(
        self, doc_code: str, db_session: Session | None = None
    ) -> dict[str, Any]:
        with self._session_scope(db_session) as session:
            document = session.scalar(
                select(OfficialDocumentORM).where(
                    OfficialDocumentORM.doc_code == doc_code
                )
            )
            if document is None:
                raise LookupError(f"Unregistered source document: {doc_code}")
            authority = (
                session.get(GovernmentAuthorityORM, document.authority_id)
                if document.authority_id
                else None
            )
            if authority is None:
                raise ValueError("Document has no registered government authority")
            authority_data = self._authority_dict(authority)
            authority_fingerprint = authority_data["verification_fingerprint"]
            if document.authority_fingerprint != authority_fingerprint:
                raise ValueError(
                    "Document metadata is stale for the current authority registry"
                )
            return {
                "doc_code": document.doc_code,
                "title": document.title,
                "original_url": document.original_url,
                "version": document.version,
                "document_type": document.document_type,
                "document_status": document.status,
                "authority_id": authority.authority_id,
                "authority_status": authority.status,
                "authority_fingerprint": authority_fingerprint,
                "official_domains": json.loads(authority.official_domains_json),
            }

    def _get_document_row(
        self, session: Session, doc_code: str
    ) -> dict[str, Any] | None:
        document = session.scalar(
            select(OfficialDocumentORM).where(OfficialDocumentORM.doc_code == doc_code)
        )
        if document is None:
            return None
        review = session.scalar(
            select(SourceReviewEventORM)
            .where(SourceReviewEventORM.doc_code == doc_code)
            .order_by(SourceReviewEventORM.id.desc())
            .limit(1)
        )
        return self._document_dict(document, review)

    def get_document_review_package(
        self, doc_code: str, db_session: Session | None = None
    ) -> dict[str, Any] | None:
        with self._session_scope(db_session) as session:
            document = session.scalar(
                select(OfficialDocumentORM).where(
                    OfficialDocumentORM.doc_code == doc_code
                )
            )
            if document is None:
                return None
            reviews = list(
                session.scalars(
                    select(SourceReviewEventORM)
                    .where(SourceReviewEventORM.doc_code == doc_code)
                    .order_by(SourceReviewEventORM.id.desc())
                )
            )
            latest_review = reviews[0] if reviews else None
            doc_dict = self._document_dict(document, latest_review)

            chunk_stmt = (
                select(ServiceChunkORM)
                .where(ServiceChunkORM.document_id == document.id)
                .order_by(ServiceChunkORM.id.asc())
            )
            active_sha = document.extracted_content_sha256 or document.content_sha256
            if active_sha is not None:
                chunk_stmt = chunk_stmt.where(
                    ServiceChunkORM.source_content_sha256 == active_sha
                )
            chunks = [
                {
                    "chunk_id": chunk.chunk_id,
                    "page_number": chunk.page_number,
                    "chunk_text": chunk.chunk_text,
                    "source_content_sha256": chunk.source_content_sha256,
                }
                for chunk in session.scalars(chunk_stmt)
            ]
            history = [
                {
                    "id": rev.id,
                    "verification_status": rev.verification_status,
                    "reviewer_id": rev.reviewer_id,
                    "review_evidence_url": rev.review_evidence_url,
                    "review_notes": rev.review_notes,
                    "reviewed_content_sha256": rev.reviewed_content_sha256,
                    "reviewed_at": (
                        rev.reviewed_at.isoformat() if rev.reviewed_at else None
                    ),
                }
                for rev in reviews
            ]
            return {
                "document": doc_dict,
                "chunks": chunks,
                "review_history": history,
            }

    def record_source_review(
        self,
        doc_code: str,
        verification_status: str,
        reviewer_id: str | None,
        review_evidence_url: str | None,
        review_notes: str | None,
        db_session: Session | None = None,
        *,
        expected_content_sha256: str | None = None,
    ) -> dict[str, Any] | None:
        status = getattr(verification_status, "value", verification_status)
        allowed_statuses = {item.value for item in SourceVerificationStatus}
        if status not in allowed_statuses:
            raise ValueError(f"Unsupported source verification status: {status}")
        if not reviewer_id or not reviewer_id.strip():
            raise ValueError("A reviewer ID is required for a source review")
        if not review_notes or not review_notes.strip():
            raise ValueError("Review notes are required for a source review")
        if status == SourceVerificationStatus.VERIFIED.value:
            if not review_evidence_url:
                raise ValueError("Review evidence is required to verify a source")
            parsed_url = urlparse(review_evidence_url or "")
            if parsed_url.scheme not in {"http", "https"} or not parsed_url.netloc:
                raise ValueError("Review evidence URL must use HTTP or HTTPS")

        with self._session_scope(db_session) as session:
            document = session.scalar(
                select(OfficialDocumentORM).where(
                    OfficialDocumentORM.doc_code == doc_code
                )
            )
            if document is None:
                return None
            if expected_content_sha256 is not None:
                current_content_sha = (
                    document.extracted_content_sha256 or document.content_sha256
                )
                if current_content_sha != expected_content_sha256:
                    raise StaleSourceReviewError(
                        "Document content fingerprint changed since it was displayed; "
                        "reload the document before submitting a review."
                    )
            if status == SourceVerificationStatus.VERIFIED.value and document.authority_id:
                authority = session.get(
                    GovernmentAuthorityORM, document.authority_id
                )
                if authority is None or authority.status != "active":
                    raise ValueError(
                        "A document can be verified only while its authority is active"
                    )
                domains = json.loads(authority.official_domains_json)
                validate_official_url(document.original_url, domains)
                if review_evidence_url:
                    validate_official_url(review_evidence_url, domains)
            document_data = self._document_fingerprint_data(document)
            document.metadata_fingerprint = source_metadata_fingerprint(document_data)
            session.add(
                SourceReviewEventORM(
                    doc_code=doc_code,
                    verification_status=status,
                    reviewer_id=reviewer_id.strip(),
                    review_evidence_url=review_evidence_url,
                    review_notes=review_notes.strip(),
                    reviewed_source_fingerprint=source_metadata_fingerprint(document_data),
                    reviewed_content_sha256=document.content_sha256,
                    reviewed_at=datetime.now(timezone.utc),
                )
            )
            session.flush()
            return self._get_document_row(session, doc_code)

    @staticmethod
    def _infer_document_intent(title: str | None, chunk_text: str | None) -> str:
        """Infer a supported service intent prioritizing document title over body text."""
        from app.modules.nlp.normalizer import normalize_arabic_text
        from app.services.nlp_integration import SERVICE_ENTITY_TO_INTENT

        def _match_text(text_norm: str) -> str | None:
            if not text_norm:
                return None
            if any(
                normalize_arabic_text(term) in text_norm
                for term in ("الرقم التأميني", "رقم تأميني")
            ):
                if any(
                    normalize_arabic_text(action) in text_norm
                    for action in ("تسجيل رقم تأميني", "تسجيل الرقم التأميني", "لأول مرة", "لاول مرة")
                ):
                    return "insurance_number_registration"
                return "insurance_number_lookup"
            for service_phrase in sorted(SERVICE_ENTITY_TO_INTENT, key=len, reverse=True):
                if normalize_arabic_text(service_phrase) in text_norm:
                    return SERVICE_ENTITY_TO_INTENT[service_phrase]
            return None

        title_norm = normalize_arabic_text(title or "")
        title_match = _match_text(title_norm)
        if title_match:
            return title_match

        combined = normalize_arabic_text(f"{title or ''} {chunk_text or ''}")
        return _match_text(combined) or "source_document"

    @staticmethod
    def _chunk_document_dict(
        chunk: ServiceChunkORM,
        document: OfficialDocumentORM,
        review: SourceReviewEventORM | None,
    ) -> dict[str, Any]:
        from app.services.authority_routing import chunk_matches_intent_authority

        resolved_intent_tag = chunk.intent_tag
        if resolved_intent_tag == "source_document" or not chunk_matches_intent_authority(
            {
                "authority_id": document.authority_id,
                "authority": document.authority,
                "original_url": document.original_url,
                "doc_code": document.doc_code,
            },
            resolved_intent_tag,
        ):
            inferred = DatabaseManager._infer_document_intent(
                document.title, chunk.chunk_text
            )
            if inferred != "source_document":
                resolved_intent_tag = inferred
        item: dict[str, Any] = {
            "id": chunk.id,
            "chunk_id": chunk.chunk_id,
            "document_id": chunk.document_id,
            "service_slug": chunk.service_slug,
            "service_name_ar": chunk.service_name_ar,
            "sub_type": chunk.sub_type,
            "intent_tag": resolved_intent_tag,
            "chunk_text": chunk.chunk_text,
            "steps_json": chunk.steps_json,
            "required_documents_json": chunk.required_documents_json,
            "eligibility_criteria_json": chunk.eligibility_criteria_json,
            "fees_text": chunk.fees_text,
            "processing_time": chunk.processing_time,
            "keywords_ar": chunk.keywords_ar,
            "page_number": chunk.page_number,
            "source_content_sha256": chunk.source_content_sha256,
            "created_at": chunk.created_at,
            "doc_code": document.doc_code,
            "doc_title": document.title,
            "authority_id": document.authority_id,
            "authority_fingerprint": document.authority_fingerprint,
            "authority_status": (
                document.government_authority.status
                if document.government_authority
                else None
            ),
            "authority_name": (
                document.government_authority.name
                if document.government_authority
                else None
            ),
            "authority_official_domains": (
                json.loads(document.government_authority.official_domains_json)
                if document.government_authority
                else None
            ),
            "authority": document.authority,
            "original_url": document.original_url,
            "document_type": document.document_type,
            "content_sha256": document.content_sha256,
            "raw_response_sha256": document.raw_response_sha256,
            "extracted_content_sha256": document.extracted_content_sha256,
            "extraction_quality": json.loads(document.extraction_quality_json or "{}"),
            "discovered_at": document.discovered_at,
            "publication_date": document.publication_date,
            "last_updated": document.last_updated,
            "service_category": document.service_category,
            "verification_date": document.verification_date,
            "version": document.version,
            "metadata_fingerprint": document.metadata_fingerprint,
            "is_official_verified": document.is_official_verified,
            "doc_status": document.status,
            "review_status": review.verification_status if review else None,
            "reviewer_id": review.reviewer_id if review else None,
            "review_evidence_url": review.review_evidence_url if review else None,
            "review_notes": review.review_notes if review else None,
            "reviewed_source_fingerprint": (
                review.reviewed_source_fingerprint if review else None
            ),
            "reviewed_content_sha256": (
                review.reviewed_content_sha256 if review else None
            ),
            "reviewed_at": review.reviewed_at if review else None,
        }
        item["steps"] = json.loads(item["steps_json"] or "[]")
        item["required_documents"] = json.loads(item["required_documents_json"] or "[]")
        item["eligibility_criteria"] = json.loads(
            item["eligibility_criteria_json"] or "[]"
        )
        item = DatabaseManager._apply_source_verification(item)
        item["metadata_fingerprint"] = document.metadata_fingerprint
        item["reviewed_source_fingerprint"] = (
            review.reviewed_source_fingerprint if review else None
        )
        return item

    def get_all_chunks_with_docs(
        self,
        service_category: str | None = None,
        db_session: Session | None = None,
        *,
        exclude_rejected: bool = False,
        verified_only: bool = False,
    ) -> list[dict[str, Any]]:
        with self._session_scope(db_session) as session:
            statement = (
                select(ServiceChunkORM, OfficialDocumentORM)
                .options(joinedload(OfficialDocumentORM.government_authority))
                .join(
                    OfficialDocumentORM,
                    ServiceChunkORM.document_id == OfficialDocumentORM.id,
                )
                .order_by(ServiceChunkORM.id.asc())
            )
            if service_category:
                statement = statement.where(
                    OfficialDocumentORM.service_category == service_category
                )
            records = list(session.execute(statement))
            reviews = self._latest_reviews(
                session, list({document.doc_code for _, document in records})
            )
            rows: list[dict[str, Any]] = []
            for chunk, document in records:
                review = reviews.get(document.doc_code)
                row = self._chunk_document_dict(chunk, document, review)
                if verified_only and row.get("verification_status") != "verified":
                    continue
                if exclude_rejected and row.get("verification_status") in {
                    "rejected",
                    "superseded",
                    "invalid",
                }:
                    continue
                rows.append(row)
            return rows

    def search_semantic_chunks(
        self,
        vector: Sequence[float],
        embedding_model_id: str,
        dimensions: int,
        top_k: int = 10,
        similarity_threshold: float | None = None,
        db_session: Session | None = None,
    ) -> list[dict[str, Any]]:
        from app.modules.retrieval.vector_search.store import validate_vector

        if self.engine.dialect.name != "postgresql":
            raise RuntimeError("Semantic retrieval requires PostgreSQL with pgvector")
        if not embedding_model_id.strip():
            raise ValueError("embedding_model_id must not be empty")
        if isinstance(dimensions, bool) or not isinstance(dimensions, int) or dimensions < 1:
            raise ValueError("dimensions must be a positive integer")
        if not 1 <= top_k <= 100:
            raise ValueError("top_k must be between 1 and 100")
        if similarity_threshold is not None and (
            not math.isfinite(similarity_threshold)
            or not -1.0 <= similarity_threshold <= 1.0
        ):
            raise ValueError("similarity_threshold must be between -1 and 1")
        query_vector = validate_vector(vector, dimensions)

        latest_reviews = (
            select(
                SourceReviewEventORM.doc_code.label("doc_code"),
                func.max(SourceReviewEventORM.id).label("review_id"),
            )
            .group_by(SourceReviewEventORM.doc_code)
            .subquery()
        )
        distance = DocumentEmbeddingORM.embedding.cosine_distance(query_vector)
        statement = (
            select(
                ServiceChunkORM,
                OfficialDocumentORM,
                SourceReviewEventORM,
                distance.label("distance"),
            )
            .join(
                ServiceChunkORM,
                DocumentEmbeddingORM.chunk_id == ServiceChunkORM.chunk_id,
            )
            .join(
                OfficialDocumentORM,
                ServiceChunkORM.document_id == OfficialDocumentORM.id,
            )
            .outerjoin(
                GovernmentAuthorityORM,
                OfficialDocumentORM.authority_id
                == GovernmentAuthorityORM.authority_id,
            )
            .options(contains_eager(OfficialDocumentORM.government_authority))
            .join(
                latest_reviews,
                latest_reviews.c.doc_code == OfficialDocumentORM.doc_code,
            )
            .join(
                SourceReviewEventORM,
                (SourceReviewEventORM.doc_code == latest_reviews.c.doc_code)
                & (SourceReviewEventORM.id == latest_reviews.c.review_id),
            )
            .where(
                DocumentEmbeddingORM.embedding_model_id == embedding_model_id,
                DocumentEmbeddingORM.dimensions == dimensions,
                func.vector_dims(DocumentEmbeddingORM.embedding) == dimensions,
                OfficialDocumentORM.status == "active",
                or_(
                    OfficialDocumentORM.authority_id.is_(None),
                    GovernmentAuthorityORM.status == "active",
                ),
                OfficialDocumentORM.metadata_fingerprint
                == SourceReviewEventORM.reviewed_source_fingerprint,
                SourceReviewEventORM.verification_status
                == SourceVerificationStatus.VERIFIED.value,
                SourceReviewEventORM.reviewer_id.is_not(None),
                func.length(func.trim(SourceReviewEventORM.reviewer_id)) > 0,
                SourceReviewEventORM.review_evidence_url.is_not(None),
                func.length(func.trim(SourceReviewEventORM.review_evidence_url)) > 0,
                SourceReviewEventORM.review_notes.is_not(None),
                func.length(func.trim(SourceReviewEventORM.review_notes)) > 0,
                or_(
                    OfficialDocumentORM.content_sha256.is_(None),
                    ServiceChunkORM.source_content_sha256
                    == OfficialDocumentORM.content_sha256,
                ),
                or_(
                    OfficialDocumentORM.content_sha256.is_(None),
                    SourceReviewEventORM.reviewed_content_sha256
                    == OfficialDocumentORM.content_sha256,
                ),
            )
            .order_by(distance.asc(), ServiceChunkORM.chunk_id.asc())
            .limit(top_k)
        )
        if similarity_threshold is not None:
            statement = statement.where((1.0 - distance) >= similarity_threshold)

        with self._session_scope(db_session) as session:
            results: list[dict[str, Any]] = []
            for rank, (chunk, document, review, distance_value) in enumerate(
                session.execute(statement), start=1
            ):
                row = self._chunk_document_dict(chunk, document, review)
                similarity = 1.0 - float(distance_value)
                row["semantic_score"] = similarity
                row["rerank_score"] = similarity
                row["retrieval_rank"] = rank
                results.append(row)
            return results

    def persist_ingested_chunks(
        self,
        doc_code: str,
        source_url: str,
        source_content_sha256: str,
        chunks: list[dict[str, Any]],
        db_session: Session | None = None,
        *,
        document_type: str = "unknown",
        extraction_quality: dict[str, Any] | None = None,
        discovered_at: datetime | None = None,
        expected_authority_fingerprint: str | None = None,
        raw_response_sha256: str | None = None,
        extracted_content_sha256: str | None = None,
    ) -> int:
        if not re.fullmatch(r"[a-f0-9]{64}", source_content_sha256):
            raise ValueError("source_content_sha256 must be a SHA-256 hex digest")
        effective_raw_sha256 = raw_response_sha256 or source_content_sha256
        effective_extracted_sha256 = extracted_content_sha256 or source_content_sha256
        if not re.fullmatch(r"[a-f0-9]{64}", effective_raw_sha256):
            raise ValueError("raw_response_sha256 must be a SHA-256 hex digest")
        if not re.fullmatch(r"[a-f0-9]{64}", effective_extracted_sha256):
            raise ValueError("extracted_content_sha256 must be a SHA-256 hex digest")
        if document_type not in {"pdf", "html", "unknown"}:
            raise ValueError("document_type must be pdf, html, or unknown")
        quality = extraction_quality or {}
        quality_json = json.dumps(quality, ensure_ascii=False, sort_keys=True)

        with self._session_scope(db_session) as session:
            document = session.scalar(
                select(OfficialDocumentORM).where(
                    OfficialDocumentORM.doc_code == doc_code
                )
            )
            if document is None:
                raise LookupError(f"Unregistered source document: {doc_code}")
            if document.original_url != source_url:
                raise ValueError("Ingestion source URL must match the registered source")
            if expected_authority_fingerprint is not None:
                authority = (
                    session.get(GovernmentAuthorityORM, document.authority_id)
                    if document.authority_id
                    else None
                )
                if authority is None or authority.status != "active":
                    raise ValueError("The registered authority became inactive during ingestion")
                current_authority_fingerprint = authority_metadata_fingerprint(
                    self._authority_dict(authority)
                )
                if current_authority_fingerprint != expected_authority_fingerprint:
                    raise ValueError("The authority registry changed during ingestion")
                validate_official_url(
                    source_url, json.loads(authority.official_domains_json)
                )

            duplicate_conditions = [
                DocumentContentVersionORM.content_sha256 == effective_raw_sha256,
                DocumentContentVersionORM.raw_response_sha256 == effective_raw_sha256,
            ]
            if chunks:
                duplicate_conditions.append(
                    DocumentContentVersionORM.extracted_content_sha256
                    == effective_extracted_sha256
                )
            other_document = session.scalar(
                select(DocumentContentVersionORM.doc_code)
                .where(
                    or_(*duplicate_conditions),
                    DocumentContentVersionORM.doc_code != doc_code,
                )
                .limit(1)
            )
            if other_document is not None:
                raise ValueError(
                    "Exact duplicate content is already registered as "
                    f"{other_document}"
                )

            effective_document_type = (
                document_type
                if document_type != "unknown"
                else document.document_type
            )
            snapshot = session.scalar(
                select(DocumentContentVersionORM).where(
                    DocumentContentVersionORM.doc_code == doc_code,
                    DocumentContentVersionORM.content_sha256 == effective_raw_sha256,
                )
            )
            session.query(DocumentContentVersionORM).filter(
                DocumentContentVersionORM.doc_code == doc_code,
                DocumentContentVersionORM.is_current.is_(True),
            ).update({"is_current": False}, synchronize_session=False)
            if snapshot is None:
                snapshot = DocumentContentVersionORM(
                    doc_code=doc_code,
                    version=document.version,
                    document_type=effective_document_type,
                    source_url=source_url,
                    content_sha256=effective_raw_sha256,
                    raw_response_sha256=effective_raw_sha256,
                    extracted_content_sha256=effective_extracted_sha256,
                    discovered_at=discovered_at or datetime.now(timezone.utc),
                    extraction_quality_json=quality_json,
                    is_current=True,
                )
                session.add(snapshot)
            else:
                snapshot.is_current = True
                snapshot.raw_response_sha256 = effective_raw_sha256
                snapshot.extracted_content_sha256 = effective_extracted_sha256
                snapshot.extraction_quality_json = quality_json

            document.content_sha256 = effective_extracted_sha256
            document.raw_response_sha256 = effective_raw_sha256
            document.extracted_content_sha256 = effective_extracted_sha256
            document.document_type = effective_document_type
            document.extraction_quality_json = quality_json
            document.metadata_fingerprint = source_metadata_fingerprint(
                self._document_fingerprint_data(document)
            )

            inserted = 0
            service_slug = re.sub(r"[^a-z0-9-]", "-", doc_code.lower())[:100]
            for record in chunks:
                chunk_id = record["chunk_id"]
                chunk_text = record["chunk_text"]
                page_number = record["page_number"]
                if not re.fullmatch(r"[a-f0-9]{64}", chunk_id):
                    raise ValueError("chunk_id must be a SHA-256 hex digest")
                if not isinstance(chunk_text, str) or not chunk_text.strip():
                    raise ValueError("Ingested chunk text must not be empty")
                if page_number is not None and (
                    isinstance(page_number, bool)
                    or not isinstance(page_number, int)
                    or page_number < 1
                ):
                    raise ValueError("page_number must be a positive integer or None")

                existing = session.scalar(
                    select(ServiceChunkORM).where(
                        ServiceChunkORM.chunk_id == chunk_id
                    )
                )
                if existing is not None:
                    if (
                        existing.document_id != document.id
                        or existing.chunk_text != chunk_text
                        or existing.page_number != page_number
                        or existing.source_content_sha256 != effective_extracted_sha256
                    ):
                        raise ValueError("Chunk ID already exists with different content")
                    continue

                session.add(
                    ServiceChunkORM(
                        chunk_id=chunk_id,
                        document_id=document.id,
                        service_slug=service_slug or "source-document",
                        service_name_ar=document.title[:255],
                        sub_type="general",
                        intent_tag=self._infer_document_intent(
                            document.title, chunk_text
                        ),
                        chunk_text=chunk_text,
                        steps_json="[]",
                        required_documents_json="[]",
                        eligibility_criteria_json="[]",
                        fees_text="",
                        processing_time="",
                        keywords_ar="",
                        page_number=page_number,
                        source_content_sha256=effective_extracted_sha256,
                    )
                )
                inserted += 1

            session.flush()
            return inserted

    def persist_embeddings(
        self,
        embedding_model_id: str,
        dimensions: int,
        embeddings: list[dict[str, Any]],
        db_session: Session | None = None,
    ) -> int:
        from app.modules.retrieval.vector_search.store import validate_vector

        if not embedding_model_id.strip():
            raise ValueError("embedding_model_id must not be empty")
        if (
            isinstance(dimensions, bool)
            or not isinstance(dimensions, int)
            or dimensions < 1
        ):
            raise ValueError("dimensions must be a positive integer")

        validated = [
            (row["chunk_id"], validate_vector(row["embedding"], dimensions))
            for row in embeddings
        ]
        with self._session_scope(db_session) as session:
            existing_dimensions = session.scalar(
                select(DocumentEmbeddingORM.dimensions)
                .where(DocumentEmbeddingORM.embedding_model_id == embedding_model_id)
                .limit(1)
            )
            if existing_dimensions is not None and existing_dimensions != dimensions:
                raise ValueError(
                    "Embedding model identity is already stored with another dimension"
                )

            for chunk_id, vector in validated:
                chunk = session.scalar(
                    select(ServiceChunkORM).where(ServiceChunkORM.chunk_id == chunk_id)
                )
                if chunk is None:
                    raise LookupError(f"Cannot embed unknown chunk: {chunk_id}")

                embedding = session.scalar(
                    select(DocumentEmbeddingORM).where(
                        DocumentEmbeddingORM.chunk_id == chunk_id,
                        DocumentEmbeddingORM.embedding_model_id == embedding_model_id,
                    )
                )
                if embedding is None:
                    embedding = DocumentEmbeddingORM(
                        id=str(uuid.uuid4()),
                        chunk_id=chunk_id,
                        embedding_model_id=embedding_model_id,
                        dimensions=dimensions,
                        embedding=vector,
                    )
                    session.add(embedding)
                else:
                    embedding.dimensions = dimensions
                    embedding.embedding = vector

            session.flush()
            return len(validated)

    def get_service_by_slug(
        self,
        service_slug: str,
        sub_type: str | None = None,
        db_session: Session | None = None,
        *,
        exclude_rejected: bool = False,
    ) -> list[dict[str, Any]]:
        matches = [
            chunk
            for chunk in self.get_all_chunks_with_docs(
                db_session=db_session,
                exclude_rejected=exclude_rejected,
            )
            if chunk["service_slug"] == service_slug
        ]
        if sub_type and sub_type != "general":
            filtered = [chunk for chunk in matches if chunk["sub_type"] == sub_type]
            if filtered:
                return filtered
        return matches

    def ensure_user(
        self, user_id: str, db_session: Session | None = None
    ) -> dict[str, Any]:
        with self._session_scope(db_session) as session:
            now = datetime.now(timezone.utc)
            user = session.get(UserORM, user_id)
            if user is None:
                user = UserORM(
                    user_id=user_id,
                    role="citizen",
                    preferred_dialect="ar-EG",
                    created_at=now,
                    last_active_at=now,
                )
                session.add(user)
            else:
                user.last_active_at = now
            session.flush()
            return {
                "user_id": user.user_id,
                "role": user.role,
                "preferred_dialect": user.preferred_dialect,
                "created_at": user.created_at,
                "last_active_at": user.last_active_at,
            }

    @staticmethod
    def _session_dict(session: ChatSessionORM) -> dict[str, Any]:
        return {
            "session_id": session.session_id,
            "user_id": session.user_id,
            "pending_intent": session.pending_intent,
            "pending_service_slug": session.pending_service_slug,
            "last_intent": session.last_intent,
            "last_sub_type": session.last_sub_type,
            "awaiting_clarification": bool(session.awaiting_clarification),
            "clarification_options": json.loads(
                session.clarification_options_json or "[]"
            ),
            "is_active": bool(session.is_active),
            "created_at": session.created_at,
            "updated_at": session.updated_at,
        }

    def get_or_create_session(
        self,
        user_id: str,
        session_id: str | None = None,
        db_session: Session | None = None,
        allow_create_session_id: bool = False,
    ) -> dict[str, Any]:
        with self._session_scope(db_session) as session:
            self.ensure_user(user_id, session)
            if session_id:
                existing = session.get(ChatSessionORM, session_id)
                if existing is not None:
                    if existing.user_id != user_id or not existing.is_active:
                        raise SessionOwnershipError("Conversation not found")
                    return self._session_dict(existing)
                if not allow_create_session_id:
                    raise SessionOwnershipError("Conversation not found")
            now = datetime.now(timezone.utc)
            new_session_id = session_id or uuid.uuid4().hex
            conversation = ChatSessionORM(
                session_id=new_session_id,
                user_id=user_id,
                pending_intent=None,
                pending_service_slug=None,
                awaiting_clarification=False,
                clarification_options_json="[]",
                is_active=True,
                created_at=now,
                updated_at=now,
            )
            session.add(conversation)
            session.flush()
            return self._session_dict(conversation)

    def _owned_session(
        self, session: Session, session_id: str, owner_id: str | None
    ) -> ChatSessionORM:
        conversation = session.get(ChatSessionORM, session_id)
        if conversation is None or (
            owner_id is not None and conversation.user_id != owner_id
        ):
            raise SessionOwnershipError("Conversation not found")
        return conversation

    def update_session_clarification(
        self,
        session_id: str,
        awaiting: bool,
        pending_intent: str | None = None,
        pending_service_slug: str | None = None,
        options: list[str] | None = None,
        owner_id: str | None = None,
        db_session: Session | None = None,
    ) -> None:
        with self._session_scope(db_session) as session:
            conversation = self._owned_session(session, session_id, owner_id)
            conversation.awaiting_clarification = awaiting
            conversation.pending_intent = pending_intent
            conversation.pending_service_slug = pending_service_slug
            conversation.clarification_options_json = json.dumps(
                options or [], ensure_ascii=False
            )
            conversation.updated_at = datetime.now(timezone.utc)

    def set_session_context(
        self,
        session_id: str,
        intent: str | None,
        sub_type: str | None,
        owner_id: str | None = None,
        db_session: Session | None = None,
    ) -> None:
        with self._session_scope(db_session) as session:
            conversation = self._owned_session(session, session_id, owner_id)
            conversation.last_intent = intent
            conversation.last_sub_type = sub_type
            conversation.updated_at = datetime.now(timezone.utc)

    def log_chat_message(
        self,
        session_id: str,
        role: str,
        message_text: str,
        detected_intent: str | None = None,
        rewritten_query: str | None = None,
        decision_type: str | None = None,
        confidence_score: float = 0.0,
        citations: list[dict[str, Any]] | None = None,
        generation_metadata: dict[str, Any] | None = None,
        retrieval_time_ms: float = 0.0,
        total_latency_ms: float = 0.0,
        owner_id: str | None = None,
        db_session: Session | None = None,
    ) -> int:
        with self._session_scope(db_session) as session:
            conversation = self._owned_session(session, session_id, owner_id)
            message = ChatMessageORM(
                session_id=session_id,
                role=role,
                message_text=message_text,
                detected_intent=detected_intent,
                rewritten_query=rewritten_query,
                decision_type=decision_type,
                confidence_score=confidence_score,
                citations_json=json.dumps(citations or [], ensure_ascii=False),
                generation_metadata_json=json.dumps(
                    generation_metadata or {}, ensure_ascii=False
                ),
                retrieval_time_ms=retrieval_time_ms,
                total_latency_ms=total_latency_ms,
                created_at=datetime.now(timezone.utc),
            )
            session.add(message)
            conversation.updated_at = datetime.now(timezone.utc)
            session.flush()
            return message.id

    def get_session_history(
        self,
        session_id: str,
        owner_id: str | None = None,
        db_session: Session | None = None,
    ) -> dict[str, Any]:
        with self._session_scope(db_session) as session:
            try:
                conversation = self._owned_session(session, session_id, owner_id)
            except SessionOwnershipError:
                return {}
            result = self._session_dict(conversation)
            messages = session.scalars(
                select(ChatMessageORM)
                .where(ChatMessageORM.session_id == session_id)
                .order_by(ChatMessageORM.id.asc())
            )
            result["messages"] = [
                {
                    "id": message.id,
                    "session_id": message.session_id,
                    "role": message.role,
                    "message_text": message.message_text,
                    "detected_intent": message.detected_intent,
                    "rewritten_query": message.rewritten_query,
                    "decision_type": message.decision_type,
                    "confidence_score": message.confidence_score,
                    "citations": json.loads(message.citations_json or "[]"),
                    "generation": json.loads(
                        message.generation_metadata_json or "{}"
                    ),
                    "retrieval_time_ms": message.retrieval_time_ms,
                    "total_latency_ms": message.total_latency_ms,
                    "created_at": message.created_at,
                }
                for message in messages
            ]
            return result

    def delete_session(
        self,
        session_id: str,
        owner_id: str | None = None,
        db_session: Session | None = None,
    ) -> bool:
        with self._session_scope(db_session) as session:
            try:
                self._owned_session(session, session_id, owner_id)
            except SessionOwnershipError:
                return False
            session.execute(
                delete(UserFeedbackORM).where(UserFeedbackORM.session_id == session_id)
            )
            session.execute(
                delete(ChatMessageORM).where(ChatMessageORM.session_id == session_id)
            )
            session.execute(
                delete(ChatSessionORM).where(ChatSessionORM.session_id == session_id)
            )
            return True

    def create_contradiction_flag(
        self,
        query_text: str,
        doc_code_a: str,
        doc_code_b: str,
        conflict_description: str,
        db_session: Session | None = None,
    ) -> dict[str, Any]:
        with self._session_scope(db_session) as session:
            flag = ContradictionFlagORM(
                query_text=query_text,
                doc_code_a=doc_code_a,
                doc_code_b=doc_code_b,
                conflict_description=conflict_description,
                status="pending_human_review",
                created_at=datetime.now(timezone.utc),
            )
            session.add(flag)
            session.flush()
            return self._contradiction_dict(flag)

    @staticmethod
    def _contradiction_dict(flag: ContradictionFlagORM) -> dict[str, Any]:
        return {
            "id": flag.id,
            "query_text": flag.query_text,
            "doc_code_a": flag.doc_code_a,
            "doc_code_b": flag.doc_code_b,
            "conflict_description": flag.conflict_description,
            "status": flag.status,
            "resolution_notes": flag.resolution_notes,
            "created_at": flag.created_at,
            "resolved_at": flag.resolved_at,
        }

    def list_contradiction_flags(
        self, db_session: Session | None = None
    ) -> list[dict[str, Any]]:
        with self._session_scope(db_session) as session:
            flags = session.scalars(
                select(ContradictionFlagORM).order_by(ContradictionFlagORM.id.desc())
            )
            return [self._contradiction_dict(flag) for flag in flags]

    def resolve_contradiction_flag(
        self,
        flag_id: int,
        resolution_notes: str,
        preferred_doc_code: str,
        db_session: Session | None = None,
    ) -> dict[str, Any] | None:
        with self._session_scope(db_session) as session:
            flag = session.get(ContradictionFlagORM, flag_id)
            if flag is None:
                return None
            flag.status = "resolved_by_human"
            flag.resolution_notes = f"[Preferred: {preferred_doc_code}] {resolution_notes}"
            flag.resolved_at = datetime.now(timezone.utc)
            session.flush()
            return self._contradiction_dict(flag)

    def save_feedback(
        self,
        feedback: dict[str, Any],
        owner_id: str,
        db_session: Session | None = None,
    ) -> dict[str, Any] | None:
        with self._session_scope(db_session) as session:
            try:
                self._owned_session(session, feedback["session_id"], owner_id)
            except SessionOwnershipError:
                return None
            message_id = feedback.get("message_id")
            if message_id is not None:
                message = session.get(ChatMessageORM, message_id)
                if message is None or message.session_id != feedback["session_id"]:
                    return None
            row = UserFeedbackORM(
                session_id=feedback["session_id"],
                owner_user_id=owner_id,
                message_id=message_id,
                rating=feedback["rating"],
                is_helpful=feedback.get("is_helpful", True),
                comment=feedback.get("comment"),
                created_at=datetime.now(timezone.utc),
            )
            session.add(row)
            session.flush()
            return {
                "id": row.id,
                "session_id": row.session_id,
                "owner_user_id": row.owner_user_id,
                "message_id": row.message_id,
                "rating": row.rating,
                "is_helpful": bool(row.is_helpful),
                "comment": row.comment,
                "created_at": row.created_at,
            }

    def save_evaluation_run(
        self, summary: dict[str, Any], db_session: Session | None = None
    ) -> None:
        with self._session_scope(db_session) as session:
            run = session.scalar(
                select(EvaluationRunORM).where(
                    EvaluationRunORM.run_id == summary["run_id"]
                )
            )
            values = {
                "dataset_version": summary["dataset_version"],
                "total_cases": summary["total_cases"],
                "recall_at_k": summary["recall_at_k"],
                "mrr": summary["mrr"],
                "ndcg_at_k": summary["ndcg_at_k"],
                "faithfulness": summary["faithfulness"],
                "answer_accuracy": summary["answer_accuracy"],
                "citation_precision": summary["citation_precision"],
                "abstention_quality": summary["abstention_quality"],
                "unsupported_claim_rate": summary["unsupported_claim_rate"],
                "avg_retrieval_time_ms": summary["avg_retrieval_time_ms"],
                "avg_response_latency_ms": summary["avg_response_latency_ms"],
                "detailed_results_json": json.dumps(
                    summary.get("case_results", []), ensure_ascii=False
                ),
            }
            if run is None:
                run = EvaluationRunORM(
                    run_id=summary["run_id"],
                    created_at=datetime.now(timezone.utc),
                    **values,
                )
                session.add(run)
            else:
                for key, value in values.items():
                    setattr(run, key, value)

    def get_latest_evaluation_run(
        self, db_session: Session | None = None
    ) -> dict[str, Any] | None:
        with self._session_scope(db_session) as session:
            run = session.scalar(
                select(EvaluationRunORM).order_by(EvaluationRunORM.id.desc()).limit(1)
            )
            if run is None:
                return None
            result = {
                "id": run.id,
                "run_id": run.run_id,
                "dataset_version": run.dataset_version,
                "total_cases": run.total_cases,
                "recall_at_k": run.recall_at_k,
                "mrr": run.mrr,
                "ndcg_at_k": run.ndcg_at_k,
                "faithfulness": run.faithfulness,
                "answer_accuracy": run.answer_accuracy,
                "citation_precision": run.citation_precision,
                "abstention_quality": run.abstention_quality,
                "unsupported_claim_rate": run.unsupported_claim_rate,
                "avg_retrieval_time_ms": run.avg_retrieval_time_ms,
                "avg_response_latency_ms": run.avg_response_latency_ms,
                "detailed_results_json": run.detailed_results_json,
                "created_at": run.created_at,
            }
            result["case_results"] = json.loads(run.detailed_results_json or "[]")
            return result


db_manager = DatabaseManager(session_factory=SessionFactory)
