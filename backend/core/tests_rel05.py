"""rel-05 (quality board row 5, home screen reliability): the home's start
requests must answer even when one stored row holds odd data.

Before: a FamilyAlert whose free JSON `payload` was not a dict (a list / a
string from an old writer or a hand edit), or a NotifSettings `enabled` that
was not a {type: bool} map, made GET /home/badges (and the /alerts poll and
the notification feed) a 500 — the home then kept stale counts for ever and
every refresh failed. Now the odd value is read as "nothing special" and the
counts are still right.
"""
from django.core.cache import cache
from django.test import TestCase
from rest_framework.test import APIClient

from core.models import FamilyAlert, NotifEvent, NotifSettings, User

V = "/api/v1"


class HomeOddDataTests(TestCase):
    def setUp(self):
        cache.clear()
        self.u = User.objects.create_user(name="Rahim", phone="01711300505",
                                          password="x", language="en")
        self.c = APIClient(HTTP_ACCEPT_LANGUAGE="en")
        self.c.force_authenticate(self.u)

    def _ok(self, path):
        r = self.c.get(f"{V}{path}")
        self.assertEqual(r.status_code, 200, f"{path}: {r.status_code}")
        return r.json()

    def test_family_alert_with_list_payload_keeps_home_badges_alive(self):
        FamilyAlert.objects.create(user=self.u, kind="scam_report", title="Scam call",
                                   body="A member reported a scam call", payload=["odd"])
        FamilyAlert.objects.create(user=self.u, kind="checkin_overdue", title="Late",
                                   body="Not arrived yet", payload="odd text")
        b = self._ok("/home/badges")
        # both unhandled family alerts still count (urgent, never cleared)
        self.assertEqual(b["notif_unseen"], 2)
        self.assertEqual(b["my_circle_unread"], 0)

    def test_family_alert_with_list_payload_keeps_alerts_poll_and_feed_alive(self):
        FamilyAlert.objects.create(user=self.u, kind="antitheft", title="Phone",
                                   body="Moved", payload=[1, 2, 3])
        alerts = self._ok("/alerts")
        self.assertIsInstance(alerts, (list, dict))
        self._ok("/notif/feed")

    def test_notif_settings_not_a_map_is_read_as_all_on(self):
        NotifSettings.objects.create(user=self.u, enabled=["family_alert"])
        NotifEvent.objects.create(user=self.u, type="app_update", title_en="New",
                                  body_en="Something new", meta="odd")
        b = self._ok("/home/badges")
        self.assertEqual(b["notif_unseen"], 1)
        self._ok("/notif/feed")

    def test_normal_rows_unchanged(self):
        FamilyAlert.objects.create(user=self.u, kind="scam_report", title="Scam",
                                   body="Reported", payload={"source": "family"})
        NotifSettings.objects.create(user=self.u, enabled={"app_update": False})
        NotifEvent.objects.create(user=self.u, type="app_update", title_en="Muted")
        b = self._ok("/home/badges")
        self.assertEqual(b["notif_unseen"], 1)  # the muted type does not count
