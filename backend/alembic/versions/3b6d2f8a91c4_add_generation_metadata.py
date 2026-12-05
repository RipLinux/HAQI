"""persist answer-generation identity and status

Revision ID: 3b6d2f8a91c4
Revises: 2d9a74f1c6b8
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "3b6d2f8a91c4"
down_revision: Union[str, None] = "2d9a74f1c6b8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    columns = {
        column["name"]
        for column in sa.inspect(op.get_bind()).get_columns("chat_messages")
    }
    if "generation_metadata_json" not in columns:
        op.add_column(
            "chat_messages",
            sa.Column(
                "generation_metadata_json",
                sa.Text(),
                nullable=False,
                server_default=sa.text("'{}'"),
            ),
        )


def downgrade() -> None:
    columns = {
        column["name"]
        for column in sa.inspect(op.get_bind()).get_columns("chat_messages")
    }
    if "generation_metadata_json" in columns:
        op.drop_column("chat_messages", "generation_metadata_json")
