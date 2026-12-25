"""mock-01 — a trip plan several people edit together (owner mockup
01_travel_shared, board row 41).

  GET  travel/shared                          my shared trips
  POST travel/shared {title, start, end, source_trip_id?, items?:[..]}
                                              start one (I am its first member)
  GET  travel/shared/<id>                     the plan: members, items, costs,
                                              the cost split, the newest change
                                              someone ELSE made that I have not
                                              OK'd, the last changes
  POST travel/shared/<id>/members {circle_member_id}   creator adds a My Circle person
  POST travel/shared/<id>/leave                         a member leaves
  POST travel/shared/<id>/items {day, time, title, kind}
  POST travel/shared/<id>/items/<iid> {day?, time?, title?, kind?, version}
  POST travel/shared/<id>/items/<iid>/delete {version}
  POST travel/shared/<id>/costs {label, amount (taka), paid_by (user id)}
  POST travel/shared/<id>/costs/<cid>/delete {version}
  POST travel/shared/<id>/changes/<chid>/undo
  POST travel/shared/<id>/changes/<chid>/seen        OK: seen it (and all before it)

Rules (server-enforced):
  * only ACTIVE members see or change anything — everyone else gets 404
    (a trip's existence is not leaked);
  * only the creator adds people, and only from their own My Circle
    (accepted, unblocked, with an Assisto account);
  * every change writes one SharedTripChange (who, what, before, after);
    any member can undo it while the line was not changed again since
    (409 "changed_again" — never overwrites someone's newer edit);
  * edits carry the version the phone saw: a stale edit is 409, not lost;
  * money is integer poisha; the split is integer math (no drift).
"""
from __future__ import annotations

import datetime as dt
import re

from django.db import transaction
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView as _APIView

from .i18n import req_lang
from .models import (CircleMember, SharedTrip, SharedTripChange, SharedTripCost,
                     SharedTripItem, SharedTripMember)

KINDS = ("bus", "train", "launch", "air", "car", "hotel", "food", "beach", "place", "other")
MAX_MEMBERS = 12
MAX_ITEMS = 300
MAX_COSTS = 200
MAX_TRIPS = 50
MAX_TAKA = 10_000_000
CHANGES_SHOWN = 20
_HM = re.compile(r"^([01]?\d|2[0-3])[:.]([0-5]\d)$")


def _err(lang, code, bn, en, st=400):
    return Response({"ok": False, "error": code, "detail": bn if lang == "bn" else en},
                    status=st)


def _nf(lang):
    return _err(lang, "not_found", "পাওয়া যায়নি।", "Not found.", 404)


def _date(v):
    try:
        return dt.date.fromisoformat(str(v or "")[:10])
    except ValueError:
        return None


def clean_time(v):
    m = _HM.match(str(v or "").strip())
    return "%02d:%s" % (int(m.group(1)), m.group(2)) if m else ""


def clean_kind(v):
    v = str(v or "").strip().lower()
    return v if v in KINDS else "other"


def taka_to_poisha(v):
    try:
        s = str(v).replace(",", "").replace("৳", "").strip()
        s = s.translate(str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789"))
        if not re.match(r"^\d+(\.\d{1,2})?$", s):
            return None
        whole, _, frac = s.partition(".")
        p = int(whole) * 100 + int((frac + "00")[:2])
    except (TypeError, ValueError):
        return None
    return p if 0 < p <= MAX_TAKA * 100 else None


def split(total, members, paid):
    """Integer poisha. -> {total, each, n, top, settled, balances}. `top` =
    the member who should get back the most (the mockup's "Rina gets")."""
    n = len(members)
    each = (total + n // 2) // n if n else 0
    bal = []
    for uid, name in members:
        p = int(paid.get(uid, 0))
        bal.append({"user_id": uid, "name": name, "paid": p, "net": p - each})
    top = max((b for b in bal if b["net"] > 0), key=lambda b: (b["net"], -b["user_id"]),
              default=None)
    return {"total": total, "each": each, "n": n,
            "top": ({"user_id": top["user_id"], "name": top["name"], "gets": top["net"]}
                    if top else None),
            "settled": top is None, "balances": bal}


def _display(user, fallback=""):
    return (getattr(user, "name", "") or fallback or "").strip()[:120]


def _active(trip):
    return list(SharedTripMember.objects.filter(trip=trip, status="active")
                .select_related("user"))


def _member_of(request, pk):
    trip = SharedTrip.objects.filter(pk=pk).first()
    if trip is None:
        return None, None
    mm = SharedTripMember.objects.filter(trip=trip, user=request.user, status="active").first()
    return (trip, mm) if mm else (None, None)


def _who(uid, names, me):
    if uid is None:
        return None
    return {"user_id": uid, "name": names.get(uid, ""), "me": uid == me}


def _item_dict(i, names, me):
    return {"id": i.id, "day": i.day.isoformat(), "time": i.time, "title": i.title,
            "kind": i.kind, "version": i.version, "added_by": _who(i.added_by_id, names, me)}


def _cost_dict(c, names, me):
    return {"id": c.id, "label": c.label, "amount": c.amount, "version": c.version,
            "paid_by": _who(c.paid_by_id, names, me), "added_by": _who(c.added_by_id, names, me)}


def _change_dict(ch, names, me):
    return {"id": ch.id, "actor": _who(ch.actor_id, names, me), "target": ch.target,
            "action": ch.action, "before": ch.before, "after": ch.after,
            "undone": ch.undone, "at": ch.created_at.isoformat(),
            "can_undo": (not ch.undone and ch.action != "undo" and ch.target in ("item", "cost"))}


def trip_dict(trip, user):
    me = user.pk
    mems = _active(trip)
    names = {m.user_id: _display(m.user, m.name) for m in mems}
    # people who left keep their name on the lines they made
    for m in SharedTripMember.objects.filter(trip=trip).exclude(status="active").select_related("user"):
        names.setdefault(m.user_id, _display(m.user, m.name))
    items = SharedTripItem.objects.filter(trip=trip, deleted=False)
    costs = SharedTripCost.objects.filter(trip=trip, deleted=False)
    paid = {}
    total = 0
    for c in costs:
        total += c.amount
        if c.paid_by_id is not None:
            paid[c.paid_by_id] = paid.get(c.paid_by_id, 0) + c.amount
    sp = split(total, [(m.user_id, names[m.user_id]) for m in mems], paid)
    if sp["top"]:
        sp["top"]["me"] = sp["top"]["user_id"] == me
    changes = list(SharedTripChange.objects.filter(trip=trip)[:CHANGES_SHOWN])
    pending = next((c for c in changes if c.actor_id != me and not c.undone
                    and c.target in ("item", "cost") and me not in (c.seen_by or [])), None)
    days = ((trip.end - trip.start).days + 1) if trip.start and trip.end and \
        trip.end >= trip.start else 0
    return {"ok": True, "id": trip.id, "title": trip.title,
            "start": trip.start.isoformat() if trip.start else None,
            "end": trip.end.isoformat() if trip.end else None, "days": days,
            "source_trip_id": trip.source_trip_id if trip.creator_id == me else None,
            "creator": trip.creator_id == me, "me": me,
            "members": [{"user_id": m.user_id, "name": names[m.user_id], "me": m.user_id == me,
                         "creator": m.user_id == trip.creator_id} for m in mems],
            "items": [_item_dict(i, names, me) for i in items],
            "costs": [_cost_dict(c, names, me) for c in costs],
            "split": sp,
            "pending": _change_dict(pending, names, me) if pending else None,
            "changes": [_change_dict(c, names, me) for c in changes]}


def _log(trip, user, target, tid, action, before=None, after=None, undo_of=None):
    trip.save(update_fields=["updated_at"])
    return SharedTripChange.objects.create(trip=trip, actor=user, target=target, target_id=tid,
                                           action=action, before=before or {},
                                           after=after or {}, undo_of=undo_of,
                                           seen_by=[user.pk])


def _ifields(i):
    return {"day": i.day.isoformat(), "time": i.time, "title": i.title, "kind": i.kind,
            "version": i.version}


def _cfields(c):
    return {"label": c.label, "amount": c.amount, "paid_by": c.paid_by_id, "version": c.version}


def _push_added(peer, adder, trip):
    try:
        from . import push
        who = _display(adder) or "Assisto"
        push.push_to_user(peer, "reminder", "ভ্রমণ প্ল্যানে যোগ করা হলো",
                          "Added to a trip plan",
                          "%s আপনাকে “%s” প্ল্যানে যোগ করেছেন" % (who, trip.title),
                          "%s added you to “%s”" % (who, trip.title),
                          data={"route": "travel_shared", "trip_id": str(trip.id)})
    except Exception:  # noqa: BLE001
        pass


# ------------------------------------------------------------------ views
class APIView(_APIView):
    permission_classes = [IsAuthenticated]


class SharedTripListView(APIView):
    def get(self, request):
        rows = []
        for m in (SharedTripMember.objects.filter(user=request.user, status="active")
                  .select_related("trip").order_by("-trip__updated_at")[:MAX_TRIPS]):
            t = m.trip
            rows.append({"id": t.id, "title": t.title,
                         "start": t.start.isoformat() if t.start else None,
                         "end": t.end.isoformat() if t.end else None,
                         "members": SharedTripMember.objects.filter(trip=t, status="active").count(),
                         "source_trip_id": t.source_trip_id if t.creator_id == request.user.pk
                         else None})
        return Response({"ok": True, "trips": rows})

    def post(self, request):
        lang = req_lang(request)
        d = request.data or {}
        title = str(d.get("title") or "").strip()[:80]
        if not title:
            return _err(lang, "title_needed", "ভ্রমণের নাম লিখুন।", "Give the trip a name.")
        start, end = _date(d.get("start")), _date(d.get("end"))
        if start and end and end < start:
            return _err(lang, "bad_dates", "শেষের তারিখ শুরুর আগে হতে পারে না।",
                        "The end date cannot be before the start.")
        src = d.get("source_trip_id")
        src = int(src) if isinstance(src, int) or (isinstance(src, str) and src.isdigit()) else None
        if src is not None:
            have = SharedTrip.objects.filter(creator=request.user, source_trip_id=src).first()
            if have is not None and SharedTripMember.objects.filter(
                    trip=have, user=request.user, status="active").exists():
                return Response(trip_dict(have, request.user))      # idempotent
        if SharedTripMember.objects.filter(user=request.user, status="active").count() >= MAX_TRIPS:
            return _err(lang, "too_many", "অনেক বেশি যৌথ ভ্রমণ।", "Too many shared trips.", 429)
        with transaction.atomic():
            trip = SharedTrip.objects.create(creator=request.user, title=title, start=start,
                                             end=end, source_trip_id=src)
            SharedTripMember.objects.create(trip=trip, user=request.user,
                                            name=_display(request.user),
                                            added_by=request.user)
            for it in (d.get("items") or [])[:MAX_ITEMS]:
                if not isinstance(it, dict):
                    continue
                day = _date(it.get("day")) or start
                t = str(it.get("title") or "").strip()[:120]
                if day is None or not t:
                    continue
                SharedTripItem.objects.create(trip=trip, day=day, time=clean_time(it.get("time")),
                                              title=t, kind=clean_kind(it.get("kind")),
                                              added_by=request.user)
        return Response(trip_dict(trip, request.user), status=201)


class SharedTripView(APIView):
    def get(self, request, pk):
        trip, _ = _member_of(request, pk)
        if trip is None:
            return _nf(req_lang(request))
        return Response(trip_dict(trip, request.user))


class SharedTripMembersView(APIView):
    def post(self, request, pk):
        lang = req_lang(request)
        trip, _ = _member_of(request, pk)
        if trip is None:
            return _nf(lang)
        if trip.creator_id != request.user.pk:
            return _err(lang, "not_creator", "শুধু যিনি প্ল্যান খুলেছেন তিনিই মানুষ যোগ করতে পারেন।",
                        "Only the person who started this plan can add people.", 403)
        try:
            cid = int((request.data or {}).get("circle_member_id"))
        except (TypeError, ValueError):
            cid = None
        edge = CircleMember.objects.filter(user=request.user, pk=cid, state="accepted",
                                           blocked=False).first() if cid else None
        from . import push
        peer = push.member_peer_user(edge) if edge else None
        if peer is None or peer.pk == request.user.pk:
            return _err(lang, "not_in_circle",
                        "শুধু 'আমার সার্কেল'-এর মানুষ যোগ করা যায়। আগে তাঁকে আমার সার্কেলে আমন্ত্রণ দিন।",
                        "Only people in your My Circle can be added. Invite them to My Circle first.",
                        403)
        with transaction.atomic():
            row = SharedTripMember.objects.select_for_update().filter(trip=trip, user=peer).first()
            if row is not None and row.status == "active":
                return Response(trip_dict(trip, request.user))         # idempotent
            if SharedTripMember.objects.filter(trip=trip, status="active").count() >= MAX_MEMBERS:
                return _err(lang, "too_many", "একটি প্ল্যানে সর্বোচ্চ ১২ জন।",
                            "At most 12 people in one plan.", 409)
            if row is None:
                row = SharedTripMember.objects.create(trip=trip, user=peer,
                                                      name=_display(peer, edge.name),
                                                      added_by=request.user)
            else:
                row.status = "active"
                row.save(update_fields=["status"])
            _log(trip, request.user, "member", peer.pk, "add", after={"name": row.name})
        _push_added(peer, request.user, trip)
        return Response(trip_dict(trip, request.user))


class SharedTripLeaveView(APIView):
    def post(self, request, pk):
        lang = req_lang(request)
        trip, mm = _member_of(request, pk)
        if trip is None:
            return _nf(lang)
        mm.status = "left"
        mm.save(update_fields=["status"])
        _log(trip, request.user, "member", request.user.pk, "delete", before={"name": mm.name})
        return Response({"ok": True})


class SharedTripItemsView(APIView):
    def post(self, request, pk):
        lang = req_lang(request)
        trip, _ = _member_of(request, pk)
        if trip is None:
            return _nf(lang)
        d = request.data or {}
        day = _date(d.get("day")) or trip.start
        title = str(d.get("title") or "").strip()[:120]
        if day is None or not title:
            return _err(lang, "bad_item", "দিন ও কী করবেন লিখুন।", "Give a day and what to do.")
        if SharedTripItem.objects.filter(trip=trip, deleted=False).count() >= MAX_ITEMS:
            return _err(lang, "too_many", "অনেক বেশি লাইন।", "Too many lines.", 409)
        with transaction.atomic():
            i = SharedTripItem.objects.create(trip=trip, day=day, time=clean_time(d.get("time")),
                                              title=title, kind=clean_kind(d.get("kind")),
                                              added_by=request.user)
            _log(trip, request.user, "item", i.id, "add", after=_ifields(i))
        return Response(trip_dict(trip, request.user), status=201)


def _stale(lang):
    return _err(lang, "changed_again",
                "এর মধ্যে কেউ এটা আবার বদলেছেন — নতুনটা দেখে আবার চেষ্টা করুন।",
                "Someone changed this again meanwhile — see the new one and try again.", 409)


class SharedTripItemView(APIView):
    def post(self, request, pk, iid):
        lang = req_lang(request)
        trip, _ = _member_of(request, pk)
        if trip is None:
            return _nf(lang)
        d = request.data or {}
        delete = request.path.rstrip("/").endswith("/delete")
        with transaction.atomic():
            i = SharedTripItem.objects.select_for_update().filter(
                trip=trip, pk=iid, deleted=False).first()
            if i is None:
                return _nf(lang)
            if str(d.get("version", "")) != str(i.version):
                return _stale(lang)
            before = _ifields(i)
            if delete:
                i.deleted = True
            else:
                if "day" in d:
                    day = _date(d.get("day"))
                    if day is None:
                        return _err(lang, "bad_item", "দিন ঠিক নেই।", "The day is not valid.")
                    i.day = day
                if "time" in d:
                    i.time = clean_time(d.get("time"))
                if "title" in d:
                    t = str(d.get("title") or "").strip()[:120]
                    if not t:
                        return _err(lang, "bad_item", "কী করবেন লিখুন।", "Say what to do.")
                    i.title = t
                if "kind" in d:
                    i.kind = clean_kind(d.get("kind"))
                if _ifields(i) == before:
                    return Response(trip_dict(trip, request.user))   # nothing changed
            i.version += 1
            i.save()
            _log(trip, request.user, "item", i.id, "delete" if delete else "edit",
                 before=before, after=_ifields(i))
        return Response(trip_dict(trip, request.user))


class SharedTripCostsView(APIView):
    def post(self, request, pk):
        lang = req_lang(request)
        trip, _ = _member_of(request, pk)
        if trip is None:
            return _nf(lang)
        d = request.data or {}
        label = str(d.get("label") or "").strip()[:80]
        amount = taka_to_poisha(d.get("amount"))
        if not label or amount is None:
            return _err(lang, "bad_cost", "কীসের খরচ আর কত টাকা লিখুন।",
                        "Say what the cost is for and how many taka.")
        try:
            payer = int(d.get("paid_by") or request.user.pk)
        except (TypeError, ValueError):
            payer = None
        if payer is None or not SharedTripMember.objects.filter(
                trip=trip, user_id=payer, status="active").exists():
            return _err(lang, "bad_payer", "যিনি দিয়েছেন তাঁকে এই প্ল্যানে থাকতে হবে।",
                        "The person who paid must be in this plan.")
        if SharedTripCost.objects.filter(trip=trip, deleted=False).count() >= MAX_COSTS:
            return _err(lang, "too_many", "অনেক বেশি খরচ।", "Too many costs.", 409)
        with transaction.atomic():
            c = SharedTripCost.objects.create(trip=trip, label=label, amount=amount,
                                              paid_by_id=payer, added_by=request.user)
            _log(trip, request.user, "cost", c.id, "add", after=_cfields(c))
        return Response(trip_dict(trip, request.user), status=201)


class SharedTripCostDeleteView(APIView):
    def post(self, request, pk, cid):
        lang = req_lang(request)
        trip, _ = _member_of(request, pk)
        if trip is None:
            return _nf(lang)
        with transaction.atomic():
            c = SharedTripCost.objects.select_for_update().filter(
                trip=trip, pk=cid, deleted=False).first()
            if c is None:
                return _nf(lang)
            if str((request.data or {}).get("version", "")) != str(c.version):
                return _stale(lang)
            before = _cfields(c)
            c.deleted = True
            c.version += 1
            c.save()
            _log(trip, request.user, "cost", c.id, "delete", before=before, after=_cfields(c))
        return Response(trip_dict(trip, request.user))


class SharedTripChangeView(APIView):
    """POST .../changes/<chid>/undo | /seen."""

    def post(self, request, pk, chid, what):
        lang = req_lang(request)
        trip, _ = _member_of(request, pk)
        if trip is None:
            return _nf(lang)
        with transaction.atomic():
            ch = SharedTripChange.objects.select_for_update().filter(trip=trip, pk=chid).first()
            if ch is None:
                return _nf(lang)
            if what == "seen":
                # "OK" = I have seen this change and everything before it
                for c in SharedTripChange.objects.select_for_update().filter(
                        trip=trip, id__lte=ch.id).order_by("-id")[:200]:
                    if request.user.pk not in (c.seen_by or []):
                        c.seen_by = list(c.seen_by or []) + [request.user.pk]
                        c.save(update_fields=["seen_by"])
                return Response(trip_dict(trip, request.user))
            if what != "undo":
                return _nf(lang)
            if ch.undone:
                return _err(lang, "already_undone", "এটা আগেই ফিরিয়ে দেওয়া হয়েছে।",
                            "This was already undone.", 409)
            if ch.action == "undo" or ch.target not in ("item", "cost"):
                return _err(lang, "cannot_undo", "এটা ফিরিয়ে দেওয়া যায় না।",
                            "This cannot be undone.", 400)
            err = _undo(trip, ch, request.user, lang)
            if err is not None:
                return err
        return Response(trip_dict(trip, request.user))


def _undo(trip, ch, user, lang):
    Model, fields = ((SharedTripItem, _ifields) if ch.target == "item"
                     else (SharedTripCost, _cfields))
    row = Model.objects.select_for_update().filter(trip=trip, pk=ch.target_id).first()
    if row is None:
        return _nf(lang)
    # only while the line is exactly as this change left it
    if row.version != int((ch.after or {}).get("version") or 0):
        return _stale(lang)
    before = fields(row)
    if ch.action == "add":
        row.deleted = True
    elif ch.action == "delete":
        row.deleted = False
    else:                                         # edit: back to what it was
        b = ch.before or {}
        row.day = _date(b.get("day")) or row.day
        row.time = clean_time(b.get("time"))
        row.title = str(b.get("title") or row.title)[:120]
        row.kind = clean_kind(b.get("kind"))
    row.version += 1
    row.save()
    ch.undone = True
    ch.seen_by = list(set((ch.seen_by or []) + [user.pk]))
    ch.save(update_fields=["undone", "seen_by"])
    _log(trip, user, ch.target, row.id, "undo", before=before, after=fields(row), undo_of=ch)
    return None

