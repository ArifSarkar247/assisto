"""seed_safe_faith — the E2E seed for board rows 49 + 31 (e2e.yml groups
start+safeplans / start+quranproof), AFTER seed_e2e. CI database only.

    python manage.py seed_safe_faith --settings=assisto_backend.settings_e2eproof --out x.json

1. allow-list ONLY demo user A for `safe_plans`, `quran`, `quran_learn`
   and `language_packs` (the Quran Shikhi course runs on the teaching engine,
   quranshikhi 24 Dec) — all default OFF in a fresh DB; the owner's tester
   allow-list mechanism;
2. two guardians: E (Reality Dipu, made up) is A's child in My Circle (A's
   edge says "child", E's edge back says "father" = a verified parent), and
   E accepted A's child school mode through the REAL endpoints (a standing
   request is an automatic school alert: never charged). So A is a guardian
   of E and can invite a second guardian (B) from "Guardians";
3. self-check of all of the above.
"""
import json

from django.core.management.base import BaseCommand
from django.test import Client


class Command(BaseCommand):
    help = "Seed the safety-plan / two-guardian + Quran E2E (CI only)."

    def add_arguments(self, parser):
        parser.add_argument("--out", default="seed_safe_faith.json")

    def handle(self, *args, **opts):
        from rest_framework.authtoken.models import Token

        from core import feature_flags as FF
        from core import guardian_links as GL
        from core.models import CircleMember, FeatureFlag, GuardianLink, JourneyRequest
        from core.phone import find_user

        a = find_user("01700000001")
        b = find_user("01700000002")
        e = find_user("01700000006")
        FF.ensure_seeded()
        for key in ("safe_plans", "quran", "quran_learn", "language_packs"):
            row = FeatureFlag.objects.filter(key=key).first()
            if row is not None and a.id not in (row.allow_user_ids or []):
                row.allow_user_ids = list(row.allow_user_ids or []) + [a.id]
                row.save(update_fields=["allow_user_ids", "updated_at"])
        FF.invalidate()

        # a clean start for the two-guardian proof (re-runnable)
        GuardianLink.objects.filter(child=e).delete()
        JourneyRequest.objects.filter(requester__in=[a, b], traveller=e).delete()
        for x, y, rel, d in ((a, e, "child", "outgoing"), (e, a, "father", "incoming")):
            CircleMember.objects.update_or_create(
                user=x, peer_user=y,
                defaults={"name": y.name, "phone": y.phone, "state": "accepted",
                          "relation": rel, "direction": d, "blocked": False})
        mid = CircleMember.objects.get(user=a, peer_user=e).id
        ca = Client(HTTP_AUTHORIZATION="Token %s" % Token.objects.get_or_create(user=a)[0].key,
                    HTTP_ACCEPT_LANGUAGE="en")
        ce = Client(HTTP_AUTHORIZATION="Token %s" % Token.objects.get_or_create(user=e)[0].key,
                    HTTP_ACCEPT_LANGUAGE="en")
        r = ca.post("/api/v1/journey/requests", data=json.dumps({
            "member_id": mid, "destination": {"name": "Reality School"},
            "standing": True, "minor_declared": True,
            "schedule": {"days": ["sun", "mon", "tue", "wed", "thu"],
                         "start": "07:00", "end": "14:00"}}),
            content_type="application/json")
        rid = (r.json() if r.status_code < 300 else {}).get("id")
        acc = ce.post("/api/v1/journey/requests/%s/accept" % rid, content_type="application/json") \
            if rid else None

        checks = [
            ("safe_plans on for A", FF.is_on("safe_plans", a, False)),
            ("quran on for A", FF.is_on("quran", a, False)),
            ("quran_learn on for A", FF.is_on("quran_learn", a, False)),
            ("language_packs on for A (Quran Shikhi course)", FF.is_on("language_packs", a, False)),
            ("A asked E's school mode (201)", r.status_code == 201),
            ("E accepted (2xx)", acc is not None and acc.status_code < 300),
            ("A is a guardian of E", GL.is_guardian(a, e)),
            ("B is NOT a guardian of E yet", not GL.is_guardian(b, e)),
            ("E's plan allows 2 guardians", GL.max_guardians(e) == 2),
            ("A<->B My Circle edge", CircleMember.objects.filter(
                user=a, peer_user=b, state="accepted").exists()),
        ]
        failed = [n for n, ok in checks if not ok]
        out = {"checks": [{"name": n, "ok": bool(ok)} for n, ok in checks],
               "child_e_id": e.id, "failed_critical": failed,
               "journey_request": {"status": r.status_code,
                                   "accept": getattr(acc, "status_code", None)}}
        with open(opts["out"], "w", encoding="utf-8") as fh:
            json.dump(out, fh, indent=1)
        self.stdout.write(json.dumps(out))
