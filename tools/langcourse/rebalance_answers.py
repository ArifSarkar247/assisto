#!/usr/bin/env python3
"""Spread the right answer of every multiple-choice question (mcq /
listen_mcq) of one course level evenly over the option positions.

Only the ORDER of the options changes (a rotation); the answer index moves
with its option, so every question keeps exactly the same right answer.
Questions whose explanation names a position ("the second ad",
"দ্বিতীয়টা") are left as they are. Deterministic: running it twice
changes nothing the second time.

    python3 tools/langcourse/rebalance_answers.py backend/core/data/courses/de/A2
"""
import hashlib
import json
import os
import re
import sys

POSITIONAL = re.compile(
    r"(প্রথমটা|দ্বিতীয়টা|তৃতীয়টা|চতুর্থটা|শেষটা|প্রথম বিজ্ঞাপন|দ্বিতীয় বিজ্ঞাপন|তৃতীয় বিজ্ঞাপন"
    r"|the (first|second|third|fourth|last) (one|ad|option|answer|is|sentence)|(first|second|third) (ad|option))",
    re.I)


def render(obj):
    return json.dumps(obj, ensure_ascii=False, indent=1) + "\n"


def questions(o):
    if isinstance(o, dict):
        if o.get("type") in ("mcq", "listen_mcq") and isinstance(o.get("answer"), int) \
                and isinstance(o.get("options"), list):
            yield o
        for v in o.values():
            yield from questions(v)
    elif isinstance(o, list):
        for v in o:
            yield from questions(v)


def frozen(q):
    return bool(POSITIONAL.search(json.dumps(q.get("explain"), ensure_ascii=False)))


def rebalance(level_dir):
    files = sorted(f for f in os.listdir(level_dir) if f.endswith(".json"))
    docs = {f: json.load(open(os.path.join(level_dir, f), encoding="utf-8")) for f in files}
    qs = [q for f in files for q in questions(docs[f])]
    count = {}
    for q in qs:
        if frozen(q):
            count[q["answer"]] = count.get(q["answer"], 0) + 1
    for q in qs:
        if frozen(q):
            continue
        n = len(q["options"])
        salt = int(hashlib.sha256(str(q.get("id")).encode()).hexdigest(), 16)
        want = min(range(n), key=lambda i: (count.get(i, 0), (i + salt) % n))
        shift = (want - q["answer"]) % n
        right = q["options"][q["answer"]]
        if shift:
            q["options"] = q["options"][-shift:] + q["options"][:-shift]
        q["answer"] = want
        assert q["options"][want] == right
        count[want] = count.get(want, 0) + 1
    changed = 0
    for f in files:
        path = os.path.join(level_dir, f)
        old = open(path, encoding="utf-8").read()
        if json.loads(old) == docs[f]:
            continue
        text = render(docs[f])
        if not old.endswith("\n"):
            text = text[:-1]      # keep the file's own ending
        if old != text:
            open(path, "w", encoding="utf-8").write(text)
            changed += 1
    return count, changed


if __name__ == "__main__":
    for d in sys.argv[1:]:
        c, ch = rebalance(d)
        print(d, dict(sorted(c.items())), "files changed:", ch)
