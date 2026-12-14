"""ai-replies (owner order 14 Dec): the AI REPLY exam, offline replay (CI).

Every case of core/ai_evals/ai_reply_exam.jsonl runs through the product
path (ai_reply.suggest) with the case's recorded model output; the grader
checks language / script, length, no echo, no duplicates, no held topic,
held categories (incl. SOS + CALL notifications) with NO model call and NO
charge, refunds for unusable answers, and the product overhead p95.

Run: manage.py test core.tests_ai_reply_exam --settings=assisto_backend.settings_test
"""
import json
from unittest import mock

from django.test import SimpleTestCase, TestCase

from core import ai_reply_exam as X
from core import credits as CR
from core.models import AiReplyEvent, AIUsage, CreditLedger, User


class ExamFileTests(SimpleTestCase):
    def test_cases_cover_languages_holds_and_faults(self):
        cases = X.load_cases()
        self.assertGreaterEqual(len(cases), 20)
        langs = {c["lang"] for c in cases if c["expect"] == "ok"}
        self.assertEqual(langs, {"bn", "roman", "en"})
        held = {c["expect"].split(":")[1] for c in cases if c["expect"].startswith("blocked:")}
        self.assertTrue({"money", "address", "meet", "health", "sos", "otp", "call", "decision"} <= held)
        self.assertTrue(any(c.get("group") for c in cases))
        self.assertTrue(any(c["expect"] == "refunded" for c in cases))

    def test_grader_catches_bad_answers(self):
        case = {"id": "x", "text": "কেমন আছো?", "lang": "bn", "expect": "ok"}
        bad = {"ok": True, "suggestions": ["Fine, you?", "কেমন আছো?"]}
        faults = X.grade(case, 200, bad, True, 1)
        self.assertTrue(any("wrong language" in f for f in faults))
        self.assertTrue(any("echoes" in f for f in faults))
        held = {"id": "y", "text": "Missed voice call", "lang": "en", "expect": "blocked:call"}
        self.assertTrue(X.grade(held, 200, {"ok": True, "suggestions": ["ok"]}, True, 1))


class ExamReplayTests(TestCase):
    def setUp(self):
        self.u = User.objects.create_user(name="Exam", phone="01710000077", password="pw12345!",
                                          language="en")
        CR.grant(self.u, CR.FREE, 60, reason="grant", note="exam")
        for target in ("core.ai_reply.flag_on", "core.ai_reply.is_child"):
            p = mock.patch(target, return_value=target.endswith("flag_on"))
            p.start()
            self.addCleanup(p.stop)

    def test_every_case_passes_and_is_fast(self):
        rows, card = X.run(self.u, fake=True)
        bad = {r["id"]: r["faults"] for r in rows if r["faults"]}
        self.assertEqual(bad, {})
        self.assertEqual(card["pass_pct"], 100.0)
        self.assertLessEqual(card["p95_ms"], X.OFFLINE_P95_MS, card)
        print("AI_REPLY_EXAM", json.dumps(card))

    def test_exam_texts_are_never_stored(self):
        X.run(self.u, fake=True)
        stored = "\n".join(json.dumps(r, default=str, ensure_ascii=False) for model in
                           (AiReplyEvent, AIUsage, CreditLedger) for r in model.objects.values())
        for c in X.load_cases():
            self.assertNotIn(c["text"], stored, c["id"])
