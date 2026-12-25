"""remote support — "help on your phone" ENGINE (row 60, P2 #14; mockup 04).

Held on a branch until the owner says yes to mockup 04: no app screen uses
these endpoints yet. Reuses, does not rebuild:
  * the live picture = in-call screen share on an ordinary My Circle 1:1
    call (views_c2_calls: placing, ringing, SDP/ICE relay, TURN, sweeps;
    app/lib/calls/screen_share.dart: the system consent + mediaProjection);
    a session only links to that call (POST .../call) and ends with it;
  * who may help whom = an accepted, unblocked My Circle edge
    (views_group_calls.my_edge / blocked_between); a block in either
    direction refuses with a neutral reason and closes open sessions;
  * real time = the RtEvent queue (rt/events polling); pointer hints ride
    rt/send via register_producer("support.", ...);
  * names = push.display_name; language = i18n.req_lang (push: user_lang).

Rules (server-enforced):
  * the HELPED person's "Yes, show" on her own phone is ALWAYS the step that
    starts sharing — every session, whoever asked, circle or code; the helper
    can never start it, and there is no "remember" / standing permission;
  * either side may ask (circle only); someone outside her circle needs her
    one-time 6-digit code (10 minutes, cleared when used, wrong codes
    rate-limited per helper, codes per hour capped per person);
  * view + pointer + talk ONLY (permanent owner rule, 24 Dec): no phone
    control, no input injection, no Accessibility service — there is no
    control field, switch or endpoint (R.CAN_CONTROL = False);
  * a hard time limit (30 min default, 60 max; 15 for a code helper) and
    the session ends when its linked call ends; either side ends at once;
  * sensitive pages (bKash / Nagad / bank / password / OTP / PIN) must be
    blacked out BY THE APP (the server never sees the screen) — the rule is
    in every snapshot (sensitive_rule) and the app reports only "covered";
  * nothing is recorded: the server stores who / when / how long / what was
    allowed — no picture, no pointer history;
  * only the two people can read a session (anyone else: 404); only the
    helped person reads its audit trail (history + log).

Endpoints (Token auth), all under /api/v1/:
  GET  remote-support                       my open sessions (both sides)
  POST remote-support {user_id, role, minutes?}  circle ask; role = my role
       ("helper": I offer to help user_id; "helped": I ask user_id for help)
  POST remote-support/code {minutes?}       I need help: make a one-time code
  POST remote-support/join-code {code}      helper uses her code
  GET  remote-support/history               sessions where I was helped (audit)
  GET  remote-support/<id>                  snapshot (the two people only)
  POST remote-support/<id>/accept           helper agrees | she says yes (live)
  POST remote-support/<id>/decline          either side, before live
  POST remote-support/<id>/end              either side, any open state
  POST remote-support/<id>/call {call_id}   link the live 1:1 call carrying it
  POST rt/send {topic:"support.guide", payload:{session_id, kind, x, y, ...}}
       helper -> her screen (arrow | circle | tap | clear), live only
  POST rt/send {topic:"support.screen", payload:{session_id, covered}}
       her phone -> helper: a private page is covered now (never which)

Real-time (rt/events): support.state {session_id, state} = re-fetch;
support.guide {session_id, kind, x, y, ...} (to her); support.screen
{session_id, covered} (to the helper).
"""
from __future__ import annotations

import logging
from datetime import timedelta

from django.core.cache import cache
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.views import APIView

from . import push as PUSH
from . import views_c2_calls as C2
from . import views_group_calls as G
from .i18n import req_lang
from .logic import call_signal as CS
from .logic import remote_support as R
from .models import (CallRecord, RemoteSupportLog, RemoteSupportSession, RtEvent,
                     User)

log = logging.getLogger("assisto.remote_support")

HISTORY_MAX = 100


def _err(lang, key, status=400, **extra):
    body = {"detail": R.text(key, lang), "code": key}
    body.update(extra)
    return Response(body, status=status)


def _truthy(v):
    return v in (True, "true", "1", 1, "yes", "on")


def _side(s, user):
    if s.helped_id == user.pk:
        return "helped"
    if s.helper_id and s.helper_id == user.pk:
        return "helper"
    return None


def _session_for(user, pk):
    """(session, my side) for one of its two people; (None, None) otherwise
    — nobody else can tell a session exists."""
    s = RemoteSupportSession.objects.filter(pk=pk).filter(
        Q(helped=user) | Q(helper=user)).first()
    if s is None:
        return None, None
    return s, _side(s, user)


def _log(s, what, by=None):
    try:
        RemoteSupportLog.objects.create(session=s, what=what[:16], by=by)
    except Exception:
        log.exception("remote-support log lost (%s, %s)", s.pk, what)


def _publish(s, topic, payload=None, to=("helped", "helper")):
    ids = []
    if "helped" in to:
        ids.append(s.helped_id)
    if "helper" in to and s.helper_id:
        ids.append(s.helper_id)
    seq = 0
    for uid in dict.fromkeys(ids):
        try:
            with transaction.atomic():
                C2.rt_order_lock(uid)
                seq = RtEvent.objects.create(
                    user_id=uid, topic=topic,
                    payload=dict(payload or {}, session_id=s.id)).id
        except Exception:
            log.exception("remote-support publish %s lost (user=%s)", topic, uid)
    return seq


def _changed(s):
    _publish(s, "support.state", {"state": s.state})


def _push(user, key, other_name, s):
    """Tray notice for the other person. Only once the app ships the
    'remote_support' push kind (with mockup 04); until then the RtEvent is
    the only signal (no other kind is reused: an old build would open the
    wrong screen)."""
    if "remote_support" not in PUSH.KINDS:
        return
    bn, en = R.T[key]
    PUSH.safe_push(user, "remote_support", bn % other_name, en % other_name,
                   data={"session_id": str(s.id)}, high_priority=True)


def _close(s, reason, by="", now=None, by_user=None):
    """Close an open session (idempotent). Publishes support.state."""
    if s.state == "closed":
        return s
    now = now or timezone.now()
    s.state = "closed"
    s.end_reason = reason
    s.ended_by = by
    s.ended_at = now
    s.code = None
    s.save(update_fields=["state", "end_reason", "ended_by", "ended_at", "code"])
    if not RemoteSupportSession.objects.filter(helped_id=s.helped_id,
                                               state="live").exists():
        cache.delete(_live_key(s.helped_id))
    _book_relay(s, now)
    _log(s, reason, by_user)
    _changed(s)
    return s


def sweep(s, now=None):
    """Lazy timers: ask / code / consent expiry, the hard time limit, the
    linked call ending, a block made meanwhile."""
    if s.state == "closed":
        return s
    now = now or timezone.now()
    if s.helper_id and G.blocked_between(s.helped_id, s.helper_id):
        return _close(s, "blocked", "system", now)
    if s.state in R.WAITING_STATES and s.expires_at and now >= s.expires_at:
        return _close(s, "expired", "system", now)
    if s.state == "live":
        if s.live_until and now >= s.live_until:
            return _close(s, "time_up", "system", now)
        if s.call_id:
            rec = CallRecord.objects.filter(pk=s.call_id).first()
            if rec is not None:
                C2.sweep(rec, now)
                rec.refresh_from_db()
            if rec is None or not CS.is_live(rec.state):
                return _close(s, "call_ended", "system", now)
    return s


def sweep_user(user, now=None):
    now = now or timezone.now()
    for s in RemoteSupportSession.objects.filter(
            Q(helped=user) | Q(helper=user), state__in=R.OPEN_STATES):
        sweep(s, now)


def sweep_all(now=None):
    """For the minute cron (wired at merge): closes every overdue session."""
    now = now or timezone.now()
    n = 0
    for s in RemoteSupportSession.objects.filter(state__in=R.OPEN_STATES):
        if sweep(s, now).state == "closed":
            n += 1
    return n


def _busy(user, exclude=None):
    """One open session per person at a time (either side)."""
    qs = RemoteSupportSession.objects.filter(
        Q(helped=user) | Q(helper=user), state__in=R.OPEN_STATES)
    if exclude is not None:
        qs = qs.exclude(pk=exclude.pk)
    return qs.exists()


def _hit(key, limit, window):
    """Count one try; True when the limit was already reached."""
    n = cache.get(key, 0)
    if n >= limit:
        return True
    cache.set(key, n + 1, window)
    return False


# ---------------------------------------------------------------- views of data
def _name(user):
    return PUSH.display_name(user).strip() if user is not None else ""


def _relation(owner, peer_id):
    """How `owner` labels `peer_id` in her circle ('son', a custom label),
    or ''."""
    if not peer_id:
        return ""
    e = G.my_edge(owner, peer_id)
    if e is None:
        return ""
    return (e.custom_label or e.relation or "").strip()


def _edge_id(me, other):
    if other is None:
        return None
    e = G.my_edge(me, other.pk)
    return e.pk if e is not None else None


def screen_call_allowed(caller, callee):
    """The 1:1 VIDEO call that carries her screen may be placed without a
    video plan: the helped person (caller) has a LIVE session with this
    helper. It carries her SCREEN, not a camera conversation; the circle /
    block rules of the call stay as they are."""
    if caller is None or callee is None:
        return False
    # no SQL on the ordinary call path: only someone with a live session
    # (cache flag set at her yes, cleared at the close) is looked up
    if not cache.get(_live_key(caller.pk)):
        return False
    now = timezone.now()
    for s in RemoteSupportSession.objects.filter(helped=caller, helper=callee,
                                                 state="live"):
        sweep(s, now)
        if s.state != "live":
            continue
        # owner 016: inside the 40 % rule — never while Profit Guard is
        # "over", never past the monthly free relayed minutes
        if guard_over() or free_relay_used(caller, now) >= R.FREE_RELAY_MIN_MONTH:
            return False
        if not s.free_call:
            s.free_call = True
            s.save(update_fields=["free_call"])
        return True
    return False


def _live_key(user_id):
    return "rs:live:%s" % user_id


def guard_over():
    try:
        from . import billing
        g = billing.guard_state()
        # over = cost above 60 % of net revenue; with no revenue at all, any
        # cost already breaks the 40 % rule
        return bool(g.get("over")) or (float(g.get("rev7d") or 0) <= 0
                                       and float(g.get("cost7d") or 0) > 0)
    except Exception:
        log.exception("remote support: profit guard read failed")
        return True          # cannot tell: no free exception


def free_relay_used(user, now=None):
    """Relayed minutes of her free screen calls this calendar month."""
    from django.db.models import Sum
    now = timezone.localtime(now or timezone.now())
    month0 = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    return RemoteSupportSession.objects.filter(
        helped=user, free_call=True, created_at__gte=month0).aggregate(
        s=Sum("relay_min"))["s"] or 0


def relay_bdt_per_min():
    """Worst-case ৳ for ONE relayed minute of a screen call (both directions
    leave our TURN server once, at R.RELAY_WORST_KBPS, at the configured
    egress price, at >= ৳125 / USD)."""
    from django.conf import settings
    from . import turn_monitor as TM
    from .logic import plan_book as BOOK
    price = float(getattr(settings, "TURN_EGRESS_USD_PER_GB", 0.1093))
    try:
        from . import billing
        usd_bdt = float(billing.cfg().get("usd_bdt") or 0)
    except Exception:
        usd_bdt = 0.0
    usd_bdt = max(usd_bdt, BOOK.SAFETY_USD_BDT)
    return TM.usd_for_bytes(TM.bytes_per_min_estimate(R.RELAY_WORST_KBPS),
                            price) * usd_bdt


def _book_relay(s, now):
    """Session over: book its relayed minutes to Profit Guard (video cost)
    and, for a free screen call, end the call too (the exception ends with
    the session)."""
    if not s.call_id:
        return
    rec = CallRecord.objects.filter(pk=s.call_id).first()
    if rec is None:
        return
    try:
        sess = C2.session_of(rec)
    except Exception:
        sess = None
    try:
        if s.free_call and CS.is_live(rec.state):
            C2.end_call(rec, "hangup", by="server", now=now, sess=sess)
            rec.refresh_from_db()
    except Exception:
        log.exception("remote support: ending the free screen call failed")
    if sess is None or not sess.relayed:
        return
    starts = [t for t in (s.accepted_at, sess.connected_at) if t]
    start = max(starts) if starts else None
    end = min([t for t in (now, getattr(rec, "ended_at", None)) if t])
    mins = R.relay_minutes(start, end)
    if mins <= 0:
        return
    s.relay_min = mins
    s.save(update_fields=["relay_min"])
    try:
        from . import billing
        billing.record_cost("video", mins * relay_bdt_per_min())
    except Exception:
        log.exception("remote support: relay cost not booked")


def snapshot(s, me, request=None, lang="bn"):
    side = _side(s, me)
    other = s.helper if side == "helped" else s.helped
    other_name = _name(other)
    live = s.state == "live"
    now = timezone.now()
    body = {
        "session_id": s.id, "state": s.state, "my_side": side,
        "asked_by": s.asked_by, "via": s.via,
        "other": {"user_id": other.pk if other else None, "name": other_name,
                  "relation": _relation(me, other.pk if other else None),
                  "photo_url": C2.photo_of(other, request)[0] if other else "",
                  "in_circle": bool(other and G.my_edge(me, other.pk)),
                  # my circle edge to them: the app places the 1:1 call on it
                  "member_id": _edge_id(me, other)},
        "my_step": ("accept" if R.accept_step(s.state, side) else ""),
        "sharing": live,                                  # the visible state
        "view_only": True,                 # always (permanent owner rule)
        "can_control": R.CAN_CONTROL,      # always False
        "covered": s.covered,
        "max_minutes": s.max_minutes,
        "expires_at": s.expires_at.isoformat() if s.expires_at else None,
        "accepted_at": s.accepted_at.isoformat() if s.accepted_at else None,
        "live_until": s.live_until.isoformat() if s.live_until else None,
        "seconds_left": max(0, int((s.live_until - now).total_seconds()))
        if live and s.live_until else None,
        "ended_at": s.ended_at.isoformat() if s.ended_at else None,
        "end_reason": s.end_reason, "ended_by": s.ended_by,
        "call_id": s.call_id,
        "sensitive_rule": R.SENSITIVE_RULE,
        "recorded": False,
    }
    if side == "helped":
        if s.state in R.WAITING_STATES:
            body["consent"] = R.consent_sheet(lang, other_name, s.via,
                                              s.code or "")
        if live:
            body["bar"] = R.text("bar_helped", lang, other_name or "?")
        body["log"] = [{"what": l.what, "at": l.at.isoformat(),
                        "by_me": l.by_id == me.pk} for l in s.log.all()]
    else:
        if live:
            body["bar"] = R.text("bar_helper", lang, other_name or "?")
            body["note"] = R.text("helper_note", lang, other_name or "?")
            if s.covered:
                body["covered_text"] = R.text("screen_covered", lang)
    return body


def _history_row(s, lang):
    return {"session_id": s.id, "helper_id": s.helper_id,
            "helper_name": _name(s.helper), "via": s.via,
            "asked_by": s.asked_by, "state": s.state,
            "created_at": s.created_at.isoformat(),
            "accepted_at": s.accepted_at.isoformat() if s.accepted_at else None,
            "ended_at": s.ended_at.isoformat() if s.ended_at else None,
            "seconds": R.duration_s(s.accepted_at, s.ended_at),
            "end_reason": s.end_reason, "ended_by": s.ended_by}


# ---------------------------------------------------------------- endpoints
class SupportListView(APIView):
    def get(self, request):
        me = request.user
        lang = req_lang(request)
        sweep_user(me)
        qs = RemoteSupportSession.objects.filter(
            Q(helped=me) | Q(helper=me), state__in=R.OPEN_STATES) \
            .select_related("helped", "helper")
        return Response({"sessions": [snapshot(s, me, request, lang)
                                      for s in qs[:10]]})

    def post(self, request):
        """Circle ask: {user_id, role} where role is MY role."""
        me = request.user
        lang = req_lang(request)
        d = request.data or {}
        role = d.get("role")
        if role not in R.ROLES:
            return Response({"detail": "role", "code": "bad_role"}, status=400)
        try:
            other_id = int(d.get("user_id"))
        except (TypeError, ValueError):
            return Response({"detail": "user_id", "code": "bad_user"}, status=400)
        other = User.objects.filter(pk=other_id).first()
        if other is None or other.pk == me.pk or G.my_edge(me, other.pk) is None:
            return _err(lang, "not_circle", status=403)
        if G.blocked_between(me.pk, other.pk):
            return _err(lang, "unavailable", status=403)
        if _hit("rsask:%s" % me.pk, R.ASKS_PER_HOUR, 3600):
            return _err(lang, "too_many_asks", status=429)
        sweep_user(me)
        sweep_user(other)
        if _busy(me) or _busy(other):
            return _err(lang, "busy", status=409)
        helped, helper = (other, me) if role == "helper" else (me, other)
        state = R.first_state(role)
        now = timezone.now()
        s = RemoteSupportSession.objects.create(
            helped=helped, helper=helper, asked_by=role, via="circle",
            state=state, max_minutes=R.clamp_minutes(d.get("minutes"), "circle"),
            expires_at=now + timedelta(seconds=R.ASK_TTL_S))
        _log(s, "asked", me)
        _changed(s)
        _push(other, "push_offer" if role == "helper" else "push_ask",
              _name(me), s)
        return Response(snapshot(s, me, request, lang), status=201)


class SupportCodeView(APIView):
    """She needs help from someone outside her circle (or prefers a code):
    a one-time 6-digit code, good for 10 minutes."""
    def post(self, request):
        me = request.user
        lang = req_lang(request)
        if _hit("rscodes:%s" % me.pk, R.CODES_PER_HOUR, 3600):
            return _err(lang, "too_many_asks", status=429)
        sweep_user(me)
        if _busy(me):
            return _err(lang, "busy", status=409)
        now = timezone.now()
        s = None
        for _ in range(12):
            code = R.new_code()
            with transaction.atomic():
                if RemoteSupportSession.objects.filter(
                        code=code, state="asking",
                        expires_at__gt=now).exists():
                    continue          # a live code clash: draw again
                s = RemoteSupportSession.objects.create(
                    helped=me, asked_by="helped", via="code", code=code,
                    state="asking",
                    max_minutes=R.clamp_minutes(
                        (request.data or {}).get("minutes"), "code"),
                    expires_at=now + timedelta(seconds=R.CODE_TTL_S))
            break
        if s is None:
            return Response({"detail": "try again", "code": "busy"}, status=503)
        _log(s, "code", me)
        return Response(snapshot(s, me, request, lang), status=201)


class SupportJoinCodeView(APIView):
    """Helper types her code -> her consent sheet shows his name."""
    def post(self, request):
        me = request.user
        lang = req_lang(request)
        key = "rscode:%s" % me.pk
        if cache.get(key, 0) >= R.CODE_TRIES:
            return _err(lang, "too_many", status=429)
        code = R.norm_code((request.data or {}).get("code"))
        now = timezone.now()
        s = RemoteSupportSession.objects.filter(
            code=code, state="asking", via="code",
            expires_at__gt=now).first() if code else None
        if s is None:
            cache.set(key, cache.get(key, 0) + 1, R.CODE_TRIES_WINDOW_S)
            return _err(lang, "bad_code", status=404)
        if s.helped_id == me.pk:
            return _err(lang, "own_code", status=400)
        if G.blocked_between(s.helped_id, me.pk):
            # neutral, and the code is burnt: she makes a new one
            _close(s, "blocked", "system", now)
            return _err(lang, "bad_code", status=404)
        sweep_user(me)
        if _busy(me):
            return _err(lang, "busy", status=409)
        with transaction.atomic():
            n = RemoteSupportSession.objects.filter(
                pk=s.pk, state="asking", code=code, helper__isnull=True).update(
                helper=me, code=None, state="consent",
                expires_at=now + timedelta(seconds=R.CONSENT_TTL_S))
        if n != 1:                       # someone else used it a moment ago
            return _err(lang, "bad_code", status=404)
        s.refresh_from_db()
        _log(s, "code_used", me)
        _changed(s)
        _push(s.helped, "push_ready", _name(me), s)
        return Response(snapshot(s, me, request, lang))


class SupportHistoryView(APIView):
    """Audit for the person who was helped: who, when, how long. The
    helper's side is not listed here."""
    def get(self, request):
        me = request.user
        lang = req_lang(request)
        sweep_user(me)
        qs = RemoteSupportSession.objects.filter(helped=me).exclude(
            via="code", helper__isnull=True).select_related("helper")
        return Response({"sessions": [_history_row(s, lang)
                                      for s in qs[:HISTORY_MAX]]})


class SupportDetailView(APIView):
    def get(self, request, pk):
        me = request.user
        lang = req_lang(request)
        s, side = _session_for(me, pk)
        if s is None:
            return _err(lang, "not_found", status=404)
        sweep(s)
        return Response(snapshot(s, me, request, lang))


class _Action(APIView):
    def post(self, request, pk):
        me = request.user
        lang = req_lang(request)
        s, side = _session_for(me, pk)
        if s is None:
            return _err(lang, "not_found", status=404)
        with transaction.atomic():
            s = RemoteSupportSession.objects.select_for_update().get(pk=s.pk)
            sweep(s)
            return self.act(request, s, side, me, lang)


class SupportAcceptView(_Action):
    def act(self, request, s, side, me, lang):
        if s.state == "closed":
            return _err(lang, "closed", status=410)
        nxt = R.accept_step(s.state, side)
        if nxt is None:
            return _err(lang, "not_yours", status=409)
        now = timezone.now()
        if nxt == "consent":
            s.state = "consent"
            s.expires_at = now + timedelta(seconds=R.CONSENT_TTL_S)
            s.save(update_fields=["state", "expires_at"])
            _log(s, "helper_ok", me)
            _push(s.helped, "push_ready", _name(me), s)
        else:
            if G.blocked_between(s.helped_id, s.helper_id):
                _close(s, "blocked", "system", now)
                return _err(lang, "unavailable", status=403)
            s.state = "live"
            s.accepted_at = now
            s.live_until = now + timedelta(minutes=s.max_minutes)
            s.expires_at = None
            s.save(update_fields=["state", "accepted_at", "live_until",
                                  "expires_at"])
            cache.set(_live_key(s.helped_id), 1, s.max_minutes * 60 + 60)
            _log(s, "allowed", me)
        _changed(s)
        return Response(snapshot(s, me, request, lang))


class SupportDeclineView(_Action):
    def act(self, request, s, side, me, lang):
        if s.state == "closed":
            return _err(lang, "closed", status=410)
        if s.state == "live":
            return _err(lang, "unavailable", status=409, hint="end")
        reason = "canceled" if s.asked_by == side else "declined"
        _close(s, reason, side, by_user=me)
        return Response(snapshot(s, me, request, lang))


class SupportEndView(_Action):
    """Either side, any open state, at once. Ending twice is fine."""
    def act(self, request, s, side, me, lang):
        if s.state != "closed":
            _close(s, "ended" if s.state == "live" else
                   ("canceled" if s.asked_by == side else "declined"),
                   side, by_user=me)
        return Response(snapshot(s, me, request, lang))


class SupportCallView(_Action):
    """Link the live 1:1 call that carries the screen (placed through the
    normal circle/calls flow). The session then ends with that call."""
    def act(self, request, s, side, me, lang):
        if s.state == "closed":
            return _err(lang, "closed", status=410)
        try:
            cid = int((request.data or {}).get("call_id"))
        except (TypeError, ValueError):
            return _err(lang, "bad_call")
        rec = CallRecord.objects.filter(pk=cid).first()
        pair = {s.helped_id, s.helper_id}
        if (rec is None or {rec.caller_id, rec.callee_id} != pair
                or not CS.is_live(rec.state)):
            return _err(lang, "bad_call", status=409)
        s.call = rec
        s.save(update_fields=["call"])
        _changed(s)
        return Response(snapshot(s, me, request, lang))


# ---------------------------------------------------------------- rt/send
def _produce_support(request, topic, payload):
    lang = req_lang(request)
    me = request.user
    try:
        sid = int(payload.get("session_id"))
    except (TypeError, ValueError):
        return {"detail": R.text("not_found", lang), "code": "not_found"}, 404
    s, side = _session_for(me, sid)
    if s is None:
        return {"detail": R.text("not_found", lang), "code": "not_found"}, 404
    sweep(s)
    if s.state != "live":
        return {"detail": R.text("not_live", lang), "code": "not_live",
                "state": s.state}, 410
    if topic == "support.guide":
        if side != "helper":
            return {"detail": R.text("helper_only", lang),
                    "code": "helper_only"}, 403
        hint = R.clean_guide(payload)
        if hint is None:
            return {"detail": R.text("bad_guide", lang), "code": "bad_guide"}, 422
        if _hit("rsguide:%s" % s.pk, R.GUIDE_PER_10S, 10):
            return {"detail": R.text("slow_down", lang), "code": "slow_down"}, 429
        seq = _publish(s, "support.guide", hint, to=("helped",))
        return {"ok": True, "seq": seq}, 201
    if topic == "support.screen":
        if side != "helped":
            return {"detail": R.text("helped_only", lang),
                    "code": "helped_only"}, 403
        covered = _truthy(payload.get("covered"))
        if covered != s.covered:
            s.covered = covered
            s.save(update_fields=["covered"])
        seq = _publish(s, "support.screen", {"covered": covered},
                       to=("helper",))
        return {"ok": True, "seq": seq}, 201
    return {"detail": "bad topic", "code": "bad_topic"}, 422


C2.register_producer("support.", _produce_support)
