"""pay1 — payments API (the app only ever talks to these; never to a gateway).

  GET  payments/config?flavour=play|apk   channels (owner switches), products
                                          with server prices, entitlement state
  GET  payments/state                     entitlement summary (+ recompute)
  POST payments/checkout {sku, idem, flavour}      gateway order -> redirect_url
  GET  payments/orders/<id>               order status (re-verifies if pending)
  POST payments/play/precheck {sku}       would a Play purchase double-charge?
  POST payments/play/verify {kind, product_id, purchase_token}
  POST payments/play/rtdn                 Google Pub/Sub push (RTDN)
  POST payments/gateway/ipn               gateway server-to-server notification
"""
import logging

from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .i18n import req_lang
from .payments import catalog, entitlement as E, service as S

log = logging.getLogger(__name__)


def _err(reason, lang, code=400, **extra):
    return Response({"ok": False, "reason": reason, "message": S.message(reason, lang), **extra},
                    status=code)


def _flavour(v):
    return "play" if str(v or "").lower() == "play" else "apk"


def _order_json(o):
    return {"id": o.pk, "sku": o.sku, "kind": o.kind, "plan": o.plan, "status": o.status,
            "amount_bdt": str(o.amount_bdt), "currency": o.currency,
            "created_at": o.created_at.isoformat(),
            "paid_at": o.paid_at.isoformat() if o.paid_at else None,
            "redirect_url": (o.raw or {}).get("redirect_url", "")
            if o.status in ("created", "pending") else ""}


class PaymentsConfigView(APIView):
    def get(self, request):
        from . import billing
        with billing.config_scope():      # payfast: one pricing-config read per call
            return Response(S.config_for(request.user, _flavour(request.query_params.get("flavour")),
                                         req_lang(request)))


class PaymentsStateView(APIView):
    def get(self, request):
        from . import billing
        with billing.config_scope():      # payfast: one pricing-config read per call
            return Response(E.summary(request.user))


class PaymentsCheckoutView(APIView):
    def post(self, request):
        lang = req_lang(request)
        d = request.data or {}
        sku = str(d.get("sku", ""))[:32]
        try:
            o = S.checkout(request.user, sku, source="app", idem=str(d.get("idem", ""))[:64],
                           flavour=_flavour(d.get("flavour")), ip=_ip(request), lang=lang)
        except S.PayError as e:
            return _err(e.reason, lang, e.status)
        from . import buy_origin  # buyinside: where the purchase started
        buy_origin.record(d.get("origin"), sku, "started")
        return Response({"ok": True, "order": _order_json(o)}, status=status.HTTP_201_CREATED)


class PaymentsOrderView(APIView):
    def get(self, request, pk):
        from .models import PaymentOrder
        o = PaymentOrder.objects.filter(pk=pk, user=request.user).first()
        if o is None:
            return _err("not_found", req_lang(request), 404)
        if o.status in ("pending", "cancelled", "failed"):
            o = S.complete(o, via="poll")
        o.refresh_from_db()
        return Response({"ok": True, "order": _order_json(o), "state": E.summary(request.user)})


class PlayPrecheckView(APIView):
    """Before the app opens Google's purchase sheet: refuse when a PREPAID
    gateway period of the same or a higher tier is still running (that would
    charge twice for the same time). Upgrades are always allowed."""
    def post(self, request):
        from django.utils import timezone
        from .models import PlanPeriod
        lang = req_lang(request)
        sku = str((request.data or {}).get("sku", ""))[:32]
        from . import buy_origin  # buyinside: where the purchase started
        buy_origin.record((request.data or {}).get("origin"), sku, "started")
        d = catalog.describe(sku)
        pc = catalog.pay_cfg()
        if not d:
            return _err("not_for_sale", lang)
        if not pc["play_enabled"]:
            return _err("channel_off", lang, 409)
        now = timezone.now()
        if d["kind"] == "sub":
            # pay-e2e: only the SAME sku is a double charge on Play. A period
            # change (monthly <-> yearly) or a tier change is a Play
            # REPLACEMENT of the running token (linkedPurchaseToken), never a
            # second subscription, so it is allowed.
            from .payments.play import active_sub_skus
            if sku in active_sub_skus(request.user, now):
                return _err("already_active", lang, 409)
            for p in PlanPeriod.objects.filter(user=request.user, status="active",
                                               ends_at__gt=now):
                if p.source == "gateway" and E.tier(p.plan) >= E.tier(d["plan"]):
                    return _err("prepaid_active", lang, 409, until=p.ends_at.isoformat())
        from .payments import play
        return Response({"ok": True, "play_account_id": play.account_id(request.user)})


class PlayVerifyView(APIView):
    def post(self, request):
        from .payments import play
        lang = req_lang(request)
        d = request.data or {}
        token = str(d.get("purchase_token", ""))[:4096]
        product_id = str(d.get("product_id", ""))[:64]
        kind = str(d.get("kind", ""))
        if not token or not product_id or kind not in ("sub", "pack"):
            return _err("bad_request", lang)
        if not catalog.pay_cfg()["play_enabled"]:
            return _err("channel_off", lang, 409)
        if not play.configured():
            return _err("not_configured", lang, 503)
        try:
            if kind == "sub":
                r = play.sync_subscription(token, request.user)
            else:
                r = play.sync_pack(token, product_id, request.user)
        except play.PlayError as e:
            log.info("play verify refused: %s", e.reason)
            return _err(e.reason, lang, e.status if e.status in (400, 403, 409, 503) else 502)
        r.pop("user", None)
        if r.get("ok") and (r.get("entitled") or r.get("state") == "granted"):
            from . import buy_origin  # buyinside: where the purchase started
            buy_origin.record(d.get("origin"), r.get("sku") or product_id, "completed")
        return Response({"ok": bool(r.get("ok")), **r, "entitlement": E.summary(request.user)})


class PlayRtdnView(APIView):
    """Pub/Sub push endpoint. 2xx = processed (or a duplicate / not ours);
    5xx makes Pub/Sub retry (Google outage); 401/403 for bad auth."""
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        from .payments import play
        try:
            play.authenticate_push(request.META.get("HTTP_AUTHORIZATION", ""),
                                   request.query_params.get("token", ""))
        except play.PlayError as e:
            E.event(None, "play.rtdn_rejected", "play", "", reason=e.reason)
            return Response({"ok": False}, status=e.status)
        try:
            out = play.handle_rtdn(request.data)
        except play.PlayError as e:
            if e.status >= 500:
                return Response({"ok": False, "retry": True}, status=503)
            return Response({"ok": False, "reason": e.reason}, status=200 if
                            e.reason in ("wrong_package",) else 400)
        return Response({"ok": True, "outcome": out})


class GatewayIpnView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        code, body = S.handle_ipn(request.body, dict(request.headers))
        return Response(body, status=code)


def _ip(request):
    xff = request.META.get("HTTP_X_FORWARDED_FOR", "")
    return (xff.split(",")[0].strip() if xff else request.META.get("REMOTE_ADDR", ""))[:45]


# ---- billing-v2 ---- (owner order 27 Oct) API for the app's Plan & credits
# and Help screens. Contract: owner_actions/BILLING_FIXES_BN.md.
class CreditsStateView(APIView):
    """GET credits/state -> {balance, now_usable, locked, unlocks_at, negative,
    blocked, purchase_blocked, buckets, plan_expires_at, unlock_pct,
    unlock_hours, refund_window_hours, server_time}"""
    def get(self, request):
        from . import credits as CR
        return Response(CR.state(request.user))


class RefundListView(APIView):
    """GET credits/refunds -> {window_hours, policy, purchases[], requests[]}
    POST credits/refunds {purchase_id, reason} -> 201 {ok, request} or
    409 {ok:false, reason: outside_window|already_requested|not_refundable,
    message, policy}"""
    def get(self, request):
        from .payments import refunds as R
        return Response(R.refundable(request.user, lang=req_lang(request)))

    def post(self, request):
        from .payments import refunds as R
        lang = req_lang(request)
        d = request.data or {}
        try:
            pid = int(d.get("purchase_id") or 0)
        except (TypeError, ValueError):
            pid = 0
        from .i18n import pick
        if R.rate_limited(request.user):
            return Response({"ok": False, "reason": "rate_limited",
                             "message": pick(lang, "অনেকবার চেষ্টা হয়েছে। এক ঘণ্টা পরে আবার চেষ্টা করুন।",
                                             "Too many tries. Please try again in an hour."),
                             "policy": R.policy(lang)}, status=429)
        try:
            r = R.create_request(request.user, pid, str(d.get("reason") or "")[:2000])
        except R.RefundError as e:
            msg = {"outside_window": ("রিফান্ডের সময় শেষ। নিচের নীতিটি দেখুন।",
                                      "The refund window has passed. See the policy below."),
                   "already_requested": ("এই কেনাকাটার জন্য আগেই অনুরোধ করা হয়েছে।",
                                         "A request for this purchase was already sent."),
                   "not_refundable": ("এই কেনাকাটা রিফান্ড করা যায় না।",
                                      "This purchase can't be refunded."),
                   "not_found": ("খুঁজে পাওয়া যায়নি।", "Not found.")}.get(e.reason, ("", ""))
            from .i18n import pick
            return Response({"ok": False, "reason": e.reason, "message": pick(lang, *msg),
                             "policy": R.policy(lang)}, status=e.status)
        return Response({"ok": True, "request": R._req_json(r)}, status=status.HTTP_201_CREATED)
# ---- /billing-v2 ----
