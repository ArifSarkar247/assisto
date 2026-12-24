"""rel-39 — Document vault reliability (board row 39): the server side.

* one upload can never go past the plan's storage (the old gate only refused
  when the meter was ALREADY full) and a single file has a ceiling;
* a PATCH can no longer swap the file (no gate, no accounting, old file
  orphaned) — details / expiry / alerts still edit;
* another account never reads, edits, deletes or streams a document (404).
"""
from unittest import mock

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from rest_framework.test import APIClient

from core import billing
from core.models import Document, User
from core.testing_tmp import TempDirMixin

V = "/api/v1"


def _user(phone):
    return User.objects.create_user(name="U" + phone[-2:], phone=phone, password="Secret-pass-1")


def _c(u):
    c = APIClient()
    c.force_authenticate(u)
    return c


def _jpg(n, name="id.jpg"):
    return SimpleUploadedFile(name, b"\xff\xd8\xff" + b"x" * max(0, n - 3), content_type="image/jpeg")


class VaultUploadGateTests(TempDirMixin, TestCase):
    def setUp(self):
        self.u = _user("01711000391")
        self.c = _c(self.u)

    def test_upload_bigger_than_what_is_left_is_refused_nothing_saved(self):
        st = billing.storage_state(self.u)
        quota = st["quota_bytes"]
        self.assertGreater(quota, 0)
        billing.add_storage(self.u, quota - 1000)       # 1000 bytes left, not "full"
        self.assertFalse(billing.storage_state(self.u)["full"])
        r = self.c.post(V + "/documents/", {"title": "NID", "doc_type": "nid", "file": _jpg(5000)},
                        format="multipart")
        self.assertEqual(r.status_code, 413)
        self.assertEqual(r.data["error"], "storage_full")
        self.assertEqual(Document.objects.filter(user=self.u).count(), 0)
        self.assertEqual(billing.storage_state(self.u)["used"], quota - 1000)  # unchanged

    def test_file_that_fits_is_saved_and_counted(self):
        st = billing.storage_state(self.u)
        billing.add_storage(self.u, st["quota_bytes"] - 10000)
        r = self.c.post(V + "/documents/", {"title": "NID", "doc_type": "nid", "file": _jpg(4000)},
                        format="multipart")
        self.assertIn(r.status_code, (200, 201))
        self.assertEqual(billing.storage_state(self.u)["used"], st["quota_bytes"] - 10000 + 4000)

    def test_one_file_over_the_ceiling_is_refused(self):
        with mock.patch("core.views.VAULT_MAX_FILE_BYTES", 2048):
            r = self.c.post(V + "/documents/", {"title": "Scan", "doc_type": "other",
                                                "file": _jpg(4096)}, format="multipart")
        self.assertEqual(r.status_code, 413)
        self.assertEqual(r.data["error"], "file_too_large")
        self.assertEqual(Document.objects.filter(user=self.u).count(), 0)

    def test_metadata_only_document_never_gated(self):
        billing.add_storage(self.u, billing.storage_state(self.u)["quota_bytes"])  # full
        r = self.c.post(V + "/documents/", {"title": "TIN", "doc_type": "other",
                                            "details": {"number": "123"}}, format="json")
        self.assertIn(r.status_code, (200, 201))


class VaultPatchFileTests(TempDirMixin, TestCase):
    def setUp(self):
        self.u = _user("01711000392")
        self.c = _c(self.u)
        r = self.c.post(V + "/documents/", {"title": "Passport", "doc_type": "passport",
                                            "file": _jpg(3000, "p.jpg")}, format="multipart")
        self.assertIn(r.status_code, (200, 201))
        self.doc = Document.objects.get(user=self.u)
        self.used = billing.storage_state(self.u)["used"]

    def test_patch_with_a_file_is_refused_file_and_meter_unchanged(self):
        before = self.doc.file.name
        r = self.c.patch(V + f"/documents/{self.doc.id}/", {"file": _jpg(9000, "new.jpg")},
                         format="multipart")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.data["error"], "file_create_only")
        self.doc.refresh_from_db()
        self.assertEqual(self.doc.file.name, before)
        self.assertTrue(self.doc.file.storage.exists(before))
        self.assertEqual(billing.storage_state(self.u)["used"], self.used)

    def test_metadata_patch_still_works(self):
        r = self.c.patch(V + f"/documents/{self.doc.id}/",
                         {"expiry_date": "2027-03-01", "expiry_alerts": False}, format="json")
        self.assertEqual(r.status_code, 200)
        self.doc.refresh_from_db()
        self.assertEqual(str(self.doc.expiry_date), "2027-03-01")
        self.assertFalse(self.doc.expiry_alerts)


class VaultOwnerOnlyTests(TempDirMixin, TestCase):
    def setUp(self):
        self.a = _user("01711000393")
        self.b = _user("01711000394")
        r = _c(self.a).post(V + "/documents/", {"title": "A's NID 1990123456789", "doc_type": "nid",
                                                "file": _jpg(2000)}, format="multipart")
        self.assertIn(r.status_code, (200, 201))
        self.doc = Document.objects.get(user=self.a)

    def test_another_account_gets_404_everywhere(self):
        cb = _c(self.b)
        d = self.doc.id
        self.assertEqual(cb.get(V + f"/documents/{d}/").status_code, 404)
        self.assertEqual(cb.get(V + f"/documents/{d}/file").status_code, 404)
        self.assertEqual(cb.patch(V + f"/documents/{d}/", {"title": "x"}, format="json").status_code, 404)
        self.assertEqual(cb.delete(V + f"/documents/{d}/").status_code, 404)
        listing = cb.get(V + "/documents/")
        self.assertEqual(listing.status_code, 200)
        self.assertNotIn("1990123456789", listing.content.decode())
        self.doc.refresh_from_db()
        self.assertEqual(self.doc.title, "A's NID 1990123456789")
