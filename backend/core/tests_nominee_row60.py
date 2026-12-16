"""e2e-60 (board row 60: digital inheritance / nominee access) — the release
lifecycle through the REAL HTTP API, the way the app drives it:

    create (armed, nothing shared) -> request-release (needs the owner's
    second confirmation) -> pending (grace window, 'Open now' refused) ->
    owner cancels at once -> armed; again -> grace elapsed -> confirm-open
    -> open (only the chosen categories) -> revoke -> armed.

Bug found by the row-60 audit (reliability + SAFETY): the serializer computed
the remaining grace time with a NAIVE `datetime.now()` against the stored
AWARE request time -> TypeError -> every read of a pending nominee (the
request-release answer itself, the list, the card) was a 500. The owner's
"Cancel release" screen could not even load while a release was pending.
"""
from datetime import timedelta

from django.utils import timezone
from rest_framework.test import APITestCase

from core.models import Nominee, User

BASE = "/api/v1/nominees"


class NomineeLifecycleTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            name="মালিক", phone="01710000061", password="x",
            email="n60owner@example.com")
        self.other = User.objects.create_user(
            name="অন্য", phone="01710000062", password="x",
            email="n60other@example.com")
        self.client.force_authenticate(self.owner)

    def _create(self, **extra):
        body = {"name": "রহিমা", "contact": "01710000062",
                "relationship": "spouse", "scopes": ["emergency", "wishes"],
                "priority": 1, "trigger": "owner_grant", **extra}
        r = self.client.post(f"{BASE}/", body, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        return r.json()

    def _list(self):
        r = self.client.get(f"{BASE}/")
        self.assertEqual(r.status_code, 200, r.content)
        j = r.json()
        return j if isinstance(j, list) else j.get("results", j.get("items", []))

    def test_saved_plan_opens_nothing(self):
        n = self._create()
        self.assertEqual(n["release_state"], "armed")
        self.assertFalse(n["activated"])
        self.assertEqual(n["grace_remaining_seconds"], 0)

    def test_request_needs_owner_second_confirmation(self):
        n = self._create()
        r = self.client.post(f"{BASE}/{n['id']}/request-release", {},
                             format="json", HTTP_ACCEPT_LANGUAGE="bn")
        self.assertEqual(r.status_code, 409)
        self.assertEqual(Nominee.objects.get(pk=n["id"]).release_state, "armed")

    def test_pending_reads_do_not_crash_and_show_grace_left(self):
        # the bug: a pending nominee made every read a 500
        n = self._create()
        r = self.client.post(f"{BASE}/{n['id']}/request-release",
                             {"owner_confirmed": True}, format="json")
        self.assertEqual(r.status_code, 200, r.content[:300])
        j = r.json()
        self.assertEqual(j["release_state"], "pending")
        self.assertTrue(j["release_pending"])
        self.assertGreater(j["grace_remaining_seconds"], 47 * 3600)
        rows = self._list()
        self.assertEqual(rows[0]["release_state"], "pending")
        self.assertGreater(rows[0]["grace_remaining_seconds"], 0)
        g = self.client.get(f"{BASE}/{n['id']}/")
        self.assertEqual(g.status_code, 200)

    def test_open_refused_inside_grace_then_owner_cancels(self):
        n = self._create()
        self.client.post(f"{BASE}/{n['id']}/request-release",
                         {"owner_confirmed": True}, format="json")
        r = self.client.post(f"{BASE}/{n['id']}/confirm-open",
                             {"owner_confirmed": True}, format="json")
        self.assertEqual(r.status_code, 409)
        # legacy activate path refuses too
        r = self.client.post(f"{BASE}/{n['id']}/activate", {"activated": True},
                             format="json")
        self.assertEqual(r.status_code, 409)
        self.assertFalse(Nominee.objects.get(pk=n["id"]).activated)
        r = self.client.post(f"{BASE}/{n['id']}/cancel-release", {}, format="json")
        self.assertEqual(r.status_code, 200, r.content[:300])
        self.assertEqual(r.json()["release_state"], "armed")

    def test_open_after_grace_only_with_final_confirm_then_revoke(self):
        n = self._create()
        self.client.post(f"{BASE}/{n['id']}/request-release",
                         {"owner_confirmed": True}, format="json")
        Nominee.objects.filter(pk=n["id"]).update(
            release_requested_at=timezone.now() - timedelta(hours=49))
        r = self.client.post(f"{BASE}/{n['id']}/confirm-open", {}, format="json")
        self.assertEqual(r.status_code, 409)          # no final confirmation
        r = self.client.post(f"{BASE}/{n['id']}/confirm-open",
                             {"owner_confirmed": True}, format="json")
        self.assertEqual(r.status_code, 200, r.content[:300])
        self.assertEqual(r.json()["release_state"], "open")
        self.assertEqual(r.json()["scopes"], ["emergency", "wishes"])
        r = self.client.post(f"{BASE}/{n['id']}/cancel-release", {}, format="json")
        self.assertEqual(r.json()["release_state"], "armed")
        self.assertFalse(r.json()["activated"])

    def test_client_cannot_forge_open_state(self):  # security
        n = self._create()
        r = self.client.patch(f"{BASE}/{n['id']}/",
                              {"name": "রহিমা", "scopes": ["emergency"],
                               "release_state": "open", "activated": True,
                               "release_pending": True}, format="json")
        self.assertEqual(r.status_code, 200, r.content[:300])
        row = Nominee.objects.get(pk=n["id"])
        self.assertEqual(row.release_state, "armed")
        self.assertFalse(row.activated)
        self.assertFalse(row.release_pending)

    def test_other_user_cannot_touch_my_nominee(self):  # security
        n = self._create()
        self.client.force_authenticate(self.other)
        for ep in ("request-release", "confirm-open", "cancel-release", "activate"):
            r = self.client.post(f"{BASE}/{n['id']}/{ep}",
                                 {"owner_confirmed": True}, format="json")
            self.assertEqual(r.status_code, 404, ep)
        self.assertEqual(self.client.get(f"{BASE}/{n['id']}/").status_code, 404)
        self.assertEqual(self._list(), [])
