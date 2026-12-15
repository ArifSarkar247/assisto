"""gcall3 — the call log after a My Circle GROUP call.

Every pair in a group call is its own CallRecord (the ring, the adopted
1:1 call and the mesh legs; views_group_calls). Shown one by one, the log
said "Declined" for someone who declined first and then joined and talked,
showed two or three rows for one call and nothing at all for a talk that
ran only on mesh legs. Now a group call I took part in (my seat was joined
at some point) is ONE row: the others who joined, "Group call · N people",
my talk time, and every record id (so "remove from log" removes the whole
call). A group ring I never joined keeps its normal missed/declined row.
"""
from __future__ import annotations

from django.db.models import Max, Min, Q
from django.utils import timezone

from .logic import circle_calls as CC
from .models import CircleMember, GroupCallMember

GROUP_WORD = ("গ্রুপ কল", "Group call")


def joined_rooms(user, rows):
    """Room ids among `rows` (my visible records) where I was seated."""
    ids = set(rows.exclude(room_id=None).values_list("room_id", flat=True))
    if not ids:
        return set()
    return set(GroupCallMember.objects.filter(
        room_id__in=ids, user=user, joined_at__isnull=False)
        .values_list("room_id", flat=True))


def _people_word(n, lang):
    if lang == "bn":
        return "%s জন" % str(n).translate(str.maketrans("0123456789",
                                                       "০১২৩৪৫৬৭৮৯"))
    return "%d people" % n


def room_rows(request, rooms, lang):
    from . import views_c2_calls as C2
    from .models import CallRecord
    me = request.user
    if not rooms:
        return
    from .views_gap_circle import visible_calls
    mine = visible_calls(me, CallRecord.objects.filter(
        Q(caller=me) | Q(callee=me), room_id__in=list(rooms)))
    now = timezone.now()
    # one log row costs a few queries: the newest 100 rooms (the list cap)
    for room_id in sorted(rooms)[-100:]:
        recs = list(mine.filter(room_id=room_id).select_related(
            "caller", "callee", "room").order_by("started_at", "id"))
        if not recs:
            continue
        first = recs[0]
        room = first.room
        seats = list(GroupCallMember.objects.filter(
            room_id=room_id, joined_at__isnull=False).select_related("user")
            .order_by("joined_at", "id"))
        others = [s.user for s in seats if s.user_id != me.pk]
        names = []
        for u in others:
            e = CircleMember.objects.filter(user=me, peer_user=u).first()
            names.append(((e.name if e is not None else "") or
                          (getattr(u, "name", "") or "")).strip())
        agg = mine.filter(room_id=room_id).aggregate(
            a=Min("answered_at"), z=Max("ended_at"))
        start = agg["a"]
        end = agg["z"]
        if room is not None and room.state == "live" and \
                any(r.state in ("connecting", "active", "reconnecting")
                    for r in recs):
            end = now
        dur = int((end - start).total_seconds()) if start and end else 0
        dur = max(dur, max(r.duration_sec or 0 for r in recs))
        peer = others[0] if others else (
            first.callee if first.caller_id == me.pk else first.caller)
        edge = CircleMember.objects.filter(user=me, peer_user=peer).first() \
            if peer is not None else None
        outgoing = room is not None and room.host_id == me.pk
        kind = room.kind if room is not None else first.kind
        kind_word = CC.pick(lang, "ভিডিও" if kind == "video" else "ভয়েস",
                            "Video" if kind == "video" else "Voice")
        people = len(seats) if seats else 2
        yield {
            "id": first.id, "kind": kind, "state": "ended",
            "name": ", ".join(n for n in names if n) or (
                edge.name if edge is not None else ""),
            "member_id": edge.id if edge is not None else None,
            "relation": edge.relation if edge is not None else "friend",
            "custom_label": edge.custom_label if edge is not None else "",
            "duration_sec": dur,
            "duration": CC.format_duration(dur, lang) if dur else "",
            "mine": outgoing, "outgoing": outgoing,
            "outcome": "%s · %s · %s" % (
                kind_word, CC.pick(lang, *GROUP_WORD),
                _people_word(people, lang)),
            "end_reason": "hangup",
            "started_at": first.started_at.isoformat(),
            "peer_id": peer.id if peer is not None else None,
            "photo_url": C2.photo_of(peer, request)[0] if peer else "",
            "photo_v": C2.photo_of(peer, request)[1] if peer else "",
            "group": True, "room_id": room_id, "people": people,
            "room_call_ids": [r.id for r in recs],
        }
