"""priv-30 — Language companion reliability (board row 30).

Owner rule: a cut answer is never charged as complete, and an answer never
stops mid-word.
* /lp/life/roleplay: a reply cut at the output limit was charged in full (or
  used a free turn) — now the whole sentences are shown, credits come back,
  no free turn is used, no correction from a cut answer; a plain-text cut
  answer is kept to whole sentences;
* /learn/<lang>/roleplay (the 8 language packs): a cut / broken JSON answer
  reached the learner as raw '{"reply": "...' text and was charged — now
  whole sentences or an honest "busy", credits back, free turn kept;
* /ielts/writing/check + /ielts/speaking/check: an unreadable or cut AI
  estimate was charged although the learner got nothing — now refunded."""
import json
from unittest import mock

from django.test import TestCase

from core import ai
from core.models import LpItem

from .tests_lpcore import _client as lp_client
from .tests_lpcore import _user as lp_user
from .tests_p2lang import _ESSAY, _client, _user

V = "/api/v1"


def _gen(text, truncated=False, charged=0):
    def fake(**kw):
        if kw.get("user") is not None:
            kw["out_meta"]["charged"] = charged
        kw["out_meta"]["truncated"] = truncated
        kw["out_meta"]["spend_ref"] = "ref-1"
        return (text, 0.0)
    return fake


@mock.patch("core.lp_service.flag_on", return_value=True)
class LpRoleplayCutTests(TestCase):
    def setUp(self):
        LpItem.objects.create(kind="scenario", key="scenario-bank", status="human_approved",
                              data={"id": "bank", "title_en": "Bank", "ai_role": "a bank officer",
                                    "opening": "Good morning. How can I help?"})
        self.u = lp_user(71)
        self.c = lp_client(self.u)

    def _post(self, text, truncated, free):
        from core import learn_views as LVW
        with mock.patch.object(ai, "available", return_value=True), \
                mock.patch.object(ai, "generate", side_effect=_gen(text, truncated, charged=2)), \
                mock.patch.object(LVW, "quota_left", return_value=3 if free else 0), \
                mock.patch.object(LVW, "_use_quota") as use, \
                mock.patch("core.billing.credit") as credit:
            r = self.c.post(V + "/lp/life/roleplay", {"scenario_id": "bank",
                                                      "message": "I want open account"},
                            format="json").json()
        return r, use, credit

    def test_cut_json_paid_turn_is_refunded_whole_sentences_kept(self, _f):
        r, use, credit = self._post('{"reply":"Sure. Please fill in this form. Which acc',
                                    True, free=False)
        self.assertEqual((r["ai_state"], r["reply"]), ("used", "Sure. Please fill in this form."))
        self.assertEqual((r["credits_used"], r["refunded"], r["cut"]), (0, 2, True))
        self.assertIsNone(r["fix"])
        credit.assert_called_once()
        self.assertEqual(credit.call_args.args[2], 2)
        self.assertEqual(credit.call_args.kwargs.get("spend_ref"), "ref-1")
        use.assert_not_called()

    def test_cut_free_turn_is_not_used(self, _f):
        r, use, credit = self._post('{"reply":"Sure. Which account would you like to op',
                                    True, free=True)
        self.assertEqual(r["reply"], "Sure.")
        self.assertTrue(r["free"])
        use.assert_not_called()
        credit.assert_not_called()

    def test_cut_plain_text_never_ends_mid_word(self, _f):
        r, _use, _credit = self._post("Of course. You need your NID and a photo. Then we op",
                                      True, free=False)
        self.assertEqual(r["reply"], "Of course. You need your NID and a photo.")

    def test_complete_reply_is_charged_and_counted_as_before(self, _f):
        r, use, credit = self._post('{"reply":"Sure. Which account?","fix":null}', False, free=False)
        self.assertEqual((r["ai_state"], r["reply"], r["credits_used"]), ("used", "Sure. Which account?", 2))
        self.assertNotIn("cut", r)
        credit.assert_not_called()


@mock.patch("core.learn_views.flag_on", return_value=True)
class LearnPackRoleplayCutTests(TestCase):
    def setUp(self):
        self.u = _user(31)
        self.c = _client(self.u)

    def _post(self, text, truncated, free):
        from core import learn_views as LVW
        with mock.patch.object(ai, "available", return_value=True), \
                mock.patch.object(ai, "generate", side_effect=_gen(text, truncated, charged=1)), \
                mock.patch.object(LVW, "quota_left", return_value=3 if free else 0), \
                mock.patch.object(LVW, "_use_quota") as use, \
                mock.patch("core.billing.credit") as credit:
            r = self.c.post(V + "/learn/en/roleplay", {"scenario_id": "airport",
                                                       "message": "I am here for work."},
                            format="json").json()
        return r, use, credit

    def test_cut_json_never_shown_raw_and_refunded(self, _f):
        r, use, credit = self._post('{"reply": "Welcome to Bangladesh. How long will you st',
                                    True, free=False)
        self.assertEqual(r["reply"], "Welcome to Bangladesh.")
        self.assertNotIn("{", r["reply"])
        self.assertEqual((r["credits_charged"], r["refunded"], r["cut"]), (0, 1, True))
        self.assertEqual((r["fix_en"], r["fix_bn"]), ("", ""))
        credit.assert_called_once()
        use.assert_not_called()

    def test_broken_answer_is_busy_free_turn_kept(self, _f):
        r, use, credit = self._post('{"reply": "", "fix_en": "x"}', False, free=True)
        self.assertEqual((r["ai_state"], r["reply"]), ("busy", None))
        use.assert_not_called()
        credit.assert_not_called()

    def test_cut_without_a_whole_sentence_is_busy_and_refunded(self, _f):
        r, use, credit = self._post('{"reply": "Welcome to Bangl', True, free=False)
        self.assertEqual((r["ai_state"], r["reply"], r["refunded"]), ("busy", None, 1))
        credit.assert_called_once()

    def test_complete_reply_unchanged(self, _f):
        r, use, credit = self._post(json.dumps({"reply": "How long will you stay?",
                                                "fix_en": "Say 'I am here for work'.",
                                                "fix_bn": "ঠিক আছে"}), False, free=True)
        self.assertEqual((r["ai_state"], r["reply"], r["fix_bn"]), ("used", "How long will you stay?", "ঠিক আছে"))
        self.assertTrue(r["free"])
        use.assert_called_once()
        credit.assert_not_called()


@mock.patch("core.ielts_views.flag_on", return_value=True)
class IeltsChargeTests(TestCase):
    def setUp(self):
        self.u = _user(41)
        self.c = _client(self.u)

    def _writing(self, text, truncated):
        with mock.patch.object(ai, "available", return_value=True), \
                mock.patch.object(ai, "generate", side_effect=_gen(text, truncated, charged=3)), \
                mock.patch("core.billing.credit") as credit:
            r = self.c.post(V + "/ielts/writing/check",
                            {"task": "t2", "prompt_id": "t2_online", "text": _ESSAY,
                             "use_ai": True}, format="json").json()
        return r, credit

    def test_unreadable_estimate_is_refunded(self, _f):
        r, credit = self._writing("Sorry, no JSON", False)
        self.assertEqual((r["ai_state"], r["credits_charged"]), ("unreadable", 0))
        credit.assert_called_once()
        self.assertEqual(credit.call_args.args[2], 3)
        self.assertEqual(r["check"]["kind"], "checklist")          # still useful, free

    def test_cut_estimate_is_refunded(self, _f):
        cut = '{"criteria": [{"id": "task", "band": 6, "en": "Covers the ta'
        r, credit = self._writing(cut, True)
        self.assertEqual((r["ai_state"], r["credits_charged"]), ("unreadable", 0))
        credit.assert_called_once()

    def test_speaking_unreadable_is_refunded(self, _f):
        body = {"part": "p2", "prompt_id": "p2_skill",
                "transcript": "I learned to swim in the pond near my house " * 5,
                "seconds": 40, "confidence": 0.9, "use_ai": True}
        with mock.patch.object(ai, "available", return_value=True), \
                mock.patch.object(ai, "generate", side_effect=_gen("not json", False, charged=2)), \
                mock.patch("core.billing.credit") as credit:
            r = self.c.post(V + "/ielts/speaking/check", body, format="json").json()
        self.assertEqual((r["ai_state"], r["credits_charged"]), ("unreadable", 0))
        credit.assert_called_once()
