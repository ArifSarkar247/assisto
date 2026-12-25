#!/usr/bin/env bash
# disk_report.sh — fast, READ-ONLY report of what fills the root disk
# (owner 24 Dec, inbox 009). Deletes nothing.
#
#   bash ~/assisto/migration/disk_report.sh          # top 25 folders
#   bash ~/assisto/migration/disk_report.sh 40       # top 40
#
# Runs at the lowest CPU + disk priority (nice 19, ionice idle) so the live
# app never slows down; every du has a time limit and stays on the root
# filesystem (-x), two levels deep.
set -uo pipefail

TOP="${1:-25}"
case "$TOP" in ''|*[!0-9]*) echo "usage: $0 [how-many]" >&2; exit 2 ;; esac
LIMIT="${DU_TIMEOUT:-90}"      # seconds per du run

low() { nice -n 19 ionice -c3 "$@"; }
SUDO=""
sudo -n true 2>/dev/null && SUDO="sudo -n"

echo "== Disk $(date -u +%Y-%m-%dT%H:%MZ) =="
df -h --output=source,size,used,avail,pcent,target / | sed 's/^/  /'
read -r l1 l5 l15 _ < /proc/loadavg
echo "  load: $l1 $l5 $l15"
echo

du_top() {   # du_top DIR DEPTH
  # shellcheck disable=SC2086 # SUDO is empty or "sudo -n"
  low timeout -k 5 "$LIMIT" $SUDO du -x -h --max-depth="$2" "$1" 2>/dev/null \
    | sort -rh | head -n "$TOP"
  local rc=${PIPESTATUS[0]}
  [ "$rc" = 124 ] && echo "  (stopped after ${LIMIT}s — partial numbers for $1)"
  return 0
}

echo "== Biggest folders on / (2 levels) =="
du_top / 2 | sed 's/^/  /'
echo
for d in "$HOME"; do
  [ -d "$d" ] || continue
  echo "== Biggest inside $d (2 levels) =="
  du_top "$d" 2 | sed 's/^/  /'
  echo
done

echo "== Usual safe-to-clean places (sizes only) =="
for d in "$HOME/.gradle" "$HOME/.pub-cache" "$HOME/.cache" "$HOME/wt" \
         "$HOME/assisto/.claude/worktrees" "$HOME/assisto/apk_public" \
         "$HOME/assisto/logs" "$HOME/assisto/backend/logs" /var/log/journal \
         /home/ghrunner/actions-runner/_work /home/ghrunner/.gradle; do
  [ -e "$d" ] || continue
  # shellcheck disable=SC2086
  s=$(low timeout -k 5 "$LIMIT" $SUDO du -x -sh "$d" 2>/dev/null | cut -f1)
  printf '  %-8s %s\n' "${s:-?}" "$d"
done
echo
echo "Read-only: nothing was deleted. Never delete the database, media, backups, owner_actions or secrets."
