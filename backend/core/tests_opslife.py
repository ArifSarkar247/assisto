"""opslife (16 Dec, "life after Claude"): the server watches itself —
off-site backup freshness, new app crash signatures, every TLS cert, the real
postgres / redis units."""
import json
import os
import tempfile
from datetime import datetime, timedelta, timezone as dt_tz
from io import StringIO
from unittest import mock

from django.core.management import call_command
from django.test import SimpleTestCase, TestCase
from django.utils import timezone

from core import crash_rate as CR
from core import ops_health as H
from core.management.commands import offsite_check as OC
from core.models import ClientErrorReport, User

NOW = datetime(2026, 12, 16, 5, 0, tzinfo=dt_tz.utc)


def rows(*stamps, sha=True, size=36_000_000):
    out = []
    for st in stamps:
        n = "assisto_backup_%s.tar.gz.enc" % st
        out.append({"Name": n, "Size": size, "ModTime": "2026-12-16T02:15:20.3Z"})
        if sha:
            out.append({"Name": n + ".sha256", "Size": 147, "ModTime": "2026-12-16T02:15:20.5Z"})
    return out


class OffsiteEvaluateTests(SimpleTestCase):
    def test_fresh_copy_ok(self):
        r = OC.evaluate(rows("20261215_021501", "20261216_021501"), NOW)
        self.assertTrue(r["ok"], r)
        self.assertEqual(r["newest"], "assisto_backup_20261216_021501.tar.gz.enc")
        self.assertEqual(r["copies"], 2)
        self.assertLess(r["age_h"], 3)

    def test_stale_copy_bad(self):
        r = OC.evaluate(rows("20261215_021501"), NOW)       # 26.7 h old
        self.assertFalse(r["ok"])
        self.assertIn("26.7 h old", r["reason"])

    def test_tiny_limit_simulates_stale(self):
        self.assertFalse(OC.evaluate(rows("20261216_021501"), NOW, max_age_h=0.01)["ok"])

    def test_no_copy_missing_sha_empty(self):
        self.assertIn("no backup bundle", OC.evaluate([], NOW)["reason"])
        self.assertIn("checksum", OC.evaluate(rows("20261216_021501", sha=False), NOW)["reason"])
        self.assertIn("empty", OC.evaluate(rows("20261216_021501", size=0), NOW)["reason"])

    def test_size_mismatch_with_local(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "assisto_backup_20261216_021501.tar.gz.enc"), "wb") as fh:
                fh.write(b"x" * 10)
            r = OC.evaluate(rows("20261216_021501"), NOW, local_dir=d)
            self.assertFalse(r["ok"])
            self.assertIn("size differs", r["reason"])

    def test_modtime_fallback(self):
        t = OC._bundle_time("other.enc", "2026-12-16T02:15:20.371551375Z")
        self.assertEqual(t, datetime(2026, 12, 16, 2, 15, 20, tzinfo=dt_tz.utc))

    def test_env_file_parse(self):
        with tempfile.NamedTemporaryFile("w", suffix=".env", delete=False) as fh:
            fh.write("# c\nexport A='x y'\nOFFSITE_PATH=\"offsite:b/a\"\nBAD\n")
        try:
            self.assertEqual(OC.read_env_file(fh.name), {"A": "x y", "OFFSITE_PATH": "offsite:b/a"})
        finally:
            os.unlink(fh.name)
        self.assertEqual(OC.read_env_file("/nonexistent/x.env"), {})

    def test_listing_errors_never_leak(self):
        _, err = OC.list_offsite("/nonexistent/x.env")
        self.assertIn("not configured", err)
        with tempfile.NamedTemporaryFile("w", suffix=".env", delete=False) as fh:
            fh.write("OFFSITE_PATH=offsite:b/a\nRCLONE_CONFIG_OFFSITE_SECRET_ACCESS_KEY=s3cr3t\n")
        try:
            bad = mock.Mock(returncode=1, stdout="", stderr="s3cr3t endpoint")
            _, err = OC.list_offsite(fh.name, runner=lambda *a, **k: bad)
            self.assertIn("rclone exit 1", err)
            self.assertNotIn("s3cr3t", err)
            good = mock.Mock(returncode=0, stdout=json.dumps(rows("20261216_021501")))
            seen = {}

            def run(cmd, **kw):
                seen["cmd"], seen["env"] = cmd, kw["env"]
                return good
            ent, err = OC.list_offsite(fh.name, runner=run)
            self.assertEqual(err, "")
            self.assertEqual(len(ent), 2)
            self.assertEqual(seen["cmd"][:3], ["rclone", "lsjson", "--files-only"])  # read-only
            self.assertEqual(seen["env"]["RCLONE_CONFIG_OFFSITE_SECRET_ACCESS_KEY"], "s3cr3t")
        finally:
            os.unlink(fh.name)


class OffsiteCommandTests(TestCase):
    def test_not_configured_writes_bad_result(self):
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "r.json")
            buf = StringIO()
            call_command("offsite_check", env_file=os.path.join(d, "none.env"), out=out, stdout=buf)
            r = json.loads(open(out).read())
            self.assertFalse(r["ok"])
            self.assertIn("BAD", buf.getvalue())

    def test_two_writers_at_once_both_succeed_no_temp_left(self):
        # 26 Dec: never a shared "<out>.tmp" (a second writer's temp was
        # moved away by the first os.replace) — worst case forced here
        real, state = os.replace, {"nested": False}
        with tempfile.TemporaryDirectory() as d:
            out, env = os.path.join(d, "r.json"), os.path.join(d, "none.env")

            def replace(src, dst):
                if not state["nested"]:
                    state["nested"] = True
                    call_command("offsite_check", env_file=env, out=out, stdout=StringIO())
                return real(src, dst)

            with mock.patch("core.atomic_file.os.replace", side_effect=replace):
                call_command("offsite_check", env_file=env, out=out, stdout=StringIO())
            self.assertTrue(state["nested"])
            self.assertEqual(os.listdir(d), ["r.json"])
            self.assertFalse(json.loads(open(out).read())["ok"])


class OffsiteChecksTests(SimpleTestCase):
    def test_states(self):
        ok = {"ok": True, "reason": "newest off-site copy 2.8 h old", "copies": 19}
        (k, bad, d, need), = H.offsite_checks("uploaded", ok)
        self.assertEqual((k, bad, need), ("offsite", False, 1))
        self.assertFalse(H.offsite_checks("unknown", None)[0][1])     # never checked yet
        self.assertTrue(H.offsite_checks("failed", ok)[0][1])
        self.assertTrue(H.offsite_checks("not_configured", None)[0][1])
        stale = {"ok": False, "reason": "newest off-site copy is 30.0 h old (limit 26 h)"}
        (_, bad, d, _), = H.offsite_checks("uploaded", stale)
        self.assertTrue(bad)
        self.assertIn("30.0 h old", d)

    def test_checks_from_includes_offsite(self):
        snap = {"jobs": [], "services": [], "offsite": "failed", "offsite_check": None}
        keys = {k: bad for k, bad, _, _ in H.checks_from(snap)}
        self.assertTrue(keys["offsite"])

    def test_real_db_units_watched(self):
        self.assertIn("postgresql@16-main", H.SERVICES)
        self.assertIn("redis-server", H.SERVICES)
        self.assertIn("offsite_check", H.JOB_BY_NAME)


class NewCrashTests(TestCase):
    def setUp(self):
        self.u = User.objects.create_user(phone="+8801700000101", password="pw-12345678", name="C")

    def rep(self, fp, at, fatal=True, source="app"):
        return ClientErrorReport.objects.create(
            fingerprint=fp, day=at.date(), user=self.u, fatal=fatal, source=source,
            error_type="StateError", where="home", build="10400", first_at=at, last_at=at)

    def test_new_signature_alerts_old_does_not(self):
        now = timezone.now()
        self.rep("old", now - timedelta(days=3))
        self.rep("old", now - timedelta(hours=1))        # same signature again: not new
        k, bad, d, need = CR.new_crash_check(now)
        self.assertEqual((k, bad), ("crash_new", False))
        self.rep("new1", now - timedelta(hours=2))
        self.rep("anr1", now - timedelta(hours=2), fatal=False, source="anr")
        self.rep("soft", now - timedelta(hours=2), fatal=False)
        k, bad, d, need = CR.new_crash_check(now)
        self.assertTrue(bad)
        self.assertIn("1 NEW app crash signature", d)
        self.assertIn("build 10400", d)
        # it shows up in ops_watch's crash checks even with too few users
        keys = {k: b for k, b, _, _ in CR.alert_checks()}
        self.assertTrue(keys["crash_new"])
        # 24 h later it is no longer new -> recovered
        self.assertFalse(CR.new_crash_check(now + timedelta(hours=25))[1])
