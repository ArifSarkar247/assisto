"""cctv-c: the Shop Box fight check (shopbox/fight.py) computes EXACTLY the
bench's inputs (tools/cctvacc/behave features.py / learn.py / x3d_feats.py),
runs its window / gate / quiet logic as documented, and the label stays OFF
until the lower 95 % bound of its measured precision clears the bar."""
import json
import os
import sys

import numpy as np

from shopbox import fight as F

HERE = os.path.dirname(os.path.abspath(__file__))
BEHAVE = os.path.abspath(os.path.join(HERE, "..", "..", "..", "tools", "cctvacc", "behave"))
sys.path.insert(0, BEHAVE)


def _frames(n=4, seed=0):
    rng = np.random.default_rng(seed)
    base = rng.integers(0, 255, (360, 640, 3), dtype=np.uint8)
    out = []
    for i in range(n):
        f = np.roll(base, 3 * i, axis=1).copy()
        f[100:300, 200 + 5 * i:260 + 5 * i] = 255 - f[100:300, 200 + 5 * i:260 + 5 * i]
        out.append(f)
    return out


def test_cues_equal_the_bench():
    import cv2
    import features as FE
    import learn as L

    fr = _frames(3)
    g = [cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) for f in fr]
    boxes = [[0.30, 0.25, 0.45, 0.85, 0.8], [0.42, 0.3, 0.6, 0.85, 0.5]]
    assert F.energy(g[1], g[0], boxes[0]) == FE.energy(g[1], g[0], boxes[0])
    a = F.flow_feats(g[1], g[0], boxes, None)
    b = FE.flow_feats(g[1], g[0], boxes, None)
    assert a[0] == b[0] and a[1] == b[1]
    a2 = F.flow_feats(g[2], g[1], boxes, a[2])
    b2 = FE.flow_feats(g[2], g[1], boxes, b[2])
    assert a2[0] == b2[0]
    rows = [{"p": boxes, "e": [[10, 0.4, 9]] * 2, "f": a2[0], "fg": a2[1]},
            {"p": boxes, "e": [[12, 0.5, 9]] * 2, "f": a[0], "fg": a[1]}]
    assert np.allclose(F.flow_vec(rows), L.flow_vec(rows))


def test_x3d_input_equals_the_bench():
    import x3d_feats as X

    fr = _frames(4)
    boxes = [[0.30, 0.25, 0.45, 0.85], [0.42, 0.3, 0.6, 0.85]]
    assert F.crop_box(boxes, 640, 360) == X.crop_box(boxes, 640, 360)
    assert F.crop_box([], 640, 360) is None
    a = F.clip_tensor(fr, F.crop_box(boxes, 640, 360))
    b = X.clip_tensor(fr, X.crop_box(boxes, 640, 360))
    assert a.shape == (1, 3, 4, F.SIDE, F.SIDE) and np.allclose(a, b)
    assert np.allclose(F.clip_tensor(fr, None), X.clip_tensor(fr, None))
    assert F.SIDE == X.SIDE and F.SPAN_S == X.SPAN_S and F.STEP_S == X.STEP_S


def _head(gate=0.0, thr=0.6, cue_b=0.0, x3d_b=0.0):
    return F.FightHead({"cue": {"mu": [0.0] * 24, "sd": [1.0] * 24, "w": [0.0] * 24, "b": cue_b},
                        "x3d": {"mu": [0.0] * 400, "sd": [1.0] * 400, "w": [0.0] * 400, "b": x3d_b},
                        "thr": thr, "gate": gate})


class _X3D:
    def __init__(self):
        self.runs = 0

    def logits(self, x):
        assert x.shape == (1, 3, 4, F.SIDE, F.SIDE)
        self.runs += 1
        return np.zeros(400)


def _feed(w, seconds=9.0, fps=6.0):
    fr = _frames(6)
    boxes = [[0.30, 0.25, 0.45, 0.85, 0.8], [0.42, 0.3, 0.6, 0.85, 0.6]]
    out = []
    for i in range(int(seconds * fps)):
        hit = w.step(i / fps, fr[i % 6], boxes)
        if hit:
            out.append((round(i / fps, 2), hit))
    return out


def test_windows_every_step_and_one_alert_per_quiet_period():
    x = _X3D()
    w = F.FightWatch(_head(cue_b=3.0, x3d_b=3.0), x)       # both heads ~0.95
    hits = _feed(w, seconds=9.0)
    assert len(hits) == 1 and hits[0][1]["type"] == "fight"
    assert w.stats["windows"] == 4 and x.runs == 4           # 1.6 s, then every 2 s
    assert w.stats["flow_ms"] > 0


def test_the_flow_gate_skips_the_video_model():
    x = _X3D()
    w = F.FightWatch(_head(gate=0.9, cue_b=-3.0, x3d_b=3.0), x)   # cue ~0.05 < gate
    assert _feed(w) == []
    assert x.runs == 0 and w.stats["gated_out"] == w.stats["windows"] > 0


def test_below_the_threshold_no_alert():
    w = F.FightWatch(_head(thr=0.99, cue_b=0.0, x3d_b=0.0), _X3D())   # 0.5 < 0.99
    assert _feed(w) == []


def test_head_file_loads_or_is_none(tmp_path):
    assert F.FightHead.load(str(tmp_path / "missing.json")) is None
    p = tmp_path / "h.json"
    h = _head()
    p.write_text(json.dumps({"cue": {"mu": [0] * 24, "sd": [1] * 24, "w": [0] * 24, "b": 0},
                             "x3d": {"mu": [0] * 400, "sd": [1] * 400, "w": [0] * 400, "b": 0},
                             "thr": 0.7, "gate": 0.3, "run": "x"}))
    got = F.FightHead.load(str(p))
    assert got.thr == 0.7 and got.gate == 0.3 and got.meta["run"] == "x" and h.thr == 0.6


def test_fight_label_stays_off_below_the_bar():
    spec = json.load(open(os.path.join(os.path.dirname(F.__file__), "cctv_thresholds.json"),
                          encoding="utf-8"))["behave"]
    fight = spec["fight"]
    edge = fight.get("shopbox_edge")
    if edge:                                    # cctv-c: measured in the box's own code
        assert edge["run"] and 0.0 <= (edge["precision"] or 0.0) <= 1.0
        assert fight["enabled"] is (edge["p_ci"][0] >= spec["bar_precision"]) or not fight["enabled"]
    if fight["enabled"]:
        assert (edge or fight["measured"])["p_ci"][0] >= spec["bar_precision"]
