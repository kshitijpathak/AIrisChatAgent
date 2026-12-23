from datetime import date

import pytest

from app.conversation.questionnaire import (
    first_question,
    load_questionnaire,
    next_question,
    validate_answer,
)


def test_questionnaire_has_unique_ids_and_first_question_is_notice() -> None:
    config = load_questionnaire()
    ids = [question["id"] for question in config["questions"]]

    assert len(ids) == len(set(ids))
    assert first_question()["id"] == "privacy_notice_acknowledged"


def test_routine_path_skips_symptom_questions() -> None:
    answers = {
        "privacy_notice_acknowledged": {
            "value": "I have read the privacy notice and wish to continue",
            "status": "provided",
        },
        "full_name": {"value": "Synthetic Patient", "status": "provided"},
        "date_of_birth": {"value": "1990-01-01", "status": "provided"},
        "mobile_number": {"value": "+447700900123", "status": "provided"},
        "email": {"value": "patient@example.test", "status": "provided"},
        "reason_for_visit": {"value": "Routine eye examination", "status": "provided"},
    }

    question = next_question(answers, "reason_for_visit")

    assert question is not None
    assert question["id"] == "last_eye_exam"


def test_symptom_path_asks_symptom_description() -> None:
    answers = {
        "privacy_notice_acknowledged": {
            "value": "I have read the privacy notice and wish to continue",
            "status": "provided",
        },
        "full_name": {"value": None, "status": "skipped"},
        "date_of_birth": {"value": None, "status": "skipped"},
        "mobile_number": {"value": None, "status": "skipped"},
        "email": {"value": None, "status": "skipped"},
        "reason_for_visit": {
            "value": "I have an eye or vision concern",
            "status": "provided",
        },
    }

    question = next_question(answers, "reason_for_visit")

    assert question is not None
    assert question["id"] == "symptoms_description"


def test_choice_answer_must_match_configured_option() -> None:
    question = next(
        item for item in load_questionnaire()["questions"]
        if item["id"] == "reason_for_visit"
    )

    with pytest.raises(ValueError, match="available options"):
        validate_answer(question, "I want a diagnosis")


def test_date_answer_is_normalised_and_future_dates_rejected() -> None:
    question = next(
        item for item in load_questionnaire()["questions"]
        if item["id"] == "date_of_birth"
    )

    value, answer_status = validate_answer(question, "1990-04-17")
    assert value == date(1990, 4, 17).isoformat()
    assert answer_status == "provided"

    with pytest.raises(ValueError, match="future"):
        validate_answer(question, "2999-01-01")


def test_optional_question_can_be_skipped_but_required_cannot() -> None:
    config = load_questionnaire()
    optional = next(item for item in config["questions"] if item["id"] == "full_name")
    required = next(item for item in config["questions"] if item["id"] == "reason_for_visit")

    assert validate_answer(optional, None, skip=True) == (None, "skipped")
    with pytest.raises(ValueError, match="needs an answer"):
        validate_answer(required, None, skip=True)


def test_unknown_answer_is_not_stored_as_a_factual_answer() -> None:
    question = next(
        item for item in load_questionnaire()["questions"]
        if item["id"] == "medical_conditions"
    )

    assert validate_answer(question, "I don't know") == (None, "not_known")
