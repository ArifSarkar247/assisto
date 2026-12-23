"""speed-16-37 — characterization of the main GET endpoints of board rows
16 (Agent Core / personal agent / morning brief), 17 (Personal Secretary),
18 (after-call note + money from notifications), 22 (Photo Studio),
34 (travel discovery) and 37 (food photo -> calories).

A speed change must not change ONE byte of what these endpoints return. For
seeded data (made-up people only, no real user data) on a frozen clock this
test snapshots, per endpoint:

  * the raw response bytes of the first GET and of a second GET;
  * the SQL count of the second (steady-state) GET — asserted as a ceiling
    (assertLessEqual) so it can only go down;
  * the number of INSERT/UPDATE/DELETE statements of the second GET.

Goldens: core/test_goldens/speed1637/snapshots.json. They were recorded by
CI on the UNCHANGED code (commit 1 of ci/speed-16-37): when a scenario has
no golden yet, the test prints it as one `SPEED1637-GOLDEN <name> <b64>`
line (zlib + base64 JSON) and passes; the lines were copied into the file.
"""
import base64
import json
import time
import zlib
from datetime import datetime, timedelta, timezone as dt_tz
from decimal import Decimal
from pathlib import Path
from unittest import mock

from django.core.cache import cache
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from rest_framework.test import APIClient

from core import feature_flags as FF
from core.models import (AgentNudge, FeatureFlag, Loan, PaCollectionItem, PhotoStudioJob,
                         Reminder, User, WorldPrefs)

GOLDEN = Path(__file__).resolve().parent / "test_goldens" / "speed1637" / "snapshots.json"
T0 = datetime(2026, 12, 22, 4, 0, 0, tzinfo=dt_tz.utc)      # 10:00 Dhaka

# steady-state (second GET) SQL count per endpoint, before speed-16-37
# (the unchanged code; CI run 51370010409)
QUERIES_BEFORE = {
    "ac_approvals": 7,
    "ac_approvals_en": 7,
    "ac_biz_brief": 31,
    "ac_brief_evening_en": 26,
    "ac_brief_morning": 22,
    "ac_memory": 4,
    "ac_nudges": 2,
    "ac_run_detail": 10,
    "ac_runs": 64,
    "ac_runs_en": 64,
    "ac_tools": 3,
    "cv_config": 21,
    "food_goal": 1,
    "food_log": 1,
    "food_table": 9,
    "food_table_en": 9,
    "money_accounts": 1,
    "money_txns": 1,
    "money_txns_month": 1,
    "photo_config_free": 124,
    "photo_config_premium_en": 55,
    "photo_job": 3,
    "ps_today": 5,
    "ps_today_en_utc": 5,
    "unseen": 0,
    "unseen_en": 0,
}
# ceilings after speed-16-37 (the count may only go down)
QUERIES = {
    "ac_approvals": 4,
    "ac_approvals_en": 4,
    "ac_biz_brief": 27,
    "ac_brief_evening_en": 20,
    "ac_brief_morning": 18,
    "ac_memory": 4,
    "ac_nudges": 2,
    "ac_run_detail": 5,
    "ac_runs": 7,
    "ac_runs_en": 7,
    "ac_tools": 2,
    "cv_config": 7,
    "food_goal": 1,
    "food_log": 1,
    "food_table": 3,
    "food_table_en": 3,
    "money_accounts": 1,
    "money_txns": 1,
    "money_txns_month": 1,
    "photo_config_free": 15,
    "photo_config_premium_en": 9,
    "photo_job": 3,
    "ps_today": 5,
    "ps_today_en_utc": 5,
    "unseen": 0,
    "unseen_en": 0,
}
# steady-state GETs that write: none of these (a second GET writes nothing)
STEADY_WRITES = {}


def _gold():
    try:
        return json.loads(GOLDEN.read_text())
    except (OSError, ValueError):
        return {}


class _Clock:
    def __init__(self, t):
        self.t = t

    def __call__(self):
        return self.t


def _flag(key, on=True):
    FF.ensure_seeded()
    FeatureFlag.objects.filter(key=key).update(enabled_all=on, enabled_play=on)
    FF.invalidate()


class _Snap(TestCase):
    def setUp(self):
        self.clock = _Clock(T0 - timedelta(days=2))
        p = mock.patch("django.utils.timezone.now", side_effect=lambda: self.clock())
        p.start()
        self.addCleanup(p.stop)
        for target in ("core.push.push_to_user", "core.push.safe_push"):
            q = mock.patch(target, return_value=1)
            q.start()
            self.addCleanup(q.stop)
        self.addCleanup(FF.invalidate)
        cache.clear()
        self.n = 0

    def tick(self, minutes=1):
        self.clock.t = self.clock.t + timedelta(minutes=minutes)

    def user(self, name, plan="", **kw):
        self.n += 1
        u = User.objects.create_user(name=name, phone="0171900%04d" % self.n, password="x", **kw)
        if plan:
            u.plan = plan
            u.plan_until = T0 + timedelta(days=60)
            u.save(update_fields=["plan", "plan_until"])
        return u

    def client_for(self, u):
        c = APIClient()
        if u is not None:
            c.force_authenticate(u)
        return c

    def snap(self, name, client, url, lang="bn", before=None):
        """GET `url` twice; compare (or record) bytes, assert the SQL ceiling."""
        hdr = {"HTTP_ACCEPT_LANGUAGE": lang}
        if before:
            before()
        r1 = client.get(url, **hdr)
        if before:
            before()
        with CaptureQueriesContext(connection) as q:
            t = time.perf_counter()
            r2 = client.get(url, **hdr)
            ms = (time.perf_counter() - t) * 1000
        writes = sum(1 for x in q.captured_queries
                     if x["sql"].split(" ", 1)[0] in ("INSERT", "UPDATE", "DELETE"))
        out = {"status": [r1.status_code, r2.status_code],
               "first": r1.content.decode(), "second": r2.content.decode()}
        n = len(q.captured_queries)
        print("\nSPEED1637-QUERIES %s %s" % (name, json.dumps(
            {"queries": n, "writes": writes, "ms": round(ms, 1), "bytes": len(r2.content)})))
        # the statements themselves (truncated), for reading the CI log
        sql = base64.b64encode(zlib.compress("\n".join(
            x["sql"][:160] for x in q.captured_queries).encode(), 9)).decode()
        print("\nSPEED1637-SQL %s %s" % (name, sql))
        gold = _gold().get(name)
        if gold is None:
            blob = base64.b64encode(zlib.compress(json.dumps(out, ensure_ascii=False)
                                                  .encode(), 9)).decode()
            print("\nSPEED1637-GOLDEN %s %s" % (name, blob))
        else:
            self.assertEqual(out["status"], gold["status"], name)
            self.assertEqual(out["first"], gold["first"], "%s first GET bytes changed" % name)
            self.assertEqual(out["second"], gold["second"], "%s second GET bytes changed" % name)
        self.assertIn(r2.status_code, (200,), "%s %s" % (name, r2.content[:300]))
        if name in QUERIES:
            self.assertLessEqual(n, QUERIES[name], name)
        # a steady-state GET writes nothing
        self.assertLessEqual(writes, STEADY_WRITES.get(name, 0), name)
        return r2


def _seed_day(test, u):
    """Reminders, PA schedule + follow-ups, a due loan, money rows: the data
    the morning brief, the evening recap and the PS Today page read."""
    from core.agentcore.evals import fixtures as FX
    FX.seed_money(u)
    d0 = T0.replace(hour=0)                      # 06:00 Dhaka the same day (UTC 00:00)
    for i, (title, hours) in enumerate((("Doctor call", 4), ("Pay electricity", 7),
                                        ("Pick up Mina", 9), ("Team call", 11),
                                        ("Medicine", 14))):
        Reminder.objects.create(user=u, title=title, due_at=d0 + timedelta(hours=hours))
        test.tick()
    Reminder.objects.create(user=u, title="Morning walk", due_at=d0 + timedelta(hours=1), done=True)
    Reminder.objects.create(user=u, title="Gym", due_at=d0 + timedelta(days=1, hours=5))
    Reminder.objects.create(user=u, title="Rent", due_at=d0 + timedelta(days=1, hours=8))
    # repeating reminders anchored on earlier days (projected onto today)
    Reminder.objects.create(user=u, title="Night medicine", recurrence="daily",
                            due_at=d0 - timedelta(days=5) + timedelta(hours=15))
    Reminder.objects.create(user=u, title="Weekly market", recurrence_rule={"freq": "weekly",
                                                                            "interval": 1},
                            due_at=d0 - timedelta(days=7) + timedelta(hours=12))
    Loan.objects.create(user=u, kind="taken", person="Karim bhai", amount=Decimal("4000"),
                        due_date=(T0 + timedelta(days=1)).date(),
                        repayments=[{"amount": 1000, "date": "2026-12-01"}])
    Loan.objects.create(user=u, kind="taken", person="Shop credit", amount=Decimal("1500"),
                        due_date=(T0 - timedelta(days=3)).date())
    for i, (title, hh, place) in enumerate((("Bank meeting", 11, "Motijheel"),
                                            ("Supplier visit", 13, "Mirpur"),
                                            ("Client lunch", 13, "Gulshan"),
                                            ("Family dinner", 20, ""))):
        PaCollectionItem.objects.create(
            user=u, collection="schedule",
            data={"title": title, "start": "2026-12-22T%02d:%s" % (hh, "30" if i == 2 else "00"),
                  "end": "2026-12-22T%02d:00" % (hh + 1), "place": place,
                  "people": ["Rahim", "Karim"][: i % 3], "status": "scheduled"})
        test.tick()
    for i, (title, who, due, status) in enumerate((
            ("Send quotation", "Rahim", "2026-12-20T06:00:00Z", "waiting"),
            ("Call back about loan", "Bank", "2026-12-22T02:00:00Z", "my_turn"),
            ("Deliver documents", "Lawyer", "2026-12-22T10:00:00Z", "waiting"),
            ("Invoice reply", "Nodi Traders", "2026-12-24T05:00:00Z", "waiting"),
            ("Far away", "X", "2027-01-30T05:00:00Z", "waiting"))):
        PaCollectionItem.objects.create(user=u, collection="followups",
                                        data={"title": title, "counterpart": who, "due_at": due,
                                              "status": status})
        test.tick()


# ===================================================================== row 16 Agent Core
class AgentCoreSpeedTests(_Snap):
    def setUp(self):
        super().setUp()
        from core import credits as CR
        from core.agentcore import planner as PL
        from core.agentcore import runner as RN
        from core.agentcore import memory as MEM
        from core.agentcore.evals import fixtures_topics as FT
        from core.models import Note
        from core.tests_agentcore import _Scripted
        for k in ("agent_core", "business", "ps_secretary", "crm", "daily_info"):
            _flag(k)
        self.addCleanup(PL.set_planner, None)
        self.u = self.user("Agent User", plan="business")
        CR.grant(self.u, CR.FREE, 100, note="t")
        self.u.refresh_from_db()
        FT.seed_business(self.u)
        _seed_day(self, self.u)
        WorldPrefs.objects.create(user=self.u, cards={"prayer": True}, city="dhaka")
        self.runs = []
        goals = (
            ({"v": 1, "steps": [], "answer": "আজ ৫টি রিমাইন্ডার আছে।"}, "আজ কী আছে?", "family"),
            ({"v": 1, "steps": [{"tool": "reminders.list", "args": {"days": 3}}], "done": True},
             "what is due?", "family"),
            ({"v": 1, "steps": [{"tool": "khata.dues", "args": {}}], "done": True},
             "কার কাছে বাকি?", "business"),
            ({"v": 1, "steps": [], "answer": "Rahim 01711223344 owes 300"}, "who owes me", "business"),
            ({"v": 1, "steps": [{"tool": "reminders.list", "args": {}}], "done": True},
             "next reminders", "family"),
            ({"v": 1, "steps": [], "answer": "ok"}, "thanks", ""),
        )
        for plan, text, topic in goals:
            PL.set_planner(_Scripted(plan))
            self.runs.append(RN.start(self.u, text, topic=topic, lang="en"))
            self.tick(60)
        self.notes = []
        for i in range(3):
            n = Note.objects.create(user=self.u, title="old list %d" % i, body="rice, oil")
            PL.set_planner(_Scripted({"v": 1, "steps": [{"tool": "notes.delete",
                                                         "args": {"id": n.pk}}]}))
            self.runs.append(RN.start(self.u, "delete old list %d" % i, topic="documents",
                                      lang="en"))
            self.tick(30)
        for i, (kind, label, value) in enumerate((("person", "Mother", "Ammu, lives in Bogura"),
                                                  ("place", "Office", "Motijheel"),
                                                  ("routine", "Gym", "6 am Sun/Tue"),
                                                  ("preference", "Food", "no beef"),
                                                  ("date", "Anniversary", "14 Feb"))):
            MEM.create_fact(self.u, {"type": kind, "label": label, "value": value})
            self.tick()
        for i in range(6):
            AgentNudge.objects.create(
                user=self.u, trigger=("bill_due", "stock_low", "order_unpaid", "brief_morning",
                                      "meter_low", "remit_missing")[i],
                dedupe_key="k%d" % i, priority=1 + i % 3, delivery=("push", "card", "brief")[i % 3],
                title_bn="শিরোনাম %d" % i, title_en="Title %d" % i, body_bn="বিস্তারিত %d" % i,
                body_en="Body %d" % i, why_bn="কারণ", why_en="why", route="money",
                data={"bn": "ব্রিফ", "en": "brief"} if i == 3 else {},
                for_date=(T0 - timedelta(days=i)).date(),
                opened_at=T0 - timedelta(hours=1) if i % 2 else None)
            self.tick()
        self.clock.t = T0

    def test_tools(self):
        self.snap("ac_tools", self.client_for(self.u), "/api/v1/agent-core/tools")

    def test_runs(self):
        self.snap("ac_runs", self.client_for(self.u), "/api/v1/agent-core/runs")

    def test_runs_en(self):
        self.snap("ac_runs_en", self.client_for(self.u), "/api/v1/agent-core/runs", lang="en")

    def test_run_detail(self):
        self.snap("ac_run_detail", self.client_for(self.u),
                  "/api/v1/agent-core/runs/%d" % self.runs[2].pk)

    def test_approvals(self):
        self.snap("ac_approvals", self.client_for(self.u), "/api/v1/agent-core/approvals")

    def test_approvals_en(self):
        self.snap("ac_approvals_en", self.client_for(self.u), "/api/v1/agent-core/approvals",
                  lang="en")

    def test_nudges(self):
        self.snap("ac_nudges", self.client_for(self.u), "/api/v1/agent-core/nudges")

    def test_brief_morning(self):
        self.snap("ac_brief_morning", self.client_for(self.u),
                  "/api/v1/agent-core/brief?kind=morning")

    def test_brief_evening_en(self):
        self.clock.t = T0 + timedelta(hours=11)              # 21:00 Dhaka
        self.snap("ac_brief_evening_en", self.client_for(self.u),
                  "/api/v1/agent-core/brief?kind=evening", lang="en")

    def test_memory(self):
        self.snap("ac_memory", self.client_for(self.u), "/api/v1/agent-core/memory")

    def test_biz_brief(self):
        self.snap("ac_biz_brief", self.client_for(self.u), "/api/v1/agent-core/biz-brief")


# ===================================================================== row 17 PS
class PsSpeedTests(_Snap):
    def setUp(self):
        super().setUp()
        _flag("ps_secretary")
        self.u = self.user("PS User", plan="premium")
        _seed_day(self, self.u)
        self.clock.t = T0

    def test_today(self):
        self.snap("ps_today", self.client_for(self.u), "/api/v1/ps/today?tz_offset_min=360")

    def test_today_en_utc(self):
        self.snap("ps_today_en_utc", self.client_for(self.u), "/api/v1/ps/today?tz_offset_min=0",
                  lang="en")


# ===================================================================== row 18 money from notifications
class MoneyNotifSpeedTests(_Snap):
    def setUp(self):
        super().setUp()
        from core.models import Account, Transaction
        self.u = self.user("Wallet User")
        accs = [Account.objects.create(user=self.u, name=n, acc_type=t)
                for n, t in (("bKash", "bkash"), ("Nagad", "nagad"), ("Cash", "cash"))]
        for i in range(40):
            Transaction.objects.create(user=self.u, account=accs[i % 3], kind=("expense", "income")[i % 4 == 0],
                                       amount=Decimal(100 + 7 * i), category="food" if i % 2 else "",
                                       note="bKash · 017*****678" if i % 3 == 0 else "Nagad",
                                       date=(T0 - timedelta(days=i % 20)).date(),
                                       source=("notification", "manual")[i % 2],
                                       ref="TRX%05d" % i if i % 2 == 0 else "")
            self.tick()
        self.clock.t = T0

    def test_transactions(self):
        self.snap("money_txns", self.client_for(self.u), "/api/v1/transactions/")

    def test_transactions_month(self):
        self.snap("money_txns_month", self.client_for(self.u), "/api/v1/transactions/?month=2026-12")

    def test_accounts(self):
        self.snap("money_accounts", self.client_for(self.u), "/api/v1/accounts/")


# ===================================================================== row 22 Photo Studio
class PhotoStudioSpeedTests(_Snap):
    def setUp(self):
        super().setUp()
        self.free = self.user("Photo Free")
        self.prem = self.user("Photo Premium", plan="premium")
        self.jobs = []
        for u in (self.free, self.prem):
            for i, (feature, status, funding, trial) in enumerate((
                    ("enhance_server", "done", "ads", False), ("prompt_edit", "done", "gift", True),
                    ("generate", "failed", "gift", True), ("prompt_edit", "done", "ads", True),
                    ("old_restore", "refused", "", False), ("enhance_server", "done", "ads", False))):
                self.jobs.append(PhotoStudioJob.objects.create(
                    user=u, feature=feature, status=status, funding=funding, trial=trial,
                    prompt="make it bright" if feature != "enhance_server" else ""))
                self.tick(120)
        self.clock.t = T0

    def test_config_free(self):
        self.snap("photo_config_free", self.client_for(self.free), "/api/v1/photo-studio/config")

    def test_config_premium_en(self):
        self.snap("photo_config_premium_en", self.client_for(self.prem),
                  "/api/v1/photo-studio/config", lang="en")

    def test_job(self):
        self.snap("photo_job", self.client_for(self.free),
                  "/api/v1/photo-studio/jobs/%d" % self.jobs[0].pk)


# ===================================================================== row 34 travel discovery
class UnseenSpeedTests(_Snap):
    def setUp(self):
        super().setUp()
        # the seasonal list follows the real calendar month: pin it to December
        from core import unseen
        real = unseen.seasonal
        p = mock.patch.object(unseen, "seasonal", side_effect=lambda month, lang="bn": real(12, lang))
        p.start()
        self.addCleanup(p.stop)
        self.clock.t = T0

    def test_companion(self):
        self.snap("unseen", self.client_for(None), "/api/v1/unseen")

    def test_companion_en(self):
        self.snap("unseen_en", self.client_for(None), "/api/v1/unseen", lang="en")


# ===================================================================== row 37 food -> calories
class FoodSpeedTests(_Snap):
    def setUp(self):
        super().setUp()
        _flag("food_calories")
        self.u = self.user("Food User")
        for i in range(25):
            PaCollectionItem.objects.create(
                user=self.u, collection="food/log",
                data={"dish": "rice_plain", "grams": 150 + i, "kcal": 190 + i,
                      "date": (T0 - timedelta(days=i // 4)).date().isoformat(),
                      "meal": ("breakfast", "lunch", "dinner", "snack")[i % 4], "via": "list"})
            self.tick()
        PaCollectionItem.objects.create(user=self.u, collection="food/goal",
                                        data={"kcal": 1900})
        self.clock.t = T0

    def test_table(self):
        self.snap("food_table", self.client_for(self.u), "/api/v1/food/table")

    def test_table_en(self):
        self.snap("food_table_en", self.client_for(self.u), "/api/v1/food/table", lang="en")

    def test_log(self):
        self.snap("food_log", self.client_for(self.u), "/api/v1/food/log/")

    def test_goal(self):
        self.snap("food_goal", self.client_for(self.u), "/api/v1/food/goal/")

    def test_vision_config(self):
        self.snap("cv_config", self.client_for(self.u), "/api/v1/chat-vision/config")
