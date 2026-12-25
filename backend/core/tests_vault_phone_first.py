"""vault-phone-first (owner decision 017, 25 Dec): the server half.

* "move my documents to this phone": the old server copy is deleted ONLY
  with the user's own confirm (JSON true) AND a SHA-256 proving the phone
  holds the identical plain file; anything else deletes nothing; owner only;
* the optional encrypted backup: sealed uploads + the scrypt passphrase wrap
  (kind=backup) work with the phone-first switch; the server never takes a
  passphrase, a bare key or an unsealed wrap;
* rollout: internal + closed first — the switch reaches only builds from
  MIN_BUILD on.

Made-up data only.
"""
import base64
import hashlib
import json
import os

from django.core.cache import cache
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from rest_framework.test import APIClient

from core import billing
from core import feature_flags as FF
from core import vault_e2e as VE
from core.models import AuditLog, Document, FeatureFlag, User, VaultKeyWrap
from core.testing_tmp import TempDirMixin
from core.views_features import MIN_BUILD

API = "/api/v1"
PLAIN = b"\xff\xd8\xff\xe0MADE-UP-PASSPORT-SCAN-0042" + b"z" * 900
TITLE = "Made-up passport A0000042"


def flag(key, on=True):
    FF.ensure_seeded()
    FeatureFlag.objects.filter(key=key).update(enabled_all=on, enabled_play=on, rollout_pct=100)
    FF.invalidate()


def b64(b):
    return base64.b64encode(b).decode()


def scrypt_wrap(**over):
    j = {"v": 1, "alg": "scrypt-c20p", "salt": b64(os.urandom(16)), "n": 1 << 15, "r": 8,
         "p": 1, "nonce": b64(os.urandom(12)), "ct": b64(os.urandom(48))}
    j.update(over)
    return b64(json.dumps(j).encode())


_n = [0]


def mk(**kw):
    _n[0] += 1
    return User.objects.create_user(name="P%d" % _n[0], phone="0171%07d" % (7017000 + _n[0]),
                                    password="pw-123456x", **kw)


def cl(u):
    c = APIClient()
    c.force_authenticate(u)
    c.credentials(HTTP_ACCEPT_LANGUAGE="en")
    return c


def sha(b):
    return hashlib.sha256(b).hexdigest()


class _Base(TempDirMixin, TestCase):
    def setUp(self):
        cache.clear()
        flag(VE.PHONE_FIRST_FLAG, True)
        flag(VE.FLAG, False)
        self.u = mk()
        self.c = cl(self.u)

    def server_doc(self, plain=PLAIN, via_api=True):
        if via_api:
            r = self.c.post(API + "/documents/", {
                "title": TITLE, "doc_type": "passport",
                "file": SimpleUploadedFile("p.jpg", plain, content_type="image/jpeg")},
                format="multipart")
            self.assertEqual(r.status_code, 201, r.content)
            return Document.objects.get(pk=r.json()["id"])
        d = Document.objects.create(user=self.u, title=TITLE, doc_type="passport")
        d.file.save("legacy.jpg", ContentFile(plain), save=True)
        return d

    def moved(self, doc, body, client=None):
        return (client or self.c).post(API + f"/documents/{doc.pk}/moved", body, format="json")


class MoveNeverDeletesWithoutConfirmTests(_Base):
    def test_no_confirm_or_not_exactly_true_deletes_nothing(self):
        d = self.server_doc()
        name = d.file.name
        for body in ({}, {"sha256": sha(PLAIN)}, {"confirm": False, "sha256": sha(PLAIN)},
                     {"confirm": "true", "sha256": sha(PLAIN)}, {"confirm": 1, "sha256": sha(PLAIN)},
                     {"confirm": "yes", "sha256": sha(PLAIN)}):
            r = self.moved(d, body)
            self.assertEqual(r.status_code, 400, body)
            self.assertEqual(r.json()["reason"], "confirm_required")
            self.assertFalse(r.json()["deleted"])
        self.assertTrue(Document.objects.filter(pk=d.pk).exists())
        self.assertTrue(default_storage.exists(name))

    def test_wrong_or_missing_hash_deletes_nothing(self):
        d = self.server_doc()
        for h in ("", sha(b"something else"), "00" * 32):
            r = self.moved(d, {"confirm": True, "sha256": h})
            self.assertEqual(r.status_code, 409, h)
            self.assertEqual(r.json()["reason"], "mismatch")
        self.assertTrue(Document.objects.filter(pk=d.pk).exists())
        self.assertTrue(default_storage.exists(d.file.name))

    def test_nobody_else_can_move_or_delete_it(self):
        d = self.server_doc()
        staff = mk(is_staff=True)
        root = User.objects.create_superuser(name="R", phone="01717099999", password="pw-123456x")
        for who in (mk(), staff, root):
            r = self.moved(d, {"confirm": True, "sha256": sha(PLAIN)}, client=cl(who))
            self.assertEqual(r.status_code, 404)
        self.assertTrue(Document.objects.filter(pk=d.pk).exists())

    def test_switch_off_deletes_nothing(self):
        flag(VE.PHONE_FIRST_FLAG, False)
        d = self.server_doc()
        r = self.moved(d, {"confirm": True, "sha256": sha(PLAIN)})
        self.assertEqual(r.status_code, 403)
        self.assertTrue(Document.objects.filter(pk=d.pk).exists())

    def test_e2e_backup_copy_is_never_moved(self):
        d = Document.objects.create(user=self.u, title="", doc_type="other", e2e=True,
                                    details={"e2e": 1, "box": "x"})
        d.file.save("b.bin", ContentFile(VE.FILE_MAGIC + os.urandom(64)), save=True)
        r = self.moved(d, {"confirm": True, "sha256": "x"})
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json()["reason"], "e2e_doc")
        self.assertTrue(Document.objects.filter(pk=d.pk).exists())


class MoveDeletesAfterConfirmTests(_Base):
    def test_confirmed_and_matching_deletes_server_copy_and_says_so(self):
        before = billing.storage_state(self.u)["used"]
        d = self.server_doc()
        name = d.file.name
        r = self.moved(d, {"confirm": True, "sha256": sha(PLAIN).upper()})
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json(), {"ok": True, "deleted": True, "id": d.pk})
        self.assertFalse(Document.objects.filter(pk=d.pk).exists())
        self.assertFalse(default_storage.exists(name))
        self.assertEqual(billing.storage_state(self.u)["used"], before)
        row = AuditLog.objects.get(action="document.moved_to_phone")
        self.assertEqual(row.detail, {"id": d.pk})          # no title / name
        self.assertNotIn(TITLE, repr(list(AuditLog.objects.values_list("detail", flat=True))))

    def test_legacy_plain_file_moves_too(self):
        d = self.server_doc(via_api=False)
        r = self.moved(d, {"confirm": True, "sha256": sha(PLAIN)})
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Document.objects.filter(pk=d.pk).exists())

    def test_details_only_document_moves_with_confirm(self):
        d = Document.objects.create(user=self.u, title=TITLE, doc_type="nid",
                                    details={"number": "made-up-1"})
        self.assertEqual(self.moved(d, {}).status_code, 400)
        r = self.moved(d, {"confirm": True})
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Document.objects.filter(pk=d.pk).exists())

    def test_owner_download_then_move_round_trip(self):
        """What the phone does: download the plain bytes, save + hash them,
        then ask the server to delete with the hash."""
        d = self.server_doc()
        got = self.c.get(API + f"/documents/{d.pk}/file")
        body = b"".join(got.streaming_content) if got.streaming else got.content
        self.assertEqual(body, PLAIN)
        r = self.moved(d, {"confirm": True, "sha256": sha(body)})
        self.assertEqual(r.status_code, 200)


class BackupTests(_Base):
    def test_sealed_backup_upload_works_with_phone_first_only(self):
        r = self.c.post(API + "/documents/", {
            "e2e": "true", "doc_type": "other", "title": "",
            "details": json.dumps({"e2e": 1, "box": b64(VE.BOX_MAGIC + os.urandom(92))}),
            "expiry_alerts": "false",
            "file": SimpleUploadedFile("x.bin", VE.FILE_MAGIC + os.urandom(300),
                                       "application/octet-stream")}, format="multipart")
        self.assertEqual(r.status_code, 201, r.content)
        d = Document.objects.get(pk=r.json()["id"])
        self.assertTrue(d.e2e)
        self.assertEqual(d.title, "")
        self.assertIsNone(d.expiry_date)                 # the phone keeps the dates

    def test_sealed_upload_refused_when_both_switches_off(self):
        flag(VE.PHONE_FIRST_FLAG, False)
        r = self.c.post(API + "/documents/", {
            "e2e": "true", "doc_type": "other", "title": "",
            "details": json.dumps({"e2e": 1, "box": b64(VE.BOX_MAGIC + os.urandom(92))}),
            "file": SimpleUploadedFile("x.bin", VE.FILE_MAGIC + os.urandom(300),
                                       "application/octet-stream")}, format="multipart")
        self.assertEqual(r.status_code, 400)

    def test_backup_key_wrap_owner_only(self):
        w = scrypt_wrap()
        self.assertEqual(self.c.put(API + "/vault/e2e/backup-key", {"blob": w},
                                    format="json").status_code, 200)
        self.assertEqual(VaultKeyWrap.objects.get(user=self.u).kind, "backup")
        self.assertEqual(self.c.get(API + "/vault/e2e/backup-key").json()["blob"], w)
        self.assertEqual(cl(mk()).get(API + "/vault/e2e/backup-key").status_code, 404)
        # replacing keeps one
        self.c.put(API + "/vault/e2e/backup-key", {"blob": scrypt_wrap()}, format="json")
        self.assertEqual(VaultKeyWrap.objects.filter(user=self.u, kind="backup").count(), 1)
        self.assertEqual(self.c.delete(API + "/vault/e2e/backup-key").status_code, 200)
        self.assertEqual(self.c.get(API + "/vault/e2e/backup-key").status_code, 404)

    def test_backup_key_refuses_passphrase_keys_and_weak_wraps(self):
        bad = [
            {"blob": scrypt_wrap(), "passphrase": "made up words"},
            {"blob": scrypt_wrap(), "pin": "1234"},
            {"blob": scrypt_wrap(n=1024)},                     # too weak
            {"blob": scrypt_wrap(n=3 << 14)},                  # not a power of two
            {"blob": scrypt_wrap(r=0)},
            {"blob": scrypt_wrap(salt=b64(b"short"))},
            {"blob": scrypt_wrap(ct=b64(os.urandom(32)))},      # a bare key
            {"blob": b64(json.dumps({"v": 1, "alg": "pbkdf2-c20p", "salt": b64(os.urandom(16)),
                                     "iters": 200000, "nonce": b64(os.urandom(12)),
                                     "ct": b64(os.urandom(48))}).encode())},
            {"blob": b64(b"plain key material")},
        ]
        for body in bad:
            r = self.c.put(API + "/vault/e2e/backup-key", body, format="json")
            self.assertEqual(r.status_code, 400, body)
        self.assertFalse(VaultKeyWrap.objects.exists())

    def test_backup_key_needs_a_switch(self):
        flag(VE.PHONE_FIRST_FLAG, False)
        r = self.c.put(API + "/vault/e2e/backup-key", {"blob": scrypt_wrap()}, format="json")
        self.assertEqual(r.status_code, 403)


class RolloutTests(TestCase):
    def setUp(self):
        cache.clear()
        flag(VE.PHONE_FIRST_FLAG, True)
        self.c = cl(mk())

    def _on(self, **hdr):
        r = self.c.get(API + "/features", **hdr)
        self.assertEqual(r.status_code, 200)
        return r.json()["features"]["vault_phone_first"]

    def test_internal_closed_builds_only(self):
        b = MIN_BUILD["vault_phone_first"]
        self.assertGreater(b, 10439)                 # never the production build
        self.assertFalse(self._on())                 # unknown build
        self.assertFalse(self._on(HTTP_X_APP_VERSION="1.0.439+10439"))
        self.assertTrue(self._on(HTTP_X_APP_VERSION="1.0.%d+%d" % (b - 10000, b)))

    def test_default_off(self):
        row = [r for r in FF.REGISTRY if r[0] == "vault_phone_first"][0]
        self.assertFalse(row[4])
