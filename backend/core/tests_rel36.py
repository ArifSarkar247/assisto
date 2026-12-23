"""rel36 (board row 36: Task manager, cost-time estimator, AI daily planner) —
reliability fixes:
  * a date-only due (00:00) is due by the END of that day (not overdue all
    day) — task_manager.is_overdue, roll_forward and the day planner agree;
  * a monthly repeat keeps its anchor day (31 Jan -> 28 Feb -> 31 Mar);
  * title / description length caps in normalize_task;
  * the shared-list read and the planner filter BEFORE the 500-row cap (a
    user with 500+ task rows never loses their newest tasks);
  * the AI polish never charges a cut reply (drops the cut line, refunds)
    and reports what was really charged."""
from datetime import datetime
from unittest import mock

from django.core.cache import cache
from django.test import SimpleTestCase, TestCase
from rest_framework.test import APIClient

from core import feature_flags as FF
from core import views_p2plan as P
from core.logic import day_planner as DP
from core.logic import task_manager as TM
from core.models import FeatureFlag, PaCollectionItem, User

V = "/api/v1"
NOW = datetime(2026, 11, 3, 9, 0)   # Tuesday, local naive


def mk(phone, name, lang="en"):
    return User.objects.create_user(name=name, phone=phone, password="pw12345!", language=lang)


def cl(u, lang="en"):
    c = APIClient()
    c.force_authenticate(u)
    c.credentials(HTTP_ACCEPT_LANGUAGE=lang)
    return c


def flag(key, on=True):
    FF.ensure_seeded()
    FeatureFlag.objects.filter(key=key).update(enabled_all=on, enabled_play=on)
    FF.invalidate()


# ================================================================ pure logic

class DateOnlyDueTests(SimpleTestCase):
    def test_date_only_due_today_is_not_overdue_until_the_day_ends(self):
        for due in ("2026-11-03", "2026-11-03T00:00", "2026-11-03T00:00:00",
                    "2026-11-03T00:00:00.000"):
            t = {"title": "Pay rent", "due": due}
            self.assertFalse(TM.is_overdue(t, NOW), due)
            self.assertFalse(TM.is_overdue(t, datetime(2026, 11, 3, 23, 59, 59)), due)
            self.assertTrue(TM.is_overdue(t, datetime(2026, 11, 4, 0, 0, 0)), due)

    def test_timed_due_keeps_its_own_moment(self):
        t = {"title": "Call bank", "due": "2026-11-03T08:30"}
        self.assertTrue(TM.is_overdue(t, NOW))
        self.assertFalse(TM.is_overdue({"title": "x", "due": "2026-11-03T09:00"}, NOW))  # exactly now
        self.assertTrue(TM.is_overdue({"title": "y", "due": "2026-11-02"}, NOW))   # yesterday
        self.assertFalse(TM.is_overdue({"title": "z", "due": "2026-11-02", "status": "done"}, NOW))

    def test_summary_and_order_use_the_same_rule(self):
        tasks = [{"id": 1, "title": "today", "due": "2026-11-03"},
                 {"id": 2, "title": "late", "due": "2026-11-03T08:00"}]
        self.assertEqual(TM.progress_summary(tasks, NOW)["overdue"], 1)
        self.assertEqual([t["id"] for t in TM.order_tasks(tasks, NOW)], [2, 1])

    def test_day_planner_date_only_today_is_due_today_not_overdue(self):
        tasks = [{"id": 7, "title": "Bazar", "due": "2026-11-03T00:00:00.000", "est_min": 30},
                 {"id": 8, "title": "Old", "due": "2026-11-02"}]
        picked = {t["id"]: od for t, od in DP.todays_tasks(tasks, NOW)}
        self.assertIn(7, picked)
        self.assertFalse(picked[7])
        self.assertTrue(picked[8])
        p = DP.build(NOW, tasks=tasks)
        block = next(b for b in p["blocks"] if b["title"] == "Bazar")
        self.assertFalse(block["overdue"])

    def test_daily_repeat_done_late_spawns_todays_date_only_copy(self):
        # done a day late: today's copy (date only) is NOT overdue yet, so it
        # is the next occurrence — never skipped, never born overdue
        t = {"id": 3, "title": "Bazar", "repeat": "daily", "due": "2026-11-02T00:00:00.000",
             "status": "done"}
        nxt = TM.spawn_next(t, NOW)
        self.assertEqual(nxt["due"], "2026-11-03T00:00")
        self.assertFalse(TM.is_overdue(nxt, NOW))
        # a date-only task due today, done today -> tomorrow
        t2 = dict(t, due="2026-11-03T00:00:00.000")
        self.assertEqual(TM.spawn_next(t2, NOW)["due"], "2026-11-04T00:00")


class MonthlyAnchorTests(SimpleTestCase):
    def test_no_drift_31_jan_28_feb_31_mar(self):
        t = {"id": 1, "title": "Rent", "repeat": "monthly", "due": "2027-01-31T10:00", "status": "done"}
        feb = TM.spawn_next(t, datetime(2027, 1, 31, 11, 0))
        self.assertEqual(feb["due"], "2027-02-28T10:00")
        self.assertEqual(feb["repeat_day"], 31)
        mar = TM.spawn_next(dict(feb, status="done", id=2), datetime(2027, 2, 28, 11, 0))
        self.assertEqual(mar["due"], "2027-03-31T10:00")
        self.assertEqual(mar["repeat_day"], 31)
        apr = TM.spawn_next(dict(mar, status="done", id=3), datetime(2027, 3, 31, 11, 0))
        self.assertEqual(apr["due"], "2027-04-30T10:00")

    def test_next_due_anchor_and_old_behaviour(self):
        self.assertEqual(TM.next_due("2027-02-28T10:00", "monthly", 31), "2027-03-31T10:00")
        self.assertEqual(TM.next_due("2027-02-28T10:00", "monthly", 30), "2027-03-30T10:00")
        self.assertEqual(TM.next_due("2027-02-28T10:00", "monthly"), "2027-03-28T10:00")
        self.assertEqual(TM.next_due("2027-02-28T10:00", "monthly", 99), "2027-03-28T10:00")
        self.assertEqual(TM.next_due("2027-02-28T10:00", "daily", 31), "2027-03-01T10:00")

    def test_normalize_keeps_a_valid_anchor_only(self):
        self.assertEqual(TM.normalize_task({"title": "x", "repeat_day": "31"})["repeat_day"], 31)
        self.assertIsNone(TM.normalize_task({"title": "x", "repeat_day": 0})["repeat_day"])
        self.assertIsNone(TM.normalize_task({"title": "x", "repeat_day": 32})["repeat_day"])
        self.assertIsNone(TM.normalize_task({"title": "x", "repeat_day": "x"})["repeat_day"])
        self.assertIsNone(TM.normalize_task({"title": "x"})["repeat_day"])


class LengthCapTests(SimpleTestCase):
    def test_title_and_description_capped(self):
        t = TM.normalize_task({"title": "ক" * 500, "description": "d" * 9000})
        self.assertEqual(len(t["title"]), TM.MAX_TITLE)
        self.assertEqual(TM.MAX_TITLE, 200)
        self.assertEqual(len(t["description"]), TM.MAX_DESCRIPTION)
        self.assertEqual(TM.MAX_DESCRIPTION, 4000)
        short = TM.normalize_task({"title": "  Pay   rent ", "description": "ok"})
        self.assertEqual(short["title"], "Pay rent")
        self.assertEqual(short["description"], "ok")


# ================================================================ API

class Base(TestCase):
    def setUp(self):
        cache.clear()
        # the flag cache outlives the test's rolled-back rows: never leak this
        # class's flags into the next test of the same worker
        self.addCleanup(FF.invalidate)
        flag("task_manager")
        flag("cost_estimator")
        self.a = mk("01711360001", "Rina")
        self.ca = cl(self.a)
        p = mock.patch("core.push.safe_push", return_value=True)
        p.start()
        self.addCleanup(p.stop)
        self.proj = PaCollectionItem.objects.create(user=self.a, collection="tasks_projects",
                                                    data={"name": "Shop"})
        self.other = PaCollectionItem.objects.create(user=self.a, collection="tasks_projects",
                                                     data={"name": "Home"})


class CapAfterFilterTests(Base):
    def test_list_keeps_newest_task_after_500_rows_elsewhere(self):
        PaCollectionItem.objects.bulk_create([
            PaCollectionItem(user=self.a, collection="tasks_items",
                             data={"title": "old %d" % i, "project_id": self.other.id})
            for i in range(P.MAX_LIST_TASKS + 1)])
        new = PaCollectionItem.objects.create(user=self.a, collection="tasks_items",
                                              data={"title": "Newest", "project_id": self.proj.id})
        r = self.ca.get(f"{V}/tasks/lists/{self.proj.id}")
        self.assertEqual(r.status_code, 200, r.content)
        tasks = r.json()["tasks"]
        self.assertEqual([t["id"] for t in tasks], [new.id])
        self.assertEqual(r.json()["summary"]["total"], 1)

    def test_list_cap_keeps_the_newest_in_id_order(self):
        PaCollectionItem.objects.bulk_create([
            PaCollectionItem(user=self.a, collection="tasks_items",
                             data={"title": "t %d" % i, "project_id": str(self.proj.id)})
            for i in range(P.MAX_LIST_TASKS + 1)])
        ids = list(PaCollectionItem.objects.filter(user=self.a, collection="tasks_items")
                   .order_by("id").values_list("id", flat=True))
        tasks = P._list_tasks(self.proj)
        self.assertEqual(len(tasks), P.MAX_LIST_TASKS)
        self.assertEqual([t["id"] for t in tasks], ids[1:])     # the oldest one dropped

    def test_planner_keeps_new_urgent_task_after_500_done_rows(self):
        flag("ai_daily_planner")
        PaCollectionItem.objects.bulk_create([
            PaCollectionItem(user=self.a, collection="tasks_items",
                             data={"title": "done %d" % i, "status": "done"})
            for i in range(P.MAX_LIST_TASKS + 1)])
        PaCollectionItem.objects.create(user=self.a, collection="tasks_items",
                                        data={"title": "Pay rent now", "priority": "urgent"})
        mine = P._my_tasks(self.a)
        self.assertEqual([t["title"] for t in mine], ["Pay rent now"])
        d = self.ca.get(f"{V}/planner/today").json()
        titles = [b["title"] for b in d["blocks"]] + [u["title"] for u in d["unscheduled"]]
        self.assertIn("Pay rent now", titles)


class SharedListCapAndAnchorApiTests(Base):
    def test_shared_patch_caps_title_and_keeps_anchor(self):
        r = self.ca.post(f"{V}/tasks/lists/{self.proj.id}/tasks",
                         {"title": "R" * 450, "description": "x" * 5000, "repeat": "monthly",
                          "due": "2030-01-31T09:00"}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(len(r.json()["title"]), 200)
        self.assertEqual(len(r.json()["description"]), 4000)
        tid = r.json()["id"]
        r = self.ca.patch(f"{V}/tasks/lists/{self.proj.id}/tasks/{tid}", {"status": "done"}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        sp = r.json()["spawned"]
        self.assertEqual(sp["due"], "2030-02-28T09:00")
        self.assertEqual(sp["repeat_day"], 31)
        r = self.ca.patch(f"{V}/tasks/lists/{self.proj.id}/tasks/{sp['id']}", {"status": "done"},
                          format="json")
        self.assertEqual(r.json()["spawned"]["due"], "2030-03-31T09:00")


class PolishChargeTests(Base):
    def setUp(self):
        super().setUp()
        flag("ai_daily_planner")
        PaCollectionItem.objects.create(user=self.a, collection="tasks_items",
                                        data={"title": "Pay rent", "priority": "urgent"})

    @staticmethod
    def _gen(text, meta):
        def fake(task, data="", out_meta=None, **kw):
            if isinstance(out_meta, dict):
                out_meta.update(meta)
            return text, 0.001
        return fake

    def test_out_meta_passed_and_actual_charge_returned(self):
        seen = {}

        def fake(task, data="", out_meta=None, **kw):
            seen["out_meta"] = out_meta
            out_meta.update({"charged": 3, "truncated": False, "spend_ref": "s1"})
            return "- Start with rent\n- Rest at 1 pm", 0.001

        with mock.patch("core.ai.generate", side_effect=fake), \
                mock.patch("core.billing.credit") as credit:
            r = self.ca.post(f"{V}/planner/today/polish", {}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertIsInstance(seen["out_meta"], dict)
        self.assertEqual(r.json()["advice"], ["Start with rent", "Rest at 1 pm"])
        self.assertEqual(r.json()["charged"], 3)
        credit.assert_not_called()

    def test_cut_reply_drops_the_cut_line_and_refunds(self):
        gen = self._gen("- Start with rent\n- Rest at 1 pm\n- Pay the elec",
                        {"charged": 2, "truncated": True, "spend_ref": "s2"})
        with mock.patch("core.ai.generate", side_effect=gen), \
                mock.patch("core.billing.credit") as credit:
            r = self.ca.post(f"{V}/planner/today/polish", {}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()["advice"], ["Start with rent", "Rest at 1 pm"])
        self.assertEqual(r.json()["charged"], 0)
        self.assertTrue(r.json()["cut"])
        credit.assert_called_once()
        args, kw = credit.call_args
        self.assertEqual(args[2], 2)
        self.assertEqual(kw.get("spend_ref"), "s2")

    def test_cut_with_nothing_complete_is_refunded_and_honest(self):
        gen = self._gen("- Start with the re", {"charged": 2, "truncated": True})
        with mock.patch("core.ai.generate", side_effect=gen), \
                mock.patch("core.billing.credit") as credit:
            r = self.ca.post(f"{V}/planner/today/polish", {}, format="json")
        self.assertEqual(r.status_code, 503, r.content)
        self.assertFalse(r.json()["ok"])
        self.assertEqual(r.json()["reason"], "cut")
        self.assertIn("no credits", r.json()["detail"])
        credit.assert_called_once()

    def test_empty_reply_is_refunded(self):
        gen = self._gen("   \n ", {"charged": 2, "truncated": False})
        with mock.patch("core.ai.generate", side_effect=gen), \
                mock.patch("core.billing.credit") as credit:
            r = self.ca.post(f"{V}/planner/today/polish", {}, format="json")
        self.assertEqual(r.status_code, 503, r.content)
        self.assertEqual(r.json()["reason"], "empty")
        credit.assert_called_once()
