"""mock08-20 (owner mockup 08_prochar_offer_code, board row 23) — Prochar
OFFER CODES with honest attribution.

  * A shop makes its own code ("SHEET50": ৳50 off orders over ৳500, until
    31 Dec, once per customer). Codes are unique PER SHOP (DB constraint);
    two shops may both have SHEET50.
  * Each post can get its own variant of the code ("SHEET50-WA" for the
    WhatsApp status, "SHEET50" itself for the Facebook post). The variant a
    customer says is the post that brought them.
  * An order counts ONLY when the code was entered on it in the shop's own
    ledger: a POS checkout with `offer_code`, or an online order the owner
    applied the code to. One OfferRedemption per sale / order (one-to-one in
    the DB) -> never counted twice. Voided sales and cancelled / returned
    orders drop out of the results. No guessed numbers, ever.
  * Expiry is the END of the chosen day in Dhaka. Once-per-customer needs the
    customer's phone; only a hash of it is stored.
Money is in POISHA everywhere here.
"""
import hashlib
import re
from datetime import datetime, time, timedelta

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone

from .i18n import pick

CODE_RE = re.compile(r"^[A-Z0-9][A-Z0-9-]{2,11}$")
SUFFIX = {"facebook": "FB", "whatsapp": "WA", "instagram": "IG", "sms": "SMS",
          "poster": "PO", "other": "X"}
MAX_PERCENT = 90
MAX_CODES_PER_SHOP = 200

MSG = {
    "bad_code": ("কোড ৩–১২ অক্ষরের হবে: ইংরেজি বড় হাতের অক্ষর, সংখ্যা আর '-' (যেমন SHEET50)।",
                 "A code is 3–12 characters: capital letters, digits and '-' (like SHEET50)."),
    "code_taken": ("এই কোড আপনার দোকানে আগেই আছে — অন্য একটা দিন।",
                   "Your shop already has this code — pick another."),
    "bad_amount": ("ছাড় লিখুন: টাকায় (যেমন ৫০) বা শতাংশে (১–৯০%)।",
                   "Write the discount: in taka (like 50) or as a percent (1–90%)."),
    "bad_min": ("সর্বনিম্ন কেনা টাকায় লিখুন (০ বা তার বেশি)।",
                "Write the minimum order in taka (0 or more)."),
    "bad_expiry": ("শেষ তারিখ আজ বা সামনের কোনো দিন দিন (১ বছরের মধ্যে)।",
                   "Pick an end date from today up to one year ahead."),
    "bad_channel": ("কোথায় পোস্ট করবেন বেছে নিন।", "Pick where you will post it."),
    "too_many": ("একটি দোকানে ২০০টির বেশি কোড রাখা যায় না — পুরোনো কোড বন্ধ করুন।",
                 "A shop can keep at most 200 codes — stop an old one."),
    "not_found": ("এই কোড আপনার দোকানে নেই।", "This code is not in your shop."),
    "stopped": ("এই কোড বন্ধ করা হয়েছে।", "This code has been stopped."),
    "expired": ("এই কোডের মেয়াদ শেষ।", "This code has expired."),
    "below_min": ("এই কোড %s-এর বেশি কেনায় চলে।", "This code needs an order over %s."),
    "used_up": ("এই কোড যতবার চলার কথা, ততবার ব্যবহার হয়ে গেছে।",
                "This code has been used as many times as allowed."),
    "need_phone": ("এই কোড একজন একবার — গ্রাহকের ফোন নম্বর দিন।",
                   "This code is once per customer — add the customer's phone."),
    "already_used": ("এই গ্রাহক এই কোড আগেই ব্যবহার করেছেন।",
                     "This customer has already used this code."),
    "order_closed": ("এই অর্ডারে আর কোড বসানো যায় না (ডেলিভার, বাতিল বা ফেরত)।",
                     "A code can't be added to this order now (delivered, cancelled or returned)."),
    "below_floor": ("এই কোডের ছাড় দিলে পণ্যের সর্বনিম্ন দামের নিচে বিক্রি হয় — কোডটি এই কার্টে চলবে না।",
                    "This code's discount would sell below your minimum price — it can't be used on this cart."),
    "order_has_code": ("এই অর্ডারে আগেই একটি কোড বসানো আছে।", "This order already has a code."),
}


def message(reason, lang="bn", *args):
    bn, en = MSG.get(reason, MSG["not_found"])
    text = pick(lang, bn, en)
    return (text % args) if args and "%s" in text else text


def _m():
    from . import models
    return models


def _bn(v):
    return str(v).translate(str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯"))


def taka_text(poisha, lang="bn"):
    p = int(poisha or 0)
    t = p // 100
    s = "{:,}".format(t)
    if p % 100:
        s += ".%02d" % (p % 100)
    return "৳" + (_bn(s) if lang != "en" else s)


def norm_code(raw):
    """' sheet50 ' / 'sheet 50' / Bangla digits -> 'SHEET50'."""
    s = str(raw or "").strip().upper()
    s = s.translate(str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789"))
    s = re.sub(r"\s+", "", s).replace("_", "-").replace("–", "-")
    return s[:16]


def _int(v):
    if v is None or v == "":
        return None
    try:
        s = str(v).strip().translate(str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789"))
        s = s.replace(",", "").replace("৳", "").replace("%", "").strip()
        f = float(s)
    except (TypeError, ValueError):
        return None
    return f


def customer_key(phone):
    """Hash of the canonical BD phone (never the phone itself)."""
    from .phone import canonical_bd
    c = canonical_bd(phone or "") if phone else None
    if not c:
        return ""
    key = ("offer-cust:" + (settings.SECRET_KEY or "x")).encode()
    return hashlib.sha256(key + c.encode()).hexdigest()


def end_of_day_dhaka(d):
    from zoneinfo import ZoneInfo
    tz = ZoneInfo("Asia/Dhaka")
    return datetime.combine(d, time(23, 59, 59), tzinfo=tz)


def _local_date(dt):
    from zoneinfo import ZoneInfo
    return dt.astimezone(ZoneInfo("Asia/Dhaka")).date()


def root_of(oc):
    return oc.parent if oc.parent_id else oc


# ------------------------------------------------------------------ create
def clean_new(business, data, now=None):
    """-> (fields, None) or (None, reason)."""
    now = now or timezone.now()
    code = norm_code(data.get("code"))
    if not CODE_RE.match(code):
        return None, "bad_code"
    kind = data.get("kind") if data.get("kind") in ("flat", "percent") else "flat"
    amt = _int(data.get("amount"))
    if amt is None or amt <= 0:
        return None, "bad_amount"
    if kind == "percent":
        if amt != int(amt) or not 1 <= amt <= MAX_PERCENT:
            return None, "bad_amount"
        amount = int(amt)
    else:
        amount = int(round(amt * 100))
        if amount <= 0 or amount > 10_000_000:
            return None, "bad_amount"
    mn = _int(data.get("min_order"))
    if mn is not None and mn < 0:
        return None, "bad_min"
    min_order = int(round((mn or 0) * 100))
    if kind == "flat" and min_order and amount >= min_order:
        # "৳50 off orders over ৳40" would make the total negative
        return None, "bad_amount"
    cap = _int(data.get("max_discount"))
    max_discount = int(round((cap or 0) * 100)) if kind == "percent" else 0
    expires_at = None
    raw = str(data.get("expires_on") or "").strip()
    if raw:
        try:
            d = datetime.strptime(raw[:10], "%Y-%m-%d").date()
        except ValueError:
            return None, "bad_expiry"
        today = _local_date(now)
        if d < today or d > today + timedelta(days=366):
            return None, "bad_expiry"
        expires_at = end_of_day_dhaka(d)
    try:
        max_uses = max(0, min(int(_int(data.get("max_uses")) or 0), 100000))
    except (TypeError, ValueError):
        max_uses = 0
    channel = str(data.get("channel") or "")
    if channel and channel not in SUFFIX:
        return None, "bad_channel"
    once = data.get("once_per_customer")
    once = True if once is None else (once in (True, "true", "1", 1, "on"))
    return {"code": code, "kind": kind, "amount": amount, "min_order": min_order,
            "max_discount": max_discount, "expires_at": expires_at,
            "once_per_customer": once, "max_uses": max_uses, "channel": channel,
            "post_item_id": str(data.get("post_item_id") or "")[:64],
            "post_title": str(data.get("post_title") or "").strip()[:120]}, None


def _post_title(business, item_id):
    if not item_id:
        return ""
    try:
        from . import bizai_prochar as BP
        it = next((x for x in BP._plan_items(business) if x.get("id") == item_id), None)
        return str((it or {}).get("title") or "")[:120]
    except Exception:  # noqa: BLE001
        return ""


def create(business, user, data, now=None):
    OC = _m().OfferCode
    f, err = clean_new(business, data, now)
    if err:
        return None, err
    if OC.objects.filter(business=business).count() >= MAX_CODES_PER_SHOP:
        return None, "too_many"
    if f["post_item_id"] and not f["post_title"]:
        f["post_title"] = _post_title(business, f["post_item_id"])
    try:
        with transaction.atomic():
            oc = OC.objects.create(business=business, created_by=user, **f)
    except IntegrityError:
        return None, "code_taken"
    return oc, None


def add_variant(business, user, root_id, data):
    """A per-post variant: SHEET50 + WhatsApp -> SHEET50-WA (or a code the
    owner types). It shares the root's discount, minimum and expiry."""
    OC = _m().OfferCode
    root = OC.objects.filter(business=business, pk=root_id, parent__isnull=True).first()
    if root is None:
        return None, "not_found"
    channel = str(data.get("channel") or "")
    if channel not in SUFFIX:
        return None, "bad_channel"
    code = norm_code(data.get("code")) or ("%s-%s" % (root.code, SUFFIX[channel]))[:12]
    if not CODE_RE.match(code):
        return None, "bad_code"
    if OC.objects.filter(business=business).count() >= MAX_CODES_PER_SHOP:
        return None, "too_many"
    item = str(data.get("post_item_id") or "")[:64]
    title = str(data.get("post_title") or "").strip()[:120] or _post_title(business, item)
    try:
        with transaction.atomic():
            v = OC.objects.create(business=business, parent=root, created_by=user, code=code,
                                  kind=root.kind, amount=root.amount, min_order=root.min_order,
                                  max_discount=root.max_discount, expires_at=root.expires_at,
                                  once_per_customer=root.once_per_customer,
                                  max_uses=0, channel=channel, post_item_id=item,
                                  post_title=title)
    except IntegrityError:
        return None, "code_taken"
    return v, None


def set_root_post(business, root_id, data):
    """The main code's own post (channel / plan item) — e.g. the Facebook post."""
    OC = _m().OfferCode
    root = OC.objects.filter(business=business, pk=root_id, parent__isnull=True).first()
    if root is None:
        return None, "not_found"
    channel = str(data.get("channel") or "")
    if channel and channel not in SUFFIX:
        return None, "bad_channel"
    root.channel = channel
    root.post_item_id = str(data.get("post_item_id") or "")[:64]
    root.post_title = (str(data.get("post_title") or "").strip()[:120]
                       or _post_title(business, root.post_item_id))
    root.save(update_fields=["channel", "post_item_id", "post_title"])
    return root, None


def stop(business, oc_id):
    OC = _m().OfferCode
    oc = OC.objects.filter(business=business, pk=oc_id).first()
    if oc is None:
        return None
    ids = [oc.pk] + (list(oc.variants.values_list("pk", flat=True)) if not oc.parent_id else [])
    OC.objects.filter(pk__in=ids).update(active=False)
    oc.active = False
    return oc


# ------------------------------------------------------------------ use
def _live_q():
    """Redemptions that still count: the sale is not voided and the order is
    not cancelled / returned."""
    from django.db.models import Q
    return (Q(sale__isnull=True) | Q(sale__voided_at__isnull=True)) & \
        (Q(order__isnull=True) | ~Q(order__status__in=("cancelled", "returned")))


def discount_for(oc, subtotal):
    root = root_of(oc)
    if root.kind == "percent":
        d = subtotal * root.amount // 100
        if root.max_discount:
            d = min(d, root.max_discount)
    else:
        d = root.amount
    return max(0, min(int(d), int(subtotal)))


def check(business, raw_code, subtotal, phone="", now=None, for_update=False):
    """Validate a code for an order of `subtotal` poisha. -> (offer, discount,
    None) or (None, 0, (reason, args))."""
    OC = _m().OfferCode
    now = now or timezone.now()
    code = norm_code(raw_code)
    qs = OC.objects.select_related("parent")
    if for_update:
        qs = qs.select_for_update()
    oc = qs.filter(business=business, code=code).first() if code else None
    if oc is None:
        return None, 0, ("not_found", ())
    root = root_of(oc)
    if not (oc.active and root.active):
        return None, 0, ("stopped", ())
    if root.expires_at and root.expires_at < now:
        return None, 0, ("expired", ())
    if root.min_order and subtotal <= root.min_order:
        return None, 0, ("below_min", (root.min_order,))
    R = _m().OfferRedemption
    live = R.objects.filter(_live_q(), root=root)
    if root.max_uses and live.count() >= root.max_uses:
        return None, 0, ("used_up", ())
    if root.once_per_customer:
        key = customer_key(phone)
        if not key:
            return None, 0, ("need_phone", ())
        if live.filter(customer_key=key).exists():
            return None, 0, ("already_used", ())
    return oc, discount_for(oc, subtotal), None


def refusal_text(err, lang):
    reason, args = err
    if reason == "below_min":
        return message(reason, lang, taka_text(args[0], lang))
    return message(reason, lang)


def record_sale(oc, sale, phone, subtotal, discount):
    """One redemption per sale (one-to-one): a retry can never double count."""
    R = _m().OfferRedemption
    try:
        with transaction.atomic():
            return R.objects.create(offer=oc, root=root_of(oc), business_id=sale.business_id,
                                    sale=sale, customer_key=customer_key(phone),
                                    subtotal=subtotal, discount=discount,
                                    total=max(0, subtotal - discount))
    except IntegrityError:
        return R.objects.filter(sale=sale).first()


def apply_to_order(business, order_id, raw_code, now=None):
    """The owner writes the code a customer gave on an ONLINE order in the
    ledger: the discount comes off the order total, the order counts for the
    code's post. -> (order, redemption, None) or (None, None, err)."""
    from decimal import Decimal
    m = _m()
    with transaction.atomic():
        order = m.Order.objects.select_for_update().filter(
            business=business, pk=order_id).first()
        if order is None:
            return None, None, ("not_found", ())
        if order.status in ("delivered", "cancelled", "returned"):
            return None, None, ("order_closed", ())
        if m.OfferRedemption.objects.filter(order=order).exists():
            return None, None, ("order_has_code", ())
        subtotal = int((Decimal(str(order.total or 0)) * 100).to_integral_value())
        oc, disc, err = check(business, raw_code, subtotal, order.customer_phone,
                              now=now, for_update=True)
        if err:
            return None, None, err
        red = m.OfferRedemption.objects.create(
            offer=oc, root=root_of(oc), business=business, order=order,
            customer_key=customer_key(order.customer_phone), subtotal=subtotal,
            discount=disc, total=subtotal - disc)
        order.total = (Decimal(subtotal - disc) / 100).quantize(Decimal("0.01"))
        fields = ["total"]
        if not order.source_ref:
            order.source_ref = oc.code[:12]
            fields.append("source_ref")
        order.save(update_fields=fields)
    return order, red, None


# ------------------------------------------------------------------ read
def status_of(oc, now=None):
    now = now or timezone.now()
    root = root_of(oc)
    if not (oc.active and root.active):
        return "stopped"
    if root.expires_at and root.expires_at < now:
        return "expired"
    return "live"


def terms_text(root, lang):
    """'৳৫০ ছাড় · ৳৫০০-র বেশি কেনায় · ৩১ ডিসেম্বর পর্যন্ত · একজন একবার'."""
    parts = []
    if root.kind == "percent":
        p = str(root.amount)
        parts.append(pick(lang, "%s%% ছাড়" % _bn(p), "%s%% off" % p))
        if root.max_discount:
            parts.append(pick(lang, "সর্বোচ্চ %s" % taka_text(root.max_discount, "bn"),
                              "up to %s" % taka_text(root.max_discount, "en")))
    else:
        parts.append(pick(lang, "%s ছাড়" % taka_text(root.amount, "bn"),
                          "%s off" % taka_text(root.amount, "en")))
    if root.min_order:
        parts.append(pick(lang, "%s-র বেশি কেনায়" % taka_text(root.min_order, "bn"),
                          "orders over %s" % taka_text(root.min_order, "en")))
    if root.expires_at:
        parts.append(pick(lang, "%s পর্যন্ত" % date_text(root.expires_at, "bn"),
                          "until %s" % date_text(root.expires_at, "en")))
    if root.once_per_customer:
        parts.append(pick(lang, "একজন একবার", "once per customer"))
    if root.max_uses:
        parts.append(pick(lang, "মোট %sবার" % _bn(root.max_uses), "%s uses in all" % root.max_uses))
    return " · ".join(parts)


_MONTHS_BN = ("জানুয়ারি", "ফেব্রুয়ারি", "মার্চ", "এপ্রিল", "মে", "জুন", "জুলাই",
              "আগস্ট", "সেপ্টেম্বর", "অক্টোবর", "নভেম্বর", "ডিসেম্বর")
_MONTHS_EN = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct",
              "Nov", "Dec")


def date_text(dt, lang):
    d = _local_date(dt)
    if lang == "en":
        return "%d %s" % (d.day, _MONTHS_EN[d.month - 1])
    return "%s %s" % (_bn(d.day), _MONTHS_BN[d.month - 1])


def results(root, now=None):
    """Real numbers from the shop's own ledger, per code (= per post)."""
    from django.db.models import Count, Sum
    R = _m().OfferRedemption
    rows = (R.objects.filter(_live_q(), root=root).values("offer_id")
            .annotate(n=Count("id"), v=Sum("total"), d=Sum("discount")))
    per = {r["offer_id"]: r for r in rows}
    total = {"orders": sum(r["n"] for r in per.values()),
             "sales": int(sum((r["v"] or 0) for r in per.values())),
             "discount": int(sum((r["d"] or 0) for r in per.values()))}
    return total, per


def payload(root, lang, now=None):
    now = now or timezone.now()
    total, per = results(root, now)
    codes = [root] + list(root.variants.all().order_by("created_at"))
    sources = []
    for c in codes:
        r = per.get(c.pk) or {}
        sources.append({
            "id": c.pk, "code": c.code, "main": c.pk == root.pk, "channel": c.channel,
            "post_item_id": c.post_item_id, "post_title": c.post_title,
            "date": c.created_at.isoformat() if c.created_at else None,
            "date_text": date_text(c.created_at, lang) if c.created_at else "",
            "orders": int(r.get("n") or 0), "sales": int(r.get("v") or 0),
            "status": status_of(c, now),
        })
    sources.sort(key=lambda s: (-s["orders"], s["id"]))
    return {"id": root.pk, "code": root.code, "kind": root.kind, "amount": root.amount,
            "min_order": root.min_order, "max_discount": root.max_discount,
            "expires_at": root.expires_at.isoformat() if root.expires_at else None,
            "once_per_customer": root.once_per_customer, "max_uses": root.max_uses,
            "status": status_of(root, now), "terms": terms_text(root, lang),
            "results": total, "sources": sources}


def list_for(business, lang, now=None):
    OC = _m().OfferCode
    roots = list(OC.objects.filter(business=business, parent__isnull=True)
                 .prefetch_related("variants").order_by("-created_at")[:50])
    out = [payload(r, lang, now) for r in roots]
    # live first, then newest
    out.sort(key=lambda p: (p["status"] != "live",))
    return out
