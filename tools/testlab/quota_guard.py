#!/usr/bin/env python3
"""tl-gaps G2: daily Firebase Test Lab quota guard (Spark = free daily caps).

Spark allows about 5 PHYSICAL and 10 VIRTUAL tests per day (one test = one
device in one matrix). Two workflows spend it: testlab.yml (Robo) and the
e2e.yml job "testlab" (instrumentation; nightly + by hand). Without a guard a
manual "full" run (4P) plus the nightly leg (3P) = 7P > 5 and one fails on
quota.

How it counts: every step that spends Test Lab quota carries a marker in its
NAME, "[quota <n>P+<m>V]" (step names may use step outputs, so <n>/<m> are the
exact device counts). This script lists both workflows' runs through the
GitHub API (GITHUB_TOKEN, actions: read) and sums the markers of every such
step that STARTED in the last --window-hours (rolling 24 h: also <= the cap in
any calendar day, whatever Google's reset hour is). Skipped steps are not
counted; failed or cancelled ones are (they may have spent). The two spending
jobs share the concurrency group "testlab-quota", so no other run can be
between its guard and its spend while this one decides.

Decision: ok when used + wanted <= cap for both forms. plan=blaze only
reports (paid per minute, no daily cap). An API error = NOT ok (fail closed:
never risk the quota on a guess) - the caller skips with the reason, never red.

Caps: --cap-physical / --cap-virtual (workflows pass the repo variables
TESTLAB_PHYSICAL_PER_DAY / TESTLAB_VIRTUAL_PER_DAY, default 5 / 10).
Pure stdlib; the counting is unit-tested in test_testlab.py.
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
import urllib.request

MARK = re.compile(r"\[quota (\d+)P\+(\d+)V\]")
# Spending steps from before the marker existed (main until this is merged):
# counted at their worst case so a branch run never under-counts main's nightly.
LEGACY = {
    "Run the 8 proof flows on the phones (instrumentation)": (3, 0),
    "Run Robo on the matrix": (4, 8),
}
WORKFLOWS = ("testlab.yml", "e2e.yml")


def parse_time(s):
    if not s:
        return None
    return dt.datetime.strptime(s.replace("Z", "+0000"), "%Y-%m-%dT%H:%M:%S%z")


def count(jobs, since, me=(None, None)):
    """jobs: GitHub job dicts (with run_id, run_attempt, steps). -> (P, V, lines)"""
    p = v = 0
    lines = []
    for j in jobs:
        if (j.get("run_id"), j.get("run_attempt")) == me:
            continue
        for s in j.get("steps") or []:
            m = MARK.search(s.get("name") or "")
            legacy = LEGACY.get(s.get("name") or "")
            if not m and not legacy:
                continue
            if s.get("status") not in ("in_progress", "completed"):
                continue
            if s.get("conclusion") == "skipped":
                continue
            t = parse_time(s.get("started_at"))
            if t is None or t < since:
                continue
            np_, nv = (int(m.group(1)), int(m.group(2))) if m else legacy
            p += np_
            v += nv
            lines.append("%s %s %s: %dP+%dV (%s)" % (
                s.get("started_at"), j.get("html_url", ""), j.get("name", ""), np_, nv,
                s.get("conclusion") or s.get("status")))
    return p, v, lines


def api(url, token):
    req = urllib.request.Request(url, headers={
        "Authorization": "Bearer " + token,
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def fetch_jobs(repo, token, created_since, server="https://api.github.com"):
    jobs = []
    for wf in WORKFLOWS:
        for page in range(1, 4):
            d = api("%s/repos/%s/actions/workflows/%s/runs?per_page=100&page=%d&created=%%3E%%3D%s"
                    % (server, repo, wf, page, created_since), token)
            runs = d.get("workflow_runs") or []
            for r in runs:
                jd = api("%s/repos/%s/actions/runs/%d/jobs?filter=all&per_page=100"
                         % (server, repo, r["id"]), token)
                jobs += [j for j in jd.get("jobs") or [] if j.get("name", "").startswith("testlab")]
            if len(runs) < 100:
                break
    return jobs


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--want-physical", type=int, required=True)
    ap.add_argument("--want-virtual", type=int, default=0)
    ap.add_argument("--plan", default="spark")
    ap.add_argument("--cap-physical", default="5")
    ap.add_argument("--cap-virtual", default="10")
    ap.add_argument("--window-hours", type=float, default=24)
    ap.add_argument("--github-output", default=os.environ.get("GITHUB_OUTPUT", ""))
    ap.add_argument("--summary", default=os.environ.get("GITHUB_STEP_SUMMARY", ""))
    a = ap.parse_args(argv)
    cap_p = int(a.cap_physical or 5)
    cap_v = int(a.cap_virtual or 10)
    now = dt.datetime.now(dt.timezone.utc)
    since = now - dt.timedelta(hours=a.window_hours)
    # runs created up to 3 h before the window can still spend inside it (long builds)
    created = (since - dt.timedelta(hours=3)).strftime("%Y-%m-%dT%H:%M:%SZ")
    me = (int(os.environ.get("GITHUB_RUN_ID", "0") or 0),
          int(os.environ.get("GITHUB_RUN_ATTEMPT", "0") or 0))
    err = ""
    try:
        jobs = fetch_jobs(os.environ["GITHUB_REPOSITORY"], os.environ["GH_TOKEN"], created)
        used_p, used_v, lines = count(jobs, since, me)
    except Exception as e:  # noqa: BLE001 - fail closed, say why
        err = "%s: %s" % (type(e).__name__, str(e)[:200])
        used_p = used_v = 0
        lines = []
    enforce = a.plan != "blaze"
    if err:
        ok = False
        why = "quota check failed (%s) - not spending quota on a guess" % err
    elif enforce and used_p + a.want_physical > cap_p:
        ok = False
        why = "physical quota: %d used in the last %gh + %d wanted > %d/day" % (
            used_p, a.window_hours, a.want_physical, cap_p)
    elif enforce and used_v + a.want_virtual > cap_v:
        ok = False
        why = "virtual quota: %d used in the last %gh + %d wanted > %d/day" % (
            used_v, a.window_hours, a.want_virtual, cap_v)
    else:
        ok = True
        why = "within quota" if enforce else "plan=blaze: paid per minute, cap not enforced"
    md = ["### Test Lab quota guard (%s)" % ("OK" if ok else "STOP"),
          "",
          "| | physical | virtual |", "|---|---|---|",
          "| used, last %gh (both workflows) | %d | %d |" % (a.window_hours, used_p, used_v),
          "| this run wants | %d | %d |" % (a.want_physical, a.want_virtual),
          "| daily cap (plan %s) | %d | %d |" % (a.plan, cap_p, cap_v),
          "", "Decision: **%s**" % why]
    if lines:
        md += ["", "Spending steps counted:"] + ["- " + ln for ln in lines]
    text = "\n".join(md) + "\n"
    print(text)
    if a.summary:
        with open(a.summary, "a") as fh:
            fh.write(text)
    if a.github_output:
        with open(a.github_output, "a") as fh:
            fh.write("ok=%s\nwhy=%s\nused_physical=%d\nused_virtual=%d\n" % (
                "true" if ok else "false", why.replace("\n", " "), used_p, used_v))
    return 0


if __name__ == "__main__":
    sys.exit(main())
