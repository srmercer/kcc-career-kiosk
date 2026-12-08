# Career Pathways Kiosk (Prototype)

A touchscreen sign-in kiosk for a college visitor area. Visitors sign in, browse the
college's **6 career pathways (147 programs)**, save the programs they like, and get the
list emailed to them with a link to each program page.

> **Status: working prototype.** I built it as a student project to propose for possible
> use at Kankakee Community College. It is **not an official KCC product**. Program
> names and links come from the public kcc.edu website (as of 2026-11-18).

---

## What makes it interesting

- **Runs entirely on a cheap Android tablet.** No PC needed: the Python server runs on
  the tablet itself in **Termux** and serves the kiosk to the tablet's own browser.
- **Starts itself.** A Termux:Boot script starts SSH and the kiosk at power-on. Hands-off
  restart tested: everything is back about 3–4 minutes after power-on. If the server ever
  crashes, the boot script restarts it automatically.
- **Managed remotely over SSH** with key-only login (passwords refused), plus a
  one-command health check (`termux/test-kiosk.sh`).
- **Privacy by design.** After 90 seconds without a touch it asks "Are you still there?",
  then clears the screen so the next visitor never sees the last person's name or list.
- **Abuse-resistant email.** Emails can only contain programs from `data.json`, so the
  kiosk can't be used to send arbitrary content, and each address can get one email
  every 2 minutes.
- **No secrets in the repo.** The SMTP password comes from an environment variable or a
  `chmod 600` file on the device, never from `config.json`.
- **Fails safe.** If email can't be sent, the list is saved to an `outbox/` folder and the
  visitor still sees "saved".
- **All 147 program links were checked** to make sure each opens the right page.

## Architecture

```
┌──────────── Android tablet (Lenovo Tab E10) ────────────┐
│  Fully Kiosk Browser ──► http://127.0.0.1:8080           │
│                            │                             │
│  Termux: server.py (Python standard library only)        │
│    ├─ serves static/index.html + data.json               │
│    ├─ /api/signin  → visitors.csv                         │
│    └─ /api/email   → SMTP (or outbox/ if offline)         │
│  Termux:Boot → start-kiosk.sh (sshd + server at power-on) │
└──────────────────────────────────────────────────────────┘
```

| File | What it is |
|---|---|
| `server.py` | Serves the kiosk, records sign-ins, sends the emails |
| `config.json` | Host, port and SMTP settings (no password) |
| `static/index.html` | The kiosk screens (sized for 1280×800) |
| `static/data.json` | Pathways and programs |
| `termux/start-kiosk.sh` | Boot script: starts SSH and the kiosk |
| `termux/test-kiosk.sh` | Health check: page, sign-in and email endpoints |
| `TABLET-SETUP.md` | Step-by-step tablet setup (about 30 minutes) |

Created at runtime and **never committed**: `visitors.csv` (names and emails) and `outbox/`.

---

## Run it on a PC (for testing)

```
cd kcc-career-kiosk
python server.py
```

Open http://127.0.0.1:8080. To let another device on the Wi-Fi reach it, set `"host"`
to `"0.0.0.0"` in `config.json`, allow TCP port 8080 through the firewall, and open
`http://<this computer's IP>:8080` on the tablet.

## Run it on the tablet

Follow [TABLET-SETUP.md](TABLET-SETUP.md): install Termux from F-Droid, copy the folder,
install the boot script, then lock the browser to the kiosk page.

## Turn on real email

Until this is done, lists are saved to `outbox/` instead of sent.

1. Use an email account you're allowed to send from. For Gmail, turn on 2-Step
   Verification and create an **App Password**.
2. Fill in the `smtp` section of `config.json` (host, port, username, from address).
3. Provide the password outside the repo:
   - Windows: `setx KIOSK_SMTP_PASSWORD "the-app-password"`
   - Tablet: `echo 'the-app-password' > ~/.kiosk_smtp_password; chmod 600 ~/.kiosk_smtp_password`

The server prints `Email mode: SMTP` when email is live.

## Still to do

- [ ] A school-approved sending address, and a test from the venue's Wi-Fi (guest networks sometimes block outgoing email)
- [ ] Lock the tablet with Fully Kiosk Browser (staff PIN) and turn on Stay awake
- [ ] Replace the placeholder navy and gold colors (`--brand`, `--accent` in `index.html`) with the school's official colors
- [ ] Optional: a short description for each program

## Privacy note

`visitors.csv` holds names and email addresses. Keep it on a secure device, share it only
with the people who follow up with visitors, and delete old entries when they're no longer needed.
