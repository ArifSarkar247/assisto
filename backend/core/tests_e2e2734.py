"""e2e-27-34: bugs the Job Hunter (row 27) E2E work found (backend part).

1. the tracker could only move a job to "applied": the model's old choices
   made saved / interview / offer / rejected / withdrawn a 400;
2. the add-job form's category / type / experience / location / salary were
   silently dropped (no fields), so every filter hid the user's jobs and the
   salary insight never showed;
3. the note typed when moving a stage was never stored;
4. CV tailoring set status "drafted" -> the job vanished from the tracker.
"""
from unittest import mock

from django.test import TestCase
from rest_framework.test import APIClient

from core.models import JobApplication, PaCollectionItem, User

V = "/api/v1"


class JobTrackerTests(TestCase):
    def setUp(self):
        self.u = User.objects.create_user(phone="01700000999", password="x")
        self.c = APIClient()
        self.c.force_authenticate(self.u)

    def _add(self, **kw):
        body = {"title": "Accountant", "company": "Acme", "jd": "Tally VAT. Send CV to hr@acme.test"}
        body.update(kw)
        r = self.c.post(V + "/jobs/", body, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        return r.json()

    def test_extras_are_kept_and_listed(self):
        j = self._add(category="accounts", job_type="full_time", experience="entry",
                      location="Dhaka", salary=35000)
        self.assertEqual((j["category"], j["location"], j["salary"]), ("accounts", "Dhaka", 35000))
        rows = self.c.get(V + "/jobs/").json()
        self.assertEqual(rows[0]["job_type"], "full_time")
        self.assertEqual(rows[0]["experience"], "entry")
        self.assertEqual(rows[0]["salary"], 35000)
        # another user's meta never leaks
        other = User.objects.create_user(phone="01700000998", password="x")
        c2 = APIClient()
        c2.force_authenticate(other)
        self.assertEqual(c2.get(V + "/jobs/").json(), [])

    def test_every_tracker_stage_with_note_history(self):
        j = self._add()
        for to in ("saved", "applied", "interview", "offer"):
            r = self.c.patch(V + "/jobs/%d/" % j["id"], {"status": to, "note": "n-" + to}, format="json")
            self.assertEqual(r.status_code, 200, (to, r.content))
        out = self.c.get(V + "/jobs/%d/" % j["id"]).json()
        self.assertEqual(out["status"], "offer")
        self.assertIsNotNone(out["applied_at"])
        self.assertEqual([h["stage"] for h in out["history"]], ["saved", "applied", "interview", "offer"])
        self.assertEqual(out["history"][2]["note"], "n-interview")
        for to in ("rejected", "withdrawn"):
            k = self._add(title="T-" + to)
            self.assertEqual(self.c.patch(V + "/jobs/%d/" % k["id"], {"status": to},
                                          format="json").status_code, 200)

    def test_illegal_jump_refused(self):
        j = self._add()
        r = self.c.patch(V + "/jobs/%d/" % j["id"], {"status": "offer"}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(JobApplication.objects.get(pk=j["id"]).status, "matched")

    def test_legacy_drafted_row_stays_on_tracker(self):
        j = self._add()
        JobApplication.objects.filter(pk=j["id"]).update(status="drafted")
        self.assertEqual(self.c.get(V + "/jobs/%d/" % j["id"]).json()["status"], "matched")
        r = self.c.patch(V + "/jobs/%d/" % j["id"], {"status": "applied"}, format="json")
        self.assertEqual(r.status_code, 200, r.content)

    def test_delete_removes_meta(self):
        j = self._add(location="Dhaka")
        self.assertEqual(PaCollectionItem.objects.filter(collection="jobs/meta").count(), 1)
        self.assertEqual(self.c.delete(V + "/jobs/%d/" % j["id"]).status_code, 204)
        self.assertEqual(PaCollectionItem.objects.filter(collection="jobs/meta").count(), 0)

    def test_tailor_keeps_the_stage(self):
        from core import jobs
        j = self._add()
        self.c.patch(V + "/jobs/%d/" % j["id"], {"status": "saved"}, format="json")
        with mock.patch.object(jobs, "tailor_documents",
                               return_value={"cv_text": "CV", "cover_letter": "Dear", "ai_used": True}):
            r = self.c.post(V + "/jobs/%d/tailor" % j["id"], {}, format="json")
        self.assertEqual(r.status_code, 200)
        row = JobApplication.objects.get(pk=j["id"])
        self.assertEqual((row.status, row.cover_letter), ("saved", "Dear"))
