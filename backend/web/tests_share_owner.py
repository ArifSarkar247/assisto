"""share: Owner Admin -> Assisto Share (switch, price, handler, test shown
once, VIP grant by hand). Never shows a key value."""
from django.test import override_settings

from core import share as SH
from core.models import OwnerAudit, ShareConfig, ShareEvent, User
from web.tests_o2_owner_admin import OwnerBase

KEY = "ask_NEVER_SHOWN_share"


@override_settings(SHARE_API_KEY=KEY, SHARE_SECRET_VIP="v-NEVER-SHOWN", SHARE_SYNC=True)
class ShareOwnerPage(OwnerBase):
    def setUp(self):
        super().setUp()
        self.ready()

    def test_page_bangla_no_secret_and_test_shown_once(self):
        ShareEvent.objects.create(event="test", ref="test:abc", channel="vip", state="test")
        r = self.c.get("/owner/share", {"lang": "bn"}, secure=True)
        self.assertEqual(r.status_code, 200)
        body = r.content.decode()
        self.assertIn("টেস্ট পাওয়া গেছে", body)
        self.assertIn("/api/integrations/share/vip", body)
        self.assertNotIn(KEY, body)
        self.assertNotIn("v-NEVER-SHOWN", body)
        r = self.c.get("/owner/share", {"lang": "bn"}, secure=True)
        self.assertNotIn("টেস্ট পাওয়া গেছে", r.content.decode())

    def test_switch_price_handler_grant(self):
        self.assertEqual(self.post("/owner/share", {"action": "on"}, secure=True).status_code, 302)
        self.assertTrue(ShareConfig.objects.get(pk=1).enabled)
        self.assertTrue(OwnerAudit.objects.filter(action="share.switch").exists())
        self.post("/owner/share", {"action": "price", "credits": "450", "days": "30"}, secure=True)
        c = ShareConfig.objects.get(pk=1)
        self.assertEqual((c.vip_price_credits, c.vip_days), (450, 30))
        r = self.post("/owner/share", {"action": "handler", "url": "http://x.invalid",
                                       "auth": "both"}, secure=True)
        self.assertIn("m=invalid", r["Location"])
        self.post("/owner/share", {"action": "handler", "url": "https://x.invalid/d",
                                   "auth": "api_key", "template": '{"a": "{decision}"}'},
                  secure=True)
        self.assertEqual(SH.decision_url(), "https://x.invalid/d")
        u = User.objects.create_user(name="Rahim", phone="01710009911", password="pw-x-9911")
        self.post("/owner/share", {"action": "grant", "user": str(u.pk), "days": "7"},
                  secure=True)
        self.assertTrue(SH.vip_active(u))
