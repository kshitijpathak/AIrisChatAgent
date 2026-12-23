"""Factory for optional LLM services."""

from app.core.config import settings
from app.llm.provider import DisabledLLMProvider, LLMProvider


def get_llm_provider() -> LLMProvider:
    """Return a configured provider only when data-sharing approval is explicit."""
    if settings.llm_provider.strip().lower() != "openai":
        return DisabledLLMProvider()

    if not settings.llm_data_sharing_approved:
        raise RuntimeError(
            "OpenAI processing is disabled until LLM_DATA_SHARING_APPROVED=true."
        )

    from app.llm.openai_provider import OpenAIProvider

    return OpenAIProvider(
        api_key=settings.openai_api_key,
        model=settings.llm_model,
    )
