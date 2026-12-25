"""Write manifest.json (+ offline/manifest.json inside the assets dir) for a map-tiles build.

    python manifest.py DIST_DIR ASSETS_DIR VERSION SOURCES_JSON
DIST_DIR holds the release files (pmtiles + map_assets.tar.gz are added after this runs, so
the tarball is listed by the caller); ASSETS_DIR is the tree that becomes map_assets.tar.gz.
"""
import datetime
import hashlib
import json
import os
import sys

DHAKA_BBOX = [90.30, 23.68, 90.53, 23.92]
# city-blood-best: the whole Dhaka offline pack (tiles + fonts + sprites) must
# stay small enough for a 2 GB phone on mobile data. Measured 20 Nov: 35.6 MB
# tiles (run 43979150359). Over budget = a ::warning:: in the build summary
# and "budget_ok": false in offline/manifest.json (the owner sees it).
PACK_BUDGET_BYTES = 60 * 1024 * 1024


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def entry(path, name=None):
    return {"name": name or os.path.basename(path), "bytes": os.path.getsize(path), "sha256": sha(path)}


def pack_sizes(offline, assets, budget=PACK_BUDGET_BYTES):
    """city-blood-best: the size the phone really downloads. `files` (tiles)
    were all the app summed before; fonts + sprites come with the pack too.
    Adds tiles_bytes, assets_bytes, total_bytes, budget_bytes, budget_ok."""
    tiles = sum(int(f.get("bytes") or 0) for f in offline.get("files") or ())
    extra = 0
    for rel in list(offline.get("fonts") or ()) + list(offline.get("sprites") or ()):
        p = os.path.join(assets, rel)
        if os.path.isfile(p):
            extra += os.path.getsize(p)
    offline.update(tiles_bytes=tiles, assets_bytes=extra, total_bytes=tiles + extra,
                   budget_bytes=budget, budget_ok=tiles + extra <= budget)
    return offline


def main(dist, assets, version, sources_json):
    sources = json.load(open(sources_json))
    off = os.path.join(assets, "offline")
    os.makedirs(off, exist_ok=True)
    fonts = []
    fdir = os.path.join(assets, "fonts")
    for stack in sorted(os.listdir(fdir)):
        if not os.path.isdir(os.path.join(fdir, stack)):
            continue  # OFL.txt
        for rng in sorted(os.listdir(os.path.join(fdir, stack))):
            if stack.startswith("Noto Sans Bengali") or rng in ("0-255.pbf", "256-511.pbf", "8192-8447.pbf"):
                fonts.append(f"fonts/{stack}/{rng}")
    offline = {
        "version": version, "bbox": DHAKA_BBOX, "maxzoom": 15,
        "files": [entry(os.path.join(dist, n)) for n in ("dhaka_base.pmtiles", "dhaka_buildings.pmtiles")],
        "fonts": fonts,
        "sprites": [f"sprites/v1/{t}{r}.{e}" for t in ("light", "night") for r in ("", "@2x") for e in ("json", "png")],
        "credits": "© OpenStreetMap contributors · Overture Maps · Copernicus",
    }
    pack_sizes(offline, assets)
    if not offline["budget_ok"]:
        print("::warning::Dhaka offline pack %.1f MB is over the %.0f MB budget"
              % (offline["total_bytes"] / 1048576.0, PACK_BUDGET_BYTES / 1048576.0),
              file=sys.stderr)   # stdout is sizes.json
    json.dump(offline, open(os.path.join(off, "manifest.json"), "w"), indent=1)
    files = [entry(os.path.join(dist, n)) for n in sorted(os.listdir(dist)) if n.endswith(".pmtiles")]
    manifest = {
        "version": version,
        "built_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "sources": sources,
        "files": files,
        "credits": offline["credits"],
    }
    json.dump(manifest, open(os.path.join(dist, "manifest.partial.json"), "w"), indent=1)
    total = sum(f["bytes"] for f in files)
    print(json.dumps({"total_pmtiles_bytes": total, "files": {f["name"]: f["bytes"] for f in files},
                      "dhaka_pack": {k: offline[k] for k in ("tiles_bytes", "assets_bytes", "total_bytes",
                                                             "budget_bytes", "budget_ok")}}, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:5])
