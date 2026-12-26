"""shop-offers (REMAINING_WORK new-1, mockup 80) — a verified shop's own offer
code on the public Offers page. Switch off -> 404; only verified shops; only
the shop's own active root code with an end date <= 60 days; title guards (no
phone, link, advance ask); rough area only; at most 5 live; expired / stopped
codes drop out at read time; 3 distinct reports hold it (the shop's own
report and repeats do not count); paid plans follow the brand-offer rule;
staff cannot publish; other shops cannot stop it. All data is made up."""
from datetime import timedelta
from unittest import mock

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from core import feature_flags as FF
from core import shop_offers as SO
from core.models import (BusinessProfile, FeatureFlag, MarketSeller, MarketSellerDoc,
                         OfferCode, ShopOffer, User)

O = "/api/v1/bizai/offers"
F = "/api/v1/offers/shops"

_n = [0]


def _user(name):
    _n[0] += 1
    return User.objects.create_user(name=name, phone="0171%07d" % (7700000 + _n[0]),
                                    password="pw123456")


def _flag(key, on=True):
    FF.ensure_seeded()
    FeatureFlag.objects.filter(key=key).update(enabled_all=on, enabled_play=on)
    FF.invalidate()


def _api(u):
    c = APIClient()
    c.force_authenticate(u)
    return c


def _shop(name, verified=True, area="Mirpur 10"):
    u = _user(name)
    biz = BusinessProfile.objects.create(user=u, shop_name="%s Store" % name)
    s = MarketSeller.objects.create(user=u, business=biz, area=area,
                                    status="approved" if verified else "pending",
                                    verify_level=3 if verified else 1,
                                    decided_at=timezone.now() - timedelta(days=3))
    if verified:
        MarketSellerDoc.objects.create(seller=s, step="nid", state="approved",
                                       reviewed_at=timezone.now() - timedelta(days=1))
    return u, biz


def _code(biz, code="RAHIM10", days=10, active=True, **kw):
    return OfferCode.objects.create(
        business=biz, code=code, kind="percent", amount=10,
        expires_at=(timezone.now() + timedelta(days=days)) if days is not None else None,
        active=active, post_title=kw.pop("post_title", "10% off all vegetables"), **kw)


class ShopOffersTests(TestCase):
    def setUp(self):
        _flag("shop_offers_public")
        self.owner, self.biz = _shop("Rahim")
        self.c = _api(self.owner)
        self.oc = _code(self.biz)
        self.viewer = _user("Buyer")
        self.v = _api(self.viewer)

    def tearDown(self):
        FF.invalidate()

    def _publish(self, oc=None, **kw):
        body = {"title": "সব সবজিতে ১০% ছাড়", "division": "dhaka", "category": "grocery"}
        body.update(kw)
        return self.c.post("%s/%d/public" % (O, (oc or self.oc).pk), body, format="json")

    # ------------------------------------------------------------ switch
    def test_switch_off_hides_every_endpoint(self):
        _flag("shop_offers_public", on=False)
        self.assertEqual(self._publish().status_code, 404)
        self.assertEqual(self.v.get(F).status_code, 404)
        self.assertEqual(self.c.get(O + "/public").status_code, 404)
        self.assertEqual(self.v.post(F + "/1/report").status_code, 404)

    def test_switch_is_registered_off_by_default(self):
        self.assertFalse(FF.meta("shop_offers_public")["default_on"])

    # ------------------------------------------------------------ publish
    def test_verified_shop_publishes_and_buyer_sees_code_end_and_source(self):
        r = self._publish()
        self.assertEqual(r.status_code, 201, r.data)
        j = self.v.get(F, {"division": "dhaka"}, HTTP_ACCEPT_LANGUAGE="en").json()
        self.assertEqual(j["reason"], "ok")
        o = j["offers"][0]
        self.assertEqual(o["code"], "RAHIM10")
        self.assertEqual(o["shop"], "Rahim Store")
        self.assertEqual(o["area"], "Mirpur 10")
        self.assertTrue(o["ends_at"])
        self.assertTrue(o["source"].startswith("Shop's own offer · checked"))
        self.assertIn("10% off", o["terms"])
        # rough area only: nothing that looks like an address or a phone
        self.assertNotIn("phone", o)
        self.assertNotIn("address", o)

    def test_bangla_card_uses_bangla_digits(self):
        self._publish()
        o = self.v.get(F, HTTP_ACCEPT_LANGUAGE="bn").json()["offers"][0]
        self.assertTrue(o["source"].startswith("দোকানের নিজের অফার · যাচাই"))
        self.assertFalse(any(ch.isdigit() and ch in "0123456789" for ch in o["ends_text"]), o["ends_text"])

    def test_unverified_shop_refused(self):
        u, biz = _shop("Karim", verified=False)
        oc = _code(biz, code="KARIM5")
        r = _api(u).post("%s/%d/public" % (O, oc.pk), {"title": "Five percent off", "division": "dhaka"},
                         format="json")
        self.assertEqual(r.status_code, 403)
        self.assertEqual(r.data["reason"], "not_verified")
        u2 = _user("NoSeller")
        biz2 = BusinessProfile.objects.create(user=u2, shop_name="No Seller")
        oc2 = _code(biz2, code="NOSELL")
        r = _api(u2).post("%s/%d/public" % (O, oc2.pk), {"title": "Some offer", "division": "dhaka"},
                          format="json")
        self.assertEqual(r.data["reason"], "not_verified")

    def test_other_shops_code_is_not_found(self):
        _, biz2 = _shop("Other")
        oc2 = _code(biz2, code="OTHER1")
        r = self._publish(oc=oc2)
        self.assertEqual(r.status_code, 404)

    def test_code_rules(self):
        self.assertEqual(self._publish(oc=_code(self.biz, code="NOEND", days=None)).data["reason"], "need_end")
        self.assertEqual(self._publish(oc=_code(self.biz, code="LONG", days=90)).data["reason"], "too_long")
        self.assertEqual(self._publish(oc=_code(self.biz, code="OFF", active=False)).data["reason"],
                         "code_inactive")
        self.assertEqual(self._publish(oc=_code(self.biz, code="OLD", days=-1)).data["reason"], "code_inactive")
        variant = _code(self.biz, code="RAHIM10-WA", parent=self.oc)
        self.assertEqual(self._publish(oc=variant).status_code, 404)

    def test_title_guards(self):
        self.assertEqual(self._publish(title="ab").data["reason"], "bad_title")
        self.assertEqual(self._publish(title="Call ০১৭১১-২২৩৩৪৪ now").data["reason"], "has_phone")
        self.assertEqual(self._publish(title="See www.example.com deals").data["reason"], "has_link")
        self.assertEqual(self._publish(title="অগ্রিম টাকা পাঠান, ছাড় পাবেন").data["reason"], "asks_advance")
        self.assertEqual(self._publish(division="mars").data["reason"], "bad_division")
        self.assertEqual(ShopOffer.objects.count(), 0)
        self.assertEqual(self._publish(title="No advance needed — 10% off").status_code, 201)

    def test_one_public_per_code_and_five_live_max(self):
        self.assertEqual(self._publish().status_code, 201)
        self.assertEqual(self._publish().data["reason"], "already_public")
        for i in range(4):
            self.assertEqual(self._publish(oc=_code(self.biz, code="EXTRA%d" % i)).status_code, 201)
        r = self._publish(oc=_code(self.biz, code="SIXTH"))
        self.assertEqual(r.status_code, 429)
        self.assertEqual(r.data["reason"], "too_many")

    def test_staff_cannot_publish(self):
        from core.logic import business_selling as selling
        staff = _user("Staff")
        with mock.patch("core.business_views.resolve_business",
                        return_value=(self.biz, selling.ROLE_STAFF)):
            r = _api(staff).post("%s/%d/public" % (O, self.oc.pk),
                                 {"title": "Ten percent off", "division": "dhaka"}, format="json")
        self.assertEqual(r.status_code, 403)
        self.assertEqual(ShopOffer.objects.count(), 0)

    # ------------------------------------------------------------ feed
    def test_expired_or_stopped_code_drops_out_at_read_time(self):
        self._publish()
        self.assertEqual(len(self.v.get(F).json()["offers"]), 1)
        OfferCode.objects.filter(pk=self.oc.pk).update(active=False)
        self.assertEqual(self.v.get(F).json()["offers"], [])
        OfferCode.objects.filter(pk=self.oc.pk).update(active=True,
                                                         expires_at=timezone.now() - timedelta(minutes=1))
        self.assertEqual(self.v.get(F).json()["offers"], [])

    def test_shop_losing_verification_drops_out(self):
        self._publish()
        MarketSeller.objects.filter(user=self.owner).update(status="suspended")
        self.assertEqual(self.v.get(F).json()["offers"], [])

    def test_viewer_division_first_and_category_filter(self):
        _, biz2 = _shop("Sylhet", area="Zindabazar")
        self._publish()
        oc2 = _code(biz2, code="SYL5")
        r = _api(biz2.user).post("%s/%d/public" % (O, oc2.pk),
                                 {"title": "Five percent off tea", "division": "sylhet", "category": "food"},
                                 format="json")
        self.assertEqual(r.status_code, 201, r.data)
        offers = self.v.get(F, {"division": "sylhet"}).json()["offers"]
        self.assertEqual([o["code"] for o in offers], ["SYL5", "RAHIM10"])
        offers = self.v.get(F, {"division": "dhaka"}).json()["offers"]
        self.assertEqual(offers[0]["code"], "RAHIM10")
        offers = self.v.get(F, {"category": "food"}).json()["offers"]
        self.assertEqual([o["code"] for o in offers], ["SYL5"])

    def test_paid_plan_follows_brand_offer_rule(self):
        self._publish()
        with mock.patch("core.sponsor_service.offers_visible_to", return_value=False), \
                mock.patch("core.sponsor_service.is_paid", return_value=True):
            j = self.v.get(F).json()
        self.assertEqual(j, {"offers": [], "reason": "premium_no_ads"})

    # ------------------------------------------------------------ stop / report
    def test_owner_stops_and_other_shop_cannot(self):
        so_id = self._publish().data["offer"]["id"]
        other, _ = _shop("Thief")
        self.assertEqual(_api(other).post("%s/public/%d/stop" % (O, so_id)).status_code, 404)
        r = self.c.post("%s/public/%d/stop" % (O, so_id))
        self.assertEqual(r.data["state"], "stopped")
        self.assertEqual(self.v.get(F).json()["offers"], [])
        mine = self.c.get(O + "/public").json()
        self.assertEqual(mine["offers"][0]["state"], "stopped")
        self.assertTrue(mine["verified"])

    def test_three_distinct_reports_hold_the_offer(self):
        so_id = self._publish().data["offer"]["id"]
        # the shop's own report and repeats never count
        self.assertFalse(self.c.post("%s/%d/report" % (F, so_id)).data["counted"])
        a, b, c = _api(_user("A")), _api(_user("B")), _api(_user("C"))
        self.assertTrue(a.post("%s/%d/report" % (F, so_id)).data["counted"])
        self.assertFalse(a.post("%s/%d/report" % (F, so_id)).data["counted"])
        b.post("%s/%d/report" % (F, so_id))
        self.assertEqual(len(self.v.get(F).json()["offers"]), 1)
        c.post("%s/%d/report" % (F, so_id))
        self.assertEqual(ShopOffer.objects.get(pk=so_id).state, "held")
        self.assertEqual(self.v.get(F).json()["offers"], [])
        mine = self.c.get(O + "/public", HTTP_ACCEPT_LANGUAGE="en").json()["offers"][0]
        self.assertEqual(mine["state"], "held")
        self.assertIn("under review", mine["state_text"])
        self.assertEqual(self.v.post("%s/%d/report" % (F, so_id)).status_code, 404)

    def test_service_clean_title_helper(self):
        self.assertEqual(SO.clean_title("  Ten   percent off  "), ("Ten percent off", None))
        self.assertEqual(SO.clean_title("Call 01711223344")[1], "has_phone")
