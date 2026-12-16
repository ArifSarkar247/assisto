"""seed_wake_ads — the E2E seed for board rows 19 ("Hey Assisto" wake word)
and 54 (ads / AdMob + consent), e2e.yml group start+wakeads, AFTER seed_e2e.
CI database only (a throw-away Postgres per run).

    python manage.py seed_wake_ads --settings=assisto_backend.settings_e2eproof --out x.json

1. flags for demo user A: `voice_assistant` (Hey Assisto opens it), and the
   safety screens the ads walk opens (`kids_watch`, `blood_donors`,
   `care_call`) — on production they are the owner's switches;
2. ads like production on the day real ads are live: `admob_real_ids` ON,
   the owner allows personalised ads (`admob_personalized`) so the test can
   prove that UMP consent still decides, and A's phone is on Owner Admin ->
   AdMob -> "Ad test phones" (A = an owner / tester phone -> Google TEST
   units only). B is a normal Free user (real ids in /ads/config — the app's
   debug build still maps them to TEST units; nothing is ever requested from
   Google: the E2E fakes the Mobile Ads platform channel);
3. A and B on the Free plan (seed_reality gave them a 30-day trial), A's
   trial unused (the last flow starts it: a paid plan = zero ads);
4. self-check: the wake-word model is served, A gets test units + the
   test-only mark, B gets non-test units, paid/free as expected.
"""
import json

from django.core.management.base import BaseCommand

FLAGS = ("voice_assistant", "kids_watch", "blood_donors", "care_call")


class Command(BaseCommand):
    help = "Seed the wake word + ads E2E (CI only)."

    def add_arguments(self, parser):
        parser.add_argument("--out", default="seed_wake_ads.json")

    def handle(self, *args, **opts):
        from core import billing, integrations, plans
        from core import feature_flags as FF
        from core.logic import ads as A
        from core.models import FeatureFlag
        from core.phone import find_user
        from core.views_ads import test_ads_account
        from core.views_voice import wake_config

        a = find_user("01700000001")
        b = find_user("01700000002")
        # seed_reality gives both demo users a 30-day trial (premium-gated
        # screens): ads are a FREE-plan thing, so this group starts them on
        # the Free plan with the trial unused (ad5 starts A's trial itself)
        for u in (a, b):
            u.trial_until = None
            u.plan, u.plan_until = "free", None
            u.save(update_fields=["trial_until", "plan", "plan_until"])
        FF.ensure_seeded()
        for key in FLAGS:
            row = FeatureFlag.objects.filter(key=key).first()
            if row is not None and a.id not in (row.allow_user_ids or []):
                row.allow_user_ids = list(row.allow_user_ids or []) + [a.id]
                row.save(update_fields=["allow_user_ids", "updated_at"])
        FF.invalidate()

        row = billing.get_config()
        d = dict(row.data or {})
        d["ad_rewards"] = dict(d.get("ad_rewards") or {}, admob_real_ids=True,
                               admob_personalized=True, hero_enabled=True,
                               place_banner=True, consent_debug_eea=False)
        row.data = d
        row.save()
        integrations.save("admob", {"ad_test_phones": "01700000001"})

        caps = billing.cfg()["ad_rewards"]
        adm = integrations.get("admob")
        real_a, _, units_a = A.serving_units(caps, adm, integrations.is_enabled("admob"),
                                             force_test=test_ads_account(a, adm))
        real_b, _, units_b = A.serving_units(caps, adm, integrations.is_enabled("admob"),
                                             force_test=test_ads_account(b, adm))
        wk = wake_config()
        checks = [(f"{k} on for A", FF.is_on(k, a, False)) for k in FLAGS] + [
            ("wake-word model served", wk.get("available") is True),
            ("A is a test-ads account", test_ads_account(a, adm) is True),
            ("A gets Google TEST units only", (not real_a) and all(A.is_test_id(u) for u in units_a.values())),
            ("B is not a test-ads account", test_ads_account(b, adm) is False),
            ("B gets real (non-test) units", real_b and not any(A.is_test_id(u) for u in units_b.values())),
            ("A is on the Free plan", plans.effective_plan(a) == "free"),
            ("B is on the Free plan", plans.effective_plan(b) == "free"),
            ("A may start the trial", plans.trial_available(a)),
            ("owner allows personalised ads", caps.get("admob_personalized") is True),
        ]
        failed = [n for n, ok in checks if not ok]
        out = {"checks": [{"name": n, "ok": bool(ok)} for n, ok in checks],
               "failed_critical": failed}
        with open(opts["out"], "w", encoding="utf-8") as fh:
            json.dump(out, fh, indent=1, default=str, ensure_ascii=False)
        self.stdout.write(json.dumps(out, default=str, ensure_ascii=False))
