"""cctv-accuracy: REAL-CLIP alert accuracy of the CCTV smart alerts.

Openly licensed clips (clips.json / SOURCES.md, Wikimedia Commons, SHA-1
pinned) with HUMAN labels (person / vehicle time intervals, written from the
contact sheets of sheets.py — never from model output) go through the same
alert paths the product runs:

  * shopbox  — the Shop Box / Linux Guard Box engine: shopbox.analyzer
               .CameraAnalyzer (motion.py + motion_gate, night.model_input,
               NightConfirm, confirm_frames) + the engine's per-type Cooldown
               (guard camera: person 60 s / motion 180 s), 3 frames a second.
  * ipcam    — the phone that watches an IP camera (app/lib/ipcam/
               ipcam_guard_screen.dart _tick/_onMotion + ipcam_logic.dart
               AlertClock): grid gate on the 160-px grey plane, a person
               check at most every 5 s, cool-down 60 s, NightConfirm.
  * phone    — the phone used as a camera (phonecam/phone_camera_screen.dart):
               gate + pixel check, same clock, a night person seen once is
               checked again on the next picture.

The person model is the shipped YOLOX-Nano (same file + SHA-256 as the phone
and the box); its boxes are computed ONCE per analysed frame (score >= 0.10)
and every simulated setting filters that cache, so a threshold sweep is
exactly what each setting would have seen.

Scoring (per alert, honest):
  * a person alert is CORRECT when it falls inside a labelled person interval
    (1 s before .. 2 s after); otherwise it is a FALSE alert;
  * a person VISIT (one labelled interval) is FOUND when a correct alert
    falls in it, or a correct alert came < cool-down earlier (the owner was
    alerted moments ago — the cool-down rightly stays quiet);
  * false alerts per camera-day = false alerts / labelled seconds x 86 400:
    i.e. if that scene (rain, a tree in wind, headlights ...) lasted all day.

Settings are TUNED on the development clips (odd ids) and REPORTED on the
held-out clips (even ids); numbers on all clips are shown as well.
"""
from __future__ import annotations

import argparse
import itertools
import json
import math
import os
import sys
import time
from dataclasses import dataclass, field, replace
from typing import Dict, List, Optional, Tuple

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "edge", "shopbox"))

from fetch import load_clips, local_name  # noqa: E402

FPS = 3.0                 # Shop Box sample_fps = phone ~3 pictures a second
CACHE_THR = 0.10
SHIP_SPREAD_MAX = 3.0     # the shipped grey=IR line (night.py, see main())
BEFORE_SPREAD_MAX = 10.0  # the line before cctv-accuracy (18 Nov)
PERSON_TYPES = ("person_detected", "zone_intrusion", "line_crossing",
                "hand_in_cash_zone", "after_hours")


# ----------------------------------------------------------------- settings
@dataclass(frozen=True)
class Setting:
    """One alert setting. The SHIPPED values come from the shared thresholds
    files (cctv_thresholds.json / guard_thresholds.json) — see shipped()."""
    name: str
    day_thr: float
    night_thr: float
    check_every_s: float = 5.0       # phone / ipcam person check spacing
    person_cool_s: float = 60.0
    motion_cool_s: float = 180.0
    ipcam_night_recheck: bool = False  # ipcam re-checks a pending night person
    day_confirm: int = 1             # phone / ipcam: day checks in a row
    min_box_h: float = 0.0           # smallest person box (share of frame height)
    model: bool = True               # False = motion-only fallback
    spread_max: float = 10.0         # night.NIGHT_SPREAD_MAX: "grey picture = IR night"
    max_box_frac: float = 1.0        # a "person" box covering more of the frame = lens blocked
    owner_feedback: bool = False     # the owner marks the first false alert "not a person"

    def short(self) -> str:
        return ("day %.2f night %.2f confirm %d minH %.2f recheck %s greyIR<%g maxBox %.2f feedback %s" %
                (self.day_thr, self.night_thr, self.day_confirm, self.min_box_h,
                 "on" if self.ipcam_night_recheck else "off", self.spread_max,
                 self.max_box_frac, "on" if self.owner_feedback else "off"))


def ship_day_confirm() -> int:
    """cctv_thresholds.json phone_day_confirm (phone / IP-camera Guard Box)."""
    p = os.path.join(ROOT, "edge", "shopbox", "shopbox", "cctv_thresholds.json")
    with open(p, encoding="utf-8") as f:
        return int(json.load(f).get("phone_day_confirm", 1))


def shipped(name: str = "before") -> Setting:
    from shopbox import thresholds as T
    from shopbox.night import NIGHT_SPREAD_MAX, PERSON_SCORE_NIGHT

    t = T.load()
    return Setting(name=name, day_thr=float(t["person_score"]),
                   night_thr=float(PERSON_SCORE_NIGHT),
                   check_every_s=float(t["check_every_s"]),
                   person_cool_s=float(t["person_cooldown_s"]),
                   motion_cool_s=float(t["motion_cooldown_s"]),
                   spread_max=float(NIGHT_SPREAD_MAX))


# ----------------------------------------------------------------- frames
@dataclass
class Frame:
    t: float
    img: np.ndarray          # 640-px-wide BGR (analysis size)
    gray160: np.ndarray      # the ipcam decoder's grey plane (gw = 160)
    gray: np.ndarray         # 640-px grey (phone stream stand-in)
    night: bool = False      # with the shipped rule (report only)
    spread: float = 0.0      # night.frame_stats: colour spread, luma
    luma: float = 0.0
    people: List[Tuple[float, float, float, float, float]] = field(default_factory=list)
    people_enh: List[Tuple[float, float, float, float, float]] = field(default_factory=list)
    vehicles: List[Tuple[float, float, float, float, float]] = field(default_factory=list)


def decode(path: str, fps: float = FPS, width: int = 640, max_s: float = 0.0):
    import cv2

    cap = cv2.VideoCapture(path)
    src = cap.get(cv2.CAP_PROP_FPS) or 25.0
    if src <= 0 or src > 240:
        src = 25.0
    out, i, t_next = [], 0, 0.0
    while True:
        ok, f = cap.read()
        if not ok:
            break
        t = i / src
        i += 1
        if max_s and t > max_s:
            break
        if t + 1e-6 < t_next:
            continue
        t_next += 1.0 / fps
        h, w = f.shape[:2]
        if w != width:
            f = cv2.resize(f, (width, max(1, int(round(h * width / w)))),
                           interpolation=cv2.INTER_AREA)
        g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
        g160 = cv2.resize(g, (160, max(1, int(round(g.shape[0] * 160 / g.shape[1])))),
                          interpolation=cv2.INTER_AREA)
        out.append(Frame(t=t, img=f, gray160=g160, gray=g))
    cap.release()
    return out


def run_model(frames: List[Frame], det) -> None:
    """Boxes once per frame on BOTH model inputs the product can build: the
    plain frame (day) and the night input (fit to 416 + enhanced, exactly
    night.model_input) — so a setting that moves the day/night line sees
    what the product would have seen."""
    from shopbox.night import NIGHT_PRE, enhance, fit_side, frame_stats, is_night

    def run(img):
        if hasattr(det, "detect_all"):
            ppl, veh = det.detect_all(img, score_thr=CACHE_THR, vehicle_thr=0.2)
        else:
            ppl, veh = det.detect(img, score_thr=CACHE_THR), []
        return ([(d.x1, d.y1, d.x2, d.y2, d.score) for d in ppl],
                [(v.x1, v.y1, v.x2, v.y2, v.score) for v in veh])

    for fr in frames:
        fr.spread, fr.luma = frame_stats(fr.img)
        fr.night = bool(is_night(fr.img))
        fr.people, fr.vehicles = run(fr.img)
        fr.people_enh, _ = run(enhance(fit_side(fr.img), NIGHT_PRE))


def is_night_for(fr: Frame, s: Setting) -> bool:
    from shopbox.night import NIGHT_LUMA_MAX

    return fr.spread < s.spread_max or fr.luma < NIGHT_LUMA_MAX


# owner feedback ("not a person") per simulated camera: id(frames) -> [(after_t, box)]
QUIET: Dict[int, List[Tuple[float, tuple]]] = {}
_CUR_CLIP: Dict[str, int] = {"id": 0}


def iou(a, b) -> float:
    x1, y1 = max(a[0], b[0]), max(a[1], b[1])
    x2, y2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    ua = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / ua if ua > 0 else 0.0


def box_ok(b, s: Setting, t: float = 0.0) -> bool:
    if (b[3] - b[1]) < s.min_box_h:
        return False
    if (b[2] - b[0]) * (b[3] - b[1]) > s.max_box_frac:
        return False
    if s.owner_feedback:
        for after, q in QUIET.get(_CUR_CLIP["id"], ()):
            if t > after and iou(b, q) > 0.5:
                return False
    return True


def people_at(fr: Frame, s: Setting) -> list:
    night = is_night_for(fr, s)
    thr = s.night_thr if night else s.day_thr
    src = fr.people_enh if night else fr.people
    return [b for b in src if b[4] >= thr and box_ok(b, s, fr.t)]


# ----------------------------------------------------------------- paths
_MOTION: Dict[Tuple[int, str], List[bool]] = {}


def phone_motion(frames: List[Frame], kind: str) -> List[bool]:
    """The phone's motion decision per frame (does not depend on the person
    setting, so it is computed once per clip and path)."""
    key = (id(frames), kind)
    if key not in _MOTION:
        from shopbox.motion_gate import PhoneMotion

        m = PhoneMotion(pixel=(kind == "phone"))
        _MOTION[key] = [m.feed(f.gray160 if kind == "ipcam" else f.gray) for f in frames]
    return _MOTION[key]


def sim_phone_like(frames: List[Frame], s: Setting, kind: str) -> List[Tuple[float, str]]:
    """ipcam / phone Guard Box loop (see module doc). NightConfirm is the
    phone's rule (guard_box_model.dart NightConfirm = night.NightConfirm)."""
    from shopbox.night import NightConfirm

    moved_at = phone_motion(frames, kind)
    confirm = NightConfirm()
    last_alert = last_check = None
    alerts: List[Tuple[float, str]] = []
    pending = False
    for i, fr in enumerate(frames):
        if not moved_at[i]:
            continue
        t = fr.t
        cool = s.person_cool_s if s.model else s.motion_cool_s
        if last_alert is not None and t - last_alert < cool:
            continue
        may_pending = pending and kind == "phone"
        if last_check is not None and t - last_check < s.check_every_s and not may_pending:
            continue
        last_check = t
        if not s.model:
            alerts.append((t, "motion"))
            last_alert = t
            continue
        boxes = people_at(fr, s)
        ok = confirm.check(bool(boxes), is_night_for(fr, s), t)
        pending = confirm.pending
        recheck = kind == "phone" or s.ipcam_night_recheck
        if not ok and pending and recheck and i + 1 < len(frames):
            nx = frames[i + 1]       # the next picture (~0.33 s later)
            b2 = people_at(nx, s)
            ok = confirm.check(bool(b2), is_night_for(nx, s), nx.t)
            pending = confirm.pending
        if ok and not is_night_for(fr, s) and s.day_confirm > 1:
            j = i
            for _ in range(s.day_confirm - 1):   # the next picture(s) must agree
                j += 1
                if j >= len(frames) or not people_at(frames[j], s):
                    ok = False
                    break
        if ok:
            alerts.append((t, "person_detected"))
            last_alert = t
    return alerts


class CachedDetector:
    """Gives CameraAnalyzer the cached boxes of the frame being processed."""
    name = "yolox_nano"
    available = True

    def __init__(self, setting: Setting):
        self.s = setting
        self.cur: Optional[Frame] = None

    def detect(self, img, score_thr=None):
        from shopbox.person import Detection

        thr = CACHE_THR if score_thr is None else float(score_thr)
        fr = self.cur
        # the analyzer passes the plain frame (day) or the night input
        src = fr.people if img is fr.img or img.shape == fr.img.shape else fr.people_enh
        return [Detection(*b[:4], b[4]) for b in src
                if b[4] >= thr and box_ok(b, self.s, fr.t)]


def sim_shopbox(frames: List[Frame], s: Setting) -> List[Tuple[float, str]]:
    from shopbox import night as N

    keep = N.NIGHT_SPREAD_MAX
    N.NIGHT_SPREAD_MAX = s.spread_max     # read by night.is_night at call time
    try:
        return _sim_shopbox(frames, s)
    finally:
        N.NIGHT_SPREAD_MAX = keep


def _sim_shopbox(frames: List[Frame], s: Setting) -> List[Tuple[float, str]]:
    from shopbox.analyzer import CameraAnalyzer
    from shopbox.config import AppConfig, CameraConfig, DetectionConfig
    from shopbox.cooldown import Cooldown
    from shopbox.person import NullDetector

    cam = CameraConfig.from_dict({"id": "c", "name": "bench", "rtsp_url": "",
                                  "guard": True,
                                  "zones_v2": {"v": 2, "zones": []}})
    app = AppConfig(cameras=[cam])
    cfg = DetectionConfig()
    cfg.person_score, cfg.person_score_night = s.day_thr, s.night_thr
    det = CachedDetector(s) if s.model else NullDetector()
    clock = {"t": 0.0}
    an = CameraAnalyzer(cam, app.hours_for(cam), cfg, det, clock=lambda: clock["t"])
    cool = Cooldown(180.0, clock=lambda: clock["t"])
    base = 1_700_000_000.0
    alerts: List[Tuple[float, str]] = []
    for fr in frames:
        clock["t"] = base + fr.t
        if s.model:
            det.cur = fr
        trig = an.process(fr.img, now=base + fr.t)
        if trig is None:
            continue
        sec = s.person_cool_s if trig.type in PERSON_TYPES else s.motion_cool_s
        if cool.allow(("c", trig.type), sec):
            alerts.append((fr.t, trig.type))
    return alerts


def simulate(frames, s: Setting, path: str):
    return sim_shopbox(frames, s) if path == "shopbox" else sim_phone_like(frames, s, path)


# ----------------------------------------------------------------- scoring
def _inside(t, iv, pre=1.0, post=2.0):
    return any(a - pre <= t <= b + post for a, b in iv)


def fp_boxes(clip, frames, alerts, s: Setting) -> list:
    """What each false alert saw: the strongest box (score, width, height,
    share of the frame) — to find what drives the false alerts."""
    iv = [tuple(x) for x in clip["labels"].get("person") or []]
    out = []
    for t, _ in alerts:
        if _inside(t, iv):
            continue
        f = min(frames, key=lambda x: abs(x.t - t))
        src = f.people_enh if is_night_for(f, s) else f.people
        if src:
            b = max(src, key=lambda x: x[4])
            out.append({"t": round(t, 1), "score": round(b[4], 2), "w": round(b[2] - b[0], 2),
                        "h": round(b[3] - b[1], 2), "area": round((b[2] - b[0]) * (b[3] - b[1]), 2)})
    return out


def score_clip(clip: dict, alerts, dur: float, cool_s: float) -> dict:
    lab = clip["labels"]
    iv = [tuple(x) for x in lab.get("person") or []]
    tp = [t for t, _ in alerts if _inside(t, iv)]
    fp = [t for t, _ in alerts if not _inside(t, iv)]
    found, delays = 0, []
    for a, b in iv:
        inside = [t for t in tp if a - 1.0 <= t <= b + 2.0]
        if inside:
            found += 1
            delays.append(max(0.0, min(inside) - a))
        elif any(a - cool_s <= t < a for t in tp):
            found += 1
    return {"alerts": len(alerts), "tp": len(tp), "fp": len(fp), "visits": len(iv),
            "found": found, "seconds": dur, "fp_times": [round(t, 1) for t in fp],
            "delays": [round(d, 1) for d in delays]}


def detector_pr(clip: dict, frames: List[Frame], s: Setting, kind="person") -> dict:
    """Per-second detector quality (no motion gate / cool-down): a frame is
    positive when a box >= the setting's threshold is present."""
    lab = clip["labels"]
    iv = [tuple(x) for x in lab.get(kind) or []]
    tp = fp = fn = tn = 0
    nxt = 0.0
    for fr in frames:
        if fr.t + 1e-6 < nxt:
            continue
        nxt += 1.0
        # skip the 1-s fuzzy edges of each interval (labels are 1-2 s grained)
        truth = any(a + 1.0 <= fr.t <= b - 1.0 for a, b in iv)
        edge = any(a - 1.0 <= fr.t <= b + 1.0 for a, b in iv) and not truth
        if edge:
            continue
        if kind == "person":
            pred = bool(people_at(fr, s))
        else:
            pred = any(v[4] >= 0.35 for v in fr.vehicles)
        tp += pred and truth
        fp += pred and not truth
        fn += (not pred) and truth
        tn += (not pred) and (not truth)
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn}


def poisson_upper95(k: int) -> float:
    """Exact one-sided 95 % upper bound of a Poisson count (chi-square)."""
    if k == 0:
        return 2.996
    # Wilson-Hilferty approximation of chi2(0.95, 2k+2)/2
    df = 2 * k + 2
    z = 1.6449
    return df * (1 - 2 / (9 * df) + z * math.sqrt(2 / (9 * df))) ** 3 / 2


def aggregate(rows: List[dict]) -> dict:
    tp = sum(r["tp"] for r in rows)
    fp = sum(r["fp"] for r in rows)
    visits = sum(r["visits"] for r in rows)
    found = sum(r["found"] for r in rows)
    sec = sum(r["seconds"] for r in rows) or 1.0
    days = sec / 86400.0
    dl = sorted(d for r in rows for d in r.get("delays", []))
    return {"alerts": tp + fp, "tp": tp, "fp": fp,
            "precision": round(tp / (tp + fp), 3) if tp + fp else None,
            "visits": visits, "found": found,
            "recall": round(found / visits, 3) if visits else None,
            "seconds": round(sec, 1),
            "fp_per_cam_day": round(fp / days, 1),
            "fp_per_cam_day_u95": round(poisson_upper95(fp) / days, 1),
            "first_alert_s_median": dl[len(dl) // 2] if dl else None,
            "first_alert_s_max": dl[-1] if dl else None}


def evaluate(clips, frames_by, setting: Setting, path: str, ids=None):
    per = {}
    for c in clips:
        if ids is not None and c["id"] not in ids:
            continue
        fr = frames_by.get(c["id"])
        if not fr:
            continue
        _CUR_CLIP["id"] = id(fr)
        QUIET.pop(id(fr), None)
        al = simulate(fr, setting, path)
        dur = fr[-1].t + 1.0 / FPS
        cool = setting.person_cool_s if setting.model else setting.motion_cool_s
        if setting.owner_feedback:
            # the owner taps "not a person" on the FIRST false alert; the
            # camera then ignores that same box (IoU > 0.5) from then on.
            iv = [tuple(x) for x in c["labels"].get("person") or []]
            fp = [t for t, _ in al if not _inside(t, iv)]
            if fp:
                f0 = min(fr, key=lambda f: abs(f.t - fp[0]))
                bx = people_at(f0, replace(setting, owner_feedback=False))
                if bx:
                    best = max(bx, key=lambda b: b[4])
                    QUIET[id(fr)] = [(fp[0], tuple(best[:4]))]
                    al = simulate(fr, setting, path)
        per[c["id"]] = score_clip(c, al, dur, cool)
        per[c["id"]]["fp_boxes"] = fp_boxes(c, fr, al, setting)
    return per


def by_scene(clips, per):
    out = {}
    for c in clips:
        if c["id"] in per:
            out.setdefault(c["scene"], []).append(per[c["id"]])
    return {k: aggregate(v) for k, v in sorted(out.items())}


# ----------------------------------------------------------------- tuning
def candidates(base: Setting):
    for d, n, conf, mh, sm in itertools.product((0.40, 0.45, 0.50, 0.55, 0.60),
                                                (0.25, 0.30, 0.35, 0.40, 0.45),
                                                (1, 2), (0.0, 0.05, 0.10),
                                                (10.0, 6.0, 4.0, 2.0)):
        yield replace(base, name="cand", day_thr=d, night_thr=n, day_confirm=conf,
                      min_box_h=mh, spread_max=sm, ipcam_night_recheck=True)


def pick(clips, frames_by, base: Setting, dev_ids) -> Tuple[Setting, list]:
    """On DEV clips only (the two phone paths): keep the settings
    that find at least as many people as the shipped setting, then the
    fewest false alerts (ties: the shipped-closest threshold)."""
    def tot(s):
        # the phone paths (motion cached -> fast); the Shop Box shares the
        # same thresholds and is reported before / after below
        a = {"fp": 0, "found": 0}
        for p in ("ipcam", "phone"):
            g = aggregate(list(evaluate(clips, frames_by, s, p, dev_ids).values()))
            a["fp"] += g["fp"]
            a["found"] += g["found"]
        return a

    ref = tot(replace(base, ipcam_night_recheck=True))
    table = []
    for s in candidates(base):
        r = tot(s)
        table.append((s, r))
    ok = [(s, r) for s, r in table if r["found"] >= ref["found"]]
    ok.sort(key=lambda x: (x[1]["fp"], -x[1]["found"], abs(x[0].day_thr - base.day_thr)
                           + abs(x[0].night_thr - base.night_thr), x[0].day_confirm,
                           x[0].min_box_h, -x[0].spread_max))
    best = ok[0][0] if ok else replace(base, ipcam_night_recheck=True)
    return replace(best, name="after"), [
        {"setting": s.short(), "dev_fp": r["fp"], "dev_found": r["found"]}
        for s, r in sorted(table, key=lambda x: (x[1]["fp"], -x[1]["found"]))[:15]]


# ----------------------------------------------------------------- main
def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--clips", required=True, help="dir with the fetched clips")
    ap.add_argument("--model", required=True)
    ap.add_argument("--out", default="cctv_clips.json")
    ap.add_argument("--only", default="")
    a = ap.parse_args(argv)

    from shopbox.person import load_detector

    det = load_detector(a.model, score_thr=CACHE_THR)
    clips = [c for c in load_clips() if c.get("labels")]
    only = {x for x in a.only.split(",") if x}
    if only:
        clips = [c for c in clips if c["id"] in only]
    frames_by: Dict[str, List[Frame]] = {}
    t0 = time.time()
    for c in clips:
        p = os.path.join(a.clips, local_name(c))
        if not os.path.exists(p):
            print("missing", c["id"])
            continue
        fr = decode(p, max_s=float(c["labels"].get("use_s") or 0))
        run_model(fr, det)
        frames_by[c["id"]] = fr
        sp = sorted(f.spread for f in fr)
        print("decoded %s %-12s %4d frames  night %3d%%  colour spread p10/p50/p90 %.1f/%.1f/%.1f  luma %.0f" % (
            c["id"], c["scene"], len(fr), 100 * sum(f.night for f in fr) / max(1, len(fr)),
            sp[len(sp) // 10], sp[len(sp) // 2], sp[min(len(sp) - 1, len(sp) * 9 // 10)],
            sum(f.luma for f in fr) / max(1, len(fr))))
    print("decode + model: %.0f s" % (time.time() - t0))

    ids = [c["id"] for c in clips if c["id"] in frames_by]
    dev = {i for i in ids if int(i[1:]) % 2 == 1}
    held = {i for i in ids if int(i[1:]) % 2 == 0}
    before = replace(shipped("before"), spread_max=BEFORE_SPREAD_MAX)
    best_dev, sweep = pick(clips, frames_by, before, dev)
    # cctv-accuracy: the SHIPPED change = (1) the IP-camera night re-check
    # (a bug fix) and (2) the grey=IR line moved from 10 to 3 — calibrated on
    # a physical measurement, not on alert counts: every IR clip here has a
    # colour spread of exactly 0.0, grey daylight / rain 3.4-9.8 (see the
    # "decoded" lines). The sweep's best-on-dev setting and two stricter
    # variants are reported next to it so nothing is hidden.
    after = replace(before, name="after", ipcam_night_recheck=True, spread_max=SHIP_SPREAD_MAX,
                    day_confirm=ship_day_confirm())
    variants = {
        "best_on_dev": best_dev,
        "after_without_day_confirm": replace(after, day_confirm=1),
        "after+maxbox0.60": replace(after, max_box_frac=0.60),
        "after+maxbox0.75": replace(after, max_box_frac=0.75),
        "after+owner_feedback": replace(after, owner_feedback=True),
        "after+day0.50": replace(after, day_thr=0.50),
        "after+day0.50+confirm2": replace(after, day_thr=0.50, day_confirm=2),
    }

    report = {"clips": len(ids), "seconds": round(sum(f[-1].t + 1 / FPS for f in frames_by.values()), 1),
              "dev": sorted(dev), "held_out": sorted(held),
              "before": before.short(), "after": after.short(), "sweep_top": sweep,
              "paths": {}}
    for path in ("shopbox", "ipcam", "phone"):
        rp = {}
        for label, s in (("before", before), ("after", after)):
            per_all = evaluate(clips, frames_by, s, path)
            rp[label] = {
                "all": aggregate(list(per_all.values())),
                "held_out": aggregate([v for k, v in per_all.items() if k in held]),
                "dev": aggregate([v for k, v in per_all.items() if k in dev]),
                "by_scene": by_scene(clips, per_all),
                "per_clip": per_all,
            }
        report["paths"][path] = rp
    report["variants"] = {}
    for vn, vs in variants.items():
        report["variants"][vn] = {"setting": vs.short(), **{
            p: {part: aggregate([v for k, v in evaluate(clips, frames_by, vs, p).items()
                                 if ids_part is None or k in ids_part])
                for part, ids_part in (("all", None), ("held_out", held))}
            for p in ("shopbox", "ipcam", "phone")}}
    # motion-only fallback (model could not load / old phone): what it costs
    mo = replace(before, name="motion_only", model=False)
    report["motion_only"] = {p: aggregate(list(evaluate(clips, frames_by, mo, p).values()))
                             for p in ("shopbox", "ipcam", "phone")}
    # detector-only per-second quality (no gate / no cool-down)
    for label, s in (("before", before), ("after", after)):
        tot = {"tp": 0, "fp": 0, "fn": 0, "tn": 0}
        vt = {"tp": 0, "fp": 0, "fn": 0, "tn": 0}
        for c in clips:
            if c["id"] not in frames_by:
                continue
            r = detector_pr(c, frames_by[c["id"]], s)
            for k in tot:
                tot[k] += r[k]
            if c["labels"].get("vehicle") is not None:
                rv = detector_pr(c, frames_by[c["id"]], s, kind="vehicle")
                for k in vt:
                    vt[k] += rv[k]
        report["detector_%s" % label] = tot
        report["vehicle_frames"] = vt

    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=1)

    print("\nclips %d, %.1f min; dev %d / held-out %d" % (
        len(ids), report["seconds"] / 60, len(dev), len(held)))
    print("before: %s\nafter : %s" % (before.short(), after.short()))
    for path, rp in report["paths"].items():
        for label in ("before", "after"):
            for part in ("held_out", "all"):
                g = rp[label][part]
                print("%-7s %-6s %-8s alerts %3d  precision %-5s  recall %-5s (%d/%d visits)"
                      "  false/cam-day %6.1f (95%% up %6.1f)" % (
                          path, label, part, g["alerts"], g["precision"], g["recall"],
                          g["found"], g["visits"], g["fp_per_cam_day"], g["fp_per_cam_day_u95"]))
        for sc, g in rp["after"]["by_scene"].items():
            b = rp["before"]["by_scene"][sc]
            print("    %-13s false %3d -> %3d   found %d/%d -> %d/%d" % (
                sc, b["fp"], g["fp"], b["found"], b["visits"], g["found"], g["visits"]))
    for vn, v in report["variants"].items():
        print("variant %-24s %s" % (vn, v["setting"]))
        for p in ("shopbox", "ipcam", "phone"):
            for part in ("all", "held_out"):
                g = v[p][part]
                print("    %-7s %-8s alerts %d precision %s recall %s (%d/%d) false %d  false/cam-day %s (95%% up %s)" % (
                    p, part, g["alerts"], g["precision"], g["recall"], g["found"], g["visits"], g["fp"],
                    g["fp_per_cam_day"], g["fp_per_cam_day_u95"]))
    for path in ("shopbox", "ipcam", "phone"):
        held_scene = by_scene([c for c in clips if c["id"] in held],
                              {k: v for k, v in report["paths"][path]["after"]["per_clip"].items() if k in held})
        print("HELD-OUT per scene, %s (after): %s" % (path, json.dumps(
            {k: [v["fp"], "%d/%d" % (v["found"], v["visits"]), round(v["seconds"] / 60, 1)]
             for k, v in held_scene.items()})))
        fpb = {k: v["fp_boxes"] for k, v in report["paths"][path]["after"]["per_clip"].items() if v.get("fp_boxes")}
        print("false alerts (after), %s: %s" % (path, json.dumps(fpb)))
    print("motion-only fallback:", json.dumps(report["motion_only"]))
    print("detector per second before:", report["detector_before"],
          "after:", report["detector_after"], "vehicles:", report["vehicle_frames"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
