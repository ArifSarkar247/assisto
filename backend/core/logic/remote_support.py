"""remote_support — pure rules for "help on your phone" (row 60, P2 #14;
mockup 04: 04_remote_ask = the person getting help, 04_remote_helper = the
helper).

A support session is a CONSENT record over an ordinary My Circle 1:1 call
(views_c2_calls): the live screen picture travels on that call's video
sender exactly like in-call screen share (app/lib/calls/screen_share.dart);
the server never receives, sees or records the screen. The session adds:
who helps whom, the helped person's yes (every session, on her own phone),
a hard time limit, "pointer" hints from the helper and the audit trail the
helped person can read.

PERMANENT OWNER RULE (24 Dec, mockup 04 yes): ONLY "see screen + draw
arrows + talk". There is NO phone control, no input injection and no
Accessibility service — not stored, not switchable, not planned. CI guards:
core.tests_remote_support.NoControlGuardTests and
app/test/remote_support_no_control_guard_test.dart.

No Django imports here, so these rules are unit-tested without a DB.
"""
from __future__ import annotations

import re
import secrets

# ---------------------------------------------------------------- states
# asking  = waiting for the helper (the helped person asked, or her code is
#           not used yet)
# consent = the helper is known and ready; waiting for the HELPED person's
#           "Yes, show" on her own phone (always the last step before live)
# live    = she is sharing; either side may end at once
# closed  = over (see END_REASONS)
STATES = ("asking", "consent", "live", "closed")
OPEN_STATES = ("asking", "consent", "live")
WAITING_STATES = ("asking", "consent")

END_REASONS = ("declined", "canceled", "expired", "ended", "time_up",
               "call_ended", "blocked")

VIA = ("circle", "code")
ROLES = ("helper", "helped")

# ---------------------------------------------------------------- limits
ASK_TTL_S = 120              # a circle ask rings for 2 minutes
CODE_TTL_S = 600             # a code is good for 10 minutes, once
CONSENT_TTL_S = 120          # her yes must come within 2 minutes
DEFAULT_MINUTES = 30
MAX_MINUTES = 60             # hard cap for a circle helper
CODE_MAX_MINUTES = 15        # someone outside her circle: shorter
CODE_LEN = 6
CODE_RE = re.compile(r"^[0-9]{6}$")

# guessing / spam guards (per user, cache windows)
CODE_TRIES = 5               # wrong codes a helper may type ...
CODE_TRIES_WINDOW_S = 600    # ... per 10 minutes
CODES_PER_HOUR = 6           # codes one person may make per hour
ASKS_PER_HOUR = 10           # circle asks one person may send per hour

# pointer / guide hints (helper -> her screen)
GUIDE_KINDS = ("arrow", "circle", "tap", "clear")
GUIDE_PER_10S = 40
GUIDE_NOTE_MAX = 80

# ---------------------------------------------------------------- what the
# app MUST do (the server cannot see the screen) — returned in every
# snapshot so the rule travels with the data, and listed in
# .phaseB/REMOTE_SUPPORT_ENGINE.md for the app work after mockup 04 yes.
SENSITIVE_RULE = {
    "cover_sensitive": True,          # never switchable off by either side
    "categories": ["mobile_money", "bank", "password", "otp", "pin_pad",
                   "card", "assisto_vault", "assisto_lock"],
    "app_must": [
        "black out the shared picture while a mobile-money (bKash, Nagad, "
        "Rocket, Upay), bank or card app is in front",
        "black out any window with FLAG_SECURE, a password / PIN field or "
        "a PIN pad, and Assisto's own vault / app-lock screens",
        "hide notification contents (OTP SMS) from the shared picture",
        "tell the helper only 'her screen is covered' (support.screen "
        "covered=true), never which app",
    ],
}


def new_code(rand=None):
    r = rand or secrets.SystemRandom()
    return "".join(r.choice("0123456789") for _ in range(CODE_LEN))


def norm_code(raw):
    """'482 917' / '482-917' -> '482917', or '' when not 6 digits. Bangla
    digits (০-৯) are accepted, since she may read them off a Bangla screen."""
    s = str(raw or "").strip()
    s = s.translate(str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789"))
    s = re.sub(r"[\s\-_.]", "", s)
    return s if CODE_RE.match(s) else ""


def show_code(code):
    """'482917' -> '482 917' (the mockup's way to read it aloud)."""
    return code[:3] + " " + code[3:] if code and len(code) == 6 else code


def clamp_minutes(raw, via="circle"):
    cap = CODE_MAX_MINUTES if via == "code" else MAX_MINUTES
    try:
        m = int(raw)
    except (TypeError, ValueError):
        m = DEFAULT_MINUTES
    return max(5, min(cap, m))


def first_state(asked_by):
    """A circle ask by the helper goes straight to her consent sheet; an ask
    by the helped person first needs the helper to agree."""
    return "consent" if asked_by == "helper" else "asking"


def accept_step(state, side):
    """The next state when `side` taps accept, or None when not theirs.
    The helped person's yes is ALWAYS the step that starts sharing, and the
    helper can never start it."""
    if state == "asking" and side == "helper":
        return "consent"
    if state == "consent" and side == "helped":
        return "live"
    return None


# The helper can never tap for her (permanent owner rule): there is no
# control state, endpoint or switch anywhere. Kept as a constant so every
# snapshot says it plainly and tests can pin it.
CAN_CONTROL = False

# ---------------------------------------------------------------- relay
# owner 016 (24 Dec): the screen call needs no video plan while a session is
# live (her -> that helper only). It runs PEER-TO-PEER; our TURN relay is
# only the ICE fallback. Relayed minutes are booked to Profit Guard at the
# WORST-case bitrate, free relayed minutes are capped per helped person per
# month, and the exception stops while Profit Guard is "over" (variable cost
# above 60 % of net revenue = the 40 % rule).
RELAY_WORST_KBPS = 1500 + 52     # per direction: a 720p helper camera (the
                                 # dearer side; her screen is capped at 1 Mbit/s)
                                 # + Opus 52 kbit/s with overhead
FREE_RELAY_MIN_MONTH = 120       # free relayed screen-call minutes / helped person


def relay_minutes(start, end):
    """Whole minutes (rounded UP) between start and end; 0 when unknown."""
    if not start or not end or end <= start:
        return 0
    s = (end - start).total_seconds()
    return int(s // 60) + (1 if s % 60 else 0)


def clean_guide(payload):
    """Validate one pointer hint -> dict, or None. Coordinates are fractions
    of her screen (0..1) so phone sizes do not matter."""
    if not isinstance(payload, dict):
        return None
    kind = str(payload.get("kind") or "")
    if kind not in GUIDE_KINDS:
        return None
    out = {"kind": kind}
    if kind == "clear":
        return out
    for key in ("x", "y"):
        try:
            v = float(payload.get(key))
        except (TypeError, ValueError):
            return None
        if not 0.0 <= v <= 1.0:
            return None
        out[key] = round(v, 4)
    if kind == "arrow":
        # optional tail; default: the arrow points from lower right
        for key in ("x2", "y2"):
            if payload.get(key) is None:
                continue
            try:
                v = float(payload.get(key))
            except (TypeError, ValueError):
                return None
            if not 0.0 <= v <= 1.0:
                return None
            out[key] = round(v, 4)
    note = re.sub(r"\s+", " ", str(payload.get("note") or "")).strip()
    if note:
        out["note"] = note[:GUIDE_NOTE_MAX]
    return out


def duration_s(accepted_at, ended_at):
    if not accepted_at or not ended_at:
        return 0
    return max(0, int((ended_at - accepted_at).total_seconds()))


# ---------------------------------------------------------------- texts
T = {
    "not_found": ("সাহায্যের অনুরোধটি পাওয়া যায়নি।", "Help request not found."),
    "not_circle": ("শুধু আপনার সার্কেলের মানুষকে এভাবে অনুরোধ করা যায়। সার্কেলের বাইরে হলে কোড ব্যবহার করুন।",
                   "You can ask only people in your Circle this way. For someone else, use a code."),
    "unavailable": ("এখন এটা করা যাচ্ছে না।", "This can't be done now."),
    "bad_code": ("কোডটি ঠিক নেই বা মেয়াদ শেষ। ৬ সংখ্যার নতুন কোড চেয়ে নিন।",
                 "That code is wrong or has expired. Ask for a new 6-digit code."),
    "too_many": ("অনেকবার ভুল কোড দেওয়া হয়েছে। ১০ মিনিট পর আবার চেষ্টা করুন।",
                 "Too many wrong codes. Try again in 10 minutes."),
    "too_many_asks": ("অনেকবার চাওয়া হয়েছে। একটু পর আবার চেষ্টা করুন।",
                      "Too many requests. Please try again a little later."),
    "own_code": ("নিজের কোড নিজে ব্যবহার করা যায় না।", "You can't use your own code."),
    "busy": ("আরেকটি সাহায্য চলছে। আগে সেটি শেষ করুন।",
             "Another help session is open. End it first."),
    "not_yours": ("এই ধাপটি অন্যজনের।", "This step is for the other person."),
    "closed": ("সাহায্য শেষ হয়ে গেছে।", "This help session has ended."),
    "not_live": ("স্ক্রিন এখন দেখানো হচ্ছে না।", "The screen is not being shown now."),
    "helper_only": ("শুধু সাহায্যকারী তীর দেখাতে পারেন।", "Only the helper can point."),
    "helped_only": ("শুধু যাঁর ফোন, তিনিই এটা ঠিক করেন।",
                    "Only the person whose phone it is can decide this."),
    "bad_call": ("এই কলটি আপনাদের দুজনের চলমান কল নয়।", "That is not a live call between you two."),
    "bad_guide": ("ভুল তীরের তথ্য।", "Invalid pointer."),
    "slow_down": ("একটু ধীরে।", "Slow down a little."),
    # her consent sheet (04_remote_ask)
    "ask_title": ("%s আপনার ফোনের স্ক্রিন দেখতে চান — দেখাবেন?",
                  "Show %s your phone screen?"),
    "can_see": ("আপনার স্ক্রিন দেখতে পারবেন", "Can see your screen"),
    "can_point": ("কোথায় চাপতে হবে, তীর দিয়ে দেখাতে পারবেন", "Can draw arrows to show where to tap"),
    "can_talk": ("আপনার সাথে কথা বলতে পারবেন", "Can talk to you"),
    "cannot_tap": ("আপনার হয়ে কিছু চাপতে পারবেন না", "Cannot tap anything for you"),
    "covered": ("bKash, Nagad, ব্যাংক বা পাসওয়ার্ডের পাতা নিজে থেকেই ঢাকা থাকবে। "
                "উপরের লাল দাগে চাপ দিলেই সাথে সাথে বন্ধ।",
                "bKash, Nagad, bank or password screens are covered automatically. "
                "Tap the red bar on top to stop at once."),
    "from_circle": ("আপনার সার্কেল থেকে", "From your Circle"),
    "not_in_circle": ("ইনি আপনার সার্কেলে নেই। অচেনা কেউ ফোন করে কোড চাইলে দেবেন না — "
                      "ব্যাংক, bKash বা Assisto কখনো স্ক্রিন দেখতে চায় না।",
                      "This person is not in your Circle. Never give a code to someone who "
                      "called you out of the blue — banks, bKash and Assisto never ask to see "
                      "your screen."),
    "read_code": ("অথবা এই কোডটি %s-কে ফোনে পড়ে শোনান:", "Or read this code to %s on the phone:"),
    "read_code_any": ("যিনি সাহায্য করবেন, তাঁকে এই কোডটি পড়ে শোনান:",
                      "Read this code to the person helping you:"),
    # the always-visible bars
    "bar_helped": ("%s দেখছেন · বন্ধ করতে চাপুন", "%s is viewing · tap to stop"),
    "bar_helper": ("%s-এর স্ক্রিন দেখছেন", "Viewing %s's screen"),
    "helper_note": ("শুধু দেখা ও তীর দেখানো। %s যেকোনো সময় বন্ধ করতে পারেন।",
                    "View and draw only. %s can stop it any time."),
    "screen_covered": ("ওঁর স্ক্রিন এখন ঢাকা (ব্যক্তিগত পাতা খোলা)।",
                       "Their screen is covered now (a private page is open)."),
    # push (only once the app ships the 'remote_support' push kind)
    "push_offer": ("%s আপনাকে ফোনে সাহায্য করতে চান", "%s wants to help on your phone"),
    "push_ask": ("%s ফোনে সাহায্য চাইছেন", "%s is asking for help on the phone"),
    "push_ready": ("%s সাহায্য করতে তৈরি — দেখাবেন কিনা আপনি ঠিক করুন",
                   "%s is ready to help — you decide whether to show"),
}


def text(key, lang, *args):
    bn, en = T[key]
    s = en if lang == "en" else bn
    return s % args if args else s


def consent_sheet(lang, helper_name, via, code=""):
    """Everything 04_remote_ask shows, in her language."""
    sheet = {
        "title": text("ask_title", lang, helper_name or "?"),
        "from": text("from_circle" if via == "circle" else "not_in_circle", lang),
        "can": [text("can_see", lang), text("can_point", lang),
                text("can_talk", lang)],
        "cannot": [text("cannot_tap", lang)],
        "covered": text("covered", lang),
        "warn": via == "code",
    }
    if code:
        sheet["code"] = show_code(code)
        sheet["code_hint"] = (text("read_code", lang, helper_name)
                              if helper_name else text("read_code_any", lang))
    return sheet
