#!/data/data/com.termux/files/usr/bin/sh
# Quick health check for the kiosk on the tablet.
# Run in Termux:  sh ~/kcc-kiosk/termux/test-kiosk.sh
# Starts a test copy of the server if one isn't already running, checks the
# page, the program list, sign-in and email (to the outbox), then cleans up.

cd "$HOME/kcc-kiosk" || exit 1
STARTED=""
if ! curl -s -o /dev/null http://127.0.0.1:8080/; then
    python server.py > "$HOME/kiosk-test.log" 2>&1 &
    STARTED=$!
    sleep 5
fi
URL=http://127.0.0.1:8080
echo "page:    $(curl -s -o /dev/null -w '%{http_code}' $URL/)  (200 = OK)"
echo "data:    $(curl -s $URL/data.json | python -c 'import json,sys; d=json.load(sys.stdin); print(len(d["pathways"]), "pathways,", sum(len(g["programs"]) for p in d["pathways"] for g in p["groups"]), "programs")')"
echo "signin:  $(curl -s -X POST -H 'Content-Type: application/json' -d '{"name":"Kiosk Test","email":"kiosk-test@example.com"}' $URL/api/signin)"
echo "email:   $(curl -s -X POST -H 'Content-Type: application/json' -d '{"name":"Kiosk Test","email":"kiosk-test@example.com","programs":["phlebotomy-certificate"]}' $URL/api/email)"

# Remove the test entries so they don't mix with real visitors
rm -f outbox/*kiosk-test_at_example.com.eml
[ -f visitors.csv ] && grep -v 'kiosk-test@example.com' visitors.csv > visitors.tmp && mv visitors.tmp visitors.csv
[ -f visitors.csv ] && [ "$(wc -l < visitors.csv)" -le 1 ] && rm -f visitors.csv
rmdir outbox 2>/dev/null

if [ -n "$STARTED" ]; then
    echo "server log:"; cat "$HOME/kiosk-test.log"
    kill "$STARTED"; rm -f "$HOME/kiosk-test.log"
fi
echo "done"
