"""
Blood donor panel ("রক্তদাতা প্যানেল", owner 2 Nov) — the service. Behind the
flag `blood_donors` (OFF). Views: core/blood_views.py. Pure rules + every
number: core/logic/blood_rules.py. Owner Admin: web/owner/views_blood.py.

PRIVACY (server-enforced):
  * A donor is listed ONLY after a SEPARATE consent on the donor page (the
    Family card's blood group stays on the phone and is never read here).
  * Strangers see: first name, blood group, area NAME + rounded distance
    (whole km), "can donate now / again on <date>", the verified badge. Never
    the exact point, never the address; phone / e-mail only when the donor
    switched "make public" on.
  * Contact = a private in-app thread (no numbers). My Circle = a REQUEST the
    donor accepts or declines (never auto-added). App calls work after that.

URGENT REQUEST PUSH (no background location): donors who opted in, are
"available", are ELIGIBLE by the needed-by date, whose group can give to the
requested group, and whose coarse area is within the request radius (+ the
district fuzz when only a district is known). Exact group first, nearest
first; one push per request per donor, at most MAX_PUSH_PER_DONOR_DAY per
donor per 24 h and MAX_PUSH_PER_REQUEST per request (the rest see it in the
app). Requests auto-expire EXPIRE_AFTER_NEEDED_H after needed-by; 3
independent fake reports hide a request until the owner reviews it.
"""
import base64
import binascii
import io
import logging
import math
import secrets
import threading
from datetime import timedelta

from django.conf import settings
from django.core.files.base import ContentFile
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from .logic import blood_rules as BR
from .logic import missing_rules as MR

log = logging.getLogger(__name__)

FLAG = "blood_donors"
DETAILS_STALE_DAYS = 180        # finish1: ask "still in <area>?" after this
ROUTE = "blood_panel"


def flag_on(user):
    try:
        from . import feature_flags as FF
        return bool(FF.is_on(FLAG, user))
    except Exception:
        return False


def now():
    return timezone.now()


def today():
    return timezone.localdate()


def log_event(kind, request=None, actor=None, **meta):
    try:
        from .models import BloodEvent
        BloodEvent.objects.create(request=request, actor=actor, kind=kind[:24],
                                  meta={k: v for k, v in meta.items() if v is not None})
    except Exception as e:
        log.warning("blood: event log failed %s", type(e).__name__)


# ------------------------------------------------------------------ push
def _send_push(user, kind, title_bn, title_en, body_bn, body_en, data, high=False):
    """One visible push. Patched in tests."""
    from . import push
    return push.push_to_user(user, kind, title_bn, title_en, body_bn, body_en,
                             data=data, high_priority=high)


def _inapp(user, title_bn, title_en, body_bn, body_en, meta):
    try:
        from .models import NotifEvent
        NotifEvent.objects.create(user=user, type="family_alert", title_bn=title_bn[:200],
                                  title_en=title_en[:200], body_bn=body_bn, body_en=body_en,
                                  route=ROUTE, meta=dict(meta))
    except Exception as e:
        log.warning("blood: in-app row failed %s", type(e).__name__)


def notify(user, event, tbn, ten, bbn, ben, push_it=True, high=False, kind="family_alert",
           **ids):
    data = {"route": ROUTE, "event": event}
    data.update({k: v for k, v in ids.items() if v is not None})
    _inapp(user, tbn, ten, bbn, ben, data)
    if push_it:
        try:
            return _send_push(user, kind, tbn, ten, bbn, ben, data, high=high) > 0
        except Exception:
            return False
    return False


def _run_bg(fn, *args):
    """Fan-outs run in ONE background thread (sequential sends, never a flood
    in front of SOS / calls). Inline under PUSH_SYNC (tests)."""
    if getattr(settings, "PUSH_SYNC", False):
        fn(*args)
        return

    def run():
        from django.db import close_old_connections, connection
        try:
            close_old_connections()
            fn(*args)
        except Exception as e:
            log.warning("blood: fan-out failed %s", type(e).__name__)
        finally:
            try:
                connection.close()
            except Exception:
                pass

    transaction.on_commit(lambda: threading.Thread(target=run, daemon=True,
                                                   name="blood-fanout").start())


# ------------------------------------------------------------------ donor profile
def get_donor(user):
    from .models import BloodDonor
    return BloodDonor.objects.filter(user=user).first()


def eligibility(d, on_day=None):
    """Eligibility on `on_day` (the list moves forward daily by itself: the
    numbers are computed from the date, nothing is stored)."""
    on_day = on_day or today()
    nxt = BR.next_eligible(d.last_donation, d.sex) if d else None
    last = d.last_donation if d else None
    return {"eligible": nxt is None or nxt <= on_day,
            "next_date": nxt.isoformat() if nxt else None,
            "days_left": max(0, (nxt - on_day).days) if nxt else 0,
            "donated_days_ago": (on_day - last).days if last else None,
            "interval_days": BR.interval_days(d.sex if d else "")}


def donor_status(d, el):
    """available | waiting (inside the minimum interval — NEVER called
    available) | paused (the donor's own pause: sick, travelling)."""
    if not d.available:
        return "paused"
    return "available" if el["eligible"] else "waiting"


def donor_json(d, lang="bn"):
    """The donor's OWN view of their profile."""
    if d is None:
        return {"enabled": False, "consented": False}
    dist = MR.district(d.district)
    out = {"enabled": d.enabled, "consented": bool(d.consent_at),
           "consent_version": d.consent_version, "blood_group": d.blood_group,
           "sex": d.sex, "last_donation": d.last_donation.isoformat() if d.last_donation else None,
           "available": d.available, "district": d.district,
           "district_name": (dist[2] if lang == "bn" else dist[1]) if dist else "",
           "area_text": d.area_text, "has_point": d.lat is not None,
           "phone_public": d.phone_public, "email_public": d.email_public,
           "verified": bool(d.verified_at), "verification": verification_state(d.user)}
    out.update(eligibility(d))
    # finish1 (push-area honesty): requests reach the donor by the area they
    # SAVED (no background location). After DETAILS_STALE_DAYS without any
    # change the app asks "still in <area>?" — one tap keeps it.
    out["helped"] = helped_count(d.user)       # owner final: people helped
    upd = d.updated_at or d.created_at
    out["details_checked"] = upd.date().isoformat() if upd else None
    out["details_stale"] = bool(upd and now() - upd > timedelta(days=DETAILS_STALE_DAYS))
    return out


def verification_state(user):
    from .models import BloodVerification
    v = BloodVerification.objects.filter(user=user).order_by("-id").first()
    return v.state if v else ""


def save_donor(user, body, at=None):
    """Create / update the donor profile. -> (donor, error, fields).
    Turning ON needs consent + group + an area. Turning OFF is never gated."""
    from .models import BloodDonor
    at = at or now()
    d = get_donor(user) or BloodDonor(user=user)
    fields = []
    if "blood_group" in body:
        g = BR.normalise_group(body.get("blood_group"))
        if not g:
            fields.append("blood_group")
        d.blood_group = g or d.blood_group
    if "sex" in body:
        s = str(body.get("sex") or "").strip().lower()[:1]
        d.sex = s if s in ("m", "f") else ""
    if "last_donation" in body:
        ld, ok = BR.clean_last_donation(body.get("last_donation"), today())
        if not ok:
            fields.append("last_donation")
        else:
            if ld != d.last_donation:
                d.reminded_for = None
            d.last_donation = ld
    if "district" in body:
        code = str(body.get("district") or "").strip().lower()
        d.district = code if MR.district(code) else ""
    if "area_text" in body:
        txt = BR.clean_text(body.get("area_text"), 60)
        if MR.looks_like_address(txt) or BR.has_contact(txt):
            fields.append("area_text")
        else:
            d.area_text = txt
    if body.get("clear_point") is True:
        d.lat = d.lng = None
    if body.get("lat") is not None:
        la, ln = MR.coarse(body.get("lat")), MR.coarse(body.get("lng"))
        if MR.in_bangladesh(la, ln):
            d.lat, d.lng = la, ln
            if not d.district:
                d.district = MR.nearest_district(la, ln)
        else:
            fields.append("location")
    for b in ("phone_public", "email_public", "available"):
        if b in body:
            setattr(d, b, body.get(b) is True)
    if fields:
        return None, "invalid", fields
    if body.get("consent") is True:
        d.consent_at, d.consent_version = at, BR.CONSENT_VERSION
    if "enabled" in body:
        want = body.get("enabled") is True
        if want:
            if not d.consent_at or d.consent_version < BR.CONSENT_VERSION:
                return None, "consent_required", []
            if not d.blood_group:
                return None, "invalid", ["blood_group"]
            if not (d.district or d.lat is not None):
                return None, "area_required", []
        d.enabled = want
    was_new = d.pk is None
    d.save()
    if body.get("area_confirmed") is True and not was_new:
        log_event("area_confirmed", None, user)     # finish1: "yes, still here"
    if was_new or "enabled" in body:
        log_event("donor_on" if d.enabled else "donor_off", None, user)
    return d, None, []


def leave(user):
    """Leave the panel: the profile row (group, area, dates, consent) is
    deleted; pending slip photos too. Never flag-gated."""
    from .models import BloodDonor, BloodVerification
    for v in BloodVerification.objects.filter(user=user):
        _delete_slip(v, "donor_left")
        if v.state == "pending":
            v.state = "withdrawn"
        v.save(update_fields=["photo", "state"])
    n = BloodDonor.objects.filter(user=user).delete()[0]
    log_event("donor_left", None, user)
    return n > 0


def mark_donated(user, on_day=None):
    """The donor gave blood today (or on_day): resets the clock."""
    d = get_donor(user)
    if d is None:
        return None
    d.last_donation = on_day or today()
    d.reminded_for = None
    d.save(update_fields=["last_donation", "reminded_for", "updated_at"])
    return d


# ------------------------------------------------------------------ search
def _searches_today(user, at):
    from .models import BloodEvent
    return BloodEvent.objects.filter(actor=user, kind="search",
                                     at__gte=at - timedelta(hours=24)).count()


def accepted_for(donor_user_id, seeker):
    """city-blood-best (privacy): has this donor ACCEPTED one of the
    seeker's requests ("I can donate" / "I donated", not withdrawn)? Only
    then can the seeker see the number the donor chose to show — never in
    a stranger's search, never from a first message."""
    from .models import BloodRecipient
    if seeker is None or donor_user_id is None:
        return False
    return BloodRecipient.objects.filter(user_id=donor_user_id, request__requester=seeker,
                                         response__in=SHARE_DONOR_ANSWERS).exists()


def public_card(d, viewer_area, lang="bn", on_day=None, reveal=False):
    """What another user sees of a donor. Coarse only. [reveal]: the donor
    accepted this viewer's request (accepted_for) — only then the phone /
    e-mail the donor chose to show is included."""
    u = d.user
    dist = MR.district(d.district)
    _ok, km = BR.within(viewer_area, BR.area_of(d.lat, d.lng, d.district), 10 ** 6)
    el = eligibility(d, on_day)
    out = {"id": d.id, "name": BR.first_name(u.name) or ("দাতা" if lang == "bn" else "Donor"),
           "blood_group": d.blood_group, "area_text": d.area_text,
           "district_name": (dist[2] if lang == "bn" else dist[1]) if dist else "",
           "km": BR.shown_km(km) if viewer_area and (d.lat is not None or d.district) else None,
           "eligible": el["eligible"], "next_date": el["next_date"],
           "verified": bool(d.verified_at),
           # owner final 2 Nov: never hidden — status + exact days
           "status": donor_status(d, el), "days_left": el["days_left"],
           "donated_days_ago": el["donated_days_ago"],
           "phone": (u.phone or None) if (reveal and d.phone_public) else None,
           "email": (u.email or None) if (reveal and d.email_public) else None}
    return out


def search(user, params, lang="bn", at=None):
    """-> (rows, error). Listed donors near the viewer, by group."""
    rows, _counts, err = search_full(user, params, lang, at)
    return rows, err


def search_full(user, params, lang="bn", at=None):
    """-> (rows, counts, error)."""
    from .models import BloodDonor
    at = at or now()
    group = BR.normalise_group(params.get("group"))
    radius = BR.clean_radius(params.get("radius"))
    la, ln = MR.coarse(params.get("lat")), MR.coarse(params.get("lng"))
    if not MR.in_bangladesh(la, ln):
        la = ln = None
    code = str(params.get("district") or "").strip().lower()
    me = get_donor(user)
    if la is None and not MR.district(code) and me is not None:
        la, ln, code = me.lat, me.lng, me.district
    viewer = BR.area_of(la, ln, code if MR.district(code) else "")
    if viewer is None:
        return None, None, "area_required"
    # rel-46 (reliability): the daily cap counts DISTINCT searches. The hub
    # re-runs the same search after every reload (back from a request, "I
    # gave blood", a toggle), so a donor or a family in an emergency used to
    # burn the 60/day cap on repeats and then saw "too many searches". The
    # same search again within SEARCH_REPEAT_MIN is free (no new log row).
    compat = params.get("compatible") in ("1", "true", True)
    skey = search_key(group, compat, radius, viewer)
    repeat = _repeat_search(user, skey, at)
    if not repeat and _searches_today(user, at) >= BR.MAX_SEARCH_DAY:
        return None, None, "rate_limited"
    groups = ([group] if params.get("compatible") not in ("1", "true", True) or not group
              else BR.donor_groups_for(group)) if group else list(BR.BLOOD_GROUPS)
    # owner final 2 Nov: NEVER hide a donor — paused + waiting donors are
    # listed with their status (only donors who left / switched off are not)
    qs = (BloodDonor.objects.filter(enabled=True, user__is_active=True,
                                    blood_group__in=groups)
          .filter(_near_q(viewer, radius))                    # speed (row 46)
          .exclude(user=user)
          .exclude(user_id__in=blocked_me_donor_ids(user))   # gap B1
          .select_related("user"))
    on_day = timezone.localtime(at).date()
    rows = []
    for d in qs[:5000]:
        ok, km = BR.within(viewer, BR.area_of(d.lat, d.lng, d.district), radius)
        if not ok:
            continue
        rows.append((d, km or 0.0))
    out = []
    for d, km in rows:
        card = public_card(d, viewer, lang, on_day)
        out.append((sort_key(card, km), card))
    out.sort(key=lambda r: r[0])
    cards = [r[1] for r in out]
    if not repeat:
        log_event("search", None, user, group=group, radius=radius, n=len(cards), key=skey)
    shown = cards[:BR.MAX_LIST]
    # gap B7: "helped N people" on the cards actually shown (bounded list)
    # speed (row 46): ONE query for every card (was one query per card)
    users = {d.id: d.user_id for d, _km in rows}
    helped = helped_counts([users[c["id"]] for c in shown if c["id"] in users])
    for c in shown:
        c["helped"] = helped.get(users.get(c["id"]), 0)
    return shown, list_counts(cards), None


SEARCH_REPEAT_MIN = 10


def search_key(group, compatible, radius, viewer):
    """One search's identity (group, compatible, radius, coarse area)."""
    la, ln, fz = viewer
    return "%s|%d|%s|%.2f,%.2f,%s" % (group or "*", 1 if compatible else 0, radius, la, ln, fz)


def _repeat_search(user, key, at):
    from .models import BloodEvent
    return BloodEvent.objects.filter(actor=user, kind="search", meta__key=key,
                                     at__gte=at - timedelta(minutes=SEARCH_REPEAT_MIN)).exists()


def _near_q(viewer, radius_km):
    """speed (board row 46): a SQL pre-filter that is a SUPERSET of the exact
    rule below (BR.within), so the database hands over only donors who can
    possibly be in range instead of the whole country (and the 5,000-row cap
    can no longer cut nearby donors). A donor with a point must lie inside
    the box of radius + the viewer's fuzz (+1 km margin; degrees measured
    generously). A donor with only a district is kept when that district's
    centre is within reach (its own 20 km fuzz included). The exact
    haversine rule still decides every row."""
    la, ln, fz = viewer
    reach = float(radius_km) + float(fz) + 1.0
    dlat = reach / 110.0            # 1 degree of latitude >= 110.5 km
    cos = math.cos(math.radians(min(89.0, abs(la) + dlat)))
    dlng = reach / (108.0 * max(cos, 0.01))
    codes = [c for c, _en, _bn, dla, dln in MR.DISTRICTS
             if BR.within(viewer, (dla, dln, BR.DISTRICT_FUZZ_KM), radius_km)[0]]
    no_point = Q(lat__isnull=True) | Q(lng__isnull=True)
    return (Q(lat__gte=la - dlat, lat__lte=la + dlat, lng__gte=ln - dlng, lng__lte=ln + dlng)
            | (no_point & Q(district__in=codes)))


def blocked_me_donor_ids(seeker):
    """gap B1 (safety): donors who BLOCKED this person in a thread. They are
    never listed to that person, never pushed for that person's requests,
    and their number is never shown to that person."""
    from .models import BloodThread
    return set(BloodThread.objects.filter(seeker=seeker, blocked_by="donor")
               .values_list("donor_id", flat=True))


STATUS_ORDER = {"available": 0, "waiting": 1, "paused": 2}


def sort_key(card, km):
    """Available now first (nearest first), then waiting donors by days left
    (fewest first, then nearest), then paused donors (nearest first)."""
    st = card.get("status", "available")
    return (STATUS_ORDER.get(st, 3), card.get("days_left", 0) if st == "waiting" else 0,
            km or 0.0, card.get("id", 0))


def list_counts(cards):
    """Header numbers: total / available now / soon (waiting) / paused."""
    c = {"total": len(cards), "available": 0, "soon": 0, "paused": 0}
    for x in cards:
        st = x.get("status")
        if st == "available":
            c["available"] += 1
        elif st == "waiting":
            c["soon"] += 1
        elif st == "paused":
            c["paused"] += 1
    return c



# ------------------------------------------------------------------ requests
def posting_ban_until(user, at):
    from .models import BloodEvent
    e = (BloodEvent.objects.filter(actor=user, kind="poster_banned",
                                   at__gte=at - timedelta(days=BR.POSTING_BAN_DAYS))
         .order_by("-at").first())
    return e.at + timedelta(days=BR.POSTING_BAN_DAYS) if e else None


def create_request(user, body, at=None):
    """-> (request, error, fields)."""
    from .models import BloodRequest
    at = at or now()
    if posting_ban_until(user, at):
        return None, "banned", []
    fields = []
    group = BR.normalise_group(body.get("blood_group"))
    if not group:
        fields.append("blood_group")
    units = BR.clean_units(body.get("units"))
    if units is None:
        fields.append("units")
    hospital = BR.clean_text(body.get("hospital"), 120)
    if len(hospital) < 3 or BR.has_contact(hospital):
        fields.append("hospital")
    area = BR.clean_text(body.get("area_text"), 60)
    if MR.looks_like_address(area) or BR.has_contact(area):
        fields.append("area_text")
    note = BR.clean_text(body.get("note"), 300)
    if BR.has_contact(note):
        fields.append("note")
    nb = None
    try:
        from django.utils.dateparse import parse_datetime
        nb = parse_datetime(str(body.get("needed_by") or ""))
        if nb is not None and timezone.is_naive(nb):
            nb = timezone.make_aware(nb)
    except (TypeError, ValueError):
        nb = None
    if nb is None or nb < at - timedelta(minutes=10) or nb > at + timedelta(hours=BR.MAX_NEEDED_IN_H):
        fields.append("needed_by")
    la, ln = MR.coarse(body.get("lat")), MR.coarse(body.get("lng"))
    if la is not None and not MR.in_bangladesh(la, ln):
        fields.append("location")
    code = str(body.get("district") or "").strip().lower()
    code = code if MR.district(code) else ""
    if fields:
        return None, "invalid", fields
    if la is None and not code:
        return None, "area_required", []
    if la is not None and not code:
        code = MR.nearest_district(la, ln)
    from .models import User
    with transaction.atomic():
        # rel-46: one request at a time per person (a double tap / two
        # parallel retries can no longer both pass the checks below)
        User.objects.select_for_update().filter(pk=user.pk).first()
        # rel-46 (no double submit): the phone resends the SAME request when
        # the answer was lost (slow network, timeout) — same group, bags,
        # hospital and needed-by to the microsecond. That is the request
        # already made: hand it back instead of a second request + a second
        # push to up to MAX_PUSH_PER_REQUEST donors.
        dup = (BloodRequest.objects.filter(
            requester=user, state="active", blood_group=group, units=units, hospital=hospital,
            needed_by=nb, created_at__gte=at - timedelta(minutes=RETRY_SAME_MIN))
            .order_by("-id").first())
        if dup is not None:
            log_event("request_retry", dup, user)
            return dup, None, []
        day = BloodRequest.objects.filter(requester=user, created_at__gte=at - timedelta(hours=24))
        if day.count() >= BR.MAX_REQ_DAY:
            return None, "too_many_requests", []
        if BloodRequest.objects.filter(requester=user, state__in=BloodRequest.LIVE).count() >= BR.MAX_ACTIVE_REQ:
            return None, "too_many_active", []
        r = BloodRequest.objects.create(
            requester=user, blood_group=group, units=units, hospital=hospital, area_text=area,
            district=code, lat=la, lng=ln, radius_km=BR.clean_radius(body.get("radius_km")),
            needed_by=nb, note=note, state="active",
            expires_at=max(nb, at) + timedelta(hours=BR.EXPIRE_AFTER_NEEDED_H))
        log_event("request", r, user, group=group, units=units)
        _run_bg(fan_out, r.id)
    return r, None, []


RETRY_SAME_MIN = 10     # rel-46: an identical resend within this = the same request


def candidates(req, at):
    """[(exact_group, km, donor)] — opted-in, available, eligible by
    needed-by, compatible, within the radius. Sorted exact first, nearest."""
    from .models import BloodDonor
    a = BR.area_of(req.lat, req.lng, req.district)
    if a is None:
        return []
    by_day = timezone.localtime(req.needed_by).date()
    out = []
    for d in (BloodDonor.objects
              .filter(enabled=True, available=True, user__is_active=True,
                      blood_group__in=BR.donor_groups_for(req.blood_group))
              # city-blood-best (speed): the same SQL superset pre-filter as
              # the search — only donors who can possibly be in range leave
              # the database (was: every compatible donor in the country);
              # the exact rule below still decides (tests_blood_bench oracle)
              .filter(_near_q(a, req.radius_km))
              .exclude(user_id=req.requester_id)
              .exclude(user_id__in=blocked_me_donor_ids(req.requester))   # gap B1
              .select_related("user")):
        if not BR.is_eligible(d.last_donation, d.sex, by_day):
            continue
        ok, km = BR.within(a, BR.area_of(d.lat, d.lng, d.district), req.radius_km)
        if ok:
            out.append((d.blood_group == req.blood_group, km or 0.0, d))
    out.sort(key=lambda r: (not r[0], r[1]))
    return out


def _donor_pushes_today(user, at):
    from .models import BloodRecipient
    return BloodRecipient.objects.filter(user=user, pushed_at__gte=at - timedelta(hours=24)).count()


def request_texts(req):
    when = timezone.localtime(req.needed_by).strftime("%H:%M, %d/%m")
    where = req.hospital + ((" (%s)" % req.area_text) if req.area_text else "")
    return ("জরুরি রক্ত দরকার: %s · %d ব্যাগ" % (req.blood_group, req.units),
            "Urgent blood needed: %s · %d bag(s)" % (req.blood_group, req.units),
            "%s — লাগবে %s-এর মধ্যে। আপনি দিতে পারলে খুলে 'আমি দিতে পারব' চাপুন।" % (where, when),
            "%s — needed by %s. If you can donate, open and tap 'I can donate'." % (where, when))


def fan_out(req_id):
    """Recipient rows + pushes. Idempotent (unique rows)."""
    from .models import BloodRecipient, BloodRequest
    req = BloodRequest.objects.filter(pk=req_id, state="active").first()
    if req is None:
        return {"pushed": 0, "listed": 0}
    at = now()
    tbn, ten, bbn, ben = request_texts(req)
    pushed = listed = 0
    for _exact, _km, d in candidates(req, at):
        row, made = BloodRecipient.objects.get_or_create(request=req, user=d.user,
                                                         defaults={"source": "push"})
        if not made:
            continue
        listed += 1
        if pushed >= BR.MAX_PUSH_PER_REQUEST or _donor_pushes_today(d.user, at) >= BR.MAX_PUSH_PER_DONOR_DAY:
            row.source = "list"
            row.save(update_fields=["source"])
            _inapp(d.user, tbn, ten, bbn, ben, {"route": ROUTE, "event": "request",
                                                "request_id": req.id})
            continue
        row.pushed_at = at   # counts toward the daily cap even if FCM is down
        row.save(update_fields=["pushed_at"])
        if notify(d.user, "request", tbn, ten, bbn, ben, high=True, request_id=req.id):
            pushed += 1
    BloodRequest.objects.filter(pk=req.id).update(pushed=req.pushed + pushed,
                                                   listed=req.listed + listed)
    log_event("fan_out", req, pushed=pushed, listed=listed)
    return {"pushed": pushed, "listed": listed}


def role(user, req):
    if req.requester_id == user.id:
        return "requester"
    return "donor"


def can_see(user, req):
    """The requester always; others while the request is active (hidden /
    removed ones only the requester)."""
    return req.requester_id == user.id or req.state in ("active", "fulfilled")


def visible_requests(user, at=None):
    """Active requests a donor can answer: compatible + nearby (or already a
    recipient). Requests I made are listed separately."""
    from .models import BloodRequest
    at = at or now()
    d = get_donor(user)
    base = BloodRequest.objects.filter(state="active", expires_at__gt=at).exclude(requester=user)
    rows = list(base.filter(recipients__user=user).distinct()[:50])
    seen = {r.id for r in rows}
    if d is not None and d.enabled and d.blood_group:
        me = BR.area_of(d.lat, d.lng, d.district)
        for r in base.exclude(id__in=seen)[:500]:
            if not BR.can_donate_to(d.blood_group, r.blood_group):
                continue
            ok, _km = BR.within(BR.area_of(r.lat, r.lng, r.district), me, r.radius_km)
            if ok:
                rows.append(r)
    rows.sort(key=lambda r: r.needed_by)
    return rows[:50]


def respond(req, user, answer, at=None):
    """Donor answer: can | cannot | withdraw | donated. -> error or None."""
    from .models import BloodRecipient
    at = at or now()
    if req.requester_id == user.id:
        return "not_allowed"
    if answer not in ("can", "cannot", "withdraw", "donated"):
        return "invalid"
    d = get_donor(user)
    if answer in ("can", "donated") and (d is None or not d.enabled):
        return "not_donor"
    if answer == "can":
        if req.state != "active" or req.expires_at <= at:
            return "not_active"
        if not BR.can_donate_to(d.blood_group, req.blood_group):
            return "incompatible"
        if not BR.is_eligible(d.last_donation, d.sex, timezone.localtime(req.needed_by).date()):
            return "not_eligible"
    row, _ = BloodRecipient.objects.get_or_create(request=req, user=user,
                                                  defaults={"source": "list"})
    want = "withdrawn" if answer == "withdraw" else answer
    if row.response == want:
        # rel-46 (no double submit): the same answer again (a double tap, a
        # retry after a lost reply) changes nothing — never a second "I can
        # donate" message in the chat or a second high-priority push to the
        # family, never a second clock reset
        return None
    row.response = want
    row.responded_at = at
    row.save(update_fields=["response", "responded_at"])
    log_event("respond", req, user, answer=answer)
    if answer == "can":
        th = thread_for(user, req.requester, req)
        sys_text = "আমি রক্ত দিতে পারব।" if (user.language or "bn") != "en" else "I can donate."
        _post(th, by_donor=True, text=sys_text, at=at, notify_other=False)
        notify(req.requester, "responder",
               "একজন দাতা রাজি", "A donor can help",
               "%s (%s) আপনার অনুরোধে রক্ত দিতে রাজি। অ্যাপে কথা বলুন।" % (BR.first_name(user.name) or "দাতা", d.blood_group),
               "%s (%s) can donate for your request. Talk in the app." % (BR.first_name(user.name) or "A donor", d.blood_group),
               high=True, request_id=req.id, thread_id=th.id)
    if answer == "donated":
        mark_donated(user, timezone.localtime(at).date())
    return None


def responders(req, lang="bn"):
    """What the requester sees: donors who said they can (coarse only)."""
    from .models import BloodThread
    a = BR.area_of(req.lat, req.lng, req.district)
    out = []
    blocked = blocked_me_donor_ids(req.requester)   # gap B1
    for row in (req.recipients.filter(response__in=("can", "donated"))
                .select_related("user").order_by("responded_at")):
        if row.user_id in blocked:
            continue
        d = get_donor(row.user)
        if d is None:
            continue
        # the donor said "I can" / "I donated" on THIS request = accepted
        card = public_card(d, a, lang, reveal=row.response in SHARE_DONOR_ANSWERS)
        th = BloodThread.objects.filter(donor=row.user, seeker=req.requester).first()
        card.update({"response": row.response, "thread_id": th.id if th else None,
                     "responded_at": row.responded_at.isoformat() if row.responded_at else None})
        out.append(card)
    return out


def end_request(req, state, by, at=None):
    """fulfilled | closed | expired | removed. Tells the donors who said
    they can (one push, no details) when blood is found / it is closed."""
    at = at or now()
    if req.state not in req.LIVE:
        return "not_active"
    # rel-46 (race): only ONE caller may end a live request. Two taps / two
    # phones / the hourly sweep racing "blood found" each held a copy that
    # still read "active" and each told every donor again.
    n = type(req).objects.filter(pk=req.pk, state__in=req.LIVE).update(state=state, closed_at=at)
    if n == 0:
        req.refresh_from_db(fields=["state", "closed_at"])
        return "not_active"
    req.state, req.closed_at = state, at
    log_event("end_" + state, req, by if hasattr(by, "pk") else None)
    if state in ("fulfilled", "closed"):
        for row in req.recipients.filter(response="can").select_related("user"):
            notify(row.user, "ended",
                   "রক্তের ব্যবস্থা হয়েছে" if state == "fulfilled" else "অনুরোধ বন্ধ",
                   "Blood arranged" if state == "fulfilled" else "Request closed",
                   "আপনি যে অনুরোধে রাজি হয়েছিলেন, সেটি আর লাগবে না। সাড়া দেওয়ার জন্য ধন্যবাদ।",
                   "The request you answered is no longer needed. Thank you for answering.",
                   request_id=req.id)
    return None


# ------------------------------------------------------------------ thank-you share
# Owner final 2 Nov: the thank-you card is shared only when BOTH sides agree
# (the family + at least one donor who answered "I can" / donated). The card
# never carries a disease or a hospital (blood group + a thank-you only).
SHARE_DONOR_ANSWERS = ("can", "donated")


def helped_counts(user_ids):
    """{user_id: helped count} for many donors in ONE query (same rule as
    helped_count)."""
    from django.db.models import Count
    from .models import BloodRecipient
    ids = [i for i in set(user_ids) if i is not None]
    if not ids:
        return {}
    rows = (BloodRecipient.objects.filter(user_id__in=ids)
            .filter(Q(response="donated") | Q(response="can", request__state="fulfilled"))
            .values("user_id").annotate(n=Count("request_id", distinct=True)))
    return {r["user_id"]: r["n"] for r in rows}


def helped_count(user):
    """Requests this donor helped: said "I donated", or "I can" on a request
    the family then marked "blood found"."""
    from .models import BloodRecipient
    from django.db.models import Q as _Q
    return (BloodRecipient.objects.filter(user=user)
            .filter(_Q(response="donated") | _Q(response="can", request__state="fulfilled"))
            .values("request_id").distinct().count())


def _share_oks(req):
    from .models import BloodEvent
    return set(BloodEvent.objects.filter(request=req, kind="share_ok")
               .values_list("actor_id", flat=True))


def _share_donor_ids(req):
    return set(req.recipients.filter(response__in=SHARE_DONOR_ANSWERS)
               .values_list("user_id", flat=True))


def share_state(req, user):
    if req.state != "fulfilled":
        return {"possible": False}
    oks = _share_oks(req)
    donors = _share_donor_ids(req)
    fam_ok = req.requester_id in oks
    donor_ok = bool(oks & donors)
    mine = user.id == req.requester_id or user.id in donors
    return {"possible": mine, "family_ok": fam_ok, "donor_ok": donor_ok,
            "me_ok": user.id in oks, "can_share": mine and fam_ok and donor_ok,
            "has_donor": bool(donors)}


def share_agree(req, user, at=None):
    """One side says yes to the public thank-you. -> error or None."""
    at = at or now()
    if req.state != "fulfilled":
        return "not_active"
    donors = _share_donor_ids(req)
    if user.id != req.requester_id and user.id not in donors:
        return "not_allowed"
    if user.id in _share_oks(req):
        return None
    log_event("share_ok", req, user)
    if user.id == req.requester_id:
        for row in req.recipients.filter(response__in=SHARE_DONOR_ANSWERS).select_related("user"):
            notify(row.user, "share_ask", "একটা ধন্যবাদ শেয়ার করতে চান?",
                   "Share a thank-you?",
                   "পরিবারটি ধন্যবাদ-কার্ড শেয়ার করতে চায় (নাম, রোগ বা হাসপাতাল ছাড়া)। আপনি রাজি হলে তবেই।",
                   "The family wants to share a thank-you card (no names, illness or hospital). Only if you agree.",
                   request_id=req.id)
    else:
        notify(req.requester, "share_ok", "দাতা রাজি হয়েছেন", "The donor agreed",
               "এখন ধন্যবাদ-কার্ড শেয়ার করতে পারেন।", "You can share the thank-you card now.",
               request_id=req.id)
    return None


def sweep(at=None, limit=300, reminders=True):
    """Hourly (purge_deletions): expire requests + eligibility reminders.
    List GETs call it with reminders=False (expiry only, cheap)."""
    from .models import BloodDonor, BloodRequest
    at = at or now()
    n = 0
    for r in BloodRequest.objects.filter(state__in=BloodRequest.LIVE, expires_at__lte=at)[:limit]:
        if end_request(r, "expired", "system", at) is None:
            n += 1
    if not reminders:
        return n
    day = timezone.localtime(at).date()
    shortest = min(list(BR.INTERVAL_DAYS.values()) + [BR.INTERVAL_DEFAULT])
    for d in (BloodDonor.objects.filter(enabled=True, last_donation__isnull=False,
                                        last_donation__lte=day - timedelta(days=shortest),
                                        last_donation__gte=day - timedelta(days=shortest + 400))
              .select_related("user")[:5000]):
        nxt = BR.next_eligible(d.last_donation, d.sex)
        if nxt and nxt <= day and d.reminded_for != nxt and (day - nxt).days <= 7:
            d.reminded_for = nxt
            d.save(update_fields=["reminded_for"])
            notify(d.user, "eligible", "আপনি আবার রক্ত দিতে পারবেন",
                   "You can donate blood again",
                   "শেষ দানের পর নির্দিষ্ট সময় পার হয়েছে। কাছে কারও রক্ত লাগলে আপনি সাহায্য করতে পারবেন।",
                   "Enough time has passed since your last donation. You can help when someone nearby needs blood.",
                   kind="reminder")
    return n


# ------------------------------------------------------------------ reports + admin
def report(req, user, reason, note, at=None):
    from .models import BloodReport
    at = at or now()
    if req.requester_id == user.id:
        return "not_allowed", False
    if reason not in BR.REPORT_REASONS:
        reason = "other"
    if BloodReport.objects.filter(reporter=user, created_at__gte=at - timedelta(days=1)).count() >= BR.MAX_REPORTS_DAY:
        return "rate_limited", False
    if BloodReport.objects.filter(request=req, reporter=user).exists():
        return "already", False
    joined = getattr(user, "date_joined", None)
    young = bool(joined and at - joined < timedelta(days=BR.REPORTER_MIN_AGE_DAYS))
    BloodReport.objects.create(request=req, reporter=user, reason=reason,
                               note=BR.clean_text(note, 300), counted=not young)
    log_event("reported", req, user, reason=reason, counted=not young)
    n = BloodReport.objects.filter(request=req, counted=True, status="open").count()
    if req.state == "active" and n >= BR.REPORT_HIDE_N:
        req.hidden_from, req.state = "active", "hidden"
        req.save(update_fields=["state", "hidden_from"])
        log_event("auto_hidden", req, reports=n)
        notify(req.requester, "hidden", "অনুরোধ পর্যালোচনায়", "Request under review",
               "কয়েকজন রিপোর্ট করায় অনুরোধটি সাময়িকভাবে লুকানো — দ্রুত পর্যালোচনা হবে।",
               "Several people reported it, so it is hidden while we review it.",
               request_id=req.id)
        return "ok", True
    return "ok", False


def admin_action(req, action, owner, at=None):
    from .models import BloodReport
    at = at or now()
    if action == "hide" and req.state == "active":
        req.hidden_from, req.state = "active", "hidden"
        req.save(update_fields=["state", "hidden_from"])
    elif action == "restore" and req.state == "hidden":
        req.state = "active"
        req.save(update_fields=["state"])
        BloodReport.objects.filter(request=req, status="open").update(status="dismissed")
    elif action in ("remove", "remove_ban") and req.state in req.LIVE:
        end_request(req, "removed", owner, at)
        BloodReport.objects.filter(request=req, status="open").update(status="upheld")
        if action == "remove_ban":
            log_event("poster_banned", req, req.requester, days=BR.POSTING_BAN_DAYS)
    elif action == "close" and req.state in req.LIVE:
        end_request(req, "closed", owner, at)
    else:
        return "invalid"
    log_event("admin_" + action, req, owner)
    return None


# ------------------------------------------------------------------ verification
def submit_slip(user, raw_b64):
    """-> (verification, error)."""
    from .models import BloodVerification
    d = get_donor(user)
    if d is None or not d.enabled:
        return None, "not_donor"
    if d.verified_at:
        return None, "already_verified"
    if BloodVerification.objects.filter(user=user, state="pending").exists():
        return None, "already_pending"
    try:
        data = base64.b64decode(str(raw_b64 or ""), validate=True)
    except (binascii.Error, ValueError):
        return None, "bad_photo"
    if not data or len(data) > BR.PHOTO_MAX_BYTES:
        return None, "bad_photo"
    try:
        from PIL import Image, ImageOps
        im = ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB")
        im.thumbnail((BR.PHOTO_MAX_SIDE, BR.PHOTO_MAX_SIDE))
        out = io.BytesIO()
        im.save(out, "JPEG", quality=85)    # no exif -> no GPS / metadata
    except Exception:
        return None, "bad_photo"
    v = BloodVerification(user=user, state="pending")
    v.photo.save("%s.jpg" % secrets.token_hex(16), ContentFile(out.getvalue()), save=False)
    v.save()
    log_event("slip_sent", None, user, v=v.id)
    return v, None


def _delete_slip(v, why):
    if not v.photo:
        return False
    try:
        v.photo.delete(save=False)
    except Exception as e:
        log.warning("blood: slip delete failed %s", type(e).__name__)
    v.photo = ""
    log_event("slip_deleted", None, v.user, v=v.id, why=why)
    return True


def review_slip(v, approve, owner, note="", at=None):
    """Owner Admin: approve -> badge; reject -> no badge. The photo FILE is
    deleted either way."""
    from .models import BloodDonor
    at = at or now()
    if v.state != "pending":
        return "invalid"
    v.state = "approved" if approve else "rejected"
    v.note = BR.clean_text(note, 200)
    v.reviewed_at, v.reviewed_by = at, owner
    _delete_slip(v, "reviewed")
    v.save(update_fields=["state", "note", "reviewed_at", "reviewed_by", "photo"])
    if approve:
        BloodDonor.objects.filter(user=v.user).update(verified_at=at)
    log_event("slip_" + v.state, None, owner, v=v.id, donor=v.user_id)
    notify(v.user, "verify", "রক্তদাতা যাচাই", "Donor verification",
           "আপনার রক্তদানের স্লিপ যাচাই হয়েছে — 'যাচাই করা দাতা' ব্যাজ চালু। ছবিটি মুছে ফেলা হয়েছে।"
           if approve else "স্লিপ দিয়ে যাচাই করা গেল না। ছবিটি মুছে ফেলা হয়েছে; চাইলে আরেকটি পরিষ্কার ছবি দিন।",
           "Your donation slip was checked — the verified donor badge is on. The photo was deleted."
           if approve else "We could not verify the slip. The photo was deleted; you may send a clearer one.",
           push_it=True, kind="reminder")
    return None


# ------------------------------------------------------------------ threads
def thread_for(donor_user, seeker_user, req=None):
    from .models import BloodThread
    th, made = BloodThread.objects.get_or_create(donor=donor_user, seeker=seeker_user,
                                                 defaults={"request": req})
    if not made and req is not None and th.request_id != req.id:
        th.request = req
        th.save(update_fields=["request"])
    return th


def side(th, user):
    if th.donor_id == user.id:
        return "donor"
    if th.seeker_id == user.id:
        return "seeker"
    return None


def _post(th, by_donor, text, at, notify_other=True):
    from .models import BloodMessage
    BloodMessage.objects.create(thread=th, by_donor=by_donor, text=text, at=at)
    th.last_at = at
    if by_donor:
        th.seeker_unread += 1
    else:
        th.donor_unread += 1
    th.save(update_fields=["last_at", "seeker_unread", "donor_unread"])
    if notify_other:
        other = th.seeker if by_donor else th.donor
        notify(other, "message", "রক্তদাতা প্যানেলে নতুন বার্তা", "New message in Blood donors",
               "অ্যাপে খুলে উত্তর দিন।", "Open the app to reply.", kind="reminder",
               thread_id=th.id)


def start_thread(seeker, donor_profile, text, at=None):
    """A seeker writes to a listed donor. -> (thread, error)."""
    from .models import BloodThread
    at = at or now()
    if donor_profile.user_id == seeker.id:
        return None, "not_allowed"
    if not (donor_profile.enabled and donor_profile.available):
        return None, "not_available"
    text = BR.clean_text(text, 600)
    if len(text) < 2:
        return None, "invalid"
    th = BloodThread.objects.filter(donor=donor_profile.user, seeker=seeker).first()
    if th is None:
        if BloodThread.objects.filter(seeker=seeker, created_at__gte=at - timedelta(days=1)).count() >= BR.MAX_NEW_THREADS_DAY:
            return None, "rate_limited"
        th = thread_for(donor_profile.user, seeker)
    err = send(th, seeker, text, at)
    return (None, err) if err else (th, None)


def send(th, user, text, at=None):
    at = at or now()
    s = side(th, user)
    if s is None:
        return "not_allowed"
    if th.blocked_by:
        return "blocked"
    text = BR.clean_text(text, 600)
    if len(text) < 1:
        return "invalid"
    mine = th.messages.filter(by_donor=(s == "donor"))
    last = mine.order_by("-id").first()
    if last is not None and last.text == text and last.at >= at - timedelta(seconds=RESEND_SAME_S):
        # rel-46 (no double submit): the phone resent the same text after a
        # lost answer — it is already in the chat; no copy, no second push
        return None
    if mine.filter(at__gte=at - timedelta(days=1)).count() >= BR.MAX_MSGS_DAY:
        return "rate_limited"
    _post(th, s == "donor", text, at)
    return None


RESEND_SAME_S = 60      # rel-46: the same text from the same side within this = one message


def thread_json(th, user, lang="bn"):
    s = side(th, user)
    other = th.seeker if s == "donor" else th.donor
    d = get_donor(th.donor)
    return {"id": th.id, "side": s,
            "other_name": BR.first_name(other.name) or ("ব্যবহারকারী" if lang == "bn" else "User"),
            "blood_group": d.blood_group if d else "",
            "verified": bool(d and d.verified_at),
            "request_id": th.request_id, "last_at": th.last_at.isoformat(),
            "unread": th.donor_unread if s == "donor" else th.seeker_unread,
            "blocked": bool(th.blocked_by), "blocked_by_me": th.blocked_by == s,
            "circle_ask": th.circle_ask,
            # gap B1: a donor who blocked this seeker never shows the number;
            # city-blood-best: and only after the donor accepted a request
            # of this seeker (a first message never reveals it)
            "phone": (th.donor.phone or None)
            if (s == "seeker" and d and d.phone_public and th.blocked_by != "donor"
                and accepted_for(th.donor_id, th.seeker)) else None}


def mark_read(th, user):
    s = side(th, user)
    f = "donor_unread" if s == "donor" else "seeker_unread"
    if getattr(th, f):
        setattr(th, f, 0)
        th.save(update_fields=[f])


def block(th, user, on=True):
    s = side(th, user)
    if s is None:
        return "not_allowed"
    if on:
        th.blocked_by = s
    elif th.blocked_by == s:
        th.blocked_by = ""
    th.save(update_fields=["blocked_by"])
    log_event("thread_block" if on else "thread_unblock", th.request, user, thread=th.id)
    return None


def circle(th, user, action):
    """My Circle by REQUEST only: the seeker asks; the DONOR accepts or
    declines. Accept returns the seeker's user id — the donor's app then
    sends a normal My Circle request (existing limits, the seeker accepts).
    -> (error, extra)."""
    s = side(th, user)
    if s is None:
        return "not_allowed", {}
    if th.blocked_by:
        return "blocked", {}
    if action == "ask":
        if s != "seeker":
            return "not_allowed", {}
        if th.circle_ask in ("asked", "accepted", "declined"):
            return ("already" if th.circle_ask != "declined" else "declined"), {}
        th.circle_ask = "asked"
        th.save(update_fields=["circle_ask"])
        notify(th.donor, "circle_ask", "My Circle-এ যুক্ত হওয়ার অনুরোধ", "Request to join My Circle",
               "যিনি রক্ত খুঁজছেন তিনি আপনাকে My Circle-এ যুক্ত করতে চান। আপনি রাজি হলে তবেই হবে।",
               "The person looking for blood wants to add you to My Circle. Only if you agree.",
               kind="reminder", thread_id=th.id)
        return None, {}
    if action in ("accept", "decline"):
        if s != "donor" or th.circle_ask != "asked":
            return "not_allowed", {}
        th.circle_ask = "accepted" if action == "accept" else "declined"
        th.save(update_fields=["circle_ask"])
        log_event("circle_" + action, th.request, user, thread=th.id)
        return None, ({"circle_to_user_id": th.seeker_id} if action == "accept" else {})
    return "invalid", {}


def my_threads(user):
    from .models import BloodThread
    return (BloodThread.objects.filter(Q(donor=user) | Q(seeker=user))
            .select_related("donor", "seeker").order_by("-last_at")[:100])


# ------------------------------------------------------------------ banks
def banks(lang="bn", district="", q="", lat=None, lng=None):
    """Official / verified list only (finish1: imported by the owner from a
    published, dated source — core/blood_banks.py). Empty + source_pending
    until then; never an invented entry. Filters: district code, free text
    (name / area / address); nearest first when the phone sends a coarse
    point, else by district then name."""
    from . import blood_banks as BB
    data = BB.load()
    src = data["source"]
    if not src:
        return {"banks": [], "source": None, "source_pending": True,
                "districts": [], "total": 0}
    rows = data["banks"]
    have = sorted({r.get("district") for r in rows if r.get("district")})
    code = str(district or "").strip().lower()
    if code and MR.district(code):
        rows = [r for r in rows if r.get("district") == code]
    needle = str(q or "").strip().lower()[:60]
    if needle:
        rows = [r for r in rows if needle in " ".join(
            str(r.get(k) or "") for k in ("name", "area", "address")).lower()]
    la, ln = MR.coarse(lat), MR.coarse(lng)
    out = []
    for r in rows:
        d = MR.district(r.get("district"))
        row = dict(r, district_name=(d[2] if lang == "bn" else d[1]) if d else "")
        if la is not None and ln is not None:
            p = (r.get("lat"), r.get("lng")) if r.get("lat") is not None else (
                MR.district_point(r.get("district")) or (None, None))
            if p[0] is not None:
                row["km"] = round(MR.haversine_km(la, ln, p[0], p[1]), 1)
                row["km_from_district"] = r.get("lat") is None
        out.append(row)
    if la is not None and ln is not None:
        out.sort(key=lambda r: (r.get("km") is None, r.get("km") or 0, r["name"].lower()))
    else:
        out.sort(key=lambda r: (r.get("district_name") or "", r["name"].lower()))
    names = []
    for c in have:
        d = MR.district(c)
        if d:
            names.append({"code": c, "name": d[2] if lang == "bn" else d[1]})
    return {"banks": out[:BR.MAX_LIST * 3], "source": src, "source_pending": False,
            "districts": names, "total": len(out)}


# ------------------------------------------------- ownerfix: My saved donors
# Owner 3 Nov: the old personal registry is gone from the app; its rows live
# here as the user's PRIVATE "My saved donors" list inside the one panel.

def sync_legacy(user, on_day=None):
    """Copy every old registry row of `user` not copied yet (idempotent: one
    BloodSavedDonor per legacy_item_id). The old rows are KEPT (a later
    cleanup removes them). -> number of rows copied now."""
    from .models import BloodSavedDonor, PaCollectionItem
    on_day = on_day or today()
    done = set(BloodSavedDonor.objects.filter(owner=user, legacy_item_id__isnull=False)
               .values_list("legacy_item_id", flat=True))
    n = 0
    for it in PaCollectionItem.objects.filter(user=user, collection=BR.LEGACY_COLLECTION):
        if it.id in done:
            continue
        BloodSavedDonor.objects.get_or_create(
            owner=user, legacy_item_id=it.id,
            defaults=BR.legacy_to_saved(it.data, on_day))
        n += 1
    return n


def saved_json(s, on_day=None):
    on_day = on_day or today()
    out = {"id": s.id, "name": s.name, "blood_group": s.blood_group,
           "area_text": s.area_text, "phone": s.phone or None,
           "available": s.available,
           "last_donation": s.last_donation.isoformat() if s.last_donation else None,
           "note": s.note, "from_old_list": s.legacy_item_id is not None}
    out.update(BR.saved_status(s.available, s.last_donation, on_day))
    return out


def saved_list(user, on_day=None):
    """-> (rows, counts). Never hides anyone: available first, waiting by days
    left, paused last — the same header numbers as the panel list."""
    from .models import BloodSavedDonor
    on_day = on_day or today()
    try:
        sync_legacy(user, on_day)
    except Exception as e:                       # never block the list
        log.warning("blood saved sync failed: %s", e)
    rows = [saved_json(s, on_day) for s in BloodSavedDonor.objects.filter(owner=user)]
    rows.sort(key=BR.saved_sort_key)
    return rows, list_counts(rows)


def save_saved(user, body, pk=None):
    """Create / update one saved donor. -> (row|None, error, fields)."""
    from .models import BloodSavedDonor
    s = None
    if pk is not None:
        s = BloodSavedDonor.objects.filter(owner=user, pk=pk).first()
        if s is None:
            return None, "not_found", []
    elif BloodSavedDonor.objects.filter(owner=user).count() >= BR.SAVED_MAX:
        return None, "too_many", []
    name = BR.clean_text(body.get("name", s.name if s else ""), 80)
    group = BR.normalise_group(body.get("blood_group", s.blood_group if s else ""))
    bad = []
    if not name:
        bad.append("name")
    if not group:
        bad.append("blood_group")
    last = s.last_donation if s else None
    if "last_donation" in body:
        last, ok = BR.clean_last_donation(body.get("last_donation"), today())
        if not ok:
            bad.append("last_donation")
    if bad:
        return None, "invalid", bad
    s = s or BloodSavedDonor(owner=user)
    s.name, s.blood_group, s.last_donation = name, group, last
    if "area_text" in body:
        s.area_text = BR.clean_text(body.get("area_text"), 60)
    if "phone" in body:
        s.phone = BR._digits_only(body.get("phone"))
    if "available" in body:
        s.available = body.get("available") not in (False, "false", "0", 0)
    if "note" in body:
        s.note = BR.clean_text(body.get("note"), 200)
    s.save()
    return s, "", []


def delete_saved(user, pk):
    """Delete one saved donor. A row copied from the old list also removes
    its old source row, so the lazy re-sync never brings it back."""
    from .models import BloodSavedDonor, PaCollectionItem
    s = BloodSavedDonor.objects.filter(owner=user, pk=pk).first()
    if s is None:
        return False
    if s.legacy_item_id is not None:
        PaCollectionItem.objects.filter(user=user, collection=BR.LEGACY_COLLECTION,
                                        pk=s.legacy_item_id).delete()
    s.delete()
    return True
