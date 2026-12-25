"""cctv-b: the behaviour review rules (shopbox/behave.py) — fight and
hand-to-pocket / possible concealment. Pure rules, pinned here; measured on
openly licensed sets by tools/cctvacc/behave (CI)."""
from shopbox import behave as B

A = [0.30, 0.30, 0.45, 0.80, 0.9]
Bx = [0.43, 0.31, 0.58, 0.80, 0.9]          # touching A, same size
FAR = [0.80, 0.30, 0.95, 0.80, 0.9]
SMALL = [0.44, 0.60, 0.48, 0.70, 0.9]       # much smaller = further away
HOT = [20.0, 0.5, 22.0]
CALM = [3.0, 0.05, 3.0]


def test_close_pair_geometry():
    assert B.close_pair(A, Bx)
    assert not B.close_pair(A, FAR)
    assert not B.close_pair(A, SMALL)       # different distance from the camera


def test_fight_fires_after_enough_violent_frames_then_quiet():
    r = B.FightRule()
    fired = [r.step(i / 6.0, [A, Bx], [HOT, HOT]) for i in range(B.FIGHT_HITS + 2)]
    first = [i for i, f in enumerate(fired) if f]
    assert first and first[0] == B.FIGHT_HITS - 1
    assert fired[first[0]]["type"] == B.FIGHT
    assert len(first) == 1                   # quiet for FIGHT_QUIET_S afterwards
    later = r.step(B.FIGHT_QUIET_S + 5.0, [A, Bx], [HOT, HOT])
    assert later and later["type"] == B.FIGHT


def test_calm_pair_one_mover_or_far_pair_never_fight():
    for boxes, energy in (([A, Bx], [CALM, CALM]),       # hug / talk: close but calm
                          ([A, Bx], [HOT, CALM]),        # one person moving
                          ([A, FAR], [HOT, HOT]),        # two people apart
                          ([A], [HOT])):                 # one person
        r = B.FightRule()
        assert not any(r.step(i / 6.0, boxes, energy) for i in range(20))


def test_fight_needs_hits_within_the_window():
    r = B.FightRule({"window": 4, "hits": 3})
    seq = [HOT, CALM, CALM, HOT, CALM, CALM, HOT]       # never 3 of 4
    assert not any(r.step(i / 6.0, [A, Bx], [e, e]) for i, e in enumerate(seq))


def _kp(wrist_l, wrist_r):
    """17 COCO keypoints of a standing person (shoulders y .3, hips y .6)."""
    kp = [[0.5, 0.2, 0.9]] * 17
    kp = [list(p) for p in kp]
    kp[5], kp[6] = [0.45, 0.30, 0.9], [0.55, 0.30, 0.9]
    kp[11], kp[12] = [0.46, 0.60, 0.9], [0.54, 0.60, 0.9]
    kp[9], kp[10] = list(wrist_l) + [0.9], list(wrist_r) + [0.9]
    return kp


POCKET_L = (0.46, 0.62)
BODY_L = (0.47, 0.45)
AWAY_L = (0.20, 0.30)
REST_R = (0.56, 0.45)
BOX = [0.35, 0.15, 0.65, 0.95, 0.9]


def test_hand_state():
    st = B.hand_state(_kp(POCKET_L, REST_R))
    assert st["l"] == "pocket" and st["r"] == "body"
    assert B.hand_state(_kp(AWAY_L, REST_R))["l"] == "away"
    low = _kp(POCKET_L, REST_R)
    low[11], low[12] = [0.46, 0.6, 0.1], [0.54, 0.6, 0.1]
    assert B.hand_state(low) == {"l": "?", "r": "?"}     # no hips seen: no guess


def _run(seq, cfg=None):
    r = B.PocketRule(cfg)
    out = []
    for i, w in enumerate(seq):
        out += [(i, h["type"]) for h in r.step(i / 6.0, [BOX], {"0": _kp(w, REST_R)})]
    return out


def test_hand_to_pocket_and_concealment():
    # hand on the body, then into the pocket and kept there -> hand_to_pocket
    hits = _run([BODY_L] * 3 + [POCKET_L] * 4)
    assert [t for _, t in hits] == [B.HAND_TO_POCKET]
    # a reach first -> possible concealment
    hits = _run([AWAY_L] * 2 + [BODY_L] + [POCKET_L] * 3)
    assert [t for _, t in hits] == [B.CONCEAL]


def test_pocket_needs_hold_and_a_hand_that_was_out():
    assert _run([POCKET_L] * 10) == []                   # always in the pocket: no event
    assert _run([BODY_L, POCKET_L, BODY_L, POCKET_L, BODY_L]) == []   # never held
    hits = _run([BODY_L, POCKET_L, POCKET_L] * 3)        # repeated: quiet per person
    assert len(hits) == 1


def test_a_behaviour_label_ships_only_above_its_measured_bar():
    import json
    import os

    p = os.path.join(os.path.dirname(B.__file__), "cctv_thresholds.json")
    spec = json.load(open(p, encoding="utf-8"))["behave"]
    bar = spec["bar_precision"]
    assert bar >= 0.9
    for name in ("fight", "theft_concealment", "hand_to_pocket"):
        lab = spec[name]
        m = lab["measured"]
        assert m["run"] and 0.0 <= m["precision"] <= 1.0
        if lab["enabled"]:                 # the LOWER 95 % bound must clear the bar
            assert m["p_ci"][0] >= bar, name
    # measured today: all three stay off (honest, see CCTV_BENCH_24DEC_BN.md)
    assert not any(spec[n]["enabled"] for n in ("fight", "theft_concealment", "hand_to_pocket"))
