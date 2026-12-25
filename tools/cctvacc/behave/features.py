"""cctv-b: the HEAVY pass of the behaviour bench (CI only). Every clip is
decoded once and everything the alert rules need is cached as small JSON,
so the rules (evaluate.py) replay exactly what the product would have seen
and a threshold sweep costs nothing:

  per sampled frame
    t, luma / colour spread, night (shopbox.night.is_night, the shipped rule)
    p   person boxes of the shipped YOLOX-Nano (score >= 0.10), plain input
    pe  person boxes on the night input (night.model_input), night frames only
    e   per person box (score >= 0.25): motion energy vs the previous sampled
        frame (mean |diff| of the 640-px grey inside the box, the share of
        its pixels that changed by > 25, the upper half's mean)
    f   per such box: optical-flow magnitude / box height, flow coherence,
        change of flow magnitude vs the previous frame; fg = the whole
        picture's mean flow (camera / bus shake)
    e2  the same vs the frame two samples back (~0.33 s = the Shop Box's
        3 fps analysis) - the fight rule's input as shipped
    k   RTMPose-t keypoints (17 COCO points, normalised x, y, score) of the
        larger person boxes - the hand-in-pocket rule's input
    m   (MEVA, 3-fps frames) the Shop Box MotionDetector result exactly as
        CameraAnalyzer.process computes it: motion, warming_up, scene_change
    pz  (MEVA, 3-fps frames) person boxes of the restricted zone's zoomed
        crop (analyzer.zone_crop), full-frame coordinates
    pt  (MEVA, once a second) person boxes of the 2 x 2 overlapping tiles
        (analyzer.tile_boxes) for crowd counting; 6th number = the tile
        (0, 1 = the top row)
    pf  (MEVA, once a second) cctv-c: person boxes of the 3 small tiles
        across the top band (zoomtile.far_boxes) - far people
    pm  (MEVA, 3-fps frames) cctv-c: the PHONE camera's motion decision
        (motion_gate.PhoneMotion = shop_motion.dart MotionDetector.feedGrid
        with the pixel check) on the same frames - the phone replay
    g   (MEVA) the HUMAN person boxes of Kitware's KPF tracks at that frame
    dk  (MEVA, every 12th frame) simulated low light: person boxes on the
        darkened frame for each night pre-processing candidate

Frame rates: MEVA 6 fps (re-encoded so), shoplifting 6 fps, bus clips every
4th frame of 25 fps (6.25 fps) - the fight / pocket rules run at ~6 fps on
the box while two or more people are close (see shopbox/behave.py).

    python tools/cctvacc/behave/features.py --items items.json --out feats/
"""
from __future__ import annotations

import argparse
import gzip
import json
import math
import os
import re
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "edge", "shopbox"))
sys.path.insert(0, HERE)

CACHE_THR = 0.10
POSE_MIN_SCORE = 0.30
POSE_MIN_H = 0.12           # share of the frame height
POSE_MAX_BOXES = 6
DARK_EVERY = 12             # MEVA: one low-light probe frame every 2 s
DARK_LEVELS = {"dim": (0.30, 3.0), "dark": (0.14, 4.0), "vdark": (0.07, 5.0)}
DARK_PRES = ("none", "clahe", "gamma", "clahe3", "blur_clahe")
TARGET_FPS = 6.0


def _energy_min():
    from shopbox.behave import ENERGY_MIN_SCORE_DEFAULT

    return ENERGY_MIN_SCORE_DEFAULT


ENERGY_MIN_SCORE = _energy_min()


def r4(v):
    return round(float(v), 4)


# ------------------------------------------------------------------ pose
class Pose:
    """RTMPose-t (Apache-2.0) top-down on person boxes, CPU onnxruntime."""
    W, H = 192, 256
    MEAN = np.array([123.675, 116.28, 103.53], np.float32)
    STD = np.array([58.395, 57.12, 57.375], np.float32)

    def __init__(self, path: str):
        import onnxruntime as ort

        o = ort.SessionOptions()
        o.intra_op_num_threads = 2
        self.s = ort.InferenceSession(path, sess_options=o, providers=["CPUExecutionProvider"])
        self.inp = self.s.get_inputs()[0].name

    def run(self, img, boxes):
        """boxes: normalised [x1,y1,x2,y2] -> list of 17 x [x, y, score] (normalised)."""
        import cv2

        if not boxes:
            return []
        h, w = img.shape[:2]
        crops, mats = [], []
        for b in boxes:
            x1, y1, x2, y2 = b[0] * w, b[1] * h, b[2] * w, b[3] * h
            cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
            bw, bh = max(2.0, x2 - x1), max(2.0, y2 - y1)
            if bw / bh > self.W / self.H:
                bh = bw * self.H / self.W
            else:
                bw = bh * self.W / self.H
            bw, bh = bw * 1.25, bh * 1.25
            sx = self.W / bw
            m = np.array([[sx, 0, self.W / 2 - cx * sx], [0, sx, self.H / 2 - cy * sx]], np.float32)
            c = cv2.warpAffine(img, m, (self.W, self.H), flags=cv2.INTER_LINEAR,
                               borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0))
            c = (c[..., ::-1].astype(np.float32) - self.MEAN) / self.STD
            crops.append(c.transpose(2, 0, 1))
            mats.append((sx, cx, cy))
        sx_out, sy_out = self.s.run(None, {self.inp: np.stack(crops).astype(np.float32)})
        out = []
        for i, (sx, cx, cy) in enumerate(mats):
            px = sx_out[i].argmax(-1) / 2.0
            py = sy_out[i].argmax(-1) / 2.0
            sc = np.minimum(sx_out[i].max(-1), sy_out[i].max(-1))
            kp = []
            for j in range(17):
                X = (px[j] - self.W / 2) / sx + cx
                Y = (py[j] - self.H / 2) / sx + cy
                kp.append([round(X / w, 3), round(Y / h, 3), round(float(sc[j]), 2)])
            out.append(kp)
        return out


# ------------------------------------------------------------------ MEVA GT
_GEOM = re.compile(r"id1:\s*(\d+).*?ts0:\s*(\d+).*?g0:\s*(\d+) (\d+) (\d+) (\d+)")


def meva_gt(item, w0, h0):
    """frame index (30 fps) -> [[x1,y1,x2,y2,track]] normalised, persons only."""
    persons = set()
    with open(item["ann"]["types"], encoding="utf-8") as f:
        for line in f:
            m = re.search(r"id1:\s*(\d+).*cset3:\s*\{\s*'?(\w+)'?", line)
            if m and m.group(2) == "person":
                persons.add(m.group(1))
    tracks, by_frame = {}, {}
    with open(item["ann"]["geom"], encoding="utf-8") as f:
        for line in f:
            m = _GEOM.search(line)
            if not m or m.group(1) not in persons:
                continue
            tid = tracks.setdefault(m.group(1), len(tracks))
            fr = int(m.group(2))
            x1, y1, x2, y2 = (int(m.group(k)) for k in (3, 4, 5, 6))
            by_frame.setdefault(fr, []).append([r4(x1 / w0), r4(y1 / h0), r4(x2 / w0),
                                                r4(y2 / h0), tid])
    return by_frame


def meva_acts(item):
    import yaml

    out = []
    with open(item["ann"]["activities"], encoding="utf-8") as f:
        for line in f:
            if "act2" not in line:
                continue
            try:
                d = yaml.safe_load(line)
                a = d[0]["act"] if isinstance(d, list) else d["act"]
                name = list(a["act2"].keys())[0]
                ts = a["timespan"][0]["tsr0"]
                out.append([name, int(ts[0]), int(ts[1])])
            except Exception:  # noqa: BLE001 — one odd line never stops the bench
                continue
    return out


# ------------------------------------------------------------------ helpers
def darken(img, k, sigma, rng):
    f = img.astype(np.float32) * k + rng.normal(0.0, sigma, img.shape).astype(np.float32)
    return np.clip(f, 0, 255).astype(np.uint8)


def pre_variant(img, pre):
    from shopbox import night as N

    fit = N.fit_side(img)
    if pre == "none":
        return fit
    if pre == "clahe":
        return N.enhance(fit, "clahe")
    if pre == "gamma":
        return N.enhance(fit, "gamma")
    if pre == "clahe3":
        keep = N.NIGHT_CLAHE_CLIP
        N.NIGHT_CLAHE_CLIP = 3.0
        try:
            return N.enhance(fit, "clahe")
        finally:
            N.NIGHT_CLAHE_CLIP = keep
    if pre == "blur_clahe":
        return N.enhance(fit, "blur_clahe")
    raise ValueError(pre)


def boxes_of(det, img):
    return [[r4(d.x1), r4(d.y1), r4(d.x2), r4(d.y2), round(d.score, 3)]
            for d in det.detect(img, score_thr=CACHE_THR)]


def energy(g, prev, b):
    h, w = g.shape
    x1, y1 = int(b[0] * w), int(b[1] * h)
    x2, y2 = max(x1 + 2, int(b[2] * w)), max(y1 + 2, int(b[3] * h))
    a = g[y1:y2, x1:x2].astype(np.int16)
    p = prev[y1:y2, x1:x2].astype(np.int16)
    if a.size == 0 or a.shape != p.shape:
        return [0.0, 0.0, 0.0]
    d = np.abs(a - p)
    up = d[: max(1, d.shape[0] // 2)]
    return [round(float(d.mean()), 2), round(float((d > 25).mean()), 3),
            round(float(up.mean()), 2)]


FLOW_W = 320


def flow_feats(g, prev, boxes, prev_mag):
    """cctv-b fight cue (Farneback optical flow on the 320-px grey, ~6 fps):
    per box [mean |flow| / box height, coherence = |mean vector| / mean |flow|
    (1 = everything moves one way, like walking or the bus swaying; low =
    limbs flailing in many directions), mean |change of |flow|| vs the
    previous frame (the 'violent flows' cue)]; plus the whole picture's
    mean |flow|. Returns (per-box list, global mean, this frame's magnitude)."""
    import cv2

    h, w = g.shape
    sw, sh = FLOW_W, max(2, int(round(h * FLOW_W / w)))
    a = cv2.resize(prev, (sw, sh), interpolation=cv2.INTER_AREA)
    b = cv2.resize(g, (sw, sh), interpolation=cv2.INTER_AREA)
    fl = cv2.calcOpticalFlowFarneback(a, b, None, 0.5, 2, 13, 2, 5, 1.1, 0)
    mag = np.hypot(fl[..., 0], fl[..., 1])
    out = []
    for bx in boxes:
        x1, y1 = int(bx[0] * sw), int(bx[1] * sh)
        x2, y2 = max(x1 + 2, int(bx[2] * sw)), max(y1 + 2, int(bx[3] * sh))
        m = mag[y1:y2, x1:x2]
        if m.size == 0:
            out.append([0.0, 0.0, 0.0])
            continue
        bh = max(2.0, (y2 - y1))
        mm = float(m.mean())
        vx, vy = float(fl[y1:y2, x1:x2, 0].mean()), float(fl[y1:y2, x1:x2, 1].mean())
        coh = math.hypot(vx, vy) / mm if mm > 1e-6 else 0.0
        ch = float(np.abs(m - prev_mag[y1:y2, x1:x2]).mean()) if prev_mag is not None else 0.0
        out.append([round(mm / bh, 4), round(coh, 3), round(ch / bh, 4)])
    return out, round(float(mag.mean()), 3), mag


def frames_of(path, item):
    """Yield (t, frame) at ~TARGET_FPS (bus: every 4th frame)."""
    import cv2

    cap = cv2.VideoCapture(path)
    src = cap.get(cv2.CAP_PROP_FPS) or 25.0
    if src <= 0 or src > 240:
        src = 25.0
    i, nxt = 0, 0.0
    step = 1.0 / TARGET_FPS
    while True:
        ok, f = cap.read()
        if not ok:
            break
        t = i / src
        i += 1
        if item["set"] == "bus":
            if (i - 1) % 4:
                continue
        elif t + 1e-6 < nxt:
            continue
        nxt += step
        h, w = f.shape[:2]
        if w > 640:
            f = cv2.resize(f, (640, max(1, int(round(h * 640 / w)))), interpolation=cv2.INTER_AREA)
        yield t, f
    cap.release()


# ------------------------------------------------------------------ main pass
def process(item, det, pose, out_dir):
    import cv2
    from shopbox import night as N
    from shopbox.analyzer import downscale
    from shopbox.motion import MotionDetector
    from shopbox.config import DetectionConfig

    t0 = time.time()
    meva = item["set"] == "meva"
    gt = {}
    if meva:
        gt = meva_gt(item, item.get("w") or 1920, item.get("h") or 1072)
    motion = MotionDetector(min_area_frac=DetectionConfig().motion_min_area_frac) if meva else None
    from shopbox.motion_gate import PhoneMotion

    pmotion = PhoneMotion(pixel=True) if meva else None
    zone = None
    if meva and gt:
        from gtzone import pick_zone

        zone = pick_zone([gt.get(f, []) for f in range(0, max(gt) + 1, 10)])
    rng = np.random.default_rng(7)
    rows, prev, prev2, k = [], None, None, 0
    prev_mag = None
    for t, f in frames_of(item["path"], item):
        g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
        spread, luma = N.frame_stats(f)
        night = bool(N.is_night(f))
        row = {"t": round(t, 3), "sp": round(float(spread), 2), "l": round(float(luma), 1),
               "n": night}
        row["p"] = boxes_of(det, f)
        if night:
            img, _ = N.model_input(f)
            row["pe"] = boxes_of(det, img)
        src = row["pe"] if night else row["p"]
        strong = [b for b in src if b[4] >= ENERGY_MIN_SCORE]
        if prev is not None:
            row["e"] = [energy(g, prev, b) for b in strong]
            row["f"], row["fg"], prev_mag = flow_feats(g, prev, strong, prev_mag)
        if prev2 is not None:            # ~0.33 s back = the Shop Box's 3 fps
            row["e2"] = [energy(g, prev2, b) for b in strong]
        big = sorted([b for b in strong if b[4] >= POSE_MIN_SCORE and b[3] - b[1] >= POSE_MIN_H],
                     key=lambda b: -(b[3] - b[1]))[:POSE_MAX_BOXES]
        if pose is not None and big and (not meva or k % 2 == 0):
            row["k"] = {str(strong.index(b)): kp for b, kp in zip(big, pose.run(f, big))}
        if meva:
            if k % 2 == 0:            # the Shop Box analyses 3 fps
                m = motion.update(downscale(f, 640), None)
                row["m"] = [int(m.motion), int(m.warming_up), int(m.scene_change),
                            round(float(m.changed_frac), 4)]
                row["pm"] = int(bool(pmotion.feed(g)))
            fr30 = int(round(t * 30.0))
            row["g"] = gt.get(fr30) or gt.get(fr30 + 1) or gt.get(fr30 - 1) or []
            if k % 6 == 0:                # crowd tiles (analyzer.tile_boxes), once a second
                from shopbox.zoomtile import far_boxes, tile_boxes

                row["pt"] = [[r4(b[0]), r4(b[1]), r4(b[2]), r4(b[3]), round(b[4], 3), b[5]]
                             for b in tile_boxes(det, f, CACHE_THR)]
                row["pf"] = [[r4(b[0]), r4(b[1]), r4(b[2]), r4(b[3]), round(b[4], 3), b[5]]
                             for b in far_boxes(det, f, CACHE_THR)]
            if zone and k % 2 == 0:       # the restricted zone's zoomed second look
                from shopbox.zoomtile import zone_crop

                crop, (cx1, cy1, cx2, cy2) = zone_crop(f, zone)
                img, _ = N.model_input(crop)
                sx, sy = cx2 - cx1, cy2 - cy1
                row["pz"] = [[r4(cx1 + b[0] * sx), r4(cy1 + b[1] * sy), r4(cx1 + b[2] * sx),
                              r4(cy1 + b[3] * sy), b[4]] for b in boxes_of(det, img)]
            if k % DARK_EVERY == 0:
                dk = {}
                for lvl, (kk, sig) in DARK_LEVELS.items():
                    d = darken(f, kk, sig, rng)
                    dk[lvl] = {"l": round(float(N.frame_stats(d)[1]), 1),
                               **{pre: boxes_of(det, pre_variant(d, pre)) for pre in DARK_PRES}}
                row["dk"] = dk
        rows.append(row)
        prev2, prev = prev, g
        k += 1
    doc = {"id": item["id"], "set": item["set"], "label": item.get("label", ""),
           "split": item["split"], "frames": rows}
    if meva:
        doc["acts"] = meva_acts(item)
        doc["zone"] = zone
    name = item["id"].replace("/", "__") + ".json.gz"
    with gzip.open(os.path.join(out_dir, name), "wt", encoding="utf-8") as fh:
        json.dump(doc, fh, separators=(",", ":"))
    return len(rows), time.time() - t0


def main(argv=None) -> int:
    from shopbox.person import YoloxPersonDetector

    ap = argparse.ArgumentParser()
    ap.add_argument("--items", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--pose", default="")
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    with open(a.items, encoding="utf-8") as f:
        items = json.load(f)
    if a.limit:
        items = items[: a.limit]
    det = YoloxPersonDetector(a.model, score_thr=CACHE_THR, threads=2)
    pose = Pose(a.pose) if a.pose else None
    t0, nfr = time.time(), 0
    for i, it in enumerate(items):
        try:
            n, dt = process(it, det, pose, a.out)
        except Exception as e:  # noqa: BLE001 — report, keep going
            print("FAILED %s: %s" % (it["id"], e), flush=True)
            continue
        nfr += n
        if i % 25 == 0 or it["set"] == "meva":
            print("%4d/%d %s %d frames %.1fs (total %.0fs)" % (i + 1, len(items), it["id"], n, dt,
                                                                time.time() - t0), flush=True)
    print("features: %d items, %d frames, %.0f s" % (len(items), nfr, time.time() - t0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
