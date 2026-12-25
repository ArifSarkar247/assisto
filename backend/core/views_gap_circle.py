"""gap-circle (17 Nov gap sweep): remove calls from MY call log.

POST /circle/calls/hide {"ids": [..]}  -> those calls leave my log only
POST /circle/calls/hide {"all": true}  -> clear my whole call log
The other person's log is never touched. Stored in MsgUserSettings.calls
(no migration): "log_hidden" (capped id list) + "log_cleared_at" (ISO time).
rows-3-11: once BOTH people removed a finished 1:1 call, the server deletes
it (purge_hidden_by_both) — the delete really reaches the server.
"""
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import CallRecord

HIDDEN_CAP = 1000


def _row(user):
    from .views_m1_messenger import user_settings
    return user_settings(user)


def visible_calls(user, rows):
    """Filter a CallRecord queryset by what `user` removed from their log."""
    try:
        from .models import MsgUserSettings
        st = MsgUserSettings.objects.filter(user=user).first()
        calls = (st.calls or {}) if st else {}
    except Exception:  # noqa: BLE001 — never break the call log
        return rows
    hidden = [i for i in calls.get("log_hidden", []) if isinstance(i, int)]
    if hidden:
        rows = rows.exclude(pk__in=hidden)
    cut = parse_datetime(str(calls.get("log_cleared_at") or ""))
    if cut is not None:
        rows = rows.filter(started_at__gt=cut)
    return rows


def purge_hidden_by_both(me, ids=None, cut=None):
    """rows-3-11 (privacy): a finished 1:1 call that BOTH people removed from
    their call logs is deleted on the server (the record, its call-setup
    bookkeeping and the quality rating) — nobody can see it any more, so
    nothing about it is kept. Group-call legs (other people's group rows
    read them) and calls linked to a child-safety audio log stay. Never
    raises; returns how many were deleted."""
    try:
        from django.db.models import Q
        from .logic import call_signal as CS
        from .models import KidAudioSession, MsgUserSettings
        q = (CallRecord.objects.filter(Q(caller=me) | Q(callee=me),
                                       room__isnull=True)
             .exclude(state__in=CS.LIVE_STATES))
        if ids is not None:
            q = q.filter(pk__in=list(ids))
        if cut is not None:
            q = q.filter(started_at__lte=cut)
        rows = list(q.order_by("-id").values_list(
            "id", "caller_id", "callee_id", "started_at")[:500])
        if not rows:
            return 0
        others = {(e if c == me.pk else c) for _, c, e, _ in rows} - {me.pk}
        logs = {s.user_id: (s.calls or {}) for s in
                MsgUserSettings.objects.filter(user_id__in=others)}
        kept = set(KidAudioSession.objects.filter(
            call_id__in=[r[0] for r in rows]).values_list("call_id", flat=True))
        gone = []
        for pk, c, e, at in rows:
            other = e if c == me.pk else c
            if pk in kept:
                continue
            if other != me.pk:
                log = logs.get(other) or {}
                hidden = {i for i in log.get("log_hidden", []) if isinstance(i, int)}
                cleared = parse_datetime(str(log.get("log_cleared_at") or ""))
                if pk not in hidden and not (cleared is not None and at <= cleared):
                    continue
            gone.append(pk)
        if gone:
            CallRecord.objects.filter(pk__in=gone).delete()
        return len(gone)
    except Exception:  # noqa: BLE001 — never break hiding the call log
        return 0


class CallLogHideView(APIView):
    def post(self, request):
        d = request.data or {}
        row = _row(request.user)
        calls = dict(row.calls or {})
        if d.get("all") is True:
            now = timezone.now()
            calls["log_cleared_at"] = now.isoformat()
            calls["log_hidden"] = []
            row.calls = calls
            row.save(update_fields=["calls", "updated_at"])
            purge_hidden_by_both(request.user, cut=now)   # rows-3-11
            return Response({"ok": True, "cleared": True})
        raw = d.get("ids")
        if not isinstance(raw, list) or not raw:
            return Response({"detail": "ids required"},
                            status=status.HTTP_400_BAD_REQUEST)
        try:
            want = {int(i) for i in raw[:200]}
        except (TypeError, ValueError):
            return Response({"detail": "bad ids"},
                            status=status.HTTP_400_BAD_REQUEST)
        u = request.user
        mine = set((CallRecord.objects.filter(caller=u, pk__in=want)
                    | CallRecord.objects.filter(callee=u, pk__in=want))
                   .values_list("id", flat=True))
        if not mine:
            return Response({"detail": "not found"},
                            status=status.HTTP_404_NOT_FOUND)
        hidden = [i for i in calls.get("log_hidden", []) if isinstance(i, int)]
        hidden = sorted(set(hidden) | mine)[-HIDDEN_CAP:]
        calls["log_hidden"] = hidden
        row.calls = calls
        row.save(update_fields=["calls", "updated_at"])
        purge_hidden_by_both(request.user, ids=mine)   # rows-3-11
        return Response({"ok": True, "hidden": sorted(mine)})
