"""remreliab — reminders + reminder push reliability (rows 6 and 13).

Real failure cases found in the code (22 Dec), each pinned here:

  1. A transient FCM failure (HTTP 503 / 429 / circuit open) marked the
     reminder as sent: the server backup push was lost for good.
  2. Recurring reminders were pushed at the DHAKA wall-clock time while the
     phone's own alarm rings at the PHONE's wall-clock time: a Probashi user
     (Dubai, UTC+4) got a second ring 2 hours early.
  3. Snooze "custom" from the notification centre sends a UTC instant
     ("...Z"); the server dropped the "Z" and read it as Dhaka time, so the
     reminder moved 6 hours EARLY (often into the past: it never rang).
  4. Snooze on a one-off reminder with "remind me N min before" moved due_at
     to the snooze time but kept the lead: the new fire time was N minutes in
     the PAST, so neither the phone nor the server push ever rang again.
  5. Snooze on a RECURRING reminder moved its anchor: "daily 08:00" snoozed
     15 min became "daily 08:15" for ever (rich rule: the series date moved
     and the snoozed ring never came).
  6. Done on a rich-rule recurring reminder (recurrence="none" +
     recurrence_rule) ENDED the whole series; Done on a daily reminder whose
     anchor was days old advanced one day only (still "missed").

Push HTTP is always mocked (tests_push.FakeFCM); no network, no real keys.
"""
import os
import tempfile
from datetime import datetime, timedelta, timezone as dt_timezone
from io import StringIO
from unittest import mock
from zoneinfo import ZoneInfo

from django.core.management import call_command
from django.utils import timezone
from rest_framework.test import APIClient

from core.management.commands import push_due_reminders as PDR
from core.models import Device, PaCollectionItem, Reminder
from core.tests_push import _PushBase

DHAKA = ZoneInfo("Asia/Dhaka")
DUBAI = dt_timezone(timedelta(hours=4))
V = "/api/v1"


def _state():
    st = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False)
    st.close()
    return st.name


class _Base(_PushBase):
    def setUp(self):
        super().setUp()
        self.state = _state()
        self.addCleanup(os.unlink, self.state)
        self.u = self.mkuser("01750000301", lang="bn")
        Device.objects.create(user=self.u, push_token="rdev")
        self.c = APIClient()
        self.c.force_authenticate(self.u)

    def run_cmd(self, now=None):
        out = StringIO()
        if now is None:
            call_command("push_due_reminders", "--state-file", self.state,
                         stdout=out)
        else:
            with mock.patch.object(PDR.timezone, "now", return_value=now):
                call_command("push_due_reminders", "--state-file", self.state,
                             stdout=out)
        return out.getvalue()

    def phone_tz(self, offset_min):
        PaCollectionItem.objects.create(user=self.u, collection="fc_brain",
                                        data={"tz_offset_min": offset_min})


# ------------------------------------------------------------ 1. FCM retry
class TransientFailureRetryTests(_Base):
    def test_transient_fcm_failure_is_retried_next_minute(self):
        now = timezone.now()
        Reminder.objects.create(user=self.u, title="ওষুধ",
                                due_at=now - timedelta(minutes=1))
        self.fake.send_code, self.fake.send_body = 503, {"error": {"status": "UNAVAILABLE"}}
        self.assertIn("pushed=0", self.run_cmd(now))
        self.fake.send_code, self.fake.send_body = 200, {"name": "projects/x/messages/2"}
        out = self.run_cmd(now + timedelta(minutes=1))
        self.assertIn("pushed=1", out, out)
        # delivered once -> never again
        self.assertIn("pushed=0 already_sent=1",
                      self.run_cmd(now + timedelta(minutes=2)))

    def test_retries_are_bounded(self):
        now = timezone.now()
        Reminder.objects.create(user=self.u, title="x",
                                due_at=now - timedelta(seconds=30))
        self.fake.send_code, self.fake.send_body = 503, {}
        for i in range(4):
            self.run_cmd(now + timedelta(seconds=50 * i))
        sends = len(self.fake.send_calls)
        self.assertLessEqual(sends, PDR.MAX_TRIES * 2)   # 2 = 401-retry loop
        out = self.run_cmd(now + timedelta(seconds=230))
        self.assertIn("already_sent=1", out)
        self.assertEqual(len(self.fake.send_calls), sends)

    def test_no_device_is_not_retried(self):
        Device.objects.filter(user=self.u).delete()
        now = timezone.now()
        Reminder.objects.create(user=self.u, title="x",
                                due_at=now - timedelta(minutes=1))
        self.run_cmd(now)
        self.assertIn("already_sent=1", self.run_cmd(now + timedelta(minutes=1)))


# ------------------------------------------------------- 2. phone time zone
class PhoneTimeZoneTests(_Base):
    def _daily_0800(self, tz):
        # anchor: 08:00 phone time three days ago (the app stores the UTC
        # instant of the wall-clock time the user picked)
        today = timezone.now().astimezone(tz).date()
        a = datetime(today.year, today.month, today.day, 8, 0, tzinfo=tz) \
            - timedelta(days=3)
        return Reminder.objects.create(
            user=self.u, title="pill", due_at=a, recurrence="daily",
            recurrence_rule={"freq": "daily", "interval": 1, "time": "08:00"})

    def _at(self, tz, h, m):
        today = timezone.now().astimezone(tz).date()
        return datetime(today.year, today.month, today.day, h, m, 30,
                        tzinfo=tz).astimezone(dt_timezone.utc)

    def test_probashi_daily_rings_at_phone_time_not_dhaka(self):
        self.phone_tz(240)           # Dubai
        self._daily_0800(DUBAI)
        # 08:00 DHAKA = 06:00 Dubai: the phone's alarm is not due -> silent
        self.assertIn("pushed=0", self.run_cmd(self._at(DHAKA, 8, 0)))
        # 08:00 Dubai: due
        out = self.run_cmd(self._at(DUBAI, 8, 0))
        self.assertIn("pushed=1", out, out)
        fire = datetime.fromisoformat(
            self.fake.sent_payloads()[0]["message"]["data"]["fire_at"])
        self.assertEqual(fire.astimezone(DUBAI).strftime("%H:%M"), "08:00")

    def test_dhaka_phone_unchanged(self):
        self._daily_0800(DHAKA)
        self.assertIn("pushed=1", self.run_cmd(self._at(DHAKA, 8, 0)))


# --------------------------------------------------------------- 3-5 snooze
class SnoozeTests(_Base):
    def snooze(self, r, **body):
        res = self.c.post("%s/notif/reminders/reminder:%d/snooze" % (V, r.id),
                          body, format="json")
        self.assertEqual(res.status_code, 200, res.content)
        r.refresh_from_db()
        return res.json()

    def test_custom_utc_instant_is_kept(self):
        r = Reminder.objects.create(user=self.u, title="x",
                                    due_at=timezone.now() - timedelta(minutes=5))
        until = (timezone.now() + timedelta(hours=3)).replace(microsecond=0)
        self.snooze(r, until=until.astimezone(dt_timezone.utc)
                    .strftime("%Y-%m-%dT%H:%M:%S.000Z"))
        self.assertEqual(r.due_at, until)

    def test_one_off_with_lead_rings_at_snooze_time(self):
        now = timezone.now()
        r = Reminder.objects.create(user=self.u, title="meeting",
                                    remind_before_min=30,
                                    due_at=now + timedelta(minutes=30))
        self.snooze(r, preset="15m")
        fire = r.due_at - timedelta(minutes=r.remind_before_min)
        self.assertAlmostEqual((fire - now).total_seconds(), 15 * 60, delta=90)
        # ...and the server push rings then
        out = self.run_cmd(now + timedelta(minutes=15, seconds=30))
        self.assertIn("pushed=1", out, out)

    def test_recurring_snooze_keeps_series_and_rings_once(self):
        now = timezone.now().replace(second=0, microsecond=0)
        local = timezone.localtime(now)
        anchor = (local - timedelta(days=2))
        r = Reminder.objects.create(
            user=self.u, title="daily pill", due_at=anchor, recurrence="daily",
            recurrence_rule={"freq": "daily", "interval": 1,
                             "time": local.strftime("%H:%M")})
        with mock.patch("django.utils.timezone.now", return_value=now):
            j = self.snooze(r, preset="15m")
        self.assertEqual(r.due_at, anchor, "the series anchor must not move")
        self.assertEqual(r.recurrence_rule["time"], local.strftime("%H:%M"))
        when = datetime.fromisoformat(j["when"])
        self.assertEqual(timezone.make_aware(when) if timezone.is_naive(when)
                         else when, now + timedelta(minutes=15))
        # the snoozed ring is pushed at the snooze time, once
        t = now + timedelta(minutes=15, seconds=20)
        out = self.run_cmd(t)
        self.assertIn("pushed=1", out, out)
        d = self.fake.sent_payloads()[-1]["message"]["data"]
        self.assertEqual(datetime.fromisoformat(d["fire_at"]),
                         now + timedelta(minutes=15))
        self.assertIn("pushed=0", self.run_cmd(t + timedelta(minutes=1)))
        # tomorrow the series rings at its own time again
        self.assertIn("pushed=1", self.run_cmd(now + timedelta(days=1,
                                                               seconds=20)))


# --------------------------------------------------------------------- 6 done
class DoneTests(_Base):
    def done(self, r):
        res = self.c.post("%s/notif/reminders/reminder:%d/done" % (V, r.id),
                          {}, format="json")
        self.assertEqual(res.status_code, 200, res.content)
        r.refresh_from_db()

    def test_rich_rule_done_keeps_the_series(self):
        now = timezone.now()
        r = Reminder.objects.create(
            user=self.u, title="every 2 weeks", recurrence="none",
            due_at=now - timedelta(minutes=5),
            recurrence_rule={"freq": "weekly", "interval": 2})
        self.done(r)
        self.assertFalse(r.done, "Done must not end a repeating reminder")
        self.assertGreater(r.due_at, now + timedelta(days=13))

    def test_stale_daily_done_moves_to_next_future_ring(self):
        now = timezone.now()
        r = Reminder.objects.create(user=self.u, title="d", recurrence="daily",
                                    due_at=now - timedelta(days=10, minutes=5))
        self.done(r)
        self.assertFalse(r.done)
        self.assertGreater(r.due_at, now)
        self.assertLessEqual(r.due_at, now + timedelta(days=1))
        self.assertEqual(timezone.localtime(r.due_at).strftime("%H:%M"),
                         timezone.localtime(now - timedelta(minutes=5))
                         .strftime("%H:%M"))

    def test_done_clears_a_pending_snooze(self):
        now = timezone.now().replace(second=0, microsecond=0)
        local = timezone.localtime(now)
        r = Reminder.objects.create(
            user=self.u, title="p", recurrence="daily",
            due_at=local - timedelta(days=1),
            recurrence_rule={"freq": "daily", "time": local.strftime("%H:%M")})
        self.c.post("%s/notif/reminders/reminder:%d/snooze" % (V, r.id),
                    {"preset": "15m"}, format="json")
        self.done(r)
        self.assertIn("pushed=0",
                      self.run_cmd(now + timedelta(minutes=15, seconds=20)))


# ------------------------------------------------------------ minfold: atomic marker
class AtomicSentMarkerTests(_Base):
    """minfold: push_due_reminders runs inside minute_jobs with a hard time
    limit (SystemExit 124). Its sent-marker file is replaced atomically and
    saved after every push, so a stop can never leave a half-written file
    (which used to mean: every reminder in the 5-min window sent again)."""

    def bodies(self):
        return [p["message"]["data"]["body"] for p in self.fake.sent_payloads()]

    def leftovers(self):
        import glob
        d, base = os.path.split(self.state)
        return glob.glob(os.path.join(d, "." + base + ".*.tmp"))

    def read(self):
        with open(self.state) as fh:
            return fh.read()

    def test_stop_between_write_and_replace_keeps_old_marker(self):
        import json
        now = timezone.now()
        Reminder.objects.create(user=self.u, title="A", due_at=now - timedelta(minutes=2))
        self.assertIn("pushed=1", self.run_cmd(now))
        old = self.read()
        self.assertEqual(len(json.loads(old)), 1)
        Reminder.objects.create(user=self.u, title="B", due_at=now - timedelta(minutes=1))
        with mock.patch("core.atomic_file.os.replace", side_effect=SystemExit(124)):
            with self.assertRaises(SystemExit):
                self.run_cmd(now)
        self.assertEqual(self.read(), old)            # old marker intact, valid JSON
        self.assertEqual(self.leftovers(), [])        # temp file cleaned up
        self.run_cmd(now)
        # A was in the old marker: never sent again. B (the one push in
        # flight when the stop came) is the only one that may repeat.
        self.assertEqual(self.bodies().count("A"), 1)
        self.assertEqual(self.bodies().count("B"), 2)
        self.run_cmd(now)
        self.assertEqual(sorted(self.bodies()), ["A", "B", "B"])   # now both recorded

    def test_stop_while_writing_keeps_old_marker(self):
        now = timezone.now()
        Reminder.objects.create(user=self.u, title="A", due_at=now - timedelta(minutes=2))
        self.run_cmd(now)
        old = self.read()
        Reminder.objects.create(user=self.u, title="B", due_at=now - timedelta(minutes=1))
        with mock.patch("core.atomic_file.os.fsync", side_effect=SystemExit(124)):
            with self.assertRaises(SystemExit):
                self.run_cmd(now)
        self.assertEqual(self.read(), old)
        self.assertEqual(self.leftovers(), [])
        self.run_cmd(now)
        self.assertEqual(self.bodies().count("A"), 1)

    def test_saved_after_every_push(self):
        now = timezone.now()
        Reminder.objects.create(user=self.u, title="A", due_at=now - timedelta(minutes=2))
        Reminder.objects.create(user=self.u, title="B", due_at=now - timedelta(minutes=1))
        from core import atomic_file
        real, calls = atomic_file.os.replace, []

        def second_fails(src, dst):
            calls.append(dst)
            if len(calls) == 2:
                raise SystemExit(124)
            return real(src, dst)
        with mock.patch("core.atomic_file.os.replace", side_effect=second_fails):
            with self.assertRaises(SystemExit):
                self.run_cmd(now)
        self.run_cmd(now)
        # the first push was saved before the stop: only the second repeats
        b = self.bodies()
        self.assertEqual(len(b), 3)
        self.assertEqual(len(set(b)), 2)
        self.assertEqual(self.leftovers(), [])

    def test_lock_is_a_separate_file_and_state_is_private(self):
        import stat
        now = timezone.now()
        Reminder.objects.create(user=self.u, title="A", due_at=now - timedelta(minutes=2))
        self.run_cmd(now)
        self.addCleanup(lambda: os.path.exists(self.state + ".lock")
                        and os.unlink(self.state + ".lock"))
        self.assertTrue(os.path.exists(self.state + ".lock"))
        self.assertEqual(stat.S_IMODE(os.stat(self.state).st_mode), 0o600)
