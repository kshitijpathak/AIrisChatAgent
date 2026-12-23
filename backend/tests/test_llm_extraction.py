from app.llm.intake_extraction import extract_future_answers


class FakeProvider:
    async def extract_fields(self, *, conversation_context, expected_schema):
        patient_text = conversation_context[0]["content"]
        return {
            "fields": {
                "affected_eye": {
                    "value": "Right eye",
                    "evidence": "right eye",
                    "confidence": "high",
                },
                "symptom_onset": {
                    "value": "Yesterday",
                    "evidence": "yesterday",
                    "confidence": "high",
                },
                "symptom_pattern": {
                    "value": "Constantly",
                    "evidence": "constantly",
                    "confidence": "high",
                },
            }
        }


async def test_extraction_accepts_only_exact_evidence(monkeypatch) -> None:
    import app.llm.intake_extraction as extraction

    monkeypatch.setattr(extraction, "get_llm_provider", lambda: FakeProvider())
    answers = {
        "reason_for_visit": {
            "value": "I have an eye or vision concern",
            "status": "provided",
        }
    }

    result = await extraction.extract_future_answers(
        current_question_id="symptoms_description",
        patient_response="I have a concern in my right eye. It started yesterday.",
        existing_answers=answers,
    )

    assert result["affected_eye"]["value"] == "Right eye"
    assert result["symptom_onset"]["value"] == "Yesterday"
    assert "symptom_pattern" not in result


async def test_extraction_does_not_fill_fields_without_exact_evidence(monkeypatch) -> None:
    import app.llm.intake_extraction as extraction

    class UnsupportedProvider:
        async def extract_fields(self, *, conversation_context, expected_schema):
            return {
                "fields": {
                    "affected_eye": {
                        "value": "Left eye",
                        "evidence": "left eye",
                        "confidence": "high",
                    },
                    "symptom_onset": {
                        "value": "Last week",
                        "evidence": "last week",
                        "confidence": "high",
                    },
                    "symptom_pattern": {
                        "value": "Constantly",
                        "evidence": None,
                        "confidence": "high",
                    },
                }
            }

    monkeypatch.setattr(extraction, "get_llm_provider", lambda: UnsupportedProvider())
    answers = {
        "reason_for_visit": {
            "value": "I have an eye or vision concern",
            "status": "provided",
        }
    }

    result = await extraction.extract_future_answers(
        current_question_id="symptoms_description",
        patient_response="My right eye has bothered me since yesterday.",
        existing_answers=answers,
    )

    assert result == {}
