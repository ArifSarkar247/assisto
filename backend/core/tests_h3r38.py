"""h3-rel row 38 (home live feed + today's facts: reliability 6 -> 7,
privacy 6 -> 7). Every source is the recorded fake of tests_p4_world (no
real price / weather / sports / search API); the AI is the fake provider.

Found 24 Dec (each a test first, failing on the -pre branch):
1. "Ask the web": the AI step was masked, but the SEARCH provider (Brave /
   Tavily, a third party) got the raw question — a phone number, NID or
   e-mail typed into it left the server as is. A question that is ONLY such
   details was searched too.
2. One source whose stored answer had an odd shape (weather "next" not a
   list) made /world/today a 500: prayer times, gold, news — every card
   lost because of one.
3. Currency card when the market source is down and only the Bangladesh
   Bank rate exists: the card's own source was "" (no attribution on the
   card, the home tile showed no source).
"""
import json
from datetime import timedelta
from unittest import mock
from urllib.parse import unquote_plus

from django.utils import timezone

from core import world_service as SVC
from core.models import WorldFeed
from core.tests_p4_world import _WBase

PHONE = "01711000538"
EMAIL = "rina.h3@example.com"
NID = "1990123456789"


class _Spy(_WBase):
    def setUp(self):
        super().setUp()
        self.sent = []
        net = self.net

        def spy(method, url, headers=None, body=None, timeout=None):
            self.sent.append(unquote_plus(url) + " " + (body.decode("utf-8", "replace")
                                                       if isinstance(body, bytes) else
                                                       str(body or "")))
            return net(method, url, headers, body, timeout)
        p = mock.patch.object(SVC, "_fetch", spy)
        p.start()
        self.addCleanup(p.stop)

    def today(self, lang="en"):
        r = self.client.get("/api/v1/world/today", HTTP_ACCEPT_LANGUAGE=lang)
        return r


# ------------------------------------------------------------------ 1
class SearchPrivacyTests(_Spy):
    def _private(self):
        for blob in self.sent:
            for part in (PHONE, PHONE[1:], EMAIL, NID):
                self.assertNotIn(part, blob, "sent to the search provider: %s" % part)

    def test_brave_never_gets_phone_email_or_nid(self):
        self.keys(web_search={"provider": "brave", "brave_api_key": "b-test",
                              "cost_per_search_usd": "0.005"})
        self.llm()
        r = self.ask("passport fee for %s, mail %s, NID %s" % (PHONE, EMAIL, NID))
        self.assertEqual(r.status_code, 200, r.content[:300])
        self.assertTrue(any("api.search.brave.com" in b for b in self.sent))
        self._private()
        self.assertTrue(any("passport fee" in b for b in self.sent))   # the real question goes

    def test_tavily_never_gets_them_either(self):
        self.keys(web_search={"provider": "tavily", "tavily_api_key": "t-test"})
        self.llm("লাগবে স্মার্ট কার্ড [১]।")
        r = self.ask("%s নম্বরের জন্য BMET ছাড়পত্র কীভাবে? %s" % (PHONE, EMAIL), "bn")
        self.assertEqual(r.status_code, 200, r.content[:300])
        self.assertTrue(any("api.tavily.com" in b for b in self.sent))
        self._private()

    def test_a_question_of_only_private_details_is_never_searched_or_charged(self):
        self.keys(web_search={"provider": "brave", "brave_api_key": "b-test",
                              "cost_per_search_usd": "0.005"})
        self.llm()
        r = self.ask("%s %s" % (PHONE, EMAIL))
        self.assertEqual(r.status_code, 400, r.content[:300])
        self.assertEqual(r.json()["reason"], "private_only")
        self.assertTrue(r.json()["message"])
        self.assertFalse(any("brave" in b for b in self.sent))
        self.u.refresh_from_db()
        self.assertEqual(self.u.ai_credits, 20)


# ------------------------------------------------------------------ 2
class OneBadSourceTests(_Spy):
    def test_one_odd_source_costs_only_its_own_card(self):
        row = SVC._feed("weather_dhaka", "weather")
        row.payload = {"temp": 30, "symbol": "cloudy", "next": "soon"}   # odd shape
        row.last_ok_at = row.fetched_at = timezone.now()
        row.save()
        r = self.today()
        self.assertEqual(r.status_code, 200, r.content[:300])           # before: 500
        j = r.json()
        self.assertIn("prayer", j["cards"])
        self.assertEqual(j["hidden"].get("weather"), "unavailable")
        self.assertNotIn("weather", j["cards"])

    def test_a_dead_source_keeps_every_other_card(self):
        self.net.routes["https://api.met.no/"] = (503, b"")
        self.net.routes["https://open.er-api.com/"] = TimeoutError("timed out")
        r = self.today()
        self.assertEqual(r.status_code, 200)
        j = r.json()
        self.assertIn("prayer", j["cards"])
        self.assertIn("notices", j["cards"])
        self.assertEqual(j["hidden"].get("weather"), "unavailable")
        self.assertEqual(j["hidden"].get("currency"), "unavailable")
        # a dead source is not asked again on the next open (back-off)
        n = len(self.sent)
        self.assertEqual(self.today().status_code, 200)
        self.assertEqual(len([b for b in self.sent[n:] if "api.met.no" in b]), 0)

    def test_stale_source_is_labelled_with_its_time_not_shown_as_today(self):
        row = SVC._feed("weather_dhaka", "weather")
        self.assertEqual(self.today().status_code, 200)               # first fetch (fake)
        row.refresh_from_db()
        WorldFeed.objects.filter(pk=row.pk).update(
            last_ok_at=timezone.now() - timedelta(days=2),
            fetched_at=timezone.now())
        j = self.today().json()
        self.assertNotIn("weather", j["cards"])
        self.assertEqual(j["hidden"].get("weather"), "stale")
        self.assertTrue(j["hidden_since"].get("weather"))


# ------------------------------------------------------------------ 3
class SourceAttributionTests(_Spy):
    def test_every_card_names_its_source_and_time(self):
        SVC.set_admin_value(None, "gold_22k", 152500, timezone.localdate())
        SVC.set_admin_value(None, "fx_usd_bb", 122.35, timezone.localdate())
        j = self.today().json()
        for cid, card in j["cards"].items():
            if cid in ("prayer", "notices"):
                continue                     # a calculation / a list of official links
            if cid.startswith("news_"):
                for it in card["items"]:
                    self.assertTrue(it.get("source"), (cid, it))
                continue
            self.assertTrue(card.get("source"), cid)
            self.assertTrue(card.get("updated") or card.get("fetched_at"), cid)
        self.assertTrue(j["cards"]["currency"]["official"]["source"])

    def test_official_rate_only_card_still_names_its_source(self):
        self.net.routes["https://open.er-api.com/"] = (500, b"")
        SVC.set_admin_value(None, "fx_usd_bb", 122.35, timezone.localdate())
        c = self.today().json()["cards"]["currency"]
        self.assertEqual(c["rows"], [])
        self.assertEqual(c["source"], "Bangladesh Bank")              # before: ""
        self.assertIn("bb.org.bd", c["source_url"])
        self.assertTrue(c["updated"])

    def test_today_has_nothing_personal_in_it(self):
        j = self.today().json()
        blob = json.dumps(j, ensure_ascii=False)
        self.assertNotIn(self.u.phone, blob)
        self.assertNotIn("01700009101", blob)
