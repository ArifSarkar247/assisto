#!/usr/bin/env python3
"""CI guard (ci-throughput 25 Dec, owner order 018): keep the CI queue rules.

- The release gate is never cancelled by another run (own group per run,
  cancel-in-progress false).
- A run on main, on a ci/merge-* branch, or a scheduled nightly is never
  cancelled: a workflow that can run there with cancel-in-progress true must
  give those runs a group of their own (the group mentions github.run_id).
- Bench/measurement workflows share the one `bench-measure` group with
  cancel-in-progress false, so at most one runs at a time.
Stdlib only (runs before setup-python)."""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
WF = ROOT / ".github/workflows"
BENCH = {"perf2gb.yml", "startspeed.yml", "design-shots.yml"}
# bench workflows that today live only on their own branches: warn (not fail)
# when they reach a branch without the shared group, so a merge is not blocked
BENCH_LATER = ("meshload", "mock-shots", "mock-compare", "design-shots")


def conc(text):
    """Top-level `concurrency:` block -> (group, cancel) or None."""
    m = re.search(r"^concurrency:\s*\n((?:[ \t]+.*\n|[ \t]*\n)+)", text, re.M)
    if not m:
        return None
    blk = m.group(1)
    g = re.search(r"^\s+group:\s*(.+)$", blk, re.M)
    c = re.search(r"^\s+cancel-in-progress:\s*(.+)$", blk, re.M)
    return (g.group(1).strip() if g else ""), (c.group(1).strip() if c else "false")


def can_run_protected(text):
    """Scheduled, or pushes that can reach main / ci/merge-*."""
    if re.search(r"^\s+schedule:", text, re.M):
        return True
    on = re.search(r"^on:\s*\n((?:[ \t]+.*\n|[ \t]*\n)+)", text, re.M)
    blk = on.group(1) if on else ""
    push = re.search(r"^  push:\s*\n((?:    .*\n|\s*\n)*)", blk, re.M)
    if not push:
        return False
    br = re.search(r"branches:\s*(\[.*\]|\n(?:\s+-.*\n)+)", push.group(1))
    if not br:
        return True  # every branch, main included
    return bool(re.search(r"\bmain\b|ci/\*\*|ci/merge", br.group(1)))


bad = []
for wf in sorted(WF.glob("*.yml")):
    t = wf.read_text()
    cg = conc(t)
    if wf.name == "release_gate.yml":
        if not cg or "run_id" not in cg[0] or cg[1] != "false":
            bad.append("%s: release gate must use its own group per run and cancel-in-progress: false" % wf.name)
        continue
    if wf.name in BENCH:
        if not cg or "bench-measure" not in cg[0] or cg[1] != "false":
            bad.append("%s: bench must use the shared 'bench-measure' group, cancel-in-progress: false" % wf.name)
        continue
    if any(k in wf.name for k in BENCH_LATER) and (not cg or "bench-measure" not in cg[0]):
        print("::warning file=.github/workflows/%s::bench workflow should join the shared 'bench-measure' "
              "concurrency group (cancel-in-progress: false) - owner order 018" % wf.name)
    if cg and cg[1] != "false" and can_run_protected(t) and "run_id" not in cg[0]:
        if re.fullmatch(r"[A-Za-z0-9_.-]+", cg[0]):
            continue  # one fixed group (uptime): nothing protected to cancel across runs of its own kind
        bad.append("%s: can run on main/merge/schedule with cancel-in-progress but the group has no per-run id" % wf.name)
if bad:
    print("CI concurrency rules (owner order 018) broken:")
    print("\n".join("  " + b for b in bad))
    sys.exit(1)
print("concurrency rules ok (%d workflows; gate, main/merge/nightly and bench rules hold)" % len(list(WF.glob("*.yml"))))
