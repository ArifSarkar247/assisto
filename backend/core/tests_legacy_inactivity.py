"""legacy-inactivity (board row 60, digital legacy "if I don't respond") — the
invisible server engine, tested with FAKE senders and a FAKE clock (every
tick gets an explicit `now`; the job's heartbeat is simulated so only the
gaps a test makes on purpose count as outages).

Covers: the kill switch (API 404, cron no-op, hook no-op when switched off;
ON by default after the owner's yes 24 Dec); the full ladder
push -> SMS+call -> two trusted -> 7-day final wait -> view-only release of
ONLY the chosen scopes, every view audited, revoke; owner cancel at every
step; any activity cancels at once (and revokes a release); idempotent
(no double sends); daytime-only steps in Dhaka time; outages / clock jumps
never counted; clock running backwards skips; deletion-pending / suspended
accounts never release; production senders never send SMS or calls unless
the owner conditions hold (24 Dec): SMS gateway set AND cost covered inside
the one-time legacy price — otherwise SKIPPED with an honest reason, while
the free push / email steps still run; default window 60 days.
"""
from unittest import mock

from datetime import datetime, timedelta
from io import StringIO
from zoneinfo import ZoneInfo

from django.core.management import call_command
from django.test import TestCase, override_settings
from rest_framework.test import APITestCase

from core import legacy_inactivity as L
from core.models import (AccountDeletionRequest, Account, EmergencyCard,
                         LegacyEngineState, LegacyEvent, LegacyGrant,
                         LegacyOutage, LegacyRule, Nominee, User)

DHAKA = ZoneInfo("Asia/Dhaka")
T0 = datetime(2027, 3, 1, 12, 0, tzinfo=DHAKA)     # noon Dhaka, future of "real" now
D = timedelta(days=1)


class FakeSenders:
    def __init__(self, ok=True):
        self.ok, self.calls = ok, []

    def push(self, user, title_bn, title_en, body_bn, body_en, data=None):
        self.calls.append(("push", user.pk, title_en))
        return {"ok": self.ok, "devices": 1}

    def sms(self, user, to, text):
        self.calls.append(("sms", user.pk, to))
        return {"ok": self.ok}

    def call(self, user, to, text):
        self.calls.append(("call", user.pk, to))
        return {"ok": self.ok}

    def email(self, user, subject, text):
        self.calls.append(("email", user.pk, subject))
        return {"ok": self.ok}

    def kinds(self, kind, pk=None):
        return [c for c in self.calls if c[0] == kind and (pk is None or c[1] == pk)]


def mk(phone, name="u"):
    return User.objects.create_user(name=name, phone=phone, password="x")


@override_settings(LEGACY_INACTIVITY_ENABLED=True)
class Base(TestCase):
    def setUp(self):
        self.owner = mk("01710000601", "মালিক")
        self.t1 = mk("01710000602", "বিশ্বস্ত ১")
        self.t2 = mk("01710000603", "বিশ্বস্ত ২")
        self.nom_user = mk("01710000604", "রহিমা")
        self.nom = Nominee.objects.create(
            user=self.owner, name="রহিমা", contact="+8801710000604",
            scopes=["emergency", "wishes"])
        EmergencyCard.objects.create(user=self.owner, blood_group="B+",
                                     card={"nid_ref": "SECRET-NID"})
        Account.objects.create(user=self.owner, name="bKash", acc_type="bkash")
        self.f = FakeSenders()
        self.active(T0)
        L.configure(self.owner, {"enabled": True, "window_days": 60,
                                 "nominee_ids": [self.nom.pk],
                                 "trusted_user_ids": [self.t1.pk, self.t2.pk],
                                 "wishes": "জমির দলিল আলমারিতে"}, now=T0)
        self.tick(T0)

    # --- fake clock helpers ------------------------------------------------
    def active(self, when):
        User.objects.filter(pk=self.owner.pk).update(last_active=when)
        self.owner.refresh_from_db()

    def tick(self, now, heartbeat=True):
        """One job run at `now`. heartbeat=True: the job ran every 5 min up to
        now (no outage); False: the job really was down since its last run."""
        if heartbeat:
            st = LegacyEngineState.objects.filter(pk=1).first()
            if st and st.last_tick_at and now - st.last_tick_at > timedelta(minutes=5):
                st.last_tick_at = now - timedelta(minutes=5)
                st.save()
        return L.tick(now=now, senders=self.f)

    def rule(self):
        return LegacyRule.objects.get(user=self.owner)

    def to_state(self, state):
        """Drive the ladder from a fresh rule to `state`; returns its time."""
        t = T0 + 60 * D
        self.tick(t)
        if state == L.ST_PUSH:
            return t
        t += 3 * D
        self.tick(t)
        if state == L.ST_SMS:
            return t
        t += 3 * D
        self.tick(t)
        if state == L.ST_TRUSTED:
            return t
        L.trusted_answer(self.t1, self.owner.pk, "unreachable", now=t)
        L.trusted_answer(self.t2, self.owner.pk, "unreachable", now=t)
        t += timedelta(hours=1)
        self.tick(t)
        if state == L.ST_FINAL:
            return t
        t += 7 * D
        self.tick(t)
        return t


class FullLadderTests(Base):
    def test_full_ladder_releases_only_chosen_parts_view_only_audited(self):
        o, n = self.owner.pk, self.nom_user.pk
        self.tick(T0 + 59 * D)
        self.assertEqual(self.rule().state, L.ST_WATCH)
        self.assertEqual(self.f.calls, [])
        # window reached -> push to the owner, once
        self.tick(T0 + 60 * D)
        self.assertEqual(self.rule().state, L.ST_PUSH)
        self.tick(T0 + 60 * D + timedelta(minutes=5))
        self.assertEqual(len(self.f.kinds("push", o)), 1)
        # reminder after a day, once
        self.tick(T0 + 61 * D)
        self.tick(T0 + 61 * D + timedelta(minutes=5))
        self.assertEqual(len(self.f.kinds("push", o)), 2)
        self.tick(T0 + 62 * D)
        self.assertEqual(self.rule().state, L.ST_PUSH)
        # 3 days -> SMS + call (fakes), once each
        self.tick(T0 + 63 * D)
        self.tick(T0 + 63 * D + timedelta(minutes=5))
        self.assertEqual(self.rule().state, L.ST_SMS)
        self.assertEqual(len(self.f.kinds("sms", o)), 1)
        self.assertEqual(len(self.f.kinds("call", o)), 1)
        # 3 days -> both trusted asked
        self.tick(T0 + 66 * D)
        self.assertEqual(self.rule().state, L.ST_TRUSTED)
        self.assertEqual(len(self.f.kinds("push", self.t1.pk)), 1)
        self.assertEqual(len(self.f.kinds("push", self.t2.pk)), 1)
        self.assertEqual(L.trusted_requests(self.t1)[0]["owner_id"], o)
        # one confirmation is never enough, however long it waits
        L.trusted_answer(self.t1, o, "unreachable", now=T0 + 66 * D)
        L.trusted_answer(self.t1, o, "unreachable", now=T0 + 66 * D)  # repeat = one
        self.tick(T0 + 80 * D)
        self.assertEqual(self.rule().state, L.ST_TRUSTED)
        self.assertEqual(len(self.f.kinds("push", self.t2.pk)), 2)   # one reminder
        self.assertEqual(len(self.f.kinds("push", self.t1.pk)), 1)   # answered
        L.trusted_answer(self.t2, o, "unreachable", now=T0 + 80 * D)
        self.tick(T0 + 80 * D + timedelta(minutes=5))
        self.assertEqual(self.rule().state, L.ST_FINAL)
        self.assertEqual(len(self.f.kinds("push", n)), 1)            # told, no data
        self.assertEqual(L.shared_with_me(self.nom_user), [])
        self.tick(T0 + 86 * D)
        self.assertEqual(self.rule().state, L.ST_FINAL)
        self.tick(T0 + 87 * D + timedelta(minutes=5))
        self.assertEqual(self.rule().state, L.ST_RELEASED)
        shared = L.shared_with_me(self.nom_user)
        self.assertEqual(len(shared), 1)
        self.assertEqual(shared[0]["scopes"], ["emergency", "wishes"])
        gid = shared[0]["id"]
        v = L.view(self.nom_user, gid, "emergency")
        self.assertTrue(v["view_only"])
        self.assertEqual(v["data"]["blood_group"], "B+")
        self.assertNotIn("SECRET-NID", str(v))
        self.assertEqual(L.view(self.nom_user, gid, "wishes")["data"]["wishes"],
                         "জমির দলিল আলমারিতে")
        with self.assertRaises(L.LegacyError) as e:
            L.view(self.nom_user, gid, "accounts")             # not chosen
        self.assertEqual(e.exception.status, 403)
        with self.assertRaises(L.LegacyError):
            L.view(self.t1, gid, "emergency")                  # not the nominee
        self.assertEqual(LegacyEvent.objects.filter(kind="view").count(), 2)
        # owner revokes -> gone
        L.revoke(self.owner, gid)
        self.assertEqual(L.shared_with_me(self.nom_user), [])
        with self.assertRaises(L.LegacyError):
            L.view(self.nom_user, gid, "emergency")
        # honest audit: every send claimed once with its result
        sends = LegacyEvent.objects.exclude(dedupe=None).filter(kind__startswith="push")
        self.assertTrue(all(e.detail["status"] == "sent" for e in sends))
        st = L.status(self.owner)
        self.assertTrue(any(a["kind"] == "released" for a in st["audit"]))
        self.assertIn("+06:00", st["audit"][0]["at"])          # Dhaka time

    def test_no_double_sends_when_run_repeatedly(self):
        t = self.to_state(L.ST_SMS)
        for _ in range(5):
            self.tick(t)
            self.tick(t + timedelta(minutes=1))
        self.assertEqual(len(self.f.kinds("sms")), 1)
        self.assertEqual(len(self.f.kinds("call")), 1)
        self.assertEqual(len(self.f.kinds("push", self.owner.pk)), 1)

    def test_failed_send_is_logged_honestly_and_not_retried(self):
        self.f.ok = False
        self.tick(T0 + 60 * D)
        ev = LegacyEvent.objects.get(kind="push_owner")
        self.assertEqual(ev.detail["status"], "not_sent")
        self.tick(T0 + 60 * D + timedelta(minutes=5))
        self.assertEqual(len(self.f.kinds("push")), 1)

    def test_one_step_per_run_and_daytime_only(self):
        night = datetime(2027, 5, 10, 2, 0, tzinfo=DHAKA)     # far past every wait
        self.tick(night)
        self.assertEqual(self.rule().state, L.ST_WATCH)       # 02:00 Dhaka: wait
        self.tick(night.replace(hour=9))
        self.assertEqual(self.rule().state, L.ST_PUSH)
        self.tick(night.replace(hour=9, minute=5))
        self.assertEqual(self.rule().state, L.ST_PUSH)        # its own 3-day wait

    def test_no_nominee_account_never_releases(self):
        User.objects.filter(pk=self.nom_user.pk).update(is_active=False)
        t = self.to_state(L.ST_RELEASED)
        self.assertEqual(self.rule().state, L.ST_FINAL)
        self.assertEqual(LegacyGrant.objects.count(), 0)
        self.assertTrue(LegacyEvent.objects.filter(kind="blocked").exists())
        self.tick(t + D)
        self.assertEqual(LegacyEvent.objects.filter(kind="blocked").count(), 1)


class CancelTests(Base):
    def test_owner_cancels_at_every_step(self):
        for state in (L.ST_PUSH, L.ST_SMS, L.ST_TRUSTED, L.ST_FINAL, L.ST_RELEASED):
            LegacyRule.objects.filter(pk=self.rule().pk).update(
                state=L.ST_WATCH, armed_at=T0, ladder_started_at=None,
                trusted_confirmed=[])
            LegacyEngineState.objects.all().delete()
            LegacyEvent.objects.all().delete()
            LegacyGrant.objects.all().delete()
            self.tick(T0)
            t = self.to_state(state)
            self.assertEqual(self.rule().state, state, state)
            L.im_here(self.owner, now=t + timedelta(minutes=1))
            r = self.rule()
            self.assertEqual(r.state, L.ST_WATCH, state)
            self.assertEqual(L.shared_with_me(self.nom_user), [], state)
            self.tick(t + 2 * D)
            self.assertEqual(self.rule().state, L.ST_WATCH, state)  # window restarted

    def test_any_activity_cancels_at_once(self):
        from core import growth
        t = self.to_state(L.ST_SMS)
        growth.touch(self.owner, now=t + D)        # app open, new Dhaka day
        self.assertEqual(self.rule().state, L.ST_WATCH)
        self.assertTrue(LegacyEvent.objects.filter(
            kind="cancelled", detail__reason="owner_active").exists())

    def test_activity_seen_by_the_job_cancels_and_revokes_release(self):
        t = self.to_state(L.ST_RELEASED)
        self.assertEqual(len(L.shared_with_me(self.nom_user)), 1)
        self.active(t + D)
        self.tick(t + D + timedelta(minutes=5))
        self.assertEqual(self.rule().state, L.ST_WATCH)
        self.assertEqual(L.shared_with_me(self.nom_user), [])
        self.assertIsNotNone(LegacyGrant.objects.get().revoked_at)

    def test_device_open_counts_as_activity(self):
        from core.models import Device
        t = self.to_state(L.ST_PUSH)
        Device.objects.create(user=self.owner, push_token="tok")
        Device.objects.filter(user=self.owner).update(last_seen=t + timedelta(hours=1))
        self.tick(t + timedelta(hours=2))
        self.assertEqual(self.rule().state, L.ST_WATCH)

    def test_trusted_reached_cancels(self):
        t = self.to_state(L.ST_TRUSTED)
        L.trusted_answer(self.t1, self.owner.pk, "unreachable", now=t)
        L.trusted_answer(self.t2, self.owner.pk, "reached", now=t)
        self.assertEqual(self.rule().state, L.ST_WATCH)
        self.assertEqual(self.rule().trusted_confirmed, [])

    def test_stranger_cannot_confirm_and_no_early_confirm(self):
        stranger = mk("01710000609")
        t = self.to_state(L.ST_PUSH)
        with self.assertRaises(L.LegacyError):
            L.trusted_answer(self.t1, self.owner.pk, "unreachable", now=t)  # not asked
        self.to_state(L.ST_TRUSTED)
        with self.assertRaises(L.LegacyError) as e:
            L.trusted_answer(stranger, self.owner.pk, "unreachable")
        self.assertEqual(e.exception.status, 404)


class PrivacySafetyTests(Base):
    def test_job_outage_is_not_counted(self):
        self.tick(T0 + 5 * D)
        self.tick(T0 + 15 * D, heartbeat=False)     # job down 10 days
        self.assertEqual(LegacyOutage.objects.count(), 1)
        self.tick(T0 + 60 * D)
        self.assertEqual(self.rule().state, L.ST_WATCH)
        self.tick(T0 + 70 * D)
        self.assertEqual(self.rule().state, L.ST_PUSH)

    def test_outage_inside_a_wait_extends_it(self):
        t = self.to_state(L.ST_FINAL)
        self.tick(t + 2 * D)
        self.tick(t + 7 * D, heartbeat=False)       # 5 days not running
        self.assertEqual(self.rule().state, L.ST_FINAL)
        self.tick(t + 11 * D)
        self.assertEqual(self.rule().state, L.ST_FINAL)
        self.tick(t + 12 * D + timedelta(minutes=5))
        self.assertEqual(self.rule().state, L.ST_RELEASED)

    def test_clock_jump_forward_releases_nothing(self):
        self.tick(T0 + 400 * D, heartbeat=False)
        self.assertEqual(self.rule().state, L.ST_WATCH)
        self.assertEqual(self.f.calls, [])

    def test_clock_backwards_skips_and_is_audited(self):
        t = self.to_state(L.ST_PUSH)
        out = L.tick(now=t - timedelta(hours=3), senders=self.f)
        self.assertEqual(out, {"skipped": "clock_backwards"})
        self.assertTrue(LegacyEvent.objects.filter(kind="clock_backwards").exists())
        self.assertEqual(self.rule().state, L.ST_PUSH)

    def test_time_before_engine_first_run_never_counts(self):
        LegacyEngineState.objects.all().delete()
        self.active(T0 - 365 * D)
        LegacyRule.objects.filter(pk=self.rule().pk).update(armed_at=T0 - 365 * D)
        self.tick(T0 + 10 * D)                      # first ever run
        self.assertEqual(self.rule().state, L.ST_WATCH)

    def test_deletion_pending_never_releases(self):
        t = self.to_state(L.ST_FINAL)
        AccountDeletionRequest.objects.create(user=self.owner,
                                              effective_at=t + 7 * D)
        self.tick(t + 8 * D)
        r = self.rule()
        self.assertEqual(r.state, L.ST_WATCH)
        self.assertEqual(r.halted_reason, "deletion_pending")
        self.assertEqual(LegacyGrant.objects.count(), 0)
        self.tick(t + 200 * D)                      # still blocked: never moves
        self.assertEqual(self.rule().state, L.ST_WATCH)

    def test_suspended_account_resets_and_released_access_revoked(self):
        t = self.to_state(L.ST_RELEASED)
        User.objects.filter(pk=self.owner.pk).update(account_status="suspended")
        self.tick(t + D)
        self.assertEqual(self.rule().state, L.ST_WATCH)
        self.assertEqual(L.shared_with_me(self.nom_user), [])

    def test_deleted_account_takes_everything_with_it(self):
        self.to_state(L.ST_RELEASED)
        self.owner.delete()
        self.assertEqual(LegacyGrant.objects.count(), 0)
        self.assertEqual(LegacyRule.objects.count(), 0)

    def test_production_senders_never_send_sms_or_calls(self):
        s = L.RealSenders()
        with mock.patch("core.sms_service.send_safety_sms") as send:
            r = s.sms(self.owner, "01710000601", "x")
            self.assertEqual((r["ok"], r.get("skipped"), r["reason"]),
                             (False, True, "sms_gateway_not_set"))
            r = s.call(self.owner, "01710000601", "x")
            self.assertEqual((r["ok"], r.get("skipped")), (False, True))
            send.assert_not_called()

    def test_configure_validation(self):
        bad = [({"window_days": 45}, "bad_window"),
               ({"trusted_user_ids": [self.t1.pk]}, "two_trusted_required"),
               ({"trusted_user_ids": [self.t1.pk, self.owner.pk]}, "two_trusted_required"),
               ({"nominee_ids": [9999]}, "bad_nominees"),
               ({"nominee_ids": []}, "nominee_required")]
        for patch, code in bad:
            with self.assertRaises(L.LegacyError) as e:
                L.configure(self.owner, {"enabled": True, **patch})
            self.assertEqual(e.exception.code, code)
        other = mk("01710000610")
        other_nom = Nominee.objects.create(user=other, name="x", contact="1")
        with self.assertRaises(L.LegacyError):
            L.configure(self.owner, {"nominee_ids": [other_nom.pk]})

    def test_changing_rule_mid_ladder_cancels(self):
        t = self.to_state(L.ST_SMS)
        L.configure(self.owner, {"window_days": 90}, now=t)
        self.assertEqual(self.rule().state, L.ST_WATCH)
        self.tick(t + 89 * D)
        self.assertEqual(self.rule().state, L.ST_WATCH)


class PaidStepsTests(Base):
    """Owner condition 24 Dec: SMS + call steps run ONLY when the SMS gateway
    is set AND their cost is covered inside the one-time legacy price."""

    def cfg(self, price):
        from core.logic import pricing as P
        return P.normalize({"legacy": {"one_time_price_bdt": price}})

    def test_sms_call_steps_skipped_with_honest_note_when_gateway_not_set(self):
        real = L.RealSenders()
        self.f.sms = real.sms            # the production gate, fake push/email
        self.f.call = real.call
        with mock.patch("core.sms_service.ready", return_value=False), \
                mock.patch("core.sms_service.send_safety_sms") as send:
            self.to_state(L.ST_SMS)
            send.assert_not_called()
            for kind in ("sms_owner", "call_owner"):
                ev = LegacyEvent.objects.get(kind=kind)
                self.assertEqual(ev.detail["status"], "skipped", kind)
                self.assertEqual(ev.detail["result"]["reason"], "sms_gateway_not_set")
            st = L.status(self.owner)
        self.assertEqual(st["paid_steps"]["sms"], {"on": False, "why": "sms_gateway_not_set"})
        self.assertEqual(st["paid_steps"]["call"]["on"], False)
        # the free steps still ran: push + email to the owner
        self.assertEqual(len(self.f.kinds("push", self.owner.pk)), 1)
        self.assertEqual(len(self.f.kinds("email", self.owner.pk)), 1)
        # and the ladder goes on to the trusted people as before
        self.tick(T0 + 66 * D)
        self.assertEqual(self.rule().state, L.ST_TRUSTED)

    def test_sms_needs_the_cost_covered_inside_the_one_time_price(self):
        with mock.patch("core.sms_service.ready", return_value=True):
            free = L.paid_steps(self.cfg(0))       # default: not sold -> off
            self.assertEqual(free["sms"], {"on": False, "why": "cost_not_covered"})
            cheap = L.paid_steps(self.cfg(10))      # 10 tk cannot carry 3 cycles
            self.assertEqual(cheap["sms"]["why"], "cost_not_covered")
            ok = L.paid_steps(self.cfg(500))
            self.assertEqual(ok["sms"], {"on": True, "why": ""})
            # no voice gateway exists yet: a call is never pretended
            self.assertEqual(ok["call"], {"on": False, "why": "call_gateway_not_set"})
        with mock.patch("core.sms_service.ready", return_value=False):
            self.assertEqual(L.paid_steps(self.cfg(500))["sms"]["why"],
                             "sms_gateway_not_set")

    def test_profit_guard_margin_never_below_40_percent(self):
        from core.logic import legacy_price as LP
        cfg = self.cfg(500)
        cfg["legacy"]["min_margin"] = 0.1          # an edit below the rule
        self.assertEqual(LP.normalize_cfg(cfg["legacy"])["min_margin"], 0.40)
        need = LP.worst_cost_bdt(cfg, "sms") + LP.worst_cost_bdt(cfg, "call")
        self.assertLessEqual(need, LP.net_price_bdt(cfg) * 0.60)
        # the exact edge: covered only while cost <= 60 % of the net price
        lo = self.cfg(need / 0.6 / 0.85 - 0.5)
        self.assertFalse(LP.covered(lo, "sms"))

    def test_when_allowed_the_sms_really_goes_through_the_gateway(self):
        s = L.RealSenders()
        with mock.patch("core.legacy_inactivity.paid_steps",
                        return_value={"sms": {"on": True, "why": ""},
                                      "call": {"on": False, "why": "call_gateway_not_set"}}), \
                mock.patch("core.sms_service.send_safety_sms",
                           return_value={"ok": True}) as send:
            self.assertTrue(s.sms(self.owner, "01710000601", "x")["ok"])
            send.assert_called_once()
            self.assertTrue(s.call(self.owner, "01710000601", "x")["skipped"])

    def test_default_window_60_and_timeline_from_real_waits(self):
        fresh = mk("01710000640")
        st = L.status(fresh)
        self.assertEqual(st["window_days"], 60)
        self.assertEqual(st["window_default"], 60)
        self.assertEqual(st["windows"], [30, 60, 90])
        self.assertEqual([(x["step"], x["day"]) for x in st["timeline"]],
                         [("push", 60), ("sms_call", 63), ("trusted", 66), ("final_wait", 66)])
        self.assertEqual(st["timeline"][-1]["wait_days"], 7)
        self.assertEqual([x["day"] for x in L.timeline(30)], [30, 33, 36, 36])

    def test_free_email_step_goes_with_the_first_push(self):
        self.tick(T0 + 60 * D)
        self.tick(T0 + 60 * D + timedelta(minutes=5))
        self.assertEqual(len(self.f.kinds("email", self.owner.pk)), 1)
        ev = LegacyEvent.objects.get(kind="email_owner")
        self.assertEqual(ev.detail["status"], "sent")


class KillSwitchTests(APITestCase):
    def setUp(self):
        self.u = mk("01710000620")
        self.client.force_authenticate(self.u)

    def test_on_by_default_after_the_owner_yes(self):
        from django.conf import settings
        self.assertTrue(settings.LEGACY_INACTIVITY_ENABLED)
        self.assertEqual(self.client.get("/api/v1/legacy/rule").status_code, 200)

    @override_settings(LEGACY_INACTIVITY_ENABLED=False)
    def test_everything_is_off_without_the_switch(self):
        self.assertEqual(L.tick(), {"off": True})
        self.assertFalse(L.on_activity(self.u))
        for url in ("/api/v1/legacy/rule", "/api/v1/legacy/shared",
                    "/api/v1/legacy/trusted"):
            self.assertEqual(self.client.get(url).status_code, 404, url)
        self.assertEqual(self.client.post("/api/v1/legacy/im-here").status_code, 404)
        out = StringIO()
        call_command("legacy_inactivity_tick", stdout=out)
        self.assertIn("'off': True", out.getvalue())
        self.assertEqual(LegacyRule.objects.count(), 0)


@override_settings(LEGACY_INACTIVITY_ENABLED=True)
class ApiTests(APITestCase):
    def test_api_round_trip(self):
        owner, t1, t2 = mk("01710000630"), mk("01710000631"), mk("01710000632")
        nu = mk("01710000633")
        nom = Nominee.objects.create(user=owner, name="n", contact="01710000633",
                                     scopes=["accounts"])
        Account.objects.create(user=owner, name="Nagad", acc_type="nagad")
        self.client.force_authenticate(owner)
        r = self.client.put("/api/v1/legacy/rule", {
            "enabled": True, "window_days": 30, "nominee_ids": [nom.pk],
            "trusted_user_ids": [t1.pk, t2.pk]}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()["state"], "watching")
        r = self.client.put("/api/v1/legacy/rule", {"window_days": 7}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json()["code"], "bad_window")
        # the app's JSON client saves with POST: same rule, same checks
        r = self.client.post("/api/v1/legacy/rule", {"window_days": 90}, format="json")
        self.assertEqual((r.status_code, r.json()["window_days"]), (200, 90))
        r = self.client.post("/api/v1/legacy/rule", {"trusted_user_ids": [t1.pk]}, format="json")
        self.assertEqual(r.json()["code"], "two_trusted_required")
        # release directly (the ladder itself is covered above)
        rule = LegacyRule.objects.get(user=owner)
        rule.state, rule.cycle = L.ST_RELEASED, 1
        rule.save()
        g = LegacyGrant.objects.create(rule=rule, nominee=nom, grantee=nu,
                                       scopes=["accounts"], cycle=1,
                                       released_at=T0)
        self.client.force_authenticate(nu)
        self.assertEqual(len(self.client.get("/api/v1/legacy/shared").json()["shared"]), 1)
        r = self.client.get(f"/api/v1/legacy/shared/{g.pk}/accounts")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["data"], [{"name": "Nagad", "type": "nagad"}])
        self.assertEqual(self.client.get(
            f"/api/v1/legacy/shared/{g.pk}/emergency").status_code, 403)
        self.client.force_authenticate(t1)
        self.assertEqual(self.client.get(
            f"/api/v1/legacy/shared/{g.pk}/accounts").status_code, 404)
        self.assertEqual(self.client.post(
            f"/api/v1/legacy/grants/{g.pk}/revoke").status_code, 404)
        self.client.force_authenticate(owner)
        audit = self.client.get("/api/v1/legacy/rule").json()["audit"]
        self.assertTrue(any(a["kind"] == "view" for a in audit))
        self.assertEqual(self.client.post(
            f"/api/v1/legacy/grants/{g.pk}/revoke").status_code, 200)
        self.client.force_authenticate(nu)
        self.assertEqual(self.client.get("/api/v1/legacy/shared").json()["shared"], [])
