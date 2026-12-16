from uuid import uuid4
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import IntakeSession, Message
from app.conversation.schemas import ConversationState


async def create_session(db: AsyncSession, state: ConversationState) -> IntakeSession:
    record = IntakeSession(
        id=str(uuid4()),
        stage=state.stage,
        status=state.status,
        state=state.model_dump(mode="json"),
    )
    db.add(record)
    await db.commit()
    await db.refresh(record)
    return record


async def get_session(db: AsyncSession, session_id: str) -> IntakeSession | None:
    result = await db.execute(select(IntakeSession).where(IntakeSession.id == session_id))
    return result.scalar_one_or_none()


async def add_message(
    db: AsyncSession, *, session_id: str, role: str, content: str
) -> Message:
    record = Message(session_id=session_id, role=role, content=content)
    db.add(record)
    await db.commit()
    await db.refresh(record)
    return record
