"""
Step 8 — Remote Alerts & Notifications (Telegram, Twilio SMS/WhatsApp, Email)
Configure credentials via environment variables before running in production.
"""

import json
import os
import smtplib
import urllib.parse
import urllib.request
from email.message import EmailMessage


def format_theft_alert(vehicle_id: str, reason: str, lat: float, lon: float, speed: float) -> str:
    maps_url = f"https://maps.google.com/?q={lat:.6f},{lon:.6f}"
    return (
        f"[ALERT] {vehicle_id}: {reason}\n"
        f"Speed: {speed:.1f} km/h\n"
        f"Location: {maps_url}"
    )


def send_telegram_alert(message: str) -> dict:
    """Send alert via Telegram Bot API using TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID."""
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        return {"ok": False, "skipped": True, "reason": "Missing TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID"}

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    data = urllib.parse.urlencode({"chat_id": chat_id, "text": message}).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST")
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read().decode("utf-8"))


def send_twilio_alert(message: str, whatsapp: bool = False) -> dict:
    """Send SMS or WhatsApp alert via Twilio REST API."""
    sid = os.environ.get("TWILIO_ACCOUNT_SID")
    token = os.environ.get("TWILIO_AUTH_TOKEN")
    from_num = os.environ.get("TWILIO_FROM_NUMBER")
    to_num = os.environ.get("OWNER_PHONE_NUMBER")
    if not all([sid, token, from_num, to_num]):
        return {"ok": False, "skipped": True, "reason": "Missing Twilio environment variables"}

    if whatsapp:
        from_num = f"whatsapp:{from_num}"
        to_num = f"whatsapp:{to_num}"

    url = f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json"
    data = urllib.parse.urlencode({"From": from_num, "To": to_num, "Body": message}).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST")
    import base64

    auth = base64.b64encode(f"{sid}:{token}".encode("utf-8")).decode("ascii")
    req.add_header("Authorization", f"Basic {auth}")
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read().decode("utf-8"))


def send_email_alert(subject: str, message: str) -> dict:
    """Send email alert via SMTP using SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASS, OWNER_EMAIL."""
    host = os.environ.get("SMTP_HOST")
    port = int(os.environ.get("SMTP_PORT", "587"))
    user = os.environ.get("SMTP_USER")
    password = os.environ.get("SMTP_PASS")
    to_email = os.environ.get("OWNER_EMAIL")
    if not all([host, user, password, to_email]):
        return {"ok": False, "skipped": True, "reason": "Missing SMTP environment variables"}

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = user
    msg["To"] = to_email
    msg.set_content(message)

    with smtplib.SMTP(host, port, timeout=10) as server:
        server.starttls()
        server.login(user, password)
        server.send_message(msg)
    return {"ok": True}
