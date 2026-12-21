#!/usr/bin/env python3
"""speedproof guard — fail when a measured screen got > 20% slower.

    python3 tools/speedproof/guard.py perf_out/perf2gb.json [tools/speedproof/baseline.json]
    python3 tools/speedproof/guard.py a/perf2gb.json --write-baseline out.json [b/perf2gb.json ...]

Input: perf2gb.json from tools/perf2gb/collect.py (perf2gb.yml, 2 GB
emulator profile). Every timed screen open of every perf flow is a "screen"
(`ready_ms`: tap -> page fully shown, no spinner), plus the process-cold
route opens (`route_cold`, app killed -> icon -> screen first frame).

A screen REGRESSES when it is slower than baseline by more than `slack_pct`
percent AND by more than `floor_ms` (one or two emulator frames of jitter on
a 300 ms screen are not a regression). A screen in the baseline that was not
measured (or timed out) also fails: a broken measurement must not pass.
Baselines are only ever LOWERED by hand after a real speed fix (see
owner_actions/SPEED_PROOF_BN.md); a "provisional" baseline only reports.
"""
import json
import math
import statistics
import sys


def measured(perf):
    """{screen label: ready ms or None} from a perf2gb.json dict."""
    out = {}
    for f in perf.get("flows") or []:
        for label, o in (f.get("opens") or {}).items():
            if not isinstance(o, dict):
                continue
            out[label] = None if o.get("timed_out") else o.get("ready_ms")
    for route, v in ((perf.get("route_cold") or {}).get("summary") or {}).items():
        out["proc_" + route] = v.get("frame_ms_median")
    return out


def compare(base, got):
    slack = float(base.get("slack_pct", 20)) / 100.0
    floor = float(base.get("floor_ms", 50))
    bad = []
    for screen, ref in sorted((base.get("screens") or {}).items()):
        ms = got.get(screen)
        if ms is None:
            bad.append({"screen": screen, "baseline_ms": ref, "ms": None, "why": "not measured / timed out"})
            continue
        if ms > ref * (1 + slack) and ms - ref > floor:
            bad.append({"screen": screen, "baseline_ms": ref, "ms": ms,
                        "why": "+%d%% (+%d ms)" % (round((ms / ref - 1) * 100), ms - ref)})
    return bad


def samples_of(perf):
    """{screen label: [every measured ms]} — all repeat passes (`samples`)
    of one perf2gb.json, timeouts left out."""
    out = {}
    for f in perf.get("flows") or []:
        for label, o in (f.get("opens") or {}).items():
            if not isinstance(o, dict):
                continue
            xs = o.get("samples") or [None if o.get("timed_out") else o.get("ready_ms")]
            # like measured(): a later flow's open of the same label wins
            # (p02b, 500 messages, over p02)
            out[label] = [x for x in xs if isinstance(x, (int, float)) and x > 0]
    for route, v in ((perf.get("route_cold") or {}).get("summary") or {}).items():
        x = v.get("frame_ms_median")
        if isinstance(x, (int, float)) and x > 0:
            out.setdefault("proc_" + route, []).append(x)
    return out


def baseline_from(perfs, run_ids=()):
    """A new baseline from one or more runs (same code): each screen = the
    MEDIAN of every sample of every run, rounded UP to 10 ms. One run alone
    gave a lucky-or-unlucky single sample per screen (baseline of run
    44049733148: credits_warm 380 ms against a 500 ms typical open)."""
    if isinstance(perfs, dict):
        perfs = [perfs]
    allx = {}
    for perf in perfs:
        for k, xs in samples_of(perf).items():
            allx.setdefault(k, []).extend(xs)
    return {"slack_pct": 20, "floor_ms": 50, "run_id": ",".join(str(r) for r in run_ids),
            "provisional": False,
            "samples_per_screen": {k: len(v) for k, v in sorted(allx.items()) if v},
            "screens": {k: int(math.ceil(statistics.median(v) / 10.0) * 10)
                        for k, v in sorted(allx.items()) if v}}


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    if "--write-baseline" in argv:
        i = argv.index("--write-baseline")
        out = argv[i + 1]
        perfs = [json.load(open(p)) for p in argv[1:i] + argv[i + 2:]]
        b = baseline_from(perfs, [p.get("run_id", "") for p in perfs])
        json.dump(b, open(out, "w"), indent=1)
        print("baseline written: %s (%d screens, %d runs)" % (out, len(b["screens"]), len(perfs)))
        return 0
    perf = json.load(open(argv[1]))
    got = measured(perf)
    bpath = argv[2] if len(argv) > 2 and not argv[2].startswith("--") else "tools/speedproof/baseline.json"
    base = json.load(open(bpath))
    bad = compare(base, got)
    print("| screen | baseline ms | now ms | |")
    print("|---|---|---|---|")
    for s in sorted(set(base.get("screens", {})) | set(got)):
        ref = base.get("screens", {}).get(s)
        b = [x for x in bad if x["screen"] == s]
        print("| %s | %s | %s | %s |" % (s, ref if ref is not None else "new", got.get(s),
                                       ("REGRESSED " + b[0]["why"]) if b else "ok"))
    if bad and not base.get("provisional"):
        for b in bad:
            print("::error::speed regression %s: %s (baseline %s ms, now %s ms)"
                  % (b["screen"], b["why"], b["baseline_ms"], b["ms"]))
        return 1
    if bad:
        print("provisional baseline: %d differences reported, not failing" % len(bad))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
