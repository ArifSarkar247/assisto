"""cctv-d: "never moves" check for restricted-zone person boxes.

The one real false alert source left on the MEVA bench (owner_actions/
CCTV_BENCH_24DEC_BN.md, 3ক) was a fire hydrant that the zone's zoomed second
look scored as a person (0.45-0.52) over and over: the same box, to three
decimals, for minutes. A person who walks into a zone MOVES on the way in.

So each restricted zone keeps tiny tracks of the boxes it sees (one per
person-like thing, matched frame to frame by distance in box sizes). A track
is "moved" once its foot point has gone at least MOVE_FRAC of its own box
size (width sideways, height up / down) away from where it was first seen;
it stays moved for as long as it is seen (a person who walked in and then
stands still keeps counting). A track that has never moved - a hydrant, a
sign, a statue, a parked red truck's mirror - never makes a zone alert.

Which boxes must have moved (STILL_MODE, measured on MEVA by
tools/cctvacc/behave, CI - development half picks, held-out half reports):
  "off"   nothing (before cctv-d)
  "zoom"  only boxes found by the zoomed second look (small far things,
          where the hydrant came from); full-picture boxes count at once
  "all"   every box (a person already standing still when the camera
          starts is then missed until they move - measured, see the doc)

Pure Python, no image: works on the box numbers the analyzer already has,
so it costs nothing and the bench replays it exactly.
"""
from __future__ import annotations

from typing import List, Optional, Sequence

STILL_MODE = "zoom"
MOVE_FRAC = 0.5        # of the track's first box width (x) / height (y)
MATCH_FRAC = 1.5       # a box this many box sizes from a track's last box = the same thing
TRACK_GAP_S = 5.0      # a track not seen this long is forgotten


class _Track:
    __slots__ = ("ax", "ay", "w", "h", "x", "y", "last", "moved")

    def __init__(self, x, y, w, h, now):
        self.ax, self.ay, self.w, self.h = x, y, max(w, 1e-4), max(h, 1e-4)
        self.x, self.y, self.last, self.moved = x, y, now, False


def _foot(b) -> tuple:
    x1, y1, x2, y2 = b[0], b[1], b[2], b[3]
    return (x1 + x2) / 2.0, y2, max(x2 - x1, 1e-4), max(y2 - y1, 1e-4)


class StillFilter:
    """Per zone: update(boxes, now) -> one bool per box, True = its track
    has moved (a live thing), False = never moved so far."""

    def __init__(self, move_frac: float = MOVE_FRAC, match_frac: float = MATCH_FRAC,
                 gap_s: float = TRACK_GAP_S):
        self.move_frac = float(move_frac)
        self.match_frac = float(match_frac)
        self.gap_s = float(gap_s)
        self.tracks: List[_Track] = []

    def reset(self) -> None:
        self.tracks = []

    def update(self, boxes: Sequence, now: float) -> List[bool]:
        self.tracks = [t for t in self.tracks if now - t.last <= self.gap_s]
        feet = [_foot(_xyxy(b)) for b in boxes]
        pairs = []
        for i, (x, y, w, h) in enumerate(feet):
            for j, t in enumerate(self.tracks):
                d = max(abs(x - t.x) / max(t.w, w), abs(y - t.y) / max(t.h, h))
                if d <= self.match_frac:
                    pairs.append((d, i, j))
        pairs.sort()
        got: dict = {}
        used = set()
        for d, i, j in pairs:                 # nearest first, one to one
            if i in got or j in used:
                continue
            got[i] = j
            used.add(j)
        out = []
        for i, (x, y, w, h) in enumerate(feet):
            j = got.get(i)
            if j is None:
                t = _Track(x, y, w, h, now)
                self.tracks.append(t)
            else:
                t = self.tracks[j]
                t.x, t.y, t.last = x, y, now
                if (abs(x - t.ax) >= self.move_frac * t.w
                        or abs(y - t.ay) >= self.move_frac * t.h):
                    t.moved = True
            out.append(t.moved)
        return out


def _xyxy(b):
    if hasattr(b, "x1"):
        return (b.x1, b.y1, b.x2, b.y2)
    return (b[0], b[1], b[2], b[3])


def live_boxes(flt: Optional[StillFilter], mode: str, boxes: Sequence, zoomed: bool,
               now: float) -> list:
    """The boxes that may make a zone alert under `mode` (see the module doc);
    the filter's tracks are updated with every box either way."""
    if not boxes:
        if flt is not None:
            flt.update([], now)
        return []
    if flt is None or mode == "off":
        return list(boxes)
    moved = flt.update(boxes, now)
    if mode == "zoom" and not zoomed:
        return list(boxes)
    return [b for b, mv in zip(boxes, moved) if mv]
