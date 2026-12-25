"""cctv-c: the Shop Box's FIGHT check (review label "possible scuffle") —
the cctv-b bench model moved into the edge client: an optical-flow gate and
the X3D-XS video model (ONNX, onnxruntime CPU), mixed by the small logistic
heads fit on the Bus Violence DEVELOPMENT half (tools/cctvacc/behave/learn.py,
exported by evaluate.py --fight-head as fight_head.json).

Per analysed frame (~6 a second; the bench's rate):
  1. person boxes (the Shop Box's YOLOX-Nano, any score >= 0.10)
  2. motion energy + Farneback optical flow on the 320-px grey around the
     people (the same maths as tools/cctvacc/behave/features.py)
Every STEP_S seconds, on the last SPAN_S seconds (a "window"):
  3. the flow head scores the window (cheap); below the gate -> stop here
  4. otherwise X3D-XS runs once on 4 frames of the window (the people's
     crop, made square, 182 px) -> the X3D head
  5. mean of the two heads >= the threshold -> {"type": "fight"}, then quiet
     for QUIET_S.

The LABEL stays OFF in the product (cctv_thresholds.json behave.fight
.enabled = false) until the lower 95 % bound of its measured precision
reaches behave.bar_precision; nothing here is wired into the analyzer loop
while it is off. `python -m shopbox.fight cost|bench` = the CI measurements
(cctv-behave.yml fight-edge / fight-cost).
"""
from __future__ import annotations

import json
import math
import os
import time
from typing import List, Optional, Sequence

import numpy as np

SIDE = 182                   # X3D-XS input (x3d_feats.SIDE)
SPAN_S = 1.6                 # a window: 4 frames over 1.6 s
STEP_S = 2.0                 # one window every 2 s
MEAN = np.array([0.45, 0.45, 0.45], np.float32)
STD = np.array([0.225, 0.225, 0.225], np.float32)
FLOW_W = 320
ENERGY_MIN_SCORE = 0.25      # behave.ENERGY_MIN_SCORE_DEFAULT
CROP_SCORE = 0.35            # x3d_feats: boxes of the window's middle frame
QUIET_S = 60.0
HERE = os.path.dirname(os.path.abspath(__file__))
HEAD_PATH = os.path.join(HERE, "fight_head.json")


# ------------------------------------------------------------------ cues
def energy(g, prev, b) -> list:
    """= features.energy: [mean |diff|, share > 25, upper half's mean]."""
    h, w = g.shape
    x1, y1 = int(b[0] * w), int(b[1] * h)
    x2, y2 = max(x1 + 2, int(b[2] * w)), max(y1 + 2, int(b[3] * h))
    a = g[y1:y2, x1:x2].astype(np.int16)
    p = prev[y1:y2, x1:x2].astype(np.int16)
    if a.size == 0 or a.shape != p.shape:
        return [0.0, 0.0, 0.0]
    d = np.abs(a - p)
    up = d[: max(1, d.shape[0] // 2)]
    return [round(float(d.mean()), 2), round(float((d > 25).mean()), 3), round(float(up.mean()), 2)]


def flow_feats(g, prev, boxes, prev_mag):
    """= features.flow_feats (Farneback on the 320-px grey): per box
    [|flow| / box height, coherence, |change of |flow|| / box height], the
    picture's mean |flow|, this frame's magnitude."""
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


def _iou(a, b) -> float:
    x1, y1 = max(a[0], b[0]), max(a[1], b[1])
    x2, y2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / u if u > 0 else 0.0


def flow_frame(f) -> np.ndarray:
    """= learn.flow_frame: 12 flow / motion cues of one frame row."""
    from .behave import close_pair

    bs = [b for b in f["p"] if b[4] >= 0.25]
    e = f.get("e") or []
    fl = f.get("f") or []
    strong = [i for i, b in enumerate(bs) if b[4] >= 0.35 and i < len(fl)]
    x = np.zeros(12)
    x[0] = f.get("fg", 0.0)
    if strong:
        x[1] = max(fl[i][0] for i in strong)
        x[2] = min(fl[i][1] for i in strong)
        x[3] = max(fl[i][2] for i in strong)
        x[4] = float(np.mean([fl[i][0] for i in strong]))
        x[5] = max((e[i][1] for i in strong if i < len(e)), default=0.0)
        x[6] = max(fl[i][0] * (1 - fl[i][1]) for i in strong)
        x[7] = max(fl[i][2] * (1 - fl[i][1]) for i in strong)
    for n, i in enumerate(strong):
        for j in strong[n + 1:]:
            if not close_pair(bs[i], bs[j], 0.5, 0.4):
                continue
            x[8] = max(x[8], min(fl[i][0], fl[j][0]))
            x[9] = max(x[9], min(fl[i][0] * (1 - fl[i][1]), fl[j][0] * (1 - fl[j][1])))
            x[10] = max(x[10], min(fl[i][2], fl[j][2]))
            x[11] = max(x[11], _iou(bs[i], bs[j]))
    return x


def flow_vec(rows) -> np.ndarray:
    """= learn.flow_vec: max and mean of the frame cues over a window."""
    F = [flow_frame(f) for f in rows if "f" in f]
    if not F:
        return np.zeros(24)
    F = np.array(F)
    return np.concatenate([F.max(0), F.mean(0)])


# ------------------------------------------------------------------ X3D input
def crop_box(boxes, w, h):
    """= x3d_feats.crop_box: the union of the boxes, grown 20 %, square."""
    if not boxes:
        return None
    x1 = min(b[0] for b in boxes); y1 = min(b[1] for b in boxes)
    x2 = max(b[2] for b in boxes); y2 = max(b[3] for b in boxes)
    cx, cy = (x1 + x2) / 2 * w, (y1 + y2) / 2 * h
    s = max((x2 - x1) * w, (y2 - y1) * h) * 1.2
    s = max(s, 64.0)
    return cx - s / 2, cy - s / 2, cx + s / 2, cy + s / 2


def clip_tensor(frames, box) -> np.ndarray:
    """= x3d_feats.clip_tensor: 1 x 3 x T x 182 x 182 float32."""
    import cv2

    out = []
    for f in frames:
        h, w = f.shape[:2]
        if box is None:
            s = min(h, w)
            x1, y1 = (w - s) / 2, (h - s) / 2
            bx = (x1, y1, x1 + s, y1 + s)
        else:
            bx = box
        sx = SIDE / (bx[2] - bx[0])
        m = np.array([[sx, 0, -bx[0] * sx], [0, sx, -bx[1] * sx]], np.float32)
        c = cv2.warpAffine(f, m, (SIDE, SIDE), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
        c = (c[..., ::-1].astype(np.float32) / 255.0 - MEAN) / STD
        out.append(c)
    return np.stack(out).transpose(3, 0, 1, 2)[None].astype(np.float32)


# ------------------------------------------------------------------ models
class _LR:
    def __init__(self, d: dict):
        self.mu = np.array(d["mu"], float)
        self.sd = np.array(d["sd"], float)
        self.w = np.array(d["w"], float)
        self.b = float(d["b"])

    def __call__(self, x) -> float:
        z = float(((np.asarray(x, float) - self.mu) / self.sd) @ self.w + self.b)
        return 1.0 / (1.0 + math.exp(-max(-60.0, min(60.0, z))))


class FightHead:
    """The two logistic heads + the decision threshold + the flow gate."""

    def __init__(self, d: dict):
        self.cue = _LR(d["cue"])
        self.x3d = _LR(d["x3d"])
        self.thr = float(d["thr"])
        self.gate = float(d.get("gate", 0.0))
        self.meta = {k: v for k, v in d.items() if k not in ("cue", "x3d")}

    @classmethod
    def load(cls, path: str = HEAD_PATH) -> Optional["FightHead"]:
        try:
            with open(path, encoding="utf-8") as f:
                return cls(json.load(f))
        except (OSError, ValueError, KeyError):
            return None


class X3DOnnx:
    def __init__(self, path: str, threads: int = 2):
        import onnxruntime as ort

        o = ort.SessionOptions()
        o.intra_op_num_threads = threads
        self.s = ort.InferenceSession(path, sess_options=o, providers=["CPUExecutionProvider"])
        self.inp = self.s.get_inputs()[0].name

    def logits(self, x) -> np.ndarray:
        lg = self.s.run(None, {self.inp: x})[0][0].astype(np.float64)
        if lg.min() >= 0 and abs(lg.sum() - 1.0) < 1e-3:   # the head ends in softmax
            lg = np.log(lg + 1e-8)
        return np.round(lg, 2)                            # = the bench's cached precision


# ------------------------------------------------------------------ the watch
class FightWatch:
    """Feed every analysed frame; returns {"type": "fight", ...} or None.
    `stats` keeps the cost: ms of the flow step per frame, X3D runs and ms."""

    def __init__(self, head: FightHead, x3d: Optional[X3DOnnx], span: float = SPAN_S,
                 step: float = STEP_S, gate: Optional[float] = None):
        self.head, self.x3d = head, x3d
        self.span, self.step_s = span, step
        self.gate = head.gate if gate is None else gate
        self.prev = None
        self.prev_mag = None
        self.rows: List[dict] = []
        self.frames: List[tuple] = []
        self.next_win: Optional[float] = None
        self.quiet_until = -1e9
        self.stats = {"frames": 0, "flow_ms": 0.0, "windows": 0, "gated_out": 0,
                      "x3d_runs": 0, "x3d_ms": 0.0, "scores": []}

    def step(self, t: float, frame, boxes: Sequence[Sequence[float]]) -> Optional[dict]:
        import cv2

        t0 = time.perf_counter()
        g = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        strong = [list(b) for b in boxes if b[4] >= ENERGY_MIN_SCORE]
        row = {"t": t, "p": [list(b) for b in boxes]}
        if self.prev is not None and self.prev.shape == g.shape:
            row["e"] = [energy(g, self.prev, b) for b in strong]
            row["f"], row["fg"], self.prev_mag = flow_feats(g, self.prev, strong, self.prev_mag)
        self.prev = g
        self.stats["frames"] += 1
        self.stats["flow_ms"] += (time.perf_counter() - t0) * 1000.0
        self.rows.append(row)
        self.frames.append((t, frame, [b for b in boxes if b[4] >= CROP_SCORE]))
        keep = t - self.span - 1e-6
        self.rows = [r for r in self.rows if r["t"] > keep]
        self.frames = [f for f in self.frames if f[0] > keep]
        if self.next_win is None:
            self.next_win = t + self.span
        if t + 1e-6 < self.next_win:
            return None
        self.next_win = t + self.step_s
        return self._window(t)

    def _window(self, t: float) -> Optional[dict]:
        self.stats["windows"] += 1
        if len(self.rows) < 3:
            return None
        c = self.head.cue(flow_vec(self.rows))
        if c < self.gate or self.x3d is None:
            self.stats["gated_out"] += 1
            return None
        idx = np.linspace(0, len(self.frames) - 1, 4).round().astype(int)
        mid = self.frames[idx[len(idx) // 2]]
        h, w = mid[1].shape[:2]
        x = clip_tensor([self.frames[j][1] for j in idx], crop_box(mid[2], w, h))
        t0 = time.perf_counter()
        k = self.head.x3d(self.x3d.logits(x))
        self.stats["x3d_runs"] += 1
        self.stats["x3d_ms"] += (time.perf_counter() - t0) * 1000.0
        s = (c + k) / 2.0
        self.stats["scores"].append(round(s, 4))
        if s >= self.head.thr and t >= self.quiet_until:
            self.quiet_until = t + QUIET_S
            return {"type": "fight", "score": round(s, 3)}
        return None


# ------------------------------------------------------------------ CI tools
def _frames_of(path, bus: bool, fps: float = 6.0):
    """= features.frames_of: ~6 fps (bus: every 4th frame), 640 px wide."""
    import cv2

    cap = cv2.VideoCapture(path)
    src = cap.get(cv2.CAP_PROP_FPS) or 25.0
    if src <= 0 or src > 240:
        src = 25.0
    i, nxt = 0, 0.0
    while True:
        ok, f = cap.read()
        if not ok:
            break
        t = i / src
        i += 1
        if bus:
            if (i - 1) % 4:
                continue
        elif t + 1e-6 < nxt:
            continue
        nxt += 1.0 / fps
        h, w = f.shape[:2]
        if w > 640:
            f = cv2.resize(f, (640, max(1, int(round(h * 640 / w)))), interpolation=cv2.INTER_AREA)
        yield t, f
    cap.release()


def _wilson(k: int, n: int):
    if n == 0:
        return [0.0, 1.0]
    z = 1.96
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    r = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return [round(max(0.0, (c - r) / d), 3), round(min(1.0, (c + r) / d), 3)]


def bench(items_path: str, onnx: str, head_path: str, yolox: str, out: str, split: str = "held",
          configs: str = "") -> dict:
    """The edge path on real clips: bus clips of `split` (clip fired = any
    alert) + MEVA (false alerts per camera-hour); per-frame cost. `configs`
    = "span:gate,..." (default: the shipped SPAN_S and the head's gate);
    every config sees the same frames and person boxes."""
    from .person import YoloxPersonDetector

    items = json.load(open(items_path, encoding="utf-8"))
    head = FightHead.load(head_path)
    x3d = X3DOnnx(onnx)
    det = YoloxPersonDetector(yolox, score_thr=0.10, threads=2)
    cfgs = []
    for c in (configs or "%g:%g" % (SPAN_S, head.gate)).split(","):
        sp, g = c.split(":")
        cfgs.append((c, float(sp), float(g)))
    acc = {c[0]: {"tp": 0, "fp": 0, "fn": 0, "tn": 0, "meva": [], "frames": 0, "flow_ms": 0.0,
                  "windows": 0, "gated_out": 0, "x3d_runs": 0, "x3d_ms": 0.0} for c in cfgs}
    meva_s, det_ms, n_frames, video_s = 0.0, 0.0, 0, 0.0
    t_start = time.time()
    for n, it in enumerate(items):
        bus = it["set"] == "bus"
        if bus and it.get("split") != split:
            continue
        ws = {name: FightWatch(head, x3d, span=sp, gate=g) for name, sp, g in cfgs}
        fired = {name: [] for name in ws}
        last_t = 0.0
        for t, f in _frames_of(it["path"], bus):
            t0 = time.perf_counter()
            boxes = [[d.x1, d.y1, d.x2, d.y2, d.score] for d in det.detect(f, score_thr=0.10)]
            det_ms += (time.perf_counter() - t0) * 1000.0
            n_frames += 1
            for name, w in ws.items():
                if w.step(t, f, boxes):
                    fired[name].append(round(t, 1))
            last_t = t
        video_s += last_t
        for name, w in ws.items():
            # a clip shorter than the window: one window on what there is
            # (the bench's clip-level look); never happens on a live camera
            if w.stats["windows"] == 0 and w.rows:
                if w._window(last_t):
                    fired[name].append(round(last_t, 1))
        if not bus:
            meva_s += last_t
        for name, w in ws.items():
            a = acc[name]
            for k in ("frames", "flow_ms", "windows", "gated_out", "x3d_runs", "x3d_ms"):
                a[k] += w.stats[k]
            if bus:
                pos = it.get("label") == "fight"
                got = bool(fired[name])
                a["tp"] += got and pos; a["fp"] += got and not pos
                a["fn"] += (not got) and pos; a["tn"] += (not got) and not pos
            else:
                a["meva"] += [{"id": it["id"], "t": t} for t in fired[name]]
        if n % 50 == 0:
            print("%d/%d %s (%.0fs)" % (n + 1, len(items), it["id"], time.time() - t_start), flush=True)
    res = {"split": split, "head": head.meta, "meva_hours": round(meva_s / 3600.0, 2),
           "frames": n_frames, "video_s": round(video_s, 1),
           "person_model_ms_per_frame": round(det_ms / max(1, n_frames), 2), "configs": {}}
    for name, sp, g in cfgs:
        a = acc[name]
        tp, fp, fn, tn = a["tp"], a["fp"], a["fn"], a["tn"]
        fr = max(1, a["frames"])
        res["configs"][name] = {
            "span_s": sp, "gate": g, "tp": tp, "fp": fp, "fn": fn, "tn": tn,
            "precision": round(tp / (tp + fp), 3) if tp + fp else None, "p_ci": _wilson(tp, tp + fp),
            "recall": round(tp / (tp + fn), 3) if tp + fn else None, "r_ci": _wilson(tp, tp + fn),
            "meva_false_per_hour": round(len(a["meva"]) / (meva_s / 3600.0), 2) if meva_s else None,
            "meva_alerts": a["meva"][:20],
            "cost": {"flow_ms_per_frame": round(a["flow_ms"] / fr, 2), "windows": a["windows"],
                     "gated_out": a["gated_out"], "x3d_runs": a["x3d_runs"],
                     "x3d_ms_per_run": round(a["x3d_ms"] / max(1, a["x3d_runs"]), 1),
                     "x3d_ms_per_frame": round(a["x3d_ms"] / fr, 2)}}
    with open(out, "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1)
    print(json.dumps(res, indent=1)[:6000])
    return res


def cost(onnx: str, head_path: str, runs: int = 20) -> dict:
    """Per-frame cost on THIS machine with synthetic frames (no media):
    the flow step for 2 people at 640 x 360, one X3D run, at 6 fps."""
    head = FightHead.load(head_path)
    x3d = X3DOnnx(onnx)
    rng = np.random.default_rng(1)
    frames = [rng.integers(0, 255, (360, 640, 3), dtype=np.uint8) for _ in range(8)]
    boxes = [[0.30, 0.2, 0.45, 0.9, 0.8], [0.42, 0.25, 0.58, 0.9, 0.7]]
    w = FightWatch(head, x3d)
    flow = []
    for i in range(runs + 2):
        t0 = time.perf_counter()
        w.step(i / 6.0, frames[i % len(frames)], boxes)
        if i >= 2:
            flow.append((time.perf_counter() - t0) * 1000.0)
    x = clip_tensor(frames[:4], crop_box(boxes, 640, 360))
    x3d.logits(x)
    xs = []
    for _ in range(max(5, runs // 2)):
        t0 = time.perf_counter()
        x3d.logits(x)
        xs.append((time.perf_counter() - t0) * 1000.0)
    res = {"flow_ms_p50": round(float(np.median(flow)), 2),
           "flow_ms_p90": round(float(np.percentile(flow, 90)), 2),
           "x3d_ms_p50": round(float(np.median(xs)), 1),
           "x3d_ms_p90": round(float(np.percentile(xs, 90)), 1),
           # one window every STEP_S at 6 fps: X3D's share per frame if never gated
           "x3d_ms_per_frame_ungated": round(float(np.median(xs)) / (STEP_S * 6.0), 2),
           "cpu": os.cpu_count()}
    print(json.dumps(res))
    return res


def main(argv=None) -> int:
    import argparse

    ap = argparse.ArgumentParser(prog="python -m shopbox.fight")
    ap.add_argument("cmd", choices=["cost", "bench"])
    ap.add_argument("--onnx", required=True)
    ap.add_argument("--head", default=HEAD_PATH)
    ap.add_argument("--items", default="")
    ap.add_argument("--yolox", default="")
    ap.add_argument("--out", default="fight_edge.json")
    ap.add_argument("--split", default="held")
    ap.add_argument("--configs", default="", help='"span:gate,..." (default: shipped)')
    a = ap.parse_args(argv)
    if a.cmd == "cost":
        r = cost(a.onnx, a.head)
        with open(a.out, "w", encoding="utf-8") as f:
            json.dump(r, f, indent=1)
        return 0
    bench(a.items, a.onnx, a.head, a.yolox, a.out, a.split, a.configs)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
