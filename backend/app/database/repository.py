from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import Intake, Message


async def create_intake(
    db: AsyncSession,
    *,
    first_question_id: str,
    questionnaire_version: str,
    privacy_notice_version: str,
    stage: str,
    initial_message: str,
) -> Intake:
    intake = Intake(
        id=str(uuid4()),
        current_question_id=first_question_id,
        questionnaire_version=questionnaire_version,
        privacy_notice_version=privacy_notice_version,
        stage=stage,
        structured_data={},
    )
    db.add(intake)
    await db.flush()
    db.add(Message(intake_id=intake.id, role="assistant", content=initial_message))
    await db.commit()
    await db.refresh(intake)
    return intake


async def get_intake(db: AsyncSession, intake_id: str) -> Intake | None:
    result = await db.execute(select(Intake).where(Intake.id == intake_id))
    return result.scalar_one_or_none()


async def list_intake_messages(db: AsyncSession, intake_id: str) -> list[Message]:
    result = await db.execute(
        select(Message)
        .where(Message.intake_id == intake_id)
        .order_by(Message.created_at.asc(), Message.id.asc())
    )
    return list(result.scalars().all())


async def save_message(
    db: AsyncSession,
    *,
    intake_id: str,
    role: str,
    content: str,
) -> Message:
    record = Message(intake_id=intake_id, role=role, content=content)
    db.add(record)
    await db.flush()
    return record


async def commit_intake(db: AsyncSession, intake: Intake) -> Intake:
    db.add(intake)
    await db.commit()
    await db.refresh(intake)
    return intake
