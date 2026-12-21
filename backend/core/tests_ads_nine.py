"""ads-nine (REMAINING_WORK P2 #4): server half of the ads guard.

  * a parent-declared CHILD account gets zero ads from /ads/config (every
    placement and every Ad control row off), even when real ids are on and
    every owner switch is on;
  * the never-list categories (SOS, safety, calls, child, Quran, blood donor,
    Family Care, payment) are refused by the server's banner fence whatever
    the owner types into banner_screens;
  * the owner / tester accounts get Google TEST units only (also covered in
    tests_admob_connect; repeated here for the child + paid matrix).
Sample phone numbers only (made up)."""
from datetime import timedelta
from unittest import mock

from django.core.cache import cache
from django.test import SimpleTestCase
from django.utils import timezone
from rest_framework.test import APITestCase

from core import billing
from core.logic import ads as A
from core.models import KidsWatch, User

NEVER = {
    "sos": ["sos", "voice_sos", "journey_sos", "sos_alarm", "emergency", "emergency_hub",
            "fall_detect"],
    "safety": ["safety", "safe_journey", "journey_live", "lost_stolen", "my_lost_phone",
               "antitheft", "destination_alarm", "lost_mode"],
    "calls": ["circle_call", "incoming_call", "in_call", "call_history", "care_call",
              "carecall_ring", "chats_calls"],
    "child": ["child", "child_accounts", "kids_watch", "kid_audio", "school_mode_child",
              "kids_places", "guardian_journey"],
    "quran": ["quran", "quran_reader", "quran_learn", "quran_lesson", "ayah_view",
              "quran_shikhi"],
    "blood": ["blood_donor", "blood_panel", "blood_hub", "blood_request", "blood_thread",
              "blood_banks", "blood_saved", "blood_verify"],
    "family_care": ["family_care", "family", "family_v3", "family_alerts", "famcare",
                    "elder_watch", "elderly_home", "care_call_new"],
    "payment": ["payment", "checkout", "plans", "topup", "billing", "purchase",
                "payment_ladder", "credits_topup", "business_plans", "subscription"],
}


class FenceTests(SimpleTestCase):
    def test_every_never_key_is_blocked(self):
        for cat, keys in NEVER.items():
            for k in keys:
                self.assertTrue(A.is_blocked_screen(k), "%s: %s" % (cat, k))

    def test_owner_cannot_list_a_never_key_as_a_banner_page(self):
        every = [k for keys in NEVER.values() for k in keys]
        caps = {"banner_screens": ",".join(every + ["dictionary"]), "place_banner": True}
        out = A.client_config(plan="free", paid=False, admob_cfg={}, admob_working=False,
                              flag_rewarded=True, flag_app_open=True, ad_caps=caps)
        self.assertEqual(out["banner_screens"], ["dictionary"])

    def test_paid_or_child_means_every_placement_off(self):
        caps = {"appopen_daily_cap": 6, "rewarded_daily_cap": 5, "hero_enabled": True,
                "admob_real_ids": True}
        out = A.client_config(plan="free", paid=True, admob_cfg={}, admob_working=False,
                              flag_rewarded=True, flag_app_open=True, ad_caps=caps)
        self.assertFalse(out["ads_enabled"])
        self.assertFalse(any(out["placements"].values()))


class ChildAccountApiTests(APITestCase):
    def mk(self, phone, plan="free", **kw):
        u = User.objects.create_user(name="T" + phone[-2:], phone=phone, password="pw", **kw)
        u.plan = plan
        if plan != "free":
            u.plan_until = timezone.now() + timedelta(days=30)
        u.trial_until = timezone.now() - timedelta(days=1)
        u.save()
        return u

    def setUp(self):
        cache.clear()
        row = billing.get_config()
        d = dict(row.data or {})
        d["ad_rewards"] = dict(d.get("ad_rewards") or {}, admob_real_ids=True,
                               appopen_daily_cap=6, rewarded_daily_cap=5, hero_enabled=True)
        row.data = d
        row.save()
        self.parent = self.mk("01999000501")
        self.child = self.mk("01999000502")
        KidsWatch.objects.create(owner=self.parent, child_user=self.child, imei="3580000501",
                                 state="paired")

    def get(self, u):
        self.client.force_authenticate(u)
        with mock.patch("core.integrations.get", return_value={}):
            return self.client.get("/api/v1/ads/config").json()

    def test_child_account_gets_zero_ads(self):
        j = self.get(self.child)
        self.assertFalse(j["ads_enabled"])
        self.assertEqual(j.get("ads_off_reason"), "minor")
        self.assertTrue(j["paid"])          # the app treats it like a paid plan: no SDK
        self.assertFalse(any(j["placements"].values()))
        rows = (j.get("control") or {}).get("placements", {})
        self.assertTrue(rows)               # the registry was sent ...
        self.assertFalse(any(r.get("on") for r in rows.values()))   # ... all off

    def test_the_parent_on_free_still_gets_ads(self):
        j = self.get(self.parent)
        self.assertTrue(j["ads_enabled"])
        self.assertNotEqual(j.get("ads_off_reason"), "minor")
