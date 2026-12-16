from typing import Any

from app.llm.provider import LLMProvider


async def extract_patient_fields(
    provider: LLMProvider,
    *,
    conversation_context: list[dict[str, str]],
    expected_schema: dict[str, Any],
) -> dict[str, Any]:
    """Extract schema-bound patient statements; caller must validate and review uncertain fields."""
    return await provider.extract_fields(
        conversation_context=conversation_context,
        expected_schema=expected_schema,
    )
