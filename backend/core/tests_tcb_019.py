"""Owner order 019 (25 Dec 2026): TCB fetch allowed WITH conditions.

* at most one network attempt a Dhaka day;
* robots.txt obeyed (disallow = no fetch, last list kept);
* honest User-Agent naming Assisto + the support address;
* the file cached (same link / 304 / same hash = no rewrite);
* a failure keeps the last list and its date;
* every price in the API carries "সূত্র: TCB, <date>" / "Source: TCB, <date>".
No real network: requests / _get are mocked.
"""
import os
import tempfile
from datetime import date
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from core import official_prices as OP
from core import tcb_prices
from core.tests_moneybar import FILE_URL, LIST_HTML, _tcb_rows, _xlsx_bytes

DAY = date(2026, 12, 25)


class _Net:
    """Stands in for tcb_prices._get (the real network function)."""

    def __init__(self, xlsx, fail=False):
        self.xlsx, self.fail, self.calls = xlsx, fail, []

    def __call__(self, url, verify=True, headers=None, meta=None):
        self.calls.append((url, dict(headers or {})))
        if self.fail:
            raise OSError("tcb.gov.bd down")
        if url == tcb_prices.LIST_URL:
            return LIST_HTML.encode()
        if meta is not None:
            meta["etag"], meta["last_modified"] = '"abc"', "Thu, 24 Dec 2026 06:00:00 GMT"
        return self.xlsx


def _allow(url):
    return True


class TcbPoliteFetchTests(TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.path = os.path.join(self.dir, "tcb.json")
        self.net = _Net(_xlsx_bytes(_tcb_rows()))

    def run_fetch(self, today=DAY, robots=_allow, net=None):
        with mock.patch.object(tcb_prices, "_get", net or self.net):
            return tcb_prices.fetch_and_store(path=self.path, today=today, robots=robots)

    def test_once_a_day_guard(self):
        st, _ = self.run_fetch()
        self.assertEqual(st, "updated")
        n = len(self.net.calls)
        self.assertEqual(n, 2)                                   # listing + file
        st2, payload = self.run_fetch()
        self.assertEqual(st2, "already_today")
        self.assertEqual(len(self.net.calls), n)                 # NO request the same day
        self.assertEqual(payload["date"], "2026-11-01")          # last list still served
        st3, _ = self.run_fetch(today=date(2026, 12, 26))        # next day: allowed again
        self.assertEqual(st3, "unchanged")                       # same link = no download
        self.assertEqual(self.net.calls[-1][0], tcb_prices.LIST_URL)

    def test_attempt_counts_even_when_it_fails(self):
        with self.assertRaises(OSError):
            self.run_fetch(net=_Net(b"", fail=True))
        self.assertEqual(tcb_prices.load_state(self.path)["last_result"], "error")
        st2, _ = self.run_fetch()
        self.assertEqual(st2, "already_today")                   # still one attempt a day
        self.assertEqual(self.net.calls, [])

    def test_honest_user_agent_header(self):
        self.assertIn("Assisto", tcb_prices.USER_AGENT)
        self.assertIn("support@lifeassisto.com", tcb_prices.USER_AGENT)
        resp = mock.Mock(status_code=200, headers={"ETag": '"e1"'})
        resp.iter_content.return_value = [b"data"]
        with mock.patch("requests.get", return_value=resp) as g:
            meta = {}
            self.assertEqual(tcb_prices._get(FILE_URL, meta=meta), b"data")
        self.assertEqual(g.call_args.kwargs["headers"]["User-Agent"], tcb_prices.USER_AGENT)
        self.assertEqual(meta["etag"], '"e1"')
        robots_resp = mock.Mock(status_code=404, text="")
        with mock.patch("requests.get", return_value=robots_resp) as g:
            self.assertTrue(tcb_prices.robots_allows(tcb_prices.LIST_URL))
        self.assertEqual(g.call_args.kwargs["headers"]["User-Agent"], tcb_prices.USER_AGENT)
        self.assertEqual(g.call_args.args[0], "https://tcb.gov.bd/robots.txt")

    def test_robots_rules(self):
        deny = lambda u: (200, "User-agent: *\nDisallow: /\n")          # noqa: E731
        deny_us = lambda u: (200, "User-agent: AssistoBot\nDisallow: /pages/\n")  # noqa: E731
        allow = lambda u: (200, "User-agent: *\nDisallow: /admin/\n")   # noqa: E731
        self.assertFalse(tcb_prices.robots_allows(tcb_prices.LIST_URL, deny))
        self.assertFalse(tcb_prices.robots_allows(tcb_prices.LIST_URL, deny_us))
        self.assertTrue(tcb_prices.robots_allows(tcb_prices.LIST_URL, allow))
        self.assertTrue(tcb_prices.robots_allows(tcb_prices.LIST_URL, lambda u: (404, "")))
        self.assertFalse(tcb_prices.robots_allows(tcb_prices.LIST_URL, lambda u: (503, "")))

        def boom(u):
            raise OSError("down")
        self.assertFalse(tcb_prices.robots_allows(tcb_prices.LIST_URL, boom))

    def test_robots_disallow_means_no_fetch_and_last_list_kept(self):
        self.run_fetch()
        n = len(self.net.calls)
        st, payload = self.run_fetch(today=date(2026, 12, 26), robots=lambda u: False)
        self.assertEqual(st, "robots_disallow")
        self.assertEqual(len(self.net.calls), n)                 # nothing requested
        self.assertEqual(payload["date"], "2026-11-01")
        self.assertEqual(tcb_prices.load_state(self.path)["last_result"], "robots_disallow")

    def test_robots_disallow_on_file_host(self):
        st, _ = self.run_fetch(robots=lambda u: u == tcb_prices.LIST_URL)
        self.assertEqual(st, "robots_disallow")
        self.assertEqual([u for u, _h in self.net.calls], [tcb_prices.LIST_URL])
        self.assertIsNone(tcb_prices.load(self.path))

    def test_conditional_get_and_hash_cache(self):
        self.run_fetch()
        # a new link next day, same bytes: the file is fetched once, then the
        # same SHA-256 = 'unchanged' and the list is not rewritten
        with open(self.path, encoding="utf-8") as fh:
            first = fh.read()
        other = FILE_URL.replace("abc.xlsx", "def.xlsx")
        html = LIST_HTML.replace(FILE_URL, other).encode()
        calls = []

        def get(url, verify=True, headers=None, meta=None):
            calls.append((url, dict(headers or {})))
            if url == tcb_prices.LIST_URL:
                return html
            return self.net.xlsx
        st, _ = self.run_fetch(today=date(2026, 12, 26), net=get)
        self.assertEqual(st, "unchanged")
        with open(self.path, encoding="utf-8") as fh:
            self.assertEqual(fh.read(), first)
        state = tcb_prices.load_state(self.path)
        self.assertEqual(state["file"]["url"], other)
        self.assertEqual(len(state["file"]["sha256"]), 64)

        # the same new link again: If-None-Match / If-Modified-Since sent;
        # a 304 answer = 'unchanged'
        def get304(url, verify=True, headers=None, meta=None):
            calls.append((url, dict(headers or {})))
            if url == tcb_prices.LIST_URL:
                return html
            raise tcb_prices.NotModified(url)
        state["file"]["etag"] = '"e9"'
        state["file"]["last_modified"] = "Fri, 25 Dec 2026 06:00:00 GMT"
        tcb_prices.save_state(state, self.path)
        st, _ = self.run_fetch(today=date(2026, 12, 27), net=get304)
        self.assertEqual(st, "unchanged")
        self.assertEqual(calls[-1][1].get("If-None-Match"), '"e9"')
        self.assertEqual(calls[-1][1].get("If-Modified-Since"),
                         "Fri, 25 Dec 2026 06:00:00 GMT")

    def test_failure_keeps_last_list_and_date(self):
        self.run_fetch()
        with override_settings(TCB_PRICES_PATH=self.path):
            with self.assertRaises(OSError):
                self.run_fetch(today=date(2026, 12, 26), net=_Net(b"", fail=True))
            v = tcb_prices.public_view(today=date(2026, 12, 26))
        self.assertTrue(v["connected"])
        self.assertEqual(v["date"], "2026-11-01")                 # the last real date
        self.assertTrue(v["stale"])
        self.assertEqual(len(v["items"]), 3)                      # never guessed / emptied
        self.assertTrue(v["last_attempt_failed"])
        self.assertEqual(v["last_attempt_day"], "2026-12-26")
        self.assertEqual(v["source_line_bn"], "সূত্র: TCB, ১ নভেম্বর ২০২৬")


class TcbSourceLineTests(TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.path = os.path.join(self.dir, "tcb.json")
        xlsx = _xlsx_bytes(_tcb_rows())
        tcb_prices.fetch_and_store(
            lambda u, verify=True: LIST_HTML.encode() if u == tcb_prices.LIST_URL else xlsx,
            self.path)

    def test_source_lines(self):
        self.assertEqual(tcb_prices.source_lines("TCB", "2026-12-24"),
                         {"bn": "সূত্র: TCB, ২৪ ডিসেম্বর ২০২৬", "en": "Source: TCB, 24 Dec 2026"})
        self.assertEqual(tcb_prices.source_lines("TCB", None), {"bn": "", "en": ""})

    def test_every_price_in_the_api_has_source_and_date(self):
        user = get_user_model().objects.create_user(name="Tc", phone="01711019019",
                                                    password="x-pass-1234")
        c = APIClient()
        c.force_authenticate(user)
        with override_settings(TCB_PRICES_PATH=self.path):
            body = c.get("/api/v1/prices/official").json()
        self.assertEqual(body["source_line_bn"], "সূত্র: TCB, ১ নভেম্বর ২০২৬")
        self.assertEqual(body["source_line_en"], "Source: TCB, 1 Nov 2026")
        self.assertEqual(len(body["items"]), 3)
        for it in body["items"]:
            self.assertEqual(it["source_line_bn"], "সূত্র: TCB, ১ নভেম্বর ২০২৬")
            self.assertEqual(it["source_line_en"], "Source: TCB, 1 Nov 2026")

    def test_owner_entered_dam_row_names_its_own_source_and_date(self):
        owner = get_user_model().objects.create_user(name="Ow", phone="01711019020",
                                                     password="x-pass-1234")
        rows, probs = OP.parse_csv("DAM,Potato,per kg,25,28,2026-12-20,potato",
                                   today=date(2026, 12, 24))
        self.assertEqual(probs, [])
        OP.save_rows(owner, rows)
        with override_settings(TCB_PRICES_PATH=self.path):
            v = OP.merged_view(tcb_prices.public_view(date(2026, 12, 24)), date(2026, 12, 24))
        dam = [it for it in v["items"] if it.get("source") == "DAM"][0]
        self.assertEqual(dam["source_line_en"], "Source: DAM, 20 Dec 2026")
        self.assertEqual(dam["source_line_bn"], "সূত্র: DAM, ২০ ডিসেম্বর ২০২৬")
        for it in v["items"]:
            self.assertTrue(it["source_line_bn"].startswith("সূত্র: "))

    def test_bazar_estimate_line_carries_source_and_date(self):
        from core.logic import estimate_templates as ET
        owner = get_user_model().objects.create_user(name="Ow2", phone="01711019021",
                                                     password="x-pass-1234")
        rows, _ = OP.parse_csv("DAM,Sugar,per kg,120,130,2026-12-20,sugar",
                               today=date(2026, 12, 24))
        OP.save_rows(owner, rows)
        with override_settings(TCB_PRICES_PATH=self.path):
            r = ET.compute("bazar", {"sugar_kg": 2}, rates={}, lang="bn",
                           official=OP.resolver(date(2026, 12, 24)))
        sugar = [ln for ln in r["lines"] if ln["id"] == "sugar"][0]
        self.assertEqual(sugar["rate_src"]["kind"], "official")
        self.assertEqual(sugar["rate_src"]["source_line_bn"], "সূত্র: DAM, ২০ ডিসেম্বর ২০২৬")
        self.assertEqual(sugar["rate_src"]["source_line_en"], "Source: DAM, 20 Dec 2026")
