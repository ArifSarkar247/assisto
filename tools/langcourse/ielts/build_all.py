"""Rebuild every IELTS-style preparation (P1) file (12 units + practice exam) from the builders.

    python3 tools/langcourse/ielts/build_all.py            # writes backend/core/data/courses/iel/P1/
    IEL_OUT=/tmp/x python3 tools/langcourse/ielts/build_all.py   # somewhere else
Pure Python, no Django. Each builder runs in its own process (they print a line each)."""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = [f"u{n:02d}.py" for n in range(1, 9)] + ["exam.py"]


def build(out=None):
    env = dict(os.environ)
    if out:
        env["IEL_OUT"] = out
        os.makedirs(out, exist_ok=True)
    for s in SCRIPTS:
        subprocess.run([sys.executable, s], cwd=HERE, env=env, check=True, stdout=subprocess.DEVNULL)


if __name__ == "__main__":
    build()
    print("built", len(SCRIPTS), "files")
