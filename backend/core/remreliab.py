"""remreliab — Done / Snooze on a real Reminder (notification centre).

Mirrors the app (reminders/reminder_actions.dart) so the server and the
phone agree:

* Done, one-off        -> done=True.
* Done, recurring      -> due_at moves to the next occurrence AFTER now (and
                          after the current anchor), computed in the phone's
                          wall-clock time with the same engine the cron uses;
                          a rich recurrence_rule counts as recurring too.
                          Any pending snoozed ring is dropped.
* Snooze, one-off      -> due_at = the snooze time and remind_before_min = 0
                          (the snooze time IS the ring time; keeping the lead
                          put the new fire time in the past).
* Snooze, recurring    -> the series is NOT touched; the one snoozed ring is
                          stored in PaCollectionItem "rem_snooze" and pushed by
                          push_due_reminders at that time.
"""
from datetime import timedelta

from django.utils import timezone

from .management.commands import push_due_reminders as PDR


def is_recurring(r):
    return PDR._rule(r) is not None


def clear_snooze(r):
    from .models import PaCollectionItem
    PaCollectionItem.objects.filter(user=r.user, collection=PDR.SNOOZE_COLLECTION,
                                    data__rid=r.pk).delete()


def active_snooze(r, now=None):
    """The pending snoozed ring time (aware) of a recurring reminder, or None."""
    from datetime import datetime
    from .models import PaCollectionItem
    now = now or timezone.now()
    row = (PaCollectionItem.objects.filter(user=r.user,
                                           collection=PDR.SNOOZE_COLLECTION,
                                           data__rid=r.pk)
           .order_by("-id").first())
    if row is None:
        return None
    try:
        until = datetime.fromisoformat(str((row.data or {}).get("until")))
    except (TypeError, ValueError):
        return None
    if timezone.is_naive(until):
        until = timezone.make_aware(until)
    return until if until > now - timedelta(minutes=5) else None


def done(r, now=None):
    """Apply Done. Returns the next due_at (aware) for a recurring reminder
    that continues, else None (finished)."""
    from core.logic import reminders_engine
    now = now or timezone.now()
    clear_snooze(r)
    rule = PDR._rule(r)
    if rule is None or r.due_at is None:
        r.done = True
        r.save(update_fields=["done", "updated_at"])
        return None
    tz = PDR.phone_tz(r.user)
    anchor = r.due_at.astimezone(tz).replace(tzinfo=None)
    after = max(now.astimezone(tz).replace(tzinfo=None), anchor)
    try:
        occ = reminders_engine.next_occurrence(anchor, rule, after=after)
    except Exception:  # noqa: BLE001
        occ = None
    if occ is None:
        r.done = True
        r.save(update_fields=["done", "updated_at"])
        return None
    r.due_at = occ.replace(tzinfo=tz)
    r.done = False
    r.save(update_fields=["due_at", "done", "updated_at"])
    return r.due_at


def snooze(r, until):
    """Apply Snooze to `until` (aware). Returns True when stored."""
    from .models import PaCollectionItem
    if is_recurring(r):
        clear_snooze(r)
        PaCollectionItem.objects.create(
            user=r.user, collection=PDR.SNOOZE_COLLECTION,
            data={"rid": r.pk, "until": until.isoformat()})
        if r.done:
            r.done = False
            r.save(update_fields=["done", "updated_at"])
        return True
    r.due_at = until
    r.done = False
    r.remind_before_min = 0
    r.save(update_fields=["due_at", "done", "remind_before_min", "updated_at"])
    return True


def snoozes_of(user):
    """{reminder_id: until (aware)} for the user's snoozed rings (1 query)."""
    from datetime import datetime
    from .models import PaCollectionItem
    out = {}
    try:
        for d in (PaCollectionItem.objects
                  .filter(user=user, collection=PDR.SNOOZE_COLLECTION)
                  .order_by("id").values_list("data", flat=True)):
            d = d or {}
            try:
                until = datetime.fromisoformat(str(d.get("until")))
            except (TypeError, ValueError):
                continue
            if timezone.is_naive(until):
                until = timezone.make_aware(until)
            out[d.get("rid")] = until
    except Exception:  # noqa: BLE001
        pass
    return out


def display_when(r, now_local_naive, snoozes=None):
    """The time the notification centre shows for reminder `r` (aware or
    None). One-off: due_at. Recurring: a pending snoozed ring, else the
    latest ring at or before now (Dhaka clock), else the anchor."""
    from core.logic import reminders_engine
    rule = PDR._rule(r)
    if rule is None or r.due_at is None:
        return r.due_at
    snz = (snoozes or {}).get(r.pk)
    now_aware = timezone.make_aware(now_local_naive)
    if snz is not None and snz > now_aware - timedelta(hours=12):
        return snz
    anchor = timezone.localtime(r.due_at).replace(tzinfo=None)
    if anchor >= now_local_naive:
        return r.due_at
    try:
        last = reminders_engine.last_occurrence(anchor, rule, at=now_local_naive)
    except Exception:  # noqa: BLE001
        last = None
    return timezone.make_aware(last) if last is not None else r.due_at
