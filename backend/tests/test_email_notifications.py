from app.core.config import settings
from app.services import email_notifications


async def test_default_email_contains_only_intake_reference(monkeypatch) -> None:
    captured = []
    monkeypatch.setattr(settings, "smtp_host", "smtp.example.test")
    monkeypatch.setattr(settings, "smtp_from", "notifications@example.test")
    monkeypatch.setattr(settings, "intake_notification_email", "practice@example.test")
    monkeypatch.setattr(settings, "smtp_username", "")
    monkeypatch.setattr(settings, "smtp_password", "")
    monkeypatch.setattr(settings, "smtp_use_ssl", False)
    monkeypatch.setattr(settings, "email_include_patient_data", False)
    monkeypatch.setattr(settings, "email_data_sharing_approved", False)
    monkeypatch.setattr(email_notifications, "_send_sync", lambda message: captured.append(message))

    status = await email_notifications.send_intake_notification(
        intake_id="synthetic-intake-id",
        full_name="Synthetic Patient",
        date_of_birth="1990-01-01",
        mobile_number="+447700900123",
        email="patient@example.test",
        structured_data={"symptom_description": {"value": "synthetic symptom"}},
        clinical_summary={"summary": "synthetic summary"},
    )

    assert status == "sent"
    body = captured[0].get_content()
    assert "synthetic-intake-id" in body
    assert "Synthetic Patient" not in body
    assert "synthetic symptom" not in body
    assert "patient@example.test" not in body


async def test_patient_data_email_requires_separate_approval(monkeypatch) -> None:
    monkeypatch.setattr(settings, "smtp_host", "smtp.example.test")
    monkeypatch.setattr(settings, "smtp_from", "notifications@example.test")
    monkeypatch.setattr(settings, "intake_notification_email", "practice@example.test")
    monkeypatch.setattr(settings, "email_include_patient_data", True)
    monkeypatch.setattr(settings, "email_data_sharing_approved", False)

    status = await email_notifications.send_intake_notification(
        intake_id="synthetic-intake-id",
        full_name="Synthetic Patient",
        date_of_birth="1990-01-01",
        mobile_number="+447700900123",
        email="patient@example.test",
        structured_data={},
        clinical_summary={},
    )

    assert status == "not_configured"
