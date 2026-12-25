"""city-blood-best (owner inbox 004 B, board rows 61 + 53): City Service bench
proof — routes and fares against the PUBLISHED charts already in use.

  * BRTA / Dhaka RTC bus fare chart (deploy/transit/seed/dhaka_brta_chart.json,
    112 government routes, official km per stop): for EVERY stop pair of
    EVERY route the fare equals the gazette rate written out here by hand
    (22 Sep 2026: Tk 2.53/km gas .. Tk 2.70/km diesel, minimum Tk 10),
    never falls when the trip gets longer, and the router's own fast fare
    (used to rank "Cheapest") equals the fare the user is shown.
  * A real chart route (A-127) laid out in a test network: every bus leg the
    router returns is charged by the OFFICIAL km between its two stops.
  * DTCA / DMTCL metro chart: the published station pairs, both directions,
    through the router; every other pair follows Tk 5/km, min 20, max 100,
    rounded to Tk 10; card 10 % off.
  * BRTA CNG meter (Dhaka): first 2 km Tk 40, then Tk 12/km, waiting Tk 2/min.
Prints `BENCH city_fares ...` lines for owner_actions/CITY_BENCH_24DEC_BN.md.
Pure Python + the sample network (no network calls, no live data)."""
import json
import os

from django.test import SimpleTestCase

from core.citytransit import engine as E
from core.citytransit import fares as F
from core.tests_city import make_net

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CHART = os.path.join(ROOT, "deploy", "transit", "seed", "dhaka_brta_chart.json")
METRO_SEED = os.path.join(ROOT, "deploy", "transit", "seed", "dhaka_metro.json")

# the published numbers, typed in from the sources (NOT read from fares.py)
GAZETTE_BUS = {"low_per_km": 2.53, "high_per_km": 2.70, "min": 10}
DTCA_METRO_PAIRS = {("AGA", "UTN"): 60, ("MOT", "UTN"): 100, ("FAR", "UTN"): 70,
                    ("AGA", "FAR"): 20, ("FAR", "MOT"): 40}
CNG_METER = {"first_km": 2.0, "first_tk": 40, "per_km": 12, "wait_per_min": 2}


def gazette_bus(km):
    lo = max(GAZETTE_BUS["min"], int(round(km * GAZETTE_BUS["low_per_km"])))
    hi = max(GAZETTE_BUS["min"], int(round(km * GAZETTE_BUS["high_per_km"])))
    return lo, max(lo, hi)


def load_chart():
    with open(CHART, encoding="utf-8") as f:
        return json.load(f)


class BrtaChartFareTests(SimpleTestCase):
    def test_every_stop_pair_of_every_route_matches_the_gazette(self):
        chart = load_chart()
        nw = E.Network(make_net())
        pairs = 0
        for r in chart["routes"]:
            km = [s[2] for s in r["stops"]]
            self.assertEqual(km[0], 0.0, r["code"])
            self.assertEqual(km, sorted(km), r["code"])          # official km only grows
            for i in range(len(km)):
                prev = (0, 0)
                for j in range(i + 1, len(km)):
                    d = km[j] - km[i]
                    f = F.leg_fare("bus", d)
                    want = gazette_bus(d)
                    self.assertEqual((f["low"], f["high"]), want, (r["code"], i, j, d))
                    self.assertEqual(f["label"], "official")
                    self.assertTrue(f["checked"] and f["source_url"])
                    # the router ranks "Cheapest" with exactly the money shown
                    self.assertEqual(nw._lohi("bus", d, "", ""), want, (r["code"], i, j))
                    # a longer ride on the same bus never costs less
                    self.assertGreaterEqual((f["low"], f["high"]), prev, (r["code"], i, j))
                    prev = (f["low"], f["high"])
                    pairs += 1
        print("BENCH city_fares bus: %d BRTA chart routes, %d stop pairs = gazette "
              "(Tk 2.53-2.70/km, min Tk 10); router rank fare = shown fare"
              % (len(chart["routes"]), pairs))
        self.assertGreater(len(chart["routes"]), 100)
        self.assertGreater(pairs, 5000)

    def test_router_charges_official_km_on_a_real_chart_route(self):
        route = [r for r in load_chart()["routes"] if r["code"] == "A-127"][0]
        stops, ids = [], []
        lat0, lon0 = 23.70, 90.40
        for k, (name, name_bn, km) in enumerate(route["stops"]):
            sid = "a127-%d" % k
            ids.append(sid)
            # laid out due north: 1 km of official distance ~ 1 km on the ground
            stops.append([sid, name, name_bn, round(lat0 + km / 111.2, 6), lon0, "bus", "v", ""])
        km = [s[2] for s in route["stops"]]
        n = len(stops)
        net = make_net()
        net["stops"]["rows"] = stops
        net["gates"] = []
        net["routes"] = [
            {"id": "a127-a", "mode": "bus", "name": "BRTA A-127", "name_bn": "", "ref": "A-127",
             "op": "", "st": "v", "src": [{"s": "brta"}], "stops": list(range(n)), "km": km},
            {"id": "a127-b", "mode": "bus", "name": "BRTA A-127", "name_bn": "", "ref": "A-127",
             "op": "", "st": "v", "src": [{"s": "brta"}], "stops": list(range(n - 1, -1, -1)),
             "km": [round(km[-1] - x, 3) for x in reversed(km)]},
        ]
        nw = E.Network(net)
        official = {sid: km[k] for k, sid in enumerate(ids)}
        legs_checked = 0
        for a, b in ((0, n - 1), (n - 1, 0), (1, n - 2), (2, 6)):
            sa, sb = stops[a], stops[b]
            ans = nw.plan(sa[3], sa[4], sb[3], sb[4], minute=11 * 60)
            self.assertTrue(ans["ok"], (a, b))
            for o in ans["options"].values():
                for lg in o["legs"]:
                    if lg["mode"] != "bus":
                        continue
                    d = abs(official[lg["alight"]["id"]] - official[lg["board"]["id"]])
                    self.assertAlmostEqual(lg["km"], round(d, 1), places=6)
                    self.assertEqual((lg["fare"]["low"], lg["fare"]["high"]), gazette_bus(d))
                    self.assertEqual(lg["ref"], "A-127")
                    legs_checked += 1
        print("BENCH city_fares route: BRTA A-127 (%d stops, %.1f km) — %d bus legs charged by "
              "official km" % (n, km[-1], legs_checked))
        self.assertGreater(legs_checked, 4)


class MetroChartFareTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.net = make_net()
        cls.nw = E.Network(cls.net)

    def test_published_pairs_both_directions_and_card(self):
        for (a, b), tk in DTCA_METRO_PAIRS.items():
            for x, y in ((a, b), (b, a)):
                f = F.metro(3.0, x, y)                    # km ignored for a charted pair
                self.assertEqual((f["low"], f["high"], f["basis"]), (tk, tk, "chart"), (x, y))
                self.assertEqual(f["card"], int(tk * 0.9), (x, y))
                self.assertEqual(self.nw._lohi("metro", 3.0, x, y), (tk, tk))

    def test_router_metro_legs_use_the_chart(self):
        rows = self.net["stops"]["rows"]
        st = {r[7]: r for r in rows if r[5] == "metro"}
        line = self.net["routes"][0]
        km = {rows[i][7]: line["km"][k] for k, i in enumerate(line["stops"])}
        checked = 0
        codes = sorted(st)
        for x in codes:
            for y in codes:
                if x == y:
                    continue
                ans = self.nw.plan(st[x][3], st[x][4], st[y][3], st[y][4], minute=11 * 60,
                                   modes=("metro",))
                legs = [lg for o in ans["options"].values() for lg in o["legs"] if lg["mode"] == "metro"]
                self.assertTrue(legs, (x, y))
                for lg in legs:
                    a, b = lg["board"]["id"][-3:], lg["alight"]["id"][-3:]
                    key = tuple(sorted((a, b)))
                    want = DTCA_METRO_PAIRS.get(key)
                    if want is None:
                        want = max(20, min(100, int(round(abs(km[a] - km[b]) * 5.0 / 10) * 10)))
                    self.assertEqual(lg["fare"]["low"], want, (x, y, a, b))
                    self.assertEqual(lg["fare"]["label"], "official")
                    checked += 1
        print("BENCH city_fares metro: %d station pairs routed, %d metro legs = DTCA chart / rule"
              % (len(codes) * (len(codes) - 1), checked))

    def test_every_line6_pair_is_a_legal_fare(self):
        with open(METRO_SEED, encoding="utf-8") as f:
            stations = [s[0] for s in json.load(f)["stations"]]
        self.assertEqual(len(stations), 16)              # Uttara North .. Motijheel
        for i, a in enumerate(stations):
            for j, b in enumerate(stations):
                if i == j:
                    continue
                km = abs(i - j) * 20.1 / 15                # even spacing on the 20.1 km line
                f = F.metro(km, a, b)
                self.assertTrue(20 <= f["low"] <= 100 and f["low"] % 10 == 0, (a, b, f["low"]))
                self.assertEqual(f["low"], F.metro(km, b, a)["low"])      # same both ways
        prev = 0
        for k in range(1, 41):
            tk = F.metro(k * 0.5, "X", "Y")["low"]
            self.assertGreaterEqual(tk, prev)
            prev = tk


class CngMeterTests(SimpleTestCase):
    def test_published_meter_rate(self):
        def meter(km, wait=0):
            return int(round(CNG_METER["first_tk"] + max(0.0, km - CNG_METER["first_km"]) * CNG_METER["per_km"]
                             + wait * CNG_METER["wait_per_min"]))
        for km, wait in ((0.5, 0), (2.0, 0), (2.5, 0), (3.0, 0), (5.0, 10), (10.0, 0), (18.0, 25)):
            self.assertEqual(F.cng_meter(km, wait), meter(km, wait), (km, wait))
        self.assertEqual((F.cng_meter(2.0), F.cng_meter(10.0)), (40, 136))
        f = F.cng(8.0, minutes=36)
        self.assertEqual((f["low"], f["high"]), (meter(8.0), meter(8.0, 12)))
        self.assertTrue(f["overcharge_note"])


class RouterFareConsistencyTests(SimpleTestCase):
    def test_rank_fare_equals_shown_fare_for_every_mode(self):
        nw = E.Network(make_net())
        n = 0
        for mode in ("bus", "metro", "leguna", "cng", "rickshaw", "water"):
            for tenth in range(1, 401, 3):
                km = tenth / 10.0
                f = F.leg_fare(mode, km, 0, "X", "Y", nw.rates)
                self.assertEqual(nw._lohi(mode, km, "X", "Y"), (f["low"], f["high"]), (mode, km))
                self.assertLessEqual(f["low"], f["high"])
                n += 1
        print("BENCH city_fares consistency: %d mode/km cases, router rank fare = shown fare" % n)


# ------------------------------------------------------------------ offline pack size
def _load_manifest_tool():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "cb_manifest", os.path.join(ROOT, "deploy", "maptiles", "manifest.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class OfflinePackSizeTests(SimpleTestCase):
    """The Dhaka offline map: the size shown before download counts EVERY
    file the phone fetches (tiles + Bangla fonts + sprites), and the build
    flags a pack over the 60 MB budget."""

    def _tree(self, tmp, tiles, font_kb, sprite_kb):
        dist, assets = os.path.join(tmp, "dist"), os.path.join(tmp, "assets")
        os.makedirs(os.path.join(assets, "fonts", "Noto Sans Bengali Regular v1"))
        os.makedirs(os.path.join(assets, "fonts", "Noto Sans Regular"))
        os.makedirs(os.path.join(assets, "sprites", "v1"))
        os.makedirs(dist)
        for name, n in tiles.items():
            with open(os.path.join(dist, name), "wb") as f:
                f.truncate(n)
        for rng in ("57344-57599.pbf", "57600-57855.pbf"):
            with open(os.path.join(assets, "fonts", "Noto Sans Bengali Regular v1", rng), "wb") as f:
                f.truncate(font_kb * 1024)
        for rng in ("0-255.pbf", "1024-1279.pbf"):     # only 0-255 belongs to the pack
            with open(os.path.join(assets, "fonts", "Noto Sans Regular", rng), "wb") as f:
                f.truncate(font_kb * 1024)
        for t in ("light", "night"):
            for r in ("", "@2x"):
                for e in ("json", "png"):
                    with open(os.path.join(assets, "sprites", "v1", t + r + "." + e), "wb") as f:
                        f.truncate(sprite_kb * 1024)
        src = os.path.join(tmp, "sources.json")
        with open(src, "w") as f:
            json.dump({"osm": {}}, f)
        return dist, assets, src

    def test_total_counts_tiles_fonts_and_sprites(self):
        import tempfile
        M = _load_manifest_tool()
        with tempfile.TemporaryDirectory() as tmp:
            tiles = {"dhaka_base.pmtiles": 3000, "dhaka_buildings.pmtiles": 2000, "bd_base.pmtiles": 9000}
            dist, assets, src = self._tree(tmp, tiles, font_kb=2, sprite_kb=1)
            M.main(dist, assets, "20261224.1", src)
            with open(os.path.join(assets, "offline", "manifest.json")) as f:
                off = json.load(f)
        self.assertEqual(off["tiles_bytes"], 5000)                       # Dhaka files only
        self.assertEqual(off["assets_bytes"], 3 * 2 * 1024 + 8 * 1024)   # 3 font files + 8 sprites
        self.assertEqual(off["total_bytes"], off["tiles_bytes"] + off["assets_bytes"])
        self.assertTrue(off["budget_ok"])
        self.assertEqual(off["budget_bytes"], 60 * 1024 * 1024)
        # what the app already reads stays the same
        self.assertEqual([f["name"] for f in off["files"]], ["dhaka_base.pmtiles", "dhaka_buildings.pmtiles"])

    def test_over_budget_is_flagged(self):
        M = _load_manifest_tool()
        off = M.pack_sizes({"files": [{"bytes": 50 * 1048576}, {"bytes": 11 * 1048576}]}, "/nonexistent")
        self.assertFalse(off["budget_ok"])
        off = M.pack_sizes({"files": [{"bytes": 20 * 1048576}, {"bytes": 15 * 1048576}]}, "/nonexistent")
        self.assertTrue(off["budget_ok"])
        self.assertEqual(off["total_bytes"], 35 * 1048576)
