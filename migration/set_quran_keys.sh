#!/usr/bin/env bash
# set_quran_keys.sh — the OWNER runs this by hand on the server to store the
# Quran Foundation keys (never in chat, logs or git). Fallback to
# Owner Admin -> Integrations -> "Quran Foundation" (same encrypted store):
#
#   bash ~/assisto/migration/set_quran_keys.sh
#
# Asks for:
#   Client ID       (shown while typing — it is not a secret)
#   Client Secret   (typing HIDDEN)
#   Environment     prelive (test keys) or production (live keys); first time default prelive
# Press Enter to KEEP a value that is already saved.
#
# The values go to `manage.py set_quran_keys` on STDIN (never on the command
# line), which encrypts them exactly like the card and then runs the card's
# Test (token + chapter list). Prints only which fields are saved and the
# Test result — never a secret or a token. No restart needed.
set -euo pipefail
set +x                       # never trace (would print the values)
umask 077

ASSISTO="${ASSISTO_DIR:-${HOME}/assisto}"
PY="${ASSISTO_PY:-${ASSISTO}/.venv/bin/python}"
[ -t 0 ] || { echo "Run this in a terminal (it asks questions)." >&2; exit 1; }
[ -x "$PY" ] || { echo "Python not found at $PY" >&2; exit 1; }

echo "Quran Foundation keys. The secret is typed hidden; nothing secret is printed or logged."
echo "Press Enter to keep a saved value."
echo

trim() { local v="$1"; v="${v#"${v%%[![:space:]]*}"}"; v="${v%"${v##*[![:space:]]}"}"; printf '%s' "$v"; }

read -r -p "Client ID: " CID; CID="$(trim "$CID")"
read -r -s -p "Client Secret (hidden): " CSEC
echo                         # new line after the hidden input (prints nothing secret)
CSEC="$(trim "$CSEC")"
read -r -p "Environment [prelive/production] (Enter = keep saved, or prelive if none): " QENV
QENV="$(trim "$QENV" | tr '[:upper:]' '[:lower:]')"
case "$QENV" in ""|prelive|production) ;; *) echo "Environment must be prelive or production — nothing saved."; unset CSEC; exit 1 ;; esac
for v in "$CID" "$CSEC"; do
  case "$v" in *'"'*|*'\'*|*$'\n'*) echo "A value has a quote, backslash or newline — nothing saved."; unset CSEC; exit 1 ;; esac
done

# JSON on stdin via a here-string (bash builtin: no argv, no temp file)
cd "$ASSISTO/backend"
"$PY" manage.py set_quran_keys <<< "{\"client_id\": \"${CID}\", \"client_secret\": \"${CSEC}\", \"env\": \"${QENV}\"}"
rc=$?
unset CID CSEC QENV
exit $rc
