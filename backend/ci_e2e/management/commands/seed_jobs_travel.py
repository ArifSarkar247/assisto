"""seed_jobs_travel — the E2E seed for board rows 27 (Job Hunter: approved
sources, apply by email) and 34 (Unseen World travel discovery), e2e.yml
group start+jobtravel, AFTER seed_e2e. CI database only.

    python manage.py seed_jobs_travel --settings=assisto_backend.settings_e2eproof --out x.json

1. a clean start: demo user A's tracked jobs (+ their jobs/meta rows), saved
   searches, company sources and job-deadline reminders are removed
   (re-runnable; nothing else is touched);
2. `career_plus` (the legal job sources) is allowed for A — on production it
   is the owner's switch;
3. self-check: jobs + career_plus + unseen_bangladesh are ON for A, Careerjet
   is NOT connected (the honest "not connected" line), the fake Greenhouse
   board answers through the real source code (3 jobs), the travel
   companion endpoint answers with its attribution.
"""
import json

from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Seed the Job Hunter + Unseen World E2E (CI only)."

    def add_arguments(self, parser):
        parser.add_argument("--out", default="seed_jobs_travel.json")

    def handle(self, *args, **opts):
        from core import career_service as S
        from core import feature_flags as FF
        from core import unseen
        from core import world_service as WS
        from core.models import FeatureFlag, JobApplication, PaCollectionItem, Reminder
        from core.phone import find_user

        a = find_user("01700000001")
        FF.ensure_seeded()
        row = FeatureFlag.objects.filter(key="career_plus").first()
        if row is not None and a.id not in (row.allow_user_ids or []):
            row.allow_user_ids = list(row.allow_user_ids or []) + [a.id]
            row.save(update_fields=["allow_user_ids", "updated_at"])
        FF.invalidate()
        JobApplication.objects.filter(user=a).delete()
        PaCollectionItem.objects.filter(
            user=a, collection__in=["jobs/meta", "career/searches", "career/sources",
                                    # mock07: job alerts state + prefs; A starts with NO
                                    # CV (jh3 = the no-CV mailto path; jh6 adds one)
                                    "career/alert_state", "career/alert_prefs", "cv"]).delete()
        Reminder.objects.filter(user=a, link__type="career_deadline").delete()
        try:
            gh = len(S.fetch_source({"kind": "greenhouse", "value": "acme-ci", "label": "Acme"}))
        except Exception as e:  # noqa: BLE001
            gh = "error: %s" % e
        # careermkt: ReliefWeb (NGO / UN jobs) connected with the CI appname;
        # the fake API (ci_e2e.fakes) answers for it — CI database only
        from ci_e2e import fakes
        from core import integrations as I
        from core.models import Integration
        I.save("jobs_reliefweb", {"appname": fakes.RELIEFWEB_APPNAME})
        Integration.objects.filter(slug="jobs_reliefweb").update(status="working")
        if not getattr(WS._fetch, "__name__", "") == "fake_fetch":
            WS._fetch = fakes._wrap_ws_fetch(WS._fetch)
        try:
            rw = len(S.reliefweb_jobs("officer") or [])
        except Exception as e:  # noqa: BLE001
            rw = "error: %s" % e
        try:
            fakes.grow_set(1)
            grow = len(S.fetch_source({"kind": "greenhouse", "value": "grow-ci", "label": "Grow"}))
        except Exception as e:  # noqa: BLE001
            grow = "error: %s" % e
        comp = unseen.companion("bn")
        checks = [
            ("jobs on for A", FF.is_on("jobs", a, False)),
            ("career_plus on for A", FF.is_on("career_plus", a, False)),
            ("unseen_bangladesh on for A", FF.is_on("unseen_bangladesh", a, False)),
            ("Careerjet not connected (honest line)", not WS.careerjet_ready()),
            ("fake Greenhouse board acme-ci: 3 jobs", gh == 3),
            ("ReliefWeb connected (CI appname)", S.reliefweb_ready()),
            ("fake ReliefWeb: 2 officer jobs", rw == 2),
            ("fake Greenhouse board grow-ci: 1 job (mock07 alerts)", grow == 1),
            ("travel companion attribution", "তথ্যসূত্র" in (comp.get("attribution") or "")),
        ]
        failed = [n for n, ok in checks if not ok]
        out = {"checks": [{"name": n, "ok": bool(ok)} for n, ok in checks],
               "failed_critical": failed, "greenhouse": gh, "reliefweb": rw,
               "grow": grow}
        with open(opts["out"], "w", encoding="utf-8") as fh:
            json.dump(out, fh, indent=1, default=str, ensure_ascii=False)
        self.stdout.write(json.dumps(out, default=str, ensure_ascii=False))
