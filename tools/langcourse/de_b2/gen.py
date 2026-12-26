#!/usr/bin/env python3
"""German B2 generator: compact line DSL (src/unit-NN.txt, src/exam.txt) ->
backend/core/data/courses/de/B2/*.json (format assisto.lp.unit/1 / exam/1).

    python3 tools/langcourse/de_b2/gen.py            # write the B2 files
    python3 tools/langcourse/de_b2/gen.py --check    # exit 1 if the files on disk differ
    python3 tools/langcourse/de_b2/gen.py OUTDIR     # write somewhere else
    python3 tools/langcourse/de_b2/gen.py --src=DIR OUTDIR   # draft sources from another folder

Pure Python (stdlib only). See README.md for the line format.

Unit DSL
  #U <n>                      unit number
  T bn | en                   title (unit, lesson, or exam module)
  C bn | en                   can-do (unit)
  #L <kind>                   new lesson
  I bn | en                   lesson intro
  EB text / EE text           grammar explanation lines (joined with \\n)
  TB a ; b ; c                grammar table row
  RT/RB/RE text               reading text (target / bn / en), lines joined with \\n
  SL spk | text | bn | en     listening script line
  K bn | en                   writing/speaking task
  M <n>                       min_words
  CK any;any | bn | en        task check
  MO target | bn | en         model answer
  n target | pron | bn | en | gender | plural      noun
  v target | pron | bn | en | ich du er wir ihr sie | extra forms...   verb
  a/d/c/r/i/x target | pron | bn | en               adj/adv/conj/prep/interj/pron word
  p target | pron | bn | en                         phrase
  s target | pron | bn | en                         sentence
  = target | bn | en          example of the previous item
  o bn | en                   note of the previous item
  X type skill | pbn | pen | xbn | xen | ...       exercise (see _ex)
  #TEST                       unit test (X lines follow)
Exam DSL adds
  #M id skill minutes         module, then T
  #P id [plays=N]             part, then IN bn | en, TX target/bn/en via RT/RB/RE, X lines, K/M/CK/MO
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
DEFAULT_OUT = os.path.join(REPO, "backend", "core", "data", "courses", "de", "B2")
POSMAP = {"n": "noun", "v": "verb", "a": "adj", "d": "adv", "c": "conj", "r": "prep", "i": "interj",
          "x": "pron", "p": "phrase", "s": "sentence", "u": "num"}
PREFIX = {"vocab": None, "phrases": "p", "sentences": "t", "grammar": "g", "reading": "r",
          "listening": "h", "writing": "w", "speaking": "k"}
PERSONS = ("ich", "du", "er", "wir", "ihr", "sie_pl")


def sp(s, n=None):
    parts = [x.strip() for x in s.split(" | ")]
    if n and len(parts) < n:
        raise ValueError("need %d fields: %r" % (n, s))
    return parts


def bi(b, e):
    return {"bn": b, "en": e}


def opts(s):
    return [x.strip() for x in s.split(";;")]


def _ex(line, eid):
    head, rest = line[2:].split(" | ", 1)
    typ, skill = head.split()
    f = sp(rest)
    q = {"id": eid, "type": typ, "skill": skill, "prompt": bi(f[0], f[1]), "explain": bi(f[2], f[3])}
    r = f[4:]
    if typ == "gap":
        q["target"] = r[0]
        a = opts(r[1])
        q["answer"] = a[0] if len(a) == 1 else a
    elif typ == "mcq":
        if r[0]:
            q["target"] = r[0]
        q["options"] = opts(r[1])
        q["answer"] = int(r[2])
    elif typ == "listen_mcq":
        q["tts"] = r[0]
        q["options"] = opts(r[1])
        q["answer"] = int(r[2])
    elif typ == "tf":
        q["answer"] = {"true": True, "false": False}[r[0]]
    elif typ == "order":
        q["answer"] = r[0].split()
    elif typ == "type":
        q["answer"] = opts(r[0])
    else:
        raise ValueError(typ)
    if typ in ("mcq", "listen_mcq"):
        # spread the right answer over all positions (no "always the middle one")
        import hashlib
        opts_, ans = q["options"], q["answer"]
        want = int(hashlib.sha256(eid.encode()).hexdigest(), 16) % len(opts_)
        shift = (want - ans) % len(opts_)
        q["options"] = opts_[-shift:] + opts_[:-shift] if shift else opts_
        q["answer"] = want
        assert q["options"][want] == opts_[ans]
    if len(r) > {"gap": 2, "mcq": 3, "listen_mcq": 3, "tf": 1, "order": 1, "type": 1}[typ]:
        raise ValueError("extra fields: %r" % line)
    return q


def _item(code, rest, iid):
    f = sp(rest, 4)
    it = {"id": iid}
    pos = POSMAP[code]
    it["type"] = "sentence" if code == "s" else "phrase" if code == "p" else "word"
    it["pos"] = pos
    it["target"], it["pron_bn"], it["bn"], it["en"] = f[0], f[1], f[2], f[3]
    if code == "n":
        if len(f) >= 6:
            it["gender"] = f[4]
            it["plural"] = f[5]
        if len(f) >= 7 and f[6] == "plural_only":
            it["plural_only"] = True
    if code == "v":
        forms = [x.strip() for x in f[4].split(",")] if "," in f[4] else f[4].split()
        if len(forms) != 6:
            raise ValueError("conj needs 6 forms: %r" % rest)
        it["conj"] = dict(zip(PERSONS, forms))
        if len(f) > 5 and f[5]:
            it["forms"] = f[5].split()
    return it


def parse_unit(path, level="B2"):
    unit = None
    les = None
    item = None
    counters = {}
    in_test = False
    tq = 0
    for raw in open(path, encoding="utf-8"):
        line = raw.rstrip("\n")
        if not line.strip() or line.startswith("//"):
            continue
        tag, _, rest = line.partition(" ")
        rest = rest.strip()
        try:
            if tag == "#U":
                n = int(rest)
                unit = {"format": "assisto.lp.unit/1", "lang": "de", "level": level, "unit": n,
                        "id": "de-%s-u%02d" % (level.lower(), n), "version": 1, "lessons": [],
                        "test": {"pass_pct": 60, "questions": []}}
                cur = unit
            elif tag == "#L":
                idx = len(unit["lessons"]) + 1
                les = {"id": "%s-l%02d" % (unit["id"], idx), "kind": rest}
                les["_pref"] = PREFIX[rest] or "vne"[sum(1 for l in unit["lessons"] if l["kind"] == "vocab")]
                les["items"], les["exercises"] = [], []
                unit["lessons"].append(les)
                cur = les
                item = None
            elif tag == "#TEST":
                in_test = True
                cur = None
            elif tag == "T":
                cur["title"] = bi(*sp(rest, 2))
            elif tag == "C":
                unit["can_do"] = bi(*sp(rest, 2))
            elif tag == "I":
                les["intro"] = bi(*sp(rest, 2))
            elif tag in ("EB", "EE"):
                ex = les.setdefault("explain", {"bn": "", "en": ""})
                k = "bn" if tag == "EB" else "en"
                ex[k] = (ex[k] + "\n" + rest) if ex[k] else rest
            elif tag == "TB":
                les.setdefault("table", []).append([c.strip() for c in rest.split(" ; ")])
            elif tag in ("RT", "RB", "RE"):
                t = les.setdefault("text", {"target": "", "bn": "", "en": ""})
                k = {"RT": "target", "RB": "bn", "RE": "en"}[tag]
                t[k] = (t[k] + "\n" + rest) if t[k] else rest
            elif tag == "SL":
                s, t, b, e = sp(rest, 4)
                les.setdefault("script", []).append({"spk": s, "text": t, "bn": b, "en": e})
            elif tag == "K":
                les["task"] = bi(*sp(rest, 2))
            elif tag == "M":
                les["min_words"] = int(rest)
            elif tag == "CK":
                a, b, e = sp(rest, 3)
                les.setdefault("checks", []).append({"any": [x.strip() for x in a.split(";")], "bn": b, "en": e})
            elif tag == "MO":
                t, b, e = sp(rest, 3)
                les["model"] = {"target": t, "bn": b, "en": e}
            elif tag in POSMAP:
                p = les["_pref"]
                counters[p] = counters.get(p, 0) + 1
                item = _item(tag, rest, "%s-%s%02d" % (unit["id"], p, counters[p]))
                les["items"].append(item)
            elif tag == "=":
                t, b, e = sp(rest, 3)
                item["example"] = {"target": t, "bn": b, "en": e}
            elif tag == "o":
                item["note"] = bi(*sp(rest, 2))
            elif tag == "X":
                if in_test:
                    tq += 1
                    unit["test"]["questions"].append(_ex(line, "%s-q%02d" % (unit["id"], tq)))
                else:
                    n = len(les["exercises"]) + 1
                    les["exercises"].append(_ex(line, "%s-%s-x%d" % (unit["id"], les["_pref"], n)))
            else:
                raise ValueError("unknown tag")
        except Exception as e:  # noqa
            raise SystemExit("%s: %s\n  %s" % (os.path.basename(path), e, line))
    for l in unit["lessons"]:
        l.pop("_pref", None)
        # key order like A2: id kind title [intro explain table text script task min_words checks model] items exercises
        order = ["id", "kind", "title", "intro", "explain", "table", "text", "script", "task", "min_words",
                 "checks", "model", "items", "exercises"]
        d = {k: l[k] for k in order if k in l}
        l.clear()
        l.update(d)
    order = ["format", "lang", "level", "unit", "id", "version", "title", "can_do", "lessons", "test"]
    return {k: unit[k] for k in order}


def parse_exam(path):
    exam = None
    mod = None
    part = None
    cur = None
    for raw in open(path, encoding="utf-8"):
        line = raw.rstrip("\n")
        if not line.strip() or line.startswith("//"):
            continue
        tag, _, rest = line.partition(" ")
        rest = rest.strip()
        try:
            if tag == "#EXAM":
                exam = {"format": "assisto.lp.exam/1", "id": rest, "lang": "de", "level": "B2", "version": 1,
                        "title": None, "label": None, "pass_pct": 60, "modules": []}
                cur = exam
            elif tag == "LB":
                exam["label"] = bi(*sp(rest, 2))
            elif tag == "#M":
                mid, skill, mins = rest.split()
                mod = {"id": mid, "skill": skill, "minutes": int(mins), "title": None, "parts": []}
                exam["modules"].append(mod)
                cur = mod
            elif tag == "#P":
                bits = rest.split()
                part = {"id": bits[0]}
                for b in bits[1:]:
                    k, v = b.split("=")
                    part[k] = int(v)
                mod["parts"].append(part)
                cur = part
            elif tag == "T":
                cur["title"] = bi(*sp(rest, 2))
            elif tag == "IN":
                part["instructions"] = bi(*sp(rest, 2))
            elif tag in ("RT", "RB", "RE"):
                t = part.setdefault("text", {"target": "", "bn": "", "en": ""})
                k = {"RT": "target", "RB": "bn", "RE": "en"}[tag]
                t[k] = (t[k] + "\n" + rest) if t[k] else rest
            elif tag == "K":
                part["task"] = bi(*sp(rest, 2))
            elif tag == "M":
                part["min_words"] = int(rest)
            elif tag == "CK":
                a, b, e = sp(rest, 3)
                part.setdefault("checks", []).append({"any": [x.strip() for x in a.split(";")], "bn": b, "en": e})
            elif tag == "MO":
                t, b, e = sp(rest, 3)
                part["model"] = {"target": t, "bn": b, "en": e}
            elif tag == "X":
                qs = part.setdefault("questions", [])
                qs.append(_ex(line, "%s-%d" % (part["id"], len(qs) + 1)))
            else:
                raise ValueError("unknown tag")
        except Exception as e:  # noqa
            raise SystemExit("exam: %s\n  %s" % (e, line))
    return exam


def render(obj):
    return json.dumps(obj, ensure_ascii=False, indent=1) + "\n"


def build(src=None):
    """{filename: text} for every B2 file, in a fixed order."""
    src = src or os.path.join(HERE, "src")
    files = {}
    for fn in sorted(os.listdir(src)):
        if fn.startswith("unit-") and fn.endswith(".txt"):
            u = parse_unit(os.path.join(src, fn))
            files["unit-%02d.json" % u["unit"]] = render(u)
        elif fn == "exam.txt":
            files["exam-b2-1.json"] = render(parse_exam(os.path.join(src, fn)))
    return files


def main(argv):
    check = "--check" in argv
    srcs = [a.split("=", 1)[1] for a in argv if a.startswith("--src=")]
    rest = [a for a in argv if not a.startswith("--")]
    out = rest[0] if rest else DEFAULT_OUT
    files = build(srcs[0] if srcs else None)
    if check:
        bad = []
        for fn, text in files.items():
            try:
                cur = open(os.path.join(out, fn), encoding="utf-8").read()
            except OSError:
                cur = None
            if cur != text:
                bad.append(fn)
        extra = sorted(set(f for f in os.listdir(out) if f.endswith(".json")) - set(files)) if os.path.isdir(out) else []
        if bad or extra:
            print("B2 files differ from the generator output:", ", ".join(bad + extra))
            print("run: python3 tools/langcourse/de_b2/gen.py")
            return 1
        print("up to date (%d files)" % len(files))
        return 0
    os.makedirs(out, exist_ok=True)
    for fn, text in files.items():
        with open(os.path.join(out, fn), "w", encoding="utf-8") as fh:
            fh.write(text)
    print("wrote %d files to %s" % (len(files), out))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
