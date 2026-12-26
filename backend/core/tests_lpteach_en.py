"""lpteach — English A1 for Bangla speakers (owner order 006: every language level).

* the English rules (lp_course_en): capital I / names, learner misspellings,
  a/an, pronoun + be, he/she/it + -s, number + plural, there is / there are,
  the English meaning explains (never repeats) the item, the full Bangla glossary;
* the shipped English A1: 12 units, every unit test, the practice exam, zero
  failing items -> LIVE; it is the first level, so it is free (higher levels Premium);
* through the API: a free learner sees English in the catalog, opens the path,
  and a card passes only on the server's check (meaning, typing, speech).
Sample learners only (+8801711009NN); no owner account, no network, no AI."""
import json
import os
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from rest_framework.test import APIClient

from core import lp_teach as T
from core.logic import lp_course as C
from core.logic import lp_course_check as CK
from core.logic import lp_course_en as E

User = get_user_model()
V = "/api/v1/lp/teach"
REAL_EN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "courses", "en")


def _item(target, pron, bn, en, ex, typ="sentence", **kw):
    d = {"id": "en-a1-u99-t01", "type": typ, "pos": kw.pop("pos", "sentence" if typ == "sentence" else "phrase"),
         "target": target, "pron_bn": pron, "bn": bn, "en": en,
         "example": {"target": ex[0], "bn": ex[1], "en": ex[2]}}
    d.update(kw)
    return d


class EnglishRuleTests(SimpleTestCase):
    def _check(self, item, extra=()):
        lex = E.EnLexicon()
        known = set()
        for it in list(extra) + [item]:
            lex.add(it)
            known |= E.en_forms_of(it)
        rec = {"errors": [], "flags": []}
        E.check_item("en", item, lex, known, rec)
        return rec

    WORK = {"id": "x-v1", "type": "word", "pos": "verb", "target": "work", "pron_bn": "ওয়ার্ক", "bn": "কাজ করা",
            "en": "to do a job", "conj": {"base": "work", "s3": "works", "ing": "working", "past": "worked"},
            "example": {"target": "I work in Dhaka.", "bn": "আমি ঢাকায় কাজ করি।", "en": "My job is in Dhaka."}}
    BOOK = {"id": "x-v2", "type": "word", "pos": "noun", "target": "book", "pron_bn": "বুক", "bn": "বই",
            "en": "pages you read", "plural": "books",
            "example": {"target": "This is my book.", "bn": "এটা আমার বই।", "en": "I own this book."}}

    def test_good_items_pass(self):
        self.assertEqual(self._check(self.WORK)["errors"], [])
        self.assertEqual(self._check(self.BOOK)["errors"], [])
        r = self._check(_item("She works in a bank.", "শি ওয়ার্কস ইন আ ব্যাংক", "সে একটা ব্যাংকে কাজ করে।",
                              "Her job is at a bank.", ("She works in a bank in Dhaka.", "সে ঢাকার একটা ব্যাংকে কাজ করে।",
                                                        "Her job is at a bank in Dhaka.")), [self.WORK])
        self.assertEqual(r["errors"], [])

    def test_spelling_rules(self):
        self.assertTrue(any("capital" in e for e in E.en_spelling("i am a student.")))
        self.assertTrue(any("capital" in e for e in E.en_spelling("I live in dhaka on monday.")))
        self.assertTrue(any("tomorrow" in e for e in E.en_spelling("See you tommorow.")))
        self.assertTrue(any("characters" in e for e in E.en_spelling("Ich heiße Rafi.")))
        self.assertEqual(E.en_spelling("I'm from Dhaka. It's Monday."), [])

    def test_grammar_rules(self):
        lex = E.EnLexicon()
        lex.add(self.WORK)
        lex.add(self.BOOK)
        bad = ["He work in Dhaka.", "She always work late.", "I works here.", "I is a student.", "They is here.",
               "It is a apple.", "This is an book.", "He is an university student.", "I have two book.",
               "I have a books.", "There is two books.", "There are a book.", "It takes a hour."]
        for t in bad:
            self.assertTrue(lex.grammar(t), t)
        good = ["He works in Dhaka.", "Does he work here?", "Can she work today?", "I am a student.",
                "It is an apple.", "He is a university student.", "I have two books.", "There are two books.",
                "There is a book.", "It takes an hour.", "Mina and I work.", "A as in apple."]
        for t in good:
            self.assertEqual(lex.grammar(t), [], t)

    def test_english_meaning_must_explain_not_repeat(self):
        r = self._check(_item("Thank you.", "থ্যাংক ইউ", "ধন্যবাদ।", "Thank you.",
                              ("Thank you, Mina.", "ধন্যবাদ, মিনা।", "Thanks, Mina."), typ="phrase"))
        self.assertTrue(any("explain" in e for e in r["errors"]), r)

    def test_meaning_consistency_and_glossary(self):
        r = self._check(_item("I live in Dhaka.", "আই লিভ ইন ঢাকা", "আমি চট্টগ্রামে থাকি।", "My home is in Dhaka.",
                              ("I live in Dhaka now.", "আমি এখন ঢাকায় থাকি।", "At present my home is in Dhaka.")))
        self.assertTrue(any("ঢাকা" in e for e in r["errors"]), r)
        probs = E.course_strings_problems({"x": "এখনও শেখা হয়নি, কিভাবে বলবেন?"}, "u99")
        self.assertEqual(len(probs), 2, probs)
        self.assertTrue(E.course_strings_problems({"x": "bKash দিয়ে টাকা পাঠান।"}, "u99"))

    def test_noun_and_verb_need_their_forms(self):
        noun = dict(self.BOOK)
        noun.pop("plural")
        self.assertTrue(any("plural" in e for e in self._check(noun)["errors"]))
        verb = dict(self.WORK, conj={"base": "work"})
        self.assertTrue(any("conj" in e for e in self._check(verb)["errors"]))


class EnglishCourseTests(SimpleTestCase):
    """The shipped English A1: complete, every item passes every hard check."""

    def test_english_a1_is_live_and_fully_validated(self):
        course, res = CK.check_course(REAL_EN)
        self.assertEqual(course["lang"], "en")
        a1 = res.levels["A1"]
        self.assertTrue(a1["complete"], a1["errors"][:10])
        self.assertEqual(a1["fail"], 0)
        self.assertEqual(a1["errors"], [])
        self.assertGreaterEqual(a1["units"], 12)
        self.assertGreaterEqual(a1["tests"], 12)
        self.assertGreaterEqual(a1["items"], 600)
        self.assertGreaterEqual(a1["exercises"], 100)
        self.assertGreaterEqual(a1["exams"], 1)
        self.assertEqual(res.errors, [])

    def test_every_item_has_every_field_and_teaches_from_bangla(self):
        files = CK.course_files(REAL_EN)
        n = 0
        for u in files["levels"]["A1"]["units"]:
            kinds = {les["kind"] for les in u["lessons"]}
            for k in CK.REQUIRED_KINDS:
                self.assertIn(k, kinds, (u["id"], k))
            for les in u["lessons"]:
                if les["kind"] == "grammar":
                    # explained in Bangla (English examples quoted inside): Bangla first, a real share of Bangla
                    bn = les["explain"]["bn"]
                    first = next(ch for ch in bn if ch.isalpha() or CK._BN_RE.match(ch))
                    self.assertTrue(CK._BN_RE.match(first), les["id"])
                    self.assertGreater(CK.bn_ratio(bn), 0.3, les["id"])
                for it in les["items"]:
                    n += 1
                    for k in ("target", "pron_bn", "bn", "en"):
                        self.assertTrue(str(it.get(k) or "").strip(), (it.get("id"), k))
                    for k in ("target", "bn", "en"):
                        self.assertTrue(str(it["example"].get(k) or "").strip(), (it["id"], "example", k))
        self.assertGreaterEqual(n, 600)
        ex = files["levels"]["A1"]["exams"]
        self.assertEqual(len(ex), 1)
        self.assertIn("practice", ex[0]["label"]["en"].lower())
        blob = json.dumps(ex, ensure_ascii=False).lower()
        for brand in ("ielts", "cambridge", "toefl", "trinity", "pearson"):
            self.assertNotIn(brand, blob)

    def test_first_level_is_free_higher_levels_premium(self):
        course = CK.load_json(os.path.join(REAL_EN, "course.json"))
        self.assertEqual(course["levels"][0], "A1")
        self.assertFalse(course.get("free", False))
        self.assertFalse(T.level_needs_premium(course, "A1"))
        for lvl in course["levels"][1:]:
            self.assertTrue(T.level_needs_premium(course, lvl), lvl)

    def test_english_progress_row_is_honest(self):
        rows = [r for r in C.progress_table() if r["lang"] == "en"]
        a1 = next(r for r in rows if r["level"] == "A1")
        self.assertTrue(a1["live"])
        self.assertEqual(a1["validated_pct"], 100.0)
        self.assertEqual(a1["human_pct"], 0.0)
        for r in rows:
            if r["level"] not in ("A1", "A2"):   # A2: tests_lpteach_en_a2
                self.assertFalse(r["live"], r)


@mock.patch("core.lp_service.flag_on", return_value=True)
class EnglishApiTests(TestCase):
    """The real English course through the API, as a FREE learner."""

    def setUp(self):
        C._cache.clear()
        self.addCleanup(C._cache.clear)
        prem = mock.patch("core.lp_service.is_premium", return_value=False)
        prem.start()
        self.addCleanup(prem.stop)
        self.u = User.objects.create_user(name="Learner en", phone="+8801711009071", password="pw12345!")
        self.c = APIClient()
        self.c.force_authenticate(self.u)

    def test_free_learner_sees_english_a1_and_passes_a_card_only_on_the_servers_check(self, _f):
        cat = self.c.get(V + "/catalog").json()
        en = next(c for c in cat["courses"] if c["lang"] == "en")
        self.assertEqual([l["id"] for l in en["levels"]], ["A1", "A2"])
        ladder = {l["id"]: l for l in en["all_levels"]}
        self.assertFalse(ladder["A1"]["locked"])
        self.assertTrue(ladder["A2"]["locked"])
        p = self.c.get(V + "/path/en/A1")
        self.assertEqual(p.status_code, 200, p.content[:300])
        p = p.json()
        self.assertFalse(p["gates"]["level_premium"])
        first = p["units"][0]["lessons"][0]["id"]
        self.assertEqual(first, "en-a1-u01-l01")
        les = self.c.get(V + "/lesson/" + first)
        self.assertEqual(les.status_code, 200, les.content[:300])
        les = les.json()
        it = les["items"][0]
        b = C.bundle("en")
        _o, key = C.quick_check(b, b["items"][it["id"]], "u%s" % self.u.pk)
        wrong = (key + 1) % len(it["check"])
        r0 = self.c.post(V + "/card", {"lesson_id": first, "item_id": it["id"], "mode": "check", "value": wrong},
                         format="json").json()
        self.assertFalse(r0["ok"])
        self.c.post(V + "/card", {"lesson_id": first, "item_id": it["id"], "mode": "listen"}, format="json")
        r1 = self.c.post(V + "/card", {"lesson_id": first, "item_id": it["id"], "mode": "check", "value": key},
                         format="json").json()
        r2 = self.c.post(V + "/card", {"lesson_id": first, "item_id": it["id"], "mode": "write", "value": it["write"]},
                         format="json").json()
        r3 = self.c.post(V + "/card", {"lesson_id": first, "item_id": it["id"], "mode": "speak", "value": it["say"]},
                         format="json").json()
        self.assertTrue(r1["ok"] and r2["ok"] and r3["ok"], (r1, r2, r3))
        bad = self.c.post(V + "/card", {"lesson_id": first, "item_id": it["id"], "mode": "write", "value": "bun"},
                          format="json").json()
        self.assertFalse(bad["ok"])

    def test_a_higher_english_level_is_not_served(self, _f):
        self.assertEqual(self.c.get(V + "/path/en/B1").status_code, 404)


class EnglishBuildersTests(SimpleTestCase):
    """tools/langcourse/en_a1: the committed JSON equals the builders' output."""

    def test_committed_json_equals_builder_output(self):
        import importlib.util
        here = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                            "tools", "langcourse", "en_a1", "test_builders.py")
        spec = importlib.util.spec_from_file_location("en_a1_test_builders", here)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        mod.BuildersMatchCommittedJson("test_committed_json_equals_builder_output").test_committed_json_equals_builder_output()
