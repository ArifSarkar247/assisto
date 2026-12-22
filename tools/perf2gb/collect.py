#!/usr/bin/env python3
"""perf2gb: turn one run's evidence (tools/perf2gb/run_perf.sh) into
perf2gb.json + perf2gb.md.

usage: collect.py <perf_out dir> [--profile 2gb] [--run-id N]

Targets (owner order 27 Oct): cold start to interactive home <= 3.0 s on the
2 GB profile (quality bar: < 3.5 s on 2 GB, < 2 s on a mid phone), screen open
<= 800 ms, frame p90 <= 16 ms with < 5 % janky frames, PSS <= 250 MB, no
low-memory kill.
"""
import json
import re
import statistics
import sys
from pathlib import Path

TARGET = {"cold_home_ms": 3000, "open_ms": 800, "frame_p90_ms": 16.0,
          "janky_pct": 5.0, "pss_mb": 250,
          # photoperf2: a flow that samples "<id>__before" (Photo Studio) is
          # judged on its OWN memory: peak PSS minus that baseline. The
          # logged-in test app already sits at ~300 MB before the studio
          # opens (34 MB test photo + earlier flows), so the absolute 250 MB
          # cannot be measured here; the baseline is reported next to it.
          "delta_pss_mb": 150}
COLD_BAR = {"2gb": 3500, "mid": 2000}


def _read(p):
    try:
        return Path(p).read_text(errors="replace")
    except OSError:
        return ""


def parse_device(out):
    d = {}
    for line in _read(out / "device.txt").splitlines():
        if "=" in line and not line.startswith(" "):
            k, v = line.split("=", 1)
            d[k.strip()] = v.strip()
        m = re.match(r"MemTotal:\s+(\d+) kB", line)
        if m:
            d["mem_total_mb"] = round(int(m.group(1)) / 1024)
    return d


# ------------------------------------------------------------------ logcat
LINE = re.compile(r"^\s*(\d+\.\d+)\s+\d+\s+\d+\s+([VDIWEF])\s+(\S+?)\s*:\s?(.*)$")


def logcat_lines(out):
    for raw in _read(out / "live_logcat.txt").splitlines():
        m = LINE.match(raw)
        if m:
            yield float(m.group(1)) * 1000, m.group(3), m.group(4)


def parse_cold(out):
    """One row per cold start: am start -W TotalTime + app marks relative to
    the ActivityTaskManager START line (both device clock)."""
    lines = list(logcat_lines(out))
    starts = [(ts, msg) for ts, tag, msg in lines
              if tag.startswith("ActivityTaskManager") and "START u0" in msg
              and "com.assisto.assisto" in msg]
    marks = []
    for ts, tag, msg in lines:
        m = re.search(r"ASSISTO_PERF (\w+) (\d{12,})", msg)
        if m:
            marks.append((int(m.group(2)), m.group(1)))
    displayed = []
    for ts, tag, msg in lines:
        m = re.search(r"Displayed com\.assisto\.assisto/\S+: \+(?:(\d+)s)?(\d+)ms", msg)
        if m:
            displayed.append((ts, int(m.group(1) or 0) * 1000 + int(m.group(2))))
    begins = []
    for line in _read(out / "cold" / "markers.txt").splitlines():
        p = line.split()
        if len(p) == 4 and p[0] == "COLD_BEGIN":
            begins.append((p[1], int(p[2]), int(p[3])))
    rows = []
    for label, i, host_t in begins:
        am = _read(out / "cold" / f"{label}_{i}.txt")
        tt = re.search(r"TotalTime:\s*(\d+)", am)
        row = {"label": label, "n": i, "am_total_ms": int(tt.group(1)) if tt else None}
        # the START line closest after this begin (clocks are the same host)
        cand = [s for s in starts if s[0] >= host_t - 3000]
        if cand:
            t0 = cand[0][0]
            nxt = [s[0] for s in starts if s[0] > t0 + 1]
            t1 = nxt[0] if nxt else t0 + 20000
            for ts, name in marks:
                if t0 - 500 <= ts < t1:
                    row.setdefault(name + "_ms", int(ts - t0))
            for ts, ms in displayed:
                if t0 <= ts < t1:
                    row.setdefault("displayed_ms", ms)
        rows.append(row)
    def med(label, key):
        v = [r[key] for r in rows if r["label"] == label and r.get(key) is not None]
        return int(statistics.median(v)) if v else None
    summary = {}
    for label, screen in (("fresh", "language_frame_ms"), ("home", "home_frame_ms")):
        summary[label] = {
            "runs": len([r for r in rows if r["label"] == label]),
            "am_total_ms_median": med(label, "am_total_ms"),
            "first_frame_ms_median": med(label, "first_frame_ms"),
            "screen_ms_median": med(label, screen),
            "displayed_ms_median": med(label, "displayed_ms"),
        }
    return {"runs": rows, "summary": summary}


def parse_route_cold(cold):
    """speedproof: process-cold route opens (run_perf.sh cold_route): app
    killed -> launcher -> ~2.5 s on home -> ao_open <route>. frame = the
    pushed screen's first frame after the push (ao_frame - ao_open)."""
    per = {}
    for r in cold["runs"]:
        lab = r["label"]
        if not lab.startswith("route_"):
            continue
        route = lab[len("route_"):]
        o, fr = r.get("ao_open_%s_ms" % route), r.get("ao_frame_%s_ms" % route)
        per.setdefault(route, []).append({"n": r["n"], "push_at_ms": o,
                                          "frame_ms": (fr - o) if (o is not None and fr is not None) else None,
                                          "from_icon_ms": fr})
    summary = {}
    for route, rows in per.items():
        v = [x["frame_ms"] for x in rows if x["frame_ms"] is not None]
        w = [x["from_icon_ms"] for x in rows if x["from_icon_ms"] is not None]
        summary[route] = {"runs": len(rows),
                          "frame_ms_median": int(statistics.median(v)) if v else None,
                          "from_icon_ms_median": int(statistics.median(w)) if w else None}
    return {"runs": per, "summary": summary}


_ID = re.compile(r"/(?:[0-9a-f]{8,}|\d+)(?=/|$)")


def parse_server(out):
    """speedproof: CITIMING lines (backend core/ci_timing.py) -> per endpoint
    n, p50, p95, max server ms and max SQL queries per request."""
    by = {}
    for line in _read(out / "server_timing.log").splitlines():
        p = line.split()
        if len(p) != 7 or p[0] != "CITIMING":
            continue
        try:
            ms, q = float(p[5]), int(p[6])
        except ValueError:
            continue
        key = p[2] + " " + _ID.sub("/<id>", p[3].replace("/api/v1", "", 1))
        by.setdefault(key, []).append((ms, q, int(p[4])))
    rows = {}
    allms = []
    for k, v in by.items():
        ms = sorted(x[0] for x in v)
        allms += ms
        rows[k] = {"n": len(v), "p50_ms": round(statistics.median(ms), 1),
                   "p95_ms": round(ms[int(0.95 * (len(ms) - 1))], 1), "max_ms": round(ms[-1], 1),
                   "max_queries": max(x[1] for x in v),
                   "errors": sum(1 for x in v if x[2] >= 500)}
    allms.sort()
    return {"endpoints": rows, "n": len(allms),
            "p95_ms": round(allms[int(0.95 * (len(allms) - 1))], 1) if allms else None}


# ------------------------------------------------------------------ memory
def parse_meminfo(text):
    if not text.strip():
        return None
    m = {}
    t = re.search(r"TOTAL PSS:\s+(\d+)", text) or re.search(r"^\s*TOTAL\s+(\d+)", text, re.M)
    if t:
        m["pss_mb"] = round(int(t.group(1)) / 1024, 1)
    r = re.search(r"TOTAL RSS:\s+(\d+)", text)
    if r:
        m["rss_mb"] = round(int(r.group(1)) / 1024, 1)
    for k in ("Java Heap", "Native Heap", "Code", "Stack", "Graphics", "Private Other", "System"):
        x = re.search(r"^\s*%s:\s+(\d+)" % re.escape(k), text, re.M)
        if x:
            m[k.lower().replace(" ", "_") + "_mb"] = round(int(x.group(1)) / 1024, 1)
    return m or None


def parse_mem(out):
    mem = {}
    for f in sorted((out / "mem").glob("*.txt")):
        v = parse_meminfo(_read(f))
        if v:
            mem[f.stem] = v
    return mem


def parse_rss_peak(out):
    peak = 0
    for line in _read(out / "rss_samples.txt").splitlines():
        for k in ("VmHWM", "VmRSS"):
            m = re.search(k + r":\s*(\d+) kB", line)
            if m:
                peak = max(peak, int(m.group(1)))
    return round(peak / 1024, 1) if peak else None


def parse_lmk(out):
    text = _read(out / "exit_info.txt") + "\n" + _read(out / "exit_info_after_flows.txt")
    low = len(re.findall(r"LOW_MEMORY", text))
    lines = [l for _, tag, l in logcat_lines(out)
             if ("lowmemorykiller" in tag or "lmkd" in tag or "lowmemorykiller" in l)
             and "com.assisto.assisto" in l]
    deaths = [l for l in _read(out / "deaths.txt").splitlines() if l.strip()]
    return {"exit_info_low_memory": low, "lmkd_kills": len(lines), "lmkd_lines": lines[:5],
            "app_deaths_during_flows": deaths}


def parse_battery(out):
    text = _read(out / "batterystats.txt")
    if not text.strip():
        return None
    cpu = re.search(r"Cpu:\s*([0-9hms ]+?)\s*usr\s*\+\s*([0-9hms ]+?)\s*krn", text)

    def ms(s):
        t = 0
        for v, u in re.findall(r"(\d+)(ms|s|m|h)", s or ""):
            t += int(v) * {"ms": 1, "s": 1000, "m": 60000, "h": 3600000}[u]
        return t
    wake = re.findall(r"Wake lock\s+(\S+).*?:\s*([0-9hms ]+)\s*(?:partial|realtime)", text)
    alarms = re.findall(r"Wakeup alarm\s+.*?:\s*(\d+)\s+times", text)
    return {
        "cpu_ms": (ms(cpu.group(1)) + ms(cpu.group(2))) if cpu else None,
        "wakelocks": len(wake),
        "wakeup_alarms": sum(int(a) for a in alarms),
        "lines": [l.strip() for l in text.splitlines()
                  if re.search(r"Cpu:|Wake lock|Wakeup alarm|Foreground|Job |Mobile network|Wi-Fi network", l)][:25],
    }


# ------------------------------------------------------------------ flows
def parse_flows(out):
    p = out / "device" / "perf.json"
    flows = {}
    try:
        for f in json.loads(_read(p) or "{}").get("flows", []):
            flows[f["id"]] = f
    except ValueError:
        pass
    parts = {}
    for _, tag, msg in logcat_lines(out):
        m = re.match(r"PERF_RESULT (\w+) (\d+)/(\d+) (.*)$", msg)
        if m:
            parts.setdefault(m.group(1), {})[int(m.group(2))] = (int(m.group(3)), m.group(4))
    for fid, ch in parts.items():
        n = next(iter(ch.values()))[0]
        if fid in flows or len(ch) != n:
            continue
        try:
            flows[fid] = json.loads("".join(ch[i][1] for i in range(1, n + 1)))
        except ValueError:
            pass
    merge_repeats(flows, out)
    return [flows[k] for k in sorted(flows)]


def _median_open(samples):
    """Median ready ms of one screen over the passes; a timed-out sample
    (None) counts as the slowest, so the median is None (= timed out) when
    at least half of the passes timed out."""
    xs = sorted(samples, key=lambda v: float("inf") if v is None else v)
    n = len(xs)
    if n % 2:
        return xs[n // 2]
    a, b = xs[n // 2 - 1], xs[n // 2]
    return None if (a is None or b is None) else int(round((a + b) / 2.0))


def merge_repeats(flows, out):
    """speedproof: run_perf.sh PERF_REPEATS — the same flows again in later
    passes (device/perf_pass<N>.json). Each timed screen keeps every pass's
    value in `samples` and reports their median as `ready_ms`."""
    passes = []
    for p in sorted((out / "device").glob("perf_pass*.json")):
        try:
            passes.append({f["id"]: f for f in json.loads(_read(p) or "{}").get("flows", [])})
        except ValueError:
            continue
    if not passes:
        return
    for fid, f in flows.items():
        opens = f.get("opens") or {}
        for label, o in opens.items():
            if not isinstance(o, dict):
                continue
            samples = [None if o.get("timed_out") else o.get("ready_ms")]
            for ps in passes:
                po = ((ps.get(fid) or {}).get("opens") or {}).get(label)
                if isinstance(po, dict):
                    samples.append(None if po.get("timed_out") else po.get("ready_ms"))
            if len(samples) < 2:
                continue
            m = _median_open(samples)
            o["samples"] = samples
            o["first_pass_ready_ms"] = o.get("ready_ms")
            o["ready_ms"] = m
            o["timed_out"] = m is None


def parse_reality_errors(out):
    """flow id -> (status, error) from the harness' REALITY_RESULT chunks."""
    parts = {}
    for _, tag, msg in logcat_lines(out):
        m = re.match(r"REALITY_RESULT (\w+) (\d+)/(\d+) (.*)$", msg)
        if m:
            parts.setdefault(m.group(1), {})[int(m.group(2))] = (int(m.group(3)), m.group(4))
    res = {}
    for fid, ch in parts.items():
        n = next(iter(ch.values()))[0]
        if len(ch) != n:
            continue
        try:
            j = json.loads("".join(ch[i][1] for i in range(1, n + 1)))
        except ValueError:
            continue
        failed = [s for s in j.get("steps", []) if not s.get("ok")]
        res[fid] = {"status": j.get("status"), "error": (j.get("error") or "")[:300],
                    "failed_step": failed[0]["name"] if failed else "",
                    "note": (j.get("note") or "")[:300]}
    return res


def software_raster(device):
    """perfmem (22 Dec): True when the device draws frames in SOFTWARE — the
    GitHub emulator (-gpu swiftshader_indirect: SwiftShader GL on the runner's
    CPU, Skia). Raster time there is the host CPU pretending to be a GPU, not
    a phone GPU: 0/18 flows met the 16 ms raster p90 on the nightly, every one
    with UI-thread p90 ~2-20 ms. The bar is NOT changed; the raster number is
    still measured and shown, but marked "emulator software rendering - not a
    real-phone number", and the CI verdict grades the UI thread (our Dart
    code: build + layout) against the same 16 ms / 5 % bar."""
    d = device or {}
    return ("SDK built for" in (d.get("ro.product.model") or "")
            or (d.get("ro.hardware.egl") or "") in ("emulation", "swiftshader")
            or "swiftshader" in (d.get("debug.hwui.renderer") or "").lower())


RASTER_NOTE = "emulator software rendering - not a real-phone number"


def verdict_flow(f, mem, sw_raster=False):
    opens = f.get("opens") or {}
    worst_open = max([o.get("ready_ms") or 10 ** 6 if o.get("timed_out") else (o.get("ready_ms") or 0)
                      for o in opens.values()] or [0])
    jank = list((f.get("jank") or {}).values()) + [o.get("frames") or {} for o in opens.values()]
    jank = [j for j in jank if j and j.get("frames")]
    scroll = [j for j in (f.get("jank") or {}).values() if j and j.get("frames")]
    src = scroll or jank
    p90 = max([j["frame_ms_p90"] for j in src] or [0])
    ui90 = max([j["build_ms_p90"] for j in src] or [0])
    jp = max([j["janky_pct"] for j in src] or [0])
    jui = max([j["janky_ui_pct"] for j in src] or [0])
    pss = [v.get("pss_mb") for k, v in mem.items() if k.startswith(f["id"] + "__") and v.get("pss_mb")]
    peak_pss = max(pss) if pss else None
    base = (mem.get(f["id"] + "__before") or {}).get("pss_mb")
    own = [v.get("pss_mb") for k, v in mem.items()
           if k.startswith(f["id"] + "__") and k != f["id"] + "__before" and v.get("pss_mb")]
    delta = round(max(own) - base, 1) if (base and own) else None
    ok_open = worst_open <= TARGET["open_ms"]
    ok_jank = p90 <= TARGET["frame_p90_ms"] and jp < TARGET["janky_pct"]
    ok_jank_ui = ui90 <= TARGET["frame_p90_ms"] and jui < TARGET["janky_pct"]
    if delta is not None:
        ok_mem = delta <= TARGET["delta_pss_mb"]
    else:
        ok_mem = peak_pss is not None and peak_pss <= TARGET["pss_mb"]
    # software raster (CI emulator): the frame check that decides `pass` is
    # the UI thread; the raster+UI one stays in ok_jank / pass_incl_raster
    ok_frames = ok_jank_ui if sw_raster else ok_jank
    return {"worst_open_ms": worst_open if worst_open < 10 ** 6 else None,
            "open_timed_out": any(o.get("timed_out") for o in opens.values()),
            "frame_p90_ms": p90, "janky_pct": jp, "ui_p90_ms": ui90, "janky_ui_pct": jui,
            "peak_pss_mb": peak_pss, "baseline_pss_mb": base, "delta_pss_mb": delta,
            "ok_open": ok_open, "ok_jank": ok_jank,
            "ok_jank_ui": ok_jank_ui, "ok_mem": ok_mem, "ran_ok": bool(f.get("ok")),
            "mem_measured": peak_pss is not None,
            "raster_graded": not sw_raster,
            "raster_note": RASTER_NOTE if sw_raster else "",
            "frames_graded_on": "ui_thread" if sw_raster else "ui_and_raster",
            "pass_incl_raster": ok_open and ok_jank and ok_mem and bool(f.get("ok")),
            "pass": ok_open and ok_frames and ok_mem and bool(f.get("ok"))}


def main():
    out = Path(sys.argv[1])
    profile = "2gb"
    run_id = ""
    if "--profile" in sys.argv:
        profile = sys.argv[sys.argv.index("--profile") + 1]
    if "--run-id" in sys.argv:
        run_id = sys.argv[sys.argv.index("--run-id") + 1]
    mem = parse_mem(out)
    flows = parse_flows(out)
    device = parse_device(out)
    sw = software_raster(device)
    for f in flows:
        f["verdict"] = verdict_flow(f, mem, sw_raster=sw)
    cold = parse_cold(out)
    lmk = parse_lmk(out)
    try:
        apk = json.loads(_read(out / "apk_sizes.json") or "{}")
    except ValueError:
        apk = {}
    home = cold["summary"]["home"]
    cold_home = home.get("screen_ms_median") or home.get("am_total_ms_median")
    res = {
        "profile": profile, "run_id": run_id, "device": device,
        "software_raster": sw, "raster_note": RASTER_NOTE if sw else "",
        "targets": TARGET, "cold_bar_ms": COLD_BAR.get(profile),
        "cold": cold, "cold_home_ms": cold_home,
        "cold_ok": cold_home is not None and cold_home <= TARGET["cold_home_ms"],
        "cold_bar_ok": cold_home is not None and COLD_BAR.get(profile) and cold_home < COLD_BAR[profile],
        "flows": flows, "mem": mem, "rss_peak_mb": parse_rss_peak(out), "lmk": lmk,
        "lmk_ok": not lmk["lmkd_kills"] and not lmk["exit_info_low_memory"],
        "battery_bg": parse_battery(out), "apk": apk,
        "reality": parse_reality_errors(out),
        "route_cold": parse_route_cold(cold),
        "server": parse_server(out),
    }
    (out / "perf2gb.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
    md = render_md(res)
    (out / "perf2gb.md").write_text(md)
    print(md)


def _fmt(v, unit=""):
    return "—" if v is None else f"{v}{unit}"


def render_md(r):
    d = r["device"]
    L = [f"# perf2gb — profile `{r['profile']}` (run {r['run_id'] or '?'})", "",
         f"Device: API {d.get('ro.build.version.sdk')}, {d.get('mem_total_mb')} MB RAM visible, "
         f"{d.get('nproc')} cores, {d.get('wm_size')} @ {d.get('wm_density')}, "
         f"heapgrowthlimit={d.get('dalvik.vm.heapgrowthlimit')}, low_ram={d.get('ro.config.low_ram') or 'false'}, "
         f"animations={d.get('window_animation_scale')}", ""]
    c = r["cold"]["summary"]
    L += ["## Cold start (profile APK, median)", "",
          "| start | runs | am TotalTime | first Flutter frame | screen shown | target |",
          "|---|---|---|---|---|---|",
          f"| fresh install → language picker | {c['fresh']['runs']} | {_fmt(c['fresh']['am_total_ms_median'], ' ms')} | "
          f"{_fmt(c['fresh']['first_frame_ms_median'], ' ms')} | {_fmt(c['fresh']['screen_ms_median'], ' ms')} | — |",
          f"| signed in → home | {c['home']['runs']} | {_fmt(c['home']['am_total_ms_median'], ' ms')} | "
          f"{_fmt(c['home']['first_frame_ms_median'], ' ms')} | {_fmt(c['home']['screen_ms_median'], ' ms')} | "
          f"≤ {TARGET['cold_home_ms']} ms {'PASS' if r['cold_ok'] else 'FAIL'} |", ""]
    sw = r.get("software_raster")
    L += ["## Flows", ""]
    if sw:
        L += ["**Raster (frame p90 / janky %%) = %s.** This emulator draws in software "
              "(SwiftShader on the runner CPU, Skia); a phone draws on its GPU (Impeller). "
              "The bar (p90 <= 16 ms, < 5 %% janky) is unchanged and still shown, but the "
              "verdict grades the **UI thread** (our Dart build/layout) against it. "
              "Peak PSS = dumpsys meminfo at the flow's PERF_MEM sample(s)." % RASTER_NOTE, ""]
    rh = "scroll frame p90 (raster%s)" % (", emulator SW - not graded" if sw else "")
    uh = "UI p90 / janky %" + (" (graded)" if sw else "")
    L += [f"| flow | ran | worst open (ready) | {rh} | janky % | {uh} | peak PSS | verdict |",
          "|---|---|---|---|---|---|---|---|"]
    for f in r["flows"]:
        v = f["verdict"]
        L.append(f"| {f['id']} {f.get('feature', '')} | {'yes' if v['ran_ok'] else 'PARTIAL'} | "
                 f"{_fmt(v['worst_open_ms'], ' ms')}{' (timeout)' if v['open_timed_out'] else ''} | "
                 f"{v['frame_p90_ms']} ms{' (SW)' if sw else ''} | {v['janky_pct']} | "
                 f"{v['ui_p90_ms']} ms / {v['janky_ui_pct']} | "
                 f"{_fmt(v['peak_pss_mb'], ' MB') if v['peak_pss_mb'] is not None else 'not sampled'} | "
                 f"{'PASS' if v['pass'] else 'FAIL'} |")
    L += ["", "### Flow status (harness)", "", "| flow | status | error / note |", "|---|---|---|"]
    for fid, e in sorted((r.get("reality") or {}).items()):
        L.append(f"| {fid} | {e['status']} | {(e['error'] or e['note'] or e['failed_step']).replace('|', '/')[:220]} |")
    for f in r["flows"]:
        if f.get("notes"):
            L.append(f"| {f['id']} notes | | {'; '.join(f['notes']).replace('|', '/')[:220]} |")
    L += ["", "### Every screen open (ready = median of the passes when repeated)", "",
          "| flow | screen | first frame | ready | every pass |", "|---|---|---|---|---|"]
    for f in r["flows"]:
        for k, o in (f.get("opens") or {}).items():
            ps = " / ".join("timeout" if x is None else str(x) for x in o.get("samples") or [])
            L.append(f"| {f['id']} | {k} | {_fmt(o.get('first_frame_ms'), ' ms')} | "
                     f"{_fmt(o.get('ready_ms'), ' ms')}{' TIMEOUT' if o.get('timed_out') else ''} | {ps} |")
    rc = (r.get("route_cold") or {}).get("summary") or {}
    if rc:
        L += ["", "### Process-cold route opens (app killed -> home -> screen, median)", "",
              "| route | runs | push -> first frame | icon -> screen frame |", "|---|---|---|---|"]
        for k, v in sorted(rc.items()):
            L.append(f"| {k} | {v['runs']} | {_fmt(v['frame_ms_median'], ' ms')} | "
                     f"{_fmt(v['from_icon_ms_median'], ' ms')} |")
    sv = r.get("server") or {}
    if sv.get("endpoints"):
        L += ["", f"### Server (CI Django, {sv['n']} API calls, all p95 {_fmt(sv['p95_ms'], ' ms')})", "",
              "| endpoint | n | p50 | p95 | max | max SQL | 5xx |", "|---|---|---|---|---|---|---|"]
        top = sorted(sv["endpoints"].items(), key=lambda kv: -kv[1]["p95_ms"])[:60]
        for k, e in top:
            L.append(f"| {k} | {e['n']} | {e['p50_ms']} | {e['p95_ms']} | {e['max_ms']} | "
                     f"{e['max_queries']} | {e['errors']} |")
    L += ["", "## Memory snapshots (dumpsys meminfo)", "",
          "| when | PSS | RSS | Java heap | Native heap | Graphics |", "|---|---|---|---|---|---|"]
    for k, m in r["mem"].items():
        L.append(f"| {k} | {_fmt(m.get('pss_mb'), ' MB')} | {_fmt(m.get('rss_mb'), ' MB')} | "
                 f"{_fmt(m.get('java_heap_mb'), ' MB')} | {_fmt(m.get('native_heap_mb'), ' MB')} | "
                 f"{_fmt(m.get('graphics_mb'), ' MB')} |")
    lmk = r["lmk"]
    L += ["", f"Peak RSS (3 s sampler): {_fmt(r['rss_peak_mb'], ' MB')}. "
          f"Low-memory kills: lmkd {lmk['lmkd_kills']}, exit-info LOW_MEMORY {lmk['exit_info_low_memory']}, "
          f"app deaths during flows {len(lmk['app_deaths_during_flows'])}.", ""]
    b = r.get("battery_bg")
    if b:
        L += [f"Background 5 min (screen off, unplugged): CPU {_fmt(b['cpu_ms'], ' ms')}, "
              f"wakelocks {b['wakelocks']}, wakeup alarms {b['wakeup_alarms']}.", ""]
    if r.get("apk"):
        L += ["APK sizes: " + ", ".join(f"{k} {v}" for k, v in r["apk"].items()), ""]
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    main()
