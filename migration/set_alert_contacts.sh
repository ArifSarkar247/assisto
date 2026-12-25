#!/usr/bin/env bash
# set_alert_contacts.sh — the OWNER runs this by hand to store where server
# alerts go (owner 24 Dec, inbox 010):
#
#   bash ~/assisto/migration/set_alert_contacts.sh
#
# Asks for:
#   OWNER_ALERT_EMAIL  the email address that gets server alerts
#   OPS_DEADMAN_URL    the Healthchecks.io ping URL (typing hidden)
# Press Enter to KEEP a value that is already saved.
#
# Writes ~/.assisto_ops.env (chmod 600; never in git, never printed, never
# logged). Django settings read it on start-up, so the 5-minute ops watch
# (manage.py ops_watch, cron) uses it from its next run. Then it reloads the
# backend (gunicorn HUP: no downtime) so alerts raised inside the web server
# use the new email too, sends ONE test alert email + ONE Healthchecks.io ping
# (manage.py ops_alert_test) and prints OK or the honest error.
set -euo pipefail
set +x                       # never trace (would print the values)
umask 077

APP="${ASSISTO_APP:-${HOME}/assisto}"
OUT="${ASSISTO_OPS_ENV:-${HOME}/.assisto_ops.env}"
PY="$APP/.venv/bin/python"
[ -t 0 ] || { echo "Run this in a terminal (it asks questions)." >&2; exit 1; }

declare -A OLD VAL
if [ -r "$OUT" ]; then
  while IFS= read -r line; do
    case "$line" in
      OWNER_ALERT_EMAIL=*|OPS_DEADMAN_URL=*)
        k="${line%%=*}"; v="${line#*=}"
        v="${v#\'}"; v="${v%\'}"
        OLD["$k"]="$v" ;;
    esac
  done < "$OUT"
fi

echo "Assisto alert contacts."
echo "The Healthchecks.io URL is hidden while you type; nothing is printed or logged."
echo "Press Enter to keep a saved value."
echo

trim() { local v="$1"; v="${v#"${v%%[![:space:]]*}"}"; v="${v%"${v##*[![:space:]]}"}"; printf '%s' "$v"; }

# 1. alert email (shown while typing — it is an address, not a secret)
have=""; [ -n "${OLD[OWNER_ALERT_EMAIL]-}" ] && have=" (saved — Enter keeps it)"
while :; do
  read -r -p "Alert email address$have: " v
  v="$(trim "$v")"
  [ -z "$v" ] && v="${OLD[OWNER_ALERT_EMAIL]-}"
  if [[ "$v" =~ ^[^[:space:]@\',]+@[^[:space:]@\',]+\.[^[:space:]@\',]+$ ]]; then
    VAL[OWNER_ALERT_EMAIL]="$v"; break
  fi
  echo "  That does not look like an email address (example: name@gmail.com). Try again."
done

# 2. Healthchecks.io ping URL (hidden)
have=""; [ -n "${OLD[OPS_DEADMAN_URL]-}" ] && have=" (saved — Enter keeps it)"
while :; do
  read -r -s -p "Healthchecks.io ping URL (hidden)$have: " v; echo
  v="$(trim "$v")"
  [ -z "$v" ] && v="${OLD[OPS_DEADMAN_URL]-}"
  if [[ "$v" =~ ^https://[^[:space:]\'\"\<\>]+$ ]]; then
    VAL[OPS_DEADMAN_URL]="$v"; break
  fi
  echo "  It must start with https:// (copy it from Healthchecks.io, e.g. https://hc-ping.com/...). Try again."
done

tmp="$(mktemp "${OUT}.XXXXXX")"
chmod 600 "$tmp"
{
  echo "# Written by migration/set_alert_contacts.sh on $(date -u +%Y-%m-%dT%H:%MZ). Never commit or share."
  for k in OWNER_ALERT_EMAIL OPS_DEADMAN_URL; do
    printf "%s='%s'\n" "$k" "${VAL[$k]}"
  done
} > "$tmp"
mv -f "$tmp" "$OUT"
chmod 600 "$OUT"
unset VAL OLD v
echo
echo "Saved to $OUT (chmod 600)."

# 3. reload only the web backend (gunicorn re-reads settings on HUP, no
#    downtime). Cron jobs (ops_watch) read the file on their next run; the
#    photo worker / tracker do not send owner alerts, so they are left alone.
if systemctl is-active --quiet assisto 2>/dev/null \
   && sudo systemctl kill -s HUP --kill-whom=main assisto 2>/dev/null; then
  echo "Backend reloaded (no downtime)."
  sleep 3
else
  echo "Note: could not reload the backend; run: sudo systemctl restart assisto"
fi

# 4. ONE test email + ONE Healthchecks.io ping (prints OK or the error)
echo "Sending one test alert email and one Healthchecks.io ping..."
if (cd "$APP/backend" && ASSISTO_OPS_ENV="$OUT" timeout 90 "$PY" manage.py ops_alert_test); then
  echo
  echo "OK — check your inbox for 'Assisto owner: Test alert' and Healthchecks.io for one ping."
else
  echo
  echo "NOT OK — see the ERROR line(s) above. Fix it and run this script again (Enter keeps saved values)."
  exit 1
fi
