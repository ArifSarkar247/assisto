"""minutejobs: `manage.py minute_jobs` runs journey_sweep then antitheft_escalate
in one process — both run, each keeps its own heartbeat, one failing never
skips the other, each takes its own flock, per-job log files; ops_watch
accepts either the old two cron lines or the new one; the cron commands skip
system checks."""
import os
import tempfile
from io import StringIO
from pathlib import Path
from unittest import mock

from django.core.management import call_command
from django.test import SimpleTestCase, TestCase

from core import ops_health as H
from core.minutejobs_isolation import isolate
from core.management.commands import antitheft_escalate, journey_sweep, minute_jobs
from core.models import AntiTheftEvent, JobHeartbeat


class _Base(TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        # private lock files, livemon report, reminder markers; turn_monitor
        # mocked: parallel test processes never share a file (26 Dec flake)
        isolate(self, self.tmp.name)

    def hb(self, name):
        return JobHeartbeat.objects.filter(name=name).first()

    def run_cmd(self, *args):
        out, err = StringIO(), StringIO()
        self.last_out = self.last_err = ""
        try:
            call_command("minute_jobs", *args, stdout=out, stderr=err)
        finally:
            # each job writes its traceback to the minute_jobs stdout: kept so
            # a failing run can show WHICH job failed and why
            self.last_out, self.last_err = out.getvalue(), err.getvalue()
        return out.getvalue(), err.getvalue()

    def run_all_ok(self, *args):
        """minute_jobs must finish with every job OK; on a failure the
        assertion shows the failing job's traceback."""
        try:
            return self.run_cmd(*args)
        except SystemExit as e:
            self.fail("minute_jobs exit %s\n--- stderr\n%s\n--- stdout\n%s"
                      % (e.code, self.last_err, self.last_out))


class MinuteJobsTests(_Base):
    def test_both_run_in_order_with_their_own_heartbeats(self):
        with mock.patch("core.journey_watch.sweep", return_value={}), \
                mock.patch("core.nearby_list._fetch", side_effect=OSError("offline")), \
                mock.patch("core.management.commands.minute_jobs.call_command",
                           wraps=call_command) as cc:
            self.run_all_ok()
        self.assertEqual([c.args[0] for c in cc.call_args_list],
                         ["calls_sweep", "journey_sweep", "antitheft_escalate", "school_mode_tick", "shop_guard_tick", "push_due_reminders", "ezviz_poll_alarms", "vault_share_purge", "view_once_purge", "carecall_tick", "family_brain_tick", "ai_usage_purge", "ai_exam", "market_pool_sweep", "bizai_weekly", "cctv_connect_tick", "nearby_import", "city_tick", "mess_tick", "ramadan_tick", "gemini_probe", "ad_money_tick", "email_bounces", "live_monitor", "train_engine_tick", "share_tick", "bizagent_process", "turn_monitor", "quran_prepare", "agent_core_run"])
        # minfold: calls_sweep now runs first; journey_sweep keeps --quiet
        self.assertTrue(cc.call_args_list[1].kwargs["quiet"])
        # every job's heartbeat recorded OK, as from its own cron line
        for name in ("journey_sweep", "antitheft_escalate", "school_mode_tick", "agent_core_run",
                     "calls_sweep", "shop_guard_tick", "push_due_reminders",
                     "bizagent_process", "turn_monitor"):
            hb = self.hb(name)
            self.assertIsNotNone(hb, name)
            self.assertEqual(hb.last_rc, 0)
            self.assertIsNotNone(hb.last_ok)
            self.assertFalse(hb.running)
        self.assertIsNone(self.hb("minute_jobs"))   # no extra job in ops_watch

    def test_files_go_to_the_private_dir_only(self):
        # 26 Dec: the live_monitor report (and every other per-job file) of a
        # test run lands in the private dir, never in backend/logs
        with mock.patch("core.journey_watch.sweep", return_value={}), \
                mock.patch("core.nearby_list._fetch", side_effect=OSError("offline")), \
                mock.patch("core.live_monitor.is_due", return_value=True), \
                mock.patch("core.live_monitor.atomic_write",
                           wraps=__import__("core.atomic_file", fromlist=["x"]).atomic_write) as aw:
            self.run_all_ok()
        self.assertTrue(aw.called)
        for c in aw.call_args_list:
            self.assertTrue(os.path.realpath(c.args[0]).startswith(
                os.path.realpath(self.tmp.name) + os.sep), c.args[0])
        self.assertTrue(Path(self.tmp.name, "livemon", "live_monitor_latest.json").exists())
        self.assertTrue(Path(self.tmp.name, "calls_sweep.lock").exists())

    def test_journey_failure_never_skips_antitheft(self):
        with mock.patch("core.journey_watch.sweep", side_effect=RuntimeError("boom")):
            with self.assertRaises(SystemExit) as cm:
                out, _ = self.run_cmd()
        self.assertEqual(cm.exception.code, 1)
        self.assertEqual(self.hb("journey_sweep").last_rc, 1)
        self.assertEqual(self.hb("journey_sweep").last_error, "RuntimeError")
        self.assertEqual(self.hb("antitheft_escalate").last_rc, 0)

    def test_antitheft_failure_after_journey_ok(self):
        with mock.patch("core.journey_watch.sweep", return_value={}), \
                mock.patch.object(AntiTheftEvent.objects, "filter",
                                  side_effect=RuntimeError("db")):
            with self.assertRaises(SystemExit):
                self.run_cmd()
        self.assertEqual(self.hb("journey_sweep").last_rc, 0)
        self.assertEqual(self.hb("antitheft_escalate").last_rc, 1)

    def test_held_lock_skips_only_that_job_like_flock_n(self):
        with mock.patch("core.journey_watch.sweep", return_value={}) as sweep:
            with minute_jobs.job_lock("journey_sweep") as got:
                self.assertTrue(got)
                out, err = self.run_cmd()     # no SystemExit: a skip is not a failure
            self.assertFalse(sweep.called)
            self.assertIsNone(self.hb("journey_sweep"))
            self.assertEqual(self.hb("antitheft_escalate").last_rc, 0)
            # lock released afterwards -> runs again
            self.run_cmd()
            self.assertTrue(sweep.called)
        self.assertEqual(err, "")

    def test_lock_is_the_cron_lock_file(self):
        with mock.patch("core.journey_watch.sweep", return_value={}):
            self.run_cmd()
        self.assertTrue(Path(self.tmp.name, "journey_sweep.lock").exists())
        self.assertTrue(Path(self.tmp.name, "antitheft_escalate.lock").exists())

    def test_log_dir_appends_each_jobs_output_to_its_own_log(self):
        d = self.tmp.name
        Path(d, "journey_sweep.log").write_text("old line\n")
        with mock.patch("core.journey_watch.sweep", return_value={"overdue": 2}):
            out, _ = self.run_cmd("--log-dir", d)
        txt = Path(d, "journey_sweep.log").read_text()
        self.assertTrue(txt.startswith("old line\n"))
        self.assertIn("journey_sweep overdue=2", txt)
        self.assertEqual(out, "")
        # quiet: an idle sweep prints nothing (same as `journey_sweep --quiet`)
        with mock.patch("core.journey_watch.sweep", return_value={}):
            self.run_cmd("--log-dir", d)
        self.assertNotIn("idle", Path(d, "journey_sweep.log").read_text())
        # a failure's traceback lands in that job's log
        with mock.patch("core.journey_watch.sweep", side_effect=ValueError("x")):
            with self.assertRaises(SystemExit):
                self.run_cmd("--log-dir", d)
        txt = Path(d, "journey_sweep.log").read_text()
        self.assertIn("journey_sweep: FAILED", txt)
        self.assertIn("ValueError", txt)
        self.assertEqual(self.hb("antitheft_escalate").last_rc, 0)

    def test_missing_log_dir_reports_and_still_runs_next(self):
        with mock.patch("core.journey_watch.sweep", return_value={}):
            with self.assertRaises(SystemExit):
                out, err = self.run_cmd("--log-dir", os.path.join(self.tmp.name, "nope"))
        self.assertIsNone(self.hb("journey_sweep"))

    def test_only(self):
        with mock.patch("core.journey_watch.sweep", return_value={}) as sweep:
            self.run_cmd("--only", "antitheft_escalate")
        self.assertFalse(sweep.called)
        self.assertEqual(self.hb("antitheft_escalate").last_rc, 0)


class CheckSkipTests(TestCase):
    def test_cron_commands_skip_system_checks(self):
        # system checks import the whole URLconf (~0.7 s CPU per process)
        for mod in (minute_jobs, journey_sweep, antitheft_escalate):
            self.assertEqual(mod.Command.requires_system_checks, [], mod.__name__)

    def test_antitheft_idle_minute_does_not_import_views(self):
        with mock.patch("core.views_antitheft.escalate_due") as esc:
            call_command("antitheft_escalate", stdout=StringIO())
        self.assertFalse(esc.called)


class OpsWatchCronTests(TestCase):
    OLD = "\n".join(H.JOB_BY_NAME[n].cron_line() for n in ("journey_sweep", "antitheft_escalate"))

    def test_old_two_lines_still_scheduled(self):
        for n in ("journey_sweep", "antitheft_escalate"):
            self.assertTrue(H.is_scheduled(H.JOB_BY_NAME[n], self.OLD))

    def test_new_line_schedules_both_and_nothing_else(self):
        new = H.minute_jobs_cron_line()
        for n in ("journey_sweep", "antitheft_escalate"):
            self.assertTrue(H.is_scheduled(H.JOB_BY_NAME[n], new), n)
        # minfold: calls_sweep rides minute_jobs now — tagada_sweep (*/5,
        # own line) is the job the minute_jobs line must NOT schedule
        self.assertFalse(H.is_scheduled(H.JOB_BY_NAME["tagada_sweep"], new))
        missing = [j.name for j, _ in H.missing_cron(new)]
        self.assertNotIn("journey_sweep", missing)
        self.assertNotIn("antitheft_escalate", missing)
        self.assertIn("tagada_sweep", missing)

    def test_both_old_and_new_during_switch(self):
        text = self.OLD + "\n" + H.minute_jobs_cron_line()
        self.assertEqual([j for j, _ in H.missing_cron(text)
                          if j.name in ("journey_sweep", "antitheft_escalate")], [])

    def test_longer_name_is_not_a_match(self):
        txt = "* * * * * ubuntu cd /x && /v/python manage.py minute_jobs_v2 >> l 2>&1"
        self.assertFalse(H.is_scheduled(H.JOB_BY_NAME["journey_sweep"], txt))

    def test_exact_new_line(self):
        self.assertEqual(
            H.minute_jobs_cron_line(),
            "* * * * * ubuntu sleep 3 && cd /home/ubuntu/assisto/backend && nice -n10 "
            "/home/ubuntu/assisto/.venv/bin/python manage.py minute_jobs --log-dir "
            "/home/ubuntu/assisto/backend/logs >> /home/ubuntu/assisto/backend/logs/"
            "minute_jobs.log 2>&1")
        self.assertEqual(H.lock_path("journey_sweep"), "/tmp/assisto-journey-sweep.lock")
        self.assertEqual([n for n, _ in H.MINUTE_JOBS], ["calls_sweep", "journey_sweep", "antitheft_escalate", "school_mode_tick", "shop_guard_tick", "push_due_reminders", "ezviz_poll_alarms", "vault_share_purge", "view_once_purge", "carecall_tick", "family_brain_tick", "ai_usage_purge", "ai_exam", "market_pool_sweep", "bizai_weekly", "cctv_connect_tick", "nearby_import", "city_tick", "mess_tick", "ramadan_tick", "gemini_probe", "ad_money_tick", "email_bounces", "live_monitor", "train_engine_tick", "share_tick", "bizagent_process", "turn_monitor", "quran_prepare", "agent_core_run"])

    def test_snapshot_no_false_not_scheduled(self):
        snap = H.snapshot(cron_text=H.minute_jobs_cron_line(),
                          service_runner=lambda u: "")
        by = {j["name"]: j for j in snap["jobs"]}
        self.assertTrue(by["journey_sweep"]["scheduled"])
        self.assertTrue(by["antitheft_escalate"]["scheduled"])
        self.assertNotEqual(by["journey_sweep"]["status"], "not_scheduled")
        # 2 Nov: school_mode_tick shipped without a cron line and ops_watch
        # showed bad=1 (not_scheduled). It now rides the minute_jobs line.
        self.assertTrue(by["school_mode_tick"]["scheduled"])
        self.assertNotEqual(by["school_mode_tick"]["status"], "not_scheduled")


class EveryMinuteCronSkipsChecksTests(SimpleTestCase):
    """Every per-minute cron command skips Django's system checks (~0.7 s CPU
    per run on the 2-vCPU box; measured 28 Oct)."""

    def test_every_minute_commands_skip_system_checks(self):
        import importlib
        for name in ("journey_sweep", "antitheft_escalate", "school_mode_tick", "ezviz_poll_alarms", "vault_share_purge", "view_once_purge", "carecall_tick", "family_brain_tick", "ai_usage_purge", "market_pool_sweep", "bizai_weekly", "cctv_connect_tick", "nearby_import", "city_tick", "mess_tick", "ramadan_tick", "ad_money_tick", "live_monitor", "agent_core_run", "minute_jobs",
                     "push_due_reminders", "calls_sweep", "turn_monitor",
                     "bizagent_process"):
            mod = importlib.import_module("core.management.commands." + name)
            self.assertEqual(mod.Command.requires_system_checks, [], name)


# bizai: the two business jobs ride minute_jobs (owner: no new cron lines)
class BizaiGatedJobsTests(TestCase):
    def test_pool_sweep_runs_at_most_every_30_min(self):
        from datetime import timedelta
        from django.utils import timezone
        from core import market as MK
        with mock.patch.object(MK, "pool_sweep", return_value=0) as sw:
            call_command("market_pool_sweep", tick=True, stdout=StringIO())
            call_command("market_pool_sweep", tick=True, stdout=StringIO())
            self.assertEqual(sw.call_count, 1)                 # second minute: idle
            H.stamp_set("market_pool_sweep", timezone.now() - timedelta(minutes=31))
            call_command("market_pool_sweep", tick=True, stdout=StringIO())
            self.assertEqual(sw.call_count, 2)
            call_command("market_pool_sweep", stdout=StringIO())   # manual = now
            self.assertEqual(sw.call_count, 3)

    def test_weekly_window_once_per_iso_week(self):
        import datetime as dt
        from zoneinfo import ZoneInfo
        from core.management.commands.bizai_weekly import is_due
        z = ZoneInfo("Asia/Dhaka")
        thu = dt.datetime(2026, 11, 5, 12, 0, tzinfo=z)
        fri9 = dt.datetime(2026, 11, 6, 9, 59, tzinfo=z)
        fri10 = dt.datetime(2026, 11, 6, 10, 0, tzinfo=z)
        sun = dt.datetime(2026, 11, 8, 23, 0, tzinfo=z)
        self.assertFalse(is_due(thu, None))
        self.assertFalse(is_due(fri9, None))
        self.assertTrue(is_due(fri10, None))
        self.assertFalse(is_due(sun, fri10))                   # done this week
        self.assertTrue(is_due(sun, fri10 - dt.timedelta(days=7)))   # missed Friday catch-up

    def test_weekly_tick_stamps_and_skips(self):
        import datetime as dt
        from zoneinfo import ZoneInfo
        from core import bizai_prochar as BP
        fri = dt.datetime(2026, 11, 6, 10, 5, tzinfo=ZoneInfo("Asia/Dhaka"))
        with mock.patch("django.utils.timezone.now", return_value=fri), \
                mock.patch.object(BP, "run_weekly", return_value=0) as rw:
            call_command("bizai_weekly", tick=True, stdout=StringIO())
            call_command("bizai_weekly", tick=True, stdout=StringIO())
        self.assertEqual(rw.call_count, 1)

    def test_no_bizai_cron_file(self):
        import os
        root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        self.assertFalse(os.path.exists(os.path.join(root, "deploy", "bizai", "bizai.cron")))


# ====================================================================== minfold
class MinuteFoldTests(_Base):
    """minfold (25 Dec): push_due_reminders, calls_sweep, turn_monitor,
    shop_guard_tick, bizagent_process ride minute_jobs — calls_sweep first,
    isolation, per-job lock, per-job time budget, whole run bounded, one
    timing line per run."""

    FOLDED = ("push_due_reminders", "calls_sweep", "turn_monitor", "shop_guard_tick",
              "bizagent_process")

    def test_folded_jobs_are_via_minute_jobs_calls_sweep_first(self):
        self.assertEqual(H.MINUTE_JOB_NAMES[0], "calls_sweep")
        self.assertEqual(H.MINUTE_JOB_NAMES[-1], "agent_core_run")
        for n in self.FOLDED:
            self.assertIn(n, H.MINUTE_JOB_NAMES)
            self.assertEqual(H.JOB_BY_NAME[n].via, "minute_jobs", n)
            self.assertEqual(H.JOB_BY_NAME[n].recommended_line(), H.minute_jobs_cron_line())
        # the safety jobs keep running before the folded background jobs
        idx = H.MINUTE_JOB_NAMES.index
        self.assertLess(idx("antitheft_escalate"), idx("shop_guard_tick"))
        self.assertLess(idx("shop_guard_tick"), idx("push_due_reminders"))
        self.assertLess(idx("push_due_reminders"), idx("bizagent_process"))

    def test_budgets_fit_the_minute(self):
        self.assertLessEqual(H.MINUTE_JOBS_OFFSET_S + H.MINUTE_JOBS_DEADLINE_S, 50)
        for n in H.MINUTE_JOB_NAMES:
            self.assertGreater(H.minute_job_budget(n), 0, n)
            self.assertLessEqual(H.minute_job_budget(n), H.MINUTE_JOBS_DEADLINE_S, n)
        self.assertEqual(H.minute_job_budget("calls_sweep"), 10)

    def test_calls_sweep_failure_never_stops_the_others(self):
        with mock.patch("core.journey_watch.sweep", return_value={}), \
                mock.patch("core.views_c2_calls.sweep_all", side_effect=RuntimeError("db")):
            with self.assertRaises(SystemExit) as cm:
                self.run_cmd()
        self.assertEqual(cm.exception.code, 1)
        self.assertEqual(self.hb("calls_sweep").last_rc, 1)
        for n in ("journey_sweep", "shop_guard_tick", "push_due_reminders",
                  "bizagent_process", "turn_monitor", "agent_core_run"):
            self.assertEqual(self.hb(n).last_rc, 0, n)

    def test_slow_job_is_stopped_at_its_budget_and_the_next_runs(self):
        import time as _t
        jobs = (("calls_sweep", {}), ("turn_monitor", {}))
        with mock.patch.object(H, "MINUTE_JOBS", jobs), \
                mock.patch.dict(H.MINUTE_JOB_BUDGET_S, {"calls_sweep": 0.3}), \
                mock.patch("core.views_c2_calls.sweep_all",
                           side_effect=lambda: _t.sleep(5) or {}):
            t0 = _t.monotonic()
            with self.assertRaises(SystemExit) as cm:
                out, err = self.run_cmd()
            self.assertLess(_t.monotonic() - t0, 3)
        self.assertEqual(cm.exception.code, 1)
        hb = self.hb("calls_sweep")
        self.assertEqual(hb.last_rc, 124)
        self.assertIn("time limit", hb.last_error)
        self.assertFalse(hb.running)
        self.assertEqual(self.hb("turn_monitor").last_rc, 0)
        # the timer never outlives the job
        import signal as _s
        self.assertEqual(_s.getitimer(_s.ITIMER_REAL), (0.0, 0.0))

    def test_deadline_skips_late_jobs_for_next_minute(self):
        jobs = (("calls_sweep", {}), ("turn_monitor", {}))
        with mock.patch.object(H, "MINUTE_JOBS", jobs), \
                mock.patch.object(H, "MINUTE_JOBS_DEADLINE_S", 0):
            out, err = self.run_cmd()          # a skip is not a failure
        self.assertEqual(err, "")
        self.assertIsNone(self.hb("calls_sweep"))
        self.assertIn("calls_sweep=0ms:late", out)
        self.assertIn("turn_monitor=0ms:late", out)

    def test_own_soft_budget_never_exceeds_the_time_left(self):
        jobs = (("agent_core_run", {"seconds": 20.0}),)
        with mock.patch.object(H, "MINUTE_JOBS", jobs), \
                mock.patch.object(H, "MINUTE_JOBS_DEADLINE_S", 10), \
                mock.patch("core.management.commands.minute_jobs.call_command") as cc:
            self.run_cmd()
        self.assertLessEqual(cc.call_args.kwargs["seconds"], 8.0)
        self.assertEqual(dict(H.MINUTE_JOBS)["agent_core_run"], {"seconds": 20.0})

    def test_shop_guard_keeps_its_cron_flock(self):
        # the very file the old `flock -n /tmp/assisto-shop-guard-tick.lock`
        # line used: an old line still running (switch-over minute) -> skip
        self.assertEqual(H.lock_path("shop_guard_tick"), os.path.join(
            self.tmp.name, "shop_guard_tick.lock"))
        with mock.patch("core.journey_watch.sweep", return_value={}), \
                mock.patch("core.cctvx_views.tick", return_value={}) as tick:
            with minute_jobs.job_lock("shop_guard_tick") as got:
                self.assertTrue(got)
                out, err = self.run_cmd()
            self.assertFalse(tick.called)
            self.assertIn("shop_guard_tick=", out)
            self.assertIn(":locked", out)
            self.assertEqual(self.hb("calls_sweep").last_rc, 0)
            self.run_cmd()
            self.assertTrue(tick.called)

    def test_timing_line_goes_to_its_own_log_not_stdout(self):
        d = self.tmp.name
        with mock.patch("core.journey_watch.sweep", return_value={}), \
                mock.patch("core.management.commands.minute_jobs.write_syslog") as sl:
            out, _ = self.run_cmd("--log-dir", d)
        self.assertEqual(out, "")
        txt = Path(d, "minute_jobs_timing.log").read_text()
        self.assertIn("minute_jobs total=", txt)
        for n in H.MINUTE_JOB_NAMES:
            self.assertRegex(txt, r"\b%s=\d+ms" % n)
        self.assertIn("minute_jobs total=", sl.call_args.args[0])

    def test_time_budget_restores_previous_handler(self):
        import signal as _s
        before = _s.getsignal(_s.SIGALRM)
        with minute_jobs.time_budget(5):
            self.assertIs(_s.getsignal(_s.SIGALRM), minute_jobs._on_alarm)
        self.assertIs(_s.getsignal(_s.SIGALRM), before)
        self.assertEqual(_s.getitimer(_s.ITIMER_REAL), (0.0, 0.0))


class AtomicStateFileTests(SimpleTestCase):
    """minfold: the folded jobs' state files (turn_monitor, push marker) are
    rewritten atomically — a stop mid-write keeps the old file whole."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = os.path.join(self.tmp.name, "turn_monitor_state.json")

    def test_turn_monitor_state_survives_a_stop(self):
        from core import turn_monitor as M
        M.save_state(self.path, {"ts": 1, "off": 10})
        for target in ("core.atomic_file.os.replace", "core.atomic_file.os.fsync"):
            with mock.patch(target, side_effect=SystemExit(124)):
                with self.assertRaises(SystemExit):
                    M.save_state(self.path, {"ts": 2, "off": 99})
            self.assertEqual(M.load_state(self.path), {"ts": 1, "off": 10}, target)
            self.assertEqual(sorted(os.listdir(self.tmp.name)), ["turn_monitor_state.json"])
        M.save_state(self.path, {"ts": 3})
        self.assertEqual(M.load_state(self.path), {"ts": 3})


# ============================================================ clock (26 Dec)
class MinuteJobsAtAnyClockTests(_Base):
    """26 Dec: test_both_run_in_order_with_their_own_heartbeats failed once at
    00:10 UTC (06:10 Dhaka) and passed on the re-run: a job depended on the
    wall clock. Every job must succeed at ANY time of day / date — here the
    whole minute_jobs run is pinned to fixed clocks (django.utils.timezone.now,
    which every job's gate reads) and every job must end OK."""

    UTC = __import__("datetime").timezone.utc

    def run_at(self, *ymdhms):
        import datetime as dt
        at = dt.datetime(*ymdhms, tzinfo=self.UTC)
        with mock.patch("django.utils.timezone.now", return_value=at), \
                mock.patch("core.journey_watch.sweep", return_value={}), \
                mock.patch("core.nearby_list._fetch", side_effect=OSError("offline")):
            out, _ = self.run_all_ok()
        for name in H.MINUTE_JOB_NAMES:
            hb = self.hb(name)
            self.assertIsNotNone(hb, "%s at %s" % (name, at))
            self.assertEqual(hb.last_rc, 0, "%s at %s: %s" % (name, at, hb.last_error))
        # a second minute right after (gates now stamped) is clean too
        with mock.patch("django.utils.timezone.now", return_value=at + dt.timedelta(minutes=1)), \
                mock.patch("core.journey_watch.sweep", return_value={}), \
                mock.patch("core.nearby_list._fetch", side_effect=OSError("offline")):
            self.run_all_ok()
        return out

    def test_0010_utc_0610_dhaka_saturday(self):      # the failing CI minute
        self.run_at(2026, 12, 26, 0, 10, 30)

    def test_0000_utc_0600_dhaka_livemon_window_opens(self):
        self.run_at(2026, 12, 26, 0, 0, 5)

    def test_2000_utc_0200_dhaka_ai_exam_window(self):
        self.run_at(2026, 12, 25, 20, 0, 30)

    def test_2230_utc_0430_dhaka_friday_inside_exam_window(self):
        self.run_at(2026, 12, 24, 22, 30, 0)

    def test_just_before_midnight_dhaka(self):         # 23:59:30 Dhaka, UTC date same
        self.run_at(2026, 12, 25, 17, 59, 30)

    def test_just_after_midnight_dhaka(self):          # 00:00:30 Dhaka, UTC date behind
        self.run_at(2026, 12, 25, 18, 0, 30)

    def test_just_before_midnight_utc(self):           # 05:59:30 Dhaka
        self.run_at(2026, 12, 26, 23, 59, 30)

    def test_friday_1005_dhaka_weekly_report_due(self):
        self.run_at(2026, 12, 25, 4, 5, 0)

    def test_inside_ramadan_iftar_evening(self):       # ~19:00 Dhaka, Ramadan 1448
        self.run_at(2027, 2, 20, 13, 0, 0)

    def test_ramadan_eve_1700_dhaka(self):
        self.run_at(2027, 2, 7, 11, 0, 0)

    def test_new_year_utc(self):                       # 06:00 Dhaka 1 Jan
        self.run_at(2027, 1, 1, 0, 0, 30)

    def test_midday_utc(self):                         # 18:00 Dhaka
        self.run_at(2026, 12, 26, 12, 0, 0)
