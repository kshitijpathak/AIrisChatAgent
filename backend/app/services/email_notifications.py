"""Optional SMTP notification for completed patient intakes."""

import asyncio
import json
import logging
import smtplib
import ssl
from email.message import EmailMessage
from typing import Any

from app.core.config import settings

logger = logging.getLogger(__name__)


def _send_sync(message: EmailMessage) -> None:
    tls_context = ssl.create_default_context()
    if settings.smtp_use_ssl:
        with smtplib.SMTP_SSL(
            settings.smtp_host,
            settings.smtp_port,
            context=tls_context,
            timeout=20,
        ) as server:
            if settings.smtp_username:
                server.login(settings.smtp_username, settings.smtp_password)
            server.send_message(message)
        return

    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=20) as server:
        server.ehlo()
        server.starttls(context=tls_context)
        server.ehlo()
        if settings.smtp_username:
            server.login(settings.smtp_username, settings.smtp_password)
        server.send_message(message)


async def send_intake_notification(
    *,
    intake_id: str,
    full_name: str | None,
    date_of_birth: str | None,
    mobile_number: str | None,
    email: str | None,
    structured_data: dict[str, Any],
    clinical_summary: dict[str, Any],
) -> str:
    """Notify the practice; patient content is omitted unless separately approved."""
    if not all(
        (settings.smtp_host, settings.smtp_from, settings.intake_notification_email)
    ):
        return "not_configured"

    message = EmailMessage()
    message["Subject"] = "AIris: a patient intake is ready for review"
    message["From"] = settings.smtp_from
    message["To"] = settings.intake_notification_email

    if settings.email_include_patient_data and settings.email_data_sharing_approved:
        payload = {
            "intake_id": intake_id,
            "full_name": full_name,
            "date_of_birth": date_of_birth,
            "mobile_number": mobile_number,
            "email": email,
            "patient_reported_responses": structured_data,
            "draft_summary": clinical_summary,
            "review_required": True,
        }
        body = (
            "A patient intake has been completed. Practice review is required.\n\n"
            + json.dumps(payload, indent=2, ensure_ascii=False)
        )
    elif settings.email_include_patient_data and not settings.email_data_sharing_approved:
        return "not_configured"
    else:
        body = (
            "A patient intake has been completed and is ready for practice review.\n\n"
            f"Intake reference: {intake_id}\n"
            "Open the protected AIris Practice Dashboard to view the record."
        )

    message.set_content(body)

    try:
        await asyncio.to_thread(_send_sync, message)
    except (OSError, smtplib.SMTPException):
        # Avoid logging recipients, message content, patient details or credentials.
        logger.warning("AIris intake notification delivery failed.")
        return "failed"

    return "sent"
