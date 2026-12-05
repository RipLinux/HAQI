"""add page and content provenance to ingested chunks

Revision ID: 6f4a1d2b7c90
Revises: e9eb0c44a753
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "6f4a1d2b7c90"
down_revision: Union[str, None] = "e9eb0c44a753"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    columns = {
        column["name"] for column in sa.inspect(op.get_bind()).get_columns("service_chunks")
    }
    if "page_number" not in columns:
        op.add_column("service_chunks", sa.Column("page_number", sa.Integer(), nullable=True))
    if "source_content_sha256" not in columns:
        op.add_column(
            "service_chunks",
            sa.Column("source_content_sha256", sa.String(length=64), nullable=True),
        )


def downgrade() -> None:
    columns = {
        column["name"] for column in sa.inspect(op.get_bind()).get_columns("service_chunks")
    }
    if "source_content_sha256" in columns:
        op.drop_column("service_chunks", "source_content_sha256")
    if "page_number" in columns:
        op.drop_column("service_chunks", "page_number")
