"""vision-5 (24 Dec, VISION_GAP_24DEC N-5 — deadline Jan 2027): the OFFICIAL
Ramadan start (and Eid-ul-Fitr) date the OWNER types in Owner Admin on the day
Bangladesh's National Moon Sighting Committee announces it.

Stored in core.models.WorldAdminValue (no migration; every edit audited by the
Owner Admin view):
    "ramadan:start"  effective_date = 1 Ramadan (the first fast)
    "ramadan:eid"    effective_date = Eid-ul-Fitr (optional; Ramadan's last
                     fast is the day before)
    note             = the owner's short source line (committee announcement)
    "ramadan:pushed" = the evening-before push progress (value = last user id
                     done, note = the start date it was for) — see eve_push.

``info(today)`` is what /ramadan/times and /ramadan/month serve as
``approx_ramadan`` (key kept for old app builds): the official dates with
``approximate: False, official: True`` while they are current, else the
tabular estimate (core.logic.ramadan.approx_next_ramadan) with
``approximate: True, official: False`` — the safe fallback when the owner has
not set a date (or set one for a past year). The estimate's ``basis`` is
"tabular" (arithmetic Hijri calendar) or, once the owner switched on Islamic
Foundation's published timetable (core.ramadan_table), "ifb_calendar" — the
dates that timetable assumes, still labelled approximate.
"""
import logging
from datetime import timedelta

from django.utils import timezone

from .logic import ramadan as R

log = logging.getLogger(__name__)

KEY_START = "ramadan:start"
KEY_EID = "ramadan:eid"
KEY_PUSHED = "ramadan:pushed"
SOURCE = "National Moon Sighting Committee (Islamic Foundation Bangladesh)"
# Ramadan is 29 or 30 days: Eid is the 30th or 31st day after 1 Ramadan.
EID_AFTER_DAYS = (29, 30)
# a start older than this is a past year: ignored (fallback to the estimate)
MAX_DAYS_AFTER_START = 31
# a start more than this far ahead is a typo (the committee announces 1 day ahead)
MAX_DAYS_AHEAD = 400
# the evening-before push: from 16:00 Dhaka until the quiet hours begin
PUSH_FROM_HOUR = 16
PUSH_BATCH = 500


def stored():
    """-> {"start": date|None, "eid": date|None, "note": str, "updated_at"}."""
    from .models import WorldAdminValue
    rows = {r.key: r for r in WorldAdminValue.objects.filter(key__in=(KEY_START, KEY_EID))}
    s, e = rows.get(KEY_START), rows.get(KEY_EID)
    return {"start": s.effective_date if s else None,
            "eid": e.effective_date if e else None,
            "note": (s.note if s else "") or "",
            "updated_at": s.updated_at if s else None}


def validate(start, eid, today=None):
    """Owner Admin input check -> list of problem keys (empty = ok)."""
    today = today or timezone.localdate()
    problems = []
    if start is None:
        if eid is not None:
            problems.append("ramadan_need_start")
        return problems
    if start < today - timedelta(days=MAX_DAYS_AFTER_START):
        problems.append("ramadan_past")
    if start > today + timedelta(days=MAX_DAYS_AHEAD):
        problems.append("ramadan_too_far")
    if eid is not None and (eid - start).days not in EID_AFTER_DAYS:
        problems.append("ramadan_eid_range")
    return problems


def save(owner, start, eid, note=""):
    """Owner Admin edit (None clears). -> (before, after) for the audit."""
    from .models import WorldAdminValue
    before = stored()
    for key, d in ((KEY_START, start), (KEY_EID, eid if start else None)):
        row, _ = WorldAdminValue.objects.get_or_create(key=key)
        row.effective_date = d
        row.value = None
        row.note = (note or "").strip()[:200] if (d and key == KEY_START) else ""
        row.updated_by = owner
        row.save()
    after = stored()

    def js(x):
        return {"start": x["start"].isoformat() if x["start"] else None,
                "eid": x["eid"].isoformat() if x["eid"] else None, "note": x["note"]}
    return js(before), js(after)


def _official(today):
    st = stored()
    start, eid = st["start"], st["eid"]
    if start is None:
        return None
    if eid is not None and (eid - start).days not in EID_AFTER_DAYS:
        eid = None   # inconsistent pair: trust only the start
    end = (eid - timedelta(days=1)) if eid else (start + timedelta(days=R.RAMADAN_MAX_DAYS - 1))
    if today > end or start > today + timedelta(days=MAX_DAYS_AHEAD):
        return None  # a past year (or a typo far ahead): the estimate is safer
    return {"hijri_year": R.hijri_tabular(start + timedelta(days=14))[0],
            "start": start.isoformat(), "end": end.isoformat(),
            "eid": eid.isoformat() if eid else None,
            "days": (end - start).days + 1,
            "approximate": False, "official": True,
            "in_ramadan": start <= today <= end,
            "source": SOURCE, "note": st["note"],
            "confirm_with": "National Moon Sighting Committee (Islamic Foundation)"}


def info(today=None):
    """The dates every Ramadan feature uses (see module doc). Never raises:
    a broken read falls back to the estimate."""
    today = today or timezone.localdate()
    try:
        off = _official(today)
    except Exception:  # noqa: BLE001 — the estimate is always there
        log.warning("ramadan_official: read failed", exc_info=True)
        off = None
    if off is not None:
        return off
    out = dict(R.approx_next_ramadan(today))
    out["official"] = False
    out["basis"] = "tabular"
    # new-5 (Ramadan 2027): once the owner switched on Islamic Foundation's published
    # timetable, ITS assumed dates (2027: 9 Feb - 10 Mar, "subject to moon
    # sighting") are a better estimate than the arithmetic calendar — still
    # approximate until the committee's announcement is typed in.
    try:
        from . import ramadan_table as RT
        exp = RT.expected_dates(today)
    except Exception:  # noqa: BLE001
        log.warning("ramadan_official: expected dates read failed", exc_info=True)
        exp = None
    if exp is not None:
        out.update(start=exp["start"].isoformat(), end=exp["end"].isoformat(),
                   in_ramadan=exp["start"] <= today <= exp["end"],
                   basis="ifb_calendar", expected_source=exp["source"],
                   expected_published=exp["published"])
    return out


def season(today=None):
    """"ramadan" during OFFICIAL Ramadan, "eid" on the official Eid day, else
    None — never from the estimate (a wrong Eid greeting is worse than none)."""
    today = today or timezone.localdate()
    try:
        st = stored()
    except Exception:  # noqa: BLE001
        return None
    off = info(today)
    if off.get("official") and off.get("in_ramadan"):
        return "ramadan"
    if st["eid"] is not None and st["start"] is not None and st["eid"] == today \
            and (st["eid"] - st["start"]).days in EID_AFTER_DAYS:
        return "eid"
    return None


# ------------------------------------------------------------ the push
EVE_TITLE = ("কাল থেকে রমজান শুরু", "Ramadan starts tomorrow")


def eve_text(start):
    bn = ("জাতীয় চাঁদ দেখা কমিটির ঘোষণা: আজ রাতে প্রথম সেহরি। আপনার জেলার সেহরি ও "
          "ইফতারের সময় দেখতে চাপুন।")
    en = ("The National Moon Sighting Committee has announced it: the first sehri is "
          "tonight. Tap to see sehri and iftar times for your district.")
    return bn, en


def _quiet_start_min():
    from .logic import msg_guard as MG
    return MG.quiet_window()[0]


def eve_due(now=None):
    """-> the official start date when NOW is the evening before it (16:00 Dhaka
    until the quiet hours begin), else None."""
    now = timezone.localtime(now or timezone.now())
    st = stored()
    start = st["start"]
    if start is None or now.date() != start - timedelta(days=1):
        return None
    mins = now.hour * 60 + now.minute
    if mins < PUSH_FROM_HOUR * 60 or mins >= _quiet_start_min():
        return None
    return start


def eve_push(now=None, sender=None):
    """Send "Ramadan starts tomorrow" ONCE per official start to every user
    whose Ramadan feature is on (APK and Play) and who has a push token.
    Resumable: progress lives in WorldAdminValue "ramadan:pushed". Quiet hours
    respected (nothing outside the window); the push module's daily
    notification budget still applies. -> number of users pushed."""
    from .models import Device, User, WorldAdminValue
    from . import feature_flags as FF
    start = eve_due(now)
    if start is None:
        return 0
    prog, _ = WorldAdminValue.objects.get_or_create(key=KEY_PUSHED)
    if prog.note != start.isoformat():
        prog.note, prog.value, prog.effective_date = start.isoformat(), 0, None
        prog.save()
    if prog.effective_date == start:
        return 0     # finished for this start
    if sender is None:
        from .push import push_to_user as sender
    last = int(prog.value or 0)
    ids = list(Device.objects.exclude(push_token="").filter(user_id__gt=last)
               .order_by("user_id").values_list("user_id", flat=True).distinct()[:PUSH_BATCH])
    ids = sorted(set(ids))
    bn, en = eve_text(start)
    sent = 0
    for u in User.objects.filter(id__in=ids).order_by("id"):
        try:
            if FF.is_on("ramadan", u, False) and FF.is_on("ramadan", u, True):
                if sender(u, "reminder", EVE_TITLE[0], EVE_TITLE[1], bn, en,
                          data={"route": "ramadan", "ramadan_start": start.isoformat()}):
                    sent += 1
        except Exception:  # noqa: BLE001 — one bad user never stops the rest
            log.warning("ramadan_official: eve push failed for one user", exc_info=True)
    if ids:
        prog.value = ids[-1]
    if len(ids) < PUSH_BATCH:
        prog.effective_date = start   # done for this start
    prog.save()
    return sent

