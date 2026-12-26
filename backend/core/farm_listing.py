"""farm-listing — REMAINING_WORK new-6 part 3 (old plan Part 3.12; mockup 83,
waiting for the owner's yes). Farmers list a crop, an animal or produce for
sale; a buyer sends a CONTACT REQUEST; phone numbers are shared only after
the farmer accepts ("contact by request — numbers never shown directly").

Rules (server):
  * Listing text (title, quantity) and the request note may not carry a phone
    number, a link or an advance-payment ask (core.market guards).
  * Rough place only: one of the 8 divisions + an optional district name.
  * A listing lives 30 days; at most MAX_LIVE live per farmer; "sold" and
    "removed" end it. Three different users reporting it hold it ("held").
  * One request per buyer per listing; at most MAX_REQ_PER_DAY new requests a
    day per buyer; the farmer never requests their own listing.
  * Accept -> both sides see each other's phone on that request only.
    Decline / withdraw -> nothing is shared. Assisto never calls or texts.
Feature switch: farmer_listing (off until mockup 83 yes).
"""
import re
from datetime import timedelta

from django.db import IntegrityError, transaction
from django.utils import timezone

from .i18n import pick

KINDS = ("crop", "animal", "produce")
LIVE_DAYS = 30
MAX_LIVE = 10
MAX_REQ_PER_DAY = 20
HOLD_AFTER_REPORTS = 3
MAX_PRICE = 10_000_000
FEED_LIMIT = 50


def _districts():
    from .logic.missing_rules import DISTRICTS
    return DISTRICTS


DISTRICT_CODES = frozenset(d[0] for d in _districts())


def district_name(code, lang):
    for d in _districts():
        if d[0] == code:
            return d[2] if lang != "en" else d[1]
    return ""


def meta(lang):
    """What the farmer pages need: divisions, districts (area only) and the
    feed-guide state (core.farm_feed)."""
    from .logic import sponsor as SP
    from . import farm_feed as FF_
    return {"divisions": list(SP.DIVISIONS),
            "districts": [{"code": d[0], "name": d[2] if lang != "en" else d[1]} for d in _districts()],
            "feed_guide": FF_.guide(lang)}
_URL = re.compile(r"(https?://|www\.|\b[\w-]+\.(com|net|org|bd|xyz|shop|info)\b)", re.IGNORECASE)

MSG = {
    "bad_kind": ("ধরন বেছে নিন: ফসল, পশু বা পণ্য।", "Pick a kind: crop, animal or produce."),
    "bad_title": ("কী বিক্রি করবেন, ৪–৮০ অক্ষরে লিখুন।", "Write what you sell in 4–80 characters."),
    "has_phone": ("ফোন নম্বর দেবেন না — ক্রেতা অনুরোধ পাঠাবেন, আপনি রাজি হলে তবেই নম্বর দেখা যাবে।",
                  "No phone numbers — buyers send a request; numbers are shared only if you accept."),
    "has_link": ("লিংক দেওয়া যাবে না।", "No links."),
    "asks_advance": ("অগ্রিম টাকা চাওয়া যাবে না।", "You may not ask for an advance payment."),
    "bad_price": ("দাম টাকায় লিখুন (০ = আলোচনা সাপেক্ষে)।", "Write the price in taka (0 = ask)."),
    "bad_division": ("বিভাগ বেছে নিন।", "Pick a division."),
    "bad_district": ("তালিকা থেকে জেলা বেছে নিন।", "Pick a district from the list."),
    "too_many": ("একসাথে সর্বোচ্চ ১০টি বিজ্ঞাপন রাখা যায় — পুরোনো একটি বন্ধ করুন।",
                 "You can keep at most 10 listings at once — close an old one."),
    "not_found": ("এটি পাওয়া যায়নি।", "Not found."),
    "own_listing": ("নিজের বিজ্ঞাপনে অনুরোধ পাঠানো যায় না।", "You cannot request your own listing."),
    "closed": ("এই বিজ্ঞাপন আর চালু নেই।", "This listing is no longer open."),
    "already": ("আপনি আগেই অনুরোধ পাঠিয়েছেন।", "You already sent a request."),
    "req_cap": ("আজ অনেক অনুরোধ পাঠানো হয়েছে — কাল আবার চেষ্টা করুন।", "Too many requests today — try again tomorrow."),
    "bad_note": ("নোট ২০০ অক্ষরের মধ্যে লিখুন।", "Keep the note within 200 characters."),
}


def message(reason, lang="bn"):
    bn, en = MSG.get(reason, MSG["not_found"])
    return pick(lang, bn, en)


def _m():
    from . import models
    return models


def _guard(text):
    from . import market as MK
    if MK.has_phone(text):
        return "has_phone"
    if _URL.search(text):
        return "has_link"
    if MK.asks_advance(text):
        return "asks_advance"
    return None


def _clean(s, n):
    return re.sub(r"\s+", " ", str(s or "")).strip()[:n]


def create(owner, data, now=None):
    from .logic import sponsor as SP
    M = _m()
    now = now or timezone.now()
    kind = str(data.get("kind") or "")
    if kind not in KINDS:
        return None, "bad_kind"
    title = re.sub(r"\s+", " ", str(data.get("title") or "")).strip()
    if not (4 <= len(title) <= 80):
        return None, "bad_title"
    qty = _clean(data.get("qty_text"), 40)
    # owner inbox 031: area only — a district from the official list, never
    # free text (so nobody can type a house / road address here)
    district = str(data.get("district") or "").strip().lower()
    if district and district not in DISTRICT_CODES:
        return None, "bad_district"
    for t in (title, qty):
        err = _guard(t)
        if err:
            return None, err
    try:
        price = int(str(data.get("price_taka") or 0).translate(
            str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")).replace(",", ""))
    except (TypeError, ValueError):
        return None, "bad_price"
    if not (0 <= price <= MAX_PRICE):
        return None, "bad_price"
    div = SP.clean_divisions([data.get("division")])
    if not div:
        return None, "bad_division"
    if M.FarmListing.objects.filter(owner=owner, state__in=("live", "held"),
                                    expires_at__gte=now).count() >= MAX_LIVE:
        return None, "too_many"
    fl = M.FarmListing.objects.create(owner=owner, kind=kind, title=title, qty_text=qty,
                                      price_taka=price, division=div[0], district=district,
                                      expires_at=now + timedelta(days=LIVE_DAYS))
    return fl, None


def close(owner, listing_id, how):
    fl = _m().FarmListing.objects.filter(pk=listing_id, owner=owner).first()
    if fl is None or how not in ("sold", "removed"):
        return None
    if fl.state in ("live", "held"):
        fl.state = how
        fl.save(update_fields=["state", "updated_at"])
        fl.requests.filter(state="pending").update(state="declined", decided_at=timezone.now())
    return fl


def listing_json(fl, lang, me=None):
    price = (pick(lang, "দাম: আলোচনা সাপেক্ষে", "Price: ask") if not fl.price_taka else
             pick(lang, "দাম: ৳%s" % "{:,}".format(fl.price_taka).translate(
                 str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")),
                  "Price: ৳{:,}".format(fl.price_taka)))
    out = {"id": fl.id, "kind": fl.kind, "title": fl.title, "qty_text": fl.qty_text,
           "price_taka": fl.price_taka, "price_text": price, "division": fl.division,
           "district": fl.district, "district_name": district_name(fl.district, lang),
           "expires_at": fl.expires_at.isoformat(),
           "mine": bool(me and fl.owner_id == me.id)}
    if out["mine"]:
        out["state"] = fl.state
        out["requests_pending"] = fl.requests.filter(state="pending").count()
    return out


def feed(user, lang, division="", kind="", now=None):
    from .logic import sponsor as SP
    now = now or timezone.now()
    qs = _m().FarmListing.objects.filter(state="live", expires_at__gte=now)
    if kind in KINDS:
        qs = qs.filter(kind=kind)
    div = SP.clean_divisions([division])
    rows = list(qs.order_by("-created_at")[:FEED_LIMIT * 2])
    if div:
        rows.sort(key=lambda r: 0 if r.division == div[0] else 1)
    return [listing_json(r, lang, user) for r in rows[:FEED_LIMIT]]


def report(user, listing_id):
    M = _m()
    with transaction.atomic():
        fl = M.FarmListing.objects.select_for_update().filter(pk=listing_id, state="live").first()
        if fl is None:
            return None, False
        if fl.owner_id == user.id or user.id in (fl.reporters or []):
            return fl, False
        fl.reporters = list(fl.reporters or []) + [user.id]
        fields = ["reporters", "updated_at"]
        if len(fl.reporters) >= HOLD_AFTER_REPORTS:
            fl.state = "held"
            fields.append("state")
        fl.save(update_fields=fields)
    return fl, True


def request_contact(user, listing_id, note="", now=None):
    M = _m()
    now = now or timezone.now()
    fl = M.FarmListing.objects.filter(pk=listing_id).first()
    if fl is None:
        return None, "not_found"
    if fl.owner_id == user.id:
        return None, "own_listing"
    if fl.state != "live" or fl.expires_at < now:
        return None, "closed"
    note = re.sub(r"\s+", " ", str(note or "")).strip()
    if len(note) > 200:
        return None, "bad_note"
    err = _guard(note) if note else None
    if err:
        return None, err
    day_start = timezone.localtime(now).replace(hour=0, minute=0, second=0, microsecond=0)
    if M.FarmContactRequest.objects.filter(requester=user, created_at__gte=day_start).count() >= MAX_REQ_PER_DAY:
        return None, "req_cap"
    try:
        with transaction.atomic():
            r = M.FarmContactRequest.objects.create(listing=fl, requester=user, note=note)
    except IntegrityError:
        return None, "already"
    return r, None


def decide(owner, req_id, accept):
    M = _m()
    r = M.FarmContactRequest.objects.select_related("listing").filter(
        pk=req_id, listing__owner=owner).first()
    if r is None:
        return None
    if r.state == "pending":
        r.state = "accepted" if accept else "declined"
        r.decided_at = timezone.now()
        r.save(update_fields=["state", "decided_at"])
    return r


def withdraw(user, req_id):
    r = _m().FarmContactRequest.objects.filter(pk=req_id, requester=user).first()
    if r is None:
        return None
    if r.state == "pending":
        r.state = "withdrawn"
        r.decided_at = timezone.now()
        r.save(update_fields=["state", "decided_at"])
    return r


def request_json(r, lang, me):
    """A phone number appears ONLY on an accepted request, and only the OTHER
    side's number."""
    incoming = r.listing.owner_id == me.id
    other = r.requester if incoming else r.listing.owner
    out = {"id": r.id, "state": r.state, "incoming": incoming,
           "listing": {"id": r.listing_id, "title": r.listing.title, "kind": r.listing.kind},
           "name": (other.name or "")[:60], "note": r.note if incoming else "",
           "created_at": r.created_at.isoformat()}
    if r.state == "accepted":
        out["phone"] = other.phone or ""
    return out


def my_requests(user, lang):
    M = _m()
    qs_in = M.FarmContactRequest.objects.select_related("listing", "listing__owner", "requester") \
        .filter(listing__owner=user)[:100]
    qs_out = M.FarmContactRequest.objects.select_related("listing", "listing__owner", "requester") \
        .filter(requester=user)[:100]
    return {"incoming": [request_json(r, lang, user) for r in qs_in],
            "outgoing": [request_json(r, lang, user) for r in qs_out]}
