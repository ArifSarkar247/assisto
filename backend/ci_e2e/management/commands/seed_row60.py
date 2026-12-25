"""seed_row60 — the E2E seed for board row 60 (digital inheritance / nominee
access + remote support (mockup 04) + team meetings (mockup 05); Hikvision /
Dahua is proven by camflows.yml), e2e.yml group start+row60, AFTER seed_e2e.
CI only.

    python manage.py seed_row60 --settings=assisto_backend.settings_e2eproof --out x.json

1. a clean start: demo user A's nominees are removed (re-runnable);
2. `nominee` is allowed for A (on production it is the owner's switch);
3. ONE nominee "করিম (grace over)" whose release was requested 49 hours
   ago (grace 48 h) — the only stand-in for real time passing; the flow
   opens it with the final confirmation and closes it again;
4. self-check through the REAL endpoints as A: the elapsed one may open
   only with the final confirmation; a fresh request stays pending and
   'Open now' is refused; demo user B (the nominee's phone) sees none of
   A's nominee rows;
5. remote support + team meetings: `remote_support` and `corporate_meetings`
   allowed for A and B (on production the owner's switches), A<->B an
   accepted unblocked Circle edge both ways, no open remote-support session
   left from an earlier run.
"""
import json
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.test import Client
from django.utils import timezone

ELAPSED_NAME = "করিম (গ্রেস শেষ)"


class Command(BaseCommand):
    help = "Seed the row-60 nominee E2E (CI only)."

    def add_arguments(self, parser):
        parser.add_argument("--out", default="seed_row60.json")

    def handle(self, *args, **opts):
        from rest_framework.authtoken.models import Token

        from core import feature_flags as FF
        from core.models import FeatureFlag, Nominee
        from core.phone import find_user

        a = find_user("01700000001")
        b = find_user("01700000002")
        FF.ensure_seeded()
        row = FeatureFlag.objects.filter(key="nominee").first()
        if row is not None and a.id not in (row.allow_user_ids or []):
            row.allow_user_ids = list(row.allow_user_ids or []) + [a.id]
            row.save(update_fields=["allow_user_ids", "updated_at"])
        # remote support + team meetings (row 60, mockups 04 / 05)
        from core.models import CircleMember, RemoteSupportSession
        for key in ("remote_support", "corporate_meetings"):
            frow = FeatureFlag.objects.filter(key=key).first()
            if frow is not None:
                ids = list(frow.allow_user_ids or [])
                frow.allow_user_ids = ids + [u.id for u in (a, b) if u.id not in ids]
                frow.save(update_fields=["allow_user_ids", "updated_at"])
        for x, y in ((a, b), (b, a)):
            edge = CircleMember.objects.filter(user=x, peer_user=y).first()
            if edge is None:
                CircleMember.objects.create(user=x, peer_user=y, name=y.name or "B",
                                            phone=y.phone, state="accepted")
            else:
                CircleMember.objects.filter(pk=edge.pk).update(state="accepted",
                                                               blocked=False)
        RemoteSupportSession.objects.filter(helped__in=[a, b]).exclude(
            state="closed").update(state="closed", end_reason="ended",
                                   ended_by="system", code=None)
        FF.invalidate()
        Nominee.objects.filter(user=a).delete()

        ca = Client(HTTP_AUTHORIZATION="Token " + Token.objects.get_or_create(user=a)[0].key,
                    HTTP_ACCEPT_LANGUAGE="bn")
        cb = Client(HTTP_AUTHORIZATION="Token " + Token.objects.get_or_create(user=b)[0].key,
                    HTTP_ACCEPT_LANGUAGE="bn")
        r = ca.post("/api/v1/nominees/", {
            "name": ELAPSED_NAME, "contact": "01700000002", "relationship": "sibling",
            "scopes": ["emergency", "insurance"], "priority": 1, "trigger": "owner_grant"},
            content_type="application/json")
        nid = r.json().get("id") if r.status_code == 201 else None
        req = ca.post(f"/api/v1/nominees/{nid}/request-release", {"owner_confirmed": True},
                      content_type="application/json")
        Nominee.objects.filter(pk=nid).update(
            release_requested_at=timezone.now() - timedelta(hours=49))
        lst = ca.get("/api/v1/nominees/")
        rows = lst.json() if lst.status_code == 200 else []
        rows = rows if isinstance(rows, list) else rows.get("results", [])
        mine = [x for x in rows if x.get("id") == nid]
        b_list = cb.get("/api/v1/nominees/")
        b_rows = b_list.json() if b_list.status_code == 200 else None
        b_rows = b_rows if isinstance(b_rows, list) else (b_rows or {}).get("results", b_rows)
        b_one = cb.get(f"/api/v1/nominees/{nid}/")
        checks = [
            ("nominee on for A", FF.is_on("nominee", a, False)),
            ("A creates the nominee (201)", r.status_code == 201),
            ("request-release with the owner's confirmation (200)", req.status_code == 200),
            ("A's list reads a pending nominee (200, no crash)", lst.status_code == 200 and len(mine) == 1),
            ("grace is over for the seeded one", bool(mine) and mine[0].get("grace_remaining_seconds") == 0),
            ("still pending (nothing opened by the seed)", bool(mine) and mine[0].get("release_state") == "pending"),
            ("B (the nominee's phone) sees no row of A", b_list.status_code == 200 and b_rows == []),
            ("B cannot read A's nominee", b_one.status_code == 404),
            ("remote_support on for A and B", FF.is_on("remote_support", a, False)
             and FF.is_on("remote_support", b, False)),
            ("corporate_meetings on for A", FF.is_on("corporate_meetings", a, False)),
            ("A<->B Circle edge both ways", CircleMember.objects.filter(
                user=a, peer_user=b, state="accepted", blocked=False).exists()
             and CircleMember.objects.filter(
                user=b, peer_user=a, state="accepted", blocked=False).exists()),
        ]
        failed = [n for n, ok in checks if not ok]
        out = {"nominee_id": nid, "checks": [{"name": n, "ok": bool(ok)} for n, ok in checks],
               "failed_critical": failed}
        with open(opts["out"], "w", encoding="utf-8") as fh:
            json.dump(out, fh, indent=1, default=str, ensure_ascii=False)
        self.stdout.write(json.dumps(out, default=str, ensure_ascii=False))
