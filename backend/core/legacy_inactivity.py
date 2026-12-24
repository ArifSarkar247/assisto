"""
legacy-inactivity — board row 60, digital legacy: the "if I don't respond"
rule (mockups 06_legacy_inactivity + 06_legacy_nominee_view).

The owner said yes to both mockups (24 Dec, owner_inbox/003): ON by default
(settings.LEGACY_INACTIVITY_ENABLED, env kill switch) — while switched off the
API answers 404, the cron command does nothing and the activity hook returns
at once. Screens: app/lib/legacy/ (the rule page and the nominee's page).

OWNER CONDITIONS (24 Dec): default window 60 days (30/60/90). Push, email and
in-app steps are FREE. SMS and call steps run ONLY when the SMS gateway is set
up AND their worst-case cost is covered inside the one-time legacy price
(Profit Guard, core/logic/legacy_price.py); otherwise they are skipped with an
honest note (paid_steps() -> the app shows why) and the free steps still run.

WHAT IT DOES
    The account holder (owner) picks a window (30/60/90 days), the nominees
    (existing core.models.Nominee rows — the scopes chosen on each row are the
    ONLY parts that nominee may ever see), and exactly two trusted people.

    Inactivity is measured from REAL activity: User.last_active (written by
    core.growth.touch on the first authenticated request of each Dhaka day,
    i.e. any app open) and the newest Device.last_seen — never from a missed
    notification. When the owner has been inactive for the whole window the
    ladder starts, one step per job run, each with a waiting period:

      watching --window--> push (owner, reminder after 1 day)
               --3 days--> sms_call (owner; SMS + call only when paid_steps()
                           allows them — else skipped, audited honestly)
               --3 days--> trusted (both trusted people asked "is X
                           unreachable?"; reminder after 3 days; waits for
                           BOTH to confirm — never releases without them)
               --2 confirmations--> final_wait (owner warned again; nominees
                           told access MAY open in 7 days — no data)
               --7 days--> released (each nominee: view-only grant of the
                           scopes chosen on their Nominee row)

    Any owner activity cancels the ladder at once (and auto-revokes a
    release); the owner can also cancel with one call ("I'm here") at every
    step; a trusted person answering "I reached them" cancels it too.
    Every nominee view is audited (LegacyEvent kind=view); the owner can
    revoke any grant.

SAFETY / PRIVACY
    * Outages: the job records when it ran (LegacyEngineState). A gap longer
      than TICK_GAP_MAX between runs — the job or the whole server was down,
      or the clock jumped forward — is stored as a LegacyOutage and is
      subtracted from every window and every waiting period. Time before the
      engine's first run never counts.
    * Clock running backwards: the run is skipped (audited), nothing moves.
    * One step per run, and steps that send only move between 09:00 and
      21:00 Dhaka time (no 3 a.m. calls).
    * Deleted / pending-deletion / suspended / banned / inactive accounts:
      the ladder is reset (never releases) and the window restarts.
    * Sends are claimed BEFORE they go out (unique LegacyEvent.dedupe), in a
      committed transaction, so overlapping runs never double-send (at most
      once); the real result (or "sms_off" / "call_gateway_not_configured")
      is written back honestly.
"""
import logging
from datetime import timedelta

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone

log = logging.getLogger(__name__)

WINDOWS = (30, 60, 90)
WINDOW_DEFAULT = 60                 # owner decision (mockup proposal: 60)
TRUSTED_QUORUM = 2

TICK_GAP_MAX = timedelta(minutes=30)        # cron runs every 5 minutes
CLOCK_BACK_TOLERANCE = timedelta(minutes=2)
PUSH_REMIND_AFTER = timedelta(days=1)
PUSH_WAIT = timedelta(days=3)
SMS_CALL_WAIT = timedelta(days=3)
TRUSTED_REMIND_AFTER = timedelta(days=3)
FINAL_WAIT = timedelta(days=7)
DAY_START_HOUR, DAY_END_HOUR = 9, 21        # Dhaka, sends only in daytime

ST_OFF, ST_WATCH = "off", "watching"
ST_PUSH, ST_SMS, ST_TRUSTED = "push", "sms_call", "trusted"
ST_FINAL, ST_RELEASED = "final_wait", "released"
LADDER = (ST_PUSH, ST_SMS, ST_TRUSTED, ST_FINAL)


class LegacyError(Exception):
    def __init__(self, code, status=400):
        super().__init__(code)
        self.code, self.status = code, status


def enabled():
    return bool(getattr(settings, "LEGACY_INACTIVITY_ENABLED", False))


# ---------------------------------------------------------------- senders
def paid_steps(cfg=None):
    """Owner condition (24 Dec): may the SMS / call steps run? Each answer is
    {"on": bool, "why": ""|"sms_gateway_not_set"|"cost_not_covered"|
    "call_gateway_not_set"}. The free steps (push, email, in-app) never
    depend on this."""
    from .logic import legacy_price as LP
    if cfg is None:
        try:
            from . import billing
            cfg = billing.cfg()
        except Exception:  # noqa: BLE001 — unreadable config = not covered
            cfg = {}
    from . import sms_service
    gw = bool(sms_service.ready())
    paid = LP.covered(cfg, "sms")
    sms_why = "" if gw and paid else ("sms_gateway_not_set" if not gw else "cost_not_covered")
    # Assisto has no voice-call gateway yet: a call is never pretended.
    call_gw = bool(getattr(settings, "LEGACY_CALL_GATEWAY_READY", False))
    call_why = sms_why or ("" if call_gw else "call_gateway_not_set")
    return {"sms": {"on": not sms_why, "why": sms_why},
            "call": {"on": not call_why, "why": call_why}}


class RealSenders:
    """Production senders. Push and email are free and always tried. SMS and
    calls only go out when paid_steps() allows them (gateway set AND cost
    covered inside the one-time legacy price); otherwise they are SKIPPED and
    the audit line says why."""

    def push(self, user, title_bn, title_en, body_bn, body_en, data=None):
        from . import push
        n = push.push_to_user(user, "family_alert", title_bn, title_en,
                              body_bn, body_en, data=data or {},
                              high_priority=True)
        return {"ok": n > 0, "devices": n,
                "reason": "" if n > 0 else "no_device_or_push_off"}

    def email(self, user, subject, text):
        addr = (getattr(user, "email", "") or "").strip()
        if not addr:
            return {"ok": False, "reason": "no_email"}
        from . import email_sender
        r = email_sender.send_email(addr, subject, text, purpose="notice")
        return {"ok": bool(r.get("ok")), "reason": r.get("reason", "")}

    def sms(self, user, to, text):
        ps = paid_steps()["sms"]
        if not ps["on"]:
            return {"ok": False, "skipped": True, "reason": ps["why"]}
        from . import sms_service
        r = sms_service.send_safety_sms(user, to, text)
        return {"ok": bool(r.get("ok")), "reason": r.get("reason", "")}

    def call(self, user, to, text):
        ps = paid_steps()["call"]
        if not ps["on"]:
            return {"ok": False, "skipped": True, "reason": ps["why"]}
        # a voice gateway would be called here; none exists yet (never pretend)
        return {"ok": False, "reason": "call_gateway_not_set"}


# ---------------------------------------------------------------- helpers
def _dhaka(dt):
    return timezone.localtime(dt) if dt else None   # TIME_ZONE = Asia/Dhaka


def _daytime(now):
    return DAY_START_HOUR <= _dhaka(now).hour < DAY_END_HOUR


def _engine_state():
    from .models import LegacyEngineState
    st, _ = LegacyEngineState.objects.get_or_create(pk=1)
    return st


def outage_seconds(a, b):
    """Seconds of recorded outage inside [a, b]."""
    from .models import LegacyOutage
    if not a or not b or b <= a:
        return 0.0
    tot = 0.0
    for o in LegacyOutage.objects.filter(end__gt=a, start__lt=b):
        tot += (min(o.end, b) - max(o.start, a)).total_seconds()
    return tot


def counted(since, now):
    """Time between `since` and `now` that counts against the user (outages
    excluded). Never negative."""
    if not since:
        return timedelta(0)
    raw = (now - since).total_seconds() - outage_seconds(since, now)
    return timedelta(seconds=max(0.0, raw))


def last_activity(user):
    from .models import Device
    cands = [getattr(user, "last_active", None)]
    d = (Device.objects.filter(user=user).order_by("-last_seen")
         .values_list("last_seen", flat=True).first())
    cands.append(d)
    cands = [c for c in cands if c]
    return max(cands) if cands else None


def _blocked_reason(user):
    if not user.is_active:
        return "account_inactive"
    if getattr(user, "account_status", "active") != "active":
        return "account_" + str(user.account_status)[:16]
    from .models import AccountDeletionRequest
    if AccountDeletionRequest.objects.filter(
            user=user, state=AccountDeletionRequest.STATE_PENDING).exists():
        return "deletion_pending"
    return ""


def _event(rule, kind, actor=None, dedupe=None, now=None, **detail):
    """Write one audit line. With `dedupe`, returns None if that key was
    already claimed (=> the caller must NOT send again)."""
    from .models import LegacyEvent
    try:
        with transaction.atomic():
            return LegacyEvent.objects.create(
                rule=rule, cycle=rule.cycle if rule else 0, kind=kind,
                actor=actor, dedupe=dedupe, detail=detail,
                at=now or timezone.now())
    except IntegrityError:
        return None


def _nominee_user(nominee):
    from .models import User
    from .phone import canonical_phone, local_form
    c = canonical_phone(nominee.contact)
    if not c:
        return None
    return (User.objects.filter(phone__in=[c, local_form(c)], is_active=True,
                                account_status="active")
            .exclude(pk=nominee.user_id).first())


def _rule_nominees(rule):
    from .models import Nominee
    ids = [int(x) for x in (rule.nominee_ids or []) if str(x).isdigit()]
    return list(Nominee.objects.filter(user=rule.user, pk__in=ids)
                .order_by("priority", "name"))


def _trusted_users(rule):
    from .models import User
    ids = [int(x) for x in (rule.trusted_user_ids or []) if str(x).isdigit()]
    return list(User.objects.filter(pk__in=ids, is_active=True)
                .exclude(pk=rule.user_id))


def _name(user):
    return (getattr(user, "name", "") or "").strip() or "Assisto"


# ---------------------------------------------------------------- texts
def _texts(kind, owner):
    n = _name(owner)
    T = {
        "owner_push": ("আপনি কি ঠিক আছেন?", "Are you OK?",
                       "অনেক দিন Assisto খোলেননি। অ্যাপ খুললেই নমিনি-নিয়ম বন্ধ হবে।",
                       "You have not opened Assisto for a long time. Open the app to stop your nominee rule."),
        "owner_final": ("শেষ সতর্কতা", "Last warning",
                        "৭ দিন পর আপনার নমিনিরা বাছাই করা তথ্য দেখতে পাবেন। থামাতে অ্যাপ খুলুন।",
                        "In 7 days your nominees can view the parts you chose. Open the app to stop it."),
        "trusted_ask": ("%s সাড়া দিচ্ছেন না" % n, "%s is not responding" % n,
                        "আপনি কি তাঁর সাথে যোগাযোগ করতে পেরেছেন? Assisto-তে উত্তর দিন।",
                        "Have you been able to reach them? Please answer in Assisto."),
        "nominee_soon": ("%s-এর নমিনি নিয়ম" % n, "%s's nominee rule" % n,
                         "তিনি সাড়া না দিলে ৭ দিন পর আপনি কিছু তথ্য দেখতে পাবেন।",
                         "If they still do not respond, you can view some information in 7 days."),
        "nominee_open": ("%s-এর তথ্য দেখা যাবে" % n, "%s's information is available" % n,
                         "শুধু দেখা যাবে; প্রতিটি দেখা লেখা থাকে।",
                         "View only; every view is recorded."),
    }
    return T[kind]


def _sms_text(owner):
    return ("Assisto: %s, apni ki thik achen? App khulle nominee niyom bondho hobe."
            % _name(owner))


# ---------------------------------------------------------------- tick
def tick(now=None, senders=None):
    """One run of the ladder job. Idempotent: safe every few minutes and
    under overlap. Returns a small summary dict."""
    from .models import LegacyRule, LegacyOutage
    if not enabled():
        return {"off": True}
    now = now or timezone.now()
    senders = senders or RealSenders()
    with transaction.atomic():
        from .models import LegacyEngineState
        LegacyEngineState.objects.get_or_create(pk=1)
        st = LegacyEngineState.objects.select_for_update().get(pk=1)
        if st.last_tick_at and now < st.last_tick_at - CLOCK_BACK_TOLERANCE:
            _event(None, "clock_backwards", now=now,
                   last_tick=st.last_tick_at.isoformat(), clock=now.isoformat())
            return {"skipped": "clock_backwards"}
        if st.last_tick_at and now - st.last_tick_at > TICK_GAP_MAX:
            LegacyOutage.objects.create(start=st.last_tick_at, end=now,
                                        reason="job_gap")
            _event(None, "outage_credited", now=now,
                   start=st.last_tick_at.isoformat(), end=now.isoformat())
        if st.first_tick_at is None:
            st.first_tick_at = now
        if st.last_tick_at is None or now > st.last_tick_at:
            st.last_tick_at = now
        st.save()
        first_tick = st.first_tick_at
    out = {"rules": 0, "moved": 0, "sent": 0}
    ids = list(LegacyRule.objects.filter(enabled=True)
               .exclude(state=ST_OFF).values_list("pk", flat=True))
    for pk in ids:
        out["rules"] += 1
        sends = []
        with transaction.atomic():
            rule = (LegacyRule.objects.select_for_update()
                    .select_related("user").filter(pk=pk).first())
            if rule is None or not rule.enabled:
                continue
            if _process(rule, now, first_tick, sends, senders):
                out["moved"] += 1
        for ev, fn in sends:                 # claimed + committed: send now
            try:
                res = fn()
            except Exception as e:  # noqa: BLE001
                res = {"ok": False, "reason": "error:%s" % type(e).__name__}
            ev.detail = {**ev.detail, "status": "sent" if res.get("ok") else (
                "skipped" if res.get("skipped") else "not_sent"), "result": res}
            ev.save(update_fields=["detail"])
            out["sent"] += 1 if res.get("ok") else 0
    return out


def _reset(rule, now, reason, actor=None):
    """Back to watching: cancel any ladder and revoke any release."""
    was = rule.state
    revoked = _revoke_all(rule, now, reason)
    rule.state = ST_WATCH
    rule.step_since = None
    rule.ladder_started_at = None
    rule.trusted_confirmed = []
    rule.armed_at = now
    rule.save()
    _event(rule, "cancelled", actor=actor, now=now, reason=reason,
           from_state=was, revoked=revoked)


def _revoke_all(rule, now, reason):
    from .models import LegacyGrant
    return LegacyGrant.objects.filter(rule=rule, revoked_at__isnull=True).update(
        revoked_at=now, revoked_reason=reason[:40])


def _claim(rule, now, sends, key, kind, fn, **detail):
    ev = _event(rule, kind, now=now, dedupe="%d:%d:%s" % (rule.pk, rule.cycle, key),
                status="claimed", **detail)
    if ev is not None:
        sends.append((ev, fn))


def _step(rule, now, state):
    rule.state = state
    rule.step_since = now
    rule.save()
    _event(rule, "step", now=now, to=state)


def _process(rule, now, first_tick, sends, senders):
    """Move ONE rule at most one step. Returns True when it moved."""
    owner = rule.user
    blocked = _blocked_reason(owner)
    if blocked:
        if rule.state != ST_WATCH or rule.halted_reason != blocked:
            rule.halted_reason = blocked
            _reset(rule, now, "halted:" + blocked)
        else:
            rule.armed_at = now           # window restarts after the block
            rule.save(update_fields=["armed_at", "updated_at"])
        return False
    if rule.halted_reason:
        rule.halted_reason = ""
        rule.save(update_fields=["halted_reason", "updated_at"])

    act = last_activity(owner)
    if act and act > now + CLOCK_BACK_TOLERANCE:
        act = now                          # future-dated: treat as active now
    if rule.state in LADDER and act and rule.ladder_started_at \
            and act >= rule.ladder_started_at:
        _reset(rule, now, "owner_active")
        return True
    if rule.state == ST_RELEASED and act and rule.ladder_started_at \
            and act >= rule.ladder_started_at:
        _reset(rule, now, "owner_active_after_release")
        return True

    if not _daytime(now):
        return False
    since = rule.step_since
    if rule.state == ST_WATCH:
        refs = [x for x in (act, rule.armed_at, first_tick) if x]
        ref = max(refs) if refs else now
        if counted(ref, now) < timedelta(days=rule.window_days):
            return False
        rule.cycle += 1
        rule.ladder_started_at = now
        rule.trusted_confirmed = []
        _step(rule, now, ST_PUSH)
        t = _texts("owner_push", owner)
        _claim(rule, now, sends, "push1", "push_owner",
               lambda: _send_push(senders, owner, t, rule))
        _claim(rule, now, sends, "email1", "email_owner",
               lambda: _send_email(senders, owner, t))
        return True
    if rule.state == ST_PUSH:
        if counted(since, now) >= PUSH_WAIT:
            _step(rule, now, ST_SMS)
            to = owner.phone or ""
            txt = _sms_text(owner)
            _claim(rule, now, sends, "sms_owner", "sms_owner",
                   lambda: senders.sms(owner, to, txt))
            _claim(rule, now, sends, "call_owner", "call_owner",
                   lambda: senders.call(owner, to, txt))
            return True
        if counted(since, now) >= PUSH_REMIND_AFTER:
            t = _texts("owner_push", owner)
            _claim(rule, now, sends, "push2", "push_owner",
                   lambda: _send_push(senders, owner, t, rule), reminder=True)
        return False
    if rule.state == ST_SMS:
        if counted(since, now) < SMS_CALL_WAIT:
            return False
        trusted = _trusted_users(rule)
        if len(trusted) < TRUSTED_QUORUM:
            _event(rule, "blocked", now=now, reason="trusted_missing",
                   dedupe="%d:%d:trusted_missing" % (rule.pk, rule.cycle))
            return False
        _step(rule, now, ST_TRUSTED)
        _ask_trusted(rule, now, sends, senders, trusted, "ask")
        return True
    if rule.state == ST_TRUSTED:
        ok = _valid_confirmations(rule)
        if len(ok) >= TRUSTED_QUORUM:
            _step(rule, now, ST_FINAL)
            t = _texts("owner_final", owner)
            _claim(rule, now, sends, "push_final", "push_owner",
                   lambda: _send_push(senders, owner, t, rule), final=True)
            _claim(rule, now, sends, "email_final", "email_owner",
                   lambda: _send_email(senders, owner, t), final=True)
            for n in _rule_nominees(rule):
                u = _nominee_user(n)
                if u is not None:
                    tn = _texts("nominee_soon", owner)
                    _claim(rule, now, sends, "nominee_soon:%d" % n.pk, "push_nominee",
                           (lambda u=u, tn=tn: _send_push(senders, u, tn, rule)),
                           nominee=n.pk)
            return True
        if counted(since, now) >= TRUSTED_REMIND_AFTER:
            _ask_trusted(rule, now, sends, senders, _trusted_users(rule), "remind")
        return False
    if rule.state == ST_FINAL:
        if counted(since, now) < FINAL_WAIT:
            return False
        return _release(rule, now, sends, senders)
    return False


def _send_push(senders, user, t, rule):
    return senders.push(user, *t, data={"type": "legacy", "owner": rule.user_id})


def _send_email(senders, user, t):
    """Free step: the same words as the push, both languages in one mail."""
    send = getattr(senders, "email", None)
    if send is None:
        return {"ok": False, "reason": "no_email_sender"}
    return send(user, "Assisto: %s / %s" % (t[0], t[1]),
                "%s\n%s\n\n%s\n%s" % (t[0], t[2], t[1], t[3]))


def _ask_trusted(rule, now, sends, senders, trusted, tag):
    t = _texts("trusted_ask", rule.user)
    for u in trusted:
        if u.pk in (rule.trusted_confirmed or []):
            continue
        _claim(rule, now, sends, "%s:%d" % (tag, u.pk), "push_trusted",
               (lambda u=u: _send_push(senders, u, t, rule)), trusted=u.pk)


def _valid_confirmations(rule):
    allowed = {int(x) for x in (rule.trusted_user_ids or []) if str(x).isdigit()}
    live = {u.pk for u in _trusted_users(rule)}
    return sorted({int(x) for x in (rule.trusted_confirmed or [])} & allowed & live)


def _release(rule, now, sends, senders):
    from .models import LegacyGrant
    from .logic import nominee as nlogic
    made = []
    for n in _rule_nominees(rule):
        u = _nominee_user(n)
        scopes = nlogic.normalize_scopes(n.scopes or n.scope)
        if u is None or not scopes:
            _event(rule, "release_skipped", now=now, nominee=n.pk,
                   reason="no_account" if u is None else "no_scopes",
                   dedupe="%d:%d:skip:%d" % (rule.pk, rule.cycle, n.pk))
            continue
        g, created = LegacyGrant.objects.get_or_create(
            rule=rule, nominee=n, cycle=rule.cycle,
            defaults={"grantee": u, "scopes": scopes, "released_at": now})
        if created:
            made.append(g.pk)
            tn = _texts("nominee_open", rule.user)
            _claim(rule, now, sends, "nominee_open:%d" % n.pk, "push_nominee",
                   (lambda u=u, tn=tn: _send_push(senders, u, tn, rule)), nominee=n.pk)
    if not made:
        _event(rule, "blocked", now=now, reason="no_nominee_account",
               dedupe="%d:%d:no_nominee" % (rule.pk, rule.cycle))
        return False
    _step(rule, now, ST_RELEASED)
    _event(rule, "released", now=now, grants=made)
    return True


# ---------------------------------------------------------------- owner API
def get_rule(user):
    from .models import LegacyRule
    rule, _ = LegacyRule.objects.get_or_create(user=user)
    return rule


def configure(user, data, now=None):
    """Owner sets/changes the rule. Any change is owner activity: a running
    ladder is cancelled and the window restarts."""
    from .models import Nominee
    now = now or timezone.now()
    rule = get_rule(user)
    try:
        window = int(data.get("window_days", rule.window_days or WINDOW_DEFAULT))
    except (TypeError, ValueError):
        raise LegacyError("bad_window")
    if window not in WINDOWS:
        raise LegacyError("bad_window")
    nids = data.get("nominee_ids", rule.nominee_ids) or []
    try:
        nids = sorted({int(x) for x in nids})
    except (TypeError, ValueError):
        raise LegacyError("bad_nominees")
    if Nominee.objects.filter(user=user, pk__in=nids).count() != len(nids):
        raise LegacyError("bad_nominees")
    tids = data.get("trusted_user_ids", rule.trusted_user_ids) or []
    try:
        tids = sorted({int(x) for x in tids})
    except (TypeError, ValueError):
        raise LegacyError("bad_trusted")
    on = bool(data.get("enabled", rule.enabled))
    if on:
        if not nids:
            raise LegacyError("nominee_required")
        if len(tids) != TRUSTED_QUORUM or user.pk in tids:
            raise LegacyError("two_trusted_required")
        from .models import User
        if User.objects.filter(pk__in=tids, is_active=True).count() != len(tids):
            raise LegacyError("bad_trusted")
    rule.window_days = window
    rule.nominee_ids = nids
    rule.trusted_user_ids = tids
    if "wishes" in data:
        rule.wishes = str(data.get("wishes") or "")[:4000]
    if on:
        if rule.state in LADDER + (ST_RELEASED,):
            _reset(rule, now, "owner_changed_rule", actor=user)
        rule.enabled = True
        rule.state = ST_WATCH
        rule.armed_at = now
    else:
        if rule.state in LADDER + (ST_RELEASED,):
            _reset(rule, now, "owner_turned_off", actor=user)
        rule.enabled = False
        rule.state = ST_OFF
    rule.save()
    _event(rule, "configured", actor=user, now=now, enabled=on, window_days=window,
           nominees=nids, trusted=tids)
    return rule


def im_here(user, now=None):
    """The owner's one-tap cancel, allowed at every step."""
    from .models import LegacyRule
    now = now or timezone.now()
    rule = LegacyRule.objects.filter(user=user).first()
    if rule is None:
        return None
    with transaction.atomic():
        rule = LegacyRule.objects.select_for_update().get(pk=rule.pk)
        if rule.state in LADDER + (ST_RELEASED,):
            _reset(rule, now, "owner_cancelled", actor=user)
        elif rule.enabled:
            rule.armed_at = now
            rule.save(update_fields=["armed_at", "updated_at"])
    return rule


def on_activity(user, now=None):
    """Hook from core.growth.touch: any authenticated request cancels a
    running ladder at once. Never raises; no-op while the engine is off."""
    if not enabled():
        return False
    try:
        from .models import LegacyRule
        now = now or timezone.now()
        pk = (LegacyRule.objects.filter(user_id=user.pk, enabled=True,
                                        state__in=LADDER + (ST_RELEASED,))
              .values_list("pk", flat=True).first())
        if not pk:
            return False
        with transaction.atomic():
            rule = LegacyRule.objects.select_for_update().get(pk=pk)
            if rule.state in LADDER + (ST_RELEASED,):
                _reset(rule, now, "owner_active")
                return True
    except Exception:  # noqa: BLE001
        log.exception("legacy on_activity failed")
    return False


def trusted_answer(trusted_user, owner_id, answer, now=None):
    """A trusted person answers: 'unreachable' (confirm) or 'reached' (they
    spoke with the owner -> the ladder is cancelled)."""
    from .models import LegacyRule
    now = now or timezone.now()
    with transaction.atomic():
        rule = (LegacyRule.objects.select_for_update()
                .filter(user_id=owner_id, enabled=True).first())
        if rule is None or trusted_user.pk not in [
                int(x) for x in (rule.trusted_user_ids or [])]:
            raise LegacyError("not_found", 404)
        if rule.state != ST_TRUSTED:
            raise LegacyError("not_asked", 409)
        if answer == "reached":
            _reset(rule, now, "trusted_reached_owner", actor=trusted_user)
            return rule
        if answer != "unreachable":
            raise LegacyError("bad_answer")
        got = sorted({int(x) for x in (rule.trusted_confirmed or [])} | {trusted_user.pk})
        rule.trusted_confirmed = got
        rule.save(update_fields=["trusted_confirmed", "updated_at"])
        _event(rule, "trusted_confirmed", actor=trusted_user, now=now,
               dedupe="%d:%d:confirm:%d" % (rule.pk, rule.cycle, trusted_user.pk))
    return rule


def trusted_requests(user):
    """Rules where `user` is a trusted person and is being asked now."""
    from .models import LegacyRule
    out = []
    for r in LegacyRule.objects.filter(enabled=True, state=ST_TRUSTED).select_related("user"):
        if user.pk in [int(x) for x in (r.trusted_user_ids or [])]:
            out.append({"owner_id": r.user_id, "owner_name": _name(r.user),
                        "answered": user.pk in (r.trusted_confirmed or [])})
    return out


def revoke(owner, grant_id, now=None):
    from .models import LegacyGrant
    now = now or timezone.now()
    g = LegacyGrant.objects.filter(pk=grant_id, rule__user=owner).first()
    if g is None:
        raise LegacyError("not_found", 404)
    if g.revoked_at is None:
        g.revoked_at, g.revoked_reason = now, "owner_revoked"
        g.save(update_fields=["revoked_at", "revoked_reason"])
        _event(g.rule, "revoked", actor=owner, now=now, grant=g.pk)
    return g


def timeline(window_days):
    """Earliest day (after the last activity) of each step, from the real
    waits above. The nominee step waits for BOTH trusted people, so its day
    is the earliest possible."""
    w = int(window_days or WINDOW_DEFAULT)
    d_sms = w + PUSH_WAIT.days
    d_trusted = d_sms + SMS_CALL_WAIT.days
    return [{"step": ST_PUSH, "day": w},
            {"step": ST_SMS, "day": d_sms},
            {"step": ST_TRUSTED, "day": d_trusted},
            {"step": ST_FINAL, "day": d_trusted, "wait_days": FINAL_WAIT.days}]


def status(owner):
    from .logic import nominee as nlogic
    from .models import Nominee
    rule = get_rule(owner)
    ev = [{"kind": e.kind, "at": _dhaka(e.at).isoformat(), "detail": e.detail}
          for e in rule.events.all()[:100]]
    return {
        "enabled": rule.enabled, "state": rule.state,
        "window_days": rule.window_days, "windows": list(WINDOWS),
        "window_default": WINDOW_DEFAULT,
        # the ladder as days after the last activity (the page's timeline)
        "timeline": timeline(rule.window_days),
        # owner condition: SMS / call only when the gateway is set AND the
        # cost is covered inside the one-time price — else the honest why
        "paid_steps": paid_steps(),
        # names for the page (the owner's own nominees + chosen trusted people)
        "nominees": [{"id": n.pk, "name": n.name,
                      "scopes": nlogic.normalize_scopes(n.scopes or n.scope)}
                     for n in Nominee.objects.filter(user=owner).order_by("priority", "name")],
        "trusted": [{"id": u.pk, "name": _name(u)} for u in _trusted_users(rule)],
        "nominee_ids": rule.nominee_ids, "trusted_user_ids": rule.trusted_user_ids,
        "trusted_confirmed": rule.trusted_confirmed,
        "step_since": _dhaka(rule.step_since).isoformat() if rule.step_since else None,
        "grants": [{"id": g.pk, "nominee_id": g.nominee_id, "scopes": g.scopes,
                    "released_at": _dhaka(g.released_at).isoformat(),
                    "revoked_at": _dhaka(g.revoked_at).isoformat() if g.revoked_at else None}
                   for g in rule.grants.all().order_by("-id")],
        "audit": ev,
    }


# ---------------------------------------------------------------- nominee
def _active_grants(grantee):
    from .models import LegacyGrant
    qs = (LegacyGrant.objects.filter(grantee=grantee, revoked_at__isnull=True,
                                     rule__enabled=True, rule__state=ST_RELEASED)
          .select_related("rule", "rule__user"))
    return [g for g in qs if g.cycle == g.rule.cycle]


def shared_with_me(grantee):
    return [{"id": g.pk, "owner_name": _name(g.rule.user), "scopes": g.scopes,
             "released_at": _dhaka(g.released_at).isoformat(),
             "wait_days": FINAL_WAIT.days, "confirmed_by": TRUSTED_QUORUM,
             "view_only": True}
            for g in _active_grants(grantee)]


def view(grantee, grant_id, scope, now=None):
    """View-only data of ONE chosen scope. Every view is audited."""
    now = now or timezone.now()
    g = next((x for x in _active_grants(grantee) if x.pk == int(grant_id)), None)
    if g is None:
        raise LegacyError("not_found", 404)
    if scope not in (g.scopes or []):
        raise LegacyError("scope_not_shared", 403)
    data = _scope_data(g.rule, scope)
    _event(g.rule, "view", actor=grantee, now=now, grant=g.pk, scope=scope)
    return {"scope": scope, "view_only": True, "data": data}


def _scope_data(rule, scope):
    from .models import Account, Document, EmergencyCard
    owner = rule.user
    if scope == "emergency":
        c = EmergencyCard.objects.filter(user=owner).first()
        if c is None:
            return {}
        return {"blood_group": c.blood_group, "allergies": c.allergies,
                "medicines": c.medicines, "conditions": c.conditions,
                "contacts": c.contacts}       # nid_ref is never shared
    if scope == "documents":   # LIST only: no files, no numbers
        return [{"title": d.public_title, "type": d.doc_type,
                 "expiry_date": d.expiry_date.isoformat() if d.expiry_date else None}
                for d in Document.objects.filter(user=owner)]
    if scope == "accounts":    # names + kinds only, never PINs/balances
        return [{"name": a.name, "type": a.acc_type}
                for a in Account.objects.filter(user=owner)]
    if scope == "insurance":
        c = EmergencyCard.objects.filter(user=owner).first()
        return {"insurance": (c.card or {}).get("insurance", "") if c else ""}
    if scope == "wishes":
        return {"wishes": rule.wishes}
    return {}
