"""cctv-b: download + verify the openly licensed behaviour sets (sets.json)
on the CI runner. Nothing downloaded is ever committed; the runner deletes
it after the run.

  bus_violence   one zip (Zenodo, md5 checked) -> Violence/ NoViolence/ clips
  shoplifting    two rar files (Zenodo, md5 checked) -> shoplifting / normal
  meva           5-minute CCTV clips (public S3: size + ETag checked) and the
                 human annotations at a PINNED git commit; each clip is
                 re-encoded ONCE with ffmpeg to 640 px wide at 6 fps (the
                 bench never needs more; the Shop Box itself analyses 3 fps
                 at 640 px)

    python tools/cctvacc/behave/fetch_sets.py --set meva --out /tmp/b [--part 0/4]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
UA = "AssistoCCTVBench/1.0 (https://lifeassisto.com; CI accuracy bench)"
VIDEO_EXT = (".mp4", ".avi", ".mkv", ".mov", ".webm", ".mpg", ".mpeg", ".m4v", ".3gp", ".wmv")
MEVA_FPS = 6
MEVA_W = 640


def load_sets(path: str = os.path.join(HERE, "sets.json")) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _hash(p: str, algo: str) -> str:
    h = hashlib.new(algo)
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def download(url: str, dst: str, size: int = 0, md5: str = "", tries: int = 6) -> str:
    """Download to dst (resumable through retries); verify size / md5."""
    if os.path.exists(dst) and (not size or os.path.getsize(dst) == size) and \
            (not md5 or _hash(dst, "md5") == md5):
        return dst
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=180) as r, open(dst + ".part", "wb") as f:
                while True:
                    b = r.read(1 << 20)
                    if not b:
                        break
                    f.write(b)
            got = os.path.getsize(dst + ".part")
            if size and got != size:
                raise IOError("size %d != %d" % (got, size))
            if md5 and _hash(dst + ".part", "md5") != md5:
                raise IOError("md5 mismatch")
            os.replace(dst + ".part", dst)
            return dst
        except Exception as e:  # noqa: BLE001 — retry any network error
            last = e
            print("  retry %d %s: %s" % (i + 1, os.path.basename(dst), e), flush=True)
            time.sleep(20 * (i + 1))
    raise SystemExit("download failed: %s (%s)" % (url, last))


def head_etag(url: str) -> str:
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        return (r.headers.get("ETag") or "").strip('"')


def videos_under(root: str):
    out = []
    for dp, _, fs in os.walk(root):
        for f in fs:
            if f.lower().endswith(VIDEO_EXT):
                out.append(os.path.join(dp, f))
    return sorted(out)


def _split_by_name(name: str) -> str:
    """Deterministic 50 / 50 split for sets without an official one."""
    return "dev" if int(hashlib.sha1(name.encode()).hexdigest(), 16) % 2 == 0 else "held"


# ------------------------------------------------------------------ sets
def fetch_bus(out: str) -> list:
    s = load_sets()["bus_violence"]
    os.makedirs(out, exist_ok=True)
    z = download(s["url"], os.path.join(out, "bus.zip"), s["size"], s["md5"])
    root = os.path.join(out, "bus")
    if not os.path.isdir(root):
        subprocess.run(["unzip", "-q", "-o", z, "-d", root], check=True)
    os.remove(z)
    test_names = set()
    for dp, _, fs in os.walk(root):
        for f in fs:
            if f.lower().endswith(".txt") and "test" in f.lower():
                with open(os.path.join(dp, f), encoding="utf-8", errors="replace") as fh:
                    for line in fh:
                        line = line.strip()
                        if line:
                            test_names.add(os.path.splitext(os.path.basename(line))[0])
    items = []
    for p in videos_under(root):
        parts = [x.lower() for x in p.split(os.sep)]
        if "noviolence" in parts or any(x.startswith("noviolence") or x.startswith("non") for x in parts):
            label = "normal"
        elif "violence" in parts or any(x.startswith("violence") for x in parts):
            label = "fight"
        else:
            continue
        stem = os.path.splitext(os.path.basename(p))[0]
        split = "held" if (stem in test_names) else "dev"
        items.append({"set": "bus", "id": "bus/" + stem, "path": p, "label": label,
                      "split": split})
    print("bus_violence: %d clips (%d fight), test list %d names" % (
        len(items), sum(1 for i in items if i["label"] == "fight"), len(test_names)))
    return items


def _unrar(path: str, dst: str) -> None:
    os.makedirs(dst, exist_ok=True)
    for cmd in (["7z", "x", "-y", "-o" + dst, path], ["unrar", "x", "-o+", path, dst + "/"],
                ["bsdtar", "-xf", path, "-C", dst]):
        try:
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL)
            return
        except (OSError, subprocess.CalledProcessError) as e:
            print("  extractor %s failed: %s" % (cmd[0], e))
    raise SystemExit("cannot extract " + path)


def fetch_shoplift(out: str) -> list:
    s = load_sets()["shoplifting"]
    os.makedirs(out, exist_ok=True)
    items = []
    for f in s["files"]:
        dst = os.path.join(out, "shop_" + f["label"])
        if not os.path.isdir(dst):
            r = download(f["url"], os.path.join(out, f["name"]), f["size"], f["md5"])
            _unrar(r, dst)
            os.remove(r)
        for p in videos_under(dst):
            stem = os.path.splitext(os.path.basename(p))[0]
            label = "theft" if f["label"] == "shoplifting" else "normal"
            # trims of ONE source video ("main100_Trim2", "main100_Trim5") stay
            # in the same half, so held-out never sees a cut of a dev video
            src = re.sub(r"[_\- ]*trim\d*$", "", stem, flags=re.I)
            items.append({"set": "shop", "id": "shop/%s/%s" % (f["label"], stem), "path": p,
                          "label": label, "split": _split_by_name(f["label"] + "/" + src)})
    print("shoplifting: %d clips (%d theft)" % (len(items), sum(1 for i in items if i["label"] == "theft")))
    return items


def meva_part(clips: list, part: str) -> list:
    if not part:
        return clips
    k, n = (int(x) for x in part.split("/"))
    return [c for i, c in enumerate(clips) if i % n == k]


def fetch_meva(out: str, part: str = "") -> list:
    s = load_sets()["meva"]
    os.makedirs(out, exist_ok=True)
    items = []
    for c in meva_part(s["clips"], part):
        name = c["clip"]
        mp4 = os.path.join(out, name + ".mp4")
        ann = {}
        sub = "/".join(c["key"].split("/")[1:3])          # date/hour
        for kind in ("geom", "types", "activities"):
            p = os.path.join(out, "%s.%s.yml" % (name, kind))
            download(s["ann_base"] + "%s/%s.%s.yml" % (sub, name, kind), p)
            ann[kind] = p
        if not os.path.exists(mp4):
            url = s["video_base"] + c["key"]
            etag = head_etag(url)
            if etag != c["etag"]:
                raise SystemExit("MEVA %s changed upstream: ETag %s != %s" % (name, etag, c["etag"]))
            raw = download(url, os.path.join(out, name + ".avi"), c["size"])
            print("  %s sha256 %s" % (name, _hash(raw, "sha256")), flush=True)
            wh = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0",
                                 "-show_entries", "stream=width,height", "-of", "csv=p=0", raw],
                                check=True, capture_output=True, text=True).stdout.strip()
            with open(mp4 + ".size", "w") as fh:
                fh.write(wh)
            subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", raw,
                            "-vf", "fps=%d,scale=%d:-2" % (MEVA_FPS, MEVA_W), "-an",
                            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                            "-pix_fmt", "yuv420p", mp4 + ".part.mp4"], check=True, timeout=3600)
            os.replace(mp4 + ".part.mp4", mp4)
            os.remove(raw)
        w, h = 1920, 1072
        try:
            with open(mp4 + ".size") as fh:
                w, h = (int(x) for x in fh.read().strip().split(",")[:2])
        except (OSError, ValueError):
            pass
        items.append({"set": "meva", "id": "meva/" + name, "path": mp4, "label": "",
                      "split": c["split"], "ann": ann, "fps": MEVA_FPS, "w": w, "h": h})
    print("meva: %d clips" % len(items))
    return items


FETCHERS = {"bus": fetch_bus, "shop": fetch_shoplift, "meva": fetch_meva}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", required=True, choices=sorted(FETCHERS))
    ap.add_argument("--out", required=True)
    ap.add_argument("--part", default="")
    ap.add_argument("--list", default="", help="write the item list (json) here")
    a = ap.parse_args(argv)
    items = fetch_meva(a.out, a.part) if a.set == "meva" else FETCHERS[a.set](a.out)
    if a.list:
        with open(a.list, "w", encoding="utf-8") as f:
            json.dump(items, f, indent=1)
    return 0 if items else 1


if __name__ == "__main__":
    sys.exit(main())
