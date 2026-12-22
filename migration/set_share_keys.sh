#!/usr/bin/env bash
# set_share_keys.sh — the OWNER runs this by hand to store the Assisto Share
# keys on the server (never in chat, logs or git):
#
#   bash ~/assisto/migration/set_share_keys.sh
#
# Asks (input hidden) for:
#   SHARE_API_KEY        the Assisto Share API key (ask_...)
#   SHARE_SECRET_VIP     webhook signing secret of the VIP channel webhook
#   SHARE_SECRET_PUBLIC  webhook signing secret of the PUBLIC channel webhook
#   SHARE_SECRET_ADMIN   webhook signing secret of the ADMIN channel webhook
# Press Enter to KEEP a value that is already saved (or leave it empty).
# SHARE_BOT_SECRET (the bot's E2E key seed) is made here automatically once
# and then always kept — changing it would change the bot's key.
#
# Writes ~/.assisto_share.env (chmod 600), read by the backend settings at
# start-up. Then: sudo systemctl restart assisto. Prints only which keys are
# filled — never a value.
set -euo pipefail
set +x                       # never trace (would print the values)
umask 077

OUT="${ASSISTO_SHARE_ENV:-${HOME}/.assisto_share.env}"
[ -t 0 ] || { echo "Run this in a terminal (it asks questions)." >&2; exit 1; }

declare -A OLD VAL
if [ -r "$OUT" ]; then
  while IFS= read -r line; do
    case "$line" in
      SHARE_*=*)
        k="${line%%=*}"; v="${line#*=}"
        v="${v#\'}"; v="${v%\'}"; v="${v//\'\\\'\'/\'}"
        OLD["$k"]="$v" ;;
    esac
  done < "$OUT"
fi

echo "Assisto Share keys. Typing is hidden; nothing is printed or logged."
echo "Press Enter to keep a saved value."
echo

ask() {   # ask VAR "label"
  local var="$1" label="$2" v="" have=""
  [ -n "${OLD[$var]-}" ] && have=" (saved — Enter keeps it)"
  read -r -s -p "$label$have: " v; echo
  v="${v#"${v%%[![:space:]]*}"}"; v="${v%"${v##*[![:space:]]}"}"   # trim
  case "$v" in *"'"*|*$'\n'*) echo "  That value has a quote or newline — not saved, kept the old one."; v="" ;; esac
  [ -z "$v" ] && v="${OLD[$var]-}"
  VAL["$var"]="$v"
}

ask SHARE_API_KEY "Assisto Share API key (ask_...)"
ask SHARE_SECRET_VIP "VIP webhook signing secret"
ask SHARE_SECRET_PUBLIC "PUBLIC webhook signing secret"
ask SHARE_SECRET_ADMIN "ADMIN webhook signing secret"

if [ -n "${OLD[SHARE_BOT_SECRET]-}" ]; then
  VAL[SHARE_BOT_SECRET]="${OLD[SHARE_BOT_SECRET]}"
else
  VAL[SHARE_BOT_SECRET]="$(head -c 48 /dev/urandom | base64 | tr -d '\n=+/' | head -c 64)"
fi

if [ -n "${VAL[SHARE_SECRET_VIP]}" ] && { [ "${VAL[SHARE_SECRET_VIP]}" = "${VAL[SHARE_SECRET_PUBLIC]}" ] || [ "${VAL[SHARE_SECRET_VIP]}" = "${VAL[SHARE_SECRET_ADMIN]}" ]; }; then
  echo "Warning: two channels have the SAME secret — each channel should have its own."
fi

# SHARE_WEBHOOK_SECRET (22 Dec, Telegram=Assisto order): the one shared
# secret of POST /api/v1/share/webhook, loaded from ~/assisto-link — never
# asked here, but always KEPT when this script rewrites the file.
VAL[SHARE_WEBHOOK_SECRET]="${OLD[SHARE_WEBHOOK_SECRET]-}"

tmp="$(mktemp "${OUT}.XXXXXX")"
chmod 600 "$tmp"
{
  echo "# Written by migration/set_share_keys.sh on $(date -u +%Y-%m-%dT%H:%MZ). Never commit or share."
  for k in SHARE_API_KEY SHARE_SECRET_VIP SHARE_SECRET_PUBLIC SHARE_SECRET_ADMIN SHARE_BOT_SECRET SHARE_WEBHOOK_SECRET; do
    printf "%s='%s'\n" "$k" "${VAL[$k]-}"
  done
} > "$tmp"
mv -f "$tmp" "$OUT"
chmod 600 "$OUT"

filled=(); empty=()
for k in SHARE_API_KEY SHARE_SECRET_VIP SHARE_SECRET_PUBLIC SHARE_SECRET_ADMIN SHARE_BOT_SECRET; do
  if [ -n "${VAL[$k]-}" ]; then filled+=("$k"); else empty+=("$k"); fi
done
unset VAL OLD
echo
echo "OK — saved to $OUT (chmod 600)."
echo "Filled: ${filled[*]:-none}"
[ ${#empty[@]} -gt 0 ] && echo "Empty: ${empty[*]}"
echo "Now restart the backend: sudo systemctl restart assisto"
