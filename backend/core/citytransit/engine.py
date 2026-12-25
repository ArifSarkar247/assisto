"""citydata (owner 9 Nov 11:25): Assisto's own light transit router.

A frequency-based, multi-criteria RAPTOR over our compact GTFS-derived
network (deploy/transit/build_transit.py makes it in GitHub Actions; the
server only imports the small result). No Google, no OTP, no Java: one
process-wide in-memory Network (a few MB for Dhaka) and a query touches only
routes reachable in <= MAX_ROUNDS vehicle legs.

Model
  * Stops and directional route patterns (ordered stop list + cumulative km).
  * No timetables exist for Dhaka buses/legunas, so every pattern has a
    headway (expected wait = headway / 2) and an average speed + dwell.
  * Labels per stop carry (time, fare_low, fare_high, vehicle_legs, walk_m)
    and a parent pointer; per stop we keep a small Pareto set (time, fare,
    legs) so one search yields Fastest, Cheapest and Fewest changes.
  * Access / egress: walk (<= WALK_MAX m) or rickshaw (RICK_MIN..RICK_MAX m).
    citydata2: a rickshaw leg is offered only beyond a normal walk (RICK_MIN
    = 900 m straight, ~1.2 km on the street), and "Fastest" prefers metro /
    bus + walking whenever that is within max(10 min, 20 %) of the quickest
    (FAST_SLACK) — the rickshaw stays only where it is the real last mile.
  * Women-only routes (BRTC pink buses) are used only when asked ("women").
    Transfers: walking footpaths between stops <= XFER_M apart.
  * Direct ways (CNG, ride share bike / car, rickshaw, walk) are priced from
    fares.py; ride share is only an estimate range — we never call their APIs.
"""
import math
import time as _time

from . import fares as F

WALK_SPEED = 1.2          # m/s (Dhaka footpaths)
DETOUR = 1.3              # straight line -> street distance
WALK_MAX = 1200           # m, access/egress on foot
RICK_MIN, RICK_MAX = 900, 2500
FAST_SLACK = (600, 0.20)  # s, share: "Fastest" may be this much slower to avoid a rickshaw
FARE_S = 12.0             # s per taka when ranking options inside that slack
RICK_KMH, CNG_KMH, CAR_KMH, BIKE_KMH = 9.0, 16.0, 15.0, 20.0
XFER_M = 450
MAX_ROUNDS = 4            # vehicle legs
MAX_LABELS = 4            # per stop
CELL = 0.005              # grid cell (deg) ~ 550 m
MODES = ("metro", "bus", "leguna", "water")
DEFAULTS = {"metro": (8, 38.0, 30), "bus": (10, 12.0, 25), "leguna": (10, 14.0, 20),
            "water": (30, 12.0, 60)}
STATUS = {"v": "verified", "r": "reported"}
# gate fields the API returns (citydata2: + lift, escalator, wheelchair, basis, src)
GATE_KEYS = ("ref", "name", "name_bn", "side", "lat", "lon", "near", "status", "lift",
             "escalator", "wheelchair", "basis", "src")


def hav(a, b, c, d):
    p1, p2 = math.radians(a), math.radians(c)
    dp, dl = p2 - p1, math.radians(d - b)
    x = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 12742000.0 * math.asin(min(1.0, math.sqrt(x)))


def _cell(lat, lon):
    return (int(math.floor(lat / CELL)), int(math.floor(lon / CELL)))


def bearing_side(lat0, lon0, lat1, lon1):
    """'N' | 'E' | 'S' | 'W' of point 1 seen from point 0."""
    dy = lat1 - lat0
    dx = (lon1 - lon0) * math.cos(math.radians(lat0))
    if abs(dy) >= abs(dx):
        return "N" if dy >= 0 else "S"
    return "E" if dx >= 0 else "W"


# citycov: city coverage — the SAME definition the data build has used since
# citydata (a ~1 km cell of the city core counts when its centre is within
# 700 m of a stop that a known route serves). `corridor` is a SECOND, clearly
# separate measure (a stop OR the line of a bus / leguna route between two
# of its stops <= 2.5 km apart passes within 700 m: Dhaka buses also pick up
# between stops); the headline stays the stop measure.
COVER_STEP = (0.009, 0.0098)      # ~1 km
COVER_R = 700
CORRIDOR_SEG_MAX = 2500
CORRIDOR_SAMPLE = 100


def corridor_points(segs):
    """Points every ~100 m along (lat0, lon0, lat1, lon1) segments that are
    <= CORRIDOR_SEG_MAX long (longer straight jumps may not follow a road)."""
    out = []
    for a, b, c, d in segs:
        m = hav(a, b, c, d)
        if m > CORRIDOR_SEG_MAX:
            continue
        n = max(1, int(m // CORRIDOR_SAMPLE))
        for k in range(n + 1):
            f = k / float(n)
            out.append((a + (c - a) * f, b + (d - b) * f))
    return out


def coverage(core, stop_pts, path_pts=(), cells=None):
    """-> {"stops_pct", "corridor_pct", "cells", "hit_stops", "hit_corridor",
    "empty": [(a, b, lat, lon)]}. `cells` (a set of (a, b) indices) limits
    the count to those cells (the built-up measure)."""
    def bucket(pts):
        g = {}
        for la, lo in pts:
            g.setdefault((int(la // 0.01), int(lo // 0.01)), []).append((la, lo))
        return g

    def near(g, la, lo):
        a, b = int(la // 0.01), int(lo // 0.01)
        for x in (a - 1, a, a + 1):
            for y in (b - 1, b, b + 1):
                for p in g.get((x, y), ()):
                    if hav(la, lo, p[0], p[1]) <= COVER_R:
                        return True
        return False

    gs, gp = bucket(stop_pts), bucket(path_pts)
    sl, so = COVER_STEP
    ny = int(round((core[2] - core[0]) / sl))
    nx = int(round((core[3] - core[1]) / so))
    tot = hs = hc = 0
    empty = []
    for a in range(ny):
        for b in range(nx):
            if cells is not None and (a, b) not in cells:
                continue
            la, lo = core[0] + (a + 0.5) * sl, core[1] + (b + 0.5) * so
            tot += 1
            s_ok = near(gs, la, lo)
            c_ok = s_ok or near(gp, la, lo)
            hs += s_ok
            hc += c_ok
            if not s_ok:
                empty.append((a, b, round(la, 4), round(lo, 4)))
    pct = lambda h: round(100.0 * h / max(1, tot), 1)  # noqa: E731
    return {"stops_pct": pct(hs), "corridor_pct": pct(hc), "cells": tot, "hit_stops": hs,
            "hit_corridor": hc, "empty": empty}


INSERT_MAX_DETOUR_M = 400


def stop_origin(sid):
    """Where a stop record comes from when the data has no `src` column:
    OSM nodes ("n123") / mapped metro stations are OpenStreetMap (ODbL)."""
    sid = str(sid or "")
    if sid.startswith("u-"):
        return "users"
    if sid[:1] == "n" and sid[1:].isdigit():
        return "osm"
    return "public"


def insert_stops(r, new_idx, stops, max_detour=INSERT_MAX_DETOUR_M):
    """citycov: put extra stops into a route between the two consecutive
    stops where the detour is smallest; a stop more than `max_detour` metres
    off every segment (or already on the route) is left out. km grows
    proportionally inside the segment, so fares and times stay consistent."""
    seq, km = list(r["stops"]), [float(x) for x in r["km"]]
    for si in new_idx:
        if si in seq or len(seq) < 2:
            continue
        s = stops[si]
        best = None
        for k in range(len(seq) - 1):
            a, b = stops[seq[k]], stops[seq[k + 1]]
            da = hav(a["lat"], a["lon"], s["lat"], s["lon"])
            db = hav(s["lat"], s["lon"], b["lat"], b["lon"])
            det = da + db - hav(a["lat"], a["lon"], b["lat"], b["lon"])
            if best is None or det < best[0]:
                best = (det, k, da / max(1.0, da + db))
        if best is None or best[0] > max_detour:
            continue
        _d, k, frac = best
        seq.insert(k + 1, si)
        km.insert(k + 1, round(km[k] + (km[k + 1] - km[k]) * frac, 3))
    return dict(r, stops=seq, km=km)


def peak_factor(minute):
    """Dhaka road speed factor by minute of day (lower = slower)."""
    h = (minute // 60) % 24
    if 8 <= h < 11 or 17 <= h < 21:
        return 0.75
    if 22 <= h or h < 6:
        return 1.35
    return 1.0


class Network:
    def __init__(self, net, overrides=None):
        ov = overrides or {}
        self.meta = {k: net.get(k) for k in ("city", "version", "built", "osm_timestamp",
                                             "attribution", "sources", "bbox", "counts")}
        self.rates = F.rates(ov.get("rates"))
        cols = net["stops"]["cols"]
        ix = {c: i for i, c in enumerate(cols)}
        hidden_s = set(ov.get("hide_stops") or ())
        stop_edit = ov.get("stops") or {}
        self.stops = []
        for row in net["stops"]["rows"]:
            s = {"id": row[ix["id"]], "name": row[ix["name"]] or "",
                 "name_bn": row[ix["name_bn"]] or "", "lat": row[ix["lat"]],
                 "lon": row[ix["lon"]], "kind": row[ix["kind"]], "st": row[ix["st"]],
                 "code": row[ix["code"]] if "code" in ix else "",
                 # citycov licence rule: origin of the record (osm = ODbL)
                 "src": (row[ix["src"]] if "src" in ix else "") or stop_origin(row[ix["id"]])}
            e = stop_edit.get(s["id"])
            if e:
                for k in ("name", "name_bn", "lat", "lon", "st"):
                    if e.get(k) not in (None, ""):
                        s[k] = e[k]
            s["hidden"] = s["id"] in hidden_s
            self.stops.append(s)
        # stops / routes added by the owner or confirmed by trip learning
        for row in ov.get("add_stops") or ():
            if isinstance(row, dict) and row.get("id") and row.get("lat") is not None:
                self.stops.append({"id": row["id"], "name": row.get("name", ""),
                                   "name_bn": row.get("name_bn", ""), "lat": float(row["lat"]),
                                   "lon": float(row["lon"]), "kind": row.get("kind", "bus"),
                                   "st": row.get("st", "r"), "code": "", "hidden": False,
                                   "src": row.get("src") or "users"})
        self.by_id = {s["id"]: i for i, s in enumerate(self.stops)}
        extra = []
        for r in ov.get("add_routes") or ():
            try:
                idx = [self.by_id[x] for x in r["stop_ids"]]
            except (KeyError, TypeError):
                continue
            if len(idx) >= 2:
                extra.append(dict({k: v for k, v in r.items() if k != "stop_ids"}, stops=idx))
        # citycov: users' stops (field reports / trip learning, confirmed by 3)
        # put into the routes that serve them: {"route": id, "stop": stop id}
        ins = {}
        for x in ov.get("ins_stops") or ():
            si = self.by_id.get(x.get("stop")) if isinstance(x, dict) else None
            if si is not None and x.get("route"):
                ins.setdefault(str(x["route"]), []).append(si)
        hidden_r = set(ov.get("hide_routes") or ())
        route_edit = ov.get("routes") or {}
        speeds = ov.get("route_speed") or {}
        self.routes = []
        for r in list(net["routes"]) + extra:
            r = dict(r)
            if "km" not in r or len(r["km"]) != len(r["stops"]):
                km, acc = [0.0], 0.0
                for a, b in zip(r["stops"], r["stops"][1:]):
                    sa, sb = self.stops[a], self.stops[b]
                    acc += hav(sa["lat"], sa["lon"], sb["lat"], sb["lon"]) * 1.25 / 1000.0
                    km.append(round(acc, 3))
                r["km"] = km
            if r["id"] in ins:
                r = insert_stops(r, ins[r["id"]], self.stops)
            r["learned_kmh"] = {int(h): float(v) for h, v in (speeds.get(r["id"]) or {}).items()}
            e = route_edit.get(r["id"])
            if e:
                for k in ("name", "name_bn", "st", "hw", "spd"):
                    if e.get(k) not in (None, ""):
                        r[k] = e[k]
            r["hidden"] = r["id"] in hidden_r
            hw, spd, dwell = DEFAULTS.get(r["mode"], DEFAULTS["bus"])
            r.setdefault("hw", hw)
            r.setdefault("spd", spd)
            r["dwell"] = r.get("dwell", dwell)
            km = r["km"]
            t, acc = [0.0], 0.0
            for i in range(1, len(km)):
                acc += (km[i] - km[i - 1]) * 3600.0 / float(r["spd"]) + r["dwell"]
                t.append(acc)
            r["t"] = t
            self.routes.append(r)
        self.night = {k: float(v) for k, v in (ov.get("night") or {}).items()}
        self.gates = {}
        for g in net.get("gates") or ():
            self.gates.setdefault(g["st"], []).append(g)
        for g in ov.get("gates") or ():           # owner-approved user gate info
            if isinstance(g, dict) and g.get("st") in range(len(self.stops)):
                self.gates.setdefault(g["st"], []).append(g)
        self._index()

    def coverage(self, core, cells=None):
        """citycov: coverage of the live network (incl. owner / users' stops)."""
        pts, segs = [], []
        for i, s in enumerate(self.stops):
            if not s["hidden"] and self.stop_routes[i]:
                pts.append((s["lat"], s["lon"]))
        for r in self.routes:
            if r["hidden"] or r["mode"] in ("metro", "rail") or r.get("women_only"):
                continue
            for a, b in zip(r["stops"], r["stops"][1:]):
                sa, sb = self.stops[a], self.stops[b]
                segs.append((sa["lat"], sa["lon"], sb["lat"], sb["lon"]))
        return coverage(core, pts, corridor_points(segs), cells)

    # ---------------------------------------------------------------- index
    def _index(self):
        self.stop_routes = [[] for _ in self.stops]
        for ri, r in enumerate(self.routes):
            if r["hidden"]:
                continue
            for pos, si in enumerate(r["stops"]):
                self.stop_routes[si].append((ri, pos))
        self.grid = {}
        for i, s in enumerate(self.stops):
            if not s["hidden"] and self.stop_routes[i]:
                self.grid.setdefault(_cell(s["lat"], s["lon"]), []).append(i)
        self.foot = [[] for _ in self.stops]
        for i, s in enumerate(self.stops):
            if s["hidden"] or not self.stop_routes[i]:
                continue
            for j, d in self.near(s["lat"], s["lon"], XFER_M):
                if j != i:
                    self.foot[i].append((j, d * DETOUR / WALK_SPEED, int(d * DETOUR)))

    def near(self, lat, lon, radius_m):
        n = int(math.ceil(radius_m / 500.0)) + 1
        c0, c1 = _cell(lat, lon)
        out = []
        for a in range(c0 - n, c0 + n + 1):
            for b in range(c1 - n, c1 + n + 1):
                for i in self.grid.get((a, b), ()):
                    s = self.stops[i]
                    d = hav(lat, lon, s["lat"], s["lon"])
                    if d <= radius_m:
                        out.append((i, d))
        out.sort(key=lambda x: x[1])
        return out

    def covers(self, lat, lon):
        bb = self.meta.get("bbox")
        if not bb:
            return False
        return bb[0] <= lat <= bb[2] and bb[1] <= lon <= bb[3]

    # ---------------------------------------------------------------- legs
    def _first_mile(self, lat, lon, modes):
        """[(stop, seconds, fare_lo, fare_hi, leg)] reachable from a point."""
        out = []
        for i, d in self.near(lat, lon, RICK_MAX):
            if not any(self.routes[ri]["mode"] in modes and (not self.routes[ri].get("women_only")
                                                            or "women" in modes)
                       for ri, _ in self.stop_routes[i]):
                continue
            street = d * DETOUR
            if d <= WALK_MAX:
                out.append((i, street / WALK_SPEED, 0, 0, ("walk", int(street))))
            if d >= RICK_MIN and "rickshaw" in modes:
                f = F.rickshaw(street / 1000.0, self.rates)
                out.append((i, street / (RICK_KMH / 3.6) + 180, f["low"], f["high"],
                            ("rickshaw", int(street))))
        return out

    # ---------------------------------------------------------------- search
    def plan(self, olat, olon, dlat, dlon, minute=None, modes=None, deadline_s=0.45,
             clock=None):
        """`clock` returns epoch seconds; it drives the search deadline, the
        reported "ms" and the default Dhaka minute. The server passes one built
        on django.utils.timezone.now (one clock for the whole app, fixed in
        tests); standalone tools keep time.time."""
        clock = clock or _time.time
        t0 = clock()
        if minute is None:
            lt = _time.gmtime(t0 + 6 * 3600)          # Dhaka = UTC+6, no DST
            minute = lt.tm_hour * 60 + lt.tm_min
        modes = set(modes or MODES + ("rickshaw",))
        pf = peak_factor(minute)
        crow = hav(olat, olon, dlat, dlon)
        egress = {}
        for i, sec, flo, fhi, leg in self._first_mile(dlat, dlon, modes):
            cur = egress.get(i)
            egress.setdefault(i, []).append((sec, flo, fhi, leg)) if cur is None else cur.append(
                (sec, flo, fhi, leg))
        # label = (time_s, fare_lo, fare_hi, nveh, parent, leg, route_idx)
        bags = {}
        marked = set()
        for i, sec, flo, fhi, leg in self._first_mile(olat, olon, modes):
            lab = (sec, flo, fhi, 0, None, ("access",) + leg, -1)
            if self._insert(bags, i, lab):
                marked.add(i)
        results = []
        for rnd in range(1, MAX_ROUNDS + 1):
            if not marked or clock() - t0 > deadline_s:
                break
            queue = {}
            for si in marked:
                for ri, pos in self.stop_routes[si]:
                    r = self.routes[ri]
                    if r["mode"] not in modes or (r.get("women_only") and "women" not in modes):
                        continue
                    if pos < len(r["stops"]) - 1 and queue.get(ri, 1 << 30) > pos:
                        queue[ri] = pos
            prev = {si: [l for l in bags.get(si, ()) if l[3] == rnd - 1] for si in marked}
            new_marked = set()
            for ri, start in queue.items():
                r = self.routes[ri]
                rs, T, K = r["stops"], r["t"], r["km"]
                wait = r["hw"] * 30.0
                spd_fac = 1.0 if r["mode"] == "metro" else pf
                lk = r["learned_kmh"].get(minute // 60)
                if lk and r["mode"] != "metro":          # real trips, this hour
                    spd_fac = max(0.3, min(2.0, lk / float(r["spd"])))
                carried = []      # (dep_time - T[pos], fare_lo, fare_hi, pos, label)
                for pos in range(start, len(rs)):
                    si = rs[pos]
                    if carried:
                        for adj, flo, fhi, bpos, blab in carried:
                            arr = adj + T[bpos] + (T[pos] - T[bpos]) / spd_fac
                            flo2, fhi2 = self._lohi(r["mode"], K[pos] - K[bpos],
                                                    self.stops[rs[bpos]]["code"],
                                                    self.stops[si]["code"])
                            lab = (arr, flo + flo2, fhi + fhi2, rnd, blab,
                                   ("ride", ri, bpos, pos), ri)
                            if self._insert(bags, si, lab):
                                new_marked.add(si)
                    if pos < len(rs) - 1 and si in prev:
                        for l in prev[si]:
                            if l[6] == ri:
                                continue
                            adj = l[0] + wait - T[pos]
                            cand = (adj, l[1], l[2], pos, l)
                            if not any(c[0] <= adj and c[1] <= l[1] for c in carried):
                                carried = [c for c in carried
                                           if not (adj <= c[0] and l[1] <= c[1])] + [cand]
                                if len(carried) > 3:
                                    carried.sort(key=lambda c: c[0])
                                    carried = carried[:3]
            # transfers on foot from stops reached by a vehicle this round
            for si in list(new_marked):
                for l in [l for l in bags.get(si, ()) if l[3] == rnd and l[5][0] == "ride"]:
                    for sj, sec, m in self.foot[si]:
                        lab = (l[0] + sec, l[1], l[2], rnd, l, ("xfer", m), l[6])
                        if self._insert(bags, sj, lab):
                            new_marked.add(sj)
            for si in new_marked:
                for eg in egress.get(si, ()):
                    for l in bags.get(si, ()):
                        if l[3] == rnd:
                            results.append((l[0] + eg[0], l[1] + eg[1], l[2] + eg[2], rnd, l,
                                            ("egress",) + eg[3], si))
            marked = new_marked
        return self._answer(results, olat, olon, dlat, dlon, crow, minute, pf,
                            int((clock() - t0) * 1000))

    def _lohi(self, mode, km, ca, cb):
        """Fast (low, high) taka for a ride leg — same rules as fares.py,
        without building the labelled dict (that happens only for the
        journeys we return)."""
        R = self.rates
        if mode == "metro":
            tk = F.METRO_CHART.get((ca, cb) if ca < cb else (cb, ca))
            if tk is None:
                r = R["metro"]
                step = r.get("round_to", 10) or 1
                tk = max(r["min"], min(r["max"], int(round(km * r["per_km"] / step) * step)))
            return tk, tk
        if mode == "bus":
            r = R["bus"]
            lo = max(r["min"], int(round(km * r["per_km_low"])))
            return lo, max(lo, r["min"], int(round(km * r["per_km_high"])))
        f = F.leg_fare(mode, km, 0, ca, cb, R)
        return (f["low"], f["high"]) if f else (0, 0)

    @staticmethod
    def _insert(bags, si, lab):
        bag = bags.setdefault(si, [])
        t, flo, n = lab[0], lab[1], lab[3]
        for b in bag:
            if b[0] <= t and b[1] <= flo and b[3] <= n:
                return False
        bag[:] = [b for b in bag if not (t <= b[0] and flo <= b[1] and n <= b[3])]
        bag.append(lab)
        if len(bag) > MAX_LABELS:
            bag.sort(key=lambda b: (b[0], b[1]))
            fast, cheap = bag[0], min(bag, key=lambda b: (b[1], b[0]))
            few = min(bag, key=lambda b: (b[3], b[0]))
            keep = []
            for b in [fast, cheap, few] + bag:
                if b not in keep:
                    keep.append(b)
            bag[:] = keep[:MAX_LABELS]
        return lab in bag

    # ---------------------------------------------------------------- output
    def _pt(self, si):
        s = self.stops[si]
        return {"id": s["id"], "name": s["name"], "name_bn": s["name_bn"],
                "lat": round(s["lat"], 6), "lon": round(s["lon"], 6),
                "status": STATUS.get(s["st"], "reported")}

    def best_gate(self, si, lat, lon):
        gs = self.gates.get(si) or []
        if not gs:
            return None
        g = min(gs, key=lambda g: hav(g["lat"], g["lon"], lat, lon))
        return {k: g.get(k) for k in GATE_KEYS}

    def _legs(self, res, olat, olon, dlat, dlon):
        chain = []
        lab = res
        while lab is not None:
            chain.append(lab)
            lab = lab[4]
        chain.reverse()
        legs = []
        for k, l in enumerate(chain):
            leg = l[5]
            kind = leg[0]
            if kind in ("access", "egress"):
                mode, meters = leg[1], leg[2]
                if kind == "access":
                    nxt = chain[k + 1] if k + 1 < len(chain) else None
                    to_si = self.routes[nxt[5][1]]["stops"][nxt[5][2]] if nxt and nxt[5][0] == "ride" else None
                    a = {"name": "", "lat": olat, "lon": olon, "here": True}
                    b = self._pt(to_si) if to_si is not None else {"lat": dlat, "lon": dlon}
                else:
                    a = self._pt(l[6])
                    b = {"name": "", "lat": dlat, "lon": dlon, "dest": True}
                legs.append(self._simple_leg(mode, meters, a, b))
            elif kind == "xfer":
                prev_si = self.routes[chain[k - 1][5][1]]["stops"][chain[k - 1][5][3]]
                nxt = chain[k + 1] if k + 1 < len(chain) else None
                to_si = (self.routes[nxt[5][1]]["stops"][nxt[5][2]]
                         if nxt and nxt[5][0] == "ride" else None)
                if to_si is None:     # walked to a stop then egress from there
                    to_si = self._xfer_target(chain, k)
                legs.append(self._simple_leg("walk", leg[1], self._pt(prev_si),
                                             self._pt(to_si) if to_si is not None else {}))
            elif kind == "ride":
                _, ri, bpos, apos = leg
                r = self.routes[ri]
                f = F.leg_fare(r["mode"], r["km"][apos] - r["km"][bpos], 0,
                               self.stops[r["stops"][bpos]]["code"],
                               self.stops[r["stops"][apos]]["code"], self.rates)
                rs = r["stops"]
                ride_s = (r["t"][apos] - r["t"][bpos])
                legs.append({
                    "mode": r["mode"], "route_id": r["id"], "route": r.get("name") or r.get("ref"),
                    "route_bn": r.get("name_bn") or "", "ref": r.get("ref") or "",
                    "status": STATUS.get(r.get("st"), "reported"), "source": r.get("src", ""),
                    "board": self._pt(rs[bpos]), "alight": self._pt(rs[apos]),
                    "towards": self._pt(rs[-1]), "stops": apos - bpos,
                    "via": [self.stops[s]["name"] for s in rs[bpos + 1:apos]][:12],
                    "via_bn": [self.stops[s]["name_bn"] for s in rs[bpos + 1:apos]][:12],
                    "wait_min": int(round(r["hw"] / 2.0)), "minutes": int(round(ride_s / 60.0)),
                    "km": round(r["km"][apos] - r["km"][bpos], 1), "fare": f,
                    "headway_min": r["hw"], "women_only": bool(r.get("women_only")),
                })
        # one walk leg, not "walk, walk" (transfer walk + last walk)
        merged = []
        for lg in legs:
            if merged and lg["mode"] == "walk" and merged[-1]["mode"] == "walk":
                m = merged[-1]
                m["meters"] += lg["meters"]
                m["minutes"] = max(1, int(round(m["meters"] / WALK_SPEED / 60.0)))
                m["to"] = lg["to"]
            else:
                merged.append(lg)
        legs = merged
        # which exit gate after a metro ride
        for idx, lg in enumerate(legs):
            if lg["mode"] == "metro":
                nxt = legs[idx + 1] if idx + 1 < len(legs) else None
                tgt = (nxt.get("to") or nxt.get("board") or {}) if nxt else {}
                if nxt and nxt["mode"] in ("bus", "leguna", "metro"):
                    tgt = nxt["board"]
                lat, lon = tgt.get("lat", dlat), tgt.get("lon", dlon)
                si = self.by_id.get(lg["alight"]["id"])
                lg["exit_gate"] = self.best_gate(si, lat, lon) if si is not None else None
        return legs

    def _xfer_target(self, chain, k):
        # the stop the transfer label sits on = the egress label's stop
        for l in chain[k + 1:]:
            if l[5][0] == "egress":
                return l[6]
        return None

    def _simple_leg(self, mode, meters, a, b):
        km = meters / 1000.0
        if mode == "walk":
            mins = meters / WALK_SPEED / 60.0
            fare = None
        else:
            mins = meters / (RICK_KMH / 3.6) / 60.0 + 3
            fare = F.rickshaw(km, self.rates)
        return {"mode": mode, "meters": int(meters), "minutes": max(1, int(round(mins))),
                "from": a, "to": b, "fare": fare}

    def _direct(self, crow, minute, pf):
        street = crow * 1.35
        km = street / 1000.0
        out = []
        if crow <= 2000:
            out.append(("walk", street / WALK_SPEED, None))
        if crow <= 5000:
            out.append(("rickshaw", street / (RICK_KMH * pf / 3.6) + 180, F.rickshaw(km, self.rates)))
        if crow >= 800:
            cmin = street / (CNG_KMH * pf / 3.6) / 60.0
            out.append(("cng", cmin * 60 + 300, F.cng(km, cmin, self.rates)))
            bmin = street / (BIKE_KMH * pf / 3.6) / 60.0
            out.append(("ride_bike", bmin * 60 + 360, F.ride("bike", km, bmin, self.rates)))
            vmin = street / (CAR_KMH * pf / 3.6) / 60.0
            out.append(("ride_car", vmin * 60 + 480, F.ride("car", km, vmin, self.rates)))
        return [{"mode": m, "minutes": max(1, int(round(sec / 60.0))), "km": round(km, 1),
                 "fare": f} for m, sec, f in out]

    def _option(self, res, olat, olon, dlat, dlon):
        legs = self._legs(res, olat, olon, dlat, dlon)
        veh = [l for l in legs if l["mode"] in MODES]
        walk_m = sum(l.get("meters", 0) for l in legs if l["mode"] == "walk")
        labels = sorted({(l.get("fare") or {}).get("label") for l in legs if l.get("fare")})
        return {
            "minutes": int(round(res[0] / 60.0)),
            "fare": {"low": int(res[1]), "high": int(res[2]),
                     "label": "official" if labels == ["official"] else
                     ("estimate" if labels == ["estimate"] else "mixed")},
            "changes": max(0, len(veh) - 1), "walk_m": int(walk_m),
            "modes": [l["mode"] for l in legs],
            "status": "verified" if veh and all(l["status"] == "verified" for l in veh)
            else "reported",
            "legs": legs,
        }

    @staticmethod
    def _ricks(res):
        n, lab = 0, res
        while lab is not None:
            if lab[5][0] in ("access", "egress") and lab[5][1] == "rickshaw":
                n += 1
            lab = lab[4]
        return n

    def _night_cost(self, o):
        cost = o["minutes"] + o["walk_m"] / 40.0
        for l in o["legs"]:
            if l["mode"] == "rickshaw":
                cost += 12
            if l["mode"] in ("bus", "leguna", "water"):
                cost += 6 + (4 if l["status"] != "verified" else 0)
                rating = self.night.get(l.get("route_id"))
                if rating:
                    cost += (3.0 - rating) * 6     # 1..5 stars, 3 = neutral
        return cost

    def _answer(self, results, olat, olon, dlat, dlon, crow, minute, pf, ms):
        # drop journeys that ride a vehicle for a trivially short hop
        res = [r for r in results if r[0] > 0]
        options = {}
        if res:
            quick = min(res, key=lambda r: (r[0], r[2]))
            # realistic fastest: within a few minutes of the quickest, take
            # the one with the fewest rickshaw legs, then the lower fare
            slack = quick[0] + max(FAST_SLACK[0], quick[0] * FAST_SLACK[1])
            fastest = min((r for r in res if r[0] <= slack),
                          key=lambda r: (self._ricks(r), r[0] + r[2] * FARE_S))
            cap = quick[0] * 1.6 + 20 * 60
            ok = [r for r in res if r[0] <= cap]
            cheapest = min(ok, key=lambda r: (r[2], r[1], r[0]))
            fewest = min(ok, key=lambda r: (r[3], r[0], r[2]))
            for k, r in (("fastest", fastest), ("cheapest", cheapest), ("fewest_changes", fewest)):
                options[k] = self._option(r, olat, olon, dlat, dlon)
            # Safer at night: metro first, little walking, no rickshaw legs,
            # Verified routes, and users' night safety ratings per route.
            pool = sorted(ok, key=lambda r: r[0])[:12]
            cand = [self._option(r, olat, olon, dlat, dlon) for r in pool]
            options["safer_night"] = min(cand, key=self._night_cost)
        direct = self._direct(crow, minute, pf)
        warn = []
        if any(l["mode"] == "metro" for o in options.values() for l in o["legs"]):
            # first train 06:30 (Uttara North), last 21:50 / 22:30 (DMTCL, Oct 2026)
            if minute < 6 * 60 + 30 or minute >= 21 * 60 + 50:
                warn.append("metro_hours")
        return {"ok": bool(options), "options": options, "other_ways": direct,
                "crow_km": round(crow / 1000.0, 2), "warnings": warn, "ms": ms,
                "fare_sources": F.sources(self.rates)}

    # ---------------------------------------------------------------- guides
    def stations(self):
        out = []
        for i, s in enumerate(self.stops):
            if s["kind"] == "metro" and not s["hidden"]:
                p = self._pt(i)
                p["code"] = s["code"]
                p["gates"] = len(self.gates.get(i) or ())
                out.append(p)
        order = {}
        for r in self.routes:
            if r["mode"] == "metro" and not r["hidden"]:
                for k, si in enumerate(r["stops"]):
                    order.setdefault(self.stops[si]["id"], k)
                break
        out.sort(key=lambda p: order.get(p["id"], 999))
        return out

    def station_guide(self, stop_id, lat=None, lon=None):
        si = self.by_id.get(stop_id)
        if si is None or self.stops[si]["kind"] != "metro":
            return None
        s = self._pt(si)
        s["code"] = self.stops[si]["code"]
        gates = []
        for g in self.gates.get(si) or ():
            gg = {k: g.get(k) for k in GATE_KEYS}
            gg["stands"] = [self._pt(x) for x in g.get("stands") or ()]
            gg["buses"] = sorted({(self.routes[x].get("name") or self.routes[x].get("ref") or "")
                                  for x in g.get("routes") or () if not self.routes[x]["hidden"]})
            gates.append(gg)
        gates.sort(key=lambda g: (str(g.get("ref") or "~"), str(g.get("name") or "")))
        best = self.best_gate(si, lat, lon) if lat is not None and lon is not None else None
        # connecting buses near the station even when gates are not mapped
        buses = set()
        for j, _d in self.near(s["lat"], s["lon"], 350):
            for ri, _p in self.stop_routes[j]:
                r = self.routes[ri]
                if r["mode"] != "metro":
                    buses.add(r.get("name") or r.get("ref") or "")
        return {"station": s, "gates": gates, "which_gate": best,
                "connecting_buses": sorted(b for b in buses if b)[:40]}
