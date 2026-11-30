"""add embedding vector(384) and embedding_model to service_chunks

384 is provisional until the final embedding model is chosen.
Revision ID: 0002
Revises: 0001
"""
from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.execute("ALTER TABLE service_chunks ADD COLUMN IF NOT EXISTS embedding vector(384)")
    op.execute(
        "ALTER TABLE service_chunks ADD COLUMN IF NOT EXISTS embedding_model VARCHAR(100)"
    )
    # Cosine similarity (<=>) with an HNSW index.
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_service_chunks_embedding_hnsw "
        "ON service_chunks USING hnsw (embedding vector_cosine_ops)"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_service_chunks_embedding_hnsw")
    op.drop_column("service_chunks", "embedding_model")
    op.drop_column("service_chunks", "embedding")
