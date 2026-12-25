"""
Assisto AI Chat (Part 3) — ChatGPT-like multi-turn chat with history.

Endpoints (all /api/v1/, DRF Token auth):
  GET    chat/sessions?query=          list sessions (pinned first, then recent;
                                        optional search over title + message text)
  POST   chat/sessions                 create an empty session
  PATCH  chat/sessions/<id>            {title?, pinned?, archived?}
  DELETE chat/sessions/<id>            delete a session
  GET    chat/sessions/<id>/messages   full transcript
  POST   chat/sessions/<id>/send       {text} -> append user msg + produce reply
  GET/POST chat/sessions/<id>/stream   SSE token stream of the reply
  POST   chat/sessions/<id>/regenerate {edit?} -> re-answer the last user turn
  GET    chat/status                   {ai_available, reason, free} (aivoice)

Routing (the single source of truth is `_produce_reply`):
  * AI key enabled + under budget/limit + guard not 'over'  -> ai.generate() with
    the FULL prior-turn context + a user-data summary; credits charged via
    billing.charge('ai_msg_<tier>') with effective_tier (profit-guard downgrade);
    refund-on-provider-failure is handled inside ai.generate. The stored assistant
    message carries meta {model, credits, cost_usd, source:'ai'}.
  * No key / kill-switch / guard 'over' / provider failure  -> Brain.answer()
    (L1 user-data / L2 help KB / L4 honest needs-key). FREE, never charged, never
    empty, never fabricated. meta {source:'brain', level, handler, credits:0}.

credout: when the user cannot cover the AI call (AIUnavailable('credits')) the
request is answered HTTP 402 {reason:'credits', code:'out_of_credits'} and the
turn is undone (no user message, no reply, nothing charged; a regenerate keeps
the old reply), so the app keeps the typed text, opens the buy-credits sheet
and re-sends it once.

Honesty: a no-key chat still gives real answers over the user's own data and the
app's offline KB, and an honest "needs a key" for general questions — we never
invent a fact and never charge for a Brain answer.
"""
import logging
import time
import re

from django.db.models import Q, Max
from django.http import StreamingHttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone

from rest_framework import status
from rest_framework.response import Response
from rest_framework.renderers import BaseRenderer, JSONRenderer
from rest_framework.views import APIView

from . import ai
from . import ai_chat_guard as G
from . import credits_out
from .i18n import req_lang, pick
from .logic import brain
from .models import ChatSession, ChatMessage

log = logging.getLogger(__name__)

# How many prior turns to feed the model as context (keeps cost + tokens bounded).
_HISTORY_TURNS = 20

# The chat instruction (bn, en) — module level so manage.py ai_token_audit
# counts exactly what a chat turn sends.
CHAT_TASK = (
    "তুমি Assisto, একজন বাংলা-প্রথম সহকারী। উত্তর সবসময় বাংলায় (বাংলা "
    "হরফে) দাও — প্রশ্নের উত্তর প্রথম বাক্যেই, সত্যভাবে ও সম্পূর্ণভাবে। "
    "ব্যবহারকারী অন্য ভাষায় (ইংরেজি, আরবি, হিন্দি…) কিছু লিখে দিতে বা অনুবাদ "
    "করতে বললে শুধু সেই লেখাটি সেই ভাষায় দেবে, বাকি কথা বাংলায়। "
    "'আমার কাছে আপনার তথ্য নেই' দিয়ে কখনো শুরু করবে না। প্রশ্ন তার "
    "নিজের রেকর্ড নিয়ে হলে তবেই নিচের DATA দেখবে; কোনো সংখ্যা বা তথ্য বানাবে না।",
    "You are Assisto, a Bangla-first assistant. Reply in English — answer "
    "the question in the first sentence, completely and truthfully. When the "
    "user asks you to write or translate something into another language, "
    "write that text in that language. Never open "
    "by saying you don't have the user's data. Use the DATA below only when "
    "the question is about their own records; never invent numbers or facts.")

# aiqual (owner 9 Nov, AI answer quality rule): how a chat answer is laid out
# so it reads well in the app's small markdown renderer (no tables) and in
# Bangla (Bangla digits), and finishes inside the level's output limit.
CHAT_FORMAT_RULE = (
    "Format: the app shows light Markdown — a short **bold** heading line or a "
    "'## ' heading per section, numbered steps (in Bangla: ১. ২. ৩.) and '- ' "
    "bullets. NEVER a table (the app cannot show tables — give a short list per "
    "option instead); no HTML; no code blocks unless asked. In a Bangla answer "
    "write numbers with Bangla digits (৳৫০০, ৯৯৯, সকাল ৯টা) except inside links, "
    "codes and product names. Use the current date and time given with the "
    "message for 'today', 'tomorrow' (kal), weekdays and reminder times.")
LENGTH_NOTE = (
    "Length budget: this answer has a hard limit of about {tok} output tokens "
    "(roughly {bn} Bangla words or {en} English words). Plan it to FINISH inside "
    "that limit: the summary and the most useful points first, each point tight; "
    "if the topic is too big for one answer, give the complete core plan and end "
    "by offering the remaining parts in the next answer.")
WEB_NOTE = (
    "Web search is on for this question (recent or changing facts). Use it for "
    "the latest figure, then say in one short line where it comes from and its "
    "date (site name + date). If the search finds nothing reliable, say so "
    "plainly and give the usual range as an estimate — never invent today's "
    "figure.")


def length_note(out_cap):
    tok = int(out_cap or 0)
    if tok <= 0:
        return ""
    return LENGTH_NOTE.format(tok=tok, bn=max(60, tok // 5 // 10 * 10),
                              en=max(80, tok * 7 // 10 // 10 * 10))


# aichat-nine: a romanized-Bangla question ("bkash e taka pathabo kivabe")
# still gets a Bangla answer in Bengali script, never a romanized one.
ROMAN_NOTE = (
    "ব্যবহারকারী বাংলা লিখেছেন ইংরেজি অক্ষরে (রোমান হরফে)। উত্তর দাও প্রমিত বাংলায়, "
    "বাংলা হরফে — রোমান হরফে নয়; bKash, Nagad, app-এর মতো চেনা শব্দ যেমন আছে তেমন রাখো।")


def chat_task_text(lang, user=None, *, minor=None, tools=None, follow="", photo=False,
                   out_cap=0, web=False, romanized=False):
    """aiqual: the chat instruction block (system side) for one turn — shared
    by the live chat (_produce_reply) and the AI exam so the exam always
    tests the product prompt. `minor`/`tools` default from the user."""
    from . import ai_compliance as AC
    from . import ai_tools as AT
    t = pick(lang, *CHAT_TASK)
    if minor is None:
        t += "\n" + AC.system_rules(user)
    else:
        t += "\n" + AC.GENERAL_RULE + ("\n" + AC.SAFE_MODE_RULE if minor else "")
    if (user is not None) if tools is None else tools:
        t += "\n" + AT.TOOL_RULE
    t += "\n" + CHAT_FORMAT_RULE
    if out_cap:
        t += "\n" + length_note(out_cap)
    if web:
        t += "\n" + WEB_NOTE
    if follow == "continue":
        t += "\n" + pick(lang, *CONTINUE_NOTE)
    elif follow == "more":
        t += "\n" + pick(lang, *MORE_NOTE)
    if photo:
        t += "\n" + pick(lang, *PHOTO_NOTE)
    if romanized and lang == "bn":
        t += "\n" + ROMAN_NOTE
    return t


_WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


def now_line(now=None):
    """aiqual: the model never knew today's date, so "kal sokal 9 tay" became
    a reminder on a guessed date. Minute precision, Bangladesh time."""
    d = timezone.localtime(now or timezone.now())
    return "%s (%s) %s, Bangladesh time" % (d.strftime("%Y-%m-%d"), _WEEKDAYS[d.weekday()],
                                           d.strftime("%H:%M"))


def chat_data(text, summary, now=None):
    return "Now: " + now_line(now) + "\n" + CHAT_DATA.format(text=text, summary=summary)


CHAT_DATA = "User's latest message: {text}\n\nTheir data summary:\n{summary}"


# ---------------------------------------------------------------------------
# serialisation helpers
# ---------------------------------------------------------------------------
def _session_row(s, last=None):
    if last is None:
        last = s.messages.order_by("-created_at", "-id").first()
    snippet = ""
    if last:
        snippet = (last.text or "").strip().replace("\n", " ")
        if len(snippet) > 80:
            snippet = snippet[:80].rstrip() + "…"
    return {
        "id": s.id,
        "title": s.title or "",
        "pinned": s.pinned,
        "archived": s.archived,
        "source": s.source,
        "updated": s.updated_at.isoformat() if s.updated_at else None,
        "snippet": snippet,
    }


def _msg_row(m):
    return {
        "id": m.id,
        "role": m.role,
        "text": m.text,
        "meta": m.meta or {},
        "created": m.created_at.isoformat() if m.created_at else None,
    }


# ---------------------------------------------------------------------------
# the one place a reply is produced (shared by send / stream / regenerate)
# ---------------------------------------------------------------------------
def summarize_older(session, keep=None, upto_id=None):
    """aifinal round 4: a running summary of a LONG chat — the turns before
    the last `keep` become one compact note (the user's earlier questions and
    the start of each answer), so the model still knows what was said."""
    keep = keep or _HISTORY_TURNS
    qs = session.messages.exclude(role="system").order_by("created_at", "id")
    if upto_id is not None:
        qs = qs.filter(id__lt=upto_id)
    n = qs.count()
    if n <= keep:
        return []
    lines = []
    for m in qs[: n - keep][:40]:
        t = " ".join((m.text or "").split())
        if not t:
            continue
        lines.append(("U: " if m.role == "user" else "A: ") + t[:140])
    if not lines:
        return []
    return [{"role": "user", "content": "[Summary of the earlier part of this chat]\n"
             + "\n".join(lines)[:2500]},
            {"role": "assistant", "content": "OK."}]


def _history_for(session, upto_id=None):
    """Prior turns as [{role, content}] for ai.generate. Excludes system rows
    and (when regenerating) anything at/after `upto_id`."""
    qs = session.messages.exclude(role="system").order_by("created_at", "id")
    if upto_id is not None:
        qs = qs.filter(id__lt=upto_id)
    turns = []
    for m in qs:
        if m.role == "assistant" and _fallback_turn(m):
            # aichat-nine: an honest "AI is busy" line is not a model answer —
            # drop it and the ask it answered, so a Continue retried after it
            # still continues the real cut answer
            if turns and turns[-1]["role"] == "user":
                turns.pop()
            continue
        c = m.text
        pt = (m.meta or {}).get("photo_text") if m.role == "assistant" else ""
        if pt:
            # aifinal round 2 item 2: the photo stays in the chat's context as
            # its stored vision description (never the image bytes)
            c = c + "\n\n[Photo shared earlier in this chat — text seen in it]: " + pt
        turns.append({"role": m.role, "content": c})
    recent = turns[-_HISTORY_TURNS:]
    older = summarize_older(session, upto_id=upto_id)
    if older and recent and recent[0]["role"] == "assistant":
        older = older[:1]          # keep the turns alternating
    return older + recent


def ai_cm():
    from . import billing
    return billing.cfg().get("credit_model") or {}


def _mode_need(mode):
    try:
        from . import billing
        from .logic import pricing, pricing_40 as P40
        return int(pricing.credit_cost(P40.MODE_ACTION[mode], billing.cfg()) or 0)
    except Exception:  # noqa: BLE001
        return 0


def _level_need(level):
    try:
        from . import ai_levels_service as ALS
        return int(ALS.credits(level))
    except Exception:  # noqa: BLE001
        return 0


def _chat_mode(request):
    """pricing-40: the chat mode for this request — the app's `mode`
    ('quick'|'smart'|'pro') or the owner's default — ONLY while the
    credit_model block is enabled; None otherwise (today's behaviour)."""
    try:
        from . import billing
        cm = billing.cfg().get("credit_model") or {}
        if not cm.get("enabled"):
            return None
        from . import plans
        from .logic import pricing_40 as P40
        allowed = P40.plan_modes(cm, plans.effective_plan(request.user))
        m = str((request.data.get("mode") if hasattr(request, "data") else "")
                or request.query_params.get("mode") or "").strip().lower()
        # a plan may only pick its own modes (Opus on every chat = Premium Pro);
        # anything else falls back to the plan's default
        return m if m in allowed else allowed[0]
    except Exception:  # noqa: BLE001
        return None


def _photo_context(request):
    """aifinal PART 1a: the TEXT answer of the photo the user attached
    earlier in this chat (the app sends its chat-vision job id), so follow-up
    questions about that photo work without re-sending it. Only the user's own
    finished job from the last 6 hours; the image itself is never kept."""
    try:
        raw = (request.data.get("photo_job") if hasattr(request, "data") else None) \
            or request.query_params.get("photo_job")
        pk = int(raw or 0)
        if pk <= 0:
            return ""
        from datetime import timedelta
        from .logic import chat_vision as CV
        from .models import PhotoStudioJob
        job = PhotoStudioJob.objects.filter(
            user=request.user, pk=pk, feature=CV.FEATURE, status="done",
            done_at__gte=timezone.now() - timedelta(hours=6)).first()
        return str(((job.options or {}).get("answer") or "") if job else "")[:1500]
    except Exception:  # noqa: BLE001 — a bad id never breaks the chat
        return ""


PHOTO_NOTE = (
    "ব্যবহারকারী এই চ্যাটে আগে একটি ছবি দিয়েছিলেন; ছবিতে যা দেখা গেছে তা DATA-তে "
    "আছে। পরের প্রশ্নের উত্তর সেখান থেকে দাও — 'আমি ছবি দেখতে পাচ্ছি না' বা "
    "'কিছু দেখতে পাচ্ছি না' কখনো বলবে না।",
    "The user attached a photo earlier in this chat; what was seen in it is in "
    "the DATA. Answer follow-ups from that — never say you cannot see the photo "
    "or cannot see anything.")


_FAILED_TASK = re.compile(
    r"(never reached me|did(?:n't| not) (?:reach|come through)|(?:can(?:'|no)t|cannot|"
    r"unable to|could(?:n't| not)) (?:see|view|open|access|read) (?:the |your |that |this |any )?"
    r"(?:image|photo|picture|screenshot|file|attachment)|no (?:image|photo|screenshot|attachment)"
    r" (?:was |has been )?(?:attached|shared|sent|received)|"
    r"ছবি(?:টি|টা)?\s*(?:দেখতে পাচ্ছি না|পাইনি|পৌঁছায়নি|আসেনি)|স্ক্রিনশট(?:টি|টা)?\s*(?:পাইনি|পৌঁছায়নি|আসেনি))",
    re.I)


# gap-aichat: a free Continue is a short ask; one paid answer gets at most
# this many free continuations in a row (then a Continue is a normal turn).
FOLLOW_TEXT_MAX = 120
MAX_FREE_CONTINUES = 5

_INCOMPLETE = re.compile(
    r"\b(incomplete|cut off|got cut|didn'?t finish|not finished|continue|go on|finish (?:it|the answer)|"
    r"baki ?ta|shesh koro|puro ?ta (?:bolo|likho))\b|অসম্পূর্ণ|শেষ হয়নি|বাকিটা|পুরোটা|চালিয়ে যাও|শেষ করো",
    re.I)
_SENT_END = re.compile(r"(?<![0-9\u09e6-\u09ef])[.!?।](?:\s|$)|\n")

CONTINUE_NOTE = (
    "তোমার আগের উত্তরটি দৈর্ঘ্যের সীমায় কেটে গিয়েছিল; ব্যবহারকারী শেষ পূর্ণ বাক্য পর্যন্ত দেখেছেন। "
    "ঠিক সেখান থেকে চালিয়ে যাও — শুভেচ্ছা বা সারাংশ আবার নয়, আগের কোনো শিরোনাম, ধাপ বা বাক্য "
    "আবার লিখবে না; ক্রমিক নম্বর আগের মতোই চলবে (শেষ ধাপ ৪ হলে ৫ থেকে শুরু); একই ভাষায় "
    "উত্তরটি শেষ করো এবং শেষে একটি পরিষ্কার পরের ধাপ দাও।",
    "Your previous answer stopped at its length limit; the user saw it up to its last full "
    "sentence. Continue EXACTLY from that point — no greeting, no summary again; do not repeat "
    "anything already written (no heading, step or sentence again); keep the numbering going (if the last step "
    "was 4, start at 5); same language; finish the whole answer and end with one clear next step.")
MORE_NOTE = (
    "আগের উত্তরটি আরও গভীরভাবে বাড়াও: শুধু নতুন তথ্য, উদাহরণ ও ধাপ যোগ করো; আগে যা বলা হয়েছে "
    "তা আবার বলবে না।",
    "Expand the previous answer in more depth: add only NEW details, examples and steps; "
    "do not repeat what was already said.")

# a line that only introduces what follows ("## খরচ", "**ধাপগুলো**", "Steps:")
_DANGLING = re.compile(r"^\s*(?:#{1,6}\s+.*|\*\*[^*]+\*\*\s*:?|[-*•]\s*|[0-9\u09e6-\u09ef]{1,3}[.)]\s*|.*[:：])\s*$")


def end_at_sentence(text):
    """aifinal round 3: a cut answer ends at its last full sentence (or a
    complete list line), never mid-word. aiqual: the old 30 % rule returned
    the text UNCHANGED (mid-word) when the last full sentence was early, and
    a dangling heading ("## খরচ") could end the answer — both fixed. The
    continuation starts from what the user saw, so nothing is lost."""
    t = (text or "").rstrip()
    ends = [m.end() for m in _SENT_END.finditer(t)]
    if ends and t[:ends[-1]].strip():
        out = t[:ends[-1]].rstrip()
    else:
        sp = max(t.rfind(" "), t.rfind("\n"))
        out = (t[:sp].rstrip() + " …") if sp > 0 else t
    lines = out.split("\n")
    while len(lines) > 1 and (not lines[-1].strip() or _DANGLING.match(lines[-1])):
        lines.pop()
    return "\n".join(lines).rstrip()


# ai-row1 (owner rule: "Continue" goes on from the cut point, never repeats
# the answer): models often start a continuation by re-writing the last
# lines the user already saw. Leading lines / sentences that are already in
# the cut answer (or an earlier continuation of it) are removed.
_REPEAT_MIN = 12
_MD_NOISE = re.compile(r"[*_`#>]+")
_SENT_SPLIT = re.compile(r"(?<=[.!?।])\s+")


def _norm_line(s):
    s = _MD_NOISE.sub("", str(s or "").translate(_BN_TO_ASCII))
    return re.sub(r"\s+", " ", s).strip().lower()


_BN_TO_ASCII = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")


def trim_repeat(prev_texts, cont, keep_all=True):
    """`cont` without its leading lines / sentences that `prev_texts`
    already showed; never returns an empty answer (keep_all=False: "" when
    everything was a repeat — the live preview check)."""
    seen = _norm_line("\n".join(str(p or "") for p in (prev_texts or [])))
    if not seen or not (cont or "").strip():
        return cont
    lines = (cont or "").split("\n")
    while lines:
        n = _norm_line(lines[0])
        if not n:
            lines.pop(0)
            continue
        if len(n) >= _REPEAT_MIN and n in seen:
            lines.pop(0)
            continue
        parts = _SENT_SPLIT.split(lines[0].strip())
        k = 0
        while k < len(parts) - 1 and len(_norm_line(parts[k])) >= _REPEAT_MIN \
                and _norm_line(parts[k]) in seen:
            k += 1
        if k:
            lines[0] = " ".join(parts[k:])
        break
    out = "\n".join(lines).strip()
    return out if (out or not keep_all) else cont


def continued_texts(session):
    """The cut answer and its earlier continuations (newest first) — what the
    user already saw before this Continue."""
    if session is None:
        return []
    out = []
    for m in session.messages.filter(role="assistant").order_by("-created_at", "-id")[:MAX_FREE_CONTINUES + 2]:
        if _fallback_turn(m):
            continue
        out.append(m.text or "")
        if (m.meta or {}).get("follow") != "continue":
            break
    return out


_TABLE_ROW = re.compile(r"^\s*\|.*\|\s*$")
_TABLE_SEP = re.compile(r"^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$")


def _cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def tables_to_lists(text):
    """aiqual: the app's markdown cannot show tables (raw pipes on a phone);
    Claude still writes them for comparisons. Each row becomes one bullet:
    "- **row name** — header: value; header: value"."""
    lines = (text or "").split("\n")
    out, i = [], 0
    while i < len(lines):
        if (_TABLE_ROW.match(lines[i]) and i + 1 < len(lines) and _TABLE_SEP.match(lines[i + 1])):
            head = _cells(lines[i])
            i += 2
            while i < len(lines) and _TABLE_ROW.match(lines[i]):
                row = _cells(lines[i])
                name = row[0] if row else ""
                rest = ["%s: %s" % (h, v) if h else v
                        for h, v in zip(head[1:], row[1:]) if v]
                out.append("- **%s** — %s" % (name, "; ".join(rest)) if name else
                           "- " + "; ".join(rest))
                i += 1
            continue
        out.append(lines[i])
        i += 1
    return "\n".join(out)


_BN_DIGIT = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")
_LATIN = re.compile(r"[A-Za-z]")
_BN_CH = re.compile(r"[\u0980-\u09ff]")
_URLISH = re.compile(r"https?://|www\.|@|\.com|\.bd\b|[0-9]{6,}|\+[0-9]", re.I)


def bangla_digits(text):
    """aiqual (Bangla quality): a Bangla answer shows Bangla digits (৳৫০০,
    ৯৯৯). Only tokens with no Latin letter and no link are converted, and
    never a number right after a Latin word (product names: "iPhone 15",
    "Windows 11"), never a phone / account / NID number (6+ digits in a row:
    it must still paste into a dialer or bKash). Mostly-English text (a
    translation) is left alone."""
    t = text or ""
    letters = len(_BN_CH.findall(t)) + len(_LATIN.findall(t))
    if not letters or len(_BN_CH.findall(t)) < letters * 0.5:
        return t
    out = []
    prev_latin = False
    for tok in re.split(r"(\s+)", t):
        if not tok or tok.isspace():
            out.append(tok)
            continue
        if not _LATIN.search(tok) and not _URLISH.search(tok) and not prev_latin:
            tok = tok.translate(_BN_DIGIT)
        prev_latin = bool(_LATIN.search(tok)) and not _BN_CH.search(tok)
        out.append(tok)
    return "".join(out)


def finish_reply(reply, text, lang, *, truncated=False, data_reply="", history=None,
                 strict=False):
    """aiqual: the product post-processing of one model answer, shared by the
    live chat and the AI exam -> (reply, proposal, cut, n_money).
    Guards (no fake "sent/called", no cure/dose), money grounding, the ACTION
    line -> confirm proposal, internal words, tables -> lists, a cut answer
    ends at a full sentence, Bangla digits in a Bangla answer."""
    from . import ai_guard
    from . import ai_tools as AT
    n_money = 0
    cut = bool(truncated)
    if cut:
        # gap-aichat (e2e e2e2c_ai_continue, run 44036417926): the cut must
        # come FIRST — the money guard appends a complete "estimate" sentence,
        # after which end_at_sentence kept the mid-word cut ("২. সরঞ্জাম কি")
        reply = end_at_sentence(reply)
    try:
        reply, _flags = ai_guard.clean_assistant_answer(reply, lang)
        reply, n_money = ai_guard.scrub_ungrounded_money(
            reply, text, data_reply, [h.get("content", "") for h in (history or [])],
            lang=lang, strict=strict)
    except Exception:  # noqa: BLE001 — a guard bug never costs the answer
        log.exception("chat: answer guard failed")
    reply, proposal = AT.extract(reply)
    if proposal is None:
        # gap-aichat2: the model skipped the ACTION line on an unambiguous
        # "log X taka spent / earned" -> the same proposal (still needs Yes)
        proposal = AT.money_safety_net(text)
    reply = scrub_internal(reply)
    reply = tables_to_lists(reply)
    if lang == "bn":
        reply = bangla_digits(reply)
    return reply, proposal, cut, n_money


def follow_kind(request, text, session):
    """'continue' | 'more' | '' for this turn, and whether it is FREE (it
    continues an answer that was cut, already paid as one answer)."""
    f = ""
    try:
        f = str((request.data.get("follow") if hasattr(request, "data") else "") or "")
    except Exception:  # noqa: BLE001
        f = ""
    if f not in ("continue", "more"):
        f = "continue" if _INCOMPLETE.search(text or "") and len(text or "") < 80 else ""
    free = False
    if (f == "continue" and session is not None
            and len((text or "").strip()) <= FOLLOW_TEXT_MAX):
        # gap-aichat: free only for a short "Continue" ask (a new question
        # sent with follow=continue is a normal, paid turn) and for at most
        # MAX_FREE_CONTINUES continuations of one paid answer in a row.
        last = last_answer(session)
        if last is not None and (last.meta or {}).get("cut"):
            free = free_chain(session) < MAX_FREE_CONTINUES
    return f, free


def _fallback_turn(m):
    """aichat-nine: an honest no-AI answer (AI could not answer that turn,
    nothing charged) — not an answer the user paid for."""
    mm = m.meta or {}
    return mm.get("source") == "brain" and bool(mm.get("ai_unavailable"))


def last_answer(session):
    """The newest assistant answer that decides a Continue. aichat-nine:
    when a Continue tap hit a moment with no AI (brain fallback, free), the
    cut answer is still the one to continue — before, the retry was CHARGED
    as a new answer although the paid answer was never completed."""
    for m in session.messages.filter(role="assistant").order_by("-created_at", "-id")[:4]:
        if not _fallback_turn(m):
            return m
    return None


_LETTER = re.compile(r"[A-Za-z\u0980-\u09ff]")
_NEUTRAL_WORDS = {"ok", "okay", "okk", "okey", "k", "kk", "hm", "hmm", "hmmm", "hmmmm",
                  "oh", "ohh", "ah", "aha", "wow", "lol", "ha", "haha", "hahaha"}


def neutral_text(text):
    """aichat-reliab: a message with no language of its own ("ok", "??",
    "👍", "hmm", "500") — its reply follows the conversation, not the app."""
    t = str(text or "").strip()
    if not t or len(t) > 24:
        return False
    if not _LETTER.search(t):
        return True
    if re.search(r"[\u0980-\u09ff]", t):
        return False
    words = re.findall(r"[A-Za-z]+", t.lower())
    return bool(words) and all(w in _NEUTRAL_WORDS for w in words)


def follow_lang_source(text, history, follow):
    """gap-aichat (e2e run 44056647414): a Continue / More detail tap sends
    the BUTTON label ("Continue" in an English app), so the rest of a Bangla
    answer came back in English. Such a turn answers in the language of the
    user's last real question in this chat. aichat-reliab: so does a message
    with no language of its own ("ok", "??") — before, "ok" after a Bangla
    chat was answered in English."""
    neutral = neutral_text(text)
    if follow not in ("continue", "more") and not neutral:
        return text
    for h in reversed(history or []):
        c = str(h.get("content") or "") if h.get("role") == "user" else ""
        if c and not c.startswith("[Summary") and not neutral_text(c) and not (
                len(c) < 80 and _INCOMPLETE.search(c)):
            return c
    return text


def reply_lang_for(text, history, follow, app_lang):
    """'bn' | 'en' for this turn's reply: the user's latest message; a
    Continue / More tap or a message with no language of its own follows the
    last real question; nothing at all to go on -> the app's language."""
    from . import ai_prompt as AP
    src = follow_lang_source(text, history, follow)
    if neutral_text(src):
        return app_lang if app_lang in ("bn", "en") else "bn"
    return AP.reply_lang(src, app_lang)


def free_chain(session):
    """How many FREE continuations in a row end this chat (newest first); a
    paid Continue or any other answer ends the chain."""
    if session is None:
        return 0
    rows = session.messages.filter(role="assistant").order_by(
        "-created_at", "-id")[:MAX_FREE_CONTINUES + 1]
    chain = 0
    for m in rows:
        if _fallback_turn(m):
            continue                       # aichat-nine: a no-AI retry is not a link
        mm = m.meta or {}
        if mm.get("follow") != "continue" or int(mm.get("credits") or 0) > 0:
            break
        chain += 1
    return chain


def next_continue_free(session, follow, follow_free):
    """For a cut answer: will its Continue be free? (shown before the tap)"""
    if not (follow == "continue" and follow_free):
        return True                       # this answer starts a new chain
    return 1 + free_chain(session) < MAX_FREE_CONTINUES


_INTERNAL = re.compile(
    r"[^.!?।\n]*\b(memory item|memory items|context window|my context|in (?:the|my) context|"
    r"system prompt|the router|tool call|tool result|function call|<data>|DATA block)\b[^.!?।\n]*[.!?।]?",
    re.I)
_INTERNAL_BN = re.compile(r"[^।\n]*(মেমরি আইটেম|কনটেক্সট|সিস্টেম প্রম্পট)[^।\n]*।?")


def scrub_internal(reply):
    """aifinal round 4: never show internal words (memory item, context,
    tool, router, system prompt) — the sentence is removed."""
    t = _INTERNAL.sub("", reply or "")
    t = _INTERNAL_BN.sub("", t)
    t = re.sub(r"[ \t]{2,}", " ", t).strip()
    return t or (reply or "")


_DATA_ASK = re.compile(
    r"balance|money|spend|spent|expense|income|taka|reminder|todo|task|document|my data|"
    r"ব্যালেন্স|টাকা|খরচ|আয়|রিমাইন্ডার|কাজ|ডকুমেন্ট|তথ্য", re.I)


def _data_cards(ctx, text):
    """aifinal round 4: the Brain's data cards (balance, reminders,
    documents) only when the question is about that data — never money or
    balance unasked (privacy)."""
    cards = list(ctx.get("cards") or [])
    if not cards:
        return []
    if ctx.get("level") == "L1" and _DATA_ASK.search(text or ""):
        return cards
    return []


def _failed_task(reply, photo=""):
    """True when the answer says the AI could not do the task."""
    return bool(_FAILED_TASK.search(str(reply or "")[:600]))


def _refund_turn(user, meta_out, why):
    """aifinal PART 1c: give back what this turn charged + log the reason."""
    n = int((meta_out or {}).get("charged") or 0)
    if user is None or n <= 0:
        return
    try:
        from . import billing
        billing.credit(user, "adjust", n, note="ai_refund:" + why)
        meta_out["charged"] = 0
        meta_out["refunded"] = n
        from . import ai_usage_log
        ai_usage_log.mark_refunded(user, n, why)
        log.info("chat: refunded %s credits (%s)", n, why)
    except Exception:  # noqa: BLE001
        log.exception("chat: refund failed (%s)", why)


def _chat_level(request):
    """aifinal PART 3: the answer level the user picked ('normal' | 'better' |
    'best'), or None while the owner switch is off. Unknown -> the default
    (Normal); the server never picks a dearer level than the app sent."""
    try:
        from . import ai_levels_service as ALS
        if not ALS.enabled():
            return None
        raw = (request.data.get("level") if hasattr(request, "data") else "") \
            or request.query_params.get("level")
        return ALS.resolve(raw)
    except Exception:  # noqa: BLE001
        return None


def _produce_reply(user, session, text, lang, history, credout=False, mode=None,
                   photo="", level=None, follow="", follow_free=False, live=None):
    """Produce the assistant reply for `text` given prior `history`.
    aichat-nine: `live` (chat_live_stream.LiveSink) receives the model's
    text as it is generated (Assisto AI's real token stream).

    Returns (reply_text, meta_dict, cards). Tries keyed AI when available;
    otherwise (or on any AIUnavailable) falls back to the free, honest Brain.
    Never raises, never returns an empty reply.
    """
    # AF-3: crisis handover BEFORE any AI call (works with no key, 0 credits):
    # the calm fixed line + 999 / owner-confirmed helplines + an OFFER to
    # tell family. Nothing else is answered in this turn.
    from .agentcore import crisis_guard as CG
    from . import ai_prompt as AP
    lang_src = follow_lang_source(text, history, follow)
    lang = reply_lang_for(text, history, follow, lang)   # ailang + aichat-reliab
    romanized = AP.is_romanized_bn(lang_src)     # aichat-nine
    crisis = CG.detect(text)
    if crisis["crisis"]:
        reply, card = CG.respond(user, crisis, lang, surface="chat")
        return reply, {"source": "crisis", "credits": 0, "crisis": CG.log_detail(crisis),
                       "cards": [card]}, [card]
    if user is not None and not follow:
        # aichat-nine (live P0, e2e7): an unambiguous "log X taka spent /
        # earned" message gets its confirm card at once, free, with no model
        # call. Before, the card depended on the model (no card when it
        # skipped or garbled the ACTION line, when AI was busy / paused, or
        # when the credits were out — the app then showed "buy credits"
        # for writing down a ৳50 tea). Still only a proposal: nothing is
        # written until the user taps Yes.
        from . import ai_tools as _AT
        sn = _AT.money_safety_net(text)
        if sn is not None:
            card = _AT.propose(user, sn, lang)
            return _AT.money_log_reply(sn, lang), {
                "source": "tool", "tool": "money_log", "credits": 0, "cards": [card]}, [card]

    # user-data context (deterministic, never fabricated) — reused as the
    # DATA the model may ground on, and as the Brain fallback itself.
    ctx = brain.answer(user, text, lang)

    unavailable = ""
    meta_out = {}
    if ai.available():
        try:
            requested_tier = "cheap"
            summary = ctx["reply"]
            # aibar: the user's own text is capped on EVERY path (before, only
            # with the pricing-40 block on: a 50k paste cost ~৳24 for 1 credit)
            # and the Brain's "needs a key" line is never sent as if it were
            # the user's data.
            limit = G.USER_TEXT_MAX
            if level:
                mode = None                  # the level path replaces the modes
                from . import ai_levels_service as ALS
                limit = int((ALS.spec(level) or {}).get("max_chars") or G.USER_TEXT_MAX)
            if mode:
                cm = ai_cm()
                limit = int(cm.get("user_text_max_chars") or G.USER_TEXT_MAX)
            ai_text, _cut = G.cap_text(text, limit)
            if ctx.get("level") == "L4":
                summary = "-"
            # aiqual: ONE builder for the chat instruction (shared with the
            # AI exam): task + general-info / safe-mode rules + actions (only
            # with a user) + format + the level's length budget + web note +
            # Continue / More + photo note
            from . import ai_compliance as AC
            from . import ai_tools as AT
            safe_mode = AC.is_minor(user)
            use_web = False
            out_cap = 0
            if level and follow_free and session is not None:
                # aimoney: the free Continue of an AD-FUNDED answer stays at
                # Normal (an ad never pays for a longer level's Continue)
                try:
                    _last = last_answer(session)
                    if _last and (_last.meta or {}).get("ad"):
                        level = "normal"
                except Exception:  # noqa: BLE001
                    pass
            if level:
                from . import ai_levels_service as _ALS
                use_web = _ALS.wants_web(text, level)
                out_cap = int((_ALS.spec(level) or {}).get("out_cap") or 0)
                if user is not None and not follow_free:
                    # aimoney: an ad-funded answer states its shorter budget
                    try:
                        from . import ad_money_service as _AMS
                        _row, _ad = _AMS.ad_level(user, _ALS.spec(level))
                        if _ad:
                            out_cap, use_web = int(_row["out_cap"]), False
                    except Exception:  # noqa: BLE001
                        pass
            task_text = chat_task_text(lang, user, follow=follow, photo=bool(photo),
                                       out_cap=out_cap, web=use_web, romanized=romanized)
            if user is not None:
                prof = AT.profile_line(user)
                if prof:
                    summary = prof + "\n" + summary
            # a continuation of a CUT answer is free (the cut answer was paid
            # as one answer); it is logged as chat.continue (FREE_EXEMPT)
            payer = None if follow_free else user
            if photo:
                summary = ("[Photo attached earlier in this chat — what Assisto saw]\n"
                           + photo + "\n\n" + summary)
            if not mode:
                # legacy path (no pricing-40 caps): bound the context too
                history = G.cap_history(history)
            meta_out = {}
            # AF-2 (maskall): the user's text, the Brain summary of their own
            # data and the earlier turns go to the provider MASKED (phones,
            # NID, account/card numbers, e-mails -> tokens); the reply comes
            # back with the real values. History is masked FIRST so the same
            # earlier turn gets the same tokens every time (prompt cache).
            from .agentcore import trust as _T
            vault = _T.Vault()
            if user is not None:
                # h3-rel row 1: the account holder's own name never reaches a
                # provider either (the profile line, the user's own text, the
                # Brain summary and earlier turns carry ⟦NAME_n⟧; the reply
                # gets the real name back)
                vault.add_names(getattr(user, "name", ""))
            history = vault.mask_request(history=history)[2]
            prev_seen = continued_texts(session) if follow == "continue" else []
            if live is not None:
                live.configure(lang=lang, vault=vault, text=text, data_reply=ctx["reply"],
                               history=history, strict=ctx.get("level") == "L1",
                               seen=prev_seen)
            if level:
                reply, cost = ai.generate(
                    task="", extra_system=task_text,
                    data=chat_data(ai_text, summary),
                    tier=requested_tier, feature=("chat.continue" if follow_free else "chat." + level), max_tokens=700,
                    user=payer, history=history, out_meta=meta_out, pii=vault, level=level,
                    web=use_web, stream=live)
                if use_web:
                    meta_out["web"] = True
            elif mode:
                # pricing-40: the chat instruction goes into the SYSTEM block so
                # system + instruction (>= 512 tokens) is one cacheable prefix
                # shared by every user of that language; free hard-question
                # check decides the Opus auto-upgrade (capped per month).
                from .logic import pricing_40 as P40
                reply, cost = ai.generate(
                    task="", extra_system=task_text,
                    data=chat_data(ai_text, summary),
                    tier=requested_tier, feature="chat." + mode, max_tokens=700,
                    user=payer, history=history, mode=mode, out_meta=meta_out,
                    upgrade=(mode == "smart" and P40.is_hard_question(text)), pii=vault, stream=live)
            else:
                reply, cost = ai.generate(
                    task=task_text,
                    data=chat_data(ai_text, summary),
                    tier=requested_tier, feature="chat", max_tokens=1500,
                    user=payer, history=history, pii=vault, out_meta=meta_out, stream=live)
            # aieval guard: the chat cannot act outside the app — a sentence
            # claiming it sent / called / paid / posted is removed (honest
            # line); a cure promise / self-prescribed dose is removed too.
            # aibar: no invented taka amounts (cut on an own-data question,
            # marked as an estimate on a general one). aiqual: shared
            # post-processing (finish_reply) — the AI exam runs the same.
            reply, proposal, cut, n_money = finish_reply(
                reply, text, lang, truncated=bool(meta_out.get("truncated")),
                data_reply=ctx["reply"], history=history, strict=ctx.get("level") == "L1")
            if prev_seen:
                reply = trim_repeat(prev_seen, reply)     # ai-row1: never repeat on Continue
            confirm_cards = []
            if proposal is not None and user is not None:
                confirm_cards.append(AT.propose(user, proposal, lang))
            if _failed_task(reply, photo):
                # aifinal round 2 item 6: the answer itself says the AI could
                # not do the task ("the screenshot never reached me", "I can't
                # see the image") -> no charge; the answer is still shown
                _refund_turn(user, meta_out, "chat:task_not_done")
            if not (reply or "").strip():
                # aifinal PART 1c: nothing usable came back -> credits back at
                # once, then the honest free answer below
                _refund_turn(user, meta_out, "chat:empty_after_guard")
                raise ai.AIUnavailable("queued")
            # billing.charge inside ai.generate used effective_tier; recompute it
            # here only to record which action/credits were booked into meta.
            from . import billing
            eff = billing.effective_tier(user, requested_tier)
            # aibar: the credits ACTUALLY taken for this answer (the router's
            # charge result; family pool / free quick quota included) — not a
            # re-computation from the price list.
            credits = int(meta_out.get("charged") or 0)
            if mode:
                tier_label = {"quick": "assisto-lite", "smart": "assisto",
                              "pro": "assisto-pro"}.get(mode, "assisto")
                if meta_out.get("upgraded"):
                    tier_label = "assisto-pro"
            meta = {
                "source": "ai",
                "model": tier_label if mode else ai.TIER_MODEL.get(eff, "cheap"),
                "tier": eff,
                "cost_usd": round(cost, 6),
                # every plan pays credits (nothing is unlimited)
                "credits": credits,
                "cards": _data_cards(ctx, text) + confirm_cards,
            }
            bal = G.balance(user)
            if bal is not None:
                meta["balance"] = bal
            if meta_out.get("refunded"):
                meta["refunded"] = int(meta_out["refunded"])
            if meta_out.get("spend_ref") and credits:
                meta["spend_ref"] = str(meta_out["spend_ref"])   # aileft: Stop refunds the same lots
            if cut:
                meta["cut"] = True
                # gap-aichat: the app says "no credits" under Continue only
                # when that Continue really is free
                meta["continue_free"] = next_continue_free(session, follow, follow_free)
            if meta_out.get("ad_funded"):
                meta["ad"] = True       # aimoney: its free Continue stays at Normal
            if follow:
                meta["follow"] = follow   # shown: "no credits used"
            if mode == "quick" and credits == 0:
                meta["free_quota"] = True       # one of today's free quick answers
            if level:
                from .logic import ai_levels as AL
                meta["level"] = level
                meta["model"] = {"normal": "assisto-lite", "better": "assisto",
                                 "best": "assisto-pro"}.get(level, "assisto")
                if AL.hint_better(text, level):
                    meta["hint_better"] = True    # a hint only — never an upgrade
            # aifinal PART 6: label + consult-a-professional line on legal /
            # medical / financial topics; safe mode for under-18 accounts
            reply, topic = AC.add_professional_line(reply, text, lang)
            meta["ai_generated"] = True
            if topic:
                meta["pro_topic"] = topic
            if safe_mode:
                meta["safe_mode"] = True
            # aifinal PART 5: up to 3 real in-app actions (fixed allow-list)
            from . import ai_actions
            acts = ai_actions.suggest(user, text)
            if acts:
                meta["actions"] = acts
            if _cut:
                meta["text_cut"] = True
            if n_money:
                meta["money_grounding"] = n_money
            return reply, meta, _data_cards(ctx, text) + confirm_cards
        except ai.AIUnavailable as e:
            unavailable = e.reason or "queued"
            # credout: out of credits is NOT degraded silently — the view
            # undoes the turn and answers 402 so the app can offer the
            # buy-credits sheet and re-send the same text.
            if e.reason == "credits" and credout:
                raise credits_out.CreditsOut(
                    _level_need(level) if level
                    else _mode_need(mode) if mode
                    else credits_out.need_for_tier(user, requested_tier))
            # kill-switch / budget / user-limit / guard-over / every provider
            # failed -> degrade to the free, honest Brain answer below.
        except Exception:  # noqa: BLE001
            # aichat-reliab: a bug AFTER the answer was charged (a guard, the
            # consult line, the actions) answered 500 and KEPT the credits.
            # Now: every credit back, then the honest free answer below.
            log.exception("chat: answer post-processing failed")
            _refund_turn(user, meta_out, "chat:internal_error")
            unavailable = "queued"

    # ---- no-key (or degraded) Brain answer: real, free, never charged ----
    meta = {
        "source": "brain",
        "level": ctx.get("level"),
        "handler": ctx.get("handler"),
        "credits": 0,
        "cards": ctx.get("cards", []),
    }
    reply = ctx["reply"]
    if unavailable:
        meta["ai_unavailable"] = unavailable
        # aibar: keys exist but AI could not answer THIS turn — say why
        # (limit / daily cap / providers down), never "no key yet".
        if ctx.get("level") == "L4":
            reply = G.unavailable_line(unavailable, lang) or reply
    if not (reply or "").strip():
        reply = brain._l4_needs_ai(lang)  # belt-and-braces: never empty
    return reply, meta, ctx.get("cards", [])



# ---------------------------------------------------------------------------
# aibar: idempotent turns + burst limit (shared by send / stream)
# ---------------------------------------------------------------------------
def _find_turn(session, cid):
    """(user message, its assistant reply or None) for the app's client_id,
    or (None, None) when this id was never seen in this session."""
    if not cid:
        return None, None
    um = session.messages.filter(role="user", meta__client_id=cid).order_by("id").first()
    if um is None:
        return None, None
    nxt = session.messages.filter(role="user", id__gt=um.id).order_by("id").first()
    qs = session.messages.filter(role="assistant", id__gt=um.id)
    if nxt is not None:
        qs = qs.filter(id__lt=nxt.id)
    return um, qs.order_by("id").first()


def _in_progress(lang):
    return Response({"ok": False, "code": "in_progress", "reason": "in_progress",
                     "detail": pick(lang, "আগের পাঠানো উত্তরটি তৈরি হচ্ছে — এক মুহূর্ত।",
                                    "Your earlier send is still being answered — one moment.")},
                    status=status.HTTP_409_CONFLICT)


def _gate(request, session, text, lang):
    """Before a new turn: replay an already answered client_id, report one
    still in flight, or refuse a burst. Returns (response | None, cid,
    replay_assistant | None). A crisis message is never rate-limited."""
    cid = G.client_id(request)
    um, asst = _find_turn(session, cid)
    if um is not None:
        if asst is not None:
            return None, cid, asst
        return _in_progress(lang), cid, None
    from .agentcore import crisis_guard as CG
    if not CG.detect(text)["crisis"]:
        wait = G.burst_retry_after(request.user, session.source or "ai")
        if wait:
            resp = Response(G.rate_limited_body(lang, wait),
                            status=status.HTTP_429_TOO_MANY_REQUESTS)
            resp["Retry-After"] = str(wait)
            return resp, cid, None
    return None, cid, None


def _server_error(lang):
    """aichat-reliab: an honest 503 the app names as our server's fault; the
    user's text stays in its bubble with "Send again"."""
    return Response({"ok": False, "code": "server_error", "reason": "server_error",
                     "detail": pick(lang, "Assisto-র সার্ভারে সমস্যা হয়েছে — কোনো ক্রেডিট কাটা হয়নি। "
                                          "আবার পাঠান।",
                                    "Assisto's server had a problem — no credits were used. "
                                    "Please send again.")},
                    status=status.HTTP_503_SERVICE_UNAVAILABLE)


def _drop_turn(user_msg):
    """aichat-reliab: a turn that got no answer is removed, so a retry with
    the same client id answers it (before: 409 "still being answered" for
    ever)."""
    try:
        if user_msg is not None and user_msg.pk and not user_msg.session.messages.filter(
                role="assistant", id__gt=user_msg.id).exists():
            user_msg.delete()
    except Exception:  # noqa: BLE001
        log.exception("chat: could not drop a failed turn")


def _send_payload(asst, replayed=False):
    meta = asst.meta or {}
    out = {
        "message": _msg_row(asst),
        "cards": meta.get("cards", []),
        "ai_used": meta.get("source") == "ai",
        "ai_enabled": ai.key_present(),
    }
    if replayed:
        out["replayed"] = True
    return out


def _sse(reply, asst, cards, meta, replayed=False):
    import json as _j

    def gen():
        # chunk the final text into SSE "token" events (~120 chars each).
        step = 120
        for i in range(0, len(reply), step):
            piece = reply[i:i + step]
            # aivoice: "chunk" is the key the app reads (it read only
            # chunk/value, so a "text"-only token rendered as an EMPTY
            # reply); "text" stays for older readers.
            yield "event: token\ndata: " + _j.dumps(
                {"chunk": piece, "text": piece}) + "\n\n"
        done = {"message_id": asst.id, "cards": cards,
                "ai_used": meta.get("source") == "ai",
                "source": meta.get("source"),
                # aivoice: the full reply too, so a client that missed a
                # token still shows the whole answer.
                "text": reply,
                # aibar: credits taken / balance / honest flags per message
                "meta": {k: meta[k] for k in _PUBLIC_META if k in meta}}
        if replayed:
            done["replayed"] = True
        yield "event: done\ndata: " + _j.dumps(done) + "\n\n"

    resp = StreamingHttpResponse(gen(), content_type="text/event-stream")
    resp["Cache-Control"] = "no-cache"
    resp["X-Accel-Buffering"] = "no"
    return resp


def sse_payload(reply, done):
    """aileft: the home chat's stream — the same SSE framing as _sse (token
    chunks of ~120 chars, then one `done` event carrying the whole JSON body
    the non-stream endpoint would have returned, plus `text`)."""
    import json as _j

    def gen():
        step = 120
        for i in range(0, len(reply), step):
            piece = reply[i:i + step]
            yield "event: token\ndata: " + _j.dumps({"chunk": piece, "text": piece}) + "\n\n"
        body = dict(done)
        body["text"] = reply
        yield "event: done\ndata: " + _j.dumps(body, default=str) + "\n\n"

    resp = StreamingHttpResponse(gen(), content_type="text/event-stream")
    resp["Cache-Control"] = "no-cache"
    resp["X-Accel-Buffering"] = "no"
    return resp


class ChatStopView(APIView):
    """aileft: POST /chat/stop {client_id, shown_chars} — the Stop button of
    the home chat and of Assisto AI. Charges only what was delivered, nothing
    under the minimum (rule + limits: core/chat_stop.py)."""
    def post(self, request):
        from . import chat_stop
        cid = G.client_id(request)
        if not cid:
            return Response({"detail": "client_id required"},
                            status=status.HTTP_400_BAD_REQUEST)
        try:
            shown = int(request.data.get("shown_chars") or 0)
        except (TypeError, ValueError):
            shown = 0
        out = chat_stop.request_stop(request.user, cid, shown)
        if out is None:
            return Response({"stopped": False, "reason": "too_late"})
        return Response(out)


# meta keys the app may read on a reply (never cost_usd internals beyond these)
_PUBLIC_META = ("source", "model", "credits", "balance", "free_quota", "text_cut",
                "money_grounding", "ai_unavailable", "level", "crisis",
                "stopped", "refunded",   # aileft: Stop result
                # gap-aichat: the streamed answer carries what the app shows
                # under it (Continue after a cut, "free" continuation, the
                # Better hint, action buttons, AI label, safe mode, web note);
                # before, only /send and a reload had these, so a streamed cut
                # answer in Assisto AI had no Continue.
                "cut", "follow", "hint_better", "actions", "ai_generated",
                "pro_topic", "safe_mode", "web", "ad", "continue_free")

# ---------------------------------------------------------------------------
# GET /chat/status — aivoice: is keyed AI usable right now? (honest no-key state)
# ---------------------------------------------------------------------------
# The free parts that work with NO key (the app lists them in the no-key
# banner). Codes, not text — the app owns the wording (bn / en ARB).
FREE_WITHOUT_KEY = ("own_data", "app_help", "phone_commands", "voice_input")


def chat_status_payload():
    """{ai_available, reason, free}. reason: None when AI is usable,
    'no_key' when no provider key is configured, 'paused' when a key exists
    but the daily budget / kill-switch keeps AI off right now. Never raises:
    an error reads as 'paused' (we never claim AI we cannot deliver)."""
    try:
        if ai.available():
            return {"ai_available": True, "reason": None,
                    "free": list(FREE_WITHOUT_KEY)}
        reason = "paused" if ai.key_present() else "no_key"
    except Exception:  # noqa: BLE001
        reason = "paused"
    return {"ai_available": False, "reason": reason,
            "free": list(FREE_WITHOUT_KEY)}


class ChatStatusView(APIView):
    def get(self, request):
        return Response(chat_status_payload())


class ChatLevelsView(APIView):
    """aifinal PART 3: GET /chat/levels — the answer-level picker (credits per
    answer shown BEFORE sending, max length, temporarily unavailable)."""
    def get(self, request):
        from . import ai_levels_service as ALS
        return Response(ALS.app_payload(request.user, req_lang(request)))


class ChatWelcomeCreditsView(APIView):
    """aifinal PART 4: POST /chat/welcome-credits — the 20 free AI credits,
    ONCE per verified phone + device (antifarm). Idempotent: a second call
    answers granted 0 with the reason."""
    def post(self, request):
        from . import ai_levels_service as ALS
        from . import ai_prompt as AP
        from .otp import device_id
        n, why = ALS.grant_welcome(request.user, device_id(request))
        lang = req_lang(request)
        return Response({"granted": n, "reason": why, "balance": G.balance(request.user),
                         "message": pick(lang, "স্বাগতম! AI-তে ব্যবহারের জন্য %s ফ্রি ক্রেডিট পেলেন (সাধারণ লেভেলে)।"
                                         % AP.to_bn_digits(str(n)),
                                         "Welcome! You got %d free AI credits (for Normal answers)." % n)
                         if n else ""})


# ---------------------------------------------------------------------------
# GET/POST /chat/sessions  — list + create
# ---------------------------------------------------------------------------
class ChatSessionsView(APIView):
    def get(self, request):
        u = request.user
        qs = ChatSession.objects.filter(user=u)
        # exclude archived unless explicitly asked
        if (request.query_params.get("archived") or "").lower() not in ("1", "true"):
            qs = qs.filter(archived=False)
        src = (request.query_params.get("source") or "").strip()
        if src in ("ai", "home"):
            qs = qs.filter(source=src)
        query = (request.query_params.get("query") or "").strip()
        if query:
            qs = qs.filter(
                Q(title__icontains=query) | Q(messages__text__icontains=query)
            ).distinct()
        # pinned first, then most-recent activity.
        qs = qs.annotate(last_at=Max("messages__created_at")) \
               .order_by("-pinned", "-updated_at")
        rows = [_session_row(s) for s in qs[:200]]
        return Response({"sessions": rows})

    def post(self, request):
        u = request.user
        title = (request.data.get("title") or "").strip()
        s = ChatSession.objects.create(user=u, title=title[:120],
                                       title_custom=bool(title))
        return Response(_session_row(s), status=status.HTTP_201_CREATED)


# ---------------------------------------------------------------------------
# PATCH/DELETE /chat/sessions/<id>  — rename / pin / archive / delete
# ---------------------------------------------------------------------------
class ChatSessionDetailView(APIView):
    def _get(self, request, sid):
        return get_object_or_404(ChatSession, id=sid, user=request.user)

    def patch(self, request, sid):
        s = self._get(request, sid)
        if "title" in request.data:
            t = (request.data.get("title") or "").strip()
            s.title = t[:120]
            s.title_custom = True  # a manual rename is sticky
        if "pinned" in request.data:
            s.pinned = bool(request.data.get("pinned"))
        if "archived" in request.data:
            s.archived = bool(request.data.get("archived"))
        s.save()
        return Response(_session_row(s))

    def delete(self, request, sid):
        s = self._get(request, sid)
        _forget_photo_answers(request.user, s)
        s.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


def _forget_photo_answers(user, session):
    """h3-rel row 1: a deleted chat takes its photo answers with it. The
    chat-vision job of a photo asked in this chat kept the TEXT answer (what
    Assisto saw in the photo): GET /chat-vision/jobs/<id> still showed it and
    a new chat sending photo_job=<id> got the deleted photo back into the AI's
    context. The money fields (funding, credits, cost) stay for the ledger."""
    try:
        from .models import PhotoStudioJob
        ids = set()
        for meta in session.messages.values_list("meta", flat=True):
            try:
                pk = int((meta or {}).get("photo_job") or 0)
            except (TypeError, ValueError, AttributeError):
                pk = 0
            if pk > 0:
                ids.add(pk)
        if not ids:
            return 0
        n = 0
        for job in PhotoStudioJob.objects.filter(user=user, pk__in=ids):
            job.options = {"deleted": True}
            job.prompt = ""
            job.save(update_fields=["options", "prompt"])
            n += 1
        return n
    except Exception:  # noqa: BLE001 — never blocks the delete itself
        log.exception("chat: could not forget the photo answers of a deleted chat")
        return 0


# ---------------------------------------------------------------------------
# GET /chat/sessions/<id>/messages  — full transcript
# ---------------------------------------------------------------------------
class ChatMessagesView(APIView):
    def get(self, request, sid):
        s = get_object_or_404(ChatSession, id=sid, user=request.user)
        msgs = [_msg_row(m) for m in s.messages.order_by("created_at", "id")]
        return Response({"session": _session_row(s), "messages": msgs})


# ---------------------------------------------------------------------------
# POST /chat/sessions/<id>/send  — append user msg + produce the reply
# ---------------------------------------------------------------------------
class ChatSendView(APIView):
    def post(self, request, sid):
        u = request.user
        lang = req_lang(request)
        s = get_object_or_404(ChatSession, id=sid, user=u)
        text = (request.data.get("text") or "").strip()
        if not text:
            return Response(
                {"detail": pick(lang, "কিছু লিখুন।", "Type something.")},
                status=status.HTTP_400_BAD_REQUEST)

        stop, cid, replay = _gate(request, s, text, lang)
        if stop is not None:
            return stop
        if replay is not None:       # aibar: same client_id -> same answer, no charge
            return Response(_send_payload(replay, replayed=True))

        first = not s.messages.filter(role="user").exists()
        user_msg = ChatMessage.objects.create(session=s, role="user", text=text,
                                              meta={"client_id": cid} if cid else {})
        if first:
            s.derive_title(text)

        history = _history_for(s, upto_id=user_msg.id)
        fk, ffree = follow_kind(request, text, s)
        kw = dict(credout=credits_out.supported(request), mode=_chat_mode(request),
                  photo=_photo_context(request), level=_chat_level(request),
                  follow=fk, follow_free=ffree)
        try:
            reply, meta, cards = _produce_reply(u, s, text, lang, history, **kw)
        except credits_out.CreditsOut as e:
            user_msg.delete()        # nothing saved; the title is not saved either
            return credits_out.response(u, lang, e.need)
        except Exception:  # noqa: BLE001 — aichat-reliab: never a stuck turn
            log.exception("chat send: producer failed")
            _drop_turn(user_msg)
            return _server_error(lang)
        asst = ChatMessage.objects.create(session=s, role="assistant",
                                           text=reply, meta=meta)
        s.save()  # bump updated_at
        from . import chat_stop     # aileft: a Stop that came in meanwhile
        if chat_stop.after_turn(u, cid, asst.id):
            asst.refresh_from_db()
            reply, meta = asst.text, asst.meta
        return Response({
            "message": _msg_row(asst),
            "cards": cards,
            "ai_used": meta.get("source") == "ai",
            "ai_enabled": ai.key_present(),
        })


# ---------------------------------------------------------------------------
# GET/POST /chat/sessions/<id>/stream  — SSE token stream of the reply
# ---------------------------------------------------------------------------
class EventStreamRenderer(BaseRenderer):
    """gap-aichat2: lets DRF content negotiation accept `Accept:
    text/event-stream` (the app's stream requests). Without it every stream
    request was answered 406 Not Acceptable before the view ran, so home-chat
    and Assisto AI streaming never started and every turn fell back to the
    non-stream POST. The stream itself is a StreamingHttpResponse (not
    rendered); an error Response (402 / 429 / 400) is rendered as JSON text so
    the app still reads its reason."""
    media_type = "text/event-stream"
    format = "sse"
    charset = "utf-8"

    def render(self, data, accepted_media_type=None, renderer_context=None):
        if data is None:
            return b""
        import json as _j
        return _j.dumps(data, ensure_ascii=False, default=str).encode("utf-8")


# JSON first (a client without an Accept header still gets JSON errors)
STREAM_RENDERERS = (JSONRenderer, EventStreamRenderer)


class ChatStreamView(APIView):
    """Server-Sent-Events stream of the reply. We compute the full reply via the
    same `_produce_reply` path (so credits/kill-switch/Brain-fallback are all
    identical to /send), persist it, then emit it as token chunks. If the provider
    lib doesn't support real token streaming we simply chunk the final text — the
    app handles both. Robust by construction: a chunked final answer is always a
    valid SSE stream."""
    renderer_classes = STREAM_RENDERERS   # gap-aichat2: no 406 on Accept: text/event-stream

    def get(self, request, sid):
        return self._run(request, sid, (request.query_params.get("text") or "").strip())

    def post(self, request, sid):
        return self._run(request, sid, (request.data.get("text") or "").strip())

    def _run(self, request, sid, text):
        u = request.user
        lang = req_lang(request)
        s = get_object_or_404(ChatSession, id=sid, user=u)
        if not text:
            return Response(
                {"detail": pick(lang, "কিছু লিখুন।", "Type something.")},
                status=status.HTTP_400_BAD_REQUEST)

        stop, cid, replay = _gate(request, s, text, lang)
        if stop is not None:
            return stop
        if replay is not None:       # aibar: same client_id -> same answer, no charge
            rm = replay.meta or {}
            return _sse(replay.text, replay, rm.get("cards", []), rm, replayed=True)

        first = not s.messages.filter(role="user").exists()
        user_msg = ChatMessage.objects.create(session=s, role="user", text=text,
                                              meta={"client_id": cid} if cid else {})
        if first:
            s.derive_title(text)
        history = _history_for(s, upto_id=user_msg.id)
        fk, ffree = follow_kind(request, text, s)
        kw = dict(credout=credits_out.supported(request), mode=_chat_mode(request),
                  photo=_photo_context(request), level=_chat_level(request),
                  follow=fk, follow_free=ffree)
        from . import chat_live_stream as LS
        if LS.enabled():
            return self._live(u, s, text, lang, history, kw, user_msg, cid)
        try:
            reply, meta, cards = _produce_reply(u, s, text, lang, history, **kw)
        except credits_out.CreditsOut as e:
            # credout: a plain 402 JSON (not an SSE stream) — nothing saved.
            user_msg.delete()
            return credits_out.response(u, lang, e.need)
        except Exception:  # noqa: BLE001 — aichat-reliab: never a stuck turn
            log.exception("chat stream: producer failed")
            _drop_turn(user_msg)
            return _server_error(lang)
        asst = ChatMessage.objects.create(session=s, role="assistant",
                                           text=reply, meta=meta)
        s.save()
        from . import chat_stop     # aileft: a Stop that came in meanwhile
        if chat_stop.after_turn(u, cid, asst.id):
            asst.refresh_from_db()
            reply, meta = asst.text, asst.meta
        # aibar honest limit: the reply is complete (and has passed every
        # guard: action claims, medical, invented money) BEFORE the first
        # token is sent — guarded text only, never raw provider tokens.
        return _sse(reply, asst, cards, meta)

    def _live(self, u, s, text, lang, history, kw, user_msg, cid):
        """aichat-nine: real streaming — complete, guarded sentences go to
        the app while the model is still writing (core/chat_live_stream.py).
        Same producer, same save / Stop / charge as the path above."""
        from . import chat_live_stream as LS
        from . import chat_stop
        t0 = time.monotonic()
        sink = LS.LiveSink()

        def produce():
            try:
                reply, meta, cards = _produce_reply(u, s, text, lang, history, live=sink, **kw)
                asst = ChatMessage.objects.create(session=s, role="assistant",
                                                  text=reply, meta=meta)
                s.save()
                if chat_stop.after_turn(u, cid, asst.id):   # aileft: a Stop meanwhile
                    asst.refresh_from_db()
                    reply, meta = asst.text, asst.meta
                sink.finish(("done", reply, asst, cards, meta))
            except credits_out.CreditsOut as e:
                sink.finish(("credout", e))
            except Exception as e:  # noqa: BLE001 — reported on the request thread
                log.exception("chat live stream: producer failed")
                _drop_turn(user_msg)         # aichat-reliab: the retry answers it
                sink.finish(("error", e))
        th = LS.run_worker(produce)
        first = None
        while first is None:
            try:
                first = sink.q.get(timeout=1.0)
            except Exception:  # noqa: BLE001 — queue.Empty
                if not th.is_alive() and sink.q.empty():
                    first = ("error", RuntimeError("producer ended"))
                elif time.monotonic() - t0 > LS.FIRST_WAIT_S:
                    first = ("error", RuntimeError("no first event"))
        if first[0] != "token":
            th.join(timeout=30)
            if first[0] == "credout":
                user_msg.delete()            # credout: plain 402 JSON, nothing saved
                return credits_out.response(u, lang, first[1].need)
            if first[0] == "error":
                # aichat-reliab: an honest 503 (was a bare 500); a producer
                # still running keeps its turn (the retry replays it)
                return _server_error(lang)
            _k, reply, asst, cards, meta = first
            return _sse(reply, asst, cards, meta)

        import json as _j

        def gen():
            item = first
            try:
                while True:
                    if item[0] == "token":
                        if sink.first_at is not None and item is first:
                            log.info("chat live stream: first token %d ms",
                                     int((sink.first_at - t0) * 1000))
                        yield "event: token\ndata: " + _j.dumps(
                            {"chunk": item[1], "text": item[1]}) + "\n\n"
                    elif item[0] == "done":
                        _k, reply, asst, cards, meta = item
                        for piece in LS.suffix_chunks(reply, sink.released):
                            yield "event: token\ndata: " + _j.dumps(
                                {"chunk": piece, "text": piece}) + "\n\n"
                        done = {"message_id": asst.id, "cards": cards,
                                "ai_used": meta.get("source") == "ai",
                                "source": meta.get("source"), "text": reply,
                                "meta": {k: meta[k] for k in _PUBLIC_META if k in meta},
                                "timing": {"first_token_ms": int(((sink.first_at or time.monotonic())
                                                                  - t0) * 1000),
                                           "total_ms": int((time.monotonic() - t0) * 1000)}}
                        yield "event: done\ndata: " + _j.dumps(done) + "\n\n"
                        return
                    else:
                        # the producer failed after text was shown (should not
                        # happen: _produce_reply never raises past credout)
                        return
                    item = sink.q.get(timeout=LS.FIRST_WAIT_S)
            finally:
                th.join(timeout=LS.FIRST_WAIT_S)

        resp = StreamingHttpResponse(gen(), content_type="text/event-stream")
        resp["Cache-Control"] = "no-cache"
        resp["X-Accel-Buffering"] = "no"
        return resp


# ---------------------------------------------------------------------------
# POST /chat/sessions/<id>/regenerate  — re-answer the last user turn
# ---------------------------------------------------------------------------
def _regen_wait(user, session):
    """Regenerates replace the reply (no new user turn), so they are counted
    on the AI usage log: at most the chat's per-minute rate of AI chat calls
    in the last minute."""
    try:
        from datetime import timedelta
        from django.conf import settings as _s
        from .models import AIUsage
        per_min = int(getattr(_s, "AI_CHAT_RATE_PER_MIN", 10))
        since = timezone.now() - timedelta(seconds=60)
        n = AIUsage.objects.filter(user=user, created_at__gte=since,
                                   feature__startswith="chat").count()
        return 60 if per_min > 0 and n >= per_min else 0
    except Exception:  # noqa: BLE001
        return 0


class ChatRegenerateView(APIView):
    """Re-answer the last user turn, replacing the last assistant message. An
    optional {edit} first replaces the last USER message text (edit+regenerate)."""
    def post(self, request, sid):
        u = request.user
        lang = req_lang(request)
        s = get_object_or_404(ChatSession, id=sid, user=u)

        last_user = s.messages.filter(role="user").order_by("-created_at", "-id").first()
        if not last_user:
            return Response(
                {"detail": pick(lang, "আগে একটি বার্তা পাঠান।", "Send a message first.")},
                status=status.HTTP_400_BAD_REQUEST)
        # aichat-reliab: `replaces` = the answer the app shows. When the
        # server already replaced THAT answer (the app never got the new one:
        # network drop / app closed) a repeated tap gets the new answer back,
        # not a second paid one.
        replaces = str(request.data.get("replaces") or "").strip()
        edit_in = request.data.get("edit")
        if replaces and (edit_in is None or (edit_in or "").strip() == last_user.text):
            cur = s.messages.filter(role="assistant", id__gt=last_user.id).order_by("id").first()
            if cur is not None and str((cur.meta or {}).get("regen_of") or "") == replaces:
                return Response(_send_payload(cur, replayed=True))
        # aibar: regenerate is an AI call too — the same burst limit (counted
        # on stored turns, so a regenerate loop is bounded by the hour cap of
        # the chat's turns plus this check on recent AI answers).
        wait = _regen_wait(u, s)
        if wait:
            resp = Response(G.rate_limited_body(lang, wait),
                            status=status.HTTP_429_TOO_MANY_REQUESTS)
            resp["Retry-After"] = str(wait)
            return resp

        edit = request.data.get("edit")
        old_text = last_user.text
        if edit is not None:
            edit = (edit or "").strip()
            if not edit:
                return Response(
                    {"detail": pick(lang, "সম্পাদিত বার্তা খালি হতে পারে না।",
                                    "Edited message can't be empty.")},
                    status=status.HTTP_400_BAD_REQUEST)
            last_user.text = edit
            last_user.save(update_fields=["text"])
            # a first-turn edit should refresh an auto-derived title too
            if not s.title_custom:
                s.derive_title(edit)

        history = _history_for(s, upto_id=last_user.id)
        # gap-aichat: regenerating a Continue turn continues again (the model
        # gets the Continue note, not the bare word "Continue"); it is a new
        # version the user asked for, so it is a normal (paid) turn.
        old_asst = s.messages.filter(role="assistant", id__gt=last_user.id).order_by("id").first()
        regen_follow = str(((old_asst.meta or {}).get("follow") if old_asst else "") or "")
        if regen_follow not in ("continue", "more") or edit is not None:
            regen_follow = ""
        try:
            reply, meta, cards = _produce_reply(u, s, last_user.text, lang, history,
                                            credout=credits_out.supported(request),
                                            mode=_chat_mode(request),
                                            photo=_photo_context(request),
                                            level=_chat_level(request),
                                            follow=regen_follow)
        except credits_out.CreditsOut as e:
            # credout: the old reply stays (it is only dropped after a new
            # reply exists) and an edit is undone.
            if last_user.text != old_text:
                last_user.text = old_text
                last_user.save(update_fields=["text"])
            return credits_out.response(u, lang, e.need)
        except Exception:  # noqa: BLE001 — aichat-reliab: honest, old answer kept
            log.exception("chat regenerate: producer failed")
            if last_user.text != old_text:
                last_user.text = old_text
                last_user.save(update_fields=["text"])
            return _server_error(lang)
        if old_asst is not None:
            meta = dict(meta, regen_of=old_asst.id)

        # drop every message AFTER the last user turn (the old assistant reply,
        # and anything stray) so the transcript stays clean.
        s.messages.filter(created_at__gte=last_user.created_at) \
                  .exclude(id=last_user.id).delete()

        asst = ChatMessage.objects.create(session=s, role="assistant",
                                           text=reply, meta=meta)
        s.save()
        return Response({
            "message": _msg_row(asst),
            "cards": cards,
            "ai_used": meta.get("source") == "ai",
            "ai_enabled": ai.key_present(),
        })


# ---------------------------------------------------------------------------
# ai-report: report / flag an AI answer (Google Play AI-Generated Content policy)
# ---------------------------------------------------------------------------
# POST chat/report {message_id?, session_id?, surface?, reason, note?, text?}
#   message_id  — a stored assistant ChatMessage of THIS user (home / AI chat);
#                 the snapshot is then taken from the server copy, not the app.
#   text        — the answer as shown, for answers that are not stored in a
#                 chat session (photo answers, business AI drafts). Text only.
# GET  chat/report -> the caller's own reports (newest first, max 50).
# Rate limit: AI_REPORT_PER_HOUR (10) / AI_REPORT_PER_DAY (30) per user; the
# same message reported twice returns the first report (no duplicate row).
AI_REPORT_PER_HOUR = 10
AI_REPORT_PER_DAY = 30
_AI_REPORT_MAX_TEXT = 4000

_AI_REPORT_MSG = {
    "bad_reason": ("একটি কারণ বেছে নিন।", "Choose a reason."),
    "not_found": ("উত্তরটি পাওয়া যায়নি।", "That answer was not found."),
    "no_text": ("রিপোর্ট করার মতো কোনো উত্তর নেই।", "There is no answer to report."),
    "rate_limited": ("অনেকগুলো রিপোর্ট পাঠানো হয়েছে। কিছুক্ষণ পরে আবার চেষ্টা করুন।",
                     "Too many reports. Please try again later."),
    "ok": ("ধন্যবাদ। আমরা উত্তরটি পর্যালোচনা করব।",
           "Thank you. We will review this answer."),
}


def _ai_report_row(r):
    return {"id": r.id, "surface": r.surface, "reason": r.reason,
            "status": r.status, "message_id": r.message_id,
            "created_at": r.created_at.isoformat()}


class AiReportView(APIView):
    def get(self, request):
        from .models import AiAnswerReport
        rows = AiAnswerReport.objects.filter(user=request.user)[:50]
        return Response({"ok": True, "results": [_ai_report_row(r) for r in rows]})

    def post(self, request):
        from datetime import timedelta
        from .models import AiAnswerReport
        lang = req_lang(request)
        d = request.data or {}

        def err(code, st=400):
            bn, en = _AI_REPORT_MSG[code]
            return Response({"ok": False, "code": code, "detail": pick(lang, bn, en)},
                            status=st)

        reason = str(d.get("reason") or "").strip().lower()
        if reason not in AiAnswerReport.REASONS:
            return err("bad_reason")
        surface = str(d.get("surface") or "chat").strip().lower()
        if surface not in AiAnswerReport.SURFACES:
            surface = "other"
        note = str(d.get("note") or "").strip()[:500]

        msg = None
        mid = d.get("message_id")
        if mid not in (None, ""):
            try:
                mid = int(mid)
            except (TypeError, ValueError):
                return err("not_found", 404)
            msg = (ChatMessage.objects.select_related("session")
                   .filter(pk=mid, role="assistant", session__user=request.user)
                   .first())
            if msg is None:
                return err("not_found", 404)
            mine = AiAnswerReport.objects.filter(user=request.user, message=msg).first()
            if mine is not None:     # already reported: idempotent
                return Response({"ok": True, "duplicate": True,
                                 "detail": pick(lang, *_AI_REPORT_MSG["ok"]),
                                 **_ai_report_row(mine)}, status=200)
            text = msg.text or ""
            sid = str(msg.session_id)
        else:
            text = str(d.get("text") or "")
            sid = str(d.get("session_id") or "")[:40]
        text = text.strip()[:_AI_REPORT_MAX_TEXT]
        if not text:
            return err("no_text")

        now = timezone.now()
        recent = AiAnswerReport.objects.filter(user=request.user)
        if (recent.filter(created_at__gte=now - timedelta(hours=1)).count() >= AI_REPORT_PER_HOUR
                or recent.filter(created_at__gte=now - timedelta(days=1)).count() >= AI_REPORT_PER_DAY):
            resp = err("rate_limited", 429)
            resp["Retry-After"] = "3600"
            return resp

        r = AiAnswerReport.objects.create(
            user=request.user, surface=surface, message=msg, session_id_ref=sid,
            reason=reason, note=note, answer_text=text)
        return Response({"ok": True, "detail": pick(lang, *_AI_REPORT_MSG["ok"]),
                         **_ai_report_row(r)}, status=201)


# ---------------------------------------------------------------------------
# Owner AI chat rebuild (4 Nov 01:02): confirm cards + one-tap clean-up
# ---------------------------------------------------------------------------
class AgentConfirmView(APIView):
    """POST /agent/confirm {pending_id, yes} — the ONLY way an AI chat
    proposal (expense / income / reminder / note / name) is written."""
    def post(self, request):
        from . import ai_tools as AT
        d = request.data or {}
        code, body = AT.confirm(request.user, d.get("pending_id"), d.get("yes") is True)
        return Response(body, status=code)


class AgentEntriesView(APIView):
    """GET /agent/ai-entries -> entries the AI chat wrote (source=ai, last 14
    days); POST {items:[{model,id}]} deletes the chosen ones (one-tap clean-up
    of the old parser's false entries)."""
    def get(self, request):
        from . import ai_tools as AT
        return Response({"items": AT.agent_entries(request.user)})

    def post(self, request):
        from . import ai_tools as AT
        items = (request.data or {}).get("items")
        if items == "all":
            items = AT.agent_entries(request.user)
        n = AT.clean_up(request.user, items if isinstance(items, list) else [])
        return Response({"ok": True, "deleted": n})
