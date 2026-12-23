"""add simplified intake table

Revision ID: b13d7c2a4e91
Revises: 9a4f61b574ac
Create Date: 2026-12-23

Legacy tables are retained to preserve existing development data. The MVP
application uses only intakes and messages.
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
        sa.Column("privacy_notice_version", sa.String(length=80), nullable=False),
        sa.Column("structured_data", sa.JSON(), nullable=False),
        sa.Column("clinical_summary", sa.JSON(), nullable=True),
        sa.Column("notice_acknowledged", sa.Boolean(), nullable=False),
        sa.Column("email_status", sa.String(length=30), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_intakes_status", "intakes", ["status"], unique=False)
    op.create_index("ix_intakes_created_at", "intakes", ["created_at"], unique=False)

    # Preserve any sessions/messages created by the earlier scaffold.
    op.execute(
        sa.text(
            """
            INSERT INTO intakes (
                id, full_name, date_of_birth, mobile_number, email,
                status, stage, current_question_id, questionnaire_version,
                privacy_notice_version, structured_data, clinical_summary, notice_acknowledged,
                email_status, created_at, updated_at, completed_at
            )
            SELECT
                s.id, p.full_name, p.date_of_birth, p.mobile_number, p.email,
                s.status, s.stage, NULL, '1.1', 'draft-v1',
                COALESCE(s.state, '{}'::json), NULL, FALSE,
                'not_sent', s.created_at, s.updated_at, NULL
            FROM sessions AS s
            LEFT JOIN patients AS p ON p.id = s.patient_id
            ON CONFLICT (id) DO NOTHING
            """
        )
    )

    op.drop_constraint("messages_session_id_fkey", "messages", type_="foreignkey")
    op.drop_index("ix_messages_session_id", table_name="messages")
    op.alter_column(
        "messages",
        "session_id",
        new_column_name="intake_id",
        existing_type=sa.String(length=36),
    )
    op.create_index("ix_messages_intake_id", "messages", ["intake_id"], unique=False)
    op.create_foreign_key(
        "fk_messages_intakes",
        "messages",
        "intakes",
        ["intake_id"],
        ["id"],
        ondelete="CASCADE",
    )


def downgrade() -> None:
    # Recreate legacy session parent rows so the message foreign key can be restored.
    op.execute(
        sa.text(
            """
            INSERT INTO sessions (id, patient_id, stage, status, state, created_at, updated_at)
            SELECT id, NULL, stage, status, structured_data, created_at, updated_at
            FROM intakes
            ON CONFLICT (id) DO NOTHING
            """
        )
    )
    op.drop_constraint("fk_messages_intakes", "messages", type_="foreignkey")
    op.drop_index("ix_messages_intake_id", table_name="messages")
    op.alter_column(
        "messages",
        "intake_id",
        new_column_name="session_id",
        existing_type=sa.String(length=36),
    )
    op.create_index("ix_messages_session_id", "messages", ["session_id"], unique=False)
    op.create_foreign_key(
        "messages_session_id_fkey",
        "messages",
        "sessions",
        ["session_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.drop_index("ix_intakes_created_at", table_name="intakes")
    op.drop_index("ix_intakes_status", table_name="intakes")
    op.drop_table("intakes")
