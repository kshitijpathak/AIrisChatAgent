from typing import Any
from uuid import UUID
from pydantic import BaseModel, Field

class MessageRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)

class ConversationState(BaseModel):
    stage: str = "identity"
    status: str = "in_progress"
    asked_question_ids: list[str] = Field(default_factory=list)
    answers: dict[str, Any] = Field(default_factory=dict)
    notes: list[str] = Field(default_factory=list)

class CreateSessionResponse(BaseModel):
    session_id: UUID
    state: ConversationState

class MessageResponse(BaseModel):
    session_id: UUID
    assistant_message: str
    state: ConversationState
    requires_human_review: bool = True

class SessionResponse(BaseModel):
    session_id: UUID
    state: ConversationState
