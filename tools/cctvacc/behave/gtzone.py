"""cctv-b: where the bench puts each MEVA camera's restricted zone — from the
HUMAN tracks only (never the model), shared by features.py (which runs the
zone's zoomed second look) and evaluate.py (which scores it)."""
from __future__ import annotations

GT_MIN_H = 0.06            # annotated people smaller than this are not "truth"


def rect(x1, y1, x2, y2):
    return [[x1, y1], [x2, y1], [x2, y2], [x1, y2]]


def foot(b):
    return ((b[0] + b[2]) / 2.0, b[3])


def pip(x, y, poly) -> bool:
    from shopbox.zone import point_in_polygon

    return point_in_polygon(x, y, poly)


def big(gts):
    return [g for g in gts or [] if g[3] - g[1] >= GT_MIN_H]


def pick_zone(gt_frames) -> list:
    """Of the 2 x 2 blocks of a 4 x 4 grid, the one whose 'an annotated
    person's feet are inside' time share (over the given frames' human
    boxes) is closest to 25 %; None when people are never there."""
    best, bd = None, 9.0
    n = max(1, len(gt_frames))
    for gy in range(3):
        for gx in range(3):
            poly = rect(gx / 4, gy / 4, (gx + 2) / 4, (gy + 2) / 4)
            occ = sum(1 for gts in gt_frames if any(pip(*foot(g), poly) for g in big(gts))) / n
            if occ >= 0.03 and abs(occ - 0.25) < bd:
                best, bd = poly, abs(occ - 0.25)
    return best
