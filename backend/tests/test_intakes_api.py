import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="module")
def client():
    # Keep one TestClient event loop for the module because the app uses a shared
    # async SQLAlchemy engine and connection pool.
    with TestClient(app) as test_client:
        yield test_client


def test_routine_intake_skips_symptom_branch_and_can_be_cancelled(
    client: TestClient,
) -> None:
    created = client.post("/api/v1/intakes")
    assert created.status_code == 201
    intake_id = created.json()["intake_id"]
    assert created.json()["current_question"]["id"] == "privacy_notice_acknowledged"

    accepted = client.post(
        f"/api/v1/intakes/{intake_id}/messages",
        json={"message": "I have read the privacy notice and wish to continue"},
    )
    assert accepted.status_code == 200
    assert accepted.json()["current_question"]["id"] == "full_name"

    for expected_next in ["date_of_birth", "mobile_number", "email", "reason_for_visit"]:
        skipped = client.post(
            f"/api/v1/intakes/{intake_id}/messages",
            json={"skip": True},
        )
        assert skipped.status_code == 200
        assert skipped.json()["current_question"]["id"] == expected_next

    reason = client.post(
        f"/api/v1/intakes/{intake_id}/messages",
        json={"message": "Routine eye examination"},
    )
    assert reason.status_code == 200
    assert reason.json()["current_question"]["id"] == "last_eye_exam"
    assert reason.json()["structured_data"]["symptoms_description"]["status"] == "not_applicable"

    cancelled = client.post(f"/api/v1/intakes/{intake_id}/cancel")
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"


def test_symptom_path_asks_symptom_questions(client: TestClient) -> None:
    created = client.post("/api/v1/intakes")
    intake_id = created.json()["intake_id"]

    accepted = client.post(
        f"/api/v1/intakes/{intake_id}/messages",
        json={"message": "I have read the privacy notice and wish to continue"},
    )
    assert accepted.status_code == 200

    for _ in range(4):
        response = client.post(
            f"/api/v1/intakes/{intake_id}/messages",
            json={"skip": True},
        )
        assert response.status_code == 200

    reason = client.post(
        f"/api/v1/intakes/{intake_id}/messages",
        json={"message": "I have an eye or vision concern"},
    )
    assert reason.status_code == 200
    assert reason.json()["current_question"]["id"] == "symptoms_description"

    cancelled = client.post(f"/api/v1/intakes/{intake_id}/cancel")
    assert cancelled.status_code == 200


def test_declining_privacy_notice_stops_intake(client: TestClient) -> None:
    created = client.post("/api/v1/intakes")
    intake_id = created.json()["intake_id"]

    declined = client.post(
        f"/api/v1/intakes/{intake_id}/messages",
        json={"message": "I do not wish to continue"},
    )
    assert declined.status_code == 200
    assert declined.json()["status"] == "declined"
    assert declined.json()["current_question"] is None

    repeated = client.post(
        f"/api/v1/intakes/{intake_id}/messages",
        json={"message": "Continue"},
    )
    assert repeated.status_code == 409


def test_invalid_choice_does_not_advance_question(client: TestClient) -> None:
    created = client.post("/api/v1/intakes")
    intake_id = created.json()["intake_id"]

    invalid = client.post(
        f"/api/v1/intakes/{intake_id}/messages",
        json={"message": "I want a diagnosis"},
    )
    assert invalid.status_code == 422

    retry = client.post(
        f"/api/v1/intakes/{intake_id}/messages",
        json={"message": "I have read the privacy notice and wish to continue"},
    )
    assert retry.status_code == 200
    assert retry.json()["current_question"]["id"] == "full_name"

    client.post(f"/api/v1/intakes/{intake_id}/cancel")
