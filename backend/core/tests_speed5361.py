"""speed-53-61 — characterization + SQL ceilings for the endpoints behind
board rows 53 (Nearby: Assisto's own emergency list) and 61 (City Service:
routes and fares).

A speed change must not change ONE byte of what these endpoints return. For
made-up places / a sample network (no real data) on a frozen clock this test
records, per call:

  * the HTTP status and the raw response bytes (the offline city package is
    gzip: its UNZIPPED bytes, since gzip stamps the time it ran);
  * the SQL count of the call (ceiling: QUERIES below; QUERIES_BEFORE = the
    unchanged code, kept for the record).

Goldens: core/test_goldens/speed5361/snapshots.json. With the file absent
(or SPEED5361_WRITE=1) every snapshot is printed to the log as
`SPEED5361-GOLDEN <name> <i>/<n> <chunk>` (base64 of zlib JSON) — recorded
ONLY on the unchanged code (CI run of the characterization commit).
"""
import base64
import gzip
import json
import os
import random
import time
import zlib
from datetime import datetime, timedelta, timezone as dt_tz
from pathlib import Path
from unittest import mock

from django.core.cache import cache
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from rest_framework.test import APIClient

from core import city_service as CS
from core.models import NearbyDataset, NearbyPlace, User
from core.tests_city import blob as city_blob

V = "/api/v1"
GOLDEN = Path(__file__).resolve().parent / "test_goldens" / "speed5361" / "snapshots.json"
WRITE = os.environ.get("SPEED5361_WRITE") == "1" or not GOLDEN.exists()
T0 = datetime(2026, 12, 24, 4, 30, 0, tzinfo=dt_tz.utc)   # 10:30 in Dhaka
FARMGATE = (23.7577, 90.3897)
MOTIJHEEL = (23.7330, 90.4177)

# SQL per call on the UNCHANGED code (characterization run: checks 51562459238,
# branch ci/speed-53-61-base = origin/main df3a6ccc8 + perf flows + this test)
QUERIES_BEFORE = {
    "row53_nearby": {"area_bad": 0, "area_edge": 5, "area_full": 5, "area_full_en": 5, "area_none": 3, "area_stale": 5, "area_unchanged": 4, "area_warmup": 5, "sponsored_food": 1},
    "row61_city": {"consent": 5, "metro": 1, "metro_en": 1, "package": 2, "package_unchanged": 1, "plan": 3, "plan_again": 2, "plan_back": 2, "plan_en": 2, "plan_night": 2, "plan_no_data": 0, "reports": 1, "stations": 1, "trips_mine": 1, "where": 1, "where_en": 1, "where_out": 0},
}
# ceilings after speed-53-61 (a ceiling is never raised — a speed fix only
# ever lowers it): Nearby = the owner's switches in one read + no separate
# DISTINCT on a first download; City = opening City Service no longer
# INSERTs a consent row just to say "off"
QUERIES = {
    "row53_nearby": {"area_bad": 0, "area_edge": 3, "area_full": 3, "area_full_en": 3, "area_none": 2, "area_stale": 4, "area_unchanged": 3, "area_warmup": 3, "sponsored_food": 1},
    "row61_city": {"consent": 2, "metro": 1, "metro_en": 1, "package": 2, "package_unchanged": 1, "plan": 3, "plan_again": 2, "plan_back": 2, "plan_en": 2, "plan_night": 2, "plan_no_data": 0, "reports": 1, "stations": 1, "trips_mine": 1, "where": 1, "where_en": 1, "where_out": 0},
}


class _Clock:
    def __init__(self, t):
        self.t = t

    def __call__(self):
        return self.t


class Speed5361Tests(TestCase):
    maxDiff = None

    def setUp(self):
        cache.clear()
        CS._NET.clear()
        CS._PKG.clear()
        CS._DIR.clear()
        self.clock = _Clock(T0)
        p = mock.patch("django.utils.timezone.now", side_effect=lambda: self.clock())
        p.start()
        self.addCleanup(p.stop)
        self.out = {}
        self.sql = {}
        self.ms = {}

    # ------------------------------------------------------------ helpers
    def user(self, name, phone):
        u = User.objects.create_user(name=name, phone=phone, password="pw12345!")
        User.objects.filter(pk=u.pk).update(date_joined=T0 - timedelta(days=100))
        return User.objects.get(pk=u.pk)

    def api(self, u, lang="bn"):
        c = APIClient()
        if u is not None:
            c.force_authenticate(u)
        c.credentials(HTTP_ACCEPT_LANGUAGE=lang)
        return c

    def call(self, key, client, path, unzip=False):
        t0 = time.perf_counter()
        with CaptureQueriesContext(connection) as ctx:
            r = client.get(path)
        self.ms[key] = round((time.perf_counter() - t0) * 1000, 1)
        raw = r.content
        if unzip and r.get("Content-Encoding") == "gzip":
            raw = gzip.decompress(raw)
        self.out[key] = {"status": r.status_code, "body": raw.decode("utf-8", "replace")}
        self.sql[key] = [q["sql"][:300] for q in ctx.captured_queries]
        return r

    def bench(self, name, key, client, path, n=7):
        """Median server time of a steady-state GET (log only)."""
        xs = []
        for _ in range(n):
            t0 = time.perf_counter()
            r = client.get(path)
            xs.append((time.perf_counter() - t0) * 1000)
            self.assertLess(r.status_code, 500)
        xs.sort()
        print("SPEED5361-BENCH %s %s %.1f" % (name, key, xs[n // 2]))

    def finish(self, name):
        counts = {k: len(v) for k, v in self.sql.items()}
        print("\nSPEED5361-QUERIES %s %s" % (name, json.dumps(counts, sort_keys=True)))
        print("SPEED5361-MS %s %s" % (name, json.dumps(self.ms, sort_keys=True)))
        for k, qs in sorted(self.sql.items()):
            for i, q in enumerate(qs):
                print("SPEED5361-SQL %s %s %02d %s" % (name, k, i, q.replace("\n", " ")))
        snap = {"calls": self.out}
        if WRITE:
            raw = base64.b64encode(zlib.compress(json.dumps(
                snap, sort_keys=True, ensure_ascii=False).encode("utf-8"), 9)).decode()
            parts = [raw[i:i + 3000] for i in range(0, len(raw), 3000)]
            for i, p in enumerate(parts):
                print("SPEED5361-GOLDEN %s %d/%d %s" % (name, i + 1, len(parts), p))
            return
        gold = json.loads(GOLDEN.read_text(encoding="utf-8"))[name]
        self.assertEqual(sorted(snap["calls"]), sorted(gold["calls"]), name)
        for k in snap["calls"]:
            self.assertEqual(snap["calls"][k], gold["calls"][k], "%s %s" % (name, k))
        for k, ceiling in (QUERIES.get(name) or {}).items():
            self.assertLessEqual(counts[k], ceiling, "%s %s SQL %d > %d\n%s" % (
                name, k, counts[k], ceiling, "\n".join(self.sql[k])))

    # ------------------------------------------------------ row 53: Nearby
    def _places(self):
        """Made-up places around Dhaka: every category, names / no names,
        owner overrides (name, number, moved), hidden, a business listing,
        a place of a country that is not rolled out, one far outside."""
        rng = random.Random(53)
        cats = ("hospital", "clinic", "pharmacy", "police", "fire", "ambulance")
        rows = []
        for i in range(240):
            lat = FARMGATE[0] + rng.uniform(-0.2, 0.2) if i % 5 else rng.uniform(22.0, 24.99)
            lon = FARMGATE[1] + rng.uniform(-0.2, 0.2) if i % 5 else rng.uniform(89.0, 91.99)
            rows.append(NearbyPlace(
                country="BD", category=cats[i % 6], source="osm", src_id="t53-%d" % i,
                name=("নমুনা %d" % i) if i % 3 else "", name_en=("Sample %s %d" % (cats[i % 6], i)) if i % 4 else "",
                lat=round(lat, 6), lon=round(lon, 6), phone=("0171100%04d" % i) if i % 7 == 0 else "",
                refreshed_at=T0 - timedelta(days=i % 30)))
        NearbyPlace.objects.bulk_create(rows)
        ps = list(NearbyPlace.objects.filter(src_id__startswith="t53-").order_by("id"))
        a, b, c, d = ps[1], ps[2], ps[3], ps[4]
        a.o_phone, a.edited_at = "01811000001", T0           # owner checked the number
        a.save()
        b.o_name_en, b.o_name, b.edited_at = "Owner Named Clinic", "মালিকের ক্লিনিক", T0
        b.save()
        c.o_lat, c.o_lon, c.edited_at = FARMGATE[0] + 0.001, FARMGATE[1] + 0.001, T0   # moved
        c.save()
        d.hidden = True                                       # hidden by the owner
        d.save()
        NearbyPlace.objects.create(country="BD", category="pharmacy", source="biz", src_id="biz-1",
                                   name_en="A Shop (biz)", lat=FARMGATE[0], lon=FARMGATE[1])
        NearbyPlace.objects.create(country="IN", category="hospital", source="osm", src_id="in-1",
                                   name_en="Across The Border", lat=23.2, lon=89.1)
        NearbyPlace.objects.create(country="BD", category="hospital", source="osm", src_id="far-1",
                                   name_en="Far Away", lat=26.0, lon=88.5)
        NearbyDataset.objects.update_or_create(key="BD", defaults={"version": 3})

    def test_row53_nearby(self):
        self._places()
        u = self.user("Nearby Rahim", "01753610001")
        bn, en = self.api(u), self.api(u, "en")
        q = "lat=%s&lon=%s" % FARMGATE
        self.call("area_warmup", bn, V + "/nearby/area?" + q)
        r = self.call("area_full", bn, V + "/nearby/area?" + q)
        tok = (r.json() or {}).get("version") or ""
        self.call("area_full_en", en, V + "/nearby/area?" + q + "&v=")
        self.call("area_unchanged", bn, V + "/nearby/area?" + q + "&v=" + tok)
        self.call("area_stale", bn, V + "/nearby/area?" + q + "&v=BD:1")
        self.call("area_edge", bn, V + "/nearby/area?lat=22.01&lon=89.02")
        self.call("area_none", bn, V + "/nearby/area?lat=40.0&lon=-100.0")
        self.call("area_bad", bn, V + "/nearby/area?lat=x&lon=90")
        self.call("sponsored_food", bn, V + "/nearby/sponsored?" + q + "&cat=food")
        self.bench("row53_nearby", "area_full", bn, V + "/nearby/area?" + q)
        self.bench("row53_nearby", "area_unchanged", bn, V + "/nearby/area?" + q + "&v=" + tok)
        self.finish("row53_nearby")

    # ------------------------------------------------------ row 61: City Service
    def test_row61_city(self):
        CS.import_city("dhaka", city_blob(), b"", {"top50": {"pass": 1, "total": 1}})
        u = self.user("City Karim", "01753610002")
        bn, en = self.api(u), self.api(u, "en")
        CS.live_report(u, "jam", FARMGATE[0] + 0.002, FARMGATE[1])
        here = "lat=%s&lon=%s" % FARMGATE
        trip = "from=%s,%s&to=%s,%s" % (FARMGATE + MOTIJHEEL)
        back = "from=%s,%s&to=%s,%s" % (MOTIJHEEL + FARMGATE)
        self.call("where", bn, V + "/city/where?" + here)
        self.call("where_en", en, V + "/city/where?" + here)
        self.call("where_out", bn, V + "/city/where?lat=40.0&lon=-100.0")
        self.call("plan", bn, V + "/city/plan?" + trip)
        self.call("plan_en", en, V + "/city/plan?" + trip)
        self.call("plan_again", bn, V + "/city/plan?" + trip)
        self.call("plan_back", bn, V + "/city/plan?" + back)
        self.call("plan_night", bn, V + "/city/plan?" + trip + "&at=22:30")
        self.call("plan_no_data", bn, V + "/city/plan?from=40,-100&to=40.1,-100.1")
        r = self.call("package", bn, V + "/city/package?city=dhaka", unzip=True)
        tok = r.get("X-City-Data-Version") or ""
        self.call("package_unchanged", bn, V + "/city/package?city=dhaka&v=" + tok)
        self.call("metro", bn, V + "/city/metro?city=dhaka")
        self.call("metro_en", en, V + "/city/metro?city=dhaka")
        self.call("stations", bn, V + "/city/stations?city=dhaka")
        self.call("reports", bn, V + "/city/reports?" + here + "&km=5")
        self.call("consent", bn, V + "/city/trips/consent")
        self.call("trips_mine", bn, V + "/city/trips/mine")
        self.bench("row61_city", "plan", bn, V + "/city/plan?" + trip)
        self.bench("row61_city", "where", bn, V + "/city/where?" + here)
        self.finish("row61_city")
