"""new-5 (REMAINING_WORK_BN নতুন-৫, deadline 31 Jan 2027): Ramadan 2027.

* The calculated sehri/iftar is pinned against Islamic Foundation
  Bangladesh's PUBLISHED Ramadan 1448 Dhaka times (15 Dec 2026): within
  2 minutes and on the safe side (sehri earlier, iftar later).
* Every /ramadan/times and /ramadan/month answer says where its times come
  from: "calculated" (with the method) until the owner switches on the
  official table, then "official" with the source and publication date; a day
  the official table lacks stays calculated and is labelled so.
* The owner's paste: CSV lines or text copied from a district PDF (Bangla
  digits and month names), checked row by row against the calculation (typos
  refused with line numbers), owner-only, audited, on/off, clear.
* Until the committee's date is typed, the APPROXIMATE start follows the
  official timetable's assumed dates (basis "ifb_calendar") instead of the
  arithmetic calendar; the committee's date still wins.

Made-up timetable rows only (the calculation shifted by a minute) — except the
two published Dhaka check values, which are quoted with their source."""
from datetime import date, timedelta

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from rest_framework.test import APIClient

from core import ramadan_official as RO
from core import ramadan_table as RT
from core.logic import ramadan as R
from core.models import AdminFlagState, OwnerAudit, User
from web.tests_o2_owner_admin import OwnerBase

V = "/api/v1"


def mk(phone, name="Rahim"):
    return User.objects.create_user(name=name, phone=phone, password="pw12345!", language="bn")


def cl(u):
    c = APIClient()
    c.force_authenticate(u)
    c.credentials(HTTP_ACCEPT_LANGUAGE="bn")
    return c


def made_up_rows(code, start, n, shift=1):
    """Made-up 'official' rows: the calculation with sehri `shift` min earlier
    and iftar `shift` min later."""
    row = R.district_row(code)
    out = []
    for i in range(n):
        d = start + timedelta(days=i)
        c = R.ifb_times(d, row[3], row[4])
        out.append((code, d, R._shift_hhmm(c["sehri_end"], -shift),
                    R._shift_hhmm(c["iftar"], shift)))
    return out


def mins(hhmm):
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


class CalculatedVsPublishedTests(TestCase):
    def test_dhaka_2027_within_two_minutes_on_the_safe_side(self):
        for c in RT.dhaka_check():
            self.assertLessEqual(abs(mins(c["sehri"]) - mins(c["calc_sehri"])), 2, c)
            self.assertLessEqual(abs(mins(c["iftar"]) - mins(c["calc_iftar"])), 2, c)
            self.assertLessEqual(mins(c["calc_sehri"]), mins(c["sehri"]), c)   # stop eating earlier
            self.assertGreaterEqual(mins(c["calc_iftar"]), mins(c["iftar"]), c)  # break later
        self.assertTrue(R.IFB_SOURCE["calculated"])
        self.assertIn("Calculated", RT.CALC_LABEL["method"])
        self.assertIn("15 Dec 2026", RT.CALC_LABEL["checked"])


class ParseTests(TestCase):
    TODAY = date(2026, 12, 25)
    REF = date(2026, 12, 15)

    def test_csv_and_pdf_text_bangla_digits_months(self):
        txt = "\n".join([
            "Islamic Foundation Bangladesh — Ramadan 1448",        # title: skipped
            "ঢাকা জেলা",                                            # district heading
            "রমজান,তারিখ,বার,সেহরি,ফজর,ইফতার",                     # header: skipped
            "১\t৯ ফেব্রুয়ারি\tমঙ্গলবার\t৫:১৮\t৫:২১\t৫:৫২",       # PDF row (sehri, fajr, iftar)
            "৩০ ১০ মার্চ বুধবার ৪:৫৭ ৫:০০ ৬:০৭",
            "district,date,sehri,iftar",
            "Chittagong,10/02/2027,05:12,17:50",                   # old spelling, d/m/y
            "Cox's Bazar,2027-02-09,5:12 am,5:50 pm",
            "2027-02-11,5:16,5:54",                                # under the Dhaka heading
        ])
        rows, probs, ignored = RT.parse(txt, today=self.TODAY, ref=self.REF)
        self.assertEqual(probs, [])
        self.assertEqual(ignored, 3)
        self.assertEqual(rows, [
            ("dhaka", date(2027, 2, 9), "05:18", "17:52"),
            ("dhaka", date(2027, 3, 10), "04:57", "18:07"),
            ("chattogram", date(2027, 2, 10), "05:12", "17:50"),
            ("coxsbazar", date(2027, 2, 9), "05:12", "17:50"),
            ("dhaka", date(2027, 2, 11), "05:16", "17:54"),
        ])

    def test_problems_have_line_numbers_and_typos_are_refused(self):
        txt = "\n".join([
            "2027-02-09,5:18,5:52",           # 1: no district yet
            "Dhka,2027-02-09,5:18,5:52",      # 2: not a district
            "dhaka,2027-02-31,5:18,5:52",     # 3: no such date
            "dhaka,2027-02-09,5:18",          # 4: one time only
            "dhaka,2027-02-09,4:18,5:52",     # 5: an hour off = typo
            "dhaka,2027-02-09,7:18,5:52",     # 6: not pre-dawn
            "dhaka,2029-02-09,5:18,5:52",     # 7: too far ahead
            "dhaka,2027-02-09,5:18,9:52",     # 8: 21:52 not an evening time
        ])
        rows, probs, _ = RT.parse(txt, today=self.TODAY, ref=self.REF)
        self.assertEqual(rows, [])
        self.assertEqual(probs, [(1, "rt_no_district"), (2, "rt_unknown_district"),
                                 (3, "rt_bad_date"), (4, "rt_need_times"), (5, "rt_far"),
                                 (6, "rt_sehri_range"), (7, "rt_date_range"),
                                 (8, "rt_iftar_range")])
        self.assertEqual(RT.parse("x\n" * (RT.MAX_LINES + 1), today=self.TODAY),
                         ([], [(0, "rt_too_many")], 0))

    def test_meta(self):
        t = self.TODAY
        self.assertEqual(RT.validate_meta("", None, t), ["rt_need_source", "rt_need_published"])
        self.assertEqual(RT.validate_meta("IFB", t + timedelta(days=1), t), ["rt_published_future"])
        self.assertEqual(RT.validate_meta("IFB", t, t), [])


class TableApiTests(TestCase):
    def setUp(self):
        self.c = cl(mk("01711358110"))
        self.today = timezone.localdate()

    def times(self, q="district=dhaka"):
        r = self.c.get(V + "/ramadan/times?" + q)
        self.assertEqual(r.status_code, 200)
        return r.json()

    def month(self, start):
        r = self.c.get(V + "/ramadan/month?district=dhaka&start=%s&days=30" % start.isoformat())
        self.assertEqual(r.status_code, 200)
        return r.json()

    def test_calculated_and_labelled_by_default(self):
        t = self.times()
        self.assertEqual(t["table"]["kind"], "calculated")
        self.assertFalse(t["table"]["official"])
        self.assertIn("Calculated", t["table"]["method"])
        m = self.month(self.today)
        self.assertEqual(m["table"]["kind"], "calculated")
        self.assertEqual(m["table"]["official_days"], 0)
        self.assertTrue(all(d["kind"] == "calculated" for d in m["days"]))

    def test_official_rows_only_after_switch_on_with_source_and_date(self):
        rows = made_up_rows("dhaka", self.today, 30)
        rows = [r for r in rows if r[1] != self.today + timedelta(days=5)]  # one day missing
        RT.add_rows(None, rows, "Islamic Foundation Bangladesh, test", self.today)
        calc = self.times()
        self.assertEqual(calc["table"]["kind"], "calculated")         # pasted, not yet on
        self.assertEqual(calc["sehri_end"], R._shift_hhmm(rows[0][2], 1))
        self.assertEqual(RT.set_on(None, True)[0], [])
        t = self.times()
        self.assertEqual((t["sehri_end"], t["iftar"]), (rows[0][2], rows[0][3]))
        self.assertEqual(t["table"]["kind"], "official")
        self.assertEqual(t["table"]["source"], "Islamic Foundation Bangladesh, test")
        self.assertEqual(t["table"]["published"], self.today.isoformat())
        # GPS -> nearest district headquarters -> that district's official row
        g = self.times("lat=23.80&lon=90.41")
        self.assertEqual(g["table"]["kind"], "official")
        # a district without rows stays calculated
        self.assertEqual(self.times("district=sylhet")["table"]["kind"], "calculated")
        # the raw astronomical method is never mixed with the table
        self.assertNotIn("table", self.times("district=dhaka&method=karachi"))
        m = self.month(self.today)
        self.assertEqual(m["table"]["kind"], "official")
        self.assertEqual(m["table"]["official_days"], 29)
        gap = [d for d in m["days"] if d["kind"] == "calculated"]
        self.assertEqual([d["date"] for d in gap], [(self.today + timedelta(days=5)).isoformat()])
        self.assertIn("Calculated", m["calculated_label"]["method"])
        self.assertEqual(m["days"][0]["sehri_end"], rows[0][2])
        # off again -> calculated everywhere
        RT.set_on(None, False)
        self.assertEqual(self.times()["table"]["kind"], "calculated")

    def test_switch_on_needs_rows_and_clear(self):
        self.assertEqual(RT.set_on(None, True)[0], ["rt_need_rows"])
        RT.add_rows(None, made_up_rows("dhaka", self.today, 2), "IFB", self.today)
        self.assertEqual(RT.set_on(None, True)[0], [])
        sm = RT.summary()
        self.assertEqual((sm["districts"], sm["rows"], sm["max_diff"]), (1, 2, 1))
        self.assertEqual(len(sm["missing"]), 63)
        RT.clear(None)
        self.assertEqual(self.times()["table"]["kind"], "calculated")
        self.assertEqual(RT.summary()["rows"], 0)
        self.assertEqual(AdminFlagState.objects.get(key=RT.KEY).audit[0]["action"], "clear")

    def test_expected_start_follows_the_official_table_until_the_committee(self):
        start = self.today + timedelta(days=20)
        RT.add_rows(None, made_up_rows("dhaka", start, 30), "IFB", self.today)
        self.assertEqual(RO.info(self.today)["basis"], "tabular")          # not on yet
        RT.set_on(None, True)
        a = RO.info(self.today)
        self.assertTrue(a["approximate"])
        self.assertFalse(a["official"])
        self.assertEqual(a["basis"], "ifb_calendar")
        self.assertEqual(a["start"], start.isoformat())
        self.assertEqual(a["end"], (start + timedelta(days=29)).isoformat())
        self.assertEqual(a["expected_source"], "IFB")
        # the month table defaults to that start
        r = self.c.get(V + "/ramadan/month?district=dhaka").json()
        self.assertEqual(r["days"][0]["date"], start.isoformat())
        self.assertEqual(r["days"][0]["kind"], "official")
        # the committee's announcement wins (one day later)
        RO.save(None, start + timedelta(days=1), start + timedelta(days=31), "Committee")
        a = RO.info(self.today)
        self.assertTrue(a["official"])
        self.assertEqual(a["start"], (start + timedelta(days=1)).isoformat())
        r = self.c.get(V + "/ramadan/month?district=dhaka").json()
        self.assertEqual(r["days"][0]["date"], (start + timedelta(days=1)).isoformat())
        self.assertEqual(r["days"][-1]["kind"], "calculated")   # day 30 is past the table
        # a finished timetable no longer moves the estimate
        self.assertIsNone(RT.expected_dates(start + timedelta(days=40)))

    def test_cached_read_is_one_small_query(self):
        RT.add_rows(None, made_up_rows("dhaka", self.today, 30), "IFB", self.today)
        RT.state()
        with CaptureQueriesContext(connection) as q:
            RT.state()
            RT.state()
        self.assertEqual(len(q), 2)


class TableOwnerAdminTests(OwnerBase):
    def test_paste_problems_on_off_clear_audited(self):
        self.ready()
        today = timezone.localdate()
        rows = made_up_rows("dhaka", today, 3)
        text = "ঢাকা\n" + "\n".join("%s,%s,%s" % (d.isoformat(), s, i) for _c, d, s, i in rows)
        # source + date required
        r = self.post("/owner/world", {"action": "ramadan_table", "table": text})
        self.assertEqual(r.status_code, 400)
        self.assertEqual(RT.summary()["rows"], 0)
        # good rows saved, bad line reported with its number, text kept
        r = self.post("/owner/world", {"action": "ramadan_table", "table": text + "\nDhka,2027-01-01,5:00,6:00",
                                       "source": "IFB test", "published": today.isoformat()})
        self.assertEqual(r.status_code, 400)
        page = r.content.decode()
        self.assertTrue(any(x in page for x in ("লাইন 5:", "লাইন ৫:", "Line 5:")))
        self.assertTrue("৬৪ জেলার কোনোটি নয়" in page or "not one of the 64 districts" in page)
        self.assertEqual(RT.summary()["rows"], 3)
        a = OwnerAudit.objects.filter(action="ramadan.table").first()
        self.assertEqual(a.after["added"], 3)
        self.assertEqual(a.after["missing_n"], 63)
        r = self.post("/owner/world", {"action": "ramadan_table", "table": text,
                                       "source": "IFB test", "published": today.isoformat()})
        self.assertEqual(r.status_code, 302)
        # on -> phones get official; page says so
        self.assertEqual(self.post("/owner/world", {"action": "ramadan_table_on", "on": "1"}).status_code, 302)
        self.assertTrue(RT.summary()["on"])
        self.assertTrue(OwnerAudit.objects.filter(action="ramadan.table.on").exists())
        en = self.c.get("/owner/world?lang=en").content.decode()
        self.assertIn("Sehri &amp; iftar table (64 districts)", en)
        self.assertIn("official table", en)
        self.assertIn("05:18 / 17:52", en)      # the published Dhaka check is shown
        self.assertIn("সেহরি ও ইফতারের সময়সূচি", self.c.get("/owner/world?lang=bn").content.decode())
        # clear needs the confirm box
        self.assertEqual(self.post("/owner/world", {"action": "ramadan_table_clear"}).status_code, 400)
        self.assertEqual(self.post("/owner/world", {"action": "ramadan_table_clear",
                                                    "confirm": "1"}).status_code, 302)
        self.assertEqual(RT.summary()["rows"], 0)
        self.assertFalse(RT.summary()["on"])
        # on with nothing -> refused
        self.assertEqual(self.post("/owner/world", {"action": "ramadan_table_on", "on": "1"}).status_code, 400)

    def test_not_owner_cannot_paste(self):
        today = timezone.localdate()
        self.assertEqual(self.c.post("/owner/world", {"action": "ramadan_table", "table": "dhaka,%s,5:00,18:00" % today,
                                                      "source": "x", "published": today.isoformat()}).status_code, 302)
        self.assertEqual(RT.summary()["rows"], 0)
