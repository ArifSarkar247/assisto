"""mock08-20 — Prochar offer codes (owner mockup 08_prochar_offer_code).
Logic: core/offer_codes.py. Shop owner manages codes; owner or active staff
may check a code at the till (the POS checkout itself takes `offer_code`).

  GET  bizai/offers                      my codes + results per post
  POST bizai/offers                      {code, kind, amount, min_order, expires_on,
                                          once_per_customer, max_uses, channel, post_item_id}
  GET  bizai/offers/<id>                 one code (results, posts)
  POST bizai/offers/<id>/variant         {channel, post_item_id?, post_title?, code?}
  POST bizai/offers/<id>/post            the main code's own post {channel, post_item_id?}
  POST bizai/offers/<id>/stop            stop the code (and its variants)
  POST bizai/offers/check                {code, subtotal (poisha), customer_phone?}
  POST bizai/offers/apply-order          {order_id, code}
Gate: the marketing switches (marketing_engine or business_agent)."""
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from . import feature_flags as FF
from . import offer_codes as OCS
from .business_views import _owner_only, _require_business
from .i18n import is_play_flavour, pick, req_lang

FLAGS = ("marketing_engine", "business_agent")
_CODE = {"not_found": 404, "code_taken": 409, "too_many": 429}


def _off(request):
    pf = is_play_flavour(request)
    return not any(FF.is_on(f, request.user, pf) for f in FLAGS)


def _refuse(request, reason, http=None):
    lang = req_lang(request)
    if reason == "off":
        return Response({"ok": False, "reason": "off",
                         "detail": pick(lang, "এই সুবিধা এখন বন্ধ।", "This feature is off right now.")},
                        status=404)
    return Response({"ok": False, "reason": reason, "detail": OCS.message(reason, lang)},
                    status=http or _CODE.get(reason, status.HTTP_400_BAD_REQUEST))


class _Base(APIView):
    owner_only = True

    def shop(self, request):
        """-> (business, None) or (None, Response)."""
        if _off(request):
            return None, _refuse(request, "off")
        prof, role, bad = _require_business(request)
        if bad:
            return None, bad
        if self.owner_only:
            no = _owner_only(request, role)
            if no is not None:
                return None, no
        return prof, None


class OffersView(_Base):
    def get(self, request):
        prof, bad = self.shop(request)
        if bad:
            return bad
        lang = req_lang(request)
        posts = []
        try:
            from . import bizai_prochar as BP
            posts = [{"id": it.get("id", ""), "title": it.get("title", ""),
                      "kind": it.get("kind", "")} for it in BP._plan_items(prof)][:40]
        except Exception:  # noqa: BLE001
            posts = []
        return Response({"codes": OCS.list_for(prof, lang), "posts": posts,
                         "channels": list(OCS.SUFFIX)})

    def post(self, request):
        prof, bad = self.shop(request)
        if bad:
            return bad
        oc, err = OCS.create(prof, request.user, request.data)
        if err:
            return _refuse(request, err)
        return Response({"code": OCS.payload(oc, req_lang(request))},
                        status=status.HTTP_201_CREATED)


class OfferDetailView(_Base):
    def get(self, request, pk):
        prof, bad = self.shop(request)
        if bad:
            return bad
        from .models import OfferCode
        oc = OfferCode.objects.filter(business=prof, pk=pk, parent__isnull=True).first()
        if oc is None:
            return _refuse(request, "not_found")
        return Response({"code": OCS.payload(oc, req_lang(request))})


class OfferActView(_Base):
    def post(self, request, pk, action):
        prof, bad = self.shop(request)
        if bad:
            return bad
        lang = req_lang(request)
        if action == "variant":
            v, err = OCS.add_variant(prof, request.user, pk, request.data)
            if err:
                return _refuse(request, err)
            return Response({"code": OCS.payload(OCS.root_of(v), lang)},
                            status=status.HTTP_201_CREATED)
        if action == "post":
            r, err = OCS.set_root_post(prof, pk, request.data)
            if err:
                return _refuse(request, err)
            return Response({"code": OCS.payload(r, lang)})
        if action == "stop":
            oc = OCS.stop(prof, pk)
            if oc is None:
                return _refuse(request, "not_found")
            return Response({"code": OCS.payload(OCS.root_of(oc), lang)})
        return _refuse(request, "not_found")


class OfferCheckView(_Base):
    """The till asks before checkout: does this code work for this cart?"""
    owner_only = False

    def post(self, request):
        prof, bad = self.shop(request)
        if bad:
            return bad
        lang = req_lang(request)
        try:
            sub = max(0, int(request.data.get("subtotal") or 0))
        except (TypeError, ValueError):
            sub = 0
        oc, disc, err = OCS.check(prof, request.data.get("code"), sub,
                                  str(request.data.get("customer_phone") or ""))
        if err:
            return Response({"ok": False, "reason": err[0],
                             "detail": OCS.refusal_text(err, lang)}, status=422)
        root = OCS.root_of(oc)
        return Response({"ok": True, "code": oc.code, "discount": disc,
                         "terms": OCS.terms_text(root, lang),
                         "once_per_customer": root.once_per_customer})


class OfferApplyOrderView(_Base):
    """The owner writes the code a customer gave on an online order."""
    def post(self, request):
        prof, bad = self.shop(request)
        if bad:
            return bad
        lang = req_lang(request)
        try:
            oid = int(request.data.get("order_id"))
        except (TypeError, ValueError):
            return _refuse(request, "not_found", 404)
        order, red, err = OCS.apply_to_order(prof, oid, request.data.get("code"))
        if err:
            return Response({"ok": False, "reason": err[0],
                             "detail": OCS.refusal_text(err, lang)},
                            status=404 if err[0] == "not_found" else 422)
        return Response({"ok": True, "order_id": order.pk, "total": str(order.total),
                         "discount": red.discount, "code": red.offer.code})
