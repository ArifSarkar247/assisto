"""seed_wed_farm — the E2E seed for board rows 42 (wedding & events + guest
RSVP) and 44 (farmer mode), e2e.yml group start+wedfarm, AFTER seed_e2e.
CI database only.

    python manage.py seed_wed_farm --settings=assisto_backend.settings_e2eproof --out x.json

1. a clean start: demo user A's wedding/* and farmer/* rows are removed
   (re-runnable; nothing else is touched);
2. A is a FREE user (the main user) with free test credits, so the crop
   photo proves the free path: "Use N credits", charged / refunded;
3. self-check: both features are ON for A (registry default, no allow-list),
   the crop-photo vision provider is ready (the CI fake), the Farmers hub
   offers the crop photo, A has credits.
"""
import json

from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Seed the wedding RSVP + farmer mode E2E (CI only)."

    def add_arguments(self, parser):
        parser.add_argument("--out", default="seed_wed_farm.json")

    def handle(self, *args, **opts):
        from core import credits as CR
        from core import feature_flags as FF
        from core.logic import world_content as WC
        from core.models import PaCollectionItem
        from core.phone import find_user
        from core.views_food import photo_ready

        a = find_user("01700000001")
        FF.ensure_seeded()
        FF.invalidate()
        PaCollectionItem.objects.filter(
            user=a, collection__regex=r"^(wedding|farmer)/").delete()
        a.plan = "free"
        a.plan_until = None
        a.trial_until = None          # seed_reality gives everyone a 30-day trial
        a.save(update_fields=["plan", "plan_until", "trial_until"])
        if (a.ai_credits or 0) < 60:
            CR.grant(a, CR.FREE, 80, note="e2e-42-44 seed (CI DB only)")
        a.refresh_from_db()
        hub = WC.hub_public("farmers", "bn") or {}
        checks = [
            ("wedding_events on for A", FF.is_on("wedding_events", a, False)),
            ("farmer_mode on for A", FF.is_on("farmer_mode", a, False)),
            ("crop photo: vision provider ready", photo_ready()),
            ("farmers hub offers the crop photo", hub.get("photo") == "crop"),
            ("A has credits", (a.ai_credits or 0) >= 40),
        ]
        failed = [n for n, ok in checks if not ok]
        out = {"checks": [{"name": n, "ok": bool(ok)} for n, ok in checks],
               "failed_critical": failed, "credits_a": a.ai_credits}
        with open(opts["out"], "w", encoding="utf-8") as fh:
            json.dump(out, fh, indent=1, default=str, ensure_ascii=False)
        self.stdout.write(json.dumps(out, default=str, ensure_ascii=False))
