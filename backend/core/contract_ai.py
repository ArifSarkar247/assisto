"""vision-3 (24 Dec, VISION_GAP_24DEC N-3): REAL AI in the contract analyzer.

The free, deterministic rule scan (core.logic.contract_analyzer) stays free
and runs first. The AI read is the paid layer on top:

* INPUT: pasted text, or the TEXT LAYER of a PDF (pypdf; no OCR). A scanned
  PDF / photo has no text layer -> an honest "photo reading comes later"
  state, nothing charged.
* PRICE (40 % profit rule, worked out in tests_vision_3_5_8): 5 credits per
  page, at least 10 a document. A "page" of pasted text = 3,000 characters;
  a PDF page = a real page. At most 20 pages (60,000 characters, the rule
  engine's own cap).
* BILLING: credits are taken FIRST through the normal billing path
  (billing.charge — plan pool, packs, free/rewarded buckets, the family pool),
  then the model is called with user=None and feature "contract.ai" (listed
  in ai_levels_service.FREE_EXEMPT: billed here, never twice). Anything we
  cannot use — no provider, busy, an empty reply — is refunded to the SAME
  lots. A reply cut at the output limit is shown up to its last full sentence,
  is NEVER charged (refunded) and offers "Continue" from the cut point.
* ANSWER (owner AI answer-quality rule, CLAUDE.md): a short summary first,
  then every risky clause under its own heading — what it says in plain
  words, why it matters, what to ask or change before signing — Bangladesh
  context in general terms, then a clear next step. Bangla when the user
  writes Bangla (or the app is in Bangla), English otherwise.
* NEVER LEGAL ADVICE: the reply always starts with the "this is not legal
  advice" line (server-side, so no client can drop it).
* PRIVACY: the contract text is not stored; phones / NID / account numbers /
  e-mails are masked before any provider sees them (ai.generate pii=True).
"""
import io
import logging
import math
import re

from django.utils import timezone

from .logic import contract_analyzer as CA

log = logging.getLogger(__name__)

FEATURE = "contract.ai"
CHARGE_ACTION = "contract_ai"
CREDITS_PER_PAGE = 5
MIN_CREDITS = 10
CHARS_PER_PAGE = 3000
MAX_PAGES = 20
MAX_PDF_BYTES = 5 * 1024 * 1024
DAILY_CAP = 20
MAX_REPLY_CHARS = 16000

NOTICE = {
    "bn": "⚖️ এটা আইনি পরামর্শ নয় — এটি AI-এর তৈরি একটি রিভিউ সহায়তা। সই করার আগে একজন আইনজীবীর সাথে কথা বলুন।",
    "en": "⚖️ This is not legal advice — it is an AI-made review aid. Talk to a lawyer before you sign.",
}
OCR_LATER = {
    "bn": "ছবি বা স্ক্যান করা PDF থেকে লেখা পড়া (OCR) এখনো চালু হয়নি — শিগগির আসছে। এখন লেখাটি পেস্ট করুন বা লেখা-সহ PDF দিন।",
    "en": "Reading text from a photo or a scanned PDF (OCR) is not available yet — it is coming. For now, paste the text or use a PDF that has a text layer.",
}

_STATES = {
    "no_key": ("AI এখনো যুক্ত হয়নি — নিয়মভিত্তিক বিশ্লেষণ উপরে সম্পূর্ণ কাজ করছে। কোনো ক্রেডিট কাটা হয়নি।",
               "AI is not connected yet — the rule-based check above works fully. No credits were used."),
    "credits": ("এই বিশ্লেষণে %(need)d ক্রেডিট লাগবে — আপনার ক্রেডিট কম। ক্রেডিট নিন, তারপর আবার চেষ্টা করুন।",
                "This analysis needs %(need)d credits — your balance is too low. Top up, then try again."),
    "busy": ("AI এখন ব্যস্ত — একটু পরে আবার চেষ্টা করুন। কোনো ক্রেডিট কাটা হয়নি।",
             "AI is busy right now — please try again in a little while. No credits were used."),
    "cap": ("আজ চুক্তি বিশ্লেষণের সীমা (%(cap)d বার) শেষ — কাল আবার চেষ্টা করুন।",
            "Today's limit for contract analysis (%(cap)d) is used up — please try again tomorrow."),
    "bad_reply": ("AI-র উত্তর ঠিকমতো আসেনি — কোনো ক্রেডিট কাটা হয়নি। আবার চেষ্টা করুন।",
                  "The AI reply did not come through properly — no credits were used. Please try again."),
    "cut": ("উত্তরটি দৈর্ঘ্যের সীমায় থেমেছে — যতটুকু পুরো এসেছে দেখানো হলো, এর জন্য কোনো ক্রেডিট কাটা হয়নি। বাকিটা পেতে \"চালিয়ে যান\" চাপুন।",
            "The answer stopped at its length limit — the complete part is shown and no credits were used for it. Tap \"Continue\" for the rest."),
    "pdf_unavailable": (
        "PDF পড়ার ব্যবস্থা এই সার্ভারে এখনো চালু হয়নি — লেখাটি কপি করে পেস্ট করুন।",
        "PDF reading is not switched on on this server yet — please copy and paste the text."),
    "pdf_bad": ("এই ফাইলটি পড়া গেল না — এটি কি সত্যিই PDF? লেখাটি কপি করে পেস্ট করেও দেখতে পারেন।",
                "This file could not be read — is it really a PDF? You can also copy and paste the text."),
    "pdf_locked": ("PDF-টি পাসওয়ার্ড দিয়ে বন্ধ — পাসওয়ার্ড ছাড়া খোলা PDF দিন বা লেখাটি পেস্ট করুন।",
                   "The PDF is password-protected — use an unlocked PDF or paste the text."),
    "pdf_too_big": ("PDF-টি অনেক বড় (সর্বোচ্চ ৫ MB) — দরকারি পাতাগুলোর লেখা পেস্ট করুন।",
                    "The PDF is too big (5 MB max) — paste the text of the pages you need."),
    "too_many_pages": ("একবারে সর্বোচ্চ %(max)d পাতা পড়া যায় — চুক্তিটি ভাগ করে দিন।",
                       "Up to %(max)d pages can be read at once — please split the contract."),
    "empty_text": ("চুক্তির লেখা পেস্ট করুন।", "Paste the contract text."),
    "too_short": ("লেখাটি খুব ছোট — পুরো চুক্তির লেখা পেস্ট করুন।",
                  "The text is too short — paste the whole contract."),
}
_STATES["pdf_no_text"] = (OCR_LATER["bn"], OCR_LATER["en"])   # a scan / photo

_BN = re.compile(r"[ঀ-৿]")


class ContractAIError(Exception):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


def message(code, lang, **kw):
    bn, en = _STATES.get(code, _STATES["busy"])
    text = en if lang == "en" else bn
    try:
        return text % kw if kw else text.replace("%%", "%")
    except (KeyError, TypeError, ValueError):
        return text


# ------------------------------------------------------------ price
def text_pages(text):
    """Pages of pasted text: 3,000 characters each (whitespace collapsed)."""
    n = len(" ".join(str(text or "").split()))
    return max(1, int(math.ceil(n / float(CHARS_PER_PAGE))))


def credits_for(pages):
    return max(MIN_CREDITS, CREDITS_PER_PAGE * max(1, int(pages or 1)))


def quote(pages):
    pages = max(1, int(pages or 1))
    return {"pages": pages, "credits": credits_for(pages), "per_page": CREDITS_PER_PAGE,
            "min_credits": MIN_CREDITS, "max_pages": MAX_PAGES,
            "too_many_pages": pages > MAX_PAGES}


def reply_lang(text, asked="", app_lang="bn"):
    """Explicit ask (bn/en) wins; Bangla script in the contract -> bn; else the
    app's language."""
    if asked in ("bn", "en"):
        return asked
    if _BN.search(str(text or "")):
        return "bn"
    return "en" if app_lang == "en" else "bn"


# ------------------------------------------------------------ PDF
def pdf_text(data):
    """PDF bytes -> (text, pages). Text layer only (no OCR). Raises
    ContractAIError(pdf_too_big | pdf_bad | pdf_locked | too_many_pages |
    pdf_no_text | pdf_unavailable)."""
    if not data:
        raise ContractAIError("pdf_bad")
    if len(data) > MAX_PDF_BYTES:
        raise ContractAIError("pdf_too_big")
    if not bytes(data[:1024]).lstrip().startswith(b"%PDF-"):
        raise ContractAIError("pdf_bad")
    try:
        from pypdf import PdfReader
    except ImportError:   # the server has not installed requirements.txt yet
        raise ContractAIError("pdf_unavailable")
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            try:
                ok = reader.decrypt("")
            except Exception:  # noqa: BLE001
                ok = 0
            if not ok:
                raise ContractAIError("pdf_locked")
        pages = len(reader.pages)
        if pages > MAX_PAGES:
            raise ContractAIError("too_many_pages")
        parts = []
        for p in reader.pages:
            parts.append(p.extract_text() or "")
            if sum(len(x) for x in parts) > CA.MAX_TEXT:
                break
    except ContractAIError:
        raise
    except Exception:  # noqa: BLE001 — a broken file is the user's honest state
        log.info("contract_ai: unreadable pdf", exc_info=True)
        raise ContractAIError("pdf_bad")
    text = "\n".join(x.strip() for x in parts if x.strip())[:CA.MAX_TEXT]
    if len(text.strip()) < 40:
        raise ContractAIError("pdf_no_text")   # a scan: OCR comes later
    return text, max(1, pages)


# ------------------------------------------------------------ prompt
def _task(lang, rules, cont=""):
    kinds = ", ".join(rules.get("clause_kinds") or []) or "none"
    target = "Bangla (standard Bangla in Bengali script, Bangla digits)" if lang == "bn" else "English"
    t = (
        "You review a contract / agreement / lease / loan paper / terms of service for a person "
        "in Bangladesh who is about to sign it. Write in %s for an ordinary reader (no legal "
        "jargon; explain any legal word you must use).\n"
        "Structure:\n"
        "1. A 2-3 sentence summary first: what this paper is, who the parties are (as written), "
        "and the overall risk level (low / medium / high) with the main reason.\n"
        "2. Then EVERY risky or one-sided clause, each under its own short heading with: what it "
        "says in plain words (quote at most one short phrase), why it matters for this person "
        "(with a concrete example in taka where the text gives amounts), and exactly what to ask "
        "or change before signing.\n"
        "3. Important things that are MISSING (e.g. notice period, refund, who pays repairs, "
        "dispute process) — only if really missing.\n"
        "4. Bangladesh context in general terms where it helps (for example: rent advance "
        "customs, stamp duty and registration in general, bKash / Nagad payment receipts, "
        "keeping a signed copy, local arbitration or courts) — never cite section numbers you "
        "are not sure of, never invent laws, amounts or dates that are not in the text.\n"
        "5. End with one clear next step.\n"
        "Rules: use ONLY what the text says; if a part is unclear, say so. Do not write a "
        "'not legal advice' line yourself (the app shows it). No greeting. "
        "A free rule-based scan already flagged these clause kinds: %s — confirm or correct "
        "them, and add anything it missed." % (target, kinds))
    if cont:
        t += ("\n\nYour previous answer stopped at its length limit; the user saw it up to the "
              "part inside <shown>…</shown>. Continue EXACTLY from that point — no summary "
              "again, do not repeat any heading, clause or sentence already shown; keep the "
              "numbering going; finish the whole answer and end with one clear next step.\n"
              "<shown>\n%s\n</shown>" % cont[-6000:])
    return t


def _max_tokens(pages):
    return min(6000, 1200 + 500 * max(1, int(pages or 1)))


# ------------------------------------------------------------ run
def calls_today(user):
    from .models import CreditLedger
    start = timezone.localtime().replace(hour=0, minute=0, second=0, microsecond=0)
    # one charge may take from several lots (several rows, one spend ref)
    return (CreditLedger.objects.filter(user=user, note=FEATURE, created_at__gte=start,
                                        delta__lt=0)
            .values("source_id").distinct().count())


def _refund(user, res, why):
    charged = int((res or {}).get("charged") or 0)
    if user is None or charged <= 0:
        return 0
    ref = (res or {}).get("spend_ref") or None
    try:
        if ref and str(ref).startswith("fam:"):
            from . import probashi_plan as PB
            PB.return_pool(ref, note="ai_refund:" + why)
        else:
            from . import billing
            billing.credit(user, "adjust", charged, note="ai_refund:" + why, spend_ref=ref)
    except Exception:  # noqa: BLE001 — logged loudly; the owner's reconcile finds it
        log.error("contract_ai: refund failed (%s)", why, exc_info=True)
    return charged


def analyze(user, text, pages, lang, source="text", cont="", dry_run=False):
    """MAIN ENTRY. -> response dict (always 200-safe; `ai_state` says what
    happened): used | cut | no_key | credits | busy | cap | bad_reply |
    empty_text | too_short | too_many_pages | quote."""
    from . import ai, billing
    text = str(text or "")[:CA.MAX_TEXT]
    rules = CA.analyze(text)
    q = quote(pages)
    base = {"source": source, "pages": q["pages"], "credits_needed": q["credits"],
            "price": q, "rules": rules, "lang": lang, "legal_notice": NOTICE[lang],
            "ocr": False, "ocr_note": OCR_LATER[lang], "charged": 0, "refunded": 0,
            "cut": False, "text": ""}
    for p in rules["problems"]:
        return dict(base, ai_state=p, message=message(p, lang))
    if q["too_many_pages"]:
        return dict(base, ai_state="too_many_pages", message=message("too_many_pages", lang,
                                                                     max=MAX_PAGES))
    if dry_run:
        return dict(base, ai_state="quote", available=bool(ai.available()))
    if not ai.available():
        return dict(base, ai_state="no_key", message=message("no_key", lang))
    if calls_today(user) >= DAILY_CAP:
        return dict(base, ai_state="cap", message=message("cap", lang, cap=DAILY_CAP))
    res = billing.charge(user, CHARGE_ACTION, qty=1, note=FEATURE, exact=q["credits"])
    if not res.get("ok"):
        st = "busy" if res.get("reason") == "guard_over" else "credits"
        return dict(base, ai_state=st, message=message(st, lang, need=q["credits"]))
    charged = int(res.get("charged") or 0)
    meta = {}
    try:
        out, _cost = ai.generate(task=_task(lang, rules, cont), data=text, tier="medium",
                                 feature="contract.ai", max_tokens=_max_tokens(q["pages"]),
                                 user=None, pii=True, out_meta=meta)
    except ai.AIUnavailable as e:
        _refund(user, res, "contract_" + e.reason)
        st = "no_key" if e.reason == "no_key" else "busy"
        return dict(base, ai_state=st, refunded=charged, message=message(st, lang))
    except Exception:  # noqa: BLE001 — never a 500, never a charge for nothing
        log.warning("contract_ai: call failed", exc_info=True)
        _refund(user, res, "contract_error")
        return dict(base, ai_state="busy", refunded=charged, message=message("busy", lang))
    body = (out or "").strip()
    if cont:
        try:
            from .views_chat import trim_repeat
            body = trim_repeat([cont], body).strip()
        except Exception:  # noqa: BLE001 — the raw continuation is still useful
            pass
    if len(body) < 40:
        _refund(user, res, "contract_empty")
        return dict(base, ai_state="bad_reply", refunded=charged, message=message("bad_reply", lang))
    if meta.get("truncated") or len(body) > MAX_REPLY_CHARS:
        from .views_chat import end_at_sentence
        whole = end_at_sentence(body[:MAX_REPLY_CHARS])
        _refund(user, res, "contract_cut")
        return dict(base, ai_state="cut", cut=True, refunded=charged, charged=0,
                    text=("" if cont else NOTICE[lang] + "\n\n") + whole,
                    continue_after=((cont + "\n\n") if cont else "") + whole,
                    message=message("cut", lang))
    return dict(base, ai_state="used", charged=charged,
                text=("" if cont else NOTICE[lang] + "\n\n") + body)
