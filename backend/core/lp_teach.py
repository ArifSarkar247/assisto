"""Teaching engine — the learner's honest progress (owner 24 Dec, inbox 004 C + 006).

Rules this file enforces (tested in core.tests_lpteach):
* Only LIVE levels are served (complete + validated, ``lp_course.level_live``).
* A card counts only when the SERVER checked it: the meaning choice is
  re-derived here, typed text and the speech-to-text transcript are compared
  here. A lesson is done only when every card passed its check + write (+
  speak, unless the phone has no German speech engine — then it is recorded
  as "speak not checked", never as a pass) and the lesson's exercises /
  task reached the pass mark.
* The unit test opens only after every lesson of the unit is done; the
  practice exam only after every unit test of the level is passed. Tests are
  graded here; an unanswered question is wrong; a test submitted faster than
  2 s per question, or after the time limit, is stored but not counted.
* Free plan: the first level of a course (A1, N5 …) with 2 new lessons per
  Dhaka day (one ~20-minute daily lesson; higher levels are Premium) and
  one practice-exam module per rolling 7 days; review, mistakes and unit
  tests are always free. Premium: everything. All content is static and
  spoken/heard by the phone's own engines, so there is no AI cost (Profit
  Guard check: ``economics``).
"""
from __future__ import annotations

import random
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from django.db import IntegrityError, transaction
from django.utils import timezone

from . import lp_service as LS
from .logic import lp_course as C

DHAKA = ZoneInfo("Asia/Dhaka")
FREE_LESSONS_PER_DAY = 2
FREE_EXAM_MODULES_PER_WEEK = 1
GOALS = (10, 20, 30, 50)
DEFAULT_GOAL = 20
UNIT_TEST_MINUTES = 30
REVIEW_BATCH = 20


class TeachError(Exception):
    def __init__(self, reason, status=400, **extra):
        super().__init__(reason)
        self.reason, self.status, self.extra = reason, status, extra


def today():
    return timezone.now().astimezone(DHAKA).date()


def _day_start(d):
    return datetime(d.year, d.month, d.day, tzinfo=DHAKA)


def premium(user):
    return LS.is_premium(user)


def free_sample(course, lesson_id):
    """A Premium course's free sample lesson (course.json ``free_sample_lessons``;
    IELTS-style preparation, owner inbox 035: the first lesson of each skill)."""
    return lesson_id in (course.get("free_sample_lessons") or [])


def ai_feedback_credits(user):
    """The credits one IELTS-style AI writing/speaking feedback costs this user NOW:
    the same live action the router charges for the ielts.writing / ielts.speaking
    call (tier medium, ai.generate -> billing.effective_tier -> TIER_ACTION),
    read from the live billing config — never a fixed number."""
    from . import billing
    from .logic import pricing
    tier = billing.effective_tier(user, "medium")
    return pricing.credit_cost(pricing.TIER_ACTION.get(tier, "ai_msg_cheap"), billing.cfg())


def level_needs_premium(course, level):
    """Vision doc (I): Free = the daily lesson of the first level; Premium =
    all levels. The first level of every course stays free (daily limit).
    A free course (course.json ``free``: Quran Shikhi, owner 3 Nov "core
    learning free") is free in full — every level, no daily limit."""
    if course.get("free"):
        return False
    if course.get("premium"):
        # a Premium-only course (course.json "premium": true, e.g. IELTS-style
        # preparation, owner order 029): every level needs Premium, the first too
        return level in (course.get("levels") or [])
    levels = list(course.get("levels") or [])
    return level in levels and levels.index(level) > 0


# ------------------------------------------------------------------ lookups
def _bundle(lang):
    b = C.bundle(lang)
    if not b:
        raise TeachError("not_found", 404)
    return b


def _live(lang, level):
    b = _bundle(lang)
    if level not in b["levels"] or not b["levels"][level]["live"]:
        raise TeachError("level_not_live", 404)
    return b


def _lesson(b, lesson_id):
    les = b["lessons"].get(lesson_id)
    if not les:
        raise TeachError("not_found", 404)
    for lvl, lv in b["levels"].items():
        for u in lv["units"]:
            if any(x.get("id") == lesson_id for x in u.get("lessons") or []):
                return lvl, u, les
    raise TeachError("not_found", 404)


def _salt(user):
    return "u%s" % user.pk


# ------------------------------------------------------------------ catalog / path
def catalog(user):
    out = []
    for lang in C.courses():
        b = C.bundle(lang)
        if not b:
            continue
        c = b["course"]
        levels = []
        for lvl in c.get("levels", []):
            lv = b["levels"][lvl]
            if not lv["live"]:
                continue
            s = lv["summary"]
            levels.append({"id": lvl, "units": s.get("units", 0), "lessons": s.get("lessons", 0),
                           "items": s.get("items", 0)})
        if levels:
            out.append({"lang": lang, "name": c.get("name"), "scale": c.get("scale"), "script": c.get("script"),
                        "levels": levels, "all_levels": level_ladder(user, b)})
    return {"courses": out, "practice_label": C.PRACTICE_LABEL}


def level_ladder(user, b):
    """Owner (inbox 014): free users see the FULL ladder, never hidden — every
    level of the course with its honest state: live (complete + validated) or
    not ready yet, and whether it needs Premium for this user."""
    prem = premium(user)
    out = []
    for lvl in b["course"].get("levels", []):
        lv = b["levels"].get(lvl) or {}
        need = level_needs_premium(b["course"], lvl)
        out.append({"id": lvl, "live": bool(lv.get("live")), "premium": need,
                    "locked": (not lv.get("live")) or (need and not prem)})
    return out


def _lessons_done(user, lang):
    from .models import LtLesson
    rows = LtLesson.objects.filter(user=user, lang=lang).values("lesson_id", "done_at", "data")
    return {r["lesson_id"]: r for r in rows}


def _best_unit(user, lang, level):
    from .models import LtAttempt
    best = {}
    for a in LtAttempt.objects.filter(user=user, lang=lang, level=level, kind="unit", counted=True):
        cur = best.setdefault(a.ref, {"best_pct": 0, "passed": False, "attempts": 0, "first_pct": None})
        cur["attempts"] += 1
        cur["best_pct"] = max(cur["best_pct"], a.pct)
        cur["passed"] = cur["passed"] or a.passed
        if cur["first_pct"] is None:
            cur["first_pct"] = a.pct
    return best


def free_courses():
    """Courses whose core learning is free for everyone (course.json ``free``):
    Quran Shikhi (owner 3 Nov: "core learning free", no ads)."""
    out = set()
    for lang in C.courses():
        b = C.bundle(lang)
        if b and b["course"].get("free"):
            out.add(lang)
    return out


def free_lessons_left(user, now=None, lang=None):
    """None = no limit. A free course (Quran Shikhi) never counts against —
    nor uses up — the free plan's daily lessons of the paid courses."""
    if premium(user):
        return None
    free = free_courses()
    if lang and lang in free:
        return None
    from .models import LtLesson
    d = (now or timezone.now()).astimezone(DHAKA).date()
    used = LtLesson.objects.filter(user=user, started_at__gte=_day_start(d),
                                   started_at__lt=_day_start(d + timedelta(days=1))).exclude(lang__in=free) \
        .exclude(lesson_id__in=all_free_samples()).count()
    return max(0, FREE_LESSONS_PER_DAY - used)


def all_free_samples():
    """Every free sample lesson id (they never use up the daily free lessons)."""
    out = set()
    for lang in C.courses():
        b = C.bundle(lang)
        if b:
            out |= set(b["course"].get("free_sample_lessons") or [])
    return out


def path(user, lang, level):
    b = _live(lang, level)
    lv = b["levels"][level]
    done = _lessons_done(user, lang)
    tests = _best_unit(user, lang, level)
    units = []
    prev_ok = True          # lessons open in order: the next one opens when the previous is done
    all_tests = True
    for u in lv["units"]:
        lessons = []
        unit_done = True
        for les in u.get("lessons") or []:
            row = done.get(les["id"])
            state = "done" if row and row["done_at"] else ("open" if prev_ok else "locked")
            if row and not row["done_at"] and prev_ok:
                state = "started"
            prev_ok = state == "done"
            unit_done = unit_done and state == "done"
            items = les.get("items") or []
            sample = free_sample(b["course"], les["id"])
            lessons.append({"id": les["id"], "kind": les.get("kind"), "title": les.get("title"),
                            "items": len(items), "state": "open" if sample and state == "locked" else state,
                            **({"free_sample": True} if sample else {}),
                            "checked": len(((row or {}).get("data") or {}).get("cards") or {})})
        t = tests.get(u["id"]) or {"best_pct": 0, "passed": False, "attempts": 0, "first_pct": None}
        test_state = "passed" if t["passed"] else ("open" if unit_done else "locked")
        all_tests = all_tests and t["passed"]
        units.append({"id": u["id"], "unit": u.get("unit"), "title": u.get("title"), "can_do": u.get("can_do"),
                      "lessons": lessons,
                      "test": dict(t, state=test_state, questions=len((u.get("test") or {}).get("questions") or []),
                                   pass_pct=(u.get("test") or {}).get("pass_pct", 60))})
        # the next unit opens only after this unit's test is passed
        prev_ok = prev_ok and t["passed"]
    exams = [{"id": e["id"], "title": e.get("title"), "state": "open" if all_tests else "locked"}
             for e in lv["exams"]]
    s = lv["summary"]
    return {"lang": lang, "level": level, "course": {"name": b["course"].get("name"),
                                                     "scale": b["course"].get("scale"),
                                                     "script": b["course"].get("script"),
                                                     "level_names": b["course"].get("level_names") or {}},
            "units": units, "exams": exams,
            "counts": {"units": s.get("units"), "lessons": s.get("lessons"), "items": s.get("items")},
            "summary": summary(user, lang),
            "gates": {"premium": premium(user), "free_lessons_left_today": free_lessons_left(user, lang=lang),
                      "free_course": bool(b["course"].get("free")),
                      "level_premium": level_needs_premium(b["course"], level)},
            "levels": level_ladder(user, b),
            "audio": b["course"].get("audio"), "write": b["course"].get("write"),
            "stt_locale": b["course"].get("stt_locale"), "tts_locale": b["course"].get("tts_locale"),
            **({"affiliation_note": b["course"]["affiliation_note"]} if b["course"].get("affiliation_note") else {}),
            "practice_label": C.PRACTICE_LABEL}


def _lesson_open(user, b, level, lesson_id):
    """True when the lesson is reachable in path order (done/started/open)."""
    p = path(user, b["course"]["lang"], level)
    for u in p["units"]:
        for les in u["lessons"]:
            if les["id"] == lesson_id:
                return les["state"] != "locked"
    return False


def lesson(user, lesson_id):
    from .models import LtLesson
    lang = (lesson_id or "").split("-")[0]
    b = _bundle(lang)
    level, unit, les = _lesson(b, lesson_id)
    _live(lang, level)
    row = LtLesson.objects.filter(user=user, lesson_id=lesson_id).first()
    sample = free_sample(b["course"], lesson_id)
    if row is None:
        if level_needs_premium(b["course"], level) and not premium(user) and not sample:
            raise TeachError("premium", 402)
        if not sample and not _lesson_open(user, b, level, lesson_id):
            raise TeachError("locked", 403)
        left = None if sample else free_lessons_left(user, lang=lang)
        if left is not None and left <= 0:
            raise TeachError("daily_limit", 402, next_free_at=_day_start(today() + timedelta(days=1)).isoformat())
        try:
            row = LtLesson.objects.create(user=user, lang=lang, level=level, lesson_id=lesson_id,
                                          data={"cards": {}, "ex": {}, "task": None})
        except IntegrityError:
            row = LtLesson.objects.get(user=user, lesson_id=lesson_id)
    salt = _salt(user)
    # ai_feedback: a writing/speaking lesson of an exam-preparation course names the
    # existing paid AI feedback it links to (IELTS-style writing/speaking scoring);
    # the course itself never scores with AI
    out = {k: les.get(k) for k in ("id", "kind", "title", "intro", "explain", "table", "task", "min_words",
                                   "model") if les.get(k) is not None}
    if les.get("ai_feedback"):
        # free samples never cost credits: no AI button there for free learners
        if not (sample and not premium(user)):
            out["ai_feedback"] = dict(les["ai_feedback"], credits=ai_feedback_credits(user))
    if sample:
        out["free_sample"] = True
    if b["course"].get("affiliation_note"):
        out["affiliation_note"] = b["course"]["affiliation_note"]
    if les.get("text"):
        out["text"] = les["text"]
    if les.get("script"):
        out["script"] = les["script"]
    if les.get("checks"):
        out["checks"] = [{"bn": c.get("bn"), "en": c.get("en")} for c in les["checks"]]
    out["items"] = [C.public_item(b, it, salt) for it in les.get("items") or []]
    out["exercises"] = [C.strip_question(q, salt) for q in les.get("exercises") or []]
    out["unit"] = {"id": unit["id"], "title": unit.get("title")}
    out["level"] = level
    out["progress"] = _lesson_progress(les, row)
    out["audio"] = b["course"].get("audio")
    out["write_rules"] = b["course"].get("write")
    out["stt_locale"] = b["course"].get("stt_locale")
    out["tts_locale"] = b["course"].get("tts_locale")
    out["script_kind"] = b["course"].get("script")
    if b["course"].get("script") == "arabic":
        out["rtl"] = True
        out["pron_review"] = b["course"].get("pron_review")
        out["speak_note"] = b["course"].get("speak_note")
        out["sources"] = b["course"].get("sources")
        out["trace_pass"] = (b["course"].get("write") or {}).get("trace_pass")
    return out


def _card_passed(c):
    speak_ok = c.get("speak_ok") or c.get("speak") == "unavailable"
    return bool(c.get("check_ok") and c.get("write_ok") and speak_ok)


def _lesson_progress(les, row):
    data = row.data or {}
    cards = data.get("cards") or {}
    items = les.get("items") or []
    passed = [it["id"] for it in items if _card_passed(cards.get(it["id"]) or {})]
    ex = data.get("ex") or {}
    exs = les.get("exercises") or []
    ex_right = sum(1 for q in exs if (ex.get(q["id"]) or {}).get("ok"))
    ex_answered = sum(1 for q in exs if q["id"] in ex)
    task = data.get("task")
    need_task = les.get("kind") in ("writing", "speaking")
    return {"cards_passed": len(passed), "cards": len(items),
            "speak_unchecked": sum(1 for it in items if (cards.get(it["id"]) or {}).get("speak") == "unavailable"),
            "exercises": len(exs), "exercises_answered": ex_answered, "exercises_right": ex_right,
            "task_passed": bool(task and task.get("passed")) if need_task else None,
            "done": bool(row.done_at), "done_at": row.done_at.isoformat() if row.done_at else None}


def _maybe_finish(les, row):
    p = _lesson_progress(les, row)
    if row.done_at:
        return p
    ok = p["cards_passed"] == p["cards"] and p["cards"] > 0
    if p["exercises"]:
        ok = ok and p["exercises_answered"] == p["exercises"] and \
            p["exercises_right"] >= C.EXERCISE_PASS * p["exercises"]
    if les.get("kind") in ("writing", "speaking"):
        ok = ok and bool(p["task_passed"])
    if ok:
        row.done_at = timezone.now()
        row.save(update_fields=["done_at", "data"])
        p["done"] = True
        p["done_at"] = row.done_at.isoformat()
    return p


# ------------------------------------------------------------------ cards
def _count_day(user, lang, n=1):
    from .models import LtDay
    d = today()
    goal = _goal(user, lang)
    with transaction.atomic():
        row, _ = LtDay.objects.select_for_update().get_or_create(user=user, lang=lang, day=d,
                                                                 defaults={"goal": goal})
        row.cards += n
        row.save(update_fields=["cards"])


def _srs(user, lang, level, item_id, correct, wrong_text="", mode="check", enter=False):
    """Update the card's box. ``enter`` = the card was just learned in a lesson."""
    from .models import LtCard
    now = timezone.now()
    d = today()
    with transaction.atomic():
        card = LtCard.objects.select_for_update().filter(user=user, item_id=item_id).first()
        if card is None:
            if not enter and correct:
                return None
            card = LtCard(user=user, lang=lang, level=level, item_id=item_id, box=0, due=d)
        if enter and correct and card.box == 0 and not card.reps:
            card.box, card.due = 1, d + timedelta(days=C.INTERVALS[1])
        elif not enter:
            card.box, card.due = C.srs_next(card.box, correct, d)
            card.reps += 1
        if not correct:
            card.lapses += 1
            card.mistake = True
            card.mistake_fixes = 0
            card.mistake_at = now
            card.wrong_last = (wrong_text or "")[:160]
            card.wrong_mode = mode[:12]
            if enter:
                card.box, card.due = 0, d
        elif card.mistake and not enter:
            card.mistake_fixes += 1
            if card.mistake_fixes >= C.MISTAKE_FIXES:
                card.mistake = False
        card.updated_at = now
        card.save()
        return card


def card(user, lesson_id, item_id, mode, value):
    """One server check of one card. mode: check (value = option index),
    write (typed text), speak (transcript | "unavailable"), listen (ack).
    ``lesson_id`` "review" = a spaced-repetition review (no lesson row)."""
    from .models import LtLesson
    lang = (item_id or "").split("-")[0]
    b = _bundle(lang)
    item = b["items"].get(item_id)
    if not item:
        raise TeachError("not_found", 404)
    level, _uid, home_lesson = b["where"][item_id]
    _live(lang, level)
    salt = _salt(user)
    res = {"item_id": item_id, "mode": mode}
    review = lesson_id == "review"
    row = None
    if not review:
        if lesson_id != home_lesson:
            raise TeachError("bad_lesson")
        row = LtLesson.objects.filter(user=user, lesson_id=lesson_id).first()
        if row is None:
            raise TeachError("lesson_not_started", 409)
    if mode == "check":
        _opts, key = C.quick_check(b, item, salt)
        try:
            ok = int(value) == key
        except (TypeError, ValueError):
            ok = False
        res.update(ok=ok, right=key)
    elif mode == "write":
        # typing (Latin) · tracing (new scripts: {trace, strokes} measured on the phone) ·
        # building a Quran word/ayah from its pieces (exact Tanzil order)
        r = C.write_card(b, item, value)
        res.update(r)
        ok = r["ok"]
    elif mode == "speak":
        if value == "unavailable":
            res.update(ok=False, unavailable=True, pct=None)
            ok = None
        else:
            r = C.speak_card(b, item, str(value or "")[:600])
            ok = r["pct"] >= C.SPEAK_PASS
            res.update(ok=ok, pct=r["pct"], words=r["words"], tip=r["tip"])
    elif mode == "listen":
        ok = None
        res.update(ok=True)
    else:
        raise TeachError("bad_mode")
    if review:
        if mode == "check":
            card_row = _srs(user, lang, level, item_id, bool(ok), "" if ok else "choice", "check")
            _count_day(user, lang)
            if card_row is not None:
                res["box"] = card_row.box
                res["due"] = card_row.due.isoformat()
        elif mode in ("write", "speak") and ok is False:
            _srs(user, lang, level, item_id, False, str(value or "")[:160], mode)
        return res
    with transaction.atomic():
        row = LtLesson.objects.select_for_update().get(pk=row.pk)
        data = row.data or {}
        cards = data.setdefault("cards", {})
        c = cards.setdefault(item_id, {})
        if mode == "check":
            c["check_ok"] = bool(ok) or bool(c.get("check_ok"))
        elif mode == "write":
            c["write_ok"] = bool(ok) or bool(c.get("write_ok"))
        elif mode == "speak":
            if ok is None:
                c["speak"] = "unavailable"
            else:
                c["speak"] = res["pct"]
                c["speak_ok"] = bool(ok) or bool(c.get("speak_ok"))
        elif mode == "listen":
            c["listened"] = True
        row.data = data
        row.save(update_fields=["data"])
    if ok is False and mode in ("check", "write", "speak"):
        _srs(user, lang, level, item_id, False, str(value or "")[:160], mode, enter=True)
    elif _card_passed(c):
        _srs(user, lang, level, item_id, True, enter=True)
    if mode == "check":
        _count_day(user, lang)
    les = b["lessons"][lesson_id]
    res["card_passed"] = _card_passed(c)
    res["lesson"] = _maybe_finish(les, row)
    return res


def exercise(user, lesson_id, ex_id, answer):
    from .models import LtLesson
    lang = (lesson_id or "").split("-")[0]
    b = _bundle(lang)
    level, _u, les = _lesson(b, lesson_id)
    _live(lang, level)
    q = next((x for x in les.get("exercises") or [] if x.get("id") == ex_id), None)
    if q is None:
        raise TeachError("not_found", 404)
    eq = (b["course"].get("write") or {}).get("equivalents") or {}
    ok, right = C.grade(q, answer, eq)
    with transaction.atomic():
        row = LtLesson.objects.select_for_update().filter(user=user, lesson_id=lesson_id).first()
        if row is None:
            raise TeachError("lesson_not_started", 409)
        data = row.data or {}
        ex = data.setdefault("ex", {})
        prev = ex.get(ex_id) or {}
        # first answer counts; a later right answer is recorded but the
        # lesson's pass mark uses the first try (no guessing loop)
        if not prev:
            ex[ex_id] = {"ok": ok, "tries": 1}
        else:
            prev["tries"] = prev.get("tries", 1) + 1
        row.data = data
        row.save(update_fields=["data"])
    return {"ok": ok, "right": right, "explain": q.get("explain"), "lesson": _maybe_finish(les, row)}


def retry_exercises(user, lesson_id):
    """A learner below the pass mark may redo the exercises (the first-try
    record is cleared, the lesson stays not done) — honest second chance."""
    from .models import LtLesson
    row = LtLesson.objects.filter(user=user, lesson_id=lesson_id, done_at__isnull=True).first()
    if row is None:
        raise TeachError("not_found", 404)
    data = row.data or {}
    data["ex"] = {}
    row.data = data
    row.save(update_fields=["data"])
    return {"ok": True}


def task(user, lesson_id, text):
    from .models import LtLesson
    lang = (lesson_id or "").split("-")[0]
    b = _bundle(lang)
    level, _u, les = _lesson(b, lesson_id)
    _live(lang, level)
    if les.get("kind") not in ("writing", "speaking"):
        raise TeachError("bad_lesson")
    r = C.task_check(les, str(text or "")[:2000])
    with transaction.atomic():
        row = LtLesson.objects.select_for_update().filter(user=user, lesson_id=lesson_id).first()
        if row is None:
            raise TeachError("lesson_not_started", 409)
        data = row.data or {}
        prev = data.get("task") or {}
        data["task"] = {"passed": bool(prev.get("passed")) or r["passed"], "share": r["share"],
                        "words": r["words"], "tries": int(prev.get("tries", 0)) + 1}
        row.data = data
        row.save(update_fields=["data"])
    checks = [{"bn": c.get("bn"), "en": c.get("en"), "ok": h} for c, h in zip(les.get("checks") or [], r["hits"])]
    return dict(r, checks=checks, model=les.get("model"), lesson=_maybe_finish(les, row))


def task_ai(user, lesson_id, text, seconds=0):
    """AI feedback on an IELTS-style writing/speaking task (a lesson with
    ``ai_feedback``): the same paid call and price as the app's IELTS writing /
    speaking check (core.ielts_views, feature ielts.writing / ielts.speaking);
    an estimate, never an official band. Refunded when unusable."""
    from . import ielts_views as IV
    from .logic import ielts as IE
    from .models import LtLesson
    lang = (lesson_id or "").split("-")[0]
    b = _bundle(lang)
    level, _u, les = _lesson(b, lesson_id)
    _live(lang, level)
    fb = les.get("ai_feedback") or {}
    if les.get("kind") not in ("writing", "speaking") or fb.get("kind") not in ("writing", "speaking"):
        raise TeachError("bad_lesson")
    if not premium(user):
        raise TeachError("premium", 402)
    if not LtLesson.objects.filter(user=user, lesson_id=lesson_id).exists():
        raise TeachError("lesson_not_started", 409)
    text = str(text or "")[:IV.MAX_TEXT]
    if not IE.words(text):
        raise TeachError("empty")
    task = (les.get("task") or {}).get("en") or ""
    if fb["kind"] == "writing":
        state, block, charged = IV._run_ai(
            user, IV._WRITING_SYS,
            f"Task type: {IV._WRITING_TASK.get(fb.get('task') or 't2', IV._WRITING_TASK['t2'])}.\nQuestion: {task}\n"
            "Fill both the en and the bn fields.", text, "ielts.writing", IE.WRITING_CRITERIA)
    else:
        try:
            secs = max(0, min(int(seconds or 0), 900))
        except (TypeError, ValueError):
            secs = 0
        part = str(fb.get("part") or "p2")[1:2] or "2"
        state, block, charged = IV._run_ai(
            user, IV._SPEAKING_SYS,
            f"IELTS-style Speaking Part {part}. Question(s): {task}"
            + (f"\nThe learner spoke for about {secs} seconds." if secs else ""),
            text, "ielts.speaking", IE.SPEAKING_CRITERIA)
    return {"ai_state": state, "ai": block, "credits_charged": charged, "estimate_label": IE.ESTIMATE_LABEL}


# ------------------------------------------------------------------ review / mistakes
def review(user, lang, n=REVIEW_BATCH):
    from .models import LtCard
    b = _bundle(lang)
    live = set(C.live_levels(lang))
    rows = list(LtCard.objects.filter(user=user, lang=lang, due__lte=today()).order_by("due", "box")[:max(1, min(50, n))])
    salt = _salt(user)
    items = [dict(C.public_item(b, b["items"][r.item_id], salt), box=r.box, mistake=r.mistake)
             for r in rows if r.item_id in b["items"] and r.level in live]
    total_due = LtCard.objects.filter(user=user, lang=lang, due__lte=today()).count()
    return {"items": items, "due": total_due, "summary": summary(user, lang)}


def mistakes(user, lang):
    from .models import LtCard
    b = _bundle(lang)
    salt = _salt(user)
    rows = LtCard.objects.filter(user=user, lang=lang, mistake=True).order_by("-mistake_at")[:200]
    out = []
    for r in rows:
        it = b["items"].get(r.item_id)
        if not it:
            continue
        out.append(dict(C.public_item(b, it, salt), wrong=r.wrong_last, wrong_mode=r.wrong_mode,
                        at=r.mistake_at.isoformat() if r.mistake_at else None,
                        fixes=r.mistake_fixes, fixes_needed=C.MISTAKE_FIXES))
    return {"items": out, "count": len(out)}


# ------------------------------------------------------------------ goal / streak
def _goal(user, lang):
    from .models import LtDay
    last = LtDay.objects.filter(user=user, lang=lang).order_by("-day").values_list("goal", flat=True).first()
    return int(last or DEFAULT_GOAL)


def set_goal(user, lang, goal):
    from .models import LtDay
    try:
        goal = int(goal)
    except (TypeError, ValueError):
        raise TeachError("bad_goal")
    if goal not in GOALS:
        raise TeachError("bad_goal")
    _bundle(lang)
    row, _ = LtDay.objects.get_or_create(user=user, lang=lang, day=today(), defaults={"goal": goal})
    row.goal = goal
    row.save(update_fields=["goal"])
    return summary(user, lang)


def summary(user, lang):
    from .models import LtCard, LtDay
    d = today()
    days = {r.day: r for r in LtDay.objects.filter(user=user, lang=lang, day__gte=d - timedelta(days=400))}
    goal = _goal(user, lang)
    t = days.get(d)
    met = lambda r: r is not None and r.cards >= r.goal  # noqa: E731
    streak = 0
    cur = d if met(t) else d - timedelta(days=1)
    while met(days.get(cur)):
        streak += 1
        cur -= timedelta(days=1)
    best = run = 0
    for i in range(400, -1, -1):
        if met(days.get(d - timedelta(days=i))):
            run += 1
            best = max(best, run)
        else:
            run = 0
    week = [{"day": (d - timedelta(days=i)).isoformat(),
             "cards": (days.get(d - timedelta(days=i)).cards if days.get(d - timedelta(days=i)) else 0),
             "met": met(days.get(d - timedelta(days=i)))} for i in range(6, -1, -1)]
    return {"goal": goal, "goals": list(GOALS), "today": t.cards if t else 0, "met_today": met(t),
            "streak": streak, "best_streak": best, "week": week,
            "due": LtCard.objects.filter(user=user, lang=lang, due__lte=d).count(),
            "mistakes": LtCard.objects.filter(user=user, lang=lang, mistake=True).count(),
            "learned": LtCard.objects.filter(user=user, lang=lang, box__gte=1).count()}


# ------------------------------------------------------------------ unit tests
def _unit(b, unit_id):
    u = b["units"].get(unit_id)
    if not u:
        raise TeachError("not_found", 404)
    return u


def test_start(user, unit_id):
    from .models import LtAttempt
    lang = (unit_id or "").split("-")[0]
    b = _bundle(lang)
    u = _unit(b, unit_id)
    level = u.get("level")
    p = path(user, lang, level)
    st = next((x for x in p["units"] if x["id"] == unit_id), None)
    if st is None or st["test"]["state"] == "locked":
        raise TeachError("locked", 403)
    now = timezone.now()
    qs = (u.get("test") or {}).get("questions") or []
    att = LtAttempt.objects.create(user=user, lang=lang, level=level, kind="unit", ref=unit_id,
                                   expires_at=now + timedelta(minutes=UNIT_TEST_MINUTES))
    order = [q["id"] for q in qs]
    random.Random(att.pk).shuffle(order)
    att.detail = {"order": order}
    att.save(update_fields=["detail"])
    byid = {q["id"]: q for q in qs}
    return {"attempt": att.pk, "minutes": UNIT_TEST_MINUTES, "expires_at": att.expires_at.isoformat(),
            "pass_pct": (u.get("test") or {}).get("pass_pct", 60),
            "questions": [C.strip_question(byid[i], att.pk) for i in order],
            "practice_label": C.PRACTICE_LABEL}


def _grade_objective(questions, answers, eq):
    items, right = [], 0
    for q in questions:
        a = answers.get(q["id"]) if isinstance(answers, dict) else None
        ok, r = C.grade(q, a, eq) if a not in (None, "", []) else (False, C.grade(q, None, eq)[1])
        right += 1 if ok else 0
        items.append({"id": q["id"], "ok": ok, "your": a, "right": r, "explain": q.get("explain"),
                      "skill": q.get("skill")})
    return right, items


def _finish_attempt(att, score, total, items, extra=None, pass_pct=60):
    now = timezone.now()
    n = max(1, len(items))
    too_fast = (now - att.started_at).total_seconds() < C.MIN_SEC_PER_Q * n
    late = now > att.expires_at + timedelta(seconds=60)
    att.submitted_at = now
    att.score, att.total = score, total
    att.pct = int(round(100.0 * score / total)) if total else 0
    att.counted = not too_fast and not late
    att.passed = att.counted and att.pct >= pass_pct
    att.detail = dict(att.detail or {}, items=items, too_fast=too_fast, late=late, **(extra or {}))
    att.save()
    return {"attempt": att.pk, "score": score, "total": total, "pct": att.pct, "passed": att.passed,
            "counted": att.counted, "too_fast": too_fast, "late": late, "pass_pct": pass_pct,
            "items": items, "practice_label": C.PRACTICE_LABEL}


def test_submit(user, attempt_id, answers):
    from .models import LtAttempt
    with transaction.atomic():
        att = LtAttempt.objects.select_for_update().filter(pk=attempt_id, user=user, kind="unit").first()
        if att is None:
            raise TeachError("not_found", 404)
        if att.submitted_at:
            raise TeachError("already_submitted", 409)
        b = _bundle(att.lang)
        u = _unit(b, att.ref)
        qs = (u.get("test") or {}).get("questions") or []
        eq = (b["course"].get("write") or {}).get("equivalents") or {}
        right, items = _grade_objective(qs, answers or {}, eq)
        weak = sorted({i["skill"] for i in items if not i["ok"] and i.get("skill")})
        return _finish_attempt(att, right, len(qs), items, {"weak": weak},
                               (u.get("test") or {}).get("pass_pct", 60))


# ------------------------------------------------------------------ practice exam
def _exam(b, exam_id):
    for lvl, lv in b["levels"].items():
        for e in lv["exams"]:
            if e.get("id") == exam_id:
                return lvl, e
    raise TeachError("not_found", 404)


def exam_modules_left(user, now=None, lang=None):
    if premium(user):
        return None
    free = free_courses()
    if lang and lang in free:
        return None
    from .models import LtAttempt
    now = now or timezone.now()
    used = LtAttempt.objects.filter(user=user, kind="exam", started_at__gte=now - timedelta(days=7)).exclude(
        lang__in=free).count()
    return max(0, FREE_EXAM_MODULES_PER_WEEK - used)


def exam_state(user, exam_id):
    from .models import LtAttempt
    lang = (exam_id or "").split("-")[0]
    b = _bundle(lang)
    level, e = _exam(b, exam_id)
    _live(lang, level)
    p = path(user, lang, level)
    open_ = any(x["id"] == exam_id and x["state"] == "open" for x in p["exams"])
    mods = []
    best = {}
    for a in LtAttempt.objects.filter(user=user, kind="exam", ref=exam_id, counted=True):
        best[a.module] = max(best.get(a.module, 0), a.pct)
    for m in e.get("modules") or []:
        nq = sum(len(pt.get("questions") or []) or 1 for pt in m.get("parts") or [])
        mods.append({"id": m["id"], "skill": m.get("skill"), "title": m.get("title"), "minutes": m.get("minutes"),
                     "parts": len(m.get("parts") or []), "questions": nq,
                     "best_pct": best.get(m["id"]), "done": m["id"] in best})
    total = None
    if mods and all(x["done"] for x in mods):
        total = int(round(sum(x["best_pct"] for x in mods) / len(mods)))
    pass_pct = e.get("pass_pct", 60)
    out = {"id": exam_id, "level": level, "title": e.get("title"), "label": e.get("label"),
           "open": open_, "modules": mods, "total_pct": total, "pass_pct": pass_pct,
           "passed": total is not None and total >= pass_pct,
           "free_modules_left_week": exam_modules_left(user, lang=lang), "premium": premium(user),
           "practice_label": C.PRACTICE_LABEL}
    if out["passed"]:
        try:
            from . import learn_cert
            out["certificate"] = learn_cert.offer_for_result(user, lang, level, total)
        except Exception:  # noqa: BLE001
            out["certificate"] = None
    return out


def exam_start(user, exam_id, module):
    from .models import LtAttempt
    st = exam_state(user, exam_id)
    if not st["open"]:
        raise TeachError("locked", 403)
    left = st["free_modules_left_week"]
    if left is not None and left <= 0:
        raise TeachError("premium", 402, reason_detail="week_used")
    b = _bundle(exam_id.split("-")[0])
    level, e = _exam(b, exam_id)
    m = next((x for x in e.get("modules") or [] if x.get("id") == module), None)
    if m is None:
        raise TeachError("not_found", 404)
    now = timezone.now()
    att = LtAttempt.objects.create(user=user, lang=b["course"]["lang"], level=level, kind="exam", ref=exam_id,
                                   module=module, expires_at=now + timedelta(minutes=int(m.get("minutes") or 20)))
    parts = []
    for pt in m.get("parts") or []:
        po = {k: pt.get(k) for k in ("id", "instructions", "task", "min_words", "plays") if pt.get(k) is not None}
        if pt.get("text"):
            # reading: the German text only (meanings are shown after marking)
            po["text"] = {"target": pt["text"].get("target")}
        if pt.get("checks"):
            po["checks"] = [{"bn": c.get("bn"), "en": c.get("en")} for c in pt["checks"]]
        po["questions"] = [C.strip_question(q, att.pk) for q in pt.get("questions") or []]
        parts.append(po)
    return {"attempt": att.pk, "module": module, "skill": m.get("skill"), "minutes": m.get("minutes"),
            "expires_at": att.expires_at.isoformat(), "parts": parts, "label": e.get("label"),
            "practice_label": C.PRACTICE_LABEL}


def exam_submit(user, attempt_id, answers):
    """answers = {question_id: answer, part_id: text (writing) | transcript (speaking)}."""
    from .models import LtAttempt
    with transaction.atomic():
        att = LtAttempt.objects.select_for_update().filter(pk=attempt_id, user=user, kind="exam").first()
        if att is None:
            raise TeachError("not_found", 404)
        if att.submitted_at:
            raise TeachError("already_submitted", 409)
        b = _bundle(att.lang)
        _lvl, e = _exam(b, att.ref)
        m = next(x for x in e["modules"] if x["id"] == att.module)
        eq = (b["course"].get("write") or {}).get("equivalents") or {}
        answers = answers if isinstance(answers, dict) else {}
        score = total = 0.0
        items = []
        for pt in m.get("parts") or []:
            qs = pt.get("questions") or []
            if qs:
                right, its = _grade_objective(qs, answers, eq)
                score += right
                total += len(qs)
                items.extend(its)
            else:
                # writing / speaking task: checks covered (80 %) + length (20 %),
                # 5 points per task — a rule-based ESTIMATE, labelled as such
                text = str(answers.get(pt["id"]) or "")[:3000]
                r = C.task_check(pt, text)
                words_ok = 1.0 if r["words"] >= r["min_words"] else (r["words"] / r["min_words"] if r["min_words"] else 1.0)
                pts = round(5 * (0.8 * r["share"] + 0.2 * words_ok), 2) if text.strip() else 0.0
                score += pts
                total += 5
                items.append({"id": pt["id"], "ok": r["passed"], "points": pts, "max": 5, "words": r["words"],
                              "checks": [{"bn": c.get("bn"), "en": c.get("en"), "ok": h}
                                         for c, h in zip(pt.get("checks") or [], r["hits"])],
                              "model": pt.get("model"), "estimate": True, "skill": m.get("skill")})
        return _finish_attempt(att, round(score, 2), total, items, {"module": att.module},
                               e.get("pass_pct", 60))


# ------------------------------------------------------------------ owner / economics
def economics():
    """Profit Guard (40 % worst case). Lessons, audio (phone TTS) and the
    speak check (phone speech-to-text) run on the phone: no AI and no paid
    API. The only cost is our server: a heavy learner = 400 API calls/day of
    ~6 KB, 30 days, at a conservative BDT 0.02 per MB-served + CPU share."""
    from .logic import plan_book as PB
    calls, kb, days = 400, 6, 30
    mb = calls * kb * days / 1024.0
    cost_bdt = round(mb * 0.02 + calls * days * 0.00005, 2)
    price = PB.APPROVED["premium"][0]
    net = price * PB.NET_PCT - price * PB.OVERHEAD_PCT
    return {"heavy_user_cost_bdt": cost_bdt, "premium_price_bdt": price,
            "profit_pct": round((net - cost_bdt) / price, 4), "ai_cost_bdt": 0.0}
