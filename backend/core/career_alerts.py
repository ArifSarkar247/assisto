"""mock07 (owner mockup 07_job_alerts; board row 27, flag career_plus):
JOB ALERTS — a saved Job Hunter search tells the user when NEW jobs appear.

Before: a saved search (`career/searches`, a generic collection row
{q, loc, saved_at}) only re-ran when the user opened it. Now the server
checks the searches the user switched ON, on a schedule, and pushes
"3 new accountant jobs, Dhaka" once.

  * SOURCES: exactly the Job Hunter's approved sources (career_service.search:
    Careerjet partner API, ReliefWeb with the owner's appname, the user's own
    Greenhouse / Lever / RSS boards). Plain career-page links are never read.
  * SCHEDULE: "daily" = the first run at/after 09:00 Dhaka each day;
    "weekly" = Friday 09:00 Dhaka. The cron runs hourly (ops_health JOBS
    "career_alerts_tick"); a search is checked at most once per slot.
  * FIRST CHECK = BASELINE: what is listed when the alert is switched on is
    only remembered, never pushed (no "50 new jobs" on day one). Jobs whose
    published date is older than the alert are never "new" either.
  * DEDUPE: every job's key (sha1 of its link) is remembered per search on
    the server (STATE rows — NOT a client-writable collection), so a job
    notifies once, even when it shows up again later or on another source.
  * RATE LIMITS: max 5 alerts ON per user, max 300 searches per run, max 3
    job pushes per user per Dhaka day (+ the app-wide notif budget), one run
    at a time (cache lock + flock), source reads cached (30 min / 6 h).
  * QUIET HOURS (user switch, default ON): 22:00-08:00 Dhaka nothing is
    checked or pushed; the search stays due and goes out at 08:00+.
  * PRIVACY: every read is filtered by the owner; another user's searches,
    state and pushes never mix (tests_mock07_20.py).
"""
import hashlib
import logging
from datetime import date, datetime, timedelta
from datetime import timezone as dt_timezone

from django.utils import timezone

log = logging.getLogger(__name__)

SEARCHES = "career/searches"
STATE = "career/alert_state"      # server-only (not in GENERIC_COLLECTIONS)
PREFS = "career/alert_prefs"      # server-only; set through career/alerts/prefs
FREQS = ("daily", "weekly")
MAX_ACTIVE_ALERTS = 5
MAX_SEARCHES = 20
MAX_CHECKS_PER_RUN = 300
MAX_PUSHES_PER_USER_DAY = 3
SEEN_CAP = 500
RUN_HOUR = 9                      # 09:00 Dhaka
WEEKLY_DAY = 4                    # Friday (Monday = 0)
QUIET_FROM, QUIET_TO = 22, 8      # 22:00-08:00 Dhaka
LOCK_KEY = "career:alerts:run"
LOCK_S = 50 * 60
PUSH_KIND = "job_alert"
DHAKA = dt_timezone(timedelta(hours=6))   # Bangladesh: UTC+6, no DST

BN_DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")
BN_MONTHS = ("জানুয়ারি", "ফেব্রুয়ারি", "মার্চ", "এপ্রিল", "মে", "জুন", "জুলাই",
             "আগস্ট", "সেপ্টেম্বর", "অক্টোবর", "নভেম্বর", "ডিসেম্বর")
EN_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def bn_digits(v):
    return str(v).translate(BN_DIGITS)


def local(now):
    return now.astimezone(DHAKA)


def slot_for(freq, now):
    """The latest scheduled check time <= now (aware, UTC-comparable)."""
    lt = local(now)
    s = lt.replace(hour=RUN_HOUR, minute=0, second=0, microsecond=0)
    if freq == "weekly":
        s -= timedelta(days=(lt.weekday() - WEEKLY_DAY) % 7)
        if s > lt:
            s -= timedelta(days=7)
    elif s > lt:
        s -= timedelta(days=1)
    return s


def in_quiet(now):
    h = local(now).hour
    return h >= QUIET_FROM or h < QUIET_TO


def job_key(job):
    raw = (job.get("url") or "") or ("%s|%s" % (job.get("title", ""), job.get("company", "")))
    return hashlib.sha1(raw.strip().lower().encode("utf-8")).hexdigest()[:16]


def _parse_dt(s):
    try:
        d = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=dt_timezone.utc)
    except (TypeError, ValueError):
        return None


def _parse_day(s):
    try:
        return date.fromisoformat(str(s or "")[:10])
    except ValueError:
        return None


def is_old(job, since):
    """True when the source says the job was published well before the
    alert existed (so it is not "new" — e.g. a board the user added later)."""
    d = _parse_day(job.get("posted"))
    return d is not None and since is not None and d < local(since).date() - timedelta(days=1)


# ------------------------------------------------------------------ rows
def _items(user, collection):
    from .models import PaCollectionItem
    return PaCollectionItem.objects.filter(user=user, collection=collection)


def searches(user):
    return list(_items(user, SEARCHES).order_by("id")[:MAX_SEARCHES])


def states(user):
    out = {}
    for it in _items(user, STATE).order_by("id"):
        sid = (it.data or {}).get("search_id")
        if isinstance(sid, int) and sid not in out:
            out[sid] = it
    return out


def _prefs_row(user, create=False):
    from .models import PaCollectionItem
    it = _items(user, PREFS).order_by("id").first()
    if it is None and create:
        it = PaCollectionItem.objects.create(user=user, collection=PREFS, data={})
    return it


def prefs(user):
    it = _prefs_row(user)
    d = dict(it.data or {}) if it is not None else {}
    return {"deadline_remind": d.get("deadline_remind", True) is not False,
            "quiet": d.get("quiet", True) is not False}


def set_prefs(user, data):
    it = _prefs_row(user, create=True)
    d = dict(it.data or {})
    for k in ("deadline_remind", "quiet"):
        if k in data and isinstance(data[k], bool):
            d[k] = data[k]
    it.data = d
    it.save(update_fields=["data", "updated_at"])
    return prefs(user)


def _active_count(user, exclude_id=None):
    return sum(1 for s in searches(user)
               if (s.data or {}).get("alert") is True and s.id != exclude_id)


def _public(item, st, now):
    d = item.data or {}
    sd = (st.data if st is not None else None) or {}
    last_new_at = sd.get("last_new_at") or ""
    lna = _parse_dt(last_new_at)
    return {"id": item.id, "q": d.get("q", ""), "loc": d.get("loc", ""),
            "alert": d.get("alert") is True,
            "freq": d.get("freq") if d.get("freq") in FREQS else "daily",
            "last_checked": sd.get("last_checked") or "",
            "last_ok": sd.get("last_ok", True) is not False,
            "last_new": int(sd.get("last_new") or 0),
            "last_new_at": last_new_at,
            "new_today": int(sd.get("last_new") or 0)
            if lna is not None and local(lna).date() == local(now).date() else 0}


def list_alerts(user, now=None):
    now = now or timezone.now()
    st = states(user)
    return {"searches": [_public(s, st.get(s.id), now) for s in searches(user)],
            "prefs": prefs(user),
            "limits": {"active": MAX_ACTIVE_ALERTS, "searches": MAX_SEARCHES,
                       "pushes_per_day": MAX_PUSHES_PER_USER_DAY},
            "schedule": {"hour": RUN_HOUR, "weekly_day": WEEKLY_DAY,
                         "quiet_from": QUIET_FROM, "quiet_to": QUIET_TO}}


def create_search(user, q, loc="", freq="daily"):
    from .models import PaCollectionItem
    q = str(q or "").strip()[:120]
    loc = str(loc or "").strip()[:60]
    if not q:
        raise ValueError("q_required")
    if _items(user, SEARCHES).count() >= MAX_SEARCHES:
        raise ValueError("searches_limit")
    if _active_count(user) >= MAX_ACTIVE_ALERTS:
        raise ValueError("alerts_limit")
    it = PaCollectionItem.objects.create(user=user, collection=SEARCHES, data={
        "q": q, "loc": loc, "alert": True, "freq": freq if freq in FREQS else "daily",
        "saved_at": local(timezone.now()).date().isoformat()})
    return _public(it, None, timezone.now())


def set_alert(user, search_id, alert=None, freq=None):
    """Owner-only change of one saved search's alert. LookupError when the
    search is not this user's (the view answers 404 — never 403, so another
    user's ids are not even confirmed to exist)."""
    it = _items(user, SEARCHES).filter(pk=search_id).first()
    if it is None:
        raise LookupError("not_found")
    d = dict(it.data or {})
    if alert is True and d.get("alert") is not True and \
            _active_count(user, exclude_id=it.id) >= MAX_ACTIVE_ALERTS:
        raise ValueError("alerts_limit")
    if isinstance(alert, bool):
        d["alert"] = alert
        if not alert:
            # switched off -> forget the baseline; switching on again starts
            # a fresh one (no flood of what appeared while it was off)
            _items(user, STATE).filter(data__search_id=it.id).delete()
    if freq in FREQS:
        d["freq"] = freq
    it.data = d
    it.save(update_fields=["data", "updated_at"])
    return _public(it, states(user).get(it.id), timezone.now())


# ------------------------------------------------------------------ check
def _due(item, st, now):
    if st is None:
        return True                                   # baseline
    last = _parse_dt((st.data or {}).get("last_checked"))
    slot = slot_for((item.data or {}).get("freq", "daily"), now)
    return last is None or last < slot <= now


def check_search(user, item, st, now, net=None):
    """Run ONE saved search -> the NEW jobs. Updates the server state:
    seen keys (dedupe), last checked, last new count. Baseline when `st` is
    None: everything listed now is remembered and nothing is new."""
    from . import career_service as S
    from .models import PaCollectionItem
    d = item.data or {}
    out = S.search(user, d.get("q", ""), d.get("loc", ""), net=net)
    jobs = out.get("jobs") or []
    any_ok = any(r.get("ok") for r in out.get("sources") or [])
    baseline = st is None
    if baseline:
        st = PaCollectionItem(user=user, collection=STATE,
                              data={"search_id": item.id, "since": now.isoformat(), "seen": []})
    sd = dict(st.data or {})
    since = _parse_dt(sd.get("since")) or now
    seen = list(sd.get("seen") or [])
    known = set(seen)
    new = []
    for j in jobs:
        k = job_key(j)
        if k in known:
            continue
        known.add(k)
        seen.append(k)
        if not baseline and not is_old(j, since):
            new.append(j)
    sd.update(seen=seen[-SEEN_CAP:], last_checked=now.isoformat(), last_ok=bool(any_ok or jobs),
              last_new=len(new))
    if new:
        sd["last_new_at"] = now.isoformat()
    st.data = sd
    st.save()
    return new


def _fmt_day(d, lang):
    if lang == "bn":
        return "%s %s" % (bn_digits(d.day), BN_MONTHS[d.month - 1])
    return "%d %s" % (d.day, EN_MONTHS[d.month - 1])


def build_message(q, loc, new, now):
    """-> {title:{bn,en}, body:{bn,en}} for the new jobs of one search."""
    n = len(new)
    q = (q or "").strip()
    loc = (loc or "").strip()
    t_bn = "%sটি নতুন %s চাকরি" % (bn_digits(n), q)
    t_en = ("1 new %s job" % q) if n == 1 else ("%d new %s jobs" % (n, q))
    if loc:
        t_bn += ", " + loc
        t_en += ", " + loc
    today = local(now).date()
    closing = sorted(d for d in (_parse_day(j.get("deadline")) for j in new) if d and d >= today)
    if closing:
        c = closing[0]
        b_bn = ("শেষ তারিখ %s" if n == 1 else "একটির শেষ তারিখ %s") % _fmt_day(c, "bn")
        b_en = ("Closes on %s" if n == 1 else "One closes on %s") % _fmt_day(c, "en")
    else:
        first = new[0]
        head = first.get("title", "")
        if first.get("company"):
            head += " · " + first["company"]
        b_bn = head + ((" ও আরও %sটি" % bn_digits(n - 1)) if n > 1 else "")
        b_en = head + ((" and %d more" % (n - 1)) if n > 1 else "")
    return {"title": {"bn": t_bn[:120], "en": t_en[:120]}, "body": {"bn": b_bn[:160], "en": b_en[:160]}}


def _take_push_slot(user, now):
    """Per-user daily cap on job pushes (Dhaka day). True = may push."""
    it = _prefs_row(user, create=True)
    d = dict(it.data or {})
    day = local(now).date().isoformat()
    if d.get("push_day") != day:
        d["push_day"], d["push_n"] = day, 0
    if int(d.get("push_n") or 0) >= MAX_PUSHES_PER_USER_DAY:
        return False
    d["push_n"] = int(d.get("push_n") or 0) + 1
    it.data = d
    it.save(update_fields=["data", "updated_at"])
    return True


def run(now=None, net=None, push_fn=None):
    """One scheduled pass over every user's switched-on searches -> stats."""
    from django.core.cache import cache
    from . import career_service as S
    from .models import PaCollectionItem, User
    now = now or timezone.now()
    stats = {"users": 0, "checked": 0, "baseline": 0, "new": 0, "pushed": 0,
             "capped": 0, "quiet": 0, "flag_off": 0, "failed": 0, "orphans": 0, "locked": 0}
    try:
        got = cache.add(LOCK_KEY, now.isoformat(), LOCK_S)
    except Exception:  # noqa: BLE001 — no cache = rely on the cron flock
        got = True
    if not got:
        stats["locked"] = 1
        return stats
    if push_fn is None:
        from . import push as P
        push_fn = P.push_to_user
    try:
        # orphans: a search deleted through the generic API leaves its state
        live = set(PaCollectionItem.objects.filter(collection=SEARCHES).values_list("id", flat=True))
        for it in PaCollectionItem.objects.filter(collection=STATE).only("id", "data"):
            if (it.data or {}).get("search_id") not in live:
                it.delete()
                stats["orphans"] += 1
        uids = sorted(set(PaCollectionItem.objects.filter(collection=SEARCHES, data__alert=True)
                          .values_list("user_id", flat=True)))
        budget = MAX_CHECKS_PER_RUN
        for uid in uids:
            if budget <= 0:
                break
            user = User.objects.filter(pk=uid, is_active=True).first()
            if user is None:
                continue
            if not S.flag_on(user):
                stats["flag_off"] += 1
                continue
            if prefs(user)["quiet"] and in_quiet(now):
                stats["quiet"] += 1
                continue
            stats["users"] += 1
            st = states(user)
            on = [s for s in searches(user) if (s.data or {}).get("alert") is True][:MAX_ACTIVE_ALERTS]
            for item in on:
                if budget <= 0:
                    break
                cur = st.get(item.id)
                if not _due(item, cur, now):
                    continue
                budget -= 1
                try:
                    new = check_search(user, item, cur, now, net=net)
                except Exception:  # noqa: BLE001 — one bad search never stops the run
                    log.warning("career_alerts: check failed search=%s", item.id)
                    stats["failed"] += 1
                    continue
                if cur is None:
                    stats["baseline"] += 1
                    continue
                stats["checked"] += 1
                if not new:
                    continue
                stats["new"] += len(new)
                if not _take_push_slot(user, now):
                    stats["capped"] += 1
                    continue
                d = item.data or {}
                msg = build_message(d.get("q", ""), d.get("loc", ""), new, now)
                try:
                    push_fn(user, PUSH_KIND, msg["title"]["bn"], msg["title"]["en"],
                            msg["body"]["bn"], msg["body"]["en"],
                            data={"route": "career/alerts", "search_id": item.id,
                                  "count": len(new)})
                    stats["pushed"] += 1
                except Exception:  # noqa: BLE001
                    log.warning("career_alerts: push failed search=%s", item.id)
    finally:
        try:
            cache.delete(LOCK_KEY)
        except Exception:  # noqa: BLE001
            pass
    return stats
