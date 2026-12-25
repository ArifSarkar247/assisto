"""meetings — office / team meetings engine (row 60, P2 #14; mockup 05).

Covers: only participants can read a meeting or its minutes (anyone else
404), the waiting room (lobby only, host admits / denies), host-only
actions, remove + deny are final, join-code guessing guard, a block with the
host refuses neutrally, the call is a normal GroupCall room (legs between
every pair), AI notes OFF by default + the notice must be shown before any
note, minutes charged once per language and refunded when the AI answer is
cut or unusable (the AI call is mocked), the language follows the user,
the minutes price is set through Profit Guard (>= 40 % worst-case profit on
the live router's dearest model) and shown BEFORE use, never charged above
the shown price, and the participant cap is the one the mesh load test
proved (tools/meshload/RESULT.json).

Push is off (no service account); sample people are made up.
"""
import json
from unittest import mock

from django.core.cache import cache
from django.test import SimpleTestCase, TestCase, override_settings
from rest_framework.test import APIClient

from core import ai
from core import views_group_calls as G
from core.logic import meeting as M
from core.models import (CallRecord, CircleMember, GroupCallMember, TeamMeeting,
                         TeamMeetingMinutes, TeamMeetingNote, TeamMeetingParticipant,
                         RtEvent, User)

V = "/api/v1"
NAMES = ["Rahela", "Tanvir", "Mitu", "Jamil", "Sumi", "Arif"]

GOOD = json.dumps({
    "short": "December sales are at 86% of target. Winter offer starts 24 Dec.",
    "decisions": ["Add a second courier for Chattogram."],
    "tasks": [{"what": "Compare courier prices", "who": "Tanvir",
               "when": "2026-12-29", "when_text": "Tuesday"},
              {"what": "Offer poster", "who": "Somebody Else", "when": "soon"}],
    "open_questions": []})


def fake_ai(text=GOOD, charged=3, truncated=False):
    def run(*a, **kw):
        kw["out_meta"].update(charged=charged, truncated=truncated,
                              spend_ref="ref-1")
        return text, 0.001
    return run


class PureRuleTests(SimpleTestCase):
    def test_codes(self):
        c = M.new_code()
        self.assertRegex(c, r"^[A-Z]{3}-[2-9]{4}$")
        self.assertEqual(M.norm_code("kdr 4821"), "KDR-4821")
        self.assertEqual(M.norm_code("KDR4821"), "KDR-4821")
        self.assertEqual(M.norm_code("https://lifeassisto.com/m/KDR-4821/"),
                         "KDR-4821")
        self.assertEqual(M.norm_code("KDR-48"), "")
        self.assertEqual(M.norm_code("<script>"), "")

    def test_ai_notes_switch_rules(self):
        self.assertTrue(M.may_toggle_ai_notes("scheduled", True))
        self.assertFalse(M.may_toggle_ai_notes("live", True))
        self.assertTrue(M.may_toggle_ai_notes("live", False))

    def test_parse_minutes_never_invents_people_or_dates(self):
        body = M.parse_minutes("Here:\n" + GOOD, ["Rahela", "Tanvir"])
        self.assertEqual(body["tasks"][0]["who"], "Tanvir")
        self.assertEqual(body["tasks"][0]["when"], "2026-12-29")
        self.assertIsNone(body["tasks"][1]["who"])     # not in the meeting
        self.assertIsNone(body["tasks"][1]["when"])    # not a date
        self.assertIsNone(M.parse_minutes("sorry", ["A"]))
        self.assertIsNone(M.parse_minutes('{"decisions": ["x"]}', ["A"]))

    def test_notes_text_keeps_newest(self):
        lines = [("A", "x" * 50), ("B", "y" * 50), ("C", "z" * 50)]
        out = M.notes_text(lines, max_chars=110)
        self.assertNotIn("A:", out)
        self.assertTrue(out.startswith("B:"))
        self.assertTrue(out.endswith("z" * 50))

    def test_minutes_task_language(self):
        self.assertIn("Bangla", M.minutes_task("t", "2026-12-22", ["A"], "bn"))
        self.assertIn("in English", M.minutes_task("t", "2026-12-22", ["A"],
                                                   "en"))
        self.assertNotIn("record", M.MINUTES_TASK.lower())


@override_settings(FCM_SERVICE_ACCOUNT_FILE="", PUSH_SYNC=True)
class _Base(TestCase):
    def setUp(self):
        cache.clear()
        self.u, self.c = [], []
        for i, n in enumerate(NAMES):
            u = User.objects.create_user(name=n, phone="0174200%04d" % i,
                                         password="pw12345!", language="en")
            # enough credits for any minutes price (the price tests set less)
            User.objects.filter(pk=u.pk).update(ai_credits=500)
            u.refresh_from_db()
            self.u.append(u)
            self.c.append(self.client_for(u, "en"))

    def client_for(self, u, lang):
        cl = APIClient()
        cl.force_authenticate(u)
        cl.credentials(HTTP_ACCEPT_LANGUAGE=lang)
        return cl

    def create(self, i=0, **kw):
        body = {"title": "Weekly sales meeting", "kind": "voice"}
        body.update(kw)
        r = self.c[i].post(f"{V}/meetings", body, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        return r.json()

    def code_join(self, i, code):
        return self.c[i].post(f"{V}/meetings/join-code", {"code": code},
                              format="json")

    def admit(self, mid, i, by=0):
        return self.c[by].post(f"{V}/meetings/{mid}/admit",
                               {"user_id": self.u[i].pk}, format="json")

    def bring_in(self, m, *idx):
        for i in idx:
            r = self.code_join(i, m["code"])
            if r.status_code == 202:
                r = self.admit(m["meeting_id"], i)
            self.assertEqual(r.status_code, 200, r.content)

    def enter(self, i, mid, **body):
        return self.c[i].post(f"{V}/meetings/{mid}/enter", body, format="json")

    def live_with_notes(self):
        m = self.create(waiting_room=False, ai_notes=True)
        mid = m["meeting_id"]
        self.bring_in(m, 1)
        self.assertEqual(self.enter(0, mid, ai_notice_seen=True).status_code,
                         200)
        self.assertEqual(self.enter(1, mid, ai_notice_seen=True).status_code,
                         200)
        return mid

    def note(self, i, mid, text):
        return self.c[i].post(f"{V}/meetings/{mid}/notes", {"text": text},
                              format="json")


class MeetingPrivacyTests(_Base):
    def test_defaults_ai_notes_off_waiting_room_on(self):
        m = self.create()
        self.assertFalse(m["ai_notes"])
        self.assertEqual(m["ai_notice"], "")
        self.assertTrue(m["waiting_room"])
        self.assertEqual(m["my_state"], "host")
        self.assertRegex(m["code"], r"^[A-Z]{3}-\d{4}$")
        self.assertEqual(m["link_path"], "/m/" + m["code"])
        mt = TeamMeeting.objects.get(pk=m["meeting_id"])
        self.assertFalse(mt.ai_notes)

    def test_non_participant_sees_nothing(self):
        m = self.create()
        mid = m["meeting_id"]
        out = self.c[5]
        for path in ("", "/minutes"):
            self.assertEqual(out.get(f"{V}/meetings/{mid}{path}").status_code,
                             404)
        for path in ("/enter", "/leave", "/end", "/notes", "/minutes",
                     "/minutes/send", "/admit", "/remove", "/deny"):
            r = out.post(f"{V}/meetings/{mid}{path}",
                         {"user_id": self.u[0].pk, "text": "hi"},
                         format="json")
            self.assertEqual(r.status_code, 404, path)
        self.assertEqual(out.patch(f"{V}/meetings/{mid}", {"title": "x"},
                                   format="json").status_code, 404)
        self.assertEqual(out.get(f"{V}/meetings").json()["meetings"], [])
        self.assertIn(APIClient().get(f"{V}/meetings/{mid}").status_code,
                      (401, 403))

    def test_waiting_room_lobby_then_admit(self):
        m = self.create()
        mid = m["meeting_id"]
        r = self.code_join(1, m["code"].lower().replace("-", " "))
        self.assertEqual(r.status_code, 202, r.content)
        lob = r.json()
        self.assertEqual(lob["my_state"], "waiting")
        for hidden in ("code", "people", "minutes_langs"):
            self.assertNotIn(hidden, lob)
        self.assertEqual(self.c[1].get(f"{V}/meetings/{mid}").status_code, 202)
        self.assertEqual(self.c[1].get(f"{V}/meetings/{mid}/minutes")
                         .status_code, 404)
        self.assertEqual(self.enter(1, mid).status_code, 403)
        host = self.c[0].get(f"{V}/meetings/{mid}").json()
        self.assertEqual(host["waiting"], 1)
        self.assertIn("waiting", [p["state"] for p in host["people"]])
        self.assertTrue(RtEvent.objects.filter(user=self.u[0],
                                               topic="meeting.state").exists())
        self.assertEqual(self.admit(mid, 1).status_code, 200)
        r = self.c[1].get(f"{V}/meetings/{mid}")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["my_state"], "admitted")

    def test_guest_does_not_see_the_waiting_list(self):
        m = self.create()
        self.bring_in(m, 1)
        self.code_join(2, m["code"])
        snap = self.c[1].get(f"{V}/meetings/{m['meeting_id']}").json()
        self.assertNotIn("waiting", [p["state"] for p in snap["people"]])
        self.assertEqual(snap["waiting"], 0)

    def test_waiting_room_off_goes_straight_in(self):
        m = self.create(waiting_room=False)
        r = self.code_join(1, m["code"])
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()["my_state"], "admitted")

    def test_host_only_actions(self):
        m = self.create()
        mid = m["meeting_id"]
        self.bring_in(m, 1)
        self.code_join(2, m["code"])
        g = self.c[1]
        for path in ("/admit", "/deny", "/remove", "/end", "/minutes",
                     "/minutes/send"):
            r = g.post(f"{V}/meetings/{mid}{path}", {"user_id": self.u[2].pk},
                       format="json")
            self.assertEqual(r.status_code, 403, path)
        self.assertEqual(g.patch(f"{V}/meetings/{mid}", {"title": "x"},
                                 format="json").status_code, 403)
        # the host cannot be removed by anyone
        self.assertEqual(self.c[0].post(f"{V}/meetings/{mid}/remove",
                                        {"user_id": self.u[0].pk},
                                        format="json").status_code, 404)

    def test_deny_and_remove_are_final(self):
        m = self.create()
        mid = m["meeting_id"]
        self.code_join(1, m["code"])
        self.assertEqual(self.c[0].post(f"{V}/meetings/{mid}/deny",
                                        {"user_id": self.u[1].pk},
                                        format="json").status_code, 200)
        self.assertEqual(self.code_join(1, m["code"]).status_code, 403)
        self.assertEqual(self.c[1].get(f"{V}/meetings/{mid}").status_code, 404)
        self.bring_in(m, 2)
        self.assertEqual(self.c[0].post(f"{V}/meetings/{mid}/remove",
                                        {"user_id": self.u[2].pk},
                                        format="json").status_code, 200)
        self.assertEqual(self.c[2].get(f"{V}/meetings/{mid}").status_code, 404)
        self.assertEqual(self.c[2].get(f"{V}/meetings/{mid}/minutes")
                         .status_code, 404)
        self.assertEqual(self.code_join(2, m["code"]).status_code, 403)
        self.assertTrue(RtEvent.objects.filter(user=self.u[2],
                                               topic="meeting.state").exists())

    def test_wrong_codes_are_rate_limited(self):
        m = self.create()
        for _ in range(M.CODE_TRIES):
            self.assertEqual(self.code_join(1, "ZZZ-2222").status_code, 404)
        # even the right code waits now
        self.assertEqual(self.code_join(1, m["code"]).status_code, 429)

    def test_block_with_host_refuses_neutrally(self):
        m = self.create()
        CircleMember.objects.create(user=self.u[0], peer_user=self.u[3],
                                    name="x", state="blocked", blocked=True,
                                    phone=self.u[3].phone)
        r = self.code_join(3, m["code"])
        self.assertEqual(r.status_code, 403)
        self.assertEqual(r.json()["code"], "unavailable")
        self.assertNotIn("block", r.json()["detail"].lower())

    def test_meeting_is_full_at_the_mesh_limit(self):
        m = self.create(waiting_room=False)
        for i in range(1, M.MAX_PEOPLE):
            u = User.objects.create_user(name="P%d" % i,
                                         phone="0174300%04d" % i,
                                         password="pw12345!")
            TeamMeetingParticipant.objects.create(
                meeting_id=m["meeting_id"], user=u, state="admitted")
        r = self.code_join(1, m["code"])
        self.assertEqual(r.status_code, 409)
        self.assertEqual(r.json()["code"], "full")

    def test_video_meeting_needs_the_hosts_video_plan(self):
        with mock.patch.object(G, "_video_gate",
                               return_value={"allowed": False}):
            r = self.c[0].post(f"{V}/meetings", {"title": "Client review",
                                                 "kind": "video"},
                               format="json")
        self.assertEqual(r.status_code, 402)
        self.assertFalse(TeamMeeting.objects.exists())


class MeetingCallTests(_Base):
    def test_call_is_a_group_call_room_with_a_leg_per_pair(self):
        m = self.create(waiting_room=False)
        mid = m["meeting_id"]
        self.bring_in(m, 1, 2)
        r = self.enter(1, mid)
        self.assertEqual(r.status_code, 409)              # host has not started
        self.assertEqual(r.json()["code"], "not_live")
        r = self.enter(0, mid)
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()["state"], "live")
        self.assertIsNone(r.json()["room_id"])             # alone: no call yet
        r = self.enter(1, mid)
        self.assertEqual(r.status_code, 200, r.content)
        room = r.json()["room_id"]
        self.assertIsNotNone(room)
        self.assertEqual(set(GroupCallMember.objects.filter(
            room_id=room, state="joined").values_list("user_id", flat=True)),
            {self.u[0].pk, self.u[1].pk})
        r = self.enter(2, mid)
        self.assertEqual(r.json()["room_id"], room)
        legs = CallRecord.objects.filter(room_id=room)
        pairs = {tuple(sorted((x.caller_id, x.callee_id))) for x in legs}
        a, b, c = (u.pk for u in self.u[:3])
        self.assertEqual(pairs, {tuple(sorted(p)) for p in
                                 [(a, b), (a, c), (b, c)]})
        # the group-call snapshot works for a meeting guest (no circle edge)
        snap = self.c[2].get(f"{V}/circle/group-calls/{room}")
        self.assertEqual(snap.status_code, 200)
        self.assertEqual(len(snap.json()["legs"]), 2)
        # removing someone ends their legs; the call goes on
        self.c[0].post(f"{V}/meetings/{mid}/remove", {"user_id": c},
                       format="json")
        self.assertFalse(CallRecord.objects.filter(room_id=room).filter(
            callee_id=c, state__in=G.LIVE_LEG).exists())
        self.assertFalse(CallRecord.objects.filter(room_id=room).filter(
            caller_id=c, state__in=G.LIVE_LEG).exists())
        # host ends: the room ends for everyone
        r = self.c[0].post(f"{V}/meetings/{mid}/end")
        self.assertEqual(r.json()["state"], "ended")
        self.assertFalse(CallRecord.objects.filter(
            room_id=room, state__in=G.LIVE_LEG).exists())
        self.assertEqual(self.enter(1, mid).status_code, 410)
        self.assertEqual(self.code_join(3, m["code"]).status_code, 410)

    def test_cancel_before_start(self):
        m = self.create()
        r = self.c[0].post(f"{V}/meetings/{m['meeting_id']}/end")
        self.assertEqual(r.json()["state"], "canceled")


class MeetingAiNotesTests(_Base):
    def test_notes_refused_while_ai_notes_off(self):
        m = self.create(waiting_room=False)
        mid = m["meeting_id"]
        self.enter(0, mid)
        r = self.note(0, mid, "hello")
        self.assertEqual(r.status_code, 409)
        self.assertEqual(r.json()["code"], "ai_off")
        # cannot be switched ON after the start (people were not told)
        r = self.c[0].patch(f"{V}/meetings/{mid}", {"ai_notes": True},
                            format="json")
        self.assertEqual(r.status_code, 409)
        self.assertFalse(TeamMeeting.objects.get(pk=mid).ai_notes)

    def test_notice_must_be_shown_before_entering(self):
        m = self.create(waiting_room=False)
        mid = m["meeting_id"]
        r = self.c[0].patch(f"{V}/meetings/{mid}", {"ai_notes": True},
                            format="json")
        self.assertTrue(r.json()["ai_notes"])
        self.assertIn("Nothing is recorded", r.json()["ai_notice"])
        r = self.enter(0, mid)
        self.assertEqual(r.status_code, 409)
        self.assertEqual(r.json()["code"], "ai_notice")
        self.assertTrue(r.json()["notice"])
        self.assertEqual(TeamMeeting.objects.get(pk=mid).state, "scheduled")
        self.assertEqual(self.enter(0, mid, ai_notice_seen=True).status_code,
                         200)
        self.assertIsNotNone(TeamMeetingParticipant.objects.get(
            meeting_id=mid, user=self.u[0]).told_ai_at)

    def test_only_people_in_the_call_add_their_own_lines(self):
        mid = self.live_with_notes()
        self.assertEqual(self.note(1, mid, "  I will compare courier prices "
                                           "by Tuesday ").status_code, 201)
        line = TeamMeetingNote.objects.get()
        self.assertEqual(line.user, self.u[1])          # always the sender
        self.assertEqual(line.text, "I will compare courier prices by Tuesday")
        self.c[1].post(f"{V}/meetings/{mid}/leave")
        self.assertEqual(self.note(1, mid, "after leaving").status_code, 409)
        self.assertEqual(self.note(4, mid, "stranger").status_code, 404)
        # switching OFF is allowed any time and stops the notes
        self.c[0].patch(f"{V}/meetings/{mid}", {"ai_notes": False},
                        format="json")
        self.assertEqual(self.note(0, mid, "x").status_code, 409)


class MeetingMinutesTests(_Base):
    def ready(self):
        mid = self.live_with_notes()
        self.note(0, mid, "Sales are 86% of target")
        self.note(1, mid, "I will compare courier prices by Tuesday")
        self.c[0].post(f"{V}/meetings/{mid}/end")
        return mid

    def minutes(self, mid, cl=None):
        return (cl or self.c[0]).post(f"{V}/meetings/{mid}/minutes")

    def test_no_notes_no_charge(self):
        m = self.create()
        with mock.patch("core.ai.generate") as g:
            r = self.minutes(m["meeting_id"])
        self.assertEqual(r.status_code, 409)
        self.assertEqual(r.json()["charged"], 0)
        g.assert_not_called()

    def test_charged_once_then_reused(self):
        mid = self.ready()
        with mock.patch("core.ai.generate", side_effect=fake_ai()) as g, \
                mock.patch("core.billing.credit") as credit:
            r1 = self.minutes(mid)
            r2 = self.minutes(mid)
        self.assertEqual(r1.status_code, 201, r1.content)
        self.assertEqual(r1.json()["charged"], 3)
        self.assertTrue(r1.json()["ai_written"])
        self.assertEqual(r1.json()["tasks"][0]["who"], "Tanvir")
        self.assertIsNone(r1.json()["tasks"][1]["who"])
        self.assertEqual(r2.status_code, 200)
        self.assertEqual(r2.json()["charged"], 0)
        self.assertTrue(r2.json()["already"])
        self.assertEqual(g.call_count, 1)
        credit.assert_not_called()
        kw = g.call_args.kwargs
        self.assertIs(kw["user"], self.u[0])       # the host pays
        self.assertTrue(kw["pii"])
        self.assertEqual(kw["feature"], "meeting_minutes")
        self.assertIn("Tanvir: I will compare courier prices", kw["data"])
        self.assertEqual(TeamMeetingMinutes.objects.get().charged, 3)

    def test_cut_answer_is_refunded_and_can_retry(self):
        mid = self.ready()
        with mock.patch("core.ai.generate",
                        side_effect=fake_ai(GOOD[:60], truncated=True)), \
                mock.patch("core.billing.credit") as credit:
            r = self.minutes(mid)
        d = r.json()
        self.assertFalse(d["ok"])
        self.assertEqual(d["code"], "ai_cut")
        self.assertEqual((d["charged"], d["refunded"]), (0, 3))
        credit.assert_called_once()
        self.assertEqual(credit.call_args.args[2], 3)
        self.assertEqual(credit.call_args.kwargs["spend_ref"], "ref-1")
        self.assertEqual(TeamMeetingMinutes.objects.get().status, "failed")
        with mock.patch("core.ai.generate", side_effect=fake_ai()):
            self.assertEqual(self.minutes(mid).status_code, 201)

    def test_unusable_answer_is_refunded(self):
        mid = self.ready()
        with mock.patch("core.ai.generate",
                        side_effect=fake_ai("I could not do it")), \
                mock.patch("core.billing.credit") as credit:
            r = self.minutes(mid)
        self.assertEqual(r.json()["code"], "ai_unclear")
        self.assertEqual(r.json()["refunded"], 3)
        credit.assert_called_once()

    def test_ai_unavailable_is_honest_and_not_charged_again(self):
        mid = self.ready()
        with mock.patch("core.ai.generate",
                        side_effect=ai.AIUnavailable("credits")), \
                mock.patch("core.billing.credit") as credit:
            r = self.minutes(mid)
        self.assertEqual(r.status_code, 402)
        self.assertEqual(r.json()["charged"], 0)
        credit.assert_not_called()      # generate returned its own pre-charge

    def test_language_follows_the_user(self):
        mid = self.ready()
        bn = self.client_for(self.u[0], "bn")
        with mock.patch("core.ai.generate", side_effect=fake_ai()) as g:
            r = bn.post(f"{V}/meetings/{mid}/minutes")
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.json()["lang"], "bn")
        self.assertIn("Bangla", g.call_args.args[0])
        self.assertIn("AI-র লেখা", r.json()["ai_badge"])
        with mock.patch("core.ai.generate", side_effect=fake_ai()) as g:
            r = self.minutes(mid)                  # English client
        self.assertEqual(r.json()["lang"], "en")
        self.assertIn("in English", g.call_args.args[0])
        self.assertEqual(sorted(TeamMeetingMinutes.objects.values_list(
            "lang", flat=True)), ["bn", "en"])

    def test_participants_see_minutes_only_after_send_and_host_can_fix(self):
        mid = self.ready()
        with mock.patch("core.ai.generate", side_effect=fake_ai()):
            self.minutes(mid)
        self.assertIsNone(self.c[1].get(f"{V}/meetings/{mid}/minutes")
                          .json()["minutes"])
        r = self.c[0].patch(f"{V}/meetings/{mid}/minutes",
                            {"lang": "en", "decisions": ["Fixed decision"],
                             "tasks": [{"what": "Poster", "who": "Mitu"}]},
                            format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertTrue(r.json()["edited"])
        self.assertIsNone(r.json()["tasks"][0]["who"])   # Mitu was not there
        r = self.c[0].post(f"{V}/meetings/{mid}/minutes/send", {"lang": "en"},
                           format="json")
        self.assertTrue(r.json()["sent"])
        self.assertTrue(RtEvent.objects.filter(user=self.u[1],
                                               topic="meeting.minutes")
                        .exists())
        got = self.c[1].get(f"{V}/meetings/{mid}/minutes").json()["minutes"]
        self.assertEqual(got["decisions"], ["Fixed decision"])
        self.assertEqual(self.c[4].get(f"{V}/meetings/{mid}/minutes")
                         .status_code, 404)


class MeetingPriceTests(_Base):
    """Owner 24 Dec (mockup 05 yes): the minutes price is set through Profit
    Guard with >= 40 % worst-case margin and shown before use."""

    def ready(self):
        mid = self.live_with_notes()
        self.note(0, mid, "Sales are 86% of target")
        self.note(1, mid, "আমি মঙ্গলবারের মধ্যে কুরিয়ারের দাম তুলনা করব")
        self.c[0].post(f"{V}/meetings/{mid}/end")
        return mid

    def _worst_profit_pct(self, credits, worst_usd):
        from core.logic import plan_book as BOOK
        price_bdt = credits * BOOK.MIN_BDT_PER_CREDIT       # cheapest credit
        keep = price_bdt * BOOK.NET_PCT - price_bdt * BOOK.OVERHEAD_PCT
        cost = worst_usd * BOOK.SAFETY_USD_BDT
        return (keep - cost) / price_bdt

    def test_worst_case_keeps_40_percent_on_the_dearest_model(self):
        from core import ai_config as C
        from core import ai_prompt as P
        from core import views_meetings as VM
        m = TeamMeeting.objects.get(pk=self.ready())
        for lang in ("bn", "en"):
            for worst in (False, True):
                credits = VM.minutes_price(m, lang, worst=worst)
                system, prompt = VM._minutes_input(m, lang, worst=worst)
                # independent worst case: EVERY known price row (and the
                # unknown-model fallback), input counted high, output = cap +
                # the largest thinking headroom the default effort allows
                in_tok = (M.est_tokens(system) + M.est_tokens(prompt)
                          + M.PROMPT_SLACK_TOKENS)
                out_tok = M.MINUTES_OUT_TOKENS + ai._THINK_HEADROOM["low"]
                rows = list(C.DEFAULT_PRICES.values()) + [C.FALLBACK_PRICE]
                worst_usd = max(M.job_cost_usd(in_tok, out_tok, r) for r in rows)
                pct = self._worst_profit_pct(credits, worst_usd)
                self.assertGreaterEqual(pct, 0.40, (lang, worst, credits, worst_usd))
        # the worst-case line covers any real meeting
        self.assertLessEqual(VM.minutes_price(m, "bn"), VM.worst_price_any("bn"))
        self.assertGreater(M.est_tokens("অ" * 100), 100)   # Bangla counted high
        self.assertTrue(P.PII_TOKEN_NOTE)

    def test_price_follows_the_live_router(self):
        from core import ai_router as AR
        from core import views_meetings as VM
        m = TeamMeeting.objects.get(pk=self.ready())
        base = VM.minutes_price(m, "en")
        conf = AR.cfg()
        cheap = dict(conf, models=dict(conf["models"],
                                       anthropic_medium="claude-haiku-5-5",
                                       anthropic_strong="claude-haiku-5-5"))
        with mock.patch("core.ai_router.cfg", return_value=cheap):
            low = VM.minutes_price(m, "en")
        dear = dict(conf, effort=dict(conf["effort"], medium="max", strong="max"))
        with mock.patch("core.ai_router.cfg", return_value=dear):
            high = VM.minutes_price(m, "en")
        self.assertLessEqual(low, base)
        self.assertGreater(high, base)      # more thinking headroom = dearer
        from core import billing
        from core.logic import pricing
        floor = pricing.credit_cost("meeting_minutes", billing.cfg())
        self.assertGreaterEqual(low, floor)

    def test_price_is_shown_before_use(self):
        mid = self.ready()
        host = self.c[0].get(f"{V}/meetings/{mid}").json()
        p = host["minutes_price"]
        self.assertGreater(p["credits"], 0)
        self.assertLessEqual(p["credits"], p["max_credits"])
        self.assertEqual(p["balance"], 500)
        self.assertNotIn("minutes_price", self.c[1].get(f"{V}/meetings/{mid}").json())
        got = self.c[0].get(f"{V}/meetings/{mid}/minutes").json()
        self.assertEqual(got["minutes_price"]["credits"], p["credits"])
        self.assertNotIn("minutes_price",
                         self.c[1].get(f"{V}/meetings/{mid}/minutes").json())
        lst = self.c[0].get(f"{V}/meetings").json()
        self.assertGreaterEqual(lst["minutes_max_credits"], p["max_credits"])
        self.assertEqual(lst["max"], M.MAX_PEOPLE)

    def test_charged_exactly_the_shown_price(self):
        mid = self.ready()
        shown = self.c[0].get(f"{V}/meetings/{mid}").json()["minutes_price"]["credits"]
        with mock.patch("core.ai.generate", side_effect=fake_ai(charged=shown)) as g:
            r = self.c[0].post(f"{V}/meetings/{mid}/minutes",
                               {"expected_credits": shown}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        kw = g.call_args.kwargs
        self.assertEqual(kw["charge_action"], "meeting_minutes")
        self.assertEqual(kw["charge_min_credits"], shown)
        self.assertEqual(r.json()["charged"], shown)

    def test_never_above_the_shown_price(self):
        mid = self.ready()
        shown = self.c[0].get(f"{V}/meetings/{mid}").json()["minutes_price"]["credits"]
        with mock.patch("core.ai.generate") as g:
            r = self.c[0].post(f"{V}/meetings/{mid}/minutes",
                               {"expected_credits": shown - 1}, format="json")
        self.assertEqual(r.status_code, 409)
        self.assertEqual((r.json()["code"], r.json()["charged"]), ("price_changed", 0))
        self.assertEqual(r.json()["minutes_price"]["credits"], shown)
        g.assert_not_called()

    def test_not_enough_credits_never_calls_ai(self):
        mid = self.ready()
        User.objects.filter(pk=self.u[0].pk).update(ai_credits=1)
        with mock.patch("core.ai.generate") as g:
            r = self.c[0].post(f"{V}/meetings/{mid}/minutes")
        self.assertEqual(r.status_code, 402)
        self.assertEqual(r.json()["code"], "credits")
        self.assertEqual(r.json()["minutes_price"]["balance"], 1)
        g.assert_not_called()

    def test_generate_raises_the_charge_to_the_price(self):
        """ai.generate passes the price to billing.charge as min_credits."""
        import inspect
        src = inspect.getsource(ai.generate)
        self.assertIn('{"min_credits": int(charge_min_credits)}', src)


class MeetingHandTests(_Base):
    def hand(self, i, mid, up=True):
        return self.c[i].post(f"{V}/rt/send", {"topic": "meeting.hand",
                              "payload": {"meeting_id": mid, "up": up}},
                              format="json")

    def test_hand_reaches_everyone_inside_only(self):
        mid = self.live_with_notes()
        r = self.hand(1, mid)
        self.assertEqual(r.status_code, 201, r.content)
        ev = RtEvent.objects.filter(user=self.u[0], topic="meeting.hand").last()
        self.assertEqual((ev.payload["user_id"], ev.payload["up"],
                          ev.payload["meeting_id"]), (self.u[1].pk, True, mid))
        self.assertFalse(RtEvent.objects.filter(user=self.u[3],
                                                topic="meeting.hand").exists())
        self.assertEqual(self.hand(3, mid).status_code, 404)   # outsider
        self.assertEqual(self.hand(1, mid, up=False).json()["up"], False)


class MeshCapProofTests(SimpleTestCase):
    """Owner 24 Dec (mockup 05): the participant cap is the one the headless
    WebRTC mesh load test PROVED (tools/meshload, meshload.yml), never more.
    The committed evidence is tools/meshload/RESULT.json (artifact of the
    named CI run)."""

    def result(self):
        from pathlib import Path
        p = Path(__file__).resolve().parents[2] / "tools" / "meshload" / "RESULT.json"
        if not p.exists():
            self.fail("tools/meshload/RESULT.json missing (the cap needs its proof)")
        return json.loads(p.read_text(encoding="utf-8"))

    def test_cap_never_above_the_measured_proof(self):
        from core.logic import group_call as GC
        r = self.result()
        proven = int(r["proven_cap"])
        self.assertGreaterEqual(proven, 2)
        self.assertTrue(str(r.get("run") or "").isdigit(), "evidence names its CI run")
        self.assertLessEqual(GC.MAX_PEOPLE, proven)
        self.assertLessEqual(M.MAX_PEOPLE, proven)
        by = {int(x["people"]): x for x in r["results"]}
        for n, row in by.items():
            if n <= M.MAX_PEOPLE:
                self.assertTrue(row["pass"], (n, row.get("fails")))
        # the full-call texts name the same number
        self.assertIn(str(GC.MAX_PEOPLE), GC.FULL_EN)
        bn = str(GC.MAX_PEOPLE).translate(str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯"))
        self.assertIn(bn, GC.FULL_BN)

    def test_evidence_used_the_apps_media_and_a_weak_link(self):
        r = self.result()
        self.assertLessEqual(r["net"]["up_kbit"], 1500)
        rows = {int(x["people"]): x for x in r["results"]}
        self.assertEqual(rows[4]["video_kbps_per_leg"], 150)
        self.assertEqual(rows[6]["video_kbps_per_leg"], 80)
