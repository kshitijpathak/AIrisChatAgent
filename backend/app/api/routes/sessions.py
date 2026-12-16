from uuid import UUID, uuid4
from fastapi import APIRouter, HTTPException
from app.conversation.engine import ConversationEngine
from app.conversation.schemas import CreateSessionResponse, MessageRequest, MessageResponse, SessionResponse

router = APIRouter()
engine = ConversationEngine()

@router.post("", response_model=CreateSessionResponse, status_code=201)
async def create_session() -> CreateSessionResponse:
    # In-memory only for this scaffold; replace with durable database + consent context.
    session_id = uuid4()
    state = engine.create_session(session_id)
    return CreateSessionResponse(session_id=session_id, state=state)

@router.post("/{session_id}/messages", response_model=MessageResponse)
async def post_message(session_id: UUID, payload: MessageRequest) -> MessageResponse:
    try:
        return engine.handle_message(session_id, payload.message)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Session not found") from exc

@router.get("/{session_id}", response_model=SessionResponse)
async def get_session(session_id: UUID) -> SessionResponse:
    try:
        state = engine.get_session(session_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Session not found") from exc
    return SessionResponse(session_id=session_id, state=state)
