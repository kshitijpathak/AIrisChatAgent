"""OpenAI Responses API adapter with strict structured outputs.

Sending patient data to this provider requires practice approval and an appropriate
data-processing arrangement. The API key is server-side only.
"""

import json
from typing import Any

from openai import AsyncOpenAI

from app.llm.provider import LLMProvider


def nullable_string_schema() -> dict[str, Any]:
    return {"anyOf": [{"type": "string"}, {"type": "null"}]}


class OpenAIProvider(LLMProvider):
    """Provider adapter for strictly schema-constrained clerical extraction."""

    def __init__(self, *, api_key: str, model: str) -> None:
        if not api_key.strip():
            raise ValueError("OPENAI_API_KEY must be configured.")
        if not model.strip():
            raise ValueError("LLM_MODEL must be configured.")
        self.client = AsyncOpenAI(api_key=api_key, timeout=20.0, max_retries=1)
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
            store=False,
            text={
                "format": {
                    "type": "json_schema",
                    "name": schema_name,
                    "strict": True,
                    "schema": schema,
                }
            },
        )
        if response.status != "completed" or not response.output_text:
            raise RuntimeError("OpenAI did not return a completed structured response.")
        try:
            output = json.loads(response.output_text)
        except json.JSONDecodeError as exc:
            raise RuntimeError("OpenAI returned invalid structured output.") from exc
        if not isinstance(output, dict):
            raise RuntimeError("OpenAI structured output was not a JSON object.")
        return output

    async def extract_fields(
        self,
        *,
        conversation_context: list[dict[str, str]],
        expected_schema: dict[str, Any],
    ) -> dict[str, Any]:
        return await self._structured_response(
            instructions=(
                "You are a clerical data extraction component for an optometry intake. "
                "Extract only facts directly stated by the patient in the supplied latest "
                "message. Do not diagnose, infer severity, assign urgency, recommend care, "
                "or fill gaps. Every extracted value needs a short exact quotation from "
                "that same patient message. If evidence is absent or ambiguous, use null "
                "for value and evidence and set confidence to low."
            ),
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
        # Question wording remains deterministic and clinician-controlled in the MVP.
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
        return await self._structured_response(
            instructions=(
                "Create a concise draft administrative handover using only the supplied "
                "patient-reported information. Do not diagnose, assign urgency, recommend "
                "treatment, or state an inferred condition. Preserve unknowns and "
                "uncertainty. Flag missing details for clinician review."
            ),
            payload={"structured_patient_report": structured_record},
            schema_name="patient_intake_summary",
            schema=schema,
        )
