"""cctv-b: the bench's LEARNED fight / theft scorers (bench only - the product
keeps these labels OFF until a measured precision clears the bar on real
footage; see cctv_thresholds.json["behave"]).

  fight   = mean of two small logistic heads, both fit on the Bus Violence
            DEVELOPMENT half only:
              (a) optical-flow / motion cues around the people (features.py
                  'f', 'fg', 'e'): max and mean over the window
              (b) X3D-XS Kinetics-400 logits of the window (x3d_feats.py)
  theft   = the same with (a) = body-pose cues (wrists vs hips / torso,
            normalised by the torso; features.py 'k') on the shoplifting set

The decision threshold is the lowest one whose DEVELOPMENT precision is
>= 0.90 on at least 20 alerts; the HELD-OUT half and MEVA (ordinary CCTV,
false alerts per camera-hour) are then scored with that fixed threshold.
"""
from __future__ import annotations

import math
from typing import Dict, List, Optional, Tuple

import numpy as np

from shopbox.behave import close_pair, iou

BAR_P = 0.90
MIN_ALERTS = 20


# ------------------------------------------------------------------ features
def flow_frame(f) -> np.ndarray:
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
            x[11] = max(x[11], iou(bs[i], bs[j]))
    return x


def flow_vec(frames) -> np.ndarray:
    F = [flow_frame(f) for f in frames if "f" in f]
    if not F:
        return np.zeros(24)
    F = np.array(F)
    return np.concatenate([F.max(0), F.mean(0)])


def _pose_rows(kp):
    def P(i):
        return (kp[i][0], kp[i][1]) if kp[i][2] >= 0.35 else None

    sh = [p for p in (P(5), P(6)) if p]
    hp = [p for p in (P(11), P(12)) if p]
    if not sh or not hp:
        return None
    cs, ch = np.mean(sh, 0), np.mean(hp, 0)
    T = float(np.linalg.norm(cs - ch))
    if T < 1e-4:
        return None
    out = []
    for w, h in ((9, 11), (10, 12)):
        W, H = P(w), P(h) or tuple(ch)
        if W is None:
            out += [math.nan] * 4
            continue
        W = np.array(W)
        out += [float(np.linalg.norm(W - H)) / T, float(np.linalg.norm(W - (cs + ch) / 2)) / T,
                float(ch[1] - W[1]) / T, abs(float(W[0] - ch[0])) / T]
    return out


def pose_vec(frames) -> np.ndarray:
    rows = []
    for f in frames:
        for kp in (f.get("k") or {}).values():
            r = _pose_rows(kp)
            if r:
                rows.append(r)
    if not rows:
        return np.zeros(24)
    R = np.array(rows, float)
    out = []
    for j in range(8):
        c = R[:, j]
        c = c[~np.isnan(c)]
        out += [c.min(), c.mean(), c.max()] if len(c) else [0.0, 0.0, 0.0]
    return np.array(out)


# ------------------------------------------------------------------ model
class LR:
    def __init__(self, lam: float = 0.01, iters: int = 3000, lr: float = 0.1):
        self.lam, self.iters, self.lr = lam, iters, lr

    def fit(self, X, y):
        self.mu = X.mean(0)
        self.sd = X.std(0) + 1e-6
        Z = (X - self.mu) / self.sd
        w, b = np.zeros(X.shape[1]), 0.0
        for _ in range(self.iters):
            p = 1 / (1 + np.exp(-(Z @ w + b)))
            g = p - y
            w -= self.lr * (Z.T @ g / len(y) + self.lam * w)
            b -= self.lr * g.mean()
        self.w, self.b = w, b
        return self

    def __call__(self, X):
        return 1 / (1 + np.exp(-(((X - self.mu) / self.sd) @ self.w + self.b)))


def auc(s, y) -> Optional[float]:
    y = np.asarray(y).astype(bool)
    n1, n0 = int(y.sum()), int((~y).sum())
    if not n1 or not n0:
        return None
    o = np.argsort(s)
    r = np.empty(len(s))
    r[o] = np.arange(len(s))
    return round(float((r[y].sum() - n1 * (n1 - 1) / 2) / (n1 * n0)), 3)


def choose_thr(p, y) -> float:
    for t in np.arange(0.5, 0.96, 0.01):
        pr = p >= t
        tp, fp = int((pr & (y == 1)).sum()), int((pr & (y == 0)).sum())
        if tp + fp >= MIN_ALERTS and tp / (tp + fp) >= BAR_P:
            return round(float(t), 2)
    return 0.96


def counts(p, y, t):
    pr = p >= t
    return (int((pr & (y == 1)).sum()), int((pr & (y == 0)).sum()),
            int((~pr & (y == 1)).sum()), int((~pr & (y == 0)).sum()))


class Ensemble:
    """Mean of a cue head (flow or pose, 24 numbers) and an X3D head (400)."""

    def __init__(self, cue_lam=0.01, x3d_lam=0.01):
        self.a, self.b = LR(cue_lam), LR(x3d_lam)

    def fit(self, C, K, y):
        self.a.fit(C, y)
        self.b.fit(K, y)
        return self

    def __call__(self, C, K):
        return (self.a(C) + self.b(K)) / 2


def window_scores(model: Ensemble, doc, xdoc, cue: str, span: float) -> List[Tuple[float, float]]:
    """(t, score) per X3D window of a MEVA clip; the cue vector is built over
    the cached frames of the same span."""
    fr = doc["frames"]
    out = []
    for w in (xdoc or {}).get("windows", []):
        t = w["t"]
        seg = [f for f in fr if t - span < f["t"] <= t]
        if len(seg) < 3:
            continue
        c = flow_vec(seg) if cue == "flow" else pose_vec(seg)
        out.append((t, float(model(c[None], np.array(w["l"])[None])[0])))
    return out


def alerts_from(scores, thr, quiet=60.0) -> List[float]:
    out, last = [], -1e9
    for t, s in scores:
        if s >= thr and t - last >= quiet:
            out.append(t)
            last = t
    return out
