"""Owner decision 017 (mockups 54-57 approved with conditions).

55 owner analytics: a new user who used the app today counts in DAU / WAU /
MAU (the sample showed DAU 0 with 34 new users).

57 child emergency audio, "no covert listening" — one test per point:
  (1) audio opens only after the child's SOS (phone or own watch); a fall
      alert or a missed "Are you OK?" does not, until the child's device
      proves it showed that check;
  (2) the child's phone must report the visible notice before audio goes
      live, and the child can stop it (tone: app/test/kid_audio_test.dart);
  (3) the server ends it after 3 minutes; no model field stores audio or a
      transcript; the module calls no AI / speech service;
  (4) the child's own consent (same birth year, on the child's account); the
      other verified parent and the child see every session in the log;
  flag default OFF.
"""
import inspect
from datetime import timedelta
from unittest import mock

from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from core import analytics
from core import feature_flags as FF
from core import kid_audio as KA
from core.models import (ActiveDay, CircleMember, FamilyAlertDelivery, Journey,
                         KidAudioSession, User)


class AnalyticsDauTests(TestCase):
    def test_pure_new_user_today_counts_in_dau(self):
        today = timezone.localdate()
        ev = [{"uid_hash": "u1", "name": "onboarding_complete", "day": today.isoformat()}]
        out = analytics.dashboard(ev)
        self.assertEqual(out["retention"]["new_users"], 1)
        self.assertEqual(out["active"]["dau"], 1)
        self.assertEqual(out["active"]["wau"], 1)
        self.assertEqual(out["active"]["mau"], 1)

    def test_active_from_days_windows_end_today(self):
        today = timezone.localdate()
        pairs = [(today, 1), (today, 2), (today - timedelta(days=3), 3),
                 (today - timedelta(days=20), 4), (today - timedelta(days=40), 5)]
        a = analytics.active_from_days(pairs, today)
        self.assertEqual((a["dau"], a["wau"], a["mau"]), (2, 3, 4))
        self.assertEqual(len(a["series"]), 30)
        self.assertEqual(a["series"][-1], {"day": today.isoformat(), "users": 2})
        # no use today -> DAU 0 today, not "the last day that had data"
        b = analytics.active_from_days([(today - timedelta(days=1), 9)], today)
        self.assertEqual((b["dau"], b["wau"]), (0, 1))

    def test_dashboard_counts_a_new_user_who_used_the_app_today(self):
        owner = User.objects.create_user(name="Owner", phone="01710170001", password="pw-123456")
        owner.is_staff = True
        owner.save()
        newbie = User.objects.create_user(name="Rafi", phone="01710170002", password="pw-123456")
        today = timezone.localdate()
        ActiveDay.objects.create(user=newbie, day=today, cohort_day=today, since_signup=0)
        c = APIClient()
        c.force_authenticate(owner)
        r = c.get("/api/v1/analytics/dashboard")
        self.assertEqual(r.status_code, 200)
        act = r.json()["active"]
        self.assertGreaterEqual(act["dau"], 1)
        self.assertGreaterEqual(act["wau"], act["dau"])
        self.assertGreaterEqual(act["mau"], act["wau"])


def link(a, b, rel_ab, rel_ba):
    CircleMember.objects.create(user=a, peer_user=b, name=b.name, relation=rel_ab, state="accepted")
    CircleMember.objects.create(user=b, peer_user=a, name=a.name, relation=rel_ba, state="accepted")


class ChildAudioRuleTests(TestCase):
    n = 0

    def mk(self, name):
        ChildAudioRuleTests.n += 1
        u = User.objects.create_user(name=name, phone="0173%07d" % ChildAudioRuleTests.n,
                                     password="pw-123456")
        u.language = "en"
        u.save()
        return u

    def setUp(self):
        cache.clear()
        self.p1 = mock.patch.object(KA, "flag_on", lambda user=None: True)
        self.p1.start()
        self.p2 = mock.patch.object(KA, "_notify", lambda *a, **k: None)
        self.p2.start()
        self.now = timezone.now()
        self.dad = self.mk("Baba")
        self.mum = self.mk("Ammu")
        self.child = self.mk("Rina")
        link(self.dad, self.child, "child", "father")
        link(self.mum, self.child, "child", "mother")
        self.year = self.now.year - 12

    def tearDown(self):
        self.p1.stop()
        self.p2.stop()

    def consent(self):
        c, reason = KA.set_consent(self.dad, self.child, self.year)
        self.assertEqual(reason, "")
        ok, r = KA.child_agree(self.child, c, self.year)
        self.assertTrue(ok, r)
        c.refresh_from_db()
        return c

    def api(self, user):
        c = APIClient()
        c.force_authenticate(user)
        return c

    # (1)
    def test_1_only_sos_opens_audio(self):
        c = self.consent()
        FamilyAlertDelivery.objects.create(event_key="f:1", kind="fall", sender=self.child,
                                           recipient=self.dad)
        Journey.objects.create(traveller=self.child, status="active",
                               ask_sent_at=self.now - timedelta(minutes=12),
                               escalated_at=self.now - timedelta(minutes=2))
        self.assertIsNone(KA.active_emergency(self.child, self.now))
        self.assertEqual(KA.request_listen(self.dad, c)[1], "no_emergency")
        FamilyAlertDelivery.objects.create(event_key="s:1", kind="sos", sender=self.child,
                                           recipient=self.dad)
        self.assertEqual(KA.active_emergency(self.child, self.now)["kind"], "sos")
        self.assertEqual(KA.EMERGENCY_ALERT_KINDS, ("sos",))
        self.assertFalse(KA.MISSED_CHECK_COUNTS)

    # (2)
    def test_2_no_visible_notice_no_audio_and_child_can_stop(self):
        c = self.consent()
        FamilyAlertDelivery.objects.create(event_key="s:2", kind="sos", sender=self.child,
                                           recipient=self.dad)
        s, reason = KA.request_listen(self.dad, c)
        self.assertEqual(reason, "")
        r = self.api(self.child).post("/api/v1/kid-audio/sessions/%d/event" % s.pk,
                                      {"event": "started", "notice_shown": False}, format="json")
        s.refresh_from_db()
        self.assertNotEqual(s.status, "live")
        self.assertFalse(r.json().get("ok"))
        s2, reason = KA.request_listen(self.dad, c)
        self.assertEqual(reason, "")
        r = self.api(self.child).post("/api/v1/kid-audio/sessions/%d/event" % s2.pk,
                                      {"event": "started", "notice_shown": True}, format="json")
        self.assertTrue(r.json().get("ok"), r.json())
        r = self.api(self.child).post("/api/v1/kid-audio/sessions/%d/event" % s2.pk,
                                      {"event": "stop"}, format="json")
        s2.refresh_from_db()
        self.assertEqual(s2.status, "ended")
        self.assertEqual(s2.ended_by, "child")

    # (3)
    def test_3_three_minutes_never_stored_no_ai(self):
        self.assertEqual(KA.MAX_SESSION_S, 180)
        self.assertTrue(KA.NO_AUDIO_STORED)
        names = {f.name for f in KidAudioSession._meta.get_fields()}
        for bad in ("audio", "recording", "file", "transcript", "blob", "media"):
            self.assertFalse(any(bad in n for n in names), (bad, names))
        # code only (the docstring may say "no transcript"): every imported
        # module and every name the module uses
        import ast
        tree = ast.parse(inspect.getsource(KA))
        used = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                used |= {a.name.lower() for a in node.names}
            elif isinstance(node, ast.ImportFrom):
                used.add((node.module or "").lower())
                used |= {a.name.lower() for a in node.names}
            elif isinstance(node, ast.Name):
                used.add(node.id.lower())
            elif isinstance(node, ast.Attribute):
                used.add(node.attr.lower())
        for bad in ("transcri", "whisper", "speech", "openai", "anthropic", "gemini",
                    "ai_router", "ai_client", "llm", "upload", "s3"):
            self.assertFalse([u for u in used if bad in u], bad)

    # (4)
    def test_4_childs_own_consent_and_both_parents_see_the_log(self):
        c, _ = KA.set_consent(self.dad, self.child, self.year)
        # without the child's own agreement there is no audio
        FamilyAlertDelivery.objects.create(event_key="s:4", kind="sos", sender=self.child,
                                           recipient=self.dad)
        self.assertEqual(KA.request_listen(self.dad, c)[1], "no_consent")
        # the parent cannot agree in the child's place
        self.assertFalse(KA.child_agree(self.dad, c, self.year)[0])
        # a wrong birth year from the child is refused
        self.assertFalse(KA.child_agree(self.child, c, self.year - 3)[0])
        ok, _ = KA.child_agree(self.child, c, self.year)
        self.assertTrue(ok)
        s, reason = KA.request_listen(self.dad, c)
        self.assertEqual(reason, "")
        stranger = self.mk("Other")
        for who, role in ((self.dad, "guardian"), (self.mum, "co_guardian"), (self.child, "child")):
            rows = self.api(who).get("/api/v1/kid-audio/log").json()["sessions"]
            ids = {r["id"] for r in rows}
            self.assertIn(s.pk, ids, who.name)
            self.assertEqual({r["role"] for r in rows if r["id"] == s.pk}, {role})
        self.assertEqual(self.api(stranger).get("/api/v1/kid-audio/log").json()["sessions"], [])

    def test_flag_default_is_off(self):
        row = FF._BY_KEY[KA.FLAG]
        self.assertFalse(row[4])
