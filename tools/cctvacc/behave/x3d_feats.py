"""cctv-b: fight stage 2 features (CI only) — X3D-XS (PyTorchVideo, Apache-2.0,
Kinetics-400 weights, SHA-256 pinned) on short windows around the people:

  window   4 frames spread over ~1.6 s (bus clip: the whole clip)
  crop     the union of the person boxes (YOLOX-Nano, score >= 0.35) of the
           window's middle frame, grown 20 % and made square; no person in a
           MEVA window = no window (nothing to check); bus / shop with no box
           = the whole picture
  output   the 400 Kinetics logits per window (classes like "punching
           person (boxing)", "wrestling", "slapping" carry the fight signal);
           the bench fits a small logistic head on the DEVELOPMENT half only

    python tools/cctvacc/behave/x3d_feats.py --items items.json --out x3d/ --weights X3D_XS.pyth
"""
from __future__ import annotations

import argparse
import gzip
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "edge", "shopbox"))

SIDE = 182
SPAN_S = 1.6
STEP_S = 2.0
MEAN = np.array([0.45, 0.45, 0.45], np.float32)
STD = np.array([0.225, 0.225, 0.225], np.float32)


def load_model(weights):
    import torch
    from pytorchvideo.models.hub.x3d import x3d_xs

    m = x3d_xs(pretrained=False)
    sd = torch.load(weights, map_location="cpu")
    m.load_state_dict(sd.get("model_state", sd))
    m.eval()
    torch.set_num_threads(4)
    return m


def read_all(path):
    import cv2

    cap = cv2.VideoCapture(path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    if fps <= 0 or fps > 240:
        fps = 25.0
    frames = []
    while True:
        ok, f = cap.read()
        if not ok:
            break
        h, w = f.shape[:2]
        if w > 640:
            f = cv2.resize(f, (640, int(round(h * 640 / w))), interpolation=cv2.INTER_AREA)
        frames.append(f)
    cap.release()
    return frames, fps


def crop_box(boxes, w, h):
    if not boxes:
        return None
    x1 = min(b[0] for b in boxes); y1 = min(b[1] for b in boxes)
    x2 = max(b[2] for b in boxes); y2 = max(b[3] for b in boxes)
    cx, cy = (x1 + x2) / 2 * w, (y1 + y2) / 2 * h
    s = max((x2 - x1) * w, (y2 - y1) * h) * 1.2
    s = max(s, 64.0)
    return cx - s / 2, cy - s / 2, cx + s / 2, cy + s / 2


def clip_tensor(frames, box):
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
    a = np.stack(out).transpose(3, 0, 1, 2)[None]      # 1 x C x T x H x W
    return a


def windows_for(item, n, fps):
    """(start, end) frame windows."""
    if item["set"] == "bus":
        return [(0, n)]
    span, step = int(round(SPAN_S * fps)), int(round(STEP_S * fps))
    if n <= span:
        return [(0, n)]
    return [(s, s + span) for s in range(0, n - span + 1, step)]


def main(argv=None) -> int:
    import torch
    from shopbox.person import YoloxPersonDetector

    ap = argparse.ArgumentParser()
    ap.add_argument("--items", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--weights", required=True)
    ap.add_argument("--model", required=True)
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    items = json.load(open(a.items, encoding="utf-8"))
    net = load_model(a.weights)
    det = YoloxPersonDetector(a.model, score_thr=0.35, threads=2)
    t0 = time.time()
    for i, it in enumerate(items):
        frames, fps = read_all(it["path"])
        if it["set"] == "meva":
            fps = float(it.get("fps") or 6)
        rows = []
        for s, e in windows_for(it, len(frames), fps):
            idx = np.linspace(s, max(s, e - 1), 4).round().astype(int)
            mid = frames[idx[len(idx) // 2]]
            boxes = [[d.x1, d.y1, d.x2, d.y2] for d in det.detect(mid)]
            if it["set"] == "meva" and len(boxes) < 1:
                continue
            h, w = mid.shape[:2]
            x = clip_tensor([frames[j] for j in idx], crop_box(boxes, w, h))
            with torch.no_grad():
                lg = net(torch.from_numpy(x)).numpy()[0].astype(np.float64)
            if lg.min() >= 0 and abs(lg.sum() - 1.0) < 1e-3:   # the head ends in softmax
                lg = np.log(lg + 1e-8)
            rows.append({"t": round(e / fps, 2), "n": len(boxes),
                         "l": [round(float(v), 2) for v in lg]})
        doc = {"id": it["id"], "set": it["set"], "label": it.get("label", ""),
               "split": it["split"], "windows": rows}
        with gzip.open(os.path.join(a.out, it["id"].replace("/", "__") + ".x3d.json.gz"), "wt") as fh:
            json.dump(doc, fh, separators=(",", ":"))
        if i % 50 == 0 or it["set"] == "meva":
            print("%4d/%d %s %d windows (%.0fs)" % (i + 1, len(items), it["id"], len(rows),
                                                   time.time() - t0), flush=True)
    print("x3d: %d items, %.0f s" % (len(items), time.time() - t0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
