"""aichat-reliab (board row 1, reliability 5 -> 9; owner AI answer quality
rule): real reliability failures of Assisto AI found on 22 Dec, each one a
test first.

1. An internal error AFTER the answer was charged (a guard / consult-line /
   actions bug) answered 500 and KEPT the credits.
2. A turn whose producer failed left the user's message saved without an
   answer: every retry with the same client id (the app's "Send again" and
   its stream -> /send fallback) got 409 "still being answered" forever.
3. The same on the live stream path (500 before the first token).
4. Regenerate had no idempotency: a network drop after the server answered
   (and charged) + the user's second tap charged a second time.
5. "ok" / "??" / "👍" after a Bangla conversation was answered in the app's
   language (English) — a reply with no language of its own follows the
   conversation, not the app.
6. Claude's stop reasons "pause_turn" / "model_context_window_exceeded"
   (an unfinished answer) were not treated as a cut: no full-sentence end,
   no free Continue, charged as complete.
No real AI call anywhere."""
import json
from types import SimpleNamespace
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from rest_framework.test import APIClient

from core import ai
from core import views_chat as VC
from core.models import ChatMessage, ChatSession

User = get_user_model()

ANSWER = ("সংক্ষেপে: আজই একটি সহজ বাজেট শুরু করা যায়।\n"
          "১. মাসের আয় লিখুন।\n২. বড় খরচগুলো আলাদা করুন।\n"
          "পরের ধাপ: আজ রাতেই খাতায় লিখে ফেলুন।")


def _fake(text=ANSWER, stop="end_turn"):
    def fake(key, model, system, prompt, mx, history=None):
        return text, 50, 50, {"truncated": stop == "max_tokens", "model": model}
    return fake


class _Base(TestCase):
    def setUp(self):
        self.u = User.objects.create_user(name="Rina", phone="01711000521", password="x")
        self.u.ai_credits = 50
        self.u.save()
        self.c = APIClient(raise_request_exception=False)
        self.c.force_authenticate(self.u)
        self.s = ChatSession.objects.create(user=self.u, source="ai")
        orig = ai._providers
        ai._providers = lambda: [("anthropic", "k")]
        self.addCleanup(lambda: setattr(ai, "_providers", orig))

    def _send(self, text, **extra):
        return self.c.post("/api/v1/chat/sessions/%d/send" % self.s.id,
                           dict({"text": text}, **extra), format="json")

    def _stream(self, text, **extra):
        return self.c.post("/api/v1/chat/sessions/%d/stream" % self.s.id,
                           dict({"text": text}, **extra), format="json",
                           HTTP_ACCEPT="text/event-stream")

    def _credits(self):
        self.u.refresh_from_db()
        return self.u.ai_credits


# ------------------------------------------------------------------ 1
class ChargedThenInternalErrorTests(_Base):
    def test_internal_error_after_the_charge_gives_credits_back_and_an_honest_answer(self):
        with mock.patch.object(ai, "_call_anthropic", side_effect=_fake()), \
                mock.patch("core.ai_compliance.add_professional_line",
                           side_effect=RuntimeError("consult-line bug")):
            r = self._send("মাসের বাজেট কিভাবে করব?", client_id="c-int-1")
        self.assertEqual(r.status_code, 200, getattr(r, "content", b"")[:300])
        msg = r.json()["message"]
        self.assertTrue((msg.get("text") or "").strip())
        self.assertEqual(int((msg.get("meta") or {}).get("credits") or 0), 0)
        self.assertEqual(self._credits(), 50)              # nothing kept for a failed turn


# ------------------------------------------------------------------ 2 + 3
class FailedTurnNeverStuckTests(_Base):
    def test_send_failure_is_honest_and_the_same_client_id_can_be_sent_again(self):
        with mock.patch.object(VC, "_produce_reply", side_effect=RuntimeError("boom")):
            r = self._send("মাসের বাজেট কিভাবে করব?", client_id="c-stuck-1")
        self.assertEqual(r.status_code, 503)
        self.assertEqual(r.json().get("reason"), "server_error")
        self.assertTrue(r.json().get("detail"))
        with mock.patch.object(ai, "_call_anthropic", side_effect=_fake()):
            r2 = self._send("মাসের বাজেট কিভাবে করব?", client_id="c-stuck-1")
        self.assertEqual(r2.status_code, 200)              # before: 409 for ever
        self.assertEqual(ChatMessage.objects.filter(
            session=self.s, role="user", meta__client_id="c-stuck-1").count(), 1)

    def test_stream_failure_is_honest_and_the_same_client_id_can_be_sent_again(self):
        with mock.patch.object(VC, "_produce_reply", side_effect=RuntimeError("boom")):
            r = self._stream("মাসের বাজেট কিভাবে করব?", client_id="c-stuck-2")
        self.assertEqual(r.status_code, 503)
        # rendered by the stream renderer (Accept: text/event-stream): JSON text
        self.assertEqual(json.loads(r.content).get("reason"), "server_error")
        with mock.patch.object(ai, "_call_anthropic", side_effect=_fake()):
            r2 = self._send("মাসের বাজেট কিভাবে করব?", client_id="c-stuck-2")
        self.assertEqual(r2.status_code, 200)
        self.assertIn("বাজেট", r2.json()["message"]["text"])


# ------------------------------------------------------------------ 4
class RegenerateRetryTests(_Base):
    def test_a_repeated_regenerate_of_the_same_answer_is_replayed_not_charged(self):
        with mock.patch.object(ai, "_call_anthropic", side_effect=_fake()):
            a = self._send("মাসের বাজেট কিভাবে করব?", client_id="c-rg-1").json()["message"]
        after_send = self._credits()
        self.assertLess(after_send, 50)
        url = "/api/v1/chat/sessions/%d/regenerate" % self.s.id
        with mock.patch.object(ai, "_call_anthropic", side_effect=_fake()):
            b = self.c.post(url, {"replaces": a["id"]}, format="json")
        self.assertEqual(b.status_code, 200)
        after_regen = self._credits()
        self.assertLess(after_regen, after_send)            # a new version is paid once
        # the app never got that answer (network drop) and the user taps again
        with mock.patch.object(ai, "_call_anthropic", side_effect=_fake()) as call:
            b2 = self.c.post(url, {"replaces": a["id"]}, format="json")
        self.assertEqual(b2.status_code, 200)
        self.assertTrue(b2.json().get("replayed"))
        self.assertEqual(b2.json()["message"]["id"], b.json()["message"]["id"])
        self.assertEqual(call.call_count, 0)
        self.assertEqual(self._credits(), after_regen)       # charged once
        # regenerating the answer the app DOES show is a normal new version
        with mock.patch.object(ai, "_call_anthropic", side_effect=_fake()):
            b3 = self.c.post(url, {"replaces": b.json()["message"]["id"]}, format="json")
        self.assertEqual(b3.status_code, 200)
        self.assertFalse(b3.json().get("replayed"))
        self.assertLess(self._credits(), after_regen)


# ------------------------------------------------------------------ 5
class NeutralMessageLanguageTests(SimpleTestCase):
    HIST = [{"role": "user", "content": "মাসের বাজেট কিভাবে করব?"},
            {"role": "assistant", "content": "সংক্ষেপে: আয় লিখুন।"}]

    def _lang(self, text, app="en", hist=None):
        return VC.reply_lang_for(text, self.HIST if hist is None else hist, "", app)

    def test_a_reply_without_its_own_language_follows_the_conversation(self):
        for t in ("ok", "Ok!", "??", "👍", "hmm", "500", "okay..."):
            self.assertEqual(self._lang(t), "bn", t)

    def test_a_clear_latest_message_still_wins(self):
        self.assertEqual(self._lang("why?"), "en")
        self.assertEqual(self._lang("How do I pay my DESCO bill with bKash?"), "en")
        en_hist = [{"role": "user", "content": "How do I save money?"}]
        self.assertEqual(self._lang("আরও বলো", app="en", hist=en_hist), "bn")
        self.assertEqual(self._lang("ok", app="bn", hist=en_hist), "en")
        self.assertEqual(self._lang("ok", app="bn", hist=[]), "bn")      # nothing earlier


# ------------------------------------------------------------------ 6
class UnfinishedStopReasonTests(SimpleTestCase):
    def _call(self, stop):
        resp = SimpleNamespace(
            stop_reason=stop, model="m",
            content=[SimpleNamespace(type="text", text="উত্তর এখানে।")],
            usage=SimpleNamespace(input_tokens=5, output_tokens=5, cache_read_input_tokens=0,
                                  cache_creation_input_tokens=0, server_tool_use=None))
        client = SimpleNamespace(messages=SimpleNamespace(create=lambda **kw: resp))
        with mock.patch.object(ai, "_anthropic_client", return_value=client):
            return ai._call_anthropic("k", "m", "sys", "q", 100)[3]

    def test_unfinished_answers_count_as_cut(self):
        for stop in ("max_tokens", "pause_turn", "model_context_window_exceeded"):
            self.assertTrue(self._call(stop)["truncated"], stop)
        self.assertFalse(self._call("end_turn")["truncated"])
