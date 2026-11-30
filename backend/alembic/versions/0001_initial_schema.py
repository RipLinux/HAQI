"""initial schema (tables as before embeddings)

Revision ID: 0001
Revises: 
Create Date: 2026-11-30 15:52:37.495885
"""
from alembic import op
import sqlalchemy as sa


revision = '0001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    # Needs the pgvector extension available in the Postgres image (pgvector/pgvector:pg16).
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    if sa.inspect(bind).has_table("service_chunks"):
        # Database was already created by the app (Base.metadata.create_all): nothing to build.
        return
    op.create_table('contradiction_flags',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('query_text', sa.Text(), nullable=False),
    sa.Column('doc_code_a', sa.String(length=64), nullable=False),
    sa.Column('doc_code_b', sa.String(length=64), nullable=False),
    sa.Column('conflict_description', sa.Text(), nullable=False),
    sa.Column('status', sa.String(length=50), nullable=False),
    sa.Column('resolution_notes', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=True),
    sa.Column('resolved_at', sa.DateTime(), nullable=True),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_contradiction_flags_id'), 'contradiction_flags', ['id'], unique=False)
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
    sa.Column('created_at', sa.DateTime(), nullable=True),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_evaluation_runs_id'), 'evaluation_runs', ['id'], unique=False)
    op.create_index(op.f('ix_evaluation_runs_run_id'), 'evaluation_runs', ['run_id'], unique=True)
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
    sa.Column('created_at', sa.DateTime(), nullable=True),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_official_documents_authority'), 'official_documents', ['authority'], unique=False)
    op.create_index(op.f('ix_official_documents_doc_code'), 'official_documents', ['doc_code'], unique=True)
    op.create_index(op.f('ix_official_documents_id'), 'official_documents', ['id'], unique=False)
    op.create_index(op.f('ix_official_documents_service_category'), 'official_documents', ['service_category'], unique=False)
    op.create_table('user_feedback',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('session_id', sa.String(length=100), nullable=False),
    sa.Column('message_id', sa.Integer(), nullable=True),
    sa.Column('rating', sa.Integer(), nullable=False),
    sa.Column('is_helpful', sa.Boolean(), nullable=False),
    sa.Column('comment', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=True),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_user_feedback_id'), 'user_feedback', ['id'], unique=False)
    op.create_index(op.f('ix_user_feedback_session_id'), 'user_feedback', ['session_id'], unique=False)
    op.create_table('users',
    sa.Column('user_id', sa.String(length=100), nullable=False),
    sa.Column('role', sa.String(length=50), nullable=False),
    sa.Column('preferred_dialect', sa.String(length=50), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=True),
    sa.Column('last_active_at', sa.DateTime(), nullable=True),
    sa.PrimaryKeyConstraint('user_id')
    )
    op.create_index(op.f('ix_users_user_id'), 'users', ['user_id'], unique=False)
    op.create_table('chat_sessions',
    sa.Column('session_id', sa.String(length=100), nullable=False),
    sa.Column('user_id', sa.String(length=100), nullable=False),
    sa.Column('pending_intent', sa.String(length=100), nullable=True),
    sa.Column('pending_service_slug', sa.String(length=100), nullable=True),
    sa.Column('awaiting_clarification', sa.Boolean(), nullable=False),
    sa.Column('clarification_options_json', sa.Text(), nullable=True),
    sa.Column('is_active', sa.Boolean(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['user_id'], ['users.user_id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('session_id')
    )
    op.create_index(op.f('ix_chat_sessions_session_id'), 'chat_sessions', ['session_id'], unique=False)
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
    sa.Column('created_at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['document_id'], ['official_documents.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_service_chunks_chunk_id'), 'service_chunks', ['chunk_id'], unique=True)
    op.create_index(op.f('ix_service_chunks_id'), 'service_chunks', ['id'], unique=False)
    op.create_index(op.f('ix_service_chunks_intent_tag'), 'service_chunks', ['intent_tag'], unique=False)
    op.create_index(op.f('ix_service_chunks_service_slug'), 'service_chunks', ['service_slug'], unique=False)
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
    sa.Column('created_at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['session_id'], ['chat_sessions.session_id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_chat_messages_id'), 'chat_messages', ['id'], unique=False)
    op.create_index(op.f('ix_chat_messages_session_id'), 'chat_messages', ['session_id'], unique=False)


def downgrade() -> None:
    # ### commands auto generated by Alembic - please adjust! ###
    op.drop_index(op.f('ix_chat_messages_session_id'), table_name='chat_messages')
    op.drop_index(op.f('ix_chat_messages_id'), table_name='chat_messages')
    op.drop_table('chat_messages')
    op.drop_index(op.f('ix_service_chunks_service_slug'), table_name='service_chunks')
    op.drop_index(op.f('ix_service_chunks_intent_tag'), table_name='service_chunks')
    op.drop_index(op.f('ix_service_chunks_id'), table_name='service_chunks')
    op.drop_index(op.f('ix_service_chunks_chunk_id'), table_name='service_chunks')
    op.drop_table('service_chunks')
    op.drop_index(op.f('ix_chat_sessions_session_id'), table_name='chat_sessions')
    op.drop_table('chat_sessions')
    op.drop_index(op.f('ix_users_user_id'), table_name='users')
    op.drop_table('users')
    op.drop_index(op.f('ix_user_feedback_session_id'), table_name='user_feedback')
    op.drop_index(op.f('ix_user_feedback_id'), table_name='user_feedback')
    op.drop_table('user_feedback')
    op.drop_index(op.f('ix_official_documents_service_category'), table_name='official_documents')
    op.drop_index(op.f('ix_official_documents_id'), table_name='official_documents')
    op.drop_index(op.f('ix_official_documents_doc_code'), table_name='official_documents')
    op.drop_index(op.f('ix_official_documents_authority'), table_name='official_documents')
    op.drop_table('official_documents')
    op.drop_index(op.f('ix_evaluation_runs_run_id'), table_name='evaluation_runs')
    op.drop_index(op.f('ix_evaluation_runs_id'), table_name='evaluation_runs')
    op.drop_table('evaluation_runs')
    op.drop_index(op.f('ix_contradiction_flags_id'), table_name='contradiction_flags')
    op.drop_table('contradiction_flags')
