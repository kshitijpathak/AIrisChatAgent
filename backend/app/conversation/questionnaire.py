"""Deterministic question selection and answer validation.

The question content lives in config/screening_questions.json. This module
controls progression only; it does not diagnose or assign clinical urgency.
"""

import json
import re
from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.core.config import PROJECT_ROOT


QUESTIONNAIRE_CANDIDATES = (
    PROJECT_ROOT / "config" / "screening_questions.json",
    Path(__file__).resolve().parents[2] / "config" / "screening_questions.json",
)
QUESTIONNAIRE_PATH = next(
    (candidate for candidate in QUESTIONNAIRE_CANDIDATES if candidate.is_file()),
    QUESTIONNAIRE_CANDIDATES[0],
)


@lru_cache(maxsize=1)
def load_questionnaire() -> dict[str, Any]:
    """Load and validate the question configuration once per process."""
    try:
        config = json.loads(QUESTIONNAIRE_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError("Unable to load the patient questionnaire configuration.") from exc

    questions = config.get("questions")
    if not isinstance(questions, list) or not questions:
        raise RuntimeError("The questionnaire must contain a non-empty questions list.")

    identifiers: set[str] = set()
    for question in questions:
        required_keys = {"id", "section", "type", "prompt", "required", "allow_skip"}
        if not required_keys.issubset(question):
            raise RuntimeError(f"Question is missing required keys: {question!r}")
        question_id = question["id"]
        if not isinstance(question_id, str) or question_id in identifiers:
            raise RuntimeError(f"Question IDs must be unique strings: {question_id!r}")
        identifiers.add(question_id)
        if question["type"] not in {"text", "date", "tel", "email", "choice", "textarea"}:
            raise RuntimeError(f"Unsupported question type for {question_id}.")
        if question["type"] == "choice" and not question.get("options"):
            raise RuntimeError(f"Choice question {question_id} has no options.")

    positions = {question["id"]: index for index, question in enumerate(questions)}
    for question in questions:
        condition = question.get("when")
        if condition:
            condition_field = condition.get("field")
            if condition_field not in identifiers:
                raise RuntimeError(
                    f"Question {question['id']} refers to unknown condition field."
                )
            if positions[condition_field] >= positions[question["id"]]:
                raise RuntimeError(
                    f"Condition for {question['id']} must refer to an earlier question."
                )

    return config


def public_question(question: dict[str, Any] | None) -> dict[str, Any] | None:
    """Return only the fields required by the patient-facing widget."""
    if question is None:
        return None
    return {
        "id": question["id"],
        "section": question["section"],
        "type": question["type"],
        "prompt": question["prompt"],
        "required": question["required"],
        "allow_skip": question["allow_skip"],
        "options": question.get("options", []),
    }


def answer_value(answers: dict[str, Any], question_id: str) -> Any:
    """Read the value from the common structured answer envelope."""
    answer = answers.get(question_id)
    if isinstance(answer, dict):
        return answer.get("value")
    return answer


def question_applies(question: dict[str, Any], answers: dict[str, Any]) -> bool:
    condition = question.get("when")
    if not condition:
        return True
    return answer_value(answers, condition["field"]) == condition["equals"]


def first_question() -> dict[str, Any]:
    return load_questionnaire()["questions"][0]


def get_question(question_id: str | None) -> dict[str, Any] | None:
    if question_id is None:
        return None
    return next(
        (item for item in load_questionnaire()["questions"] if item["id"] == question_id),
        None,
    )


def next_question(
    answers: dict[str, Any],
    after_question_id: str | None,
) -> dict[str, Any] | None:
    """Find the next applicable unanswered question in configured order."""
    questions = load_questionnaire()["questions"]
    start_index = 0
    if after_question_id:
        for index, item in enumerate(questions):
            if item["id"] == after_question_id:
                start_index = index + 1
                break

    for question in questions[start_index:]:
        if question["id"] in answers:
            continue
        if question_applies(question, answers):
            return question
    return None


def validate_answer(
    question: dict[str, Any],
    message: str | None,
    *,
    skip: bool = False,
) -> tuple[Any, str]:
    """Validate one response and return (normalised value, answer status)."""
    if skip:
        if not question["allow_skip"] or question["required"]:
            raise ValueError("This question needs an answer before you can continue.")
        return None, "skipped"

    value = (message or "").strip()
    if not value:
        raise ValueError("Please enter a response or use the skip option.")
    if len(value) > 4000:
        raise ValueError("Please keep your response under 4,000 characters.")

    field_limits = {"full_name": 200, "mobile_number": 32, "email": 254}
    field_limit = field_limits.get(question["id"])
    if field_limit and len(value) > field_limit:
        raise ValueError(f"Please keep this response under {field_limit} characters.")

    if question["type"] == "choice":
        options = question.get("options", [])
        matching = next(
            (option for option in options if option.casefold() == value.casefold()),
            None,
        )
        if matching is None:
            raise ValueError("Please select one of the available options.")
        value = matching

    elif value.casefold() in {"prefer not to say", "i do not know", "i don't know", "not sure"}:
        if not question["allow_skip"] or question["required"]:
            raise ValueError("This question needs an answer before you can continue.")
        status = "declined" if value.casefold() == "prefer not to say" else "not_known"
        return None, status

    elif question["type"] == "date":
        try:
            parsed = date.fromisoformat(value)
        except ValueError as exc:
            raise ValueError("Please enter your date in YYYY-MM-DD format.") from exc
        if parsed > date.today():
            raise ValueError("Date of birth cannot be in the future.")
        value = parsed.isoformat()

    elif question["type"] == "email":
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value):
            raise ValueError("Please enter a valid email address.")

    elif question["type"] == "tel":
        digits = re.sub(r"\D", "", value)
        if not 7 <= len(digits) <= 15:
            raise ValueError("Please enter a valid telephone number.")

    return value, "provided"


def section_stage(section: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", section.casefold()).strip("_")
