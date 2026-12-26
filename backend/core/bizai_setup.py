"""sales-setup — REMAINING_WORK new-2 (owner checklist 29, order 17 Nov;
mockup 81, waiting for the owner's yes). The "5-minute shop setup" interview
for the AI sales agent: five short questions fill the shop's OwnerPolicy so
the agent answers from the owner's own words instead of guessing.

  delivery  -> delivery_inside / delivery_outside / free_delivery_over (taka)
  address   -> shop_address
  hours     -> hours (the owner's own line, e.g. "সকাল ১০টা – রাত ৯টা, শুক্রবার বন্ধ")
  payment   -> payment_note
  returns   -> returns

Rules:
  * Rule-based parsing on the server — no AI call, so the interview is free
    and never invents a value.
  * preview() shows what WOULD be saved; nothing is saved until save().
  * "later" / "পরে" skips a question (kept in setup_skipped, asked again at
    the end). A skipped delivery charge stays NOT SET, so buyers hear "the
    shop will confirm" — never ৳0 (bizagent-guard).
  * Owner only; behind the switch sales_setup_interview (off until mockup 81
    yes). Money in TAKA here (OwnerPolicy stores taka decimals).
"""
import re
from decimal import Decimal

from django.db import transaction

from .i18n import pick

ORDER = ("delivery", "address", "hours", "payment", "returns")
MAX_DELIVERY = 2000          # taka; above this is almost surely a typo
MAX_FREE_OVER = 1000000
MAX_TEXT = 300

QUESTIONS = {
    "delivery": ("ঢাকার ভেতরে আর বাইরে ডেলিভারি চার্জ কত? (যেমন: ভেতরে ৬০, বাইরে ১২০; চাইলে \"৩০০০-এর বেশি ফ্রি\") জানা না থাকলে লিখুন \"পরে\" — তখন ক্রেতাকে বলা হবে \"দোকান নিশ্চিত করে জানাবে\", কখনো ৳০ নয়।",
                 "What is your delivery charge inside and outside Dhaka? (e.g. inside 60, outside 120; optionally \"free over 3000\") Not sure? Write \"later\" — buyers then hear \"the shop will confirm\", never ৳0."),
    "address": ("দোকানের ঠিকানা কী? (যেমন: বাড়ি ১২, রোড ৩, মিরপুর ১০) শুধু অনলাইনে বিক্রি করলে লিখুন \"শুধু অনলাইন\"।",
                "What is your shop's address? (e.g. House 12, Road 3, Mirpur 10) Online only? Write \"online only\"."),
    "hours": ("কখন খোলা থাকে? (যেমন: সকাল ১০টা – রাত ৯টা, শুক্রবার বন্ধ)",
              "When are you open? (e.g. 10 am – 9 pm, closed on Friday)"),
    "payment": ("কীভাবে টাকা নেন? (যেমন: ক্যাশ অন ডেলিভারি, বিকাশ, নগদ)",
                "How do buyers pay? (e.g. cash on delivery, bKash, Nagad)"),
    "returns": ("ফেরত বা বদলের নিয়ম কী? (যেমন: ৩ দিনের মধ্যে ট্যাগসহ বদল)",
                "What is your return or exchange rule? (e.g. exchange within 3 days with the tag)"),
}

MSG = {
    "unknown_key": ("এই প্রশ্নটি নেই।", "There is no such question."),
    "empty": ("উত্তর লিখুন, বা \"পরে\" লিখে এড়িয়ে যান।", "Write an answer, or write \"later\" to skip."),
    "no_amount": ("টাকার অঙ্ক পাইনি — যেমন লিখুন: ভেতরে ৬০, বাইরে ১২০।",
                  "No amount found — write e.g.: inside 60, outside 120."),
    "bad_amount": ("ডেলিভারি চার্জ ১ থেকে ২,০০০ টাকার মধ্যে দিন।",
                   "Give a delivery charge between 1 and 2,000 taka."),
    "too_short": ("আরেকটু লিখুন।", "Write a little more."),
    "too_long": ("৩০০ অক্ষরের মধ্যে লিখুন।", "Keep it within 300 characters."),
}

_LATER = re.compile(r"^\s*(later|skip|not sure|পরে|পরে দেব|পরে দিব|জানি না|জানিনা|এখন না)\s*[.!।]?\s*$",
                    re.IGNORECASE)
_ONLINE = re.compile(r"(online\s*only|only\s*online|শুধু\s*অনলাইন|অনলাইনে\s*শুধু|দোকান\s*নেই)", re.IGNORECASE)
_NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")
_INSIDE = re.compile(r"(inside|in\s+dhaka|ভেতরে|ভিতরে|ঢাকায়|ঢাকার\s*মধ্যে|সিটির\s*ভেতরে)", re.IGNORECASE)
_OUTSIDE = re.compile(r"(outside|out\s+of\s+dhaka|বাইরে|ঢাকার\s*বাইরে|সারাদেশে|সারা\s*দেশে)", re.IGNORECASE)
_FREE = re.compile(r"(free|ফ্রি|ফ্রী|বিনামূল্যে)", re.IGNORECASE)
_OVER = re.compile(r"(over|above|more than|বেশি|উপরে|ওপরে)", re.IGNORECASE)
_CLAUSE = re.compile(r"[,;।\n]+|\s(?:and|আর|এবং)\s", re.IGNORECASE)


FLAG = "sales_setup_interview"


def switch_on_for(user_id):
    """Is the switch on for this shop owner? Reads ONLY the process-cached
    switch rows (no user fetch): on for everyone / inside the rollout, or the
    owner is on the switch's allow-list or the global preview testers."""
    if not user_id:
        return False
    try:
        from . import feature_flags as FF
        r = FF.rows().get(FLAG)
        if not r:
            return False
        if r["enabled_all"] and FF.in_rollout(FLAG, user_id, r["rollout_pct"]):
            return True
        return user_id in (r.get("allow_user_ids") or ()) or user_id in FF.preview_testers()
    except Exception:  # noqa: BLE001
        return False


def message(reason, lang="bn"):
    bn, en = MSG.get(reason, MSG["unknown_key"])
    return pick(lang, bn, en)


def _ascii_digits(s):
    return str(s or "").translate(str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789"))


def _amount(tok):
    try:
        return Decimal(tok.replace(",", ""))
    except Exception:  # noqa: BLE001
        return None


def is_later(text):
    return bool(_LATER.match(str(text or "")))


def parse_delivery(text):
    """'ভেতরে ৬০, বাইরে ১২০, ৩০০০-এর বেশি হলে ফ্রি' -> ({inside: 60, outside: 120,
    free_over: 3000}, None). Labels win; two bare numbers = inside, outside;
    one bare number = both sides. A number after 'free' is the free-over limit."""
    t = _ascii_digits(text)
    found = {"inside": None, "outside": None, "free_over": None}
    bare = []
    for clause in _CLAUSE.split(t):
        nums = [(m.start(), _amount(m.group(0))) for m in _NUM.finditer(clause)]
        nums = [(i, v) for i, v in nums if v is not None]
        if not nums:
            continue
        if _FREE.search(clause) and _OVER.search(clause):
            found["free_over"] = nums[-1][1]
            continue
        for pos, v in nums:
            before = clause[:pos]
            li = [x.end() for x in _INSIDE.finditer(before)]
            lo = [x.end() for x in _OUTSIDE.finditer(before)]
            if not (li or lo):
                # a label right after the number ("60 inside") counts too
                after = clause[pos:]
                li = [1] if _INSIDE.search(after) and not _OUTSIDE.search(after) else []
                lo = [1] if _OUTSIDE.search(after) and not _INSIDE.search(after) else []
            if li or lo:
                key = "inside" if (max(li) if li else -1) > (max(lo) if lo else -1) else "outside"
                if found[key] is None:
                    found[key] = v
            else:
                bare.append(v)
    if found["inside"] is None and found["outside"] is None:
        if len(bare) >= 2:
            found["inside"], found["outside"] = bare[0], bare[1]
        elif len(bare) == 1:
            found["inside"] = found["outside"] = bare[0]
    elif bare:
        if found["inside"] is None:
            found["inside"] = bare[0]
        elif found["outside"] is None:
            found["outside"] = bare[0]
    if found["inside"] is None and found["outside"] is None:
        return None, "no_amount"
    for k in ("inside", "outside"):
        v = found[k]
        if v is not None and not (1 <= v <= MAX_DELIVERY):
            return None, "bad_amount"
    if found["free_over"] is not None and not (1 <= found["free_over"] <= MAX_FREE_OVER):
        found["free_over"] = None
    return found, None


def _clean_text(text, min_len=6):
    t = " ".join(str(text or "").split())
    if not t:
        return None, "empty"
    if len(t) < min_len:
        return None, "too_short"
    if len(t) > MAX_TEXT:
        return None, "too_long"
    return t, None


def parse(key, text):
    """-> ({"skip": True} | value dict, None) or (None, reason)."""
    if key not in ORDER:
        return None, "unknown_key"
    if not str(text or "").strip():
        return None, "empty"
    if is_later(text):
        return {"skip": True}, None
    if key == "delivery":
        return parse_delivery(text)
    if key == "address":
        if _ONLINE.search(str(text)):
            return {"address": "online_only"}, None
        t, err = _clean_text(text)
        if err:
            return None, err
        return {"address": t[:200]}, None
    t, err = _clean_text(text, min_len={"payment": 3, "hours": 4}.get(key, 6))
    if err:
        return None, err
    return {key: t}, None


def _taka_txt(v, lang):
    s = "{:,}".format(int(v)) if v == int(v) else str(v)
    return "৳" + (_ascii_digits(s).translate(str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯"))
                  if lang != "en" else s)


def preview_text(key, value, lang):
    """One line the owner reads before tapping Save."""
    if value.get("skip"):
        if key == "delivery":
            return pick(lang, "এড়িয়ে যাওয়া — ক্রেতাকে বলা হবে \"দোকান নিশ্চিত করে জানাবে\"।",
                        "Skipped — buyers will hear \"the shop will confirm\".")
        return pick(lang, "এড়িয়ে যাওয়া — পরে আবার জিজ্ঞেস করা হবে।", "Skipped — asked again later.")
    if key == "delivery":
        parts = []
        unset = pick(lang, "দোকান জানাবে", "shop will confirm")
        parts.append(pick(lang, "ঢাকার ভেতরে ", "Inside Dhaka ")
                     + (_taka_txt(value["inside"], lang) if value.get("inside") else unset))
        parts.append(pick(lang, "ঢাকার বাইরে ", "Outside Dhaka ")
                     + (_taka_txt(value["outside"], lang) if value.get("outside") else unset))
        if value.get("free_over"):
            parts.append(pick(lang, "%s-এর বেশি কেনায় ফ্রি" % _taka_txt(value["free_over"], "bn"),
                              "free over %s" % _taka_txt(value["free_over"], "en")))
        return " · ".join(parts)
    if key == "address" and value.get("address") == "online_only":
        return pick(lang, "শুধু অনলাইন — দোকানের ঠিকানা দেখানো হবে না।", "Online only — no shop address shown.")
    return str(next(iter(value.values())))


def _policy(business, user):
    from .models import OwnerPolicy
    pol = business.policies.first()
    if pol is None:
        pol = OwnerPolicy(user=user, business=business)
    return pol


def _answered(pol, key):
    if pol is None:
        return False
    if key == "delivery":
        return bool((pol.delivery_inside or 0) > 0 or (pol.delivery_outside or 0) > 0)
    if key == "address":
        return bool((pol.shop_address or "").strip())
    if key == "hours":
        return bool((pol.hours or "").strip())
    if key == "payment":
        return bool((pol.payment_note or "").strip())
    if key == "returns":
        return bool((pol.returns or "").strip())
    return False


def state(business, lang):
    """Where the interview stands: answered keys, skipped keys, the next
    question (unanswered + not skipped first, then the skipped ones)."""
    pol = business.policies.first()
    skipped = [k for k in (getattr(pol, "setup_skipped", None) or []) if k in ORDER]
    answered = [k for k in ORDER if _answered(pol, k)]
    todo = [k for k in ORDER if k not in answered and k not in skipped]
    todo += [k for k in skipped if k not in answered]
    nxt = todo[0] if todo else None
    return {
        "answered": answered,
        "skipped": [k for k in skipped if k not in answered],
        "total": len(ORDER),
        "done": len(answered),
        "next": nxt,
        "question": pick(lang, *QUESTIONS[nxt]) if nxt else None,
        "complete": nxt is None,
    }


def save(business, user, key, text, lang):
    """Parse + save one answer. -> (state, preview_line, None) or (None, None, reason)."""
    value, err = parse(key, text)
    if err:
        return None, None, err
    with transaction.atomic():
        pol = _policy(business, user)
        skipped = [k for k in (pol.setup_skipped or []) if k in ORDER and k != key]
        if value.get("skip"):
            skipped.append(key)
        elif key == "delivery":
            pol.delivery_inside = value["inside"] or 0
            pol.delivery_outside = value["outside"] or 0
            if value.get("free_over"):
                pol.free_delivery_over = value["free_over"]
        elif key == "address":
            pol.shop_address = (pick(lang, "শুধু অনলাইন", "Online only")
                                if value["address"] == "online_only" else value["address"])
        elif key == "hours":
            pol.hours = value["hours"][:160]
        elif key == "payment":
            pol.payment_note = value["payment"]
        elif key == "returns":
            pol.returns = value["returns"]
        pol.setup_skipped = skipped
        pol.save()
    return state(business, lang), preview_text(key, value, lang), None


# ------------------------------------------------------------------ AI guard
# Owner condition (inbox 031, mockup 81): the AI sales agent never quotes a
# delivery charge, shop address or return rule the owner has not SAVED. The
# delivery charge is already guarded (bizagent-guard: unset -> "the shop will
# confirm", never ৳0). Here: a customer asking for the shop's address or its
# return/exchange rule while that field is empty gets the honest "the shop
# will tell you" line and the seller is asked (holding) — before any model
# call; and a model draft that states a return period or an address while
# the field is empty is held for the seller. Only while the switch is on
# (off = today's path byte for byte, no extra query).
_ASK_ADDR = re.compile(
    r"(দোকান\s*কোথায়|দোকানটা\s*কোথায়|দোকানের\s*ঠিকানা|আপনাদের\s*ঠিকানা|শোরুম\s*কোথায়|"
    r"shop\s*(?:address|location|kothay|kotha)|where\s+is\s+(?:your|the)\s+(?:shop|store|showroom)|"
    r"your\s+address|dokan\s*kothay|dokaner\s*thikana|apnader\s*thikana)", re.IGNORECASE)
_ASK_RETURN = re.compile(
    r"(ফেরত\s*(?:দেওয়া|দেয়া|নেবেন|নিবেন|নেন|যাবে)|রিটার্ন\s*(?:পলিসি|নিয়ম|করা\s*যাবে)|বদল(?:ানো)?\s*(?:যাবে|করা\s*যাবে|করে\s*দেবেন)|"
    r"return\s*policy|exchange\s*policy|can\s+i\s+(?:return|exchange)|return\s+(?:it|this)|"
    r"ferot\s*(?:deya|dewa)\s*jabe|return\s*kora\s*jabe|exchange\s*kora\s*jabe)", re.IGNORECASE)
_RETURN_PERIOD = re.compile(r"[0-9০-৯]+\s*(দিন|ঘণ্টা|days?|hours?)", re.IGNORECASE)
_RETURN_WORD = re.compile(r"(ফেরত|রিটার্ন|বদল|return|exchange|refund)", re.IGNORECASE)
_ADDR_WORDS = re.compile(r"(রোড|বাড়ি\s*[0-9০-৯]|সেক্টর|ব্লক|\broad\b|\bhouse\s*[0-9]|\bsector\b|\bblock\b|\blevel\s*[0-9])",
                         re.IGNORECASE)

UNSAVED_LINE = {
    "address": ("দোকানের ঠিকানা এখনো এখানে দেওয়া নেই — দোকানের একজন আপনাকে জানাবেন।",
                "The shop's address isn't set here yet — someone from the shop will tell you."),
    "returns": ("ফেরত/বদলের নিয়ম এখনো এখানে দেওয়া নেই — দোকানের একজন আপনাকে জানাবেন।",
                "The return/exchange rule isn't set here yet — someone from the shop will tell you."),
}


def _saved(business):
    pol = business.policies.first()
    return {"address": bool(pol and (pol.shop_address or "").strip()),
            "returns": bool(pol and (pol.returns or "").strip())}


def unsaved_question(business, text, lang):
    """-> (field, honest line) when the customer asks for a shop address /
    return rule the owner has not saved (switch on only), else None."""
    t = str(text or "")
    asked = "address" if _ASK_ADDR.search(t) else ("returns" if _ASK_RETURN.search(t) else None)
    if asked is None or not switch_on_for(business.user_id):
        return None
    if _saved(business)[asked]:
        return None
    return asked, pick(lang, *UNSAVED_LINE[asked])


def unsaved_claims(business, reply):
    """Problems for a model draft that states an address or a return period
    the owner has not saved (switch on only)."""
    r = str(reply or "")
    hit_ret = bool(_RETURN_WORD.search(r) and _RETURN_PERIOD.search(r))
    hit_addr = bool(_ADDR_WORDS.search(r))
    if not (hit_ret or hit_addr) or not switch_on_for(business.user_id):
        return []
    s = _saved(business)
    out = []
    if hit_ret and not s["returns"]:
        out.append({"type": "unsaved_policy", "value": "returns"})
    if hit_addr and not s["address"]:
        out.append({"type": "unsaved_policy", "value": "address"})
    return out
