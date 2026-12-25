"""cctv-c: the restricted-zone rule is the SAME on the Shop Box and on the
phone used as a camera (app/lib/cctv/phone_intrusion.dart): shared constants
(cctv_thresholds.json["restricted"]) and shared answers
(fixtures/intrusion_cases.json, also run by app/test/phone_intrusion_test.dart);
plus the crowd options measured by cctv-c (tile modes, far-people count)."""
import json
import os

import numpy as np

from conftest import blank_frame
from test_zones_v2 import MON_NOON

from shopbox import analyzer as A
from shopbox import detect_rules as DR
from shopbox import zoomtile as ZT
from shopbox.analyzer import CameraAnalyzer
from shopbox.person import Detection

HERE = os.path.dirname(os.path.abspath(__file__))
SPEC = json.load(open(os.path.join(HERE, "..", "shopbox", "cctv_thresholds.json"), encoding="utf-8"))
CASES = json.load(open(os.path.join(HERE, "fixtures", "intrusion_cases.json"), encoding="utf-8"))


def test_constants_equal_the_shared_file():
    r = SPEC["restricted"]
    assert A.ZONE_POINT == r["zone_point"]
    assert A.RESTRICTED_CHECK_S == r["check_s"]
    assert A.RESTRICTED_ZOOM is r["zoom"]
    assert A.ZOOM_MAX_AREA == r["zoom_max_area"]
    assert ZT.ZONE_PAD == r["zoom_pad"]
    assert r["phone_check_s"] > 0 and r["phone_confirm"] >= 1


def test_inside_answers_equal_the_shared_cases():
    for c in CASES["inside"]:
        poly = CASES["zones"][c["zone"]]
        det = [Detection(*c["box"], score=0.9)]
        for mode in ("foot", "centroid", "grid"):
            got = CameraAnalyzer._inside_restricted(poly, mode, det, None)
            assert got == c[mode], (c, mode)


def test_zoom_crop_equals_the_shared_cases():
    for c in CASES["crops"]:
        poly = CASES["zones"][c["zone"]]
        x1, y1, x2, y2 = DR.poly_bbox(poly)
        small = (x2 - x1) * (y2 - y1) <= A.ZOOM_MAX_AREA
        assert small == (c["crop"] is not None), c
        if small:
            got = ZT.zone_crop_box(poly)
            assert all(abs(a - b) < 1e-6 for a, b in zip(got, c["crop"])), (got, c)


class _Count:
    name = "yolox_nano"
    available = True

    def __init__(self):
        self.sizes = []

    def detect(self, frame, score_thr=None):
        self.sizes.append(frame.shape[:2])
        return [Detection(0.1, 0.1, 0.2, 0.5, score=0.6)]


def test_tile_modes_run_the_right_tiles():
    frame = np.zeros((360, 640, 3), np.uint8)
    d = _Count()
    out = ZT.tile_boxes(d, frame, 0.1, which=(0, 1))
    assert len(d.sizes) == 2 and [b[5] for b in out] == [0, 1]
    assert all(b[3] <= ZT.TILE_FRAC + 1e-9 for b in out)          # top row only
    d = _Count()
    out = ZT.far_boxes(d, frame, 0.1)
    assert len(d.sizes) == 3 and all(b[3] <= ZT.FAR_FRAC + 1e-9 for b in out)
    assert d.sizes[0] == (int(0.4 * 360), int(0.4 * 640))
    assert abs(out[2][0] - (0.6 + 0.1 * ZT.FAR_FRAC)) < 1e-9


def test_crowd_options_are_off_by_default():
    assert A.CROWD_TILES_S == 0.0 and A.CROWD_TILES_MODE == "all"
    assert DR.CROWD_SMALL_SCORE == 0.0


def test_far_people_count_calibration_counts_small_weak_boxes():
    zone = {"id": "q", "type": "restricted", "points": [[0, 0], [1, 0], [1, 1], [0, 1]],
            "opts": {"crowd_n": 3, "crowd_s": 10}}
    near = [0.40, 0.40, 0.55, 0.95, 0.8]
    far = [[0.10, 0.10, 0.14, 0.18, 0.22], [0.70, 0.12, 0.74, 0.20, 0.21]]   # small, weak

    def go():
        r = DR.ZoneRules([zone])
        out = []
        for i in range(30):
            out += r.step(MON_NOON + i, 0, 12 * 60, [near] + far, min_score=0.45)
        return [d["type"] for d in out]

    assert "crowd" not in go()
    keep = DR.CROWD_SMALL_SCORE
    DR.CROWD_SMALL_SCORE = 0.2
    try:
        assert "crowd" in go()
    finally:
        DR.CROWD_SMALL_SCORE = keep


def test_blank_frame_helper_still_used():
    assert blank_frame().shape[2] == 3
