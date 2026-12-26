"""shop-offers — REMAINING_WORK new-1 (mockup 80). Logic: core/shop_offers.py.
Switch: shop_offers_public (off until the owner's yes on mockup 80).

  GET  offers/shops?division=&category=   public shop offers (verified shops)
  POST offers/shops/<id>/report           report a wrong / fake offer
  GET  bizai/offers/public                my shop's public offers (owner)
  POST bizai/offers/<id>/public           {title, division, category} publish my code
  POST bizai/offers/public/<id>/stop      stop one of my public offers
"""
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from . import feature_flags as FF
from . import shop_offers as SO
from .business_views import _owner_only, _require_business
from .i18n import is_play_flavour, pick, req_lang

FLAG = "shop_offers_public"
_HTTP = {"not_found": 404, "already_public": 409, "too_many": 429, "not_verified": 403}


def _off(request):
    return not FF.is_on(FLAG, request.user, is_play_flavour(request))


def _refuse(request, reason):
    lang = req_lang(request)
    if reason == "off":
        return Response({"ok": False, "reason": "off",
                         "detail": pick(lang, "এই সুবিধা এখন বন্ধ।", "This feature is off right now.")},
                        status=404)
    return Response({"ok": False, "reason": reason, "detail": SO.message(reason, lang)},
                    status=_HTTP.get(reason, status.HTTP_400_BAD_REQUEST))


class ShopOffersFeedView(APIView):
    def get(self, request):
        if _off(request):
            return _refuse(request, "off")
        q = request.query_params
        return Response(SO.feed(request.user, req_lang(request),
                                division=(q.get("division") or "")[:16],
                                category=(q.get("category") or "")[:16]))


class ShopOfferReportView(APIView):
    def post(self, request, pk):
        if _off(request):
            return _refuse(request, "off")
        so, counted = SO.report(request.user, pk)
        if so is None:
            return _refuse(request, "not_found")
        lang = req_lang(request)
        return Response({"ok": True, "counted": counted,
                         "detail": pick(lang, "ধন্যবাদ — রিপোর্ট পেয়েছি।", "Thanks — report received.")})


class _ShopBase(APIView):
    def shop(self, request):
        if _off(request):
            return None, _refuse(request, "off")
        prof, role, bad = _require_business(request)
        if bad:
            return None, bad
        no = _owner_only(request, role)
        if no is not None:
            return None, no
        return prof, None


class MyShopOffersView(_ShopBase):
    def get(self, request):
        prof, bad = self.shop(request)
        if bad:
            return bad
        return Response({"offers": SO.mine(prof, req_lang(request)),
                         "verified": SO.seller_of(prof) is not None,
                         "max_live": SO.MAX_LIVE})


class PublishShopOfferView(_ShopBase):
    def post(self, request, pk):
        prof, bad = self.shop(request)
        if bad:
            return bad
        so, err = SO.publish(prof, request.user, pk, request.data or {})
        if err:
            return _refuse(request, err)
        return Response({"offer": SO.card(so, req_lang(request))}, status=status.HTTP_201_CREATED)


class StopShopOfferView(_ShopBase):
    def post(self, request, pk):
        prof, bad = self.shop(request)
        if bad:
            return bad
        so = SO.stop(prof, pk)
        if so is None:
            return _refuse(request, "not_found")
        return Response({"ok": True, "state": so.state})
