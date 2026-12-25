"""mock-01-21 — owner mockups 01 (rider points, shared trip plan) and 21
(the "as of / from where" line) — board row 41. Made-up people and data only.
"""
from datetime import date, timedelta
from unittest import mock

from django.test import SimpleTestCase, TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from core import train_data
from core import train_engine as TE
from core import train_points as TP
from core import train_service as TS
from core import train_source as SRC
from core import travel_shared as TSH
from core.models import (CircleMember, SharedTripChange, SharedTripMember, TrainCheckin,
                         TrainPing, TrainPointLedger, TrainShare, User)

V = "/api/v1"
NO = "771"                       # Rangpur Express: Dhaka 09:10 -> Rangpur 19:00
DAY = date(2026, 11, 3)          # a Tuesday
IBRAHIMABAD = "ibrahimabad"
BOGURA = "bogura"


def _at(minutes):
    return SRC.times(SRC.train(NO), DAY)[0] + timedelta(minutes=minutes)


def _user(i, name=""):
    return User.objects.create_user(name=name, phone="+8801711%06d" % i, password="x" * 10,
                                    language="en")


def _edge(a, b):
    return CircleMember.objects.create(user=a, peer_user=b, name=b.name, phone=b.phone,
                                       state="accepted", relation="friend")


class _TrainBase(TestCase):
    @classmethod
    def setUpTestData(cls):
        train_data.load()

    def setUp(self):
        from django.core.cache import cache
        cache.clear()
        TE.STORE.delete(TE.live_key(NO))
        self.t = SRC.train(NO)


# ============================================================ 01 rider points
class RiderPointsTests(_TrainBase):
    def setUp(self):
        super().setUp()
        self.a, self.b, self.c = _user(1, "Mitu"), _user(2, "Rina"), _user(3, "Sakib")
        self.st = SRC.stations()[IBRAHIMABAD]

    def ci(self, u, near=True, minutes=125, far=False):
        lat, lng = self.st["lat"], self.st["lng"]
        if far:
            lat += 0.5                                       # ~55 km away
        elif not near:
            lat += 0.045
        return TE.checkin(u, self.t, DAY, IBRAHIMABAD, "reached", _at(minutes).isoformat(),
                          lat, lng, 20, now=_at(minutes) + timedelta(seconds=30))

    def test_confirmed_checkin_gives_10_with_the_station_on_my_line(self):
        self.ci(self.a)
        r = self.ci(self.b, near=False, minutes=127)
        self.assertEqual(r["points"], 10)
        page = TP.page(self.a)
        self.assertEqual(page["points"], 10)
        row = page["history"][0]
        self.assertEqual((row["kind"], row["points"], row["no"]), ("checkin_match", 10, NO))
        self.assertEqual(row["st_en"], self.st["en"])
        self.assertTrue(row["name_en"])
        self.assertFalse(page["money"])

    def test_alone_unconfirmed_checkin_gives_nothing(self):
        r = self.ci(self.a, near=False)
        self.assertEqual((r["status"], r["points"]), ("pending", 0))
        self.assertEqual(TP.balance(self.a), 0)
        self.assertEqual(TP.page(self.a)["history"], [])

    def test_far_checkin_is_listed_as_not_counted_with_zero(self):
        r = self.ci(self.a, far=True)
        self.assertEqual((r["status"], r["reason"]), ("rejected", "far_from_station"))
        h = TP.page(self.a)["history"]
        self.assertEqual(len(h), 1)
        self.assertEqual((h[0]["kind"], h[0]["points"], h[0]["why"]), ("checkin_far", 0, "far"))
        self.assertEqual(TP.balance(self.a), 0)

    def test_shared_text_points_only_when_applied_and_once(self):
        msg = "Rangpur Express (771) left Bogura at 3:40 PM, late 4 min"
        _, body = TE.share_text(self.a, msg, now=_at(395))
        self.assertEqual(body["status"], "pending")
        self.assertNotIn("points", body)
        self.assertEqual(TP.balance(self.a), 0)
        _, body = TE.share_text(self.b, "771 Bogra chere geche 15:42, 6 min let", now=_at(396))
        self.assertTrue(body["applied"])
        self.assertEqual(body["points"], TP.TEXT_POINTS)
        row = TrainPointLedger.objects.get(user=self.b)
        self.assertEqual((row.reason, row.detail["st_en"]), ("text_match", SRC.stations()[BOGURA]["en"]))
        # the same reply again: no more points
        _, body = TE.share_text(self.b, "771 Bogra chere geche 15:42, 6 min let", now=_at(397))
        self.assertEqual(TP.balance(self.b), TP.TEXT_POINTS)

    def _share(self, user, minutes, accepted=60, rejected=0, trust=None):
        sh = TrainShare.objects.create(user=user, train_no=NO, service_date=DAY,
                                       status="active", ends_at=_at(900),
                                       accepted=accepted, rejected=rejected)
        trip = TE.trip_for_share(sh)
        if trust is not None:
            trip.trust = trust
            trip.save(update_fields=["trust"])
        ch = TE.stops(self.t)[0]["ch"]
        for m in (0, minutes // 2, minutes):
            TrainPing.objects.create(trip=trip, at=_at(m), lat=23.7, lng=90.4, chainage=ch + m)
        return sh

    def test_live_share_points_follow_verified_minutes_once(self):
        sh = self._share(self.a, 190)                       # 3 h 10 min
        TS.stop_share(sh)
        row = TrainPointLedger.objects.get(user=self.a)
        self.assertEqual((row.reason, row.points, row.detail["min"], row.detail["no"]),
                         ("live_share", 40, 190, NO))
        sh.refresh_from_db()
        TS.stop_share(sh)                                   # already ended
        self.assertEqual(TP.award_share(sh), 0)             # idempotent
        self.assertEqual(TP.balance(self.a), 40)

    def test_live_share_rules(self):
        self.assertEqual(TP.live_share_points(44), 0)
        self.assertEqual(TP.live_share_points(45), 10)
        self.assertEqual(TP.live_share_points(190), 40)
        self.assertEqual(TP.live_share_points(600), TP.LIVE_MAX)

    def test_no_live_points_when_the_crowd_stopped_trusting_or_mostly_refused(self):
        TS.stop_share(self._share(self.a, 190, trust=0.3))
        TS.stop_share(self._share(self.b, 190, accepted=20, rejected=40))
        TS.stop_share(self._share(self.c, 190, accepted=3))
        self.assertFalse(TrainPointLedger.objects.exists())

    def test_expired_share_still_earns_before_purge(self):
        sh = self._share(self.a, 100)
        TS.purge(sh.ends_at + timedelta(minutes=1), __import__("collections").Counter())
        self.assertEqual(TrainPointLedger.objects.get(user=self.a).points, 20)
        self.assertFalse(TrainShare.objects.exists())

    def test_daily_cap_counts_positive_points_only(self):
        TrainPointLedger.objects.create(user=self.a, points=45, reason="live_share")
        TrainPointLedger.objects.create(user=self.a, points=-100, reason="redeem")
        self.assertEqual(TP.award(self.a, 10, "checkin_match"), 5)   # cap 50
        self.assertEqual(TP.award(self.a, 10, "checkin_match"), 0)

    def test_redeem_whole_blocks_into_ai_credits_once(self):
        TrainPointLedger.objects.create(user=self.a, points=185, reason="live_share")
        before = User.objects.get(pk=self.a.pk).ai_credits
        cl = APIClient()
        cl.force_authenticate(self.a)
        r = cl.post(V + "/train/points/redeem", {}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual((r.json()["spent"], r.json()["credits"], r.json()["points"]), (100, 10, 85))
        self.assertEqual(User.objects.get(pk=self.a.pk).ai_credits, before + 10)
        r = cl.post(V + "/train/points/redeem", {}, format="json")
        self.assertEqual((r.status_code, r.json()["reason"]), (400, "not_enough_points"))
        self.assertEqual(User.objects.get(pk=self.a.pk).ai_credits, before + 10)
        page = cl.get(V + "/train/points/mine").json()
        self.assertEqual((page["points"], page["can_redeem"]), (85, False))
        self.assertEqual(page["rate"], {"points": 100, "credits": 10})
        self.assertEqual(page["history"][0]["kind"], "redeem")

    def test_redeem_is_capped_at_50_credits_a_month(self):
        TrainPointLedger.objects.create(user=self.a, points=1000, reason="live_share")
        code, body = TP.redeem(self.a)
        self.assertEqual((code, body["spent"], body["credits"], body["month_left"]), (200, 500, 50, 0))
        code, body = TP.redeem(self.a, lang="bn")
        self.assertEqual((code, body["reason"]), (409, "month_cap"))
        self.assertIn("৫০", body["detail"])
        self.assertEqual(TP.balance(self.a), 500)                     # points kept
        page = TP.page(self.a)
        self.assertEqual((page["can_redeem"], page["month_left"], page["month_cap"]), (False, 0, 50))
        # last month's redeems do not count against this month
        TrainPointLedger.objects.filter(user=self.a, reason="redeem").update(
            created_at=timezone.now() - timedelta(days=40))
        self.assertEqual(TP.redeem(self.a)[1]["credits"], 50)

    def test_partial_month_left_gives_whole_blocks_only(self):
        TrainPointLedger.objects.create(user=self.a, points=300, reason="live_share")
        TrainPointLedger.objects.create(user=self.a, points=-400, reason="redeem",
                                        detail={"credits": 40})
        TrainPointLedger.objects.create(user=self.a, points=400, reason="live_share")
        code, body = TP.redeem(self.a)
        self.assertEqual((code, body["credits"], body["spent"]), (200, 10, 100))

    def test_redeem_goes_through_profit_guard(self):
        TrainPointLedger.objects.create(user=self.a, points=200, reason="live_share")
        before = User.objects.get(pk=self.a.pk).ai_credits
        over = {"state": "over", "over": True, "near": False, "ok": False}
        with mock.patch("core.billing.guard_state", return_value=over) as g:
            code, body = TP.redeem(self.a)
        g.assert_called()
        self.assertEqual((code, body["reason"]), (409, "guard_paused"))
        self.assertEqual(TP.balance(self.a), 200)                     # nothing spent
        self.assertEqual(User.objects.get(pk=self.a.pk).ai_credits, before)
        with mock.patch("core.billing.guard_state", side_effect=RuntimeError("db")):
            self.assertEqual(TP.redeem(self.a)[1]["reason"], "guard_paused")   # unknown = paused
        ok = {"state": "near", "over": False, "near": True, "ok": False}
        with mock.patch("core.billing.guard_state", return_value=ok) as g:
            code, body = TP.redeem(self.a)
        g.assert_called()
        self.assertEqual((code, body["credits"]), (200, 20))
        self.assertEqual(User.objects.get(pk=self.a.pk).ai_credits, before + 20)
        row = TrainPointLedger.objects.get(user=self.a, reason="redeem")
        self.assertEqual(row.detail["guard"], "near")

    def test_real_profit_guard_with_revenue_keeps_the_company_in_profit(self):
        """The REAL guard (trailing DailyLedger rows -> billing.guard_state):
        cost over the cap -> paused; cost well under -> converted."""
        from core import billing
        from core.logic import profit_guard as PG
        TrainPointLedger.objects.create(user=self.a, points=200, reason="live_share")
        rev = {PG.REVENUE_SOURCES[0]: 1000.0}

        def rows(cost):
            return [{"revenue_by_source": rev, "variable_cost_by_type": {PG.COST_TYPES[0]: cost}}]
        with mock.patch("core.billing._trailing_rows", return_value=rows(950.0)):
            self.assertTrue(billing.guard_state()["over"])
            self.assertEqual(TP.redeem(self.a)[1]["reason"], "guard_paused")
        self.assertEqual(TP.balance(self.a), 200)
        with mock.patch("core.billing._trailing_rows", return_value=rows(10.0)):
            self.assertTrue(billing.guard_state()["ok"])
            self.assertEqual(TP.redeem(self.a)[1]["credits"], 20)

    def test_page_this_month_and_only_my_lines(self):
        TrainPointLedger.objects.create(user=self.a, points=60, reason="live_share")
        old = TrainPointLedger.objects.create(user=self.a, points=125, reason="checkin_match")
        TrainPointLedger.objects.filter(pk=old.pk).update(
            created_at=timezone.now() - timedelta(days=70))
        TrainPointLedger.objects.create(user=self.b, points=10, reason="checkin_match",
                                        detail={"st_en": "Bogura"})
        cl = APIClient()
        cl.force_authenticate(self.a)
        page = cl.get(V + "/train/points/mine").json()
        self.assertEqual((page["points"], page["month"], page["can_redeem"]), (185, 60, True))
        self.assertEqual(len(page["history"]), 2)
        self.assertNotIn("Bogura", str(page))
        # the old endpoint keeps its exact contract
        self.assertEqual(cl.get(V + "/train/points").json(),
                         {"ok": True, "points": 185, "money": False})

    def test_train_and_station_words_fade_after_30_days(self):
        r = TrainPointLedger.objects.create(user=self.a, points=10, reason="checkin_match",
                                            detail={"no": NO, "st_en": "Bogura"})
        TrainPointLedger.objects.filter(pk=r.pk).update(
            created_at=timezone.now() - timedelta(days=TP.DETAIL_KEEP_DAYS + 1))
        TE.purge()
        r.refresh_from_db()
        self.assertEqual((r.detail, r.points), ({}, 10))

    def test_points_pages_need_a_login(self):
        cl = APIClient()
        self.assertIn(cl.get(V + "/train/points/mine").status_code, (401, 403))
        self.assertIn(cl.post(V + "/train/points/redeem").status_code, (401, 403))

    def test_checkin_rows_still_hold_no_position(self):
        names = {f.name for f in TrainPointLedger._meta.get_fields()}
        self.assertFalse(names & {"lat", "lng", "service_date", "amount", "cash"})
        names = {f.name for f in TrainCheckin._meta.get_fields()}
        self.assertFalse(names & {"lat", "lng", "acc"})


# ============================================================ 21 as-of line
class AsOfTests(_TrainBase):
    def test_asof_kinds(self):
        self.assertEqual(TE.asof_of({"mode": "timetable"}), {"kind": "timetable", "at": None, "n": 0})
        self.assertEqual(TE.asof_of({"mode": "predicted", "src": "learned"})["kind"], "predicted")
        r = {"mode": "live", "src": "gps", "contributors": 3,
             "freshness": {"updated_at": "2026-11-03T08:10:00+00:00"}}
        self.assertEqual(TE.asof_of(r), {"kind": "gps", "at": "2026-11-03T08:10:00+00:00", "n": 3})
        r = {"mode": "reported", "src": "text", "contributors": 1,
             "freshness": {"updated_at": "2026-11-03T07:55:00+00:00"}}
        self.assertEqual(TE.asof_of(r)["kind"], "text")
        self.assertEqual(TE.asof_of(dict(r, src="checkin"))["kind"], "checkin")
        self.assertEqual(TE.asof_of(dict(r, src="cell", mode="live"))["kind"], "cell")

    def test_live_view_carries_the_asof_line(self):
        v = TE.enrich_live_view({}, self.t, DAY, now=_at(120))
        self.assertIn(v["asof"]["kind"], ("timetable", "predicted"))
        self.assertIsNone(v["asof"]["at"])

    def test_reported_text_gives_time_and_source(self):
        a, b = _user(31), _user(32)
        TE.share_text(a, "Rangpur Express (771) left Bogura at 3:40 PM", now=_at(395))
        TE.share_text(b, "771 Bogra chere geche 15:41", now=_at(396))
        v = TE.enrich_live_view({}, self.t, DAY, now=_at(398))
        self.assertEqual(v["asof"]["kind"], "text")
        self.assertTrue(v["asof"]["at"])


# ============================================================ 01 shared trip
class SplitMathTests(SimpleTestCase):
    def test_mockup_numbers(self):
        s = TSH.split(1860000, [(1, "Mitu"), (2, "Rina"), (3, "Sakib")],
                      {1: 550000, 2: 760000, 3: 550000})
        self.assertEqual((s["total"], s["each"], s["n"]), (1860000, 620000, 3))
        self.assertEqual(s["top"], {"user_id": 2, "name": "Rina", "gets": 140000})
        self.assertFalse(s["settled"])
        self.assertEqual(sum(b["net"] for b in s["balances"]), 0)

    def test_settled_and_rounding(self):
        s = TSH.split(1000, [(1, "A"), (2, "B"), (3, "C")], {1: 333, 2: 333, 3: 334})
        self.assertEqual(s["each"], 333)
        self.assertEqual(s["top"]["user_id"], 3)
        self.assertTrue(TSH.split(0, [(1, "A")], {})["settled"])

    def test_inputs(self):
        self.assertEqual(TSH.taka_to_poisha("৭,৬০০"), 760000)
        self.assertEqual(TSH.taka_to_poisha("12.5"), 1250)
        for bad in ("", "-5", "0", "abc", "1.234", None):
            self.assertIsNone(TSH.taka_to_poisha(bad))
        self.assertEqual(TSH.clean_time("7:30"), "07:30")
        self.assertEqual(TSH.clean_time("25:00"), "")
        self.assertEqual(TSH.clean_kind("HOTEL"), "hotel")
        self.assertEqual(TSH.clean_kind("spaceship"), "other")


class SharedTripTests(TestCase):
    def setUp(self):
        self.me, self.rina, self.sakib = _user(41, "Mitu"), _user(42, "Rina"), _user(43, "Sakib")
        self.stranger = _user(44, "Stranger")
        self.e_rina, self.e_sakib = _edge(self.me, self.rina), _edge(self.me, self.sakib)
        self.c = {u.pk: self._cl(u) for u in (self.me, self.rina, self.sakib, self.stranger)}

    def _cl(self, u):
        c = APIClient()
        c.force_authenticate(u)
        return c

    def post(self, u, path, body=None):
        return self.c[u.pk].post(V + path, body or {}, format="json")

    def get(self, u, path):
        return self.c[u.pk].get(V + path)

    def make(self):
        r = self.post(self.me, "/travel/shared", {
            "title": "Cox's Bazar trip", "start": "2026-12-26", "end": "2026-12-28",
            "source_trip_id": 7,
            "items": [{"day": "2026-12-26", "time": "7:30", "title": "bus from Dhaka",
                       "kind": "bus"}]})
        self.assertEqual(r.status_code, 201, r.content)
        tid = r.json()["id"]
        for e in (self.e_rina, self.e_sakib):
            r = self.post(self.me, "/travel/shared/%d/members" % tid, {"circle_member_id": e.id})
            self.assertEqual(r.status_code, 200, r.content)
        return tid

    def test_create_add_people_and_everyone_sees_the_same_plan(self):
        tid = self.make()
        d = self.get(self.rina, "/travel/shared/%d" % tid).json()
        self.assertEqual([m["name"] for m in d["members"]], ["Mitu", "Rina", "Sakib"])
        self.assertEqual(d["days"], 3)
        self.assertEqual(d["items"][0]["time"], "07:30")
        self.assertEqual(d["items"][0]["added_by"]["name"], "Mitu")
        self.assertFalse(d["items"][0]["added_by"]["me"])
        self.assertIsNone(d["source_trip_id"])                 # my own row id is mine
        self.assertEqual(self.get(self.me, "/travel/shared").json()["trips"][0]["members"], 3)
        # starting again from the same trip opens the same plan
        r = self.post(self.me, "/travel/shared", {"title": "x", "source_trip_id": 7})
        self.assertEqual(r.json()["id"], tid)

    def test_only_my_circle_and_only_the_creator_adds(self):
        tid = self.make()
        stray = CircleMember.objects.create(user=self.rina, peer_user=self.stranger, name="S",
                                            state="accepted")
        r = self.post(self.rina, "/travel/shared/%d/members" % tid, {"circle_member_id": stray.id})
        self.assertEqual(r.status_code, 403)
        r = self.post(self.me, "/travel/shared/%d/members" % tid, {"circle_member_id": stray.id})
        self.assertEqual((r.status_code, r.json()["error"]), (403, "not_in_circle"))
        pend = CircleMember.objects.create(user=self.me, peer_user=self.stranger, name="S",
                                           state="pending")
        r = self.post(self.me, "/travel/shared/%d/members" % tid, {"circle_member_id": pend.id})
        self.assertEqual(r.status_code, 403)

    def test_strangers_see_nothing_and_change_nothing(self):
        tid = self.make()
        item = self.get(self.me, "/travel/shared/%d" % tid).json()["items"][0]
        for path, body in (("/travel/shared/%d" % tid, None),):
            self.assertEqual(self.get(self.stranger, path).status_code, 404)
        for path, body in (("/travel/shared/%d/items" % tid, {"title": "x", "day": "2026-12-26"}),
                           ("/travel/shared/%d/items/%d" % (tid, item["id"]),
                            {"title": "x", "version": item["version"]}),
                           ("/travel/shared/%d/costs" % tid, {"label": "x", "amount": "5"}),
                           ("/travel/shared/%d/leave" % tid, {})):
            self.assertEqual(self.post(self.stranger, path, body).status_code, 404, path)
        self.assertEqual(self.get(self.stranger, "/travel/shared").json()["trips"], [])
        self.assertEqual(self.get(self.me, "/travel/shared/%d" % tid).json()["items"][0]["title"],
                         "bus from Dhaka")

    def test_who_changed_what_then_undo_and_ok(self):
        tid = self.make()
        r = self.post(self.me, "/travel/shared/%d/items" % tid,
                      {"day": "2026-12-28", "time": "11:00", "title": "hotel check-out",
                       "kind": "hotel"})
        item = next(i for i in r.json()["items"] if i["title"] == "hotel check-out")
        # Sakib moves it to 12:00
        r = self.post(self.sakib, "/travel/shared/%d/items/%d" % (tid, item["id"]),
                      {"time": "12:00", "version": item["version"]})
        self.assertEqual(r.status_code, 200, r.content)
        # his own change is never his banner (he still sees MY earlier add)
        self.assertEqual(r.json()["pending"]["actor"]["name"], "Mitu")
        d = self.get(self.me, "/travel/shared/%d" % tid).json()
        p = d["pending"]
        self.assertEqual((p["actor"]["name"], p["action"], p["before"]["time"], p["after"]["time"]),
                         ("Sakib", "edit", "11:00", "12:00"))
        self.assertTrue(p["can_undo"])
        # a stale edit (old version) is refused, never lost
        r = self.post(self.rina, "/travel/shared/%d/items/%d" % (tid, item["id"]),
                      {"time": "13:00", "version": item["version"]})
        self.assertEqual((r.status_code, r.json()["error"]), (409, "changed_again"))
        # Rina OKs it (= this and everything before): her banner goes, mine stays
        r = self.post(self.rina, "/travel/shared/%d/changes/%d/seen" % (tid, p["id"]))
        self.assertIsNone(r.json()["pending"])
        self.assertEqual(self.post(self.rina, "/travel/shared/%d/changes/%d/bogus"
                                   % (tid, p["id"])).status_code, 404)
        self.assertEqual(self.get(self.me, "/travel/shared/%d" % tid).json()["pending"]["id"], p["id"])
        # I undo it: back to 11:00, logged as my undo
        r = self.post(self.me, "/travel/shared/%d/changes/%d/undo" % (tid, p["id"]))
        self.assertEqual(r.status_code, 200, r.content)
        it = next(i for i in r.json()["items"] if i["id"] == item["id"])
        self.assertEqual(it["time"], "11:00")
        self.assertIsNone(r.json()["pending"])
        last = SharedTripChange.objects.filter(trip_id=tid).first()
        self.assertEqual((last.action, last.actor_id, last.undo_of_id), ("undo", self.me.pk, p["id"]))
        # Sakib sees who undid his change
        sp = self.get(self.sakib, "/travel/shared/%d" % tid).json()["pending"]
        self.assertEqual((sp["action"], sp["actor"]["name"], sp["can_undo"]), ("undo", "Mitu", False))
        # twice = refused
        r = self.post(self.me, "/travel/shared/%d/changes/%d/undo" % (tid, p["id"]))
        self.assertEqual(r.status_code, 409)

    def test_undo_never_overwrites_a_newer_edit(self):
        tid = self.make()
        item = self.get(self.me, "/travel/shared/%d" % tid).json()["items"][0]
        r = self.post(self.sakib, "/travel/shared/%d/items/%d" % (tid, item["id"]),
                      {"time": "08:00", "version": item["version"]})
        ch = r.json()["changes"][0]
        v = next(i for i in r.json()["items"] if i["id"] == item["id"])["version"]
        self.post(self.rina, "/travel/shared/%d/items/%d" % (tid, item["id"]),
                  {"time": "09:00", "version": v})
        r = self.post(self.me, "/travel/shared/%d/changes/%d/undo" % (tid, ch["id"]))
        self.assertEqual(r.status_code, 409)
        d = self.get(self.me, "/travel/shared/%d" % tid).json()
        self.assertEqual(d["items"][0]["time"], "09:00")

    def test_delete_and_undo_delete(self):
        tid = self.make()
        item = self.get(self.me, "/travel/shared/%d" % tid).json()["items"][0]
        r = self.post(self.rina, "/travel/shared/%d/items/%d/delete" % (tid, item["id"]),
                      {"version": item["version"]})
        self.assertEqual(r.json()["items"], [])
        ch = self.get(self.me, "/travel/shared/%d" % tid).json()["pending"]
        self.assertEqual((ch["action"], ch["before"]["title"]), ("delete", "bus from Dhaka"))
        r = self.post(self.me, "/travel/shared/%d/changes/%d/undo" % (tid, ch["id"]))
        self.assertEqual(r.json()["items"][0]["title"], "bus from Dhaka")

    def test_cost_split_like_the_mockup(self):
        tid = self.make()
        self.post(self.me, "/travel/shared/%d/costs" % tid, {"label": "bus", "amount": "5500"})
        self.post(self.rina, "/travel/shared/%d/costs" % tid, {"label": "hotel", "amount": "৭৬০০"})
        r = self.post(self.sakib, "/travel/shared/%d/costs" % tid,
                      {"label": "food", "amount": "5500", "paid_by": self.sakib.pk})
        sp = r.json()["split"]
        self.assertEqual((sp["total"], sp["each"]), (1860000, 620000))
        self.assertEqual((sp["top"]["name"], sp["top"]["gets"], sp["top"]["me"]), ("Rina", 140000, False))
        me = self.get(self.rina, "/travel/shared/%d" % tid).json()["split"]["top"]
        self.assertTrue(me["me"])
        # a payer outside the plan is refused
        r = self.post(self.me, "/travel/shared/%d/costs" % tid,
                      {"label": "x", "amount": "5", "paid_by": self.stranger.pk})
        self.assertEqual(r.status_code, 400)
        # undo Rina's hotel cost -> the split follows
        ch = next(c for c in self.get(self.me, "/travel/shared/%d" % tid).json()["changes"]
                  if c["target"] == "cost" and c["after"].get("label") == "hotel")
        sp = self.post(self.me, "/travel/shared/%d/changes/%d/undo" % (tid, ch["id"])).json()["split"]
        self.assertEqual(sp["total"], 1100000)

    def test_leaving_removes_access(self):
        tid = self.make()
        self.assertEqual(self.post(self.sakib, "/travel/shared/%d/leave" % tid).status_code, 200)
        self.assertEqual(self.get(self.sakib, "/travel/shared/%d" % tid).status_code, 404)
        d = self.get(self.me, "/travel/shared/%d" % tid).json()
        self.assertEqual(len(d["members"]), 2)
        self.assertFalse(SharedTripMember.objects.filter(user=self.sakib, status="active").exists())

    def test_needs_a_login_and_a_title(self):
        self.assertIn(APIClient().get(V + "/travel/shared").status_code, (401, 403))
        r = self.post(self.me, "/travel/shared", {"title": " "})
        self.assertEqual(r.status_code, 400)
        r = self.post(self.me, "/travel/shared", {"title": "x", "start": "2026-12-28",
                                                  "end": "2026-12-26"})
        self.assertEqual(r.json()["error"], "bad_dates")
