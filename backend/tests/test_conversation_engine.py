from uuid import uuid4
from app.conversation.engine import ConversationEngine

def test_session_is_created_and_can_be_retrieved() -> None:
    engine = ConversationEngine()
    session_id = uuid4()
    created = engine.create_session(session_id)
    retrieved = engine.get_session(session_id)
    assert created.stage == "identity"
    assert retrieved.status == "in_progress"

def test_placeholder_requires_human_review() -> None:
    engine = ConversationEngine()
    session_id = uuid4()
    engine.create_session(session_id)
    response = engine.handle_message(session_id, "Synthetic test message")
    assert response.requires_human_review is True
    assert response.state.status == "in_progress"

def test_unknown_session_raises_key_error() -> None:
    engine = ConversationEngine()
    try:
        engine.get_session(uuid4())
    except KeyError:
        pass
    else:
        raise AssertionError("Expected KeyError")
