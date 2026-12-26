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
                "division": "rajshahi", "district": "bogura"}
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


class FarmAreaAndFeedTests(TestCase):
    """Owner conditions (inbox 031, mockup 83): the farmer list shows an area
    only (a district from the official list, never free text); the feed
    calculator is released only with a complete, dated DLS table."""

    def setUp(self):
        _flag("farmer_listing")
        self.u = _user("Area")
        self.c = _api(self.u)

    def tearDown(self):
        FF.invalidate()

    def test_district_must_come_from_the_list(self):
        r = self.c.post(L, {"kind": "crop", "title": "Potato 5 mon", "division": "rajshahi",
                            "district": "House 4, Road 2, Bogura"}, format="json")
        self.assertEqual(r.data["reason"], "bad_district")
        r = self.c.post(L, {"kind": "crop", "title": "Potato 5 mon", "division": "rajshahi",
                            "district": "bogura"}, format="json", HTTP_ACCEPT_LANGUAGE="bn")
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(r.data["listing"]["district_name"], "বগুড়া")

    def test_meta_lists_districts_and_feed_guide_off_without_table(self):
        j = self.c.get("/api/v1/farm/meta").json()
        self.assertGreaterEqual(len(j["districts"]), 64)
        self.assertEqual(j["feed_guide"], {"available": False})
        r = self.c.post("/api/v1/farm/feed", {"animal": "cow_milking", "weight_kg": 300}, format="json")
        self.assertEqual((r.status_code, r.data["reason"]), (404, "not_available"))

    def test_incomplete_table_stays_hidden(self):
        import json, tempfile, os
        from core import farm_feed
        d = tempfile.mkdtemp()
        p = os.path.join(d, "t.json")
        with open(p, "w") as f:   # no source / date -> never released
            json.dump({"animals": [{"key": "cow", "items": [{"key": "straw", "kg_per_100kg_bw": 1}]}]}, f)
        self.assertEqual(farm_feed.guide("en", path=p), {"available": False})
        self.assertEqual(farm_feed.compute("cow", 300, path=p), (None, "not_available"))

    def test_complete_dated_table_computes_with_source_and_date(self):
        import json, tempfile, os
        from core import farm_feed
        d = tempfile.mkdtemp()
        p = os.path.join(d, "t.json")
        table = {"source": "TEST FIXTURE — not real figures", "date": "2026-01-01",
                 "animals": [{"key": "cow", "label_en": "Cow", "label_bn": "গরু",
                              "items": [{"key": "straw", "label_en": "Straw", "kg_per_100kg_bw": 1.0},
                                        {"key": "mix", "label_en": "Mix", "kg_per_litre_milk": 0.5}]}]}
        with open(p, "w") as f:
            json.dump(table, f)
        g = farm_feed.guide("en", path=p)
        self.assertTrue(g["available"])
        self.assertEqual((g["source"], g["date"]), ("TEST FIXTURE — not real figures", "2026-01-01"))
        res, err = farm_feed.compute("cow", "৩০০", 8, "en", path=p)
        self.assertIsNone(err)
        self.assertEqual([(i["key"], i["kg"]) for i in res["items"]], [("straw", 3.0), ("mix", 4.0)])
        self.assertEqual(farm_feed.compute("cow", 5000, path=p), (None, "bad_number"))
        self.assertEqual(farm_feed.compute("horse", 300, path=p), (None, "bad_animal"))
