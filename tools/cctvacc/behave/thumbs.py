"""cctv-b: contact sheets of every MEVA alert the bench scored FALSE, for a
person to adjudicate (MEVA tracks are activity-centric: a "false" alert may
be a real person nobody annotated). One 4 x 3 sheet per alert type, each
cell = the analysed frame at the alert time with the zone drawn (yellow)
and the human boxes (green); the person writes down which cells show a
real person IN the zone. CI artifact only - never committed.

    python tools/cctvacc/behave/thumbs.py --result behave.json --items items.json --out thumbs/
"""
from __future__ import annotations

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "edge", "shopbox"))


def frame_at(path, t):
    import cv2

    cap = cv2.VideoCapture(path)
    cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000.0)
    ok, f = cap.read()
    cap.release()
    return f if ok else None


def main(argv=None) -> int:
    import cv2
    import numpy as np

    from features import meva_gt

    ap = argparse.ArgumentParser()
    ap.add_argument("--result", required=True)
    ap.add_argument("--items", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--settings", default="before,after")
    ap.add_argument("--unchecked", action="store_true",
                    help="cctv-d: only false-scored alerts not yet in adjudication.json")
    a = ap.parse_args(argv)
    adj = {}
    if a.unchecked:
        from compare import look
        adj = json.load(open(os.path.join(HERE, "adjudication.json"), encoding="utf-8"))
    os.makedirs(a.out, exist_ok=True)
    res = json.load(open(a.result, encoding="utf-8"))
    items = {i["id"]: i for i in json.load(open(a.items, encoding="utf-8"))}
    index = []
    gts = {}
    for typ in ("intrusion", "crowd"):
        r = res.get(typ, {})
        for st in [x for x in a.settings.split(",") if x in r]:
            cells = []
            for c in r[st].get("clips", []):
                it = items.get(c["id"])
                if not it:
                    continue
                if c["id"] not in gts:
                    gts[c["id"]] = meva_gt(it, it.get("w") or 1920, it.get("h") or 1072)
                gt = gts[c["id"]]
                for t in c.get("fp_times", []):
                    if a.unchecked and (typ != "intrusion" or look(adj, c["id"], t)):
                        continue
                    f = frame_at(it["path"], t)
                    if f is None:
                        continue
                    h, w = f.shape[:2]
                    if c.get("zone"):
                        pts = np.array([[int(x * w), int(y * h)] for x, y in c["zone"]], np.int32)
                        cv2.polylines(f, [pts], True, (0, 255, 255), 2)
                    for g in gt.get(int(round(t * 30))) or []:
                        cv2.rectangle(f, (int(g[0] * w), int(g[1] * h)),
                                      (int(g[2] * w), int(g[3] * h)), (0, 255, 0), 1)
                    n = len(cells)
                    cv2.putText(f, "%s %s #%d %s t=%.1f" % (typ, st, n, c["id"][-14:], t), (6, 18),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 2)
                    cells.append(cv2.resize(f, (480, int(480 * h / w))))
                    index.append({"type": typ, "setting": st, "n": n, "id": c["id"],
                                  "split": c.get("split"), "t": t,
                                  "crowd_n": c.get("crowd_n")})
            for s0 in range(0, len(cells), 12):
                chunk = cells[s0:s0 + 12]
                hh = max(c.shape[0] for c in chunk)
                chunk = [cv2.copyMakeBorder(c, 0, hh - c.shape[0], 0, 0, cv2.BORDER_CONSTANT)
                         for c in chunk]
                while len(chunk) % 3:
                    chunk.append(np.zeros_like(chunk[0]))
                rows = [np.hstack(chunk[i:i + 3]) for i in range(0, len(chunk), 3)]
                cv2.imwrite(os.path.join(a.out, "%s_%s_%02d.jpg" % (typ, st, s0 // 12)),
                            np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 80])
    json.dump(index, open(os.path.join(a.out, "index.json"), "w"), indent=1)
    print("thumbs: %d false alerts drawn" % len(index))
    return 0


if __name__ == "__main__":
    sys.exit(main())
