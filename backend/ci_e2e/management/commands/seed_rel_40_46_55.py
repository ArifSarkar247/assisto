"""seed_rel_40_46_55 — the E2E seed for the reliability proof of board rows
40 (Service guide + Student corner), 46 (Blood donor) and 55 (app start),
e2e.yml group start+bloodguide, AFTER seed_e2e. CI database only (the
throw-away users A and B of seed_reality; sample data only).

    python manage.py seed_rel_40_46_55 --settings=assisto_backend.settings_e2eproof --out x.json

  * `blood_donors` (default OFF) allow-listed for A and B (the owner's tester
    allow-list mechanism);
  * B = an O+ blood donor in Dhaka (district only, number private, consent of
    the current version, available, never donated -> eligible): every A+
    request from Dhaka reaches B;
  * a clean start: A's live blood requests closed, A <-> B threads removed
    (the push / notice counts of the flows start from zero);
  * row 40: `service_guide` / `student_corner` are default ON — checked only;
  * row 55: nothing to seed (the flow works on the phone's own stores).
Self-check of all of the above -> --out; the workflow fails before the
emulator when red.
"""
import json

from django.core.management.base import BaseCommand
from django.utils import timezone


class Command(BaseCommand):
    help = "Seed the rows 40 / 46 / 55 reliability E2E (CI only)."

    def add_arguments(self, parser):
        parser.add_argument("--out", default="seed_rel_40_46_55.json")

    def handle(self, *args, **opts):
        from core import blood_panel as BP
        from core import feature_flags as FF
        from core.logic import blood_rules as BR
        from core.models import BloodDonor, BloodRequest, BloodThread, FeatureFlag
        from core.phone import find_user

        a = find_user("01700000001")
        b = find_user("01700000002")
        FF.ensure_seeded()
        row = FeatureFlag.objects.filter(key=BP.FLAG).first()
        if row is not None:
            ids = list(row.allow_user_ids or [])
            for u in (a, b):
                if u.id not in ids:
                    ids.append(u.id)
            row.allow_user_ids = ids
            row.save(update_fields=["allow_user_ids", "updated_at"])
        FF.invalidate()

        now = timezone.now()
        BloodRequest.objects.filter(requester=a, state__in=BloodRequest.LIVE).update(
            state="closed", closed_at=now)
        BloodThread.objects.filter(donor=b, seeker=a).delete()
        BloodDonor.objects.filter(user=a).delete()
        d, _ = BloodDonor.objects.get_or_create(user=b)
        d.enabled, d.available = True, True
        d.consent_at, d.consent_version = now, BR.CONSENT_VERSION
        d.blood_group, d.sex = "O+", "m"
        d.district, d.area_text = "dhaka", "Mirpur"
        d.lat = d.lng = None
        d.last_donation = None
        d.phone_public = d.email_public = False
        d.save()

        checks = {
            "blood_donors on for A": BP.flag_on(a),
            "blood_donors on for B": BP.flag_on(b),
            "B listed O+ Dhaka, eligible, private number": (
                BP.get_donor(b).enabled and BP.get_donor(b).blood_group == "O+"
                and BP.eligibility(BP.get_donor(b))["eligible"]
                and not BP.get_donor(b).phone_public),
            "A has no live request": not BloodRequest.objects.filter(
                requester=a, state__in=BloodRequest.LIVE).exists(),
            "service_guide on for A": FF.is_on("service_guide", a),
            "student_corner on for A": FF.is_on("student_corner", a),
        }
        failed = [k for k, v in checks.items() if not v]
        out = {"failed_critical": failed, "checks": checks, "donor_b": d.pk}
        with open(opts["out"], "w", encoding="utf-8") as fh:
            json.dump(out, fh, ensure_ascii=False, indent=1, default=str)
        self.stdout.write(json.dumps(out, ensure_ascii=False, default=str))
