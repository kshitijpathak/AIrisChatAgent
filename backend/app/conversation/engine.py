from uuid import UUID
from app.conversation.schemas import ConversationState, MessageResponse

class ConversationEngine:
    """Minimal deterministic placeholder; clinical logic is deliberately not implemented."""

    def __init__(self) -> None:
        self._sessions: dict[UUID, ConversationState] = {}

    def create_session(self, session_id: UUID) -> ConversationState:
        state = ConversationState()
        self._sessions[session_id] = state
        return state

    def get_session(self, session_id: UUID) -> ConversationState:
        if session_id not in self._sessions:
            raise KeyError(session_id)
        return self._sessions[session_id]

    def handle_message(self, session_id: UUID, message: str) -> MessageResponse:
        state = self.get_session(session_id)
        response = (
            "Thank you. This development assistant is not yet configured for clinical "
            "screening. Please contact the practice directly for help."
        )
        # Never log/store free-text in application logs. Persistence is a later milestone.
        state.notes.append("A development message was received.")
        return MessageResponse(
            session_id=session_id,
            assistant_message=response,
            state=state,
            requires_human_review=True,
        )
