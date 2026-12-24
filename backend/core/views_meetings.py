"""meetings — office / team meetings ENGINE (row 60, P2 #14; mockup 05).

Held on a branch until the owner says yes to mockup 05: no app screen uses
these endpoints yet. A meeting is a THIN layer over My Circle group calls
(views_group_calls): the live audio/video is an ordinary GroupCall room, so
ringing, the offer/answer/ICE relay (rt/send call.signal), TURN, sweeps,
the 8-person mesh limit and the block rules are the group-call ones.

Rules (server-enforced):
  * only people inside a meeting (host + admitted) can read it or its
    minutes; anyone else gets 404 (a waiting person sees only the lobby);
  * join by code: waiting room ON -> the host must admit; OFF -> straight
    in; a block with the host refuses with a neutral reason; denied or
    removed people cannot come back with the code; wrong codes are
    rate-limited per user;
  * host-only: admit, deny, remove, edit, end, make / fix / send minutes;
  * AI notes are OFF by default; the host can switch them ON only before
    the meeting starts; entering a meeting with AI notes on needs the
    phone to confirm the notice was shown (ai_notice_seen); each phone
    sends only its OWN speaker's transcribed words (never audio);
  * minutes go through the shared AI router (core.ai.generate: the host's
    level/credit rules, PII masked): charged once per language, refunded
    when the answer is cut or unusable (generate itself refunds when no
    provider answers); participants see minutes only after the host sends.

Endpoints (Token auth), all under /api/v1/:
  GET   meetings                         my meetings (host or admitted)
  POST  meetings {title, kind?, scheduled_at?, duration_min?, waiting_room?,
                  ai_notes?}
  POST  meetings/join-code {code}        code or link -> lobby / snapshot
  GET   meetings/<id>                    snapshot (inside) | lobby (waiting)
  PATCH meetings/<id>                    host edit
  POST  meetings/<id>/admit|deny|remove {user_id}
  POST  meetings/<id>/enter {ai_notice_seen?}   into the live call
  POST  meetings/<id>/leave
  POST  meetings/<id>/end
  POST  meetings/<id>/notes {text}
  GET   meetings/<id>/minutes[?lang=]
  POST  meetings/<id>/minutes            host: write minutes in my language
  PATCH meetings/<id>/minutes {lang, short?, decisions?, tasks?, open_questions?}
  POST  meetings/<id>/minutes/send {lang}

Real-time (rt/events): meeting.state {meeting_id} = re-fetch;
meeting.minutes {meeting_id, lang} = minutes were sent. The call itself
uses the group.* events of views_group_calls (room_id in the snapshot).
"""
from __future__ import annotations

import json
import logging
from datetime import timedelta

from django.core.cache import cache
from django.db import IntegrityError, transaction
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework.response import Response
from rest_framework.views import APIView

from . import push as PUSH
from . import views_c2_calls as C2
from . import views_group_calls as G
from .i18n import req_lang
from .logic import group_call as GC
from .logic import meeting as M
from .models import (GroupCall, GroupCallMember, TeamMeeting, TeamMeetingMinutes,
                     TeamMeetingNote, TeamMeetingParticipant, RtEvent)

log = logging.getLogger("assisto.meetings")

MINUTES_BUSY_S = 180
MAX_OPEN_HOSTED = 30
MAX_WAITING = 50


def _err(lang, key, status=400, **extra):
    body = {"detail": M.text(key, lang), "code": key}
    body.update(extra)
    return Response(body, status=status)


def _truthy(v):
    return v in (True, "true", "1", 1, "yes", "on")


# ---------------------------------------------------------------- lookups
def _seat(meeting, user):
    return meeting.people.filter(user=user).first()


def _inside(meeting, user):
    """My participant row when I may read the meeting, else None."""
    p = _seat(meeting, user)
    return p if p is not None and p.state in M.INSIDE else None


def _meeting_for(user, pk):
    """(meeting, my row) when I am inside; (None, None) otherwise — a
    non-participant can never tell a meeting exists."""
    m = TeamMeeting.objects.filter(pk=pk).first()
    if m is None:
        return None, None
    p = _inside(m, user)
    return (m, p) if p is not None else (None, None)


def _inside_ids(meeting):
    return list(meeting.people.filter(state__in=M.INSIDE)
                .values_list("user_id", flat=True))


# ---------------------------------------------------------------- events
def _publish(meeting, topic, payload=None, user_ids=None):
    ids = user_ids if user_ids is not None else _inside_ids(meeting)
    for uid in dict.fromkeys(ids):
        try:
            with transaction.atomic():
                C2.rt_order_lock(uid)
                RtEvent.objects.create(
                    user_id=uid, topic=topic,
                    payload=dict(payload or {}, meeting_id=meeting.id))
        except Exception:
            log.exception("meetings publish %s lost (user=%s)", topic, uid)


def _changed(meeting, extra_ids=()):
    _publish(meeting, "meeting.state",
             user_ids=_inside_ids(meeting) + list(extra_ids))


# ---------------------------------------------------------------- call link
def _live_room(meeting):
    """The meeting's live GroupCall room (after group-call bookkeeping), or
    None. People whose seat the group call ended are no longer in the call."""
    room = GroupCall.objects.filter(pk=meeting.room_id).first() \
        if meeting.room_id else None
    if room is None:
        return None
    G.sync(room)
    room.refresh_from_db()
    gone = set(room.members.filter(state__in=GC.END_STATES)
               .values_list("user_id", flat=True))
    if room.state != "live":
        # the call ended with one person left: they stay in the meeting
        # (waiting for others); a new room opens when someone enters. Only
        # people who had left BEFORE the end are out of the call.
        meeting.room = None
        meeting.save(update_fields=["room"])
        left_before = list(room.members.filter(
            state="left", left_at__lt=room.ended_at)
            .values_list("user_id", flat=True))
        meeting.people.filter(in_call=True, user_id__in=left_before) \
            .update(in_call=False)
        return None
    if gone:
        meeting.people.filter(in_call=True, user_id__in=gone) \
            .update(in_call=False)
    return room


def _open_room(meeting, me, now):
    """Put `me` into the meeting's call: join the live room, or open a new
    GroupCall room once two people are in. Returns the room or None (alone)."""
    room = _live_room(meeting)
    if room is not None:
        G.join(room, me, now=now)
        meeting.people.filter(user=me).update(in_call=True)
        return room
    present = list(meeting.people.filter(in_call=True).exclude(user=me)
                   .values_list("user_id", flat=True))
    if not present:
        return None
    room = GroupCall.objects.create(host=meeting.host, kind=meeting.kind)
    for uid in present:
        GroupCallMember.objects.create(room=room, user_id=uid, state="joined",
                                       joined_at=now)
    # others already waiting in the meeting pair up first (each is the
    # offerer of the legs it opens), then I offer to everyone
    for uid in present[1:]:
        G.open_legs(room, meeting.people.get(user_id=uid).user, now)
    G.join(room, me, now=now)
    meeting.people.filter(user=me).update(in_call=True)
    meeting.room = room
    meeting.save(update_fields=["room"])
    return room


# ---------------------------------------------------------------- views of data
def _person(p, me, request):
    u = p.user
    photo = C2.photo_of(u, request)
    return {"user_id": u.pk, "name": PUSH.display_name(u).strip(),
            "state": p.state, "host": p.state == "host",
            "in_call": p.in_call, "is_me": u.pk == me.pk,
            "photo_url": photo[0], "photo_v": photo[1]}


def snapshot(meeting, me, request=None, lang="bn"):
    mine = _seat(meeting, me)
    is_host = mine is not None and mine.state == "host"
    shown = ("host", "admitted", "waiting") if is_host else M.INSIDE
    people = [_person(p, me, request) for p in
              meeting.people.filter(state__in=shown).select_related("user")]
    states = list(meeting.people.values_list("state", flat=True))
    langs = TeamMeetingMinutes.objects.filter(meeting=meeting, status="ready")
    if not is_host:
        langs = langs.filter(sent_at__isnull=False)
    return {
        "meeting_id": meeting.id, "title": meeting.title, "kind": meeting.kind,
        "state": meeting.state,
        "scheduled_at": meeting.scheduled_at.isoformat()
        if meeting.scheduled_at else None,
        "duration_min": meeting.duration_min,
        "started_at": meeting.started_at.isoformat()
        if meeting.started_at else None,
        "ended_at": meeting.ended_at.isoformat() if meeting.ended_at else None,
        "code": meeting.code, "link_path": M.link_path(meeting.code),
        "waiting_room": meeting.waiting_room, "ai_notes": meeting.ai_notes,
        "ai_notice": M.text("ai_notice", lang) if meeting.ai_notes else "",
        "host_id": meeting.host_id, "is_host": is_host,
        "my_state": mine.state if mine else "",
        "in_call": bool(mine and mine.in_call),
        "room_id": meeting.room_id,
        "people": people, "max": M.MAX_PEOPLE, "max_minutes": M.MAX_MINUTES,
        "seats_used": M.seats_used(states),
        "waiting": states.count("waiting") if is_host else 0,
        "minutes_langs": sorted(langs.values_list("lang", flat=True)),
        **({"minutes_price": price_block(meeting, me, lang)}
           if is_host and meeting.ai_notes else {}),
    }


def _minutes_input(meeting, lang, worst=False):
    """(system, prompt) exactly as ai.generate will send them (worst=True:
    the longest notes the AI can ever get)."""
    from . import ai_prompt as P
    names = {p.user_id: PUSH.display_name(p.user).strip() for p in
             meeting.people.select_related("user")}
    if worst:
        data = M.worst_notes_text()
    else:
        lines = list(meeting.note_lines.values_list("user_id", "text"))
        data = M.notes_text([(names.get(uid, "?"), t) for uid, t in lines])
    when = (meeting.started_at or meeting.scheduled_at or meeting.created_at)
    task = M.minutes_task(meeting.title, timezone.localtime(when).date()
                          .isoformat(), _people_names(meeting), lang)
    system = P.system_prompt(P.PII_TOKEN_NOTE)
    prompt = task + (f"\n\n<data>\n{data}\n</data>" if data else "")
    return system, prompt


def minutes_price(meeting, lang, worst=False):
    """Profit Guard price of the minutes job for `meeting` (see price_of_input)."""
    return price_of_input(*_minutes_input(meeting, lang, worst=worst))


def worst_price_any(lang):
    """The dearest minutes job any meeting can make (longest title, a full
    room of 40-character names, notes at the cap) — for the lobby line."""
    from . import ai_prompt as P
    task = M.minutes_task("অ" * M.TITLE_MAX, "2026-12-31",
                          ["অ" * 40] * M.MAX_PEOPLE, lang)
    prompt = task + "\n\n<data>\n" + M.worst_notes_text() + "\n</data>"
    return price_of_input(P.system_prompt(P.PII_TOKEN_NOTE), prompt)


def price_of_input(system, prompt):
    """Profit Guard price (credits) of ONE minutes job for this meeting:
    the dearest model the LIVE router may use for it (medium tier, every
    main-class provider, unknown model = the dearest price row), input
    counted high (M.est_tokens), output = the cap + the thinking headroom of
    the configured effort; then >= 40 % worst-case profit on the cheapest
    credit (plan_book.level_credits), never below the pricing-table floor."""
    from . import ai as AI
    from . import ai_config as C
    from . import ai_router as AR
    from . import billing
    from .logic import ai_levels as AL
    from .logic import plan_book as BOOK
    from .logic import pricing
    conf = AR.cfg()
    prices = conf.get("prices") or {}
    in_tok = M.est_tokens(system) + M.est_tokens(prompt) + M.PROMPT_SLACK_TOKENS
    worst_usd = 0.0
    for prov in C.ORDER["main"]:
        model = C.model_for(conf, prov, "medium", "main")
        out_tok = M.MINUTES_OUT_TOKENS
        if model in C.EFFORT_MODELS:
            eff = C.effort_for(conf, "medium", "main")
            out_tok = min(AI._MAX_TOKENS_CAP,
                          out_tok + AI._THINK_HEADROOM.get(eff, max(AI._THINK_HEADROOM.values())))
        worst_usd = max(worst_usd, M.job_cost_usd(in_tok, out_tok,
                                                  AL.price_of(model, prices)))
    bcfg = billing.cfg()
    return max(BOOK.level_credits(worst_usd, bcfg.get("usd_bdt")),
               pricing.credit_cost("meeting_minutes", bcfg))


def price_block(meeting, me, lang):
    """Host only: the price shown BEFORE use (notes so far / worst case)."""
    return {"credits": minutes_price(meeting, lang),
            "max_credits": minutes_price(meeting, lang, worst=True),
            "balance": _balance(me)}


def _balance(me):
    """Spendable credits now (a paid plan's monthly pool lands first)."""
    from . import billing
    try:
        billing.ensure_monthly_pool(me)
        me.refresh_from_db(fields=["ai_credits"])
    except Exception:  # noqa: BLE001 — the price line never breaks the page
        log.exception("meetings: balance read failed")
    return int(getattr(me, "ai_credits", 0) or 0)


def lobby(meeting, me, lang="bn"):
    """What a WAITING person sees: no people list, no code, no minutes."""
    return {"meeting_id": meeting.id, "title": meeting.title,
            "host_name": PUSH.display_name(meeting.host).strip(),
            "state": meeting.state, "my_state": "waiting",
            "detail": M.text("waiting", lang),
            "ai_notes": meeting.ai_notes,
            "ai_notice": M.text("ai_notice", lang) if meeting.ai_notes else ""}


def _row(meeting, me):
    return {"meeting_id": meeting.id, "title": meeting.title,
            "kind": meeting.kind, "state": meeting.state,
            "scheduled_at": meeting.scheduled_at.isoformat()
            if meeting.scheduled_at else None,
            "duration_min": meeting.duration_min,
            "is_host": meeting.host_id == me.pk,
            "people": meeting.people.filter(state__in=M.INSIDE).count(),
            "code": meeting.code, "link_path": M.link_path(meeting.code),
            "ai_notes": meeting.ai_notes}


def _parse_when(raw):
    if raw in (None, ""):
        return None, True
    dt = parse_datetime(str(raw))
    if dt is None:
        return None, False
    if timezone.is_naive(dt):
        dt = timezone.make_aware(dt)
    return dt, True


# ---------------------------------------------------------------- endpoints
class MeetingsView(APIView):
    def get(self, request):
        me = request.user
        ids = TeamMeetingParticipant.objects.filter(
            user=me, state__in=M.INSIDE).values_list("meeting_id", flat=True)
        qs = TeamMeeting.objects.filter(pk__in=list(ids))
        if request.query_params.get("open") in ("1", "true"):
            qs = qs.filter(state__in=M.OPEN_STATES)
        return Response({"meetings": [_row(m, me) for m in qs[:100]],
                         "max": M.MAX_PEOPLE, "max_minutes": M.MAX_MINUTES,
                         "minutes_max_credits": worst_price_any(req_lang(request))})

    def post(self, request):
        me = request.user
        lang = req_lang(request)
        d = request.data or {}
        title = M.clean_title(d.get("title"))
        if not title:
            return _err(lang, "no_title")
        when, ok = _parse_when(d.get("scheduled_at"))
        if not ok:
            return Response({"detail": "scheduled_at", "code": "bad_time"},
                            status=400)
        kind = "voice" if d.get("kind") == "voice" else "video"
        if kind == "video":
            gate = G._video_gate(me)
            if not gate.get("allowed"):
                return G._video_refused(lang)
        if TeamMeeting.objects.filter(host=me, state__in=M.OPEN_STATES) \
                .count() >= MAX_OPEN_HOSTED:
            return Response({"detail": "too many open meetings",
                             "code": "too_many_open"}, status=429)
        meeting = None
        for _ in range(12):
            try:
                with transaction.atomic():
                    meeting = TeamMeeting.objects.create(
                        host=me, title=title, kind=kind, scheduled_at=when,
                        duration_min=M.clamp_minutes(
                            d.get("duration_min", M.DEFAULT_MINUTES)),
                        code=M.new_code(),
                        waiting_room=_truthy(d.get("waiting_room", True)),
                        ai_notes=_truthy(d.get("ai_notes", False)))
                    TeamMeetingParticipant.objects.create(
                        meeting=meeting, user=me, state="host",
                        admitted_at=timezone.now())
                break
            except IntegrityError:
                meeting = None       # code clash: draw again
        if meeting is None:
            return Response({"detail": "try again", "code": "busy"},
                            status=503)
        return Response(snapshot(meeting, me, request, lang), status=201)


class MeetingJoinCodeView(APIView):
    """POST {code} (or a /m/<code> link) -> 200 snapshot (inside), 202
    lobby (waiting room), 404 wrong code, 403 refused, 429 too many tries."""
    def post(self, request):
        me = request.user
        lang = req_lang(request)
        key = "mtcode:%s" % me.pk
        tries = cache.get(key, 0)
        if tries >= M.CODE_TRIES:
            return _err(lang, "too_many", status=429)
        code = M.norm_code((request.data or {}).get("code"))
        meeting = TeamMeeting.objects.filter(code=code).first() if code else None
        if meeting is None:
            cache.set(key, tries + 1, M.CODE_TRIES_WINDOW_S)
            return _err(lang, "bad_code", status=404)
        if meeting.state not in M.OPEN_STATES:
            return _err(lang, "closed", status=410)
        with transaction.atomic():
            meeting = TeamMeeting.objects.select_for_update().get(pk=meeting.pk)
            p = _seat(meeting, me)
            if p is not None:
                if p.state in M.INSIDE:
                    return Response(snapshot(meeting, me, request, lang))
                if p.state == "waiting":
                    return Response(lobby(meeting, me, lang), status=202)
                return _err(lang, "unavailable", status=403)
            if G.blocked_between(meeting.host_id, me.pk):
                return _err(lang, "unavailable", status=403)
            states = list(meeting.people.values_list("state", flat=True))
            state = M.join_state(meeting.waiting_room, False)
            if state == "admitted" and not M.can_admit(states):
                return _err(lang, "full", status=409, max=M.MAX_PEOPLE)
            if state == "waiting" and states.count("waiting") >= MAX_WAITING:
                return _err(lang, "full", status=409, max=M.MAX_PEOPLE)
            p = TeamMeetingParticipant.objects.create(
                meeting=meeting, user=me, state=state,
                admitted_at=timezone.now() if state == "admitted" else None)
        _changed(meeting)
        if p.state == "waiting":
            return Response(lobby(meeting, me, lang), status=202)
        return Response(snapshot(meeting, me, request, lang))


class MeetingDetailView(APIView):
    def get(self, request, pk):
        me = request.user
        lang = req_lang(request)
        m = TeamMeeting.objects.filter(pk=pk).first()
        p = _seat(m, me) if m is not None else None
        if p is None or p.state not in M.INSIDE + ("waiting",):
            return _err(lang, "not_found", status=404)
        if p.state == "waiting":
            return Response(lobby(m, me, lang), status=202)
        if m.state == "live":
            _live_room(m)
            m.refresh_from_db()
        return Response(snapshot(m, me, request, lang))

    def patch(self, request, pk):
        me = request.user
        lang = req_lang(request)
        m, p = _meeting_for(me, pk)
        if m is None:
            return _err(lang, "not_found", status=404)
        if p.state != "host":
            return _err(lang, "host_only", status=403)
        if m.state not in M.OPEN_STATES:
            return _err(lang, "closed", status=410)
        d = request.data or {}
        upd = []
        if "title" in d:
            t = M.clean_title(d.get("title"))
            if not t:
                return _err(lang, "no_title")
            m.title = t
            upd.append("title")
        if "scheduled_at" in d:
            when, ok = _parse_when(d.get("scheduled_at"))
            if not ok:
                return Response({"detail": "scheduled_at", "code": "bad_time"},
                                status=400)
            m.scheduled_at = when
            upd.append("scheduled_at")
        if "duration_min" in d:
            m.duration_min = M.clamp_minutes(d.get("duration_min"))
            upd.append("duration_min")
        if "waiting_room" in d:
            m.waiting_room = _truthy(d.get("waiting_room"))
            upd.append("waiting_room")
        if "ai_notes" in d:
            on = _truthy(d.get("ai_notes"))
            if on != m.ai_notes:
                if not M.may_toggle_ai_notes(m.state, on):
                    return _err(lang, "ai_on_late", status=409)
                m.ai_notes = on
                upd.append("ai_notes")
        if upd:
            m.save(update_fields=upd)
            _changed(m)
        return Response(snapshot(m, me, request, lang))


class _HostAction(APIView):
    """POST {user_id} by the host on one participant."""
    action = ""

    def post(self, request, pk):
        me = request.user
        lang = req_lang(request)
        m, p = _meeting_for(me, pk)
        if m is None:
            return _err(lang, "not_found", status=404)
        if p.state != "host":
            return _err(lang, "host_only", status=403)
        if m.state not in M.OPEN_STATES:
            return _err(lang, "closed", status=410)
        try:
            uid = int((request.data or {}).get("user_id"))
        except (TypeError, ValueError):
            uid = 0
        with transaction.atomic():
            m = TeamMeeting.objects.select_for_update().get(pk=m.pk)
            target = m.people.filter(user_id=uid).exclude(state="host") \
                .select_related("user").first()
            if target is None:
                return _err(lang, "not_found", status=404)
            res = self.apply(m, target, lang)
            if res is not None:
                return res
        _changed(m, extra_ids=[uid])
        return Response(snapshot(m, me, request, lang))


class MeetingAdmitView(_HostAction):
    def apply(self, m, target, lang):
        if target.state == "admitted":
            return None
        if target.state != "waiting":
            return _err(lang, "unavailable", status=409)
        if not M.can_admit(list(m.people.values_list("state", flat=True))):
            return _err(lang, "full", status=409, max=M.MAX_PEOPLE)
        target.state = "admitted"
        target.admitted_at = timezone.now()
        target.save(update_fields=["state", "admitted_at"])
        return None


class MeetingDenyView(_HostAction):
    def apply(self, m, target, lang):
        if target.state != "waiting":
            return _err(lang, "unavailable", status=409)
        target.state = "denied"
        target.save(update_fields=["state"])
        return None


class MeetingRemoveView(_HostAction):
    def apply(self, m, target, lang):
        room = _live_room(m)
        if room is not None and target.in_call:
            G.leave(G._locked(room), target.user)
        target.state = "removed"
        target.in_call = False
        target.save(update_fields=["state", "in_call"])
        return None


class MeetingEnterView(APIView):
    """POST {ai_notice_seen?} -> into the meeting's call. The host's first
    enter starts the meeting. With AI notes on, a phone that has not shown
    the notice gets 409 code=ai_notice (+ the text) and nothing changes."""
    def post(self, request, pk):
        me = request.user
        lang = req_lang(request)
        m, p = _meeting_for(me, pk)
        if m is None:
            mm = TeamMeeting.objects.filter(pk=pk).first()
            if mm is not None and _seat(mm, me) is not None and \
                    _seat(mm, me).state == "waiting":
                return _err(lang, "waiting", status=403)
            return _err(lang, "not_found", status=404)
        seq = G._latest_seq(me)
        now = timezone.now()
        with transaction.atomic():
            m = TeamMeeting.objects.select_for_update().get(pk=m.pk)
            p = _seat(m, me)
            if m.state not in M.OPEN_STATES:
                return _err(lang, "closed", status=410)
            if p.state != "host" and m.state != "live":
                return _err(lang, "not_live", status=409)
            if m.ai_notes and p.told_ai_at is None:
                if not _truthy((request.data or {}).get("ai_notice_seen")):
                    return _err(lang, "ai_notice", status=409,
                                notice=M.text("ai_notice", lang))
                p.told_ai_at = now
            for other in m.people.filter(in_call=True).exclude(user=me) \
                    .values_list("user_id", flat=True):
                if G.blocked_between(other, me.pk):
                    return _err(lang, "unavailable", status=403)
            room = _live_room(m)
            if room is not None and not p.in_call and GC.free_seats(list(
                    room.members.exclude(user=me)
                    .values_list("state", flat=True))) <= 0:
                return _err(lang, "full", status=409, max=M.MAX_PEOPLE)
            if m.state == "scheduled":
                m.state = "live"
                m.started_at = now
                m.save(update_fields=["state", "started_at"])
            p.in_call = True
            p.save(update_fields=["in_call", "told_ai_at"])
            room = _open_room(m, me, now)
        if room is not None:
            G._changed(room)
        _changed(m)
        body = snapshot(m, me, request, lang)
        body.update(seq=seq, ice=C2.ice_for(me))
        return Response(body)


class MeetingLeaveView(APIView):
    def post(self, request, pk):
        me = request.user
        lang = req_lang(request)
        m, p = _meeting_for(me, pk)
        if m is None:
            return _err(lang, "not_found", status=404)
        with transaction.atomic():
            m = TeamMeeting.objects.select_for_update().get(pk=m.pk)
            room = _live_room(m)
            if room is not None:
                G.leave(G._locked(room), me)
            m.people.filter(user=me).update(in_call=False)
            _live_room(m)
        _changed(m)
        return Response({"ok": True, "meeting_id": m.id, "state": m.state})


class MeetingEndView(APIView):
    """Host: end a live meeting (everyone's call ends) or cancel one that
    never started."""
    def post(self, request, pk):
        me = request.user
        lang = req_lang(request)
        m, p = _meeting_for(me, pk)
        if m is None:
            return _err(lang, "not_found", status=404)
        if p.state != "host":
            return _err(lang, "host_only", status=403)
        now = timezone.now()
        with transaction.atomic():
            m = TeamMeeting.objects.select_for_update().get(pk=m.pk)
            if m.state in M.OPEN_STATES:
                if m.room_id and m.room.state == "live":
                    G.end_room(G._locked(m.room), now, by="host")
                m.state = "ended" if m.state == "live" else "canceled"
                m.ended_at = now
                m.room = None
                m.save(update_fields=["state", "ended_at", "room"])
                m.people.update(in_call=False)
        _changed(m, extra_ids=list(m.people.filter(state="waiting")
                                   .values_list("user_id", flat=True)))
        return Response(snapshot(m, me, request, lang))


class MeetingNotesView(APIView):
    """POST {text}: one sentence my phone transcribed from MY voice."""
    def post(self, request, pk):
        me = request.user
        lang = req_lang(request)
        m, p = _meeting_for(me, pk)
        if m is None:
            return _err(lang, "not_found", status=404)
        if not m.ai_notes:
            return _err(lang, "ai_off", status=409)
        if m.state != "live":
            return _err(lang, "not_live", status=409)
        if not p.in_call or p.told_ai_at is None:
            return _err(lang, "not_in_call", status=409)
        line = M.clean_line((request.data or {}).get("text"))
        if not line:
            return Response({"detail": "empty", "code": "empty"}, status=400)
        if m.note_lines.count() >= M.NOTE_LINES_MAX:
            return Response({"ok": False, "code": "notes_full"}, status=409)
        TeamMeetingNote.objects.create(meeting=m, user=me, text=line)
        return Response({"ok": True}, status=201)


def _minutes_row(mm, lang):
    return {"lang": mm.lang, "status": mm.status, "edited": mm.edited,
            "sent": mm.sent_at is not None,
            "sent_at": mm.sent_at.isoformat() if mm.sent_at else None,
            "ai_written": True, "ai_badge": M.text("ai_badge", lang),
            **(mm.body or {})}


def _people_names(m):
    return [PUSH.display_name(p.user).strip() for p in
            m.people.filter(state__in=M.INSIDE).select_related("user")]


def _refund(user, meta):
    charged = int(meta.get("charged") or 0)
    if charged:
        try:
            from . import billing
            billing.credit(user, "adjust", charged, note="ai_refund",
                           spend_ref=meta.get("spend_ref") or None)
        except Exception:
            log.exception("meetings: minutes refund failed")
    return charged


class MeetingMinutesView(APIView):
    def get(self, request, pk):
        me = request.user
        lang = req_lang(request)
        m, p = _meeting_for(me, pk)
        if m is None:
            return _err(lang, "not_found", status=404)
        qs = TeamMeetingMinutes.objects.filter(meeting=m, status="ready")
        if p.state != "host":
            qs = qs.filter(sent_at__isnull=False)
        rows = {mm.lang: mm for mm in qs}
        want = request.query_params.get("lang") or lang
        pick = rows.get(want) or next(iter(rows.values()), None)
        body = {"meeting_id": m.id, "title": m.title,
                "minutes": _minutes_row(pick, lang) if pick else None,
                "langs": sorted(rows)}
        if p.state == "host":
            body["minutes_price"] = price_block(m, me, lang)
        return Response(body)

    def post(self, request, pk):
        """Host: write the minutes in my language (the one I use now)."""
        from . import ai
        me = request.user
        lang = req_lang(request)
        m, p = _meeting_for(me, pk)
        if m is None:
            return _err(lang, "not_found", status=404)
        if p.state != "host":
            return _err(lang, "host_only", status=403)
        lines = list(m.note_lines.values_list("user_id", "text"))
        if not lines:
            return _err(lang, "no_notes", status=409, charged=0)
        # Profit Guard price, shown before use: never charge more than the
        # price the app showed (expected_credits), never start without credits
        price = minutes_price(m, lang)
        expected = (request.data or {}).get("expected_credits")
        if expected is not None:
            try:
                expected = int(expected)
            except (TypeError, ValueError):
                expected = -1
            if price > expected:
                return _err(lang, "price_changed", status=409, charged=0,
                            minutes_price=price_block(m, me, lang))
        if _balance(me) < price:
            return _err(lang, "credits", status=402, charged=0,
                        minutes_price=price_block(m, me, lang))
        now = timezone.now()
        with transaction.atomic():
            TeamMeeting.objects.select_for_update().get(pk=m.pk)
            mm, created = TeamMeetingMinutes.objects.get_or_create(
                meeting=m, lang=lang,
                defaults={"status": "pending", "created_by": me})
            if not created:
                if mm.status == "ready":
                    body = _minutes_row(mm, lang)
                    body.update(charged=0, already=True)
                    return Response(body)
                if mm.status == "pending" and \
                        now - mm.updated_at < timedelta(seconds=MINUTES_BUSY_S):
                    return _err(lang, "busy", status=409)
                mm.status = "pending"
                mm.created_by = me
                mm.save(update_fields=["status", "created_by", "updated_at"])
        names = {p.user_id: PUSH.display_name(p.user).strip() for p in
                 m.people.select_related("user")}
        people = _people_names(m)
        data = M.notes_text([(names.get(uid, "?"), t) for uid, t in lines])
        when = (m.started_at or m.scheduled_at or m.created_at)
        task = M.minutes_task(m.title, timezone.localtime(when).date()
                              .isoformat(), people, lang)
        meta = {}
        try:
            out, _cost = ai.generate(task, data=data, tier="medium",
                                     max_tokens=M.MINUTES_OUT_TOKENS,
                                     feature="meeting_minutes", user=me, pii=True,
                                     out_meta=meta, charge_action="meeting_minutes",
                                     charge_min_credits=price)
        except ai.AIUnavailable as e:
            # generate itself returned any credit it took
            mm.status = "failed"
            mm.save(update_fields=["status", "updated_at"])
            key = e.reason if e.reason in ("no_key", "credits",
                                           "user_limit") else "ai_down"
            return _err(lang, key, status=402 if key == "credits" else 503,
                        reason=e.reason, charged=0)
        body = None if meta.get("truncated") else M.parse_minutes(out, people)
        if body is None:
            refunded = _refund(me, meta)
            mm.status = "failed"
            mm.save(update_fields=["status", "updated_at"])
            key = "ai_cut" if meta.get("truncated") else "ai_unclear"
            return _err(lang, key, status=200, ok=False, charged=0,
                        refunded=refunded)
        mm.status = "ready"
        mm.body = body
        mm.edited = False
        mm.charged = int(meta.get("charged") or 0)
        mm.save(update_fields=["status", "body", "edited", "charged",
                               "updated_at"])
        res = _minutes_row(mm, lang)
        res.update(ok=True, charged=mm.charged)
        return Response(res, status=201)

    def patch(self, request, pk):
        """Host fixes the AI's mistakes before sending (same validation)."""
        me = request.user
        lang = req_lang(request)
        m, p = _meeting_for(me, pk)
        if m is None:
            return _err(lang, "not_found", status=404)
        if p.state != "host":
            return _err(lang, "host_only", status=403)
        d = request.data or {}
        mm = TeamMeetingMinutes.objects.filter(meeting=m, status="ready",
                                           lang=d.get("lang") or lang).first()
        if mm is None:
            return _err(lang, "not_found", status=404)
        merged = dict(mm.body or {})
        for k in ("short", "decisions", "tasks", "open_questions"):
            if k in d:
                merged[k] = d[k]
        body = M.parse_minutes(json.dumps(merged), _people_names(m))
        if body is None:
            return Response({"detail": "short", "code": "bad_minutes"},
                            status=400)
        mm.body = body
        mm.edited = True
        mm.save(update_fields=["body", "edited", "updated_at"])
        return Response(_minutes_row(mm, lang))


class MeetingMinutesSendView(APIView):
    """Host: share the checked minutes with everyone in the meeting."""
    def post(self, request, pk):
        me = request.user
        lang = req_lang(request)
        m, p = _meeting_for(me, pk)
        if m is None:
            return _err(lang, "not_found", status=404)
        if p.state != "host":
            return _err(lang, "host_only", status=403)
        mm = TeamMeetingMinutes.objects.filter(
            meeting=m, status="ready",
            lang=(request.data or {}).get("lang") or lang).first()
        if mm is None:
            return _err(lang, "not_found", status=404)
        if mm.sent_at is None:
            mm.sent_at = timezone.now()
            mm.save(update_fields=["sent_at", "updated_at"])
            _publish(m, "meeting.minutes", {"lang": mm.lang},
                     user_ids=[u for u in _inside_ids(m) if u != me.pk])
        return Response(_minutes_row(mm, lang))


# ---------------------------------------------------------------- raise hand
HAND_PER_MIN = 20


def _produce_meeting(request, topic, payload):
    """rt/send meeting.hand {meeting_id, up}: someone IN the live call raises
    or lowers a hand; everyone inside gets meeting.hand {user_id, up}. Anyone
    else: 404 (a meeting's existence is never revealed)."""
    if topic != "meeting.hand":
        return {"detail": "bad topic", "code": "bad_topic"}, 422
    me = request.user
    try:
        mid = int(payload.get("meeting_id"))
    except (TypeError, ValueError):
        return {"detail": "not found"}, 404
    m, p = _meeting_for(me, mid)
    if m is None:
        return {"detail": "not found"}, 404
    if m.state != "live" or not p.in_call:
        return {"detail": "not in the call", "code": "not_in_call"}, 409
    key = "meet:hand:%s:%s" % (m.pk, me.pk)
    n = cache.get(key, 0)
    if n >= HAND_PER_MIN:
        return {"detail": "slow down", "code": "slow_down"}, 429
    cache.set(key, n + 1, 60)
    up = payload.get("up") is True
    _publish(m, "meeting.hand", {"user_id": me.pk, "up": up})
    return {"ok": True, "up": up}, 201


C2.register_producer("meeting.", _produce_meeting)
