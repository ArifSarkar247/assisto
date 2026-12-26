"""cctv-d: a restricted-zone box whose track never moved makes no alert
(the MEVA hydrant the zoomed second look scored as a person, owner_actions/
CCTV_BENCH_24DEC_BN.md 3ক) - measured on the bench before shipping
(tools/cctvacc/behave, settings 'still_zoom_m05')."""
import json
import os

from conftest import blank_frame
from test_cctvb_zones import SMALL, CropOnly, an_for, types
from test_zones_v2 import MON_NOON, moving_frames, run

from shopbox import analyzer as A
from shopbox import payload
from shopbox import stillspot as SS

HERE = os.path.dirname(os.path.abspath(__file__))
SPEC = json.load(open(os.path.join(HERE, "..", "shopbox", "cctv_thresholds.json"), encoding="utf-8"))


def test_defaults_are_the_measured_ones_and_equal_the_shared_file():
    r = SPEC["restricted"]
    assert SS.STILL_MODE == r["still_mode"] == "zoom"
    assert SS.MOVE_FRAC == r["still_move_frac"] == 0.5
    assert SS.MATCH_FRAC == r["still_match_frac"]
    assert SS.TRACK_GAP_S == r["still_gap_s"]
    assert r["phone_still_mode"] == "off"     # the phone: measured, no gain
    assert A.RESTRICTED_CONFIRM_N == 0          # k-of-N: measured, no gain - off


def test_a_hydrant_on_the_zoomed_look_never_alerts_a_walking_person_does():
    still = an_for([SMALL], CropOnly(still=True))
    assert payload.ZONE_INTRUSION not in types(run(still, moving_frames(12)))
    walker = an_for([SMALL], CropOnly())
    assert payload.ZONE_INTRUSION in types(run(walker, moving_frames(12)))
    # the old rule (no still check) alerted on the hydrant
    old = an_for([SMALL], CropOnly(still=True), restricted_still="off")
    assert payload.ZONE_INTRUSION in types(run(old, moving_frames(12)))


def test_filter_tracks_moved_stays_moved_and_forgets():
    f = SS.StillFilter()
    box = [0.40, 0.40, 0.45, 0.55]
    assert f.update([box], 0.0) == [False]
    assert f.update([[0.401, 0.401, 0.451, 0.551]], 0.3) == [False]   # jitter
    assert f.update([[0.43, 0.40, 0.48, 0.55]], 0.6) == [True]        # moved > half a width
    assert f.update([[0.43, 0.40, 0.48, 0.55]], 5.0) == [True]        # stood still: still live
    assert f.update([], 11.0) == []
    assert f.update([box], 11.3) == [False]                           # forgotten: new track


def test_two_things_keep_their_own_tracks():
    f = SS.StillFilter()
    hydrant, walker = [0.10, 0.50, 0.12, 0.55], [0.60, 0.40, 0.65, 0.60]
    f.update([hydrant, walker], 0.0)
    out = f.update([hydrant, [0.64, 0.40, 0.69, 0.60]], 0.3)
    assert out == [False, True]


def test_full_picture_boxes_count_at_once_in_zoom_mode():
    flt = SS.StillFilter()
    b = [0.4, 0.4, 0.5, 0.7]
    assert SS.live_boxes(flt, "zoom", [b], False, 0.0) == [b]
    assert SS.live_boxes(flt, "all", [b], False, 0.3) == []
    assert SS.live_boxes(flt, "off", [b], True, 0.6) == [b]


def test_still_frames_without_motion_keep_a_still_zoom_box_quiet():
    an = an_for([SMALL], CropOnly(still=True))
    out = [an.process(blank_frame(), now=MON_NOON + i * 0.33) for i in range(30)]
    assert payload.ZONE_INTRUSION not in types(out)
