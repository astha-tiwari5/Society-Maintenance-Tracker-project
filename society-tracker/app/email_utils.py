import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from .config import SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD, SMTP_FROM

logger = logging.getLogger(__name__)


def send_email(to_email: str, subject: str, body: str):
    """Send a plain-text email. Failures are logged, never raised."""
    if not SMTP_HOST or not SMTP_USER:
        logger.warning("SMTP not configured — skipping email to %s", to_email)
        return

    try:
        msg = MIMEMultipart()
        msg["From"] = SMTP_FROM or SMTP_USER
        msg["To"] = to_email
        msg["Subject"] = subject
        msg.attach(MIMEText(body, "plain"))

        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.ehlo()
            server.starttls()
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.sendmail(SMTP_FROM or SMTP_USER, to_email, msg.as_string())

        logger.info("Email sent to %s: %s", to_email, subject)
    except Exception as exc:
        logger.error("Failed to send email to %s — %s", to_email, exc)


def notify_status_change(
    resident_email: str,
    resident_name: str,
    complaint_id: int,
    new_status: str,
    note: str | None,
):
    subject = f"[Society Tracker] Complaint #{complaint_id} status updated"
    body = (
        f"Dear {resident_name},\n\n"
        f"Your complaint #{complaint_id} status has been updated to: {new_status}\n"
    )
    if note:
        body += f"\nNote from admin: {note}\n"
    body += "\nPlease log in to the Society Maintenance Tracker for details.\n\nRegards,\nSociety Admin"
    send_email(resident_email, subject, body)


def notify_important_notice(
    resident_email: str,
    resident_name: str,
    notice_title: str,
    notice_body: str,
):
    subject = f"[Society Tracker] Important Notice: {notice_title}"
    body = (
        f"Dear {resident_name},\n\n"
        f"An important notice has been posted:\n\n"
        f"Title: {notice_title}\n\n"
        f"{notice_body}\n\n"
        "Please log in to the Society Maintenance Tracker for more details.\n\nRegards,\nSociety Admin"
    )
    send_email(resident_email, subject, body)
