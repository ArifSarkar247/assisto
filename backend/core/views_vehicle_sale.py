"""vehicle-sale — REMAINING_WORK new-11 (mockup 84). Logic: core/vehicle_sale.py.
Switch: vehicle_safe_sale (off until the owner's yes on mockup 84).

  POST vehicle/trackers/<id>/sell          start a sale (owner) -> code + QR token
  POST vehicle/sales/<id>/cancel           cancel my open sale
  POST vehicle/sales/accept                {code | token} the buyer accepts
  POST vehicle/trackers/<id>/cut-verify    {label_tail} new owner re-verifies the label
"""
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from . import feature_flags as FF
from . import vehicle_sale as VSALE
from .i18n import is_play_flavour, pick, req_lang

FLAG = "vehicle_safe_sale"
_HTTP = {"not_found": 404, "not_owner": 403, "recent_theft_signal": 423, "closed": 409,
         "expired": 410, "buyer_must_differ": 409, "locked": 423, "not_needed": 409}


def _gate(request):
    if FF.is_on(FLAG, request.user, is_play_flavour(request)):
        return None
    lang = req_lang(request)
    return Response({"ok": False, "reason": "off",
                     "detail": pick(lang, "এই সুবিধা এখন বন্ধ।", "This feature is off right now.")},
                    status=404)


def _refuse(request, reason):
    return Response({"ok": False, "reason": reason, "detail": VSALE.message(reason, req_lang(request))},
                    status=_HTTP.get(reason, status.HTTP_400_BAD_REQUEST))


class VehicleSellView(APIView):
    def post(self, request, pk):
        off = _gate(request)
        if off:
            return off
        sale, err = VSALE.start(request.user, pk)
        if err:
            return _refuse(request, err)
        return Response({"ok": True, "sale": VSALE.sale_json(sale, req_lang(request), request.user)},
                        status=status.HTTP_201_CREATED)


class VehicleSaleCancelView(APIView):
    def post(self, request, pk):
        off = _gate(request)
        if off:
            return off
        s = VSALE.cancel(request.user, pk)
        if s is None:
            return _refuse(request, "not_found")
        return Response({"ok": True, "state": s.state})


class VehicleSaleAcceptView(APIView):
    def post(self, request):
        off = _gate(request)
        if off:
            return off
        d = request.data or {}
        sale, err = VSALE.accept(request.user, code=d.get("code") or "", token=d.get("token") or "")
        if err:
            return _refuse(request, err)
        return Response({"ok": True, "sale": VSALE.sale_json(sale, req_lang(request), request.user)})


class VehicleCutVerifyView(APIView):
    def post(self, request, pk):
        off = _gate(request)
        if off:
            return off
        ok, err = VSALE.verify_cut(request.user, pk, (request.data or {}).get("label_tail"))
        if not ok:
            return _refuse(request, err)
        lang = req_lang(request)
        return Response({"ok": True, "detail": pick(lang, "যাচাই হয়েছে — ইঞ্জিন-বন্ধ এখন আপনার জন্য চালু।",
                                                    "Checked — engine cut-off is now available to you.")})
