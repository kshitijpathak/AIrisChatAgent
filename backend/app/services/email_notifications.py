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
    context = ssl.create_default_context()
    if settings.smtp_use_ssl:
        with smtplib.SMTP_SSL(
            settings.smtp_host,
            settings.smtp_port,
            context=context,
            timeout=20,
        ) as server:
            if settings.smtp_username:
                server.login(settings.smtp_username, settings.smtp_password)
            server.send_message(message)
        return

    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=20) as server:
        server.ehlo()
        server.starttls(context=context)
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
) -> str:
    """Send a structured summary only; never include the raw conversation transcript."""
    if not all(
        (
            settings.smtp_host,
            settings.smtp_from,
            settings.intake_notification_email,
        )
    ):
        return "not_configured"

    message = EmailMessage()
    message["Subject"] = "AIris: completed patient intake"
    message["From"] = settings.smtp_from
    message["To"] = settings.intake_notification_email

    payload = {
        "intake_id": intake_id,
        "full_name": full_name,
        "date_of_birth": date_of_birth,
        "mobile_number": mobile_number,
        "email": email,
        "patient_reported_responses": structured_data,
        "review_required": True,
    }
    message.set_content(
        "A patient intake has been completed. Practice review is required.\n\n"
        + json.dumps(payload, indent=2, ensure_ascii=False)
    )

    try:
        await asyncio.to_thread(_send_sync, message)
    except (OSError, smtplib.SMTPException):
        # Avoid logging recipients, message content, patient details or credentials.
        logger.exception("AIris intake notification delivery failed.")
        return "failed"

    return "sent"
