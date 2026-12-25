"""speed-slow3 (board row 31, perf2gb s15 `quran_ayah_cold` 1.25-1.56 s): the
Quran verse page waited for server work that can be done ahead of time — the
pronunciation engine over the surah and two QuranEnc round trips in a row.

core/quran_prepare.py (minute job `quran_prepare`) fills the shared disk copy
ahead. Proves, with the network faked (real-size Al-Baqarah texts):
  * after a prepare run, a FRESH worker answers GET /quran/meaning/<s> and
    /quran/pron/<s> with NO QuranEnc request and NO engine run, and the
    answers are the same as the on-demand ones (decoded JSON);
  * a second run is idle (no request, nothing recomputed);
  * the time budget holds; a QuranEnc outage still prepares the pronunciation;
  * the publisher-version check is renewed before its 24 h run out;
  * a surah's text outlives the daily version check (same version = no new
    1.3 MB download the next day).

Run: manage.py test core.tests_speed_quran_prepare --settings=assisto_backend.settings_test
"""
import shutil
import tempfile
import time
from unittest import mock

from django.core.cache import cache
from django.core.management import call_command
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from core import ops_health as H
from core import quran_bilingual as QB
from core import quran_prepare as QPR
from core import quran_pron as QP
from core import quran_pron_review as RV
from core.models import User
from core.tests_speed_quran_api import _BigHttp, _decode

FEW = (2, 112)


class _NoNet:
    def __init__(self):
        self.calls = []

    def get(self, url, params=None, timeout=None, headers=None):
        self.calls.append(url)
        raise OSError("network is off in this test")

    def post(self, *a, **kw):
        raise OSError("network is off in this test")


class QuranPrepareTests(TestCase):
    def setUp(self):
        self.http = _BigHttp()
        p = mock.patch.object(QB, "_http", lambda: self.http)
        p.start()
        self.addCleanup(p.stop)
        s = mock.patch.object(QPR, "SURAHS", FEW)
        s.start()
        self.addCleanup(s.stop)
        self.new_disk()
        self.addCleanup(self.fresh_worker)
        self.u = User.objects.create_user(name="Reader", phone="01700990081", password="x")
        self.c = APIClient()
        self.c.force_authenticate(self.u)

    def new_disk(self):
        d = tempfile.mkdtemp(prefix="qe_prep_")
        self.addCleanup(shutil.rmtree, d, True)
        o = override_settings(QURAN_QE_DISK_DIR=d)
        o.enable()
        self.addCleanup(o.disable)
        self.fresh_worker()

    def fresh_worker(self):
        """A restarted / other gunicorn worker: every process cache empty."""
        cache.clear()
        QB.reset_process_caches()
        QP.surah_items.cache_clear()
        RV._current_hashes.cache_clear()

    def get(self, path):
        r = self.c.get(path, HTTP_ACCEPT_ENCODING="gzip")
        self.assertEqual(r.status_code, 200, path)
        return _decode(r)[0]

    def sura_calls(self):
        return len([c for c in self.http.calls if "/translation/sura/" in c[1]])

    def test_prepared_server_answers_with_no_request_and_no_engine_run(self):
        # the on-demand answers (what a reader got before) — reference
        ref = {p: self.get(p) for p in ("/api/v1/quran/meaning/2", "/api/v1/quran/pron/2",
                                        "/api/v1/quran/pron/112")}
        # a new server: empty disk, then the job
        self.new_disk()
        out = QPR.prepare(budget_s=None)
        self.assertEqual(out, {"versions": 2, "texts": 4, "pron": 2, "missing": 0, "errors": 0})
        self.fresh_worker()
        off = _NoNet()
        with mock.patch.object(QB, "_http", lambda: off), \
                mock.patch.object(QP, "transliterate", side_effect=AssertionError("engine ran")):
            for p, body in ref.items():
                self.assertEqual(self.get(p), body, p)
        self.assertEqual(off.calls, [])

    def test_only_the_named_surahs(self):
        out = QPR.prepare(budget_s=None, surahs=(112,))
        self.assertEqual(out, {"versions": 2, "texts": 2, "pron": 1, "missing": 0, "errors": 0})

    def test_second_run_is_idle(self):
        QPR.prepare(budget_s=None)
        n = len(self.http.calls)
        with mock.patch.object(QP, "transliterate", side_effect=AssertionError("engine ran")):
            out = QPR.prepare(budget_s=None)
        self.assertEqual(out, {"versions": 0, "texts": 0, "pron": 0, "missing": 0, "errors": 0})
        self.assertEqual(len(self.http.calls), n)

    def test_budget_is_kept(self):
        ticks = iter(range(0, 10_000, 10))
        out = QPR.prepare(budget_s=5, clock=lambda: next(ticks))
        done = out["versions"] + out["texts"] + out["pron"]
        self.assertLessEqual(done, 1)
        self.assertGreater(out["missing"], 0)
        self.assertEqual(out["errors"], 0)
        # nothing lost: the next runs finish the work
        out = QPR.prepare(budget_s=None)
        self.assertEqual(out["missing"], 0)

    def test_quranenc_outage_still_prepares_the_pronunciation(self):
        off = _NoNet()
        with mock.patch.object(QB, "_http", lambda: off):
            out = QPR.prepare(budget_s=None)
        self.assertGreaterEqual(out["errors"], 1)
        self.assertEqual(out["pron"], 2)

    def test_version_check_renewed_before_it_runs_out(self):
        QPR.prepare(budget_s=None)
        later = time.time() + 21 * 3600
        with mock.patch("time.time", return_value=later):
            self.fresh_worker()
            out = QPR.prepare(budget_s=None)
        self.assertEqual(out["versions"], 2)
        self.assertEqual(out["texts"], 0)          # same version: texts kept

    def test_surah_text_outlives_the_daily_version_check(self):
        self.get("/api/v1/quran/meaning/2")
        n = self.sura_calls()
        later = time.time() + 25 * 3600
        with mock.patch("time.time", return_value=later):
            self.fresh_worker()
            self.get("/api/v1/quran/meaning/2")
        # the version was asked again (daily), the unchanged text was not
        self.assertEqual(self.sura_calls(), n)
        vers = [c for c in self.http.calls if c[1].endswith("/translations/updates")]
        self.assertEqual(len(vers), 4)


class QuranPrepareJobTests(TestCase):
    def test_every_surah_is_covered(self):
        self.assertEqual(list(QPR.SURAHS), list(range(1, 115)))
        self.assertEqual(QPR.MEANING_BOOKS, ("bengali_zakaria", "english_saheeh"))

    def test_runs_inside_minute_jobs_before_the_agent_worker(self):
        self.assertIn("quran_prepare", H.MINUTE_JOB_NAMES)
        self.assertEqual(H.JOB_BY_NAME["quran_prepare"].via, "minute_jobs")
        self.assertEqual(H.MINUTE_JOB_NAMES[-1], "agent_core_run")
        self.assertLess(H.MINUTE_JOB_NAMES.index("share_tick"),
                        H.MINUTE_JOB_NAMES.index("quran_prepare"))

    def test_surah_list_option(self):
        from core.management.commands.quran_prepare import _surahs
        self.assertEqual(_surahs("1-3,36,2"), (1, 2, 3, 36))
        self.assertIsNone(_surahs(""))
        self.assertEqual(_surahs("113-120"), (113, 114))

    @override_settings(QURAN_QE_DISK_DIR="")
    def test_no_shared_copy_means_nothing_to_do(self):
        import io
        out = io.StringIO()
        call_command("quran_prepare", "--all", stdout=out)
        self.assertIn("versions=0 texts=0 pron=0", out.getvalue())
