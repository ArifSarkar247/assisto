#!/usr/bin/env python3
"""tl2: the PINNED Test Lab device sets of testlab.yml (beside smoke / full).

  eea-consent        1 physical (Xiaomi 14 houji): Robo script
                     tools/testlab/robo_eea_consent.json taps "Do not consent"
                     on Google's UMP form; the logcat check then requires every
                     ad request line "ASSISTO_AD_REQ npa=1" (non-personalised).
  notif-closed-real  2 physical (OPPO OP4F39L1 ColorOS, Xiaomi houji HyperOS):
                     the self-instrumenting UiAutomator probe
                     (tools/testlab/notif_closed) — reminder + server push with
                     the app closed (Home + kill), shade checked; force-stop
                     recorded as INFO. One matrix per phone (both sign in as
                     test account A).

Subcommands (pure stdlib; unit-tested in test_testlab.py):
  devices --set S --catalog catalog.json   pinned devices from the LIVE catalog
                                           (stdout), report on stderr
  plan    --set S --phys phys.txt --quota-ok true|false --why TEXT [--dry]
                                           markdown plan + quota decision
  eea     --results DIR [--verdict]        logcat check (npa=1 after decline)
  notif   --results DIR [--verdict]        closed-app probe results per phone
  envflag                                  the probe's instrumentation args
                                           (from A_PHONE / A_PASS env)
"""
import argparse
import json
import os
import re
import sys

SETS = {
    "eea-consent": {
        "pin": ["houji"],
        "kind": "robo",
        "script": "tools/testlab/robo_eea_consent.json",
        "timeout": "300s",
        "what": ("Robo: login as test account A -> Google's UMP consent form -> tap "
                 "'Do not consent' -> home (Free: the hero native ad asks for an ad); "
                 "logcat: every ASSISTO_AD_REQ line must be npa=1 (non-personalised)."),
    },
    "notif-closed-real": {
        "pin": ["OP4F39L1", "houji"],
        "kind": "instrumentation",
        "timeout": "15m",
        "what": ("UiAutomator probe (self-instrumenting, survives force-stop): login as A; "
                 "R1 reminder created with the app open, then Home + am kill; R2 created "
                 "after the app was closed (only the LIVE server's FCM push can show it); "
                 "both titles must be posted + seen in the notification shade. R3 after "
                 "am force-stop = INFO only (Android blocks a force-stopped app)."),
    },
}
# Used ONLY when the live catalog query fails (refresh from a dry-run printout).
STATIC_VERSION = {"houji": 35, "OP4F39L1": 33}


def device(mid, api):
    return "model=%s,version=%d,locale=en,orientation=portrait" % (mid, api)


def pin_devices(catalog, models, lo=26, hi=36):
    """Each pinned model at its NEWEST supported API level in [lo, hi].
    A model missing from the catalog (or deprecated / not physical) is
    reported and skipped — never replaced by a guess."""
    by_id = {m.get("id"): m for m in catalog or []}
    out, report = [], []
    for mid in models:
        m = by_id.get(mid)
        if not catalog:
            out.append(device(mid, STATIC_VERSION[mid]))
            report.append("pin %s API %d (STATIC fallback: catalog unavailable)" % (mid, STATIC_VERSION[mid]))
            continue
        if m is None:
            report.append("pin %s: NOT in the live Test Lab catalog - skipped" % mid)
            continue
        if m.get("form") != "PHYSICAL":
            report.append("pin %s: not a physical device (%s) - skipped" % (mid, m.get("form")))
            continue
        if any(str(t).startswith("deprecated") for t in (m.get("tags") or [])):
            report.append("pin %s: deprecated in the catalog - skipped" % mid)
            continue
        vs = []
        for v in m.get("supportedVersionIds") or []:
            try:
                n = int(v)
            except (TypeError, ValueError):
                continue
            if lo <= n <= hi:
                vs.append(n)
        if not vs:
            report.append("pin %s: no API level in %d..%d - skipped" % (mid, lo, hi))
            continue
        out.append(device(mid, max(vs)))
        report.append("pin %s %s %s API %d" % (mid, m.get("brand", ""), m.get("name", ""), max(vs)))
    return out, report


def plan_md(dset, devices, quota_ok, why, dry):
    s = SETS[dset]
    head = ("### Firebase Test Lab — DRY RUN (plan only, no matrix started, no quota used)" if dry
            else "### Firebase Test Lab — plan")
    md = [head, "",
          "device_set **%s** (%s, %s per device)" % (dset, s["kind"], s["timeout"]),
          "", s["what"], "",
          "Devices (%d physical, 0 virtual; one matrix per phone):" % len(devices)]
    md += ["- `%s`" % d for d in devices] or ["- (none: every pinned model is missing - nothing would run)"]
    md += ["", "Quota cost: **%dP+0V** of the Spark %s" % (len(devices), "daily cap (5 physical / rolling 24 h)"),
           "Quota decision: **%s** — %s" % ("OK" if quota_ok else "STOP", why)]
    if dry:
        md += ["", "Run it for real (spends %d physical test%s):" % (len(devices), "" if len(devices) == 1 else "s"),
               "`gh workflow run testlab.yml -R ArifSarkar247/assisto -f device_set=%s -f apk_source=<android.yml run id> -f robo_timeout=%s`"
               % (dset, s["timeout"])]
    return "\n".join(md) + "\n"


# --------------------------------------------------------------- logcat checks
AD_REQ = re.compile(r"ASSISTO_AD_REQ npa=([01])(?: consent=(\w+))?")
UMP = re.compile(r"ASSISTO_UMP status=(\w+) debugEea=(\w+)")
UMP_HASH = re.compile(r'addTestDeviceHashedId\("([0-9A-Fa-f]{16,64})"\)')
DECLINE_STATES = ("obtained",)


def eea_verdict(logcat):
    """-> (verdict, facts). PASS: Google's form was answered (UMP obtained),
    at least one ad request and EVERY one npa=1. FAIL: any npa=0 after the
    form. NO_AD_REQUEST: form answered but no request seen (inconclusive)."""
    reqs = [(m.group(1), m.group(2) or "") for m in AD_REQ.finditer(logcat or "")]
    umps = [(m.group(1), m.group(2)) for m in UMP.finditer(logcat or "")]
    hashes = sorted(set(m.group(1).upper() for m in UMP_HASH.finditer(logcat or "")))
    facts = {"ad_requests": len(reqs), "npa1": sum(1 for r in reqs if r[0] == "1"),
             "npa0": sum(1 for r in reqs if r[0] == "0"),
             "ump": umps[-1][0] if umps else "", "debug_eea": umps[-1][1] if umps else "",
             "ump_test_hash": hashes}
    if facts["npa0"]:
        return "FAIL", facts
    if not umps or facts["ump"] not in DECLINE_STATES:
        return "NO_CONSENT_FORM", facts
    if not reqs:
        return "NO_AD_REQUEST", facts
    return "PASS", facts


NOTIF = re.compile(r"TL_NOTIF\s*:\s*(\{.*\})\s*$", re.M)


def notif_verdict(logcat):
    """-> (verdict, checks). PASS only when R1_home and R2_push were posted /
    seen; R3 (force-stop) never counts."""
    checks, other = {}, []
    for m in NOTIF.finditer(logcat or ""):
        try:
            o = json.loads(m.group(1))
        except ValueError:
            continue
        if o.get("kind") == "check":
            checks[o.get("case")] = o
        else:
            other.append(o)
    need = ("R1_home", "R2_push")
    if not checks and not other:
        return "NO_RESULTS", checks
    ok = all(checks.get(k, {}).get("ok") for k in need)
    return ("PASS" if ok else "FAIL"), checks


def _logcats(results):
    """{axis: logcat text} from res_<label>/<axis>/logcat."""
    out = {}
    if not results or not os.path.isdir(results):
        return out
    for axis in sorted(os.listdir(results)):
        p = os.path.join(results, axis, "logcat")
        if os.path.isfile(p):
            out[axis] = open(p, errors="replace").read()
    return out


def eea_md(results):
    rows, bad = [], []
    for axis, txt in _logcats(results).items():
        v, f = eea_verdict(txt)
        rows.append("| %s | %s | %d | %d | %d | %s | %s |" % (
            axis, f["ump"] or "-", f["ad_requests"], f["npa1"], f["npa0"],
            ", ".join(f["ump_test_hash"]) or "-", "**%s**" % v))
        if v != "PASS":
            bad.append("%s: %s" % (axis, v))
    md = ["### EEA consent check (Do not consent -> npa=1)", "",
          "| phone | UMP status | ad requests | npa=1 | npa=0 | UMP test-device hash (for the allow-list) | verdict |",
          "|---|---|---|---|---|---|---|"] + (rows or ["| (no logcat came back) | | | | | | **NO_RESULTS** |"])
    if not rows:
        bad.append("no logcat")
    return "\n".join(md) + "\n", bad


def notif_md(results):
    rows, bad = [], []
    for axis, txt in _logcats(results).items():
        v, checks = notif_verdict(txt)
        cell = []
        for k in ("R1_home", "R2_push", "R3_force_stop"):
            c = checks.get(k)
            cell.append("-" if c is None else "%s (posted %s, shade %s)" % (
                "yes" if c.get("ok") else "NO", "yes" if c.get("posted") else "no",
                "yes" if c.get("shade") else "no"))
        rows.append("| %s | %s | %s | %s | **%s** |" % (axis, cell[0], cell[1], cell[2] + " _(info)_", v))
        if v != "PASS":
            bad.append("%s: %s" % (axis, v))
    md = ["### Closed-app notifications on real phones", "",
          "| phone | R1 reminder, Home + kill | R2 server push, app closed | R3 after force-stop | verdict |",
          "|---|---|---|---|---|"] + (rows or ["| (no logcat came back) | | | | **NO_RESULTS** |"])
    if not rows:
        bad.append("no logcat")
    return "\n".join(md) + "\n", bad


def env_flag(vals):
    """gcloud --environment-variables value for the probe's instrumentation
    args, with a delimiter none of the values contains (gcloud ^DELIM^
    syntax: a password may contain commas). '' when impossible."""
    for d in ("|", "~", "`", "%", "#", "!", ";"):
        if not any(d in v or "^" in v for v in vals.values()):
            return "^%s^" % d + d.join("%s=%s" % kv for kv in vals.items())
    return ""


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("devices")
    d.add_argument("--set", required=True, choices=sorted(SETS))
    d.add_argument("--catalog", required=True)
    p = sub.add_parser("plan")
    p.add_argument("--set", required=True, choices=sorted(SETS))
    p.add_argument("--phys", required=True)
    p.add_argument("--quota-ok", default="false")
    p.add_argument("--why", default="")
    p.add_argument("--dry", action="store_true")
    sub.add_parser("envflag")   # reads A_PHONE / A_PASS / GITHUB_RUN_ID(_ATTEMPT)
    for name in ("eea", "notif"):
        c = sub.add_parser(name)
        c.add_argument("--results", required=True)
        c.add_argument("--verdict", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "devices":
        try:
            cat = json.load(open(a.catalog))
        except (OSError, ValueError):
            cat = []
        devs, rep = pin_devices(cat, SETS[a.set]["pin"])
        print("\n".join(rep), file=sys.stderr)
        if devs:
            print("\n".join(devs))
        return 0
    if a.cmd == "envflag":
        print(env_flag({
            "tl_phone": os.environ.get("A_PHONE", ""),
            "tl_password": os.environ.get("A_PASS", ""),
            "tl_run": "%s-%s" % (os.environ.get("GITHUB_RUN_ID", "0"),
                                 os.environ.get("GITHUB_RUN_ATTEMPT", "0"))}))
        return 0
    if a.cmd == "plan":
        devs = [l.strip() for l in open(a.phys).read().splitlines() if l.strip()] if os.path.exists(a.phys) else []
        sys.stdout.write(plan_md(a.set, devs, a.quota_ok == "true", a.why, a.dry))
        return 0
    md, bad = (eea_md if a.cmd == "eea" else notif_md)(a.results)
    sys.stdout.write(md)
    for b in bad:
        print("::error::" + b if a.verdict else "note: " + b, file=sys.stderr)
    return 1 if (a.verdict and bad) else 0


if __name__ == "__main__":
    sys.exit(main())
