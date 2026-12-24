"""priv-16 — Agent Core privacy (board row 16).

Every agent-core endpoint that takes an id is checked from a SECOND account:
404 (never 403 / 200), nothing changes. Ids smuggled in a body (follow_up,
client_id) never reach another account's run. Nothing is done on the user's
behalf before the user's own approval. The crisis "tell my family" alert
(it contacts other people and is never rate limited) reaches the family at
most once per FAMILY_REPEAT_WINDOW, however many crisis turns mint tokens."""
import json
from datetime import timedelta
from unittest import mock

from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from core import credits as CR
from core import feature_flags as FF
from core.agentcore import approval_push as AP
from core.agentcore import crisis_guard as CG
from core.agentcore import planner as PL
from core.agentcore import runner as RN
from core.models import (AgentApproval, AgentNudge, AgentRun, CircleMember, FamilyAlertDelivery,
                         FeatureFlag, Note, User)

V = "/api/v1"


def _user(n, credits=100):
    u = User.objects.create(name="P%d" % n, phone="+8801600%06d" % n, username="+8801600%06d" % n)
    if credits:
        CR.grant(u, CR.FREE, credits, note="t")
    u.refresh_from_db()
    return u


def _client(u, lang="en"):
    c = APIClient()
    c.force_authenticate(u)
    c.credentials(HTTP_ACCEPT_LANGUAGE=lang)
    return c


class _Scripted:
    def __init__(self, *raws):
        self.raws = list(raws)

    def plan(self, req):
        raw = self.raws.pop(0) if self.raws else {"v": 1, "steps": [], "answer": "ok"}
        return PL.PlanResult(raw=json.dumps(raw, ensure_ascii=False), credits=0)


class _Base(TestCase):
    def setUp(self):
        cache.clear()
        FF.invalidate()
        FeatureFlag.objects.update_or_create(key="agent_core", defaults={"enabled_all": True,
                                                                        "enabled_play": True})
        FF.invalidate()
        self.u = _user(1)
        self.other = _user(2)
        self.a, self.b = _client(self.u), _client(self.other)
        p = mock.patch("core.push.safe_push", return_value=1)
        p.start()
        self.addCleanup(p.stop)

    def tearDown(self):
        PL.set_planner(None)
        FF.invalidate()

    def waiting_delete(self, title="groceries"):
        n = Note.objects.create(user=self.u, title=title)
        PL.set_planner(_Scripted({"v": 1, "steps": [{"tool": "notes.delete", "args": {"id": n.pk}}],
                                  "done": True}))
        r = self.a.post(V + "/agent-core/goals", {"text": "delete the %s note" % title,
                                                  "topic": "documents"}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(r.json()["state"], "waiting_approval")
        return n, r.json()


class CrossAccountTests(_Base):
    def test_every_id_endpoint_is_404_for_another_account(self):
        note, run = self.waiting_delete()
        ap = AgentApproval.objects.get(run_id=run["id"])
        nudge = AgentNudge.objects.create(user=self.u, trigger="bill_due", dedupe_key="k1",
                                          title_en="Gas bill due", for_date=timezone.localdate())
        fact = self.a.post(V + "/agent-core/memory", {"type": "person", "label": "Ammu",
                                                       "value": "my mother"}, format="json")
        self.assertEqual(fact.status_code, 201, fact.content)
        fid = fact.json()["id"]
        calls = [
            ("get", "/agent-core/runs/%d" % run["id"], None),
            ("post", "/agent-core/runs/%d/cancel" % run["id"], {}),
            ("post", "/agent-core/runs/%d/feedback" % run["id"], {"value": -1, "note": "x"}),
            ("post", "/agent-core/approvals/%d" % ap.pk, {"decision": "approve"}),
            ("post", "/agent-core/approvals/%d" % ap.pk, {"decision": "reject"}),
            ("post", "/agent-core/nudges/%d/open" % nudge.pk, {}),
            ("post", "/agent-core/nudges/%d/dismiss" % nudge.pk, {}),
            ("post", "/agent-core/nudges/%d/mute" % nudge.pk, {}),
            ("get", "/agent-core/memory/%d" % fid, None),
            ("patch", "/agent-core/memory/%d" % fid, {"value": "changed"}),
            ("delete", "/agent-core/memory/%d" % fid, None),
            ("post", "/agent-core/memory/%d/approve" % fid, {}),
            ("post", "/agent-core/memory/%d/reject" % fid, {}),
            ("post", "/agent-core/memory/%d/confirm" % fid, {}),
        ]
        for method, path, body in calls:
            r = getattr(self.b, method)(V + path, body, format="json") if body is not None \
                else getattr(self.b, method)(V + path)
            self.assertEqual(r.status_code, 404, "%s %s -> %s" % (method, path, r.status_code))
            self.assertNotIn("groceries", r.content.decode())
            self.assertNotIn("Ammu", r.content.decode())
        # nothing changed for the owner
        self.assertTrue(Note.objects.filter(pk=note.pk).exists())
        ap.refresh_from_db()
        self.assertEqual(ap.status, "pending")
        r0 = AgentRun.objects.get(pk=run["id"])
        self.assertEqual((r0.state, r0.feedback), ("waiting_approval", 0))
        nudge.refresh_from_db()
        self.assertIsNone(nudge.opened_at)
        self.assertIsNone(nudge.dismissed_at)
        self.assertEqual(self.a.get(V + "/agent-core/memory/%d" % fid).json()["value"], "my mother")
        # lists never show another account's rows
        self.assertEqual(self.b.get(V + "/agent-core/runs").json()["runs"], [])
        self.assertEqual(self.b.get(V + "/agent-core/approvals").json()["approvals"], [])
        self.assertEqual(self.b.get(V + "/agent-core/nudges").json()["results"], [])
        self.assertNotIn("Ammu", self.b.get(V + "/agent-core/memory").content.decode())
        self.assertNotIn("Ammu", self.b.get(V + "/agent-core/memory/export").content.decode())

    def test_follow_up_with_another_accounts_run_is_ignored(self):
        """AF-18 follow_up names a run by id in the BODY: another account's run
        is never continued (its goal / answer never reach this planner)."""
        PL.set_planner(_Scripted({"v": 1, "steps": [], "answer": "secret plan for Ammu"}))
        r = self.a.post(V + "/agent-core/goals", {"text": "what is on today", "topic": "documents"},
                        format="json")
        mine = r.json()["id"]
        seen = []

        class Spy(_Scripted):
            def plan(self, req):
                seen.append(json.dumps(getattr(req, "__dict__", {}), default=str))
                return super().plan(req)
        PL.set_planner(Spy({"v": 1, "steps": [], "answer": "ok"}))
        r = self.b.post(V + "/agent-core/goals", {"text": "and tomorrow?", "topic": "documents",
                                                  "follow_up": mine}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        self.assertIsNone(r.json()["follow_up"])
        self.assertIsNone(RN.follow_up_of(AgentRun.objects.get(pk=r.json()["id"])))
        self.assertFalse(any("Ammu" in s for s in seen))
        # "undo that" on another account's run takes back nothing
        n = Note.objects.create(user=self.u, title="keep me")
        r = self.b.post(V + "/agent-core/goals", {"text": "undo that", "follow_up": mine},
                        format="json")
        self.assertTrue(Note.objects.filter(pk=n.pk).exists())

    def test_client_id_of_another_account_never_returns_its_run(self):
        PL.set_planner(_Scripted({"v": 1, "steps": [], "answer": "A's private answer"}))
        ra = self.a.post(V + "/agent-core/goals", {"text": "my day", "topic": "documents",
                                                   "client_id": "same-id-1"}, format="json")
        PL.set_planner(_Scripted({"v": 1, "steps": [], "answer": "B's answer"}))
        rb = self.b.post(V + "/agent-core/goals", {"text": "my day", "topic": "documents",
                                                   "client_id": "same-id-1"}, format="json")
        self.assertNotEqual(ra.json()["id"], rb.json()["id"])
        self.assertNotIn("private", rb.content.decode())


class ApprovalBeforeActingTests(_Base):
    def test_nothing_is_deleted_before_the_owners_approval(self):
        note, run = self.waiting_delete("bank")
        self.assertTrue(Note.objects.filter(pk=note.pk).exists())
        ap = AgentApproval.objects.get(run_id=run["id"])
        # another account cannot approve, a bad decision does nothing
        self.assertEqual(self.b.post(V + "/agent-core/approvals/%d" % ap.pk,
                                     {"decision": "approve"}, format="json").status_code, 404)
        r = self.a.post(V + "/agent-core/approvals/%d" % ap.pk, {"decision": "yes!"}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertTrue(Note.objects.filter(pk=note.pk).exists())
        # the run worker never acts on a pending approval
        RN.tick()
        self.assertTrue(Note.objects.filter(pk=note.pk).exists())
        # an expired approval never acts, even when "approved" late
        AgentApproval.objects.filter(pk=ap.pk).update(expires_at=timezone.now() - timedelta(minutes=1))
        r = self.a.post(V + "/agent-core/approvals/%d" % ap.pk, {"decision": "approve"}, format="json")
        self.assertEqual(r.json()["approval"]["status"], "expired")
        self.assertTrue(Note.objects.filter(pk=note.pk).exists())

    def test_approval_push_carries_no_details(self):
        note, run = self.waiting_delete("passport 01712345678")
        ap = AgentApproval.objects.get(run_id=run["id"])
        tbn, ten, bbn, ben, data = AP.payload(ap, None)
        blob = json.dumps([tbn, ten, bbn, ben, data], ensure_ascii=False)
        self.assertNotIn("passport", blob)
        self.assertNotIn("01712345678", blob)
        self.assertEqual(set(data), {"approval_id", "run_id", "risk", "expires_at", "route"})


class CrisisFamilyAlertRateTests(TestCase):
    """The family is told once per FAMILY_REPEAT_WINDOW even when every new
    crisis turn mints a fresh token (before: one urgent push per turn)."""

    def setUp(self):
        cache.clear()
        self.u = User.objects.create_user(name="Rina", phone="01711000931", password="pw12345!")
        self.mom = User.objects.create_user(name="Ammu", phone="01711000932", password="pw12345!")
        CircleMember.objects.create(user=self.u, peer_user=self.mom, name="Ammu",
                                    state="accepted", phone=self.mom.phone)
        CircleMember.objects.create(user=self.mom, peer_user=self.u, name="Rina",
                                    state="accepted", phone=self.u.phone)
        self.pushes = []
        p = mock.patch("core.push.safe_push",
                       side_effect=lambda *a, **k: self.pushes.append(a) or 1)
        p.start()
        self.addCleanup(p.stop)

    def tap(self, event_id):
        tok = CG.family_token(self.u, event_id, "self_harm")
        return _client(self.u, "bn").post(V + "/crisis/family-alert", {"token": tok}, format="json")

    def test_many_crisis_turns_one_alert_in_the_window(self):
        r = self.tap("run:1")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()["duplicate"], 0)
        self.assertEqual(r.json()["recipients"], 1)
        for i in range(2, 8):
            r = self.tap("run:%d" % i)
            self.assertEqual(r.status_code, 200)
            self.assertEqual(r.json()["recipients"], 1)       # "1 family member has been told"
            self.assertEqual(r.json()["duplicate"], 1)
        self.assertEqual(FamilyAlertDelivery.objects.filter(kind="crisis_support").count(), 1)

    def test_after_the_window_a_new_crisis_tells_the_family_again(self):
        self.tap("run:1")
        FamilyAlertDelivery.objects.update(
            created_at=timezone.now() - timedelta(seconds=CG.FAMILY_REPEAT_WINDOW_S + 60))
        r = self.tap("run:2")
        self.assertEqual(r.json()["duplicate"], 0)
        self.assertEqual(FamilyAlertDelivery.objects.filter(kind="crisis_support").count(), 2)

    def test_another_persons_alert_never_merges(self):
        """The dedupe only looks at THIS sender's own deliveries."""
        other = User.objects.create_user(name="Kona", phone="01711000933", password="pw12345!")
        CircleMember.objects.create(user=other, peer_user=self.mom, name="Ammu",
                                    state="accepted", phone=self.mom.phone)
        CircleMember.objects.create(user=self.mom, peer_user=other, name="Kona",
                                    state="accepted", phone=other.phone)
        self.tap("run:1")
        tok = CG.family_token(other, "run:1", "self_harm")
        r = _client(other).post(V + "/crisis/family-alert", {"token": tok}, format="json")
        self.assertEqual(r.json()["duplicate"], 0)
        self.assertEqual(FamilyAlertDelivery.objects.filter(kind="crisis_support").count(), 2)
