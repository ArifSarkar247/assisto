"""e2e-19-54 (board rows 19 + 54) — the server half of the ads proof.

MONEY: a rewarded ad credits ONCE only. Google retries an SSV callback when
our answer is slow, so the very same signed callback can arrive twice; a
second ad on the same open ticket, a callback carrying another user's id and
a ticket read by another user never credit anything. Sample numbers only.
"""
from unittest import mock

from core import billing
from core import photo_studio_service as PSS
from core.models import AdEvent, PhotoAdTicket
from core.tests_p2_money import REAL_APP, REAL_REW, _SSV_KID, _SSV_PEM, _Base, _ssv_query


class RewardedOnceTests(_Base):
    def setUp(self):
        super().setUp()
        k = mock.patch.object(PSS, "_ssv_keys", return_value={_SSV_KID: _SSV_PEM})
        k.start()
        self.addCleanup(k.stop)
        for t in (mock.patch("core.integrations.is_enabled", side_effect=lambda s: s == "admob"),
                  mock.patch("core.integrations.get",
                             side_effect=lambda s: {"app_id": REAL_APP, "rewarded_unit": REAL_REW}
                             if s == "admob" else {})):
            t.start()
            self.addCleanup(t.stop)
        row = billing.get_config()
        d = dict(row.data or {})
        d["ad_rewards"] = dict(d.get("ad_rewards") or {}, admob_real_ids=True)
        row.data = d
        row.save()

    def credited(self, u):
        return AdEvent.objects.filter(user=u, kind="rewarded", credited_paisa__gt=0).count()

    def ticket(self):
        r = self.client.post("/api/v1/credits/rewarded/ticket", {}, format="json").json()
        self.assertTrue(r["ok"], r)
        return r["nonce"]

    def test_same_callback_twice_credits_once(self):
        self.as_(self.free)
        n = self.ticket()
        q = _ssv_query(n, str(self.free.pk), "tx-retry-1")
        self.assertEqual(self.client.get("/api/v1/ads/ssv?" + q).status_code, 200)
        wallet = billing.ad_wallet_credits(self.free)
        r2 = self.client.get("/api/v1/ads/ssv?" + q)          # Google's retry
        self.assertEqual(r2.status_code, 200)                  # SSV must get 200
        self.assertEqual(self.credited(self.free), 1)
        self.assertEqual(billing.ad_wallet_credits(self.free), wallet)
        st = self.client.get("/api/v1/credits/rewarded/ticket/%s" % n).json()
        self.assertTrue(st["credited"])

    def test_second_ad_on_the_same_open_ticket_never_doubles(self):
        self.as_(self.free)
        n = self.ticket()
        self.client.get("/api/v1/ads/ssv?" + _ssv_query(n, str(self.free.pk), "tx-a"))
        self.client.get("/api/v1/ads/ssv?" + _ssv_query(n, str(self.free.pk), "tx-b"))
        self.assertEqual(self.credited(self.free), 1)

    def test_other_users_id_on_the_callback_credits_nothing(self):
        self.as_(self.free)
        n = self.ticket()
        self.client.get("/api/v1/ads/ssv?" + _ssv_query(n, str(self.new.pk), "tx-x"))
        self.assertEqual(self.credited(self.free), 0)
        self.assertEqual(self.credited(self.new), 0)
        self.assertEqual(PhotoAdTicket.objects.get(nonce=n).status, "pending")
        # and another user cannot even read the ticket
        self.as_(self.new)
        self.assertEqual(self.client.get("/api/v1/credits/rewarded/ticket/%s" % n).status_code, 404)

    def test_unsigned_or_forged_callback_credits_nothing(self):
        self.as_(self.free)
        n = self.ticket()
        q = _ssv_query(n, str(self.free.pk), "tx-f")
        self.assertEqual(self.client.get("/api/v1/ads/ssv?" + q.split("&signature=")[0]).status_code, 400)
        forged = q.replace("reward_amount=1", "reward_amount=9")
        self.assertEqual(self.client.get("/api/v1/ads/ssv?" + forged).status_code, 403)
        self.assertEqual(self.credited(self.free), 0)

    def test_paid_plan_gets_no_ticket(self):
        self.as_(self.prem)
        r = self.client.post("/api/v1/credits/rewarded/ticket", {}, format="json").json()
        self.assertEqual(r["reason"], "paid_plan")
        self.assertFalse(PhotoAdTicket.objects.filter(user=self.prem).exists())

