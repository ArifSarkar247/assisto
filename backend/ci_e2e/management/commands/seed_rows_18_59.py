"""seed_rows_18_59 — the E2E seed for board rows 18 (after-call note + money
from notifications) and 59 (child's emergency audio), e2e.yml groups
start+callmoney / start+kidaudio, AFTER seed_e2e. CI database only.

    python manage.py seed_rows_18_59 --settings=assisto_backend.settings_e2eproof --out x.json

Row 18 (callmoney): nothing to switch on — `money`, `reminders` and
`money_notif_sms` are default ON. A clean start only: A's khata rows with
the flow's sample TrxIDs and A's loans for the flow's typed name are removed
(re-runnable). Sample data only.

Row 59 (kidaudio): the device user A (Reality Rahim) is the CHILD and E
(Reality Dipu, made up) the verified PARENT — E's My Circle edge calls A
"child", A's edge back calls E "mother" (core.guardianship.verified_parent).
`child_emergency_audio` (default OFF) is allow-listed for A and E only (the
owner's tester allow-list mechanism). Earlier consents / sessions between the
two are removed, and A's SOS is resolved. The consent itself (parent asks,
child agrees on the phone) is made by the flow through the REAL endpoints
and the REAL screen. Self-check of all of the above.
"""
import json

from django.core.management.base import BaseCommand

TRX_IDS = ("9JK7AB12CD", "7AB3CD9EFG")
LOAN_PERSON = "Karim Store"


class Command(BaseCommand):
    help = "Seed the rows 18 + 59 E2E (CI only)."

    def add_arguments(self, parser):
        parser.add_argument("--out", default="seed_rows_18_59.json")

    def handle(self, *args, **opts):
        from core import feature_flags as FF
        from core import guardianship as G
        from core import kid_audio as KA
        from core.models import (CircleMember, FeatureFlag, KidAudioConsent,
                                 KidAudioSession, Loan, Transaction)
        from core.phone import find_user

        a = find_user("01700000001")
        e = find_user("01700000006")
        FF.ensure_seeded()

        # ---- row 18: a clean start
        Transaction.objects.filter(user=a, ref__in=TRX_IDS).delete()
        Loan.objects.filter(user=a, person=LOAN_PERSON).delete()

        # ---- row 59: E = verified parent of A; the flag for A and E only
        row = FeatureFlag.objects.filter(key=KA.FLAG).first()
        if row is not None:
            ids = list(row.allow_user_ids or [])
            for u in (a, e):
                if u.id not in ids:
                    ids.append(u.id)
            row.allow_user_ids = ids
            row.save(update_fields=["allow_user_ids", "updated_at"])
        FF.invalidate()
        for x, y, rel, d in ((e, a, "child", "outgoing"), (a, e, "mother", "incoming")):
            CircleMember.objects.update_or_create(
                user=x, peer_user=y,
                defaults={"name": y.name, "phone": y.phone, "state": "accepted",
                          "relation": rel, "direction": d, "blocked": False})
        KidAudioSession.objects.filter(child=a).delete()
        KidAudioConsent.objects.filter(child=a).delete()
        try:
            from core import family_alerts as FA
            FA.sos_resolved(a)
        except Exception:
            pass

        checks = [
            ("money on for A", FF.is_on("money", a)),
            ("reminders on for A", FF.is_on("reminders", a)),
            ("money_notif_sms on", FF.is_on("money_notif_sms", a)),
            ("child_emergency_audio on for A", FF.is_on(KA.FLAG, a)),
            ("child_emergency_audio on for E", FF.is_on(KA.FLAG, e)),
            ("E is A's verified parent", G.verified_parent(e, a)),
            ("A is NOT E's parent", not G.verified_parent(a, e)),
            ("no active emergency for A", KA.active_emergency(a) is None),
        ]
        failed = [n for n, ok in checks if not ok]
        out = {"checks": [{"name": n, "ok": bool(ok)} for n, ok in checks],
               "child_a_id": a.id, "parent_e_id": e.id, "failed_critical": failed}
        with open(opts["out"], "w", encoding="utf-8") as fh:
            json.dump(out, fh, indent=1)
        self.stdout.write(json.dumps(out))
