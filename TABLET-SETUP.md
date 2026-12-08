# Run the KCC Kiosk on the Lenovo Tablet (No PC Needed)

The whole kiosk runs on the tablet. The location's Wi-Fi is only used to send
the emails. If the Wi-Fi is down or blocks email, lists are saved on the tablet
(in `outbox`) and the visitor still sees "Your list was saved".

Tablet: Lenovo Tab E10 (TB-X104F). Takes about 30 minutes.

## 1. Install the apps (tablet browser)

1. Go to **f-droid.org** and install **F-Droid** (allow "install unknown apps" if asked).
2. In F-Droid, install **Termux** and **Termux:Boot**.
3. Open **Termux:Boot** once, then close it (this lets it start things at power-on).
4. Install **Fully Kiosk Browser** (Google Play, or fully-kiosk.com).

## 2. Set up Termux (in the Termux app)

```
pkg update
pkg install python
termux-setup-storage
```

Tap **Allow** when it asks for storage access.

## 3. Copy the kiosk onto the tablet

**Easiest - USB cable:**
1. Plug the tablet into the PC. On the tablet, pull down the notification and choose **File transfer**.
2. On the PC, copy the whole `kcc-kiosk` folder into the tablet's **Download** folder.
3. In Termux:
   ```
   cp -r ~/storage/downloads/kcc-kiosk ~/
   ```

(Or, once SSH is set up, Claude can copy it over the Wi-Fi.)

## 4. Test it

```
cd ~/kcc-kiosk
python server.py
```

Open Chrome on the tablet and go to **http://127.0.0.1:8080**. The welcome
screen should appear. Go back to Termux and press **Ctrl+C** (Volume Down + C)
to stop it.

## 5. Start it automatically when the tablet turns on

```
mkdir -p ~/.termux/boot
cp ~/kcc-kiosk/termux/start-kiosk.sh ~/.termux/boot/
chmod +x ~/.termux/boot/start-kiosk.sh
```

Then stop Android from putting Termux to sleep:
**Settings > Apps > Termux > Battery > Battery optimization > Don't optimize**
(on some versions: **Settings > Battery > Battery optimization > All apps > Termux**).

Restart the tablet. After a minute, http://127.0.0.1:8080 should open by itself.

## 6. Lock the tablet to the kiosk (Fully Kiosk Browser)

- **Start URL:** `http://127.0.0.1:8080`
- **Start on boot:** on
- **Kiosk mode:** on, with a PIN only staff know
- **Reload on error / when connection returns:** on (covers the few seconds
  before the server starts after a restart)

Also: **Developer options > Stay awake** on, keep the tablet plugged in,
and turn off notifications.

## 7. Turn on email

1. Edit `~/kcc-kiosk/config.json` with the email account settings (see README.md):
   ```
   nano ~/kcc-kiosk/config.json
   ```
2. Save the account's app password on the tablet (only Termux can read it):
   ```
   echo 'the-app-password' > ~/.kiosk_smtp_password
   chmod 600 ~/.kiosk_smtp_password
   ```
3. Restart the tablet, then send yourself a test list from the kiosk.

**Test at the location.** Some guest or school Wi-Fi blocks outgoing email.
If your test email doesn't arrive, check `~/kcc-kiosk/server.log` and ask the
location's IT staff to allow port 587, or use their own mail server.

## Getting the sign-in list off the tablet

```
cp ~/kcc-kiosk/visitors.csv ~/storage/downloads/
```

Then copy it from the tablet's Download folder to the PC with the USB cable.
Delete old copies from Download afterwards; it holds visitors' names and emails.

## Lists that couldn't be emailed

They're in `~/kcc-kiosk/outbox` as `.eml` files. Copy them to the PC the same
way and open them in Outlook or Thunderbird to forward them.

## Running it on a PC instead

To serve the kiosk from a PC to tablets on the same Wi-Fi, change `"host"` in
`config.json` from `"127.0.0.1"` to `"0.0.0.0"` and follow README.md.
