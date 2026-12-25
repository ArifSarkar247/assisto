"""cctv-b: the zoomed second looks of the Shop Box analyzer — a zone's own
crop, and the 2 x 2 overlapping tiles — in one small module so the CI bench
(tools/cctvacc/behave/features.py) caches exactly what the analyzer computes."""
from __future__ import annotations

from typing import List

from . import detect_rules as DR
from .night import model_input

TILE_FRAC = 0.6              # each tile is 60 % of the width / height
ZONE_PAD = 0.15              # = cctv_thresholds.json restricted.zoom_pad (phone too)


def zone_crop_box(poly, pad: float = ZONE_PAD):
    """(x1, y1, x2, y2) normalised: a zone's bounding box plus `pad` of its
    size on each side (= phone_intrusion.dart restrictedCrop)."""
    x1, y1, x2, y2 = DR.poly_bbox(poly)
    px, py = (x2 - x1) * pad, (y2 - y1) * pad
    return (max(0.0, x1 - px), max(0.0, y1 - py), min(1.0, x2 + px), min(1.0, y2 + py))


def zone_crop(frame, poly, pad: float = ZONE_PAD):
    """(crop, (x1, y1, x2, y2) normalised) of a zone's bounding box plus
    `pad` on each side — the zoomed second look (post / gate / restricted)."""
    x1, y1, x2, y2 = zone_crop_box(poly, pad)
    h, w = frame.shape[:2]
    crop = frame[int(y1 * h):max(int(y1 * h) + 2, int(y2 * h)),
                 int(x1 * w):max(int(x1 * w) + 2, int(x2 * w))]
    return crop, (x1, y1, x2, y2)


TILES = ((0.0, 0.0), (1.0 - TILE_FRAC, 0.0), (0.0, 1.0 - TILE_FRAC), (1.0 - TILE_FRAC, 1.0 - TILE_FRAC))
FAR_FRAC = 0.4               # cctv-c: the far band's tiles (top of the picture)
FAR_TILES = ((0.0, 0.0), (0.3, 0.0), (0.6, 0.0))


def _tiles(detector, frame, score_thr, tiles, frac) -> List[list]:
    h, w = frame.shape[:2]
    out = []
    for k, (tx, ty) in enumerate(tiles):
        crop = frame[int(ty * h):int((ty + frac) * h), int(tx * w):int((tx + frac) * w)]
        img, _night = model_input(crop)
        for d in detector.detect(img, score_thr=score_thr):
            out.append([tx + d.x1 * frac, ty + d.y1 * frac,
                        tx + d.x2 * frac, ty + d.y2 * frac, d.score, k])
    return out


def tile_boxes(detector, frame, score_thr: float, which=None) -> List[list]:
    """Person boxes of the 4 overlapping 2 x 2 tiles (each TILE_FRAC of the
    picture), in full-frame coordinates: [x1, y1, x2, y2, score, tile];
    `which` = the tile numbers to run (0, 1 = the top row; None = all 4)."""
    tiles = [t for k, t in enumerate(TILES) if which is None or k in which]
    out = _tiles(detector, frame, score_thr, tiles, TILE_FRAC)
    if which is not None:            # number the boxes by their tile in TILES
        idx = [k for k in range(len(TILES)) if k in which]
        for b in out:
            b[5] = idx[b[5]]
    return out


def far_boxes(detector, frame, score_thr: float) -> List[list]:
    """cctv-c: person boxes of 3 small tiles (FAR_FRAC of the picture each)
    across the TOP band, where far people are smallest — a ~2.5x zoom there;
    full-frame coordinates [x1, y1, x2, y2, score, tile]."""
    return _tiles(detector, frame, score_thr, FAR_TILES, FAR_FRAC)
