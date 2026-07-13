import json
import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "data")
KNOWN_CONCERTS_FILE = os.path.join(DATA_DIR, "known_concerts.json")


def _concert_key(c: dict) -> str:
    return f"{c.get('event_name', '')}|{c.get('date', '')}|{c.get('venue', '')}"


def load_known_ids() -> set:
    if not os.path.exists(KNOWN_CONCERTS_FILE):
        return set()
    try:
        with open(KNOWN_CONCERTS_FILE) as f:
            return set(json.load(f).get("ids", []))
    except Exception:
        return set()


def save_known_concerts(concerts: list):
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(KNOWN_CONCERTS_FILE, "w") as f:
        json.dump({"ids": [_concert_key(c) for c in concerts]}, f)


def find_new_concerts(current: list) -> list:
    known = load_known_ids()
    return [c for c in current if _concert_key(c) not in known]


def send_concert_alert(new_concerts: list) -> bool:
    from backend.config import EMAIL_FROM, EMAIL_TO, SMTP_HOST, SMTP_PORT, SMTP_PASSWORD
    if not all([EMAIL_FROM, EMAIL_TO, SMTP_PASSWORD]):
        return False

    n = len(new_concerts)
    subject = f"🎵 {n} new concert{'s' if n != 1 else ''} near Mansfield, MA"

    rows = ""
    for c in new_concerts:
        loc = ", ".join(filter(None, [c.get("venue"), c.get("city"), c.get("state")]))
        link = f'<a href="{c["url"]}" style="color:#1DB954">Tickets ↗</a>' if c.get("url") else "—"
        rows += (
            f"<tr>"
            f"<td style='padding:8px;white-space:nowrap'>{c.get('date','TBD')}</td>"
            f"<td style='padding:8px;font-weight:600'>{c.get('event_name','')}</td>"
            f"<td style='padding:8px;color:#666'>{loc}</td>"
            f"<td style='padding:8px'>{link}</td>"
            f"</tr>"
        )

    html = f"""<html><body style="font-family:-apple-system,sans-serif;background:#f4f4f4;padding:20px">
<div style="max-width:620px;margin:0 auto;background:#fff;border-radius:10px;padding:28px;border:1px solid #eee">
  <h2 style="color:#1DB954;margin-top:0">New Concerts Near Mansfield, MA</h2>
  <p style="color:#555;margin-bottom:20px">New shows found for artists in your Music Discovery library:</p>
  <table width="100%" style="border-collapse:collapse;font-size:14px">
    <thead>
      <tr style="background:#f8f8f8;color:#333">
        <th style="padding:8px;text-align:left">Date</th>
        <th style="padding:8px;text-align:left">Event</th>
        <th style="padding:8px;text-align:left">Location</th>
        <th style="padding:8px;text-align:left">Link</th>
      </tr>
    </thead>
    <tbody>{rows}</tbody>
  </table>
</div></body></html>"""

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = EMAIL_FROM
    msg["To"] = EMAIL_TO
    msg.attach(MIMEText(html, "html"))

    try:
        with smtplib.SMTP(SMTP_HOST, int(SMTP_PORT)) as s:
            s.starttls()
            s.login(EMAIL_FROM, SMTP_PASSWORD)
            s.send_message(msg)
        return True
    except Exception as e:
        print(f"Concert alert email failed: {e}")
        return False
