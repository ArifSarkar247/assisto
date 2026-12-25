"""farm-listing (REMAINING_WORK new-6 part 3, mockup 83) — farmer listings,
contact by request. Switch off -> 404; text guards (phone, link, advance);
rough place only; no phone number anywhere until the farmer accepts, then
only the other side's number on that request; one request per buyer per
listing; daily request cap; own listing refused; closed / expired refused;
sold closes pending requests; 3 distinct reports hold a listing; max 10 live.
All data is made up."""
from datetime import timedelta

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from core import farm_listing as FL
from core import feature_flags as FF
from core.models import FarmContactRequest, FarmListing, FeatureFlag, User

L = "/api/v1/farm/listings"
R = "/api/v1/farm/requests"

_n = [0]


def _user(name):
    _n[0] += 1
    return User.objects.create_user(name=name, phone="0171%07d" % (4400000 + _n[0]),
                                    password="pw123456")


def _flag(key, on=True):
    FF.ensure_seeded()
    FeatureFlag.objects.filter(key=key).update(enabled_all=on, enabled_play=on)
    FF.invalidate()


def _api(u):
    c = APIClient()
    c.force_authenticate(u)
    return c


class FarmListingTests(TestCase):
    def setUp(self):
        _flag("farmer_listing")
        self.farmer = _user("Farmer")
        self.buyer = _user("Buyer")
        self.f = _api(self.farmer)
        self.b = _api(self.buyer)

    def tearDown(self):
        FF.invalidate()

    def _list(self, **kw):
        body = {"kind": "animal", "title": "দেশি গরু, ২ বছর", "qty_text": "১টি", "price_taka": "৮৫০০০",
                "division": "rajshahi", "district": "Bogura"}
        body.update(kw)
        return self.f.post(L, body, format="json")

    def test_switch_off_is_404(self):
        _flag("farmer_listing", on=False)
        self.assertEqual(self.b.get(L).status_code, 404)
        self.assertEqual(self._list().status_code, 404)
        self.assertEqual(self.b.get(R).status_code, 404)
        self.assertFalse(FF.meta("farmer_listing")["default_on"])

    def test_create_and_feed_without_any_phone(self):
        r = self._list()
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(r.data["listing"]["price_taka"], 85000)
        feed = self.b.get(L, {"division": "rajshahi"}, HTTP_ACCEPT_LANGUAGE="bn").json()["listings"]
        self.assertEqual(len(feed), 1)
        self.assertNotIn("phone", feed[0])
        self.assertNotIn(self.farmer.phone, str(feed))
        self.assertIn("৮৫,০০০", feed[0]["price_text"])
        self.assertFalse(feed[0]["mine"])

    def test_text_guards_and_rules(self):
        self.assertEqual(self._list(kind="car").data["reason"], "bad_kind")
        self.assertEqual(self._list(title="ab").data["reason"], "bad_title")
        self.assertEqual(self._list(title="গরু বিক্রি, কল ০১৭১১২২৩৩৪৪").data["reason"], "has_phone")
        self.assertEqual(self._list(qty_text="see www.example.com").data["reason"], "has_link")
        self.assertEqual(self._list(title="গরু — অগ্রিম টাকা পাঠান").data["reason"], "asks_advance")
        self.assertEqual(self._list(price_taka="-5").data["reason"], "bad_price")
        self.assertEqual(self._list(division="moon").data["reason"], "bad_division")
        self.assertEqual(FarmListing.objects.count(), 0)
        for i in range(10):
            self.assertEqual(self._list(title="Potato lot %d" % i, kind="crop").status_code, 201)
        self.assertEqual(self._list().status_code, 429)

    def test_contact_by_request_phone_only_after_accept(self):
        lid = self._list().data["listing"]["id"]
        self.assertEqual(self.f.post("%s/%d/contact" % (L, lid)).data["reason"], "own_listing")
        r = self.b.post("%s/%d/contact" % (L, lid), {"note": "Is it vaccinated?"}, format="json")
        self.assertEqual(r.status_code, 201, r.data)
        self.assertNotIn("phone", r.data["request"])
        self.assertEqual(self.b.post("%s/%d/contact" % (L, lid)).data["reason"], "already")
        self.assertEqual(self.b.post("%s/%d/contact" % (L, lid), {"note": "call 01811223344"},
                                     format="json").status_code, 400)
        inc = self.f.get(R).json()["incoming"][0]
        self.assertEqual(inc["note"], "Is it vaccinated?")
        self.assertNotIn("phone", inc)
        # a stranger cannot accept the farmer's request
        self.assertEqual(_api(_user("Other")).post("%s/%d/accept" % (R, inc["id"])).status_code, 404)
        acc = self.f.post("%s/%d/accept" % (R, inc["id"])).data["request"]
        self.assertEqual(acc["phone"], self.buyer.phone)          # farmer sees the buyer
        out = self.b.get(R).json()["outgoing"][0]
        self.assertEqual(out["phone"], self.farmer.phone)         # buyer sees the farmer
        self.assertEqual(out["note"], "")                         # own note not echoed back

    def test_decline_and_withdraw_share_nothing(self):
        lid = self._list().data["listing"]["id"]
        rid = self.b.post("%s/%d/contact" % (L, lid)).data["request"]["id"]
        self.f.post("%s/%d/decline" % (R, rid))
        self.assertNotIn("phone", self.b.get(R).json()["outgoing"][0])
        lid2 = self._list(title="Goat, 1 year", price_taka="0").data["listing"]["id"]
        other = _api(_user("B2"))
        rid2 = other.post("%s/%d/contact" % (L, lid2)).data["request"]["id"]
        self.assertEqual(other.post("%s/%d/withdraw" % (R, rid2)).data["request"]["state"], "withdrawn")
        # accepting after withdraw changes nothing
        self.assertEqual(self.f.post("%s/%d/accept" % (R, rid2)).data["request"]["state"], "withdrawn")

    def test_sold_closes_pending_and_blocks_new_requests(self):
        lid = self._list().data["listing"]["id"]
        self.b.post("%s/%d/contact" % (L, lid))
        self.assertEqual(self.f.post("%s/%d/close" % (L, lid), {"how": "sold"}, format="json").data["state"], "sold")
        self.assertEqual(FarmContactRequest.objects.get().state, "declined")
        self.assertEqual(self.b.get(L).json()["listings"], [])
        self.assertEqual(_api(_user("Late")).post("%s/%d/contact" % (L, lid)).data["reason"], "closed")
        FarmListing.objects.filter(pk=lid).update(state="live", expires_at=timezone.now() - timedelta(days=1))
        self.assertEqual(_api(_user("Late2")).post("%s/%d/contact" % (L, lid)).data["reason"], "closed")

    def test_daily_request_cap(self):
        ids = [self._list(title="Lot %d" % i, kind="crop").data["listing"]["id"] for i in range(10)]
        farmer2 = _api(_user("Farmer2"))
        for i in range(10):
            ids.append(farmer2.post(L, {"kind": "crop", "title": "Rice %d" % i, "division": "dhaka"},
                                    format="json").data["listing"]["id"])
        for lid in ids[:FL.MAX_REQ_PER_DAY]:
            self.assertEqual(self.b.post("%s/%d/contact" % (L, lid)).status_code, 201)
        farmer3 = _api(_user("Farmer3"))
        extra = farmer3.post(L, {"kind": "crop", "title": "Jute lot", "division": "dhaka"},
                             format="json").data["listing"]["id"]
        self.assertEqual(self.b.post("%s/%d/contact" % (L, extra)).data["reason"], "req_cap")

    def test_three_reports_hold(self):
        lid = self._list().data["listing"]["id"]
        self.assertFalse(self.f.post("%s/%d/report" % (L, lid)).data["counted"])
        for name in ("A", "B", "C"):
            _api(_user(name)).post("%s/%d/report" % (L, lid))
        self.assertEqual(FarmListing.objects.get(pk=lid).state, "held")
        self.assertEqual(self.b.get(L).json()["listings"], [])

    def test_viewer_division_first(self):
        self._list()
        farmer2 = _api(_user("Sylhet farmer"))
        farmer2.post(L, {"kind": "produce", "title": "Tea leaves 20 kg", "division": "sylhet"}, format="json")
        titles = [x["title"] for x in self.b.get(L, {"division": "rajshahi"}).json()["listings"]]
        self.assertEqual(titles[0], "দেশি গরু, ২ বছর")
        kinds = [x["kind"] for x in self.b.get(L, {"kind": "produce"}).json()["listings"]]
        self.assertEqual(kinds, ["produce"])
