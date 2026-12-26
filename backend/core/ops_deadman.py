"""ops-alerts (owner 24 Dec, inbox 009 + 010): the dead-man health gate, the
85 % disk alert and the one-line ops summary — all used by `manage.py
ops_watch` (every 5 minutes).

Dead-man ping (OPS_DEADMAN_URL, a Healthchecks.io ping URL): ops_watch pings it
ONLY when the whole box is healthy, so a dead server, a dead worker or a stuck
job makes the pings stop and Healthchecks.io emails the owner. Healthy means
ALL of:
  * api      — the app server (127.0.0.1:8700/api/v1/health) AND the public
               API (https://api.lifeassisto.com/api/v1/health) answer 200;
  * db       — the database answers SELECT 1;
  * services — assisto, assisto-photo-worker, assisto-tracker are active
               (missing = bad: never ping on partial health), redis-server /
               postgresql@16-main active when installed;
  * tracker  — the tracker TCP port accepts a connection;
  * photo    — the photo queue moves: no item "running" > 20 min, no ready
               item waiting > 30 min;
  * jobs     — no cron job is "stuck" (running far past its limit), and no
               frequent job (every <= 15 min: minute_jobs, reminders, calls,
               sweeps …) is late / stuck / not scheduled / failing twice in
               a row.
Daily / hourly job failures do NOT stop the pings (ops_watch already emails
the owner about those): the dead-man is for "the server or a queue is dead".

Every probe has a short timeout; nothing here raises. The URL is a secret: it
is never printed or logged (results say only ok / failed / skipped).
"""
import logging
import os
import socket
import time
import urllib.request
from datetime import timedelta

log = logging.getLogger(__name__)

LOCAL_API = "http://127.0.0.1:8700/api/v1/health"
PUBLIC_API = "https://api.lifeassisto.com/api/v1/health"
API_HOST = "api.lifeassisto.com"
HTTP_TIMEOUT = 4          # seconds per API probe
PING_TIMEOUT = 5          # seconds for the Healthchecks.io ping
TRACKER_PORT = int(os.getenv("TRACKER_PORT", "5023") or 5023)

REQUIRED_UNITS = ("assisto", "assisto-photo-worker", "assisto-tracker")
OPTIONAL_UNITS = ("postgresql@16-main", "redis-server")   # bad only when installed

FREQUENT_JOB_S = 15 * 60
FREQUENT_BAD = ("late", "failing", "stuck", "not_scheduled")

PHOTO_RUNNING_MAX = timedelta(minutes=20)
PHOTO_WAIT_MAX = timedelta(minutes=30)

DISK_CRIT_PCT = 85
DISK_CRIT_EVERY = timedelta(hours=6)
DISK_KEY = "disk_crit"


# ------------------------------------------------------------ probes
def http_probe(url, host=None, timeout=HTTP_TIMEOUT, opener=None):
    """-> (ok, ms, why). 200 only counts as ok."""
    t0 = time.monotonic()
    req = urllib.request.Request(url, headers={"Host": host} if host else {})
    try:
        with (opener or urllib.request.urlopen)(req, timeout=timeout) as r:
            st = getattr(r, "status", 200)
            ms = int((time.monotonic() - t0) * 1000)
            return st == 200, ms, str(st)
    except Exception as e:  # noqa: BLE001 — any failure is "down"
        return False, int((time.monotonic() - t0) * 1000), type(e).__name__


def db_probe():
    """-> (ok, why). SELECT 1 on the default database."""
    try:
        from django.db import connection
        with connection.cursor() as c:
            c.execute("SELECT 1")
            row = c.fetchone()
        return (bool(row) and row[0] == 1), "ok"
    except Exception as e:  # noqa: BLE001
        return False, type(e).__name__


def tcp_probe(port=None, host="127.0.0.1", timeout=2):
    try:
        with socket.create_connection((host, port or TRACKER_PORT), timeout=timeout):
            return True, "ok"
    except Exception as e:  # noqa: BLE001
        return False, type(e).__name__


def photo_queue_probe(now=None):
    """-> (ok, why). Stuck worker = an item running too long or a ready item
    waiting too long (the worker service may be 'active' but hung)."""
    try:
        from django.db.models import Q
        from django.utils import timezone
        from .models import PhotoWorkItem
        now = now or timezone.now()
        if PhotoWorkItem.objects.filter(state="running",
                                        claimed_at__lt=now - PHOTO_RUNNING_MAX).exists():
            return False, "photo item running > %d min" % (PHOTO_RUNNING_MAX.seconds // 60)
        waiting = (PhotoWorkItem.objects.filter(state="queued",
                                                created_at__lt=now - PHOTO_WAIT_MAX)
                   .filter(Q(not_before__isnull=True) | Q(not_before__lte=now)))
        if waiting.exists():
            return False, "photo queue not moving (item waiting > %d min)" % (
                PHOTO_WAIT_MAX.seconds // 60)
        return True, "ok"
    except Exception as e:  # noqa: BLE001
        return False, "photo queue unreadable (%s)" % type(e).__name__


def service_problems(services):
    """services = snapshot()['services'] -> list of problems."""
    by = {s["unit"]: s for s in services or []}
    out = []
    for u in REQUIRED_UNITS:
        s = by.get(u)
        if s is None or s["status"] != "ok":
            out.append("service %s %s" % (u, s["status"] if s else "not checked"))
    for u in OPTIONAL_UNITS:
        s = by.get(u)
        if s is not None and s["status"] not in ("ok", "absent"):
            out.append("service %s %s" % (u, s["status"]))
    return out


def job_problems(jobs):
    """jobs = snapshot()['jobs'] -> list of problems (see module doc)."""
    out = []
    for j in jobs or []:
        st = j.get("status")
        if st == "stuck":
            out.append("job %s stuck" % j["name"])
        elif (j.get("interval") or 0) <= FREQUENT_JOB_S and st in FREQUENT_BAD:
            # one failed run of a job that talks to an outside service is a
            # blip; two in a row is a real problem
            if st == "failing" and (j.get("fails_in_row") or 0) < 2:
                continue
            out.append("job %s %s" % (j["name"], st))
    return out


def health_gate(snap, probes=None):
    """-> {"healthy": bool, "problems": [...], "api_ms": int|None}.
    `probes` (tests) overrides any of: local, public, db, tracker, photo —
    each a zero-arg callable returning the probe's result tuple."""
    p = {"local": lambda: http_probe(LOCAL_API, host=API_HOST),
         "public": lambda: http_probe(PUBLIC_API),
         "db": db_probe, "tracker": tcp_probe, "photo": photo_queue_probe}
    p.update(probes or {})
    problems = []
    ok, ms, why = p["local"]()
    api_ms = ms if ok else None
    if not ok:
        problems.append("app server :8700 health failed (%s)" % why)
    ok, _ms, why = p["public"]()
    if not ok:
        problems.append("public API health failed (%s)" % why)
    ok, why = p["db"]()
    if not ok:
        problems.append("database not answering (%s)" % why)
    problems += service_problems(snap.get("services"))
    ok, why = p["tracker"]()
    if not ok:
        problems.append("tracker port %d not accepting (%s)" % (TRACKER_PORT, why))
    ok, why = p["photo"]()
    if not ok:
        problems.append(why)
    problems += job_problems(snap.get("jobs"))
    return {"healthy": not problems, "problems": problems, "api_ms": api_ms}


# ------------------------------------------------------------ ping
def deadman_url():
    return (os.getenv("OPS_DEADMAN_URL") or "").strip()


def ping(url=None, opener=None, timeout=PING_TIMEOUT):
    """-> "ok" | "failed" | "" (not configured). https only. Never raises,
    never logs the URL."""
    url = url if url is not None else deadman_url()
    if not url:
        return ""
    if not url.startswith("https://"):
        return "failed"
    try:
        with (opener or urllib.request.urlopen)(url, timeout=timeout) as r:
            return "ok" if 200 <= getattr(r, "status", 200) < 300 else "failed"
    except Exception:  # noqa: BLE001
        return "failed"


def gated_ping(gate, url=None, opener=None):
    """Ping only on FULL health. -> "ok" | "failed" | "skipped" | ""."""
    url = url if url is not None else deadman_url()
    if not url:
        return ""
    if not gate.get("healthy"):
        return "skipped"
    return ping(url, opener=opener)


# ------------------------------------------------------------ disk 85 %
def disk_pct(path="/"):
    from . import disk_alert
    st = disk_alert.status(path, threshold=DISK_CRIT_PCT)
    return None if st.get("error") else st


def disk_crit_check(st=None, now=None, notify=None):
    """Root disk >= 85 %: email/push the owner, at most once per 6 hours
    (OpsAlertState row "disk_crit": alerted_at = last alert; never cleared,
    so a disk hovering around 85 % cannot spam). -> True when alerted."""
    try:
        from django.utils import timezone
        from .models import OpsAlertState
        now = now or timezone.now()
        st = st if st is not None else disk_pct()
        if not st:
            return False
        row, _ = OpsAlertState.objects.get_or_create(key=DISK_KEY,
                                                     defaults={"first_seen": now})
        pct = st["used_pct"]
        detail = "root disk %s%% used, %s GB free (alert at %d%%)" % (
            pct, st["free_gb"], DISK_CRIT_PCT)
        row.detail = detail[:300]
        if pct < DISK_CRIT_PCT:
            row.bad, row.bad_count, row.since = False, 0, None
            row.save()
            return False
        if not row.bad:
            row.bad, row.since = True, now
        row.bad_count += 1
        sent = False
        if row.alerted_at is None or now - row.alerted_at >= DISK_CRIT_EVERY:
            if notify is None:
                from .push import notify_owner as notify
            notify("Assisto ops: server disk %s%% full" % pct,
                   detail + ". Free space now (safe: old logs, finished worktrees, "
                   "build caches; never the database, media or backups). Biggest "
                   "folders: bash ~/assisto/migration/disk_report.sh\n\n"
                   "Owner Admin -> System health: https://lifeassisto.com/owner/system")
            row.alerted_at = now
            sent = True
        row.save()
        return sent
    except Exception as e:  # noqa: BLE001 — the watch never fails on this
        log.warning("ops_deadman: disk check failed (%s)", type(e).__name__)
        return False


# ------------------------------------------------------------ summary line
def load5():
    try:
        return round(os.getloadavg()[1], 2)
    except Exception:  # noqa: BLE001
        return None


def summary_line(gate, disk, ping_result, now=None):
    """One plain line for the 3-hour STATUS (disk + load + API time + health)."""
    from django.utils import timezone
    now = now or timezone.now()
    d = ("disk %s%% (%s GB free)" % (disk["used_pct"], disk["free_gb"])) if disk else "disk ?"
    ld = load5()
    api = ("api %d ms" % gate["api_ms"]) if gate.get("api_ms") is not None else "api DOWN"
    health = "healthy" if gate.get("healthy") else (
        "NOT healthy: " + "; ".join(gate.get("problems") or [])[:200])
    return "%s %s, load5 %s, %s, %s, deadman %s" % (
        now.strftime("%Y-%m-%d %H:%M UTC"), d, "?" if ld is None else ld, api, health,
        ping_result or "not set")


def write_summary(line, path=None):
    """logs/ops_line.txt — the lead copies it into the 3-hour STATUS line."""
    try:
        from . import ops_health
        p = path or os.path.join(ops_health.LOGS, "ops_line.txt")
        # core.atomic_file: a unique temp per writer (a shared "<p>.tmp" let
        # two writers at once move each other's temp away — 26 Dec race)
        from .atomic_file import atomic_write
        atomic_write(p, line + "\n", mode=0o644)
        return p
    except Exception as e:  # noqa: BLE001
        log.warning("ops_deadman: summary not written (%s)", type(e).__name__)
        return ""
