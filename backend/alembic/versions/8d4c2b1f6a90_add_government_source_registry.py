"""add authority registry and immutable content snapshots

Revision ID: 8d4c2b1f6a90
Revises: 3b6d2f8a91c4
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "8d4c2b1f6a90"
down_revision: Union[str, None] = "3b6d2f8a91c4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    tables = set(inspector.get_table_names())
    if "government_authorities" not in tables:
        op.create_table(
            "government_authorities",
            sa.Column("authority_id", sa.String(64), primary_key=True),
            sa.Column("name", sa.String(255), nullable=False),
            sa.Column("official_domains_json", sa.Text(), nullable=False),
            sa.Column("official_portal_url", sa.String(1000), nullable=False),
            sa.Column("category", sa.String(100), nullable=False),
            sa.Column("verification_evidence_json", sa.Text(), nullable=False),
            sa.Column("status", sa.String(16), nullable=False, server_default="inactive"),
            sa.Column(
                "created_at",
                sa.DateTime(timezone=True),
                nullable=False,
                server_default=sa.text("CURRENT_TIMESTAMP"),
            ),
            sa.CheckConstraint(
                "status IN ('active', 'inactive')", name="ck_authority_status"
            ),
        )

    document_columns = {
        column["name"]
        for column in sa.inspect(op.get_bind()).get_columns("official_documents")
    }
    with op.batch_alter_table("official_documents") as batch:
        if "authority_id" not in document_columns:
            batch.add_column(sa.Column("authority_id", sa.String(64), nullable=True))
            batch.create_foreign_key(
                "fk_official_documents_authority_id",
                "government_authorities",
                ["authority_id"],
                ["authority_id"],
                ondelete="RESTRICT",
            )
            batch.create_index(
                "ix_official_documents_authority_id", ["authority_id"], unique=False
            )
        if "authority_fingerprint" not in document_columns:
            batch.add_column(
                sa.Column("authority_fingerprint", sa.String(64), nullable=True)
            )
        if "document_type" not in document_columns:
            batch.add_column(
                sa.Column(
                    "document_type",
                    sa.String(16),
                    nullable=False,
                    server_default="unknown",
                )
            )
        if "discovered_at" not in document_columns:
            batch.add_column(
                sa.Column(
                    "discovered_at",
                    sa.DateTime(timezone=True),
                    nullable=False,
                    server_default=sa.text("CURRENT_TIMESTAMP"),
                )
            )
        if "content_sha256" not in document_columns:
            batch.add_column(sa.Column("content_sha256", sa.String(64), nullable=True))
        if "extraction_quality_json" not in document_columns:
            batch.add_column(
                sa.Column(
                    "extraction_quality_json",
                    sa.Text(),
                    nullable=False,
                    server_default=sa.text("'{}'"),
                )
            )

    tables = set(sa.inspect(op.get_bind()).get_table_names())
    if "document_content_versions" not in tables:
        op.create_table(
            "document_content_versions",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column(
                "doc_code",
                sa.String(64),
                sa.ForeignKey("official_documents.doc_code", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("version", sa.String(50), nullable=False),
            sa.Column("document_type", sa.String(16), nullable=False),
            sa.Column("source_url", sa.String(1000), nullable=False),
            sa.Column("content_sha256", sa.String(64), nullable=False),
            sa.Column("discovered_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column(
                "ingested_at",
                sa.DateTime(timezone=True),
                nullable=False,
                server_default=sa.text("CURRENT_TIMESTAMP"),
            ),
            sa.Column("extraction_quality_json", sa.Text(), nullable=False),
            sa.Column("is_current", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.UniqueConstraint(
                "doc_code", "content_sha256", name="uq_doc_version_content_hash"
            ),
        )
        op.create_index(
            "ix_doc_content_version_current",
            "document_content_versions",
            ["doc_code", "is_current"],
        )

    if "source_review_events" in tables:
        review_columns = {
            column["name"]
            for column in sa.inspect(op.get_bind()).get_columns("source_review_events")
        }
        if "reviewed_content_sha256" not in review_columns:
            op.add_column(
                "source_review_events",
                sa.Column("reviewed_content_sha256", sa.String(64), nullable=True),
            )


def downgrade() -> None:
    tables = set(sa.inspect(op.get_bind()).get_table_names())
    if "source_review_events" in tables:
        columns = {
            column["name"]
            for column in sa.inspect(op.get_bind()).get_columns("source_review_events")
        }
        if "reviewed_content_sha256" in columns:
            op.drop_column("source_review_events", "reviewed_content_sha256")

    if "document_content_versions" in tables:
        op.drop_index(
            "ix_doc_content_version_current",
            table_name="document_content_versions",
        )
        op.drop_table("document_content_versions")

    if "official_documents" in tables:
        columns = {
            column["name"]
            for column in sa.inspect(op.get_bind()).get_columns("official_documents")
        }
        with op.batch_alter_table("official_documents") as batch:
            if "authority_id" in columns:
                batch.drop_index("ix_official_documents_authority_id")
                batch.drop_constraint(
                    "fk_official_documents_authority_id", type_="foreignkey"
                )
                batch.drop_column("authority_id")
            if "authority_fingerprint" in columns:
                batch.drop_column("authority_fingerprint")
            for column in (
                "document_type",
                "discovered_at",
                "content_sha256",
                "extraction_quality_json",
            ):
                if column in columns:
                    batch.drop_column(column)

    if "government_authorities" in tables:
        op.drop_table("government_authorities")
