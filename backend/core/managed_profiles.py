"""hzteam (owner order 6 Dec) — MANAGED OFFICIAL PROFILES (account switch).

An official profile (e.g. "HalalAdz Team") lists its authorised managers
(ManagedProfileManager, Owner Admin only). A manager, signed in with their OWN
personal session, may switch to the profile:

  * POST managed/switch {profile_id} -> a NEW DeviceSession for the profile,
    platform="managed", valid TTL (4 h) — never the profile's password, never
    a long-lived token. Audit-logged (ManagedSwitchLog: who, when, ip).
  * POST managed/back (sent WITH the managed token) -> that session revoked.
  * A managed session expires on its own after TTL (device_sessions.lookup).
  * A managed session can NOT: change password/email/phone, delete the
    account, sign other phones out, pay or top up, link/unlink HalalAdz,
    register push (the phone keeps the manager's personal push), add or
    remove managers, or switch again (no chains). DENY below, enforced in
    core.account_block.BlockAwareTokenAuthentication -> 403.
  * The members of the community only ever see the official profile; the
    manager's personal account is never linked to it in any API reply.
"""
from datetime import timedelta

from django.utils import timezone

PLATFORM = "managed"
TTL = timedelta(hours=4)

# Paths (after /api/v1/) a managed session may never call.
DENY_PREFIXES = (
    "account/delete", "account/security", "account/not-me", "account/appeal",
    "auth/set-password", "auth/recovery", "auth/reset",
    "credits/topup", "payments/", "plans/trial",
    "devices/register", "devices/unregister",
    "messenger/linked-devices", "messenger/link",
    "halaladz/link", "halaladz/unlink", "halaladz/owner",
    "managed/switch", "managed/managers", "owner/",
)


def is_managed_session(auth):
    return getattr(auth, "platform", None) == PLATFORM and hasattr(auth, "key_hash")


def expired(session, now=None):
    now = now or timezone.now()
    return session.created_at + TTL < now


def denied_path(path):
    p = str(path or "")
    for base in ("/api/v1/", "/api/"):
        if p.startswith(base):
            p = p[len(base):]
            break
    else:
        return False
    return any(p.startswith(x) for x in DENY_PREFIXES)


def profiles_for(manager):
    from .models import ManagedProfileManager
    return [r.profile for r in ManagedProfileManager.objects.filter(
        manager=manager, profile__is_active=True).select_related("profile")
        .order_by("id")]


def can_manage(manager, profile_id):
    from .models import ManagedProfileManager
    try:
        pid = int(profile_id)
    except (TypeError, ValueError):
        return None
    r = (ManagedProfileManager.objects.filter(manager=manager, profile_id=pid,
                                              profile__is_active=True)
         .select_related("profile").first())
    return r.profile if r else None


def log(action, profile=None, manager=None, session=None, request=None):
    from .models import ManagedSwitchLog
    ip = ""
    if request is not None:
        try:
            from .device_sessions import _client_ip
            ip = _client_ip(request)
        except Exception:  # noqa: BLE001
            ip = ""
    try:
        ManagedSwitchLog.objects.create(profile=profile, manager=manager,
                                        session=session, action=action, ip=ip)
    except Exception:  # noqa: BLE001
        pass


def switch(manager, profile, request=None):
    """A short-lived managed session for `profile`. Returns (raw_key, session)."""
    from . import device_sessions as DS
    raw, s = DS.create(profile, request, reason="managed")
    s.platform = PLATFORM
    s.device_name = "Managed"[:80]
    s.save(update_fields=["platform", "device_name"])
    log("switch", profile, manager, s, request)
    return raw, s


def manager_of_session(session):
    from .models import ManagedSwitchLog
    r = (ManagedSwitchLog.objects.filter(session=session, action="switch")
         .order_by("-id").first())
    return r.manager if r else None


def back(session, request=None):
    from . import device_sessions as DS
    DS.revoke(session, reason="managed_back")
    log("back", session.user, manager_of_session(session), session, request)


def profile_dict(u):
    return {"id": u.id, "name": (getattr(u, "name", "") or "").strip(),
            "photo_link": getattr(u, "photo_link", "") or ""}
