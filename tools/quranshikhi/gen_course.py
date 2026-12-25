#!/usr/bin/env python3
"""Quran Shikhi course generator (owner 24 Dec, inbox 004 C + 006).

Writes backend/core/data/courses/qur/ (format assisto.lp.course/1, scale
QURAN, script arabic) for the shared teaching engine.

    python3 tools/quranshikhi/gen_course.py            # write the course
    python3 tools/quranshikhi/gen_course.py --check    # exit 1 if the files on disk differ

Rules this generator keeps (and backend/core/logic/lp_course_quran.py
re-checks on every load and in core.tests_quranshikhi):

* Quran words and ayat are NEVER typed here. Each one is a reference
  (surah, ayah, word range) and its text is copied byte for byte from the
  verbatim Tanzil Uthmani 1.1 file (CC BY 3.0, sha256-checked). Tajweed
  examples are FOUND in that text by the rule-based pronunciation engine
  (core/quran_pron.py): an example is used only when the engine itself shows
  the rule there.
* No Quran meaning is written: ayah cards show the licensed QuranEnc
  translations from the server at run time; word cards carry only a fixed
  rule/reading label.
* Bangla pronunciation: Quran text -> the deterministic engine (labelled
  "যাচাই চলছে"); letter and syllable drills -> the Qaida syllable rules below.
* Letter names, makhraj notes and syllable hints are our own text, shared
  with the on-phone Noorani lessons (app/tool/qlgen/gen_quran_learn.py).
* Only the ORDER follows the Noorani Qaida method; no book page is copied.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(ROOT, "backend", "core", "data", "courses", "qur")
sys.path.insert(0, os.path.join(ROOT, "backend", "core", "logic"))
import lp_course_quran as Q  # noqa: E402


def _load_qaida_text():
    """LETTERS / makhraj groups / syllable helpers from the on-phone lesson
    generator (one source of truth for our own letter text)."""
    path = os.path.join(ROOT, "app", "tool", "qlgen", "gen_quran_learn.py")
    src = open(path, encoding="utf-8").read()
    src = src[:src.index("# ---- verify")]
    ns = {"__name__": "qlgen"}
    exec(compile(src, path, "exec"), ns)  # noqa: S102 — our own generator, data only
    return ns


QL = _load_qaida_text()
LETTERS, L, G, SLUG = QL["LETTERS"], QL["L"], QL["G"], QL["SLUG"]
bn_syl, en_syl, bn_coda, conj, carrier = QL["bn_syl"], QL["en_syl"], QL["bn_coda"], QL["conj"], QL["carrier"]
FA, KA, DA = "َ", "ِ", "ُ"
FT, KT, DT = "ً", "ٍ", "ٌ"
SK, SH = "ْ", "ّ"
SUP_ALIF, SUB_ALIF, INV_DAMMA = "ٰ", "ٖ", "ٗ"
ORDER = [x[0] for x in LETTERS]
NONJOIN = set("ادذرزو")
T = Q.tanzil()
BN_DIG = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")


def bd(x):
    return str(x).translate(BN_DIG)


def bi(bn, en):
    return {"bn": bn, "en": en}


SURAH = {  # (Bangla name, English name) — names only
    1: ("আল-ফাতিহা", "Al-Fatiha"), 93: ("আদ-দুহা", "Ad-Duha"), 94: ("আশ-শারহ", "Ash-Sharh"),
    95: ("আত-তীন", "At-Tin"), 96: ("আল-আলাক", "Al-Alaq"), 97: ("আল-কদর", "Al-Qadr"),
    98: ("আল-বাইয়্যিনাহ", "Al-Bayyinah"), 99: ("আয-যিলযাল", "Az-Zalzalah"), 100: ("আল-আদিয়াত", "Al-Adiyat"),
    101: ("আল-কারিআহ", "Al-Qari'ah"), 102: ("আত-তাকাছুর", "At-Takathur"), 103: ("আল-আসর", "Al-Asr"),
    104: ("আল-হুমাযাহ", "Al-Humazah"), 105: ("আল-ফীল", "Al-Fil"), 106: ("কুরাইশ", "Quraysh"),
    107: ("আল-মাঊন", "Al-Ma'un"), 108: ("আল-কাওসার", "Al-Kawthar"), 109: ("আল-কাফিরূন", "Al-Kafirun"),
    110: ("আন-নাসর", "An-Nasr"), 111: ("আল-মাসাদ", "Al-Masad"), 112: ("আল-ইখলাস", "Al-Ikhlas"),
    113: ("আল-ফালাক", "Al-Falaq"), 114: ("আন-নাস", "An-Nas"),
}
SEARCH_SURAHS = [1] + list(range(78, 115))
QF_NOTE = "Quran Foundation per-ayah recitation (licensed; needs the owner's QF key)"

# ====================================================================== helpers
_used_ids = set()
USED_WORDS = set()       # every Quran word card target (no card taught twice)


def uid(x):
    if not x:
        return x            # assigned later (drill_unit numbers the extra questions)
    assert x not in _used_ids, x
    _used_ids.add(x)
    return x


def ayah_words(s, a):
    """Words of an ayah, the Bismillah prefix of ayah 1 skipped (index offset)."""
    words = T[(s, a)].split(" ")
    off = 4 if (a == 1 and s not in (1, 9) and len(words) > 4 and words[0].startswith("بِسْمِ")) else 0
    return words, off


def ref_for(s, a, w0=None, w1=None):
    r = {"s": s, "a": a}
    if w0 is not None:
        r["w"] = [w0, w1 if w1 is not None else w0]
    return r


_ENG = {}


def eng(text):
    """Engine output, cached (raises the engine's error again for a bad text)."""
    hit = _ENG.get(text)
    if hit is None:
        try:
            hit = Q.engine_pron(text)
        except Exception as x:  # noqa: BLE001
            hit = x
        _ENG[text] = hit
    if isinstance(hit, Exception):
        raise hit
    return hit


def word_item(iid, s, a, w0, w1=None, rule=None, note=None):
    ref = ref_for(s, a, w0, w1)
    tgt = Q.ref_text(ref)
    USED_WORDS.add(tgt)
    e = eng(tgt)
    lab = Q.RULE_LABELS[rule or "reading"]
    it = {"id": uid(iid), "type": "word", "pos": "q", "target": tgt, "pron_bn": e["bn"],
          "bn": lab[0], "en": lab[1], "quran": ref, "say": tgt, "write_mode": "tiles",
          "audio": {"kind": "qf_ayah", "s": s, "a": a}}
    if rule:
        it["rule"] = rule
    else:
        it["check"] = "pron"
    if note:
        it["note"] = note
    return it


def ayah_item(iid, s, a):
    words, off = ayah_words(s, a)
    ref = ref_for(s, a, off, len(words) - 1) if off else ref_for(s, a)
    tgt = Q.ref_text(ref)
    return {"id": uid(iid), "type": "ayah", "pos": "q", "target": tgt, "pron_bn": eng(tgt)["bn"],
            "quran": ref, "say": tgt, "write_mode": "tiles", "check": "pron",
            "audio": {"kind": "qf_ayah", "s": s, "a": a}}


def letter_name(ch):
    return L[ch][2], L[ch][3]


def find_example(ch, avoid=(), fresh=False):
    """A short Quran word (Fatiha / last 22 surahs) containing the letter
    (``fresh``: not already a word card)."""
    avoid = set(avoid) | (USED_WORDS if fresh else set())
    best = None
    for s in [1] + list(range(114, 92, -1)):
        a = 1
        while (s, a) in T:
            words, off = ayah_words(s, a)
            for i in range(off, len(words)):
                w = words[i]
                if ch not in w or w in avoid or not Q._AR_LETTER.search(w):
                    continue
                n = Q.base_letters(w)
                if n < 2:
                    continue
                try:
                    p = eng(w)["bn"]
                except Exception:  # noqa: BLE001
                    continue
                key = (n, s != 1, s, a, i)
                if best is None or key < best[0]:
                    best = (key, {"target": w, "pron_bn": p, "quran": ref_for(s, a, i)})
            a += 1
    return best[1] if best else None


def letter_item(iid, ch):
    l = L[ch]
    g = G[l[6]]
    forms = {"isolated": ch}
    if ch != "ء":
        forms["final"] = "ـ" + ch
        if ch not in NONJOIN:
            forms["initial"] = ch + "ـ"
            forms["medial"] = "ـ" + ch + "ـ"
    it = {"id": uid(iid), "type": "letter", "pos": "letter", "target": ch, "pron_bn": l[2],
          "bn": f"হরফ {l[2]} — মাখরাজ: {g[0]}", "en": f"Letter {l[3]} — makhraj: {g[1]}",
          "say": l[1], "write_mode": "trace", "forms": forms,
          "note": bi(f"মাখরাজ: {g[0]}। {l[8]}", f"Makhraj: {g[1]}. {l[9]}"),
          "audio": {"kind": "none"}}
    if l[7]:
        it["heavy"] = True
    ex = find_example(ch)
    if ex:
        it["example"] = ex
    return it


POS_NAME = {"initial": ("শব্দের শুরুতে", "at the start of a word"),
            "medial": ("শব্দের মাঝে", "in the middle of a word"),
            "final": ("শব্দের শেষে", "at the end of a word")}


def form_items(prefix, ch):
    l = L[ch]
    out = []
    for pos in ("initial", "medial", "final"):
        if ch == "ء" or (ch in NONJOIN and pos != "final"):
            continue
        tgt = {"initial": ch + "ـ", "medial": "ـ" + ch + "ـ", "final": "ـ" + ch}[pos]
        pb, pe = POS_NAME[pos]
        out.append({"id": uid(f"{prefix}-{SLUG[ch]}-{pos[:3]}"), "type": "letter", "pos": "letter", "target": tgt,
                    "pron_bn": f"{l[2]} ({pb})", "bn": f"{l[2]} — {pb}", "en": f"{l[3]} — {pe}",
                    "say": l[1], "write_mode": "trace", "audio": {"kind": "none"}})
    return out


MARK_NAME = {FA: ("যবর", "fatha"), KA: ("যের", "kasra"), DA: ("পেশ", "damma"),
             FT: ("দুই যবর", "fathatan"), KT: ("দুই যের", "kasratan"), DT: ("দুই পেশ", "dammatan"),
             SK: ("জযম", "sukun"), SH: ("তাশদীদ", "shadda")}


def syl_item(iid, tgt, pron, en_hint, label_bn, label_en, heavy=False, note=None):
    it = {"id": uid(iid), "type": "sound", "pos": "sound", "target": tgt, "pron_bn": pron,
          "bn": f"{pron} — {label_bn}", "en": f"{en_hint} — {label_en}", "say": tgt,
          "write_mode": "trace", "audio": {"kind": "none"}}
    if heavy:
        it["heavy"] = True
    if note:
        it["note"] = note
    return it


SIMPLE_MARKS = set([FA, KA, DA])


def find_words(pred, n, surahs=None, max_letters=5, avoid=()):
    """Short Quran words (whole tokens) matching ``pred(word)`` — first n distinct."""
    out, seen = [], set(avoid) | USED_WORDS
    for s in surahs or ([1] + list(range(114, 92, -1))):
        a = 1
        while (s, a) in T:
            words, off = ayah_words(s, a)
            for i in range(off, len(words)):
                w = words[i]
                if w in seen or not Q._AR_LETTER.search(w) or Q.base_letters(w) > max_letters:
                    continue
                if not pred(w):
                    continue
                try:
                    eng(w)
                except Exception:  # noqa: BLE001
                    continue
                seen.add(w)
                out.append((s, a, i))
                if len(out) >= n:
                    return out
            a += 1
    return out


def marks_of(w):
    return {ch for ch in w if not Q._AR_LETTER.match(ch)}


STOP_RULES = {"waqf", "qalqalah_kubra", "madd_arid", "madd_iwad"}
CROSS_RULES = {"idgham_ghunnah", "idgham_no_ghunnah", "idgham_shafawi", "ikhfa_shafawi", "izhar_shafawi",
               "madd_munfasil", "madd_silah_kubra"}


def find_rule_examples(rule, n, avoid=()):
    """Word windows where the ENGINE shows ``rule`` (and the full ayah too):
    Fatiha + Juz Amma first, the rest of the Quran only when too few."""
    out = _find_rule_examples(rule, n, set(avoid) | USED_WORDS, SEARCH_SURAHS)
    if len(out) < n:
        more = _find_rule_examples(rule, n - len(out), set(avoid) | USED_WORDS | {_win_text(x) for x in out},
                                   [s for s in range(2, 78)])
        out += more
    for x in out:
        USED_WORDS.add(_win_text(x))
    return out


def _win_text(x):
    s, a, i0, i1 = x
    return " ".join(T[(s, a)].split(" ")[i0:i1 + 1])


def _find_rule_examples(rule, n, avoid, surahs):
    cands = []
    seen = set(avoid)
    for s in surahs:
        a = 1
        while (s, a) in T:
            words, off = ayah_words(s, a)
            full_text = " ".join(words[off:])
            try:
                full_rules = set(eng(full_text)["rules"])
            except Exception:  # noqa: BLE001
                a += 1
                continue
            if rule not in full_rules:
                a += 1
                continue
            sizes = (2,) if rule in CROSS_RULES else (1, 2)
            for size in sizes:
                rng = range(len(words) - size, len(words) - size + 1) if rule in STOP_RULES else range(off, len(words) - size + 1)
                for i in rng:
                    if i < off:
                        continue
                    win = words[i:i + size]
                    if any(not Q._AR_LETTER.search(w) for w in win):
                        continue
                    text = " ".join(win)
                    if text in seen:
                        continue
                    try:
                        r = eng(text)
                    except Exception:  # noqa: BLE001
                        continue
                    if rule not in r["rules"]:
                        continue
                    if rule not in STOP_RULES and size == 1:
                        # in-word rule: must still show when the word is followed by the next one
                        if i + 1 < len(words) and Q._AR_LETTER.search(words[i + 1]):
                            try:
                                if rule not in eng(text + " " + words[i + 1])["rules"]:
                                    continue
                            except Exception:  # noqa: BLE001
                                continue
                    if rule in CROSS_RULES and size == 2:
                        try:
                            if rule in eng(win[0])["rules"]:
                                continue  # must come from the meeting of the two words
                        except Exception:  # noqa: BLE001
                            continue
                    letters = Q.base_letters(text)
                    cands.append((letters + (0 if s == 1 or s >= 105 else 6), s, a, i, size, text))
                    seen.add(text)
            a += 1
            if surahs is not SEARCH_SURAHS and len(cands) >= 3 * n:
                break
        if surahs is not SEARCH_SURAHS and len(cands) >= 3 * n:
            break
    cands.sort()
    out, surahs_used = [], {}
    for c in cands:
        if surahs_used.get(c[1], 0) >= 2:
            continue
        surahs_used[c[1]] = surahs_used.get(c[1], 0) + 1
        out.append(c)
        if len(out) >= n:
            break
    if len(out) < n:
        for c in cands:
            if c not in out:
                out.append(c)
            if len(out) >= n:
                break
    return [(s, a, i, i + size - 1) for _k, s, a, i, size, _t in out]


# ---------------------------------------------------------------- exercises
_ex_n = [0]


def mcq(iid, skill, prompt, options, answer, explain):
    assert 2 <= len(options) <= 6 and len(set(options)) == len(options), (iid, options)
    return {"id": uid(iid), "type": "mcq", "skill": skill, "prompt": prompt, "options": options,
            "answer": answer, "explain": explain}


def order_q(iid, skill, prompt, tokens, explain):
    return {"id": uid(iid), "type": "order", "skill": skill, "prompt": prompt, "answer": tokens, "explain": explain}


def tf_q(iid, skill, prompt, answer, explain):
    return {"id": uid(iid), "type": "tf", "skill": skill, "prompt": prompt, "answer": answer, "explain": explain}


def rotate(correct, wrong, k):
    """Options with the right one at position k % n (deterministic)."""
    opts = list(wrong)
    pos = k % (len(opts) + 1)
    opts.insert(pos, correct)
    return opts, pos


def pick_wrong(pool, correct, n, k):
    """n distinct wrong options from pool, deterministic, varied by k."""
    others = []
    for p in pool:
        if p != correct and p not in others:
            others.append(p)
    if not others:
        return []
    start = (k * 7) % len(others)
    rot = others[start:] + others[:start]
    return rot[:n]


def letter_name_q(qid, ch, k, skill="vocab"):
    names = [f"{L[c][2]} / {L[c][3]}" for c in ORDER]
    right = f"{L[ch][2]} / {L[ch][3]}"
    opts, pos = rotate(right, pick_wrong(names, right, 3, k + ORDER.index(ch)), k)
    return mcq(qid, skill, bi(f"এই হরফের নাম কী? {ch}", f"What is this letter called? {ch}"), opts, pos,
               bi(f"{ch} = {L[ch][2]}।", f"{ch} = {L[ch][3]}."))


def makhraj_q(qid, ch, k):
    groups = [f"{G[g][0]} / {G[g][1]}" for g in G]
    g = G[L[ch][6]]
    right = f"{g[0]} / {g[1]}"
    opts, pos = rotate(right, pick_wrong(groups, right, 3, k), k)
    return mcq(qid, "grammar", bi(f"{ch} ({L[ch][2]}) — আওয়াজ কোথা থেকে বের হয় (মাখরাজ)?",
                                  f"{ch} ({L[ch][3]}) — where does its sound come from (makhraj)?"),
               opts, pos, bi(f"{L[ch][2]}-এর মাখরাজ: {g[0]}।", f"The makhraj of {L[ch][3]}: {g[1]}."))


def form_q(qid, ch, k):
    pos_key = "initial" if ch not in NONJOIN else "final"
    tgt = {"initial": ch + "ـ", "final": "ـ" + ch}[pos_key]
    pool = [c + "ـ" for c in ORDER if c not in NONJOIN and c != "ء"] + ["ـ" + c for c in ORDER if c != "ء"]
    wrong = []
    for c in ORDER[(ORDER.index(ch) + 1):] + ORDER:
        cand = (c + "ـ") if (pos_key == "initial" and c not in NONJOIN and c != "ء") else ("ـ" + c if c != "ء" else None)
        if cand and cand != tgt and cand not in wrong and cand in pool:
            wrong.append(cand)
        if len(wrong) == 3:
            break
    opts, pos = rotate(tgt, wrong, k)
    pb, pe = POS_NAME[pos_key]
    return mcq(qid, "reading", bi(f"কোনটি {L[ch][2]}-এর রূপ — {pb}?", f"Which is {L[ch][3]} — {pe}?"), opts, pos,
               bi(f"{L[ch][2]} {pb}: {tgt}", f"{L[ch][3]} {pe}: {tgt}"))


def pron_q(qid, item, pool_items, k, skill="reading"):
    right = item["pron_bn"]
    pool = [p["pron_bn"] for p in pool_items if p["pron_bn"] != right]
    seen = []
    for p in pool:
        if p not in seen:
            seen.append(p)
    opts, pos = rotate(right, pick_wrong(seen, right, 3, k), k)
    return mcq(qid, skill, bi(f"কীভাবে পড়বেন? {item['target']}", f"How is it read? {item['target']}"), opts, pos,
               bi(f"{item['target']} = {right}", f"{item['target']} = {right}"))


def rule_q(qid, item, k):
    labels = [f"{v[0]} / {v[1]}" for kk, v in Q.RULE_LABELS.items() if kk not in ("reading",)]
    lab = Q.RULE_LABELS[item["rule"]]
    right = f"{lab[0]} / {lab[1]}"
    opts, pos = rotate(right, pick_wrong(labels, right, 3, k * 5 + 1), k)
    return mcq(qid, "grammar", bi(f"এখানে কোন তাজবীদ নিয়ম? {item['target']}", f"Which tajweed rule is here? {item['target']}"),
               opts, pos, bi(f"{item['target']}: {lab[0]}।", f"{item['target']}: {lab[1]}."))


# ---------------------------------------------------------------- speaking tasks
def speak_lesson(lid, title, task, checks, model_target, model_bn, model_en, items):
    return {"id": uid(lid), "kind": "speaking", "title": title, "task": task, "checks": checks,
            "model": {"target": model_target, "bn": model_bn, "en": model_en}, "items": items}


def name_checks(chars):
    return [{"any": [L[c][1]], "bn": f"{L[c][2]} বলেছেন", "en": f"You said {L[c][3]}"} for c in chars]


def ayah_check(s, a, words, off):
    text = " ".join(words[off:]) if off else T[(s, a)]
    if off:
        assert Q.is_tanzil_sequence(text)
    return {"any": [text], "all": True, "bn": f"আয়াত {bd(a)} পড়েছেন", "en": f"You read ayah {a}"}


def surah_check(s):
    parts = []
    a = 1
    while (s, a) in T:
        words, off = ayah_words(s, a)
        parts.append(" ".join(words[off:]))
        a += 1
    nb, ne = SURAH[s]
    return {"any": parts, "all": True, "bn": f"সূরা {nb} পুরো পড়েছেন", "en": f"You recited Surah {ne} in full"}


# ====================================================================== Q1
LETTER_GROUPS = [ORDER[0:7], ORDER[7:14], ORDER[14:21], ORDER[21:29]]


def q1():
    units = []
    for gi, chars in enumerate(LETTER_GROUPS):
        u = gi + 1
        p = f"qur-q1-u{u:02d}"
        first, last = chars[0], chars[-1]
        lessons = []
        lessons.append({"id": uid(f"{p}-l01"), "kind": "letters",
                        "title": bi(f"হরফ {first} থেকে {last}", f"Letters {first} to {last}"),
                        "intro": bi("প্রতিটি হরফ বড় করে দেখুন, নাম ও মাখরাজ পড়ুন, আঙুল দিয়ে হরফটা আঁকুন আর নাম জোরে বলুন। "
                                    "আরবি ডান থেকে বাঁয়ে লেখা ও পড়া হয়।",
                                    "Look at each letter, read its name and makhraj, trace it with your finger and say its name "
                                    "aloud. Arabic is written and read from right to left."),
                        "items": [letter_item(f"{p}-{SLUG[c]}", c) for c in chars]})
        forms = []
        for c in chars:
            forms += form_items(f"{p}-f", c)
        lessons.append({"id": uid(f"{p}-l02"), "kind": "letters",
                        "title": bi("হরফের রূপ — শুরু, মাঝে, শেষে", "Letter shapes — start, middle, end"),
                        "intro": bi("শব্দের ভেতরে হরফ পাশের হরফের সাথে জোড়া লাগে, তাই আকার বদলায়। ছোট টান (ـ) দেখায় কোন দিকে জোড়া লাগছে। "
                                    "ا د ذ ر ز و পরের হরফের সাথে জোড়া লাগে না — তাই এদের শুধু শেষের রূপ আছে।",
                                    "Inside a word a letter joins its neighbours, so its shape changes. The small line (ـ) shows "
                                    "where it joins. ا د ذ ر ز و never join the next letter, so they only have an end shape."),
                        "items": forms})
        # makhraj lesson: our own explanation, examples are Quran words that contain the letters
        groups = []
        for c in chars:
            g = L[c][6]
            if g not in groups:
                groups.append(g)
        ex_bn = "; ".join(f"{G[g][0]}: " + " ".join(c for c in chars if L[c][6] == g) for g in groups)
        ex_en = "; ".join(f"{G[g][1]}: " + " ".join(c for c in chars if L[c][6] == g) for g in groups)
        heavy = [c for c in chars if L[c][7]]
        hv_bn = (" মোটা হরফ (মুখ ভরে পড়ুন): " + " ".join(heavy) + "।") if heavy else ""
        hv_en = (" Heavy letters (full mouth): " + " ".join(heavy) + ".") if heavy else ""
        avoid = set()
        ex_items = []
        for c in chars:
            ex = find_example(c, avoid, fresh=True)
            if not ex:
                continue
            avoid.add(ex["target"])
            r = ex["quran"]
            ex_items.append(word_item(f"{p}-w-{SLUG[c]}", r["s"], r["a"], r["w"][0]))
        mk_ex = [makhraj_q(f"{p}-mk-x{i + 1}", c, i) for i, c in enumerate(chars[:4])]
        lessons.append({"id": uid(f"{p}-l03"), "kind": "grammar",
                        "title": bi("মাখরাজ — কোথা থেকে আওয়াজ", "Makhraj — where each sound comes from"),
                        "explain": bi("মাখরাজ মানে হরফের আওয়াজ বের হওয়ার জায়গা। একই জায়গার হরফ পাশাপাশি শিখলে পার্থক্য সহজে ধরা যায়। "
                                      f"এই পাঠের হরফগুলো: {ex_bn}।{hv_bn} নিচের শব্দগুলো কুরআনের (Tanzil উসমানি লেখা) — "
                                      "প্রতিটিতে এই হরফ আছে; হরফটা খুঁজে বের করে পড়ুন।",
                                      "Makhraj is the place a letter's sound comes from. Letters from the same place are easier to "
                                      f"tell apart when learned together. Letters here: {ex_en}.{hv_en} The words below are from the "
                                      "Quran (Tanzil Uthmani text) — each contains one of these letters; find it and read the word."),
                        "items": ex_items, "exercises": mk_ex})
        lessons.append(speak_lesson(
            f"{p}-l04", bi("বলা: হরফের নাম ক্রমে", "Speaking: the letter names in order"),
            bi("মাইক চেপে এই হরফগুলোর নাম ক্রমে জোরে বলুন: " + " ".join(chars),
               "Hold the mic and say these letter names aloud, in order: " + " ".join(chars)),
            name_checks(chars), " ".join(L[c][1] for c in chars),
            " - ".join(L[c][2] for c in chars), " - ".join(L[c][3] for c in chars),
            [syl_item(f"{p}-sp-{SLUG[c]}", carrier(c) + FA if c not in ("ا",) else "أَ", bn_syl(c, "a"), en_syl(c, "a"),
                      "যবর দিয়ে", "with fatha", heavy=L[c][7]) for c in chars[:3]]))
        # unit test: 5 names, 3 makhraj, 2 shapes, 2 alphabet order
        qs = [letter_name_q(f"{p}-t{i + 1:02d}", c, i) for i, c in enumerate(chars[:5])]
        qs += [makhraj_q(f"{p}-t{6 + i:02d}", c, i + 2) for i, c in enumerate(chars[-3:])]
        qs += [form_q(f"{p}-t{9 + i:02d}", c, i + 1) for i, c in enumerate([x for x in chars if x != "ء"][:2])]
        qs.append(order_q(f"{p}-t11", "writing", bi("ক্রমে সাজান (ডান থেকে বাঁয়ে প্রথমটি আগে)", "Put in alphabet order (first one first)"),
                          chars[:4], bi("ক্রম: " + " ".join(chars[:4]), "Order: " + " ".join(chars[:4]))))
        qs.append(order_q(f"{p}-t12", "writing", bi("ক্রমে সাজান", "Put in alphabet order"),
                          chars[-4:], bi("ক্রম: " + " ".join(chars[-4:]), "Order: " + " ".join(chars[-4:]))))
        units.append({"format": "assisto.lp.unit/1", "lang": "qur", "level": "Q1", "unit": u, "id": p, "version": 1,
                      "title": bi(f"হরফ {first}–{last}", f"Letters {first}–{last}"),
                      "can_do": bi(f"{first} থেকে {last} পর্যন্ত হরফ চিনতে, নাম বলতে, আঁকতে ও মাখরাজ বলতে পারি।",
                                   f"I can recognise, name, trace and place (makhraj) the letters {first} to {last}."),
                      "lessons": lessons, "test": {"pass_pct": 70, "questions": qs}})
    # unit 5: joining, similar letters, makharij overview
    p = "qur-q1-u05"
    joins = [("بتث", "ب ت ث"), ("جحخ", "ج ح خ"), ("سشصض", "س ش ص ض"), ("طظعغ", "ط ظ ع غ"),
             ("فقكل", "ف ق ك ل"), ("منهي", "م ن ه ي"), ("ادذرزو", "ا د ذ ر ز و"), ("لا", "ل ا")]
    j_items = []
    for ar, letters in joins:
        cs = letters.split(" ")
        nb = " - ".join(L[c][2] for c in cs)
        ne = " - ".join(L[c][3] for c in cs)
        j_items.append({"id": uid(f"{p}-j-{SLUG[cs[0]]}{'-la' if ar == 'لا' else ''}"), "type": "letter", "pos": "letter",
                        "target": ar, "pron_bn": nb if ar != "لا" else "লাম-আলিফ (লা)",
                        "bn": f"জোড়া: {nb}" if ar != "لا" else "লাম-আলিফ — একসাথে বিশেষ রূপ",
                        "en": f"Joined: {ne}" if ar != "لا" else "Lam-alif — a special joined shape",
                        "say": " ".join(L[c][1] for c in cs),
                        "write_mode": "trace", "audio": {"kind": "none"}})
    sim = [("ب ت ث", "শুধু নুকতা আলাদা: নিচে ১, উপরে ২, উপরে ৩", "Only the dots differ: 1 below, 2 above, 3 above"),
           ("ج ح خ", "নুকতা: ج নিচে, ح নেই, خ উপরে", "Dots: ج below, ح none, خ above"),
           ("د ذ", "ذ-এর উপরে একটি নুকতা", "ذ has one dot above"),
           ("ر ز", "ز-এর উপরে একটি নুকতা", "ز has one dot above"),
           ("س ش", "ش-এর উপরে তিন নুকতা", "ش has three dots above"),
           ("ص ض", "ض-এর উপরে একটি নুকতা", "ض has one dot above"),
           ("ط ظ", "ظ-এর উপরে একটি নুকতা", "ظ has one dot above"),
           ("ع غ", "غ-এর উপরে একটি নুকতা", "غ has one dot above"),
           ("ف ق", "ف-এ উপরে ১, ق-এ উপরে ২ নুকতা", "ف has 1 dot above, ق has 2")]
    s_items = []
    for letters, nb, ne in sim:
        cs = letters.split(" ")
        s_items.append({"id": uid(f"{p}-s-{SLUG[cs[0]]}"), "type": "letter", "pos": "letter", "target": letters,
                        "pron_bn": " - ".join(L[c][2] for c in cs), "bn": nb, "en": ne,
                        "say": " ".join(L[c][1] for c in cs), "write_mode": "trace", "audio": {"kind": "none"}})
    regions = [("jawf", "ا و ي"), ("throat_deep", "ء ه"), ("throat_mid", "ع ح"), ("throat_top", "غ خ"),
               ("tongue_back", "ق ك"), ("tongue_mid", "ج ش ي"), ("tongue_side", "ض"), ("tongue_tip", "ت د ط ث ذ ظ ر ز س ص ل ن"),
               ("lips", "ب م و ف")]
    reg_bn = "; ".join(f"{G[g][0]} — {cs}" for g, cs in regions)
    reg_en = "; ".join(f"{G[g][1]} — {cs}" for g, cs in regions)
    r_items = []
    for g, cs in regions[:6]:
        c = cs.split(" ")[0]
        ex = find_example(c, {it["target"] for it in r_items}, fresh=True)
        r = ex["quran"]
        r_items.append(word_item(f"{p}-r-{g}", r["s"], r["a"], r["w"][0]))
    lessons = [
        {"id": uid(f"{p}-l01"), "kind": "letters", "title": bi("হরফ জোড়া লাগানো", "Joining letters"),
         "intro": bi("এক রকম আকারের হরফ একসাথে শিখুন; জোড়া লাগলে শুরু ও মাঝে লেজ ছোট হয়ে যায়। লাম আর আলিফ মিলে বিশেষ রূপ (لا)।",
                     "Learn letters of one shape together; when joined, tails shrink at the start and in the middle. "
                     "Lam and alif make a special shape (لا)."),
         "items": j_items},
        {"id": uid(f"{p}-l02"), "kind": "grammar", "title": bi("একই রকম দেখতে হরফ", "Letters that look alike"),
         "explain": bi("অনেক হরফের মূল আকার একই — পার্থক্য শুধু নুকতায় (বিন্দু)। পড়ার সময় প্রথমে আকার, তারপর নুকতার সংখ্যা ও জায়গা "
                       "(উপরে না নিচে) দেখুন। ভুল হরফ পড়লে শব্দের মানে বদলে যায়, তাই এখানে তাড়াহুড়ো নয়।",
                       "Many letters share one basic shape and differ only in their dots. When reading, look at the shape "
                       "first, then the number and place of the dots (above or below). A wrong letter changes the word."),
         "items": s_items,
         "exercises": [
             mcq(f"{p}-s-x1", "reading", bi("কোন হরফের নিচে একটি নুকতা?", "Which letter has one dot below?"), ["ت", "ب", "ث"], 1,
                 bi("ب-এর নিচে একটি নুকতা।", "ب has one dot below.")),
             mcq(f"{p}-s-x2", "reading", bi("কোন হরফের উপরে তিন নুকতা?", "Which letter has three dots above?"), ["س", "ش", "ص"], 1,
                 bi("ش-এর উপরে তিন নুকতা।", "ش has three dots above.")),
             mcq(f"{p}-s-x3", "reading", bi("কোনটি খ (খা)?", "Which one is Kha?"), ["ح", "ج", "خ"], 2,
                 bi("خ-এর উপরে একটি নুকতা।", "خ has one dot above.")),
             mcq(f"{p}-s-x4", "reading", bi("কোনটি কাফ নয়, ক্বাফ?", "Which one is Qaf (not Fa)?"), ["ف", "ق"], 1,
                 bi("ق-এর উপরে দুই নুকতা।", "ق has two dots above."))]},
        {"id": uid(f"{p}-l03"), "kind": "grammar", "title": bi("মাখরাজের ৫টি জায়গা", "The five makhraj areas"),
         "explain": bi("আরবি হরফের আওয়াজ পাঁচটি জায়গা থেকে আসে: মুখ ও গলার ফাঁকা জায়গা, গলা, জিহ্বা, দুই ঠোঁট আর নাক (গুন্নাহ)। "
                       f"হরফগুলো জায়গা অনুযায়ী: {reg_bn}। নিজের মুখে জায়গাটা অনুভব করে পড়ুন; শিক্ষকের কাছে শুনে মিলিয়ে নিন।",
                       "Arabic sounds come from five areas: the empty space of mouth and throat, the throat, the tongue, the "
                       f"lips and the nose (ghunnah). Letters by place: {reg_en}. Feel the place in your mouth; check with a teacher."),
         "items": r_items,
         "exercises": [makhraj_q(f"{p}-r-x{i + 1}", c, i) for i, c in enumerate(["ع", "ق", "ض", "ف"])]},
        speak_lesson(f"{p}-l04", bi("বলা: পুরো হরফমালা", "Speaking: the whole alphabet"),
                     bi("মাইক চেপে ا থেকে ي পর্যন্ত সব হরফের নাম ক্রমে বলুন।", "Hold the mic and say all letter names from ا to ي in order."),
                     name_checks(ORDER), " ".join(L[c][1] for c in ORDER),
                     " - ".join(L[c][2] for c in ORDER[:10]) + " …", " - ".join(L[c][3] for c in ORDER[:10]) + " …",
                     [syl_item(f"{p}-sp-{SLUG[c]}", carrier(c) + FA, bn_syl(c, "a"), en_syl(c, "a"), "যবর দিয়ে", "with fatha",
                               heavy=L[c][7]) for c in ("ع", "ق", "ض")]),
    ]
    qs = [letter_name_q(f"{p}-t{i + 1:02d}", c, i) for i, c in enumerate(["ث", "ذ", "ظ", "غ"])]
    qs += [makhraj_q(f"{p}-t{5 + i:02d}", c, i) for i, c in enumerate(["ح", "ش", "م", "ه"])]
    qs += [form_q(f"{p}-t{9 + i:02d}", c, i) for i, c in enumerate(["ع", "ه"])]
    qs.append(mcq(f"{p}-t11", "reading", bi("কোন হরফ পরের হরফের সাথে জোড়া লাগে না?", "Which letter never joins the next one?"),
                  ["ب", "د", "م"], 1, bi("د (দাল) পরের হরফের সাথে জোড়া লাগে না।", "د (Dal) never joins the next letter.")))
    qs.append(order_q(f"{p}-t12", "writing", bi("ক্রমে সাজান", "Put in alphabet order"), ["ك", "ل", "م", "ن"],
                      bi("ক্রম: ك ل م ن", "Order: ك ل م ن")))
    units.append({"format": "assisto.lp.unit/1", "lang": "qur", "level": "Q1", "unit": 5, "id": p, "version": 1,
                  "title": bi("জোড়া, মিল ও মাখরাজ", "Joining, look-alikes and makhraj"),
                  "can_do": bi("জোড়া লাগা হরফ, একই রকম হরফ আলাদা করতে ও পুরো হরফমালা বলতে পারি।",
                               "I can read joined letters, tell look-alike letters apart and say the whole alphabet."),
                  "lessons": lessons, "test": {"pass_pct": 70, "questions": qs}})
    exam = level_exam("Q1", [
        ("chena", "vocab", bi("হরফ চেনা", "Recognising letters"), 15,
         [letter_name_q(f"qur-q1-exam-c{i + 1:02d}", c, i) for i, c in enumerate(ORDER[::2][:10])] +
         [form_q(f"qur-q1-exam-c{11 + i:02d}", c, i) for i, c in enumerate(["ب", "ج", "س", "ع", "ه"])]),
        ("makhraj", "grammar", bi("মাখরাজ", "Makhraj"), 10,
         [makhraj_q(f"qur-q1-exam-m{i + 1:02d}", c, i) for i, c in enumerate(["ء", "ح", "خ", "ق", "ج", "ض", "ت", "ص", "ف", "م"])]),
    ], [("p1", bi("হরফমালা বলুন", "Say the alphabet"), bi("ا থেকে ي পর্যন্ত সব হরফের নাম ক্রমে বলুন।",
                                                            "Say all letter names from ا to ي in order."),
         name_checks(ORDER), " ".join(L[c][1] for c in ORDER)),
        ("p2", bi("মোটা হরফ বলুন", "Say the heavy letters"), bi("সাতটি মোটা হরফের নাম বলুন: خ ص ض غ ط ق ظ",
                                                               "Say the seven heavy letters: خ ص ض غ ط ق ظ"),
         name_checks(list("خصضغطقظ")), " ".join(L[c][1] for c in "خصضغطقظ"))])
    return units, [exam]


def level_exam(level, objective, speaking):
    lv = level.lower()
    mods = []
    for mid, skill, title, minutes, qs in objective:
        half = (len(qs) + 1) // 2
        parts = [{"id": f"{mid}-1", "instructions": bi("প্রতিটি প্রশ্নে সঠিক উত্তর বাছুন।", "Choose the right answer for each question."),
                  "questions": qs[:half]},
                 {"id": f"{mid}-2", "instructions": bi("বাকি প্রশ্নগুলোর উত্তর দিন।", "Answer the remaining questions."),
                  "questions": qs[half:]}]
        mods.append({"id": mid, "skill": skill, "minutes": minutes, "title": title, "parts": parts})
    sp_parts = []
    for pid, title, task, checks, model in speaking:
        sp_parts.append({"id": pid, "instructions": title, "task": task, "checks": checks,
                         "model": {"target": model, "bn": title["bn"], "en": title["en"]}})
    mods.append({"id": "tilawat", "skill": "speaking", "minutes": 10, "title": bi("বলা ও তিলাওয়াত", "Speaking and recitation"),
                 "parts": sp_parts})
    name = {"Q1": ("কায়দা", "Qaida"), "Q2": ("হরকত", "Harakat"), "Q3": ("তাজবীদ", "Tajweed"), "Q4": ("ছোট সূরা", "Short surahs")}[level]
    return {"format": "assisto.lp.exam/1", "id": f"qur-{lv}-exam-1", "lang": "qur", "level": level, "version": 1,
            "title": bi(f"কুরআন শিখি — {name[0]} অনুশীলন যাচাই", f"Quran Shikhi — {name[1]} practice check"),
            "label": bi("প্র্যাকটিস যাচাই — Assisto-র নিজের অনুশীলন, কোনো সনদ বা ইজাযাহ নয়; শিক্ষকের বিকল্প নয়",
                        "Practice exam — Assisto's own practice, not a certificate or ijazah; not a replacement for a teacher"),
            "pass_pct": 70, "modules": mods}


# ====================================================================== Q2
H28 = [c for c in ORDER if c != "ء"]


def harakah_unit():
    p = "qur-q2-u01"
    lessons = []
    intros = {
        FA: ("হরফের উপরে ছোট বাঁকা দাগ = যবর। \"আ\"-কার যোগ হয়: بَ = \"বা\"। খাটো করে, এক মাত্রায় পড়ুন।",
             "A small slanted stroke above = fatha. It adds a short \"a\": بَ = \"ba\". Keep it short (one count)."),
        KA: ("হরফের নিচে ছোট দাগ = যের। \"ই\"-কার যোগ হয়: بِ = \"বি\"।", "A small stroke below = kasra. It adds a short \"i\": بِ = \"bi\"."),
        DA: ("হরফের উপরে ছোট و-এর মতো চিহ্ন = পেশ। \"উ\"-কার: بُ = \"বু\"। ঠোঁট একটু গোল করুন।",
             "A small و-like mark above = damma. It adds a short \"u\": بُ = \"bu\". Round the lips a little."),
    }
    n = 1
    for mark, v, pre in ((FA, "a", "fa"), (KA, "i", "ka"), (DA, "u", "da")):
        mb, me = MARK_NAME[mark]
        for half, chars in enumerate((H28[:14], H28[14:])):
            items = [syl_item(f"{p}-{pre}-{SLUG[c]}", carrier(c) + mark, bn_syl(c, v), en_syl(c, v), mb, me, heavy=L[c][7])
                     for c in chars]
            lessons.append({"id": uid(f"{p}-l{n:02d}"), "kind": "letters",
                            "title": bi(f"{mb} ({'১' if half == 0 else '২'})", f"{me.capitalize()} ({half + 1})"),
                            "intro": bi(*intros[mark]), "items": items})
            n += 1
    words = find_words(lambda w: marks_of(w) <= SIMPLE_MARKS and len(marks_of(w)) >= 1 and Q.base_letters(w) >= 2
                       and all(Q._AR_LETTER.match(ch) or ch in SIMPLE_MARKS for ch in w), 8, max_letters=4)
    w_items = [word_item(f"{p}-w{i + 1}", s, a, i_) for i, (s, a, i_) in enumerate(words)]
    lessons.append({"id": uid(f"{p}-l{n:02d}"), "kind": "grammar", "title": bi("যবর, যের, পেশ — কুরআনের শব্দে", "Fatha, kasra, damma in Quran words"),
                    "explain": bi("তিনটি ছোট স্বরচিহ্ন: যবর (উপরে বাঁকা দাগ) = আ, যের (নিচে দাগ) = ই, পেশ (উপরে ছোট و) = উ। প্রতিটি এক মাত্রা — "
                                  "টেনে পড়বেন না। নিচের শব্দগুলো কুরআনের; আগে হরফে হরফে (হিজ্জে), তারপর একটানা পড়ুন।",
                                  "Three short vowel marks: fatha (stroke above) = a, kasra (stroke below) = i, damma (small و above) = u. "
                                  "Each is one count — do not stretch. The words below are from the Quran; spell first, then read in one go."),
                    "items": w_items,
                    "exercises": [pron_q(f"{p}-w-x{i + 1}", it, w_items, i) for i, it in enumerate(w_items[:4])]})
    n += 1
    lessons.append(speak_lesson(f"{p}-l{n:02d}", bi("বলা: যবর-যের-পেশ", "Speaking: fatha, kasra, damma"),
                                bi("মাইক চেপে এই হরফগুলো যবর দিয়ে পড়ুন: " + " ".join(H28[:6]),
                                   "Hold the mic and read these letters with fatha: " + " ".join(H28[:6])),
                                [{"any": [carrier(c) + FA], "bn": f"{bn_syl(c, 'a')} বলেছেন", "en": f"You said {en_syl(c, 'a')}"} for c in H28[1:6]],
                                " ".join(carrier(c) + FA for c in H28[1:4]),
                                " - ".join(bn_syl(c, "a") for c in H28[1:6]), " - ".join(en_syl(c, "a") for c in H28[1:6]),
                                [syl_item(f"{p}-sp-{SLUG[c]}", carrier(c) + mk, bn_syl(c, v), en_syl(c, v), *MARK_NAME[mk])
                                 for c, mk, v in (("ب", KA, "i"), ("ت", DA, "u"), ("ج", FA, "a"))]))
    syls = [it for les in lessons for it in les["items"] if it["type"] == "sound"]
    qs = [pron_q(f"{p}-t{i + 1:02d}", it, syls, i) for i, it in enumerate(syls[::11][:8])]
    qs += [mcq(f"{p}-t09", "grammar", bi("কোন চিহ্ন \"ই\"-এর আওয়াজ দেয়?", "Which mark gives an \"i\" sound?"), ["ـَ", "ـِ", "ـُ"], 1,
               bi("যের ( ـِ ) = ই।", "Kasra ( ـِ ) = i.")),
           mcq(f"{p}-t10", "grammar", bi("যবর কোথায় বসে?", "Where is the fatha written?"), ["হরফের উপরে / above the letter", "হরফের নিচে / below the letter"], 0,
               bi("যবর হরফের উপরে।", "Fatha is written above the letter.")),
           tf_q(f"{p}-t11", "grammar", bi("যবর-যের-পেশ দুই মাত্রা টেনে পড়তে হয়।", "Fatha, kasra and damma are stretched to two counts."), False,
                bi("না — এরা এক মাত্রা, খাটো।", "No — they are one count, short.")),
           order_q(f"{p}-t12", "writing", bi("যবর, যের, পেশ ক্রমে সাজান", "Order: fatha, kasra, damma"), ["بَ", "بِ", "بُ"],
                   bi("بَ বা, بِ বি, بُ বু", "بَ ba, بِ bi, بُ bu"))]
    return unit_doc("Q2", 1, p, bi("যবর, যের, পেশ", "Fatha, kasra, damma"),
                    bi("ছোট তিন স্বরচিহ্ন দিয়ে সব হরফ পড়তে পারি।", "I can read every letter with the three short vowels."), lessons, qs)


def unit_doc(level, n, p, title, can_do, lessons, qs):
    assert len(qs) >= 12, (p, len(qs))
    return {"format": "assisto.lp.unit/1", "lang": "qur", "level": level, "unit": n, "id": p, "version": 1,
            "title": title, "can_do": can_do, "lessons": lessons, "test": {"pass_pct": 70, "questions": qs}}


def drill_unit(level, n, title, can_do, drill_lessons, words_spec, speak_spec, extra_qs):
    """Generic Q2 unit: drill lessons (sounds) + Quran word lesson + speaking + unit test."""
    p = f"qur-{level.lower()}-u{n:02d}"
    lessons = []
    k = 1
    for title_l, intro, items in drill_lessons:
        lessons.append({"id": uid(f"{p}-l{k:02d}"), "kind": "letters", "title": title_l, "intro": intro,
                        "items": [dict(it, id=uid(f"{p}-{it['id']}")) for it in items]})
        k += 1
    w_title, w_explain, words = words_spec
    w_items = [word_item(f"{p}-w{i + 1}", s, a, *(i_ if isinstance(i_, tuple) else (i_,)), rule=rule)
               for i, (s, a, i_, rule) in enumerate(words)]
    lessons.append({"id": uid(f"{p}-l{k:02d}"), "kind": "grammar", "title": w_title, "explain": w_explain, "items": w_items,
                    "exercises": [pron_q(f"{p}-w-x{i + 1}", it, w_items, i) for i, it in enumerate(w_items[:4])]})
    k += 1
    s_title, s_task, s_items = speak_spec
    checks = [{"any": [it["target"]], "bn": f"{it['pron_bn']} বলেছেন", "en": f"You said {it['target']}"} for it in s_items[:5]]
    lessons.append(speak_lesson(f"{p}-l{k:02d}", s_title, s_task, checks, " ".join(it["target"] for it in s_items[:3]),
                                " - ".join(it["pron_bn"] for it in s_items[:5]), " - ".join(it.get("en", "").split(" — ")[0] for it in s_items[:5]),
                                [dict(it, id=uid(f"{p}-sp{i + 1}")) for i, it in enumerate(s_items[:3])]))
    drills = [it for les in lessons for it in les["items"] if it["type"] == "sound"]
    qs = [pron_q(f"{p}-t{i + 1:02d}", it, drills, i) for i, it in enumerate(drills[::max(1, len(drills) // 6)][:6])]
    qs += [pron_q(f"{p}-t{7 + i:02d}", it, w_items, i + 1) for i, it in enumerate(w_items[:2])]
    for i, q in enumerate(extra_qs):
        q["id"] = uid(f"{p}-t{9 + i:02d}")
        qs.append(q)
    return unit_doc(level, n, p, title, can_do, lessons, qs)


def _syl(iid, c, mark, pron, en_hint, heavy=None, note=None):
    mb, me = MARK_NAME.get(mark, ("", ""))
    return {"id": iid, "type": "sound", "pos": "sound", "target": carrier(c) + mark if len(mark) == 1 else mark,
            "pron_bn": pron, "bn": f"{pron} — {mb}", "en": f"{en_hint} — {me}", "say": carrier(c) + mark,
            "write_mode": "trace", "audio": {"kind": "none"}, **({"heavy": True} if (L[c][7] if heavy is None else heavy) else {}),
            **({"note": note} if note else {})}


def raw_syl(iid, tgt, pron, en_hint, lab_bn, lab_en, heavy=False, note=None):
    it = {"id": iid, "type": "sound", "pos": "sound", "target": tgt, "pron_bn": pron, "bn": f"{pron} — {lab_bn}",
          "en": f"{en_hint} — {lab_en}", "say": tgt, "write_mode": "trace", "audio": {"kind": "none"}}
    if heavy:
        it["heavy"] = True
    if note:
        it["note"] = note
    return it


def q2():
    units = [harakah_unit()]
    T14a = ["ب", "ت", "ج", "د", "ر", "س", "ص", "ط", "ف", "ق", "ك", "ل", "م", "ن"]
    T14b = ["ث", "ح", "خ", "ذ", "ز", "ش", "ض", "ظ", "ع", "غ", "و", "ه", "ي", "ء"]
    tan = lambda mark, v, pre, chars: [_syl(f"{pre}-{SLUG[c]}", c, mark, bn_syl(c, v) + "ন", en_syl(c, v) + "n") for c in chars]  # noqa: E731
    w_tan = find_words(lambda w: bool(marks_of(w) & {FT, KT, DT}) and SH not in w and Q.base_letters(w) >= 2, 8, max_letters=5)
    units.append(drill_unit("Q2", 2, bi("তানবীন (দুই যবর, দুই যের, দুই পেশ)", "Tanween (double vowels)"),
                            bi("তানবীনওয়ালা হরফ ও শব্দ \"ন\"-এর আওয়াজসহ পড়তে পারি।", "I can read letters and words with tanween (the extra n)."),
                            [(bi("দুই যবর ( ـً )", "Fathatan ( ـً )"), bi("দুই যবর = যবর + \"ন\": بً = \"বান\"। এই \"ন\" লেখা থাকে না, কিন্তু পড়া হয়।",
                                                                      "Two fathas = fatha + \"n\": بً = \"ban\". The n is not written but read."),
                              tan(FT, "a", "ft", T14a)),
                             (bi("দুই যের ( ـٍ )", "Kasratan ( ـٍ )"), bi("দুই যের = \"ইন\": بٍ = \"বিন\"।", "Two kasras = \"in\": بٍ = \"bin\"."),
                              tan(KT, "i", "kt", T14b)),
                             (bi("দুই পেশ ( ـٌ )", "Dammatan ( ـٌ )"), bi("দুই পেশ = \"উন\": بٌ = \"বুন\"।", "Two dammas = \"un\": بٌ = \"bun\"."),
                              tan(DT, "u", "dt", T14a))],
                            (bi("তানবীন — কুরআনের শব্দে", "Tanween in Quran words"),
                             bi("শব্দের শেষে দুই যবর/যের/পেশ থাকলে শেষে একটা \"ন\" যোগ হয় (আন/ইন/উন)। আয়াতের শেষে থামলে দুই যবর \"আ\" টেনে, দুই যের/পেশ "
                                "জযম হয়ে থামে — উচ্চারণ লাইনে সেটাই দেখানো।",
                                "Double vowels at the end of a word add an \"n\" (an/in/un). When you stop at the end, fathatan becomes a "
                                "long \"a\" and kasratan/dammatan become a sukun — the pronunciation line shows that."),
                             [(s, a, i, None) for s, a, i in w_tan]),
                            (bi("বলা: তানবীন", "Speaking: tanween"), bi("মাইক চেপে এই তিনটি তানবীন পড়ুন।", "Hold the mic and read these tanween drills."),
                             tan(FT, "a", "sx", ["ب", "ت", "ج"])),
                            [mcq("", "grammar", bi("بً কীভাবে পড়বেন?", "How is بً read?"), ["বা", "বান", "বিন"], 1, bi("দুই যবর = আন: বান।", "Fathatan = an: ban.")),
                             mcq("", "grammar", bi("কোনটি দুই পেশ?", "Which is dammatan?"), ["ـٌ", "ـً", "ـٍ"], 0, bi("ـٌ = দুই পেশ।", "ـٌ = dammatan.")),
                             tf_q("", "grammar", bi("তানবীনের \"ন\" আলাদা হরফ হয়ে লেখা থাকে।", "The n of tanween is written as a separate letter."), False,
                                  bi("না — শুধু চিহ্ন দিয়ে বোঝানো হয়।", "No — only the double mark shows it.")),
                             order_q("", "writing", bi("সাজান: আন, ইন, উন", "Order: an, in, un"), ["بً", "بٍ", "بٌ"], bi("بً বান, بٍ বিন, بٌ বুন", "بً ban, بٍ bin, بٌ bun"))]))
    QALQ = set("قطبجد")
    SK_CH = ["ب", "ت", "ج", "د", "ر", "س", "ش", "ف", "ق", "ك", "ل", "م", "ن", "ه"]
    sk = [raw_syl(f"sk-{SLUG[c]}", "أَ" + c + SK, "আ" + bn_coda(c), "a" + L[c][5], "জযম", "sukun", heavy=L[c][7],
                  note=bi("কলকলা হরফ: জযম থাকলে আওয়াজ একটু ধাক্কা দিয়ে ছাড়ুন।", "Qalqalah letter: with a sukun, release it with a slight bounce.")
                  if c in QALQ else None) for c in SK_CH]
    sk2 = [raw_syl(f"sk2-{SLUG[c]}-{v}", p_ + c + SK, ind + bn_coda(c), lat + L[c][5], "জযম", "sukun", heavy=L[c][7])
           for c in ("ب", "م", "ن", "ل") for v, p_, ind, lat in (("i", "إِ", "ই", "i"), ("u", "أُ", "উ", "u"))]
    w_sk = find_words(lambda w: SK in w and not (marks_of(w) - SIMPLE_MARKS - {SK}) and Q.base_letters(w) >= 2, 8, max_letters=4)
    units.append(drill_unit("Q2", 3, bi("জযম (সুকুন)", "Sukun"), bi("জযমওয়ালা হরফ আগের হরফের সাথে মিলিয়ে পড়তে পারি।",
                                                                  "I can close a syllable with a sukun letter."),
                            [(bi("জযম ( ـْ ) — যবরের পরে", "Sukun after fatha"),
                              bi("হরফের উপরে ছোট গোল চিহ্ন = জযম। ঐ হরফে স্বর নেই — আগের হরফের সাথে মিলে থেমে যায়: أَبْ = \"আব্\"।",
                                 "A small circle above = sukun. The letter has no vowel; it closes the syllable before it: أَبْ = \"ab\"."), sk),
                             (bi("জযম — যের ও পেশের পরে", "Sukun after kasra and damma"),
                              bi("যের বা পেশের পরেও জযম একইভাবে থামায়: إِبْ = \"ইব্\", أُبْ = \"উব্\"।",
                                 "After a kasra or damma a sukun closes the syllable the same way: إِبْ = \"ib\", أُبْ = \"ub\"."), sk2)],
                            (bi("জযম — কুরআনের শব্দে", "Sukun in Quran words"),
                             bi("জযম মানে থেমে যাওয়া: জযমওয়ালা হরফ আগের হরফের স্বরের সাথে মিলে এক অক্ষর হয়। ق ط ب ج د-এ জযম থাকলে "
                                "হালকা ধাক্কা (কলকলা)। নিচের শব্দগুলো কুরআনের — আগে হিজ্জে, তারপর একটানা পড়ুন।",
                                "Sukun means a stop: the letter joins the vowel before it into one syllable. On ق ط ب ج د a sukun gives a "
                                "slight bounce (qalqalah). The words below are from the Quran — spell, then read in one go."),
                             [(s, a, i, None) for s, a, i in w_sk]),
                            (bi("বলা: জযম", "Speaking: sukun"), bi("মাইক চেপে এই জযমের অনুশীলনগুলো পড়ুন।", "Hold the mic and read these sukun drills."),
                             [raw_syl(f"sx-{SLUG[c]}", "أَ" + c + SK, "আ" + bn_coda(c), "a" + L[c][5], "জযম", "sukun") for c in ("ل", "م", "ن")]),
                            [mcq("", "grammar", bi("জযম দেখতে কেমন?", "What does a sukun look like?"),
                                 ["ছোট গোল চিহ্ন / a small circle", "ছোট বাঁকা দাগ / a slanted stroke", "ছোট w / a small w"], 0,
                                 bi("জযম = উপরে ছোট গোল চিহ্ন।", "Sukun = a small circle above.")),
                             mcq("", "grammar", bi("কোন হরফে জযম থাকলে কলকলা হয়?", "Which letter bounces (qalqalah) with a sukun?"), ["م", "د", "س"], 1,
                                 bi("ق ط ب ج د — কলকলার হরফ।", "ق ط ب ج د are the qalqalah letters.")),
                             tf_q("", "grammar", bi("জযমওয়ালা হরফে নিজের কোনো স্বর থাকে না।", "A letter with sukun has no vowel of its own."), True,
                                  bi("ঠিক — আগের হরফের সাথে মিলে থামে।", "Right — it closes the syllable before it.")),
                             order_q("", "writing", bi("সাজান: আব্, ইব্, উব্", "Order: ab, ib, ub"), ["أَبْ", "إِبْ", "أُبْ"],
                                     bi("أَبْ আব্, إِبْ ইব্, أُبْ উব্", "أَبْ ab, إِبْ ib, أُبْ ub"))]))
    SH_CH = ["ب", "ت", "ج", "د", "س", "ش", "ف", "ك", "ل", "م", "ن", "ق"]
    gh_note = bi("গুন্নাহ: نّ ও مّ-এ নাক দিয়ে দুই মাত্রা গুনগুন করুন।", "Ghunnah: hum through the nose for two counts on نّ and مّ.")
    sh1 = [raw_syl(f"sh-{SLUG[c]}", "أَ" + c + SH + FA, "আ" + conj(c) + "া", "a" + L[c][5] * 2 + "a", "তাশদীদ", "shadda",
                   heavy=L[c][7], note=gh_note if c in "من" else None) for c in SH_CH]
    sh2 = [raw_syl(f"sh3-{SLUG[c]}-{v}", p_ + c + SH + m, ind + conj(c) + mat, lat + L[c][5] * 2 + v, "তাশদীদ", "shadda",
                   note=gh_note if c in "من" else None)
           for c in ("ب", "ل", "م", "ن") for v, p_, m, ind, mat, lat in
           (("a", "أَ", FA, "আ", "া", "a"), ("i", "إِ", KA, "ই", "ি", "i"), ("u", "أُ", DA, "উ", "ু", "u"))]
    w_sh = find_words(lambda w: SH in w and "ٱ" not in w and not (marks_of(w) - SIMPLE_MARKS - {SH, SK}) and Q.base_letters(w) >= 2, 8, max_letters=4)
    units.append(drill_unit("Q2", 4, bi("তাশদীদ", "Shadda"), bi("তাশদীদওয়ালা হরফ দুবার পড়তে ও নূন-মীমে গুন্নাহ করতে পারি।",
                                                              "I can double a shadda letter and hum the ghunnah on nun and mim."),
                            [(bi("তাশদীদ ( ـّ ) — যবরের সাথে", "Shadda with fatha"),
                              bi("ছোট w-এর মতো চিহ্ন = তাশদীদ। হরফটা দুবার পড়া হয় — প্রথমবার জযম দিয়ে আগের হরফের সাথে, তারপর নিজের স্বরে: أَبَّ = \"আব্বা\"।",
                                 "A small w-like mark = shadda. The letter is read twice — closing the syllable before, then with its own vowel: أَبَّ = \"abba\"."), sh1),
                             (bi("তাশদীদ — তিন স্বরের সাথে", "Shadda with each vowel"),
                              bi("তাশদীদের সাথে যবর, যের, পেশ। نّ ও مّ-এ গুন্নাহ (নাকের আওয়াজ) মনে রাখুন।",
                                 "Shadda with fatha, kasra and damma. Remember the ghunnah on نّ and مّ."), sh2)],
                            (bi("তাশদীদ — কুরআনের শব্দে", "Shadda in Quran words"),
                             bi("তাশদীদ মানে হরফ দুবার: একবার আগের অক্ষর বন্ধ করে, একবার নিজের স্বরে। نّ ও مّ-এ সবসময় দুই মাত্রা গুন্নাহ। "
                                "নিচের শব্দগুলো কুরআনের — উচ্চারণ লাইনে দ্বিত্ব (যেমন ব্ব) দেখুন।",
                                "Shadda means the letter twice: once closing the syllable before, once with its vowel. نّ and مّ always "
                                "carry a two-count ghunnah. The words below are from the Quran — see the doubled letter in the pronunciation."),
                             [(s, a, i, None) for s, a, i in w_sh]),
                            (bi("বলা: তাশদীদ", "Speaking: shadda"), bi("মাইক চেপে এই তাশদীদের অনুশীলনগুলো পড়ুন।", "Hold the mic and read these shadda drills."),
                             [raw_syl(f"sx-{SLUG[c]}", "أَ" + c + SH + FA, "আ" + conj(c) + "া", "a" + L[c][5] * 2 + "a", "তাশদীদ", "shadda") for c in ("ب", "م", "ن")]),
                            [mcq("", "grammar", bi("তাশদীদওয়ালা হরফ কতবার পড়া হয়?", "How many times is a shadda letter read?"), ["১ / 1", "২ / 2", "৩ / 3"], 1,
                                 bi("দুবার।", "Twice.")),
                             mcq("", "grammar", bi("কোন হরফে তাশদীদ থাকলে গুন্নাহ হয়?", "Which doubled letter has ghunnah?"), ["ل", "ن", "ب"], 1,
                                 bi("نّ ও مّ-এ গুন্নাহ।", "نّ and مّ have ghunnah.")),
                             tf_q("", "grammar", bi("গুন্নাহ দুই মাত্রা।", "Ghunnah lasts two counts."), True, bi("ঠিক।", "Right.")),
                             order_q("", "writing", bi("সাজান: আব্বা, ইব্বি, উব্বু", "Order: abba, ibbi, ubbu"), ["أَبَّ", "إِبِّ", "أُبُّ"],
                                     bi("أَبَّ আব্বা, إِبِّ ইব্বি, أُبُّ উব্বু", "أَبَّ abba, إِبِّ ibbi, أُبُّ ubbu"))]))
    MA = ["ب", "ت", "ج", "د", "ر", "س", "ق", "ك", "ل", "م", "ن", "ه"]
    ma = [raw_syl(f"ma-{SLUG[c]}", c + FA + "ا", bn_syl(c, "a", True) + "-", en_syl(c, "a", True), "মাদ্দ আলিফ, ২ মাত্রা", "madd alif, 2 counts",
                  heavy=L[c][7]) for c in MA]
    miu = []
    for c in ["ب", "ت", "ج", "ل", "م", "ن"]:
        miu.append(raw_syl(f"mi-{SLUG[c]}", c + KA + "ي", bn_syl(c, "i", True) + "-", en_syl(c, "i", True), "মাদ্দ ইয়া, ২ মাত্রা", "madd ya, 2 counts"))
        miu.append(raw_syl(f"mu-{SLUG[c]}", c + DA + "و", bn_syl(c, "u", True) + "-", en_syl(c, "u", True), "মাদ্দ ওয়াও, ২ মাত্রা", "madd waw, 2 counts"))
    st = []
    for c in ["ب", "ت", "ل", "م", "ن", "ه"]:
        st.append(raw_syl(f"sa-{SLUG[c]}", c + SUP_ALIF, bn_syl(c, "a", True) + "-", en_syl(c, "a", True), "খাড়া যবর", "standing fatha"))
        st.append(raw_syl(f"si-{SLUG[c]}", c + SUB_ALIF, bn_syl(c, "i", True) + "-", en_syl(c, "i", True), "খাড়া যের", "standing kasra"))
        st.append(raw_syl(f"su-{SLUG[c]}", c + INV_DAMMA, bn_syl(c, "u", True) + "-", en_syl(c, "u", True), "উল্টা পেশ", "inverted damma"))
    leen = []
    for c in ["ب", "خ", "ق", "ل", "م", "ع"]:
        leen.append(raw_syl(f"ly-{SLUG[c]}", c + FA + "ي" + SK, bn_syl(c, "a") + "ই", en_syl(c, "a") + "y", "লীন", "leen", heavy=L[c][7]))
        leen.append(raw_syl(f"lw-{SLUG[c]}", c + FA + "و" + SK, bn_syl(c, "a") + "ও", en_syl(c, "a") + "w", "লীন", "leen", heavy=L[c][7]))
    w_madd = find_rule_examples("madd_muttasil", 2) + find_rule_examples("madd_lazim", 2) + find_rule_examples("madd_tabii", 4)
    units.append(drill_unit("Q2", 5, bi("মাদ্দ (টেনে পড়া)", "Madd (lengthening)"),
                            bi("মাদ্দের হরফ, খাড়া চিহ্ন ও লীন ঠিক মাত্রায় পড়তে পারি।", "I can stretch madd letters and marks to the right length."),
                            [(bi("মাদ্দ — আলিফ দিয়ে", "Madd with alif"),
                              bi("যবরের পরে খালি আলিফ থাকলে \"আ\" দুই মাত্রা টেনে পড়ুন (এক মাত্রা ≈ একটা আঙুল খোলার সময়): بَا = \"বা-\"।",
                                 "An empty alif after a fatha stretches the \"a\" to two counts (one count ≈ opening one finger): بَا = \"baa\"."), ma),
                             (bi("মাদ্দ — ي ও و দিয়ে", "Madd with ي and و"),
                              bi("যেরের পরে জযমহীন ي = \"ঈ\" টানা; পেশের পরে জযমহীন و = \"ঊ\" টানা — দুই মাত্রা।",
                                 "An unmarked ي after a kasra = long \"ee\"; an unmarked و after a damma = long \"oo\" — two counts."), miu),
                             (bi("খাড়া যবর, খাড়া যের, উল্টা পেশ", "Standing fatha, kasra, inverted damma"),
                              bi("কুরআনে ছোট খাড়া আলিফ ( ـٰ ), খাড়া যের ( ـٖ ) ও উল্টা পেশ ( ـٗ ) দেখা যায় — এগুলোও দুই মাত্রা টেনে পড়া হয়।",
                                 "The Quran uses a small standing alif ( ـٰ ), a standing kasra ( ـٖ ) and an inverted damma ( ـٗ ) — each is stretched to two counts."), st),
                             (bi("লীন — নরম আওয়াজ", "Leen — the soft sound"),
                              bi("যবরের পরে জযমওয়ালা ي বা و = নরম, দ্রুত \"আই\" / \"আও\"; টানবেন না (থামার সময় ছাড়া)।",
                                 "A ي or و with sukun after a fatha = a soft, quick \"ay\" / \"aw\"; do not stretch it (except when stopping)."), leen)],
                            (bi("মাদ্দ — কুরআনের শব্দে (২, ৪–৫, ৬ মাত্রা)", "Madd in Quran words (2, 4-5, 6 counts)"),
                             bi("স্বাভাবিক মাদ্দ ২ মাত্রা। মাদ্দের হরফের পরে একই শব্দে হামযা এলে (মুত্তাসিল) ৪–৫ মাত্রা; মাদ্দের পরে তাশদীদ/জযম এলে (লাযিম) ৬ মাত্রা। "
                                "উচ্চারণ লাইনে প্রতি ২ মাত্রায় একটি ড্যাশ (-) — যেমন \"--\" = ৪ মাত্রা।",
                                "A natural madd is 2 counts. A hamza after the madd letter in the same word (muttasil) makes it 4-5 counts; "
                                "a shadda/sukun after it (lazim) makes 6. The pronunciation line shows one dash (-) per 2 counts."),
                             [(s, a, (i0, i1), r) for (s, a, i0, i1), r in zip(w_madd, ["madd_muttasil"] * 2 + ["madd_lazim"] * 2 + ["madd_tabii"] * 4)]),
                            (bi("বলা: মাদ্দ", "Speaking: madd"), bi("মাইক চেপে টেনে পড়ুন।", "Hold the mic and read with the stretch."),
                             [raw_syl(f"sx-{SLUG[c]}", c + FA + "ا", bn_syl(c, "a", True) + "-", en_syl(c, "a", True), "মাদ্দ", "madd") for c in ("ب", "ت", "ن")]),
                            [mcq("", "grammar", bi("স্বাভাবিক মাদ্দ কত মাত্রা?", "How long is a natural madd?"), ["১", "২", "৬"], 1, bi("২ মাত্রা।", "2 counts.")),
                             mcq("", "grammar", bi("মাদ্দে লাযিম কত মাত্রা?", "How long is madd lazim?"), ["২", "৪", "৬"], 2, bi("৬ মাত্রা।", "6 counts.")),
                             tf_q("", "grammar", bi("লীন (بَيْ) অনেক টেনে পড়তে হয়।", "Leen (بَيْ) is stretched long."), False,
                                  bi("না — নরম ও দ্রুত, শুধু থামার সময় টানা যায়।", "No — soft and quick; only stretched when stopping.")),
                             order_q("", "writing", bi("সাজান: বা-, বী-, বূ-", "Order: baa, bee, boo"), ["بَا", "بِي", "بُو"],
                                     bi("بَا বা-, بِي বী-, بُو বূ-", "بَا baa, بِي bee, بُو boo"))]))
    # unit 6: words & alif-lam (moon/sun), Allah, reading longer words
    p = "qur-q2-u06"
    moon = find_rule_examples("lam_qamariyya", 5)
    sun = find_rule_examples("lam_shamsiyya", 5, avoid=())
    jal = find_rule_examples("lam_jalala_tafkhim", 2) + find_rule_examples("lam_jalala_tarqiq", 2)
    m_items = [word_item(f"{p}-m{i + 1}", s, a, i0, i1, rule="lam_qamariyya") for i, (s, a, i0, i1) in enumerate(moon)]
    s_items = [word_item(f"{p}-s{i + 1}", s, a, i0, i1, rule="lam_shamsiyya") for i, (s, a, i0, i1) in enumerate(sun)]
    j_items = [word_item(f"{p}-j{i + 1}", s, a, i0, i1, rule=r) for i, ((s, a, i0, i1), r) in
               enumerate(zip(jal, ["lam_jalala_tafkhim"] * 2 + ["lam_jalala_tarqiq"] * 2))]
    long_w = find_words(lambda w: Q.base_letters(w) >= 4 and "ۢ" not in w and "ۭ" not in w, 8, max_letters=6,
                        avoid={it["target"] for it in m_items + s_items + j_items})
    lw_items = [word_item(f"{p}-r{i + 1}", s, a, i_) for i, (s, a, i_) in enumerate(long_w)]
    lessons = [
        {"id": uid(f"{p}-l01"), "kind": "grammar", "title": bi("চাঁদের হরফ — ٱلْ পড়া হয়", "Moon letters — the ٱلْ is read"),
         "explain": bi("ٱلْ (আলিফ-লাম) এর পরে ١٤টি \"চাঁদের হরফ\" (ا ب ج ح خ ع غ ف ق ك م و ه ي) এলে লাম জযমসহ পড়া হয়: \"আল্\"। "
                       "শুরুর ٱ (হামযাতুল ওয়াসল) শব্দ দিয়ে শুরু করলে \"আ\", আগের শব্দের সাথে মিলিয়ে পড়লে পড়া হয় না।".replace("١٤", "১৪"),
                       "After ٱلْ (alif-lam), before the 14 \"moon letters\" (ا ب ج ح خ ع غ ف ق ك م و ه ي) the lam is read with a sukun: "
                       "\"al\". The opening ٱ (hamzat al-wasl) is read \"a\" when you start with the word and silent when joined."),
         "items": m_items, "exercises": [rule_q(f"{p}-m-x{i + 1}", it, i) for i, it in enumerate(m_items[:3])]},
        {"id": uid(f"{p}-l02"), "kind": "grammar", "title": bi("সূর্যের হরফ — ل পড়া হয় না", "Sun letters — the ل is silent"),
         "explain": bi("ٱلْ-এর পরে বাকি ১৪টি \"সূর্যের হরফ\" (ت ث د ذ ر ز س ش ص ض ط ظ ل ن) এলে লাম পড়া হয় না; পরের হরফে তাশদীদ — দুবার পড়ুন: "
                       "ٱلنَّاسِ = \"আন্নাস\"।",
                       "Before the other 14 \"sun letters\" (ت ث د ذ ر ز س ش ص ض ط ظ ل ن) the lam is silent and the next letter "
                       "has a shadda — read it twice: ٱلنَّاسِ = \"an-naas\"."),
         "items": s_items, "exercises": [rule_q(f"{p}-s-x{i + 1}", it, i + 1) for i, it in enumerate(s_items[:3])]},
        {"id": uid(f"{p}-l03"), "kind": "grammar", "title": bi("আল্লাহ শব্দের লাম", "The lam of the word Allah"),
         "explain": bi("\"আল্লাহ\" শব্দের লাম আগে যবর বা পেশ থাকলে (বা শব্দ দিয়ে শুরু করলে) মোটা — মুখ ভরে; আগে যের থাকলে চিকন। "
                       "উচ্চারণ লাইন একই থাকে, তাই এখানে শোনা ও শিক্ষকের কাছে মিলিয়ে নেওয়া জরুরি।",
                       "The lam of \"Allah\" is heavy (full mouth) after a fatha or damma, or when you start with the word; it is "
                       "light after a kasra. The Bangla line looks the same, so listening and checking with a teacher matters here."),
         "items": j_items, "exercises": [rule_q(f"{p}-j-x{i + 1}", it, i + 2) for i, it in enumerate(j_items[:3])]},
        {"id": uid(f"{p}-l04"), "kind": "grammar", "title": bi("লম্বা শব্দ পড়া", "Reading longer words"),
         "explain": bi("এখন সব চিহ্ন মিলিয়ে লম্বা শব্দ: আগে হরফে হরফে (হিজ্জে), তারপর অক্ষরে অক্ষরে, শেষে একটানা। শব্দের শেষে থামলে শেষ স্বর বাদ "
                       "দিয়ে জযম করে থামুন — উচ্চারণ লাইনে সেটাই দেখানো।",
                       "Now longer words with every mark: spell letter by letter, then syllable by syllable, then in one go. When you "
                       "stop on a word, drop its last vowel and end with a sukun — the pronunciation line shows that."),
         "items": lw_items, "exercises": [pron_q(f"{p}-r-x{i + 1}", it, lw_items, i) for i, it in enumerate(lw_items[:4])]},
        speak_lesson(f"{p}-l05", bi("বলা: আলিফ-লাম", "Speaking: alif-lam"),
                     bi("মাইক চেপে এই শব্দগুলো পড়ুন।", "Hold the mic and read these words."),
                     [{"any": [it["target"]], "bn": f"{it['pron_bn']} পড়েছেন", "en": f"You read {it['target']}"} for it in (m_items[:2] + s_items[:2])],
                     " · ".join(it["target"] for it in m_items[:1] + s_items[:1]),
                     " - ".join(it["pron_bn"] for it in m_items[:1] + s_items[:1]), "Moon and sun letter words",
                     [word_item(f"{p}-sp{i + 1}", s_, a_, i0_, i1_, rule=r_) for i, ((s_, a_, i0_, i1_), r_) in
                      enumerate(zip(find_rule_examples("lam_qamariyya", 1) + find_rule_examples("lam_shamsiyya", 1),
                                    ["lam_qamariyya", "lam_shamsiyya"]))]),
    ]
    qs = [rule_q(f"{p}-t{i + 1:02d}", it, i) for i, it in enumerate(m_items[3:5] + s_items[3:5] + j_items[:2])]
    qs += [pron_q(f"{p}-t{7 + i:02d}", it, lw_items, i) for i, it in enumerate(lw_items[4:8])]
    qs += [mcq(f"{p}-t11", "grammar", bi("কোনটি চাঁদের হরফ?", "Which is a moon letter?"), ["ن", "ق", "س"], 1, bi("ق চাঁদের হরফ।", "ق is a moon letter.")),
           order_q(f"{p}-t12", "writing", bi("আয়াতের শব্দগুলো ক্রমে সাজান (১:২)", "Put the words of 1:2 in order"), T[(1, 2)].split(" "),
                   bi("ঠিক ক্রম: " + T[(1, 2)], "Right order: " + T[(1, 2)]))]
    units.append(unit_doc("Q2", 6, p, bi("শব্দ ও আলিফ-লাম", "Words and alif-lam"),
                          bi("আলিফ-লাম, আল্লাহ শব্দ ও লম্বা কুরআনি শব্দ পড়তে পারি।", "I can read alif-lam, the word Allah and longer Quran words."),
                          lessons, qs))
    pool = [it for u in units for les in u["lessons"] for it in les["items"] if it["type"] == "word"]
    exam = level_exam("Q2", [
        ("pora", "reading", bi("শব্দ পড়া", "Reading words"), 15, [pron_q(f"qur-q2-exam-p{i + 1:02d}", it, pool, i) for i, it in enumerate(pool[1::4][:15])]),
        ("chinho", "grammar", bi("চিহ্ন চেনা", "Knowing the marks"), 10, [
            mcq(f"qur-q2-exam-c{i + 1:02d}", "grammar", bi(f"কোন চিহ্ন: {mb}?", f"Which mark is {me}?"), opts, ans,
                bi(f"{mb} = {opts[ans]}", f"{me} = {opts[ans]}"))
            for i, (mb, me, opts, ans) in enumerate([
                ("যবর", "fatha", ["ـَ", "ـِ", "ـُ"], 0), ("যের", "kasra", ["ـَ", "ـِ", "ـُ"], 1), ("পেশ", "damma", ["ـِ", "ـُ", "ـَ"], 1),
                ("দুই যবর", "fathatan", ["ـٌ", "ـٍ", "ـً"], 2), ("দুই যের", "kasratan", ["ـٍ", "ـً", "ـٌ"], 0),
                ("দুই পেশ", "dammatan", ["ـً", "ـٌ", "ـٍ"], 1), ("জযম", "sukun", ["ـّ", "ـْ", "ـٰ"], 1),
                ("তাশদীদ", "shadda", ["ـّ", "ـْ", "ـٓ"], 0), ("খাড়া যবর", "standing fatha", ["ـٖ", "ـٰ", "ـٗ"], 1),
                ("মাদ্দ চিহ্ন", "maddah", ["ـٓ", "ـّ", "ـْ"], 0)])]),
    ], [("p1", bi("কুরআনের শব্দ পড়ুন", "Read Quran words"), bi("পর্দার শব্দগুলো একটানা পড়ুন।", "Read the words on the screen in one go."),
         [{"any": [it["target"]], "bn": f"{it['pron_bn']} পড়েছেন", "en": f"You read {it['target']}"} for it in pool[:5]],
         " · ".join(it["target"] for it in pool[:3])),
        ("p2", bi("আলিফ-লাম পড়ুন", "Read alif-lam words"), bi("চাঁদ ও সূর্যের হরফের শব্দ পড়ুন।", "Read the moon and sun letter words."),
         [{"any": [it["target"]], "bn": f"{it['pron_bn']} পড়েছেন", "en": f"You read {it['target']}"} for it in m_items[:2] + s_items[:2]],
         " · ".join(it["target"] for it in m_items[:1] + s_items[:1]))])
    return units, [exam]


# ====================================================================== Q3
TAJWEED = [
    (1, bi("নূন সাকিন ও তানবীন", "Nun sakinah and tanween"),
     bi("নূন সাকিন ও তানবীনের চার নিয়ম ঠিকভাবে পড়তে পারি।", "I can apply the four rules of nun sakinah and tanween."),
     [("izhar", "ইযহার", "Izhar",
       "জযমওয়ালা ن বা তানবীনের পরে গলার ছয় হরফ (ء ه ع ح غ خ) এলে ن পরিষ্কার পড়ুন — গুন্নাহ ছাড়া, আটকে না রেখে।",
       "When a ن with sukun or a tanween is followed by one of the six throat letters (ء ه ع ح غ خ), read the ن clearly — no ghunnah."),
      ("idgham_ghunnah", "ইদগাম গুন্নাহসহ", "Idgham with ghunnah",
       "পরের শব্দে ي ن م و এলে ن পরের হরফে মিশে যায় আর নাকে দুই মাত্রা গুন্নাহ হয়।",
       "Before ي ن م و in the next word the ن merges into that letter with a two-count ghunnah."),
      ("idgham_no_ghunnah", "ইদগাম গুন্নাহ ছাড়া", "Idgham without ghunnah",
       "পরের শব্দে ل বা ر এলে ن পুরো মিশে যায়, কোনো গুন্নাহ নেই: لّ / رّ দুবার।",
       "Before ل or ر in the next word the ن merges completely with no ghunnah: the ل / ر is doubled."),
      ("iqlab", "ইকলাব", "Iqlab",
       "ن সাকিন বা তানবীনের পরে ب এলে ن-কে \"ম\" পড়ুন, ঠোঁট আলতো বন্ধ রেখে দুই মাত্রা গুন্নাহ। কুরআনে ছোট م চিহ্ন দেখা যায়।",
       "Before ب the ن is read as \"m\" with lightly closed lips and a two-count ghunnah. The Quran shows a small م sign."),
      ("ikhfa", "ইখফা", "Ikhfa",
       "বাকি ১৫ হরফের আগে ن নাকে লুকিয়ে পড়ুন — জিহ্বা পরের হরফের জায়গার দিকে, দুই মাত্রা গুন্নাহ।",
       "Before the other 15 letters the ن is hidden in the nose — tongue moving to the next letter's place, two-count ghunnah.")]),
    (2, bi("মীম সাকিন ও গুন্নাহ", "Mim sakinah and ghunnah"),
     bi("মীম সাকিনের তিন নিয়ম ও গুন্নাহ ঠিক মাত্রায় পড়তে পারি।", "I can apply the three mim rules and a two-count ghunnah."),
     [("izhar_shafawi", "ইযহার শাফাবি", "Izhar shafawi",
       "জযমওয়ালা م-এর পরে ب ও م ছাড়া অন্য হরফ এলে م পরিষ্কার — ঠোঁট বন্ধ করে খুলুন, গুন্নাহ লম্বা নয়।",
       "After a م with sukun, before any letter except ب and م, read the م clearly — close and open the lips, no long ghunnah."),
      ("idgham_shafawi", "ইদগাম শাফাবি", "Idgham shafawi",
       "م সাকিনের পরে م এলে দুটো মিশে এক তাশদীদওয়ালা م, দুই মাত্রা গুন্নাহ।",
       "A م with sukun followed by م merges into one doubled م with a two-count ghunnah."),
      ("ikhfa_shafawi", "ইখফা শাফাবি", "Ikhfa shafawi",
       "م সাকিনের পরে ب এলে ঠোঁট আলতো ছুঁয়ে م লুকিয়ে দুই মাত্রা গুন্নাহ।",
       "A م with sukun before ب is hidden with the lips lightly touching, two-count ghunnah."),
      ("ghunnah", "গুন্নাহ", "Ghunnah",
       "تشديদওয়ালা ن ও م (نّ مّ) পড়ার সময় নাক দিয়ে দুই মাত্রা গুনগুন আওয়াজ।".replace("تشديদ", "তাশদীদ"),
       "On a doubled ن or م (نّ مّ) hold a nasal hum for two counts.")]),
    (3, bi("কলকলা ও লাম", "Qalqalah and lam"),
     bi("কলকলা এবং লামের নিয়ম (চাঁদ-সূর্য, আল্লাহ) পড়তে পারি।", "I can read qalqalah and the lam rules (moon/sun, Allah)."),
     [("qalqalah", "কলকলা (ছোট)", "Qalqalah (minor)",
       "ق ط ب ج د-এ শব্দের মাঝে জযম থাকলে আওয়াজ হালকা ধাক্কা দিয়ে ছাড়ুন — প্রতিধ্বনির মতো, স্বর যোগ না করে।",
       "When ق ط ب ج د carry a sukun inside a word, release them with a slight bounce — like an echo, without adding a vowel."),
      ("qalqalah_kubra", "কলকলা (বড়)", "Qalqalah (major)",
       "আয়াতের শেষে ق ط ب ج د-এ থামলে ধাক্কা আরও স্পষ্ট।",
       "When you stop on ق ط ب ج د at the end of an ayah the bounce is stronger."),
      ("lam_qamariyya", "চাঁদের হরফ", "Moon letters",
       "ٱلْ-এর পরে চাঁদের হরফ এলে লাম জযমসহ পড়া হয়।", "Before a moon letter the lam of ٱلْ is read with a sukun."),
      ("lam_shamsiyya", "সূর্যের হরফ", "Sun letters",
       "ٱلْ-এর পরে সূর্যের হরফ এলে লাম পড়া হয় না; পরের হরফে তাশদীদ।", "Before a sun letter the lam is silent and the next letter is doubled."),
      ("lam_jalala_tafkhim", "আল্লাহ — মোটা লাম", "Allah — heavy lam",
       "আল্লাহ শব্দের আগে যবর/পেশ থাকলে বা শব্দ দিয়ে শুরু করলে লাম মোটা — মুখ ভরে।",
       "After a fatha/damma, or when starting with the word, the lam of Allah is heavy — full mouth."),
      ("lam_jalala_tarqiq", "আল্লাহ — চিকন লাম", "Allah — light lam",
       "আল্লাহ শব্দের আগে যের থাকলে লাম চিকন।", "After a kasra the lam of Allah is light.")]),
    (4, bi("র — মোটা ও চিকন", "Ra — heavy and light"),
     bi("কখন র মোটা, কখন চিকন — চিনে পড়তে পারি।", "I can tell when ra is heavy and when it is light."),
     [("ra_tafkhim", "মোটা র", "Heavy ra",
       "ر-এ যবর বা পেশ থাকলে, বা জযমওয়ালা ر-এর আগে যবর/পেশ থাকলে র মোটা — জিহ্বার পেছনটা উঁচু, মুখ ভরে।",
       "Ra is heavy with a fatha or damma, or when a ر with sukun follows a fatha/damma — back of the tongue raised, full mouth."),
      ("ra_tarqiq", "চিকন র", "Light ra",
       "ر-এ যের থাকলে, বা জযমওয়ালা ر-এর আগে যের থাকলে (পরে মোটা হরফ না এলে) র চিকন।",
       "Ra is light with a kasra, or when a ر with sukun follows a kasra (and no heavy letter comes after)."),
      ("madd_leen", "লীন", "Leen",
       "যবরের পরে জযমওয়ালা و বা ي — নরম \"আও/আই\"; থামলে ২–৬ মাত্রা টানা যায়।",
       "A و or ي with sukun after a fatha — a soft aw/ay; when stopping it may be stretched 2-6 counts.")]),
    (5, bi("মাদ্দের প্রকার", "Kinds of madd"),
     bi("মাদ্দের প্রকার চিনে ঠিক মাত্রা টানতে পারি।", "I can tell the kinds of madd and stretch them correctly."),
     [("madd_tabii", "মাদ্দে তাবঈ", "Madd tabii",
       "মাদ্দের হরফের (ا و ي) পরে হামযা বা জযম না থাকলে স্বাভাবিক টান — ঠিক ২ মাত্রা।",
       "A madd letter (ا و ي) with no hamza or sukun after it — the natural stretch, exactly 2 counts."),
      ("madd_muttasil", "মাদ্দে মুত্তাসিল", "Madd muttasil",
       "মাদ্দের হরফের পরে একই শব্দে হামযা — ৪ বা ৫ মাত্রা (বাধ্যতামূলক)।",
       "A hamza after the madd letter in the same word — 4 or 5 counts (required)."),
      ("madd_munfasil", "মাদ্দে মুনফাসিল", "Madd munfasil",
       "শব্দের শেষে মাদ্দের হরফ, পরের শব্দের শুরুতে হামযা — ৪ বা ৫ মাত্রা (হাফস)।",
       "A madd letter at the end of a word and a hamza at the start of the next — 4 or 5 counts (Hafs)."),
      ("madd_lazim", "মাদ্দে লাযিম", "Madd lazim",
       "মাদ্দের হরফের পরে তাশদীদ বা স্থায়ী জযম — সবসময় ৬ মাত্রা।",
       "A shadda or fixed sukun after the madd letter — always 6 counts."),
      ("madd_arid", "মাদ্দে আরিদ", "Madd arid",
       "আয়াতের শেষে থামার কারণে মাদ্দের পরে জযম আসে — ২, ৪ বা ৬ মাত্রা (একই তিলাওয়াতে একই রাখুন)।",
       "Stopping at the end of an ayah puts a sukun after the madd letter — 2, 4 or 6 counts (keep it the same in one recitation)."),
      ("madd_silah_sughra", "ছোট সিলাহ", "Small silah",
       "দুই স্বরের মাঝের সর্বনাম هُ/هِ (هُۥ هِۦ) — ২ মাত্রা টানা।",
       "The pronoun هُ/هِ between two vowels (هُۥ هِۦ) — stretched 2 counts.")]),
    (6, bi("থামা (ওয়াকফ)", "Stopping (waqf)"),
     bi("আয়াতের শেষে ও চিহ্ন দেখে ঠিকভাবে থামতে পারি।", "I can stop correctly at ayah ends and at the stop signs."),
     [("waqf", "থামা", "Stopping",
       "থামার সময় শেষ হরফের স্বর বাদ দিয়ে জযম করুন; ة থাকলে \"হ\" করে থামুন। ছোট চিহ্ন: ۘ ও ۗ থামুন, ۖ ও ۚ চালিয়ে যেতে পারেন।",
       "When stopping, drop the last vowel and end on a sukun; a ة becomes \"h\". Small signs: stop at ۘ and ۗ; at ۖ and ۚ you may continue."),
      ("madd_iwad", "দুই যবরে থামা", "Stopping on fathatan",
       "দুই যবরে থামলে \"ন\" বাদ দিয়ে \"আ\" ২ মাত্রা টেনে থামুন।",
       "Stopping on fathatan drops the n and stretches \"a\" for 2 counts."),
      ("qalqalah_kubra", "থামায় কলকলা", "Bounce when stopping",
       "থামার হরফ ق ط ب ج د হলে বড় কলকলা দিয়ে থামুন।", "If the stopping letter is ق ط ب ج د, stop with the strong bounce."),
      ("madd_arid", "থামায় মাদ্দ", "Madd when stopping",
       "থামার আগের হরফ মাদ্দের হলে ২/৪/৬ মাত্রা টানুন।", "If the letter before the stop is a madd letter, stretch 2/4/6 counts.")]),
]


def q3():
    units = []
    used = set()
    for n, title, can_do, rules in TAJWEED:
        p = f"qur-q3-u{n:02d}"
        lessons = []
        all_items = []
        for k, (rule, rb, re_, eb, ee) in enumerate(rules):
            exs = find_rule_examples(rule, 5, avoid=used)
            items = []
            for j, (s, a, i0, i1) in enumerate(exs):
                it = word_item(f"{p}-{rule.replace('_', '')}{j + 1}", s, a, i0, i1, rule=rule)
                used.add(it["target"])
                items.append(it)
            assert len(items) >= 3, (rule, len(items))
            all_items += items
            lessons.append({"id": uid(f"{p}-l{k + 1:02d}"), "kind": "grammar", "title": bi(rb, re_),
                            "explain": bi(eb + " নিচের উদাহরণগুলো কুরআনের (Tanzil উসমানি লেখা); প্রতিটিতে নিয়মটি নিয়মভিত্তিক উচ্চারণ ইঞ্জিন "
                                          "নিজে খুঁজে পেয়েছে। শুনে, পড়ে, তারপর নিয়মের নাম বলুন।",
                                          ee + " The examples below are from the Quran (Tanzil Uthmani text); the rule-based pronunciation "
                                          "engine itself found the rule in each one. Listen, read, then name the rule."),
                            "items": items,
                            "exercises": [rule_q(f"{p}-{rule.replace('_', '')}-x{i + 1}", it, i + k) for i, it in enumerate(items[:2])] +
                                         [pron_q(f"{p}-{rule.replace('_', '')}-px", items[2], all_items, k)]})
        sp = all_items[:4]
        lessons.append(speak_lesson(f"{p}-l{len(rules) + 1:02d}", bi("বলা: নিয়ম মেনে পড়া", "Speaking: read with the rules"),
                                    bi("মাইক চেপে এই উদাহরণগুলো নিয়ম মেনে পড়ুন।", "Hold the mic and read these examples applying the rules."),
                                    [{"any": [it["target"]], "bn": f"{it['pron_bn']} পড়েছেন", "en": f"You read {it['target']}"} for it in sp],
                                    " · ".join(it["target"] for it in sp[:2]), " - ".join(it["pron_bn"] for it in sp[:2]),
                                    "Read with the tajweed rules",
                                    [word_item(f"{p}-sp{i + 1}", s_, a_, i0_, i1_, rule=rules[0][0])
                                     for i, (s_, a_, i0_, i1_) in enumerate(find_rule_examples(rules[0][0], 2))]))
        qs = []
        pick = [items for items in [[it for it in all_items if it["rule"] == r[0]] for r in rules]]
        flat = []
        for j in range(5):
            for lst in pick:
                if j < len(lst):
                    flat.append(lst[j])
        for i, it in enumerate(flat[:8]):
            qs.append(rule_q(f"{p}-t{i + 1:02d}", it, i))
        for i, it in enumerate(flat[8:10] or flat[:2]):
            qs.append(pron_q(f"{p}-t{9 + i:02d}", it, all_items, i, skill="reading"))
        r0 = rules[0]
        qs.append(tf_q(f"{p}-t11", "reading", bi(f"\"{r0[1]}\" নিয়মটি এই ইউনিটে শেখা হয়েছে।", f"\"{r0[2]}\" was taught in this unit."), True,
                       bi(f"{r0[1]}: {r0[3][:60]}…", f"{r0[2]}: {r0[4][:60]}…")))
        w = flat[0]["target"].split(" ")
        if len(w) >= 3:
            qs.append(order_q(f"{p}-t12", "writing", bi("শব্দগুলো ঠিক ক্রমে সাজান", "Put the words in order"), w,
                              bi("ঠিক ক্রম: " + flat[0]["target"], "Right order: " + flat[0]["target"])))
        else:
            ayah = flat[0]["quran"]
            words, off = ayah_words(ayah["s"], ayah["a"])
            toks = [x for x in words[off:] if Q._AR_LETTER.search(x)][:4]
            qs.append(order_q(f"{p}-t12", "writing", bi("আয়াতের শব্দগুলো ক্রমে সাজান", "Put the ayah's words in order"), toks,
                              bi("ঠিক ক্রম: " + " ".join(toks), "Right order: " + " ".join(toks))))
        units.append(unit_doc("Q3", n, p, title, can_do, lessons, qs))
    pool = [it for u in units for les in u["lessons"] for it in les["items"]]
    exam = level_exam("Q3", [
        ("niyom", "grammar", bi("নিয়ম চেনা", "Naming the rule"), 15, [rule_q(f"qur-q3-exam-n{i + 1:02d}", it, i) for i, it in enumerate(pool[2::5][:15])]),
        ("pora", "reading", bi("নিয়ম মেনে পড়া", "Reading with the rules"), 10,
         [pron_q(f"qur-q3-exam-p{i + 1:02d}", it, pool, i) for i, it in enumerate(pool[3::7][:10])]),
    ], [("p1", bi("নূন সাকিন ও তানবীন", "Nun sakinah and tanween"), bi("পর্দার উদাহরণগুলো নিয়ম মেনে পড়ুন।", "Read the examples on screen with the rules."),
         [{"any": [it["target"]], "bn": f"{it['pron_bn']} পড়েছেন", "en": f"You read {it['target']}"} for it in units[0]["lessons"][0]["items"][:2] + units[0]["lessons"][4]["items"][:2]],
         units[0]["lessons"][0]["items"][0]["target"]),
        ("p2", bi("মাদ্দ ও থামা", "Madd and stopping"), bi("পর্দার উদাহরণগুলো ঠিক মাত্রায় পড়ুন।", "Read the examples on screen with the right length."),
         [{"any": [it["target"]], "bn": f"{it['pron_bn']} পড়েছেন", "en": f"You read {it['target']}"} for it in units[4]["lessons"][0]["items"][:2] + units[4]["lessons"][3]["items"][:2]],
         units[4]["lessons"][0]["items"][0]["target"])])
    return units, [exam]


# ====================================================================== Q4
Q4_UNITS = [
    (1, [1, 112, 113, 114], bi("আল-ফাতিহা ও তিন কুল", "Al-Fatiha and the three Quls")),
    (2, [111, 110, 109, 108], bi("আল-মাসাদ থেকে আল-কাওসার", "Al-Masad to Al-Kawthar")),
    (3, [107, 106, 105, 104], bi("আল-মাঊন থেকে আল-হুমাযাহ", "Al-Ma'un to Al-Humazah")),
    (4, [103, 102, 101, 100], bi("আল-আসর থেকে আল-আদিয়াত", "Al-Asr to Al-Adiyat")),
    (5, [99, 98, 97], bi("আয-যিলযাল থেকে আল-কদর", "Az-Zalzalah to Al-Qadr")),
    (6, [96, 95, 94, 93], bi("আল-আলাক থেকে আদ-দুহা", "Al-Alaq to Ad-Duha")),
]


def q4():
    units = []
    for n, surahs, title in Q4_UNITS:
        p = f"qur-q4-u{n:02d}"
        lessons = []
        all_items = []
        for k, s in enumerate(surahs):
            items = []
            a = 1
            while (s, a) in T:
                items.append(ayah_item(f"{p}-s{s}a{a}", s, a))
                a += 1
            all_items += items
            nb, ne = SURAH[s]
            bism = ("সূরার আগে বিসমিল্লাহ পড়ুন (সূরা আত-তাওবা ছাড়া)। " if s != 1 else "আল-ফাতিহার প্রথম আয়াতই বিসমিল্লাহ। ")
            bism_en = ("Read the Bismillah before the surah (except At-Tawbah). " if s != 1 else "In Al-Fatiha the Bismillah is ayah 1. ")
            lessons.append({"id": uid(f"{p}-l{k + 1:02d}"), "kind": "ayat",
                            "title": bi(f"সূরা {nb} ({bd(s)})", f"Surah {ne} ({s})"),
                            "intro": bi(bism + "প্রতিটি আয়াত শুনুন (লাইসেন্সপ্রাপ্ত তিলাওয়াত), ধীরে পড়ুন, শব্দগুলো সাজিয়ে আয়াতটা বানান, তারপর জোরে পড়ুন। "
                                        "অর্থ QuranEnc-এর লাইসেন্সপ্রাপ্ত অনুবাদ থেকে হুবহু দেখানো হয়।",
                                        bism_en + "Listen to each ayah (licensed recitation), read slowly, build the ayah from its words, then "
                                        "read it aloud. The meaning is shown verbatim from QuranEnc's licensed translations."),
                            "items": items,
                            "exercises": next_ayah_qs(f"{p}-s{s}", s, items)})
        checks = [surah_check(s) for s in surahs]
        lessons.append(speak_lesson(f"{p}-l{len(surahs) + 1:02d}", bi("পূর্ণ তিলাওয়াত অনুশীলন", "Full recitation practice"),
                                    bi("মাইক চেপে এই ইউনিটের সূরাগুলো শুরু থেকে শেষ পর্যন্ত তিলাওয়াত করুন (দেখে বা মুখস্থ)। প্রতিটি সূরার কমপক্ষে ৭০% হরফ মিলতে হবে।",
                                       "Hold the mic and recite this unit's surahs from start to end (reading or from memory). At least 70% "
                                       "of each surah's letters must match."),
                                    checks, all_items[0]["target"], all_items[0]["pron_bn"], f"Surah {SURAH[surahs[0]][1]}, ayah 1",
                                    [ayah_item(f"{p}-rc{i + 1}", s, 1) for i, s in enumerate(surahs[:2])]))
        qs = []
        for i, s in enumerate(surahs):
            qs += next_ayah_qs(f"{p}-t{i}", s, [it for it in all_items if it["quran"]["s"] == s], test=True)[:2]
        qs += [surah_q(f"{p}-ts{i + 1}", it, surahs, i) for i, it in enumerate(all_items[1::5][:3])]
        for i, it in enumerate([x for x in all_items if 3 <= len(x["target"].split(" ")) <= 8][:3]):
            toks = [w for w in Q.tiles(it)]
            qs.append(order_q(f"{p}-to{i + 1}", "writing", bi("আয়াতের শব্দগুলো ঠিক ক্রমে সাজান", "Put the ayah's words in order"), toks,
                              bi("ঠিক ক্রম: " + it["target"], "Right order: " + it["target"])))
        units.append(unit_doc("Q4", n, p, bi(title["bn"], title["en"]),
                              bi("এই সূরাগুলো দেখে শুদ্ধভাবে পড়তে ও ক্রম মনে রাখতে পারি।", "I can read these surahs correctly and remember their order."),
                              lessons, qs[:14]))
    pool = [it for u in units for les in u["lessons"] for it in les["items"] if it["type"] == "ayah"]
    hifz = []
    for i, s in enumerate([1, 112, 113, 114, 108, 103, 110, 105, 106, 107, 109, 111, 97, 95, 94]):
        hifz += next_ayah_qs(f"qur-q4-exam-h{i + 1:02d}", s, [it for it in pool if it["quran"]["s"] == s], test=True)[:1]
    order_items = [it for it in pool if 3 <= len(Q.tiles(it)) <= 7][:10]
    tartib = [order_q(f"qur-q4-exam-o{i + 1:02d}", "writing", bi("আয়াতের শব্দগুলো ঠিক ক্রমে সাজান", "Put the ayah's words in order"),
                      Q.tiles(it), bi("ঠিক ক্রম: " + it["target"], "Right order: " + it["target"])) for i, it in enumerate(order_items)]
    exam = level_exam("Q4", [
        ("hifz", "reading", bi("পরের আয়াত", "The next ayah"), 15, hifz),
        ("tartib", "writing", bi("আয়াত সাজানো", "Building ayat"), 10, tartib),
    ], [("p1", bi("আল-ফাতিহা তিলাওয়াত", "Recite Al-Fatiha"), bi("আল-ফাতিহা শুরু থেকে শেষ পর্যন্ত তিলাওয়াত করুন।", "Recite Al-Fatiha from start to end."),
         [surah_check(1)], T[(1, 1)]),
        ("p2", bi("তিন কুল তিলাওয়াত", "Recite the three Quls"), bi("আল-ইখলাস, আল-ফালাক ও আন-নাস তিলাওয়াত করুন।", "Recite Al-Ikhlas, Al-Falaq and An-Nas."),
         [surah_check(112), surah_check(113), surah_check(114)], pool[7]["target"])])
    return units, [exam]


def next_ayah_qs(prefix, s, items, test=False):
    uniq = {}
    for it in items:
        uniq.setdefault(it["quran"]["a"], it)
    items = [uniq[a] for a in sorted(uniq)]
    out = []
    for i in range(len(items) - 1):
        cur, nxt = items[i], items[i + 1]
        wrong = [it["target"] for it in items if it["target"] not in (cur["target"], nxt["target"])][:2]
        if len(wrong) < 1:
            continue
        opts, pos = rotate(nxt["target"], wrong, i)
        out.append(mcq(f"{prefix}-n{i + 1}{'t' if test else ''}", "reading",
                       bi(f"পরের আয়াত কোনটি? {cur['target']}", f"Which ayah comes next? {cur['target']}"), opts, pos,
                       bi(f"পরের আয়াত: {nxt['target']}", f"Next: {nxt['target']}")))
        if not test and len(out) >= 3:
            break
    return out


def surah_q(qid, item, surahs, k):
    names = [f"{SURAH[s][0]} / {SURAH[s][1]}" for s in surahs]
    right = f"{SURAH[item['quran']['s']][0]} / {SURAH[item['quran']['s']][1]}"
    wrong = [x for x in names if x != right][:3]
    opts, pos = rotate(right, wrong, k)
    return mcq(qid, "vocab", bi(f"এই আয়াত কোন সূরার? {item['target']}", f"Which surah is this ayah from? {item['target']}"), opts, pos,
               bi(f"সূরা {SURAH[item['quran']['s']][0]}।", f"Surah {SURAH[item['quran']['s']][1]}."))


# ====================================================================== course.json
def course_json():
    letter_tips = [{"id": c, "match": c, "bn": f"{L[c][2]}: {L[c][8]}", "en": f"{L[c][3]}: {L[c][9]}"} for c in ORDER if c not in "اء"]
    return {
        "format": "assisto.lp.course/1", "lang": "qur", "version": 1,
        "name": {"bn": "কুরআন শিখি", "en": "Quran Shikhi"},
        "scale": "QURAN", "script": "arabic", "rtl": True, "free": True, "ads": False,
        "stt_locale": "ar-SA", "tts_locale": "ar-SA",
        "levels": ["Q1", "Q2", "Q3", "Q4"],
        "level_names": {"Q1": bi("কায়দা — হরফ, রূপ, মাখরাজ", "Qaida — letters, shapes, makhraj"),
                        "Q2": bi("হরকত ও পড়ার চিহ্ন", "Harakat and reading marks"),
                        "Q3": bi("তাজবীদ", "Tajweed"),
                        "Q4": bi("ছোট সূরা ও পূর্ণ তিলাওয়াত", "Short surahs and full recitation")},
        "authoring": {"source": "original + Tanzil", "author": "assisto-quranshikhi", "created": "2026-12-24",
                      "generator": "tools/quranshikhi/gen_course.py",
                      "note": "Explanations, letter names, makhraj notes, tests and practice checks are Assisto's own writing; only the "
                              "ORDER follows the Noorani Qaida method (no book page copied). Every Quran word/ayah is copied byte for byte "
                              "from the Tanzil Quran Text (Uthmani 1.1, CC BY 3.0); no Quran meaning is written in this course — the app "
                              "shows QuranEnc's licensed translations verbatim. No AI wrote or changed any Quran text."},
        "sources": {"quran_text": Q.TANZIL_LABEL, "quran_text_sha256": Q.TANZIL_SHA256,
                    "meaning_bn": "QuranEnc.com — Bengali, Abu Bakr Zakaria (verbatim, publisher + version shown)",
                    "meaning_en": "QuranEnc.com — English, Saheeh International (verbatim, publisher + version shown)",
                    "pronunciation": "Assisto rule-based Bangla pronunciation with tajweed (core/quran_pron.py) — under review"},
        "pron_review": Q.PRON_REVIEW, "speak_note": Q.SPEAK_NOTE,
        "practice_label": {"en": "Practice course by Assisto — not a certificate or ijazah, and not a replacement for a qualified teacher.",
                           "bn": "Assisto-র অনুশীলন কোর্স — কোনো সনদ বা ইজাযাহ নয়, যোগ্য শিক্ষকের বিকল্পও নয়।"},
        "audio": {"engine": "licensed_recitation", "slow_rate": 0.6,
                  "ayah": QF_NOTE,
                  "licence_en": "Quran words and ayat: the Quran Foundation per-ayah recitation (licensed through the owner's QF developer key; "
                                "streamed, never stored longer than the QF terms allow); slow = the same recitation played at 0.6x speed. "
                                "Letters and syllables: no audio yet — no openly licensed Qaida recording was found, and a machine voice "
                                "is not used for Quran letters (owner action: a licensed qari recording).",
                  "licence_bn": "কুরআনের শব্দ ও আয়াত: Quran Foundation-এর প্রতি-আয়াত তিলাওয়াত (মালিকের QF কী দিয়ে লাইসেন্সকৃত; শুধু বাজানো, QF-এর শর্তের বেশি "
                                "রাখা হয় না); ধীর = একই তিলাওয়াত ০.৬ গতিতে। হরফ ও অক্ষর: এখনো অডিও নেই — খোলা লাইসেন্সের কায়দা রেকর্ডিং পাওয়া যায়নি, "
                                "আর কুরআনের হরফে যন্ত্রের কণ্ঠ ব্যবহার করা হয় না (মালিকের কাজ: লাইসেন্সপ্রাপ্ত ক্বারির রেকর্ডিং)।"},
        "write": {"mode": "trace", "trace_pass": Q.TRACE_PASS,
                  "tip_bn": "হরফগুলো আঙুল দিয়ে ছায়ার ওপর আঁকুন; শব্দ ও আয়াত টুকরো সাজিয়ে বানান।",
                  "tip_en": "Trace the letters with your finger over the guide; build words and ayat from their pieces."},
        "pron_tips": letter_tips + [{"id": "general", "match": "", "bn": Q.GENERAL_TIP[0], "en": Q.GENERAL_TIP[1]}],
        "plan": {
            "Q1": {"units": 5, "letters": True, "test_questions": 12, "pass_pct": 70,
                   "required_kinds": ["letters", "grammar", "speaking"],
                   "exam_modules": {"chena": {"parts": 2, "questions": 15}, "makhraj": {"parts": 2, "questions": 10},
                                    "tilawat": {"parts": 2, "questions": 0}}},
            "Q2": {"units": 6, "letters": False, "test_questions": 12, "pass_pct": 70,
                   "required_kinds": ["grammar", "speaking"],
                   "exam_modules": {"pora": {"parts": 2, "questions": 15}, "chinho": {"parts": 2, "questions": 10},
                                    "tilawat": {"parts": 2, "questions": 0}}},
            "Q3": {"units": 6, "letters": False, "test_questions": 12, "pass_pct": 70,
                   "required_kinds": ["grammar", "speaking"],
                   "exam_modules": {"niyom": {"parts": 2, "questions": 15}, "pora": {"parts": 2, "questions": 10},
                                    "tilawat": {"parts": 2, "questions": 0}}},
            "Q4": {"units": 6, "letters": False, "test_questions": 12, "pass_pct": 70,
                   "required_kinds": ["ayat", "speaking"],
                   "exam_modules": {"hifz": {"parts": 2, "questions": 15}, "tartib": {"parts": 2, "questions": 10},
                                    "tilawat": {"parts": 2, "questions": 0}}},
        },
    }


# Right-answer position balance (owner rule, validator answer_skew <= 45 %):
# the engine does not shuffle options, so each level's multiple-choice
# questions are rotated to spread the right answer over all positions. Only
# the ORDER of the options changes; the right option moves with its index and
# every string stays byte-identical. A question whose explanation names a
# position ("the second one") is left as it is.
_POSITIONAL = re.compile(
    r"(প্রথমটা|দ্বিতীয়টা|তৃতীয়টা|চতুর্থটা|শেষটা|প্রথম বিকল্প|দ্বিতীয় বিকল্প|তৃতীয় বিকল্প|চতুর্থ বিকল্প"
    r"|the (first|second|third|fourth|last) (one|option|answer)|(first|second|third|fourth) option)", re.I)


def _mc_qs(o):
    if isinstance(o, dict):
        if o.get("type") in ("mcq", "listen_mcq") and isinstance(o.get("answer"), int) \
                and isinstance(o.get("options"), list):
            yield o
        for v in o.values():
            yield from _mc_qs(v)
    elif isinstance(o, list):
        for v in o:
            yield from _mc_qs(v)


def balance_answers(docs):
    qs = list(_mc_qs(docs))
    frozen = [bool(_POSITIONAL.search(json.dumps(q.get("explain"), ensure_ascii=False))) for q in qs]
    count = {}
    for q, fz in zip(qs, frozen):
        if fz:
            count[q["answer"]] = count.get(q["answer"], 0) + 1
    for q, fz in zip(qs, frozen):
        if fz:
            continue
        n = len(q["options"])
        salt = int(hashlib.sha256(str(q.get("id")).encode()).hexdigest(), 16)
        want = min(range(n), key=lambda i: (count.get(i, 0), (i + salt) % n))
        shift = (want - q["answer"]) % n
        right = q["options"][q["answer"]]
        if shift:
            q["options"] = q["options"][-shift:] + q["options"][:-shift]
        q["answer"] = want
        assert q["options"][want] is right
        count[want] = count.get(want, 0) + 1


def build():
    files = {"course.json": course_json(), "reviewed.json": {
        "reviewed": {},
        "note": "No human review yet. Owner decision 25 Dec (inbox 020): the Bangla pronunciation AND every tajweed "
                "rule text need a qualified teacher's / qari's sign-off; until then the app keeps the \"যাচাই চলছে\" "
                "tag (owner action: arrange the teacher)."}}
    for lvl, fn in (("Q1", q1), ("Q2", q2), ("Q3", q3), ("Q4", q4)):
        units, exams = fn()
        balance_answers(list(units) + list(exams))
        for u in units:
            files[f"{lvl}/unit-{u['unit']:02d}.json"] = u
        for e in exams:
            files[f"{lvl}/exam-{lvl.lower()}-1.json"] = e
    return files


def _iso(o):
    """Bidi isolation for Arabic inside Bangla/English text (Q.bidi_iso): a
    letter range or list keeps its order (ا – خ), a Quran phrase stays one
    right-to-left unit. Pure Arabic strings (targets, options, answers) are
    left exactly as they are."""
    if isinstance(o, str):
        return Q.bidi_iso(o)
    if isinstance(o, list):
        return [_iso(x) for x in o]
    if isinstance(o, dict):
        return {k: _iso(v) for k, v in o.items()}
    return o


def dump(obj):
    return json.dumps(_iso(obj), ensure_ascii=False, indent=1) + "\n"


def main(argv):
    files = build()
    check = "--check" in argv
    bad = []
    for rel, obj in files.items():
        path = os.path.join(OUT, rel)
        text = dump(obj)
        if check:
            try:
                cur = open(path, encoding="utf-8").read()
            except OSError:
                cur = None
            if cur != text:
                bad.append(rel)
            continue
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
    if check:
        for rel in bad:
            print("DIFFERS:", rel)
        return 1 if bad else 0
    print("wrote", len(files), "files to", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
