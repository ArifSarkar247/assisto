"""seed_rel33 — the E2E seed for board row 33 (Probashi corner + Budget &
Remittance) reliability proof, AFTER seed_e2e. CI database only (throw-away
user A of seed_reality).

    python manage.py seed_rel33 --settings=assisto_backend.settings_e2eproof --out x.json

For A (01700000001):
  * flag budget_remittance allow-listed for A (the feature is default OFF);
  * a clean start: every Budget & Remittance row of A is deleted (entries,
    settings + bills, the spending made here (ref rm:), the family plan rows,
    the linked goal) — re-runnable;
  * the first-visit guide marked done (the flows test entries, not the guide);
  * one bill "CI বিদ্যুৎ বিল" ৳১,৪০০ due on the 31st, category other, unpaid
    (r33_2 double-taps its "Mark paid").
Self-check -> --out; the workflow fails before the emulator when red.
"""
import json

from django.core.management.base import BaseCommand

PHONE_A = "01700000001"
BILL_NAME = "CI বিদ্যুৎ বিল"


class Command(BaseCommand):
    help = "Seed the Budget & Remittance reliability E2E (CI only)."

    def add_arguments(self, parser):
        parser.add_argument("--out", default="seed_rel33.json")

    def handle(self, *args, **opts):
        from core import feature_flags as FF
        from core import remittance_service as S
        from core.models import FeatureFlag, RemittanceEntry, Transaction
        from core.phone import find_user

        a = find_user(PHONE_A)
        FF.ensure_seeded()

        def allow(key, users):
            row = FeatureFlag.objects.filter(key=key).first()
            if row is None:
                return False
            ids = list(row.allow_user_ids or [])
            for x in users:
                if x.id not in ids:
                    ids.append(x.id)
            row.allow_user_ids = ids
            row.save(update_fields=["allow_user_ids", "updated_at"])
            return True

        flags = {"budget_remittance": allow(S.FLAG, [a])}
        FF.invalidate()

        # ---- clean re-run: everything this feature holds for A
        removed = S.delete_all(a)

        # ---- guide done + one unpaid bill
        p = S.profile(a)
        p.guide_done = True
        p.save(update_fields=["guide_done", "updated_at"])
        d = S.profile_data(p)
        bill = S.clean_bill({"name": BILL_NAME, "amount": "1400", "due_day": 31, "category": "other"})
        bill["id"] = 1
        d["bills"] = [bill]
        S.save_profile(p, d)

        p = S.profile(a)
        bills = S.profile_data(p).get("bills") or []
        checks = {
            "flags": all(flags.values()),
            "flag on for A": S.flag_on(a),
            "no remittance entries": not RemittanceEntry.objects.filter(user=a).exists(),
            "no spending made here": not Transaction.objects.filter(user=a, ref__startswith="rm:").exists(),
            "guide done": p.guide_done,
            "one unpaid bill": len(bills) == 1 and bills[0].get("name") == BILL_NAME
            and not bills[0].get("paid_months"),
        }
        failed = [k for k, v in checks.items() if not v]
        out = {"failed_critical": failed, "checks": checks, "user_a": a.pk,
               "removed_rows": removed, "bill_id": bills[0].get("id") if bills else None,
               "bill_name": BILL_NAME}
        with open(opts["out"], "w", encoding="utf-8") as fh:
            json.dump(out, fh, ensure_ascii=False, indent=1, default=str)
        self.stdout.write(json.dumps(out, ensure_ascii=False, default=str))
