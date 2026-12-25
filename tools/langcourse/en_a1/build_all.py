"""Rebuild every English A1 file (12 units + practice exam) from the builders.

    python3 tools/langcourse/en_a1/build_all.py            # writes backend/core/data/courses/en/A1/
    EN_A1_OUT=/tmp/x python3 tools/langcourse/en_a1/build_all.py   # somewhere else
Pure Python, no Django. Each builder runs in its own process, then
../rebalance_answers.py spreads the right answers over the option positions
(always build through this script — a single uNN.py run is not balanced)."""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import rebalance_answers  # noqa: E402  (tools/langcourse/rebalance_answers.py)
SCRIPTS = [f"u{n:02d}.py" for n in range(1, 13)] + ["exam.py"]
REPO_A1 = os.path.join(HERE, "..", "..", "..", "backend", "core", "data", "courses", "en", "A1")


def build(out=None):
    env = dict(os.environ)
    if out:
        env["EN_A1_OUT"] = out
        os.makedirs(out, exist_ok=True)
    for s in SCRIPTS:
        subprocess.run([sys.executable, s], cwd=HERE, env=env, check=True, stdout=subprocess.DEVNULL)
    # the 45 % answer-position rule (lp_course_check.answer_skew): rotate the options of
    # every mcq / listen_mcq so the right answer is spread over the positions (each answer
    # stays the same; questions whose explanation names a position are left alone)
    return rebalance_answers.rebalance(out or os.path.join(REPO_A1))


if __name__ == "__main__":
    count, _changed = build()
    print("built", len(SCRIPTS), "files; right answer per option position:", dict(sorted(count.items())))
