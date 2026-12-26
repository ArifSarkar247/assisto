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

    def test_free_sample_lessons_open_for_free_learners_without_ai(self, _f):
        """Owner inbox 035: the first lesson of each skill is a free sample (no AI cost:
        the AI button is not sent there); every other lesson stays Premium."""
        course = CK.load_json(os.path.join(REAL_IEL, "course.json"))
        samples = course["free_sample_lessons"]
        b = C.bundle("iel")
        units = {u["id"]: u for u in b["levels"]["P1"]["units"]}
        got = {}
        for sid in samples:
            uid = "-".join(sid.split("-")[:3])
            les = next(l for l in units[uid]["lessons"] if l["id"] == sid)
            got[les["kind"]] = sid
        self.assertEqual(sorted(got), ["listening", "reading", "speaking", "writing"])
        with mock.patch("core.lp_service.is_premium", return_value=False):
            p = self.c.get(V + "/path/iel/P1").json()
            states = {l["id"]: (l["state"], l.get("free_sample", False)) for u in p["units"] for l in u["lessons"]}
            for sid in samples:
                self.assertEqual(states[sid], ("open", True), sid)
            for sid in samples:
                r = self.c.get(V + "/lesson/" + sid)
                self.assertEqual(r.status_code, 200, (sid, r.content[:200]))
                self.assertTrue(r.json()["free_sample"])
                self.assertNotIn("ai_feedback", r.json())
            # a lesson that is not a sample stays Premium
            other = next(l["id"] for u in p["units"] for l in u["lessons"] if l["id"] not in samples and l["id"] != p["units"][0]["lessons"][0]["id"])
            self.assertEqual(self.c.get(V + "/lesson/" + other).status_code, 402)
            # and the AI call itself is Premium too
            self.assertEqual(self.c.post(V + "/task/ai", {"lesson_id": got["writing"], "text": "My answer."},
                                         format="json").status_code, 402)
        self.assertFalse(T.free_sample(course, "iel-p1-u03-l01"))

    def test_ai_button_carries_the_live_price_and_the_ai_call_uses_the_ielts_feature(self, _f):
        with mock.patch("core.lp_service.is_premium", return_value=True), \
                mock.patch("core.lp_teach.ai_feedback_credits", return_value=7):
            b = C.bundle("iel")
            sid = next(l["id"] for u in b["levels"]["P1"]["units"] for l in u["lessons"]
                       if l["id"] == "iel-p1-u06-l08")
            r = self.c.get(V + "/lesson/" + sid).json()
            self.assertEqual(r["ai_feedback"], {"kind": "writing", "task": "t1", "credits": 7})
            self.assertIn("not affiliated", r["affiliation_note"]["en"])
            with mock.patch("core.ielts_views._run_ai", return_value=("used", {"overall": 6.0, "criteria": []}, 7)) as run:
                a = self.c.post(V + "/task/ai", {"lesson_id": sid, "text": "The table shows sales."}, format="json")
            self.assertEqual(a.status_code, 200, a.content[:300])
            self.assertEqual(a.json()["credits_charged"], 7)
            self.assertEqual(run.call_args.args[4], "ielts.writing")
            # empty answer: nothing is called, nothing charged
            with mock.patch("core.ielts_views._run_ai") as run2:
                e = self.c.post(V + "/task/ai", {"lesson_id": sid, "text": "  "}, format="json")
            self.assertEqual(e.status_code, 400)
            run2.assert_not_called()

    def test_live_price_reads_the_billing_action_of_the_router(self, _f):
        from core import billing
        from core.logic import pricing
        self.assertEqual(T.ai_feedback_credits(self.u),
                         pricing.credit_cost(pricing.TIER_ACTION[billing.effective_tier(self.u, "medium")], billing.cfg()))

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
