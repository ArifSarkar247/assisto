"""h3-rel row 1 (AI chat, privacy 6 -> 7): what a user deletes is gone on
the server too, and the AI providers never get the user's phone number or
name. Fake provider only (core.ai._call_anthropic patched) — no real AI.

Found 24 Dec (each a test first, failing on the -pre branch):
1. The profile line sent with EVERY chat turn carried the user's first name
   ("User profile — first name: Rina"), and the user's own words / earlier
   turns carried the full name, raw, to the provider. Phones were masked,
   names were not.
2. Deleting a chat left its photo answer on the server: GET
   /chat-vision/jobs/<id> still showed what Assisto saw in the photo, and a
   NEW chat sending photo_job=<id> put the deleted photo's text back into the
   AI's context.
"""
import json
import logging
from datetime import timedelta
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from core import ai
from core.models import AIUsage, ChatMessage, ChatSession, PhotoStudioJob

User = get_user_model()

NAME = "Rina Akter"
PHONE = "01711000521"
ANSWER = ("সংক্ষেপে: আজই একটি সহজ বাজেট শুরু করা যায়।\n"
          "১. মাসের আয় লিখুন।\n২. বড় খরচগুলো আলাদা করুন।\n"
          "পরের ধাপ: আজ রাতেই খাতায় লিখে ফেলুন।")


class _Capture(logging.Handler):
    def __init__(self):
        super().__init__(level=logging.DEBUG)
        self.lines = []

    def emit(self, record):
        try:
            self.lines.append(record.getMessage())
        except Exception:  # noqa: BLE001
            self.lines.append(str(record.msg))


class _Base(TestCase):
    def setUp(self):
        self.u = User.objects.create_user(name=NAME, phone=PHONE, password="x")
        self.u.ai_credits = 50
        self.u.save()
        self.c = APIClient(raise_request_exception=False)
        self.c.force_authenticate(self.u)
        self.s = ChatSession.objects.create(user=self.u, source="ai")
        orig = ai._providers
        ai._providers = lambda: [("anthropic", "k")]
        self.addCleanup(lambda: setattr(ai, "_providers", orig))
        self.seen = []

    def _fake(self, echo_name_token=False):
        def fake(key, model, system, prompt, mx, history=None):
            blob = json.dumps({"system": system, "prompt": prompt, "history": history},
                              ensure_ascii=False, default=str)
            self.seen.append(blob)
            text = ANSWER
            if echo_name_token:
                import re
                m = re.search(r"⟦NAME_\d+⟧", blob)
                if m:
                    text = m.group(0) + ", " + ANSWER
            return text, 50, 50, {"truncated": False, "model": model}
        return fake

    def _send(self, text, sid=None, **extra):
        return self.c.post("/api/v1/chat/sessions/%d/send" % (sid or self.s.id),
                           dict({"text": text}, **extra), format="json")

    def _assert_private(self, blob):
        for part in ("Rina", "Akter", PHONE, PHONE[1:]):
            self.assertNotIn(part, blob, "sent to the provider: %r" % part)


# ------------------------------------------------------------------ 1
class NoNameOrPhoneToProviderTests(_Base):
    def test_profile_line_own_words_and_history_reach_the_provider_masked(self):
        with mock.patch.object(ai, "_call_anthropic", side_effect=self._fake()):
            r1 = self._send("আমি Rina Akter, আমার নম্বর %s। মাসের বাজেট কীভাবে করব?" % PHONE,
                            client_id="h3-1a")
            r2 = self._send("Rina-র জন্য আরেকটু সহজ করে বলো", client_id="h3-1b")
        self.assertEqual(r1.status_code, 200, getattr(r1, "content", b"")[:300])
        self.assertEqual(r2.status_code, 200, getattr(r2, "content", b"")[:300])
        self.assertEqual(len(self.seen), 2)              # the fake provider answered both
        for blob in self.seen:
            self._assert_private(blob)
        # the second turn carried the first one (history) — still masked
        self.assertIn("⟦NAME_", self.seen[1])
        self.assertIn("⟦PHONE_", self.seen[1])

    def test_the_reply_gets_the_real_name_back(self):
        with mock.patch.object(ai, "_call_anthropic",
                               side_effect=self._fake(echo_name_token=True)):
            r = self._send("আমার নাম Rina. একটা বাজেট বানাও", client_id="h3-1c")
        self.assertEqual(r.status_code, 200, getattr(r, "content", b"")[:300])
        text = r.json()["message"]["text"]
        self.assertNotIn("⟦", text)                       # no token ever shown
        self.assertIn("Rina", text)                        # the user sees the name
        stored = ChatMessage.objects.filter(session=self.s, role="assistant").last()
        self.assertIn("Rina", stored.text)

    def test_stream_path_masks_too(self):
        with mock.patch.object(ai, "_call_anthropic", side_effect=self._fake()):
            r = self.c.post("/api/v1/chat/sessions/%d/stream" % self.s.id,
                            {"text": "Rina Akter এর জন্য সঞ্চয়ের পরামর্শ দাও",
                             "client_id": "h3-1d"},
                            format="json", HTTP_ACCEPT="text/event-stream")
            body = b"".join(r.streaming_content) if getattr(r, "streaming", False) \
                else r.content
        self.assertIn(r.status_code, (200,), body[:300])
        self.assertTrue(self.seen)
        for blob in self.seen:
            self._assert_private(blob)

    def test_logs_and_usage_rows_never_carry_the_name_or_phone(self):
        cap = _Capture()
        root = logging.getLogger()
        old = root.level
        root.addHandler(cap)
        root.setLevel(logging.DEBUG)
        try:
            with mock.patch.object(ai, "_call_anthropic", side_effect=self._fake()):
                r = self._send("আমি Rina Akter (%s), খরচ কমাব কীভাবে?" % PHONE,
                               client_id="h3-1e")
        finally:
            root.removeHandler(cap)
            root.setLevel(old)
        self.assertEqual(r.status_code, 200)
        for line in cap.lines:
            self.assertNotIn("Rina", line)
            self.assertNotIn(PHONE, line)
        for row in AIUsage.objects.filter(user=self.u):
            # stored columns only (a foreign key is its id, not the user's str())
            dump = json.dumps({f.attname: str(getattr(row, f.attname)) for f in row._meta.fields},
                              ensure_ascii=False)
            self.assertNotIn("Rina", dump)
            self.assertNotIn(PHONE, dump)


# ------------------------------------------------------------------ 2
class DeletedChatIsGoneOnTheServerTests(_Base):
    # a made-up medicine name: the Brain's own help text names real ones
    def _photo_turn(self):
        job = PhotoStudioJob.objects.create(
            user=self.u, feature="chat_vision", status="done", funding="credits",
            credits_charged=2, done_at=timezone.now() - timedelta(minutes=5),
            options={"answer": "ছবিতে রিনার প্রেসক্রিপশন: জেডক্সিন-৭৭ ক্যাপসুল", "kind": "document"})
        ChatMessage.objects.create(session=self.s, role="user", text="[photo] এটা কী?",
                                   meta={"photo_job": job.pk, "photo": True})
        ChatMessage.objects.create(session=self.s, role="assistant",
                                   text="ছবিতে রিনার প্রেসক্রিপশন: জেডক্সিন-৭৭ ক্যাপসুল",
                                   meta={"source": "ai", "photo_job": job.pk})
        return job

    def test_delete_removes_the_transcript_and_every_route_to_it(self):
        with mock.patch.object(ai, "_call_anthropic", side_effect=self._fake()):
            self._send("মাসের বাজেট কীভাবে করব?", client_id="h3-2a")
        sid = self.s.id
        r = self.c.delete("/api/v1/chat/sessions/%d" % sid)
        self.assertEqual(r.status_code, 204)
        self.assertFalse(ChatSession.objects.filter(pk=sid).exists())
        self.assertFalse(ChatMessage.objects.filter(session_id=sid).exists())
        self.assertEqual(self.c.get("/api/v1/chat/sessions/%d/messages" % sid).status_code, 404)
        ids = [x["id"] for x in self.c.get("/api/v1/chat/sessions").json()["sessions"]]
        self.assertNotIn(sid, ids)
        # a resend of the same client id cannot bring the deleted answer back
        with mock.patch.object(ai, "_call_anthropic", side_effect=self._fake()):
            again = self._send("মাসের বাজেট কীভাবে করব?", sid=sid, client_id="h3-2a")
        self.assertEqual(again.status_code, 404)
        # deleting twice is honest, not a server error
        self.assertEqual(self.c.delete("/api/v1/chat/sessions/%d" % sid).status_code, 404)

    def test_photo_answer_of_a_deleted_chat_is_forgotten(self):
        job = self._photo_turn()
        self.assertIn("জেডক্সিন", self.c.get("/api/v1/chat-vision/jobs/%d" % job.pk)
                      .json()["job"]["answer"])
        self.assertEqual(self.c.delete("/api/v1/chat/sessions/%d" % self.s.id).status_code, 204)
        got = self.c.get("/api/v1/chat-vision/jobs/%d" % job.pk)
        if got.status_code == 200:
            self.assertEqual(got.json()["job"].get("answer") or "", "")
        job.refresh_from_db()
        self.assertNotIn("জেডক্সিন", json.dumps(job.options, ensure_ascii=False))
        self.assertEqual(job.credits_charged, 2)           # the ledger keeps the money facts
        # a NEW chat naming the old photo job gets nothing of it
        s2 = ChatSession.objects.create(user=self.u, source="ai")
        with mock.patch.object(ai, "_call_anthropic", side_effect=self._fake()):
            r = self._send("ছবির ওষুধটা কখন খাব?", sid=s2.id, client_id="h3-2b",
                           photo_job=job.pk)
        self.assertEqual(r.status_code, 200, getattr(r, "content", b"")[:300])
        for blob in self.seen:
            self.assertNotIn("জেডক্সিন", blob)

    def test_another_users_chat_cannot_be_deleted_or_read(self):
        other = User.objects.create_user(name="Other", phone="01811000522", password="x")
        theirs = ChatSession.objects.create(user=other, source="ai")
        ChatMessage.objects.create(session=theirs, role="user", text="গোপন কথা")
        self.assertEqual(self.c.delete("/api/v1/chat/sessions/%d" % theirs.id).status_code, 404)
        self.assertEqual(self.c.get("/api/v1/chat/sessions/%d/messages" % theirs.id).status_code,
                         404)
        self.assertTrue(ChatSession.objects.filter(pk=theirs.id).exists())
