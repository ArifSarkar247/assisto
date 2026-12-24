"""priv-26 — appointment booking bot: privacy + reliability (board row 26).

Privacy
* every business endpoint for ANOTHER business id -> 404 (was 403, which
  confirmed the business exists), every customer endpoint for another
  customer's booking -> 404; nothing changes;
* an app account with no phone of its own could book with ANY typed number,
  unproven: the booking SMS went to that stranger and the booking showed in
  the stranger's "My bookings". A typed number now needs its SMS code;
* a note the business wrote on a phone / walk-in booking is never shown to
  the customer; the customer never sees another customer's number or name.
Reliability
* a non-numeric service / staff / exclude id was an HTTP 500 -> clean 4xx;
* the chat bot's "yes" delivered twice is one booking (one seat)."""
from datetime import timedelta
from unittest import mock

from rest_framework.test import APIClient

from core import booking_service as S
from core.models import Booking, BookingContact, BusinessProfile, PhoneVerification, User

from .tests_booking_bot import FakeSms, _Base, at, tomorrow

P = "/api/v1/booking"


class CrossAccountTests(_Base):
    def setUp(self):
        super().setUp()
        self.setup_page()
        r = self.app_book(self.c, at(tomorrow(), 10), note="customer note")
        self.assertEqual(r.status_code, 201, r.data)
        self.bid = r.data["id"]
        self.x = APIClient()
        self.x.force_authenticate(self.other)   # another account (it has its own shop)
        BusinessProfile.objects.create(user=self.other, shop_name="Other Shop")

    def test_another_business_id_is_404_everywhere(self):
        biz = self.biz.pk
        for method, path, body in (
                ("get", "/biz?business=%d" % biz, None),
                ("put", "/biz", {"business": biz, "title": "hijack"}),
                ("post", "/biz/services", {"business": biz, "name": "x", "duration_min": 30}),
                ("post", "/biz/staff", {"business": biz, "name": "x"}),
                ("get", "/biz/bookings?business=%d&scope=upcoming" % biz, None),
                ("post", "/biz/bookings", {"business": biz, "service": self.svc,
                                           "start": at(tomorrow(), 12).isoformat()}),
                ("get", "/biz/bookings/%d?business=%d" % (self.bid, biz), None),
                ("post", "/biz/bookings/%d/action" % self.bid, {"business": biz,
                                                                "action": "cancelled"}),
                ("get", "/biz/slots?business=%d&service=%d" % (biz, self.svc), None),
                ("get", "/biz/blocks?business=%d" % biz, None),
                ("post", "/biz/blocks", {"business": biz, "phone": "01810000002"})):
            fn = getattr(self.x, method)
            r = fn(P + path, body, format="json") if body is not None else fn(P + path)
            self.assertEqual(r.status_code, 404, "%s %s -> %s %s" % (method, path, r.status_code,
                                                                     getattr(r, "data", "")))
            self.assertNotIn("01810000002", r.content.decode())
            self.assertNotIn("Karim", r.content.decode())
        b = Booking.objects.get(pk=self.bid)
        self.assertEqual(b.status, "confirmed")
        self.assertFalse(BookingContact.objects.filter(blocked=True).exists())
        # the other shop's OWN booking list never holds this booking
        r = self.x.get(P + "/biz/bookings", {"scope": "upcoming"})
        self.assertEqual(r.data["bookings"], [])
        r = self.x.get(P + "/biz/bookings/%d" % self.bid)
        self.assertEqual(r.status_code, 404)

    def test_another_customers_booking_is_404(self):
        for method, path, body in (
                ("post", "/mine/%d/action" % self.bid, {"action": "cancelled"}),
                ("post", "/mine/%d/action" % self.bid, {"action": "reschedule",
                                                        "start": at(tomorrow(), 15).isoformat()}),
                ("get", "/mine/%d/slots" % self.bid, None)):
            fn = getattr(self.x, method)
            r = fn(P + path, body, format="json") if body is not None else fn(P + path)
            self.assertEqual(r.status_code, 404, path)
        self.assertEqual(Booking.objects.get(pk=self.bid).status, "confirmed")
        self.assertEqual(self.x.get(P + "/mine").data, {"upcoming": [], "past": []})

    def test_customer_never_sees_other_peoples_data(self):
        r = self.c.get(P + "/mine")
        row = r.data["upcoming"][0]
        self.assertNotIn("customer_phone", row)
        self.assertNotIn("thread_id", row)
        self.assertNotIn("history", row)
        # public pages: no customer names / numbers, no staff list, no limits
        for path in ("/p/rupa-salon", "/p/rupa-salon/slots?service=%d&day=%s"
                     % (self.svc, tomorrow().isoformat()),
                     "/p/rupa-salon/days?service=%d" % self.svc):
            body = self.g.get(P + path).content.decode()
            self.assertNotIn("Karim", body)
            self.assertNotIn("01810000002", body)
            self.assertNotIn("max_pending_per_phone", body)


class BusinessNoteTests(_Base):
    def test_business_note_on_a_manual_booking_stays_with_the_business(self):
        self.setup_page()
        PhoneVerification.objects.create(user=self.cust, phone="+8801810000002")
        r = self.o.post(P + "/biz/bookings", {"service": self.svc, "start": at(tomorrow(), 11).isoformat(),
                                              "name": "Karim", "phone": "01810000002",
                                              "note": "did not pay last time"}, format="json")
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(r.data["note"], "did not pay last time")          # the business sees it
        mine = self.c.get(P + "/mine").data["upcoming"]
        self.assertEqual([b["id"] for b in mine], [r.data["id"]])        # her own number: listed
        self.assertEqual(mine[0]["note"], "")
        self.assertNotIn("did not pay", self.c.get(P + "/mine").content.decode())
        # the customer's OWN note on an app booking is still hers
        r2 = self.app_book(self.c, at(tomorrow(), 14), note="please call first")
        mine = {b["id"]: b for b in self.c.get(P + "/mine").data["upcoming"]}
        self.assertEqual(mine[r2.data["id"]]["note"], "please call first")


class TypedPhoneNeedsCodeTests(_Base):
    """An account with no phone of its own typed a stranger's number."""

    def test_typed_number_without_code_is_not_stored_and_gets_no_sms(self):
        self.setup_page(sms_reminders=True)
        stranger = User.objects.create_user(name="Stranger", phone="01310000077", password="pw")
        PhoneVerification.objects.create(user=stranger, phone="+8801310000077")
        with mock.patch("core.otp.user_phone", return_value=""):
            r = self.app_book(self.c, at(tomorrow(), 12), phone="01310000077")
        self.assertEqual(r.status_code, 201, r.data)
        b = Booking.objects.get(pk=r.data["id"])
        self.assertEqual((b.customer_phone, b.customer_user_id), ("", self.cust.pk))
        # the stranger's "My bookings" stays empty; the booker still has it
        sc = APIClient()
        sc.force_authenticate(stranger)
        self.assertEqual(sc.get(P + "/mine").data["upcoming"], [])
        self.assertEqual([x["id"] for x in self.c.get(P + "/mine").data["upcoming"]], [b.pk])
        # the reminder sweep never texts the stranger
        fake = FakeSms()
        Booking.objects.filter(pk=b.pk).update(created_at=b.created_at - timedelta(days=3))
        with mock.patch("core.sms_gateway.adapter", return_value=fake):
            S.send_due_reminders(now=b.start - timedelta(hours=23, minutes=55))
        self.assertEqual([to for to, _t in fake.sent if "1310000077" in to], [])

    def test_typed_number_with_a_wrong_code_is_refused(self):
        self.setup_page()
        with mock.patch("core.otp.user_phone", return_value=""):
            r = self.app_book(self.c, at(tomorrow(), 12), phone="01310000078", code="000000")
        self.assertEqual((r.status_code, r.data["error"]), (400, "bad_code"))
        self.assertFalse(Booking.objects.exists())

    def test_typed_number_with_its_sms_code_is_kept(self):
        self.setup_page()
        fake = FakeSms()
        with mock.patch("core.otp.user_phone", return_value=""), \
                mock.patch("core.otp.sms_available", return_value=True), \
                mock.patch("core.sms_gateway.adapter", return_value=fake), \
                mock.patch("core.otp._gen_code", return_value="123456"):
            r = self.c.post(P + "/p/rupa-salon/otp", {"phone": "01310000079"}, format="json")
            self.assertEqual(r.status_code, 200, r.data)
            r = self.app_book(self.c, at(tomorrow(), 12), phone="01310000079", code="123456")
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(Booking.objects.get(pk=r.data["id"]).customer_phone, "+8801310000079")

    def test_account_phone_always_wins_over_a_typed_one(self):
        self.setup_page()
        r = self.app_book(self.c, at(tomorrow(), 12), phone="01310000080")
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(Booking.objects.get(pk=r.data["id"]).customer_phone, "+8801810000002")


class BadIdTests(_Base):
    def test_non_numeric_ids_are_clean_errors_never_500(self):
        self.setup_page()
        day = tomorrow().isoformat()
        for path in ("/p/rupa-salon/slots?service=abc&day=%s" % day,
                     "/p/rupa-salon/days?service=1x",
                     "/biz/slots?service=abc&day=%s" % day,
                     "/biz/slots?service=%d&day=%s&exclude=zz" % (self.svc, day)):
            c = self.o if path.startswith("/biz") else self.g
            r = c.get(P + path)
            self.assertLess(r.status_code, 500, path)
        self.assertEqual(self.o.get(P + "/biz?business=abc").status_code, 404)
        r = self.app_book(self.c, at(tomorrow(), 12), staff="abc")
        self.assertLess(r.status_code, 500)
        r = self.c.post(P + "/p/rupa-salon/book", {"service": "abc", "start": at(tomorrow(), 12).isoformat()},
                        format="json")
        self.assertEqual(r.status_code, 400)
        r = self.o.post(P + "/biz/bookings", {"service": "x1", "start": at(tomorrow(), 12).isoformat()},
                        format="json")
        self.assertEqual(r.status_code, 400)
        r = self.o.post(P + "/biz/bookings", {"service": self.svc, "staff": "Mina",
                                              "start": at(tomorrow(), 16).isoformat()}, format="json")
        self.assertLess(r.status_code, 500)


class ChatYesTwiceTests(_Base):
    def test_the_same_chat_booking_twice_is_one_seat(self):
        self.setup_page(capacity=3)
        from core.models import ChatThread
        th = ChatThread.objects.create(user=self.owner, business=self.biz,
                                       channel="whatsapp_cloud", external_user_id="ci-wa-1",
                                       customer_name="Rina")
        page, svc = S.page_for(self.biz), self.biz.booking_services.get()
        st = at(tomorrow(), 15)
        b1, raw1 = S.create(page, svc, st, name="Rina", phone="+8801310000090", thread=th,
                            channel="whatsapp_cloud", actor="customer")
        b2, raw2 = S.create(page, svc, st, name="Rina", phone="+8801310000090", thread=th,
                            channel="whatsapp_cloud", actor="customer")
        self.assertEqual(b1.pk, b2.pk)
        self.assertIsNotNone(raw1)
        self.assertIsNone(raw2)
        self.assertEqual(Booking.objects.filter(business=self.biz).count(), 1)
