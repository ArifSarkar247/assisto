"""minutejobs — the per-minute jobs in ONE process (core.ops_health.MINUTE_JOBS,
in that order: calls_sweep first, agent_core_run last).

Why: each `manage.py <job>` process pays the Django start-up (~0.85 s CPU:
352 model classes, psycopg, django.http) plus, unless skipped, the system
checks, which import the whole URLconf / every view (~0.7 s CPU). Separate
per-minute lines paid that once each, all in the same busy minute, and the
live API (3 sync workers on 2 CPUs) went over 1 s. Here it is paid once, and
checks are skipped (call_command never runs them; requires_system_checks = []).
minfold (25 Dec): push_due_reminders, calls_sweep, turn_monitor,
shop_guard_tick and bizagent_process folded in too.

Same behaviour as the old stand-alone lines:
* each job takes its OWN existing flock (/tmp/assisto-<job>.lock, the very
  file `flock -n` used), non-blocking: a job whose previous run still holds
  its lock is skipped silently, exactly like `flock -n` — the other jobs
  still run. No outer lock, so a slow journey sweep never holds back the
  anti-theft backstop, and two overlapping minutes never double-run a job;
* each job's own heartbeat (@track_job on its handle) is recorded as today,
  so ops_watch keeps seeing every job;
* isolation: a job that raises (or exits) is logged with its traceback and the
  next job still runs; the DB connection is reset in between;
* time budget (minfold): each job gets ops_health.minute_job_budget(name)
  seconds (SIGALRM -> SystemExit 124 = "stopped by the time limit" in its
  heartbeat), never more than the time left before MINUTE_JOBS_DEADLINE_S; a
  job with less than MINUTE_JOBS_MIN_SLICE_S left is skipped this minute;
* timing (minfold): one line per run with every job's duration + state
  (ok / fail / timeout / locked / late) -> <log-dir>/minute_jobs_timing.log
  and syslog tag `assisto-minute-jobs` (journalctl -t assisto-minute-jobs);
  without --log-dir it goes to stdout;
* --log-dir DIR appends each job's output to DIR/<job>.log (the same files the
  old lines wrote), otherwise everything goes to stdout;
* exit code 1 when any job failed or was stopped, else 0.

Crontab: see core.ops_health.minute_jobs_cron_line()
"""
import fcntl
import os
import signal
import sys
import threading
import time
import traceback
from contextlib import contextmanager

from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import connections

from core import ops_health


def reset_db():
    """Each job starts on a fresh DB connection, as in its own process, so a
    broken connection / aborted transaction never leaks into the next job.
    (Inside an atomic block — only in tests — the connection is left alone.)"""
    for conn in connections.all(initialized_only=True):
        try:
            if not conn.in_atomic_block:
                conn.close()
        except Exception:
            pass


@contextmanager
def job_lock(name):
    """Non-blocking flock on the job's lock file (flock(1)-compatible).
    Yields True when taken, False when another run holds it."""
    fh = open(ops_health.lock_path(name), "a")
    try:
        try:
            fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            yield False
            return
        try:
            yield True
        finally:
            fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
    finally:
        fh.close()


TIMEOUT_RC = 124   # what `timeout(1)` exits with; ops_health.KILLED_RCS


class JobTimeout(SystemExit):
    """Raised in the job by SIGALRM at its budget. A SystemExit (not an
    Exception) so a job's own `except Exception` never swallows it, and
    @track_job records "stopped by the time limit (exit 124)"."""

    def __init__(self):
        super().__init__(TIMEOUT_RC)


def _on_alarm(signum, frame):  # noqa: ARG001
    raise JobTimeout()


@contextmanager
def time_budget(seconds):
    """Stop the body after `seconds` (main thread only; elsewhere — never in
    cron — it runs unbounded). The previous handler / timer are restored."""
    if seconds is None or threading.current_thread() is not threading.main_thread():
        yield
        return
    prev = signal.signal(signal.SIGALRM, _on_alarm)
    signal.setitimer(signal.ITIMER_REAL, max(float(seconds), 0.01))
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, prev)


def write_syslog(line):
    try:
        import syslog
        syslog.openlog("assisto-minute-jobs", 0, syslog.LOG_USER)
        syslog.syslog(syslog.LOG_INFO, line)
        syslog.closelog()
    except Exception:
        pass


class Command(BaseCommand):
    help = "Run the per-minute jobs (core.ops_health.MINUTE_JOBS) in one process."
    requires_system_checks = []

    def add_arguments(self, parser):
        parser.add_argument("--log-dir", default="",
                            help="append each job's output to <dir>/<job>.log")
        parser.add_argument("--only", action="append", default=[],
                            help="run only this job (repeatable; for manual use)")

    def handle(self, *args, **opts):
        failed, timing = [], []
        t_start = time.monotonic()
        for name, kwargs in ops_health.MINUTE_JOBS:
            if opts["only"] and name not in opts["only"]:
                continue
            left = ops_health.MINUTE_JOBS_DEADLINE_S - (time.monotonic() - t_start)
            if left < ops_health.MINUTE_JOBS_MIN_SLICE_S:
                timing.append((name, 0, "late"))     # runs next minute
                continue
            budget = min(ops_health.minute_job_budget(name), left)
            if "seconds" in kwargs:                  # a job with its own soft budget
                kwargs = dict(kwargs, seconds=max(1.0, min(kwargs["seconds"], budget - 2)))
            t0 = time.monotonic()
            state = self.run_one(name, kwargs, opts["log_dir"], budget)
            timing.append((name, int((time.monotonic() - t0) * 1000), state))
            if state in ("fail", "timeout"):
                failed.append(name)
        self.write_timing(timing, time.monotonic() - t_start, opts["log_dir"])
        if failed:
            self.stderr.write("minute_jobs: failed: %s" % " ".join(failed))
            sys.exit(1)

    def write_timing(self, timing, total_s, log_dir):
        """One line per run: total + each job's ms and state (minfold)."""
        line = "minute_jobs total=%.2fs %s" % (total_s, " ".join(
            "%s=%dms%s" % (n, ms, "" if st == "ok" else ":" + st) for n, ms, st in timing))
        if not log_dir:
            self.stdout.write(line)
            return
        try:
            with open(os.path.join(log_dir, "minute_jobs_timing.log"), "a") as fh:
                fh.write("%s %s\n" % (time.strftime("%Y-%m-%dT%H:%M:%S"), line))
        except Exception:
            pass
        write_syslog(line)

    def run_one(self, name, kwargs, log_dir, budget=None):
        """-> "ok" (ran OK), "locked" (skipped by its lock, like flock -n),
        "fail" (raised / non-zero exit / not run) or "timeout" (stopped at
        its budget)."""
        out = None
        try:
            if log_dir:
                out = open(os.path.join(log_dir, "%s.log" % name), "a")
            stream = out or self.stdout
            with job_lock(name) as got:
                if not got:
                    return "locked"
                reset_db()
                try:
                    with time_budget(budget):
                        call_command(name, stdout=stream, stderr=stream, **kwargs)
                    return "ok"
                except SystemExit as e:
                    code = e.code if isinstance(e.code, int) else (0 if e.code is None else 1)
                    if code == 0:
                        return "ok"
                    if isinstance(e, JobTimeout) or code == TIMEOUT_RC:
                        stream.write("%s: stopped after its %.0f s budget\n" % (name, budget or 0))
                        return "timeout"
                    stream.write("%s: exit %s\n" % (name, code))
                    return "fail"
                except Exception:
                    stream.write("%s: FAILED\n%s" % (name, traceback.format_exc()))
                    return "fail"
                finally:
                    try:
                        stream.flush()
                    except Exception:
                        pass
                    reset_db()
        except JobTimeout:
            # the alarm fired between the job's end and the timer reset
            return "timeout"
        except Exception:
            # lock file / log file trouble: report, never skip the next job
            self.stderr.write("minute_jobs: %s not run\n%s" % (name, traceback.format_exc()))
            return "fail"
        finally:
            if out is not None:
                out.close()
