"""python3 check.py [unit-prefix e.g. iel-p1-u03 | exam] [-v]  — validator report for the English course."""
import sys
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "backend", "core", "logic"))
import lp_course_check as CK  # noqa: E402
want = [a for a in sys.argv[1:] if not a.startswith("-")]
verbose = "-v" in sys.argv
course, res = CK.check_course(os.path.join(REPO, "backend", "core", "data", "courses", "iel"))
for e in res.errors:
    print("COURSE ERROR", e)
s = res.levels["P1"]
print({k: s[k] for k in ("units", "lessons", "items", "ok", "flag", "fail", "tests", "exams", "exercises", "complete")})
for e in s["errors"]:
    if not want or any(w in e for w in want):
        print("  ERROR", e)
nf = nfl = 0
for iid, r in res.items.items():
    if want and not any(w in iid for w in want):
        continue
    if r["errors"]:
        nf += 1
        print("FAIL", iid, "|", "; ".join(r["errors"]))
    elif r["flags"]:
        nfl += 1
        if verbose:
            print("flag", iid, "|", "; ".join(r["flags"]))
print("selected: fail", nf, "flag", nfl)
