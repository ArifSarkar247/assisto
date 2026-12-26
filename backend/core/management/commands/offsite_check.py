"""offsite_check (hourly, "life after Claude" 16 Dec): is the newest encrypted
backup REALLY in the off-site store (Cloudflare R2 via rclone)?

migration/backup.sh uploads every night at 02:15 UTC and exits non-zero when
the upload fails (ops_watch then reports the backup job as failing). This
check is the independent second look: it LISTS the off-site folder
(read-only — never copies, moves or deletes anything there) and records

  * the newest assisto_backup_*.tar.gz.enc there, its age, size and whether
    its .sha256 sits beside it;
  * whether its size matches the local bundle of the same name (when the
    local one is still kept).

Result -> backend/logs/offsite_check.json. ops_watch turns a bad result
(newest off-site copy older than 26 h, size mismatch, missing .sha256, no
copy at all, listing error) into ONE owner alert (push + email + Owner Admin
row), a daily reminder while it stays bad, and a recovery message.

Credentials: /home/ubuntu/.assisto_offsite.env (RCLONE_CONFIG_OFFSITE_* +
OFFSITE_PATH), read into the rclone child's environment only — never
printed, never logged, never written to the JSON.

  50 * * * * ubuntu cd /home/ubuntu/assisto/backend && flock -n /tmp/assisto-offsite-check.lock timeout ... manage.py offsite_check

Testing without touching any backup: --max-age-h 0.01 against the real
store (simulates "stale"), --env-file <missing file> (simulates "not
configured"), --out <scratch file> so the live result file is untouched.
"""
import json
import os
import re
import subprocess
from datetime import datetime, timezone as dt_tz
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand

from core.atomic_file import atomic_write
from core.ops_health import track_job

ENV_FILE = "/home/ubuntu/.assisto_offsite.env"
MAX_AGE_H = 26.0
NAME_RE = re.compile(r"^assisto_backup_(\d{8}_\d{6})\.tar\.gz\.enc$")


def default_out():
    return str(Path(settings.BASE_DIR) / "logs" / "offsite_check.json")


def read_env_file(path):
    """KEY=VALUE lines (optional `export `, quotes stripped) -> dict. A missing
    or unreadable file -> {}."""
    out = {}
    try:
        text = Path(path).read_text()
    except Exception:  # noqa: BLE001
        return out
    for ln in text.splitlines():
        ln = ln.strip()
        if not ln or ln.startswith("#") or "=" not in ln:
            continue
        if ln.startswith("export "):
            ln = ln[7:].strip()
        k, v = ln.split("=", 1)
        v = v.strip()
        if len(v) >= 2 and v[0] == v[-1] and v[0] in "'\"":
            v = v[1:-1]
        out[k.strip()] = v
    return out


def _bundle_time(name, modtime):
    """The bundle's creation time: the stamp in its name (backup.sh runs in UTC),
    else the store's ModTime."""
    m = NAME_RE.match(name or "")
    if m:
        try:
            return datetime.strptime(m.group(1), "%Y%m%d_%H%M%S").replace(tzinfo=dt_tz.utc)
        except ValueError:
            pass
    m = re.match(r"^(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)", str(modtime or ""))
    if m:   # rclone ModTime, e.g. 2026-12-16T02:15:20.371551375Z (UTC)
        return datetime.strptime(m.group(1), "%Y-%m-%dT%H:%M:%S").replace(tzinfo=dt_tz.utc)
    return None


def evaluate(entries, now=None, max_age_h=MAX_AGE_H, local_dir=None):
    """entries: rclone lsjson rows. -> dict(ok, reason, newest, age_h, size, ...)."""
    now = now or datetime.now(dt_tz.utc)
    names = {e.get("Name") for e in entries}
    bundles = [e for e in entries if NAME_RE.match(e.get("Name") or "")]
    res = {"ok": False, "checked_at": now.isoformat(timespec="seconds"),
           "max_age_h": max_age_h, "copies": len(bundles), "newest": None,
           "age_h": None, "size": None, "reason": ""}
    if not bundles:
        res["reason"] = "no backup bundle found off-site"
        return res
    for b in bundles:
        b["_t"] = _bundle_time(b.get("Name"), b.get("ModTime"))
    bundles = [b for b in bundles if b["_t"] is not None]
    if not bundles:
        res["reason"] = "off-site bundles have no readable time"
        return res
    newest = max(bundles, key=lambda b: b["_t"])
    age_h = round((now - newest["_t"]).total_seconds() / 3600, 1)
    res.update(newest=newest["Name"], age_h=age_h, size=newest.get("Size"),
               newest_at=newest["_t"].isoformat(timespec="seconds"))
    problems = []
    if age_h > max_age_h:
        problems.append("newest off-site copy is %.1f h old (limit %g h)" % (age_h, max_age_h))
    if not newest.get("Size"):
        problems.append("newest off-site copy is empty")
    if newest["Name"] + ".sha256" not in names:
        problems.append("checksum file missing next to the newest copy")
    if local_dir:
        lp = os.path.join(local_dir, newest["Name"])
        if os.path.exists(lp) and os.path.getsize(lp) != newest.get("Size"):
            problems.append("size differs from the local bundle (%s vs %s bytes)"
                            % (newest.get("Size"), os.path.getsize(lp)))
    res["ok"] = not problems
    res["reason"] = "; ".join(problems) if problems else "newest off-site copy %.1f h old" % age_h
    return res


def list_offsite(env_file=ENV_FILE, runner=None, timeout=180):
    """-> (entries, error). Read-only `rclone lsjson --files-only`."""
    cfg = read_env_file(env_file)
    path = cfg.get("OFFSITE_PATH", "")
    if not path:
        return None, "off-site store not configured (%s missing or has no OFFSITE_PATH)" % env_file
    env = dict(os.environ)
    env.update(cfg)
    try:
        r = (runner or subprocess.run)(
            ["rclone", "lsjson", "--files-only", path.rstrip("/") + "/"],
            capture_output=True, text=True, timeout=timeout, env=env)
    except FileNotFoundError:
        return None, "rclone is not installed"
    except subprocess.TimeoutExpired:
        return None, "listing the off-site store timed out"
    if r.returncode != 0:
        # rclone's own error text can echo the endpoint; keep only a short class
        return None, "listing the off-site store failed (rclone exit %s)" % r.returncode
    try:
        return json.loads(r.stdout or "[]"), ""
    except ValueError:
        return None, "off-site listing was not JSON"


class Command(BaseCommand):
    help = "Verify the newest backup is in the off-site store (read-only); record the result."

    def add_arguments(self, parser):
        parser.add_argument("--max-age-h", type=float, default=MAX_AGE_H)
        parser.add_argument("--env-file", default=ENV_FILE)
        parser.add_argument("--out", default="")
        parser.add_argument("--local-dir", default=getattr(
            settings, "OPS_BACKUP_DIR", "/home/ubuntu/assisto_migration_backups"))

    @track_job("offsite_check")
    def handle(self, *args, **opts):
        entries, err = list_offsite(opts["env_file"])
        if err:
            res = {"ok": False, "reason": err, "copies": None, "newest": None, "age_h": None,
                   "checked_at": datetime.now(dt_tz.utc).isoformat(timespec="seconds"),
                   "max_age_h": opts["max_age_h"]}
        else:
            res = evaluate(entries, max_age_h=opts["max_age_h"], local_dir=opts["local_dir"])
        out = opts["out"] or default_out()
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        # core.atomic_file: unique temp per writer (never a shared "<out>.tmp")
        atomic_write(out, json.dumps(res), mode=0o644)
        self.stdout.write("%s offsite_check %s — %s (copies=%s newest=%s)" % (
            res["checked_at"], "OK" if res["ok"] else "BAD", res["reason"],
            res.get("copies"), res.get("newest")))
