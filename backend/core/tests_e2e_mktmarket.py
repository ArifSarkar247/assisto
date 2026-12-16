"""e2e-23-24 — the bugs the emulator proof of board rows 23 (marketing engine
"প্রচার") and 24 (Assisto Market) found. Each test failed before its fix.

  MONEY    AI polish that is refused (changed number / invented offer), cut or
           empty is NEVER paid for: the credits come back (same lots).
  HONESTY  the AI may not ADD an offer (ছাড়, ফ্রি ডেলিভারি, উপহার…) the owner
           never wrote — even without a number.
  MONEY    group-buy: the ranking shows (and ranks by) the unit price the deal
           will REALLY use once the pool reaches the seller's bulk tier.
  PRIVACY  a group-buy joiner's phone is never copied to the seller's order
           (only the poster accepted).
  ORDERS   the seller's Business order follows the COD deal (delivered /
           cancelled after the seller confirmed it).
  SAFETY   a stranger cannot report (and so auto-hide) a need they cannot see.
"""
from decimal import Decimal
from unittest import mock

from django.test import SimpleTestCase, TestCase

from core import ai
from core import credits as CR
from core import market as MK
from core.logic import mktengine as M
from core.models import MarketDeal, Order, Product, User
from core import tests_amarket as TA
from core import tests_mktengine as TM
from core import tests_retention as TR

api, mk = TA.api, TA.mk


def _fake_generate(text, cut=False):
    """ai.generate as the router does it: charge FIRST, then answer."""
    def g(task, data="", **kw):
        from core import billing
        res = billing.charge(kw["user"], "ai_msg_cheap", qty=1, note="test")
        meta = kw.get("out_meta")
        if isinstance(meta, dict):
            meta.update(charged=res["charged"], spend_ref=res.get("spend_ref", ""), truncated=cut)
        return text, 0.001
    return g


class OfferGuardTests(SimpleTestCase):
    def test_added_offer_words_caught_in_both_scripts(self):
        base = "মিনিকেট চাল ৫ কেজি — ৳৩৫০"
        self.assertEqual(M.offers_added(base, base + " আজই কিনুন"), [])
        self.assertEqual(M.offers_added(base, base + ", সাথে ফ্রি ডেলিভারি!"), ["free"])
        self.assertEqual(M.offers_added(base, base + " — বিশেষ ছাড় চলছে"), ["discount"])
        self.assertEqual(M.offers_added(base, base + " + ছোট উপহার"), ["gift"])
        self.assertEqual(M.offers_added("Rice ৳350", "Rice ৳350, free delivery today"), ["free"])
        self.assertEqual(M.offers_added("Rice ৳350", "Rice ৳350 — feel free to ask"), [])
        # the owner's own offer may stay
        self.assertEqual(M.offers_added("ফ্রি ডেলিভারি, ৳৩৫০", "এখন ফ্রি ডেলিভারি — ৳৩৫০"), [])


class PolishMoneyTests(TR._Base):
    """The mktengine API fixtures (owner on the Business plan)."""

    def setUp(self):
        super().setUp()
        TM._mkt_on()
        Product.objects.create(user=self.owner, business=self.biz, name="মিনিকেট চাল ৫ কেজি",
                               price=Decimal("350"), stock=20)
        r = self.oc.put("/api/v1/mkt/profile", {"answers": TM.ANSWERS}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        CR.grant(self.owner, CR.FREE, 10, note="test")
        self.owner.refresh_from_db()
        self.oc.post("/api/v1/mkt/generate")
        self.body = "মিনিকেট চাল ৫ কেজি এখন ৳৩৫০ — মিরপুর ১০-এ আমাদের দোকানে।"
        r = self.oc.patch("/api/v1/mkt/items/post1", {"body": self.body}, format="json")
        self.assertEqual(r.status_code, 200, r.content)

    def bal(self):
        return User.objects.get(pk=self.owner.pk).ai_credits

    def polish(self, text, cut=False):
        with mock.patch.object(ai, "generate", side_effect=_fake_generate(text, cut)):
            return self.oc.post("/api/v1/mkt/items/post1/polish", HTTP_ACCEPT_LANGUAGE="bn")

    def body_now(self):
        r = self.oc.get("/api/v1/mkt")
        return next(i for i in r.data["plan"]["items"] if i["id"] == "post1")["body"]

    def test_changed_number_is_refunded(self):
        before = self.bal()
        r = self.polish("মিনিকেট চাল ৫ কেজি এখন ৳৩০০ — মিরপুর ১০-এ।")
        self.assertEqual(r.data["error"], "ai_changed_numbers")
        self.assertIn("ক্রেডিট কাটা হয়নি", r.data["detail"])
        self.assertEqual(self.bal(), before)
        self.assertEqual(self.body_now(), self.body)

    def test_invented_offer_is_refused_and_refunded(self):
        before = self.bal()
        r = self.polish("মিনিকেট চাল ৫ কেজি এখন ৳৩৫০ — মিরপুর ১০-এ, সাথে ফ্রি ডেলিভারি!")
        self.assertEqual((r.status_code, r.data["error"]), (400, "ai_added_offer"))
        self.assertEqual(self.bal(), before)
        self.assertEqual(self.body_now(), self.body)

    def test_cut_reply_not_used_and_refunded(self):
        before = self.bal()
        r = self.polish("মিনিকেট চাল ৫ কেজি এখন ৳৩৫০ — মির", cut=True)
        self.assertEqual(r.data["error"], "ai_cut")
        self.assertEqual(self.bal(), before)
        self.assertEqual(self.body_now(), self.body)

    def test_good_rewrite_charged_once(self):
        before = self.bal()
        good = "মিরপুর ১০-এর চেনা দোকানে মিনিকেট চাল ৫ কেজি — দাম ৳৩৫০।"
        r = self.polish(good)
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(self.bal(), before - 1)
        self.assertEqual(self.body_now(), good)


class MarketFixTests(TestCase):
    setUp = TA.MarketApiTests.setUp
    approve = TA.MarketApiTests.approve
    post_need = TA.MarketApiTests.post_need

    def _group_with_bulk(self):
        self.approve(self.s1)
        nid = self.post_need(quantity=4, unit="piece", group_open=True, budget_max=None)
        r = api(self.s1).post("/api/v1/market/needs/%d/bid" % nid,
                              {"unit_price": 100, "delivery_hours": 24,
                               "bulk_unit_price": 80, "bulk_min_qty": 10}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        return nid, r.json()["bid"]["id"]

    def test_ranking_shows_the_bulk_price_once_the_pool_reaches_it(self):
        nid, bid_id = self._group_with_bulk()
        b = api(self.buyer).get("/api/v1/market/needs/%d" % nid).json()["need"]["ranking"]["bids"][0]
        self.assertEqual((b["unit_price"], b["total"], b["bulk_needed"]), (10000, 40000, 6))
        self.assertFalse(b["bulk_unlocked"])
        r = api(self.joiner).post("/api/v1/market/needs/%d/join" % nid, {"quantity": 6}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        b = api(self.buyer).get("/api/v1/market/needs/%d" % nid).json()["need"]["ranking"]["bids"][0]
        self.assertTrue(b["bulk_unlocked"])
        self.assertEqual((b["unit_price"], b["single_price"], b["total"]), (8000, 10000, 80000))
        r = api(self.buyer).post("/api/v1/market/needs/%d/accept" % nid, {"bid_id": bid_id},
                                 format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()["deals"][0]["unit_price"], 8000)     # what was shown

    def test_joiner_phone_not_given_to_seller(self):
        nid, bid_id = self._group_with_bulk()
        api(self.joiner).post("/api/v1/market/needs/%d/join" % nid, {"quantity": 2}, format="json")
        api(self.buyer).post("/api/v1/market/needs/%d/accept" % nid, {"bid_id": bid_id}, format="json")
        orders = {o.customer_name: o.customer_phone for o in Order.objects.filter(user=self.s1)}
        self.assertEqual(orders["Buyer"], self.buyer.phone)     # the poster accepted
        self.assertEqual(orders["Joiner"], "")                  # never accepted anything

    def test_order_follows_the_deal(self):
        self.approve(self.s1)
        nid = self.post_need()
        b = api(self.s1).post("/api/v1/market/needs/%d/bid" % nid,
                              {"unit_price": 60, "delivery_hours": 24}, format="json").json()["bid"]
        api(self.buyer).post("/api/v1/market/needs/%d/accept" % nid, {"bid_id": b["id"]}, format="json")
        d = MarketDeal.objects.get(need_id=nid)
        r = api(self.s1).post("/api/v1/market/deals/%d/act" % d.pk, {"action": "delivered"},
                              format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(Order.objects.get(pk=d.order_id).status, "delivered")
        # a second deal: the seller confirmed the order, then the buyer cancels
        nid2 = self.post_need(title="সয়াবিন তেল")
        b2 = api(self.s1).post("/api/v1/market/needs/%d/bid" % nid2,
                               {"unit_price": 180, "delivery_hours": 24}, format="json").json()["bid"]
        api(self.buyer).post("/api/v1/market/needs/%d/accept" % nid2, {"bid_id": b2["id"]}, format="json")
        d2 = MarketDeal.objects.get(need_id=nid2)
        Order.objects.filter(pk=d2.order_id).update(status="confirmed")
        api(self.buyer).post("/api/v1/market/deals/%d/act" % d2.pk, {"action": "cancel"}, format="json")
        self.assertEqual(Order.objects.get(pk=d2.order_id).status, "cancelled")

    def test_stranger_cannot_report_a_need_they_cannot_see(self):
        nid = self.post_need()                       # not a group-buy
        stranger = mk("Stranger")
        r = api(stranger).post("/api/v1/market/report", {"kind": "need", "id": nid,
                                                          "category": "spam"}, format="json")
        self.assertEqual(r.status_code, 404)
        self.approve(self.s1)                        # an approved grocery seller sees it
        r = api(self.s1).post("/api/v1/market/report", {"kind": "need", "id": nid,
                                                         "category": "spam"}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
