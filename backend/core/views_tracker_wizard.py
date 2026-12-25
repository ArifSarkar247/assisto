"""tracker-wizard HTTP API (mockup 29). All routes under /api/v1/vehicle/wizard/.

  GET  wizard/models                      capability table + operators (APN)
  GET  wizard/plan?model=&operator=       the setup SMS for that model + SIM
  GET  wizard/status/<pk>                 OWNER-only live state for step 6/7

Binding the device to the account is the existing owner-only pairing
(POST /api/v1/vehicle/trackers, views_vehicle.TrackerListView): one IMEI /
device id belongs to one account; anybody else gets 409 imei_taken and can
never see the tracker (404). Nothing here sends or reads an SMS.
"""
from django.utils import timezone
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response as R
from rest_framework.views import APIView

from . import tracker_wizard as TW
from . import vehicle_service as VS
from .views_vehicle import _load, _iso


class WizardModelsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        cfg = TW.server_config()
        return R({"models": [{**TW.model_json(m), "server": TW.server_target(m, cfg)}
                             for m in TW.MODELS],
                  "operators": [TW.operator_json(o) for o in TW.OPERATORS],
                  "pair_window_min": VS.vcfg()["pair_window_min"],
                  "month_credits": VS.month_credits(),
                  "sends_sms": False})


class WizardPlanView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        q = request.query_params
        p = TW.plan(q.get("model") or "", q.get("operator") or "",
                    password=str(q.get("password") or "")[:12])
        if p is None:
            return R({"reason": "bad_choice", "ok": False,
                      "models": [m["id"] for m in TW.MODELS],
                      "operators": [o["id"] for o in TW.OPERATORS]}, status=400)
        p["pair_window_min"] = VS.vcfg()["pair_window_min"]
        return R(p)


class WizardStatusView(APIView):
    """Step 6 polls this every few seconds (foreground only)."""
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        t, _acc, err = _load(request, pk, need="manage")
        if err:
            return err
        from .models import VehicleAuditLog
        now = timezone.now()
        started = (VehicleAuditLog.objects.filter(tracker=t, action="pair_requested")
                   .order_by("-at").values_list("at", flat=True).first())
        has_fix = t.last_lat is not None and t.last_fix_at is not None
        setup_s = None
        if t.state == "paired" and t.paired_at and started and t.paired_at >= started:
            end = t.last_fix_at if has_fix and t.last_fix_at >= t.paired_at else t.paired_at
            setup_s = int((end - started).total_seconds())
        expired = t.state == "expired" or (
            t.state == "pending" and t.pair_expires_at is not None
            and t.pair_expires_at < now)
        return R({"id": t.id, "state": "expired" if expired else t.state,
                  "connected": t.state == "paired", "has_fix": has_fix,
                  "protocol": t.protocol, "started_at": _iso(started),
                  "paired_at": _iso(t.paired_at), "last_seen_at": _iso(t.last_seen_at),
                  "last_fix_at": _iso(t.last_fix_at),
                  "pair_expires_at": _iso(t.pair_expires_at),
                  "disabled_reason": t.disabled_reason, "setup_s": setup_s})
