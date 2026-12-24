"""remote support — "help on your phone" engine (row 60, P2 #14; mockup 04).

Covers: the helped person's yes is required for EVERY session (whoever
asked, circle or code; the helper can never start it), anyone else gets 404,
the one-time code (expiry, single use, wrong-code rate limit, codes per hour),
a block refuses and closes, either side ends at once, the hard time limit and
the linked call ending, NO phone control anywhere (permanent owner rule
24 Dec: no field, no endpoint, no switch; NoControlGuardTests also scans
the backend), pointer hints helper -> her only while live, the audit
trail is hers only, and the language follows the user.

Push is off (no service account); sample people are made up.
"""
from datetime import timedelta
from unittest import mock

from django.core.cache import cache
from django.test import SimpleTestCase, TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from core import views_c2_calls as C2
from core.logic import remote_support as R
from core.models import (CallRecord, CircleMember, RemoteSupportLog,
                         RemoteSupportSession, RtEvent, User)

V = "/api/v1"
NAMES = ["Rahima", "Sakib", "Nila", "Stranger"]   # mum, son, aunt, outsider
MUM, SON, AUNT, OUT = range(4)


class PureRuleTests(SimpleTestCase):
    def test_codes(self):
        c = R.new_code()
        self.assertRegex(c, r"^[0-9]{6}$")
        self.assertEqual(R.norm_code("482 917"), "482917")
        self.assertEqual(R.norm_code("482-917"), "482917")
        self.assertEqual(R.norm_code("৪৮২ ৯১৭"), "482917")   # read off a Bangla screen
        self.assertEqual(R.norm_code("48291"), "")
        self.assertEqual(R.norm_code("<script>"), "")
        self.assertEqual(R.show_code("482917"), "482 917")

    def test_only_her_yes_starts_sharing(self):
        self.assertEqual(R.first_state("helper"), "consent")
        self.assertEqual(R.first_state("helped"), "asking")
        self.assertEqual(R.accept_step("asking", "helper"), "consent")
        self.assertEqual(R.accept_step("consent", "helped"), "live")
        self.assertIsNone(R.accept_step("consent", "helper"))
        self.assertIsNone(R.accept_step("asking", "helped"))
        self.assertIsNone(R.accept_step("live", "helped"))
        # no state ever goes to live from the helper's tap
        for st in R.STATES:
            self.assertNotEqual(R.accept_step(st, "helper"), "live")

    def test_time_caps(self):
        self.assertEqual(R.clamp_minutes(None), R.DEFAULT_MINUTES)
        self.assertEqual(R.clamp_minutes(500), R.MAX_MINUTES)
        self.assertEqual(R.clamp_minutes(500, "code"), R.CODE_MAX_MINUTES)
        self.assertEqual(R.clamp_minutes(1), 5)

    def test_never_control(self):
        self.assertIs(R.CAN_CONTROL, False)
        self.assertFalse(hasattr(R, "may_set_control"))
        sheet = R.consent_sheet("en", "Sakib", "circle")
        self.assertEqual(sheet["cannot"], ["Cannot tap anything for you"])

    def test_guide_validation(self):
        self.assertEqual(R.clean_guide({"kind": "arrow", "x": 0.5, "y": 0.25}),
                         {"kind": "arrow", "x": 0.5, "y": 0.25})
        self.assertEqual(R.clean_guide({"kind": "clear"}), {"kind": "clear"})
        self.assertIsNone(R.clean_guide({"kind": "arrow", "x": 2, "y": 0}))
        self.assertIsNone(R.clean_guide({"kind": "tap", "x": "a", "y": 0}))
        self.assertIsNone(R.clean_guide({"kind": "type_text", "x": 0, "y": 0}))
        self.assertEqual(len(R.clean_guide({"kind": "circle", "x": 0, "y": 0,
                                            "note": "x" * 500})["note"]),
                         R.GUIDE_NOTE_MAX)

    def test_sensitive_rule_cannot_be_off(self):
        self.assertTrue(R.SENSITIVE_RULE["cover_sensitive"])
        for cat in ("mobile_money", "bank", "password", "otp"):
            self.assertIn(cat, R.SENSITIVE_RULE["categories"])

    def test_consent_sheet_both_languages(self):
        en = R.consent_sheet("en", "Sakib", "circle")
        self.assertEqual(en["title"], "Show Sakib your phone screen?")
        self.assertIn("Cannot tap anything for you", en["cannot"])
        self.assertFalse(en["warn"])
        bn = R.consent_sheet("bn", "Sakib", "code", "482917")
        self.assertIn("Sakib", bn["title"])
        self.assertTrue(bn["warn"])
        self.assertEqual(bn["code"], "482 917")
        self.assertIn("সার্কেলে নেই", bn["from"])


@override_settings(FCM_SERVICE_ACCOUNT_FILE="", PUSH_SYNC=True)
class _Base(TestCase):
    def setUp(self):
        cache.clear()
        self.u, self.c = [], []
        for i, n in enumerate(NAMES):
            u = User.objects.create_user(name=n, phone="0174300%04d" % i,
                                         password="pw12345!", language="en")
            self.u.append(u)
            self.c.append(self.client_for(u, "en"))
        # mum, son and aunt are in each other's circle; the stranger is not
        for a in (MUM, SON, AUNT):
            for b in (MUM, SON, AUNT):
                if a != b:
                    CircleMember.objects.create(
                        user=self.u[a], peer_user=self.u[b], name=NAMES[b],
                        state="accepted", phone=self.u[b].phone,
                        relation="son" if (a, b) == (MUM, SON) else "family")

    def client_for(self, u, lang):
        cl = APIClient()
        cl.force_authenticate(u)
        cl.credentials(HTTP_ACCEPT_LANGUAGE=lang)
        return cl

    def offer(self, helper=SON, helped=MUM, **kw):
        body = {"user_id": self.u[helped].pk, "role": "helper"}
        body.update(kw)
        r = self.c[helper].post(f"{V}/remote-support", body, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        return r.json()

    def act(self, i, sid, what, status=200, **body):
        r = self.c[i].post(f"{V}/remote-support/{sid}/{what}", body,
                           format="json")
        self.assertEqual(r.status_code, status, r.content)
        return r.json()

    def get(self, i, sid):
        return self.c[i].get(f"{V}/remote-support/{sid}")

    def live(self, **kw):
        s = self.offer(**kw)
        return self.act(MUM, s["session_id"], "accept")

    def make_code(self, i=MUM):
        r = self.c[i].post(f"{V}/remote-support/code", {}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        return r.json()

    def use_code(self, i, code):
        return self.c[i].post(f"{V}/remote-support/join-code", {"code": code},
                              format="json")

    def guide(self, i, sid, **p):
        p.setdefault("kind", "arrow")
        p.setdefault("x", 0.4)
        p.setdefault("y", 0.3)
        return self.c[i].post(f"{V}/rt/send", {"topic": "support.guide",
                              "payload": dict(p, session_id=sid)},
                              format="json")

    def events(self, i, topic):
        return list(RtEvent.objects.filter(user=self.u[i], topic=topic)
                    .order_by("id"))


class ConsentTests(_Base):
    def test_helper_offer_needs_her_yes(self):
        s = self.offer()
        self.assertEqual(s["state"], "consent")
        self.assertFalse(s["sharing"])
        # the helper cannot start it himself
        self.act(SON, s["session_id"], "accept", status=409)
        mine = self.get(MUM, s["session_id"]).json()
        self.assertEqual(mine["my_step"], "accept")
        self.assertEqual(mine["consent"]["title"], "Show Sakib your phone screen?")
        self.assertEqual(mine["other"]["relation"], "son")
        self.assertTrue(mine["other"]["in_circle"])
        self.assertTrue(mine["view_only"])
        self.assertFalse(mine["recorded"])
        on = self.act(MUM, s["session_id"], "accept")
        self.assertEqual(on["state"], "live")
        self.assertTrue(on["sharing"])
        self.assertEqual(on["bar"], "Sakib is viewing · tap to stop")
        self.assertTrue(self.events(SON, "support.state"))

    def test_her_ask_still_needs_her_yes_after_helper_agrees(self):
        r = self.c[MUM].post(f"{V}/remote-support",
                             {"user_id": self.u[SON].pk, "role": "helped"},
                             format="json")
        self.assertEqual(r.status_code, 201, r.content)
        sid = r.json()["session_id"]
        self.assertEqual(r.json()["state"], "asking")
        self.act(MUM, sid, "accept", status=409)          # not her step yet
        ok = self.act(SON, sid, "accept")
        self.assertEqual(ok["state"], "consent")          # NOT live
        self.assertEqual(self.act(MUM, sid, "accept")["state"], "live")

    def test_every_session_asks_again(self):
        s1 = self.live()
        self.act(SON, s1["session_id"], "end")
        s2 = self.offer()
        self.assertEqual(s2["state"], "consent")          # no standing yes
        self.assertFalse(s2["sharing"])

    def test_decline_and_consent_timeout(self):
        s = self.offer()
        out = self.act(MUM, s["session_id"], "decline")
        self.assertEqual((out["state"], out["end_reason"]), ("closed", "declined"))
        s = self.offer()
        RemoteSupportSession.objects.filter(pk=s["session_id"]).update(
            expires_at=timezone.now() - timedelta(seconds=1))
        self.act(MUM, s["session_id"], "accept", status=410)
        self.assertEqual(self.get(MUM, s["session_id"]).json()["end_reason"],
                         "expired")

    def test_one_open_session_at_a_time(self):
        self.offer()
        r = self.c[AUNT].post(f"{V}/remote-support",
                              {"user_id": self.u[MUM].pk, "role": "helper"},
                              format="json")
        self.assertEqual(r.status_code, 409)
        self.assertEqual(r.json()["code"], "busy")


class PrivacyTests(_Base):
    def test_non_party_gets_404(self):
        s = self.live()
        sid = s["session_id"]
        for i in (AUNT, OUT):
            self.assertEqual(self.get(i, sid).status_code, 404)
            r = self.c[i].post(f"{V}/remote-support/{sid}/end", {}, format="json")
            self.assertEqual(r.status_code, 404)
            self.assertEqual(self.guide(i, sid).status_code, 404)
        self.assertEqual(self.get(MUM, 999999).status_code, 404)

    def test_circle_only_for_direct_asks(self):
        r = self.c[OUT].post(f"{V}/remote-support",
                             {"user_id": self.u[MUM].pk, "role": "helper"},
                             format="json")
        self.assertEqual(r.status_code, 403)
        self.assertEqual(r.json()["code"], "not_circle")

    def test_block_refuses_and_closes(self):
        CircleMember.objects.filter(user=self.u[MUM], peer_user=self.u[SON]) \
            .update(blocked=True)
        r = self.c[SON].post(f"{V}/remote-support",
                             {"user_id": self.u[MUM].pk, "role": "helper"},
                             format="json")
        self.assertEqual(r.status_code, 403)
        self.assertEqual(r.json()["code"], "unavailable")   # neutral reason
        CircleMember.objects.filter(user=self.u[MUM], peer_user=self.u[SON]) \
            .update(blocked=False)
        s = self.live()
        CircleMember.objects.filter(user=self.u[MUM], peer_user=self.u[SON]) \
            .update(blocked=True)
        out = self.get(SON, s["session_id"]).json()
        self.assertEqual((out["state"], out["end_reason"]), ("closed", "blocked"))

    def test_block_refuses_code(self):
        code = self.make_code()["consent"]["code"]
        CircleMember.objects.create(user=self.u[MUM], peer_user=self.u[OUT],
                                    name="x", state="blocked", blocked=True)
        r = self.use_code(OUT, code)
        self.assertEqual(r.status_code, 404)
        self.assertEqual(r.json()["code"], "bad_code")      # neutral

    def test_audit_is_hers_only(self):
        s = self.live()
        sid = s["session_id"]
        self.act(SON, sid, "end")
        hers = self.get(MUM, sid).json()
        whats = [x["what"] for x in hers["log"]]
        self.assertEqual(whats, ["asked", "allowed", "ended"])
        self.assertNotIn("log", self.get(SON, sid).json())
        h = self.c[MUM].get(f"{V}/remote-support/history").json()["sessions"]
        self.assertEqual(len(h), 1)
        self.assertEqual(h[0]["helper_name"], "Sakib")
        self.assertNotIn("control_allowed", h[0])
        self.assertEqual(h[0]["ended_by"], "helper")
        # the helper's own history does not list her session
        self.assertEqual(self.c[SON].get(f"{V}/remote-support/history")
                         .json()["sessions"], [])
        self.assertEqual(self.c[AUNT].get(f"{V}/remote-support/history")
                         .json()["sessions"], [])


class CodeTests(_Base):
    def test_code_flow_needs_her_yes_and_warns(self):
        mine = self.make_code()
        self.assertEqual(mine["state"], "asking")
        code = mine["consent"]["code"]
        self.assertRegex(code, r"^\d{3} \d{3}$")
        r = self.use_code(OUT, code)
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()["state"], "consent")      # not live
        sid = r.json()["session_id"]
        hers = self.get(MUM, sid).json()
        self.assertTrue(hers["consent"]["warn"])            # not in her circle
        self.assertFalse(hers["other"]["in_circle"])
        self.assertNotIn("code", hers["consent"])           # used up
        self.act(OUT, sid, "accept", status=409)
        on = self.act(MUM, sid, "accept")
        self.assertEqual(on["state"], "live")
        self.assertLessEqual(on["max_minutes"], R.CODE_MAX_MINUTES)

    def test_code_is_one_time(self):
        code = self.make_code()["consent"]["code"]
        self.assertEqual(self.use_code(OUT, code).status_code, 200)
        self.assertEqual(self.use_code(AUNT, code).status_code, 404)

    def test_code_expires_after_10_minutes(self):
        mine = self.make_code()
        RemoteSupportSession.objects.filter(pk=mine["session_id"]).update(
            expires_at=timezone.now() - timedelta(seconds=1))
        r = self.use_code(OUT, mine["consent"]["code"])
        self.assertEqual(r.status_code, 404)
        s = RemoteSupportSession.objects.get(pk=mine["session_id"])
        self.assertLessEqual(
            (s.expires_at - s.created_at).total_seconds(), R.CODE_TTL_S + 1)

    def test_own_code_refused(self):
        code = self.make_code()["consent"]["code"]
        self.assertEqual(self.use_code(MUM, code).status_code, 400)

    def test_wrong_code_rate_limit(self):
        code = self.make_code()["consent"]["code"].replace(" ", "")
        wrong = "000000" if code != "000000" else "111111"
        for _ in range(R.CODE_TRIES):
            self.assertEqual(self.use_code(OUT, wrong).status_code, 404)
        r = self.use_code(OUT, code)          # even the right one now waits
        self.assertEqual(r.status_code, 429)
        self.assertEqual(r.json()["code"], "too_many")

    def test_codes_per_hour_capped(self):
        for _ in range(R.CODES_PER_HOUR):
            s = self.make_code()
            self.act(MUM, s["session_id"], "end")
        r = self.c[MUM].post(f"{V}/remote-support/code", {}, format="json")
        self.assertEqual(r.status_code, 429)


class LiveTests(_Base):
    def test_either_side_ends_at_once(self):
        for ender, side in ((MUM, "helped"), (SON, "helper")):
            s = self.live()
            out = self.act(ender, s["session_id"], "end")
            self.assertEqual((out["state"], out["end_reason"], out["ended_by"]),
                             ("closed", "ended", side))
            self.assertFalse(out["sharing"])
            self.assertEqual(self.guide(SON, s["session_id"]).status_code, 410)
            self.act(ender, s["session_id"], "end")         # twice is fine

    def test_hard_time_limit(self):
        s = self.live(minutes=999)
        row = RemoteSupportSession.objects.get(pk=s["session_id"])
        self.assertEqual(row.max_minutes, R.MAX_MINUTES)
        self.assertEqual(row.live_until - row.accepted_at,
                         timedelta(minutes=R.MAX_MINUTES))
        RemoteSupportSession.objects.filter(pk=row.pk).update(
            live_until=timezone.now() - timedelta(seconds=1))
        out = self.get(MUM, row.pk).json()
        self.assertEqual((out["state"], out["end_reason"]), ("closed", "time_up"))

    def test_ends_with_its_call(self):
        s = self.live()
        rec = CallRecord.objects.create(caller=self.u[SON], callee=self.u[MUM],
                                        kind="video", state="active")
        other = CallRecord.objects.create(caller=self.u[SON], callee=self.u[AUNT],
                                          kind="video", state="active")
        with mock.patch.object(C2, "sweep", lambda r, now=None: r):
            self.act(SON, s["session_id"], "call", status=409, call_id=other.pk)
            out = self.act(SON, s["session_id"], "call", call_id=rec.pk)
            self.assertEqual(out["call_id"], rec.pk)
            CallRecord.objects.filter(pk=rec.pk).update(state="ended")
            out = self.get(MUM, s["session_id"]).json()
        self.assertEqual((out["state"], out["end_reason"]), ("closed", "call_ended"))

    def test_no_control_endpoint_or_field(self):
        """Permanent owner rule (24 Dec): see + point + talk only."""
        s = self.live()
        sid = s["session_id"]
        self.assertIs(s["view_only"], True)
        self.assertIs(s["can_control"], False)
        self.assertNotIn("control_allowed", s)
        for who in (MUM, SON):
            r = self.c[who].post(f"{V}/remote-support/{sid}/control",
                                 {"allowed": True}, format="json")
            self.assertEqual(r.status_code, 404)
        fields = {f.name for f in RemoteSupportSession._meta.get_fields()}
        self.assertFalse({f for f in fields if "control" in f}, fields)
        # a code helper from outside her circle: the same, view only
        self.act(MUM, sid, "end")
        code = self.make_code()["consent"]["code"]
        sid2 = self.use_code(OUT, code).json()["session_id"]
        out = self.act(MUM, sid2, "accept")
        self.assertIs(out["view_only"], True)
        self.assertIs(out["can_control"], False)

    def test_pointer_goes_to_her_only_while_live(self):
        s = self.offer()
        sid = s["session_id"]
        self.assertEqual(self.guide(SON, sid).status_code, 410)   # not yet live
        self.act(MUM, sid, "accept")
        r = self.guide(SON, sid, kind="arrow", x=0.2, y=0.6)
        self.assertEqual(r.status_code, 201, r.content)
        ev = self.events(MUM, "support.guide")
        self.assertEqual(len(ev), 1)
        self.assertEqual(ev[0].payload["x"], 0.2)
        self.assertFalse(self.events(SON, "support.guide"))
        self.assertEqual(self.guide(MUM, sid).status_code, 403)   # she can't
        self.assertEqual(self.guide(SON, sid, x=7).status_code, 422)

    def test_covered_reaches_helper_only_as_a_flag(self):
        s = self.live()
        r = self.c[MUM].post(f"{V}/rt/send", {"topic": "support.screen",
                             "payload": {"session_id": s["session_id"],
                                         "covered": True, "app": "bkash"}},
                             format="json")
        self.assertEqual(r.status_code, 201, r.content)
        ev = self.events(SON, "support.screen")
        self.assertEqual(ev[-1].payload, {"covered": True,
                                          "session_id": s["session_id"]})
        his = self.get(SON, s["session_id"]).json()
        self.assertTrue(his["covered"])
        self.assertIn("covered", his["covered_text"])
        self.assertTrue(his["sensitive_rule"]["cover_sensitive"])
        r = self.c[SON].post(f"{V}/rt/send", {"topic": "support.screen",
                             "payload": {"session_id": s["session_id"],
                                         "covered": False}}, format="json")
        self.assertEqual(r.status_code, 403)


class LanguageTests(_Base):
    def test_texts_follow_each_users_language(self):
        mum_bn = self.client_for(self.u[MUM], "bn")
        s = self.offer()
        hers = mum_bn.get(f"{V}/remote-support/{s['session_id']}").json()
        self.assertIn("দেখাবেন", hers["consent"]["title"])
        self.assertEqual(hers["consent"]["cannot"],
                         ["আপনার হয়ে কিছু চাপতে পারবেন না"])
        his = self.get(SON, s["session_id"]).json()      # he reads English
        self.assertNotIn("consent", his)
        r = mum_bn.post(f"{V}/remote-support/999999/end", {}, format="json")
        self.assertEqual(r.status_code, 404)
        self.assertEqual(r.json()["detail"], "সাহায্যের অনুরোধটি পাওয়া যায়নি।")
        r = self.c[SON].post(f"{V}/remote-support/999999/end", {}, format="json")
        self.assertEqual(r.json()["detail"], "Help request not found.")

    def test_user_language_fallback(self):
        self.u[MUM].language = "bn"
        self.u[MUM].save(update_fields=["language"])
        cl = APIClient()
        cl.force_authenticate(self.u[MUM])            # no Accept-Language
        s = self.offer()
        out = cl.post(f"{V}/remote-support/{s['session_id']}/accept", {},
                      format="json").json()
        self.assertIn("দেখছেন", out["bar"])
        self.assertTrue(RemoteSupportLog.objects.filter(
            session_id=s["session_id"], what="allowed").exists())


class NoControlGuardTests(SimpleTestCase):
    """CI guard (permanent owner rule 24 Dec, mockup 04): remote support is
    ONLY see screen + draw arrows + talk. Fails if phone control, input
    injection or an Accessibility service appears in the backend engine,
    the Android overlay, the app code, pubspec or the workflow manifest
    edits. The app side has its own guard
    (app/test/remote_support_no_control_guard_test.dart)."""
    BAD = ("AccessibilityService", "BIND_ACCESSIBILITY_SERVICE",
           "accessibilityservice", "accessibility_service", "dispatchGesture",
           "GestureDescription", "injectInputEvent", "INJECT_EVENTS",
           "performGlobalAction", "AccessibilityNodeInfo", "input tap",
           "input swipe", "sendPointerSync", "sendKeyDownUpSync")

    def _root(self):
        from pathlib import Path
        return Path(__file__).resolve().parents[2]

    def _scan(self, paths, allow=lambda path, line: False):
        hits = []
        for base in paths:
            if not base.exists():
                continue
            files = [base] if base.is_file() else [
                p for p in base.rglob("*") if p.is_file() and p.suffix in
                (".kt", ".java", ".xml", ".dart", ".yaml", ".yml", ".gradle",
                 ".kts", ".py", ".pro")]
            for f in files:
                try:
                    text = f.read_text(encoding="utf-8", errors="ignore")
                except OSError:
                    continue
                for n, line in enumerate(text.splitlines(), 1):
                    for bad in self.BAD:
                        if bad.lower() in line.lower() and not allow(f, line):
                            hits.append(f"{f}:{n}: {bad}")
        return hits

    def test_engine_has_no_control(self):
        root = self._root()
        files = [root / "backend/core/logic/remote_support.py",
                 root / "backend/core/views_remote_support.py"]
        self.assertEqual(self._scan(files), [])
        for f in files:
            src = f.read_text(encoding="utf-8")
            self.assertNotIn("control_allowed", src)
            self.assertNotIn("SupportControlView", src)
        urls = (root / "backend/core/urls.py").read_text(encoding="utf-8")
        self.assertNotIn("remote-support/<int:pk>/control", urls)

    def test_app_has_no_accessibility_or_injection(self):
        root = self._root()
        app = root / "app"
        if not app.exists():
            self.skipTest("app tree not in this checkout")
        hits = self._scan([app / "lib", app / "android_overlay",
                           app / "pubspec.yaml"])
        self.assertEqual(hits, [])

    def test_workflow_manifest_never_adds_accessibility(self):
        root = self._root()
        wf = root / ".github/workflows/android.yml"
        if not wf.exists():
            self.skipTest("workflows not in this checkout")

        def allow(path, line):
            # the Play strip / forbidden-permission lists only REMOVE it
            return ("for P in" in line or "SYSTEM_ALERT_WINDOW BIND_ACCESSIBILITY_SERVICE"
                    in line or "tools:node=\"remove\"" in line
                    or line.strip().startswith("#"))
        self.assertEqual(self._scan([wf], allow), [])


class ScreenCallTests(_Base):
    """The 1:1 video call that carries her screen: placed by HER on her
    circle edge (member_id in the snapshot); a free plan may place it only
    while her session with that helper is live."""

    def place(self, i, j, kind="video"):
        m = CircleMember.objects.get(user=self.u[i], peer_user=self.u[j])
        return self.c[i].post(f"{V}/circle/{m.pk}/call", {"kind": kind},
                              format="json")

    def test_snapshot_names_her_circle_edge(self):
        s = self.live()
        edge = CircleMember.objects.get(user=self.u[MUM], peer_user=self.u[SON])
        self.assertEqual(s["other"]["member_id"], edge.pk)
        self.assertTrue(s["other"]["in_circle"])

    @override_settings(CALLS_FREE_TESTING_DEFAULT=False)
    def test_free_video_only_for_a_live_session(self):
        before = self.place(MUM, SON).json()
        self.assertIs(before.get("allowed"), False, before)
        self.assertTrue(before["upgrade_required"])
        s = self.offer()
        self.act(MUM, s["session_id"], "accept")              # live
        r = self.place(MUM, SON)
        self.assertEqual(r.status_code, 201, r.content)
        self.assertNotEqual(r.json().get("allowed"), False)
        # not to someone else, and not the helper calling her
        self.assertIs(self.place(MUM, AUNT).json()["allowed"], False)
        self.assertIs(self.place(SON, MUM).json().get("allowed"), False)
        # ended session: the plan rule is back
        self.act(MUM, s["session_id"], "end")
        CallRecord.objects.all().update(state="ended")
        self.assertIs(self.place(MUM, SON).json()["allowed"], False)
