"""e2e-28-29: CV builder (row 28) + mock interview (row 29) — the bugs the
emulator proof found, each pinned by a test through the REAL AI router
(only the provider call is faked; credits are really charged / refunded).

  * the server's CV (PDF, print page, ATS, AI polish) is the SAME row the app
    edits (the app shows the newest row; the server read the oldest)
  * AI polish: an unreadable / cut reply is refunded (was charged for
    nothing); a reply that adds a degree or a number the user never wrote is
    refused and refunded (the prompt alone was the only guard)
  * mock interview: a cut AI reply is not charged and never ends mid-word;
    the Bangla filler count no longer counts "তো" inside "মতো" / "যেতো"
  * Job Hunter tailoring reads the user's own CV
"""
import json
from unittest import mock

from django.test import TestCase
from rest_framework.test import APIClient

from core import career_service as S
from core import credits as CR
from core import feature_flags as FF
from core.logic import career_content as CC
from core.models import FeatureFlag, PaCollectionItem, User

V = "/api/v1"

CV_BN = {"name": "রহিম উদ্দিন", "headline": "জুনিয়র হিসাবরক্ষক", "phone": "০১৭১১০০০০০০",
         "email": "rahim@example.com", "location": "ঢাকা",
         "summary": "ব্যবসায় শিক্ষায় স্নাতক, দুই বছর হিসাবের কাজ করেছি।",
         "education": [{"degree": "বিবিএ (হিসাববিজ্ঞান)", "institution": "ঢাকা কলেজ", "year": "২০২২"}],
         "experience": [{"title": "হিসাব সহকারী", "org": "এবিসি ট্রেডার্স",
                         "dates": "জানুয়ারি ২০২২ – ডিসেম্বর ২০২৪",
                         "bullets": ["মাসে ৩০০টি ভাউচার মিলিয়েছি", "ভ্যাট রিটার্ন তৈরি করেছি"]}],
         "skills": ["Tally", "Excel", "ভ্যাট"]}


def _router(seam):
    return [mock.patch("core.ai._providers", return_value=[("anthropic", "test-key")]),
            mock.patch("core.ai.key_present", return_value=True),
            mock.patch("core.ai._call_anthropic", side_effect=seam)]


class _P:
    def __init__(self, seam):
        self.patches = _router(seam)

    def __enter__(self):
        for p in self.patches:
            p.start()

    def __exit__(self, *a):
        for p in self.patches:
            p.stop()


def _seam(text, truncated=False):
    def f(key, model, system, prompt, max_tokens, history=None):
        return text, 100, 60, {"model": model, "truncated": truncated}
    return f


class Base(TestCase):
    phone = "01710002801"

    def setUp(self):
        FF.ensure_seeded()
        FeatureFlag.objects.filter(key=S.FLAG).update(enabled_all=True, enabled_play=True)
        FF.invalidate()
        self.u = User.objects.create_user(name="Rahim", phone=self.phone, password="pw12345!")
        CR.grant(self.u, CR.FREE, 20, note="test")
        self.c = APIClient()
        self.c.force_authenticate(self.u)

    def tearDown(self):
        FF.invalidate()

    def bal(self):
        self.u.refresh_from_db()
        return int(self.u.ai_credits or 0)


class CvRowTests(Base):
    def test_server_reads_the_row_the_app_edits(self):
        # two rows (a create whose answer was lost, then a second create):
        # the app lists newest-first and edits rows.first -> the server must
        # print / check / polish that same row, not the stale first one
        PaCollectionItem.objects.create(user=self.u, collection="cv", data={"name": "Old name"})
        new = PaCollectionItem.objects.create(user=self.u, collection="cv", data={"name": "New name"})
        app_first = self.c.get(V + "/cv/").json()[0]
        self.assertEqual(app_first["id"], new.id)
        self.assertEqual(S.cv_row(self.u)["name"], "New name")


class PolishTests(Base):
    phone = "01710002802"

    def setUp(self):
        super().setUp()
        self.c.post(V + "/cv/", CV_BN, format="json")

    def polish(self):
        return self.c.post(V + "/career/cv/polish", {"lang": "bn"}, format="json").json()

    def test_good_polish_is_charged_and_keeps_facts(self):
        out = json.dumps({"summary": "জুনিয়র হিসাবরক্ষক; হিসাব সহকারী হিসেবে কাজ করেছি।",
                          "experience": [{"bullets": ["প্রতি মাসে ৩০০টি ভাউচার মিলিয়েছি",
                                                      "ভ্যাট রিটার্ন সময়মতো তৈরি করেছি"]}]},
                         ensure_ascii=False)
        before = self.bal()
        with _P(_seam(out)):
            d = self.polish()
        self.assertTrue(d["ai_used"], d)
        self.assertEqual(d["charged"], 1)
        self.assertEqual(self.bal(), before - 1)

    def test_unreadable_reply_is_refunded(self):
        before = self.bal()
        with _P(_seam("ঠিক আছে")):
            d = self.polish()
        self.assertFalse(d["ai_used"])
        self.assertEqual(self.bal(), before, "an unreadable AI reply was charged")
        self.assertIn("ক্রেডিট কাটা হয়নি", d["message"])

    def test_cut_reply_is_refunded(self):
        before = self.bal()
        with _P(_seam('{"summary": "জুনিয়র হিসা', truncated=True)):
            d = self.polish()
        self.assertFalse(d["ai_used"])
        self.assertEqual(d["reason"], "cut")
        self.assertEqual(self.bal(), before)

    def test_invented_degree_is_refused_and_refunded(self):
        out = json.dumps({"summary": "এমবিএ ডিগ্রিধারী অভিজ্ঞ হিসাবরক্ষক।",
                          "experience": [{"bullets": ["মাসে ৩০০টি ভাউচার মিলিয়েছি"]}]},
                         ensure_ascii=False)
        before = self.bal()
        with _P(_seam(out)):
            d = self.polish()
        self.assertFalse(d["ai_used"])
        self.assertEqual(d["reason"], "invented")
        self.assertIn("এমবিএ", d["message"])
        self.assertEqual(self.bal(), before)

    def test_invented_number_is_refused(self):
        out = json.dumps({"summary": "হিসাবরক্ষক।",
                          "experience": [{"bullets": ["৫০ জনের দল পরিচালনা করেছি"]}]},
                         ensure_ascii=False)
        with _P(_seam(out)):
            d = self.polish()
        self.assertEqual(d["reason"], "invented")

    def test_same_fact_in_other_script_is_allowed(self):
        # an English CV polished into Bangla: BBA -> বিবিএ, 2022 -> ২০২২, two -> দুই
        self.assertEqual(S.invented_facts(
            {"summary": "BBA graduate, two years of accounts work since 2022",
             "experience": [{"bullets": ["Reconciled 300 vouchers"]}]},
            "বিবিএ পাস; ২০২২ থেকে দুই বছর হিসাবের কাজ", [["৩০০টি ভাউচার মিলিয়েছি"]]), [])
        self.assertEqual(S.invented_facts({"summary": "BBA"}, "MBA and PhD", []), ["MBA", "PhD"])


class InterviewTests(Base):
    phone = "01710002803"

    def ask(self, answer="আমি দলে কাজ করেছি, যেমন একবার ৩ দিনে প্রজেক্ট শেষ করেছি।"):
        return self.c.post(V + "/career/interview/feedback",
                           {"qid": "fr5", "answer": answer, "lang": "bn", "ai": True},
                           format="json").json()

    def test_full_reply_is_charged(self):
        before = self.bal()
        with _P(_seam("- ভালো: উদাহরণ আছে।\n- উন্নতি: ফল সংখ্যায় বলুন।")):
            d = self.ask()
        self.assertTrue(d["ai"]["ai_used"])
        self.assertEqual(d["ai"]["charged"], 1)
        self.assertFalse(d["ai"].get("cut"))
        self.assertEqual(self.bal(), before - 1)

    def test_cut_reply_is_not_charged_and_ends_on_a_full_line(self):
        before = self.bal()
        with _P(_seam("- ভালো: উদাহরণ আছে।\n- উন্নতি: ফল সংখ্যায় বল", truncated=True)):
            d = self.ask()
        ai = d["ai"]
        self.assertTrue(ai["cut"])
        self.assertEqual(ai["charged"], 0)
        self.assertEqual(ai["text"], "- ভালো: উদাহরণ আছে।")
        self.assertIn("ক্রেডিট কাটা হয়নি", ai["message"])
        self.assertEqual(self.bal(), before, "a cut AI reply was charged")

    def test_cut_reply_with_nothing_whole_is_honest(self):
        with _P(_seam("- ভালো: উদা", truncated=True)):
            d = self.ask()
        self.assertFalse(d["ai"]["ai_used"])
        self.assertEqual(d["ai"]["reason"], "cut")

    def test_bangla_fillers_are_whole_words(self):
        r = CC.rubric("fr5", "আমার মতো করে বলি, সে যেতো আর কিছু বলত না, তোমার দলে আমি ছিলাম")
        self.assertEqual(r["fillers"], 0)
        self.assertEqual(CC.rubric("fr5", "আসলে মানে তো আমি দলে ছিলাম")["fillers"], 3)


class StatusAndTailorTests(Base):
    phone = "01710002804"

    def test_status_shows_balance(self):
        d = self.c.get(V + "/career/status").json()
        self.assertEqual(d["credits_balance"], self.bal())

    def test_tailor_reads_the_users_cv(self):
        from core import ai, jobs
        self.c.post(V + "/cv/", CV_BN, format="json")
        seen = []

        def fake(**kw):
            seen.append(kw["data"])
            return "ok", 0.0
        with mock.patch.object(ai, "available", return_value=True), \
                mock.patch.object(ai, "generate", side_effect=fake):
            jobs.tailor_documents(self.u, "Accountant wanted", lang="bn")
        self.assertIn("হিসাব সহকারী", seen[0])
        self.assertIn("বিবিএ", seen[0])
