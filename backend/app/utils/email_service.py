"""
backend/app/utils/email_service.py

Transactional SMTP email delivery for single-use password reset tokens.
Fails closed (explicitly disabled) unless ENABLE_PASSWORD_RESET_EMAIL=true
and SMTP_HOST is configured. Never logs raw reset tokens or SMTP secrets.
"""

import os
import smtplib
from email.message import EmailMessage


def is_password_reset_email_enabled() -> bool:
    """
    Return True only when password-reset email delivery is explicitly enabled
    AND an SMTP relay host is configured.
    """
    enabled = os.getenv("ENABLE_PASSWORD_RESET_EMAIL", "").strip().lower() == "true"
    smtp_host = os.getenv("SMTP_HOST", "").strip()
    return enabled and bool(smtp_host)


def send_password_reset_email(recipient_email: str, raw_token: str, ttl_minutes: int = 15) -> None:
    """
    Deliver a single-use password reset token via configured SMTP relay.
    Raises RuntimeError if email delivery is not configured, or smtplib.SMTPException on relay error.
    """
    if not is_password_reset_email_enabled():
        raise RuntimeError("Password reset email delivery is disabled (SMTP not configured).")

    smtp_host = os.getenv("SMTP_HOST", "").strip()
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_user = os.getenv("SMTP_USER", "").strip()
    smtp_password = os.getenv("SMTP_PASSWORD", "")
    smtp_from = os.getenv("SMTP_FROM", "noreply@communityskillbank.org").strip()
    use_ssl = os.getenv("SMTP_USE_SSL", "").strip().lower() == "true"
    use_tls = os.getenv("SMTP_USE_TLS", "true").strip().lower() != "false"
    app_url = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173").rstrip("/")

    msg = EmailMessage()
    msg["Subject"] = "Community Skill Bank — Single-Use Password Reset Token"
    msg["From"] = smtp_from
    msg["To"] = recipient_email
    msg.set_content(
        f"A password reset was requested for your Community Skill Bank account.\n\n"
        f"Single-Use Reset Token (expires in {ttl_minutes} minutes):\n"
        f"{raw_token}\n\n"
        f"Enter this token at {app_url}/login under Password Recovery.\n"
        f"If you did not request this reset, you may safely ignore this message.\n"
    )

    if use_ssl:
        with smtplib.SMTP_SSL(smtp_host, smtp_port, timeout=10) as client:
            if smtp_user:
                client.login(smtp_user, smtp_password)
            client.send_message(msg)
    else:
        with smtplib.SMTP(smtp_host, smtp_port, timeout=10) as client:
            if use_tls:
                client.starttls()
            if smtp_user:
                client.login(smtp_user, smtp_password)
            client.send_message(msg)
