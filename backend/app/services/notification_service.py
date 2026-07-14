"""
Notification service: creates in-app notification rows and sends the
matching email. If SMTP is not configured (SMTP_HOST empty, the default for
local/demo environments), the email is logged to the console instead of
being sent — so the whole flow is still exercised end-to-end without
needing real mail credentials.
"""
import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Optional

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.models import Notification
from app.models.enums import NotificationType

logger = logging.getLogger("resolveai.notifications")
logging.basicConfig(level=logging.INFO)


def send_email(to_email: str, subject: str, body: str) -> bool:
    if not settings.SMTP_HOST:
        logger.info("[EMAIL - console fallback, SMTP not configured] To: %s | Subject: %s\n%s", to_email, subject, body)
        return True

    try:
        msg = MIMEMultipart()
        msg["From"] = settings.SMTP_FROM
        msg["To"] = to_email
        msg["Subject"] = subject
        msg.attach(MIMEText(body, "plain"))

        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
            server.starttls()
            if settings.SMTP_USERNAME:
                server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
            server.sendmail(settings.SMTP_FROM, [to_email], msg.as_string())
        return True
    except Exception:
        logger.exception("Failed to send email to %s", to_email)
        return False


def notify(
    db: Session,
    user_id: int,
    user_email: str,
    notif_type: NotificationType,
    title: str,
    message: str,
    related_ticket_id: Optional[int] = None,
) -> Notification:
    notification = Notification(
        user_id=user_id,
        type=notif_type,
        title=title,
        message=message,
        related_ticket_id=related_ticket_id,
    )
    db.add(notification)
    db.commit()
    db.refresh(notification)

    send_email(user_email, title, message)
    return notification
