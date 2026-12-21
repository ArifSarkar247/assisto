"""seed_agent_voice — the E2E seed for board rows 16 + 20 (e2e.yml group
start+agentvoice), AFTER seed_e2e. CI database only.

    python manage.py seed_agent_voice --settings=assisto_backend.settings_e2eproof --out x.json

1. allow-list ONLY demo user A for `agent_core` (default OFF in a fresh DB;
   the owner's tester allow-list mechanism);
2. A gets a 30-day Premium plan row in THIS throw-away DB (nothing paid, no
   gateway): the proof runs 4-5 agent goals and Free allows 3 a day;
   + free test credits when A has fewer than 40 (each plan call costs credits);
3. ag6 (row 16: the approval card names the item): A gets a shop and ONE
   new cash-on-delivery order from the made-up customer "CI Rina" (৳1,500)
   — the card must read "Order: #N — CI Rina, total ৳1,500", never
   "order_id: N";
4. self-check: the flag, the plan's run limit, A<->B My Circle edge, credits.
"""
import json
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone


class Command(BaseCommand):
    help = "Seed the Agent Core + voice actions E2E (CI only)."

    def add_arguments(self, parser):
        parser.add_argument("--out", default="seed_agent_voice.json")

    def handle(self, *args, **opts):
        from core import feature_flags as FF
        from core.agentcore import runner as RN
        from core.models import AgentRun, CircleMember, FeatureFlag
        from core.phone import find_user

        a = find_user("01700000001")
        b = find_user("01700000002")
        FF.ensure_seeded()
        for key in ("agent_core",):
            row = FeatureFlag.objects.filter(key=key).first()
            if row is not None and a.id not in (row.allow_user_ids or []):
                row.allow_user_ids = list(row.allow_user_ids or []) + [a.id]
                row.save(update_fields=["allow_user_ids", "updated_at"])
        FF.invalidate()
        a.plan = "premium"
        a.plan_until = timezone.now() + timedelta(days=30)
        a.save(update_fields=["plan", "plan_until"])
        AgentRun.objects.filter(user=a).delete()      # re-runnable
        if (a.ai_credits or 0) < 150:
            # rows-16-20: ag4/ag5 add ~5 planner calls (the cut ones refunded)
            from core import credits as CR
            CR.grant(a, CR.FREE, 200, note="e2e-16-20 seed (CI DB only)")
        a.refresh_from_db()
        from decimal import Decimal
        from core.models import BusinessProfile, Order
        biz = BusinessProfile.objects.filter(user=a).first() or BusinessProfile.objects.create(
            user=a, shop_name="CI Test Shop")
        Order.objects.filter(user=a, customer_name="CI Rina").delete()     # re-runnable
        rina = Order.objects.create(user=a, business=biz, customer_name="CI Rina",
                                    total=Decimal("1500"), status="new", payment="cod")

        checks = [
            ("agent_core on for A", FF.is_on("agent_core", a, False)),
            ("agent_core OFF for B", not FF.is_on("agent_core", b, False)),
            ("A has >= 5 agent runs a day", RN.limits_for(a)["runs_per_day"] >= 5),
            ("A has AI credits", (a.ai_credits or 0) >= 10),
            ("ag6: business on for A", FF.is_on("business", a, False)),
            ("ag6: one open COD order for A", Order.objects.filter(
                user=a, customer_name="CI Rina", status="new").count() == 1),
            ("A<->B My Circle edge", CircleMember.objects.filter(
                user=a, peer_user=b, state="accepted").exists()),
        ]
        failed = [n for n, ok in checks if not ok]
        out = {"checks": [{"name": n, "ok": bool(ok)} for n, ok in checks],
               "failed_critical": failed, "credits_a": a.ai_credits,
               "limits_a": RN.limits_for(a), "ag6_order_id": rina.id}
        with open(opts["out"], "w", encoding="utf-8") as fh:
            json.dump(out, fh, indent=1)
        self.stdout.write(json.dumps(out))
