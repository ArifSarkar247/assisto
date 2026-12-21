"""e2e-16-20: (1) Agent Core limits follow the account's TIER, so paid plans
that are not literally "premium"/"business" (annual, founder, probashi) no
longer get the free 3 runs/day; (2) the CI-only fake planner
(ci_e2e/fakes.py) drives the REAL runner: goal -> reminder + note, and
"delete my note" stops at an approval card (nothing deleted until approve)."""
import json
from datetime import timedelta

from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone

from ci_e2e import fakes
from core import credits as CR
from core import feature_flags as FF
from core.agentcore import planner as PL
from core.agentcore import runner as RN
from core.models import AgentApproval, FeatureFlag, Note, Reminder, User


def _user(n, **kw):
    u = User.objects.create(name="U%d" % n, phone="+8801901%06d" % n,
                            username="+8801901%06d" % n, **kw)
    CR.grant(u, CR.FREE, 100, note="t")
    u.refresh_from_db()
    return u


class LimitsByTierTests(TestCase):
    def test_free_premium_and_paid_variants(self):
        free = _user(1)
        self.assertEqual(RN.limits_for(free)["runs_per_day"], 3)
        until = timezone.now() + timedelta(days=30)
        prem = _user(2, plan="premium", plan_until=until)
        self.assertEqual(RN.limits_for(prem)["runs_per_day"], 20)
        annual = _user(3, plan="annual", plan_until=until)
        # was 3 (free) before e2e-16-20: "annual" is not a LIMITS key
        self.assertEqual(RN.limits_for(annual)["runs_per_day"], 20)
        biz = _user(4, plan="business", plan_until=until)
        self.assertEqual(RN.limits_for(biz)["runs_per_day"], 50)

    def test_lifetime_founder_is_not_free(self):
        f = _user(5, is_founder=True)
        self.assertGreater(RN.limits_for(f)["runs_per_day"], 3)

    def test_expired_paid_plan_is_free(self):
        old = _user(6, plan="annual", plan_until=timezone.now() - timedelta(days=1))
        self.assertEqual(RN.limits_for(old)["runs_per_day"], 3)


class _FakeRouterPlanner:
    """The CI fake model behind the real planner prompt (task + DATA fence)."""
    def plan(self, req):
        prompt = PL.build_task(req) + "\n\n<data>\n" + PL.build_data(req) + "\n</data>"
        return PL.PlanResult(raw=fakes.fake_agent_plan(prompt))


class FakePlannerTests(TestCase):
    def setUp(self):
        cache.clear()
        FeatureFlag.objects.update_or_create(key="agent_core", defaults={
            "enabled_all": True, "enabled_play": True})
        FF.invalidate()
        self.u = _user(10)
        PL.set_planner(_FakeRouterPlanner())

    def tearDown(self):
        PL.set_planner(None)
        FF.invalidate()

    def test_goal_to_reminder_and_note(self):
        run = RN.start(self.u, 'Remind me to "Pay gas bill K1" and write a note "Gas card K1"',
                       lang="en")
        self.assertEqual(run.state, "done", run.error_code)
        r = Reminder.objects.get(user=self.u, title="Pay gas bill K1")
        self.assertGreater(r.due_at, timezone.now())
        self.assertTrue(Note.objects.filter(user=self.u, title="Gas card K1").exists())
        self.assertIn("Pay gas bill K1", RN.answer_of(run))

    def test_delete_waits_for_approval(self):
        n = Note.objects.create(user=self.u, title="Gas card K2")
        run = RN.start(self.u, 'Delete my note "Gas card K2"', lang="en")
        self.assertEqual(run.state, "waiting_approval", run.error_code)
        self.assertTrue(Note.objects.filter(pk=n.pk).exists())
        ap = AgentApproval.objects.get(run=run, status="pending")
        RN.decide(self.u, ap.pk, "reject", lang="en")
        self.assertTrue(Note.objects.filter(pk=n.pk).exists())
        run2 = RN.start(self.u, 'Delete my note "Gas card K2"', lang="en")
        ap2 = AgentApproval.objects.get(run=run2, status="pending")
        RN.decide(self.u, ap2.pk, "approve", lang="en")
        self.assertFalse(Note.objects.filter(pk=n.pk).exists())

    def test_cod_card_in_bangla_names_the_order_and_reject_sends_nothing(self):
        """ag6 (emulator): the CI fake + the REAL runner + the REAL approvals
        API: a Bangla "confirm Rina's order" goal stops at an external card
        that names the order (customer + total), never "order_id: N"."""
        from decimal import Decimal
        from rest_framework.test import APIClient
        from core.models import BusinessProfile, Message, Order, SmsLog
        biz = BusinessProfile.objects.create(user=self.u, shop_name="CI Test Shop")
        o = Order.objects.create(user=self.u, business=biz, customer_name="CI Rina",
                                 total=Decimal("1500"), status="new", payment="cod")
        run = RN.start(self.u, 'অর্ডার নিশ্চিত করো "CI Rina"', lang="bn")
        self.assertEqual(run.state, "waiting_approval", run.error_code)
        ap = AgentApproval.objects.get(run=run, status="pending")
        self.assertEqual(ap.risk, "external")
        c = APIClient()
        c.force_authenticate(self.u)
        card = c.get("/api/v1/agent-core/approvals", HTTP_ACCEPT_LANGUAGE="bn").json()["approvals"][0]
        self.assertEqual(card["tool"], "orders.cod_confirm")
        self.assertEqual(card["details"], [{"key": "অর্ডার",
                                            "value": "#%s — CI Rina, মোট ৳১,৫০০" % (
                                                str(o.pk).translate(str.maketrans(
                                                    "0123456789", "০১২৩৪৫৬৭৮৯")))}])
        RN.decide(self.u, ap.pk, "reject", lang="bn")
        self.assertEqual(Order.objects.get(pk=o.pk).status, "new")
        self.assertFalse(Message.objects.filter(thread__user=self.u, direction="out").exists())
        self.assertFalse(SmsLog.objects.filter(user=self.u).exists())

    def test_plan_is_strict_json(self):
        raw = fakes.fake_agent_plan("x\nTools: []\n\n<data>\n" + json.dumps({"goal": "hi"})
                                    + "\n</data>")
        self.assertEqual(PL.parse(raw)["steps"], [])
