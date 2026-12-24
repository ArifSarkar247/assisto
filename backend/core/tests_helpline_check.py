"""design-1-batch-b (owner 40): every Probashi helpline number shows its
official source + the date it was last confirmed there; a monthly read-only
job re-checks the pages (no call is ever placed; no network in these tests).

* number_on_page: ASCII or Bangla digits, spaces/dashes between digits, the
  +880 / 0 forms of the same number; no partial-number matches.
* run(): page shows the number -> ok + today's date; page loads without it ->
  missing -> call_ok False in the API (the source link stays); page unreachable
  -> the last result is kept.
* the API: dial is ASCII digits always; checked + call_ok on every helpline.
"""
from unittest import mock

from django.test import SimpleTestCase, TestCase
from rest_framework.test import APITestCase

from core import helpline_checks as HC
from core import ops_health as H
from core.logic import official_info as OI
from core.models import User


class NumberOnPageTests(SimpleTestCase):
    def test_forms(self):
        self.assertTrue(OI.number_on_page("16135", "<p>Call <b>16135</b> any time</p>"))
        self.assertTrue(OI.number_on_page("16135", "হটলাইন: ১৬১৩৫"))
        self.assertTrue(OI.number_on_page("+8809610102030", "From abroad: +88 0961-010-2030"))
        self.assertTrue(OI.number_on_page("+8809610102030", "ফোন ০৯৬১০১০২০৩০"))
        self.assertTrue(OI.number_on_page("999", "Dial 999 for police"))

    def test_no_partial_match(self):
        self.assertFalse(OI.number_on_page("16135", "Ref 9916135 2020"))
        self.assertFalse(OI.number_on_page("999", "Price 1999 taka"))
        self.assertFalse(OI.number_on_page("16135", ""))

    def test_apply_check(self):
        self.assertEqual(OI.apply_check({}, "ok", "2026-12-02"),
                         {"state": "ok", "checked": "2026-12-02", "tried": "2026-12-02"})
        kept = OI.apply_check({"state": "ok", "checked": "2026-11-02"}, "unreachable", "2026-12-02")
        self.assertEqual((kept["state"], kept["checked"], kept["tried"]), ("ok", "2026-11-02", "2026-12-02"))
        self.assertEqual(OI.apply_check(None, "unreachable", "2026-12-02")["state"], "unchecked")

    def test_view_defaults_to_the_manual_check(self):
        v = OI.helpline_view({}, None)
        self.assertEqual(v, {"checked": OI.CHECKED_CORNERS, "call_ok": True})
        self.assertFalse(OI.helpline_view({}, {"state": "missing", "checked": "2026-12-02"})["call_ok"])

    def test_every_helpline_has_ascii_dial_and_official_source(self):
        for h in OI.PROBASHI["helplines"]:
            self.assertRegex(h["dial"], r"^\+?[0-9]+$")
            self.assertTrue(h["source"].startswith("https://"))

    def test_monthly_job_registered(self):
        j = H.JOB_BY_NAME["helpline_check"]
        self.assertEqual(j.schedule, "40 4 2 * *")


class RunTests(TestCase):
    def test_ok_missing_unreachable(self):
        pages = {"https://wewb.gov.bd": "Probash-Bondhu 16135 (Bangladesh) · abroad +88 09610102030",
                 "https://www.police.gov.bd": "<html>No number here</html>"}
        out = dict(HC.run(fetch=lambda u: pages[u], today="2026-12-02"))
        self.assertEqual(out, {"probashbondhu": "ok", "probashbondhu_abroad": "ok", "national_999": "missing"})
        data = HC.load()
        self.assertEqual(data["probashbondhu"]["checked"], "2026-12-02")
        self.assertEqual(data["national_999"]["state"], "missing")

        def down(url):
            raise IOError("network")
        out = dict(HC.run(fetch=down, today="2027-01-02"))
        self.assertEqual(set(out.values()), {"unreachable"})
        data = HC.load()
        self.assertEqual(data["probashbondhu"]["state"], "ok")          # kept
        self.assertEqual(data["probashbondhu"]["checked"], "2026-12-02")  # not moved on
        self.assertEqual(data["probashbondhu"]["tried"], "2027-01-02")

    def test_command_never_dials_and_uses_fetch_only(self):
        from django.core.management import call_command
        with mock.patch("core.helpline_checks._fetch", return_value="16135 +88 09610102030 999") as f:
            call_command("helpline_check")
        self.assertTrue(f.called)
        self.assertTrue(all(v["state"] == "ok" for v in HC.load().values()))


class ApiTests(APITestCase):
    def setUp(self):
        self.u = User.objects.create_user(name="HL", phone="01700000951", password="pw")
        self.client.force_authenticate(self.u)

    def test_helplines_carry_checked_and_call_ok(self):
        HC.run(fetch=lambda u: "16135 +88 09610102030" if "wewb" in u else "nothing", today="2026-12-02")
        for lang in ("bn", "en"):
            r = self.client.get("/api/v1/official-info/probashi", HTTP_ACCEPT_LANGUAGE=lang)
            self.assertEqual(r.status_code, 200, r.content)
            rows = {h["id"]: h for h in r.json()["helplines"]}
            self.assertEqual(rows["probashbondhu"]["checked"], "2026-12-02")
            self.assertTrue(rows["probashbondhu"]["call_ok"])
            self.assertFalse(rows["national_999"]["call_ok"])
            self.assertTrue(rows["national_999"]["source"].startswith("https://"))
            for h in rows.values():
                self.assertRegex(h["dial"], r"^\+?[0-9]+$")   # dial: ASCII digits always
