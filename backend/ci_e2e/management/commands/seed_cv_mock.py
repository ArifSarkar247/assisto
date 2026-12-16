"""seed_cv_mock — the E2E seed for board rows 28 (CV builder) and 29 (mock
interview), e2e.yml group start+cvmock, AFTER seed_e2e. CI database only.

    python manage.py seed_cv_mock --settings=assisto_backend.settings_e2eproof --out x.json

1. a clean start: demo user A's CV rows and mock-interview history are
   removed (re-runnable; nothing else is touched);
2. `career_plus` (CV export / AI polish / role interview) is allowed for A —
   on production it is the owner's switch;
3. A has test credits (the flows prove: a good AI reply is charged, a cut /
   refused one is refunded) — CI DB only;
4. self-check: flags on, the AI router is "available" (CI fake provider),
   the fake polish keeps the user's facts and the TRAP-CI polish is refused
   by the real guard.
"""
import json

from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Seed the CV builder + mock interview E2E (CI only)."

    def add_arguments(self, parser):
        parser.add_argument("--out", default="seed_cv_mock.json")

    def handle(self, *args, **opts):
        from core import ai
        from core import career_service as S
        from core import credits as CR
        from core import feature_flags as FF
        from core.models import FeatureFlag, PaCollectionItem
        from core.phone import find_user

        a = find_user("01700000001")
        FF.ensure_seeded()
        row = FeatureFlag.objects.filter(key="career_plus").first()
        if row is not None and a.id not in (row.allow_user_ids or []):
            row.allow_user_ids = list(row.allow_user_ids or []) + [a.id]
            row.save(update_fields=["allow_user_ids", "updated_at"])
        FF.invalidate()
        PaCollectionItem.objects.filter(user=a, collection__in=["cv", "interview/sessions"]).delete()
        if (a.ai_credits or 0) < 60:
            CR.grant(a, CR.FREE, 80, note="e2e-28-29 seed (CI DB only)")
        a.refresh_from_db()
        guard = S.invented_facts({"summary": "BBA"}, "এমবিএ ডিগ্রিধারী", [])
        checks = [
            ("cv_builder on for A", FF.is_on("cv_builder", a, False)),
            ("mock_interview on for A", FF.is_on("mock_interview", a, False)),
            ("career_plus on for A", FF.is_on("career_plus", a, False)),
            ("AI router available (CI fake)", bool(ai.available())),
            ("A has test credits", (a.ai_credits or 0) >= 20),
            ("never-invent guard refuses an added MBA", guard == ["MBA"]),
        ]
        failed = [n for n, ok in checks if not ok]
        out = {"checks": [{"name": n, "ok": bool(ok)} for n, ok in checks],
               "failed_critical": failed, "credits": a.ai_credits}
        with open(opts["out"], "w", encoding="utf-8") as fh:
            json.dump(out, fh, indent=1, default=str, ensure_ascii=False)
        self.stdout.write(json.dumps(out, default=str, ensure_ascii=False))
