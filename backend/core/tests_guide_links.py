"""design-1-batch-c (owner 44): every Service guide link is an official
.gov.bd page, checked monthly (read-only), and the "fees and rules can change,
check the official portal" line stays in the guide payload."""
from django.test import SimpleTestCase, TestCase

from core import guide_link_checks as GL
from core.logic import govt_guide as GG
from core.ops_health import JOBS


class OfficialLinksTests(SimpleTestCase):
    def test_every_link_is_https_gov_bd(self):
        links = GL.guide_links()
        self.assertGreater(len(links), 10)
        bad = [u for u in links if not GL.is_official(u)]
        self.assertEqual(bad, [], "not an official https .gov.bd link: %s" % bad)

    def test_is_official_rules(self):
        self.assertTrue(GL.is_official("https://www.epassport.gov.bd/instructions/passport-fees"))
        self.assertTrue(GL.is_official("https://bdris.gov.bd"))
        self.assertFalse(GL.is_official("http://bdris.gov.bd"))          # not https
        self.assertFalse(GL.is_official("https://epassport-gov.bd.example.com"))
        self.assertFalse(GL.is_official("https://fakegov.bd"))           # not under .gov.bd
        self.assertFalse(GL.is_official("https://example.com/?u=gov.bd"))

    def test_disclaimer_line_kept_in_both_languages(self):
        bn = GG.localized("bn")
        en = GG.localized("en")
        self.assertIn("বদলাতে পারে", bn["disclaimer"])
        self.assertIn("যাচাই", bn["disclaimer"])
        self.assertIn("change", en["disclaimer"])
        self.assertIn("official portal", en["disclaimer"])
        for s in bn["services"] + en["services"]:
            self.assertTrue(s.get("disclaimer"), s.get("key"))

    def test_monthly_job_registered(self):
        job = [j for j in JOBS if j.name == "guide_link_check"]
        self.assertEqual(len(job), 1)
        self.assertEqual(job[0].schedule.split()[2:], ["2", "*", "*"])  # once a month

    def test_apply_check_keeps_last_state_when_unreachable(self):
        r = GL.apply_check(None, "ok", "2026-12-01")
        self.assertEqual(r, {"state": "ok", "checked": "2026-12-01", "tried": "2026-12-01"})
        r2 = GL.apply_check(r, "unreachable", "2027-01-02")
        self.assertEqual(r2["state"], "ok")
        self.assertEqual(r2["checked"], "2026-12-01")
        self.assertEqual(r2["tried"], "2027-01-02")
        r3 = GL.apply_check(r2, "broken", "2027-02-02")
        self.assertEqual((r3["state"], r3["checked"]), ("broken", "2027-02-02"))


class RunTests(TestCase):
    def test_run_records_each_link_without_network(self):
        links = GL.guide_links()
        broken = links[0]

        def fetch(url):
            if url == links[1]:
                raise IOError("timeout")
            return 404 if url == broken else 200

        out = dict(GL.run(fetch=fetch, today="2026-12-24"))
        self.assertEqual(out[broken], "broken")
        self.assertEqual(out[links[1]], "unreachable")
        self.assertEqual(out[links[2]], "ok")
        data = GL.load()
        self.assertEqual(data[broken]["state"], "broken")
        self.assertEqual(data[links[1]]["state"], "unchecked")
        self.assertEqual(data[links[2]]["checked"], "2026-12-24")
