"""Sending e-mail through an SMTP server (e.g. Gmail, QQ Mail, Outlook).

Configured in .env (MAIL_SERVER, MAIL_PORT, MAIL_USERNAME, MAIL_PASSWORD, MAIL_FROM, MAIL_USE_SSL).
When MAIL_SERVER is empty the site runs in demo mode: nothing is sent and the page shows the
message instead, so the feature can be shown in class without a mail account.
"""
import smtplib
import ssl
from email.message import EmailMessage


def mail_enabled(config):
    return bool(config.get("MAIL_SERVER"))


def send_mail(config, to, subject, text):
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = config.get("MAIL_FROM") or config.get("MAIL_USERNAME")
    msg["To"] = to
    msg.set_content(text)
    host, port = config["MAIL_SERVER"], int(config.get("MAIL_PORT") or 587)
    context = ssl.create_default_context()
    if config.get("MAIL_USE_SSL"):
        server = smtplib.SMTP_SSL(host, port, context=context, timeout=15)
    else:
        server = smtplib.SMTP(host, port, timeout=15)
        server.starttls(context=context)
    with server:
        if config.get("MAIL_USERNAME"):
            server.login(config["MAIL_USERNAME"], config.get("MAIL_PASSWORD") or "")
        server.send_message(msg)
