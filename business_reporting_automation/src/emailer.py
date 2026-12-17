import os
import smtplib
import logging
from email.message import EmailMessage
from pathlib import Path


def email_client_package(zip_path: Path, client_config: dict):
    if os.getenv("EMAIL_ENABLED", "false").lower() != "true":
        logging.warning("Email disabled. Set EMAIL_ENABLED=true in .env to enable.")
        return False

    recipient = client_config.get("recipient_email", "").strip()
    if not recipient:
        logging.warning("No recipient_email configured for %s", client_config.get("client_name"))
        return False

    host = os.getenv("SMTP_HOST", "")
    port = int(os.getenv("SMTP_PORT", "465"))
    username = os.getenv("SMTP_USERNAME", "")
    password = os.getenv("SMTP_PASSWORD", "")
    sender = os.getenv("SENDER_EMAIL", username)

    if not all([host, username, password, sender]):
        raise RuntimeError("SMTP configuration incomplete. Check .env.")

    message = EmailMessage()
    message["Subject"] = f"Business reports - {client_config.get('client_name', 'Client')}"
    message["From"] = sender
    message["To"] = recipient
    message.set_content(
        f"Hello {client_config.get('client_name', 'Client')},\n\n"
        "Please find attached your generated monthly and annual business reports.\n\n"
        "Regards,\nBusiness Reporting Automation"
    )

    with zip_path.open("rb") as f:
        message.add_attachment(
            f.read(), maintype="application", subtype="zip",
            filename=zip_path.name
        )

    with smtplib.SMTP_SSL(host, port, timeout=30) as server:
        server.login(username, password)
        server.send_message(message)

    logging.info("Email accepted by SMTP server for %s", recipient)
    return True
