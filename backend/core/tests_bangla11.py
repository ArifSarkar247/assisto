"""rows-3-11 — Bangla wording of board row 11 (anti-theft & lost phone),
server side (the app strings: app/test/bangla_11_arb_test.dart).

Each test FAILED on the wording before the fix:
  * the lost phone's own alarm told the finder to press "Stop" while the
    Bangla button says "থামান"; its lock-screen title said "হারানো গেছে"
    (not Bangla grammar) instead of "হারিয়ে গেছে";
  * the "probably a false alarm" follow-up was titled with the English loan
    word "আপডেট";
  * the Bangla evidence PDF printed "owned · armed True · lost mode False",
    raw event ids (sim_change, failed_unlock) and "লোকেশন ট্রেইল".
Made-up people only.
"""
import re
from unittest import mock

from django.utils import timezone

from core.logic import antitheft as at
from core.models import CapturedEvent
from core.tests_b6_antitheft import _Base
from core.views_at_remote import phone_texts


class PhoneScreenTextTests(_Base):
    def test_alarm_tells_the_finder_the_real_button_name(self):
        t = phone_texts("alarm", "bn", "", "01700000000")
        self.assertIn("“থামান”", t["body"])
        self.assertEqual(t["stop"], "থামান")
        self.assertNotRegex(t["body"], r"[A-Za-z]{2,}")
        self.assertEqual(phone_texts("alarm", "en", "", "")["stop"], "Stop")

    def test_lock_screen_title_is_bangla_grammar(self):
        t = phone_texts("lock", "bn", "", "")
        self.assertEqual(t["title"], "এই ফোনটি হারিয়ে গেছে")
        self.assertEqual(phone_texts("lock", "en", "", "")["title"], "This phone is lost")

    def test_false_alarm_followup_title(self):
        te, be, tb, bb = at.alert_text("snatch_cleared", "রাহিম", timezone.now(), {},
                                       None, None, None, False, timezone.now())
        self.assertEqual(tb, "রাহিম-এর ফোনের নতুন খবর")
        self.assertNotIn("আপডেট", tb)
        self.assertEqual(te, "Update about রাহিম's phone")


class EvidencePdfBanglaTests(_Base):
    def test_bangla_pack_has_no_raw_english_status_or_event_ids(self):
        CapturedEvent.objects.create(phone=self.phone, kind="sim_change",
                                     data={"operator": "GP"})
        CapturedEvent.objects.create(phone=self.phone, kind="failed_unlock",
                                     data={"count": 3})
        seen = {}

        def fake_report(title, lines, sections, lang="bn", note=""):
            seen["sections"] = sections
            return b"%PDF-1.4 made-up"

        with mock.patch("core.pdf_bn.report", side_effect=fake_report):
            r = self.client.get("/api/v1/recovery/evidence.pdf",
                                HTTP_ACCEPT_LANGUAGE="bn")
        self.assertEqual(r.status_code, 200)
        heads = [h for h, _ in seen["sections"]]
        self.assertIn("সাম্প্রতিক অবস্থানের পথ", heads)
        flat = repr(seen["sections"])
        for raw in ("armed", "lost mode", "owned", "sim_change", "failed_unlock",
                    "লোকেশন"):
            self.assertNotIn(raw, flat)
        status = [x for x in seen["sections"][0][1] if x[1] == "অবস্থা"][0][2]
        self.assertRegex(status, r"^নিজের ফোন · সুরক্ষা (চালু|বন্ধ) · হারানো মোড বন্ধ$")
        self.assertTrue(re.search("সিম বদলেছে", flat))
        self.assertTrue(re.search("ভুল আনলক চেষ্টা", flat))
