#!/data/data/com.termux/files/usr/bin/sh
# Starts the KCC kiosk server on the tablet.
# Copy this file to ~/.termux/boot/ to start the kiosk automatically
# when the tablet turns on (needs the Termux:Boot app from F-Droid).

termux-wake-lock                     # keep Android from putting Termux to sleep
sshd                                 # remote access for staff (key login only, port 8022)

# Email password for the kiosk's email account (set once with:
#   echo 'the-app-password' > ~/.kiosk_smtp_password; chmod 600 ~/.kiosk_smtp_password )
if [ -f "$HOME/.kiosk_smtp_password" ]; then
    export KIOSK_SMTP_PASSWORD="$(cat "$HOME/.kiosk_smtp_password")"
fi

cd "$HOME/kcc-kiosk" || exit 1
# Restart the server automatically if it ever stops
while true; do
    python server.py >> "$HOME/kcc-kiosk/server.log" 2>&1
    sleep 5
done
