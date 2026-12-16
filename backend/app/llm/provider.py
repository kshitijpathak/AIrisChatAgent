from abc import ABC, abstractmethod
from typing import Any

class LLMProvider(ABC):
    """Provider-neutral boundary. Concrete implementations require privacy review."""

    @abstractmethod
    async def extract_fields(
        self, *, conversation_context: list[dict[str, str]], expected_schema: dict[str, Any]
    ) -> dict[str, Any]:
        """Extract only explicitly supported facts into the supplied schema."""
        raise NotImplementedError

    @abstractmethod
    async def generate_patient_reply(
        self, *, context: list[dict[str, str]], next_question: str
    ) -> str:
        """Phrase a clinician-approved next question without changing its meaning."""
        raise NotImplementedError

    @abstractmethod
    async def summarise(self, *, structured_record: dict[str, Any]) -> dict[str, Any]:
        """Create a faithful draft; do not add diagnoses or missing facts."""
        raise NotImplementedError

class DisabledLLMProvider(LLMProvider):
    """Safe default until a provider is selected and configured."""

    async def extract_fields(self, *, conversation_context, expected_schema):
        raise RuntimeError("LLM provider is disabled")

    async def generate_patient_reply(self, *, context, next_question):
        return next_question

    async def summarise(self, *, structured_record):
        raise RuntimeError("LLM provider is disabled")
