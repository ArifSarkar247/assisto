"""seed_photo_food — the E2E seed for board rows 22 (Photo Studio) + 37 (food
photo -> calories), e2e.yml group start+photofood, AFTER seed_e2e. CI DB only.

    python manage.py seed_photo_food --settings=assisto_backend.settings_e2eproof --out x.json

1. allow-list ONLY demo user A for `food_calories` (the flag is OFF by default
   in a fresh DB; the owner's tester allow-list mechanism);
2. a FAKE "photo_openai" integration (status working, CI key, cost per image)
   so cloud edits are priced and offered — the provider call itself is the CI
   fake in ci_e2e/fakes.py (fake_photo_run), never OpenAI;
3. A stays a FREE user (the main user) with free test credits, so the flows
   prove the free path: lifetime gift, then credits charged / refunded;
   `free_gen_lifetime` = 1 in THIS throw-away DB only, so the second AI edit
   is a paid one (production keeps its own value); A's seed trial is ended
   so A really is on the Free plan;
4. self-check: flag, photo_ready, provider ready + priced, quotes, models.
"""
import json
import os

from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Seed the Photo Studio + food calories E2E (CI only)."

    def add_arguments(self, parser):
        parser.add_argument("--out", default="seed_photo_food.json")

    def handle(self, *args, **opts):
        from core import billing, integrations
        from core import credits as CR
        from core import feature_flags as FF
        from core import photo_models as PM
        from core import photo_studio_service as S
        from core.models import FeatureFlag, Integration, PhotoStudioJob
        from core.phone import find_user
        from core.views_food import photo_ready

        a = find_user("01700000001")
        b = find_user("01700000002")
        FF.ensure_seeded()
        row = FeatureFlag.objects.filter(key="food_calories").first()
        if row is not None and a.id not in (row.allow_user_ids or []):
            row.allow_user_ids = list(row.allow_user_ids or []) + [a.id]
            row.save(update_fields=["allow_user_ids", "updated_at"])
        FF.invalidate()

        integrations.save("photo_openai", {"api_key": "ci-fake-photo-not-a-key",
                                           "cost_per_image_usd": 0.04})
        Integration.objects.filter(slug="photo_openai").update(
            status="working", detail="CI fake (ci_e2e)")

        cfg = billing.get_config()
        data = dict(cfg.data or {})
        ps = dict(data.get("photo_studio") or {})
        ps["free_gen_lifetime"] = 1
        # the owner's licence switch for the on-device models (default OFF:
        # with it off NO phone model is served — upscale AND background are
        # hidden). ON here so ps3 proves the tools; production follows the
        # owner's own setting.
        ps["realesrgan_allowed"] = os.environ.get("E2E_PHOTO_MODELS") == "1"
        data["photo_studio"] = ps
        cfg.data = data
        cfg.save(update_fields=["data", "updated_at"])

        a.plan = "free"
        a.plan_until = None
        a.trial_until = None          # seed_reality gives everyone a 30-day trial
        a.save(update_fields=["plan", "plan_until", "trial_until"])
        PhotoStudioJob.objects.filter(user=a).delete()        # re-runnable
        if (a.ai_credits or 0) < 60:
            CR.grant(a, CR.FREE, 80, note="e2e-22-37 seed (CI DB only)")
        a.refresh_from_db()

        st = S.providers_state("en")
        q_edit = S.quote(a, "prompt_edit")
        q_hd = S.quote(a, "enhance_hd")
        man = PM.load_manifest()
        served = PM.client_manifest(None)
        roles = sorted({f.get("role") for f in (man or {}).get("files", [])}) if man else []
        want_models = os.environ.get("E2E_PHOTO_MODELS") == "1"
        checks = [
            ("food_calories on for A", FF.is_on("food_calories", a, False)),
            ("food_calories OFF for B", not FF.is_on("food_calories", b, False)),
            ("food photo_ready (vision provider)", photo_ready()),
            ("photo provider ready", st["ready"] and st["active"] == "photo_openai"),
            ("A is free", S.is_free(a)),
            ("prompt_edit: gift first", q_edit.get("ok") and [o["via"] for o in q_edit["options"]]
             == ["gift", "credits"]),
            ("enhance_hd export: credits offered", any(o["via"] == "credits" for o in q_hd["options"])),
            ("A has credits", (a.ai_credits or 0) >= 40),
        ]
        if want_models:
            checks.append(("phone models served (upscale + segment)",
                           served.get("available") and "upscale" in roles and "segment" in roles))
        failed = [n for n, ok in checks if not ok]
        out = {"checks": [{"name": n, "ok": bool(ok)} for n, ok in checks],
               "failed_critical": failed, "credits_a": a.ai_credits,
               "quote_prompt_edit": q_edit, "quote_enhance_hd": q_hd, "model_roles": roles}
        with open(opts["out"], "w", encoding="utf-8") as fh:
            json.dump(out, fh, indent=1, default=str, ensure_ascii=False)
        self.stdout.write(json.dumps(out, default=str, ensure_ascii=False))
