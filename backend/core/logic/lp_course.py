"""Teaching engine — pure logic (no DB): course loading, the level gate,
quick checks, answer grading, pronunciation %, write compare, writing /
speaking task checks and spaced-repetition math.

Content: ``backend/core/data/courses/<lang>/`` (format in
owner_actions/LANGUAGE_PACK_FORMAT.md §"Teaching engine"). A level is LIVE
only when the validator (``lp_course_check``) says it is complete: every
planned unit, every unit test, a practice exam, zero failing items. Nothing
half-built is ever served.
"""
from __future__ import annotations

import difflib
import hashlib
import os
import random
import re
import threading
import unicodedata
from datetime import date, timedelta

from . import lp_course_check as CK
from . import lp_course_quran as QS
from . import lp_numbers as NUM

ROOT = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "courses")
# SRS: box -> days until the next review (box 0 = learn again today).
INTERVALS = (0, 1, 2, 4, 7, 15, 30, 60)
MISTAKE_FIXES = 3          # correct reviews in a row that clear a mistake
SPEAK_PASS = 60            # pronunciation % that counts as "said it"
EXERCISE_PASS = 0.6        # share of lesson exercises right to finish a lesson
TASK_PASS = 0.5            # share of writing/speaking checks to finish a task lesson
MIN_SEC_PER_Q = 2          # a test submitted faster than this per question is not counted
PRACTICE_LABEL = {
    "en": "Practice score by Assisto — not an official exam result or certificate.",
    "bn": "Assisto-র অনুশীলনের স্কোর — অফিসিয়াল পরীক্ষার ফল বা সার্টিফিকেট নয়।",
}

_lock = threading.Lock()
_cache = {}   # lang -> (stamp, bundle)


def courses():
    try:
        return sorted(d for d in os.listdir(ROOT) if os.path.isfile(os.path.join(ROOT, d, "course.json")))
    except OSError:
        return []


def _stamp(root):
    best = 0.0
    for dp, _dn, fns in os.walk(root):
        for fn in fns:
            if fn.endswith(".json"):
                try:
                    best = max(best, os.path.getmtime(os.path.join(dp, fn)))
                except OSError:
                    pass
    return best


def bundle(lang):
    """Validated, indexed course for ``lang`` (cached until a file changes).
    {course, levels:{lvl:{units, exams, summary, live}}, items:{id: item}, where:{id: (lvl, unit, lesson)},
     lessons:{id: lesson}, result: validator result dict}  or None."""
    lang = (lang or "")[:8]
    root = os.path.join(ROOT, lang)
    if not re.match(r"^[a-z]{2,3}$", lang) or not os.path.isfile(os.path.join(root, "course.json")):
        return None
    st = _stamp(root)
    with _lock:
        hit = _cache.get(lang)
        if hit and hit[0] == st:
            return hit[1]
    files = CK.course_files(root)
    course, res = CK.check_course(root)
    b = {"course": course, "levels": {}, "items": {}, "where": {}, "lessons": {}, "units": {},
         "result": res.to_dict(), "reviewed": _reviewed(root)}
    for lvl in course.get("levels", []):
        lv = files["levels"].get(lvl) or {"units": [], "exams": []}
        summ = res.levels.get(lvl) or {}
        b["levels"][lvl] = {"units": lv["units"], "exams": lv["exams"], "summary": summ,
                            "live": bool(summ.get("complete"))}
        for u in lv["units"]:
            b["units"][u.get("id")] = u
            for les in u.get("lessons") or []:
                b["lessons"][les.get("id")] = les
                for it in les.get("items") or []:
                    b["items"][it.get("id")] = it
                    b["where"][it.get("id")] = (lvl, u.get("id"), les.get("id"))
    with _lock:
        _cache[lang] = (st, b)
    return b


def warm_in_background():
    """Build every course bundle in a daemon thread — only in a serving
    process (gunicorn / runserver), never in tests or management commands."""
    import sys
    argv = [str(a) for a in sys.argv]
    prog = os.path.basename(argv[0]) if argv else ""
    serving = "gunicorn" in prog or "uvicorn" in prog or "daphne" in prog or (
        prog.startswith("manage") and len(argv) > 1 and argv[1] == "runserver")
    if not serving:
        return False

    def run():
        for lang in courses():
            try:
                bundle(lang)
            except Exception:  # noqa: BLE001 — a broken course is reported by the first real request
                pass
    threading.Thread(target=run, name="lp-course-warm", daemon=True).start()
    return True


def _reviewed(root):
    try:
        d = CK.load_json(os.path.join(root, "reviewed.json"))
        r = d.get("reviewed") or {}
        return r if isinstance(r, dict) else {}
    except Exception:  # noqa: BLE001
        return {}


def level_live(lang, level):
    b = bundle(lang)
    return bool(b and level in b["levels"] and b["levels"][level]["live"])


def live_levels(lang):
    b = bundle(lang)
    if not b:
        return []
    return [lv for lv in b["course"].get("levels", []) if b["levels"].get(lv, {}).get("live")]


# --------------------------------------------------------------- text compare
def fold(s, equivalents=None):
    """Lower-case, curly quotes -> straight, collapse spaces, drop edge punctuation;
    keyboard equivalents (ae -> ä …) applied so 'Muenchen' == 'München'."""
    s = unicodedata.normalize("NFC", (s or "")).strip()
    s = s.replace("’", "'").replace("„", '"').replace("“", '"').replace("”", '"')
    s = s.lower()
    for real, alt in (equivalents or {}).items():
        s = s.replace(alt.lower(), real.lower())
    s = re.sub(r"[\s]+", " ", s)
    s = re.sub(r"[.!?,;:\"]+", "", s)
    return s.strip()


def write_check(expected, typed, equivalents=None):
    """-> {ok, exact, almost, tip} for typing practice. ``exact`` = the same
    letters including capitals and real umlauts; ``ok`` also accepts
    ae/oe/ue/ss and capitalisation slips (with a tip)."""
    exp = (expected or "").strip()
    got = (typed or "").strip()
    if not got:
        return {"ok": False, "exact": False, "almost": False, "tip": "empty"}
    strip = lambda s: re.sub(r"[.!?]+$", "", re.sub(r"\s+", " ", s.strip()))  # noqa: E731
    if strip(exp) == strip(got):
        return {"ok": True, "exact": True, "almost": False, "tip": ""}
    if fold(exp, equivalents) == fold(got, equivalents):
        tip = "umlaut" if fold(exp) != fold(got) else "capital"
        return {"ok": True, "exact": False, "almost": False, "tip": tip}
    r = difflib.SequenceMatcher(None, fold(exp, equivalents), fold(got, equivalents)).ratio()
    return {"ok": False, "exact": False, "almost": r >= 0.8, "tip": "spelling" if r >= 0.8 else "different"}


def _wtoks(s):
    return re.findall(r"[a-zäöüß0-9]+", fold(s))


def pron_score(target, heard, tips=None):
    """Word-aligned pronunciation estimate from the phone's speech-to-text.
    -> {pct, words:[{w, ok}], tip:{bn,en}|None}. Not phoneme analysis."""
    raw = _wtoks(target)
    if not raw:
        return {"pct": 0, "words": [], "tip": None}
    # spoken numbers: "25" / "twenty-five" / "fünfundzwanzig", "16th of December" / "16 December"
    tw, groups = NUM.canon(raw)
    hw, _hg = NUM.canon(_wtoks(heard))
    sm = difflib.SequenceMatcher(None, tw, hw)
    got = [0.0] * len(tw)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for k in range(i1, i2):
                got[k] = 1.0
        elif tag == "replace":
            for k, j in zip(range(i1, i2), range(j1, j2)):
                r = difflib.SequenceMatcher(None, tw[k], hw[j]).ratio()
                got[k] = r if r >= 0.6 else 0.0
    per_raw = [1.0] * len(raw)
    for ci, g in enumerate(groups):
        for ri in g:
            per_raw[ri] = got[ci]
    pct = int(round(100 * sum(per_raw) / len(raw)))
    words = [{"w": w, "ok": per_raw[i] >= 0.99} for i, w in enumerate(raw)]
    heard_for = {}
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "replace":
            for k, j in zip(range(i1, i2), range(j1, j2)):
                heard_for[k] = hw[j]
    weak = [(w, heard_for.get(i, "")) for i, w in enumerate(tw) if got[i] < 0.99]
    return {"pct": pct, "words": words, "tip": pron_tip(weak, tips) if pct < 100 else None}


def pron_tip(weak, tips):
    """One Bangla tip for the sound where the phone first heard something
    different. ``weak`` = [(target word, heard word or "")]. The tip whose
    letters cover the first differing position wins (sch before ch …)."""
    tips = tips or []
    ordered = sorted([t for t in tips if t.get("match")], key=lambda t: -len(t["match"]))

    def spans(t, w):
        m = t["match"]
        if m == "s":
            return [(0, 1)] if re.match(r"^s[aeiouäöü]", w) else []
        return [(x.start(), x.end()) for x in re.finditer(re.escape(m), w)]

    for item in weak:
        w, heard = item if isinstance(item, tuple) else (item, "")
        if not heard:
            continue           # not heard at all: the general tip (listen slowly, say it clearly)
        pos = next((i for i, (a, b) in enumerate(zip(w, heard)) if a != b), min(len(w), len(heard)))
        best = None
        for t in ordered:
            if any(a <= pos < b for a, b in spans(t, w)):
                best = t
                break
        if best is None:
            for t in ordered:
                if spans(t, w):
                    best = t
                    break
        if best is not None:
            return {"bn": best["bn"], "en": best["en"], "id": best["id"]}
    gen = next((t for t in tips if t.get("id") == "general"), None)
    return {"bn": gen["bn"], "en": gen["en"], "id": "general"} if gen else None


def task_check(task, text, min_words=None):
    """Writing / speaking task: which checks a text covers + word count.
    -> {hits:[bool], words, min_words, share, passed}"""
    checks = task.get("checks") or []
    if any(CK_ARABIC.search(a) for c in checks for a in c.get("any") or []):
        return _task_check_arabic(task, text, checks, min_words)
    low = " " + fold(text) + " "
    hits = []
    for c in checks:
        ok = any((" " + fold(a) + " ") in low or fold(a) in low for a in c.get("any") or [])
        hits.append(ok)
    n = len(_wtoks(text))
    mw = int(min_words if min_words is not None else task.get("min_words") or 0)
    share = (sum(hits) / len(hits)) if hits else 0.0
    return {"hits": hits, "words": n, "min_words": mw, "share": round(share, 3),
            "passed": share >= TASK_PASS and n >= mw}


CK_ARABIC = re.compile(r"[\u0621-\u064A\u0671]")
ARABIC_TASK_COVER = 0.7     # share of a phrase's letters the transcript must contain


def _task_check_arabic(task, text, checks, min_words=None):
    """Arabic (Quran) speaking task: letters-only coverage per check (speech-to-text
    has no vowel marks). ``all: true`` = every phrase of the check (a whole surah)
    counts together; otherwise any one phrase is enough."""
    hits = []
    for c in checks:
        phrases = c.get("any") or []
        if c.get("all"):
            ok = QS.coverage(" ".join(phrases), text) >= ARABIC_TASK_COVER
        else:
            ok = any(QS.coverage(a, text) >= ARABIC_TASK_COVER for a in phrases)
        hits.append(ok)
    n = len(QS.skel_words(text))
    mw = int(min_words if min_words is not None else task.get("min_words") or 0)
    share = (sum(hits) / len(hits)) if hits else 0.0
    return {"hits": hits, "words": n, "min_words": mw, "share": round(share, 3),
            "passed": share >= TASK_PASS and n >= mw}


# --------------------------------------------------------------- items / cards
def say_text(item):
    return item.get("say") or item.get("target") or ""


def write_text(item):
    return item.get("write") or item.get("target") or ""


def _seed(*parts):
    return int(hashlib.sha256("|".join(str(p) for p in parts).encode()).hexdigest()[:12], 16)


def quick_check(b, item, salt):
    """Meaning check for one card: the right {bn,en} + 3 meanings from the same
    level, order fixed per (salt, item) so the server can re-derive the key.
    ``check: "pron"`` (Quran words/ayat — no written meaning exists): the
    right Bangla reading + 3 readings of other cards of the same level/type."""
    iid = item.get("id")
    lvl = (b["where"].get(iid) or ("",))[0]
    if item.get("check") == "pron":
        return _pron_check(b, item, salt, iid, lvl)
    pool = [it for k, it in b["items"].items()
            if k != iid and b["where"].get(k, ("",))[0] == lvl and it.get("type") == item.get("type")
            and it.get("en") != item.get("en") and it.get("bn") != item.get("bn")]
    if len(pool) < 3:
        pool = [it for k, it in b["items"].items() if k != iid and it.get("en") != item.get("en")]
    rnd = random.Random(_seed("qc", salt, iid))
    picks = rnd.sample(pool, min(3, len(pool)))
    opts = [{"bn": item.get("bn"), "en": item.get("en")}] + [{"bn": p.get("bn"), "en": p.get("en")} for p in picks]
    order = list(range(len(opts)))
    rnd.shuffle(order)
    return [opts[i] for i in order], order.index(0)


def _pron_check(b, item, salt, iid, lvl):
    right = item.get("pron_bn") or ""
    pool, seen = [], {right}
    for k, it in b["items"].items():
        if k == iid or b["where"].get(k, ("",))[0] != lvl or it.get("type") != item.get("type"):
            continue
        p = it.get("pron_bn") or ""
        if p and p not in seen:
            seen.add(p)
            pool.append(p)
    rnd = random.Random(_seed("qc", salt, iid))
    picks = rnd.sample(pool, min(3, len(pool)))
    opts = [{"bn": right, "en": right}] + [{"bn": p, "en": p} for p in picks]
    order = list(range(len(opts)))
    rnd.shuffle(order)
    return [opts[i] for i in order], order.index(0)


CHECK_PROMPT = {
    "meaning": {"bn": "মানে কী?", "en": "What does it mean?"},
    "pron": {"bn": "কীভাবে পড়বেন? সঠিক বাংলা উচ্চারণ বাছুন।", "en": "How is it read? Pick the right Bangla reading."},
    "rule": {"bn": "এখানে কোন নিয়ম?", "en": "Which rule is here?"},
    "letter": {"bn": "এটি কী?", "en": "What is this?"},
}


def check_kind(item):
    if item.get("check") == "pron":
        return "pron"
    if item.get("rule"):
        return "rule"
    if item.get("type") in ("letter", "sound") and item.get("write_mode") == "trace":
        return "letter"
    return "meaning"


def public_item(b, item, salt):
    opts, _ = quick_check(b, item, salt)
    out = {k: item.get(k) for k in ("id", "type", "pos", "target", "pron_bn", "bn", "en", "gender",
                                     "plural", "conj", "example", "note", "plural_only", "no_article") if item.get(k) is not None}
    out["say"] = say_text(item)
    out["write"] = write_text(item)
    out["check"] = opts
    if b["course"].get("script") == "arabic":
        # Quran Shikhi: Arabic card extras (no written Quran meaning — the app
        # shows QuranEnc's licensed text for ``quran`` refs)
        for k in ("quran", "forms", "rule", "heavy", "audio", "write_mode"):
            if item.get(k) is not None:
                out[k] = item[k]
        if item.get("example"):
            out["example"] = item["example"]
        kind = check_kind(item)
        out["check_kind"] = kind
        out["check_prompt"] = CHECK_PROMPT[kind]
        out["pron_review"] = "human" if item.get("id") in b["reviewed"] else "under_review"
        if item.get("write_mode") == "tiles":
            out["tiles"] = QS.shuffled_tiles(item, salt)
    out["review"] = "human" if item.get("id") in b["reviewed"] else "auto"
    rec = b["result"]["items"].get(item.get("id")) or {}
    out["state"] = rec.get("state", "ok")
    return out


def write_card(b, item, value):
    """Write practice: typing (Latin), letter tracing or building a Quran word/ayah from its pieces."""
    mode = item.get("write_mode") or ((b["course"].get("write") or {}).get("mode"))
    if mode == "trace":
        return QS.trace_check(value)
    if mode == "tiles":
        return QS.tiles_check(item, value if isinstance(value, list) else str(value or "")[:2000])
    eq = (b["course"].get("write") or {}).get("equivalents") or {}
    return write_check(write_text(item), str(value or "")[:200], eq)


def speak_card(b, item, heard):
    """Speak check from the phone's speech-to-text transcript."""
    if b["course"].get("script") == "arabic":
        also = [item["target"]] if item.get("say") and item.get("say") != item.get("target") else []
        return QS.pron_score(say_text(item), heard, also, b["course"].get("pron_tips"))
    return pron_score(say_text(item), heard, b["course"].get("pron_tips"))


# --------------------------------------------------------------- exercises / tests
def strip_question(q, salt=""):
    """Question as the phone sees it — no answer, no explanation."""
    out = {k: q.get(k) for k in ("id", "type", "skill", "prompt", "target", "options", "tts") if q.get(k) is not None}
    if q.get("type") == "order":
        toks = list(q.get("answer") or [])
        rnd = random.Random(_seed("ord", salt, q.get("id")))
        shuffled = toks[:]
        for _ in range(5):
            rnd.shuffle(shuffled)
            if shuffled != toks:
                break
        out["tokens"] = shuffled
    return out


def grade(q, answer, equivalents=None):
    """-> (correct: bool, right: display string)."""
    t = q.get("type")
    key = q.get("answer")
    if t in ("mcq", "listen_mcq"):
        opts = q.get("options") or []
        right = opts[key] if isinstance(key, int) and 0 <= key < len(opts) else ""
        try:
            return int(answer) == key, right
        except (TypeError, ValueError):
            return False, right
    if t == "tf":
        if isinstance(answer, str):
            answer = {"true": True, "false": False}.get(answer.lower())
        return answer is key, "true" if key else "false"
    if t == "order":
        toks = key or []
        got = answer if isinstance(answer, list) else str(answer or "").split()
        return fold(" ".join(map(str, got)), equivalents) == fold(" ".join(toks), equivalents), " ".join(toks)
    if t in ("gap", "type"):
        accepted = key if isinstance(key, list) else [key]
        got = fold(str(answer or ""), equivalents)
        return bool(got) and any(got == fold(str(a), equivalents) for a in accepted), str(accepted[0])
    return False, ""


# --------------------------------------------------------------- SRS
def srs_next(box, correct, today=None):
    """-> (new_box, due_date). Right = one box up; wrong = back to box 0 (today)."""
    today = today or date.today()
    if correct:
        nb = min(len(INTERVALS) - 1, max(1, int(box) + 1))
    else:
        nb = 0
    return nb, today + timedelta(days=INTERVALS[nb])


# --------------------------------------------------------------- progress table
def progress_table():
    """Rows for the owner progress table (one per course level)."""
    rows = []
    for lang in courses():
        b = bundle(lang)
        if not b:
            continue
        plan = b["course"].get("plan") or {}
        for lvl in b["course"].get("levels", []):
            s = b["levels"][lvl]["summary"]
            items = [r for r in b["result"]["items"].values()
                     if r.get("level") == lvl and r.get("kind") is None]
            n = len(items)
            valid = sum(1 for r in items if r["state"] != "fail")
            clean = sum(1 for r in items if r["state"] == "ok")
            human = sum(1 for iid, r in b["result"]["items"].items()
                        if r.get("level") == lvl and r.get("kind") is None and iid in b["reviewed"])
            rows.append({
                "lang": lang, "name": b["course"].get("name") or {}, "level": lvl,
                "units": s.get("units", 0), "units_planned": (plan.get(lvl) or {}).get("units", 0),
                "lessons": s.get("lessons", 0), "items": n, "exercises": s.get("exercises", 0),
                "tests": s.get("tests", 0), "exams": s.get("exams", 0),
                "validated_pct": round(100.0 * valid / n, 1) if n else 0.0,
                "clean_pct": round(100.0 * clean / n, 1) if n else 0.0,
                "human_pct": round(100.0 * human / n, 1) if n else 0.0,
                "flags": s.get("flag", 0), "fails": s.get("fail", 0),
                "errors": len(s.get("errors") or []),
                "live": b["levels"][lvl]["live"],
            })
    return rows


_BN_DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")


def _bnd(x):
    return str(x).translate(_BN_DIGITS)


def progress_markdown():
    """The owner progress table as Bangla Markdown (lp_course_report)."""
    rows = progress_table()
    L = ["# ভাষা কোর্সের অগ্রগতি (শেখানোর ইঞ্জিন)", "",
         "> এই ফাইল হাতে লেখা নয় — `python manage.py lp_course_report` কোর্স ফাইল "
         "(`backend/core/data/courses/`) থেকে একই যাচাই চালিয়ে বানায়, যে যাচাই ঠিক করে অ্যাপে কী চালু হবে। "
         "CI-তে `--check` দিয়ে মিলিয়ে দেখা হয়, তাই ফাইল পুরোনো থাকলে টেস্ট ফেল করে।", "",
         "| কোর্স | লেভেল | ইউনিট | পাঠ | আইটেম | অনুশীলন | যাচাই পাস | চিহ্নহীন | মানুষের রিভিউ | ইউনিট টেস্ট | প্র্যাকটিস পরীক্ষা | অবস্থা |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    planned = []
    for r in rows:
        name = (r.get("name") or {}).get("bn") or r["lang"]
        if not r["units"] and not r["live"]:
            planned.append(f"{name} {r['level']}")
            continue
        state = "✅ চালু" if r["live"] else "⏳ চালু নয় (অসম্পূর্ণ বা ত্রুটি আছে)"
        L.append(f"| {name} | {r['level']} | {_bnd(r['units'])}/{_bnd(r['units_planned'])} | {_bnd(r['lessons'])} | "
                 f"{_bnd(r['items'])} | {_bnd(r['exercises'])} | {_bnd(r['validated_pct'])}% | {_bnd(r['clean_pct'])}% "
                 f"({_bnd(r['flags'])}টি দেখার জন্য চিহ্নিত) | {_bnd(r['human_pct'])}% | {_bnd(r['tests'])} | {_bnd(r['exams'])} | {state} |")
    L += ["", "**শব্দের মানে:**",
          "- **যাচাই পাস** = আইটেমটি সব স্বয়ংক্রিয় যাচাই পাস করেছে: গঠন (প্রতিটি কার্ডে জার্মান লেখা, বাংলা অক্ষরে উচ্চারণ, "
          "বাংলা ও ইংরেজি অর্থ, বাংলা+ইংরেজি অর্থসহ উদাহরণ বাক্য), বানানের নিয়ম, ব্যাকরণের নিয়ম (আর্টিকেল-লিঙ্গ, কর্তা-ক্রিয়া), "
          "বাংলা↔ইংরেজি অর্থের মিল (সংখ্যা, প্রশ্নচিহ্ন, দিন/মাস/দেশের নাম), কপিরাইট চিহ্ন নেই।",
          "- **চিহ্নহীন** = কোনো নরম সতর্কতাও নেই (লেভেলের বাইরের শব্দ, উচ্চারণ নিয়মের থেকে দূরে, না-বোধক শব্দের মিল)। "
          "চিহ্নিত আইটেমও শিক্ষার্থী দেখেন, কিন্তু মানুষের রিভিউয়ের তালিকায় থাকে।",
          "- **মানুষের রিভিউ** = রিভিউয়ার সই করেছেন (`reviewed.json`)। এখনো কেউ করেননি — তাই ০%। কখনো মিথ্যা দাবি নয়।",
          "- লেভেল **চালু** হয় শুধু তখনই, যখন পরিকল্পিত সব ইউনিট, সব ইউনিট টেস্ট ও প্র্যাকটিস পরীক্ষা আছে এবং একটিও আইটেম ফেল নয়। অর্ধেক লেভেল কখনো চালু হয় না।",
          "- স্কোর ও সার্টিফিকেট শুধু অনুশীলনের — অফিসিয়াল Goethe/telc সার্টিফিকেট নয়।"]
    if any(r["lang"] == "qur" for r in rows):
        L += ["- **কুরআন শিখি:** কুরআনের প্রতিটি শব্দ ও আয়াত Tanzil উসমানি লেখার সাথে বাইট-বাই-বাইট হুবহু মিলিয়ে যাচাই "
              "(না মিললে লেভেল চালু হয় না); কোর্সে কুরআনের কোনো অর্থ লেখা নেই — অ্যাপ QuranEnc-এর লাইসেন্সপ্রাপ্ত অনুবাদ হুবহু দেখায়; "
              "বাংলা উচ্চারণ নিয়মভিত্তিক ইঞ্জিনের সাথে হুবহু, আর প্রতিটি তাজবীদ উদাহরণে নিয়মটি ইঞ্জিন নিজে খুঁজে পেয়েছে। "
              "\"মানুষের রিভিউ\" এখানে মানে ক্বারির যাচাই — এখনো হয়নি, তাই অ্যাপে উচ্চারণের পাশে \"যাচাই চলছে\"। কোনো সনদ বা ইজাযাহ নয়।"]
    if any(r["lang"] == "en" for r in rows):
        L += ["- **ইংরেজি (বাংলাভাষীদের জন্য):** CEFR A1 ও A2-এর প্রকাশ্য can-do লক্ষ্য ধরে Assisto-র নিজের লেখা; ব্যাখ্যা আগে বাংলায়। "
              "যাচাই: বড় হাতের I ও নাম, a/an, am/is/are, he/she + -s, এক/একাধিক, there is/are, বানানের ভুলের তালিকা, পুরো বাংলা শব্দকোষ। "
              "অ্যাপে ভাষা সঙ্গীর শুরুর পাতায় নিজের কোর্স-কার্ড \"ইংরেজি কোর্স\" (A1) — নকশা ৭৮, মালিকের হ্যাঁ (inbox ০২৮); "
              "নতুন অ্যাপ বিল্ডে দেখা যাবে।"]
    if any(r["lang"] == "iel" for r in rows):
        L += ["- **IELTS-ধাঁচের প্রস্তুতি (ইংরেজি, প্রিমিয়াম):** ইংরেজি A2-এর পরের ধাপ — চার দক্ষতার কৌশল, নিজের লেখা অনুচ্ছেদ, অডিও স্ক্রিপ্ট, "
              "লেখার প্রশ্ন ও নমুনা উত্তর, কিউ কার্ড; কোনো আসল বা পুরোনো প্রশ্নপত্র নয়। IELTS তার মালিকদের নিবন্ধিত ট্রেডমার্ক — Assisto তাদের সাথে যুক্ত নয়, "
              "নামটা শুধু বোঝাতে ব্যবহার; কোনো ব্যান্ড বা স্কোরের প্রতিশ্রুতি নেই, সব ব্যান্ড \"আনুমানিক\"। প্রশ্ন আগে ইংরেজিতে, নিচে \"বাংলায় বুঝুন\"। "
              "লেখা ও বলার কাজে AI মতামতের বোতামে আগে থেকেই আসল দাম (সার্ভারের লাইভ দাম, ক্রেডিট)। প্রতিটি দক্ষতার প্রথম পাঠ ফ্রি নমুনা (সেখানে AI বোতাম নেই)। "
              "নকশা ৮৫ — মালিকের হ্যাঁ (inbox ০৩৫): অ্যাপে ভাষা সঙ্গীর IELTS কার্ডে চালু; নতুন অ্যাপ বিল্ডে দেখা যাবে।"]
    if planned:
        L += ["", "**পরের ধাপ (কনটেন্ট এখনো নেই, তাই অ্যাপে দেখায় না):** " + ", ".join(planned)]
    return "\n".join(L) + "\n"
