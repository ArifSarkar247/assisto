"""sales-setup (REMAINING_WORK new-2, mockup 81) — the 5-minute AI sales shop
setup interview + the shop address field.

Switch off -> 404; owner only; delivery parsing (Bangla/English digits and
labels, bare numbers, free-over, typo guard); "later" keeps a delivery charge
NOT SET (the AI facts say "the shop will confirm", never ৳0); preview saves
nothing; save fills OwnerPolicy and moves to the next question; skipped
questions come back at the end; the address and the owner's hours line reach
the AI facts (policies_for); the policies API carries shop_address."""
from decimal import Decimal
from types import SimpleNamespace

from django.test import TestCase
from rest_framework.test import APIClient

from core import bizai_setup as ST
from core import bizagent_service as BS
from core import feature_flags as FF
from core.logic import business_ai as bai
from core.models import BusinessProfile, FeatureFlag, OwnerPolicy, User

S = "/api/v1/bizai/setup"

_n = [0]


def _user(name):
    _n[0] += 1
    return User.objects.create_user(name=name, phone="0171%07d" % (6600000 + _n[0]),
                                    password="pw123456")


def _flag(key, on=True):
    FF.ensure_seeded()
    FeatureFlag.objects.filter(key=key).update(enabled_all=on, enabled_play=on)
    FF.invalidate()


def _agent(**kw):
    d = dict(cod_enabled=False, payment_link_enabled=False, hours={})
    d.update(kw)
    return SimpleNamespace(**d)


class ParseTests(TestCase):
    def test_delivery_labels_digits_and_free_over(self):
        v, err = ST.parse("delivery", "ঢাকায় ৭০ টাকা, ঢাকার বাইরে ১৩০, ৩০০০-এর বেশি হলে ফ্রি")
        self.assertIsNone(err)
        self.assertEqual((v["inside"], v["outside"], v["free_over"]),
                         (Decimal("70"), Decimal("130"), Decimal("3000")))
        v, _ = ST.parse("delivery", "inside 60 outside 120")
        self.assertEqual((v["inside"], v["outside"]), (Decimal("60"), Decimal("120")))
        v, _ = ST.parse("delivery", "60 inside, 120 outside")
        self.assertEqual((v["inside"], v["outside"]), (Decimal("60"), Decimal("120")))
        v, _ = ST.parse("delivery", "৬০ আর ১২০")
        self.assertEqual((v["inside"], v["outside"]), (Decimal("60"), Decimal("120")))
        v, _ = ST.parse("delivery", "100")
        self.assertEqual((v["inside"], v["outside"]), (Decimal("100"), Decimal("100")))

    def test_delivery_refusals(self):
        self.assertEqual(ST.parse("delivery", "no idea at all")[1], "no_amount")
        self.assertEqual(ST.parse("delivery", "৫০০০")[1], "bad_amount")
        self.assertEqual(ST.parse("delivery", "   ")[1], "empty")
        self.assertEqual(ST.parse("nope", "x")[1], "unknown_key")

    def test_later_and_text_answers(self):
        for w in ("পরে", "later", "জানি না", "Skip."):
            self.assertEqual(ST.parse("delivery", w), ({"skip": True}, None), w)
        self.assertEqual(ST.parse("address", "শুধু অনলাইন")[0], {"address": "online_only"})
        self.assertEqual(ST.parse("address", "abc")[1], "too_short")
        self.assertEqual(ST.parse("payment", "COD")[0], {"payment": "COD"})
        self.assertEqual(ST.parse("returns", "x" * 301)[1], "too_long")

    def test_preview_never_says_zero_for_a_skipped_delivery(self):
        line = ST.preview_text("delivery", {"skip": True}, "en")
        self.assertIn("the shop will confirm", line)
        self.assertNotIn("৳0", line)
        line = ST.preview_text("delivery", {"inside": Decimal("60"), "outside": None, "free_over": None}, "bn")
        self.assertIn("৳৬০", line)
        self.assertIn("দোকান জানাবে", line)


class InterviewApiTests(TestCase):
    def setUp(self):
        _flag("sales_setup_interview")
        self.owner = _user("Rahim")
        self.biz = BusinessProfile.objects.create(user=self.owner, shop_name="Rahim Store")
        self.c = APIClient()
        self.c.force_authenticate(self.owner)

    def tearDown(self):
        FF.invalidate()

    def test_switch_off_is_404(self):
        _flag("sales_setup_interview", on=False)
        self.assertEqual(self.c.get(S).status_code, 404)
        self.assertEqual(self.c.post(S + "/save", {"key": "address", "text": "Mirpur 10, Dhaka"},
                                     format="json").status_code, 404)

    def test_staff_cannot_change_policies(self):
        from unittest import mock
        from core.logic import business_selling as selling
        with mock.patch("core.business_views.resolve_business", return_value=(self.biz, selling.ROLE_STAFF)):
            r = self.c.post(S + "/save", {"key": "address", "text": "House 12, Road 3, Mirpur 10"}, format="json")
        self.assertEqual(r.status_code, 403)
        self.assertFalse(OwnerPolicy.objects.exists())

    def test_full_interview_in_order(self):
        st = self.c.get(S, HTTP_ACCEPT_LANGUAGE="en").json()
        self.assertEqual((st["next"], st["done"], st["total"]), ("delivery", 0, 5))
        self.assertIn("never ৳0", st["question"])
        # preview saves nothing
        r = self.c.post(S + "/preview", {"key": "delivery", "text": "ভেতরে ৬০, বাইরে ১২০"}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertIn("৳৬০", r.data["preview"])
        self.assertFalse(OwnerPolicy.objects.exists())
        answers = [("delivery", "ভেতরে ৬০, বাইরে ১২০"), ("address", "বাড়ি ১২, রোড ৩, মিরপুর ১০"),
                   ("hours", "সকাল ১০টা – রাত ৯টা, শুক্রবার বন্ধ"), ("payment", "ক্যাশ অন ডেলিভারি, বিকাশ"),
                   ("returns", "৩ দিনের মধ্যে ট্যাগসহ বদল")]
        for i, (k, text) in enumerate(answers):
            r = self.c.post(S + "/save", {"key": k, "text": text}, format="json")
            self.assertEqual(r.status_code, 200, r.data)
            self.assertEqual(r.data["state"]["done"], i + 1)
        self.assertTrue(r.data["state"]["complete"])
        pol = OwnerPolicy.objects.get(business=self.biz)
        self.assertEqual((pol.delivery_inside, pol.delivery_outside), (Decimal("60"), Decimal("120")))
        self.assertEqual(pol.shop_address, "বাড়ি ১২, রোড ৩, মিরপুর ১০")
        self.assertTrue(pol.hours.startswith("সকাল"))
        # the AI facts now carry the owner's own words
        pols = BS.policies_for(self.biz, _agent())
        self.assertEqual(pols["address"], "বাড়ি ১২, রোড ৩, মিরপুর ১০")
        self.assertTrue(pols["hours"].startswith("সকাল"))
        self.assertIn("বিকাশ", pols["payment"])

    def test_skip_keeps_delivery_unset_and_comes_back_last(self):
        r = self.c.post(S + "/save", {"key": "delivery", "text": "পরে"}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["state"]["next"], "address")
        self.assertEqual(r.data["state"]["skipped"], ["delivery"])
        pol = OwnerPolicy.objects.get(business=self.biz)
        self.assertEqual(pol.delivery_inside, 0)
        facts = bai.build_context(catalog=[], delivery=BS.delivery_for(self.biz), lang="en")["facts"]
        self.assertIn("the shop will confirm", facts)
        self.assertNotIn("৳0", facts)
        for k, text in (("address", "Online only"), ("hours", "10 am - 9 pm"), ("payment", "COD"),
                        ("returns", "Exchange in 3 days")):
            st = self.c.post(S + "/save", {"key": k, "text": text}, format="json").data["state"]
        self.assertEqual(st["next"], "delivery")     # the skipped one comes back
        self.assertFalse(st["complete"])
        st = self.c.post(S + "/save", {"key": "delivery", "text": "inside 50, outside 100"},
                         format="json").data["state"]
        self.assertTrue(st["complete"])
        self.assertEqual(st["skipped"], [])

    def test_bad_answer_is_400_and_saves_nothing(self):
        r = self.c.post(S + "/save", {"key": "delivery", "text": "৯৯৯৯"}, format="json",
                        HTTP_ACCEPT_LANGUAGE="en")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.data["reason"], "bad_amount")
        self.assertFalse(OwnerPolicy.objects.exists())


class AddressFieldTests(TestCase):
    def setUp(self):
        self.owner = _user("Karim")
        self.biz = BusinessProfile.objects.create(user=self.owner, shop_name="Karim Store")
        self.c = APIClient()
        self.c.force_authenticate(self.owner)

    def test_policies_api_carries_shop_address(self):
        self.assertEqual(self.c.get("/api/v1/business/policies").json()["shop_address"], "")
        r = self.c.post("/api/v1/business/policies", {"shop_address": "  House 5,   Dhanmondi 27  "},
                        format="json")
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.data["shop_address"], "House 5, Dhanmondi 27")

    def test_unset_address_adds_nothing_and_agent_hours_win(self):
        OwnerPolicy.objects.create(user=self.owner, business=self.biz, hours="9-5 every day")
        pols = BS.policies_for(self.biz, _agent(hours={"start": "10:00", "end": "20:00"}))
        self.assertNotIn("address", pols)
        self.assertEqual(pols["hours"], "10:00–20:00")


class SwitchOffKeepsTodayTests(TestCase):
    """Lead 26 Dec: with sales_setup_interview OFF the AI facts are exactly
    what main produces (no address, no fallback hours line) and the reply
    path does no extra query."""

    def setUp(self):
        _flag("sales_setup_interview", on=False)
        self.owner = _user("Off")
        self.biz = BusinessProfile.objects.create(user=self.owner, shop_name="Off Store")
        OwnerPolicy.objects.create(user=self.owner, business=self.biz, returns="3 days exchange",
                                   payment_note="COD", hours="10-9 daily",
                                   shop_address="House 1, Mirpur 10")
        self.plain = _user("Plain")
        self.biz2 = BusinessProfile.objects.create(user=self.plain, shop_name="Plain Store")
        OwnerPolicy.objects.create(user=self.plain, business=self.biz2, returns="3 days exchange",
                                   payment_note="COD")

    def tearDown(self):
        FF.invalidate()

    def test_facts_byte_identical_to_main(self):
        pols = BS.policies_for(self.biz, _agent())
        # main: returns + payment only (hours come only from the agent's structured hours)
        self.assertEqual(pols, {"returns": "3 days exchange", "payment": "COD"})
        main_facts = bai.build_context(catalog=[], policies={"returns": "3 days exchange", "payment": "COD"},
                                       lang="bn")["facts"]
        self.assertEqual(bai.build_context(catalog=[], policies=pols, lang="bn")["facts"], main_facts)
        pols = BS.policies_for(self.biz, _agent(hours={"start": "10:00", "end": "20:00"}))
        self.assertEqual(pols, {"returns": "3 days exchange", "payment": "COD", "hours": "10:00–20:00"})

    def test_no_extra_query_with_switch_off(self):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext
        FF.rows()   # warm the per-process switch cache, as on a live worker
        with CaptureQueriesContext(connection) as plain:
            BS.policies_for(self.biz2, _agent())
        with CaptureQueriesContext(connection) as filled:
            BS.policies_for(self.biz, _agent())
        self.assertEqual(len(filled), len(plain))

    def test_allow_listed_owner_gets_the_extras(self):
        FeatureFlag.objects.filter(key="sales_setup_interview").update(allow_user_ids=[self.owner.id])
        FF.invalidate()
        pols = BS.policies_for(self.biz, _agent())
        self.assertEqual(pols["address"], "House 1, Mirpur 10")
        self.assertEqual(pols["hours"], "10-9 daily")
        self.assertNotIn("address", BS.policies_for(self.biz2, _agent()))


class UnsavedPolicyGuardTests(TestCase):
    """Owner condition (inbox 031, mockup 81): the AI never quotes a delivery
    charge, shop address or return rule the owner has not saved."""

    def setUp(self):
        _flag("sales_setup_interview")
        self.owner = _user("Guard")
        self.biz = BusinessProfile.objects.create(user=self.owner, shop_name="Guard Store")

    def tearDown(self):
        FF.invalidate()

    def test_unsaved_address_or_return_rule_gets_the_honest_line(self):
        f, line = ST.unsaved_question(self.biz, "আপনাদের দোকান কোথায়?", "bn")
        self.assertEqual(f, "address")
        self.assertIn("দোকানের একজন আপনাকে জানাবেন", line)
        f, line = ST.unsaved_question(self.biz, "Can I return it if it doesn't fit?", "en")
        self.assertEqual(f, "returns")
        self.assertIn("someone from the shop will tell you", line)
        # a customer giving THEIR address is not a question about the shop
        self.assertIsNone(ST.unsaved_question(self.biz, "আমার ঠিকানা: বাড়ি ১২, রোড ৩, মিরপুর", "bn"))

    def test_saved_fields_go_to_the_ai_facts_instead(self):
        OwnerPolicy.objects.create(user=self.owner, business=self.biz, shop_address="House 1, Mirpur 10",
                                   returns="Exchange within 3 days with the tag")
        self.assertIsNone(ST.unsaved_question(self.biz, "where is your shop?", "en"))
        self.assertIsNone(ST.unsaved_question(self.biz, "return policy?", "en"))
        pols = BS.policies_for(self.biz, _agent())
        self.assertEqual(pols["address"], "House 1, Mirpur 10")
        self.assertEqual(pols["returns"], "Exchange within 3 days with the tag")
        self.assertEqual(ST.unsaved_claims(self.biz, "You can exchange within 3 days."), [])

    def test_model_draft_inventing_a_return_period_or_address_is_held(self):
        probs = ST.unsaved_claims(self.biz, "Sure, you can return it within 7 days.")
        self.assertEqual(probs, [{"type": "unsaved_policy", "value": "returns"}])
        probs = ST.unsaved_claims(self.biz, "Our shop is at House 5, Road 2, Dhanmondi.")
        self.assertIn({"type": "unsaved_policy", "value": "address"}, probs)
        self.assertEqual(ST.unsaved_claims(self.biz, "The shawl is ৳700 and in stock."), [])

    def test_unsaved_delivery_never_quoted_as_zero(self):
        facts = bai.build_context(catalog=[], delivery=BS.delivery_for(self.biz) or {"inside_dhaka": ""},
                                  lang="en")["facts"]
        self.assertNotIn("৳0", facts)
        from core.logic import bizagent as BZ
        self.assertIn("never say delivery is free or ৳0", BZ.llm_task({"facts": facts}, "en"))

    def test_switch_off_no_guard_no_query(self):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext
        _flag("sales_setup_interview", on=False)
        FF.rows()
        with CaptureQueriesContext(connection) as q:
            self.assertIsNone(ST.unsaved_question(self.biz, "where is your shop?", "en"))
            self.assertEqual(ST.unsaved_claims(self.biz, "return it within 7 days"), [])
        self.assertEqual(len(q), 0)

    def test_guard_runs_before_any_model_call(self):
        import inspect
        src = inspect.getsource(BS._compose)
        self.assertLess(src.index("unsaved_question("), src.index("_llm_draft("))
        self.assertIn("unsaved_claims(business, reply)", src)
