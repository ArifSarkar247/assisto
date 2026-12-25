"""lpteach — English A2 for Bangla speakers (owner order 029: English A2 first).

* the shipped English A2: 12 units, every unit test, a practice exam in the public
  four-skill shape (listening 4 parts / 20 questions, reading 4 parts / 20 questions,
  writing 2 tasks, speaking 3 tasks), zero failing and zero flagged items -> LIVE;
* the A2 grammar of the public CEFR A2 descriptors is taught (one grammar lesson per unit),
  explained in Bangla first;
* it is not the first level, so it is Premium (a free learner sees it in the ladder but
  cannot open a lesson); the practice label never claims a certificate, no exam brand;
* tools/langcourse/en_a2: the committed JSON equals the builders' output.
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

User = get_user_model()
V = "/api/v1/lp/teach"
REAL_EN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "courses", "en")


class EnglishA2CourseTests(SimpleTestCase):
    def test_english_a2_is_live_and_fully_validated(self):
        course, res = CK.check_course(REAL_EN)
        a2 = res.levels["A2"]
        self.assertTrue(a2["complete"], a2["errors"][:10])
        self.assertEqual(a2["fail"], 0)
        self.assertEqual(a2["flag"], 0)
        self.assertEqual(a2["errors"], [])
        self.assertEqual(a2.get("warnings"), [])
        self.assertGreaterEqual(a2["units"], 12)
        self.assertGreaterEqual(a2["tests"], 12)
        self.assertGreaterEqual(a2["items"], 600)
        self.assertGreaterEqual(a2["exercises"], 100)
        self.assertEqual(res.errors, [])
        self.assertTrue(T.level_needs_premium(course, "A2"))

    def test_practice_exam_shape_label_and_no_exam_brand(self):
        files = CK.course_files(REAL_EN)
        exams = files["levels"]["A2"]["exams"]
        self.assertEqual(len(exams), 1)
        exam = exams[0]
        self.assertIn("practice", exam["label"]["en"].lower())
        self.assertIn("not an official", exam["label"]["en"].lower())
        mods = {m["id"]: m for m in exam["modules"]}
        self.assertEqual(sorted(mods), ["listening", "reading", "speaking", "writing"])
        nq = {mid: sum(len(p.get("questions") or []) for p in m["parts"]) for mid, m in mods.items()}
        self.assertEqual((len(mods["listening"]["parts"]), nq["listening"]), (4, 20))
        self.assertEqual((len(mods["reading"]["parts"]), nq["reading"]), (4, 20))
        self.assertEqual(len(mods["writing"]["parts"]), 2)
        self.assertEqual(len(mods["speaking"]["parts"]), 3)
        blob = json.dumps(files["levels"]["A2"], ensure_ascii=False).lower()
        for brand in ("ielts", "cambridge", "toefl", "trinity", "pearson", "key english test"):
            self.assertNotIn(brand, blob)

    def test_a2_grammar_is_taught_bangla_first(self):
        files = CK.course_files(REAL_EN)
        units = files["levels"]["A2"]["units"]
        grammar = []
        for u in units:
            kinds = {les["kind"] for les in u["lessons"]}
            for k in CK.REQUIRED_KINDS:
                self.assertIn(k, kinds, (u["id"], k))
            for les in u["lessons"]:
                if les["kind"] == "grammar":
                    grammar.append(les["title"]["en"].lower())
                    bn = les["explain"]["bn"]
                    first = next(ch for ch in bn if ch.isalpha() or CK._BN_RE.match(ch))
                    self.assertTrue(CK._BN_RE.match(first), les["id"])
                    self.assertGreater(CK.bn_ratio(bn), 0.3, les["id"])
        text = " ".join(grammar)
        for topic in ("past simple", "didn't", "comparatives", "going to", "should", "have to", "will",
                      "present perfect", "already", "could you", "a few", "past continuous"):
            self.assertIn(topic, text)

    def test_english_progress_row_a2_is_live_and_honest(self):
        rows = [r for r in C.progress_table() if r["lang"] == "en"]
        a2 = next(r for r in rows if r["level"] == "A2")
        self.assertTrue(a2["live"])
        self.assertEqual(a2["validated_pct"], 100.0)
        self.assertEqual(a2["human_pct"], 0.0)

    def test_committed_json_equals_builder_output(self):
        import importlib.util
        here = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                            "tools", "langcourse", "en_a2", "test_builders.py")
        spec = importlib.util.spec_from_file_location("en_a2_test_builders", here)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        mod.BuildersMatchCommittedJson("test_committed_json_equals_builder_output").test_committed_json_equals_builder_output()


@mock.patch("core.lp_service.flag_on", return_value=True)
class EnglishA2ApiTests(TestCase):
    """English A2 through the API: Premium (not the first level)."""

    def setUp(self):
        C._cache.clear()
        self.addCleanup(C._cache.clear)
        self.u = User.objects.create_user(name="Learner en a2", phone="+8801711009072", password="pw12345!")
        self.c = APIClient()
        self.c.force_authenticate(self.u)

    def test_free_learner_sees_a2_locked_and_cannot_open_a_lesson(self, _f):
        with mock.patch("core.lp_service.is_premium", return_value=False):
            cat = self.c.get(V + "/catalog").json()
            en = next(c for c in cat["courses"] if c["lang"] == "en")
            ladder = {l["id"]: l for l in en["all_levels"]}
            self.assertTrue(ladder["A2"]["locked"])
            p = self.c.get(V + "/path/en/A2")
            self.assertEqual(p.status_code, 200, p.content[:300])
            self.assertTrue(p.json()["gates"]["level_premium"])
            r = self.c.get(V + "/lesson/en-a2-u01-l01")
            self.assertEqual(r.status_code, 402, r.content[:300])

    def test_premium_learner_opens_the_first_a2_lesson(self, _f):
        with mock.patch("core.lp_service.is_premium", return_value=True):
            p = self.c.get(V + "/path/en/A2").json()
            self.assertEqual(len(p["units"]), 12)
            first = p["units"][0]["lessons"][0]["id"]
            self.assertEqual(first, "en-a2-u01-l01")
            les = self.c.get(V + "/lesson/" + first)
            self.assertEqual(les.status_code, 200, les.content[:300])
            self.assertGreater(len(les.json()["items"]), 5)
