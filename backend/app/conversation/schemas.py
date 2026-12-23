from datetime import date, datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class MessageRequest(BaseModel):
    message: str | None = Field(default=None, max_length=4000)
    skip: bool = False

    @model_validator(mode="after")
    def require_message_or_skip(self) -> "MessageRequest":
        if not self.skip and not (self.message or "").strip():
            raise ValueError("A non-empty message is required unless skip is true.")
        return self


class QuestionPayload(BaseModel):
    id: str
    section: str
    type: str
    prompt: str
    required: bool
    allow_skip: bool
    options: list[str] = Field(default_factory=list)


class MessageItem(BaseModel):
    role: str
    content: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CreateIntakeResponse(BaseModel):
    intake_id: UUID
    status: str
    assistant_message: str
    current_question: QuestionPayload | None


class MessageResponse(BaseModel):
    intake_id: UUID
    status: str
    assistant_message: str
    current_question: QuestionPayload | None
    structured_data: dict[str, Any]
    completed: bool


class IntakeResponse(BaseModel):
    id: UUID
    full_name: str | None
    date_of_birth: date | None
    mobile_number: str | None
    email: str | None
    status: str
    stage: str
    current_question_id: str | None
    structured_data: dict[str, Any]
    created_at: datetime
    updated_at: datetime
    completed_at: datetime | None
    messages: list[MessageItem] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)
