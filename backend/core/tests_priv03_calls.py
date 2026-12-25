"""rows-3-11 — privacy of board row 3 (voice / video calls).

Each test below FAILED on the code before the fix (pre-branch run named in
owner_actions/ROWS_3_11_BN.md):

  * GET rtc/turn handed out a live TURN credential with no Cache-Control,
    so a proxy / the phone's HTTP cache could keep a copy;
  * "show preview" OFF still put the caller's name + photo in the ring push
    and the missed-call push (lock screen), and in the late "missed while
    offline" rows;
  * a missed-call alert still went out from a caller the callee had
    blocked, and with the callee's call notifications switched off;
  * a callee whose own edge was "declined" (removed) or blocked by the edge
    STATE (not the flag) could still be rung;
  * deleting a call from the call log never reached the server: even when
    BOTH people had removed it, the record stayed for ever;
  * the ring-delivery device facts (brand / model / Android / app version /
    Google message id) and post-call quality ratings were kept for ever.

Made-up people and numbers only.
"""
import json
import os
import tempfile
from datetime import timedelta
from unittest import mock

from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from core import push
from core.models import (CallQualityReport, CallRecord, CallSession,
                         CircleMember, Device, User)
from core.tests_push import SA, FakeFCM

V = "/api/v1"


def mk(phone, name):
    return User.objects.create_user(name=name, phone=phone, password="pw12345!",
                                    language="en")


class _Base(TestCase):
    def setUp(self):
        self.a = mk("01719000001", "Amina Test")
        self.b = mk("01719000002", "Bilal Test")
        self.ab = CircleMember.objects.create(
            user=self.a, peer_user=self.b, name="Bilal", state="accepted",
            phone=self.b.phone)
        self.ba = CircleMember.objects.create(
            user=self.b, peer_user=self.a, name="Amina", state="accepted",
            phone=self.a.phone, direction="incoming")
        self.ca = self.client_for(self.a)
        self.cb = self.client_for(self.b)

    def client_for(self, u):
        c = APIClient()
        c.force_authenticate(u)
        c.credentials(HTTP_ACCEPT_LANGUAGE="en")
        return c

    def ended_call(self, caller=None, callee=None, state="missed", **kw):
        caller = caller or self.a
        callee = callee or self.b
        edge = self.ab if caller == self.a else self.ba
        rec = CallRecord.objects.create(caller=caller, callee=callee,
                                        circle=edge, state=state, **kw)
        CallSession.objects.create(call=rec, end_reason="no_answer")
        return rec


class _PushBase(_Base):
    def setUp(self):
        super().setUp()
        push.reset_cache()
        tmp = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False)
        json.dump(SA, tmp)
        tmp.close()
        self.addCleanup(os.unlink, tmp.name)
        self.fake = FakeFCM()
        p1 = override_settings(FCM_SERVICE_ACCOUNT_FILE=tmp.name, PUSH_SYNC=True)
        p1.enable()
        self.addCleanup(p1.disable)
        p2 = mock.patch.object(push, "_http_post", self.fake)
        p2.start()
        self.addCleanup(p2.stop)
        self.addCleanup(push.reset_cache)
        Device.objects.create(user=self.b, push_token="bdev-priv03")

    def kinds(self, kind):
        return [p["message"] for p in self.fake.sent_payloads()
                if p["message"]["data"].get("kind") == kind]

    def preview_off(self):
        r = self.cb.post("%s/circle/settings/notifications" % V,
                         {"show_preview": False}, format="json")
        self.assertEqual(r.status_code, 200)

    def assert_no_name(self, msg):
        blob = json.dumps(msg, ensure_ascii=False)
        for leak in ("Amina", self.a.phone):
            self.assertNotIn(leak, blob)


# --------------------------------------------------------------- TURN
class TurnCredentialTests(_Base):
    @override_settings(TURN_STATIC_SECRET="made-up-turn-secret",
                       TURN_HOST="turn.example.test", TURN_PORT=3478,
                       TURN_TLS_PORT=0)
    def test_turn_config_is_never_cached(self):
        from core.logic import rtc as RTC
        with mock.patch.object(RTC, "throttle_decision",
                               return_value={"throttled": False, "reason": ""}):
            r = self.ca.get("%s/rtc/turn" % V)
        self.assertEqual(r.status_code, 200)
        self.assertFalse(r.data["throttled"])
        self.assertIn("no-store", r.get("Cache-Control", ""))
        # per-user and short-lived (<= 1 hour), never the shared secret
        turn = [s for s in r.data["ice_servers"] if "username" in s]
        self.assertTrue(turn)
        exp, _, uid = turn[0]["username"].partition(":")
        self.assertEqual(uid, str(self.a.pk))
        self.assertLessEqual(r.data["ttl"], 3600)
        self.assertLessEqual(int(exp) - timezone.now().timestamp(), 3601)
        self.assertNotIn("made-up-turn-secret", r.content.decode())


# --------------------------------------------------------------- lock screen
class LockScreenPrivacyTests(_PushBase):
    def test_ring_push_names_caller_by_default(self):
        call = CallRecord.objects.create(caller=self.a, callee=self.b,
                                         circle=self.ab)
        self.assertTrue(push.hook_call_placed(self.a, self.ab, call))
        m = self.kinds("call")[0]
        self.assertIn("Amina", m["data"]["title"])

    def test_ring_push_hides_name_when_preview_off(self):
        self.preview_off()
        call = CallRecord.objects.create(caller=self.a, callee=self.b,
                                         circle=self.ab, kind="video")
        self.assertTrue(push.hook_call_placed(self.a, self.ab, call))
        m = self.kinds("call")[0]
        self.assert_no_name(m)
        self.assertEqual(m["data"]["caller_name"], "")
        self.assertEqual(m["data"]["caller_photo"], "")
        self.assertEqual(m["data"]["preview"], "0")
        self.assertEqual(m["data"]["title"], "Incoming video call")

    def test_missed_call_push_hides_name_when_preview_off(self):
        from core.views_c2_calls import hook_missed_call
        self.preview_off()
        rec = self.ended_call()
        self.assertTrue(hook_missed_call(rec, "no_answer"))
        m = self.kinds("missed_call")[0]
        self.assert_no_name(m)
        self.assertEqual(m["data"]["title"], "Missed call")
        self.assertEqual(m["data"]["caller_name"], "")

    def test_missed_while_offline_rows_hide_name_when_preview_off(self):
        from core import call_ack
        self.preview_off()
        rec = self.ended_call()
        CallSession.objects.filter(call=rec).update(missed_pending=True)
        rows = call_ack.take_missed_pending(self.b, lang="en")
        self.assertEqual(len(rows), 1)
        self.assert_no_name(rows[0])
        self.assertEqual(rows[0]["title"], "Missed call")

    def test_no_missed_call_alert_from_a_blocked_caller(self):
        from core.views_c2_calls import hook_missed_call
        CircleMember.objects.filter(pk=self.ba.pk).update(blocked=True)
        rec = self.ended_call()
        self.assertFalse(hook_missed_call(rec, "no_answer"))
        CircleMember.objects.filter(pk=self.ba.pk).update(blocked=False,
                                                          state="blocked")
        self.assertFalse(hook_missed_call(rec, "no_answer"))
        self.assertEqual(self.kinds("missed_call"), [])

    def test_no_missed_call_alert_with_call_notifications_off(self):
        from core.views_c2_calls import hook_missed_call
        r = self.cb.post("%s/circle/settings/notifications" % V,
                         {"calls": False}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertFalse(hook_missed_call(self.ended_call(), "no_answer"))
        self.assertEqual(self.kinds("missed_call"), [])

    def test_blocked_or_removed_caller_never_rings_the_phone(self):
        call = CallRecord.objects.create(caller=self.a, callee=self.b,
                                         circle=self.ab)
        for st in ("blocked", "declined"):
            CircleMember.objects.filter(pk=self.ba.pk).update(state=st)
            self.assertFalse(push.hook_call_placed(self.a, self.ab, call), st)
        self.assertEqual(self.kinds("call"), [])


# --------------------------------------------------------------- who can ring
class WhoCanRingTests(_Base):
    def place(self):
        return self.ca.post("%s/circle/%d/call" % (V, self.ab.id),
                            {"kind": "voice"}, format="json")

    def test_declined_or_state_blocked_callee_cannot_be_rung(self):
        for st in ("declined", "blocked"):
            CircleMember.objects.filter(pk=self.ba.pk).update(state=st,
                                                              blocked=False)
            r = self.place()
            self.assertEqual(r.status_code, 200, st)
            self.assertFalse(r.data["allowed"], st)
            self.assertEqual(r.data["reason"], "unavailable", st)
        self.assertFalse(CallRecord.objects.filter(caller=self.a).exists())

    def test_accepted_callee_still_rings(self):
        r = self.place()
        self.assertEqual(r.status_code, 201)
        self.assertTrue(CallRecord.objects.filter(caller=self.a).exists())


# --------------------------------------------------------------- delete reaches server
class CallLogDeleteTests(_Base):
    def hide(self, client, **body):
        r = client.post("%s/circle/calls/hide" % V, body, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        return r

    def test_call_removed_by_both_is_deleted_on_the_server(self):
        rec = self.ended_call(state="ended", duration_sec=42)
        CallQualityReport.objects.create(call=rec, user=self.a, side="caller",
                                         rating="good", net="wifi", rtt_ms=80)
        self.hide(self.ca, ids=[rec.id])
        self.assertTrue(CallRecord.objects.filter(pk=rec.id).exists())  # B still sees it
        self.hide(self.cb, ids=[rec.id])
        self.assertFalse(CallRecord.objects.filter(pk=rec.id).exists())
        self.assertFalse(CallSession.objects.filter(call_id=rec.id).exists())
        self.assertFalse(CallQualityReport.objects.filter(call_id=rec.id).exists())

    def test_clear_all_by_both_deletes_on_the_server(self):
        old = self.ended_call()
        keep_live = CallRecord.objects.create(caller=self.b, callee=self.a,
                                              circle=self.ba, state="ringing")
        self.hide(self.cb, all=True)
        self.assertTrue(CallRecord.objects.filter(pk=old.id).exists())
        self.hide(self.ca, all=True)
        self.assertFalse(CallRecord.objects.filter(pk=old.id).exists())
        self.assertTrue(CallRecord.objects.filter(pk=keep_live.id).exists())

    def test_one_side_removing_keeps_the_other_sides_log(self):
        rec = self.ended_call()
        self.hide(self.ca, ids=[rec.id])
        ids = [c["id"] for c in self.cb.get("%s/circle/calls" % V).data["calls"]]
        self.assertIn(rec.id, ids)


# --------------------------------------------------------------- retention
class CallMetadataRetentionTests(_Base):
    def test_ring_device_facts_and_old_ratings_do_not_stay_for_ever(self):
        from core.views_c2_calls import privacy_retention
        now = timezone.now()
        old = self.ended_call(state="ended")
        new = self.ended_call(state="ended")
        CallRecord.objects.filter(pk=old.pk).update(started_at=now - timedelta(days=60))
        CallSession.objects.filter(call__in=[old, new]).update(
            callee_brand="realme", callee_model="RMX3491", callee_app="1.0.439",
            callee_sdk=33, fcm_msg_id="projects/x/messages/42")
        q_old = CallQualityReport.objects.create(call=old, user=self.a,
                                                 side="caller", net="cellular")
        CallQualityReport.objects.filter(pk=q_old.pk).update(
            created_at=now - timedelta(days=120))
        q_new = CallQualityReport.objects.create(call=new, user=self.b,
                                                 side="callee", net="wifi")
        out = privacy_retention(now=now, force=True)
        self.assertEqual(out, {"sessions": 1, "quality": 1})
        s_old = CallSession.objects.get(call=old)
        self.assertEqual((s_old.callee_brand, s_old.callee_model, s_old.callee_app,
                          s_old.callee_sdk, s_old.fcm_msg_id), ("", "", "", 0, ""))
        s_new = CallSession.objects.get(call=new)
        self.assertEqual(s_new.callee_brand, "realme")
        self.assertFalse(CallQualityReport.objects.filter(pk=q_old.pk).exists())
        self.assertTrue(CallQualityReport.objects.filter(pk=q_new.pk).exists())
        # the history row itself stays for the people in the call
        self.assertTrue(CallRecord.objects.filter(pk=old.pk).exists())

    def test_calls_sweep_runs_the_retention(self):
        from django.core.management import call_command
        with mock.patch("core.views_c2_calls.privacy_retention",
                        return_value={"sessions": 0, "quality": 0}) as pr:
            call_command("calls_sweep")
        pr.assert_called_once()
