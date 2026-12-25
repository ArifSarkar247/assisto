"""h3-rel row 28 (CV builder: reliability 6 -> 7, privacy 6 -> 7). Made-up
CV data only; no AI call.

Found 24 Dec (each a test first, failing on the -pre branch):
1. The signed print link named only the ACCOUNT, not the CV: after the CV
   was deleted, a link made for it still opened — showing whatever other CV
   row the account had left (an older copy from a weak-network double save
   that the user never saw). Now the link opens exactly its CV, and a
   deleted CV's link says "expired".
Pinned with it: delete really removes the server copy (row, print page,
PDF, ATS, AI polish), the link expires after 30 minutes and cannot be edited
to another account, a retried first save with the same Idempotency-Key is
ONE CV, and another account's CV is 404.
"""
from unittest import mock

from django.core import signing
from django.test import TestCase
from rest_framework.test import APIClient

from core import career_service as S
from core import feature_flags as FF
from core.models import FeatureFlag, PaCollectionItem, User

V = "/api/v1"

CV = {"name": "Nusrat Jahan", "headline": "Junior Accountant", "phone": "01711000528",
      "email": "nusrat@example.com", "location": "Dhaka",
      "education": [{"degree": "BBA", "institution": "Dhaka College", "year": "2022"}],
      "experience": [{"title": "Accounts Assistant", "org": "ABC Traders",
                      "dates": "2022-2024", "bullets": "Reconciled 300 vouchers a month"}],
      "skills": ["Tally", "Excel"]}


def flag(on=True):
    FF.ensure_seeded()
    FeatureFlag.objects.filter(key=S.FLAG).update(enabled_all=on, enabled_play=on)
    FF.invalidate()


class _Base(TestCase):
    def setUp(self):
        flag(True)
        self.u = User.objects.create_user(name="Nusrat", phone="01711000528",
                                          email="n@example.com", password="pw12345!")
        self.c = APIClient()
        self.c.force_authenticate(self.u)
        self.anon = APIClient()

    def tearDown(self):
        FF.invalidate()

    def _save(self, key=None, **extra):
        kw = {"HTTP_IDEMPOTENCY_KEY": key} if key else {}
        return self.c.post(V + "/cv/", dict(CV, **extra), format="json", **kw)

    def _link(self, lang="bn"):
        r = self.c.post(V + "/career/cv/print-link", {"lang": lang}, format="json")
        self.assertEqual(r.status_code, 200, r.content[:200])
        return r.json()["path"]


# ------------------------------------------------------------------ 1
class DeletedCvLinkTests(_Base):
    def test_a_deleted_cvs_link_never_shows_another_cv(self):
        old = self._save(name="Old Copy Person", headline="Old headline")
        self.assertIn(old.status_code, (200, 201))
        new = self._save(name="Nusrat Jahan")
        path = self._link()
        page = self.anon.get(V + path)
        self.assertEqual(page.status_code, 200)
        self.assertIn("Nusrat Jahan", page.content.decode())
        self.assertEqual(self.c.delete(V + "/cv/%s/" % new.json()["id"]).status_code, 204)
        gone = self.anon.get(V + path)
        self.assertEqual(gone.status_code, 410)                       # before: 200 + old copy
        self.assertNotIn("Old Copy Person", gone.content.decode())

    def test_editing_the_same_cv_keeps_its_link_working(self):
        row = self._save().json()
        path = self._link("en")
        self.c.patch(V + "/cv/%s/" % row["id"], {"headline": "Senior Accountant"},
                     format="json")
        page = self.anon.get(V + path)
        self.assertEqual(page.status_code, 200)
        self.assertIn("Senior Accountant", page.content.decode())

    def test_delete_removes_the_server_copy_everywhere(self):
        row = self._save().json()
        path = self._link()
        self.assertEqual(self.c.delete(V + "/cv/%s/" % row["id"]).status_code, 204)
        self.assertFalse(PaCollectionItem.objects.filter(user=self.u, collection="cv").exists())
        self.assertEqual(self.anon.get(V + path).status_code, 410)
        self.assertEqual(self.c.get(V + "/career/cv/pdf?lang=en").status_code, 404)
        self.assertEqual(self.c.post(V + "/career/cv/print-link", {}, format="json").status_code,
                         404)
        self.assertEqual(self.c.post(V + "/career/cv/polish", {"lang": "bn"},
                                     format="json").status_code, 404)
        self.assertIsNone(S.cv_row(self.u))
        self.assertEqual(self.c.get(V + "/cv/").json(), [])


# ------------------------------------------------------------------ links
class SignedLinkTests(_Base):
    def test_link_expires_after_30_minutes(self):
        self._save()
        path = self._link()
        self.assertEqual(self.anon.get(V + path).status_code, 200)
        with mock.patch.object(S, "PRINT_TTL_S", -1):
            self.assertEqual(self.anon.get(V + path).status_code, 410)

    def test_a_link_cannot_be_edited_to_another_account_or_cv(self):
        self._save()
        other = User.objects.create_user(name="Other", phone="01811000529", password="pw12345!")
        PaCollectionItem.objects.create(user=other, collection="cv",
                                        data=dict(CV, name="Other Person"))
        path = self._link()
        token = path.rsplit("/", 1)[1]
        forged = token[:-3] + ("aaa" if not token.endswith("aaa") else "bbb")
        self.assertEqual(self.anon.get(V + "/career/cv/print/" + forged).status_code, 410)
        # a token signed with the wrong salt (not ours) is refused too
        fake = signing.dumps({"u": other.pk, "l": "bn"}, salt="not-the-print-salt")
        r = self.anon.get(V + "/career/cv/print/" + fake)
        self.assertEqual(r.status_code, 410)
        self.assertNotIn("Other Person", r.content.decode())

    def test_print_page_is_private(self):
        self._save()
        r = self.anon.get(V + self._link())
        self.assertEqual(r["Cache-Control"], "no-store")
        self.assertEqual(r["X-Robots-Tag"], "noindex, nofollow")
        self.assertEqual(r["Referrer-Policy"], "no-referrer")


# ------------------------------------------------------------------ reliability
class SaveOnceTests(_Base):
    def test_first_save_retried_with_the_same_key_is_one_cv(self):
        a = self._save(key="cv-first-save-h3-0001")
        b = self._save(key="cv-first-save-h3-0001")
        self.assertIn(a.status_code, (200, 201))
        self.assertEqual(b.status_code, 200)
        self.assertEqual(a.json()["id"], b.json()["id"])
        self.assertEqual(PaCollectionItem.objects.filter(user=self.u, collection="cv").count(), 1)

    def test_another_accounts_cv_is_404(self):
        other = User.objects.create_user(name="Other", phone="01811000530", password="pw12345!")
        theirs = PaCollectionItem.objects.create(user=other, collection="cv", data=dict(CV))
        self.assertEqual(self.c.get(V + "/cv/%d/" % theirs.pk).status_code, 404)
        self.assertEqual(self.c.patch(V + "/cv/%d/" % theirs.pk, {"name": "x"},
                                      format="json").status_code, 404)
        self.assertEqual(self.c.delete(V + "/cv/%d/" % theirs.pk).status_code, 404)
        self.assertTrue(PaCollectionItem.objects.filter(pk=theirs.pk).exists())
