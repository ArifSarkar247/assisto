"""qfkeys (owner inbox 008, 24 Dec): Owner Admin -> Integrations ->
"Quran Foundation" card + migration/set_quran_keys.sh fallback.

Official flow (api-docs.quran.foundation quickstart, read 24 Dec 2026):
client_credentials token from prelive-oauth2 / oauth2.quran.foundation
(HTTP Basic client auth), Content API calls with x-auth-token + x-client-id,
token cached until shortly before expiry, ONE token re-request on a 401.

Network is faked: no real Quran Foundation call ever happens in CI.
"""
import io
import json
import os
import re
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.core.cache import cache
from django.core.management import call_command
from rest_framework.test import APIClient

from core import integrations as I
from core import quran_bilingual as QB
from core.models import Integration, OwnerAudit, User
from web.tests_o2_owner_admin import OwnerBase

CID = "qf-client-id-test-7781"
SECRET = "qf-SECRET-do-not-show-QZ9K"
TOKEN = "qf-access-token-XYZ123"


class _R:
    def __init__(self, status, data):
        self.status_code = status
        self._d = data

    def json(self):
        return self._d


class FakeQF:
    """A fake Quran Foundation (OAuth2 + Content API v4). Records calls.
    get_401: how many Content API calls answer 401 before working.
    token_scope_invalid: the granular scopes answer invalid_scope."""

    def __init__(self, get_401=0, token_ok=True, token_scope_invalid=False, chapters=114):
        self.posts, self.gets = [], []
        self.get_401 = get_401
        self.token_ok = token_ok
        self.token_scope_invalid = token_scope_invalid
        self.chapters = chapters
        self.n_tokens = 0

    def post(self, url, data=None, auth=None, timeout=None):
        self.posts.append({"url": url, "data": dict(data or {}), "auth": auth})
        if not self.token_ok:
            return _R(401, {"error": "invalid_client"})
        if self.token_scope_invalid and (data or {}).get("scope") != "content":
            return _R(400, {"error": "invalid_scope"})
        self.n_tokens += 1
        return _R(200, {"access_token": "%s-%d" % (TOKEN, self.n_tokens),
                        "token_type": "bearer", "expires_in": 3600, "scope": data.get("scope")})

    def get(self, url, params=None, timeout=None, headers=None):
        self.gets.append({"url": url, "params": dict(params or {}), "headers": dict(headers or {})})
        if self.get_401 > 0:
            self.get_401 -= 1
            return _R(401, {"message": "Unauthorized"})
        if url.endswith("/chapters"):
            return _R(200, {"chapters": [{"id": i, "name_simple": "S%d" % i}
                                         for i in range(1, self.chapters + 1)]})
        if url.endswith("/resources/recitations"):
            return _R(200, {"recitations": [{"id": 7, "reciter_name": "Mishari Rashid al-`Afasy",
                                             "translated_name": {"name": "Mishari Rashid al-`Afasy"}}]})
        if "/verses/by_key/" in url:
            return _R(200, {"verse": {"translations": [{"text": "Bismi"}], "words": []}})
        if "/by_ayah/" in url:
            return _R(200, {"audio_files": [{"url": "Alafasy/mp3/001001.mp3"}]})
        return _R(404, {})


class _RecCache:
    """Wraps the real cache and records every set (key, ttl)."""

    def __init__(self):
        self.sets = []

    def get(self, k, default=None):
        return cache.get(k, default)

    def set(self, k, v, ttl=None):
        self.sets.append((k, ttl))
        cache.set(k, v, ttl)

    def delete(self, k):
        cache.delete(k)


class _FernetMixin:
    def _fernet_on(self):
        from cryptography.fernet import Fernet
        env = mock.patch.dict(os.environ, {"INTEGRATIONS_FERNET_KEY": Fernet.generate_key().decode()})
        env.start()
        I._FERNET = None

        def _stop():
            env.stop()
            I._FERNET = None
        self.addCleanup(_stop)

    def _fake(self, fake):
        self.qf = fake
        p = mock.patch.object(QB, "_http", lambda: self.qf)
        p.start()
        self.addCleanup(p.stop)
        return fake


# ======================================================== card in Owner Admin
class OwnerCard(_FernetMixin, OwnerBase):
    def setUp(self):
        super().setUp()
        cache.clear()
        self.addCleanup(cache.clear)
        self._fernet_on()
        self._fake(FakeQF())
        self.ready()

    def _save(self, **kw):
        d = {"slug": QB.QF_SLUG, "action": "save", "client_id": CID,
             "client_secret": SECRET, "env": "prelive"}
        d.update(kw)
        return self.post("/owner/integrations", d)

    def test_card_fields_secret_write_only_env_choice(self):
        meta = I.REGISTRY[QB.QF_SLUG]
        f = {x["key"]: x for x in meta["fields"]}
        self.assertEqual(set(f), {"client_id", "client_secret", "env"})
        self.assertTrue(f["client_secret"]["secret"] and f["client_secret"]["write_only"])
        self.assertFalse(f["client_id"]["secret"])
        self.assertEqual(f["env"]["choices"], ["prelive", "production"])
        page = self.c.get("/owner/integrations?lang=en").content.decode()
        self.assertIn('id="i-quran_foundation"', page)
        self.assertIn('<select name="env" data-choice-field="env">', page)
        self.assertIn('<option value="prelive">', page)
        self.assertIn('<option value="production">', page)
        self.assertRegex(page, r'name="client_secret" type="password"[^>]*data-write-only="1"')

    def test_secret_stored_encrypted_and_never_shown_again(self):
        r = self._save()
        self.assertEqual(r.status_code, 302)
        cfg = I.get(QB.QF_SLUG)
        self.assertEqual((cfg["client_id"], cfg["client_secret"], cfg["env"]), (CID, SECRET, "prelive"))
        blob = Integration.objects.get(slug=QB.QF_SLUG).enc_blob
        self.assertNotIn(SECRET, blob)
        self.assertNotIn("QZ9K", blob)
        # the page: not the secret, not even its last 4; the client id may show
        for lang in ("en", "bn"):
            page = self.c.get("/owner/integrations?lang=%s" % lang).content.decode()
            self.assertNotIn(SECRET, page)
            self.assertNotIn("QZ9K", page)
            self.assertIn(I.WRITE_ONLY_MASK, page)
            self.assertIn(CID, page)
        # the audit row: no secret characters at all
        a = OwnerAudit.objects.filter(action="integration.save").latest("id")
        self.assertNotIn("QZ9K", json.dumps(a.after, ensure_ascii=False))
        self.assertEqual(a.after["client_secret"], I.WRITE_ONLY_MASK)
        # the owner API list: never the secret
        api = APIClient()
        api.force_authenticate(self.owner)
        body = json.dumps(api.get("/api/v1/admin/integrations?lang=en").json(), ensure_ascii=False)
        self.assertNotIn(SECRET, body)
        self.assertNotIn("QZ9K", body)
        # blank secret on a later save keeps the stored one
        self.post("/owner/integrations", {"slug": QB.QF_SLUG, "action": "save",
                                          "client_id": "", "client_secret": "", "env": "production"})
        cfg = I.get(QB.QF_SLUG)
        self.assertEqual((cfg["client_secret"], cfg["env"]), (SECRET, "production"))

    def test_bad_env_not_saved(self):
        self._save(env="staging")
        self.assertEqual(I.get(QB.QF_SLUG), {})
        api = APIClient()
        api.force_authenticate(self.owner)
        r = api.post("/api/v1/admin/integrations/quran_foundation",
                     {"client_id": CID, "env": "staging"}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(I.get(QB.QF_SLUG), {})

    def test_test_button_token_and_chapter_count_never_token(self):
        self._save()
        r = self.post("/owner/integrations", {"slug": QB.QF_SLUG, "action": "test"})
        self.assertEqual(r.status_code, 302)
        row = Integration.objects.get(slug=QB.QF_SLUG)
        self.assertEqual(row.status, "working")
        self.assertIn("114 chapters", row.detail)
        self.assertIn("prelive", row.detail)
        self.assertNotIn(TOKEN, row.detail)
        self.assertNotIn(SECRET, row.detail)
        # the official prelive hosts, Basic client auth, client_credentials
        self.assertEqual(self.qf.posts[0]["url"], "https://prelive-oauth2.quran.foundation/oauth2/token")
        self.assertEqual(self.qf.posts[0]["data"]["grant_type"], "client_credentials")
        self.assertEqual(self.qf.posts[0]["auth"], (CID, SECRET))
        g = self.qf.gets[-1]
        self.assertEqual(g["url"], "https://apis-prelive.quran.foundation/content/api/v4/chapters")
        self.assertEqual(set(g["headers"]), {"x-auth-token", "x-client-id"})
        self.assertEqual(g["headers"]["x-client-id"], CID)
        page = self.c.get("/owner/integrations?lang=en").content.decode()
        self.assertIn("114 chapters", page)
        self.assertNotIn(TOKEN, page)
        a = OwnerAudit.objects.filter(action="integration.test").latest("id")
        self.assertEqual(a.after, {"status": "working"})

    def test_test_button_production_and_failure_is_honest(self):
        self._save(env="production")
        self.qf.token_ok = False
        self.post("/owner/integrations", {"slug": QB.QF_SLUG, "action": "test"})
        row = Integration.objects.get(slug=QB.QF_SLUG)
        self.assertEqual(row.status, "failing")
        self.assertIn("qf_auth_failed", row.detail)
        self.assertNotIn(SECRET, row.detail)
        self.assertEqual(self.qf.posts[0]["url"], "https://oauth2.quran.foundation/oauth2/token")
        self.assertEqual(self.qf.gets, [])

    def test_test_api_result_shape(self):
        self._save()
        api = APIClient()
        api.force_authenticate(self.owner)
        r = api.post("/api/v1/admin/integrations/quran_foundation/test", {}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(set(r.json()), {"status", "detail"})
        self.assertEqual(r.json()["status"], "working")
        self.assertIn("114 chapters", r.json()["detail"])
        self.assertNotIn(TOKEN, json.dumps(r.json()))
        self.assertNotIn(SECRET, json.dumps(r.json()))


class OwnerOnly(_FernetMixin, OwnerBase):
    def setUp(self):
        super().setUp()
        self._fernet_on()
        self._fake(FakeQF())

    def test_non_owner_and_anonymous_refused(self):
        u = User.objects.create_user(name="Not Owner", phone="01710009977", password="pw-user-77")
        api = APIClient()
        api.force_authenticate(u)
        self.assertEqual(api.get("/api/v1/admin/integrations").status_code, 403)
        self.assertEqual(api.post("/api/v1/admin/integrations/quran_foundation",
                                  {"client_id": CID, "client_secret": SECRET},
                                  format="json").status_code, 403)
        self.assertEqual(api.post("/api/v1/admin/integrations/quran_foundation/test",
                                  {}, format="json").status_code, 403)
        self.assertEqual(I.get(QB.QF_SLUG), {})
        self.assertEqual(self.qf.posts, [])
        anon = APIClient()
        self.assertIn(anon.get("/api/v1/admin/integrations").status_code, (401, 403))
        r = self.c.get("/owner/integrations")
        self.assertEqual(r.status_code, 302)
        self.assertEqual(r["Location"], "/owner/login")
        r = self.c.post("/owner/integrations", {"slug": QB.QF_SLUG, "action": "save",
                                                "client_id": CID, "client_secret": SECRET})
        self.assertIn(r.status_code, (302, 403))
        self.assertEqual(I.get(QB.QF_SLUG), {})


# ===================================================== client: token + 401
class QFClient(_FernetMixin, OwnerBase):
    def setUp(self):
        super().setUp()
        cache.clear()
        self.addCleanup(cache.clear)
        self._fernet_on()
        I.save(QB.QF_SLUG, {"client_id": CID, "client_secret": SECRET, "env": "prelive"})
        Integration.objects.filter(slug=QB.QF_SLUG).update(status="working")

    def test_token_cached_until_shortly_before_expiry(self):
        fake = self._fake(FakeQF())
        rc = _RecCache()
        with mock.patch.object(QB, "cache", rc):
            QB._qf_get("/chapters")
            QB._qf_get("/chapters")
            QB._qf_get("/resources/recitations")
        self.assertEqual(len(fake.posts), 1)                  # one token for three calls
        self.assertEqual({g["headers"]["x-auth-token"] for g in fake.gets}, {TOKEN + "-1"})
        ttl = [t for k, t in rc.sets if k.startswith("qv:qf:tok:")]
        self.assertEqual(ttl, [3600 - QB.QF_TOKEN_EARLY_S])
        self.assertTrue(0 < QB.QF_TOKEN_EARLY_S <= 300)
        # expired (cache entry gone) -> a new token
        cache.delete(QB._qf_token_key({"client_id": CID}, "prelive"))
        QB._qf_get("/chapters")
        self.assertEqual(len(fake.posts), 2)

    def test_401_rerequests_token_once_then_works(self):
        fake = self._fake(FakeQF(get_401=1))
        d = QB._qf_get("/chapters")
        self.assertEqual(len(d["chapters"]), 114)
        self.assertEqual(len(fake.posts), 2)
        self.assertEqual([g["headers"]["x-auth-token"] for g in fake.gets],
                         [TOKEN + "-1", TOKEN + "-2"])

    def test_second_401_fails_honestly_no_loop(self):
        fake = self._fake(FakeQF(get_401=5))
        with self.assertRaises(QB.SourceError) as e:
            QB._qf_get("/chapters")
        self.assertEqual(str(e.exception), "qf_auth_failed")
        self.assertEqual(len(fake.posts), 2)                  # one re-request only
        self.assertEqual(len(fake.gets), 2)
        self.assertIsNone(cache.get(QB._qf_token_key({"client_id": CID}, "prelive")))

    def test_invalid_scope_falls_back_to_content_scope(self):
        fake = self._fake(FakeQF(token_scope_invalid=True))
        QB._qf_get("/chapters")
        self.assertEqual([p["data"]["scope"] for p in fake.posts], [QB.QF_SCOPE, "content"])

    def test_test_connection_text(self):
        fake = self._fake(FakeQF(chapters=2))
        ok, msg = QB.test_connection({"client_id": CID, "client_secret": SECRET, "env": "prelive"})
        self.assertTrue(ok)
        self.assertEqual(msg, "Quran Foundation OK (prelive) · token OK · 2 chapters")
        ok, msg = QB.test_connection({"client_id": CID, "client_secret": "", "env": "prelive"})
        self.assertFalse(ok)
        fake.chapters = 0
        ok, msg = QB.test_connection({"client_id": CID, "client_secret": SECRET, "env": "prelive"})
        self.assertFalse(ok)
        self.assertIn("qf_no_chapters", msg)

    def test_attribution_on_every_qf_answer(self):
        self._fake(FakeQF())
        for d in (QB.qf_ayah(1, 1), QB.qf_reciters()):
            self.assertTrue(d["enabled"])
            self.assertEqual(d["source"], "Quran Foundation")
            self.assertEqual(d["attribution"]["name"], "Quran Foundation")
            self.assertEqual(d["attribution"]["url"], "https://quran.foundation")
            self.assertIn("Quran Foundation", d["attribution"]["text_bn"])
            self.assertIn("Quran Foundation", d["attribution"]["text_en"])
        # and the app shows the credit (ARB strings + About screen)
        root = Path(settings.BASE_DIR).parent
        self.assertIn('"qvQfCredit"', (root / "app/lib/l10n/app_bn.arb").read_text(encoding="utf-8"))
        self.assertIn('"qvQfCredit"', (root / "app/lib/l10n/app_en.arb").read_text(encoding="utf-8"))
        self.assertIn("Quran Foundation", (root / "app/lib/screens/about_screen.dart")
                      .read_text(encoding="utf-8"))

    def test_cache_stays_below_qf_one_week_limit(self):
        self.assertLess(QB.QF_MAX_AGE, 7 * 86400)

    def test_optional_source_only_when_card_is_green(self):
        fake = self._fake(FakeQF())
        Integration.objects.filter(slug=QB.QF_SLUG).update(status="failing")
        self.assertEqual(QB.qf_ayah(1, 1), {"ok": True, "enabled": False})
        self.assertEqual(QB.qf_reciters()["enabled"], False)
        self.assertEqual((fake.posts, fake.gets), ([], []))


# ============================================ terminal fallback (script + cmd)
class Fallback(_FernetMixin, OwnerBase):
    def setUp(self):
        super().setUp()
        cache.clear()
        self.addCleanup(cache.clear)
        self._fernet_on()
        self._fake(FakeQF())

    def _run(self, payload, *args):
        out = io.StringIO()
        with mock.patch("sys.stdin", io.StringIO(json.dumps(payload))):
            call_command("set_quran_keys", *args, stdout=out)
        return out.getvalue()

    def test_command_saves_like_the_card_and_tests_without_echo(self):
        out = self._run({"client_id": CID, "client_secret": SECRET})
        cfg = I.get(QB.QF_SLUG)
        self.assertEqual((cfg["client_id"], cfg["client_secret"], cfg["env"]), (CID, SECRET, "prelive"))
        self.assertNotIn(SECRET, out)
        self.assertNotIn("QZ9K", out)
        self.assertNotIn(TOKEN, out)
        self.assertIn("Saved fields: client_id, client_secret, env", out)
        self.assertIn("Test: working", out)
        self.assertIn("114 chapters", out)
        self.assertEqual(Integration.objects.get(slug=QB.QF_SLUG).status, "working")
        # Enter (empty) keeps saved values; env switch to production
        self._run({"client_id": "", "client_secret": "", "env": "production"}, "--no-test")
        cfg = I.get(QB.QF_SLUG)
        self.assertEqual((cfg["client_secret"], cfg["env"]), (SECRET, "production"))

    def test_command_rejects_bad_env(self):
        from django.core.management.base import CommandError
        with self.assertRaises(CommandError):
            self._run({"client_id": CID, "env": "staging"}, "--no-test")
        self.assertEqual(I.get(QB.QF_SLUG), {})

    def test_script_hidden_input_never_echoes(self):
        root = Path(settings.BASE_DIR).parent
        src = (root / "migration/set_quran_keys.sh").read_text(encoding="utf-8")
        self.assertIn('read -r -s -p "Client Secret', src)
        self.assertIn("set +x", src)
        self.assertIn("manage.py set_quran_keys <<<", src)   # stdin, never argv
        self.assertIsNone(re.search(r"(echo|printf)[^\n]*\$\{?CSEC", src))
        self.assertIn("unset CID CSEC QENV", src)
        self.assertTrue(os.access(root / "migration/set_quran_keys.sh", os.X_OK))
