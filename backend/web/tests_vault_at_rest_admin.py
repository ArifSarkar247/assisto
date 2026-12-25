"""vault at rest (owner 017): no Owner Admin page lists a vault document's
contents, title or file name — not even for a document uploaded through the
real API (which also writes an audit row) or a legacy file sealed by the
at-rest command. Made-up data only."""
import io

from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command

from core.models import Document
from core.testing_tmp import TempDirMixin
from web.tests_adminsafe import Base, _api

SECRET = b"MADE-UP-VAULT-BYTES-5521"
FNAME = "selim_passport_scan.jpg"
TITLE = "Selim passport made-up X0099"


class OwnerAdminNeverShowsVaultTests(TempDirMixin, Base):
    def test_no_owner_admin_page_lists_vault_contents(self):
        r = _api(self.u).post("/api/v1/documents/", {
            "title": TITLE, "doc_type": "passport",
            "file": SimpleUploadedFile(FNAME, b"\xff\xd8\xff" + SECRET, content_type="image/jpeg")},
            format="multipart")
        self.assertEqual(r.status_code, 201, r.content)
        old = Document.objects.create(user=self.u, title=TITLE + " old", doc_type="nid")
        old.file.save("selim_old_nid.jpg", ContentFile(b"\xff\xd8\xff" + SECRET), save=True)
        call_command("vault_encrypt_at_rest", stdout=io.StringIO())
        for url in ("/owner/", "/owner/users/%d" % self.u.pk, "/owner/users?q=Rahim",
                    "/owner/audit", "/owner/appeals", "/owner/channel-reports"):
            resp = self.c.get(url)
            body = resp.content if not getattr(resp, "streaming", False) else b""
            for bad in (TITLE.encode(), FNAME.encode(), b"selim_old_nid", SECRET):
                self.assertNotIn(bad, body, url)
