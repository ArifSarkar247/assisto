"""rows-15-17 (23 Dec): regressions for the bugs the CRM (row 15) and
Personal Secretary (row 17) emulator E2E flows found.

  * Booking: a customer who said STOP on ANY path of the shop (the SMS stop
    link, an in-app Stop — the shop-wide msg_guard list) had their booking
    reminders skipped (gap-bizai), but the owner's booking screen read only
    the booking contact's own flag, so it never said "this customer stopped
    reminders". booking_dict()["stopped"] now uses the same three sources as
    reminder_guard().
  * PS Today brief: meetings are saved as the PHONE's wall time, but the
    brief judged "today", "next in …" and overdue on the server's Dhaka
    clock. A phone on another clock (a Probashi user in Riyadh; the CI
    emulator on UTC) saw a meeting 3 h away as "Now". The app sends
    ?tz_offset_min= and the brief is built on that clock.
"""
from datetime import datetime, timedelta, timezone as dtz
from unittest import mock

from django.test import SimpleTestCase, TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from core import booking_service as BS
from core import ps_service as S
from core.logic import booking as BL
from core.logic import msg_guard as MG
from core.logic.business_selling import normalize_phone
from core.models import Booking, PaCollectionItem, User
from core.tests_booking_bot import _Base as _BookBase
from core.tests_ps_secretary import flag as ps_flag

V = "/api/v1"


class BookingStoppedFlagTests(_BookBase):
    def _book(self, phone):
        self.setup_page()
        start = BL.granule_floor(timezone.now() + timedelta(hours=30))
        page = BS.page_for(self.biz)
        svc = page.business.booking_services.get()
        with mock.patch.object(BS, "_valid_start", return_value=True):
            b, _ = BS.create(page, svc, start, name="K", phone=phone, actor="business",
                             channel="manual")
        return b

    def test_shop_wide_stop_shows_on_the_owner_booking_screen(self):
        b = self._book("+8801810000002")
        r = self.o.get("%s/booking/biz/bookings/%d" % (V, b.pk))
        self.assertEqual(r.status_code, 200, r.data)
        self.assertFalse(r.data["stopped"])
        # the customer taps the stop link of one of the shop's SMS
        MG.record_opt_out(self.biz.pk, normalize_phone("+8801810000002"), "sms_link")
        r = self.o.get("%s/booking/biz/bookings/%d" % (V, b.pk))
        self.assertTrue(r.data["stopped"])
        rows = self.o.get("%s/booking/biz/bookings?scope=upcoming" % V).data["bookings"]
        self.assertTrue([x for x in rows if x["id"] == b.pk][0]["stopped"])

    def test_the_screen_and_the_reminder_sweep_agree(self):
        b = self._book("+8801810000002")
        MG.record_opt_out(self.biz.pk, normalize_phone("+8801810000002"), "in_app")
        Booking.objects.filter(pk=b.pk).update(created_at=b.start - timedelta(days=3))
        b.refresh_from_db()
        with mock.patch.object(BL, "in_quiet_hours", return_value=False):
            kind, allowed = BS.reminder_guard(b, b.start - timedelta(hours=23), max_reminders=2)
        self.assertEqual(kind, "24h")
        self.assertFalse(allowed)                 # the sweep skips it ...
        self.assertTrue(BS.customer_stopped(b))   # ... and the owner is told why

    def test_another_shops_stop_does_not_count(self):
        from core.models import BusinessProfile
        b = self._book("+8801810000002")
        other = BusinessProfile.objects.create(user=self.other, shop_name="Other Shop")
        MG.record_opt_out(other.pk, normalize_phone("+8801810000002"), "sms_link")
        self.assertFalse(BS.customer_stopped(b))
        r = self.o.get("%s/booking/biz/bookings/%d" % (V, b.pk))
        self.assertFalse(r.data["stopped"])


class PsPhoneClockPureTests(SimpleTestCase):
    def test_offset_parsing(self):
        self.assertEqual(S.tz_from_offset("180").utcoffset(None), timedelta(hours=3))
        self.assertEqual(S.tz_from_offset(0).utcoffset(None), timedelta(0))
        self.assertEqual(S.tz_from_offset("-300").utcoffset(None), timedelta(hours=-5))
        for bad in (None, "", "x", "900", "-721", "1e3"):
            self.assertIsNone(S.tz_from_offset(bad), bad)


class PsPhoneClockApiTests(TestCase):
    """A Riyadh phone (UTC+3) at 13:00 local = 16:00 Dhaka, with a meeting
    at 16:00 PHONE time: three hours away, never "Now"."""
    def setUp(self):
        ps_flag(True)
        self.u = User.objects.create_user(name="Probashi", phone="01710000931", password="pw12345!")
        self.c = APIClient()
        self.c.force_authenticate(self.u)
        self.now = datetime(2026, 11, 3, 10, 0, tzinfo=dtz.utc)   # 13:00 Riyadh, 16:00 Dhaka

    def test_meeting_judged_on_the_phone_clock(self):
        PaCollectionItem.objects.create(user=self.u, collection="schedule", data={
            "title": "Kafeel meeting", "start": "2026-11-03T16:00:00", "duration_min": 60})
        with mock.patch("django.utils.timezone.now", return_value=self.now):
            server = self.c.get(V + "/ps/today").json()
            phone = self.c.get(V + "/ps/today?tz_offset_min=180").json()
        # the bug: on the server's Dhaka clock the meeting is happening now
        self.assertIn("Now", server["next"]["en"])
        # on the phone's clock: three hours away
        self.assertEqual(phone["next"]["en"], "Next in 3h: Kafeel meeting")
        self.assertIn("৩ ঘণ্টা পরে", phone["next"]["bn"])

    def test_today_is_the_phone_day_and_overdue_uses_it(self):
        # 23:30 on a UTC phone = 05:30 next day in Dhaka
        now = datetime(2026, 11, 3, 23, 30, tzinfo=dtz.utc)
        PaCollectionItem.objects.create(user=self.u, collection="schedule", data={
            "title": "Late call", "start": "2026-11-03T23:50:00", "duration_min": 30})
        PaCollectionItem.objects.create(user=self.u, collection="followups", data={
            "title": "Invoice", "counterpart": "Karim", "status": "waiting",
            "due_at": "2026-11-03T20:00:00Z"})
        with mock.patch("django.utils.timezone.now", return_value=now):
            server = self.c.get(V + "/ps/today").json()
            phone = self.c.get(V + "/ps/today?tz_offset_min=0").json()
        self.assertEqual(server["counts"]["meetings"], 0)       # the bug: "tomorrow" in Dhaka
        self.assertEqual(phone["date"], "2026-11-03")
        self.assertEqual(phone["counts"]["meetings"], 1)
        self.assertEqual(phone["next"]["en"], "Next in 20 min: Late call")
        fu = [s for s in phone["sections"] if s["key"] == "followups"][0]["lines"][0]
        self.assertEqual(fu["state"], "overdue")
        self.assertIn("past due today", fu["en"])

    def test_bad_offset_falls_back_to_the_server_clock(self):
        with mock.patch("django.utils.timezone.now", return_value=self.now):
            a = self.c.get(V + "/ps/today").json()
            b = self.c.get(V + "/ps/today?tz_offset_min=99999").json()
        self.assertEqual(a, b)
