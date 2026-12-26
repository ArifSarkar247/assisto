"""cctv-b: restricted zone = where the person STANDS (foot point), a periodic
person check without motion, a zoomed second look on a small zone, crowd
tiles — measured on MEVA CCTV by tools/cctvacc/behave (CI)."""
from conftest import blank_frame
from test_zones_v2 import MON_NOON, cam_v2, moving_frames, run

from shopbox import analyzer as A
from shopbox import payload
from shopbox.analyzer import CameraAnalyzer, merge_boxes, tile_boxes
from shopbox.config import DetectionConfig
from shopbox.hours import Hours
from shopbox.person import Detection

FLOOR = {"id": "floor", "type": "restricted",
         "points": [[0.0, 0.6], [1.0, 0.6], [1.0, 1.0], [0.0, 1.0]]}
WALL = {"id": "wall", "type": "restricted",
        "points": [[0.0, 0.0], [1.0, 0.0], [1.0, 0.62], [0.0, 0.62]]}
SMALL = {"id": "door", "type": "restricted",
         "points": [[0.40, 0.40], [0.60, 0.40], [0.60, 0.80], [0.40, 0.80]]}


class Fixed:
    """The same boxes on every call (any image)."""
    name = "yolox_nano"
    available = True

    def __init__(self, boxes, score=0.9):
        self.boxes, self.score, self.calls = boxes, score, 0

    def detect(self, frame, score_thr=None):
        self.calls += 1
        return [Detection(*b, score=self.score) for b in self.boxes]


class CropOnly:
    """Sees a person only on a zoomed crop (an image smaller than the frame),
    like a far person too small for the full picture. cctv-d: the person
    WALKS across the crop (a box that never moves is a hydrant, not a person
    - stillspot.STILL_MODE); still=True keeps the box in one place."""
    name = "yolox_nano"
    available = True

    def __init__(self, still=False):
        self.calls = 0
        self.still = still

    def detect(self, frame, score_thr=None):
        self.calls += 1
        if frame.shape[1] >= 640:
            return []
        dx = 0.0 if self.still else 0.25 * ((self.calls // 2) % 2)
        return [Detection(0.2 + dx, 0.3, 0.5 + dx, 0.8, score=0.9)]


def an_for(zones, det, **cfg):
    c = DetectionConfig(confirm_frames=2, night_confirm=1)
    for k, v in cfg.items():
        setattr(c, k, v)
    return CameraAnalyzer(cam_v2(zones), Hours(open="09:00", close="22:00"), c, det)


def types(out):
    return [t.type for t in out if t]


def test_defaults_are_the_measured_ones():
    assert A.ZONE_POINT == "foot" and A.RESTRICTED_CHECK_S == 1.0
    assert A.RESTRICTED_ZOOM is True and A.CROWD_TILES_S == 0.0   # tiles: measured, kept off


def test_feet_in_a_floor_zone_alert_but_the_box_centre_would_not():
    person = [(0.40, 0.20, 0.50, 0.70)]          # centre y 0.45 (above), feet y 0.70 (in)
    assert payload.ZONE_INTRUSION in types(run(an_for([FLOOR], Fixed(person)), moving_frames(6)))
    old = an_for([FLOOR], Fixed(person), zone_point="centroid")
    assert payload.ZONE_INTRUSION not in types(run(old, moving_frames(6)))


def test_upper_body_over_a_zone_with_the_feet_outside_is_no_intrusion():
    person = [(0.60, 0.30, 0.80, 0.90)]          # centre y 0.60 (in), feet y 0.90 (out)
    assert payload.ZONE_INTRUSION not in types(run(an_for([WALL], Fixed(person)), moving_frames(6)))
    old = an_for([WALL], Fixed(person), zone_point="centroid")
    assert payload.ZONE_INTRUSION in types(run(old, moving_frames(6)))


def test_a_still_person_is_found_without_motion_by_the_periodic_check():
    person = [(0.40, 0.30, 0.55, 0.75)]
    frames = [blank_frame() for _ in range(12)]   # nothing moves (too small / still)
    det = Fixed(person)
    an = an_for([FLOOR], det)
    out = [an.process(f, now=MON_NOON + i * 0.33) for i, f in enumerate(frames)]
    assert payload.ZONE_INTRUSION in types(out)
    # the model ran about once a second, not on every frame
    assert det.calls <= 6
    old_det = Fixed(person)
    old = an_for([FLOOR], old_det, restricted_check_s=0.0)
    assert payload.ZONE_INTRUSION not in types(
        [old.process(f, now=MON_NOON + i * 0.33) for i, f in enumerate(frames)])
    assert old_det.calls == 0


def test_frames_without_a_model_run_keep_the_confirm_count():
    an = an_for([FLOOR], Fixed([(0.40, 0.30, 0.55, 0.75)]), confirm_frames=3)
    out = [an.process(blank_frame(), now=MON_NOON + i * 0.33) for i in range(10)]
    fired = [i for i, t in enumerate(out) if t and t.type == payload.ZONE_INTRUSION]
    assert fired and fired[0] >= 6               # 3 checks ~1 s apart, not 3 frames


def test_small_zone_zoomed_second_look_finds_a_far_person():
    det = CropOnly()
    assert payload.ZONE_INTRUSION in types(run(an_for([SMALL], det), moving_frames(6)))
    assert payload.ZONE_INTRUSION not in types(
        run(an_for([SMALL], CropOnly(), restricted_zoom=False), moving_frames(6)))


def test_tile_boxes_map_back_and_merge_drops_duplicates():
    import numpy as np

    det = Fixed([(0.0, 0.0, 0.5, 0.5)])
    out = tile_boxes(det, np.zeros((360, 640, 3), np.uint8), 0.1)
    assert det.calls == 4 and len(out) == 4
    assert out[0][:4] == [0.0, 0.0, 0.5 * A.TILE_FRAC, 0.5 * A.TILE_FRAC]
    assert abs(out[3][0] - (1 - A.TILE_FRAC)) < 1e-9
    a = [[0.1, 0.1, 0.2, 0.4, 0.9]]
    merged = merge_boxes(a, [[0.1, 0.1, 0.2, 0.41, 0.5], [0.6, 0.1, 0.7, 0.4, 0.4]])
    assert len(merged) == 2 and merged[1][0] == 0.6


def test_crowd_tiles_count_far_people_the_full_picture_misses():
    crowd = {"id": "q", "type": "restricted",
             "points": [[0, 0], [1, 0], [1, 1], [0, 1]], "opts": {"crowd_n": 4, "crowd_s": 10}}

    class TileSeer:
        name = "yolox_nano"
        available = True

        def detect(self, frame, score_thr=None):
            if frame.shape[1] >= 640:                   # full picture: one person
                return [Detection(0.45, 0.4, 0.55, 0.9, score=0.9)]
            return [Detection(0.1, 0.1, 0.2, 0.5, score=0.6)]   # one far person per tile

    def go(**cfg):
        an = an_for([crowd], TileSeer(), **cfg)
        out = []
        for i in range(60):
            an.process(blank_frame(), now=MON_NOON + i * 0.5)
            out += [t.type for t in an.take_extra()]
        return out

    assert "crowd" in go(crowd_tiles_s=2.0)
    assert "crowd" not in go()                     # off by default
