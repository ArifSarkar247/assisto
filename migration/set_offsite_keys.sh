#!/usr/bin/env bash
# set_offsite_keys.sh — the OWNER runs this once, by hand, to store the
# off-site backup keys (Cloudflare R2 by default) that migration/backup.sh
# uses to copy every nightly encrypted bundle off this server.
#
#   bash ~/assisto/migration/set_offsite_keys.sh
#
# It reads migration/offsite.env.template (the active, uncommented lines),
# asks for each value one at a time (secrets hidden), and writes
# ~/.assisto_offsite.env with chmod 600. Values are never printed, logged or
# committed; at the end it prints only OK and which fields are filled.
set -euo pipefail
set +x                       # never trace (would print the values)
umask 077

HERE="$(cd "$(dirname "$0")" && pwd)"
TEMPLATE="$HERE/offsite.env.template"
OUT="${HOME}/.assisto_offsite.env"
[ -r "$TEMPLATE" ] || { echo "Template not found: $TEMPLATE" >&2; exit 1; }
[ -t 0 ] || { echo "Run this in a terminal (it asks questions)." >&2; exit 1; }

echo "Assisto off-site backup keys (Cloudflare R2)."
echo "Answers are not shown on screen for secrets and are never printed or logged."
echo "Press Enter to accept a [default]."
echo

if [ -e "$OUT" ]; then
  read -r -p "A keys file already exists ($OUT). Replace it? [y/N] " yn
  case "$yn" in y|Y|yes|YES) ;; *) echo "Nothing changed."; exit 0 ;; esac
fi

# Active KEY=VALUE lines of the template, in order (comments skipped).
mapfile -t KEYS < <(grep -E '^[A-Z][A-Z0-9_]*=' "$TEMPLATE" | cut -d= -f1)
declare -A TPL
while IFS= read -r line; do
  TPL["${line%%=*}"]="${line#*=}"
done < <(grep -E '^[A-Z][A-Z0-9_]*=' "$TEMPLATE")

declare -A VAL

ask() {   # ask VAR "prompt" "default" hidden(0/1) required(0/1)
  local var="$1" prompt="$2" def="$3" hide="$4" req="$5" v=""
  while :; do
    if [ "$hide" = 1 ]; then
      read -r -s -p "$prompt: " v; echo
    elif [ -n "$def" ]; then
      read -r -p "$prompt [$def]: " v
    else
      read -r -p "$prompt: " v
    fi
    v="${v#"${v%%[![:space:]]*}"}"; v="${v%"${v##*[![:space:]]}"}"   # trim
    [ -z "$v" ] && v="$def"
    if [ -z "$v" ] && [ "$req" = 1 ]; then
      echo "  This one is needed — please enter it."
      continue
    fi
    VAL["$var"]="$v"
    return 0
  done
}

for k in "${KEYS[@]}"; do
  t="${TPL[$k]}"
  case "$k" in
    *_ACCESS_KEY_ID)
      ask "$k" "R2 Access Key ID (hidden)" "" 1 1 ;;
    *_SECRET_ACCESS_KEY)
      ask "$k" "R2 Secret Access Key (hidden)" "" 1 1 ;;
    *_ENDPOINT)
      while :; do
        ask "$k" "S3 endpoint URL, e.g. https://<ACCOUNT_ID>.r2.cloudflarestorage.com (or just the 32-character Account ID)" "" 0 1
        e="${VAL[$k]}"
        if [[ "$e" =~ ^[0-9a-fA-F]{32}$ ]]; then
          e="https://${e}.r2.cloudflarestorage.com"
        fi
        if [[ "$e" =~ ^https://[^[:space:]\<\>]+$ ]]; then VAL["$k"]="$e"; break; fi
        echo "  It must start with https:// (or be the 32-character Account ID)."
      done ;;
    OFFSITE_PATH)
      while :; do
        ask BUCKET "Bucket name" "assisto-backups" 0 1
        [[ "${VAL[BUCKET]}" =~ ^[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]$ ]] && break
        echo "  Bucket names use lowercase letters, digits, '-' and '.' (3-63 characters)."
      done
      ask FOLDER "Folder inside the bucket" "assisto" 0 1
      VAL["$k"]="offsite:${VAL[BUCKET]}/${VAL[FOLDER]}" ;;
    *_TYPE)
      ask "$k" "Storage type (rclone)" "${t:-s3}" 0 1 ;;
    *_PROVIDER)
      ask "$k" "Provider" "${t:-Cloudflare}" 0 1 ;;
    *_NO_CHECK_BUCKET)
      ask "$k" "Skip the bucket-exists check (true for R2 keys limited to one bucket)" "${t:-true}" 0 1 ;;
    *_REGION)
      ask "$k" "Region" "${t:-auto}" 0 1 ;;
    *)
      # anything new in the template: ask with its template value as default
      case "$t" in *"<"*">"*) t="" ;; esac
      ask "$k" "$k" "$t" 0 0 ;;
  esac
done

# Write atomically, 600, every value single-quoted (backup.sh sources it).
tmp="$(mktemp "${OUT}.XXXXXX")"
chmod 600 "$tmp"
{
  echo "# Written by migration/set_offsite_keys.sh on $(date -u +%Y-%m-%dT%H:%MZ). Never commit or share."
  for k in "${KEYS[@]}"; do
    v="${VAL[$k]-}"
    printf "%s='%s'\n" "$k" "${v//\'/\'\\\'\'}"
  done
} > "$tmp"
mv -f "$tmp" "$OUT"
chmod 600 "$OUT"
unset VAL TPL

filled=(); empty=()
for k in "${KEYS[@]}"; do
  if grep -qE "^${k}='.+'$" "$OUT"; then filled+=("$k"); else empty+=("$k"); fi
done
echo
echo "OK — saved to $OUT (chmod 600)."
echo "Filled: ${filled[*]:-none}"
[ ${#empty[@]} -gt 0 ] && echo "Empty: ${empty[*]}"
command -v rclone >/dev/null || echo "Note: rclone is not installed yet; backups stay on this server until it is."
echo "The next nightly backup will copy itself off-site. To test now: bash ~/assisto/migration/backup.sh"
