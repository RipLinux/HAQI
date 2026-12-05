"""create canonical schema

Revision ID: e9eb0c44a753
Revises: 
Create Date: 2026-12-05 00:23:18.609305
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from pgvector.sqlalchemy import Vector


revision: str = 'e9eb0c44a753'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _has_table(name: str) -> bool:
    return sa.inspect(op.get_bind()).has_table(name)


def _has_column(table: str, column: str) -> bool:
    return column in {
        item["name"] for item in sa.inspect(op.get_bind()).get_columns(table)
    }


def _create_index_if_missing(
    table: str, name: str, columns: list[str], *, unique: bool = False
) -> None:
    inspector = sa.inspect(op.get_bind())
    if inspector.has_table(table) and not any(
        index["name"] == name for index in inspector.get_indexes(table)
    ):
        op.create_index(name, table, columns, unique=unique)


def _adopt_existing_schema() -> None:
    """Add the new Phase 2/3 structures without replacing legacy tables or rows."""
    if not _has_table("source_review_events"):
        op.create_table(
            "source_review_events",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("doc_code", sa.String(64), nullable=False),
            sa.Column("verification_status", sa.String(32), nullable=False),
            sa.Column("reviewer_id", sa.String(255)),
            sa.Column("review_evidence_url", sa.Text()),
            sa.Column("review_notes", sa.Text()),
            sa.Column("reviewed_source_fingerprint", sa.String(64), nullable=False),
            sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=False),
            sa.CheckConstraint(
                "verification_status IN "
                "('pending_review', 'verified', 'rejected', 'outdated')",
                name="ck_source_review_status",
            ),
            sa.ForeignKeyConstraint(
                ["doc_code"], ["official_documents.doc_code"], ondelete="CASCADE"
            ),
        )
    if not _has_table("anonymous_identities"):
        op.create_table(
            "anonymous_identities",
            sa.Column("user_id", sa.String(100), primary_key=True),
            sa.Column("token_hash", sa.String(64), nullable=False, unique=True),
            sa.Column("issued_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("revoked_at", sa.DateTime(timezone=True)),
            sa.ForeignKeyConstraint(["user_id"], ["users.user_id"], ondelete="CASCADE"),
        )
    if not _has_table("document_embeddings"):
        op.create_table(
            "document_embeddings",
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("chunk_id", sa.String(64), nullable=False),
            sa.Column("embedding_model_id", sa.String(255), nullable=False),
            sa.Column("dimensions", sa.Integer(), nullable=False),
            sa.Column("embedding", Vector(), nullable=False),
            sa.Column(
                "created_at",
                sa.DateTime(timezone=True),
                server_default=sa.func.now(),
            ),
            sa.ForeignKeyConstraint(
                ["chunk_id"], ["service_chunks.chunk_id"], ondelete="CASCADE"
            ),
            sa.UniqueConstraint(
                "chunk_id", "embedding_model_id", name="uq_embedding_chunk_model"
            ),
        )
    if _has_table("chat_sessions"):
        if not _has_column("chat_sessions", "last_intent"):
            op.add_column("chat_sessions", sa.Column("last_intent", sa.String(100)))
        if not _has_column("chat_sessions", "last_sub_type"):
            op.add_column("chat_sessions", sa.Column("last_sub_type", sa.String(100)))
    if _has_table("user_feedback") and not _has_column(
        "user_feedback", "owner_user_id"
    ):
        with op.batch_alter_table("user_feedback") as batch_op:
            batch_op.add_column(
                sa.Column(
                    "owner_user_id",
                    sa.String(100),
                    nullable=True,
                )
            )
            batch_op.create_foreign_key(
                "fk_user_feedback_owner_user_id_users",
                "users",
                ["owner_user_id"],
                ["user_id"],
                ondelete="SET NULL",
            )
        op.execute(
            sa.text(
                "UPDATE user_feedback SET owner_user_id = "
                "(SELECT user_id FROM chat_sessions "
                "WHERE chat_sessions.session_id = user_feedback.session_id) "
                "WHERE owner_user_id IS NULL"
            )
        )

    indexes = (
        ("official_documents", "ix_official_documents_authority", ["authority"], False),
        (
            "official_documents",
            "ix_official_documents_service_category",
            ["service_category"],
            False,
        ),
        ("service_chunks", "ix_service_chunks_intent_tag", ["intent_tag"], False),
        ("service_chunks", "ix_service_chunks_service_slug", ["service_slug"], False),
        (
            "chat_sessions",
            "ix_chat_sessions_user_updated",
            ["user_id", "updated_at"],
            False,
        ),
        ("chat_messages", "ix_chat_messages_session_id", ["session_id"], False),
        ("source_review_events", "ix_source_review_events_doc_code", ["doc_code"], False),
        (
            "anonymous_identities",
            "ix_anonymous_identities_token_hash",
            ["token_hash"],
            True,
        ),
        (
            "anonymous_identities",
            "ix_anonymous_identities_expires_at",
            ["expires_at"],
            False,
        ),
        (
            "document_embeddings",
            "ix_document_embeddings_model",
            ["embedding_model_id"],
            False,
        ),
        ("user_feedback", "ix_user_feedback_session_id", ["session_id"], False),
    )
    for table, name, columns, unique in indexes:
        _create_index_if_missing(table, name, columns, unique=unique)


def upgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    if _has_table("official_documents"):
        _adopt_existing_schema()
        return

    # ### commands auto generated by Alembic - please adjust! ###
    op.create_table('contradiction_flags',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('query_text', sa.Text(), nullable=False),
    sa.Column('doc_code_a', sa.String(length=64), nullable=False),
    sa.Column('doc_code_b', sa.String(length=64), nullable=False),
    sa.Column('conflict_description', sa.Text(), nullable=False),
    sa.Column('status', sa.String(length=50), nullable=False),
    sa.Column('resolution_notes', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('resolved_at', sa.DateTime(timezone=True), nullable=True),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('contradiction_flags', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_contradiction_flags_id'), ['id'], unique=False)

    op.create_table('evaluation_runs',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('run_id', sa.String(length=64), nullable=False),
    sa.Column('dataset_version', sa.String(length=50), nullable=False),
    sa.Column('total_cases', sa.Integer(), nullable=False),
    sa.Column('recall_at_k', sa.Float(), nullable=False),
    sa.Column('mrr', sa.Float(), nullable=False),
    sa.Column('ndcg_at_k', sa.Float(), nullable=False),
    sa.Column('faithfulness', sa.Float(), nullable=False),
    sa.Column('answer_accuracy', sa.Float(), nullable=False),
    sa.Column('citation_precision', sa.Float(), nullable=False),
    sa.Column('abstention_quality', sa.Float(), nullable=False),
    sa.Column('unsupported_claim_rate', sa.Float(), nullable=False),
    sa.Column('avg_retrieval_time_ms', sa.Float(), nullable=False),
    sa.Column('avg_response_latency_ms', sa.Float(), nullable=False),
    sa.Column('detailed_results_json', sa.Text(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=True),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('evaluation_runs', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_evaluation_runs_id'), ['id'], unique=False)
        batch_op.create_index(batch_op.f('ix_evaluation_runs_run_id'), ['run_id'], unique=True)

    op.create_table('official_documents',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('doc_code', sa.String(length=64), nullable=False),
    sa.Column('title', sa.String(length=500), nullable=False),
    sa.Column('authority', sa.String(length=255), nullable=False),
    sa.Column('original_url', sa.String(length=1000), nullable=False),
    sa.Column('publication_date', sa.String(length=32), nullable=False),
    sa.Column('last_updated', sa.String(length=32), nullable=False),
    sa.Column('service_category', sa.String(length=150), nullable=False),
    sa.Column('verification_date', sa.String(length=32), nullable=False),
    sa.Column('version', sa.String(length=50), nullable=False),
    sa.Column('is_official_verified', sa.Boolean(), nullable=False),
    sa.Column('status', sa.String(length=50), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=True),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('official_documents', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_official_documents_authority'), ['authority'], unique=False)
        batch_op.create_index(batch_op.f('ix_official_documents_doc_code'), ['doc_code'], unique=True)
        batch_op.create_index(batch_op.f('ix_official_documents_id'), ['id'], unique=False)
        batch_op.create_index(batch_op.f('ix_official_documents_service_category'), ['service_category'], unique=False)

    op.create_table('users',
    sa.Column('user_id', sa.String(length=100), nullable=False),
    sa.Column('role', sa.String(length=50), nullable=False),
    sa.Column('preferred_dialect', sa.String(length=50), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('last_active_at', sa.DateTime(timezone=True), nullable=True),
    sa.PrimaryKeyConstraint('user_id')
    )
    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_users_user_id'), ['user_id'], unique=False)

    op.create_table('anonymous_identities',
    sa.Column('user_id', sa.String(length=100), nullable=False),
    sa.Column('token_hash', sa.String(length=64), nullable=False),
    sa.Column('issued_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('last_seen_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('revoked_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['user_id'], ['users.user_id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('user_id')
    )
    with op.batch_alter_table('anonymous_identities', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_anonymous_identities_expires_at'), ['expires_at'], unique=False)
        batch_op.create_index(batch_op.f('ix_anonymous_identities_token_hash'), ['token_hash'], unique=True)

    op.create_table('chat_sessions',
    sa.Column('session_id', sa.String(length=100), nullable=False),
    sa.Column('user_id', sa.String(length=100), nullable=False),
    sa.Column('pending_intent', sa.String(length=100), nullable=True),
    sa.Column('pending_service_slug', sa.String(length=100), nullable=True),
    sa.Column('last_intent', sa.String(length=100), nullable=True),
    sa.Column('last_sub_type', sa.String(length=100), nullable=True),
    sa.Column('awaiting_clarification', sa.Boolean(), nullable=False),
    sa.Column('clarification_options_json', sa.Text(), nullable=True),
    sa.Column('is_active', sa.Boolean(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['user_id'], ['users.user_id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('session_id')
    )
    with op.batch_alter_table('chat_sessions', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_chat_sessions_session_id'), ['session_id'], unique=False)
        batch_op.create_index('ix_chat_sessions_user_updated', ['user_id', 'updated_at'], unique=False)

    op.create_table('service_chunks',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('chunk_id', sa.String(length=64), nullable=False),
    sa.Column('document_id', sa.Integer(), nullable=False),
    sa.Column('service_slug', sa.String(length=100), nullable=False),
    sa.Column('service_name_ar', sa.String(length=255), nullable=False),
    sa.Column('sub_type', sa.String(length=100), nullable=True),
    sa.Column('intent_tag', sa.String(length=100), nullable=False),
    sa.Column('chunk_text', sa.Text(), nullable=False),
    sa.Column('steps_json', sa.Text(), nullable=False),
    sa.Column('required_documents_json', sa.Text(), nullable=False),
    sa.Column('eligibility_criteria_json', sa.Text(), nullable=False),
    sa.Column('fees_text', sa.String(length=500), nullable=True),
    sa.Column('processing_time', sa.String(length=255), nullable=True),
    sa.Column('keywords_ar', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['document_id'], ['official_documents.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('service_chunks', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_service_chunks_chunk_id'), ['chunk_id'], unique=True)
        batch_op.create_index(batch_op.f('ix_service_chunks_id'), ['id'], unique=False)
        batch_op.create_index(batch_op.f('ix_service_chunks_intent_tag'), ['intent_tag'], unique=False)
        batch_op.create_index(batch_op.f('ix_service_chunks_service_slug'), ['service_slug'], unique=False)

    op.create_table('source_review_events',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('doc_code', sa.String(length=64), nullable=False),
    sa.Column('verification_status', sa.String(length=32), nullable=False),
    sa.Column('reviewer_id', sa.String(length=255), nullable=True),
    sa.Column('review_evidence_url', sa.Text(), nullable=True),
    sa.Column('review_notes', sa.Text(), nullable=True),
    sa.Column('reviewed_source_fingerprint', sa.String(length=64), nullable=False),
    sa.Column('reviewed_at', sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint("verification_status IN ('pending_review', 'verified', 'rejected', 'outdated')", name='ck_source_review_status'),
    sa.ForeignKeyConstraint(['doc_code'], ['official_documents.doc_code'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('source_review_events', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_source_review_events_doc_code'), ['doc_code'], unique=False)
        batch_op.create_index(batch_op.f('ix_source_review_events_id'), ['id'], unique=False)

    op.create_table('user_feedback',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('session_id', sa.String(length=100), nullable=False),
    sa.Column('owner_user_id', sa.String(length=100), nullable=True),
    sa.Column('message_id', sa.Integer(), nullable=True),
    sa.Column('rating', sa.Integer(), nullable=False),
    sa.Column('is_helpful', sa.Boolean(), nullable=False),
    sa.Column('comment', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['owner_user_id'], ['users.user_id'], ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('user_feedback', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_user_feedback_id'), ['id'], unique=False)
        batch_op.create_index(batch_op.f('ix_user_feedback_session_id'), ['session_id'], unique=False)

    op.create_table('chat_messages',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('session_id', sa.String(length=100), nullable=False),
    sa.Column('role', sa.String(length=30), nullable=False),
    sa.Column('message_text', sa.Text(), nullable=False),
    sa.Column('detected_intent', sa.String(length=100), nullable=True),
    sa.Column('rewritten_query', sa.Text(), nullable=True),
    sa.Column('decision_type', sa.String(length=50), nullable=True),
    sa.Column('confidence_score', sa.Float(), nullable=True),
    sa.Column('citations_json', sa.Text(), nullable=True),
    sa.Column('retrieval_time_ms', sa.Float(), nullable=True),
    sa.Column('total_latency_ms', sa.Float(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['session_id'], ['chat_sessions.session_id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('chat_messages', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_chat_messages_id'), ['id'], unique=False)
        batch_op.create_index(batch_op.f('ix_chat_messages_session_id'), ['session_id'], unique=False)

    op.create_table('document_embeddings',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('chunk_id', sa.String(length=64), nullable=False),
    sa.Column('embedding_model_id', sa.String(length=255), nullable=False),
    sa.Column('dimensions', sa.Integer(), nullable=False),
    sa.Column('embedding', Vector(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['chunk_id'], ['service_chunks.chunk_id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('chunk_id', 'embedding_model_id', name='uq_embedding_chunk_model')
    )
    with op.batch_alter_table('document_embeddings', schema=None) as batch_op:
        batch_op.create_index('ix_document_embeddings_model', ['embedding_model_id'], unique=False)

    # ### end Alembic commands ###


def downgrade() -> None:
    raise RuntimeError(
        "The baseline migration can adopt pre-existing tables; downgrade is disabled "
        "to prevent deleting existing application data."
    )
