"""seed_priv_rows — the E2E seed for the privacy / reliability proof of board
rows 16 (Agent Core), 21 (Care Call), 26 (booking bot) and 30 (language
companion), e2e.yml group start+privrows, AFTER seed_e2e. CI database only
(the throw-away users A, B and D of seed_reality; sample data only).

    python manage.py seed_priv_rows --settings=assisto_backend.settings_e2eproof --out x.json

  * `agent_core` + `booking_bot` (default OFF) allow-listed for A, B and D —
    the cross-account checks need a SECOND account that can reach the
    endpoint (B, D get 404 on A's rows, never a 403 feature_off); `care_call`
    is default ON; `language_packs` is allow-listed for A by seed_reality;
  * A = a small shop on a CI-only Business plan row in THIS throw-away DB
    (nothing paid): booking page "priv-salon" open all week, one service,
    auto-confirm; + free test credits for the agent and the role-play;
  * a clean start: A's agent runs, A's bookings, B -> A Care Calls removed;
    D is in nobody's My Circle (the stranger), A <-> B accepted both ways.
Self-check of all of the above -> --out; the workflow fails before the
emulator when red.
"""
import json
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

ALL_WEEK = {str(d): [["00:00", "23:30"]] for d in range(7)}


class Command(BaseCommand):
    help = "Seed the rows 16 / 21 / 26 / 30 privacy + reliability E2E (CI only)."

    def add_arguments(self, parser):
        parser.add_argument("--out", default="seed_priv_rows.json")

    def handle(self, *args, **opts):
        from core import booking_service as BS
        from core import credits as CR
        from core import feature_flags as FF
        from core.agentcore import runner as RN
        from core.models import (AgentRun, Booking, BookingPage, BookingService, BusinessProfile,
                                 CareCall, CircleMember, FeatureFlag, LpItem)
        from core.phone import find_user

        a = find_user("01700000001")
        b = find_user("01700000002")
        d = find_user("01700000004")
        FF.ensure_seeded()
        for key in ("agent_core", "booking_bot", "language_packs"):
            row = FeatureFlag.objects.filter(key=key).first()
            if row is None:
                continue
            ids = list(row.allow_user_ids or [])
            for u in (a, b, d):
                if u.id not in ids:
                    ids.append(u.id)
            row.allow_user_ids = ids
            row.save(update_fields=["allow_user_ids", "updated_at"])
        FF.invalidate()

        now = timezone.now()
        a.plan, a.plan_until = "business", now + timedelta(days=30)
        a.save(update_fields=["plan", "plan_until"])
        if (a.ai_credits or 0) < 150:
            CR.grant(a, CR.FREE, 200, note="priv-rows seed (CI DB only)")
        a.refresh_from_db()
        AgentRun.objects.filter(user__in=[a, b, d]).delete()        # re-runnable
        CareCall.objects.filter(setter=b, receiver=a).delete()
        # D is the stranger: in nobody's circle
        CircleMember.objects.filter(user=d).delete()
        CircleMember.objects.filter(peer_user=d).delete()
        CircleMember.objects.filter(user=a, peer_user=b).update(blocked=False)
        CircleMember.objects.filter(user=b, peer_user=a).update(blocked=False)

        biz = BusinessProfile.objects.filter(user=a).first() or BusinessProfile.objects.create(
            user=a, shop_name="CI Test Shop")
        Booking.objects.filter(business=biz).delete()
        page = BS.page_for(biz)
        BookingPage.objects.filter(slug="priv-salon").exclude(pk=page.pk).delete()
        page.slug, page.enabled, page.weekly_hours = "priv-salon", True, ALL_WEEK
        page.capacity, page.auto_confirm, page.min_notice_min = 1, True, 60
        page.cancel_hours, page.max_pending_per_phone, page.sms_reminders = 2, 3, False
        page.save()
        svc, _ = BookingService.objects.get_or_create(
            business=biz, name="Haircut (CI)",
            defaults={"duration_min": 30, "buffer_min": 0, "price_bdt": 300})
        svc.active = True
        svc.save()
        page.refresh_from_db()

        lives = LpItem.objects.filter(kind="scenario").count()
        checks = {
            "agent_core on for A, B, D": all(FF.is_on("agent_core", u, False) for u in (a, b, d)),
            "booking_bot on for A, B, D": all(BS.flag_on(u) for u in (a, b, d)),
            "care_call on for A, B, D": all(FF.is_on("care_call", u, False) for u in (a, b, d)),
            "language_packs on for A": FF.is_on("language_packs", a, False),
            "A has >= 5 agent runs a day": RN.limits_for(a)["runs_per_day"] >= 5,
            "A has AI credits": (a.ai_credits or 0) >= 10,
            "A's booking page takes bookings": (page.enabled and not BS.ready_problems(page)
                                                and BS.business_plan_ok(a)),
            "A<->B My Circle edge": CircleMember.objects.filter(
                user=a, peer_user=b, state="accepted", blocked=False).exists(),
            "D in nobody's circle": not CircleMember.objects.filter(peer_user=d).exists(),
            "life English scenarios imported": lives > 0,
        }
        failed = [k for k, v in checks.items() if not v]
        out = {"failed_critical": failed, "checks": checks, "business_a": biz.pk,
               "service": svc.pk, "slug": page.slug, "credits_a": a.ai_credits}
        with open(opts["out"], "w", encoding="utf-8") as fh:
            json.dump(out, fh, ensure_ascii=False, indent=1, default=str)
        self.stdout.write(json.dumps(out, ensure_ascii=False, default=str))
