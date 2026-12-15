"""e2e-22-37: bugs the Photo Studio / food calories E2E work found.

1. a queued AI edit the worker could not finish showed the raw status word
   ("failed" / "funded") on the phone -> job_state carries an honest line;
2. a free AI image (gift) whose provider failed stayed "funded" and still
   counted -> the next try asked for credits; now it closes and the gift is
   given back (like the free HD enhances);
3. Bangla "পেছনটা সাদা করে দাও" (make the background white) was refused as a
   skin-colour change (emulator run 49516234110).
"""
from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase, override_settings

from core import photo_studio_service as S
from core import photo_worker as W
from core.logic import photo_studio as PS
from core.models import PhotoStudioJob, PhotoWorkItem


def _u(phone):
    return get_user_model().objects.create_user(name="E", phone=phone, password="pw12345!")


class JobMessageTests(TestCase):
    def setUp(self):
        self.u = _u("01710022371")

    def _job(self, **kw):
        d = dict(user=self.u, feature="prompt_edit", prompt="", options={}, flags={})
        d.update(kw)
        return PhotoStudioJob.objects.create(**d)

    def test_failed_paid_job_says_no_credits_used(self):
        j = self._job(status="failed", error="http_503", funding="credits", credits_charged=6)
        self.assertIn("কোনো ক্রেডিট কাটা হয়নি", S.job_state(j, "bn")["message"])
        self.assertIn("no credits were used", S.job_state(j, "en")["message"])

    def test_failed_gift_and_retryable_jobs_have_honest_lines(self):
        j = self._job(status="failed", error="http_503", funding="gift")
        self.assertNotIn("ক্রেডিট", S.job_state(j, "bn")["message"])
        j2 = self._job(status="funded", error="http_503", funding="ads")
        self.assertIn("try again", S.job_state(j2, "en")["message"])

    def test_no_message_for_normal_states(self):
        for st in ("done", "funded", "queued"):
            self.assertNotIn("message", S.job_state(self._job(status=st), "en"))


@override_settings(PHOTO_WORKER=True)
class GiftBackTests(TestCase):
    def setUp(self):
        self.u = _u("01710022372")

    def test_failed_gift_closes_and_is_not_counted(self):
        j = PhotoStudioJob.objects.create(user=self.u, feature="prompt_edit", prompt="x",
                                          options={}, flags={}, funding="gift", trial=True,
                                          status="running", runs=1)
        self.assertEqual(S.usage_of(self.u)["gen_lifetime"], 1)
        it = PhotoWorkItem.objects.create(job=j, state="running")
        W._fail(it, j, "http_503")
        j.refresh_from_db()
        self.assertEqual(j.status, "failed")
        self.assertEqual(S.usage_of(self.u)["gen_lifetime"], 0)

    def test_busy_gift_keeps_its_retry(self):
        j = PhotoStudioJob.objects.create(user=self.u, feature="prompt_edit", prompt="x",
                                          options={}, flags={}, funding="gift", trial=True,
                                          status="running", runs=1)
        it = PhotoWorkItem.objects.create(job=j, state="running")
        W._fail(it, j, "busy", busy=True)
        j.refresh_from_db()
        self.assertEqual(j.status, "funded")


class BanglaWhiteTests(SimpleTestCase):
    def r(self, p):
        return PS.classify(p, [])["reason"]

    def test_white_background_in_bangla_is_allowed(self):
        for p in ("পেছনটা সাদা করে দাও", "ব্যাকগ্রাউন্ড সাদা করে দাও", "জামাটা সাদা করে দাও",
                  "দেয়ালটা সাদা করে দাও"):
            self.assertEqual(self.r(p), "ok", p)

    def test_whitening_a_person_is_still_refused(self):
        for p in ("মুখ সাদা করে দাও", "আমাকে সাদা করে দাও", "সাদা করে দাও",
                  "পেছনটা আর মুখ সাদা করে দাও", "ত্বক সাদা করে দাও", "ফর্সা করো"):
            self.assertEqual(self.r(p), "identity_change", p)
