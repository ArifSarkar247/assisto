"""cctv-d: every intrusion setting of a bench result (evaluate.py) against a
base setting, per half (development / held-out): ledger precision, the
CHECKED precision (false-scored alerts looked at by eye: adjudication.json),
event recall, all with 95 % Wilson intervals, and per camera which alerts the
setting added or removed. A false-scored alert nobody has looked at yet is
listed as "unchecked" and counted as false (never in our favour).

    python tools/cctvacc/behave/compare.py --result behave.json --base main
"""
from __future__ import annotations

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def wilson(k, n):
    import math
    if n == 0:
        return (0.0, 1.0)
    z = 1.96
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    r = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (max(0.0, (c - r) / d), min(1.0, (c + r) / d))


def cam(cid: str) -> str:
    return cid.rsplit(".", 1)[-1]


def look(adj: dict, cid: str, t: float):
    for k, v in (adj.get(cam(cid)) or {}).items():
        if abs(float(k) - t) <= 1.0:
            return v
    return None


def checked(clips, adj, split):
    ok = bad = unchecked = 0
    for c in clips:
        if c["split"] != split:
            continue
        ok += c["tp"]
        for t in c["fp_times"]:
            v = look(adj, c["id"], t)
            if v == "person":
                ok += 1
            elif v is None:
                unchecked += 1
                bad += 1
            else:
                bad += 1
    return ok, bad, unchecked


def fmt(k, n):
    if not n:
        return "-"
    lo, hi = wilson(k, n)
    return "%.1f%% [%.1f-%.1f] (%d/%d)" % (100.0 * k / n, 100 * lo, 100 * hi, k, n)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--result", required=True)
    ap.add_argument("--base", default="main")
    ap.add_argument("--type", default="intrusion")
    ap.add_argument("--adjudication", default=os.path.join(HERE, "adjudication.json"))
    a = ap.parse_args(argv)
    res = json.load(open(a.result, encoding="utf-8")).get(a.type) or {}
    adj = json.load(open(a.adjudication, encoding="utf-8"))
    if a.base not in res:
        print("no base setting %r" % a.base)
        return 1
    base = {c["id"]: c for c in res[a.base]["clips"]}
    for name, r in res.items():
        print("== %s" % name)
        for sp in ("dev", "held"):
            x = r[sp]
            ok, bad, unc = checked(r["clips"], adj, sp)
            print("  %-4s recall %-28s ledger P %-28s checked P %-28s unchecked %d" % (
                sp, fmt(x["found"], x["events"]), fmt(x["tp"], x["tp"] + x["fp"]),
                fmt(ok, ok + bad), unc))
        if name == a.base:
            continue
        for c in r["clips"]:
            b = base.get(c["id"])
            if not b:
                continue
            mine = sorted(c.get("tp_times", []) + c["fp_times"])
            theirs = sorted(b.get("tp_times", []) + b["fp_times"])
            add = [t for t in mine if not any(abs(t - u) <= 1.0 for u in theirs)]
            rem = [t for t in theirs if not any(abs(t - u) <= 1.0 for u in mine)]
            if add or rem or c["found"] != b["found"]:
                def lab(t, cc):
                    if t in cc.get("tp_times", []):
                        return "%.1f:tp" % t
                    return "%.1f:%s" % (t, look(adj, cc["id"], t) or "UNCHECKED")
                print("    %s %-5s found %d->%d/%d  +[%s]  -[%s]" % (
                    c["split"], cam(c["id"]), b["found"], c["found"], c["events"],
                    " ".join(lab(t, c) for t in add), " ".join(lab(t, b) for t in rem)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
