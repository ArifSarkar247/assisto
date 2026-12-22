"""home-slownet (REMAINING_WORK P1 #10, board row 5) — the home chat on a
flaky network: the stream's connection drops while the answer is still being
made, and the app's fallback POST /agent (same client_id) arrives during the
first turn. Before: the second request ran the whole turn again (a second AI
call, a second charge, a second saved turn). Now: 409 in_progress while the
first runs, the stored answer (replayed, charged once) after it.

The overlap is real: the second request is made from INSIDE the first one's
(mocked) provider call, i.e. while the first turn is running.
"""
from django.core.cache import cache
from django.test import TestCase
from rest_framework.test import APIClient
from unittest import mock

from core.models import ChatMessage, PaCollectionItem, User

V = "/api/v1"


class HomeInFlightTests(TestCase):
    def setUp(self):
        cache.clear()
        self.u = User.objects.create_user(name="Rahim", phone="01711300077", password="x",
                                          language="en")
        User.objects.filter(pk=self.u.pk).update(ai_credits=50)
        self.c = APIClient(HTTP_ACCEPT_LANGUAGE="en")
        self.c.force_authenticate(self.u)
        self.calls = 0
        self.inner = None
        self.body = {"text": "what is the bus fare in Dhaka?", "client_id": "cid-slow-0001"}

        def provider(key, model, system, prompt, max_tokens, history=None):
            self.calls += 1
            if self.calls == 1:
                # the app's fallback arrives while this turn is being made
                self.inner = self.c.post(f"{V}/agent", self.body, format="json")
            return "Bus fares in Dhaka start at 10 taka.", 120, 40

        for target, val in (("core.ai._providers", lambda: [("anthropic", "sk-test")]),
                            ("core.ai._call_anthropic", provider)):
            p = mock.patch(target, val)
            p.start()
            self.addCleanup(p.stop)

    def balance(self):
        return User.objects.get(pk=self.u.pk).ai_credits

    def test_overlapping_retry_is_409_then_replayed_once(self):
        r1 = self.c.post(f"{V}/agent", self.body, format="json")
        self.assertEqual(r1.status_code, 200)
        self.assertEqual(self.inner.status_code, 409)
        self.assertEqual(self.inner.json()["reason"], "in_progress")
        self.assertEqual(self.calls, 1, "the AI ran once")
        self.assertEqual(ChatMessage.objects.filter(session__user=self.u, role="user").count(), 1)
        after_first = self.balance()
        # the app retries after the 409 -> the stored answer, not a new turn
        r3 = self.c.post(f"{V}/agent", self.body, format="json")
        self.assertEqual(r3.status_code, 200)
        self.assertTrue(r3.json()["replayed"])
        self.assertEqual(r3.json()["message_id"], r1.json()["message_id"])
        self.assertEqual(self.calls, 1)
        self.assertEqual(self.balance(), after_first, "charged once")
        self.assertFalse(PaCollectionItem.objects.filter(collection="homeinflight").exists())

    def test_stream_endpoint_is_guarded_too(self):
        r1 = self.c.post(f"{V}/agent/stream", self.body, format="json",
                         HTTP_ACCEPT="text/event-stream")
        self.assertEqual(r1.status_code, 200)
        self.assertEqual(self.inner.status_code, 409)
        self.assertEqual(self.calls, 1)

    def test_stale_mark_never_blocks(self):
        from datetime import timedelta
        from django.utils import timezone
        row = PaCollectionItem.objects.create(user=self.u, collection="homeinflight",
                                              data={"cid": "cid-slow-0001"})
        PaCollectionItem.objects.filter(pk=row.pk).update(
            created_at=timezone.now() - timedelta(minutes=5))
        self.calls = 1  # no nested request this time
        r = self.c.post(f"{V}/agent", self.body, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.calls, 2)

    def test_without_client_id_nothing_changes(self):
        self.calls = 1
        r = self.c.post(f"{V}/agent", {"text": "what is the bus fare in Dhaka?"}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertFalse(PaCollectionItem.objects.filter(collection="homeinflight").exists())
