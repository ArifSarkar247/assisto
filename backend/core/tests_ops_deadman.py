"""ops-alerts (owner 24 Dec, inbox 009 + 010): health-gated dead-man ping,
85 % disk alert (once per 6 h), STATUS line, ops_alert_test command.
Every probe / ping / email is mocked — nothing leaves the test."""
import os
import tempfile
from datetime import timedelta
from io import StringIO
from unittest import mock

from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone

from core import ops_deadman as D
from core import ops_health as H
from core.models import OpsAlertState, PhotoStudioJob, PhotoWorkItem, User

OK_HTTP = lambda: (True, 42, "200")          # noqa: E731
OK2 = lambda: (True, "ok")                   # noqa: E731
GOOD = {"local": OK_HTTP, "public": OK_HTTP, "db": OK2, "tracker": OK2, "photo": OK2}


def svc(unit, status="ok"):
    return {"unit": unit, "status": status, "active": "", "sub": ""}


def healthy_snap():
    return {"services": [svc(u) for u in D.REQUIRED_UNITS + D.OPTIONAL_UNITS],
            "jobs": [{"name": "minute_jobs", "interval": 60, "status": "ok"},
                     {"name": "billing_daily", "interval": 86400, "status": "ok"}]}


class Resp:
    status = 200

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class HealthGateTests(TestCase):
    def gate(self, snap=None, **over):
        return D.health_gate(snap or healthy_snap(), probes={**GOOD, **over})

    def test_all_good_is_healthy_with_api_time(self):
        g = self.gate()
        self.assertTrue(g["healthy"], g["problems"])
        self.assertEqual(g["api_ms"], 42)

    def test_each_failed_probe_blocks(self):
        for k, bad in (("local", lambda: (False, 4000, "URLError")),
                       ("public", lambda: (False, 4000, "timeout")),
                       ("db", lambda: (False, "OperationalError")),
                       ("tracker", lambda: (False, "ConnectionRefusedError")),
                       ("photo", lambda: (False, "photo queue not moving"))):
            g = self.gate(**{k: bad})
            self.assertFalse(g["healthy"], k)
            self.assertEqual(len(g["problems"]), 1, (k, g["problems"]))

    def test_api_down_has_no_api_time(self):
        self.assertIsNone(self.gate(local=lambda: (False, 4000, "URLError"))["api_ms"])

    def test_worker_service_down_or_missing_blocks(self):
        snap = healthy_snap()
        snap["services"] = [s for s in snap["services"] if s["unit"] != "assisto-tracker"]
        self.assertIn("service assisto-tracker not checked", self.gate(snap)["problems"])
        snap = healthy_snap()
        snap["services"][1] = svc("assisto-photo-worker", "down")
        self.assertFalse(self.gate(snap)["healthy"])
        # an absent REQUIRED unit is bad too (never ping on partial health)
        snap = healthy_snap()
        snap["services"][0] = svc("assisto", "absent")
        self.assertFalse(self.gate(snap)["healthy"])

    def test_optional_unit_absent_ok_down_bad(self):
        snap = healthy_snap()
        snap["services"][-1] = svc("redis-server", "absent")
        self.assertTrue(self.gate(snap)["healthy"])
        snap["services"][-1] = svc("redis-server", "down")
        self.assertFalse(self.gate(snap)["healthy"])

    def test_stuck_job_anywhere_blocks(self):
        snap = healthy_snap()
        snap["jobs"][1]["status"] = "stuck"          # even a daily job
        self.assertEqual(self.gate(snap)["problems"], ["job billing_daily stuck"])

    def test_frequent_job_late_blocks_daily_failure_does_not(self):
        snap = healthy_snap()
        snap["jobs"][1]["status"] = "failing"        # daily: ops_watch emails, ping goes on
        self.assertTrue(self.gate(snap)["healthy"])
        snap["jobs"][0]["status"] = "late"           # minute queue runner not running
        self.assertFalse(self.gate(snap)["healthy"])
        snap["jobs"][0]["status"] = "not_scheduled"
        self.assertFalse(self.gate(snap)["healthy"])

    def test_frequent_job_failing_once_is_a_blip_twice_blocks(self):
        snap = healthy_snap()
        snap["jobs"][0].update(status="failing", fails_in_row=1)
        self.assertTrue(self.gate(snap)["healthy"])
        snap["jobs"][0]["fails_in_row"] = 2
        self.assertFalse(self.gate(snap)["healthy"])


class PingTests(TestCase):
    def test_gated_ping_only_on_full_health(self):
        seen = []

        def opener(url, timeout):
            seen.append(timeout)
            return Resp()
        url = "https://hc-ping.com/test-uuid"
        self.assertEqual(D.gated_ping({"healthy": False}, url=url, opener=opener), "skipped")
        self.assertEqual(seen, [])
        self.assertEqual(D.gated_ping({"healthy": True}, url=url, opener=opener), "ok")
        self.assertEqual(seen, [D.PING_TIMEOUT])
        self.assertLessEqual(D.PING_TIMEOUT, 10)

    def test_not_configured_and_http_refused(self):
        with mock.patch.dict(os.environ, {"OPS_DEADMAN_URL": ""}):
            self.assertEqual(D.gated_ping({"healthy": True}), "")
        self.assertEqual(D.ping("http://hc-ping.com/x", opener=lambda *a, **k: Resp()), "failed")

    def test_ping_error_is_failed_not_raised(self):
        def boom(url, timeout):
            raise OSError("down")
        self.assertEqual(D.ping("https://hc-ping.com/x", opener=boom), "failed")

    def test_http_probe_timeout_is_short_and_errors_are_down(self):
        seen = []

        def opener(req, timeout):
            seen.append(timeout)
            raise TimeoutError()
        ok, _ms, why = D.http_probe("http://127.0.0.1:1/x", opener=opener)
        self.assertFalse(ok)
        self.assertEqual(why, "TimeoutError")
        self.assertLessEqual(seen[0], 5)

    def test_db_probe_answers_in_tests(self):
        self.assertEqual(D.db_probe(), (True, "ok"))


class PhotoQueueTests(TestCase):
    def setUp(self):
        self.u = User.objects.create_user(name="P", phone="+8801700000555", password="pw-12345678")

    def item(self, **kw):
        job = PhotoStudioJob.objects.create(user=self.u, feature="enhance_server")
        return PhotoWorkItem.objects.create(job=job, **kw)

    def test_empty_queue_ok(self):
        self.assertEqual(D.photo_queue_probe(), (True, "ok"))

    def test_running_too_long_or_waiting_too_long_is_bad(self):
        now = timezone.now()
        it = self.item(state="running", claimed_at=now - timedelta(minutes=5))
        self.assertTrue(D.photo_queue_probe()[0])
        it.claimed_at = now - timedelta(minutes=25)
        it.save()
        self.assertFalse(D.photo_queue_probe()[0])
        it.delete()
        q = self.item(state="queued")
        PhotoWorkItem.objects.filter(pk=q.pk).update(created_at=now - timedelta(minutes=45))
        self.assertFalse(D.photo_queue_probe()[0])
        # waiting on purpose (daily spend cap: not_before in the future) is fine
        PhotoWorkItem.objects.filter(pk=q.pk).update(not_before=now + timedelta(hours=2))
        self.assertTrue(D.photo_queue_probe()[0])


class DiskCritTests(TestCase):
    def st(self, pct):
        return {"used_pct": pct, "free_gb": 10.0, "total_gb": 100.0}

    def test_alert_at_85_once_per_6h(self):
        n = mock.Mock()
        t0 = timezone.now()
        self.assertFalse(D.disk_crit_check(self.st(84.9), now=t0, notify=n))
        self.assertEqual(n.call_count, 0)
        self.assertTrue(D.disk_crit_check(self.st(85.0), now=t0, notify=n))
        self.assertIn("85.0%", n.call_args[0][0])
        self.assertTrue(OpsAlertState.objects.get(key=D.DISK_KEY).bad)
        # every 5 minutes for the next 6 h: no repeat
        self.assertFalse(D.disk_crit_check(self.st(87), now=t0 + timedelta(minutes=5), notify=n))
        self.assertFalse(D.disk_crit_check(self.st(88), now=t0 + timedelta(hours=5, minutes=59),
                                           notify=n))
        self.assertEqual(n.call_count, 1)
        self.assertTrue(D.disk_crit_check(self.st(88), now=t0 + timedelta(hours=6), notify=n))
        self.assertEqual(n.call_count, 2)

    def test_dip_below_and_back_does_not_spam(self):
        n = mock.Mock()
        t0 = timezone.now()
        D.disk_crit_check(self.st(86), now=t0, notify=n)
        D.disk_crit_check(self.st(84), now=t0 + timedelta(minutes=5), notify=n)
        self.assertFalse(OpsAlertState.objects.get(key=D.DISK_KEY).bad)
        D.disk_crit_check(self.st(86), now=t0 + timedelta(minutes=10), notify=n)
        self.assertEqual(n.call_count, 1)

    def test_unreadable_disk_never_alerts(self):
        n = mock.Mock()
        self.assertFalse(D.disk_crit_check({}, notify=n))
        self.assertEqual(n.call_count, 0)


class SummaryLineTests(TestCase):
    def test_line_has_disk_load_api_and_no_url(self):
        with mock.patch.dict(os.environ, {"OPS_DEADMAN_URL": "https://hc-ping.com/secret-uuid"}), \
                mock.patch("core.ops_deadman.load5", return_value=1.25):
            line = D.summary_line({"healthy": True, "problems": [], "api_ms": 37},
                                  self.st(), "ok")
        self.assertIn("disk 83.0% (16.0 GB free)", line)
        self.assertIn("load5 1.25", line)
        self.assertIn("api 37 ms", line)
        self.assertIn("healthy", line)
        self.assertNotIn("secret-uuid", line)
        down = D.summary_line({"healthy": False, "problems": ["database not answering"],
                               "api_ms": None}, None, "skipped")
        self.assertIn("api DOWN", down)
        self.assertIn("NOT healthy: database not answering", down)
        self.assertIn("deadman skipped", down)

    def st(self):
        return {"used_pct": 83.0, "free_gb": 16.0}

    def test_write_summary_atomic(self):
        with tempfile.TemporaryDirectory() as d:
            p = D.write_summary("hello", path=os.path.join(d, "ops_line.txt"))
            with open(p) as fh:
                self.assertEqual(fh.read(), "hello\n")

    def test_write_summary_two_writers_at_once(self):
        # 26 Dec: a shared "<p>.tmp" let the first os.replace move a second
        # writer's temp away (FileNotFoundError, summary lost) — now each
        # writer has its own temp; worst-case interleaving forced here
        real, state = os.replace, {"nested": False}

        def replace(src, dst):
            if not state["nested"]:
                state["nested"] = True
                self.assertTrue(D.write_summary("second", path=dst))
            return real(src, dst)

        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "ops_line.txt")
            with mock.patch("core.ops_deadman.os.replace", side_effect=replace):
                self.assertEqual(D.write_summary("first", path=path), path)
            self.assertTrue(state["nested"])
            self.assertEqual(os.listdir(d), ["ops_line.txt"])      # no temp left
            with open(path) as fh:
                self.assertEqual(fh.read(), "first\n")


ALL_OK = "LoadState=loaded\nActiveState=active\nSubState=running"


@override_settings(OPS_LIVE_PROBES=True)
class OpsWatchDeadmanTests(TestCase):
    """ops_watch end to end: ping only when the gate is healthy."""

    def setUp(self):
        User.objects.create_superuser(name="O", phone="+8801700000777", password="pw-12345678")
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def run_cmd(self, probes_ok=True, disk=50.0, svc=ALL_OK):
        out = StringIO()
        cron = "\n".join(j.cron_line() for j in H.JOBS)
        db = OK2 if probes_ok else (lambda: (False, "OperationalError"))
        disk_st = {"used_pct": disk, "free_gb": 5.0, "total_gb": 100.0}
        with mock.patch("core.ops_health.installed_cron_text", return_value=cron), \
                mock.patch("core.ops_health._systemctl_show", return_value=svc), \
                mock.patch("core.ops_health.LOGS", self.tmp.name), \
                override_settings(OPS_BACKUP_DIR=self.tmp.name), \
                mock.patch("core.ops_deadman.http_probe", return_value=(True, 30, "200")), \
                mock.patch("core.ops_deadman.db_probe", db), \
                mock.patch("core.ops_deadman.tcp_probe", return_value=(True, "ok")), \
                mock.patch("core.ops_deadman.disk_pct", return_value=disk_st), \
                mock.patch("core.ops_deadman.job_problems", return_value=[]), \
                mock.patch.dict(os.environ, {"OPS_DEADMAN_URL": "https://hc-ping.com/u"}), \
                mock.patch("core.ops_deadman.ping", return_value="ok") as p, \
                mock.patch("core.push.notify_owner", return_value={"push_sent": 1}) as n:
            call_command("ops_watch", stdout=out)
        return p, n, out.getvalue()

    def test_healthy_run_pings_and_writes_line(self):
        p, _n, out = self.run_cmd()
        self.assertEqual(p.call_count, 1)
        self.assertIn("deadman=ok", out)
        self.assertNotIn("hc-ping.com", out)
        with open(os.path.join(self.tmp.name, "ops_line.txt")) as fh:
            line = fh.read()
        self.assertIn("disk 50.0%", line)
        self.assertIn("api 30 ms", line)

    def test_db_down_stops_the_ping(self):
        p, _n, out = self.run_cmd(probes_ok=False)
        self.assertEqual(p.call_count, 0)
        self.assertIn("deadman=skipped", out)

    def test_service_down_stops_the_ping(self):
        p, _n, _ = self.run_cmd(svc="LoadState=loaded\nActiveState=failed\nSubState=failed")
        self.assertEqual(p.call_count, 0)

    def test_disk_86_alerts_owner_once(self):
        _p, n, _ = self.run_cmd(disk=86.0)
        subjects = [c[0][0] for c in n.call_args_list]
        self.assertTrue(any("disk 86.0% full" in s for s in subjects), subjects)
        _p, n2, _ = self.run_cmd(disk=86.0)
        self.assertFalse(any("disk" in c[0][0] for c in n2.call_args_list))

    def test_probes_off_in_tests_by_default(self):
        with override_settings(OPS_LIVE_PROBES=False):
            p, _n, out = self.run_cmd()
        self.assertEqual(p.call_count, 0)
        self.assertNotIn("deadman", out)


class OpsAlertTestCommandTests(TestCase):
    def test_email_and_ping_ok(self):
        sender = mock.Mock(return_value={"sent": 1, "failed": 0, "results": []})
        with mock.patch.dict(os.environ, {"OWNER_ALERT_EMAIL": "owner@example.com",
                                          "OPS_DEADMAN_URL": "https://hc-ping.com/u"}), \
                mock.patch("core.email_sender.send_notice", sender), \
                mock.patch("core.ops_deadman.ping", return_value="ok"), \
                mock.patch("core.ops_deadman.health_gate",
                           return_value={"healthy": True, "problems": [], "api_ms": 9}), \
                mock.patch("core.ops_health.snapshot", return_value={}):
            out = StringIO()
            call_command("ops_alert_test", stdout=out)
        self.assertEqual(sender.call_count, 1)
        self.assertEqual(sender.call_args[0][0], ["owner@example.com"])
        self.assertEqual(sender.call_args[1]["purpose"], "owner_alert")
        txt = out.getvalue()
        self.assertTrue(txt.rstrip().endswith("OK"), txt)
        self.assertNotIn("hc-ping.com", txt)
        self.assertNotIn("owner@example.com", txt)

    def test_honest_errors_and_exit_1(self):
        sender = mock.Mock(return_value={"sent": 0, "failed": 1,
                                         "results": [{"reason": "email_not_configured"}]})
        with mock.patch.dict(os.environ, {"OWNER_ALERT_EMAIL": "owner@example.com",
                                          "OPS_DEADMAN_URL": "https://hc-ping.com/u"}), \
                mock.patch("core.email_sender.send_notice", sender), \
                mock.patch("core.ops_deadman.ping", return_value="failed"), \
                mock.patch("core.ops_deadman.health_gate",
                           return_value={"healthy": False, "problems": ["x"], "api_ms": None}), \
                mock.patch("core.ops_health.snapshot", return_value={}):
            out = StringIO()
            with self.assertRaises(SystemExit) as cm:
                call_command("ops_alert_test", stdout=out)
        self.assertEqual(cm.exception.code, 1)
        txt = out.getvalue()
        self.assertIn("email_not_configured", txt)
        self.assertIn("ping: FAILED", txt)
        self.assertIn("will NOT ping", txt)
        self.assertNotIn("\nOK", txt)

    def test_empty_values_are_errors(self):
        with mock.patch.dict(os.environ, {"OWNER_ALERT_EMAIL": "", "OPS_DEADMAN_URL": ""}):
            out = StringIO()
            with self.assertRaises(SystemExit):
                call_command("ops_alert_test", stdout=out)
        self.assertIn("OWNER_ALERT_EMAIL is empty", out.getvalue())
        self.assertIn("OPS_DEADMAN_URL is empty", out.getvalue())


class SettingsOpsEnvTests(TestCase):
    def test_tests_never_carry_live_alert_contacts(self):
        from django.conf import settings
        self.assertFalse(getattr(settings, "OPS_LIVE_PROBES", True))

    def test_ops_env_file_loader_overrides_only_the_two_keys(self):
        """The settings.py loader block: run it against a temp file."""
        import re
        src = open(os.path.join(os.path.dirname(os.path.dirname(__file__)),
                                "assisto_backend", "settings.py"), encoding="utf-8").read()
        m = re.search(r"\n(_ops_env = .*?)\n\n", src, re.S)
        self.assertIsNotNone(m)
        with tempfile.NamedTemporaryFile("w", suffix=".env", delete=False) as fh:
            fh.write("OWNER_ALERT_EMAIL='o@example.com'\nOPS_DEADMAN_URL='https://hc-ping.com/z'\n"
                     "DJANGO_SECRET_KEY='nope'\n")
        self.addCleanup(os.unlink, fh.name)
        env = {"ASSISTO_OPS_ENV": fh.name, "OPS_DEADMAN_URL": "", "OWNER_ALERT_EMAIL": ""}
        with mock.patch.dict(os.environ, env):
            before = os.environ.get("DJANGO_SECRET_KEY")
            exec(compile(m.group(1), "settings_ops_env", "exec"), {"os": os})  # noqa: S102
            self.assertEqual(os.environ["OPS_DEADMAN_URL"], "https://hc-ping.com/z")
            self.assertEqual(os.environ["OWNER_ALERT_EMAIL"], "o@example.com")
            self.assertEqual(os.environ.get("DJANGO_SECRET_KEY"), before)

