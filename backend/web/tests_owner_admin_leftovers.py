"""owner-admin-leftovers (follow-up to web/tests_owner_admin_all.py):

1. /owner/payments/unverified, /owner/payments/refunds and /owner/impact were
   per-row (queries grew with users / requests / campaigns). They are now
   constant-query. SNAPSHOT: the fast output must equal, field for field, the
   old per-row algorithm (kept below as the reference) on a world that hits
   every branch; and the query count must not grow with the rows.
2. Refund approve (/owner/payments/refunds), the Pay1 "mark refunded"
   (/owner/payments) and account-recovery approve need the server-checked
   "I am sure" tick (+ a reason for refund approve) and are audit-logged.
3. The owner API gates (owner/buy-origins, learncert staff revoke) use the
   owner check, not IsAdminUser.
All data is synthetic (public repo)."""
import secrets
from datetime import timedelta
from decimal import Decimal
from unittest import mock

from django.db import connection, transaction
from django.db.models import Sum
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from core import credits as CR
from core.models import (CreditLedger, CreditLot, DiscoverCard, DiscoverDailyStat,
                         EntitlementGrant, FounderGrant, OwnerAudit, OwnerSession, PaidOrder,
                         PlanPeriod, RefundRequest, Sponsor, SponsorCampaign, SponsorDailyStat,
                         User)
from web.owner import security as S

TEST_PW = "synthetic-test-only"          # not a credential
REVIEWER = "01710099013"


# ----------------------------------------------------------------- the world
def _u(n, **kw):
    u = User.objects.create_user(name="L%d" % n, phone="01710%06d" % (31000 + n), password=TEST_PW)
    if kw:
        User.objects.filter(pk=u.pk).update(**kw)
        u.refresh_from_db()
    return u


def _lot(u, bucket, n, **kw):
    d = dict(user=u, bucket=bucket, granted=n, remaining=n, status="active")
    d.update(kw)
    return CreditLot.objects.create(**d)


def build_users(tag=0):
    """Users hitting every entitlements_audit branch. `tag` shifts phones so
    the world can be built more than once (query-count test)."""
    now = timezone.now()
    o = tag * 40
    out = {}

    def u(n, **kw):
        x = _u(n + o, **kw)
        out[n] = x
        return x

    rogue = u(1, plan="premium", plan_until=now + timedelta(days=30), ai_credits=90)
    _lot(rogue, CR.PLAN, 90, source_type="base")
    CreditLedger.objects.create(user=rogue, delta=90, reason="grant")
    paid = u(2, plan="premium", plan_until=now + timedelta(days=30))
    PlanPeriod.objects.create(user=paid, source="play", ref="R%d" % (2 + o), plan="premium",
                              starts_at=now - timedelta(days=1), ends_at=now + timedelta(days=29))
    _lot(paid, CR.PLAN, 90, source_type="base")
    granted = u(3, plan="premium", plan_until=now + timedelta(days=30))
    EntitlementGrant.objects.create(user=granted, source="owner_grant", plan="premium",
                                    starts_at=now - timedelta(days=1), ends_at=granted.plan_until)
    short = u(4, plan="business", plan_until=now + timedelta(days=60))
    EntitlementGrant.objects.create(user=short, source="owner_grant", plan="business",
                                    starts_at=now - timedelta(days=1), ends_at=now + timedelta(days=10))
    _lot(short, CR.PLAN, 50, source_type="base")
    u(5, is_founder=True)                                  # legacy lifetime founder
    fm = u(6, is_founder=True, founder_since=now - timedelta(days=9), plan="premium",
           plan_until=now + timedelta(days=30))
    FounderGrant.objects.create(user=fm, months=1, granted_at=now)
    fm2 = u(7, is_founder=True, founder_since=now - timedelta(days=9), plan="premium",
            plan_until=now + timedelta(days=30))
    FounderGrant.objects.create(user=fm2, months=1, granted_at=now, revoked_at=now)
    leg = u(8, ai_credits=7)
    _lot(leg, CR.LEGACY, 7)
    CreditLedger.objects.create(user=leg, delta=7, reason="grant")
    mism = u(9, ai_credits=5)
    CreditLedger.objects.create(user=mism, delta=3, reason="grant")
    u(10, ai_credits=4)                                    # balance, no ledger at all
    tr = u(11, trial_until=now + timedelta(days=3))
    _lot(tr, CR.PLAN, 30, source_type="base")
    exp = u(12, plan="premium", plan_until=now - timedelta(days=1))
    _lot(exp, CR.PLAN, 30, source_type="base")
    if tag == 0:
        rv = _u(13, plan="premium", plan_until=now + timedelta(days=300))
        User.objects.filter(pk=rv.pk).update(phone=REVIEWER)
        out[13] = rv
    u(14)                                                  # plain free user
    u(15, plan="weird", plan_until=now + timedelta(days=5))
    tp = u(16)                                             # test-plan user (settings)
    cg = u(17, plan="premium", plan_until=now + timedelta(days=20))
    EntitlementGrant.objects.create(user=cg, source="play_reviewer", plan="premium",
                                    starts_at=now - timedelta(days=1), ends_at=now + timedelta(days=20),
                                    reason="seed")
    _lot(cg, CR.PLAN, 0, source_type="base")               # remaining 0: not counted
    _lot(cg, CR.LEGACY, 3, status="closed")                # closed: not counted
    return out, tp


def reference_entitlements_audit(fix=False, dry_run=True, now=None):
    """The OLD per-user algorithm (before owner-admin-leftovers), verbatim
    except for the final report write. The snapshot the fast path must equal."""
    from core import otp, plans
    from core.payments.reconcile import _grant_backing
    from core.phone import canonical_phone
    now = now or timezone.now()
    rows = []
    reviewer = otp.reviewer_canon()
    for u in User.objects.order_by("pk").iterator():
        items = []
        try:
            eff = plans.effective_plan(u)
        except Exception:
            eff = "free"
        if eff != "free" and plans.plan_active(u):
            back = _grant_backing(u, now)
            if not back:
                src = ""
                if reviewer and canonical_phone(u.phone or "") == reviewer:
                    src = "play_reviewer"
                items.append({"what": "plan", "plan": u.plan,
                              "until": u.plan_until.isoformat() if u.plan_until else None,
                              "known_source": src,
                              "fix": ("record a play_reviewer grant (keep Premium)" if src
                                      else "owner: confirm a grant, or end the plan")})
                if fix and not dry_run and src:
                    EntitlementGrant.objects.create(
                        user=u, source=src, plan=u.plan, starts_at=now, ends_at=u.plan_until,
                        reason="entitlements_audit --fix: backfill seed_play_reviewer")
                    items[-1]["fixed"] = True
        legacy = CreditLot.objects.filter(user=u, status="active", bucket=CR.LEGACY,
                                          remaining__gt=0).aggregate(s=Sum("remaining"))["s"] or 0
        if legacy:
            items.append({"what": "credits", "bucket": "legacy", "credits": int(legacy),
                          "fix": "run credits_rebuild_buckets (splits them into real buckets)"})
        base = CreditLot.objects.filter(user=u, status="active", bucket=CR.PLAN,
                                        source_type="base", remaining__gt=0)
        if base.exists() and eff != "free" and not _grant_backing(u, now):
            n = int(base.aggregate(s=Sum("remaining"))["s"] or 0)
            items.append({"what": "credits", "bucket": "plan", "credits": n,
                          "fix": "plan allowance from an unrecorded plan: record the grant, or expire via ledger"})
        v = CR.verify(u)
        if not v["ledger_ok"]:
            items.append({"what": "ledger", "balance": v["balance"], "ledger_sum": v["ledger_sum"],
                          "fix": "run credits_rebuild_buckets --dry-run and review"})
        if items:
            rows.append({"user": u.pk, "items": items})
    return rows


class _Rollback(Exception):
    pass


class UnverifiedSnapshot(TestCase):
    def setUp(self):
        self.users, self.tp = build_users()
        self.env = mock.patch.dict("os.environ", {"PLAY_REVIEWER_PHONE": REVIEWER})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.tp_settings = self.settings(ASSISTO_TEST_PLAN_USERS="%d:premium" % self.tp.pk)
        self.tp_settings.enable()
        self.addCleanup(self.tp_settings.disable)

    def test_fast_scan_equals_old_per_user_scan(self):
        from core.payments import reconcile as RC
        now = timezone.now()
        ref = reference_entitlements_audit(now=now)
        out = RC.entitlements_audit(now=now)
        self.assertEqual(out["rows"], ref)
        self.assertEqual(out["users"], len(ref))
        got = {r["user"]: [i["what"] + ":" + i.get("bucket", "") for i in r["items"]]
               for r in out["rows"]}
        U = self.users
        self.assertEqual(got, {
            U[1].pk: ["plan:", "credits:plan"],     # no backing at all
            U[4].pk: ["plan:", "credits:plan"],     # grant ends before plan_until
            U[7].pk: ["plan:"],                     # founder grant revoked
            U[8].pk: ["credits:legacy"],
            U[9].pk: ["ledger:"],                   # balance != ledger
            U[10].pk: ["ledger:"],                  # balance, no ledger rows
            U[11].pk: ["credits:plan"],             # trial: Premium, plan not active
            U[13].pk: ["plan:"],                    # Play reviewer (known source)
            self.tp.pk: ["plan:"],                  # test-plan allow-list
        })
        rv = [r for r in out["rows"] if r["user"] == U[13].pk][0]["items"][0]
        self.assertEqual(rv["known_source"], "play_reviewer")
        self.assertTrue(any(c["user"] == U[17].pk for c in out["confirmed"]))

    def test_same_with_probashi_seats_flag_on(self):
        from core.payments import reconcile as RC
        with mock.patch("core.probashi_plan._flag_rows_on", return_value=True):
            now = timezone.now()
            self.assertEqual(RC.entitlements_audit(now=now)["rows"],
                             reference_entitlements_audit(now=now))
            with CaptureQueriesContext(connection) as a:
                RC.entitlements_audit()
            for t in (1, 2):
                build_users(tag=t)
            with CaptureQueriesContext(connection) as b:
                RC.entitlements_audit()
        self.assertLessEqual(len(b), len(a))

    def test_fix_mode_equals_old_fix_mode(self):
        from core.payments import reconcile as RC
        now = timezone.now()
        snap = {}
        for name, fn in (("ref", lambda: reference_entitlements_audit(fix=True, dry_run=False, now=now)),
                         ("new", lambda: RC.entitlements_audit(fix=True, dry_run=False, now=now)["rows"])):
            try:
                with transaction.atomic():
                    snap[name] = fn()
                    snap[name + "_grants"] = sorted(EntitlementGrant.objects.filter(
                        reason__startswith="entitlements_audit").values_list("user_id", "source"))
                    raise _Rollback
            except _Rollback:
                pass
        self.assertEqual(snap["new"], snap["ref"])
        self.assertEqual(snap["new_grants"], snap["ref_grants"])
        self.assertEqual(snap["new_grants"], [(self.users[13].pk, "play_reviewer")])

    def test_query_count_does_not_grow_with_users(self):
        from core.payments import reconcile as RC
        with CaptureQueriesContext(connection) as a:
            RC.entitlements_audit()
        for t in (1, 2, 3):
            build_users(tag=t)
        with CaptureQueriesContext(connection) as b:
            out = RC.entitlements_audit()
        self.assertGreater(out["users"], 12)
        self.assertLessEqual(len(b), len(a), [q["sql"][:120] for q in b.captured_queries])


# ----------------------------------------------------------------- refunds
def build_refunds(tag=0):
    now = timezone.now()
    u = _u(50 + tag)
    rows = []
    for i, (kind, price, planned, start) in enumerate((
            ("sub", "199.00", 90, now - timedelta(days=3)),
            ("pack", "99.00", 0, None),
            ("sub", "999.00", 240, now - timedelta(days=40)))):
        o = PaidOrder.objects.create(
            channel="play" if i != 1 else "gateway", order_id="GPA.L%d.%d" % (tag, i), user=u,
            sku="premium_monthly" if kind == "sub" else "pack_small", kind=kind,
            plan="premium" if kind == "sub" else "", months=1 if kind == "sub" else 0,
            price=Decimal(price), purchased_at=now - timedelta(hours=5 + 30 * i),
            period_start=start, period_end=(start + timedelta(days=30)) if start else None,
            credits_planned=planned, refunded_amount=Decimal("10.00") if i == 2 else 0)
        if i == 0:
            _lot(u, CR.PLAN, 90, order=o, spent=20, remaining=70)
            _lot(u, CR.PLAN, 90, order=o, status="scheduled")
        if i == 1:
            _lot(u, CR.PACK, 40, order=o, spent=40, remaining=0, status="closed")
        rows.append(RefundRequest.objects.create(user=u, order=o, reason="r%d" % i))
    rows.append(RefundRequest.objects.create(user=u, order=None, reason="order gone"))
    return rows


class RefundsSnapshot(TestCase):
    def test_bulk_rows_equal_per_row_review(self):
        from core.payments import refunds as R
        build_refunds()
        now = timezone.now()
        qs = RefundRequest.objects.select_related("order", "user")[:100]
        ref = [R.review_row(r, now) for r in qs]
        new = R.review_rows(list(qs), now)
        strip = lambda rows: [{k: v for k, v in x.items() if k not in ("r", "o")} for x in rows]
        self.assertEqual(strip(new), strip(ref))
        self.assertEqual([(x["r"].pk, x["o"] and x["o"].pk) for x in new],
                         [(x["r"].pk, x["o"] and x["o"].pk) for x in ref])
        self.assertEqual([x["usage"] for x in new if x["o"] is None], [{}])
        first = [x for x in new if x["o"] and x["o"].order_id == "GPA.L0.0"][0]
        self.assertEqual((first["usage"]["credits_granted"], first["usage"]["credits_used"]), (90, 20))


# ----------------------------------------------------------------- impact
def build_campaigns(tag=0):
    now = timezone.now()
    today = timezone.localdate()
    sp = Sponsor.objects.create(name="Brand %d" % tag)
    win = dict(start_at=now - timedelta(days=5), end_at=now + timedelta(days=5))
    a = SponsorCampaign.objects.create(sponsor=sp, name="A", placement="hero", status="approved",
                                       pricing="flat", price_bdt=1000, **win)
    b = SponsorCampaign.objects.create(sponsor=sp, name="B", placement="app_open", status="ended",
                                       pricing="cpm", price_bdt=50, budget_bdt=5, **win)
    card = DiscoverCard.objects.create(key="lo-%d" % tag, type="SPONSORED",
                                       sponsor_revenue=Decimal("300"))
    c = SponsorCampaign.objects.create(sponsor=sp, name="C", placement="discover", status="approved",
                                       pricing="cpm", price_bdt=80, discover_card=card, **win)
    SponsorCampaign.objects.create(sponsor=sp, name="D", placement="hero", status="draft", **win)
    for i in range(3):
        d = today - timedelta(days=i)
        SponsorDailyStat.objects.create(campaign=a, date=d, impressions=10 + i, clicks=1)
        SponsorDailyStat.objects.create(campaign=b, date=d, impressions=200 * (i + 1))
        DiscoverDailyStat.objects.create(card=card, date=d, impressions=7 * (i + 1), clicks=2)
    SponsorDailyStat.objects.create(campaign=c, date=today, impressions=5)


def reference_direct(c_list):
    """The OLD per-campaign stats (stats_for + campaign_dict per campaign)."""
    from core import sponsor_service as SS
    return [(c.id, SS.stats_for(c), SS.campaign_dict(c)) for c in c_list]


class ImpactSnapshot(TestCase):
    def test_bulk_stats_equal_per_campaign_and_pnl_constant(self):
        from core import sponsor_service as SS
        build_campaigns()
        cs = list(SponsorCampaign.objects.exclude(status__in=("draft", "rejected")))
        ref = reference_direct(cs)
        bulk = SS.stats_for_many(cs)
        self.assertEqual([(c.id, bulk[c.id], SS.campaign_dict(c)) for c in cs], ref)
        p1 = SS.placement_pnl(30)
        with CaptureQueriesContext(connection) as a:
            SS.placement_pnl(30)
        for t in (1, 2, 3):
            build_campaigns(t)
        with CaptureQueriesContext(connection) as b:
            p2 = SS.placement_pnl(30)
        self.assertLessEqual(len(b), len(a))
        self.assertGreater(p2["summary"]["hero"]["total"], p1["summary"]["hero"]["total"])


# ----------------------------------------------------------------- confirms
class OwnerClient:
    def client_for(self, user):
        from django.test import Client
        raw = secrets.token_urlsafe(32)
        s = OwnerSession.objects.create(key_hash=S.sha256(raw), user=user, stage="full",
                                        csrf=secrets.token_urlsafe(12), lang="en",
                                        last_seen=timezone.now())
        c = Client()
        c.cookies[S.COOKIE] = raw
        c.ot = s.csrf
        return c


class ApproveNeedsTickAndAudit(OwnerClient, TestCase):
    def setUp(self):
        self.owner = User.objects.create_superuser(name="Owner", phone="01710031099",
                                                   password=TEST_PW)
        self.c = self.client_for(self.owner)

    def post(self, url, data):
        return self.c.post(url, {**data, "_ot": self.c.ot}, secure=True)

    def _refused(self, url, data, audit_action, check_unchanged):
        n = OwnerAudit.objects.filter(action=audit_action, ok=True).count()
        r = self.post(url, data)
        self.assertIn(r.status_code, (302, 400), url)
        self.assertTrue(check_unchanged())
        self.assertEqual(OwnerAudit.objects.filter(action=audit_action, ok=True).count(), n)
        self.assertTrue(OwnerAudit.objects.filter(action=audit_action, ok=False).exists(),
                        "refusal not audit-logged: " + audit_action)

    def test_refund_approve_needs_tick_and_reason(self):
        req = build_refunds()[1]                       # gateway pack, fully spent -> 0 suggested
        pending = lambda: RefundRequest.objects.get(pk=req.pk).status == "pending"
        url = "/owner/payments/refunds"
        for action, extra in (("approve", {}), ("approve_custom", {"amount": "10"})):
            base = {"req": req.pk, "action": action, **extra}
            self._refused(url, {**base, "note": "unused"}, "refund." + action, pending)  # no tick
            self._refused(url, {**base, "confirm": "1"}, "refund." + action, pending)   # no reason
        with mock.patch("core.payments.gateway.get", return_value=None):
            r = self.post(url, {"req": req.pk, "action": "approve_custom", "amount": "10",
                                "note": "unused part", "confirm": "1"})
        self.assertEqual(r.status_code, 302)
        self.assertFalse(pending())
        a = OwnerAudit.objects.filter(action="refund.approve_custom", ok=True).latest("pk")
        self.assertEqual((a.actor_id, a.target), (self.owner.pk, "refund:%d" % req.pk))
        # the page shows the tick on both approve forms of each pending request
        body = self.c.get(url, secure=True).content.decode()
        n_pending = RefundRequest.objects.filter(status="pending").count()
        self.assertEqual(body.count('name="confirm" value="1"'), 2 * n_pending)

    def test_pay1_mark_refunded_needs_tick(self):
        from core.models import PaymentOrder
        u = _u(60)
        o = PaymentOrder.objects.create(user=u, sku="pack_small", kind="pack",
                                        amount_bdt=Decimal("99"), merchant_tx_id="LO-1",
                                        status="paid")
        paid = lambda: PaymentOrder.objects.get(pk=o.pk).status == "paid"
        with mock.patch("core.payments.service.refund_order") as ro:
            self._refused("/owner/payments", {"action": "refund", "order": o.pk, "reason": "dup"},
                          "payments.refund", paid)
            ro.assert_not_called()
            ro.return_value = (o, True)
            r = self.post("/owner/payments", {"action": "refund", "order": o.pk, "reason": "dup",
                                              "confirm": "1"})
            self.assertEqual(r.status_code, 302)
            ro.assert_called_once()
        self.assertTrue(OwnerAudit.objects.filter(action="payments.refund", target="order:%d" % o.pk,
                                                  ok=True).exists())

    def test_recovery_approve_needs_tick(self):
        from core.models import RecoveryRequest
        u = _u(61)
        rr = RecoveryRequest.objects.create(user=u, ref="LO12CD34", secret_hash="0" * 64,
                                            account_phone=u.phone,
                                            contact_phone="+8801699000062",
                                            hold_until=timezone.now() + timedelta(hours=48))
        pend = lambda: RecoveryRequest.objects.get(pk=rr.pk).state == "pending"
        url = "/owner/recovery/%d/act" % rr.pk
        self._refused(url, {"action": "approve"}, "recovery.approve", pend)
        self.assertEqual(self.post(url, {"action": "approve", "confirm": "1"}).status_code, 302)
        self.assertEqual(RecoveryRequest.objects.get(pk=rr.pk).state, "approved")
        self.assertTrue(OwnerAudit.objects.filter(action="recovery.approve", ok=True).exists())


class OwnerApiGates(TestCase):
    """owner/buy-origins and learn/certs/revoke-code: the owner check (active
    superuser) — a bare is_staff flag, a normal user or an anonymous caller
    is refused. Panel staff roles (AdminStaffRole) never had is_staff, so no
    legitimate role loses access."""
    def test_gates(self):
        from rest_framework.test import APIClient
        owner = User.objects.create_superuser(name="Owner", phone="01710031098", password=TEST_PW)
        staff = _u(70, is_staff=True)
        plain = _u(71)
        gone = User.objects.create_superuser(name="Old", phone="01710031097", password=TEST_PW)
        User.objects.filter(pk=gone.pk).update(is_active=False)
        gone.refresh_from_db()
        for who, ok in ((None, False), (plain, False), (staff, False), (gone, False), (owner, True)):
            c = APIClient()
            if who is not None:
                c.force_authenticate(who)
            r1 = c.get("/api/v1/owner/buy-origins")
            r2 = c.post("/api/v1/learn/certs/revoke-code", {"code": "NOPE"}, format="json")
            if ok:
                self.assertEqual(r1.status_code, 200)
                self.assertEqual(r2.status_code, 404)        # unknown code, but allowed in
            else:
                self.assertIn(r1.status_code, (401, 403), who)
                self.assertIn(r2.status_code, (401, 403), who)
