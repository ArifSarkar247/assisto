"""lpteach — IELTS-style preparation (course "iel", owner order 029: after English A2).

* the shipped course: level P1, 8 units, every unit test, a mini practice test in the
  four-skill shape, zero failing and zero flagged items -> LIVE; it builds on the English
  course (course.json "builds_on": "en"), so its examples may use English A1/A2 words;
* every part is Premium (course.json "premium": true), the first level too;
* honest wording: practice only, IELTS named only descriptively with the trademark note,
  no band or score promise, no exam paper; writing/speaking lessons link to the existing
  paid AI feedback (ai_feedback) instead of scoring with AI themselves;
* tools/langcourse/ielts: the committed JSON equals the builders' output.
Sample learners only (+8801711009NN); no owner account, no network, no AI."""
import json
import os
import shutil
import tempfile
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from rest_framework.test import APIClient

from core import lp_teach as T
from core.logic import lp_course as C
from core.logic import lp_course_check as CK

User = get_user_model()
V = "/api/v1/lp/teach"
COURSES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "courses")
REAL_IEL = os.path.join(COURSES, "iel")


class IeltsPrepCourseTests(SimpleTestCase):
    def test_course_is_live_and_fully_validated(self):
        course, res = CK.check_course(REAL_IEL)
        self.assertEqual(course["lang"], "iel")
        self.assertEqual(course["scale"], "PREP")
        self.assertEqual(course["builds_on"], "en")
        p1 = res.levels["P1"]
        self.assertTrue(p1["complete"], p1["errors"][:10])
        self.assertEqual(p1["fail"], 0)
        self.assertEqual(p1["flag"], 0)
        self.assertEqual(p1["errors"], [])
        self.assertEqual(p1.get("warnings"), [])
        self.assertGreaterEqual(p1["units"], 8)
        self.assertGreaterEqual(p1["tests"], 8)
        self.assertGreaterEqual(p1["items"], 400)
        self.assertEqual(res.errors, [])

    def test_every_level_is_premium(self):
        course = CK.load_json(os.path.join(REAL_IEL, "course.json"))
        self.assertTrue(course.get("premium"))
        for lvl in course["levels"]:
            self.assertTrue(T.level_needs_premium(course, lvl), lvl)
        # the flag is the only change: an ordinary course keeps its free first level
        self.assertFalse(T.level_needs_premium({"levels": ["A1", "A2"]}, "A1"))
        self.assertFalse(T.level_needs_premium({"levels": ["P1"], "premium": True}, "B1"))

    def test_honest_wording_trademark_and_no_promise(self):
        course = CK.load_json(os.path.join(REAL_IEL, "course.json"))
        note = course["authoring"]["note"].lower()
        self.assertIn("registered trademark", note)
        self.assertIn("not affiliated", note)
        self.assertIn("no band", note)
        self.assertIn("not the ielts test", course["practice_label"]["en"].lower())
        files = CK.course_files(REAL_IEL)
        exam = files["levels"]["P1"]["exams"][0]
        self.assertIn("practice", exam["label"]["en"].lower())
        self.assertIn("no band or score is promised", exam["label"]["en"].lower())
        blob = json.dumps(files["levels"]["P1"], ensure_ascii=False).lower()
        for bad in ("guarantee", "official ielts", "past paper", "cambridge", "british council", "idp", "band 7",
                    "band 8", "you will get a band"):
            self.assertNotIn(bad, blob, bad)
        mods = {m["id"]: m for m in exam["modules"]}
        self.assertEqual(sorted(mods), ["listening", "reading", "speaking", "writing"])
        nq = {mid: sum(len(p.get("questions") or []) for p in m["parts"]) for mid, m in mods.items()}
        self.assertGreaterEqual(nq["listening"], 10)
        self.assertGreaterEqual(nq["reading"], 10)
        self.assertEqual(len(mods["writing"]["parts"]), 2)
        self.assertEqual(len(mods["speaking"]["parts"]), 3)

    def test_writing_and_speaking_link_to_the_existing_ai_feedback(self):
        files = CK.course_files(REAL_IEL)
        n = 0
        for u in files["levels"]["P1"]["units"]:
            for les in u["lessons"]:
                if les["kind"] in ("writing", "speaking"):
                    fb = les.get("ai_feedback") or {}
                    self.assertIn(fb.get("kind"), ("writing", "speaking"), les["id"])
                    n += 1
        self.assertEqual(n, 16)

    def test_the_four_skills_are_taught_bangla_first(self):
        files = CK.course_files(REAL_IEL)
        titles = " ".join(u["title"]["en"].lower() for u in files["levels"]["P1"]["units"])
        for skill in ("listening", "reading", "writing task 1", "writing task 2", "speaking"):
            self.assertIn(skill, titles)
        for u in files["levels"]["P1"]["units"]:
            for les in u["lessons"]:
                if les["kind"] == "grammar":
                    bn = les["explain"]["bn"]
                    first = next(ch for ch in bn if ch.isalpha() or CK._BN_RE.match(ch))
                    self.assertTrue(CK._BN_RE.match(first), les["id"])
                    self.assertGreater(CK.bn_ratio(bn), 0.3, les["id"])

    def test_builds_on_a_missing_course_is_a_course_error(self):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        shutil.copytree(REAL_IEL, os.path.join(tmp, "iel"))
        _c, res = CK.check_course(os.path.join(tmp, "iel"))
        self.assertTrue(any("builds_on" in e for e in res.errors), res.errors)

    def test_committed_json_equals_builder_output(self):
        import importlib.util
        here = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                            "tools", "langcourse", "ielts", "test_builders.py")
        spec = importlib.util.spec_from_file_location("ielts_test_builders", here)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        mod.BuildersMatchCommittedJson("test_committed_json_equals_builder_output").test_committed_json_equals_builder_output()


@mock.patch("core.lp_service.flag_on", return_value=True)
class IeltsPrepApiTests(TestCase):
    """The IELTS-style course through the API: Premium from the first lesson."""

    def setUp(self):
        C._cache.clear()
        self.addCleanup(C._cache.clear)
        self.u = User.objects.create_user(name="Learner iel", phone="+8801711009073", password="pw12345!")
        self.c = APIClient()
        self.c.force_authenticate(self.u)

    def test_free_learner_sees_it_locked_and_cannot_open_a_lesson(self, _f):
        with mock.patch("core.lp_service.is_premium", return_value=False):
            cat = self.c.get(V + "/catalog").json()
            iel = next(c for c in cat["courses"] if c["lang"] == "iel")
            self.assertTrue({l["id"]: l for l in iel["all_levels"]}["P1"]["locked"])
            p = self.c.get(V + "/path/iel/P1")
            self.assertEqual(p.status_code, 200, p.content[:300])
            self.assertTrue(p.json()["gates"]["level_premium"])
            r = self.c.get(V + "/lesson/iel-p1-u01-l01")
            self.assertEqual(r.status_code, 402, r.content[:300])

    def test_premium_learner_gets_the_ai_feedback_link_in_a_writing_lesson(self, _f):
        with mock.patch("core.lp_service.is_premium", return_value=True):
            p = self.c.get(V + "/path/iel/P1").json()
            self.assertEqual(len(p["units"]), 8)
            b = C.bundle("iel")
            unit = b["levels"]["P1"]["units"][0]
            writing = next(l for l in unit["lessons"] if l["kind"] == "writing")
            # lessons open in order: walk the lessons before the writing one as done
            from core.models import LtLesson
            from django.utils import timezone
            for les in unit["lessons"]:
                if les["id"] == writing["id"]:
                    break
                LtLesson.objects.create(user=self.u, lang="iel", level="P1", lesson_id=les["id"],
                                        data={"cards": {}, "ex": {}, "task": None}, done_at=timezone.now())
            r = self.c.get(V + "/lesson/" + writing["id"])
            self.assertEqual(r.status_code, 200, r.content[:300])
            self.assertEqual(r.json()["ai_feedback"]["kind"], "speaking")
            self.assertEqual(r.json()["stt_locale"], "en-IN")
