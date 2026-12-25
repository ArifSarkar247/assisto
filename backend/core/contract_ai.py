"""vision-3 (24 Dec, VISION_GAP_24DEC N-3): REAL AI in the contract analyzer.

The free, deterministic rule scan (core.logic.contract_analyzer) stays free
and runs first. The AI read is the paid layer on top:

* INPUT: pasted text, or the TEXT LAYER of a PDF (pypdf; no OCR). A scanned
  PDF / photo has no text layer -> an honest "photo reading is not available yet"
  state, nothing charged.
* PRICE (owner row NEW-3 + the 40 % worst-case rule): 5 credits per page,
  at least 10 a document — RAISED to the Profit Guard worst case when that is
  higher (the dearest model the live router may use for the medium tier,
  input counted high, every output token + thinking headroom used, >= 40 %
  profit on the cheapest credit; same method as the meeting minutes). A
  "page" of pasted text = 3,000 characters; a PDF page = a real page. At most
  20 pages (60,000 characters, the rule engine's own cap).
* PRICE BEFORE USE: `dry_run` returns the exact price + the balance. The run
  sends `expected_credits` (the price the app showed): a higher price now ->
  409 price_changed, nothing charged; a short balance -> 402 credits BEFORE
  any AI call (meetings / CV / call-notes pattern).
* BILLING: right before the call the credits are reserved ATOMICALLY through
  the normal billing path (billing.charge — plan pool, packs, free/rewarded
  buckets, the family pool), then the model is called with user=None and
  feature "contract.ai" (listed in ai_levels_service.FREE_EXEMPT: billed
  here, never twice). Unless a COMPLETE answer comes back — no provider,
  busy, an empty reply, a cut reply — the reservation goes back to the SAME
  lots, so only a complete answer is ever paid. A reply cut at the output
  limit is shown up to its last full sentence and offers "Continue" from the
  cut point (priced again before use; the cut part is never charged).
* ANSWER (owner AI answer-quality rule, CLAUDE.md): a short summary first,
  then every risky clause under its own heading — what it says in plain
  words, why it matters, what to ask or change before signing — Bangladesh
  context in general terms, then a clear next step. Bangla when the user
  writes Bangla (or the app is in Bangla), English otherwise.
* NEVER LEGAL ADVICE: the reply always starts with the "this is not legal
  advice" line (server-side, so no client can drop it).
* PRIVACY: the contract text is not stored and never logged (no text in
  any log line, ledger note, usage or audit row; the AI call runs inside
  ai.private_logs() so a provider error cannot quote it either); phones /
  NID / account numbers / e-mails are masked before any provider sees them
  (ai.generate pii=True).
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
    "bn": "ছবি বা স্ক্যান করা PDF থেকে লেখা পড়া (OCR) এখনো চালু হয়নি — লেখাটি পেস্ট করুন বা লেখা-সহ PDF দিন।",
    "en": "Reading text from a photo or a scanned PDF (OCR) is not available yet — paste the text or use a PDF that has a text layer.",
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
    "cut": ("উত্তরটি দৈর্ঘ্যের সীমায় থেমেছে — যতটুকু পুরো এসেছে দেখানো হলো, এর জন্য কোনো ক্রেডিট কাটা হয়নি। বাকিটা পেতে \"চালিয়ে যান\" চাপুন — দাম %(need)d ক্রেডিট, পুরো উত্তর এলে তবেই কাটা হবে।",
            "The answer stopped at its length limit — the complete part is shown and no credits were used for it. Tap \"Continue\" for the rest — it costs %(need)d credits, taken only when the full answer arrives."),
    "price_changed": ("দাম বদলেছে — এখন %(need)d ক্রেডিট লাগবে। নতুন দাম দেখে আবার চাপুন। কোনো ক্রেডিট কাটা হয়নি।",
                      "The price has changed — it now needs %(need)d credits. Check the new price and tap again. No credits were used."),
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
_BN_DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")


class ContractAIError(Exception):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


def message(code, lang, **kw):
    bn, en = _STATES.get(code, _STATES["busy"])
    text = en if lang == "en" else bn
    try:
        out = text % kw if kw else text.replace("%%", "%")
    except (KeyError, TypeError, ValueError):
        return text
    # Bangla messages carry Bangla digits (১৫ ক্রেডিট, not 15)
    return out if lang == "en" else out.translate(_BN_DIGITS)


# ------------------------------------------------------------ price
def text_pages(text):
    """Pages of pasted text: 3,000 characters each (whitespace collapsed)."""
    n = len(" ".join(str(text or "").split()))
    return max(1, int(math.ceil(n / float(CHARS_PER_PAGE))))


def credits_for(pages):
    """The owner's per-page rule: 5 credits a page, at least 10."""
    return max(MIN_CREDITS, CREDITS_PER_PAGE * max(1, int(pages or 1)))


PROMPT_SLACK_TOKENS = 600     # injection guard, PII tokens, <data> wrapping


def worst_cost_usd(text, pages, lang, rules=None, cont=""):
    """USD of the DEAREST call this request can make: every main-class
    provider's medium-tier model on the live router (unknown model = the
    dearest price row), input counted high (Bangla 1.25 tokens a character),
    every output token + the thinking headroom of the configured effort."""
    from . import ai as AI
    from . import ai_config as AC
    from . import ai_prompt as P
    from . import ai_router as AR
    from .logic import ai_levels as AL
    from .logic import meeting as M
    conf = AR.cfg()
    prices = conf.get("prices") or {}
    rules = rules if rules is not None else CA.analyze(str(text or "")[:CA.MAX_TEXT])
    prompt = _task(lang, rules, cont) + "\n\n<data>\n" + str(text or "") + "\n</data>"
    in_tok = (M.est_tokens(P.system_prompt(P.PII_TOKEN_NOTE)) + M.est_tokens(prompt)
              + PROMPT_SLACK_TOKENS)
    worst = 0.0
    for prov in AC.ORDER["main"]:
        model = AC.model_for(conf, prov, "medium", "main")
        out_tok = _max_tokens(pages)
        if model in AC.EFFORT_MODELS:
            eff = AC.effort_for(conf, "medium", "main")
            out_tok = min(AI._MAX_TOKENS_CAP,
                          out_tok + AI._THINK_HEADROOM.get(eff, max(AI._THINK_HEADROOM.values())))
        worst = max(worst, M.job_cost_usd(in_tok, out_tok, AL.price_of(model, prices)))
    return worst


def guard_credits(text, pages, lang, rules=None, cont=""):
    """Profit Guard credits for the worst case (>= 40 % profit on the
    cheapest credit, costs at >= 125 taka a dollar)."""
    from . import billing
    from .logic import plan_book as BOOK
    return BOOK.level_credits(worst_cost_usd(text, pages, lang, rules, cont),
                              billing.cfg().get("usd_bdt"))


def quote(pages, text=None, lang="bn", rules=None, cont=""):
    """The price shown BEFORE use. Without `text` only the per-page rule
    (the GET price table); with it the real price = max(per-page rule,
    Profit Guard worst case) for exactly this text / language / continuation."""
    pages = max(1, int(pages or 1))
    rule = credits_for(pages)
    credits = rule
    if text is not None and pages <= MAX_PAGES:
        try:
            credits = max(rule, guard_credits(text, pages, lang, rules, cont))
        except Exception as e:  # noqa: BLE001 — no safe price = no paid run (never a guess)
            log.error("contract_ai: price check failed (%s)", type(e).__name__)
            credits = None
    return {"pages": pages, "credits": credits, "rule_credits": rule,
            "per_page": CREDITS_PER_PAGE, "min_credits": MIN_CREDITS,
            "max_pages": MAX_PAGES, "too_many_pages": pages > MAX_PAGES}


def balance_of(user):
    """Spendable credits now (a paid plan's monthly pool lands first)."""
    from . import billing
    try:
        billing.ensure_monthly_pool(user)
        user.refresh_from_db(fields=["ai_credits"])
    except Exception:  # noqa: BLE001 — the price line never breaks the page
        log.error("contract_ai: balance read failed")
    return int(getattr(user, "ai_credits", 0) or 0)


def can_pay(user, need):
    """Can `need` credits be taken now (own balance, else the family pool)?
    Read-only: nothing is charged here."""
    if balance_of(user) >= need:
        return True
    try:
        from . import probashi_plan as PB
        return bool(PB.pool_can(user, need))
    except Exception:  # noqa: BLE001
        return False


def reply_lang(text, asked="", app_lang="bn"):
    """Explicit ask (bn/en) wins; Bangla script in the contract -> bn; else the
    app's language."""
    if asked in ("bn", "en"):
        return asked
    if _BN.search(str(text or "")):
        return "bn"
    return "en" if app_lang == "en" else "bn"


# ------------------------------------------------------------ PDF
def _quiet_pypdf():
    """pypdf's own warnings can quote pieces of the file: never logged (a
    broken file is the user's honest pdf_bad state, not a log line). Its
    module loggers (pypdf._reader, ...) inherit this level. Only this module
    uses pypdf."""
    logging.getLogger("pypdf").setLevel(logging.CRITICAL + 1)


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
    _quiet_pypdf()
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
    except Exception as e:  # noqa: BLE001 — a broken file is the user's honest state
        # the error TYPE only: a parser message / traceback can quote the file
        log.info("contract_ai: unreadable pdf (%s)", type(e).__name__)
        raise ContractAIError("pdf_bad")
    text = "\n".join(x.strip() for x in parts if x.strip())[:CA.MAX_TEXT]
    if len(text.strip()) < 40:
        raise ContractAIError("pdf_no_text")   # a scan: no OCR yet
    return text, max(1, pages)


# ------------------------------------------------------------ prompt
# The headings the answer uses, in the reply language (the owner's answer
# rule: summary first, numbered clauses, what / why / what to ask, BD
# context, next step).
_LABELS = {
    "bn": {"summary": "সংক্ষেপে", "risks": "ঝুঁকির ধারা", "says": "এতে যা বলা আছে",
           "why": "কেন ঝুঁকি", "ask": "কী জিজ্ঞেস করবেন বা বদলাতে বলবেন",
           "missing": "যা চুক্তিতে নেই", "bd": "বাংলাদেশের প্রেক্ষাপট", "next": "পরের ধাপ"},
    "en": {"summary": "Summary", "risks": "Risky clauses", "says": "What it says",
           "why": "Why it is risky", "ask": "What to ask or change",
           "missing": "What is missing", "bd": "Bangladesh context", "next": "Next step"},
}


def _task(lang, rules, cont=""):
    kinds = ", ".join(rules.get("clause_kinds") or []) or "none"
    target = ("Bangla (standard Bangla in Bengali script, Bangla digits)" if lang == "bn"
              else "English")
    L = _LABELS["bn" if lang == "bn" else "en"]
    t = (
        "You review a contract / agreement for a person in Bangladesh who is about to sign "
        "it — for example a house or shop rent agreement, a job or appointment letter, a loan "
        "or microcredit paper, a sale or service contract, or an app's terms. Write in %(t)s "
        "for an ordinary reader: short sentences, no legal jargon (explain any legal word you "
        "must use).\n"
        "Structure — short headings, numbered points:\n"
        "1. '%(summary)s' FIRST, 2-4 sentences: what this paper is, the parties (as written), "
        "the overall risk level (low / medium / high) and the main reason.\n"
        "2. '%(risks)s': EVERY risky, unclear or one-sided clause, numbered 1, 2, 3 …, each "
        "with a short heading and three lines: '%(says)s' (plain words; quote at most one "
        "short phrase), '%(why)s' (for THIS person, with a concrete example in taka when the "
        "text gives amounts) and '%(ask)s' (exactly what to ask or change before signing — a "
        "sample sentence the person can say or write).\n"
        "3. '%(missing)s': important protections that are really missing (for example a "
        "notice period, a refund of the advance, who pays repairs, total loan cost, final "
        "pay on leaving, how a dispute is settled) — skip this part if nothing is missing.\n"
        "4. '%(bd)s', in general terms only where it helps: under the Contract Act 1872 a "
        "contract needs free consent and a lawful purpose, and a one-sided penalty may not be "
        "fully enforceable; rent (advance, monthly receipts, notice before leaving); jobs "
        "(appointment letter, notice period, final pay, the labour law in general terms); "
        "loans (the total amount to repay, interest and fees, collateral, what happens on a "
        "late payment); stamp duty and registration in general; paying by bKash / Nagad / "
        "bank with a receipt; keeping a signed copy. Never cite section numbers you are not "
        "sure of; never invent laws, amounts, dates or names that are not in the text.\n"
        "5. '%(next)s': one clear action for today, and say to talk to a lawyer before "
        "signing when the money, the period or the risk is big.\n"
        "Rules: use ONLY what the text says; if a part is unclear, say so. Correct facts, "
        "no filler, no vague hedging, no greeting. Always end on a complete sentence. Do not "
        "write a 'not legal advice' line yourself (the app shows it). A free rule-based scan "
        "already flagged these clause kinds: %(kinds)s — confirm or correct them, and add "
        "anything it missed (summary first, next step last)."
        % dict(L, t=target, kinds=kinds))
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


def analyze(user, text, pages, lang, source="text", cont="", dry_run=False, expected=None):
    """MAIN ENTRY. -> response dict; `ai_state` says what happened: used |
    cut | quote | no_key | credits (HTTP 402) | price_changed (HTTP 409) |
    busy | cap | bad_reply | empty_text | too_short | too_many_pages.
    `expected` = the price (credits) the app showed before use, or None for
    an older app (then the server price is charged as before)."""
    from . import ai, billing
    text = str(text or "")[:CA.MAX_TEXT]
    rules = CA.analyze(text)
    q = quote(pages, text=text, lang=lang, rules=rules, cont=cont)
    need = q["credits"]
    base = {"source": source, "pages": q["pages"], "credits_needed": need,
            "price": q, "rules": rules, "lang": lang, "legal_notice": NOTICE[lang],
            "ocr": False, "ocr_note": OCR_LATER[lang], "charged": 0, "refunded": 0,
            "cut": False, "text": ""}
    for p in rules["problems"]:
        return dict(base, ai_state=p, message=message(p, lang))
    if q["too_many_pages"]:
        return dict(base, ai_state="too_many_pages", message=message("too_many_pages", lang,
                                                                     max=MAX_PAGES))
    if need is None:          # the Profit Guard price could not be worked out
        return dict(base, ai_state="busy", message=message("busy", lang))
    if dry_run:
        bal = balance_of(user)
        enough = can_pay(user, need)
        out = dict(base, ai_state="quote", available=bool(ai.available()),
                   balance=bal, enough=enough)
        if not enough:
            out["message"] = message("credits", lang, need=need)
        return out
    if not ai.available():
        return dict(base, ai_state="no_key", message=message("no_key", lang))
    if expected is not None and need > expected:
        # never more than the price the app showed: show the new one first
        return dict(base, ai_state="price_changed",
                    message=message("price_changed", lang, need=need))
    if not can_pay(user, need):
        # a short balance is told BEFORE any AI call and before any charge
        return dict(base, ai_state="credits", balance=balance_of(user),
                    message=message("credits", lang, need=need))
    if calls_today(user) >= DAILY_CAP:
        return dict(base, ai_state="cap", message=message("cap", lang, cap=DAILY_CAP))
    res = billing.charge(user, CHARGE_ACTION, qty=1, note=FEATURE, exact=need)
    if not res.get("ok"):
        st = "busy" if res.get("reason") == "guard_over" else "credits"
        return dict(base, ai_state=st, message=message(st, lang, need=need))
    charged = int(res.get("charged") or 0)
    meta = {}
    try:
        with ai.private_logs():
            out, _cost = ai.generate(task=_task(lang, rules, cont), data=text, tier="medium",
                                     feature="contract.ai", max_tokens=_max_tokens(q["pages"]),
                                     user=None, pii=True, out_meta=meta)
    except ai.AIUnavailable as e:
        _refund(user, res, "contract_" + e.reason)
        st = "no_key" if e.reason == "no_key" else "busy"
        return dict(base, ai_state=st, refunded=charged, message=message(st, lang))
    except Exception as e:  # noqa: BLE001 — never a 500, never a charge for nothing
        # the error TYPE only: a message / traceback could quote the contract
        log.warning("contract_ai: call failed (%s)", type(e).__name__)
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
        shown = ((cont + "\n\n") if cont else "") + whole
        nxt = quote(pages, text=text, lang=lang, rules=rules, cont=shown)["credits"] or need
        return dict(base, ai_state="cut", cut=True, refunded=charged, charged=0,
                    text=("" if cont else NOTICE[lang] + "\n\n") + whole,
                    continue_after=shown, continue_credits=nxt,
                    message=message("cut", lang, need=nxt))
    return dict(base, ai_state="used", charged=charged,
                text=("" if cont else NOTICE[lang] + "\n\n") + body)
