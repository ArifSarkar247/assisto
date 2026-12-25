"""h3-rel row 15 (CRM + CRM automation: reliability 6 -> 7, privacy 6 -> 7).
SMS and the gateway are mocked at their seams (core.sms_gateway._http); no
real message leaves CI.

Found 24 Dec (each a test first, failing on the -pre branch):
1. Assisto SMS from the CRM (one customer, or one card of a bulk send) had
   no send id: the answer lost on a weak network after the SMS went, then
   Try again -> the server refused with "no more SMS to this customer
   today" (429) — the phone showed FAILED for an SMS the customer had got.
2. The same for "opened in WhatsApp / SMS app": a double tap logged two
   messages on the customer's history.
3. Bulk send offered the paid Assisto SMS on a card for a typed number that
   is NOT this shop's customer (the single preview already refused it).
Plus STOP and cross-shop privacy pinned on every send path.
"""
from unittest import mock

from django.core.cache import cache
from rest_framework.test import APIClient, APITestCase

from core.models import BusinessProfile, KhataParty, SmsLog, User
from core.tests_smsotp import alpha_ok, connect

from .models import CrmMember, CrmOrg, CustomerMessage, Lead

A = "/api/v1/crm"
_n = [0]


def _phone():
    _n[0] += 1
    return "+88019%08d" % (51500000 + _n[0])


QUIET_OFF = mock.patch("core.logic.msg_guard.in_quiet_hours", return_value=False)


class _World(APITestCase):
    def setUp(self):
        cache.clear()
        self.owner = User.objects.create_user(name="Owner", phone=_phone(), password="pw123456")
        self.biz = BusinessProfile.objects.create(user=self.owner, shop_name="Rahim Store")
        self.client.force_authenticate(self.owner)
        self.party = KhataParty.objects.create(business=self.biz, book="customer",
                                               name="Karim", phone="01712-345678")
        User.objects.filter(pk=self.owner.pk).update(ai_credits=20)
        connect("sms_alpha", {"api_key": "AK", "cost_per_segment_bdt": "0.30"})
        # another shop with its own customer (made-up data)
        self.other = User.objects.create_user(name="Other", phone=_phone(), password="pw123456")
        self.obiz = BusinessProfile.objects.create(user=self.other, shop_name="Karim Traders")
        self.oparty = KhataParty.objects.create(business=self.obiz, book="customer",
                                                name="Shirin", phone="01913-222333")
        self.oorg = CrmOrg.objects.create(name="Other CRM", owner=self.other)
        CrmMember.objects.create(org=self.oorg, user=self.other, role=CrmMember.OWNER)
        self.olead = Lead.objects.create(org=self.oorg, name="Shirin", phone="01913222333")

    def _credits(self):
        return User.objects.get(pk=self.owner.pk).ai_credits

    def _price(self, text="hello"):
        return self.client.post(A + "/send/preview", {"party": self.party.pk, "text": text},
                                format="json").data["sms"]["credits"]


# ------------------------------------------------------------------ 1 + 2
@QUIET_OFF
class SendOnceTests(_World):
    @mock.patch("core.sms_gateway._http", side_effect=alpha_ok)
    def test_sms_try_again_after_a_lost_answer_is_the_same_sms(self, http, _q):
        price = self._price()
        body = {"party": self.party.pk, "text": "hello", "credits": price,
                "client_id": "crm-sms-h3-0001"}
        first = self.client.post(A + "/send/sms", body, format="json")
        self.assertEqual(first.status_code, 200, first.data)
        # the phone never saw that answer -> Try again with the same id
        again = self.client.post(A + "/send/sms", body, format="json")
        self.assertEqual(again.status_code, 200, again.data)       # before: 429 "failed"
        self.assertEqual(again.data["status"], "sent")
        self.assertTrue(again.data.get("replayed"))
        self.assertEqual(http.call_count, 1)                          # ONE SMS
        self.assertEqual(SmsLog.objects.count(), 1)
        self.assertEqual(self._credits(), 20 - price)                 # charged once
        self.assertEqual(CustomerMessage.objects.filter(channel="assisto_sms").count(), 1)

    @mock.patch("core.sms_gateway._http", side_effect=alpha_ok)
    def test_idempotency_key_header_works_too(self, http, _q):
        price = self._price()
        for _ in range(2):
            r = self.client.post(A + "/send/sms", {"party": self.party.pk, "text": "hello",
                                                   "credits": price}, format="json",
                                 HTTP_IDEMPOTENCY_KEY="crm-sms-h3-hdr1")
            self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(http.call_count, 1)
        self.assertEqual(self._credits(), 20 - price)

    @mock.patch("core.sms_gateway._http", side_effect=alpha_ok)
    def test_a_new_send_id_is_a_new_send(self, http, _q):
        p2 = KhataParty.objects.create(business=self.biz, book="customer", name="Rahela",
                                       phone="01811111111")
        price = self._price()
        a = self.client.post(A + "/send/sms", {"party": self.party.pk, "text": "hello",
                                               "credits": price, "client_id": "crm-sms-h3-a1"},
                             format="json")
        b = self.client.post(A + "/send/sms", {"party": p2.pk, "text": "hello",
                                               "credits": price, "client_id": "crm-sms-h3-b1"},
                             format="json")
        self.assertEqual((a.status_code, b.status_code), (200, 200))
        self.assertEqual(http.call_count, 2)

    def test_double_tap_on_open_whatsapp_logs_one_message(self, _q):
        body = {"party": self.party.pk, "channel": "whatsapp_link", "text": "hi",
                "client_id": "crm-log-h3-0001"}
        r1 = self.client.post(A + "/send/log", body, format="json")
        r2 = self.client.post(A + "/send/log", body, format="json")
        self.assertEqual((r1.status_code, r2.status_code), (200, 200))
        self.assertEqual(r1.data["id"], r2.data["id"])
        self.assertEqual(CustomerMessage.objects.count(), 1)          # before: 2

    def test_bad_send_ids_are_ignored_not_trusted(self, _q):
        for bad in ("x", "a" * 80, "has space here", "<script>1</script>"):
            r = self.client.post(A + "/send/log", {"party": self.party.pk,
                                                   "channel": "sms_app", "text": "hi",
                                                   "client_id": bad}, format="json")
            self.assertEqual(r.status_code, 200)
        self.assertEqual(CustomerMessage.objects.count(), 4)


# ------------------------------------------------------------------ 3 + STOP
@QUIET_OFF
class BulkAndStopTests(_World):
    def test_bulk_card_for_a_stranger_has_no_paid_sms(self, _q):
        r = self.client.post(A + "/send/bulk", {
            "targets": [{"party": self.party.pk}, {"phone": "01899999999"}],
            "text": "{name} ভাই, নতুন মাল এসেছে"}, format="json")
        self.assertEqual(r.status_code, 200, r.data)
        by_phone = {c["phone"]: c for c in r.data["cards"]}
        stranger = by_phone["01899999999"]
        self.assertFalse(stranger["sms"]["available"])                 # before: True
        self.assertEqual(stranger["sms"]["blocked"], "not_your_customer")
        mine = [c for c in r.data["cards"] if c["name"] == "Karim"][0]
        self.assertTrue(mine["sms"]["available"])

    @mock.patch("core.sms_gateway._http", side_effect=alpha_ok)
    def test_stop_after_the_cards_were_made_still_stops_every_path(self, http, _q):
        r = self.client.post(A + "/send/bulk", {"targets": [{"party": self.party.pk}],
                                                "text": "{name}, offer"}, format="json")
        card = r.data["cards"][0]
        self.assertTrue(card["sms"]["available"])
        from core.logic import msg_guard as MG
        MG.record_opt_out(self.biz.pk, "01712345678")                 # she taps the stop link
        sms = self.client.post(A + "/send/sms", {"party": self.party.pk, "text": card["text"],
                                                 "credits": card["sms"]["credits"],
                                                 "client_id": "crm-stop-h3-01"},
                               format="json")
        self.assertEqual((sms.status_code, sms.data["reason"]), (409, "opted_out"))
        log = self.client.post(A + "/send/log", {"party": self.party.pk,
                                                 "channel": "whatsapp_link", "text": "x",
                                                 "client_id": "crm-stop-h3-02"}, format="json")
        self.assertEqual(log.status_code, 409)
        again = self.client.post(A + "/send/bulk", {"targets": [{"party": self.party.pk}],
                                                    "text": "{name}, offer"}, format="json")
        self.assertEqual(again.data["cards"], [])
        self.assertEqual(again.data["opted_out"], 1)
        self.assertEqual(http.call_count, 0)
        self.assertFalse(CustomerMessage.objects.filter(status__in=("sent", "opened")).exists())


# ------------------------------------------------------------------ cross-shop
@QUIET_OFF
class CrossShopTests(_World):
    def test_another_shops_customer_is_404_on_every_path(self, _q):
        for path, extra in (("/send/preview", {"text": "x"}),
                            ("/send/log", {"channel": "whatsapp_link", "text": "x"}),
                            ("/send/sms", {"text": "x", "credits": 1,
                                           "client_id": "crm-x-h3-0001"})):
            r = self.client.post(A + path, dict({"party": self.oparty.pk}, **extra),
                                 format="json")
            self.assertEqual(r.status_code, 404, (path, r.data))
            r = self.client.post(A + path, dict({"lead": self.olead.pk}, **extra),
                                 format="json")
            self.assertEqual(r.status_code, 404, (path, r.data))
        h = self.client.get(A + "/customers/history/?party=%d" % self.oparty.pk)
        self.assertEqual(h.status_code, 404)
        self.assertEqual(CustomerMessage.objects.count(), 0)

    def test_another_shops_customer_by_phone_shows_no_name_and_no_paid_sms(self, _q):
        pv = self.client.post(A + "/send/preview", {"phone": "01913222333", "text": "x"},
                              format="json")
        self.assertEqual(pv.status_code, 200)
        self.assertNotIn("Shirin", str(pv.data))                     # nothing of shop B leaks
        self.assertFalse(pv.data["known"])
        self.assertFalse(pv.data["sms"]["available"])
        h = self.client.get(A + "/customers/history/?phone=01913222333")
        self.assertNotIn("Shirin", str(getattr(h, "data", "")))

    def test_another_shops_business_id_is_refused(self, _q):
        r = self.client.post(A + "/send/bulk", {"business": self.obiz.pk,
                                                "targets": [{"party": self.oparty.pk}],
                                                "text": "x"}, format="json")
        self.assertIn(r.status_code, (403, 404))
        r = self.client.post(A + "/send/sms", {"business": self.obiz.pk,
                                               "party": self.oparty.pk, "text": "x"},
                             format="json")
        self.assertIn(r.status_code, (403, 404))
        r = self.client.get(A + "/customers/?business=%d" % self.obiz.pk)
        self.assertIn(r.status_code, (403, 404))

    def test_bulk_never_makes_a_card_for_another_shops_customer(self, _q):
        r = self.client.post(A + "/send/bulk", {"targets": [{"party": self.oparty.pk},
                                                            {"lead": self.olead.pk}],
                                                "text": "{name}"}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["cards"], [])
        self.assertEqual({s["reason"] for s in r.data["skipped"]}, {"not_found"})

    def test_a_send_id_of_another_user_is_not_shared(self, _q):
        body = {"party": self.party.pk, "channel": "sms_app", "text": "hi",
                "client_id": "crm-shared-h3-1"}
        mine = self.client.post(A + "/send/log", body, format="json")
        c = APIClient()
        c.force_authenticate(self.other)
        theirs = c.post(A + "/send/log", dict(body, party=self.oparty.pk), format="json")
        self.assertEqual((mine.status_code, theirs.status_code), (200, 200))
        self.assertNotEqual(mine.data["id"], theirs.data["id"])
        self.assertEqual(CustomerMessage.objects.count(), 2)
