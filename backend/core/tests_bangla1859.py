"""bangla-18-59: Bangla wording of quality-board rows 18 (after-call note +
money from notifications), 21 (Care Call), 30 (language companion / IELTS)
and 59 (kids' watch, child emergency audio).

Every Bangla reply / push text these rows' servers send must:
  - carry no English words (brand / exam names like Assisto, IELTS, SOS,
    PIN, OTP, GPS are allowed; English quoted for TEACHING — inside '...' or
    (...) — is allowed in the IELTS feedback),
  - carry no raw {placeholders} after formatting,
  - be full sentences: a body that has a sentence mark ends with । or ?
"""
import ast
import re
from datetime import datetime, timedelta, timezone as dt_tz
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from django.contrib.auth.models import AnonymousUser
from django.test import RequestFactory, SimpleTestCase, TestCase

from . import carecall as CC
from . import kidswatch_service as KW
from . import views_carecall as VC
from .logic import ielts as IE

CORE = Path(__file__).resolve().parent
BN_CHAR = re.compile(r"[ঀ-৿]")
BN_DIGIT_ONLY = re.compile(r"[0-9]")
ALLOWED = {"Assisto", "IELTS", "bKash", "Nagad", "SOS", "OTP", "PIN", "SIM", "SMS",
           "GPS", "AI", "IDP", "FAO", "UN"}


def latin_words(s, teaching=False):
    s = re.sub(r"%\(\w+\)s|%s|%d|\{[^}]*\}", "", s)
    if teaching:
        s = re.sub(r"'[^']*'|\([^)]*\)|“[^”]*”", "", s)
    return [w for w in re.findall(r"[A-Za-z]{2,}", s) if w not in ALLOWED]


def sentence_ok(s):
    s = re.sub(r"\s*“[^”]*”$", "", s.strip())     # a quoted reminder text at the end
    if "।" not in s and "?" not in s:
        return True            # a title / label, not a sentence body
    return s.endswith("।") or s.endswith("?")


def bn_constants(path):
    """Every Bangla string literal in a module (f-string pieces included)."""
    tree = ast.parse(Path(path).read_text(encoding="utf-8"))
    docs = {id(n.value) for n in ast.walk(tree)
            if isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant)}
    return [n.value for n in ast.walk(tree)
            if isinstance(n, ast.Constant) and isinstance(n.value, str)
            and id(n) not in docs and BN_CHAR.search(n.value)]


class CareCallRefusalsBn(TestCase):
    """Row 21: every server refusal in Bangla — no 'My Circle' in English,
    the limit numbers in Bangla digits, full sentences."""

    def test_every_refusal_reads_as_bangla(self):
        rf = RequestFactory()
        for reason in VC._MSG:
            req = rf.get("/carecall", HTTP_ACCEPT_LANGUAGE="bn")
            req.user = AnonymousUser()
            with mock.patch.object(VC, "req_lang", return_value="bn"):
                detail = VC.refuse(req, reason).data["detail"]
            self.assertTrue(BN_CHAR.search(detail), (reason, detail))
            self.assertEqual(latin_words(detail), [], (reason, detail))
            self.assertNotIn("{", detail, reason)
            self.assertIsNone(BN_DIGIT_ONLY.search(detail), (reason, detail))
            self.assertTrue(sentence_ok(detail) and detail.endswith("।"), (reason, detail))

    def test_not_in_circle_uses_the_app_name(self):
        bn = VC._MSG["not_in_circle"][0]
        self.assertIn("আমার সার্কেল", bn)
        self.assertNotIn("My Circle", bn)

    def test_missed_push_says_the_call_was_not_answered(self):
        sent = []
        cc = SimpleNamespace(pk=7, setter=SimpleNamespace(pk=1), receiver=SimpleNamespace(pk=2),
                             text="ওষুধ খাওয়ার সময়")
        ring = SimpleNamespace(pk=9, care_call=cc, answered_at=None,
                               escalated_at=datetime(2026, 12, 23, 3, 2, tzinfo=dt_tz.utc))
        with mock.patch.object(CC, "name_for", return_value="মা"), \
                mock.patch.object(CC, "rtz", return_value=CC.TZ), \
                mock.patch.object(CC, "_push", side_effect=lambda *a, **k: sent.append(a)):
            CC._status_push(ring, "missed")
        tbn = sent[0][2]
        self.assertIn("দুবার কল ধরেননি", tbn)
        self.assertEqual(latin_words(tbn), [])
        self.assertIsNone(BN_DIGIT_ONLY.search(tbn))

    def test_push_literals(self):
        for s in bn_constants(CORE / "carecall.py") + bn_constants(CORE / "views_carecall.py"):
            self.assertEqual(latin_words(s), [], s)
            self.assertTrue(sentence_ok(s), s)


class KidAudioBn(SimpleTestCase):
    """Row 59: child emergency audio pushes — no English, no raw braces,
    'খাতা' (money ledger) is no longer used for the audio log."""

    def test_every_literal(self):
        lits = bn_constants(CORE / "kid_audio.py")
        self.assertTrue(lits)
        for s in lits:
            self.assertEqual(latin_words(s), [], s)
            self.assertNotIn("{", s)
            self.assertTrue(sentence_ok(s), s)
            self.assertNotIn("খাতা", s)

    def test_listen_push_keeps_every_fact(self):
        src = (CORE / "kid_audio.py").read_text(encoding="utf-8")
        self.assertIn("নোটিফিকেশনে “বন্ধ করুন” বোতাম থাকবে। সর্বোচ্চ ৩ মিনিট।", src)


class KidsWatchBn(SimpleTestCase):
    """Row 59: kids' watch pushes — the Bangla time names the part of the day
    in Bangla digits, every body is a full Bangla sentence."""

    def test_clock_names_the_part_of_the_day(self):
        at = datetime(2026, 12, 23, 2, 5, tzinfo=dt_tz.utc)     # 08:05 Dhaka
        self.assertEqual(KW._clock(at, "bn"), "সকাল ৮:০৫")
        self.assertEqual(KW._clock(at, "en"), "8:05 am")
        self.assertEqual(KW._clock(at + timedelta(hours=8), "bn"), "বিকাল ৪:০৫")
        self.assertEqual(KW._clock(at + timedelta(hours=13), "bn"), "রাত ৯:০৫")

    def test_event_and_alarm_texts(self):
        at = datetime(2026, 12, 23, 9, 30, tzinfo=dt_tz.utc)
        for kind in KW.EVENT_TEXT:
            tb, _te, bb, _be = KW.event_texts(kind, "রিয়া", at)
            for s in (tb, bb):
                self.assertEqual(latin_words(s), [], (kind, s))
                self.assertNotIn("{", s)
                self.assertIsNone(BN_DIGIT_ONLY.search(s), (kind, s))
            self.assertTrue(bb.endswith("।"), (kind, bb))
        for kind, (tb, _te, bb, _be) in KW.ALARM_TEXT.items():
            self.assertEqual(latin_words(tb.format(n="রিয়া") + bb), [], kind)
            self.assertTrue(bb.endswith("।"), kind)

    def test_every_literal(self):
        for s in bn_constants(CORE / "kidswatch_service.py"):
            self.assertEqual(latin_words(s), [], s)


class IeltsFeedbackBn(SimpleTestCase):
    """Row 30: IELTS checklist feedback and reading explanations — Bangla
    words for exam terms (English kept only as a quoted example)."""

    ESSAY = ("Many people think cities are better. However, villages are calm.\n\n"
             "Therefore I think both matter. Moreover, cost is lower.\n\n"
             "In addition, jobs grow. I don't agree with all of it.\n\nIn short, both.")

    def _check(self, items):
        for it in items:
            bn = it["bn"]
            self.assertEqual(latin_words(bn, teaching=True), [], bn)
            self.assertNotIn("{", bn)
            self.assertTrue(sentence_ok(bn), bn)

    def test_writing_checklists(self):
        for task in ("t1", "t2"):
            self._check(IE.writing_check(task, self.ESSAY)["items"])

    def test_speaking_checklist(self):
        r = IE.speaking_check("well um I think the city is good because you know jobs "
                              "and environment opportunity", 20, confidence=0.6)
        self._check(r["items"])

    def test_reading_explanations_use_the_app_button_words(self):
        for passage in IE.READING:
            for q in passage["questions"]:
                bn = q["bn"]
                self.assertEqual(latin_words(bn, teaching=True), [], bn)
                self.assertTrue(bn.endswith("।"), bn)
                if q.get("type") == "tfng":
                    self.assertTrue(any(w in bn for w in ("সত্য", "মিথ্যা", "লেখায় নেই")), bn)

    def test_official_links(self):
        for link in IE.OFFICIAL_LINKS:
            self.assertEqual(latin_words(link["bn"]), [], link["bn"])


class CallNoteBn(SimpleTestCase):
    """Row 18: the after-call note server replies stay full Bangla sentences."""

    def test_every_literal(self):
        lits = bn_constants(CORE / "callnote_views.py")
        self.assertTrue(lits)
        for s in lits:
            self.assertEqual(latin_words(s), [], s)
            self.assertNotIn("{", s)
            self.assertTrue(sentence_ok(s), s)
