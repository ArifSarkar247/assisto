"""cctv-b: the zoomed second looks of the Shop Box analyzer — a zone's own
crop, and the 2 x 2 overlapping tiles — in one small module so the CI bench
(tools/cctvacc/behave/features.py) caches exactly what the analyzer computes."""
from __future__ import annotations

from typing import List

from . import detect_rules as DR
from .night import model_input

TILE_FRAC = 0.6              # each tile is 60 % of the width / height


def zone_crop(frame, poly, pad: float = 0.15):
    """(crop, (x1, y1, x2, y2) normalised) of a zone's bounding box plus
    `pad` on each side — the zoomed second look (post / gate / restricted)."""
    x1, y1, x2, y2 = DR.poly_bbox(poly)
    px, py = (x2 - x1) * pad, (y2 - y1) * pad
    x1, y1 = max(0.0, x1 - px), max(0.0, y1 - py)
    x2, y2 = min(1.0, x2 + px), min(1.0, y2 + py)
    h, w = frame.shape[:2]
    crop = frame[int(y1 * h):max(int(y1 * h) + 2, int(y2 * h)),
                 int(x1 * w):max(int(x1 * w) + 2, int(x2 * w))]
    return crop, (x1, y1, x2, y2)


def tile_boxes(detector, frame, score_thr: float) -> List[list]:
    """Person boxes of the 4 overlapping 2 x 2 tiles (each TILE_FRAC of the
    picture), in full-frame coordinates: [x1, y1, x2, y2, score]."""
    h, w = frame.shape[:2]
    out = []
    for ty in (0.0, 1.0 - TILE_FRAC):
        for tx in (0.0, 1.0 - TILE_FRAC):
            crop = frame[int(ty * h):int((ty + TILE_FRAC) * h), int(tx * w):int((tx + TILE_FRAC) * w)]
            img, _night = model_input(crop)
            for d in detector.detect(img, score_thr=score_thr):
                out.append([tx + d.x1 * TILE_FRAC, ty + d.y1 * TILE_FRAC,
                            tx + d.x2 * TILE_FRAC, ty + d.y2 * TILE_FRAC, d.score])
    return out
