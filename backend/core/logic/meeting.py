"""meeting — pure rules for office / team meetings (row 60, P2 #14; mockup 05).

A meeting is a THIN layer over My Circle group calls (logic/group_call,
views_group_calls): the meeting holds the title, host, time, join code,
waiting room, admitted list and the AI-notes switch; the live audio/video is
an ordinary GroupCall room (mesh, same signalling, TURN, sweeps, limits).
No Django imports here, so these rules are unit-tested without a DB.
"""
from __future__ import annotations

import json
import math
import re
import secrets

from . import group_call as GC

# a meeting seats what the group-call mesh seats — the cap MEASURED on CI by
# the headless WebRTC mesh load test (tools/meshload, .github/workflows/
# meshload.yml; evidence in tools/meshload/RESULT.json, pinned by
# core.tests_meeting.MeshCapProofTests). Owner 24 Dec: no new paid server
# without the owner — "25 people, 90 min" needs an SFU
# (owner_actions/MEETING_SFU_COST_PLAN_BN.md).
MAX_PEOPLE = GC.MAX_PEOPLE
TITLE_MAX = 120
DEFAULT_MINUTES = 45
MAX_MINUTES = 240

# join code like the mockup's "KDR-4821": no 0/O, 1/I/L look-alikes
CODE_LETTERS = "ABCDEFGHJKMNPQRSTUVWXYZ"
CODE_DIGITS = "23456789"
CODE_RE = re.compile(r"^[A-Z]{3}-?[0-9]{4}$")

# meeting states
STATES = ("scheduled", "live", "ended", "canceled")
OPEN_STATES = ("scheduled", "live")

# participant states
P_STATES = ("host", "waiting", "admitted", "denied", "removed")
INSIDE = ("host", "admitted")         # may read the meeting + its minutes
SEATED_P = INSIDE                     # counted against MAX_PEOPLE

# AI notes: what one phone may send (its OWN speaker's words, transcribed on
# the phone); the server never receives audio
NOTE_LINE_MAX = 500
NOTE_LINES_MAX = 2000                 # per meeting
NOTES_CHARS_FOR_AI = 24000            # newest lines win when longer

# join-code guessing guard (per user)
CODE_TRIES = 10
CODE_TRIES_WINDOW_S = 600


def new_code(rand=None):
    r = rand or secrets.SystemRandom()
    return "%s-%s" % ("".join(r.choice(CODE_LETTERS) for _ in range(3)),
                      "".join(r.choice(CODE_DIGITS) for _ in range(4)))


def norm_code(raw):
    """'kdr 4821' / 'KDR4821' / a link '.../m/KDR-4821' -> 'KDR-4821' or ''."""
    s = str(raw or "").strip().upper()
    if "/" in s:
        s = s.rstrip("/").rsplit("/", 1)[-1]
    s = re.sub(r"[\s_]", "", s)
    if not CODE_RE.match(s):
        return ""
    s = s.replace("-", "")
    return s[:3] + "-" + s[3:]


def link_path(code):
    return "/m/" + code


def clean_title(raw):
    t = re.sub(r"\s+", " ", str(raw or "")).strip()
    return t[:TITLE_MAX]


def clamp_minutes(raw):
    try:
        m = int(raw)
    except (TypeError, ValueError):
        return DEFAULT_MINUTES
    return max(5, min(MAX_MINUTES, m))


def seats_used(p_states):
    return sum(1 for s in p_states if s in SEATED_P)


def can_admit(p_states):
    return seats_used(p_states) < MAX_PEOPLE


def join_state(waiting_room, is_host):
    """State of a person who just used the code."""
    if is_host:
        return "host"
    return "waiting" if waiting_room else "admitted"


def may_toggle_ai_notes(meeting_state, turn_on):
    """Switching AI notes ON is allowed only before the meeting starts, so
    everyone who enters is told before a word is noted; switching OFF is
    allowed any time."""
    if not turn_on:
        return True
    return meeting_state == "scheduled"


def clean_line(raw):
    t = re.sub(r"\s+", " ", str(raw or "")).strip()
    return t[:NOTE_LINE_MAX]


def notes_text(lines, max_chars=NOTES_CHARS_FOR_AI):
    """[(speaker, text)] oldest first -> 'Name: text' lines, keeping the
    NEWEST lines when the whole text is too long."""
    out, size = [], 0
    for who, text in reversed(list(lines)):
        row = "%s: %s" % ((who or "?").strip()[:40], text)
        if size + len(row) + 1 > max_chars:
            break
        out.append(row)
        size += len(row) + 1
    return "\n".join(reversed(out))


# ---------------------------------------------------------------- price
# The minutes price is set through Profit Guard (owner 24 Dec): the WORST
# provider cost of this exact job, at >= 40 % profit on the cheapest credit
# (plan_book.level_credits), shown BEFORE the host taps Write summary.
MINUTES_OUT_TOKENS = 1500          # the answer cap passed to ai.generate
PROMPT_SLACK_TOKENS = 600          # injection guard, PII token note, wrapping


def est_tokens(text):
    """A deliberately HIGH token count for `text`: ASCII at 2 chars a token
    (real English is ~4), any other script (Bangla) at 1.25 tokens a char
    (real Bangla is ~0.5-1). Used only to price the worst case."""
    text = text or ""
    ascii_n = sum(1 for ch in text if ord(ch) < 128)
    return int(math.ceil(ascii_n * 0.5 + (len(text) - ascii_n) * 1.25))


def job_cost_usd(in_tokens, out_tokens, price):
    """USD for one call at a price row {in, out, cache_write}; input is
    counted at the dearer of plain input and cache write."""
    p = price or {}
    in_price = max(float(p.get("in", 0) or 0), float(p.get("cache_write", 0) or 0))
    return (in_tokens * in_price + out_tokens * float(p.get("out", 0) or 0)) / 1e6


def worst_notes_text():
    """The longest notes the AI can ever get (all Bangla, at the cap)."""
    return "অ" * NOTES_CHARS_FOR_AI


# ---------------------------------------------------------------- minutes
LANG_NAME = {"bn": "Bangla (Bengali script)", "en": "English"}

MINUTES_TASK = (
    "You write the minutes of a team meeting held on Assisto (Bangladesh). "
    "DATA is the meeting's notes: one line per spoken sentence, 'Name: words', "
    "oldest first; the words were transcribed on each speaker's phone and can "
    "have small mistakes. Meeting title: {title}. Meeting date (Asia/Dhaka): "
    "{date}. People in the meeting: {people}. Write EVERYTHING in {lang}. "
    "Reply with ONLY one JSON object, no prose before or after: "
    "{\"short\": \"2-3 sentences: what the meeting was about and its main "
    "outcome\", \"decisions\": [\"one decision per item, clear and "
    "complete\"], \"tasks\": [{\"what\": \"the task\", \"who\": \"a name "
    "from the people list or null\", \"when\": \"YYYY-MM-DD or null\", "
    "\"when_text\": \"the deadline as said, or null\"}], \"open_questions\": "
    "[\"anything left undecided\"]}. Rules: only what DATA says; never "
    "invent a decision, a name, a number or a date; a task's who must be a "
    "person from the list or null; keep amounts and names exactly; at most "
    "10 decisions, 15 tasks and 5 open questions; empty lists when there is "
    "nothing.")


def minutes_task(title, date_iso, people, lang):
    return (MINUTES_TASK.replace("{title}", clean_title(title) or "-")
            .replace("{date}", date_iso or "-")
            .replace("{people}", ", ".join(p for p in people if p) or "-")
            .replace("{lang}", LANG_NAME.get(lang, LANG_NAME["bn"])))


def _s(v, n):
    if not isinstance(v, str):
        return None
    v = re.sub(r"\s+", " ", v).strip()
    return v[:n] or None


def _date(v):
    s = _s(v, 10)
    if s and re.match(r"^\d{4}-\d{2}-\d{2}$", s):
        return s
    return None


def parse_minutes(raw, people=()):
    """Validate the model's JSON into stored minutes, or None when unusable
    (no JSON, or not even a short summary). `who` outside the people list
    becomes null — the AI never assigns work to someone not in the room."""
    m = re.search(r"\{.*\}", str(raw or ""), re.S)
    if not m:
        return None
    try:
        obj = json.loads(m.group(0))
    except ValueError:
        return None
    if not isinstance(obj, dict):
        return None
    short = _s(obj.get("short"), 600)
    if not short:
        return None
    names = {p.strip().lower(): p.strip() for p in people if p and p.strip()}

    def strs(key, cap, n):
        v = obj.get(key)
        out = []
        for it in v if isinstance(v, list) else []:
            s = _s(it, n)
            if s:
                out.append(s)
            if len(out) >= cap:
                break
        return out

    tasks = []
    raw_tasks = obj.get("tasks")
    for t in raw_tasks if isinstance(raw_tasks, list) else []:
        if not isinstance(t, dict):
            continue
        what = _s(t.get("what"), 200)
        if not what:
            continue
        who = _s(t.get("who"), 60)
        who = names.get(who.lower()) if who else None
        tasks.append({"what": what, "who": who, "when": _date(t.get("when")),
                      "when_text": _s(t.get("when_text"), 40)})
        if len(tasks) >= 15:
            break
    return {"short": short, "decisions": strs("decisions", 10, 300),
            "tasks": tasks, "open_questions": strs("open_questions", 5, 300)}


# ---------------------------------------------------------------- texts
T = {
    "not_found": ("মিটিংটি পাওয়া যায়নি।", "Meeting not found."),
    "bad_code": ("কোডটি ঠিক নেই। যেমন: KDR-4821", "That code is not right. Example: KDR-4821"),
    "too_many": ("অনেকবার ভুল কোড দেওয়া হয়েছে। ১০ মিনিট পর আবার চেষ্টা করুন।",
                 "Too many wrong codes. Try again in 10 minutes."),
    "closed": ("মিটিংটি শেষ বা বাতিল হয়ে গেছে।", "This meeting has ended or was canceled."),
    "unavailable": ("এই মিটিংয়ে যোগ দেওয়া যাচ্ছে না।", "You can't join this meeting."),
    "host_only": ("শুধু হোস্ট এটা করতে পারেন।", "Only the host can do this."),
    "full": ("এই মিটিংয়ে সর্বোচ্চ %d জন থাকতে পারেন।" % MAX_PEOPLE,
             "A meeting can have at most %d people." % MAX_PEOPLE),
    "waiting": ("হোস্ট আপনাকে ঢুকতে দিলে মিটিংয়ে যোগ দিতে পারবেন।",
                "You can join when the host lets you in."),
    "not_live": ("মিটিং এখনো শুরু হয়নি।", "The meeting has not started yet."),
    "no_title": ("মিটিংয়ের একটি নাম দিন।", "Give the meeting a name."),
    "ai_on_late": ("মিটিং শুরু হওয়ার পর AI নোট চালু করা যায় না — সবাইকে আগে জানাতে হয়।",
                   "AI notes can't be turned on after the meeting starts — "
                   "everyone must be told first."),
    "ai_off": ("এই মিটিংয়ে AI নোট বন্ধ।", "AI notes are off in this meeting."),
    "not_in_call": ("আগে মিটিংয়ে যোগ দিন।", "Join the meeting first."),
    "no_notes": ("কোনো নোট নেই, তাই সারাংশ বানানো যায়নি। কোনো ক্রেডিট কাটা হয়নি।",
                 "There are no notes, so no summary was made. No credits were used."),
    "busy": ("সারাংশ তৈরি হচ্ছে, একটু পর দেখুন।", "The summary is being written; check again shortly."),
    "ai_unclear": ("AI ঠিকমতো সারাংশ লিখতে পারেনি — কোনো ক্রেডিট কাটা হয়নি। আবার চেষ্টা করুন।",
                   "AI couldn't write a proper summary — no credits were used. Please try again."),
    "ai_cut": ("সারাংশ মাঝপথে কেটে গেছে — কোনো ক্রেডিট কাটা হয়নি। আবার চেষ্টা করুন।",
               "The summary was cut off — no credits were used. Please try again."),
    "no_key": ("AI এখনো যুক্ত হয়নি।", "AI is not connected yet."),
    "credits": ("যথেষ্ট ক্রেডিট নেই।", "Not enough credits."),
    "price_changed": ("নোট বেড়েছে, তাই সারাংশের দাম বদলেছে। নতুন দাম দেখে আবার চাপুন। কোনো ক্রেডিট কাটা হয়নি।",
                      "The notes grew, so the summary price changed. Check the new price and tap "
                      "again. No credits were used."),
    "user_limit": ("আজকের AI সীমা শেষ।", "Today's AI limit is reached."),
    "ai_down": ("এখন AI পাওয়া গেল না — কোনো ক্রেডিট কাটা হয়নি। একটু পর চেষ্টা করুন।",
                "AI is not available now — no credits were used. Try again shortly."),
    # shown to everyone who enters a meeting with AI notes on
    "ai_notice": ("এই মিটিংয়ে AI নোট চালু: আপনার কথা আপনার ফোনেই লেখায় রূপ নেয়, শুধু সেই লেখা "
                  "দিয়ে সারাংশ হয়। কোনো রেকর্ডিং হয় না। সারাংশ শুধু মিটিংয়ের লোকেরা দেখেন।",
                  "AI notes are on in this meeting: your words become text on your own "
                  "phone and only that text is used for the summary. Nothing is recorded. "
                  "Only the people in the meeting can see the summary."),
    "ai_badge": ("AI-র লেখা। পাঠানোর আগে দেখে নিন — ভুল থাকলে এখানেই ঠিক করুন।",
                 "Written by AI. Check before sending — fix any mistake right here."),
}


def text(key, lang):
    bn, en = T[key]
    return en if lang == "en" else bn
