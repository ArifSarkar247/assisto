"""speed (board row 31, perf2gb s15 `quran_ayah_cold`): the Quran verse page's
first open waits for GET /quran/meaning/<surah> and GET /quran/pron/<surah>.

Measured here with the test client on Al-Baqarah (286 ayat) with payloads
the size of the real QuranEnc books (Bangla Zakaria ~1.3 MB of UTF-8 JSON,
English Saheeh ~0.35 MB). Network is faked. Proves:
  * the decoded JSON is byte-for-byte the same answer as before (the old view
    logic is replayed below as the reference),
  * a repeat request is served from the prepared answer (no JSON rendering,
    no thread pool, no transliteration),
  * the answer goes out gzip-compressed when the client accepts it (the
    app's dart:io client always does; nginx does not compress proxied JSON),
  * the QuranEnc books survive a worker restart / another worker (disk copy,
    still re-checked against the publisher's version every 24 h).

Run: manage.py test core.tests_speed_quran_api --settings=assisto_backend.settings_test
(prints `SPEED quran_api ...` lines)."""
import gzip
import json
import shutil
import tempfile
import time
from unittest import mock

from django.core.cache import cache
from django.db import connection
from django.test import TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from rest_framework.test import APIClient

from core import quran_bilingual as QB
from core import quran_pron as QP
from core import quran_pron_review as RV
from core.models import User
from core.tests_quranview import FakeHttp, _R

SURAH = 2
N_AYAT = 286
BN_TEXT = ("হে মানুষ! তোমরা তোমাদের সেই রবের ইবাদাত কর যিনি তোমাদেরকে ও তোমাদের পূর্ববর্তীদেরকে "
           "সৃষ্টি করেছেন, যাতে তোমরা তাকওয়ার অধিকারী হও। ")
BN_NOTE = ("[১] এ আয়াতে আল্লাহ্ তা'আলা সমস্ত মানুষকে সম্বোধন করেছেন। তিনি তাদের রব, তিনিই "
           "তাদের সৃষ্টি করেছেন এবং রিযিক দান করেন। [দেখুন, ইবন কাসীর]\n\n")
EN_TEXT = ("O mankind, worship your Lord, who created you and those before you, "
           "that you may become righteous. ")


class _BigHttp(FakeHttp):
    """Al-Baqarah with real-size verse + footnote texts (test strings)."""

    def get(self, url, params=None, timeout=None, headers=None):
        if "/translation/sura/" in url:
            self.calls.append(("GET", url, dict(params or {}), dict(headers or {})))
            key, sura = url.rsplit("/", 2)[-2:]
            bn = key.startswith("bengali")
            rows = [{"aya": str(a),
                     "translation": "%d. " % a + (BN_TEXT * 2 if bn else EN_TEXT * 3),
                     "footnotes": (BN_NOTE * 7) if bn else ("[1] note %d" % a if a % 5 == 0 else "")}
                    for a in range(1, N_AYAT + 1)]
            return _R(200, {"result": rows})
        return super().get(url, params=params, timeout=timeout, headers=headers)


def _old_pron_body(surah):
    """The pron view's answer as built before this change (reference)."""
    from core.views_quranpron import LEGEND_BN, NOTE_BN
    st = RV.status_map(surah)
    out = []
    for a, _, r in QP.surah_items(surah):
        review = st.get(a, {}).get("status", "under_review")
        it = {"ayah": a, "bn": r["bn"], "review": review, "spans": r["spans"], "rules": r["rules"]}
        if review in ("rejected", "needs_fix"):
            it["note_bn"] = NOTE_BN
        out.append(it)
    body = {"ok": True, "surah": surah, "engine_version": QP.ENGINE_VERSION,
            "label": "under_review", "source": QP.SOURCE_LABEL,
            "method": "rule_based_no_ai", "legend_bn": LEGEND_BN, "items": out}
    if QP.has_bismillah(surah):
        body["bismillah_bn"] = QP.bismillah_bn()
    return body


def _decode(r):
    raw = b"".join(r.streaming_content) if r.streaming else r.content
    if r.get("Content-Encoding") == "gzip":
        raw = gzip.decompress(raw)
    return json.loads(raw.decode("utf-8")), len(r.content)


class QuranApiSpeedTests(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.disk = tempfile.mkdtemp(prefix="qe_disk_")
        self.addCleanup(shutil.rmtree, self.disk, True)
        o = override_settings(QURAN_QE_DISK_DIR=self.disk)
        o.enable()
        self.addCleanup(o.disable)
        self.http = _BigHttp()
        p = mock.patch.object(QB, "_http", lambda: self.http)
        p.start()
        self.addCleanup(p.stop)
        reset = getattr(QB, "reset_process_caches", None)
        if reset:
            reset()
            self.addCleanup(reset)
        self.u = User.objects.create_user(name="Reader", phone="01700990071", password="x")
        self.c = APIClient()
        self.c.force_authenticate(self.u)

    def _get(self, path, gz=True):
        hdr = {"HTTP_ACCEPT_ENCODING": "gzip, deflate"} if gz else {}
        t0 = time.perf_counter()
        with CaptureQueriesContext(connection) as q:
            r = self.c.get(path, **hdr)
        ms = (time.perf_counter() - t0) * 1000
        self.assertEqual(r.status_code, 200, path)
        body, wire = _decode(r)
        return body, ms, wire, len(q), r

    def test_meaning_same_answer_faster_smaller(self):
        path = "/api/v1/quran/meaning/%d" % SURAH
        first, ms1, wire1, _, r1 = self._get(path)
        ref = json.loads(json.dumps(QB.meaning(SURAH)))
        self.assertEqual(first, ref)                       # same content
        plain, ms_plain, wire_plain, _, rp = self._get(path, gz=False)
        self.assertEqual(plain, ref)
        self.assertIsNone(rp.get("Content-Encoding"))      # no gzip unless asked
        runs = [self._get(path) for _ in range(5)]
        for b, *_ in runs:
            self.assertEqual(b, ref)
        warm = sorted(x[1] for x in runs)[2]
        ups = len(self.http.calls)
        # a restarted / other worker: memory gone, the disk copy answers
        cache.clear()
        reset = getattr(QB, "reset_process_caches", None)
        if reset:
            reset()
        again, ms_restart, *_ = self._get(path)
        self.assertEqual(again, ref)
        print("SPEED quran_api meaning/2: first %.0f ms, warm median %.1f ms, "
              "after restart %.0f ms (+%d upstream calls); body %d KB plain, %d KB on the wire"
              % (ms1, warm, ms_restart, len(self.http.calls) - ups,
                 wire_plain / 1024, wire1 / 1024))
        self.assertEqual(r1.get("Content-Encoding"), "gzip")
        self.assertIn("Accept-Encoding", r1.get("Vary", ""))
        self.assertLess(wire1 * 4, wire_plain)             # >= 4x smaller
        self.assertLess(warm, 15)
        self.assertEqual(len(self.http.calls), ups)        # restart: no upstream call

    def test_pron_same_answer_faster_smaller(self):
        path = "/api/v1/quran/pron/%d" % SURAH
        QP.surah_items.cache_clear()
        RV._current_hashes.cache_clear()
        first, ms1, wire1, q1, r1 = self._get(path)
        ref = json.loads(json.dumps(_old_pron_body(SURAH)))
        self.assertEqual(first, ref)
        plain, _, wire_plain, _, rp = self._get(path, gz=False)
        self.assertEqual(plain, ref)
        self.assertIsNone(rp.get("Content-Encoding"))
        runs = [self._get(path) for _ in range(5)]
        for b, *_ in runs:
            self.assertEqual(b, ref)
        warm = sorted(x[1] for x in runs)[2]
        qs = max(x[3] for x in runs)
        print("SPEED quran_api pron/2: first %.0f ms, warm median %.1f ms, %d SQL; "
              "body %d KB plain, %d KB on the wire" % (ms1, warm, qs, wire_plain / 1024, wire1 / 1024))
        self.assertEqual(r1.get("Content-Encoding"), "gzip")
        self.assertEqual(r1.get("Cache-Control"), "private, max-age=3600")
        self.assertLess(wire1 * 4, wire_plain)
        self.assertLess(warm, 15)
        self.assertLessEqual(qs, 1)                         # the review statuses only
        # a restarted / other worker: the engine output comes from the disk copy
        QP.surah_items.cache_clear()
        RV._current_hashes.cache_clear()
        QB.reset_process_caches()
        with mock.patch.object(QP, "transliterate", side_effect=AssertionError("recomputed")):
            again, ms_restart, *_ = self._get(path)
        self.assertEqual(again, ref)
        print("SPEED quran_api pron/2 after restart: %.0f ms (no recompute)" % ms_restart)

    def test_pron_review_change_is_served_at_once(self):
        path = "/api/v1/quran/pron/112?ayah=1"
        self.assertEqual(self._get(path)[0]["items"][0]["review"], "under_review")
        alem = User.objects.create_user(name="Alem", phone="01700990072", password="x")
        RV.record(alem, 112, 1, "reject", "fix it")
        b = self._get(path)[0]
        self.assertEqual(b["items"][0]["review"], "rejected")
        self.assertIn("note_bn", b["items"][0])
        self.assertEqual(b, json.loads(json.dumps(
            {**_old_pron_body(112), "items": [_old_pron_body(112)["items"][0]]})))
