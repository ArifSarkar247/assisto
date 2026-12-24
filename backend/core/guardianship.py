"""guardianship.py — many-to-many guardianship across features (circlea).

ONE answer to "who guards this child?" and "which children do I guard, and
with whom?", built from the features that already carry consent:

  kids_watch   KidsWatch.owner + guardian_ids  (child = KidsWatch.child_user)
  school_mode  SchoolPlan.owner + watcher_ids  (child = SchoolPlan.child_user;
               only while enabled; a phone plan only once the child accepted)
  journey      JourneyRequest.requester for a LIVE request whose traveller is
               the child (standing child mode or a one-off the child accepted)
  chip         VehicleTracker(kind='chip').owner + its family grants
               (child = VehicleTracker.child_user; finish1)

and ONE "verified parent" rule (verified_parent): both My Circle edges agree
parent/child, accepted and unblocked.  The missing-person alert
(missing_alert.guardian_check), child emergency audio (kid_audio.is_guardian)
and the tracker chip (chip_service) all ask THIS module (finish1, 2 Nov) —
no feature keeps its own copy of the rule.

Benchmark: Google Family Link (several parents per child, each parent sees
every child, the child sees every parent), Life360 (everyone in the Circle
gets the alert).  Rules:

  * Every guardian of a child is told about the child's safety alerts
    (alert_audience) — not just the parent who set the feature up.  A
    co-guardian from ANOTHER feature is added only while they are an
    accepted, unblocked Circle peer of the child (re-checked every time).
  * The child always sees every watcher by name (guardians_of).
  * The child may remove a guardian where the feature's consent rule lets the
    child decide (remove_guardian): school-mode watchers (the child accepted
    the plan; stopping a plan was already one tap), guardian journeys (the
    traveller consents to every request).  A kids watch is set up by the
    parent who owns it — the child cannot remove that; the answer says so
    and names who can.  An approved second guardian (guardian2: invite ->
    an existing guardian approves) is the same: kept, and the answer names
    who approved (rows-31-49-43 — the child could silently cut them off
    School Mode alerts before).  Nothing here touches billing (safety is
    never paid).

Public API (agent/missing builds on it):
    guardians_of(child)                 -> [ {id, name, sources:[...]} ]
    children_of(guardian)               -> [ {key, name, child_user_id,
                                             sources:[...], co_guardians:[...]} ]
    alert_audience(owner, ids, child)   -> [User] owner + ids + co-guardians
    chosen_guardians(owner, ids)        -> [User] ids still valid Circle peers
    chip_guardians(tracker)             -> [User] a chip's still-valid grants
    verified_parent(guardian, child)    -> bool (mutual parent/child edges)
    guardian_user_ids(child)            -> set of user ids
    remove_guardian(child, guardian_id) -> {"removed": [...], "kept": [...]}
"""
from __future__ import annotations

from django.utils import timezone

SRC_WATCH = "kids_watch"
SRC_SCHOOL = "school_mode"
SRC_JOURNEY = "journey"
SRC_CHIP = "chip"
SRC_LINK = "co_guardian"     # guardian2: approved second guardian
CHILD_EDGE = "child"
PARENT_EDGES = frozenset({"father", "mother", "parent"})
JOURNEY_LIVE = ("pending", "accepted", "active")


def _peer_ok(owner_id, user_id):
    from .req_memo import memo   # speed4252: once per pair per read-only request
    return memo(("peer_ok", owner_id, user_id), lambda: _peer_ok_raw(owner_id, user_id))


def _peer_ok_raw(owner_id, user_id):
    from .models import CircleMember
    if CircleMember.objects.filter(user_id=owner_id, peer_user_id=user_id,
                                   state="accepted", blocked=False).exists():
        return True
    # guardian2: an APPROVED co-guardian of a child this owner set up counts
    # as a valid peer for that owner's watch / plan (stops when removed).
    try:
        from . import guardian_links
        return guardian_links.co_pair(owner_id, user_id)
    except Exception:  # noqa: BLE001
        return False


def _edge(owner, peer):
    from .models import CircleMember
    if owner is None or peer is None:
        return None
    from .req_memo import memo   # speed4252
    return memo(("edge", owner.pk, peer.pk), lambda: (
        CircleMember.objects.filter(user=owner, peer_user=peer, state="accepted",
                                    blocked=False).first()))


def prime_edges(user, peer_ids):
    """speed359: `user`'s edge to each peer AND each peer's edge back, read in
    two queries into the request memo (verified_parent / _edge then read
    none). Same pick as _edge's `.first()` (CircleMember's ordering). Does
    nothing outside a req_memo scope."""
    from .models import CircleMember
    from .req_memo import active, prime
    ids = [int(i) for i in peer_ids if i]
    if user is None or not ids or not active():
        return
    order = list(CircleMember._meta.ordering or ["pk"])
    fwd, back = {}, {}
    for e in CircleMember.objects.filter(user=user, peer_user_id__in=ids, state="accepted",
                                         blocked=False).order_by(*order):
        fwd.setdefault(e.peer_user_id, e)
    for e in CircleMember.objects.filter(user_id__in=ids, peer_user=user, state="accepted",
                                         blocked=False).order_by(*order):
        back.setdefault(e.user_id, e)
    for i in ids:
        prime(("edge", user.pk, i), fwd.get(i))
        prime(("edge", i, user.pk), back.get(i))


def verified_parent(guardian, child):
    """THE verified-parent rule (one function for every feature): the
    guardian's accepted, unblocked My Circle edge calls the other person
    "child" AND the child's edge back calls the guardian father / mother /
    parent.  Two parents and several children each hold their own pair of
    edges, so Mom and Dad are both verified for every child they share."""
    if guardian is None or child is None or guardian.pk == child.pk:
        return False
    a, b = _edge(guardian, child), _edge(child, guardian)
    return bool(a and b and a.relation == CHILD_EDGE and b.relation in PARENT_EDGES)


def chosen_guardians(owner, ids):
    """The owner's chosen guardians that are STILL accepted, unblocked Circle
    peers of the owner (order kept, no duplicates, never the owner)."""
    from .models import User
    if owner is None:
        return []
    want = []
    for uid in _ids(ids):
        if uid != owner.id and uid not in want and _peer_ok(owner.id, uid):
            want.append(uid)
    users = {u.id: u for u in User.objects.filter(pk__in=want)}
    return [users[u] for u in want if u in users]


def _chip_grant_ids(t):
    return list(t.grants.filter(kind="family").order_by("id")
                .values_list("grantee_id", flat=True))


def chip_guardians(t):
    """A tracker chip's guardians: the owner's family grants that are still
    valid Circle peers (someone who left the Circle stops at once)."""
    return chosen_guardians(t.owner, _chip_grant_ids(t))


def _ids(raw):
    out = []
    for x in raw or []:
        try:
            out.append(int(x))
        except (TypeError, ValueError):
            continue
    return out


def _name(viewer, user):
    from . import push
    try:
        return push.seen_name(viewer, user) if viewer is not None else push.display_name(user)
    except Exception:  # noqa: BLE001
        return getattr(user, "name", "") or ""


# ------------------------------------------------------------- raw links
def _links_for_child(child):
    """[(guardian_user_id, source_dict)] for one child account.
    speed4252: once per child per read-only request (core.req_memo)."""
    from .req_memo import memo
    return memo(("links_for_child", child.id), lambda: _links_for_child_raw(child))


def _links_for_child_raw(child):
    from .models import JourneyRequest, KidsWatch, SchoolPlan, VehicleTracker
    out = []
    for w in KidsWatch.objects.filter(child_user=child).exclude(state="disabled"):
        out.append((w.owner_id, {"kind": SRC_WATCH, "ref": w.id, "role": "owner",
                                 "owner_id": w.owner_id,
                                 "since": _iso(w.paired_at or w.created_at)}))
        for uid in _ids(w.guardian_ids):
            if uid != w.owner_id and _peer_ok(w.owner_id, uid):
                out.append((uid, {"kind": SRC_WATCH, "ref": w.id, "role": "guardian",
                                  "owner_id": w.owner_id,
                                  "since": _iso(w.paired_at or w.created_at)}))
    for p in SchoolPlan.objects.filter(child_user=child, enabled=True):
        if p.watch_id is None and p.accepted_at is None:
            continue           # a phone plan the child has not accepted yet
        out.append((p.owner_id, {"kind": SRC_SCHOOL, "ref": p.id, "role": "owner",
                                 "owner_id": p.owner_id,
                                 "since": _iso(p.accepted_at or p.created_at)}))
        for uid in _ids(p.watcher_ids):
            if uid != p.owner_id and _peer_ok(p.owner_id, uid):
                out.append((uid, {"kind": SRC_SCHOOL, "ref": p.id, "role": "guardian",
                                  "owner_id": p.owner_id,
                                  "since": _iso(p.accepted_at or p.created_at)}))
    for r in JourneyRequest.objects.filter(traveller=child,
                                           status__in=("accepted", "active")):
        out.append((r.requester_id, {"kind": SRC_JOURNEY, "ref": r.id, "role": "owner",
                                     "owner_id": r.requester_id,
                                     "standing": bool(r.standing),
                                     "live": r.status == "active",
                                     "since": _iso(r.created_at)}))
    for t in VehicleTracker.objects.filter(kind="chip", child_user=child) \
            .select_related("owner"):
        out.append((t.owner_id, {"kind": SRC_CHIP, "ref": t.id, "role": "owner",
                                 "owner_id": t.owner_id,
                                 "since": _iso(getattr(t, "created_at", None))}))
        for u in chip_guardians(t):
            out.append((u.id, {"kind": SRC_CHIP, "ref": t.id, "role": "guardian",
                               "owner_id": t.owner_id,
                               "since": _iso(getattr(t, "created_at", None))}))
    # guardian2: approved second guardians (invite code + existing guardian's OK)
    from .models import GuardianLink
    for gl in GuardianLink.objects.filter(child=child, state="approved",
                                          guardian__isnull=False):
        out.append((gl.guardian_id, {"kind": SRC_LINK, "ref": gl.id, "role": "guardian",
                                     "owner_id": gl.decided_by_id or gl.invited_by_id,
                                     "since": _iso(gl.approved_at)}))
    return [(uid, s) for uid, s in out if uid and uid != child.id]


def _iso(dt):
    return dt.isoformat() if dt else None


def _removable(src):
    # consent rules (see module doc): the child decides on school mode +
    # journeys; a kids watch belongs to the parent who set it up.
    return src["kind"] in (SRC_SCHOOL, SRC_JOURNEY)


def is_known_minor(user):
    """playaudit2 (Play Families / ads policy): True when a parent has told
    Assisto this account is a CHILD — an under-18 birth year in the child
    emergency-audio consent, a child School Mode plan, a kids watch or a
    tracker chip linked to this account. Such accounts get NO ads (not even
    non-personalised). Errors -> False (never blocks anything else)."""
    if not getattr(user, "is_authenticated", False):
        return False
    try:
        from .kid_audio import is_minor
        from .models import KidAudioConsent, KidsWatch, SchoolPlan, VehicleTracker
        for y in KidAudioConsent.objects.filter(child=user).values_list(
                "birth_year", flat=True):
            if is_minor(y):
                return True
        return (SchoolPlan.objects.filter(child_user=user, enabled=True).exists()
                or KidsWatch.objects.filter(child_user=user).exclude(
                    state="disabled").exists()
                or VehicleTracker.objects.filter(kind="chip", child_user=user).exists())
    except Exception:  # noqa: BLE001
        return False


def guardian_user_ids(child):
    if child is None:
        return set()
    return {uid for uid, _s in _links_for_child(child)}


def guardians_of(child):
    """Every guardian of `child`, by name, with what they see and whether the
    child can remove them.  Ordered by name; nobody is listed twice."""
    from .models import User
    links = _links_for_child(child)
    # speed4252: the guardians AND whoever set each link up, in one query
    # (an owner outside the guardian list was one query per source)
    users = {u.id: u for u in User.objects.filter(
        pk__in={uid for uid, _ in links} | {s["owner_id"] for _, s in links if s["owner_id"]})}
    rows = {}
    for uid, src in links:
        u = users.get(uid)
        if u is None:
            continue
        row = rows.setdefault(uid, {"id": uid, "name": _name(child, u), "sources": []})
        owner = users.get(src["owner_id"])
        row["sources"].append({**{k: v for k, v in src.items() if k != "owner_id"},
                               "removable": _removable(src),
                               "set_up_by": _name(child, owner) if owner else ""})
    out = list(rows.values())
    for r in out:
        # rows-31-49-43 (SAFETY): an approved second guardian was added by a
        # guardian (like a kids watch, a parent's decision) — the child
        # cannot drop them from School Mode alerts one feature at a time
        if any(s["kind"] == SRC_LINK for s in r["sources"]):
            for s in r["sources"]:
                if s["kind"] == SRC_SCHOOL and s.get("role") == "guardian":
                    s["removable"] = False
        r["removable"] = any(s["removable"] for s in r["sources"])
        # guardian2: "since when" = the earliest source (ISO strings sort)
        r["since"] = min((s.get("since") for s in r["sources"] if s.get("since")),
                         default=None)
    out.sort(key=lambda r: (r["name"] or "").lower())
    return out


# ----------------------------------------------------------- guardian side
def _peers_of(user):
    """Users who have an accepted edge TO `user` (they may list `user` as a
    guardian on their own watch / plan)."""
    from .models import CircleMember
    return set(CircleMember.objects.filter(peer_user=user, state="accepted", blocked=False)
               .values_list("user_id", flat=True))


def children_of(guardian):
    """Every child `guardian` watches (own or shared), each with the OTHER
    guardians by name — "also watched by Dad".  Account-less children (a
    watch with no child account) are keyed by the watch.
    speed4252: computed once per read-only request (core.req_memo)."""
    from .req_memo import memo
    return memo(("children_of", guardian.id), lambda: _children_of(guardian))


def _children_of(guardian):
    from .models import JourneyRequest, KidsWatch, SchoolPlan, User, VehicleTracker
    me = guardian.id
    owners = _peers_of(guardian) | {me}
    try:   # guardian2: owners of the children I co-guard (approved link)
        from . import guardian_links
        owners |= set(guardian_links.plan_owner_ids(guardian))
    except Exception:  # noqa: BLE001
        pass
    kids = {}

    def add(key, name, child_id, src):
        k = kids.setdefault(key, {"key": key, "name": name, "child_user_id": child_id,
                                  "sources": []})
        if not k["name"] and name:
            k["name"] = name
        k["sources"].append(src)

    for w in KidsWatch.objects.filter(owner_id__in=owners).exclude(state="disabled"):
        mine = w.owner_id == me
        if not mine and not (me in _ids(w.guardian_ids) and _peer_ok(w.owner_id, me)):
            continue
        key = "u%d" % w.child_user_id if w.child_user_id else "w%d" % w.id
        add(key, w.child_name, w.child_user_id,
            {"kind": SRC_WATCH, "ref": w.id, "role": "owner" if mine else "guardian"})
    for p in SchoolPlan.objects.filter(owner_id__in=owners, enabled=True):
        mine = p.owner_id == me
        if not mine and not (me in _ids(p.watcher_ids) and _peer_ok(p.owner_id, me)):
            continue
        key = ("u%d" % p.child_user_id if p.child_user_id else
               ("w%d" % p.watch_id if p.watch_id else "p%d" % p.id))
        add(key, p.child_name, p.child_user_id,
            {"kind": SRC_SCHOOL, "ref": p.id, "role": "owner" if mine else "guardian"})
    for r in JourneyRequest.objects.filter(requester=guardian, status__in=JOURNEY_LIVE) \
            .select_related("traveller"):
        add("u%d" % r.traveller_id, _name(guardian, r.traveller), r.traveller_id,
            {"kind": SRC_JOURNEY, "ref": r.id, "role": "owner", "status": r.status})
    for t in VehicleTracker.objects.filter(kind="chip", owner_id__in=owners) \
            .select_related("owner"):
        mine = t.owner_id == me
        if not mine and me not in {u.id for u in chip_guardians(t)}:
            continue
        key = "u%d" % t.child_user_id if t.child_user_id else "c%d" % t.id
        add(key, t.child_name, t.child_user_id,
            {"kind": SRC_CHIP, "ref": t.id, "role": "owner" if mine else "guardian"})
    from .models import GuardianLink
    for gl in GuardianLink.objects.filter(guardian=guardian, state="approved") \
            .select_related("child"):
        add("u%d" % gl.child_id, _name(guardian, gl.child), gl.child_id,
            {"kind": SRC_LINK, "ref": gl.id, "role": "guardian"})
    child_ids = {k["child_user_id"] for k in kids.values() if k["child_user_id"]}
    cusers = {u.id: u for u in User.objects.filter(pk__in=child_ids)}
    for k in kids.values():
        cu = cusers.get(k["child_user_id"])
        if cu is not None:
            k["name"] = _name(guardian, cu) or k["name"]
            others = [g for g in guardians_of(cu) if g["id"] != me]
            # speed4252: the co-guardians' accounts in one query (was one each)
            gusers = {u.id: u for u in User.objects.filter(pk__in=[g["id"] for g in others])} \
                if others else {}
            k["co_guardians"] = [{"id": g["id"], "name": _co_name(guardian, g, gusers)}
                                 for g in others]
            # small-features: a friend who only shared a one-off trip is
            # listed here while the trip lasts, but nobody may add a
            # permanent guardian for them through that trip
            try:
                from . import guardian_links
                k["can_invite"] = me in guardian_links.authority_ids(cu)
            except Exception:  # noqa: BLE001
                k["can_invite"] = False
        else:
            k["co_guardians"] = _co_from_sources(guardian, k["sources"])
    out = sorted(kids.values(), key=lambda k: (k["name"] or "").lower())
    return out


def _co_name(viewer, g, users=None):
    if users is not None:
        u = users.get(g["id"])
    else:
        from .models import User
        u = User.objects.filter(pk=g["id"]).first()
    return _name(viewer, u) if u else g["name"]


def _co_from_sources(viewer, sources):
    """Co-guardians of an account-less child (watch / plan rows only)."""
    from .models import KidsWatch, SchoolPlan, User, VehicleTracker
    ids = set()
    for s in sources:
        if s["kind"] == SRC_WATCH:
            w = KidsWatch.objects.filter(pk=s["ref"]).first()
            if w:
                ids |= {w.owner_id} | {u for u in _ids(w.guardian_ids)
                                       if _peer_ok(w.owner_id, u)}
        elif s["kind"] == SRC_SCHOOL:
            p = SchoolPlan.objects.filter(pk=s["ref"]).first()
            if p:
                ids |= {p.owner_id} | {u for u in _ids(p.watcher_ids)
                                       if _peer_ok(p.owner_id, u)}
        elif s["kind"] == SRC_CHIP:
            t = VehicleTracker.objects.filter(pk=s["ref"]).select_related("owner").first()
            if t:
                ids |= {t.owner_id} | {u.id for u in chip_guardians(t)}
    ids.discard(viewer.id)
    return [{"id": u.id, "name": _name(viewer, u)}
            for u in User.objects.filter(pk__in=ids).order_by("name")]


# ---------------------------------------------------------------- fan-out
def _co_guardian(child_id, uid):
    try:
        from . import guardian_links
        return guardian_links.is_approved(child_id, uid)
    except Exception:  # noqa: BLE001
        return False


def alert_audience(owner, ids, child=None):
    """Who gets a child's safety alert: the feature's owner + its chosen
    guardians (still-valid peers of the owner) + EVERY other guardian of the
    child from any feature, while they are an accepted, unblocked Circle
    peer of the child.  Deduplicated, owner first, never the child."""
    from .models import User
    want = [owner.id] if owner is not None else []
    for u in chosen_guardians(owner, ids):
        if u.id not in want:
            want.append(u.id)
    if child is not None:
        for uid in sorted(guardian_user_ids(child)):
            if uid not in want and (_peer_ok(child.id, uid) or _peer_ok(uid, child.id)
                                    or _co_guardian(child.id, uid)):
                want.append(uid)
    if child is not None:
        want = [u for u in want if u != child.id]
    users = {u.id: u for u in User.objects.filter(pk__in=want)}
    return [users[u] for u in want if u in users]


# ---------------------------------------------------------------- removal
def remove_guardian(child, guardian_id, now=None):
    """The CHILD removes one guardian from everything the child may decide.
    Returns {"removed": [{kind, ref}], "kept": [{kind, ref, set_up_by}]}."""
    from . import guardian_journey as GJ
    from . import kidswatch_service as KW
    from .models import JourneyRequest, SchoolPlan, User
    now = now or timezone.now()
    gid = int(guardian_id)
    g = User.objects.filter(pk=gid).first()
    removed, kept = [], []
    if g is None:
        return {"removed": removed, "kept": kept}
    gname = _name(None, child) or ""
    for p in SchoolPlan.objects.filter(child_user=child):
        if p.owner_id == gid:
            if p.enabled:
                p.enabled = False
                p.save(update_fields=["enabled", "updated_at"])
                removed.append({"kind": SRC_SCHOOL, "ref": p.id, "stopped": True})
                KW._send(KW.plan_watchers(p), "স্কুল-মোড বন্ধ করা হয়েছে",
                         "School mode was turned off",
                         "%s স্কুল-মোড বন্ধ করেছে।" % (p.child_name or gname),
                         "%s turned School Mode off." % (p.child_name or gname),
                         {"plan_id": p.id, "event": "stopped_by_child"},
                         family_alert=False)
        elif gid in _ids(p.watcher_ids) and not _co_guardian(child.id, gid):
            # rows-31-49-43 (SAFETY): an approved second guardian stays on
            # the plan (reported in "kept" below) — before, the child
            # silently cut them off arrive / leave alerts while they stayed
            # listed as a guardian and still got SOS
            p.watcher_ids = [u for u in _ids(p.watcher_ids) if u != gid]
            p.save(update_fields=["watcher_ids", "updated_at"])
            removed.append({"kind": SRC_SCHOOL, "ref": p.id})
            KW._send([p.owner, g], "স্কুল-মোড থেকে সরানো হয়েছে",
                     "Removed from School Mode",
                     "%s নিজে %s-কে স্কুল-মোড দেখা থেকে সরিয়েছে।" % (
                         p.child_name or gname, g.name or ""),
                     "%s removed %s from School Mode." % (p.child_name or gname, g.name or ""),
                     {"plan_id": p.id, "event": "watcher_removed_by_child"},
                     family_alert=False)
    for r in JourneyRequest.objects.filter(traveller=child, requester_id=gid,
                                           status__in=JOURNEY_LIVE):
        GJ.finish(r, "withdrawn", now, by="traveller")
        r.refresh_from_db()
        if r.status not in ("ended", "declined"):
            r.status = "ended"
            r.save(update_fields=["status", "updated_at"])
        removed.append({"kind": SRC_JOURNEY, "ref": r.id})
        tn = GJ._name(r.requester, child)
        GJ.notify(r.requester, r, "withdrawn", "%s সম্মতি ফিরিয়ে নিয়েছেন" % tn,
                  "%s withdrew consent" % tn, "এই যাত্রা আর শেয়ার হবে না।",
                  "Trips will not be shared any more.")
    for uid, src in _links_for_child(child):
        if uid == gid and src["kind"] in (SRC_WATCH, SRC_CHIP, SRC_LINK):
            # a watch / chip belongs to the parent who set it up; an approved
            # second guardian to the guardian who approved them
            owner = User.objects.filter(pk=src["owner_id"]).first()
            kept.append({"kind": src["kind"], "ref": src["ref"],
                         "set_up_by": _name(child, owner) if owner else ""})
    return {"removed": removed, "kept": kept}
