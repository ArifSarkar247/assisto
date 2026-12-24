#!/usr/bin/env python3
"""tl-gaps G1: which proof flows the e2e.yml Test Lab leg runs on real phones.

Before this, the leg always built REALITY_ONLY=e2e and ignored the `group`
input, so only the 12 "e2e" board rows could get Test Lab proof.

  * workflow_dispatch: the e2e.yml `group` input (one group, e.g.
    start+bizasst) is honoured; the input `testlab_groups` (same syntax as
    TESTLAB_BUNDLE below) overrides it for the Test Lab leg only, so a
    bundle can be tried by hand before it goes nightly.
  * schedule (nightly): the repo variable TESTLAB_BUNDLE decides:
      empty      -> "e2e" (unchanged default)
      rotate     -> one bundle of ROTATION per night (UTC day-of-year mod len)
      otherwise  -> a literal list of e2e.yml group names, e.g.
                    "start+payproof start+bizasst" (space or comma separated)
  * groups that need the emulator host (two emulators, modem SMS, network
    shaping on the runner, fake GPS, adb root, Redis + fake clock) are
    refused -> the leg is NOT RUN with the reason, never red.

Seeds (E2E_EXTRA_SEED) are read from the emulator job's own expression in
e2e.yml, so the two jobs can never drift. Several seeds are passed comma
separated (tools/e2e/backend_up.sh runs each in turn).

Output: KEY=VALUE lines. With --github-output/--github-env the gate values go
to $GITHUB_OUTPUT and the backend env to $GITHUB_ENV. Pure stdlib.
"""
import argparse
import os
import re
import sys

# group token -> why Test Lab cannot run it (plan §5 "no Test Lab route")
DENY = {
    "gcall3": "needs TWO emulators + an in-process peer (calls2emu rig)",
    "lk2emu": "needs TWO emulators (linkchan2emu rig)",
    "callmoney": "needs modem SMS + the google_apis notification listener on the emulator",
    "homenet": "needs network shaping on the runner (tc/iptables on the host loopback)",
    "trainproof": "needs the Redis service + fake clock + screen-off alarm via adb",
    "atnine": "needs adb root + an emulated camera (google_apis image)",
    "atbattery": "needs adb root and ~60 min of screen-off time on the emulator",
    "atproof": "needs host adb control of the emulator",
    "sjproof": "needs fake GPS (adb emu geo fix)",
}

# Nightly rotation (TESTLAB_BUNDLE=rotate), UTC day-of-year mod len. One
# bundle = 3 physical tests on Spark, leaving 2 for a release smoke. Only
# groups whose flows need NO host command are here: the other proof groups
# print REALITY_NET / REALITY_NETSPEED / REALITY_SHADE for the emulator host
# (airplane mode, slow network, notification shade), which no Test Lab phone
# answers -> those offline steps would fail (TESTLAB_RUN_PLAN.md gap G10).
# Each group must first pass one Test Lab run by hand (plan §3).
ROTATION = [
    ["e2e"],
    ["start+payproof", "start+bizasst", "start+wakeads", "start+itag", "start+kidaudio"],
]
# Proof groups that run on a phone but wait for a host command (G10); by hand
# they run (and their offline steps fail honestly); not rotated until G10.
NEEDS_G10 = ["start+crmsec", "start+privrows", "start+agentvoice", "start+photofood",
             "start+mktmarket", "start+jobtravel", "start+cvmock", "start+quranproof",
             "start+learncert", "start+ridefood", "start+relrows", "start+adminfeed",
             "start+bloodguide", "start+wedfarm", "start+row60", "start+safeplans",
             "start+chanlink"]

# Backend env the emulator job sets per group (mirrored; test_testlab.py
# checks e2e.yml still has each of these expressions).
FLAGS = [
    ("recovery", ("E2E_FAKE_EMAIL",)),
    ("adminfeed", ("E2E_WORLD_SIM", "E2E_OWNER_HTTP")),
    ("photofood", ("PHOTO_WORKER", "E2E_PHOTO_MODELS")),
]


def group_options(e2e_text):
    blk = re.search(r"(?m)^ {6}group:\s*$", e2e_text)
    m = blk and re.compile(r"(?m)^\s+options: \[([^\]]*)\]").search(e2e_text, blk.end())
    if not m:
        raise SystemExit("e2e.yml: group options not found")
    return [o.strip() for o in m.group(1).split(",") if o.strip()]


def seed_rules(e2e_text):
    """[(names, seed)] in the order of the emulator job's E2E_EXTRA_SEED chain."""
    m = re.search(r"(?m)^\s+E2E_EXTRA_SEED: \$\{\{(.*)\}\}\s*$", e2e_text)
    if not m:
        raise SystemExit("e2e.yml: E2E_EXTRA_SEED expression not found")
    expr = m.group(1)
    rules = []
    rx = re.compile(r"\(?((?:contains\(matrix\.group, '[a-z0-9]+'\)(?: \|\| )?)+)\)? && '(seed_[a-z0-9_]+)'")
    for cond, seed in rx.findall(expr):
        rules.append((re.findall(r"'([a-z0-9]+)'", cond), seed))
    if not rules:
        raise SystemExit("e2e.yml: no seed rules parsed")
    return rules


def seed_for(group, rules):
    for names, seed in rules:   # GitHub contains() = substring; first match wins
        if any(n in group for n in names):
            return seed
    return ""


def resolve(event, group, bundle, doy, e2e_text):
    """-> dict(ok, reason, groups, only, seeds, flags) ; raises SystemExit on bad config."""
    spec = (bundle or "").strip()
    if event == "schedule":
        spec = spec or "e2e"
    elif not spec:        # by hand: the e2e.yml `group` input, unless testlab_groups is given
        spec = (group or "e2e").strip()
    groups = ROTATION[doy % len(ROTATION)] if spec == "rotate" else \
        [g for g in re.split(r"[\s,]+", spec) if g]
    opts = group_options(e2e_text)
    bad = [g for g in groups if g not in opts]
    if bad:
        raise SystemExit("unknown e2e.yml group(s) %s (TESTLAB_BUNDLE / group input)" % bad)
    denied = ["%s: %s" % (g, why) for g in groups for tok, why in DENY.items()
              if tok in g.split("+")]
    tokens = []
    for g in groups:
        for t in g.split("+"):
            if t not in tokens:
                tokens.append(t)
    rules = seed_rules(e2e_text)
    seeds = []
    for g in groups:
        s = seed_for(g, rules)
        if s and s not in seeds:
            seeds.append(s)
    flags = sorted({f for g in groups for tok, fs in FLAGS if tok in g for f in fs})
    return {
        "ok": not denied,
        "reason": "; ".join(denied),
        "groups": groups,
        "only": ",".join(tokens),
        "seeds": ",".join(seeds),
        "flags": flags,
    }


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--event", required=True)
    ap.add_argument("--group", default="e2e")
    ap.add_argument("--bundle", default="")
    ap.add_argument("--doy", type=int, default=0, help="UTC day of year (rotation)")
    ap.add_argument("--e2e-yml", default=".github/workflows/e2e.yml")
    ap.add_argument("--github-output", default="")
    ap.add_argument("--github-env", default="")
    a = ap.parse_args(argv)
    r = resolve(a.event, a.group, a.bundle, a.doy, open(a.e2e_yml).read())
    out = {"ok": "true" if r["ok"] else "false", "reason": r["reason"],
           "groups": " ".join(r["groups"]), "only": r["only"]}
    env = {"TL_ONLY": r["only"], "TL_GROUPS": " ".join(r["groups"]),
           "E2E_EXTRA_SEED": r["seeds"]}
    for f in r["flags"]:
        env[f] = "1"
    for k, v in list(out.items()) + list(env.items()):
        print("%s=%s" % (k, v))
    if a.github_output:
        with open(a.github_output, "a") as fh:
            fh.writelines("%s=%s\n" % kv for kv in out.items())
    if a.github_env:
        with open(a.github_env, "a") as fh:
            fh.writelines("%s=%s\n" % kv for kv in env.items())


if __name__ == "__main__":
    sys.exit(main())
