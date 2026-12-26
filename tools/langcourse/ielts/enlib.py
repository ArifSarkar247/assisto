"""Tiny builder for the IELTS-style preparation course JSON (course "iel", level P1; assisto.lp.unit/1, assisto.lp.exam/1) — the en_a2 builder for the "iel" course.

Usage in a unit script (python3 uNN.py writes the JSON into backend/core/data/courses/iel/P1/):

    from enlib import *
    U = Unit(2, "বাংলা শিরোনাম", "English title", "বাংলা can-do", "English can-do")
    L = U.lesson("vocab", "শব্দ: সংখ্যা", "Words: numbers", intro=("বাংলা ভূমিকা", "English intro"))
    L.word("num", "five", "ফাইভ", "পাঁচ (৫)", "the number after four (5)",
           ("I have five books.", "আমার পাঁচটা বই আছে।", "I own 5 books."))
    L.noun("book", "বুক", "বই", "pages you read", ("This is my book.", "...", "..."), plural="books")
    L.verb("work", "ওয়ার্ক", "কাজ করা", "to do a job", (...), s3="works", ing="working", past="worked")
    L.phrase("How are you?", "হাউ আর ইউ", "আপনি কেমন আছেন?", "Are you well? (a friendly question)", (...))
    L.sentence("I am from Dhaka.", "আই অ্যাম ফ্রম ঢাকা", "আমি ঢাকা থেকে এসেছি।", "My home city is Dhaka.", (...))
    L.mcq("grammar", "প্রশ্ন", "Question", ["opt a", "opt b", "opt c"], 1, "ব্যাখ্যা", "Explanation")
    L.tf("reading", "বাক্য", "Statement", True, "ব্যাখ্যা", "Explanation")
    L.gap("grammar", "প্রশ্ন", "Question", "She ___ a teacher.", ["is"], "ব্যাখ্যা", "Explanation")
    L.order("writing", "প্রশ্ন", "Question", ["I", "am", "a", "student."], "ব্যাখ্যা", "Explanation")
    L.listen("প্রশ্ন", "Question", "tts text", ["a", "b", "c"], 0, "ব্যাখ্যা", "Explanation")
    L.type("writing", "প্রশ্ন", "Question", ["Answer.", "Answer"], "ব্যাখ্যা", "Explanation")
    U.test.mcq(...)  # same exercise helpers for the unit test (ids q01, q02 ...)
    U.save()
"""
import json
import os

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
# IEL_OUT: write somewhere else (the drift test builds into a temp dir and compares)
WT = os.environ.get("IEL_OUT") or os.path.join(REPO, "backend", "core", "data", "courses", "iel", "P1")
CODES = {"letters": "a", "vocab": "v", "phrases": "p", "sentences": "t", "grammar": "g",
         "reading": "r", "listening": "h", "writing": "w", "speaking": "k"}
SECOND = {"letters": ["a", "b", "c", "d"], "vocab": ["v", "n", "m", "o"]}


def bi(bn, en):
    return {"bn": bn, "en": en}


def ex(t):
    tg, bn, en = t
    return {"target": tg, "bn": bn, "en": en}


def spread(salt, qs):
    """The engine does not shuffle options, so the builder spreads the right
    answer over the option positions (lp_course_check: no position > 45 %).
    Only the order of the options changes; the right option stays the same.
    Explanations therefore never name a position ("the first one")."""
    k = salt
    for q in qs:
        if q.get("type") not in ("mcq", "listen_mcq"):
            continue
        n = len(q["options"])
        right = q["options"][q["answer"]]
        want = k % n
        k += 1
        rest = [o for i, o in enumerate(q["options"]) if i != q["answer"]]
        q["options"] = rest[:want] + [right] + rest[want:]
        q["answer"] = want


class _Ex:
    def __init__(self, sink, prefix):
        self._sink = sink
        self._prefix = prefix

    def _add(self, d):
        d = {"id": f"{self._prefix}{len(self._sink) + 1:02d}" if self._prefix.endswith("q") else f"{self._prefix}{len(self._sink) + 1}", **d}
        self._sink.append(d)
        return d

    def mcq(self, skill, pbn, pen, options, answer, xbn, xen):
        return self._add({"type": "mcq", "skill": skill, "prompt": bi(pbn, pen), "explain": bi(xbn, xen),
                          "options": list(options), "answer": answer})

    def tf(self, skill, pbn, pen, answer, xbn, xen):
        return self._add({"type": "tf", "skill": skill, "prompt": bi(pbn, pen), "explain": bi(xbn, xen),
                          "answer": bool(answer)})

    def gap(self, skill, pbn, pen, target, answer, xbn, xen):
        return self._add({"type": "gap", "skill": skill, "prompt": bi(pbn, pen), "explain": bi(xbn, xen),
                          "target": target, "answer": answer})

    def order(self, skill, pbn, pen, answer, xbn, xen):
        return self._add({"type": "order", "skill": skill, "prompt": bi(pbn, pen), "explain": bi(xbn, xen),
                          "answer": list(answer)})

    def listen(self, pbn, pen, tts, options, answer, xbn, xen):
        return self._add({"type": "listen_mcq", "skill": "listening", "prompt": bi(pbn, pen), "explain": bi(xbn, xen),
                          "tts": tts, "options": list(options), "answer": answer})

    def type(self, skill, pbn, pen, answer, xbn, xen):
        return self._add({"type": "type", "skill": skill, "prompt": bi(pbn, pen), "explain": bi(xbn, xen),
                          "answer": answer})


class Lesson(_Ex):
    def __init__(self, unit, kind, code, tbn, ten, **extra):
        self.unit = unit
        self.code = code
        self.d = {"id": f"{unit.id}-l{len(unit.lessons) + 1:02d}", "kind": kind, "title": bi(tbn, ten)}
        for k, v in extra.items():
            if v is None:
                continue
            if k in ("intro", "explain", "task") and isinstance(v, tuple):
                v = bi(*v)
            if k in ("text", "model") and isinstance(v, tuple):
                v = {"target": v[0], "bn": v[1], "en": v[2]}
            if k == "script":
                v = [{"spk": s, "text": t, "bn": b, "en": e} for s, t, b, e in v]
            if k == "checks":
                v = [{"any": list(a), "bn": b, "en": e} for a, b, e in v]
            self.d[k] = v
        self.d["items"] = []
        self.d["exercises"] = []
        super().__init__(self.d["exercises"], f"{unit.id}-{code}-x")

    def _item(self, typ, pos, target, pron, bn, en, example, **kw):
        it = {"id": f"{self.unit.id}-{self.code}{len(self.d['items']) + 1:02d}", "type": typ, "pos": pos,
              "target": target, "pron_bn": pron, "bn": bn, "en": en}
        it.update({k: v for k, v in kw.items() if v is not None})
        it["example"] = ex(example)
        self.d["items"].append(it)
        return it

    def word(self, pos, target, pron, bn, en, example, **kw):
        return self._item("word", pos, target, pron, bn, en, example, **kw)

    def noun(self, target, pron, bn, en, example, plural="-", **kw):
        return self._item("word", "noun", target, pron, bn, en, example, plural=plural, **kw)

    def verb(self, target, pron, bn, en, example, s3, ing, past, **kw):
        return self._item("word", "verb", target, pron, bn, en, example,
                          conj={"base": target, "s3": s3, "ing": ing, "past": past}, **kw)

    def adj(self, target, pron, bn, en, example, **kw):
        return self._item("word", "adj", target, pron, bn, en, example, **kw)

    def phrase(self, target, pron, bn, en, example, **kw):
        return self._item("phrase", "phrase", target, pron, bn, en, example, **kw)

    def sentence(self, target, pron, bn, en, example, **kw):
        return self._item("sentence", "sentence", target, pron, bn, en, example, **kw)

    def sound(self, target, pron, bn, en, example, say, write=None, typ="sound", **kw):
        return self._item(typ, "sound" if typ == "sound" else "letter", target, pron, bn, en, example,
                          say=say, write=write or say, **kw)


class Unit:
    def __init__(self, n, tbn, ten, cbn, cen):
        self.n = n
        self.id = f"iel-p1-u{n:02d}"
        self.title = bi(tbn, ten)
        self.can_do = bi(cbn, cen)
        self.lessons = []
        self._seen = {}
        self.test_qs = []
        self.test = _Ex(self.test_qs, f"{self.id}-q")

    def lesson(self, kind, tbn, ten, **extra):
        k = self._seen.get(kind, 0)
        self._seen[kind] = k + 1
        code = SECOND[kind][k] if kind in SECOND else (CODES[kind] + (str(k + 1) if k else ""))
        L = Lesson(self, kind, code, tbn, ten, **extra)
        self.lessons.append(L)
        return L

    def to_dict(self):
        les = []
        for L in self.lessons:
            d = dict(L.d)
            if not d["exercises"]:
                d.pop("exercises")
            les.append(d)
        return {"format": "assisto.lp.unit/1", "lang": "iel", "level": "P1", "unit": self.n, "id": self.id,
                "version": 1, "title": self.title, "can_do": self.can_do, "lessons": les,
                "test": {"pass_pct": 60, "questions": self.test_qs}}

    def save(self):
        spread(self.n, [x for L in self.lessons for x in L.d["exercises"]] + self.test_qs)
        os.makedirs(WT, exist_ok=True)
        p = os.path.join(WT, f"unit-{self.n:02d}.json")
        with open(p, "w", encoding="utf-8") as fh:
            json.dump(self.to_dict(), fh, ensure_ascii=False, indent=1)
            fh.write("\n")
        print("wrote", p, sum(len(L.d["items"]) for L in self.lessons), "items")
