"""mock07 + mock20 (owner mockups 07_job_alerts, 07_job_apply_cv,
20_job_reliefweb_card; board rows 27/28): server side.

Job alerts (core/career_alerts.py + manage.py career_alerts_tick):
  * the first check of a search is a BASELINE — nothing is pushed;
  * a new job is pushed ONCE (dedupe across runs, re-appearing jobs, slots);
  * jobs the source dates from before the alert are never "new";
  * rate limits: 5 alerts ON per user, 3 job pushes per user per day,
    MAX_CHECKS_PER_RUN per run, one run at a time (lock), once per slot;
  * quiet hours (user switch), flag career_plus, Friday slot for "weekly";
  * another user's searches never leak (list / patch / state / pushes).
ReliefWeb card: a ReliefWeb result keeps organisation, city and closing date.
No network: career_service.search is replaced by a fake board in memory.
"""
from datetime import datetime, timedelta
from datetime import timezone as dt_timezone
from unittest import mock

from django.core.cache import cache
from django.test import TestCase
from rest_framework.test import APIClient

from core import career_alerts as A
from core import career_service as S
from core import feature_flags as FF
from core.models import FeatureFlag, PaCollectionItem, User

V = "/api/v1"
UTC = dt_timezone.utc
# Thursday 24 Dec 2026, 10:00 Dhaka (04:00 UTC)
THU_10 = datetime(2026, 12, 24, 4, 0, tzinfo=UTC)


def flag(on=True):
    FF.ensure_seeded()
    FeatureFlag.objects.filter(key=S.FLAG).update(enabled_all=on, enabled_play=on)
    FF.invalidate()


def job(n, posted="", deadline="", source="Acme CI", loc="Dhaka"):
    return {"title": "Accountant %d" % n, "company": "Acme Foods Ltd",
            "url": "https://boards.greenhouse.io/acme/jobs/%d" % n, "location": loc,
            "posted": posted, "deadline": deadline, "source": source, "source_kind": "greenhouse"}


class FakeBoard:
    """career_service.search stand-in: per (user id, q) a list of jobs."""

    def __init__(self):
        self.jobs = {}
        self.calls = []

    def __call__(self, user, query="", location="", net=None, **kw):
        self.calls.append((user.pk, query, location))
        rows = list(self.jobs.get((user.pk, query), []))
        return {"jobs": rows, "sources": [{"id": "x", "label": "Acme CI", "kind": "greenhouse",
                                           "ok": True, "count": len(rows), "error": ""}]}


class AlertsBase(TestCase):
    def setUp(self):
        flag(True)
        cache.delete(A.LOCK_KEY)
        self.a = User.objects.create_user(name="Rahim", phone="01710007001", password="pw12345!")
        self.b = User.objects.create_user(name="Karim", phone="01710007002", password="pw12345!")
        self.board = FakeBoard()
        p = mock.patch.object(S, "search", side_effect=self.board)
        p.start()
        self.addCleanup(p.stop)
        self.push = mock.Mock(return_value=1)

    def tearDown(self):
        FF.invalidate()

    def search(self, user, q="accountant", loc="Dhaka", alert=True, freq="daily"):
        return PaCollectionItem.objects.create(user=user, collection=A.SEARCHES, data={
            "q": q, "loc": loc, "alert": alert, "freq": freq, "saved_at": "2026-12-24"})

    def run_at(self, when):
        return A.run(now=when, push_fn=self.push)


class BaselineDedupeTests(AlertsBase):
    def test_first_check_is_baseline_nothing_pushed(self):
        s = self.search(self.a)
        self.board.jobs[(self.a.pk, "accountant")] = [job(1), job(2)]
        st = self.run_at(THU_10)
        self.assertEqual((st["baseline"], st["checked"], st["pushed"]), (1, 0, 0))
        self.push.assert_not_called()
        state = A.states(self.a)[s.id].data
        self.assertEqual(len(state["seen"]), 2)
        self.assertEqual(state["last_new"], 0)

    def test_new_job_pushes_once_then_never_again(self):
        self.search(self.a)
        self.board.jobs[(self.a.pk, "accountant")] = [job(1)]
        self.run_at(THU_10)                                   # baseline
        self.board.jobs[(self.a.pk, "accountant")] = [job(1), job(2), job(3)]
        fri = THU_10 + timedelta(days=1)                      # Friday 10:00 Dhaka
        st = self.run_at(fri)
        self.assertEqual((st["checked"], st["new"], st["pushed"]), (1, 2, 1))
        args = self.push.call_args[0]
        self.assertEqual(args[0], self.a)
        self.assertEqual(args[1], "job_alert")
        self.assertEqual(args[2], "২টি নতুন accountant চাকরি, Dhaka")
        self.assertEqual(args[3], "2 new accountant jobs, Dhaka")
        self.assertIn("Accountant 2", args[5])
        self.assertEqual(self.push.call_args[1]["data"]["route"], "career/alerts")
        # same slot again: not due -> no read, no push
        calls = len(self.board.calls)
        self.run_at(fri + timedelta(hours=3))
        self.assertEqual(len(self.board.calls), calls)
        # next day, same jobs -> read, nothing new
        st = self.run_at(fri + timedelta(days=1))
        self.assertEqual((st["checked"], st["pushed"]), (1, 0))
        # job 2 disappears and comes back (or shows up on another source) -> still not new
        self.board.jobs[(self.a.pk, "accountant")] = [job(1), job(3)]
        self.run_at(fri + timedelta(days=2))
        self.board.jobs[(self.a.pk, "accountant")] = [job(1), dict(job(2), source="Other"), job(3)]
        st = self.run_at(fri + timedelta(days=3))
        self.assertEqual(st["pushed"], 0)
        self.assertEqual(self.push.call_count, 1)

    def test_old_jobs_are_not_new(self):
        self.search(self.a)
        self.board.jobs[(self.a.pk, "accountant")] = [job(1)]
        self.run_at(THU_10)
        # a board added later lists jobs published months ago + one today
        self.board.jobs[(self.a.pk, "accountant")] = [
            job(1), job(7, posted="2026-09-01"), job(8, posted="2026-12-25")]
        st = self.run_at(THU_10 + timedelta(days=1))
        self.assertEqual((st["new"], st["pushed"]), (1, 1))
        self.assertIn("Accountant 8", self.push.call_args[0][5])
        self.assertNotIn("Accountant 7", self.push.call_args[0][5])

    def test_switch_off_forgets_baseline(self):
        s = self.search(self.a)
        self.board.jobs[(self.a.pk, "accountant")] = [job(1)]
        self.run_at(THU_10)
        A.set_alert(self.a, s.id, alert=False)
        self.assertNotIn(s.id, A.states(self.a))
        self.board.jobs[(self.a.pk, "accountant")] = [job(1), job(2)]
        self.assertEqual(self.run_at(THU_10 + timedelta(days=1))["users"], 0)  # off: never read
        A.set_alert(self.a, s.id, alert=True)
        st = self.run_at(THU_10 + timedelta(days=1, hours=1))
        self.assertEqual((st["baseline"], st["pushed"]), (1, 0))   # fresh baseline, no flood

    def test_deleted_search_state_is_removed(self):
        s = self.search(self.a)
        self.run_at(THU_10)
        s.delete()
        self.assertEqual(self.run_at(THU_10 + timedelta(days=1))["orphans"], 1)
        self.assertFalse(PaCollectionItem.objects.filter(collection=A.STATE).exists())


class ScheduleTests(AlertsBase):
    def test_daily_slot_is_9am_dhaka(self):
        early = datetime(2026, 12, 24, 2, 0, tzinfo=UTC)     # 08:00 Dhaka
        self.assertEqual(A.local(A.slot_for("daily", early)).day, 23)
        self.assertEqual(A.local(A.slot_for("daily", THU_10)).hour, 9)
        self.assertEqual(A.local(A.slot_for("daily", THU_10)).day, 24)

    def test_weekly_slot_is_friday(self):
        s = A.local(A.slot_for("weekly", THU_10))
        self.assertEqual((s.weekday(), s.day, s.hour), (4, 18, 9))
        fri = A.local(A.slot_for("weekly", THU_10 + timedelta(days=1)))
        self.assertEqual((fri.weekday(), fri.day), (4, 25))

    def test_baseline_before_9_is_checked_at_9_same_day(self):
        self.search(self.a)
        early = datetime(2026, 12, 24, 0, 30, tzinfo=UTC)    # 06:30 Dhaka (quiet off)
        A.set_prefs(self.a, {"quiet": False})
        self.board.jobs[(self.a.pk, "accountant")] = [job(1)]
        self.assertEqual(self.run_at(early)["baseline"], 1)
        self.board.jobs[(self.a.pk, "accountant")] = [job(1), job(2)]
        self.assertEqual(self.run_at(early + timedelta(hours=1))["checked"], 0)  # 07:30: not due
        self.assertEqual(self.run_at(early + timedelta(hours=3))["pushed"], 1)   # 09:30

    def test_weekly_search_waits_for_friday(self):
        self.search(self.a, freq="weekly")
        self.board.jobs[(self.a.pk, "accountant")] = [job(1)]
        self.run_at(THU_10 - timedelta(days=2))               # Tuesday baseline
        self.board.jobs[(self.a.pk, "accountant")] = [job(1), job(2)]
        self.assertEqual(self.run_at(THU_10)["checked"], 0)  # Thursday: not yet
        self.assertEqual(self.run_at(THU_10 + timedelta(days=1))["pushed"], 1)  # Friday

    def test_quiet_hours_hold_until_morning(self):
        self.search(self.a)
        night = datetime(2026, 12, 24, 17, 0, tzinfo=UTC)    # 23:00 Dhaka
        st = self.run_at(night)
        self.assertEqual((st["quiet"], st["baseline"]), (1, 0))
        A.set_prefs(self.a, {"quiet": False})
        self.assertEqual(self.run_at(night)["baseline"], 1)

    def test_flag_off_reads_nothing(self):
        self.search(self.a)
        flag(False)
        st = self.run_at(THU_10)
        self.assertEqual((st["flag_off"], st["baseline"]), (1, 0))
        self.assertEqual(self.board.calls, [])


class RateLimitTests(AlertsBase):
    def test_three_pushes_per_user_per_day(self):
        qs = ["q%d" % i for i in range(5)]
        for q in qs:
            self.search(self.a, q=q)
            self.board.jobs[(self.a.pk, q)] = [dict(job(1), url="https://x.test/%s/1" % q)]
        self.run_at(THU_10)
        for q in qs:
            self.board.jobs[(self.a.pk, q)].append(dict(job(2), url="https://x.test/%s/2" % q))
        st = self.run_at(THU_10 + timedelta(days=1))
        self.assertEqual((st["checked"], st["pushed"], st["capped"]), (5, 3, 2))
        self.assertEqual(self.push.call_count, 3)

    def test_max_checks_per_run(self):
        for q in ("a", "b", "c"):
            self.search(self.a, q=q)
        with mock.patch.object(A, "MAX_CHECKS_PER_RUN", 2):
            st = self.run_at(THU_10)
        self.assertEqual(st["baseline"], 2)
        self.assertEqual(len(self.board.calls), 2)
        self.assertEqual(self.run_at(THU_10 + timedelta(minutes=5))["baseline"], 1)  # the rest next run

    def test_only_five_alerts_on(self):
        c = APIClient()
        c.force_authenticate(self.a)
        for i in range(5):
            self.assertEqual(c.post(V + "/career/alerts", {"q": "q%d" % i}, format="json").status_code, 201)
        r = c.post(V + "/career/alerts", {"q": "q6"}, format="json")
        self.assertEqual((r.status_code, r.json()["error"]), (400, "alerts_limit"))
        off = self.search(self.a, q="off", alert=False)
        r = c.patch(V + "/career/alerts/%d" % off.id, {"alert": True}, format="json")
        self.assertEqual(r.status_code, 400)
        # even a hand-edited 6th ON row is never read
        self.search(self.a, q="sneaky")
        self.run_at(THU_10)
        self.assertEqual(len(self.board.calls), 5)

    def test_one_run_at_a_time(self):
        self.search(self.a)
        cache.add(A.LOCK_KEY, "busy", 60)
        try:
            self.assertEqual(self.run_at(THU_10)["locked"], 1)
            self.assertEqual(self.board.calls, [])
        finally:
            cache.delete(A.LOCK_KEY)


class PrivacyTests(AlertsBase):
    def test_other_users_searches_never_leak(self):
        sa = self.search(self.a, q="accountant")
        sb = self.search(self.b, q="secret-b-role", loc="Sylhet")
        ca, cb = APIClient(), APIClient()
        ca.force_authenticate(self.a)
        cb.force_authenticate(self.b)
        la = ca.get(V + "/career/alerts").json()
        self.assertEqual([s["id"] for s in la["searches"]], [sa.id])
        self.assertNotIn("secret-b-role", str(la))
        # A cannot read, switch or re-time B's search (404, not 403)
        self.assertEqual(ca.patch(V + "/career/alerts/%d" % sb.id, {"alert": False},
                                  format="json").status_code, 404)
        sb.refresh_from_db()
        self.assertTrue(sb.data["alert"])
        # the run reads each search AS its owner and pushes only to its owner
        self.board.jobs[(self.a.pk, "accountant")] = [job(1)]
        self.board.jobs[(self.b.pk, "secret-b-role")] = [job(9)]
        self.run_at(THU_10)
        self.assertIn((self.a.pk, "accountant", "Dhaka"), self.board.calls)
        self.assertIn((self.b.pk, "secret-b-role", "Sylhet"), self.board.calls)
        self.assertNotIn((self.a.pk, "secret-b-role", "Sylhet"), self.board.calls)
        self.board.jobs[(self.a.pk, "accountant")] = [job(1), job(2)]
        self.board.jobs[(self.b.pk, "secret-b-role")] = [job(9), job(10)]
        self.run_at(THU_10 + timedelta(days=1))
        by_user = {c[0][0].pk: c[0][3] for c in self.push.call_args_list}
        self.assertEqual(set(by_user), {self.a.pk, self.b.pk})
        self.assertNotIn("secret-b-role", by_user[self.a.pk])
        self.assertIn("secret-b-role", by_user[self.b.pk])
        # state rows belong to their owner
        self.assertEqual(set(A.states(self.a)), {sa.id})
        self.assertEqual(set(A.states(self.b)), {sb.id})

    def test_state_and_prefs_are_not_client_collections(self):
        from core.views import GENERIC_COLLECTIONS
        self.assertNotIn(A.STATE, GENERIC_COLLECTIONS)
        self.assertNotIn(A.PREFS, GENERIC_COLLECTIONS)
        self.assertIn(A.SEARCHES, GENERIC_COLLECTIONS)


class ApiTests(AlertsBase):
    def setUp(self):
        super().setUp()
        self.c = APIClient()
        self.c.force_authenticate(self.a)

    def test_create_patch_prefs_and_list(self):
        r = self.c.post(V + "/career/alerts", {"q": "accountant", "loc": "Dhaka"}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        sid = r.json()["id"]
        self.assertEqual((r.json()["alert"], r.json()["freq"]), (True, "daily"))
        r = self.c.patch(V + "/career/alerts/%d" % sid, {"freq": "weekly"}, format="json")
        self.assertEqual(r.json()["freq"], "weekly")
        r = self.c.post(V + "/career/alerts/prefs", {"quiet": False, "deadline_remind": False}, format="json")
        self.assertEqual(r.json(), {"quiet": False, "deadline_remind": False})
        out = self.c.get(V + "/career/alerts").json()
        self.assertEqual(out["prefs"], {"quiet": False, "deadline_remind": False})
        self.assertEqual(out["limits"]["active"], 5)
        self.assertEqual(out["schedule"]["hour"], 9)
        s = out["searches"][0]
        self.assertEqual((s["q"], s["loc"], s["last_checked"], s["new_today"]), ("accountant", "Dhaka", "", 0))
        self.assertEqual(self.c.post(V + "/career/alerts", {"q": " "}, format="json").status_code, 400)
        self.assertEqual(self.c.patch(V + "/career/alerts/999999", {"alert": True},
                                      format="json").status_code, 404)

    def test_last_checked_and_new_today_shown(self):
        s = self.search(self.a)
        self.board.jobs[(self.a.pk, "accountant")] = [job(1)]
        self.run_at(THU_10)
        self.board.jobs[(self.a.pk, "accountant")] = [job(1), job(2), job(3), job(4)]
        fri = THU_10 + timedelta(days=1)
        self.run_at(fri)
        row = [x for x in A.list_alerts(self.a, now=fri + timedelta(hours=2))["searches"] if x["id"] == s.id][0]
        self.assertEqual((row["new_today"], row["last_new"]), (3, 3))
        self.assertTrue(row["last_checked"].startswith("2026-12-25T04:00"))
        nxt = [x for x in A.list_alerts(self.a, now=fri + timedelta(days=1))["searches"] if x["id"] == s.id][0]
        self.assertEqual(nxt["new_today"], 0)          # "today" is the Dhaka day

    def test_flag_off_refuses(self):
        flag(False)
        self.assertEqual(self.c.get(V + "/career/alerts").status_code, 403)
        self.assertEqual(self.c.post(V + "/career/alerts", {"q": "x"}, format="json").status_code, 403)


class MessageAndWiringTests(TestCase):
    def test_bangla_message_with_closing_date(self):
        now = THU_10
        m = A.build_message("অ্যাকাউন্ট্যান্ট", "ঢাকা",
                            [job(1, deadline="2026-12-24"), job(2, deadline="2027-01-10"), job(3)], now)
        self.assertEqual(m["title"]["bn"], "৩টি নতুন অ্যাকাউন্ট্যান্ট চাকরি, ঢাকা")
        self.assertEqual(m["body"]["bn"], "একটির শেষ তারিখ ২৪ ডিসেম্বর")
        self.assertEqual(m["body"]["en"], "One closes on 24 Dec")
        one = A.build_message("officer", "", [job(5)], now)
        self.assertEqual(one["title"]["en"], "1 new officer job")
        self.assertEqual(one["body"]["bn"], "Accountant 5 · Acme Foods Ltd")

    def test_push_kind_and_cron_job_registered(self):
        from django.core.management import get_commands
        from core import ops_health as H
        from core import push
        self.assertIn("job_alert", push.KINDS)
        self.assertEqual(push.CHANNELS["job_alert"], "alerts")
        self.assertIn("job_alert", push.TTL_S)
        self.assertIn("career_alerts_tick", H.JOB_BY_NAME)
        self.assertIn("career_alerts_tick", get_commands())
        self.assertIn("career_alerts_tick", H.render_cron_file())

    def test_command_runs_clean(self):
        import io
        from django.core.management import call_command
        out = io.StringIO()
        call_command("career_alerts_tick", stdout=out)
        self.assertIn("career_alerts_tick", out.getvalue())


class ReliefWebCardTests(TestCase):
    """mock20: the card shows "Source: ReliefWeb", organisation, city and the
    closing date — all from the ReliefWeb adapter (no description copied)."""

    def setUp(self):
        flag(True)
        self.u = User.objects.create_user(name="R", phone="01710007003", password="pw12345!")

    def test_reliefweb_result_has_card_fields(self):
        from core import world_service as WS
        doc = {"data": [{"id": 1, "fields": {
            "title": "Protection Officer", "url": "https://reliefweb.int/node/1",
            "url_alias": "https://reliefweb.int/job/1/protection-officer",
            "source": [{"name": "UNHCR"}], "city": [{"name": "Cox's Bazar"}],
            "country": [{"name": "Bangladesh"}], "body": "LONG DESCRIPTION NOT COPIED",
            "date": {"created": "2026-12-20T00:00:00+00:00", "closing": "2027-01-10T00:00:00+00:00"}}}]}
        import json

        def fake(method, url, *a, **kw):
            return 200, json.dumps(doc).encode()
        with mock.patch("core.integrations.is_enabled", side_effect=lambda s: s == "jobs_reliefweb"), \
                mock.patch("core.integrations.get", return_value={"appname": "assisto-bd-test"}), \
                mock.patch.object(WS, "_fetch", side_effect=fake):
            cache.clear()
            out = S.search(self.u, "protection officer zz-mock20")
        j = [x for x in out["jobs"] if x["source"] == "ReliefWeb"][0]
        self.assertEqual((j["company"], j["location"], j["deadline"]), ("UNHCR", "Cox's Bazar", "2027-01-10"))
        self.assertEqual(j["source_kind"], "reliefweb")
        self.assertNotIn("LONG DESCRIPTION", json.dumps(out))
