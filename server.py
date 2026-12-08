"""KCC Career Pathways kiosk server.

Serves the kiosk page to the tablet, records sign-ins, and emails each
visitor the list of programs they saved.

Run:   python server.py
Then on the tablet open:  http://<this computer's IP>:8080

Email settings live in config.json. The SMTP password is NOT stored there;
put it in the KIOSK_SMTP_PASSWORD environment variable. Until SMTP is set
up, emails are saved as .eml files in the outbox folder instead of sent.
"""

import csv
import html
import json
import os
import re
import smtplib
import ssl
import threading
import time
from datetime import datetime
from email.message import EmailMessage
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

BASE = Path(__file__).resolve().parent
STATIC = BASE / "static"
OUTBOX = BASE / "outbox"
LOG_FILE = BASE / "visitors.csv"
PROGRAM_BASE_URL = "https://www.kcc.edu/academics/programs"

# utf-8-sig also accepts files saved by Notepad with a byte-order mark
CONFIG = json.loads((BASE / "config.json").read_text(encoding="utf-8-sig"))
DATA = json.loads((STATIC / "data.json").read_text(encoding="utf-8-sig"))

# slug -> (pathway, program name, credential, url), built from our own data so
# the kiosk can only ever email real KCC program links.
PROGRAMS = {}
for pathway in DATA["pathways"]:
    for group in pathway["groups"]:
        for name, credential, slug in group["programs"]:
            url = f"{PROGRAM_BASE_URL}/{pathway['id']}/{slug}/"
            PROGRAMS[slug] = (pathway["name"], name, credential, url)

EMAIL_RE = re.compile(r"^[^@\s<>\"']+@[^@\s<>\"']+\.[A-Za-z]{2,}$")
RESEND_SECONDS = 120          # one email per address every 2 minutes
recent_sends = {}
lock = threading.Lock()


def clean_name(value):
    value = " ".join(str(value or "").split())
    return value[:60]


def log_visit(action, name, email, programs=""):
    new_file = not LOG_FILE.exists()
    with lock, LOG_FILE.open("a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if new_file:
            writer.writerow(["time", "action", "name", "email", "programs"])
        writer.writerow([datetime.now().isoformat(timespec="seconds"), action, name, email, programs])


def build_email(name, address, slugs):
    college = DATA["college"]
    by_pathway = {}
    for slug in slugs:
        pathway, prog, cred, url = PROGRAMS[slug]
        by_pathway.setdefault(pathway, []).append((prog, cred, url))

    first = name.split()[0] if name else "there"
    text = [f"Hi {first},", "", f"Here are the {college['name']} programs you saved at the career kiosk.", ""]
    rows = []
    for pathway, items in by_pathway.items():
        text.append(pathway.upper())
        rows.append(f'<h3 style="margin:20px 0 6px;color:#0b3d6e">{html.escape(pathway)}</h3><ul style="margin:0;padding-left:20px">')
        for prog, cred, url in items:
            text.append(f"  - {prog} ({cred}): {url}")
            rows.append(f'<li style="margin:4px 0"><a href="{url}">{html.escape(prog)}</a> <span style="color:#666">({html.escape(cred)})</span></li>')
        rows.append("</ul>")
        text.append("")

    text.append("NEXT STEPS")
    links_html = []
    for label, url in college["links"]:
        text.append(f"  - {label}: {url}")
        links_html.append(f'<li style="margin:4px 0"><a href="{url}">{html.escape(label)}</a></li>')
    text += ["", f"Questions? Call {college['phone']}.", college["address"]]

    body_html = f"""<div style="font-family:Arial,sans-serif;font-size:15px;color:#222;max-width:600px">
<p>Hi {html.escape(first)},</p>
<p>Here are the {html.escape(college['name'])} programs you saved at the career kiosk. Tap any program to read more.</p>
{''.join(rows)}
<h3 style="margin:24px 0 6px;color:#0b3d6e">Next steps</h3><ul style="margin:0;padding-left:20px">{''.join(links_html)}</ul>
<p style="margin-top:24px">Questions? Call {html.escape(college['phone'])}.<br>{html.escape(college['address'])}</p>
<p style="color:#888;font-size:12px">You received this because you entered this email address at a career pathways kiosk.</p>
</div>"""

    msg = EmailMessage()
    smtp = CONFIG["smtp"]
    msg["Subject"] = CONFIG.get("email_subject", "Your saved career pathways")
    sender = smtp.get("from_address") or smtp.get("username") or "kiosk@localhost"
    msg["From"] = f"{smtp.get('from_name', 'Career Kiosk')} <{sender}>"
    msg["To"] = address
    msg.set_content("\n".join(text))
    msg.add_alternative(body_html, subtype="html")
    return msg


def save_to_outbox(msg):
    OUTBOX.mkdir(exist_ok=True)
    path = OUTBOX / f"{datetime.now():%Y%m%d-%H%M%S}-{msg['To'].replace('@', '_at_')}.eml"
    path.write_bytes(bytes(msg))
    return "outbox"


def send_email(msg):
    """Send through SMTP. Save to the outbox if SMTP isn't set up, or if
    sending fails (for example the Wi-Fi is down or blocks email)."""
    smtp = CONFIG["smtp"]
    password = os.environ.get("KIOSK_SMTP_PASSWORD", "")
    if not smtp.get("host") or not password:
        return save_to_outbox(msg)
    try:
        smtp_send(msg, smtp, password)
        return "sent"
    except (smtplib.SMTPException, OSError) as e:
        print("Email failed, saved to outbox instead:", e)
        return save_to_outbox(msg)


def smtp_send(msg, smtp, password):
    context = ssl.create_default_context()
    if smtp.get("use_ssl"):
        with smtplib.SMTP_SSL(smtp["host"], smtp.get("port", 465), context=context, timeout=20) as s:
            s.login(smtp["username"], password)
            s.send_message(msg)
    else:
        with smtplib.SMTP(smtp["host"], smtp.get("port", 587), timeout=20) as s:
            s.starttls(context=context)
            s.login(smtp["username"], password)
            s.send_message(msg)


class KioskHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(STATIC), **kwargs)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, format, *args):
        pass

    def reply(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def read_json(self):
        length = int(self.headers.get("Content-Length", 0))
        if length > 20000:
            raise ValueError("too large")
        return json.loads(self.rfile.read(length) or b"{}")

    def do_POST(self):
        try:
            data = self.read_json()
        except (ValueError, json.JSONDecodeError):
            self.reply(400, {"ok": False, "error": "Bad request."})
            return
        name = clean_name(data.get("name"))
        email = str(data.get("email", "")).strip().lower()[:120]
        if not name or not EMAIL_RE.match(email):
            self.reply(400, {"ok": False, "error": "Please enter your name and a valid email."})
            return

        if self.path == "/api/signin":
            log_visit("signin", name, email)
            print(f"Sign-in: {name} <{email}>")
            self.reply(200, {"ok": True})

        elif self.path == "/api/email":
            slugs = [s for s in dict.fromkeys(data.get("programs", [])) if s in PROGRAMS][:60]
            if not slugs:
                self.reply(400, {"ok": False, "error": "Save at least one program first."})
                return
            with lock:
                last = recent_sends.get(email, 0)
                if time.time() - last < RESEND_SECONDS:
                    self.reply(429, {"ok": False, "error": "We just sent your list. Please check your inbox."})
                    return
                recent_sends[email] = time.time()
            try:
                mode = send_email(build_email(name, email, slugs))
            except OSError as e:          # couldn't even save to the outbox
                print("Email failed:", e)
                with lock:
                    recent_sends.pop(email, None)
                self.reply(502, {"ok": False, "error": "Sorry, the email couldn't be sent. Please ask a staff member."})
                return
            log_visit("emailed" if mode == "sent" else "saved-to-outbox", name, email, "; ".join(slugs))
            print(f"List for {email}: {len(slugs)} programs ({mode})")
            self.reply(200, {"ok": True, "mode": mode})
        else:
            self.reply(404, {"ok": False, "error": "Not found."})


if __name__ == "__main__":
    import functools, builtins
    print = functools.partial(builtins.print, flush=True)  # show messages right away
    port = CONFIG.get("port", 8080)
    mode = "SMTP" if CONFIG["smtp"].get("host") and os.environ.get("KIOSK_SMTP_PASSWORD") else "OUTBOX (emails saved to the outbox folder, not sent)"
    # "127.0.0.1" = only this device can open the kiosk (use on the tablet).
    # "0.0.0.0"   = other devices on the Wi-Fi can open it (use on a PC server).
    host = CONFIG.get("host", "127.0.0.1")
    print(f"KCC kiosk running at http://{'127.0.0.1' if host == '127.0.0.1' else '<this device IP>'}:{port}  Email mode: {mode}")
    print(f"{len(PROGRAMS)} programs loaded. Press Ctrl+C to stop.")
    ThreadingHTTPServer((host, port), KioskHandler).serve_forever()
