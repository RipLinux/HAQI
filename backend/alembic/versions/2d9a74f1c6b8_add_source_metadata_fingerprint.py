"""store current official-document metadata fingerprints

Revision ID: 2d9a74f1c6b8
Revises: 6f4a1d2b7c90
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

from app.source_provenance import source_metadata_fingerprint


revision: str = "2d9a74f1c6b8"
down_revision: Union[str, None] = "6f4a1d2b7c90"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    columns = {
        column["name"] for column in sa.inspect(bind).get_columns("official_documents")
    }
    if "metadata_fingerprint" not in columns:
        op.add_column(
            "official_documents",
            sa.Column("metadata_fingerprint", sa.String(length=64), nullable=True),
        )

    documents = bind.execute(
        sa.text(
            "SELECT id, doc_code, title, authority, original_url, publication_date, "
            "last_updated, service_category, version FROM official_documents"
        )
    ).mappings()
    for document in documents:
        fingerprint = source_metadata_fingerprint(dict(document))
        bind.execute(
            sa.text(
                "UPDATE official_documents SET metadata_fingerprint = :fingerprint "
                "WHERE id = :document_id"
            ),
            {"fingerprint": fingerprint, "document_id": document["id"]},
        )

    if bind.dialect.name == "sqlite":
        with op.batch_alter_table("official_documents") as batch_op:
            batch_op.alter_column(
                "metadata_fingerprint",
                existing_type=sa.String(length=64),
                nullable=False,
            )
    else:
        op.alter_column(
            "official_documents",
            "metadata_fingerprint",
            existing_type=sa.String(length=64),
            nullable=False,
        )


def downgrade() -> None:
    op.drop_column("official_documents", "metadata_fingerprint")
