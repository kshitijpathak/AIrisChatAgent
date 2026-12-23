"""OpenAI implementation of the provider-neutral LLM interface.

Use only after the practice approves sending the relevant patient data to the
configured API processor and reviews residency, retention and contractual terms.
"""

import json
from typing import Any

from openai import AsyncOpenAI

from app.llm.provider import LLMProvider


class OpenAIProvider(LLMProvider):
    """OpenAI Responses API adapter using strict JSON Schema outputs."""

    def __init__(self, *, api_key: str, model: str) -> None:
        if not api_key.strip():
            raise ValueError("LLM_API_KEY must be configured for the OpenAI provider.")
        if not model.strip():
            raise ValueError("LLM_MODEL must be configured for the OpenAI provider.")
        self.client = AsyncOpenAI(api_key=api_key)
        self.model = model

    async def _structured_response(
        self,
        *,
        instructions: str,
        payload: dict[str, Any],
        schema_name: str,
        schema: dict[str, Any],
    ) -> dict[str, Any]:
        response = await self.client.responses.create(
            model=self.model,
            instructions=instructions,
            input=json.dumps(payload, ensure_ascii=False),
            text={
                "format": {
                    "type": "json_schema",
                    "name": schema_name,
                    "strict": True,
                    "schema": schema,
                }
            },
        )

        if response.status != "completed":
            raise RuntimeError("The LLM response did not complete successfully.")

        output_text = response.output_text
        if not output_text:
            raise RuntimeError("The LLM returned no structured output.")

        try:
            result = json.loads(output_text)
        except json.JSONDecodeError as exc:
            raise RuntimeError("The LLM returned invalid JSON despite schema mode.") from exc

        if not isinstance(result, dict):
            raise RuntimeError("The LLM structured response was not a JSON object.")
        return result

    async def extract_fields(
        self,
        *,
        conversation_context: list[dict[str, str]],
        expected_schema: dict[str, Any],
    ) -> dict[str, Any]:
        instructions = (
            "You are a clerical extraction component for an optometry patient intake. "
            "Extract only facts explicitly stated by the patient in the supplied response. "
            "Do not diagnose, infer, interpret severity, assign urgency, or fill gaps. "
            "For every field, include a short exact evidence quotation copied from the "
            "patient's response. If there is no unambiguous evidence, return null value, "
            "null evidence and low confidence. Do not use outside knowledge."
        )
        return await self._structured_response(
            instructions=instructions,
            payload={"patient_messages": conversation_context},
            schema_name="patient_intake_extraction",
            schema=expected_schema,
        )

    async def generate_patient_reply(
        self,
        *,
        context: list[dict[str, str]],
        next_question: str,
    ) -> str:
        # MVP: retain the clinically reviewed wording exactly. No free-form generation.
        return next_question

    async def summarise(self, *, structured_record: dict[str, Any]) -> dict[str, Any]:
        schema = {
            "type": "object",
            "properties": {
                "summary": {"type": "string"},
                "review_points": {
                    "type": "array",
                    "items": {"type": "string"},
                },
            },
            "required": ["summary", "review_points"],
            "additionalProperties": False,
        }
        instructions = (
            "Create a concise administrative handover summary of patient-reported "
            "information only. Do not diagnose, assign urgency, recommend treatment, "
            "or state that a condition is present unless explicitly reported. Preserve "
            "uncertainty and identify information that the clinician should clarify. "
            "This is a draft for qualified practice staff to review."
        )
        return await self._structured_response(
            instructions=instructions,
            payload={"structured_patient_report": structured_record},
            schema_name="patient_intake_summary",
            schema=schema,
        )
