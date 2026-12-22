"""share — Assisto Share HTTP endpoints (contract: docs/share_contract.md).

Webhook (no token, HMAC): POST /api/integrations/share/<vip|public|admin>
                          and POST /api/v1/share/webhook (one URL, sharehook)
App (token):  GET share/home · POST share/join · GET share/vip ·
              POST share/vip/buy · GET share/cards/<id> ·
              POST share/cards/<id>/act · GET share/cards/<id>/image
"""
from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from rest_framework.response import Response
from rest_framework.views import APIView

from . import share as SH
from .i18n import req_lang


@csrf_exempt
@require_POST
def share_webhook(request, channel):
    """Raw body first (request.body before any parsing) — the HMAC is over
    the exact bytes. Returns in milliseconds; posting runs after commit."""
    raw = request.body
    code, body = SH.receive(channel, raw, {
        "sig": request.META.get("HTTP_X_ASSISTO_SIGNATURE"),
        "ts": request.META.get("HTTP_X_ASSISTO_TIMESTAMP"),
        "channel": request.META.get("HTTP_X_ASSISTO_CHANNEL"),
    })
    return JsonResponse(body, status=code)


@csrf_exempt
@require_POST
def share_webhook_single(request):
    """sharehook (QUESTIONS A1): ONE URL for all three channels,
    POST /api/v1/share/webhook. The channel is X-Assisto-Channel (must equal
    the signed body's `channel`); signed with SHARE_WEBHOOK_SECRET (or the
    channel's own secret). No token, CSRF exempt, raw body."""
    code, body = SH.receive(None, request.body, {
        "sig": request.META.get("HTTP_X_ASSISTO_SIGNATURE"),
        "ts": request.META.get("HTTP_X_ASSISTO_TIMESTAMP"),
        "channel": request.META.get("HTTP_X_ASSISTO_CHANNEL"),
    })
    return JsonResponse(body, status=code)


class ShareHomeView(APIView):
    def get(self, request):
        return Response(SH.home(request.user, req_lang(request)))


class ShareJoinView(APIView):
    def post(self, request):
        if str((request.data or {}).get("group") or "public") != "public":
            return Response(SH.err_body("share_vip_only"), status=403)
        code, body = SH.join_public(request.user)
        return Response(body, status=code)


class ShareVipView(APIView):
    def get(self, request):
        return Response(SH.vip_state(request.user, req_lang(request)))


class ShareVipBuyView(APIView):
    def post(self, request):
        d = request.data or {}
        code, body = SH.buy(request.user, str(d.get("product") or SH.PRODUCT),
                            d.get("idem"), req_lang(request))
        if code == 200:
            try:
                SH.reseal_new_members()
            except Exception:  # noqa: BLE001
                pass
        return Response(body, status=code)


def _card_for(request, pk):
    from .models import ShareCard
    card = ShareCard.objects.select_related("group").filter(pk=pk).first()
    if card is None or card.group is None:
        return None, None
    m = SH.membership(card.group, request.user)
    return (card, m) if m is not None else (None, None)


class ShareCardView(APIView):
    def get(self, request, pk):
        card, m = _card_for(request, pk)
        if card is None:
            return Response(SH.err_body("not_found"), status=404)
        return Response({"ok": True, "card": SH.card_dict(
            card, request.user, req_lang(request), role=m.role)})


class ShareCardActView(APIView):
    def post(self, request, pk):
        d = request.data or {}
        code, body = SH.act(pk, request.user, str(d.get("action") or ""),
                            d.get("values") or {}, req_lang(request))
        return Response(body, status=code)


class ShareCardImageView(APIView):
    def perform_content_negotiation(self, request, force=False):
        # an image request may send Accept: image/* — never 406 it
        return super().perform_content_negotiation(request, force=True)

    def get(self, request, pk):
        card, _m = _card_for(request, pk)
        if card is None or not card.image:
            return Response(SH.err_body("not_found"), status=404)
        b = bytes(card.image)
        r = HttpResponse(b, content_type=SH.image_ct(b))
        r["Cache-Control"] = "private, max-age=86400"
        return r
