from typing import Any

from app.llm.provider import LLMProvider


async def create_draft_summary(
    provider: LLMProvider,
    *,
    validated_record: dict[str, Any],
) -> dict[str, Any]:
    """Create a draft handover from validated fields; never add a diagnosis or fill unknowns."""
    return await provider.summarise(structured_record=validated_record)
