"""
business_khata.py — pure-logic layer for Assisto Business v2 Digital Khata +
Cashbox (BUSINESS_V2_PLAN.md §2). NO Django imports; every function takes plain
dicts/ints and returns plain dicts, so it is deterministic and unit-testable in
isolation (the views layer feeds it ORM rows and persists results).

Scope (free tier, bookkeeping only — we NEVER hold money / act as a wallet):
  - Two-sided ledger: customer receivables (বাকি) + supplier payables (দেনা).
    Each entry: {party_id, direction('gave'|'got'), amount, note, at,
    bill_photo_ref?}. Running balance per party; partial payments; per-party
    statement/history; net position across all parties.
  - Tagada (দেনা আদায়) reminder planners: single + bulk + scheduled. Produces
    bilingual {bn,en} MESSAGE TEXT + a share-descriptor
    {channel, to, text}. WhatsApp share always; SMS only when a provider key is
    present (gated by a bool param; mocked here).
  - Optional "entry added" courtesy message to the customer on a new due.
  - Cashbox: opening cash, cash in/out entries, end-of-day reconciliation
    (expected vs counted → variance).
  - Per-customer statement PDF DATA model (structured dict a PDF layer renders;
    NO PDF generated here).

MONEY: all amounts are **integer poisha** (১ টাকা = ১০০ পয়সা). Integers never
drift. Inputs may arrive as int poisha, or as a Decimal/str/float of TAKA — use
`to_poisha()` at the boundary; everything internal is int. Display uses
`taka_str()` / `fmt_amount()`.

I18N: every user-facing string is returned as a {'bn':..., 'en':...} pair; the
Flutter layer picks. We never mix the two languages inside one string.

OFFLINE-FIRST: pure + deterministic. No wall clock — the caller passes `now`
(an ISO-8601 string) wherever a timestamp is needed.
"""
from decimal import Decimal, ROUND_HALF_UP

# ---------------------------------------------------------------------------
# money: integer poisha (no float drift, ever)
# ---------------------------------------------------------------------------

POISHA_PER_TAKA = 100
_TAKA = Decimal("1")
_HUNDRED = Decimal("100")

# Bangla numeral map (reused style from money_parse.py).
_EN2BN = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")
_BN2EN = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")


def normalize_digits(s):
    """Bangla numerals -> ASCII (so taka strings parse regardless of script)."""
    return (s or "").translate(_BN2EN)


import re as _re

# proof-ledger: currency words / sign and the "/-" "/=" endings (no word
# boundary: "Tk500" and "500tk" too). The Bangla word is written as code
# points.
_MONEY_WORDS = _re.compile("(?i)(bdt|taka|tk)\\.?|\u099F\u09BE\u0995\u09BE|\u09F3|/[-=]\\s*$")


def to_poisha(v):
    """Coerce an amount to **integer poisha**.

    Rules:
      - int           -> already poisha (pass through).
      - Decimal/float/str of TAKA -> rounded to the nearest poisha.
      - None/"" / junk -> 0.
    Accepts Bangla numerals and a leading ৳/Tk/,. Never raises on junk.
    """
    if v is None or v == "":
        return 0
    if isinstance(v, bool):  # guard: bool is an int subclass
        return 0
    if isinstance(v, int):
        return v
    if isinstance(v, Decimal):
        return int((v * _HUNDRED).quantize(_TAKA, rounding=ROUND_HALF_UP))
    if isinstance(v, float):
        return int((Decimal(str(v)) * _HUNDRED).quantize(_TAKA, rounding=ROUND_HALF_UP))
    # string: strip currency markers / separators, allow Bangla digits
    import re
    t = normalize_digits(str(v))
    # proof-ledger: "Tk. 500" lost its "Tk" but kept the dot -> ".500" = 50
    # poisha (the app's bug fixed in b326, still here on the server), and
    # "500/-" became "500-" -> 0. Currency words and the everyday "/-" "/="
    # endings go first, as in the app's num_input.
    t = _MONEY_WORDS.sub("", t)
    # gap-money: "1e3" used to lose its "e" and become ৳13 — an exponent is
    # never how a shop writes money; refuse it instead of guessing.
    if re.search(r"\d\s*[eE]\s*[+\-]?\d", t):
        return 0
    t = re.sub(r"[^\d.\-]", "", t)
    if t in ("", ".", "-", "-."):
        return 0
    try:
        return int((Decimal(t) * _HUNDRED).quantize(_TAKA, rounding=ROUND_HALF_UP))
    except Exception:
        return 0


def taka_str(poisha, lang="en"):
    """Format integer poisha as a taka string. '12550' -> '125.50' (en) /
    '১২৫.৫০' (bn). Always two decimals; no currency symbol (callers add ৳)."""
    p = int(poisha)
    sign = "-" if p < 0 else ""
    p = abs(p)
    taka, rem = divmod(p, POISHA_PER_TAKA)
    s = f"{sign}{taka}.{rem:02d}"
    return s.translate(_EN2BN) if lang == "bn" else s


def fmt_amount(poisha):
    """A {bn,en} pair with the ৳ symbol, e.g. {'bn':'৳১২৫.৫০','en':'৳125.50'}."""
    return {"bn": "৳" + taka_str(poisha, "bn"), "en": "৳" + taka_str(poisha, "en")}


def bn_en(bn, en):
    """Build a {bn,en} pair. Kept tiny + explicit so strings are never mixed."""
    return {"bn": bn, "en": en}


# ---------------------------------------------------------------------------
# two-sided ledger — customer receivables (বাকি) + supplier payables (দেনা)
# ---------------------------------------------------------------------------
#
# ONE entry shape, used for both books:
#   {party_id, direction, amount, note, at, bill_photo_ref?}
# `direction` is from the OWNER's point of view and is book-dependent:
#
#   CUSTOMER book (receivables / বাকি):
#     'gave' = owner gave goods on credit  -> customer owes MORE (+balance)
#     'got'  = owner got a payment back     -> customer owes LESS (-balance)
#     balance > 0 means the customer owes the owner.
#
#   SUPPLIER book (payables / দেনা):
#     'got'  = owner got goods on credit     -> owner owes MORE (+balance)
#     'gave' = owner gave a payment          -> owner owes LESS (-balance)
#     balance > 0 means the owner owes the supplier.
#
# This mirrors the physical khata: each page is one party, two columns.

CUSTOMER = "customer"
SUPPLIER = "supplier"


def _signed(entry, book):
    """Signed poisha delta an entry applies to a party's running balance."""
    amt = to_poisha(entry.get("amount"))
    direction = entry.get("direction")
    if book == CUSTOMER:
        # owner gave credit (+), owner got payment (-)
        return amt if direction == "gave" else -amt
    # SUPPLIER: owner got goods (+ owes more), owner gave payment (- owes less)
    return amt if direction == "got" else -amt


def running_balance(entries, book):
    """Current signed balance (int poisha) for ONE party in ONE book.

    entries: list of ledger entries for a single party (any order; sorted by
    `at` for determinism). Positive = the OTHER side owes this way (see table
    above). The caller passes only this party's rows."""
    return sum(_signed(e, book) for e in _sorted(entries))


def _sorted(entries):
    """Stable sort by `at` (ISO string) then original index — deterministic."""
    idx = list(enumerate(entries or []))
    idx.sort(key=lambda t: (str(t[1].get("at") or ""), t[0]))
    return [e for _, e in idx]


def party_statement(party, entries, book, lang="en"):
    """Full history for ONE party with a running balance after every entry.

    party: {'id', 'name', 'phone'?, 'area'?}
    Returns a structured dict the UI (or the PDF data model) can render.
    """
    rows = []
    bal = 0
    for e in _sorted(entries):
        delta = _signed(e, book)
        bal += delta
        rows.append({
            "at": e.get("at"),
            "direction": e.get("direction"),
            "amount": to_poisha(e.get("amount")),
            "amount_fmt": fmt_amount(to_poisha(e.get("amount"))),
            "note": e.get("note") or "",
            "bill_photo_ref": e.get("bill_photo_ref"),
            "delta": delta,
            "balance": bal,
            "balance_fmt": fmt_amount(bal),
            # ledger100: pass-through ids so the app can edit / dedupe a row
            "entry_id": e.get("id"),
            "version": e.get("version"),
            "client_id": e.get("client_id") or "",
            "editable": e.get("editable", True),
            "method": e.get("method") or "",          # ledger2
        })
    return {
        "book": book,
        "party_id": party.get("id"),
        "party_name": party.get("name") or "",
        "party_phone": party.get("phone") or "",
        "entries": rows,
        "balance": bal,
        "balance_fmt": fmt_amount(bal),
        "status": balance_status(bal, book, lang),
        "owes_label": _owes_label(bal, book),
    }


def _owes_label(balance, book):
    """A {bn,en} direction label for who owes whom."""
    if balance == 0:
        return bn_en("পরিশোধিত", "Settled")
    if book == CUSTOMER:
        return (bn_en("গ্রাহক আপনাকে দেবে", "Customer owes you") if balance > 0
                else bn_en("আপনি গ্রাহককে দেবেন", "You owe the customer"))
    # supplier
    return (bn_en("আপনি সাপ্লায়ারকে দেবেন", "You owe the supplier") if balance > 0
            else bn_en("সাপ্লায়ার আপনাকে দেবে", "Supplier owes you"))


def balance_status(balance, book, lang="en"):
    """A short {bn,en} status line for a party balance."""
    if balance == 0:
        return bn_en("কোনো বাকি নেই", "No dues")
    amt = fmt_amount(abs(balance))
    if book == CUSTOMER and balance > 0:
        return bn_en(f"বাকি {amt['bn']}", f"Due {amt['en']}")
    if book == SUPPLIER and balance > 0:
        return bn_en(f"দেনা {amt['bn']}", f"Payable {amt['en']}")
    # negative (advance / credit note)
    return bn_en(f"অগ্রিম {amt['bn']}", f"Advance {amt['en']}")


def new_entry(party_id, direction, amount, note="", at=None, bill_photo_ref=None):
    """Build a validated ledger entry dict (pure; caller persists).

    direction must be 'gave' or 'got'; amount coerced to int poisha (>0).
    Raises ValueError on a bad direction or non-positive amount."""
    if direction not in ("gave", "got"):
        raise ValueError("direction must be 'gave' or 'got'")
    amt = to_poisha(amount)
    if amt <= 0:
        raise ValueError("amount must be positive")
    entry = {"party_id": party_id, "direction": direction, "amount": amt,
             "note": note or "", "at": at}
    if bill_photo_ref:
        entry["bill_photo_ref"] = bill_photo_ref
    return entry


def apply_payment(party_id, amount, book, note="", at=None, bill_photo_ref=None):
    """A partial/full payment entry. In the CUSTOMER book a payment is 'got'
    (customer pays owner -> due drops); in the SUPPLIER book it is 'gave' (owner
    pays supplier -> payable drops). Returns a new_entry()."""
    direction = "got" if book == CUSTOMER else "gave"
    return new_entry(party_id, direction, amount, note=note, at=at,
                     bill_photo_ref=bill_photo_ref)


def net_position(customer_balances, supplier_balances):
    """Net position across ALL parties in both books (int poisha).

    customer_balances / supplier_balances: lists of signed per-party balances
    (as returned by running_balance). Returns receivable (what customers owe
    the owner), payable (what the owner owes suppliers), and net."""
    receivable = sum(b for b in customer_balances if b > 0)
    # customers in advance (negative) are a liability to the owner
    customer_advances = sum(-b for b in customer_balances if b < 0)
    payable = sum(b for b in supplier_balances if b > 0)
    supplier_advances = sum(-b for b in supplier_balances if b < 0)
    net = (receivable + supplier_advances) - (payable + customer_advances)
    return {
        "receivable": receivable,
        "receivable_fmt": fmt_amount(receivable),
        "payable": payable,
        "payable_fmt": fmt_amount(payable),
        "customer_advances": customer_advances,
        "supplier_advances": supplier_advances,
        "net": net,
        "net_fmt": fmt_amount(net),
        "label": (bn_en("আপনি এগিয়ে আছেন", "You are ahead") if net >= 0
                  else bn_en("আপনি পিছিয়ে আছেন", "You are behind")),
    }


# ---------------------------------------------------------------------------
# Tagada (তাগাদা) reminder planners — single / bulk / scheduled
# ---------------------------------------------------------------------------
#
# Produces the MESSAGE TEXT as a {bn,en} pair + a share-descriptor
#   {channel, to, text}.
# WhatsApp share is always available (it just opens the share sheet with text).
# SMS is only offered when the caller says a provider key exists (sms_enabled).
# We NEVER embed a payment link we control — only (optionally) the owner's own
# bKash/Nagad number passed in `pay_hint` (plan §6: never hold money).

TAGADA_PRESETS = {
    # tone-slug: (bn_template, en_template). {amount}/{shop}/{name}/{pay} slots.
    "polite": (
        "আসসালামু আলাইকুম {name}। {shop}-এ আপনার বাকি {amount}। "
        "সুবিধামতো পরিশোধ করলে কৃতজ্ঞ থাকব।{pay}",
        "Hello {name}. Your due at {shop} is {amount}. "
        "Kindly clear it at your convenience, thank you.{pay}"),
    "reminder": (
        "প্রিয় {name}, {shop}-এ আপনার {amount} বাকি রয়েছে। "
        "অনুগ্রহ করে পরিশোধ করুন।{pay}",
        "Dear {name}, you have a due of {amount} at {shop}. "
        "Please clear it.{pay}"),
    "firm": (
        "{name}, {shop}-এ আপনার বকেয়া {amount} দীর্ঘদিন ধরে অপরিশোধিত। "
        "দ্রুত পরিশোধের অনুরোধ করছি।{pay}",
        "{name}, your due of {amount} at {shop} has been pending for a while. "
        "Please settle it soon.{pay}"),
    "thanks": (
        "{name}, {shop}-এ আপনার বাকি {amount} পরিশোধের জন্য ধন্যবাদ।",
        "{name}, thank you for clearing your {amount} due at {shop}."),
}


_METHOD_BN = {"bkash": "বিকাশ", "nagad": "নগদ", "rocket": "রকেট", "upay": "উপায়"}


def _pay_hint_text(pay_hint, lang):
    """Optional 'pay to <owner bKash/Nagad>' suffix. pay_hint:
    {'method':'bKash'|'Nagad','number':'017...'} — the OWNER's own merchant
    number (we never create a wallet)."""
    if not pay_hint or not pay_hint.get("number"):
        return ""
    method = pay_hint.get("method") or ("bKash")
    num = pay_hint.get("number")
    if lang == "bn":
        # bangla-08: the wallet's Bangla name in a Bangla message (same length,
        # so the SMS part count does not change)
        return f" পরিশোধ: {_METHOD_BN.get(str(method).strip().lower(), method)} {normalize_digits_out(num)}।"
    return f" Pay to {method}: {num}."


def normalize_digits_out(s):
    """ASCII digits -> Bangla (for bn message bodies)."""
    return (s or "").translate(_EN2BN)


def tagada_message(party, balance, shop_name="", preset="polite",
                   pay_hint=None, lang=None):
    """Build the bilingual tagada MESSAGE TEXT for one party.

    party: {'name', ...}; balance: signed int poisha for the CUSTOMER book
    (only a positive due is chased). Returns a {bn,en} pair. If `lang` is given,
    returns that single language's string instead (convenience for the share
    descriptor); otherwise returns the pair."""
    bn_t, en_t = TAGADA_PRESETS.get(preset, TAGADA_PRESETS["polite"])
    name = party.get("name") or ""
    shop = shop_name or ""
    due = fmt_amount(abs(balance))
    bn = bn_t.format(name=name, shop=shop, amount=due["bn"],
                     pay=_pay_hint_text(pay_hint, "bn"))
    en = en_t.format(name=name, shop=shop, amount=due["en"],
                     pay=_pay_hint_text(pay_hint, "en"))
    pair = bn_en(bn, en)
    if lang in ("bn", "en"):
        return pair[lang]
    return pair


def share_descriptor(channel, to, text, sms_enabled=False):
    """Build a {channel,to,text,available,reason?} share descriptor.

    channel: 'whatsapp_share' (always available) or 'sms' (only when
    sms_enabled, i.e. a provider key is configured — mocked via the bool).
    `text` is a single-language string the caller already picked."""
    if channel == "whatsapp_share":
        return {"channel": "whatsapp_share", "to": to, "text": text,
                "available": True}
    if channel == "sms":
        if sms_enabled:
            return {"channel": "sms", "to": to, "text": text, "available": True}
        return {"channel": "sms", "to": to, "text": text, "available": False,
                "reason": bn_en("Assisto SMS এখনো চালু হয়নি।",
                                "SMS provider key not configured")}
    raise ValueError("channel must be 'whatsapp_share' or 'sms'")


def plan_tagada_single(party, balance, shop_name="", preset="polite",
                       pay_hint=None, channel="whatsapp_share",
                       sms_enabled=False, lang="bn"):
    """Plan one tagada reminder. Returns the bilingual message pair + a
    share-descriptor built with the picked `lang`. Returns None (skipped) when
    there is no positive due to chase."""
    if balance <= 0:
        return None
    pair = tagada_message(party, balance, shop_name=shop_name, preset=preset,
                          pay_hint=pay_hint)
    text = pair[lang] if lang in ("bn", "en") else pair["bn"]
    share = share_descriptor(channel, party.get("phone") or "", text,
                             sms_enabled=sms_enabled)
    return {"party_id": party.get("id"), "party_name": party.get("name") or "",
            "balance": balance, "balance_fmt": fmt_amount(balance),
            "message": pair, "share": share}


def plan_tagada_bulk(parties_with_balances, shop_name="", preset="polite",
                     pay_hint=None, channel="whatsapp_share", sms_enabled=False,
                     lang="bn", min_due=0):
    """Plan tagada for many parties at once.

    parties_with_balances: list of {'party': {...}, 'balance': int_poisha}.
    Only parties whose due > max(0, min_due) are included. Returns a list of
    per-party plans (same shape as plan_tagada_single)."""
    threshold = max(0, to_poisha(min_due))
    plans = []
    for row in parties_with_balances:
        bal = int(row.get("balance") or 0)
        if bal <= threshold:
            continue
        plan = plan_tagada_single(
            row.get("party") or {}, bal, shop_name=shop_name, preset=preset,
            pay_hint=pay_hint, channel=channel, sms_enabled=sms_enabled, lang=lang)
        if plan:
            plans.append(plan)
    return {"count": len(plans), "total_due": sum(p["balance"] for p in plans),
            "total_due_fmt": fmt_amount(sum(p["balance"] for p in plans)),
            "plans": plans}


def plan_tagada_scheduled(party, balance, schedule, now, shop_name="",
                          preset="reminder", pay_hint=None,
                          channel="whatsapp_share", sms_enabled=False, lang="bn"):
    """Decide whether a SCHEDULED tagada is due to fire at `now`.

    schedule: {'next_at': ISO-8601 string} — the next time this reminder should
    fire (the caller computes cadence; this layer just compares to `now`, since
    we hold no clock). `now`: ISO-8601 string.
    Returns {'due': bool, 'plan': <plan or None>, 'next_at': ...}."""
    next_at = (schedule or {}).get("next_at")
    due = bool(next_at) and str(now) >= str(next_at) and balance > 0
    plan = None
    if due:
        plan = plan_tagada_single(party, balance, shop_name=shop_name,
                                  preset=preset, pay_hint=pay_hint,
                                  channel=channel, sms_enabled=sms_enabled, lang=lang)
    return {"due": due, "next_at": next_at, "plan": plan}


def entry_added_message(party, entry, shop_name="", lang=None):
    """Optional courtesy message to a CUSTOMER when a new due is added
    ("আপনার খাতায় ৳৫০০ যোগ হলো"). Only meaningful for a 'gave' (credit) entry.
    Returns a {bn,en} pair (or a single string if lang given), or None."""
    if entry.get("direction") != "gave":
        return None
    amt = fmt_amount(to_poisha(entry.get("amount")))
    shop = shop_name or ""
    # bangla-08: no stray leading comma when the party has no name
    who = (party.get('name') or '').strip()
    bn = (f"{who + ', ' if who else ''}{shop}-এ আপনার খাতায় {amt['bn']} "
          f"বাকি যোগ হলো।").strip()
    en = (f"{party.get('name') or ''}, {amt['en']} was added to your due "
          f"at {shop}.").strip()
    pair = bn_en(bn, en)
    return pair[lang] if lang in ("bn", "en") else pair


# ---------------------------------------------------------------------------
# Cashbox — opening cash, cash in/out, end-of-day reconciliation
# ---------------------------------------------------------------------------
#
# A cash entry: {kind:'in'|'out', amount, note, at, ref?}.
# All amounts int poisha. We track the drawer; we never move real money.

CASH_IN = "in"
CASH_OUT = "out"


def cash_entry(kind, amount, note="", at=None, ref=None):
    """Build a validated cashbox entry. kind 'in'|'out'; amount>0 poisha."""
    if kind not in (CASH_IN, CASH_OUT):
        raise ValueError("kind must be 'in' or 'out'")
    amt = to_poisha(amount)
    if amt <= 0:
        raise ValueError("amount must be positive")
    e = {"kind": kind, "amount": amt, "note": note or "", "at": at}
    if ref:
        e["ref"] = ref
    return e


def cashbox_expected(opening_cash, entries):
    """Expected drawer cash (int poisha) = opening + ins - outs."""
    opening = to_poisha(opening_cash)
    total_in = sum(to_poisha(e.get("amount")) for e in entries
                   if e.get("kind") == CASH_IN)
    total_out = sum(to_poisha(e.get("amount")) for e in entries
                    if e.get("kind") == CASH_OUT)
    return opening + total_in - total_out


def cashbox_summary(opening_cash, entries, lang="en"):
    """Full cashbox snapshot: opening, totals, expected close, entry ledger."""
    opening = to_poisha(opening_cash)
    total_in = sum(to_poisha(e.get("amount")) for e in entries
                   if e.get("kind") == CASH_IN)
    total_out = sum(to_poisha(e.get("amount")) for e in entries
                    if e.get("kind") == CASH_OUT)
    expected = opening + total_in - total_out
    ledger = []
    bal = opening
    for e in _sorted_cash(entries):
        amt = to_poisha(e.get("amount"))
        bal += amt if e.get("kind") == CASH_IN else -amt
        ledger.append({
            "at": e.get("at"), "kind": e.get("kind"),
            "amount": amt, "amount_fmt": fmt_amount(amt),
            "note": e.get("note") or "", "ref": e.get("ref"),
            "balance": bal, "balance_fmt": fmt_amount(bal),
        })
    return {
        "opening": opening, "opening_fmt": fmt_amount(opening),
        "total_in": total_in, "total_in_fmt": fmt_amount(total_in),
        "total_out": total_out, "total_out_fmt": fmt_amount(total_out),
        "expected": expected, "expected_fmt": fmt_amount(expected),
        "entry_count": len(entries or []),
        "ledger": ledger,
    }


def _sorted_cash(entries):
    idx = list(enumerate(entries or []))
    idx.sort(key=lambda t: (str(t[1].get("at") or ""), t[0]))
    return [e for _, e in idx]


def reconcile_cashbox(opening_cash, entries, counted_cash, now=None, lang="en"):
    """End-of-day reconciliation: expected vs counted -> variance.

    variance = counted - expected. Positive = surplus (too much cash, maybe an
    unrecorded sale); negative = shortage (missing cash). Returns a structured
    result incl. a bilingual status pair."""
    expected = cashbox_expected(opening_cash, entries)
    counted = to_poisha(counted_cash)
    variance = counted - expected
    if variance == 0:
        status = bn_en("মিলে গেছে", "Balanced")
        state = "balanced"
    elif variance > 0:
        status = bn_en(f"উদ্বৃত্ত {fmt_amount(variance)['bn']}",
                       f"Surplus {fmt_amount(variance)['en']}")
        state = "surplus"
    else:
        status = bn_en(f"ঘাটতি {fmt_amount(-variance)['bn']}",
                       f"Shortage {fmt_amount(-variance)['en']}")
        state = "shortage"
    return {
        "at": now,
        "expected": expected, "expected_fmt": fmt_amount(expected),
        "counted": counted, "counted_fmt": fmt_amount(counted),
        "variance": variance, "variance_fmt": fmt_amount(variance),
        "state": state, "status": status,
        "balanced": variance == 0,
    }


# ---------------------------------------------------------------------------
# bizbar — DAILY CASH CLOSE: the one app contract for the cashbox screen.
# The old screen read `*_display` / `entries` keys the server never sent, so
# it always showed ৳0 and no rows. This builds exactly what the app reads,
# and folds in the day's money the shop already recorded elsewhere (POS cash
# sales, khata dues collected, supplier payments, expenses) so the owner does
# not type it twice.
# ---------------------------------------------------------------------------

_AUTO_LINES = (
    # key,             kind,  bn,                 en
    ("cash_sales",     "in",  "নগদ বিক্রি (দোকান)", "Cash sales (shop)"),
    ("dues_collected", "in",  "বাকি আদায় (খাতা)", "Dues collected (khata)"),
    ("supplier_paid",  "out", "সাপ্লায়ারকে দেওয়া (খাতা)", "Paid to suppliers (khata)"),
    ("expenses",       "out", "খরচ", "Expenses"),
)


def cashbox_close_view(opening, entries, auto=None, counted=None,
                       reconciled_at=None, opening_carried=False):
    """The cashbox screen's whole payload (pure; amounts int poisha).

    opening:  the day's opening cash.
    entries:  manual drawer rows [{id, kind 'in'|'out', amount, note, ref, at}].
    auto:     {'cash_sales', 'cash_sales_count', 'dues_collected',
               'dues_collected_count', 'supplier_paid', 'supplier_paid_count',
               'expenses', 'expenses_count'} — what the shop already booked
              today elsewhere. Each becomes a read-only line.
    counted:  cash counted at close (None = not closed yet). The variance is
              ALWAYS counted − the CURRENT expected, so a row added after the
              close shows up honestly instead of a stale "balanced".
    """
    auto = auto or {}
    opening = to_poisha(opening)
    manual_in = sum(to_poisha(e.get("amount")) for e in entries or []
                    if e.get("kind") == "in")
    manual_out = sum(to_poisha(e.get("amount")) for e in entries or []
                     if e.get("kind") == "out")
    lines = []
    auto_in = auto_out = 0
    for key, kind, bn, en in _AUTO_LINES:
        amt = max(0, int(auto.get(key) or 0))
        n = max(0, int(auto.get(key + "_count") or 0))
        if kind == "in":
            auto_in += amt
        else:
            auto_out += amt
        # money-in lines always show (a ৳0 "cash sales" is information);
        # out lines only when something happened.
        if kind == "in" or amt:
            lines.append({"key": key, "kind": kind, "label": bn_en(bn, en),
                          "amount": amt, "amount_display": fmt_amount(amt),
                          "count": n})
    total_in = manual_in + auto_in
    total_out = manual_out + auto_out
    expected = opening + total_in - total_out
    rows = []
    for e in sorted(entries or [], key=lambda r: (str(r.get("at") or ""),
                                                  r.get("id") or 0), reverse=True):
        amt = to_poisha(e.get("amount"))
        rows.append({"id": e.get("id"), "kind": e.get("kind"),
                     "note": e.get("note") or "", "ref": e.get("ref") or "",
                     # proof-ledger: the offline row's id, so a phone can
                     # match what it already sent
                     "client_id": e.get("client_id") or "",
                     "at": e.get("at"), "amount": amt,
                     "amount_display": fmt_amount(amt)})
    out = {
        "opening_poisha": opening, "opening_display": fmt_amount(opening),
        "opening_carried": bool(opening_carried),
        "auto_lines": lines,
        "manual_in_display": fmt_amount(manual_in),
        "manual_out_display": fmt_amount(manual_out),
        "total_in_poisha": total_in, "total_in_display": fmt_amount(total_in),
        "total_out_poisha": total_out, "total_out_display": fmt_amount(total_out),
        "expected_poisha": expected, "expected_display": fmt_amount(expected),
        "entries": rows,
        "entry_count": len(rows),
        "reconciled": counted is not None and reconciled_at is not None,
        "reconciled_at": reconciled_at,
    }
    if out["reconciled"]:
        c = to_poisha(counted)
        variance = c - expected
        if variance == 0:
            status, state = bn_en("মিলে গেছে", "Balanced"), "balanced"
        elif variance > 0:
            status = bn_en("বেশি আছে %s" % fmt_amount(variance)["bn"],
                           "Surplus %s" % fmt_amount(variance)["en"])
            state = "surplus"
        else:
            status = bn_en("কম আছে %s" % fmt_amount(-variance)["bn"],
                           "Short %s" % fmt_amount(-variance)["en"])
            state = "shortage"
        out.update({"counted_poisha": c, "counted_display": fmt_amount(c),
                    "variance_poisha": variance,
                    "variance_display": fmt_amount(variance),
                    "variance_state": state, "variance_status": status})
    return out


def cashbox_share_text(view, day_iso, shop_name="", lang="bn"):
    """A plain-text day-close summary for the owner's own share tap."""
    def a(key):
        return (view.get(key) or fmt_amount(0))[lang if lang in ("bn", "en") else "bn"]
    day = day_label(day_iso)[lang if lang in ("bn", "en") else "bn"]
    L = []
    if lang == "en":
        L.append("%sCash close — %s" % ((shop_name + " · ") if shop_name else "", day))
        L.append("Opening: %s" % a("opening_display"))
    else:
        L.append("%sদিনের ক্যাশ — %s" % ((shop_name + " · ") if shop_name else "", day))
        L.append("শুরুর ক্যাশ: %s" % a("opening_display"))
    k = "en" if lang == "en" else "bn"
    for ln in view.get("auto_lines") or []:
        sign = "+" if ln["kind"] == "in" else "−"
        L.append("%s %s: %s" % (sign, ln["label"][k], ln["amount_display"][k]))
    if lang == "en":
        L.append("+ Other cash in: %s" % a("manual_in_display"))
        L.append("− Other cash out: %s" % a("manual_out_display"))
        L.append("Should be in the drawer: %s" % a("expected_display"))
        if view.get("reconciled"):
            L.append("Counted: %s · %s" % (a("counted_display"),
                                            view["variance_status"]["en"]))
    else:
        L.append("+ অন্য ক্যাশ ঢুকল: %s" % a("manual_in_display"))
        L.append("− অন্য ক্যাশ বের হলো: %s" % a("manual_out_display"))
        L.append("ড্রয়ারে থাকার কথা: %s" % a("expected_display"))
        if view.get("reconciled"):
            L.append("গোনা হয়েছে: %s · %s" % (a("counted_display"),
                                              view["variance_status"]["bn"]))
    return "\n".join(L)


# ---------------------------------------------------------------------------
# Per-customer statement PDF DATA model (structured dict — NO PDF here)
# ---------------------------------------------------------------------------

def statement_pdf_data(business, party, entries, book=CUSTOMER,
                       period=None, now=None, lang="en"):
    """Assemble everything a PDF layer needs to render a party statement.

    business: {'shop_name','phone'?,'address'?}
    party:    {'id','name','phone'?,'area'?}
    entries:  this party's ledger rows in this book.
    period:   optional {'from': ISO, 'to': ISO} — rows OUTSIDE it are kept as an
              opening-balance carry so the running balance stays correct.
    Returns a structured dict (all strings as {bn,en} where user-facing).
    NO PDF is generated here — the Flutter/PDF layer renders this.
    """
    rows_sorted = _sorted(entries)
    opening_balance = 0
    in_period = rows_sorted
    if period and (period.get("from") or period.get("to")):
        frm, to = period.get("from"), period.get("to")
        before, within = [], []
        for e in rows_sorted:
            at = str(e.get("at") or "")
            if frm and at < str(frm):
                before.append(e)
            elif to and at > str(to):
                pass  # future rows excluded from this statement period
            else:
                within.append(e)
        opening_balance = sum(_signed(e, book) for e in before)
        in_period = within

    lines = []
    bal = opening_balance
    total_gave = total_got = 0
    for e in in_period:
        delta = _signed(e, book)
        bal += delta
        amt = to_poisha(e.get("amount"))
        if e.get("direction") == "gave":
            total_gave += amt
        else:
            total_got += amt
        lines.append({
            "at": e.get("at"),
            "particular": e.get("note") or "",
            "direction": e.get("direction"),
            "debit": amt if delta > 0 else 0,
            "credit": amt if delta < 0 else 0,
            "amount_fmt": fmt_amount(amt),
            "balance": bal, "balance_fmt": fmt_amount(bal),
            "bill_photo_ref": e.get("bill_photo_ref"),
        })

    closing = bal
    return {
        "doc_type": "customer_statement" if book == CUSTOMER else "supplier_statement",
        "generated_at": now,
        "lang_hint": lang,
        "shop": {
            "name": (business or {}).get("shop_name") or "",
            "phone": (business or {}).get("phone") or "",
            "address": (business or {}).get("address") or "",
        },
        "party": {
            "id": party.get("id"), "name": party.get("name") or "",
            "phone": party.get("phone") or "", "area": party.get("area") or "",
        },
        "period": period or None,
        "headers": {
            "title": (bn_en("গ্রাহক বিবরণী", "Customer Statement") if book == CUSTOMER
                      else bn_en("সরবরাহকারী বিবরণী", "Supplier Statement")),
            "date": bn_en("তারিখ", "Date"),
            "particular": bn_en("বিবরণ", "Particulars"),
            "debit": bn_en("বাকি", "Debit") if book == CUSTOMER else bn_en("দেনা", "Debit"),
            "credit": bn_en("জমা", "Credit"),
            "balance": bn_en("ব্যালেন্স", "Balance"),
            "opening": bn_en("প্রারম্ভিক ব্যালেন্স", "Opening Balance"),
            "closing": bn_en("সমাপনী ব্যালেন্স", "Closing Balance"),
        },
        "opening_balance": opening_balance,
        "opening_balance_fmt": fmt_amount(opening_balance),
        "lines": lines,
        "totals": {
            "gave": total_gave, "gave_fmt": fmt_amount(total_gave),
            "got": total_got, "got_fmt": fmt_amount(total_got),
            "closing_balance": closing, "closing_balance_fmt": fmt_amount(closing),
        },
        "status": balance_status(closing, book, lang),
        "owes_label": _owes_label(closing, book),
        # footer disclaimer — we are a bookkeeping tool, not a lender/wallet.
        "footer": bn_en(
            "এই বিবরণী শুধুমাত্র হিসাব রক্ষার জন্য। Assisto কোনো অর্থ লেনদেন করে না।",
            "This statement is for bookkeeping only. Assisto does not handle money."),
    }


# ---------------------------------------------------------------------------
# ledger100 — per-customer reminder links, app-facing statement lines,
# scheduled-reminder cadence. Pure (no DB, no clock).
# ---------------------------------------------------------------------------

def bd_msisdn(phone):
    """'01712-345678' / '+8801712345678' / '১৭১২…' → '8801712345678' (the
    form wa.me wants), or '' when it is not a Bangladesh mobile number."""
    import re
    d = re.sub(r"\D", "", normalize_digits(str(phone or "")))
    if d.startswith("880"):
        d = d[3:]
    elif d.startswith("88") and len(d) == 13:
        d = d[2:]
    if len(d) == 10 and d.startswith("1"):
        d = "0" + d
    if len(d) == 11 and d.startswith("01") and d[2] in "3456789":
        return "88" + d
    return ""


def wa_link(phone, text):
    """A wa.me deep link for ONE customer (empty when the phone is unusable —
    the app then offers the plain share sheet instead)."""
    from urllib.parse import quote
    m = bd_msisdn(phone)
    if not m:
        return ""
    return "https://wa.me/%s?text=%s" % (m, quote(text or "", safe=""))


def sms_uri(phone, text):
    """An `sms:` composer link (the user's own phone sends it, not Assisto)."""
    from urllib.parse import quote
    m = bd_msisdn(phone)
    if not m:
        return ""
    return "sms:+%s?body=%s" % (m, quote(text or "", safe=""))


_BN_MONTHS = ("জানু", "ফেব্রু", "মার্চ", "এপ্রিল", "মে", "জুন", "জুলাই", "আগস্ট",
              "সেপ্টে", "অক্টো", "নভে", "ডিসে")
_EN_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep",
              "Oct", "Nov", "Dec")


def day_label(iso):
    """'2026-10-27T…' → {'bn': '২৭ অক্টো ২০২৬', 'en': '27 Oct 2026'}."""
    s = str(iso or "")
    try:
        y, mo, d = int(s[0:4]), int(s[5:7]), int(s[8:10])
        if not 1 <= mo <= 12:
            raise ValueError
    except (ValueError, IndexError):
        return bn_en(s, s)
    en = "%d %s %d" % (d, _EN_MONTHS[mo - 1], y)
    bn = ("%d %s %d" % (d, _BN_MONTHS[mo - 1], y)).translate(_EN2BN)
    return bn_en(bn, en)


def statement_lines(stmt, book):
    """The app's row shape for a party_statement(): newest first, each with
    debit/credit/balance display pairs + the entry id/version for editing.

    debit = the side that RAISES the balance (customer: owner gave on credit;
    supplier: owner got goods on credit); credit = a payment."""
    out = []
    for r in stmt.get("entries") or []:
        raises = (r.get("delta") or 0) > 0
        amt = r.get("amount_fmt") or fmt_amount(0)
        if book == CUSTOMER:
            what = (bn_en("বাকি দিলাম", "Gave on credit") if raises
                    else bn_en("টাকা পেলাম", "Payment received"))
        else:
            what = (bn_en("বাকিতে মাল নিলাম", "Goods on credit") if raises
                    else bn_en("টাকা দিলাম", "Payment made"))
        note = (r.get("note") or "").strip()
        part = bn_en("%s — %s" % (what["bn"], note), "%s — %s" % (what["en"], note)) \
            if note else what
        out.append({
            "entry_id": r.get("entry_id"), "version": r.get("version"),
            "client_id": r.get("client_id") or "",
            "editable": bool(r.get("editable", True)),
            "method": r.get("method") or "",               # ledger2
            "direction": r.get("direction"), "amount": r.get("amount"),
            "note": note, "at": r.get("at"),
            "at_display": day_label(r.get("at")),
            "particulars": part,
            "debit_display": amt if raises else bn_en("", ""),
            "credit_display": bn_en("", "") if raises else amt,
            "balance_display": r.get("balance_fmt"),
        })
    out.reverse()
    return out


SCHEDULE_MAX_INTERVAL_DAYS = 90


def next_fire_at(next_at, interval_days, now):
    """The next firing after one at `next_at` (aware datetimes). interval 0 →
    None (a one-off: it is done). A long-missed schedule (server down) jumps
    to the first slot AFTER `now` instead of firing once per missed slot."""
    from datetime import timedelta
    n = int(interval_days or 0)
    if n <= 0:
        return None
    step = timedelta(days=min(n, SCHEDULE_MAX_INTERVAL_DAYS))
    nxt = next_at + step
    if nxt <= now:
        missed = int((now - nxt) / step) + 1
        nxt = nxt + step * missed
    return nxt


# ---------------------------------------------------------------------------
# bizbar — the whole khata as ONE spreadsheet (CSV, opens in Excel / Google
# Sheets with Bangla intact thanks to the UTF-8 BOM the app writes). The
# owner's own backup copy; the server copy stays the source of truth.
# ---------------------------------------------------------------------------

def _csv_cell(v):
    s = "" if v is None else str(v)
    # spreadsheet formula injection: a cell starting with = + - @ is text
    if s[:1] in ("=", "+", "-", "@") and not s.lstrip("-").replace(".", "", 1).isdigit():
        s = "'" + s
    if any(ch in s for ch in (",", '"', "\n", "\r")):
        s = '"' + s.replace('"', '""') + '"'
    return s


def khata_export_csv(parties, lang="bn"):
    """parties: [{book, name, phone, area, entries:[{direction, amount, note,
    at}]}] -> CSV text: a balance summary, a blank line, then every entry in
    date order with the running balance. Amounts as plain taka (2 decimals)
    so a spreadsheet can add them up."""
    bn = lang == "bn"
    book_label = {CUSTOMER: "গ্রাহক" if bn else "Customer",
                  SUPPLIER: "সাপ্লায়ার" if bn else "Supplier"}
    rows = [["খাতা", "নাম", "ফোন", "এলাকা", "এখন বাকি/দেনা (৳)", "অবস্থা"] if bn else
            ["Book", "Name", "Phone", "Area", "Balance now (Tk)", "Status"]]
    for p in parties:
        bal = running_balance(p.get("entries") or [], p["book"])
        rows.append([book_label.get(p["book"], p["book"]), p.get("name"),
                     p.get("phone"), p.get("area"), taka_str(bal),
                     balance_status(bal, p["book"])["bn" if bn else "en"]])
    rows.append([])
    rows.append(["খাতা", "নাম", "তারিখ", "ধরন", "টাকা (৳)", "নোট", "পরের ব্যালেন্স (৳)"]
                if bn else
                ["Book", "Name", "Date", "Type", "Amount (Tk)", "Note", "Balance after (Tk)"])
    for p in parties:
        bal = 0
        for e in _sorted(p.get("entries") or []):
            d = _signed(e, p["book"])
            bal += d
            if p["book"] == CUSTOMER:
                what = ("বাকি দিলাম" if bn else "Gave on credit") if d > 0 else \
                       ("টাকা পেলাম" if bn else "Payment received")
            else:
                what = ("বাকিতে মাল নিলাম" if bn else "Goods on credit") if d > 0 else \
                       ("টাকা দিলাম" if bn else "Payment made")
            rows.append([book_label.get(p["book"], p["book"]), p.get("name"),
                         str(e.get("at") or "")[:10], what,
                         taka_str(to_poisha(e.get("amount"))), e.get("note") or "",
                         taka_str(bal)])
    return "\r\n".join(",".join(_csv_cell(c) for c in r) for r in rows) + "\r\n"
