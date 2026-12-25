"""vault at rest (owner decision 017, 25 Dec): server copies of Document Vault
files are ENCRYPTED AT REST and readable only by the owner's authenticated
request.

* a new upload lands on disk sealed (envelope, random name) — bytes on disk
  differ from the plain file, the user's file name is gone;
* the owner gets the exact plain bytes back; nobody else gets a 200 (another
  account, staff, superuser, anonymous, a signed media link, Django admin);
* no log line / audit row carries file bytes, the file name or the title;
* `manage.py vault_encrypt_at_rest` seals legacy plain files: dry-run writes
  nothing, the run is idempotent + resumable, --verify proves it, orphans can
  be shredded, end-to-end documents are never touched.

Made-up data only.
"""
import io
import logging
import os
import shutil
from datetime import timedelta

from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from core import billing
from core import media_sign
from core import vault_at_rest as V
from core.models import AuditLog, Document, User
from core.testing_tmp import TempDirMixin

API = "/api/v1"
SECRET = b"MADE-UP-NID-PLAINTEXT-7781"
FNAME = "rahim_nid_card_scan.jpg"
TITLE = "Rahim NID made-up 1990-777"


def _user(phone, **kw):
    return User.objects.create_user(name="U" + phone[-3:], phone=phone,
                                    password="Secret-pass-1", **kw)


def _c(u):
    c = APIClient()
    c.force_authenticate(u)
    return c


def _jpg_bytes(n=3000):
    return b"\xff\xd8\xff\xe0" + SECRET + b"x" * max(0, n - 4 - len(SECRET))


def _raw(doc):
    doc.refresh_from_db()
    with default_storage.open(doc.file.name, "rb") as fh:
        return fh.read()


def _body(r):
    return b"".join(r.streaming_content) if getattr(r, "streaming", False) else r.content


class _LogSink(logging.Handler):
    def __init__(self):
        super().__init__(level=logging.DEBUG)
        self.lines = []

    def emit(self, record):
        try:
            self.lines.append(record.getMessage())
        except Exception:  # noqa: BLE001
            self.lines.append(str(record.msg))


class _Base(TempDirMixin, TestCase):
    def setUp(self):
        # one MEDIA_ROOT per class: the DB rolls back between tests, files on
        # disk do not — every test starts with an empty media/vault/
        shutil.rmtree(os.path.join(self.tmp_dir, "vault"), ignore_errors=True)
        self.a = _user("01711017001")
        self.b = _user("01711017002")
        self.ca = _c(self.a)
        self.plain = _jpg_bytes()

    def upload(self, client=None, plain=None):
        r = (client or self.ca).post(API + "/documents/", {
            "title": TITLE, "doc_type": "nid",
            "file": SimpleUploadedFile(FNAME, plain or self.plain, content_type="image/jpeg")},
            format="multipart")
        self.assertEqual(r.status_code, 201, r.content)
        return Document.objects.get(pk=r.json()["id"])

    def legacy(self, user=None, plain=None, name=FNAME):
        """A PLAIN file written the old way (before the at-rest change)."""
        d = Document.objects.create(user=user or self.a, title=TITLE, doc_type="nid")
        d.file.save(name, ContentFile(plain or self.plain), save=True)
        return d


class UploadSealedTests(_Base):
    def test_encrypted_bytes_on_disk_differ_from_plaintext(self):
        d = self.upload()
        raw = _raw(d)
        self.assertTrue(raw.startswith(V.MAGIC))
        self.assertNotEqual(raw, self.plain)
        self.assertNotIn(SECRET, raw)
        self.assertNotIn(self.plain[:64], raw)
        # random server name: the user's file name never stays on disk
        self.assertTrue(d.file.name.startswith("vault/") and d.file.name.endswith(".avr"))
        self.assertNotIn("rahim", d.file.name)
        self.assertNotIn("nid", d.file.name)
        self.assertEqual(V.open_blob(raw, self.a.pk, d.pk), self.plain)

    def test_owner_gets_exact_plain_bytes_no_name_header(self):
        d = self.upload()
        r = self.ca.get(API + f"/documents/{d.pk}/file")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(_body(r), self.plain)
        self.assertEqual(r["Content-Type"], "image/jpeg")
        self.assertIn("no-store", r["Cache-Control"])
        self.assertNotIn(FNAME, r.get("Content-Disposition", ""))

    def test_meter_counts_plain_size_and_delete_frees_it(self):
        before = billing.storage_state(self.a)["used"]
        d = self.upload()
        self.assertEqual(billing.storage_state(self.a)["used"], before + len(self.plain))
        self.assertEqual(V.accounted_size(d), len(self.plain))
        name = d.file.name
        self.assertEqual(self.ca.delete(API + f"/documents/{d.pk}/").status_code, 204)
        self.assertEqual(billing.storage_state(self.a)["used"], before)
        self.assertFalse(default_storage.exists(name))

    def test_blob_bound_to_owner_and_document(self):
        d1 = self.upload()
        d2 = self.upload(plain=_jpg_bytes(1500))
        raw1 = _raw(d1)
        with self.assertRaises(V.AtRestError):
            V.open_blob(raw1, self.a.pk, d2.pk)
        with self.assertRaises(V.AtRestError):
            V.open_blob(raw1, self.b.pk, d1.pk)
        # a blob copied onto another document never opens -> 404, not bytes
        with default_storage.open(d2.file.name, "wb") as fh:
            fh.write(raw1)
        self.assertEqual(self.ca.get(API + f"/documents/{d2.pk}/file").status_code, 404)
        tampered = raw1[:-1] + bytes([raw1[-1] ^ 1])
        with self.assertRaises(V.AtRestError):
            V.open_blob(tampered, self.a.pk, d1.pk)


class NobodyElseTests(_Base):
    def test_nobody_else_gets_200(self):
        d = self.upload()
        staff = _user("01711017003", is_staff=True)
        root = User.objects.create_superuser(name="Root", phone="01711017004",
                                             password="Secret-pass-1")
        for who in (self.b, staff, root):
            c = _c(who)
            for url in (f"/documents/{d.pk}/file", f"/documents/{d.pk}/"):
                r = c.get(API + url)
                self.assertEqual(r.status_code, 404, (who.phone, url))
                self.assertNotIn(SECRET, _body(r))
            listing = _body(c.get(API + "/documents/"))
            self.assertNotIn(TITLE.encode(), listing)
        anon = APIClient().get(API + f"/documents/{d.pk}/file")
        self.assertIn(anon.status_code, (401, 403))
        # a signed media link to the sealed object is refused (only the
        # owner's authenticated request opens a vault file)
        r = self.client.get(media_sign.signed_url(d.file.name))
        self.assertEqual(r.status_code, 404)
        with self.settings(MEDIA_X_ACCEL=True):
            r = self.client.get(media_sign.signed_url(d.file.name))
        self.assertEqual(r.status_code, 404)
        self.assertFalse(r.has_header("X-Accel-Redirect"))

    def test_no_django_admin_page_lists_vault_contents(self):
        from django.contrib import admin
        d = self.upload()
        self.assertNotIn(Document, admin.site._registry)     # never registered
        root = User.objects.create_superuser(name="Root", phone="01711017005",
                                             password="Secret-pass-1")
        self.client.force_login(root)
        for url in ("/admin/core/document/", f"/admin/core/document/{d.pk}/change/"):
            self.assertNotEqual(self.client.get(url, secure=True).status_code, 200, url)
        urls = ["/admin/", "/admin/core/auditlog/"] + [
            f"/admin/core/auditlog/{pk}/change/" for pk in
            AuditLog.objects.filter(action__startswith="document.").values_list("pk", flat=True)]
        for url in urls:
            body = _body(self.client.get(url, secure=True))
            self.assertNotIn(TITLE.encode(), body, url)
            self.assertNotIn(FNAME.encode(), body, url)
            self.assertNotIn(SECRET, body, url)


class NoLogLeakTests(_Base):
    def test_no_file_bytes_or_names_in_logs(self):
        sink = _LogSink()
        root = logging.getLogger()
        old_level = root.level
        root.addHandler(sink)
        root.setLevel(logging.DEBUG)
        try:
            d = self.upload()
            self.ca.get(API + f"/documents/{d.pk}/file")
            _c(self.b).get(API + f"/documents/{d.pk}/file")
            APIClient().get(API + f"/documents/{d.pk}/file")
            self.legacy(name="karim_passport_scan.jpg")
            call_command("vault_encrypt_at_rest", stdout=io.StringIO())
            call_command("vault_encrypt_at_rest", "--verify", stdout=io.StringIO())
            self.ca.delete(API + f"/documents/{d.pk}/")
        finally:
            root.removeHandler(sink)
            root.setLevel(old_level)
        text = "\n".join(sink.lines)
        for bad in (SECRET.decode(), FNAME, "karim_passport_scan", TITLE):
            self.assertNotIn(bad, text)
        audit = repr(list(AuditLog.objects.values_list("detail", flat=True)))
        for bad in (SECRET.decode(), FNAME, TITLE):
            self.assertNotIn(bad, audit)


class CommandTests(_Base):
    def run_cmd(self, *args):
        out = io.StringIO()
        call_command("vault_encrypt_at_rest", *args, stdout=out)
        return out.getvalue()

    def test_dry_run_writes_nothing(self):
        d = self.legacy()
        name = d.file.name
        out = self.run_cmd("--dry-run")
        self.assertIn("would_seal=1", out)
        d.refresh_from_db()
        self.assertEqual(d.file.name, name)
        self.assertEqual(_raw(d), self.plain)

    def test_seals_legacy_files_verify_and_owner_still_reads(self):
        docs = [self.legacy(), self.legacy(user=self.b, plain=_jpg_bytes(900),
                                           name="b_licence.png")]
        old_names = [x.file.name for x in docs]
        stamps = [x.updated_at for x in docs]
        with self.assertRaises(CommandError):
            self.run_cmd("--verify")                  # plain files -> not complete
        out = self.run_cmd()
        self.assertIn("done=2", out)
        for d, old, st in zip(docs, old_names, stamps):
            raw = _raw(d)
            self.assertTrue(V.is_sealed(raw))
            self.assertNotIn(SECRET, raw)
            self.assertNotEqual(d.file.name, old)
            self.assertFalse(default_storage.exists(old))   # plain copy gone
            self.assertEqual(d.updated_at, st)              # user's row untouched
        self.assertEqual(_body(self.ca.get(API + f"/documents/{docs[0].pk}/file")), self.plain)
        self.assertEqual(_body(_c(self.b).get(API + f"/documents/{docs[1].pk}/file")),
                         _jpg_bytes(900))
        self.assertEqual(self.ca.get(API + f"/documents/{docs[1].pk}/file").status_code, 404)
        self.assertIn("OK", self.run_cmd("--verify"))
        # never a name / title in the output
        self.assertNotIn(FNAME, out)
        self.assertNotIn("b_licence", out)
        self.assertNotIn(TITLE, out)

    def test_idempotent(self):
        d = self.legacy()
        self.run_cmd()
        d.refresh_from_db()
        name, raw = d.file.name, _raw(d)
        out = self.run_cmd()
        self.assertIn("sealed=1", out)
        self.assertNotIn("done=", out)
        d.refresh_from_db()
        self.assertEqual(d.file.name, name)
        self.assertEqual(_raw(d), raw)                       # never sealed twice
        self.assertEqual(V.open_blob(raw, self.a.pk, d.pk), self.plain)
        self.assertIn("OK", self.run_cmd("--verify"))

    def test_resumable_with_limit_and_start_after(self):
        docs = [self.legacy(plain=_jpg_bytes(500 + i)) for i in range(3)]
        out = self.run_cmd("--limit", "1")
        self.assertIn("done=1", out)
        self.assertIn("last_id=%d" % docs[0].pk, out)
        out = self.run_cmd("--start-after", str(docs[0].pk))
        self.assertIn("done=2", out)
        for i, d in enumerate(docs):
            self.assertEqual(V.open_blob(_raw(d), self.a.pk, d.pk), _jpg_bytes(500 + i))

    def test_e2e_documents_are_never_touched(self):
        blob = V.E2E_MAGIC + os.urandom(200)
        d = Document.objects.create(user=self.a, title="", doc_type="passport", e2e=True,
                                    details={"e2e": 1, "box": "x"})
        d.file.save("e.bin", ContentFile(blob), save=True)
        name = d.file.name
        out = self.run_cmd()
        self.assertIn("e2e=1", out)
        d.refresh_from_db()
        self.assertEqual(d.file.name, name)
        self.assertEqual(_raw(d), blob)
        self.assertEqual(_body(self.ca.get(API + f"/documents/{d.pk}/file")), blob)
        self.assertIn("OK", self.run_cmd("--verify"))

    def test_scrubs_titles_from_old_audit_rows(self):
        AuditLog.objects.create(user=self.a, action="document.create",
                                detail={"id": 9, "title": TITLE})
        AuditLog.objects.create(user=self.a, action="document.delete", detail={"title": TITLE})
        self.assertIn("audit_titles_would_scrub=2", self.run_cmd("--dry-run"))
        self.assertIn("audit_titles_scrubbed=2", self.run_cmd())
        self.assertNotIn(TITLE, repr(list(AuditLog.objects.values_list("detail", flat=True))))
        self.assertEqual(AuditLog.objects.get(detail__id=9).detail, {"id": 9})

    def test_orphan_plain_files_are_found_and_shredded(self):
        self.upload()
        orphan = default_storage.save("vault/left_behind.jpg", ContentFile(self.plain))
        with self.assertRaises(CommandError):
            self.run_cmd("--verify")
        self.assertIn("would_shred=1", self.run_cmd("--shred-orphans", "--dry-run"))
        self.assertTrue(default_storage.exists(orphan))
        self.assertIn("shredded=1", self.run_cmd("--shred-orphans"))
        self.assertFalse(default_storage.exists(orphan))
        self.assertIn("OK", self.run_cmd("--verify"))

    def test_raced_delete_keeps_everything_consistent(self):
        d = self.legacy()
        doc = Document.objects.only("id", "user_id", "file", "e2e").get(pk=d.pk)
        Document.objects.filter(pk=d.pk).update(file="vault/other.jpg")
        from core.management.commands import vault_encrypt_at_rest as C
        self.assertEqual(C.seal_one(doc), "raced")
        # no stray sealed copy was left behind
        left = [n for n in default_storage.listdir("vault")[1] if n.endswith(".avr")]
        self.assertEqual(left, [])

    def test_legacy_plain_file_still_served_to_owner_before_the_run(self):
        d = self.legacy()
        r = self.ca.get(API + f"/documents/{d.pk}/file")
        self.assertEqual(_body(r), self.plain)
        self.assertEqual(_c(self.b).get(API + f"/documents/{d.pk}/file").status_code, 404)
        self.assertLess(d.updated_at, timezone.now() + timedelta(seconds=1))
