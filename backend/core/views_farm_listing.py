"""farm-listing — REMAINING_WORK new-6 part 3 (mockup 83). Logic: core/farm_listing.py.
Switch: farmer_listing (off until the owner's yes on mockup 83).

  GET  farm/listings?division=&kind=      live listings (no phone numbers)
  POST farm/listings                      {kind, title, qty_text, price_taka, division, district}
  GET  farm/listings/mine                 my listings
  POST farm/listings/<id>/close           {how: sold|removed}
  POST farm/listings/<id>/contact         {note} ask the farmer for contact
  POST farm/listings/<id>/report          report a wrong / fake listing
  GET  farm/requests                      incoming + outgoing requests
  GET  farm/meta                          divisions, districts, feed-guide state
  POST farm/feed                          {animal, weight_kg, milk_l} (only with a DLS table)
  POST farm/requests/<id>/<accept|decline|withdraw>
"""
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from . import farm_listing as FL
from . import feature_flags as FF
from .i18n import is_play_flavour, pick, req_lang

FLAG = "farmer_listing"
_HTTP = {"not_found": 404, "already": 409, "closed": 409, "too_many": 429, "req_cap": 429,
         "own_listing": 409}


def _gate(request):
    if FF.is_on(FLAG, request.user, is_play_flavour(request)):
        return None
    return Response({"ok": False, "reason": "off",
                     "detail": pick(req_lang(request), "এই সুবিধা এখন বন্ধ।", "This feature is off right now.")},
                    status=404)


def _refuse(request, reason):
    return Response({"ok": False, "reason": reason, "detail": FL.message(reason, req_lang(request))},
                    status=_HTTP.get(reason, status.HTTP_400_BAD_REQUEST))


class FarmListingsView(APIView):
    def get(self, request):
        off = _gate(request)
        if off:
            return off
        q = request.query_params
        return Response({"listings": FL.feed(request.user, req_lang(request),
                                             (q.get("division") or "")[:16], (q.get("kind") or "")[:8])})

    def post(self, request):
        off = _gate(request)
        if off:
            return off
        fl, err = FL.create(request.user, request.data or {})
        if err:
            return _refuse(request, err)
        return Response({"listing": FL.listing_json(fl, req_lang(request), request.user)},
                        status=status.HTTP_201_CREATED)


class FarmMyListingsView(APIView):
    def get(self, request):
        off = _gate(request)
        if off:
            return off
        from .models import FarmListing
        lang = req_lang(request)
        rows = FarmListing.objects.filter(owner=request.user)[:50]
        return Response({"listings": [FL.listing_json(r, lang, request.user) for r in rows]})


class FarmListingActView(APIView):
    def post(self, request, pk, action):
        off = _gate(request)
        if off:
            return off
        lang = req_lang(request)
        d = request.data or {}
        if action == "close":
            fl = FL.close(request.user, pk, str(d.get("how") or ""))
            if fl is None:
                return _refuse(request, "not_found")
            return Response({"ok": True, "state": fl.state})
        if action == "contact":
            r, err = FL.request_contact(request.user, pk, d.get("note") or "")
            if err:
                return _refuse(request, err)
            return Response({"request": FL.request_json(r, lang, request.user)},
                            status=status.HTTP_201_CREATED)
        if action == "report":
            fl, counted = FL.report(request.user, pk)
            if fl is None:
                return _refuse(request, "not_found")
            return Response({"ok": True, "counted": counted})
        return _refuse(request, "not_found")


class FarmMetaView(APIView):
    def get(self, request):
        off = _gate(request)
        if off:
            return off
        return Response(FL.meta(req_lang(request)))


class FarmFeedView(APIView):
    """The livestock feed calculator — refuses until a complete, dated DLS
    table is in (owner inbox 031: never an estimate or a placeholder)."""
    def post(self, request):
        off = _gate(request)
        if off:
            return off
        from . import farm_feed
        d = request.data or {}
        res, err = farm_feed.compute(str(d.get("animal") or ""), d.get("weight_kg"), d.get("milk_l") or 0,
                                     req_lang(request))
        if err:
            return Response({"ok": False, "reason": err}, status=404 if err == "not_available" else 400)
        return Response({"ok": True, **res})


class FarmRequestsView(APIView):
    def get(self, request):
        off = _gate(request)
        if off:
            return off
        return Response(FL.my_requests(request.user, req_lang(request)))


class FarmRequestActView(APIView):
    def post(self, request, pk, action):
        off = _gate(request)
        if off:
            return off
        if action in ("accept", "decline"):
            r = FL.decide(request.user, pk, action == "accept")
        elif action == "withdraw":
            r = FL.withdraw(request.user, pk)
        else:
            r = None
        if r is None:
            return _refuse(request, "not_found")
        return Response({"request": FL.request_json(r, req_lang(request), request.user)})
