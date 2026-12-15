"""ai-row1 (quality board row 1, owner AI answer-quality rule, 15 Dec):
* an English question that quotes a Bangla word/sentence is answered in
  English (any Bengali letter used to force a Bangla reply);
* a Continue never repeats what the user already saw — a model that starts
  its continuation by re-writing the last lines of the cut answer gets those
  lines removed (send AND live stream; the stream never previews them);
* a failed turn (every provider down) costs nothing.
No real AI call anywhere."""
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from rest_framework.test import APIClient

from core import ai
from core import ai_prompt as AP
from core import views_chat as VC
from core.models import ChatMessage, ChatSession
from core.tests_aichat_nine import _events, _streaming_fake

User = get_user_model()


class QuotedBanglaInEnglishTests(SimpleTestCase):
    def test_english_question_quoting_bangla_gets_english(self):
        for t in ("What does ভালোবাসা mean?",
                  "Translate 'আমি ভাত খাই' to English",
                  "How do I pronounce \"শুভ নববর্ষ\" correctly?",
                  "Is the word ধন্যবাদ formal or casual?"):
            self.assertEqual(AP.reply_lang(t, "bn"), "en", t)

    def test_bangla_messages_with_english_words_stay_bangla(self):
        for t in ("আমাকে English এ বলো", "'hello' মানে কী?", "“আমি ভাত খাই”",
                  "Facebook এ ছবি পোস্ট করব কীভাবে?", "CV লিখে দাও",
                  "আমার laptop খুব slow, কী করব?", "ভালোবাসা"):
            self.assertEqual(AP.reply_lang(t, "en"), "bn", t)

    def test_more_everyday_romanized_words(self):
        for t in ("sylhet e ghurar jaiga", "ki khobor", "cholo ghurte jai"):
            self.assertEqual(AP.reply_lang(t, "en"), "bn", t)


class TrimRepeatTests(SimpleTestCase):
    PREV = ["ছোট দোকান শুরু করতে কয়েকটি ধাপ লাগে।\n১. জায়গা বাছাই: অফিসের কাছে ভাড়া নিন।"]

    def test_repeated_leading_lines_are_removed(self):
        cont = "১. জায়গা বাছাই: অফিসের কাছে ভাড়া নিন।\n২. সরঞ্জাম কিনুন: চুলা ও কাপ।"
        self.assertEqual(VC.trim_repeat(self.PREV, cont), "২. সরঞ্জাম কিনুন: চুলা ও কাপ।")

    def test_repeated_sentence_inside_the_first_line_is_removed(self):
        cont = "অফিসের কাছে ভাড়া নিন। এরপর সরঞ্জাম কিনুন।"
        self.assertEqual(VC.trim_repeat(["১. জায়গা বাছাই: অফিসের কাছে ভাড়া নিন।"], cont),
                         "এরপর সরঞ্জাম কিনুন।")

    def test_markdown_and_digits_do_not_hide_a_repeat(self):
        prev = ["**Steps**\n1. Pick the spot: rent near an office."]
        cont = "1. **Pick the spot:** rent near an office.\n2. Buy the kit."
        self.assertEqual(VC.trim_repeat(prev, cont), "2. Buy the kit.")

    def test_new_text_and_all_repeat_are_kept(self):
        cont = "২. সরঞ্জাম কিনুন।"
        self.assertEqual(VC.trim_repeat(self.PREV, cont), cont)
        same = self.PREV[0]
        self.assertEqual(VC.trim_repeat(self.PREV, same), same)   # never an empty answer
        self.assertEqual(VC.trim_repeat([], "ক।"), "ক।")
        # a short common line ("ধন্যবাদ।") is not a repeat worth removing
        self.assertEqual(VC.trim_repeat(["ধন্যবাদ।"], "ধন্যবাদ।\nআরও কিছু।"), "ধন্যবাদ।\nআরও কিছু।")


class _ChatBase(TestCase):
    CUT = ["ছোট দোকান শুরু করতে কয়েকটি ধাপ লাগে।\n", "১. জায়গা বাছাই: অফিসের কাছে ভাড়া নিন।\n",
           "২. সরঞ্জাম কি"]
    # the model starts its continuation by re-writing what the user saw
    CONT = ["১. জায়গা বাছাই: অফিসের কাছে ভাড়া নিন।\n", "২. সরঞ্জাম কিনুন: চুলা ও কাপ।\n",
            "পরের ধাপ: আজই জায়গা দেখুন।"]

    def setUp(self):
        self.u = User.objects.create_user(name="Mita", phone="01711000491", password="x")
        self.u.ai_credits = 50
        self.u.save()
        self.c = APIClient()
        self.c.force_authenticate(self.u)
        self.s = ChatSession.objects.create(user=self.u, source="ai")
        orig = ai._providers
        ai._providers = lambda: [("anthropic", "k")]
        self.addCleanup(lambda: setattr(ai, "_providers", orig))


class ContinueNoRepeatTests(_ChatBase):
    def _stream(self, text, **extra):
        return _events(self.c.post("/api/v1/chat/sessions/%d/stream" % self.s.id,
                                   dict({"text": text}, **extra), format="json",
                                   HTTP_ACCEPT="text/event-stream"))

    def test_streamed_continue_does_not_repeat_the_cut_answer(self):
        with mock.patch.object(ai, "_call_anthropic",
                               side_effect=_streaming_fake(self.CUT, truncated=True)):
            d1 = [d for e, d in self._stream("দোকানের পুরো পরিকল্পনা লিখে দাও") if e == "done"][0]
        self.assertTrue(d1["text"].endswith("ভাড়া নিন।"))
        with mock.patch.object(ai, "_call_anthropic", side_effect=_streaming_fake(self.CONT)):
            ev = self._stream("চালিয়ে যাও", follow="continue")
        d2 = [d for e, d in ev if e == "done"][0]
        toks = "".join(d["chunk"] for e, d in ev if e == "token")
        self.assertNotIn("ভাড়া নিন", d2["text"])
        self.assertTrue(d2["text"].startswith("২. সরঞ্জাম কিনুন"), d2["text"])
        self.assertNotIn("ভাড়া নিন", toks)            # never previewed either
        saved = ChatMessage.objects.filter(session=self.s, role="assistant").order_by("-id")[0]
        self.assertEqual(saved.text, d2["text"])
        self.assertEqual(int(d2["meta"].get("credits") or 0), 0)

    def test_sent_continue_does_not_repeat_the_cut_answer(self):
        with mock.patch.object(ai, "_call_anthropic",
                               side_effect=_streaming_fake(self.CUT, truncated=True)):
            self.c.post("/api/v1/chat/sessions/%d/send" % self.s.id,
                        {"text": "দোকানের পুরো পরিকল্পনা লিখে দাও"}, format="json")
        with mock.patch.object(ai, "_call_anthropic", side_effect=_streaming_fake(self.CONT)):
            r = self.c.post("/api/v1/chat/sessions/%d/send" % self.s.id,
                            {"text": "Continue", "follow": "continue"}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        saved = ChatMessage.objects.filter(session=self.s, role="assistant").order_by("-id")[0]
        self.assertNotIn("ভাড়া নিন", saved.text)
        self.assertIn("সরঞ্জাম কিনুন", saved.text)


class FailedTurnFreeTests(_ChatBase):
    def test_every_provider_down_costs_nothing(self):
        def down(*a, **k):
            raise RuntimeError("connection reset")
        with mock.patch.object(ai, "_call_anthropic", side_effect=down):
            r = self.c.post("/api/v1/chat/sessions/%d/send" % self.s.id,
                            {"text": "বাজেট পরিকল্পনা দাও"}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.u.refresh_from_db()
        self.assertEqual(self.u.ai_credits, 50)
        m = ChatMessage.objects.filter(session=self.s, role="assistant").get()
        self.assertEqual(int((m.meta or {}).get("credits") or 0), 0)
        self.assertTrue((m.text or "").strip())


