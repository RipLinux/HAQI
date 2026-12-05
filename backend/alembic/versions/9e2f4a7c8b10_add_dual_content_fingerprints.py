"""add raw_response_sha256 and extracted_content_sha256 dual fingerprints

Revision ID: 9e2f4a7c8b10
Revises: 8d4c2b1f6a90
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "9e2f4a7c8b10"
down_revision: Union[str, None] = "8d4c2b1f6a90"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    tables = set(inspector.get_table_names())

    if "official_documents" in tables:
        doc_columns = {
            col["name"] for col in inspector.get_columns("official_documents")
        }
        with op.batch_alter_table("official_documents") as batch:
            if "raw_response_sha256" not in doc_columns:
                batch.add_column(
                    sa.Column("raw_response_sha256", sa.String(64), nullable=True)
                )
            if "extracted_content_sha256" not in doc_columns:
                batch.add_column(
                    sa.Column("extracted_content_sha256", sa.String(64), nullable=True)
                )

    if "document_content_versions" in tables:
        ver_columns = {
            col["name"] for col in inspector.get_columns("document_content_versions")
        }
        with op.batch_alter_table("document_content_versions") as batch:
            if "raw_response_sha256" not in ver_columns:
                batch.add_column(
                    sa.Column("raw_response_sha256", sa.String(64), nullable=True)
                )
            if "extracted_content_sha256" not in ver_columns:
                batch.add_column(
                    sa.Column("extracted_content_sha256", sa.String(64), nullable=True)
                )


def downgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    tables = set(inspector.get_table_names())

    if "document_content_versions" in tables:
        ver_columns = {
            col["name"] for col in inspector.get_columns("document_content_versions")
        }
        with op.batch_alter_table("document_content_versions") as batch:
            for col in ("extracted_content_sha256", "raw_response_sha256"):
                if col in ver_columns:
                    batch.drop_column(col)

    if "official_documents" in tables:
        doc_columns = {
            col["name"] for col in inspector.get_columns("official_documents")
        }
        with op.batch_alter_table("official_documents") as batch:
            for col in ("extracted_content_sha256", "raw_response_sha256"):
                if col in doc_columns:
                    batch.drop_column(col)
