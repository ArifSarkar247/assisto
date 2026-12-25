"""speed-slow3 — characterization + ceilings for the slow pages of brief H2:
board row 51 (Owner Admin `/owner/train-schedule`, 4.4 s in CI) and the train
endpoints that share its data (row 41 search), plus row 31 (Quran verse page:
GET /quran/pron + /quran/meaning, see tests_speed_quran_prepare).

A speed change must not change ONE byte of what these pages return. For the
committed official train data this test records, per call:

  * the HTTP status and the sha256 + length of the response bytes (the owner
    page with its per-session CSRF values blanked);
  * the SQL count of the call;
  * how many times the request parsed a train data file from disk
    (`train_source._read`) — the cost behind the 4.4 s first open: a fresh
    worker parsed br_trains.json (0.47 MB) once PER TRAIN (322 times);
  * the server ms (in-process; log only).

"cold" = a fresh worker: every per-process cache of the train modules is
cleared first. Goldens: core/test_goldens/speed_slow3/snapshots.json. With the
file absent (or SPEEDSLOW3_WRITE=1) the snapshot is printed to the log as
`SPEEDSLOW3-GOLDEN <name> <json>` — recorded ONLY on the unchanged code (CI run
of the characterization commit, branch ci/speed-slow3-base).
"""
import hashlib
import json
import os
import re
import time
from pathlib import Path
from unittest import mock

from django.core.cache import cache
from django.db import connection
from django.test.utils import CaptureQueriesContext
from rest_framework.test import APIClient

from core import feature_flags as FF
from core.models import FeatureFlag, User
from web.tests_o2_owner_admin import OwnerBase

V = "/api/v1"
GOLDEN = Path(__file__).resolve().parent / "test_goldens" / "speed_slow3" / "snapshots.json"
WRITE = os.environ.get("SPEEDSLOW3_WRITE") == "1" or not GOLDEN.exists()

# characterization run on the UNCHANGED code (checks 51617097738, branch
# ci/speed-slow3-base = origin/main 6ba688744 + this test): SQL / file parses
# / in-process ms of the cold call
BEFORE = {
    "row51_train_schedule": {"page_bn_cold": (9, 319, 2618.0), "page_bn_warm": (2, 0, 28.1),
                             "page_en_warm": (3, 0, 27.7)},
    "row41_train_search": {"search_701_cold": (2, 319, 2179.2), "search_all": (0, 0, 11.5),
                           "search_bn_digits": (0, 0, 10.7), "search_dhaka": (0, 0, 13.6)},
}
# ceilings after speed-slow3: {name: {call: (max SQL, max file parses)}}.
# A fresh worker reads each train data file once (stations, segments, trains,
# the trains' source blocks, the two metadata reads) instead of br_trains.json
# once PER TRAIN. A ceiling is never raised.
CEILINGS = {
    "row51_train_schedule": {"page_bn_cold": (9, 6), "page_bn_warm": (2, 0), "page_en_warm": (3, 0)},
    "row41_train_search": {"search_701_cold": (2, 6), "search_all": (0, 0),
                           "search_bn_digits": (0, 0), "search_dhaka": (0, 0)},
}

_CSRF = re.compile(r'(name="(?:csrfmiddlewaretoken|_ot)" value=")[^"]*(")')
_NONCE = re.compile(r'(nonce=")[^"]*(")')


def _norm(body):
    body = _CSRF.sub(r"\1-\2", body)
    return _NONCE.sub(r"\1-\2", body)


def cold_train_caches():
    """Forget every per-process cache of the train modules (a fresh worker)."""
    from core import train_service, train_source
    from core.logic import train_geo
    mods = [train_source, train_geo, train_service]
    try:
        from core.logic import train_names
        mods.append(train_names)
    except ImportError:
        pass
    for m in mods:
        for v in list(vars(m).values()):
            if callable(getattr(v, "cache_clear", None)):
                v.cache_clear()
    cache.clear()


class SpeedSlow3TrainTests(OwnerBase):
    maxDiff = None

    def setUp(self):
        super().setUp()
        FF.ensure_seeded()
        FeatureFlag.objects.update_or_create(key="train_tracker", defaults={
            "enabled_all": True, "enabled_play": True, "rollout_pct": 100})
        FF.invalidate()
        self.addCleanup(FF.invalidate)
        self.addCleanup(cold_train_caches)
        self.out, self.sql, self.reads, self.ms = {}, {}, {}, {}

    def call(self, key, get):
        from core import train_source as TSRC
        real = TSRC._read
        n = {"reads": 0}

        def counted(name):
            n["reads"] += 1
            return real(name)

        t0 = time.perf_counter()
        with mock.patch.object(TSRC, "_read", side_effect=counted), \
                CaptureQueriesContext(connection) as ctx:
            r = get()
        self.ms[key] = round((time.perf_counter() - t0) * 1000, 1)
        body = _norm(r.content.decode("utf-8", "replace"))
        self.out[key] = {"status": r.status_code, "len": len(body),
                         "sha": hashlib.sha256(body.encode("utf-8")).hexdigest()}
        self.sql[key] = len(ctx.captured_queries)
        self.reads[key] = n["reads"]
        return r, body

    def finish(self, name):
        print("\nSPEEDSLOW3-QUERIES %s %s" % (name, json.dumps(self.sql, sort_keys=True)))
        print("SPEEDSLOW3-READS %s %s" % (name, json.dumps(self.reads, sort_keys=True)))
        print("SPEEDSLOW3-MS %s %s" % (name, json.dumps(self.ms, sort_keys=True)))
        if WRITE:
            print("SPEEDSLOW3-GOLDEN %s %s" % (name, json.dumps(self.out, sort_keys=True)))
            return
        gold = json.loads(GOLDEN.read_text(encoding="utf-8"))[name]
        # on a mismatch print the full new values, so a by-design page change
        # (e.g. a new Owner Admin menu link) can be re-recorded from the CI log
        self.assertEqual(self.out, gold, "%s got=%s" % (name, json.dumps(self.out, sort_keys=True)))
        for k, (max_sql, max_reads) in (CEILINGS.get(name) or {}).items():
            self.assertLessEqual(self.sql[k], max_sql, "%s %s SQL" % (name, k))
            self.assertLessEqual(self.reads[k], max_reads, "%s %s file parses" % (name, k))

    # ------------------------------------------------ row 51: Owner Admin
    def test_row51_train_schedule(self):
        self.ready()
        cold_train_caches()
        r, body = self.call("page_bn_cold", lambda: self.c.get("/owner/train-schedule?lang=bn"))
        self.assertEqual(r.status_code, 200)
        self.assertIn('value="701"', body)
        r, _ = self.call("page_bn_warm", lambda: self.c.get("/owner/train-schedule?lang=bn"))
        self.assertEqual(r.status_code, 200)
        r, _ = self.call("page_en_warm", lambda: self.c.get("/owner/train-schedule?lang=en"))
        self.assertEqual(r.status_code, 200)
        self.finish("row51_train_schedule")

    # ------------------------------------------------ row 41: the same data in the app
    def test_row41_train_search(self):
        u = User.objects.create_user(name="Rider", phone="01719990041", password="pw12345!")
        c = APIClient()
        c.force_authenticate(u)
        c.credentials(HTTP_ACCEPT_LANGUAGE="bn")
        cold_train_caches()
        r, _ = self.call("search_701_cold", lambda: c.get(V + "/train/search?q=701"))
        self.assertEqual(r.status_code, 200)
        self.call("search_dhaka", lambda: c.get(V + "/train/search?q=Dhaka"))
        self.call("search_bn_digits", lambda: c.get(V + "/train/search?q=%E0%A7%AD%E0%A7%AD%E0%A7%A7"))
        self.call("search_all", lambda: c.get(V + "/train/search?q="))
        self.finish("row41_train_search")
