"""hzteam (owner order 6 Dec) — account switch to a managed official profile.

App (token auth, /api/v1/):
  GET  managed/profiles        -> {profiles:[{id,name,photo_link}], active}
                                  (active = {profile, expires_at} while switched)
  POST managed/switch {profile_id}
                               -> {token, user, expires_at, ttl_s}  (personal
                                  session only; managers only; audit-logged)
  POST managed/back            -> {ok} (sent with the MANAGED token; revokes it)
Owner Admin (active superuser, personal session):
  GET  owner/managed-managers  -> {rows:[...], log:[last 50]}
  POST owner/managed-managers {profile_id, manager}   (manager = id / phone / email)
  POST owner/managed-managers/<id>/remove
See core/managed_profiles.py for the rules.
"""
from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from . import managed_profiles as MP
from .models import ManagedProfileManager, ManagedSwitchLog


def _nf():
    return Response({"detail": "not found"}, status=status.HTTP_404_NOT_FOUND)


class ManagedProfilesView(APIView):
    def get(self, request):
        auth = request.auth
        if MP.is_managed_session(auth):
            return Response({"profiles": [], "active": {
                "profile": MP.profile_dict(request.user),
                "expires_at": (auth.created_at + MP.TTL).isoformat()}})
        return Response({"profiles": [MP.profile_dict(u)
                                      for u in MP.profiles_for(request.user)],
                         "active": None})


class ManagedSwitchView(APIView):
    def post(self, request):
        from .device_sessions import is_session
        from .serializers import UserSerializer
        if not is_session(request.auth) or MP.is_managed_session(request.auth):
            # only a real personal per-device session (never a chain)
            return Response({"detail": "personal_session_required"},
                            status=status.HTTP_403_FORBIDDEN)
        profile = MP.can_manage(request.user, (request.data or {}).get("profile_id"))
        if profile is None:
            MP.log("denied", None, request.user, None, request)
            return _nf()
        raw, s = MP.switch(request.user, profile, request)
        return Response({
            "token": raw,
            "user": UserSerializer(profile, context={"request": request}).data,
            "expires_at": (s.created_at + MP.TTL).isoformat(),
            "ttl_s": int(MP.TTL.total_seconds())})


class ManagedBackView(APIView):
    def post(self, request):
        if not MP.is_managed_session(request.auth):
            return Response({"ok": True, "was_managed": False})
        MP.back(request.auth, request)
        return Response({"ok": True, "was_managed": True})


def _owner(request):
    from . import push
    if not push.is_owner_admin(request.user) or MP.is_managed_session(request.auth):
        return _nf()
    return None


def _find(raw):
    U = get_user_model()
    v = str(raw or "").strip()
    if not v:
        return None
    if v.isdigit() and len(v) < 9:
        return U.objects.filter(pk=int(v), is_active=True).first()
    if "@" in v:
        return U.objects.filter(email__iexact=v, is_active=True).first()
    try:
        from .phone import find_user
        return find_user(v)
    except Exception:  # noqa: BLE001
        return None


def _row(r):
    return {"id": r.id, "profile": MP.profile_dict(r.profile),
            "manager": MP.profile_dict(r.manager),
            "created_at": r.created_at.isoformat()}


class OwnerManagedManagersView(APIView):
    def get(self, request):
        d = _owner(request)
        if d is not None:
            return d
        rows = ManagedProfileManager.objects.select_related("profile", "manager")
        log = ManagedSwitchLog.objects.select_related("profile", "manager")[:50]
        return Response({
            "rows": [_row(r) for r in rows.order_by("profile_id", "id")],
            "log": [{"action": x.action, "at": x.at.isoformat(),
                     "profile": x.profile.name if x.profile else "",
                     "manager": x.manager.name if x.manager else ""}
                    for x in log]})

    def post(self, request):
        d = _owner(request)
        if d is not None:
            return d
        data = request.data or {}
        profile = _find(data.get("profile_id"))
        manager = _find(data.get("manager"))
        if profile is None or manager is None:
            return Response({"detail": "user_not_found"},
                            status=status.HTTP_400_BAD_REQUEST)
        if profile.pk == manager.pk:
            return Response({"detail": "same_user"},
                            status=status.HTTP_400_BAD_REQUEST)
        r, _ = ManagedProfileManager.objects.get_or_create(
            profile=profile, manager=manager, defaults={"added_by": request.user})
        MP.log("add", profile, manager, None, request)
        return Response(_row(r), status=status.HTTP_201_CREATED)


class OwnerManagedManagerRemoveView(APIView):
    def post(self, request, pk):
        d = _owner(request)
        if d is not None:
            return d
        r = ManagedProfileManager.objects.filter(pk=pk).first()
        if r is None:
            return _nf()
        # removing a manager also ends their live switched sessions at once
        from .models import DeviceSession
        live = ManagedSwitchLog.objects.filter(
            manager=r.manager, profile=r.profile, action="switch",
            session__revoked_at__isnull=True).values_list("session_id", flat=True)
        from django.utils import timezone
        DeviceSession.objects.filter(pk__in=list(live)).update(
            revoked_at=timezone.now(), revoke_reason="managed_removed")
        MP.log("remove", r.profile, r.manager, None, request)
        r.delete()
        return Response({"ok": True})
