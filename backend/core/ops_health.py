"""ops-watch: cron job + service health for the owner.

* ``track_job(name)`` — decorator on a management command's ``handle``: records
  start / finish / exit code / duration in ``JobHeartbeat``. Best-effort: a
  failing heartbeat write NEVER changes what the job does or returns.
* ``JOBS`` — every scheduled job with its expected interval and the exact cron
  line it should have (the /etc/cron.d/assisto-app style, user column
  ``ubuntu``). ``missing_cron()`` compares it with the installed crontab
  (``crontab -l`` + /etc/cron.d/*, read-only).
* ``job_status()`` — ok / late / failing / stuck / waiting / not_scheduled /
  slow (last run longer than the job's ``max_s``) / double_run (more than one
  installed cron line runs it — e.g. an old stand-alone line next to
  ``minute_jobs``).
* every cron line is bounded: ``flock -n`` (never overlaps itself) +
  ``timeout -k 30 <kill_s>`` (a hung run is stopped; the heartbeat records the
  kill as exit 143 so ops_watch tells the owner). ``render_cron_file()`` /
  ``manage.py ops_cron_file`` print the full recommended /etc/cron.d file.
* ``service_status()`` — ``systemctl show`` (read-only) for the units the app
  needs; a unit that is not installed on this box is "absent", never "down".
* ``evaluate()`` — the alert state machine used by ``manage.py ops_watch``:
  alert when a check turns bad, remind once a day while it stays bad, tell the
  owner when it recovers (OpsAlertState rows = dedupe).

Owner-only delivery: core.push.notify_owner (active superusers; push + email).
"""
import functools
import glob
import logging
import os
import re
import shutil
import subprocess
import time
import zlib
from dataclasses import dataclass
from datetime import datetime, timedelta
from datetime import timezone as dt_tz
from pathlib import Path

from django.conf import settings
from django.utils import timezone

log = logging.getLogger(__name__)

APP = "/home/ubuntu/assisto"
PY = APP + "/.venv/bin/python"
LOGS = APP + "/backend/logs"
CRON_LOGS = LOGS   # cron lines always name the live log dir

MIN = 60
HOUR = 3600
DAY = 86400


@dataclass(frozen=True)
class Job:
    name: str
    interval: int            # seconds between runs (from the cron schedule)
    schedule: str            # the cron time fields
    nice: str = "nice -n15"
    lock: bool = True        # flock -n so a slow run never overlaps itself
    args: str = ""
    kind: str = "manage"     # manage | backup | restore_test
    grace: int = 0           # 0 = default_grace(interval)
    via: str = ""            # a wrapper command that also runs it (minute_jobs)
    max_s: int = 0           # longest healthy run; 0 = default_max_s(interval)

    @property
    def grace_s(self):
        return self.grace or default_grace(self.interval)

    @property
    def max_runtime_s(self):
        """A run longer than this is "slow" (ops_watch alerts the owner)."""
        return self.max_s or default_max_s(self.interval)

    @property
    def kill_s(self):
        """`timeout` in the cron line: a run this long is stopped."""
        return kill_after(self.max_runtime_s)

    def recommended_line(self):
        """The line the owner should have installed. A job that rides
        `manage.py minute_jobs` (via=minute_jobs) gets THAT line, never its
        old stand-alone one (both installed = the job runs twice a minute)."""
        if self.via == "minute_jobs":
            return minute_jobs_cron_line()
        return self.cron_line()

    def cron_line(self):
        """The job's own stand-alone line. A non-via line starts with its
        fixed `sleep N && ` offset (minfold); a via job's line is only the
        OLD line ops_watch must flag, so it keeps its historic text."""
        sleep = "" if self.via else "sleep %d && " % start_offset(self.name)
        if self.kind == "backup":
            return ("%s ubuntu %s%s/migration/backup.sh >>%s/backup.log 2>&1"
                    % (self.schedule, sleep, APP, CRON_LOGS))
        if self.kind == "restore_test":
            return ("%s ubuntu %s%s/migration/restore_test.sh >>%s/restore_test.log 2>&1"
                    % (self.schedule, sleep, APP, CRON_LOGS))
        lock = ("flock -n %s " % lock_path(self.name)) if self.lock else ""
        args = (" " + self.args) if self.args else ""
        return ("%s ubuntu %scd %s/backend && %stimeout -k 30 %d %s %s manage.py %s%s "
                ">> %s/%s.log 2>&1"
                % (self.schedule, sleep, APP, lock, self.kill_s, self.nice, PY, self.name,
                   args, CRON_LOGS, self.name))


def lock_path(name):
    """The flock file a job's cron line uses (minute_jobs takes the same one)."""
    return "/tmp/assisto-%s.lock" % name.replace("_", "-")


def default_grace(interval):
    """How long past its interval a job may be before it counts as late:
    one more interval, at least 5 min, at most 3 h (daily jobs: 27 h)."""
    return int(min(max(interval, 5 * MIN), 3 * HOUR))


def default_max_s(interval):
    """Longest healthy run: 85 % of the interval (a minute job 51 s, an hourly
    job 51 min), at least 50 s, at most 3 h (daily / weekly / monthly jobs)."""
    return int(min(max(interval * 0.85, 50), 3 * HOUR))


def kill_after(max_s):
    """Hard stop (cron `timeout`): twice the healthy limit, 2 min .. 4 h."""
    return int(min(max(2 * max_s, 2 * MIN), 4 * HOUR))


# Every scheduled job. Order = the order of the System health page.
JOBS = (
    # minfold (25 Dec): these four (and shop_guard_tick below) no longer boot
    # their own Django process every minute — they ride `manage.py minute_jobs`
    # (the API spiked over 1 s at busy cron minutes on the 2-CPU box).
    Job("push_due_reminders", MIN, "* * * * *", "nice -n15 ionice -c3", via="minute_jobs"),
    Job("calls_sweep", MIN, "* * * * *", "nice -n10", via="minute_jobs"),
    Job("turn_monitor", MIN, "* * * * *", via="minute_jobs"),
    Job("bizagent_process", MIN, "* * * * *", via="minute_jobs"),
    # minutejobs: both may run from their own two cron lines OR from the one
    # `manage.py minute_jobs` line (one Django start-up instead of two).
    Job("journey_sweep", MIN, "* * * * *", "nice -n10", lock=True, args="--quiet",
        via="minute_jobs"),
    Job("antitheft_escalate", MIN, "* * * * *", "nice -n10", lock=True,
        via="minute_jobs"),
    Job("tagada_sweep", 5 * MIN, "*/5 * * * *", "nice -n10", lock=True, args="--quiet"),   # ledger100
    Job("uptime_check", 2 * MIN, "*/2 * * * *"),
    Job("ops_watch", 5 * MIN, "*/5 * * * *", lock=True),
    Job("check_went_dark", 5 * MIN, "*/5 * * * *"),
    Job("booking_reminders", 5 * MIN, "*/5 * * * *", "nice -n15 ionice -c3"),
    Job("ai_health_check", 5 * MIN, "*/5 * * * *", lock=True),
    Job("purge_web_photos", 10 * MIN, "*/10 * * * *"),
    Job("purge_disappearing", 15 * MIN, "*/15 * * * *"),
    Job("retention_run", 15 * MIN, "*/15 * * * *", "nice -n15 ionice -c3"),
    Job("world_refresh", 15 * MIN, "*/15 * * * *"),
    Job("bizagent_couriers", 30 * MIN, "*/30 * * * *"),
    Job("purge_deletions", HOUR, "0 * * * *"),
    Job("payments_sweep", HOUR, "7 * * * *"),
    Job("vault_expiry_alerts", HOUR, "20 * * * *", "nice -n15 ionice -c3", lock=True,
        args="--quiet"),   # vault100
    Job("run_watchers", HOUR, "0 * * * *", "nice -n15 ionice -c3"),
    Job("vehicle_reminders", HOUR, "35 * * * *", "nice -n15 ionice -c3", lock=True,
        args="--quiet"),   # veh100
    Job("vehicle_daily_rollup", DAY, "45 3 * * *", "nice -n15 ionice -c3"),   # veh100
    # cashguard: encrypted event clips are deleted 24 h after upload
    Job("shop_clip_purge", HOUR, "17 * * * *", "nice -n15 ionice -c3"),
    # cctvx: no-sale checks, escalation steps, offline / late-opening checks
    Job("shop_guard_tick", MIN, "* * * * *", "nice -n10", lock=True, via="minute_jobs"),
    # kidswatch: school-mode late checks, watch battery plan, voice expiry
    Job("school_mode_tick", MIN, "* * * * *", "nice -n10", lock=True, args="--quiet",
        via="minute_jobs"),
    Job("profit_guard_rollover", DAY, "5 0 * * *"),
    Job("backup", DAY, "15 2 * * *", kind="backup", max_s=2 * HOUR),
    Job("generate_briefings", DAY, "0 3 * * *", "nice -n15 ionice -c3"),
    Job("storage_recompute", DAY, "15 3 * * *"),
    Job("shop_prune_snapshots", DAY, "30 3 * * *"),
    Job("purge_l1_retention", DAY, "30 3 * * *"),
    Job("world_job_alerts", DAY, "30 3 * * *"),
    Job("billing_daily", DAY, "40 3 * * *"),
    Job("shop_camera_billing", DAY, "10 4 * * *", "nice -n15 ionice -c3"),
    Job("vehicle_tracking_billing", DAY, "20 4 * * *", "nice -n15 ionice -c3"),
    Job("play_vitals_pull", DAY, "40 6 * * *"),
    Job("bizagent_daily", DAY, "0 15 * * *"),
    # AF-7: agent vault 30 days after a run, audit trail 12 months
    Job("agent_core_retention", DAY, "50 3 * * *", "nice -n15 ionice -c3", lock=True),
    # monthly backup-restore drill (owner order: "tested backup and restore")
    Job("restore_test", 31 * DAY, "30 2 1 * *", kind="restore_test", grace=3 * DAY,
        max_s=2 * HOUR),
    # opslife (16 Dec, "life after Claude"): hourly read-only listing of the
    # off-site store — the newest backup must be there and < 26 h old
    Job("offsite_check", HOUR, "50 * * * *", "nice -n15 ionice -c3", max_s=10 * MIN),
    # cronbar (2 Nov): jobs that were scheduled (or meant to be) but had no
    # heartbeat / no ops_watch row. Not installed live -> "not_scheduled" with
    # the exact line, which is the honest state.
    # remmeter: prepaid meter low pushes — installed live (15 * * * *)
    Job("meter_low_alerts", HOUR, "15 * * * *", "nice -n15 ionice -c3"),
    # mock07: job alerts — saved searches checked (daily 09:00 / Friday
    # 09:00 Dhaka slots), new jobs pushed once (core.career_alerts)
    Job("career_alerts_tick", HOUR, "40 * * * *", "nice -n15 ionice -c3", lock=True,
        args="--quiet"),
    # agent-proactive: nudges + morning brief (flag agent_core; UNIQUE per trigger)
    Job("agent_nudges", 15 * MIN, "*/15 * * * *", "nice -n10", args="--quiet"),
    # agentmem: weekly suggestions (Sunday 23:00 Dhaka = 17:00 UTC)
    Job("agent_memory_learn", 7 * DAY, "0 17 * * 0", "nice -n10", args="--quiet",
        grace=DAY),
    # probashi-plan: invites / lapsed seats; monthly reports on the 1st (Dhaka)
    Job("probashi_daily", DAY, "10 4 * * *", "nice -n15 ionice -c3"),
    # calls95: daily ring-delivery trend row (upsert)
    Job("calls_delivery_snapshot", DAY, "10 0 * * *"),
    # pricing-40: monthly real AI usage report to the owner (once per month)
    Job("ai_usage_monthly", 31 * DAY, "10 4 1 * *", grace=3 * DAY),
    # design-1-batch-c (owner 44): monthly read-only check that every Service
    # guide link (official .gov.bd pages) still opens
    Job("guide_link_check", 31 * DAY, "50 4 2 * *", grace=3 * DAY),
    # cashguard: EZVIZ alarm poll (does nothing until EZVIZ keys + a camera)
    Job("ezviz_poll_alarms", MIN, "* * * * *", via="minute_jobs"),   # owner 2 Nov: no own process
    # flagprep: Agent Core worker (queued runs / deadlines; flag agent_core)
    Job("agent_core_run", MIN, "* * * * *", "nice -n10", lock=True, via="minute_jobs"),
    # p3docs: delete ciphertext of ended vault share links (no own process)
    Job("vault_share_purge", MIN, "* * * * *", via="minute_jobs"),
    # viewonce: delete opened / 14-day-old view-once media (no own process)
    Job("view_once_purge", MIN, "* * * * *", via="minute_jobs"),
    # carecall: Care Call ring ladder (ring, retry after 10 min, tell setter)
    Job("carecall_tick", MIN, "* * * * *", via="minute_jobs"),
    Job("family_brain_tick", MIN, "* * * * *", via="minute_jobs"),  # fcbrain
    Job("ai_usage_purge", MIN, "* * * * *", via="minute_jobs"),   # aifinal
    Job("train_engine_tick", MIN, "* * * * *", via="minute_jobs"),   # train-engine
    # share: Assisto Share backstop (stuck events, decision delivery retry,
    # VIP reminders / expiry, re-seal for new members); idle = a few reads
    Job("share_tick", MIN, "* * * * *", via="minute_jobs"),
    # speed-slow3: Quran verse page answers prepared ahead (QuranEnc version
    # check renewed early, every surah's meaning + pronunciation on disk);
    # idle = ~342 small file checks, a few seconds of work a minute at most
    Job("quran_prepare", MIN, "* * * * *", via="minute_jobs"),
    # geminioff: idle = one indexed read; ONE Gemini request a day while off
    Job("gemini_probe", MIN, "* * * * *", via="minute_jobs"),
    # aimoney: ads per AI answer recomputed once a local day (idle = one read)
    Job("ad_money_tick", MIN, "* * * * *", via="minute_jobs"),
    # emailrel: Gmail bounce reports over IMAP, gated inside to every 15 min
    Job("email_bounces", MIN, "* * * * *", via="minute_jobs"),
    Job("ai_exam", MIN, "* * * * *", via="minute_jobs"),          # aifinal nightly exam
    # bizai: Market group-buy expiry (gated inside: every 30 min) and the
    # weekly Bangla business report (gated: Friday from 10:00 Dhaka, once per
    # ISO week) — both ride minute_jobs (owner: no new cron lines)
    Job("market_pool_sweep", MIN, "* * * * *", via="minute_jobs"),
    Job("bizai_weekly", MIN, "* * * * *", via="minute_jobs"),
    # cctvconnect: brand-cloud events + cloud DVR health + the daily CCTV
    # green check; idle (no key / no link / not 09:00) = two cheap reads
    Job("cctv_connect_tick", MIN, "* * * * *", via="minute_jobs"),
    # nearby: pulls the monthly OSM emergency files (GitHub release assets);
    # idle = one DB read, manifest every 6 h, one country per run
    Job("nearby_import", MIN, "* * * * *", via="minute_jobs"),
    # citydata: City Service data import (6-hourly manifest) + hourly trip
    # learning / crowd fares; idle = two small reads
    Job("city_tick", MIN, "* * * * *", via="minute_jobs"),
    # messv2: night-before bazar turn reminder (gated 20:00+, once per turn)
    Job("mess_tick", MIN, "* * * * *", via="minute_jobs"),
    # vision-5: evening-before push for the owner's official Ramadan start
    # (gated 16:00 -> quiet hours, once per start); idle = one indexed read
    Job("ramadan_tick", MIN, "* * * * *", via="minute_jobs"),
    # livemon: read-only daily live health (Play vitals, crashes, 5xx, signups,
    # payments) -> logs/live_monitor_*.{json,txt}; gated: once a day from 06:00
    Job("live_monitor", MIN, "* * * * *", via="minute_jobs"),
    # moneybar: TCB (govt) market prices, once a day (19:40 Dhaka)
    Job("tcb_prices_fetch", DAY, "40 13 * * *", "nice -n15 ionice -c3", lock=True,
        max_s=5 * MIN),
)
JOB_BY_NAME = {j.name: j for j in JOBS}
# What `manage.py minute_jobs` runs, in order: (job name, call_command kwargs).
MINUTE_JOBS = (# minfold: calls_sweep FIRST — a ringing / connecting call
               # must end on time (45 s / 20 s rules), nothing may delay it
               ("calls_sweep", {}),
               ("journey_sweep", {"quiet": True}), ("antitheft_escalate", {}),
               ("school_mode_tick", {"quiet": True}),
               # minfold: CCTV guard steps (no-sale, escalation, offline);
               # not quiet: its one JSON line per minute, as from its own line
               ("shop_guard_tick", {}),
               # minfold: due reminder pushes (the phone's own alarm is the
               # main ring; this is the backup, so after the safety jobs)
               ("push_due_reminders", {}),
               # owner 2 Nov: returns at once when EZVIZ is off / has no key
               ("ezviz_poll_alarms", {}),
               # p3docs: cheap; returns at once when no link has ended
               ("vault_share_purge", {"quiet": True}),
               # viewonce: cheap indexed sweep; returns at once when none
               ("view_once_purge", {"quiet": True}),
               # carecall: a scheduled ring is safety-adjacent -> before nearby
               ("carecall_tick", {"quiet": True}),
               # fcbrain: night news at each member's time + monthly
               # "who can see you" card; one indexed scan, cheap
               ("family_brain_tick", {"quiet": True}),
               # aifinal: AI usage log retention (90 days), bounded batch
               ("ai_usage_purge", {"quiet": True}),
               # aifinal: nightly AI exam — idle unless the owner switched it on
               # AND it is 02-05 local; 15 s slices, nightly $ cap
               ("ai_exam", {"tick": True, "quiet": True}),
               # bizai: gated, so idle minutes are one indexed stamp read
               ("market_pool_sweep", {"tick": True}),
               ("bizai_weekly", {"tick": True}),
               # cctvconnect: idle = one indexed read (no active link / key)
               ("cctv_connect_tick", {"quiet": True}),
               # nearby: after the safety jobs; idle = one DB read, a monthly
               # import is one country per run
               ("nearby_import", {"quiet": True}),
               # citydata: after nearby; idle = two small reads
               ("city_tick", {"quiet": True}),
               ("mess_tick", {"quiet": True}),   # messv2
               ("ramadan_tick", {"quiet": True}),   # vision-5
               # geminioff: Gemini 24 h breaker — one check a day while off
               ("gemini_probe", {"quiet": True}),
               # aimoney: ads per AI answer, once a day; idle = one read
               ("ad_money_tick", {"quiet": True}),
               # emailrel: idle = one indexed read (every 15 min, email set up)
               ("email_bounces", {"tick": True, "quiet": True}),
               # livemon: idle = one stamp read; once a day 06:00 Dhaka
               ("live_monitor", {"tick": True}),
               # train-engine: 24 h purge of rider points + live refresh;
               # idle = two indexed reads
               ("train_engine_tick", {"quiet": True}),
               # share: Assisto Share backstop; idle = a few indexed reads
               ("share_tick", {"quiet": True}),
               # minfold: Business AI webhook backstop (the web worker normally
               # handles each event within a second) and the coturn sample
               ("bizagent_process", {}),
               ("turn_monitor", {}),

               # speed-slow3: after the safety jobs; bounded (3 s budget)
               ("quran_prepare", {"quiet": True}),
               # flagprep: LAST, 20 s budget — never delays the safety jobs above
               ("agent_core_run", {"seconds": 20.0}))


MINUTE_JOB_NAMES = tuple(n for n, _ in MINUTE_JOBS)

# minfold: per-job time budget inside `manage.py minute_jobs` (seconds). A job
# still running at its budget is stopped (SystemExit 124 -> the heartbeat says
# "stopped by the time limit", ops_watch shows it as failing) and the next job
# runs. Sweeps are bounded + idempotent, so the rest is done next minute.
MINUTE_JOB_DEFAULT_BUDGET_S = 10
MINUTE_JOB_BUDGET_S = {
    "shop_guard_tick": 15, "push_due_reminders": 15, "bizagent_process": 15,
    # one-country import / data import, gated to a few runs a day
    "nearby_import": 30, "city_tick": 30,
    "ai_exam": 25,              # 15 s exam slices
    "agent_core_run": 25,       # its own soft budget is 20 s (--seconds)
}
# The whole minute_jobs run ends by this many seconds after it started: a job
# that would start later is skipped this minute (it runs next minute), a job
# never gets more than the time left. Start offset 3 s + boot ~1.5 s + 40 s
# = done ~45 s past the minute, well before the next run.
MINUTE_JOBS_DEADLINE_S = 40
MINUTE_JOBS_MIN_SLICE_S = 3   # less time left than this -> skip, never start


def minute_job_budget(name):
    return MINUTE_JOB_BUDGET_S.get(name, MINUTE_JOB_DEFAULT_BUDGET_S)


# minfold: every recurring cron line starts `sleep N && ` (N = 3..51 s) so the
# jobs never all boot Django at second 0 of the same minute. Sub-hourly jobs
# get hand-spread offsets clear of minute_jobs (starts at 3 s); the rest a
# stable per-name offset. is_scheduled() matches `manage.py <name>` anywhere
# in a line, so a `sleep N && ` prefix never hides a job.
MINUTE_JOBS_OFFSET_S = 3
CRON_OFFSETS = {
    "bizagent_couriers": 18, "ops_watch": 21, "purge_web_photos": 24,
    "uptime_check": 27, "purge_disappearing": 30, "check_went_dark": 33,
    "retention_run": 36, "booking_reminders": 39, "world_refresh": 42,
    "ai_health_check": 45, "agent_nudges": 48, "tagada_sweep": 51,
}


def start_offset(name):
    """Seconds a job's cron line sleeps before it starts (3..51)."""
    if name in CRON_OFFSETS:
        return CRON_OFFSETS[name]
    return 3 + zlib.crc32(name.encode()) % 49

# The root service watchdog line (it lives in /etc/cron.d/assisto-watchdog).
WATCHDOG_LINE = ("*/5 * * * * root systemctl is-active --quiet assisto || systemctl "
                 "restart assisto; systemctl is-active --quiet coturn || systemctl "
                 "restart coturn")


WATCHDOG_FILE = "/etc/cron.d/assisto-watchdog"
# jobs whose line lives in its own /etc/cron.d file (not assisto-app)
OWN_FILES = {"backup": "/etc/cron.d/assisto-backup"}


def minute_jobs_cron_line():
    """The one line that runs every MINUTE_JOBS job (it replaced the old
    stand-alone per-minute lines). No outer flock on purpose: each job takes
    its own lock inside, so a slow journey sweep never holds back the
    anti-theft backstop. No outer timeout either: every job has its own
    budget and the run ends by MINUTE_JOBS_DEADLINE_S."""
    return ("* * * * * ubuntu sleep %d && cd %s/backend && nice -n10 %s manage.py "
            "minute_jobs --log-dir %s >> %s/minute_jobs.log 2>&1"
            % (MINUTE_JOBS_OFFSET_S, APP, PY, CRON_LOGS, CRON_LOGS))

# opslife (16 Dec): "postgresql" is only the umbrella unit (active/exited even
# when the cluster is down) — watch the real cluster unit and redis too.
SERVICES = ("assisto", "assisto-tracker", "assisto-photo-worker", "coturn", "postgresql",
            "postgresql@16-main", "redis-server", "nginx", "caddy")


# ------------------------------------------------------------ heartbeats
def _now():
    return timezone.now()


def record_start(name):
    try:
        from .models import JobHeartbeat
        hb, _ = JobHeartbeat.objects.get_or_create(name=name[:48])
        hb.last_start = _now()
        hb.running = True
        hb.save(update_fields=["last_start", "running"])
    except Exception as e:  # noqa: BLE001 — never break the job
        log.warning("ops_health: start heartbeat %s failed (%s)", name, type(e).__name__)


def record_finish(name, rc, duration_ms, error=""):
    try:
        from django.db.models import F
        from .models import JobHeartbeat
        now = _now()
        JobHeartbeat.objects.get_or_create(name=name[:48])
        upd = dict(last_finish=now, last_rc=int(rc), running=False,
                   last_duration_ms=max(0, int(duration_ms)),
                   last_error=str(error or "")[:200])
        if int(rc) == 0:
            upd.update(last_ok=now, runs_ok=F("runs_ok") + 1, fails_in_row=0)
        else:
            upd.update(runs_failed=F("runs_failed") + 1,
                       fails_in_row=F("fails_in_row") + 1)
        JobHeartbeat.objects.filter(name=name[:48]).update(**upd)
    except Exception as e:  # noqa: BLE001
        log.warning("ops_health: finish heartbeat %s failed (%s)", name, type(e).__name__)


TERM_RC = 143          # what a SIGTERM (cron `timeout`) is recorded as
KILLED_RCS = (124, 137, TERM_RC)


def _term_to_exit(signum, frame):  # noqa: ARG001
    raise SystemExit(TERM_RC)


def _install_term_handler():
    """While a tracked job runs in the main thread, SIGTERM (sent by the cron
    line's `timeout`) becomes SystemExit(143) so the heartbeat records the
    kill instead of staying "running" forever. Only replaces the DEFAULT
    handler; returns the previous one (None = nothing changed)."""
    try:
        import signal
        import threading
        if threading.current_thread() is not threading.main_thread():
            return None
        prev = signal.getsignal(signal.SIGTERM)
        if prev is not signal.SIG_DFL:
            return None
        signal.signal(signal.SIGTERM, _term_to_exit)
        return prev
    except Exception:  # noqa: BLE001
        return None


def _restore_term_handler(prev):
    if prev is None:
        return
    try:
        import signal
        signal.signal(signal.SIGTERM, prev)
    except Exception:  # noqa: BLE001
        pass


def stamp_get(name):
    """bizai (owner: no new cron lines): the last time a GATED minute_jobs job
    really did its work (its heartbeat row is touched every minute, so the
    gate keeps its own stamp row '<name>.done'). None = never / unreadable."""
    try:
        from .models import JobHeartbeat
        hb = JobHeartbeat.objects.filter(name=(name + ".done")[:48]).first()
        return hb.last_ok if hb else None
    except Exception as e:  # noqa: BLE001 — a missing stamp only means "due"
        log.warning("ops_health: stamp %s unreadable (%s)", name, type(e).__name__)
        return None


def stamp_set(name, when=None):
    try:
        from .models import JobHeartbeat
        JobHeartbeat.objects.update_or_create(name=(name + ".done")[:48],
                                              defaults={"last_ok": when or _now()})
    except Exception as e:  # noqa: BLE001 — worst case the job runs again (idempotent)
        log.warning("ops_health: stamp %s not saved (%s)", name, type(e).__name__)


def track_job(name):
    """Decorator for ``Command.handle``: heartbeat around the run. The job's
    own result / exception / SystemExit pass through unchanged. The wrapper
    carries ``ops_job = name`` (tests check every JOBS entry has it)."""
    def deco(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            t0 = time.monotonic()
            record_start(name)
            prev = _install_term_handler()
            rc, err = 0, ""
            try:
                return fn(*args, **kwargs)
            except SystemExit as e:
                code = e.code
                rc = code if isinstance(code, int) else (0 if code is None else 1)
                err = "" if rc == 0 else "exit %s" % rc
                raise
            except BaseException as e:  # noqa: BLE001 — recorded, then re-raised
                rc, err = 1, type(e).__name__
                raise
            finally:
                _restore_term_handler(prev)
                if rc in KILLED_RCS:
                    err = "stopped by the time limit (exit %s)" % rc
                record_finish(name, rc, (time.monotonic() - t0) * 1000, err)
        wrapper.ops_job = name
        return wrapper
    return deco


# ------------------------------------------------------------ cron
_CRON_COMMENT = re.compile(r"^\s*#")


def installed_cron_text():
    """Installed schedules, read-only: the user crontab + /etc/cron.d/*.
    Comment lines dropped. Never raises."""
    parts = []
    try:
        r = subprocess.run(["crontab", "-l"], capture_output=True, text=True, timeout=5)
        if r.returncode == 0:
            parts.append(r.stdout)
    except Exception:  # noqa: BLE001
        pass
    for f in sorted(glob.glob("/etc/cron.d/*")):
        try:
            parts.append(Path(f).read_text(errors="replace"))
        except Exception:  # noqa: BLE001
            pass
    lines = [ln for txt in parts for ln in txt.splitlines()
             if ln.strip() and not _CRON_COMMENT.match(ln)]
    return "\n".join(lines)


def _manage_pat(name):
    return r"manage\.py\s+%s(?:\s|$)" % re.escape(name)


def _job_pat(job, own_only=False):
    if job.kind == "backup":
        return r"migration/backup\.sh"
    if job.kind == "restore_test":
        return r"restore_test\.sh"
    names = [job.name] + ([job.via] if (job.via and not own_only) else [])
    return r"manage\.py\s+(?:%s)(?:\s|$)" % "|".join(re.escape(n) for n in names)


def is_scheduled(job, cron_text):
    return re.search(_job_pat(job), cron_text or "", re.M) is not None


def schedule_count(job, cron_text):
    """How many installed (uncommented) lines run this job — its own line
    plus the minute_jobs line for a via job. More than 1 = it runs twice."""
    pat = re.compile(_job_pat(job))
    return sum(1 for ln in (cron_text or "").splitlines() if pat.search(ln))


def old_standalone_lines(cron_text):
    """Uncommented stand-alone lines of jobs that must ride minute_jobs ->
    [(job name, line)]. With the minute_jobs line also installed the job
    runs twice a minute (the old #OFF lines must stay off / be deleted)."""
    out = []
    for j in JOBS:
        if j.via != "minute_jobs":
            continue
        pat = re.compile(_job_pat(j, own_only=True))
        out += [(j.name, ln) for ln in (cron_text or "").splitlines() if pat.search(ln)]
    return out


def unknown_scheduled(cron_text):
    """manage.py commands in the installed cron that are NOT in JOBS (so no
    ops_watch row): sorted names."""
    known = {j.name for j in JOBS} | {"minute_jobs"}
    found = set(re.findall(r"manage\.py\s+([A-Za-z0-9_]+)", cron_text or ""))
    return sorted(found - known)


def missing_cron(cron_text=None):
    """Jobs with no installed cron line -> [(job, exact line to add)]. A via
    job gets the minute_jobs line, never its old stand-alone one."""
    text = installed_cron_text() if cron_text is None else cron_text
    return [(j, j.recommended_line()) for j in JOBS if not is_scheduled(j, text)]


CRON_FILE_HEADER = (
    "# /etc/cron.d/assisto-app — generated by `manage.py ops_cron_file` from\n"
    "# core/ops_health.JOBS (read-only renderer; it never installs anything).\n"
    "# Every job: flock -n (never overlaps itself) + timeout (bounded runtime)\n"
    "# + heartbeat (@track_job) watched by ops_watch every 5 minutes.\n")


def render_cron_file():
    """The full recommended /etc/cron.d/assisto-app text: the minute_jobs
    line once (it runs every MINUTE_JOBS job), every other job's line in JOBS
    order; the backup line and the root service watchdog are shown as
    comments because they live in their own cron.d files. Pure text —
    nothing is read or written."""
    lines = [CRON_FILE_HEADER.rstrip("\n"),
             "# per-minute jobs in one process: " + " ".join(MINUTE_JOB_NAMES),
             minute_jobs_cron_line()]
    for j in JOBS:
        if j.via == "minute_jobs" or j.name in OWN_FILES:
            continue
        lines.append("# %s — every %s, healthy under %ss, stopped after %ss" % (
            j.name, _every(j.interval), j.max_runtime_s, j.kill_s))
        lines.append(j.cron_line())
    # these live in their own /etc/cron.d files on the box — NOT repeated
    # here (a copy in both files would run them twice)
    for name, path in OWN_FILES.items():
        lines.append("# %s: stays in %s — %s" % (name, path, JOB_BY_NAME[name].cron_line()))
    lines.append("# service watchdog (root): stays in %s — %s" % (WATCHDOG_FILE, WATCHDOG_LINE))
    return "\n".join(lines) + "\n"


def _every(interval):
    if interval >= 28 * DAY:
        return "month"
    if interval >= 7 * DAY:
        return "week"
    if interval >= DAY:
        return "day"
    if interval >= HOUR:
        return "%d h" % (interval // HOUR)
    return "%d min" % (interval // MIN)


def cron_diff(cron_text):
    """Recommended vs installed -> dict(missing=[(name, line)], double=[(name,
    copies)], old_lines=[(name, line)], unknown=[names])."""
    return {
        "missing": [(j.name, line) for j, line in missing_cron(cron_text)],
        "double": [(j.name, n) for j in JOBS
                   for n in [schedule_count(j, cron_text)] if n > 1],
        "old_lines": old_standalone_lines(cron_text),
        "unknown": unknown_scheduled(cron_text),
    }


# ------------------------------------------------------------ job status
def backup_files(backup_dir=None):
    d = backup_dir or getattr(settings, "OPS_BACKUP_DIR",
                              "/home/ubuntu/assisto_migration_backups")
    out = []
    try:
        for p in glob.glob(os.path.join(d, "assisto_backup_*.tar.gz.enc")):
            st = os.stat(p)
            out.append({"name": os.path.basename(p), "size": st.st_size,
                        "mtime": datetime.fromtimestamp(st.st_mtime, tz=dt_tz.utc)})
    except Exception:  # noqa: BLE001
        pass
    out.sort(key=lambda x: x["mtime"], reverse=True)
    return out


def offsite_state(log_path=None):
    """Last 'OFFSITE:' line of the backup log: uploaded / failed / not_configured / unknown."""
    p = log_path or os.path.join(LOGS, "backup.log")
    try:
        with open(p, "rb") as fh:
            fh.seek(0, 2)
            fh.seek(max(0, fh.tell() - 20000))
            tail = fh.read().decode(errors="replace")
    except Exception:  # noqa: BLE001
        return "unknown"
    lines = [ln for ln in tail.splitlines() if ln.startswith("OFFSITE:")]
    if not lines:
        return "unknown"
    last = lines[-1]
    if "uploaded" in last:
        return "uploaded"
    if "FAILED" in last:
        return "failed"
    if "not configured" in last:
        return "not_configured"
    return "unknown"


def restore_test_result(path=None):
    """The last restore drill's JSON result (migration/restore_test.sh), or None."""
    import json
    p = path or os.path.join(LOGS, "restore_test_last.json")
    try:
        return json.loads(Path(p).read_text())
    except Exception:  # noqa: BLE001
        return None


def job_status(job, hb=None, first_seen=None, now=None, scheduled=True,
               backups=None, restore=None, copies=1):
    """-> dict(status, detail, last_run, last_ok, rc, duration_ms, next_due).

    status: ok | late | failing | stuck | waiting (no heartbeat yet, still
    inside the first grace period) | not_scheduled | double_run (``copies``
    installed lines run it) | slow (last run longer than job.max_runtime_s)."""
    now = now or _now()
    last_run = getattr(hb, "last_finish", None) or getattr(hb, "last_start", None)
    last_ok = getattr(hb, "last_ok", None)
    rc = getattr(hb, "last_rc", None)
    if job.kind == "backup" and backups is not None:
        if backups:
            newest = backups[0]["mtime"]
            last_ok = max(filter(None, [last_ok, newest]))
            last_run = max(filter(None, [last_run, newest]))
            if rc is None:
                rc = 0
    if job.kind == "restore_test" and restore:
        try:
            at = datetime.fromisoformat(restore.get("finished_at"))
            if at.tzinfo is None:
                at = at.replace(tzinfo=dt_tz.utc)
            last_run = max(filter(None, [last_run, at]))
            if restore.get("ok"):
                last_ok = max(filter(None, [last_ok, at]))
                if rc is None or (getattr(hb, "last_finish", None) or at) <= at:
                    rc = 0
            elif (last_ok is None or at >= last_ok):
                rc = 1
        except Exception:  # noqa: BLE001
            pass
    out = {"status": "ok", "detail": "", "last_run": last_run, "last_ok": last_ok,
           "rc": rc, "duration_ms": getattr(hb, "last_duration_ms", None),
           "next_due": None, "fails_in_row": getattr(hb, "fails_in_row", 0) or 0}
    limit = timedelta(seconds=job.interval + job.grace_s)
    if last_run is not None:
        out["next_due"] = last_run + timedelta(seconds=job.interval)
    if not scheduled and last_run is None:
        out.update(status="not_scheduled", detail="no cron line installed")
        return out
    # a run that started long ago and never finished
    if getattr(hb, "running", False) and hb.last_start is not None:
        stuck_after = timedelta(seconds=max(2 * job.interval + job.grace_s, 30 * MIN))
        if now - hb.last_start > stuck_after:
            out.update(status="stuck", detail="running since %s"
                       % hb.last_start.strftime("%Y-%m-%d %H:%M UTC"))
            return out
    if rc not in (None, 0):
        out.update(status="failing", detail="exit code %s%s" % (
            rc, (" (%s)" % hb.last_error) if getattr(hb, "last_error", "") else ""))
        return out
    if copies and copies > 1:
        out.update(status="double_run", detail=(
            "%d installed cron lines run this job (expected 1) — it runs twice; "
            "keep only: %s" % (copies, job.recommended_line())))
        return out
    ref = last_ok or last_run
    if ref is None:
        start = first_seen or now
        if now - start > limit:
            out.update(status="late", detail="no run recorded since monitoring began %s"
                       % start.strftime("%Y-%m-%d %H:%M UTC"))
        else:
            out.update(status="waiting", detail="no run recorded yet")
        if not scheduled:
            out.update(status="not_scheduled", detail="no cron line installed")
        return out
    if now - ref > limit:
        out.update(status="late", detail="last successful run %s ago" % _ago(now - ref))
        return out
    dur = out["duration_ms"]
    if dur and dur > job.max_runtime_s * 1000:
        out.update(status="slow", detail="last run took %ds (limit %ds; stopped at %ds)"
                   % (dur // 1000, job.max_runtime_s, job.kill_s))
    return out


def _ago(td):
    s = int(td.total_seconds())
    if s >= 2 * DAY:
        return "%d days" % (s // DAY)
    if s >= 2 * HOUR:
        return "%d h" % (s // HOUR)
    return "%d min" % max(1, s // MIN)


BAD_JOB = ("late", "failing", "stuck", "not_scheduled", "slow", "double_run")


# ------------------------------------------------------------ services
def parse_systemctl_show(text):
    """`systemctl show -p LoadState -p ActiveState -p SubState` output -> dict."""
    out = {}
    for ln in (text or "").splitlines():
        if "=" in ln:
            k, v = ln.split("=", 1)
            out[k.strip()] = v.strip()
    return out


def classify_service(props):
    """-> 'ok' | 'down' | 'absent' | 'unknown' from parsed systemctl props."""
    load = props.get("LoadState", "")
    active = props.get("ActiveState", "")
    if not load and not active:
        return "unknown"
    if load == "not-found":
        return "absent"
    if active in ("active", "reloading", "activating"):
        return "ok"
    return "down"


def _systemctl_show(unit):
    r = subprocess.run(["systemctl", "show", "-p", "LoadState", "-p",
                        "ActiveState", "-p", "SubState", unit],
                       capture_output=True, text=True, timeout=5)
    return r.stdout


def service_status(unit, runner=None):
    """Read-only. runner(unit) -> stdout text (tests inject one)."""
    try:
        text = (runner or _systemctl_show)(unit)
    except Exception:  # noqa: BLE001
        text = ""
    props = parse_systemctl_show(text)
    return {"unit": unit, "status": classify_service(props),
            "active": props.get("ActiveState", ""), "sub": props.get("SubState", "")}


def disk_state(path="/"):
    try:
        du = shutil.disk_usage(path)
        return {"used_pct": round(du.used * 100 / du.total, 1),
                "free_gb": round(du.free / 1e9, 1), "total_gb": round(du.total / 1e9, 1)}
    except Exception:  # noqa: BLE001
        return {"used_pct": None, "free_gb": None, "total_gb": None}


# ------------------------------------------------------------ snapshot
def snapshot(now=None, cron_text=None, service_runner=None):
    """Everything the System health page and ops_watch need. Never raises
    for an individual check."""
    from .models import JobHeartbeat, OpsAlertState
    now = now or _now()
    if cron_text is None:
        cron_text = installed_cron_text()
    cron_known = bool(cron_text.strip())
    hbs = {h.name: h for h in JobHeartbeat.objects.all()}
    seen = {s.key: s.first_seen for s in OpsAlertState.objects.filter(key__startswith="job:")}
    backups = backup_files()
    restore = restore_test_result()
    jobs = []
    for j in JOBS:
        sched = is_scheduled(j, cron_text) if cron_known else True
        copies = schedule_count(j, cron_text) if cron_known else 1
        st = job_status(j, hbs.get(j.name), seen.get("job:" + j.name), now,
                        scheduled=sched, backups=backups, restore=restore,
                        copies=copies)
        st.update(name=j.name, interval=j.interval, scheduled=sched, copies=copies,
                  max_s=j.max_runtime_s, cron_line=j.recommended_line())
        jobs.append(st)
    services = [service_status(u, service_runner) for u in SERVICES]
    return {"now": now, "jobs": jobs, "services": services, "disk": disk_state(),
            "backups": backups, "offsite": offsite_state(), "restore": restore,
            "offsite_check": offsite_check_result(),
            "cron_known": cron_known,
            "unknown_cron": unknown_scheduled(cron_text) if cron_known else [],
            "missing": [(j["name"], j["cron_line"]) for j in jobs if not j["scheduled"]]}


def checks_from(snap):
    """-> [(key, bad, detail, need)] — `need` = consecutive bad runs before
    the first alert (services 2, like uptime_check; jobs 1: lateness already
    has its own grace)."""
    out = []
    for j in snap["jobs"]:
        bad = j["status"] in BAD_JOB
        detail = "%s: %s%s" % (j["name"], j["status"],
                               (" — " + j["detail"]) if j["detail"] else "")
        if j["status"] == "not_scheduled":
            detail += ". Add: " + j["cron_line"]
        # one slow run can be a blip: alert when two checks in a row see it
        need = 2 if j["status"] == "slow" else 1
        out.append(("job:" + j["name"], bad, detail[:300], need))
    for s in snap["services"]:
        if s["status"] == "absent":
            continue
        out.append(("svc:" + s["unit"], s["status"] == "down",
                    "service %s is %s (%s)" % (s["unit"], s["active"] or "?", s["sub"] or "?"), 2))
    out.extend(offsite_checks(snap.get("offsite"), snap.get("offsite_check")))
    return out


def offsite_check_result(path=None):
    """The last offsite_check JSON (manage.py offsite_check), or None."""
    import json
    p = path or os.path.join(LOGS, "offsite_check.json")
    try:
        return json.loads(Path(p).read_text())
    except Exception:  # noqa: BLE001
        return None


def offsite_checks(offsite_log_state, result):
    """opslife (16 Dec): the off-site copy is the only backup that survives a
    lost server. -> [(key, bad, detail, need)].
      * "offsite": the last backup.sh run's OFFSITE: line says FAILED / not
        configured, or the hourly listing (offsite_check) found the newest
        off-site copy stale (> 26 h), empty, without its .sha256, of the wrong
        size, or could not list the store at all.
    Before offsite_check ever ran (result None) only the backup log counts;
    the job's own "not_scheduled"/"late" row covers a check that never runs."""
    problems = []
    if offsite_log_state == "failed":
        problems.append("last nightly upload to the off-site store FAILED")
    elif offsite_log_state == "not_configured":
        problems.append("off-site store not configured — backups exist only on this server")
    if result and not result.get("ok"):
        problems.append(str(result.get("reason") or "off-site check failed"))
    if problems:
        detail = "off-site backup: " + "; ".join(problems)
    elif result:
        detail = "off-site backup: %s (%s copies)" % (result.get("reason", "ok"),
                                                     result.get("copies"))
    else:
        detail = "off-site backup: last upload %s" % (offsite_log_state or "unknown")
    return [("offsite", bool(problems), detail[:300], 1)]


REMIND_EVERY = timedelta(hours=24)


def evaluate(checks, now=None):
    """Advance OpsAlertState for each check. -> (new_bad, reminders, recovered)
    lists of detail strings. Persists state; never raises per check."""
    from .models import OpsAlertState
    now = now or _now()
    new_bad, remind, recovered = [], [], []
    for key, bad, detail, need in checks:
        try:
            st, _ = OpsAlertState.objects.get_or_create(key=key[:64],
                                                        defaults={"first_seen": now})
            if bad:
                st.bad_count += 1
                st.detail = detail[:300]
                if not st.bad and st.bad_count >= need:
                    st.bad, st.since, st.alerted_at = True, now, now
                    new_bad.append(detail)
                elif st.bad and (st.alerted_at is None or now - st.alerted_at >= REMIND_EVERY):
                    st.alerted_at = now
                    remind.append(detail)
            else:
                if st.bad:
                    recovered.append("%s — OK again (problem since %s)" % (
                        key, st.since.strftime("%Y-%m-%d %H:%M UTC") if st.since else "?"))
                st.bad, st.bad_count, st.since = False, 0, None
                st.detail = detail[:300]
            st.save()
        except Exception as e:  # noqa: BLE001
            log.warning("ops_health: evaluate %s failed (%s)", key, type(e).__name__)
    return new_bad, remind, recovered


def compose(new_bad, remind, recovered):
    """One owner message per ops_watch run, or None."""
    if not (new_bad or remind or recovered):
        return None
    n = len(new_bad) + len(remind)
    if n:
        subject = "Assisto ops: %d problem%s" % (n, "" if n == 1 else "s")
    else:
        subject = "Assisto ops: recovered"
    parts = []
    if new_bad:
        parts.append("NEW:\n" + "\n".join("- " + d for d in new_bad))
    if remind:
        parts.append("STILL BAD:\n" + "\n".join("- " + d for d in remind))
    if recovered:
        parts.append("RECOVERED:\n" + "\n".join("- " + d for d in recovered))
    parts.append("Owner Admin -> System health: https://lifeassisto.com/owner/system")
    return subject, "\n\n".join(parts)
