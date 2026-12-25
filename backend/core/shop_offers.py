"""shop-offers — REMAINING_WORK new-1 (owner checklist 37; mockup 80, waiting
for the owner's yes). A VERIFIED shop puts one of its own Prochar offer codes
(core.offer_codes) on the public Offers page.

Rules (all checked on the server):
  * Only a verified shop: its Market seller row is "approved" with the three
    required verification steps (verify_level >= 3, core.market_verify).
  * The offer IS the shop's own active offer code, with an end date at most
    60 days ahead. Expired or stopped codes drop out at read time — never a
    dead code on the page.
  * The title is the shop's own words, 4-80 characters, and may not carry a
    phone number, a link or an advance-payment ask (same guards as Assisto
    Market, core.market) — contact happens inside Assisto.
  * Location is rough: one of the 8 divisions + the seller's own area label
    (e.g. "Mirpur 10"). Never an address, never the buyer's location: the
    phone sends only a division it already knows, and only while the app is
    open (no background location).
  * At most MAX_LIVE live offers per shop.
  * Three different users reporting an offer hold it (state "held") for the
    Owner Admin; the shop sees "under review".
  * Paid plans follow the same rule as brand offers (core.sponsor_service.
    offers_visible_to).
  * Boost (paid reach) is NOT here: its price is the owner's decision.
Feature switch: shop_offers_public (off until mockup 80 yes).
"""
import re
from datetime import timedelta

from django.db import IntegrityError, transaction
from django.utils import timezone

from .i18n import pick

MAX_LIVE = 5
MAX_DAYS = 60
HOLD_AFTER_REPORTS = 3
FEED_LIMIT = 40
_URL = re.compile(r"(https?://|www\.|\b[\w-]+\.(com|net|org|bd|xyz|shop|info)\b)", re.IGNORECASE)

MSG = {
    "not_verified": ("শুধু যাচাই-করা দোকান অফার দিতে পারে — আগে Assisto Market-এ দোকান যাচাই শেষ করুন।",
                     "Only verified shops can post offers — finish your shop verification in Assisto Market first."),
    "not_found": ("এই অফার কোড আপনার দোকানে নেই।", "This offer code is not in your shop."),
    "code_inactive": ("এই কোড বন্ধ বা মেয়াদ শেষ — চালু কোড বেছে নিন।",
                      "This code is stopped or expired — pick an active code."),
    "need_end": ("কোডে শেষ তারিখ দিন (আজ থেকে ৬০ দিনের মধ্যে)।",
                 "Give the code an end date (within 60 days from today)."),
    "too_long": ("পাবলিক অফার সর্বোচ্চ ৬০ দিন চলে — শেষ তারিখ আরও কাছে দিন।",
                 "A public offer runs at most 60 days — pick a nearer end date."),
    "bad_title": ("অফারের লেখা ৪–৮০ অক্ষরের দিন।", "Write the offer in 4–80 characters."),
    "has_phone": ("অফারে ফোন নম্বর দেওয়া যাবে না — ক্রেতা Assisto-র ভেতরেই যোগাযোগ করবেন।",
                  "No phone numbers in an offer — buyers contact you inside Assisto."),
    "has_link": ("অফারে লিংক দেওয়া যাবে না।", "No links in an offer."),
    "asks_advance": ("অফারে অগ্রিম টাকা চাওয়া যাবে না।", "An offer may not ask for an advance payment."),
    "bad_division": ("বিভাগ বেছে নিন।", "Pick a division."),
    "too_many": ("একসাথে সর্বোচ্চ ৫টি পাবলিক অফার রাখা যায় — পুরোনো একটি বন্ধ করুন।",
                 "You can keep at most 5 public offers at once — stop an old one."),
    "already_public": ("এই কোড আগেই পাবলিক অফারে আছে।", "This code is already a public offer."),
    "held": ("কয়েকজন রিপোর্ট করায় অফারটি যাচাই চলছে।", "Some people reported this offer — it is under review."),
}


def message(reason, lang="bn"):
    bn, en = MSG.get(reason, MSG["not_found"])
    return pick(lang, bn, en)


def _m():
    from . import models
    return models


def seller_of(business):
    """The shop's Market seller row when it is verified, else None."""
    if business is None:
        return None
    s = _m().MarketSeller.objects.filter(user_id=business.user_id).first()
    if s is None or s.status != "approved" or int(s.verify_level or 0) < 3:
        return None
    return s


def _verified_at(seller):
    """The latest time an owner approved one of the shop's checks."""
    from django.db.models import Max
    last = _m().MarketSellerDoc.objects.filter(seller=seller, state="approved") \
        .aggregate(m=Max("reviewed_at"))["m"]
    return last or seller.decided_at or timezone.now()


def clean_title(raw):
    """-> (title, None) or (None, reason)."""
    from . import market as MK
    t = re.sub(r"\s+", " ", str(raw or "")).strip()
    if not (4 <= len(t) <= 80):
        return None, "bad_title"
    if MK.has_phone(t):
        return None, "has_phone"
    if _URL.search(t):
        return None, "has_link"
    if MK.asks_advance(t):
        return None, "asks_advance"
    return t, None


def code_live(oc, now=None):
    from . import offer_codes as OCS
    now = now or timezone.now()
    root = OCS.root_of(oc)
    return bool(oc.active and root.active and root.expires_at and root.expires_at >= now)


def publish(business, user, code_id, data, now=None):
    """Put the shop's own root code `code_id` on the public Offers page.
    -> (ShopOffer, None) or (None, reason)."""
    from .logic import sponsor as SP
    M = _m()
    now = now or timezone.now()
    seller = seller_of(business)
    if seller is None:
        return None, "not_verified"
    oc = M.OfferCode.objects.filter(business=business, pk=code_id, parent__isnull=True).first()
    if oc is None:
        return None, "not_found"
    if not oc.expires_at:
        return None, "need_end"
    if not code_live(oc, now):
        return None, "code_inactive"
    if oc.expires_at > now + timedelta(days=MAX_DAYS, hours=24):
        return None, "too_long"
    title, err = clean_title(data.get("title") or oc.post_title)
    if err:
        return None, err
    div = SP.clean_divisions([data.get("division")])
    if not div:
        return None, "bad_division"
    cats = SP.clean_categories([data.get("category")])
    if M.ShopOffer.objects.filter(code=oc).exists():
        return None, "already_public"
    if M.ShopOffer.objects.filter(business=business, state__in=("live", "held"),
                                  code__expires_at__gte=now).count() >= MAX_LIVE:
        return None, "too_many"
    try:
        with transaction.atomic():
            so = M.ShopOffer.objects.create(
                business=business, code=oc, title=title,
                category=cats[0] if cats else "", division=div[0],
                area=str(seller.area or "")[:40], state="live",
                verified_at=_verified_at(seller), created_by=user)
    except IntegrityError:
        return None, "already_public"
    return so, None


def stop(business, offer_id):
    so = _m().ShopOffer.objects.filter(business=business, pk=offer_id).first()
    if so is None:
        return None
    if so.state in ("live", "held"):
        so.state = "stopped"
        so.save(update_fields=["state", "updated_at"])
    return so


def report(user, offer_id):
    """A user reports an offer (fake / wrong / expired). Distinct users only;
    HOLD_AFTER_REPORTS reports hold it for the Owner Admin. The shop owner's
    own report does not count. -> (ShopOffer, counted) or (None, False)."""
    M = _m()
    with transaction.atomic():
        so = M.ShopOffer.objects.select_for_update().select_related("business") \
            .filter(pk=offer_id, state="live").first()
        if so is None:
            return None, False
        if so.business.user_id == user.id or user.id in (so.reporters or []):
            return so, False
        so.reporters = list(so.reporters or []) + [user.id]
        fields = ["reporters", "updated_at"]
        if len(so.reporters) >= HOLD_AFTER_REPORTS:
            so.state = "held"
            fields.append("state")
        so.save(update_fields=fields)
    return so, True


def _date_text(dt, lang):
    from . import offer_codes as OCS
    return OCS.date_text(dt, lang)


def card(so, lang, now=None):
    """What the Offers page shows for one public shop offer."""
    from . import offer_codes as OCS
    root = OCS.root_of(so.code)
    shop = str(getattr(so.business, "shop_name", "") or "")
    return {
        "id": so.pk,
        "kind": "shop",
        "shop": shop,
        "area": so.area,
        "division": so.division,
        "category": so.category,
        "title": so.title,
        "code": root.code,
        "terms": OCS.terms_text(root, lang),
        "ends_at": root.expires_at.isoformat() if root.expires_at else None,
        "ends_text": pick(lang, "শেষ %s" % _date_text(root.expires_at, "bn"),
                          "Ends %s" % _date_text(root.expires_at, "en")),
        "source": pick(lang, "দোকানের নিজের অফার · যাচাই %s" % _date_text(so.verified_at, "bn"),
                       "Shop's own offer · checked %s" % _date_text(so.verified_at, "en")),
    }


def feed(user, lang, division="", category="", now=None):
    """Public shop offers: live, verified, not expired; the viewer's division
    first when given (rough area only). Same visibility rule as brand offers."""
    from . import sponsor_service as SS
    from .logic import sponsor as SP
    M = _m()
    now = now or timezone.now()
    if not SS.offers_visible_to(user):
        return {"offers": [], "reason": "premium_no_ads" if SS.is_paid(user) else "disabled"}
    qs = M.ShopOffer.objects.select_related("business", "code", "code__parent") \
        .filter(state="live", code__active=True, code__expires_at__gte=now)
    cat = SP.clean_categories([category])
    if cat:
        qs = qs.filter(category=cat[0])
    div = SP.clean_divisions([division])
    rows = list(qs.order_by("-created_at")[:FEED_LIMIT * 3])
    out = []
    for so in rows:
        if not code_live(so.code, now) or seller_of(so.business) is None:
            continue
        out.append(so)
    if div:
        out.sort(key=lambda so: 0 if so.division == div[0] else 1)  # stable: newest first inside
    out = out[:FEED_LIMIT]
    return {"offers": [card(so, lang, now) for so in out], "reason": "ok" if out else "none"}


def mine(business, lang, now=None):
    """The shop's own public offers with an honest state line."""
    now = now or timezone.now()
    out = []
    for so in _m().ShopOffer.objects.filter(business=business).select_related(
            "business", "code", "code__parent")[:50]:
        c = card(so, lang, now)
        live = so.state == "live" and code_live(so.code, now)
        c["state"] = so.state if so.state != "live" else ("live" if live else "ended")
        c["reports"] = len(so.reporters or [])
        if so.state == "held":
            c["state_text"] = message("held", lang)
        out.append(c)
    return out
