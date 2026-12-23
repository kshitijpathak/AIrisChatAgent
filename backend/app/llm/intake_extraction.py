"""Evidence-bound extraction of future questionnaire answers.

Only a small allowlist is eligible for automatic extraction. Every accepted value
must be high-confidence, quote an exact substring of the current patient response,
and pass the same validator used for direct patient answers.
"""

from typing import Any

from app.conversation.questionnaire import (
    load_questionnaire,
    question_applies,
    validate_answer,
)
from app.llm.factory import get_llm_provider


EXTRACTABLE_QUESTION_IDS = {"affected_eye", "symptom_onset", "symptom_pattern"}


def build_extraction_schema(question_ids: list[str]) -> dict[str, Any]:
    fields: dict[str, Any] = {}
    for question_id in question_ids:
        fields[question_id] = {
            "type": "object",
            "properties": {
                "value": {"type": ["string", "null"]},
                "evidence": {"type": ["string", "null"]},
                "confidence": {
                    "type": "string",
                    "enum": ["high", "medium", "low"],
                },
            },
            "required": ["value", "evidence", "confidence"],
            "additionalProperties": False,
        }
    return {
        "type": "object",
        "properties": {"fields": {"type": "object", "properties": fields,
            "required": question_ids, "additionalProperties": False}},
        "required": ["fields"],
        "additionalProperties": False,
    }


async def extract_future_answers(
    *,
    current_question_id: str,
    patient_response: str,
    existing_answers: dict[str, Any],
) -> dict[str, dict[str, Any]]:
    """Return only evidence-validated answers for eligible, later questions."""
    if not patient_response.strip():
        return {}

    provider = get_llm_provider()
    if provider.__class__.__name__ == "DisabledLLMProvider":
        return {}

    config = load_questionnaire()
    questions = config["questions"]
    positions = {item["id"]: index for index, item in enumerate(questions)}
    current_position = positions.get(current_question_id, -1)
    candidates = [
        item
        for item in questions
        if item["id"] in EXTRACTABLE_QUESTION_IDS
        and item["id"] not in existing_answers
        and positions[item["id"]] > current_position
        and question_applies(item, existing_answers)
    ]
    if not candidates:
        return {}

    candidate_ids = [item["id"] for item in candidates]
    expected_schema = build_extraction_schema(candidate_ids)
    extracted = await provider.extract_fields(
        conversation_context=[{"role": "user", "content": patient_response}],
        expected_schema=expected_schema,
    )
    fields = extracted.get("fields", {})
    accepted: dict[str, dict[str, Any]] = {}

    for question in candidates:
        item = fields.get(question["id"], {})
        value = item.get("value")
        evidence = item.get("evidence")
        confidence = item.get("confidence")

        if (
            confidence != "high"
            or not isinstance(value, str)
            or not value.strip()
            or not isinstance(evidence, str)
            or not evidence.strip()
            or evidence.casefold() not in patient_response.casefold()
        ):
            continue

        try:
            normalised, answer_status = validate_answer(question, value)
        except ValueError:
            continue

        if answer_status != "provided":
            continue

        accepted[question["id"]] = {
            "value": normalised,
            "status": "provided",
            "source": "llm_extraction",
            "evidence": evidence,
            "confidence": "high",
            "review_required": True,
        }

    return accepted
