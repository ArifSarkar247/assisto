"""cctv-b: the LIGHT pass of the behaviour bench — replays the cached
features (features.py) through the product's own alert code and scores it
against the datasets' HUMAN labels. Per alert type, BEFORE (what main ships)
and AFTER (this branch's settings), on the DEVELOPMENT half (tuning) and the
HELD-OUT half (the number we report):

  intrusion  MEVA real CCTV, one restricted zone per camera (placed where
             people sometimes walk, from the human tracks only). Truth: a
             human-annotated person's FEET inside the zone for >= 1 s. The
             replay is shopbox.analyzer.CameraAnalyzer itself (motion gate,
             night input, confirm frames, the engine's 60 s cool-down) fed
             the cached motion results and person boxes.
  crowd      MEVA, the whole picture; N = what that camera reaches about a
             fifth of the time. Truth: >= N annotated people for >= crowd_s.
             Replay: CameraAnalyzer + detect_rules crowd rule.
  fight      Bus Violence clips (clip level: an alert inside the clip) +
             false alerts per camera-hour on MEVA (hugs, handshakes, people
             talking close are in it). Rule: shopbox.behave.FightRule.
  theft      shoplifting clips (clip level): "possible concealment"
             (a reach, then a hand to the pocket); hand_to_pocket = any hand
             to the pocket. Rule: shopbox.behave.PocketRule.
  night      MEVA frames darkened in three steps (simulated low light):
             share of annotated people found per night pre-processing.

Honest limits printed with the numbers: MEVA tracks are activity-centric, so
a person nobody annotated counts as a "false" alert here (precision is a
LOWER bound); bus / shop clips are staged by actors; clip-level P/R is not
per-hour false alerts. Never more than measured.

    python tools/cctvacc/behave/evaluate.py --feats feats/ --out behave.json
"""
from __future__ import annotations

import argparse
import glob
import gzip
import json
import math
import os
import sys
from typing import Dict, List, Optional, Tuple

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "edge", "shopbox"))
sys.path.insert(0, HERE)

CROWD_S = 15.0
PERSON_COOL_S = 60.0       # engine cool-down for person-type alerts (run_clips)
BASE = 1_700_000_000.0


def load(feats_dir: str) -> List[dict]:
    out = []
    for p in sorted(glob.glob(os.path.join(feats_dir, "**", "*.json.gz"), recursive=True)):
        if p.endswith(".x3d.json.gz"):
            continue
        with gzip.open(p, "rt", encoding="utf-8") as f:
            out.append(json.load(f))
    return out


def load_x3d(feats_dir: str) -> Dict[str, dict]:
    out = {}
    for p in sorted(glob.glob(os.path.join(feats_dir, "**", "*.x3d.json.gz"), recursive=True)):
        with gzip.open(p, "rt", encoding="utf-8") as f:
            d = json.load(f)
        out[d["id"]] = d
    return out


def wilson(k: int, n: int) -> Tuple[float, float]:
    """95 % Wilson interval of k / n."""
    if n == 0:
        return (0.0, 1.0)
    z = 1.96
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    r = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (max(0.0, (c - r) / d), min(1.0, (c + r) / d))


def pr(tp: int, fp: int, fn: int) -> dict:
    p = tp / (tp + fp) if tp + fp else None
    r = tp / (tp + fn) if tp + fn else None
    return {"tp": tp, "fp": fp, "fn": fn,
            "precision": None if p is None else round(p, 3),
            "recall": None if r is None else round(r, 3),
            "p_ci": [round(x, 3) for x in wilson(tp, tp + fp)],
            "r_ci": [round(x, 3) for x in wilson(tp, tp + fn)]}


# ------------------------------------------------------------------ geometry
from gtzone import big, foot, pip, rect  # noqa: E402
from gtzone import pick_zone as _pick  # noqa: E402


def gt_people(fr) -> list:
    return big(fr.get("g"))


def pick_zone(doc) -> list:
    """The bench's restricted zone of a MEVA clip (features.py stores it)."""
    if doc.get("zone"):
        return doc["zone"]
    return _pick([f.get("g") for f in doc["frames"] if "m" in f])


def intervals(ts: List[float], on: List[bool], gap: float, min_len: float) -> List[Tuple[float, float]]:
    out, start, last = [], None, None
    for t, v in zip(ts, on):
        if v:
            if start is None:
                start = t
            elif t - last > gap:
                if last - start >= min_len:
                    out.append((start, last))
                start = t
            last = t
    if start is not None and last - start >= min_len:
        out.append((start, last))
    return out


# ------------------------------------------------------------------ replay
class _Cached:
    name = "yolox_nano"
    available = True

    def __init__(self):
        self.fr = None

    def detect(self, img, score_thr=None):
        from shopbox.person import Detection

        thr = 0.10 if score_thr is None else float(score_thr)
        src = (self.fr.get("pe") if self.fr.get("n") else None) or self.fr.get("p") or []
        return [Detection(*b[:4], b[4]) for b in src if b[4] >= thr]


def replay_analyzer(doc, zones: list, setting: dict) -> List[Tuple[float, str, dict]]:
    """CameraAnalyzer on the cached 3-fps frames of one MEVA clip."""
    import importlib

    patched = []
    for dotted, val in (setting.get("mod") or {}).items():
        mod, attr = dotted.rsplit(".", 1)
        m = importlib.import_module(mod)
        patched.append((m, attr, getattr(m, attr)))
        setattr(m, attr, val)
    try:
        return _replay(doc, zones, setting)
    finally:
        for m, attr, old in reversed(patched):
            setattr(m, attr, old)


def _replay(doc, zones: list, setting: dict):
    import numpy as np
    from shopbox import analyzer as A
    from shopbox.analyzer import CameraAnalyzer
    from shopbox.config import AppConfig, CameraConfig, DetectionConfig
    from shopbox.cooldown import Cooldown
    from shopbox.motion import MotionResult

    cam = CameraConfig.from_dict({"id": "c", "name": "bench", "rtsp_url": "", "guard": True,
                                  "zones_v2": {"v": 2, "zones": zones}})
    app = AppConfig(cameras=[cam])
    cfg = DetectionConfig()
    for k, v in (setting.get("cfg") or {}).items():
        setattr(cfg, k, v)
    det = _Cached()
    clock = {"t": BASE}
    an = CameraAnalyzer(cam, app.hours_for(cam), cfg, det, clock=lambda: clock["t"])
    an.tamper.due = lambda now: False          # tamper is not under test here

    def _zoom(frame, poly):
        from shopbox.person import Detection

        thr = an._frame_thr if an._frame_thr is not None else cfg.person_score
        return [Detection(*b[:4], b[4]) for b in det.fr.get("pz") or [] if b[4] >= thr]

    an._zoom_restricted = _zoom
    last_tiles = {"pt": (None, []), "pf": (None, [])}

    def _tiles(frame, thr):
        """The cached tile boxes of this frame, else of the latest frame that
        has them (<= 1 s old: the tiles are cached once a second)."""
        mode = getattr(cfg, "crowd_tiles_mode", A.CROWD_TILES_MODE)
        key = "pf" if mode == "far" else "pt"
        t_now = det.fr["t"]
        if key in det.fr:
            last_tiles[key] = (t_now, det.fr[key])
        t_c, src = last_tiles[key]
        if t_c is None or t_now - t_c > 1.01:
            return []
        if mode == "top":
            src = [b for b in src if len(b) > 5 and b[5] in (0, 1)]
        return [list(b[:5]) for b in src if b[4] >= thr]

    an._tile_boxes = _tiles
    cur = {"m": None}
    an.motion.update = lambda frame, zone=None: cur["m"]
    keep_mi = A.model_input
    A.model_input = lambda frame, pre=None: (frame, bool(det.fr.get("n")))
    cool = Cooldown(180.0, clock=lambda: clock["t"])
    dummy = np.zeros((360, 640, 3), np.uint8)
    out = []
    try:
        for fr in doc["frames"]:
            if "m" not in fr:
                continue
            m = fr["m"]
            cur["m"] = MotionResult(motion=bool(m[0]), warming_up=bool(m[1]),
                                    scene_change=bool(m[2]), changed_frac=float(m[3]))
            det.fr = fr
            now = BASE + fr["t"]
            clock["t"] = now
            trig = an.process(dummy, now=now)
            trigs = ([trig] if trig is not None else []) + an.take_extra()
            for tg in trigs:
                if cool.allow(("c", tg.type), PERSON_COOL_S):
                    out.append((fr["t"], tg.type, tg.signals if isinstance(tg.signals, dict) else {}))
    finally:
        A.model_input = keep_mi
    return out


def score_events(alerts: List[float], truth: List[Tuple[float, float]], cool: float,
                 pre: float = 1.0, post: float = 2.0) -> dict:
    tp = [t for t in alerts if any(a - pre <= t <= b + post for a, b in truth)]
    fp = [t for t in alerts if t not in tp]
    found = 0
    for a, b in truth:
        if any(a - pre <= t <= b + post for t in tp) or any(a - cool <= t < a for t in tp):
            found += 1
    return {"alerts": len(alerts), "tp": len(tp), "fp": len(fp), "events": len(truth),
            "found": found, "fp_times": [round(t, 1) for t in fp],
            "tp_times": [round(t, 1) for t in tp],
            "truth": [[round(a, 1), round(b, 1)] for a, b in truth]}


# ------------------------------------------------------------------ intrusion
INTRUSION_SETTINGS = {
    # main before 25 Dec: box centre in the zone, model only on motion, no zoom
    "before": {"cfg": {"zone_point": "centroid", "restricted_check_s": 0.0,
                       "restricted_zoom": False}},
}


def eval_intrusion(docs, settings: Dict[str, dict]) -> dict:
    res = {}
    for name, st in settings.items():
        agg = {"dev": [0, 0, 0, 0, 0.0], "held": [0, 0, 0, 0, 0.0]}   # tp fp events found sec
        per = []
        for d in docs:
            poly = d.get("_zone") or pick_zone(d)
            d["_zone"] = poly
            if not poly:
                continue
            frames = [f for f in d["frames"] if "m" in f]
            ts = [f["t"] for f in frames]
            on = [any(pip(*foot(g), poly) for g in gt_people(f)) for f in frames]
            truth = intervals(ts, on, gap=3.0, min_len=1.0)
            zones = [{"id": "z", "type": "restricted", "points": poly}]
            al = [t for t, ty, _ in replay_analyzer(d, zones, st) if ty == "zone_intrusion"]
            s = score_events(al, truth, PERSON_COOL_S)
            a = agg[d["split"]]
            a[0] += s["tp"]; a[1] += s["fp"]; a[2] += s["events"]; a[3] += s["found"]
            a[4] += ts[-1] - ts[0] if ts else 0.0
            per.append({"id": d["id"], "split": d["split"], "zone": poly, **s})
        res[name] = {sp: {"alert_precision": pr(a[0], a[1], 0)["precision"],
                          "alert_p_ci": pr(a[0], a[1], 0)["p_ci"],
                          "event_recall": round(a[3] / a[2], 3) if a[2] else None,
                          "r_ci": [round(x, 3) for x in wilson(a[3], a[2])],
                          "tp": a[0], "fp": a[1], "events": a[2], "found": a[3],
                          "hours": round(a[4] / 3600.0, 2),
                          "false_per_hour": round(a[1] / (a[4] / 3600.0), 2) if a[4] else None}
                     for sp, a in agg.items()}
        res[name]["clips"] = per
    return res


# ------------------------------------------------------------------ phone
PHONE_SETTINGS = {
    # main before 25 Dec: the phone camera has NO restricted-zone rule; the
    # owner gets a plain "person" alert for anyone anywhere in the picture
    # (motion -> a photo check every >= 5 s, a day person on 2 photos)
    "before": {"intrusion": False},
}


def phone_input(docs) -> dict:
    """The cached MEVA frames as the phone sees them (3 a second): its own
    motion decision, the person boxes above ITS day / night score (night =
    the enhanced input, like GuardBoxChannel.kt), the zone crop's boxes."""
    from shopbox.night import PERSON_SCORE_NIGHT
    from shopbox import thresholds as T

    day = float(T.load()["person_score"])
    clips = []
    for d in docs:
        poly = d.get("_zone") or pick_zone(d)
        d["_zone"] = poly
        if not poly:
            continue
        frames = []
        for f in d["frames"]:
            if "m" not in f:
                continue
            night = bool(f.get("n"))
            thr = PERSON_SCORE_NIGHT if night else day
            src = (f.get("pe") if night else None) or f.get("p") or []
            frames.append({"t": f["t"], "pm": int(f.get("pm", f["m"][0])), "n": night,
                           "p": [b[:5] for b in src if b[4] >= thr],
                           "pz": [b[:5] for b in f.get("pz") or [] if b[4] >= thr]})
        clips.append({"id": d["id"], "split": d["split"], "zone": poly, "frames": frames})
    return {"clips": clips}


def eval_phone(docs, settings: Dict[str, dict], dart: str) -> dict:
    """The phone replay (phone_replay.dart = the phone's own intrusion code)
    scored like eval_intrusion; + the model runs it costs per second."""
    import subprocess
    import tempfile

    if not any("pm" in f for d in docs for f in d["frames"]):
        return {"skipped": "features without the phone motion (pm)"}
    inp = phone_input(docs)
    inp["settings"] = settings
    with tempfile.TemporaryDirectory() as td:
        pi, po = os.path.join(td, "in.json"), os.path.join(td, "out.json")
        with open(pi, "w", encoding="utf-8") as f:
            json.dump(inp, f)
        subprocess.run([dart, os.path.join(HERE, "phone_replay.dart"), pi, po], check=True)
        with open(po, encoding="utf-8") as f:
            out = json.load(f)
    by_id = {d["id"]: d for d in docs}
    res = {}
    for name, st in settings.items():
        want = "zone_intrusion" if st.get("intrusion") else "person_detected"
        agg = {"dev": [0, 0, 0, 0, 0.0, 0, 0, 0], "held": [0, 0, 0, 0, 0.0, 0, 0, 0]}
        per = []
        for c in inp["clips"]:
            r = out[name][c["id"]]
            d = by_id[c["id"]]
            frames = [f for f in d["frames"] if "m" in f]
            ts = [f["t"] for f in frames]
            on = [any(pip(*foot(g), c["zone"]) for g in gt_people(f)) for f in frames]
            truth = intervals(ts, on, gap=3.0, min_len=1.0)
            al = [a[0] for a in r["alerts"] if a[1] == want]
            sc = score_events(al, truth, PERSON_COOL_S)
            a = agg[c["split"]]
            a[0] += sc["tp"]; a[1] += sc["fp"]; a[2] += sc["events"]; a[3] += sc["found"]
            a[4] += r["sec"]; a[5] += r["photo_runs"]; a[6] += r["zone_checks"]; a[7] += r["zoom_runs"]
            per.append({"id": c["id"], "split": c["split"], **sc})
        res[name] = {sp: {"alert_precision": pr(a[0], a[1], 0)["precision"],
                          "alert_p_ci": pr(a[0], a[1], 0)["p_ci"],
                          "event_recall": round(a[3] / a[2], 3) if a[2] else None,
                          "r_ci": [round(x, 3) for x in wilson(a[3], a[2])],
                          "tp": a[0], "fp": a[1], "events": a[2], "found": a[3],
                          "hours": round(a[4] / 3600.0, 2),
                          "false_per_hour": round(a[1] / (a[4] / 3600.0), 2) if a[4] else None,
                          # cost: model runs per second (photo checks count 1 each)
                          "photo_runs_per_s": round(a[5] / a[4], 3) if a[4] else None,
                          "zone_runs_per_s": round(a[6] / a[4], 3) if a[4] else None,
                          "zoom_runs_per_s": round(a[7] / a[4], 3) if a[4] else None}
                     for sp, a in agg.items()}
        res[name]["clips"] = per
    return res


# ------------------------------------------------------------------ crowd
def crowd_ns_for(doc, poly) -> List[int]:
    """Crowd sizes to test on one camera: what its annotated count reaches
    60 / 80 / 90 % of the time (at least 3), distinct."""
    from shopbox.detect_rules import box_in_zone

    counts = sorted(sum(1 for g in gt_people(f) if box_in_zone(g, poly))
                    for f in doc["frames"] if "m" in f)
    if not counts:
        return []
    out = []
    for q in (0.6, 0.8, 0.9):
        n = max(3, counts[int(q * (len(counts) - 1))])
        if n not in out:
            out.append(n)
    return out


CROWD_SETTINGS = {"before": {"cfg": {"crowd_tiles_s": 0.0}}}   # main before 25 Dec


def eval_crowd(docs, settings: Dict[str, dict]) -> dict:
    from shopbox.detect_rules import CROWD_KEEP_S, box_in_zone

    poly = rect(0.01, 0.01, 0.99, 0.99)
    res = {}
    for name, st in settings.items():
        agg = {"dev": [0, 0, 0, 0, 0.0], "held": [0, 0, 0, 0, 0.0]}
        per = []
        for d, n in [(d, n) for d in docs for n in crowd_ns_for(d, poly)]:
            frames = [f for f in d["frames"] if "m" in f]
            ts = [f["t"] for f in frames]
            on = [sum(1 for g in gt_people(f) if box_in_zone(g, poly)) >= n for f in frames]
            truth = [(a, b) for a, b in intervals(ts, on, gap=CROWD_KEEP_S, min_len=0.0)
                     if b - a >= CROWD_S]
            zones = [{"id": "crowd", "type": "restricted", "points": poly,
                      "opts": {"crowd_n": n, "crowd_s": CROWD_S}}]
            al = [t for t, ty, _ in replay_analyzer(d, zones, st) if ty == "crowd"]
            s = score_events(al, truth, 0.0, pre=CROWD_S, post=5.0)
            a = agg[d["split"]]
            a[0] += s["tp"]; a[1] += s["fp"]; a[2] += s["events"]; a[3] += s["found"]
            a[4] += ts[-1] - ts[0] if ts else 0.0
            per.append({"id": d["id"], "split": d["split"], "crowd_n": n, **s})
        res[name] = {sp: {"alert_precision": pr(a[0], a[1], 0)["precision"],
                          "alert_p_ci": pr(a[0], a[1], 0)["p_ci"],
                          "event_recall": round(a[3] / a[2], 3) if a[2] else None,
                          "r_ci": [round(x, 3) for x in wilson(a[3], a[2])],
                          "tp": a[0], "fp": a[1], "events": a[2], "found": a[3],
                          "hours": round(a[4] / 3600.0, 2)}
                     for sp, a in agg.items()}
        res[name]["clips"] = per
    return res


# ------------------------------------------------------------------ fight
def person_src(fr):
    return (fr.get("pe") if fr.get("n") else None) or fr.get("p") or []


def run_fight(doc, cfg: Optional[dict]) -> List[float]:
    """FightRule over one clip. cfg["fps"]: 3 = the Shop Box as shipped (every
    other cached frame, energy vs ~0.33 s back), 6 = a 6-fps burst."""
    from shopbox.behave import ENERGY_MIN_SCORE_DEFAULT, FightRule

    cfg = dict(cfg or {})
    fps = cfg.pop("fps", 3)
    frames = doc["frames"] if fps >= 6 else doc["frames"][::2]
    key = "e" if fps >= 6 else "e2"
    rule = FightRule(cfg)
    out = []
    for fr in frames:
        strong = [b for b in person_src(fr) if b[4] >= ENERGY_MIN_SCORE_DEFAULT]
        hit = rule.step(fr["t"], strong, fr.get(key) or [])
        if hit:
            out.append(fr["t"])
    return out


FIGHT_SETTINGS = {"before": None}       # None = no fight rule on main (nothing sent)


def eval_fight(bus, meva, settings) -> dict:
    res = {}
    for name, cfg in settings.items():
        r = {}
        for sp in ("dev", "held"):
            tp = fp = fn = tn = 0
            for d in bus:
                if d["split"] != sp:
                    continue
                fired = bool(run_fight(d, cfg)) if cfg is not None else False
                pos = d["label"] == "fight"
                tp += fired and pos; fp += fired and not pos
                fn += (not fired) and pos; tn += (not fired) and not pos
            r[sp] = {**pr(tp, fp, fn), "tn": tn}
        hours, false_m, near = 0.0, 0, []
        for d in meva:
            ts = [f["t"] for f in d["frames"]]
            hours += (ts[-1] - ts[0]) / 3600.0 if ts else 0.0
            if cfg is None:
                continue
            for t in run_fight(d, cfg):
                false_m += 1
                acts = [a[0] for a in d.get("acts", []) if a[1] / 30.0 - 2 <= t <= a[2] / 30.0 + 2]
                near.append({"id": d["id"], "t": round(t, 1), "acts": sorted(set(acts))[:6]})
        r["meva_false_per_hour"] = round(false_m / hours, 2) if hours else None
        r["meva_hours"] = round(hours, 2)
        r["meva_alerts"] = near[:40]
        res[name] = r
    return res


# ------------------------------------------------------------------ theft / pocket
def run_pocket(doc, cfg: Optional[dict]) -> List[Tuple[float, str]]:
    from shopbox.behave import ENERGY_MIN_SCORE_DEFAULT, PocketRule

    rule = PocketRule(cfg)
    out = []
    for fr in doc["frames"]:
        if "k" not in fr:
            continue
        strong = [b for b in person_src(fr) if b[4] >= ENERGY_MIN_SCORE_DEFAULT]
        for h in rule.step(fr["t"], strong, fr["k"]):
            out.append((fr["t"], h["type"]))
    return out


POCKET_SETTINGS = {"before": None}      # main: hand-to-pocket label OFF (not measured)


def eval_pocket(shop, meva, settings) -> dict:
    from shopbox.behave import CONCEAL, HAND_TO_POCKET

    res = {}
    for name, cfg in settings.items():
        r = {}
        for kind, types in (("theft", (CONCEAL,)), ("hand_to_pocket", (CONCEAL, HAND_TO_POCKET))):
            for sp in ("dev", "held"):
                tp = fp = fn = tn = 0
                for d in shop:
                    if d["split"] != sp:
                        continue
                    fired = cfg is not None and any(ty in types for _, ty in run_pocket(d, cfg))
                    pos = d["label"] == "theft"
                    tp += fired and pos; fp += fired and not pos
                    fn += (not fired) and pos; tn += (not fired) and not pos
                r["%s_%s" % (kind, sp)] = {**pr(tp, fp, fn), "tn": tn}
        hours, n_c, n_h = 0.0, 0, 0
        for d in meva:
            ts = [f["t"] for f in d["frames"]]
            hours += (ts[-1] - ts[0]) / 3600.0 if ts else 0.0
            if cfg is None:
                continue
            for _, ty in run_pocket(d, cfg):
                n_c += ty == CONCEAL
                n_h += 1
        r["meva_conceal_per_hour"] = round(n_c / hours, 2) if hours else None
        r["meva_pocket_per_hour"] = round(n_h / hours, 2) if hours else None
        res[name] = r
    return res


# ------------------------------------------------------------------ learned
def _lr_dict(m) -> dict:
    return {"mu": [round(float(v), 6) for v in m.mu], "sd": [round(float(v), 6) for v in m.sd],
            "w": [round(float(v), 6) for v in m.w], "b": round(float(m.b), 6)}


def eval_learned(kind: str, clips, x3d: Dict[str, dict], meva, pos: str,
                 head_out: str = "") -> dict:
    """learn.Ensemble (cue head + X3D head) fit on the development half;
    threshold from the development half (precision >= 0.90 on >= 20 alerts);
    held-out + MEVA false alerts per camera-hour at that threshold."""
    import numpy as np

    import learn as L

    cue = "flow" if kind == "fight" else "pose"
    have = [d for d in clips if x3d.get(d["id"], {}).get("windows")]
    if len(have) < 50:
        return {"skipped": "X3D features missing (%d clips)" % len(have)}
    C = np.array([L.flow_vec(d["frames"]) if cue == "flow" else L.pose_vec(d["frames"]) for d in have])
    K = np.array([np.max([w["l"] for w in x3d[d["id"]]["windows"]], 0) for d in have])
    y = np.array([d["label"] == pos for d in have]).astype(float)
    dev = np.array([d["split"] == "dev" for d in have])
    m = L.Ensemble(0.01, 0.01 if kind == "fight" else 0.1).fit(C[dev], K[dev], y[dev])
    p = m(C, K)
    thr = L.choose_thr(p[dev], y[dev])
    out = {"model": "mean(logistic(%s cues), logistic(X3D-XS Kinetics logits)), fit on dev" % cue,
           "threshold": thr, "auc_dev": L.auc(p[dev], y[dev]), "auc_held": L.auc(p[~dev], y[~dev])}
    if head_out:
        # cctv-c: the heads for the Shop Box (shopbox/fight.py). The flow
        # gate = the lowest cue-head score of a DEVELOPMENT true positive
        # (X3D then runs only on windows that could still alert).
        ca = m.a(C)
        tps = [float(ca[i]) for i in range(len(have)) if dev[i] and y[i] == 1 and p[i] >= thr]
        gate = math.floor(min(tps) * 100) / 100.0 if tps else 0.0
        out["gate"] = gate
        with open(head_out, "w", encoding="utf-8") as f:
            json.dump({"kind": kind, "cue": _lr_dict(m.a), "x3d": _lr_dict(m.b), "thr": thr,
                       "gate": gate, "fit": "Bus Violence development half (CC BY 4.0), tools/cctvacc/behave/learn.py",
                       "run": os.environ.get("GITHUB_RUN_ID", "local")}, f)
    for name, msk in (("dev", dev), ("held", ~dev)):
        tp, fp, fn, tn = L.counts(p[msk], y[msk], thr)
        out[name] = {**pr(tp, fp, fn), "tn": tn}
    curve = []
    for t in (0.6, 0.65, 0.7, 0.75, 0.8, 0.85):
        tp, fp, fn, _ = L.counts(p[~dev], y[~dev], t)
        curve.append({"thr": t, "held_precision": round(tp / (tp + fp), 3) if tp + fp else None,
                      "held_recall": round(tp / (tp + fn), 3) if tp + fn else None})
    out["held_curve"] = curve
    hours, n_alerts, where = 0.0, 0, []
    for d in meva:
        ts = [f["t"] for f in d["frames"]]
        hours += (ts[-1] - ts[0]) / 3600.0 if ts else 0.0
        al = L.alerts_from(L.window_scores(m, d, x3d.get(d["id"]), cue, 2.0), thr)
        n_alerts += len(al)
        where += [{"id": d["id"], "t": round(t, 1)} for t in al]
    out["meva_hours"] = round(hours, 2)
    out["meva_false_per_hour"] = round(n_alerts / hours, 2) if hours else None
    out["meva_alerts"] = where[:30]
    return out


# ------------------------------------------------------------------ night
def eval_night(meva, thr: float) -> dict:
    """Share of annotated people (h >= 0.08) found (IoU >= 0.3, score >= thr)
    on darkened frames, per darkness level and pre-processing; plus, per
    threshold, the boxes that match NO annotated person (any size) per frame
    — a LOWER bound of false boxes' upper bound (activity-centric tracks)."""
    from shopbox.behave import iou

    thrs = (0.25, thr, 0.35)
    res: Dict[str, Dict[str, dict]] = {}
    for d in meva:
        for fr in d["frames"]:
            dk = fr.get("dk")
            if not dk:
                continue
            allg = fr.get("g") or []
            gts = [g for g in allg if g[3] - g[1] >= 0.08]
            for lvl, v in dk.items():
                for pre, boxes in v.items():
                    if pre == "l":
                        continue
                    r = res.setdefault(lvl, {}).setdefault(pre, {"gt": 0, "frames": 0, "luma": [],
                                                                 **{"found%.2f" % t: 0 for t in thrs},
                                                                 **{"hit%.2f" % t: 0 for t in thrs},
                                                                 **{"extra%.2f" % t: 0 for t in thrs}})
                    r["gt"] += len(gts)
                    r["frames"] += 1
                    r["luma"].append(v.get("l", 0))
                    for t in thrs:
                        bs = [b for b in boxes if b[4] >= t]
                        hit = sum(1 for g in gts if any(iou(g, b) >= 0.3 for b in bs))
                        r["found%.2f" % t] += hit
                        r["hit%.2f" % t] += (hit > 0) if gts else 0
                        r["extra%.2f" % t] += sum(1 for b in bs if all(iou(g, b) < 0.1 for g in allg))
    out = {}
    for lvl, pres in res.items():
        out[lvl] = {}
        for pre, r in pres.items():
            lum = r.pop("luma")
            out[lvl][pre] = {"person_recall": round(r["found%.2f" % thr] / r["gt"], 3) if r["gt"] else None,
                             "people": r["gt"], "frames": r["frames"],
                             "mean_luma": round(sum(lum) / len(lum), 1) if lum else None,
                             "by_thr": {"%.2f" % t: {"recall": round(r["found%.2f" % t] / r["gt"], 3) if r["gt"] else None,
                                                     "unmatched_boxes_per_frame": round(r["extra%.2f" % t] / max(1, r["frames"]), 3)}
                                        for t in thrs}}
    # day reference: the same frames before darkening, at the night and the
    # day threshold
    for key, t in (("day_reference", thr), ("day_reference_day_thr", 0.45)):
        ref = {"gt": 0, "found": 0}
        for d in meva:
            for fr in d["frames"]:
                if not fr.get("dk"):
                    continue
                gts = [g for g in fr.get("g") or [] if g[3] - g[1] >= 0.08]
                bs = [b for b in fr.get("p") or [] if b[4] >= t]
                ref["gt"] += len(gts)
                ref["found"] += sum(1 for g in gts if any(iou(g, b) >= 0.3 for b in bs))
        out[key] = {"person_recall": round(ref["found"] / ref["gt"], 3) if ref["gt"] else None,
                    "people": ref["gt"], "thr": t}
    return out


# ------------------------------------------------------------------ report
def table(res: dict) -> str:
    L = ["| type | setting | split | precision | recall | n | notes |", "|---|---|---|---|---|---|---|"]
    for typ in ("intrusion", "phone_intrusion", "crowd"):
        if "skipped" in res.get(typ, {}):
            continue
        for name, r in res.get(typ, {}).items():
            for sp in ("dev", "held"):
                x = r[sp]
                L.append("| %s | %s | %s | %s %s | %s %s | %d events, %d alerts | %s |" % (
                    typ, name, sp, x["alert_precision"], x["alert_p_ci"], x["event_recall"], x["r_ci"],
                    x["events"], x["tp"] + x["fp"],
                    (("false/h %s" % x.get("false_per_hour")) if "false_per_hour" in x else "")
                    + ((" model runs/s photo %s zone %s zoom %s" % (
                        x["photo_runs_per_s"], x["zone_runs_per_s"], x["zoom_runs_per_s"]))
                       if "photo_runs_per_s" in x else "")))
    for name, r in res.get("fight", {}).items():
        for sp in ("dev", "held"):
            x = r[sp]
            L.append("| fight | %s | %s | %s %s | %s %s | %d clips | MEVA false/h %s |" % (
                name, sp, x["precision"], x["p_ci"], x["recall"], x["r_ci"],
                x["tp"] + x["fp"] + x["fn"] + x["tn"], r.get("meva_false_per_hour")))
    for name, r in res.get("pocket", {}).items():
        for kind in ("theft", "hand_to_pocket"):
            for sp in ("dev", "held"):
                x = r["%s_%s" % (kind, sp)]
                L.append("| %s | %s | %s | %s %s | %s %s | %d clips | MEVA /h conceal %s pocket %s |" % (
                    kind, name, sp, x["precision"], x["p_ci"], x["recall"], x["r_ci"],
                    x["tp"] + x["fp"] + x["fn"] + x["tn"], r.get("meva_conceal_per_hour"),
                    r.get("meva_pocket_per_hour")))
    for typ in ("fight_learned", "theft_learned"):
        r = res.get(typ)
        if not r or "dev" not in r:
            continue
        for sp in ("dev", "held"):
            x = r[sp]
            L.append("| %s | thr %s (dev P>=0.90) | %s | %s %s | %s %s | AUC %s | MEVA false/h %s |" % (
                typ, r["threshold"], sp, x["precision"], x["p_ci"], x["recall"], x["r_ci"],
                r["auc_" + sp], r.get("meva_false_per_hour")))
    if res.get("night"):
        L.append("")
        L.append("| night level | mean luma | none | CLAHE 2 (shipped) | gamma | CLAHE 3 | blur+CLAHE (option) |")
        L.append("|---|---|---|---|---|---|---|")
        for lvl in ("dim", "dark", "vdark"):
            v = res["night"].get(lvl)
            if not v:
                continue
            L.append("| %s | %s | %s |" % (lvl, v.get("clahe", {}).get("mean_luma"), " | ".join(
                str(v.get(p, {}).get("person_recall")) for p in ("none", "clahe", "gamma", "clahe3", "blur_clahe"))))
        L.append("| day reference (same frames, not darkened) | | %s |" % res["night"]["day_reference"]["person_recall"])
    return "\n".join(L)


def stats(docs) -> dict:
    out = {}
    for d in docs:
        s = out.setdefault(d["set"], {"items": 0, "frames": 0, "labels": {}})
        s["items"] += 1
        s["frames"] += len(d["frames"])
        s["labels"][d.get("label") or "-"] = s["labels"].get(d.get("label") or "-", 0) + 1
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--feats", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--settings", default=os.path.join(HERE, "settings.json"))
    ap.add_argument("--dart", default="", help="dart executable: run the phone replay")
    ap.add_argument("--fight-head", default="", help="write the fight heads (shopbox/fight.py) here")
    a = ap.parse_args(argv)
    docs = load(a.feats)
    meva = [d for d in docs if d["set"] == "meva"]
    bus = [d for d in docs if d["set"] == "bus"]
    shop = [d for d in docs if d["set"] == "shop"]
    st = {}
    if os.path.exists(a.settings):
        with open(a.settings, encoding="utf-8") as f:
            st = json.load(f)
    res = {"data": stats(docs)}
    from shopbox.night import PERSON_SCORE_NIGHT

    if meva:
        res["intrusion"] = eval_intrusion(meva, {**INTRUSION_SETTINGS, **st.get("intrusion", {})})
        if a.dart:
            res["phone_intrusion"] = eval_phone(meva, {**PHONE_SETTINGS, **st.get("phone", {})}, a.dart)
        res["crowd"] = eval_crowd(meva, {**CROWD_SETTINGS, **st.get("crowd", {})})
        res["night"] = eval_night(meva, PERSON_SCORE_NIGHT)
    if bus:
        res["fight"] = eval_fight(bus, meva, {**FIGHT_SETTINGS, **st.get("fight", {"naive": {}})})
    if shop:
        res["pocket"] = eval_pocket(shop, meva, {**POCKET_SETTINGS, **st.get("pocket", {"naive": {}})})
    x3d = load_x3d(a.feats)
    if bus:
        res["fight_learned"] = eval_learned("fight", bus, x3d, meva, "fight", head_out=a.fight_head)
    if shop:
        res["theft_learned"] = eval_learned("theft", shop, x3d, meva, "theft")
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1)
    print(json.dumps(res["data"], indent=1))
    print(table(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
