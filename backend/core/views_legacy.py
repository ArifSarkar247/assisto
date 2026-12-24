"""legacy-inactivity API (board row 60; owner yes 24 Dec on mockups
06_legacy_inactivity / 06_legacy_nominee_view). Every endpoint answers 404
while the settings.LEGACY_INACTIVITY_ENABLED kill switch is off (ON by
default). Logic: core/legacy_inactivity.py; screens: app/lib/legacy/."""
from rest_framework.decorators import api_view
from rest_framework.response import Response

from . import legacy_inactivity as L


def _off():
    return Response({"detail": "Not found."}, status=404)


def _err(e):
    return Response({"error": e.code, "code": e.code}, status=e.status)


@api_view(["GET", "PUT", "POST"])
def legacy_rule(request):
    """GET = the owner's rule + ladder state + honest audit; PUT (or POST,
    the app's JSON client) = configure."""
    if not L.enabled():
        return _off()
    if request.method in ("PUT", "POST"):
        try:
            L.configure(request.user, request.data or {})
        except L.LegacyError as e:
            return _err(e)
    return Response(L.status(request.user))


@api_view(["POST"])
def legacy_im_here(request):
    if not L.enabled():
        return _off()
    L.im_here(request.user)
    return Response(L.status(request.user))


@api_view(["POST"])
def legacy_revoke(request, grant_id):
    if not L.enabled():
        return _off()
    try:
        L.revoke(request.user, grant_id)
    except L.LegacyError as e:
        return _err(e)
    return Response(L.status(request.user))


@api_view(["GET"])
def legacy_trusted_list(request):
    if not L.enabled():
        return _off()
    return Response({"requests": L.trusted_requests(request.user)})


@api_view(["POST"])
def legacy_trusted_answer(request, owner_id):
    if not L.enabled():
        return _off()
    try:
        L.trusted_answer(request.user, owner_id,
                         str((request.data or {}).get("answer", "")))
    except L.LegacyError as e:
        return _err(e)
    return Response({"ok": True})


@api_view(["GET"])
def legacy_shared(request):
    if not L.enabled():
        return _off()
    return Response({"shared": L.shared_with_me(request.user)})


@api_view(["GET"])
def legacy_shared_view(request, grant_id, scope):
    if not L.enabled():
        return _off()
    try:
        return Response(L.view(request.user, grant_id, scope))
    except L.LegacyError as e:
        return _err(e)
