"""
Push reminders that just fell due (FCM, key-gated). Without Firebase
credentials this is a clean no-op ("push unavailable").

Window: a reminder fires when its fire time (due_at - remind_before_min) lies
in the last WINDOW_MIN minutes (default 5) and it is not done. Recurring
reminders (remmeter) fire at EVERY occurrence. All-day
(date_only) reminders are skipped — they have no specific time and the app's
morning briefing already covers them.

Idempotent WITHOUT a migration: a small JSON sent-marker file outside the repo
(env PUSH_REMINDER_STATE_FILE, default /home/ubuntu/.assisto_push_reminders.json)
records "<reminder_id>@<fire_time_iso>" keys; entries older than 2 days are
pruned. Editing a reminder's time produces a new key, so the new time fires
once too. A separate <file>.lock (fcntl) serialises overlapping runs so they
cannot double-send; the file is replaced atomically (minfold), saved after
every push, so a stop at the time limit never re-sends the window.

The push carries the reminder title (it is the user's own data, sent only to
their own devices) + ids. Run every minute from cron, e.g.:
  * * * * *  cd /home/ubuntu/assisto/backend && nice -n15 ionice -c3 \
      /home/ubuntu/assisto/.venv/bin/python manage.py push_due_reminders \
      >> /home/ubuntu/assisto/backend/logs/push_reminders.log 2>&1
"""
import fcntl
import json
import os
from datetime import datetime, timedelta

from zoneinfo import ZoneInfo

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db.models import Q
from django.utils import timezone

from core import push
from core.atomic_file import atomic_write
from core.models import Reminder

DEFAULT_STATE_FILE = "/home/ubuntu/.assisto_push_reminders.json"
KEEP_DAYS = 2
MAX_LEAD_MIN = 60 * 24 * 7          # remind_before_min is clamped to a week
# remreliab: a fire whose send failed on every device (FCM 5xx / 429 /
# circuit open) is retried on the next runs (one per minute, inside the
# window) at most this many times in all. A user with no device is never
# retried (nothing to retry).
MAX_TRIES = 3
TRIES_KEY = "_tries"
# remreliab: a snoozed RECURRING reminder keeps its series; the one snoozed
# ring lives here (PaCollectionItem, no migration): {rid, until (iso)}.
SNOOZE_COLLECTION = "rem_snooze"


def _state_path():
    return os.getenv("PUSH_REMINDER_STATE_FILE", DEFAULT_STATE_FILE)


def load_state(path):
    """The sent-marker dict; a missing / unreadable file = {} (first run)."""
    try:
        with open(path, encoding="utf-8") as fh:
            state = json.loads(fh.read() or "{}")
        return state if isinstance(state, dict) else {}
    except (OSError, ValueError):
        return {}


def save_state(path, state):
    """minfold: atomic (temp file + fsync + os.replace) — never half-written."""
    atomic_write(path, json.dumps(state))


def _lead(r):
    return timedelta(minutes=max(0, min(int(r.remind_before_min or 0),
                                        MAX_LEAD_MIN)))


def _rule(r):
    """The reminder's recurrence rule (dict) or None for a one-off. Mirrors
    the app (reminders_screen.ruleFromData): a rich recurrence_rule wins,
    else the simple `recurrence` enum at the due time of day."""
    rule = r.recurrence_rule if isinstance(r.recurrence_rule, dict) else {}
    if rule.get("freq"):
        return rule
    if r.recurrence and r.recurrence != "none":
        return {"freq": r.recurrence}
    return None


def phone_tz(user):
    """remreliab: the wall clock the user's PHONE rings by (the phone's own
    alarms compute repeats in phone-local time). The zone the app reports
    (family brain ping, every app open), else Asia/Dhaka."""
    try:
        from core import family_brain
        return family_brain.tz_from_state(family_brain.state_of(user))
    except Exception:  # noqa: BLE001
        return ZoneInfo(settings.TIME_ZONE or "Asia/Dhaka")


def _tz_map(user_ids):
    """{user_id: tz} for many users in ONE query (cron runs every minute)."""
    from core import family_brain
    from core.models import PaCollectionItem
    out = {}
    rows = (PaCollectionItem.objects
            .filter(collection=family_brain.COLLECTION, user_id__in=user_ids)
            .order_by("id").values_list("user_id", "data"))
    for uid, data in rows:
        if uid not in out:
            try:
                out[uid] = family_brain.tz_from_state(dict(data or {}))
            except Exception:  # noqa: BLE001
                pass
    return out


def _fire_at(r, now=None, window_min=5, tz=None):
    """The fire instant to push for. One-off: due_at - lead. Recurring
    (remmeter): the occurrence whose (occurrence - lead) falls in the
    window; occurrences are computed in the PHONE's wall-clock time like
    the app (remreliab; Dhaka unless the phone reported another zone).
    None when nothing is due."""
    if _rule(r) is None:
        return r.due_at - _lead(r)
    if now is None:
        return None
    from core.logic import reminders_engine
    if tz is None:
        tz = phone_tz(r.user)
    anchor = r.due_at.astimezone(tz).replace(tzinfo=None)
    start = (now - timedelta(minutes=window_min) + _lead(r)).astimezone(tz)
    try:
        occ = reminders_engine.next_occurrence(
            anchor, _rule(r), after=start.replace(tzinfo=None))
    except Exception:
        return None
    if occ is None:
        return None
    return occ.replace(tzinfo=tz) - _lead(r)


def due_reminders(now, window_min=5):
    """Not-done, timed reminders with a fire time in (now-window, now].
    Returns [(reminder, fire_at)]."""
    start = now - timedelta(minutes=window_min)
    qs = (Reminder.objects.filter(done=False, date_only=False,
                                  due_at__isnull=False)
          .filter(Q(due_at__gt=start, due_at__lte=now)
                  | Q(remind_before_min__gt=0, due_at__gt=start,
                      due_at__lte=now + timedelta(minutes=MAX_LEAD_MIN)))
          .select_related("user"))
    out = [(r, _fire_at(r)) for r in qs if _rule(r) is None]
    # remmeter: recurring reminders fire every occurrence, not only once at
    # the original due_at (their anchor stays in the past until acknowledged)
    rec = list(Reminder.objects.filter(done=False, date_only=False,
                                       due_at__isnull=False, due_at__lte=now
                                       + timedelta(minutes=MAX_LEAD_MIN))
               .exclude(Q(recurrence="none") & Q(recurrence_rule={}))
               .select_related("user"))
    tzs = _tz_map({r.user_id for r in rec}) if rec else {}
    dhaka = ZoneInfo(settings.TIME_ZONE or "Asia/Dhaka")
    for r in rec:
        if _rule(r) is None:
            continue
        f = _fire_at(r, now, window_min, tz=tzs.get(r.user_id, dhaka))
        if f is not None:
            out.append((r, f))
    out += snoozed_due(now, window_min)
    return [(r, f) for r, f in out if f is not None and start < f <= now]


def snoozed_due(now, window_min=5):
    """remreliab: the one snoozed ring of a recurring reminder (its series
    is untouched). [(reminder, until)] for snoozes inside the window."""
    from core.models import PaCollectionItem
    start = now - timedelta(minutes=window_min)
    out = []
    try:
        rows = list(PaCollectionItem.objects.filter(collection=SNOOZE_COLLECTION)
                    .values_list("id", "data"))
    except Exception:  # noqa: BLE001
        return out
    want, stale = {}, []
    for pk, d in rows:
        d = d or {}
        try:
            until = datetime.fromisoformat(str(d.get("until")))
        except (TypeError, ValueError):
            stale.append(pk)
            continue
        if timezone.is_naive(until):
            until = timezone.make_aware(until)
        if until <= now - timedelta(days=KEEP_DAYS):
            stale.append(pk)
        elif start < until <= now:
            want[d.get("rid")] = until
    if stale:
        PaCollectionItem.objects.filter(pk__in=stale).delete()
    if want:
        for r in (Reminder.objects.filter(pk__in=[k for k in want if k],
                                          done=False)
                  .select_related("user")):
            out.append((r, want[r.pk]))
    return out


def _has_device(user_id):
    from core.models import Device
    return Device.objects.filter(user_id=user_id).exclude(push_token="").exists()


def marker_key(r, fire_at=None):
    return "%s@%s" % (r.id, (fire_at or _fire_at(r)).isoformat())
from core.ops_health import track_job  # ops-watch heartbeat


class Command(BaseCommand):
    # cron every minute: skip the ~0.7 s system checks (URLconf import) per
    # run — call_command never ran them either (minutejobs, 28 Oct)
    requires_system_checks = []
    help = "Push reminders due in the last few minutes (FCM; no-op without key)."

    def add_arguments(self, parser):
        parser.add_argument("--window", type=int, default=5,
                            help="look-back window in minutes (default 5)")
        parser.add_argument("--state-file", default=None)

    @track_job("push_due_reminders")
    def handle(self, *args, **opts):
        if not push.is_available():
            self.stdout.write("push_due_reminders: push unavailable (no key) - skipped")
            return
        now = timezone.now()
        path = opts.get("state_file") or _state_path()
        sent = skipped = 0
        # minfold: the lock lives in its own file (<state>.lock) so the state
        # file itself can be replaced atomically (core.atomic_file): a stop at
        # minute_jobs' time limit never leaves a half-written marker file
        # (= every reminder in the window sent again). The state is saved
        # after EVERY push, so a stop loses at most the one in flight.
        lock_fd = os.open(path + ".lock", os.O_RDWR | os.O_CREAT, 0o600)
        try:
            fcntl.flock(lock_fd, fcntl.LOCK_EX)
            state = load_state(path)
            cutoff = (now - timedelta(days=KEEP_DAYS)).timestamp()
            tries = state.get(TRIES_KEY)
            tries = tries if isinstance(tries, dict) else {}
            state = {k: v for k, v in state.items()
                     if isinstance(v, (int, float)) and v >= cutoff}

            def save():
                out = dict(state)
                if tries:
                    out[TRIES_KEY] = tries
                save_state(path, out)

            due_keys = set()
            for r, fire in due_reminders(now, opts.get("window") or 5):
                key = marker_key(r, fire)
                due_keys.add(key)
                if key in state:
                    skipped += 1
                    continue
                n = push.push_to_user(
                    r.user, "reminder", "⏰ রিমাইন্ডার", "⏰ Reminder",
                    r.title, r.title,
                    data={"reminder_id": r.id,
                          "due_at": r.due_at.isoformat(),
                          # remmeter: the phone dedupes against its own
                          # alarm by reminder id + this fire time
                          "fire_at": fire.isoformat(),
                          "route": "reminders"},
                    high_priority=True,
                    # remmeter: DATA-ONLY so the app decides: silent when its
                    # own (exact) alarm already rang for this fire, ring now
                    # (and cancel the waiting alarm) when the alarm is late.
                    data_only=True)
                # remreliab: 0 accepted while the user HAS devices = FCM
                # failed (5xx / 429 / circuit open): try again next minute,
                # at most MAX_TRIES times. No device = nothing to retry.
                t = int(tries.get(key) or 0) + 1
                if n or t >= MAX_TRIES or not _has_device(r.user_id):
                    state[key] = now.timestamp()
                    tries.pop(key, None)
                else:
                    tries[key] = t
                sent += 1 if n else 0
                save()          # minfold: checkpoint after every push
            # keep retry counts only for fires still inside the window
            tries = {k: v for k, v in tries.items() if k in due_keys}
            save()
        finally:
            try:
                fcntl.flock(lock_fd, fcntl.LOCK_UN)
            finally:
                os.close(lock_fd)
        self.stdout.write(self.style.SUCCESS(
            "push_due_reminders: pushed=%d already_sent=%d" % (sent, skipped)))
