from dataclasses import dataclass
from email.message import EmailMessage
import smtplib

from app.config import settings


@dataclass(frozen=True)
class EmailDeliveryResult:
    mode: str
    dev_link: str
    sent: bool


def build_auth_link(path: str, token: str) -> str:
    base_url = settings.app_public_url.rstrip("/")
    return f"{base_url}{path}?token={token}"


def deliver_auth_email(*, to_email: str, subject: str, body: str, dev_link: str) -> EmailDeliveryResult:
    mode = settings.auth_email_mode.strip().lower() or "dev"
    if mode == "dev":
        print(f"[auth-email:dev] to={to_email} subject={subject} link={dev_link}")
        return EmailDeliveryResult(mode=mode, dev_link=dev_link, sent=False)

    if mode == "smtp":
        _send_smtp_email(to_email=to_email, subject=subject, body=body)
        return EmailDeliveryResult(mode=mode, dev_link="", sent=True)

    raise ValueError("Unsupported auth email mode")


def _send_smtp_email(*, to_email: str, subject: str, body: str) -> None:
    if not settings.smtp_host:
        raise ValueError("SMTP host is not configured")

    message = EmailMessage()
    message["From"] = settings.smtp_from_email
    message["To"] = to_email
    message["Subject"] = subject
    message.set_content(body)

    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15) as smtp:
        if settings.smtp_use_tls:
            smtp.starttls()
        if settings.smtp_username:
            smtp.login(settings.smtp_username, settings.smtp_password)
        smtp.send_message(message)
