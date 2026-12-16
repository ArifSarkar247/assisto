"""seed_learn_cert — the E2E seed for board row 32 (Assisto learning
certificate), e2e.yml group start+learncert, AFTER seed_e2e. CI database only.

    python manage.py seed_learn_cert --settings=assisto_backend.settings_e2eproof --out x.json

1. a clean start: demo user A's certificates, graded language results and
   Quran-completion rows are removed (re-runnable; nothing else is touched);
2. `learning_certificate`, `language_packs` and `quran_learn` are allowed for
   A — on production they are the owner's switches;
3. self-check: the flags are on for A, the English pack loads, an all-wrong
   placement is NOT a pass (no certificate offer) and an all-right one is.
"""
import json

from django.core.management.base import BaseCommand

FLAGS = ("learning_certificate", "language_packs", "quran_learn")


class Command(BaseCommand):
    help = "Seed the learning certificate E2E (CI only)."

    def add_arguments(self, parser):
        parser.add_argument("--out", default="seed_learn_cert.json")

    def handle(self, *args, **opts):
        from core import feature_flags as FF
        from core import learn_cert as LC
        from core.logic import langpacks as LP
        from core.models import FeatureFlag, PaCollectionItem
        from core.phone import find_user

        a = find_user("01700000001")
        FF.ensure_seeded()
        for key in FLAGS:
            row = FeatureFlag.objects.filter(key=key).first()
            if row is not None and a.id not in (row.allow_user_ids or []):
                row.allow_user_ids = list(row.allow_user_ids or []) + [a.id]
                row.save(update_fields=["allow_user_ids", "updated_at"])
        FF.invalidate()
        PaCollectionItem.objects.filter(
            user=a, collection__in=[LC.COLL, "learn_results", LC.QURAN_DONE]).delete()
        en = LP.load("en")
        qs = en["placement"]["questions"] if en else []
        wrong = LP.grade_placement(en, {q["id"]: (q["answer"] + 1) % len(q["options"]) for q in qs}) if en else {}
        right = LP.grade_placement(en, {q["id"]: q["answer"] for q in qs}) if en else {}
        checks = [(f"{k} on for A", FF.is_on(k, a, False)) for k in FLAGS] + [
            ("English pack loads", en is not None),
            ("all-wrong placement is not a pass", wrong.get("passed") is False),
            ("all-right placement is a pass", right.get("passed") is True),
            ("A starts with no certificate", not PaCollectionItem.objects.filter(user=a, collection=LC.COLL).exists()),
        ]
        failed = [n for n, ok in checks if not ok]
        out = {"checks": [{"name": n, "ok": bool(ok)} for n, ok in checks],
               "failed_critical": failed}
        with open(opts["out"], "w", encoding="utf-8") as fh:
            json.dump(out, fh, indent=1, default=str, ensure_ascii=False)
        self.stdout.write(json.dumps(out, default=str, ensure_ascii=False))
