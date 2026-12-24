"""bangla-61: Bangla wording of quality-board row 61 (City Service: routes,
fares, metro, live reports, women's travel, map-a-stop).

Every Bangla text the City Service server sends must:
  - carry no English words (allowed proper names: Google, Maps, MRT,
    Assisto, OpenStreetMap, ODbL, SOS),
  - carry no raw {placeholders} and no English digits,
  - be full sentences: a body with a sentence mark ends with । or ? or !
The English texts and every fare / route answer are unchanged (only Bangla
words moved).
"""
import ast
import re
from pathlib import Path

from django.core.cache import cache
from django.test import SimpleTestCase, TestCase
from rest_framework.test import APIClient

from core import city_service as CS
from core.citytransit import fares as F
from core.models import User
from core.tests_city import blob as city_blob

CORE = Path(__file__).resolve().parent
BN_CHAR = re.compile(r"[ঀ-৿]")
ALLOWED = {"Google", "Maps", "MRT", "Assisto", "OpenStreetMap", "ODbL", "SOS"}
FARMGATE = (23.7577, 90.3897)


def latin_words(s):
    s = re.sub(r"%\(\w+\)s|%s|%d|\{[^}]*\}", "", s)
    return [w for w in re.findall(r"[A-Za-z]{2,}", s) if w not in ALLOWED]


def sentence_ok(s):
    s = s.strip()
    if "।" not in s and "?" not in s:
        return True            # a title / label, not a sentence body
    return s.endswith(("।", "?", "!", "।)"))


def bn_constants(path):
    """Every Bangla string literal in a module (docstrings left out)."""
    tree = ast.parse(Path(path).read_text(encoding="utf-8"))
    docs = {id(n.value) for n in ast.walk(tree)
            if isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant)}
    return [n.value for n in ast.walk(tree)
            if isinstance(n, ast.Constant) and isinstance(n.value, str)
            and id(n) not in docs and BN_CHAR.search(n.value)]


class CityBanglaSourceTests(SimpleTestCase):
    FILES = ("views_city.py", "city_service.py", "citytransit/fares.py")

    def test_every_bangla_text_is_clean(self):
        bad = []
        n = 0
        for f in self.FILES:
            for s in bn_constants(CORE / f):
                n += 1
                if latin_words(s):
                    bad.append((f, "english", s, latin_words(s)))
                if re.search(r"[0-9]", s):
                    bad.append((f, "english digits", s))
                if re.search(r"\{\w+\}", s):
                    bad.append((f, "raw placeholder", s))
                if not sentence_ok(s):
                    bad.append((f, "sentence end", s))
        self.assertGreater(n, 40)   # 44 on 24 Dec
        self.assertEqual(bad, [])

    def test_fixed_texts(self):
        src = (CORE / "views_city.py").read_text(encoding="utf-8")
        for old in ("লোকেশন (lat/lon) দরকার।", "ভুল ধরন।", "সবাই দেখতে পাবে (৬০ মিনিট)",
                    "বাস/মেট্রো রুট", "(যাত্রীদের জানানো)", "যাচাই করে বাদ দেওয়া হয়েছে"):
            self.assertNotIn(old, src, old)
        women = CS.WOMEN
        self.assertIn("গোলাপি", women["metro_women_coach"]["text_bn"])       # "pink signs"
        self.assertIn("pink", women["metro_women_coach"]["text"])
        self.assertIn("প্রতিবন্ধী মানুষদের", women["reserved_seats"]["text_bn"])
        self.assertIn("conductor must help", women["reserved_seats"]["text"])

    def test_complaint_line_unchanged(self):
        c = CS.complaint({})
        self.assertEqual((c["kind"], c["dial"]), ("national_helpline", "333"))
        self.assertEqual(c["label_bn"], "৩৩৩ জাতীয় হেল্পলাইন")
        self.assertEqual(F.metro(20.1, "UTN", "MOT")["low"], 100)    # fares untouched


class CityBanglaApiTests(TestCase):
    def setUp(self):
        cache.clear()
        CS._NET.clear()
        CS._PKG.clear()
        CS._DIR.clear()
        CS.import_city("dhaka", city_blob(), b"", {"top50": {"pass": 1, "total": 1}})
        self.u = User.objects.create_user(name="Bangla Rider", phone="01761610001", password="pw12345!")

    def api(self, lang):
        c = APIClient()
        c.force_authenticate(self.u)
        c.credentials(HTTP_ACCEPT_LANGUAGE=lang)
        return c

    def detail(self, r):
        d = r.json().get("detail") or ""
        self.assertTrue(d)
        return d

    def assert_clean_bn(self, s):
        self.assertTrue(BN_CHAR.search(s), s)
        self.assertEqual(latin_words(s), [], s)
        self.assertIsNone(re.search(r"[0-9]", s), s)
        self.assertTrue(sentence_ok(s), s)

    def test_replies_in_bangla_and_english(self):
        bn, en = self.api("bn"), self.api("en")
        cases = [
            ("get", "/api/v1/city/where", None,
             "আপনার লোকেশন দরকার — লোকেশন চালু করে আবার চেষ্টা করুন।", "Location (lat/lon) is required."),
            ("post", "/api/v1/city/reports", {"kind": "xx", "lat": FARMGATE[0], "lon": FARMGATE[1]},
             "রিপোর্টের এই ধরন চেনা যায়নি।", "Unknown report type."),
            ("post", "/api/v1/city/reports", {"kind": "jam", "lat": FARMGATE[0], "lon": FARMGATE[1]},
             "ধন্যবাদ! আশেপাশের সবাই ৬০ মিনিট দেখতে পাবেন।", "Thanks! Everyone nearby will see it (60 minutes)."),
            ("post", "/api/v1/city/night-rating", {"route_id": "mrt6-a", "stars": 9},
             "১ থেকে ৫-এর মধ্যে তারা দিন।", "Give 1 to 5 stars."),
        ]
        for method, path, data, want_bn, want_en in cases:
            for c, want in ((bn, want_bn), (en, want_en)):
                r = getattr(c, method)(path, data or {}, format="json") if method == "post" else c.get(path)
                self.assertEqual(self.detail(r), want, path)
            self.assert_clean_bn(want_bn)

    def test_plan_reply_bangla(self):
        bn = self.api("bn")
        r = bn.get("/api/v1/city/plan?from=40,-100&to=40.1,-100.1")
        self.assert_clean_bn(self.detail(r).replace("Google Maps", ""))
        r = bn.get("/api/v1/city/plan?from=%s,%s&to=%s,%s" % (FARMGATE + (23.7330, 90.4177)))
        self.assertTrue(r.json().get("ok"))                           # the route answer still comes
