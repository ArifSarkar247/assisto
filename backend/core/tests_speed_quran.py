"""speed (REMAINING_WORK P2 #11, board row 31): the Quran reader's first open
of a surah waits for /quran/meaning/<surah>. On a cache miss that is two
QuranEnc books x (version + surah) round trips; they now run two at a time
(bn and en together), so the wait is two round trips, not four.

Run: manage.py test core.tests_speed_quran --settings=assisto_backend.settings_test
(prints a `SPEED quran_meaning ...` line)."""
import threading
import time
from unittest import mock

from django.core.cache import cache
from django.test import SimpleTestCase

from core import quran_bilingual as QB
from core.tests_quranview import FakeHttp

RTT = 0.25   # seconds per QuranEnc request (a slow upstream)


class _SlowHttp(FakeHttp):
    def __init__(self):
        super().__init__()
        self.lock = threading.Lock()
        self.live = 0
        self.max_live = 0

    def get(self, url, params=None, timeout=None, headers=None):
        with self.lock:
            self.live += 1
            self.max_live = max(self.max_live, self.live)
        try:
            time.sleep(RTT)
            return super().get(url, params=params, timeout=timeout, headers=headers)
        finally:
            with self.lock:
                self.live -= 1


class MeaningSpeedTests(SimpleTestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.http = _SlowHttp()
        p = mock.patch.object(QB, "_http", lambda: self.http)
        p.start()
        self.addCleanup(p.stop)

    def test_cold_meaning_fetches_both_books_together(self):
        t0 = time.perf_counter()
        m = QB.meaning(1)
        cold = time.perf_counter() - t0
        t0 = time.perf_counter()
        QB.meaning(1)
        warm = time.perf_counter() - t0
        n = len(self.http.calls)
        print("SPEED quran_meaning surah 1: cold %.0f ms (%d upstream calls of %.0f ms, "
              "max %d at once), warm %.1f ms" % (cold * 1000, n, RTT * 1000,
                                                 self.http.max_live, warm * 1000))
        # the same verbatim answer as before
        self.assertEqual(m["bn"]["items"][0]["text"], "bengali_zakaria 1:1")
        self.assertEqual(m["en"]["items"][0]["text"], "english_saheeh 1:1")
        self.assertEqual(n, 4)                       # 2 books x (version + surah)
        self.assertEqual(self.http.max_live, 2)      # bn and en in parallel
        self.assertLess(cold, 3.4 * RTT)             # was 4 round trips in a row
        self.assertLess(warm, 0.1)                   # cached: no upstream call
        self.assertEqual(len(self.http.calls), 4)

    def test_an_upstream_failure_still_raises_the_same_error(self):
        self.http.get = mock.Mock(side_effect=OSError("down"))
        with self.assertRaises(QB.SourceError) as e:
            QB.meaning(2)
        self.assertEqual(str(e.exception), "quranenc_unreachable")
