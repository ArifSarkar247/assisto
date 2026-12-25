"""mock-01 — "My rider points" (owner mockup 01_train_points, board row 41).

Points are NEVER money. They are given only for reports that were CONFIRMED:
  * live share   — the rider's GPS points were accepted on the line and the
                   riders' consensus kept trusting them (trip trust never
                   dropped below its start): 10 points per full 45 verified
                   minutes, at most LIVE_MAX a trip ("3 h 10 min" -> 40)
  * check-in     — a station report another report (or the riders' GPS)
                   agreed with (train_engine.checkin, CHECKIN_POINTS)
  * shared text  — a pasted 16318 reply / post that was APPLIED (a second
                   report agreed or the phone was at the station): TEXT_POINTS
A report that was refused (e.g. far from the station) is listed with 0 so the
rider sees why — never silently dropped.

Daily cap: train_engine.POINTS_PER_DAY (positive points only).
Redeem (owner 24 Dec, inbox 003): 100 points -> 10 AI credits (free bucket),
whole blocks only, at most 50 credits per user per Dhaka month, and only
through Profit Guard (core/billing.guard_state: "over" = paused, points
kept). Under the user row lock (a double tap redeems once). Rate and cap:
settings.TRAIN_POINTS_REDEEM = (points, credits), TRAIN_POINTS_MONTH_CREDITS.

Privacy: the "how you earned them" line (train, station) is shown only to the
rider and wiped after DETAIL_KEEP_DAYS; other riders never see a name.
"""
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

LIVE_STEP_MIN = 45
LIVE_STEP_POINTS = 10
LIVE_MAX = 40
LIVE_MIN_ACCEPTED = 10       # fewer accepted fixes = not a real ride
TEXT_POINTS = 5
DETAIL_KEEP_DAYS = 30
HISTORY_ROWS = 30
POSITIVE = ("checkin_match", "live_share", "text_match")


def rate():
    p, c = getattr(settings, "TRAIN_POINTS_REDEEM", (100, 10))
    return int(p), int(c)


def _cap_left(user, now):
    from . import train_engine as TE
    from .models import TrainPointLedger
    got = TrainPointLedger.objects.filter(
        user=user, points__gt=0, created_at__gte=now - timedelta(days=1)
    ).aggregate(s=Sum("points"))["s"] or 0
    return max(0, TE.POINTS_PER_DAY - got)


def train_detail(t, station=None, **extra):
    d = {"no": (t or {}).get("no", ""), "name_bn": (t or {}).get("name_bn", ""),
         "name_en": (t or {}).get("name_en", "")}
    if station:
        d["st_bn"], d["st_en"] = station.get("bn", ""), station.get("en", "")
    d.update(extra)
    return d


def award(user, n, reason, detail=None, ref="", now=None):
    """Give up to n points (daily cap). Idempotent on (user, ref). -> given."""
    from .models import TrainPointLedger
    now = now or timezone.now()
    if ref and TrainPointLedger.objects.filter(user=user, ref=ref).exists():
        return 0
    give = max(0, min(int(n), _cap_left(user, now)))
    if give:
        TrainPointLedger.objects.create(user=user, points=give, reason=reason,
                                        detail=detail or {}, ref=ref[:40])
    return give


def note_refused(user, reason, detail=None, ref=""):
    """A 0-point line: the report was not counted (the rider sees why)."""
    from .models import TrainPointLedger
    if ref and TrainPointLedger.objects.filter(user=user, ref=ref).exists():
        return
    TrainPointLedger.objects.create(user=user, points=0, reason=reason,
                                    detail=detail or {}, ref=ref[:40])


def live_share_points(minutes):
    return min(LIVE_MAX, (max(0, int(minutes)) // LIVE_STEP_MIN) * LIVE_STEP_POINTS)


def award_share(share, now=None):
    """After a live share ends (stop / arrived / expired): points for the
    VERIFIED minutes only. Idempotent per share. -> points given."""
    from . import train_engine as TE
    from . import train_source as SRC
    from .logic import train_live as L
    from .models import TrainPing, TrainPointLedger
    ref = "share:%d" % share.id
    if TrainPointLedger.objects.filter(user=share.user, ref=ref).exists():
        return 0
    if share.accepted < LIVE_MIN_ACCEPTED or share.rejected > share.accepted:
        return 0
    trip = TE.trip_for_share_existing(share)
    if trip is None or trip.trust < L.TRUST_START - 1e-9:
        return 0
    span = TrainPing.objects.filter(trip=trip).order_by("at").values_list("at", flat=True)
    first, last = span.first(), span.last()
    if first is None or last is None:
        return 0
    minutes = int((last - first).total_seconds() // 60)
    pts = live_share_points(minutes)
    if pts <= 0:
        return 0
    return award(share.user, pts, "live_share",
                 train_detail(SRC.train(share.train_no), min=minutes,
                              day=share.service_date.isoformat()),
                 ref=ref, now=now)


def balance(user):
    from .models import TrainPointLedger
    return TrainPointLedger.objects.filter(user=user).aggregate(s=Sum("points"))["s"] or 0


def month_points(user, now=None):
    from .logic import train_geo as TG
    from .models import TrainPointLedger
    now = (now or timezone.now()).astimezone(TG.DHAKA)
    start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    return TrainPointLedger.objects.filter(
        user=user, points__gt=0, created_at__gte=start).aggregate(s=Sum("points"))["s"] or 0


def page(user, now=None):
    """GET /train/points/mine — the whole "My rider points" page."""
    from .models import TrainPointLedger
    p, c = rate()
    bal = balance(user)
    rows = []
    for r in TrainPointLedger.objects.filter(user=user).order_by("-created_at", "-id")[:HISTORY_ROWS]:
        d = dict(r.detail or {})
        rows.append({"id": r.id, "kind": r.reason, "points": r.points,
                     "at": r.created_at.isoformat(), **d})
    left = max(0, month_cap() - credits_this_month(user, now))
    return {"ok": True, "points": bal, "month": month_points(user, now),
            "rate": {"points": p, "credits": c}, "can_redeem": bal >= p and left >= c,
            "month_cap": month_cap(), "month_left": left,
            "history": rows, "money": False}


MONTH_CREDIT_CAP = 50        # owner 24 Dec (inbox 003): at most 50 AI credits a month


def month_cap():
    return int(getattr(settings, "TRAIN_POINTS_MONTH_CREDITS", MONTH_CREDIT_CAP))


def _month_start(now):
    from .logic import train_geo as TG
    d = now.astimezone(TG.DHAKA)
    return d.replace(day=1, hour=0, minute=0, second=0, microsecond=0)


def credits_this_month(user, now=None):
    """AI credits already redeemed from train points this Dhaka month."""
    from .models import TrainPointLedger
    now = now or timezone.now()
    return sum(int((r or {}).get("credits") or 0) for r in TrainPointLedger.objects.filter(
        user=user, reason="redeem", created_at__gte=_month_start(now)).values_list("detail", flat=True))


def _guard():
    """Profit Guard (core/billing.guard_state): points -> credits only while
    the company stays in profit. Any error = treated as "over" (never give
    credits blind)."""
    try:
        from . import billing
        return billing.guard_state()
    except Exception:  # noqa: BLE001
        return {"state": "unknown", "over": True}


_MSG = {
    "not_enough_points": ("{p} পয়েন্ট হলে বদলাতে পারবেন।", "You can redeem once you have {p} points."),
    "month_cap": ("এই মাসে সর্বোচ্চ {c} AI ক্রেডিট বদলানো হয়ে গেছে। আগামী মাসে আবার পারবেন।",
                  "You have redeemed the most for this month ({c} AI credits). More next month."),
    "guard_paused": ("এই মুহূর্তে পয়েন্ট বদলানো বন্ধ আছে। আপনার পয়েন্ট জমা থাকবে — পরে আবার চেষ্টা করুন।",
                     "Redeeming is paused right now. Your points are kept — please try again later."),
}


def _refuse(reason, lang, status=400, **kw):
    bn, en = _MSG[reason]
    p, c = rate()
    msg = (bn if lang == "bn" else en).format(p=p, c=month_cap())
    if lang == "bn":
        msg = msg.translate(str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯"))
    return status, dict({"ok": False, "reason": reason, "detail": msg}, **kw)


def redeem(user, now=None, lang="en"):
    """Whole blocks of REDEEM_POINTS -> AI credits, at most month_cap()
    credits a Dhaka month, and only while Profit Guard is not "over".
    -> (status, body)."""
    from . import credits as CR
    from .models import TrainPointLedger, User
    now = now or timezone.now()
    p, c = rate()
    with transaction.atomic():
        User.objects.select_for_update().filter(pk=user.pk).first()
        bal = balance(user)
        blocks = bal // p if p > 0 else 0
        if blocks <= 0:
            return _refuse("not_enough_points", lang, points=bal, need=p)
        left = max(0, month_cap() - credits_this_month(user, now))
        blocks = min(blocks, left // c if c > 0 else 0)
        if blocks <= 0:
            return _refuse("month_cap", lang, 409, points=bal, cap=month_cap())
        g = _guard()
        if g.get("over"):
            return _refuse("guard_paused", lang, 409, points=bal, guard=g.get("state"))
        spend, credits = blocks * p, blocks * c
        row = TrainPointLedger.objects.create(user=user, points=-spend, reason="redeem",
                                              detail={"credits": credits, "guard": g.get("state")})
        row.ref = "redeem:%d" % row.id
        row.save(update_fields=["ref"])
        # same transaction: points gone <=> credits given
        CR.grant(user, CR.FREE, credits, reason="adjust", note="train points",
                 source_type="train_points", source_id=str(row.id),
                 key="trainpts:%d" % row.id)
    return 200, {"ok": True, "spent": spend, "credits": credits, "points": bal - spend,
                 "month_left": left - credits}


def purge_details(now=None):
    """Wipe the train / station words after DETAIL_KEEP_DAYS (points stay)."""
    from .models import TrainPointLedger
    now = now or timezone.now()
    cut = now - timedelta(days=DETAIL_KEEP_DAYS)
    ids = list(TrainPointLedger.objects.filter(created_at__lt=cut).exclude(detail={})
               .exclude(reason="redeem").values_list("id", flat=True)[:5000])
    if not ids:
        return 0
    return TrainPointLedger.objects.filter(id__in=ids).update(detail={})
