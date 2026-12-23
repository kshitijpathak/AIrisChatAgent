"""add simplified intake table

Revision ID: b13d7c2a4e91
Revises: 9a4f61b574ac
Create Date: 2026-12-23

The legacy tables from the initial scaffold are retained for now, but the MVP
application writes only to intakes and messages.
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b13d7c2a4e91"
down_revision: Union[str, Sequence[str], None] = "9a4f61b574ac"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "intakes",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("full_name", sa.String(length=200), nullable=True),
        sa.Column("date_of_birth", sa.Date(), nullable=True),
        sa.Column("mobile_number", sa.String(length=32), nullable=True),
        sa.Column("email", sa.String(length=254), nullable=True),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column("stage", sa.String(length=50), nullable=False),
        sa.Column("current_question_id", sa.String(length=100), nullable=True),
        sa.Column("questionnaire_version", sa.String(length=20), nullable=False),
        sa.Column("structured_data", sa.JSON(), nullable=False),
        sa.Column("clinical_summary", sa.JSON(), nullable=True),
        sa.Column("notice_acknowledged", sa.Boolean(), nullable=False),
        sa.Column("email_status", sa.String(length=30), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )

    op.drop_constraint("messages_session_id_fkey", "messages", type_="foreignkey")
    op.create_foreign_key(
        "fk_messages_intakes",
        "messages",
        "intakes",
        ["session_id"],
        ["id"],
        ondelete="CASCADE",
    )


def downgrade() -> None:
    op.drop_constraint("fk_messages_intakes", "messages", type_="foreignkey")
    op.create_foreign_key(
        "messages_session_id_fkey",
        "messages",
        "sessions",
        ["session_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.drop_table("intakes")
