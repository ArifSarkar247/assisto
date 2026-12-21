"""payfast — characterization of GET /payments/config and GET /payments/state.

Payment / entitlement code: a speed change must not change ONE byte of what
these endpoints return, nor what they write. For a matrix of seeded users
(no real user data) on a frozen clock this test snapshots:

  * the raw response bytes of /payments/config (apk+bn, play+en) and
    /payments/state, on the first GET (may settle / expire / grant) and on a
    second GET (steady state);
  * the DB side effects of those GETs (plan, balance, every credit lot and
    ledger row, the PaymentAccount bookkeeping, PaymentEvent kinds);
  * the SQL count of the steady-state GETs (assertNumQueries).

Goldens: core/test_goldens/payfast/snapshots.json, written by running this
module with PAYFAST_WRITE_GOLDEN=1 (only ever on the UNCHANGED code).
"""
import json
import os
import zlib
from datetime import datetime, timedelta, timezone as dt_tz
from decimal import Decimal
from pathlib import Path
from unittest import mock

from django.db import connection, connections
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from core import billing, credits as CR
from core.models import (AdWallet, CreditAccount, CreditLedger, CreditLot, DailyLedger,
                         PaymentAccount, PaymentEvent, PaymentOrder, PlanPeriod, PlayPurchase,
                         User)
from core.payments import entitlement as E, play
from core.tests_pay1 import _client, enable_eps

GOLDEN = Path(__file__).resolve().parent / "test_goldens" / "payfast" / "snapshots.json"
WRITE = os.environ.get("PAYFAST_WRITE_GOLDEN") == "1"
T0 = datetime(2026, 12, 21, 6, 0, 0, tzinfo=dt_tz.utc)

# steady-state (second GET) SQL counts per endpoint, per scenario
# before payfast (the unchanged code, commit 82c5d51b8)
QUERIES_BEFORE = {
    "adwallet_direct_write": {"config_apk_bn": 42, "config_play_en": 43, "state": 37},
    "business_play": {"config_apk_bn": 43, "config_play_en": 44, "state": 38},
    "debt_blocked": {"config_apk_bn": 42, "config_play_en": 43, "state": 37},
    "expired_premium": {"config_apk_bn": 42, "config_play_en": 43, "state": 37},
    "free_new": {"config_apk_bn": 42, "config_play_en": 43, "state": 37},
    "free_rewarded": {"config_apk_bn": 42, "config_play_en": 43, "state": 37},
    "lifetime_founder": {"config_apk_bn": 45, "config_play_en": 46, "state": 40},
    "owner_grant_base_due": {"config_apk_bn": 45, "config_play_en": 46, "state": 40},
    "packs_expiring": {"config_apk_bn": 43, "config_play_en": 44, "state": 38},
    "play_grace": {"config_apk_bn": 43, "config_play_en": 44, "state": 38},
    "premium_gateway_staged": {"config_apk_bn": 42, "config_play_en": 43, "state": 37},
    "premium_gateway_unlock_due": {"config_apk_bn": 42, "config_play_en": 43, "state": 37},
    "pricing_v2_profit_guard": {"config_apk_bn": 42, "config_play_en": 43, "state": 37},
    "queued_downgrade_yearly": {"config_apk_bn": 42, "config_play_en": 43, "state": 37},
    "revoked_converted": {"config_apk_bn": 42, "config_play_en": 43, "state": 37},
    "trial": {"config_apk_bn": 42, "config_play_en": 43, "state": 37},
}
# after payfast
QUERIES = {
    "adwallet_direct_write": {"config_apk_bn": 13, "config_play_en": 14, "state": 11},
    "business_play": {"config_apk_bn": 15, "config_play_en": 16, "state": 13},
    "debt_blocked": {"config_apk_bn": 13, "config_play_en": 14, "state": 11},
    "expired_premium": {"config_apk_bn": 13, "config_play_en": 14, "state": 11},
    "free_new": {"config_apk_bn": 13, "config_play_en": 14, "state": 11},
    "free_rewarded": {"config_apk_bn": 13, "config_play_en": 14, "state": 11},
    "lifetime_founder": {"config_apk_bn": 16, "config_play_en": 17, "state": 14},
    "owner_grant_base_due": {"config_apk_bn": 16, "config_play_en": 17, "state": 14},
    "packs_expiring": {"config_apk_bn": 13, "config_play_en": 14, "state": 11},
    "play_grace": {"config_apk_bn": 15, "config_play_en": 16, "state": 13},
    "premium_gateway_staged": {"config_apk_bn": 14, "config_play_en": 15, "state": 12},
    "premium_gateway_unlock_due": {"config_apk_bn": 14, "config_play_en": 15, "state": 12},
    "pricing_v2_profit_guard": {"config_apk_bn": 14, "config_play_en": 15, "state": 12},
    "queued_downgrade_yearly": {"config_apk_bn": 14, "config_play_en": 15, "state": 12},
    "revoked_converted": {"config_apk_bn": 14, "config_play_en": 15, "state": 12},
    "trial": {"config_apk_bn": 13, "config_play_en": 14, "state": 11},
}
# a GET that has nothing to change writes nothing (payfast step 2)
STEADY_NO_WRITES = True

_RESULTS = {}


class _Clock:
    def __init__(self, t):
        self.t = t

    def __call__(self):
        return self.t


class PayFastSnapshotTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        if WRITE and _RESULTS:
            GOLDEN.parent.mkdir(parents=True, exist_ok=True)
            old = json.loads(GOLDEN.read_text()) if GOLDEN.exists() else {}
            old.update(_RESULTS)
            GOLDEN.write_text(json.dumps(old, indent=1, sort_keys=True, ensure_ascii=False) + "\n")

    def setUp(self):
        self.clock = _Clock(T0 - timedelta(days=40))
        p = mock.patch("django.utils.timezone.now", side_effect=lambda: self.clock())
        p.start()
        self.addCleanup(p.stop)
        q = mock.patch("core.push.push_to_user", return_value=1)
        q.start()
        self.addCleanup(q.stop)
        enable_eps()
        billing.get_config()
        self.n = 0

    # ------------------------------------------------------------ helpers
    def at(self, t):
        self.clock.t = t

    def user(self, **kw):
        self.n += 1
        return User.objects.create_user(name="Seed %d" % self.n,
                                        phone="0171900%04d" % self.n, password="x", **kw)

    def period(self, u, source, ref, plan, starts, ends, sku="", **kw):
        order = None
        if sku:
            order = PaymentOrder.objects.create(
                user=u, sku=sku, kind="sub", plan=plan, months=12 if "yearly" in sku else 1,
                amount_bdt=Decimal("199.00"), merchant_tx_id=("17%010d" % (zlib.crc32(ref.encode()) % 10**10)),
                status="paid")
        return PlanPeriod.objects.create(user=u, source=source, ref=ref, plan=plan,
                                         starts_at=starts, ends_at=ends, order=order, **kw)

    def lot(self, u, bucket, n, **kw):
        kw.setdefault("starts_at", self.clock())
        return CR.grant(u, bucket, n, **kw)

    def side_effects(self, u):
        u = User.objects.get(pk=u.pk)
        acct = PaymentAccount.objects.filter(user=u).first()
        return {
            "user": [u.plan, u.plan_until.isoformat() if u.plan_until else None,
                     int(u.ai_credits or 0)],
            "acct": None if acct is None else [acct.base_plan, acct.base_until and acct.base_until.isoformat(),
                                               acct.written_plan,
                                               acct.written_until and acct.written_until.isoformat(),
                                               acct.has_written],
            "lots": [[l.bucket, l.granted, l.remaining, l.locked, l.spent, l.status, l.close_reason,
                      l.source_type, l.starts_at.isoformat(),
                      l.expires_at.isoformat() if l.expires_at else None,
                      l.unlocks_at.isoformat() if l.unlocks_at else None]
                     for l in CreditLot.objects.filter(user=u).order_by("id")],
            "ledger": [[r.delta, r.reason, r.bucket, r.note, r.balance_after]
                       for r in CreditLedger.objects.filter(user=u).order_by("id")],
            "events": list(PaymentEvent.objects.filter(user=u).order_by("id")
                           .values_list("kind", flat=True)),
        }

    def snap(self, name, u):
        """GET both endpoints twice at T0; compare (or record) everything."""
        self.at(T0)
        api = _client(u)
        aid = play.account_id(u)
        urls = (("config_apk_bn", "/api/v1/payments/config?flavour=apk&lang=bn"),
                ("config_play_en", "/api/v1/payments/config?flavour=play&lang=en"),
                ("state", "/api/v1/payments/state"))
        out = {"first": {}, "second": {}, "queries": {}}
        before = self.side_effects(u)
        for key, url in urls:
            r = api.get(url, HTTP_ACCEPT_LANGUAGE="en" if "en" in key else "bn")
            self.assertEqual(r.status_code, 200, r.content[:300])
            out["first"][key] = r.content.decode().replace(aid, "<aid>")
        out["after_first"] = self.side_effects(u)
        for key, url in urls:
            with CaptureQueriesContext(connection) as q:
                r = api.get(url, HTTP_ACCEPT_LANGUAGE="en" if "en" in key else "bn")
            self.assertEqual(r.status_code, 200)
            out["second"][key] = r.content.decode().replace(aid, "<aid>")
            out["queries"][key] = len(q.captured_queries)
            writes = [x["sql"] for x in q.captured_queries
                      if x["sql"].split(" ", 1)[0] in ("INSERT", "UPDATE", "DELETE")]
            out.setdefault("steady_writes", {})[key] = len(writes)
        out["after_second"] = self.side_effects(u)
        out["before"] = before
        queries = out.pop("queries")
        print("\nPAYFAST-QUERIES %s %s" % (name, json.dumps(queries)))
        if WRITE:
            _RESULTS[name] = out
            return
        gold = json.loads(GOLDEN.read_text())[name]
        for part in ("before", "after_first", "after_second"):
            self.assertEqual(out[part], gold[part], "%s %s" % (name, part))
        for part in ("first", "second"):
            for key in out[part]:
                self.assertEqual(out[part][key], gold[part][key], "%s %s %s" % (name, part, key))
        # a GET that has nothing to change writes nothing (steady state)
        if STEADY_NO_WRITES:
            self.assertEqual(out["steady_writes"], {k: 0 for k in out["steady_writes"]}, name)
        exp = QUERIES.get(name)
        if exp:
            self.assertEqual(queries, exp, name)

    # ------------------------------------------------------------ scenarios
    def test_free_new(self):
        self.snap("free_new", self.user())

    def test_free_with_rewarded_and_free_bucket(self):
        u = self.user()
        self.lot(u, CR.FREE, 20, note="founding:1")
        self.lot(u, CR.REWARDED, 3, reason="rewarded")
        CR.spend(u, 4, note="ai")
        self.snap("free_rewarded", u)

    def test_trial(self):
        u = self.user()
        User.objects.filter(pk=u.pk).update(trial_until=T0 + timedelta(days=3))
        u.refresh_from_db()
        self.lot(u, CR.PLAN, 10, source_type="trial", expires_at=T0 + timedelta(days=3))
        self.snap("trial", u)

    def test_premium_gateway_staged(self):
        u = self.user()
        self.at(T0 - timedelta(days=5))
        self.period(u, "gateway", "gw:prem1", "premium", T0 - timedelta(days=5),
                    T0 + timedelta(days=25), sku="premium_monthly")
        E.recompute(u)
        self.lot(u, CR.PLAN, 90, staged=True, source_type="gateway", source_id="gw:prem1",
                 expires_at=T0 + timedelta(days=25))
        # second allowance lot still locked (unlock in the future)
        self.at(T0 - timedelta(hours=2))
        self.lot(u, CR.PLAN, 30, staged=True, source_type="gateway", source_id="gw:prem1b",
                 expires_at=T0 + timedelta(days=25))
        self.snap("premium_gateway_staged", u)

    def test_premium_gateway_unlock_due(self):
        u = self.user()
        self.at(T0 - timedelta(days=3))
        self.period(u, "gateway", "gw:prem2", "premium", T0 - timedelta(days=3),
                    T0 + timedelta(days=27), sku="premium_monthly")
        E.recompute(u)
        self.lot(u, CR.PLAN, 90, staged=True, source_type="gateway", source_id="gw:prem2",
                 expires_at=T0 + timedelta(days=27))
        self.snap("premium_gateway_unlock_due", u)

    def test_business_play(self):
        u = self.user()
        self.at(T0 - timedelta(days=10))
        E.upsert_play_period(u, ref="play:biz1", plan="business", starts=T0 - timedelta(days=10),
                             ends=T0 + timedelta(days=20), entitled=True, auto_renew=True,
                             state="SUBSCRIPTION_STATE_ACTIVE")
        PlayPurchase.objects.create(user=u, token_hash="h" * 64, purchase_token="tok-biz1",
                                    kind="sub", product_id="assisto_business",
                                    base_plan_id="monthly", sku="business_monthly",
                                    order_id="GPA.1", state="SUBSCRIPTION_STATE_ACTIVE",
                                    expires_at=T0 + timedelta(days=20), auto_renewing=True,
                                    price_bdt=Decimal("499.00"))
        self.lot(u, CR.PLAN, 240, source_type="play", source_id="play:biz1",
                 expires_at=T0 + timedelta(days=20))
        self.lot(u, CR.PACK, 50, reason="topup", source_type="play", source_id="GPA.p50")
        self.snap("business_play", u)

    def test_play_grace_and_on_hold(self):
        u = self.user()
        self.at(T0 - timedelta(days=31))
        E.upsert_play_period(u, ref="play:p2", plan="premium", starts=T0 - timedelta(days=31),
                             ends=T0 + timedelta(days=2), entitled=True, auto_renew=True,
                             state="SUBSCRIPTION_STATE_IN_GRACE_PERIOD")
        PlayPurchase.objects.create(user=u, token_hash="g" * 64, purchase_token="tok-p2",
                                    kind="sub", product_id="assisto_premium",
                                    base_plan_id="monthly", sku="premium_monthly",
                                    state="SUBSCRIPTION_STATE_IN_GRACE_PERIOD",
                                    expires_at=T0 + timedelta(days=2), auto_renewing=True,
                                    price_bdt=Decimal("199.00"))
        self.snap("play_grace", u)

    def test_expired_premium_with_leftover_allowance(self):
        u = self.user()
        self.at(T0 - timedelta(days=31))
        self.period(u, "gateway", "gw:old", "premium", T0 - timedelta(days=31),
                    T0 - timedelta(days=1), sku="premium_monthly")
        E.recompute(u)
        self.lot(u, CR.PLAN, 90, source_type="gateway", source_id="gw:old",
                 expires_at=T0 + timedelta(days=5))
        self.lot(u, CR.PACK, 20, reason="topup")
        CR.spend(u, 30, note="ai")
        self.snap("expired_premium", u)

    def test_owner_grant_base_month_due(self):
        u = self.user()
        self.at(T0 - timedelta(days=35))
        E.owner_grant(u, plan="premium", until=T0 + timedelta(days=20), reason="seed")
        self.snap("owner_grant_base_due", u)

    def test_lifetime_founder(self):
        u = self.user(is_founder=True, plan="founder")
        self.snap("lifetime_founder", u)

    def test_queued_downgrade_and_yearly(self):
        u = self.user()
        self.at(T0 - timedelta(days=2))
        self.period(u, "gateway", "gw:biz", "business", T0 - timedelta(days=2),
                    T0 + timedelta(days=28), sku="business_monthly")
        self.period(u, "gateway", "gw:premq", "premium", T0 + timedelta(days=28),
                    T0 + timedelta(days=393), sku="premium_yearly")
        E.recompute(u)
        self.lot(u, CR.PLAN, 240, source_type="gateway", source_id="gw:biz",
                 expires_at=T0 + timedelta(days=28))
        # annual months: one due now (activates on GET), one in the future
        self.lot(u, CR.PLAN, 75, scheduled=True, starts_at=T0 - timedelta(hours=1),
                 expires_at=T0 + timedelta(days=29), source_type="gateway",
                 source_id="gw:premq", key="gw:premq:m1")
        self.lot(u, CR.PLAN, 75, scheduled=True, starts_at=T0 + timedelta(days=29),
                 expires_at=T0 + timedelta(days=59), source_type="gateway",
                 source_id="gw:premq", key="gw:premq:m2")
        self.snap("queued_downgrade_yearly", u)

    def test_packs_expiring_partial(self):
        u = self.user()
        self.at(T0 - timedelta(days=360))
        self.lot(u, CR.PACK, 50, reason="topup", expires_at=T0 + timedelta(days=3))
        self.at(T0 - timedelta(days=100))
        self.lot(u, CR.PACK, 100, reason="topup", expires_at=T0 + timedelta(days=200))
        self.lot(u, CR.PACK, 20, reason="topup", expires_at=T0 - timedelta(days=1))
        self.lot(u, CR.REWARDED, 2, reason="rewarded")
        self.at(T0 - timedelta(days=50))
        CR.spend(u, 30, note="ai")
        self.snap("packs_expiring", u)

    def test_debt_and_purchase_blocked(self):
        u = self.user()
        self.lot(u, CR.PACK, 10, reason="topup")
        CR.spend(u, 8, note="ai")
        CR.revoke_amount(u, 10, why="refund", debt=True, key="debt:seed")
        CreditAccount.objects.create(user=u, refund_count=2, flagged=True,
                                     purchase_blocked=True, blocked_at=T0 - timedelta(days=1))
        self.snap("debt_blocked", u)

    def test_adwallet_and_direct_write(self):
        u = self.user()
        AdWallet.objects.create(user=u, balance_paisa=250)
        User.objects.filter(pk=u.pk).update(ai_credits=7)
        u.refresh_from_db()
        self.snap("adwallet_direct_write", u)

    def test_revoked_and_converted_periods(self):
        u = self.user()
        self.at(T0 - timedelta(days=8))
        self.period(u, "gateway", "gw:conv", "premium", T0 - timedelta(days=8),
                    T0 - timedelta(days=4), sku="premium_monthly", status="converted")
        self.period(u, "play", "play:rev", "business", T0 - timedelta(days=8),
                    T0 + timedelta(days=20), status="revoked")
        self.period(u, "gateway", "gw:biz2", "business", T0 - timedelta(days=4),
                    T0 + timedelta(days=40), sku="business_monthly")
        E.recompute(u)
        self.snap("revoked_converted", u)

    def test_pricing_variant_and_profit_guard(self):
        from core.views_build61 import pricing_apply
        c = billing.cfg()
        ok, _ = pricing_apply(1, {"config": {
            "payments": {**c["payments"], "gateway_on_play": False,
                         "channel_prices": {"gateway": {"premium_monthly": 189}}},
            "pricing_v2": {**c["pricing_v2"], "on": True}}})
        self.assertTrue(ok)
        DailyLedger.objects.create(date=(T0 - timedelta(days=1)).date(),
                                   revenue_by_source={"subs": 100.0},
                                   variable_cost_by_type={"ai": 900.0})
        u = self.user()
        self.lot(u, CR.PACK, 40, reason="topup")
        self.at(T0 - timedelta(days=1))
        self.period(u, "gateway", "gw:pv", "premium", T0 - timedelta(days=1),
                    T0 + timedelta(days=29), sku="premium_monthly")
        E.recompute(u)
        self.lot(u, CR.PLAN, 90, staged=True, source_type="gateway", source_id="gw:pv",
                 expires_at=T0 + timedelta(days=29))
        self.snap("pricing_v2_profit_guard", u)


class PayFastWriteOnlyOnChangeTests(TestCase):
    """step 2: why there was an UPDATE on every GET — recompute() re-saved
    the PaymentAccount even when nothing changed. Now it writes only a change."""

    def test_recompute_noop_writes_nothing(self):
        u = User.objects.create_user(name="Q", phone="01719009999", password="x")
        E.recompute(u)                                  # first: creates the account
        with CaptureQueriesContext(connection) as q:
            E.recompute(u)
        self.assertFalse([x for x in q.captured_queries
                          if x["sql"].startswith(("UPDATE", "INSERT", "DELETE"))])

    def test_recompute_still_moves_a_non_payment_change_into_the_base(self):
        u = User.objects.create_user(name="R", phone="01719009998", password="x")
        E.recompute(u)
        User.objects.filter(pk=u.pk).update(plan="premium", plan_until=T0 + timedelta(days=400))
        u.refresh_from_db()
        self.assertIsNone(E.quiet_state(u, T0))        # a write is due -> locked path
        E.recompute(u, T0)
        a = PaymentAccount.objects.get(user=u)
        self.assertEqual((a.base_plan, a.written_plan), ("premium", "premium"))
        self.assertIsNotNone(E.quiet_state(u, T0))

    def test_sql_min_null_placement(self):
        a, b = T0, T0 + timedelta(hours=1)
        self.assertIsNone(CR._sql_min([]))
        self.assertEqual(CR._sql_min([b, a]), a)
        with mock.patch.object(connections["default"], "vendor", "postgresql"):
            self.assertEqual(CR._sql_min([None, b, a]), a)      # NULLS LAST
        with mock.patch.object(connections["default"], "vendor", "sqlite"):
            self.assertIsNone(CR._sql_min([None, b, a]))        # NULLS FIRST
