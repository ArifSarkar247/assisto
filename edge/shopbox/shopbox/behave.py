"""cctv-b: BEHAVIOUR rules on top of the person model — "possible scuffle"
(fight) and "hand to pocket / possible concealment" (shop theft). REVIEW
labels only: they ask the owner to LOOK at the clip; they never accuse
anyone, never name anyone and never use a face or an identity.

Pure: plain lists and floats in, plain dicts out (no numpy, no clock, no
I/O), so every rule is pinned by unit tests and the CI bench
(tools/cctvacc/behave, openly licensed sets) measures exactly this code.

Inputs per analysed frame (about 6 a second while two or more people are
close — see analyzer.py; the box keeps its 3 fps otherwise):

  boxes    person boxes [x1, y1, x2, y2, score] (normalised 0..1)
  energy   per box [mean |diff|, share of changed pixels, upper-half mean]
           of the grey picture vs the previous analysed frame
  kps      optional {box index: 17 COCO keypoints [x, y, score]} (pose
           model; only the pocket rule needs it)

FightRule   two people CLOSE to each other (boxes touch / overlap, similar
            size = same distance from the camera) whose boxes BOTH move
            hard (many changed pixels) in FIGHT_HITS of the last
            FIGHT_WINDOW frames -> {"type": "fight"} (then quiet for
            FIGHT_QUIET_S). A hug, a handshake or two people talking are
            close but calm; one person running is not a pair.
PocketRule  a tracked person's wrist goes from OUT of the pocket to AT a
            hip (the pocket) and stays POCKET_HOLD frames -> "hand_to_pocket";
            when that same person REACHED out (wrist far from the body)
            within REACH_S before, it is "possible concealment".

Thresholds live in cctv_thresholds.json["behave"] (asserted equal in the
tests) together with the MEASURED precision / recall; a rule whose
measured precision is below its bar stays off in the product ("enabled":
false) — the box then does not even compute it.
"""
from __future__ import annotations

import math
from typing import Dict, List, Optional, Sequence

ENERGY_MIN_SCORE_DEFAULT = 0.25   # boxes that get a motion energy (features / analyzer)

# --- fight (tuned on the DEVELOPMENT half of the bench, see cctv_thresholds.json)
FIGHT_MIN_SCORE = 0.35       # person boxes considered
FIGHT_SIZE_RATIO = 0.6       # the two heights differ by less than this ratio
FIGHT_GAP = 0.25             # horizontal gap <= this x mean box width ("close")
FIGHT_FRAC = 0.30            # both boxes: share of changed pixels >= this
FIGHT_MEAN = 12.0            # ... and mean |diff| >= this (grey levels)
FIGHT_WINDOW = 6             # frames looked at (~1 s at 6 fps)
FIGHT_HITS = 3               # frames of the window that must be "violent"
FIGHT_QUIET_S = 60.0         # one alert per scuffle

# --- pocket / concealment
POCKET_KP_SCORE = 0.35       # keypoints used
POCKET_NEAR = 0.40           # wrist-to-hip distance <= this x torso length
POCKET_AWAY = 0.80           # "away from the body" >= this x torso length
POCKET_HOLD = 2              # frames in a row at the pocket
REACH_S = 4.0                # a reach this recently makes it "concealment"
POCKET_QUIET_S = 30.0        # per tracked person
TRACK_IOU = 0.3
TRACK_LOST_S = 2.0

FIGHT = "fight"
HAND_TO_POCKET = "hand_to_pocket"
CONCEAL = "possible_concealment"


def iou(a: Sequence[float], b: Sequence[float]) -> float:
    x1, y1 = max(a[0], b[0]), max(a[1], b[1])
    x2, y2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    ua = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / ua if ua > 0 else 0.0


def close_pair(a: Sequence[float], b: Sequence[float], size_ratio: float = None,
               gap: float = None) -> bool:
    """Two person boxes at about the same distance that touch or nearly
    touch (horizontal gap <= gap x mean width) and overlap vertically."""
    size_ratio = FIGHT_SIZE_RATIO if size_ratio is None else size_ratio
    gap = FIGHT_GAP if gap is None else gap
    ha, hb = a[3] - a[1], b[3] - b[1]
    if ha <= 0 or hb <= 0 or min(ha, hb) / max(ha, hb) < size_ratio:
        return False
    if min(a[3], b[3]) - max(a[1], b[1]) < 0.5 * min(ha, hb):
        return False
    w = ((a[2] - a[0]) + (b[2] - b[0])) / 2.0
    dx = max(a[0], b[0]) - min(a[2], b[2])      # < 0 when they overlap
    return dx <= gap * w


class FightRule:
    """See the module doc. `step()` once per analysed frame."""

    def __init__(self, cfg: Optional[dict] = None):
        c = cfg or {}
        self.min_score = float(c.get("min_score", FIGHT_MIN_SCORE))
        self.size_ratio = float(c.get("size_ratio", FIGHT_SIZE_RATIO))
        self.gap = float(c.get("gap", FIGHT_GAP))
        self.frac = float(c.get("frac", FIGHT_FRAC))
        self.mean = float(c.get("mean", FIGHT_MEAN))
        self.window = int(c.get("window", FIGHT_WINDOW))
        self.hits = int(c.get("hits", FIGHT_HITS))
        self.quiet_s = float(c.get("quiet_s", FIGHT_QUIET_S))
        self.recent: List[int] = []
        self.last_fire: Optional[float] = None

    def violent(self, boxes, energy) -> bool:
        idx = [i for i, b in enumerate(boxes) if len(b) < 5 or b[4] >= self.min_score]
        for n, i in enumerate(idx):
            for j in idx[n + 1:]:
                if not close_pair(boxes[i], boxes[j], self.size_ratio, self.gap):
                    continue
                ei = energy[i] if i < len(energy) else None
                ej = energy[j] if j < len(energy) else None
                if not ei or not ej:
                    continue
                if min(ei[1], ej[1]) >= self.frac and min(ei[0], ej[0]) >= self.mean:
                    return True
        return False

    def step(self, t: float, boxes, energy) -> Optional[dict]:
        v = 1 if (boxes and energy and len(boxes) >= 2 and self.violent(boxes, energy)) else 0
        self.recent.append(v)
        if len(self.recent) > self.window:
            self.recent.pop(0)
        if sum(self.recent) < self.hits:
            return None
        if self.last_fire is not None and t - self.last_fire < self.quiet_s:
            return None
        self.last_fire = t
        return {"type": FIGHT, "frames": sum(self.recent)}


# ------------------------------------------------------------------ pocket
def _pt(kp, i, min_score):
    if kp is None or i >= len(kp) or kp[i][2] < min_score:
        return None
    return kp[i][0], kp[i][1]


def _d(a, b) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def hand_state(kp, min_score: float = None, near: float = None, away: float = None) -> Dict[str, str]:
    """{"l"/"r": "pocket" | "away" | "body" | "?"} for one person's keypoints."""
    min_score = POCKET_KP_SCORE if min_score is None else min_score
    near = POCKET_NEAR if near is None else near
    away = POCKET_AWAY if away is None else away
    out = {"l": "?", "r": "?"}
    sh = [p for p in (_pt(kp, 5, min_score), _pt(kp, 6, min_score)) if p]
    hips = [p for p in (_pt(kp, 11, min_score), _pt(kp, 12, min_score)) if p]
    if not sh or not hips:
        return out
    cs = (sum(p[0] for p in sh) / len(sh), sum(p[1] for p in sh) / len(sh))
    ch = (sum(p[0] for p in hips) / len(hips), sum(p[1] for p in hips) / len(hips))
    torso = _d(cs, ch)
    if torso <= 1e-6:
        return out
    for side, wi, hi in (("l", 9, 11), ("r", 10, 12)):
        w = _pt(kp, wi, min_score)
        if w is None:
            continue
        hip = _pt(kp, hi, min_score) or ch
        if _d(w, hip) <= near * torso:
            out[side] = "pocket"
        elif min(_d(w, ch), _d(w, cs)) >= away * torso:
            out[side] = "away"
        else:
            out[side] = "body"
    return out


class _Track:
    __slots__ = ("box", "seen", "hold", "was_away", "reach_at", "last_fire")

    def __init__(self, box, t):
        self.box = box
        self.seen = t
        self.hold = {"l": 0, "r": 0}
        self.was_away = {"l": False, "r": False}
        self.reach_at: Optional[float] = None
        self.last_fire: Optional[float] = None


class PocketRule:
    """See the module doc. `step()` once per analysed frame with keypoints."""

    def __init__(self, cfg: Optional[dict] = None):
        c = cfg or {}
        self.kp_score = float(c.get("kp_score", POCKET_KP_SCORE))
        self.near = float(c.get("near", POCKET_NEAR))
        self.away = float(c.get("away", POCKET_AWAY))
        self.hold = int(c.get("hold", POCKET_HOLD))
        self.reach_s = float(c.get("reach_s", REACH_S))
        self.quiet_s = float(c.get("quiet_s", POCKET_QUIET_S))
        self.tracks: List[_Track] = []

    def _track(self, box, t) -> _Track:
        best, bi = None, TRACK_IOU
        for tr in self.tracks:
            v = iou(tr.box, box)
            if v >= bi:
                best, bi = tr, v
        if best is None:
            best = _Track(box, t)
            self.tracks.append(best)
        best.box, best.seen = box, t
        return best

    def step(self, t: float, boxes, kps) -> List[dict]:
        self.tracks = [tr for tr in self.tracks if t - tr.seen <= TRACK_LOST_S]
        out = []
        for key, kp in (kps or {}).items():
            i = int(key)
            if i >= len(boxes):
                continue
            tr = self._track(boxes[i], t)
            st = hand_state(kp, self.kp_score, self.near, self.away)
            for side in ("l", "r"):
                s = st[side]
                if s in ("away", "body"):
                    tr.was_away[side] = True        # the hand was out of the pocket
                    tr.hold[side] = 0
                    if s == "away":
                        tr.reach_at = t
                elif s == "pocket":
                    tr.hold[side] += 1
                    if tr.was_away[side] and tr.hold[side] >= self.hold:
                        tr.was_away[side] = False
                        tr.hold[side] = 0
                        if tr.last_fire is not None and t - tr.last_fire < self.quiet_s:
                            continue
                        tr.last_fire = t
                        conceal = tr.reach_at is not None and t - tr.reach_at <= self.reach_s
                        out.append({"type": CONCEAL if conceal else HAND_TO_POCKET,
                                    "side": side})
        return out
