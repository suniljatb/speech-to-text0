import logging
import smtplib
from email.message import EmailMessage

from app.config import get_settings

settings = get_settings()
logger = logging.getLogger(__name__)


def send_login_otp_email(recipient: str, otp_code: str, expires_in_minutes: int) -> None:
    if not settings.smtp_host or not settings.smtp_from_email:
        logger.warning("SMTP is not configured. OTP for %s is %s", recipient, otp_code)
        return

    message = EmailMessage()
    message["Subject"] = "Your Speech AI login verification code"
    message["From"] = settings.smtp_from_email
    message["To"] = recipient
    message.set_content(
        f"Use this one-time verification code to complete your login: {otp_code}\n"
        f"This code expires in {expires_in_minutes} minutes."
    )

    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=30) as smtp:
        if settings.smtp_use_tls:
            smtp.starttls()
        if settings.smtp_username and settings.smtp_password:
            smtp.login(settings.smtp_username, settings.smtp_password)
        smtp.send_message(message)
