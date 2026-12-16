"""e2e-51-38 (board rows 51 Owner Admin + 38 home Today feed): the bugs the
emulator proof found, each pinned by a test.

* SAFETY: suspend / ban / remove-content need the explicit "I am sure" tick,
  checked on the SERVER (a stray Enter in the reason box acted at once).
* gold / fuel / Bangladesh Bank prices typed in Owner Admin are dated by
  Bangladesh's today (the server clock is UTC: 00:00-06:00 Dhaka gave
  YESTERDAY), and a future date is refused.
* every Owner Admin nav page opens in Bangla for the owner, none shows a
  stored integration secret.
"""
import re
from datetime import date, datetime, timezone as dt_tz
from unittest import mock

from django.core.cache import cache

from core import integrations as I
from core import world_service as W
from core.models import AccountAction, Integration, OwnerAudit, User, WorldAdminValue
from web.tests_o2_owner_admin import OwnerBase

SECRET = "sk-test-NEVER-SHOWN-5138"


class Base(OwnerBase):
    def setUp(self):
        super().setUp()
        cache.clear()
        self.ready()
        self.u = User.objects.create_user(name="Karim", phone="01710005138", password="pw-5138-x")


class ConfirmBeforeLockingSomeoneOut(Base):
    def act(self, kind, **data):
        return self.post("/owner/users/%d/act" % self.u.pk, {"kind": kind, **data})

    def test_suspend_ban_remove_without_the_tick_change_nothing_and_are_audited(self):
        for kind in ("suspend", "ban", "remove_content"):
            r = self.act(kind, reason="abuse", days="3")
            self.assertEqual(r.status_code, 400, kind)
            self.assertContains(r, "নিশ্চিত", status_code=400)
            self.assertTrue(OwnerAudit.objects.filter(
                action="user.%s" % kind, ok=False, target="user:%d" % self.u.pk).exists(), kind)
        self.u.refresh_from_db()
        self.assertEqual(self.u.account_status, "active")
        self.assertFalse(AccountAction.objects.exists())

    def test_with_the_tick_it_acts_and_is_audited(self):
        r = self.act("suspend", reason="abuse", days="3", confirm="1")
        self.assertEqual(r.status_code, 302)
        self.u.refresh_from_db()
        self.assertEqual(self.u.account_status, "suspended")
        a = OwnerAudit.objects.get(action="user.suspend", ok=True)
        self.assertEqual(a.before["status"], "active")
        self.assertEqual(a.after["status"], "suspended")

    def test_the_form_carries_the_required_tick(self):
        html = self.c.get("/owner/users/%d" % self.u.pk).content.decode()
        for kind in ("suspend", "ban", "remove_content"):
            form = re.search(r'value="%s">(.*?)</form>' % kind, html, re.S).group(1)
            self.assertIn('name="confirm" value="1" required', form, kind)

    def test_warn_needs_no_tick(self):
        self.assertEqual(self.act("warn", reason="be nice").status_code, 302)


class OfficialPricesDatedInDhaka(Base):
    def test_a_price_typed_at_0230_dhaka_is_dated_today_in_dhaka(self):
        # 1 Mar 20:30 UTC = 2 Mar 02:30 in Dhaka
        at = datetime(2026, 3, 1, 20, 30, tzinfo=dt_tz.utc)
        with mock.patch("django.utils.timezone.now", return_value=at):
            r = self.post("/owner/world", {"action": "value", "key": "gold_22k", "value": "152500"})
        self.assertEqual(r.status_code, 302)
        self.assertEqual(WorldAdminValue.objects.get(key="gold_22k").effective_date, date(2026, 3, 2))

    def test_a_future_date_is_refused(self):
        r = self.post("/owner/world", {"action": "value", "key": "gold_22k", "value": "152500",
                                       "effective_date": "2999-01-01"})
        self.assertEqual(r.status_code, 400)
        self.assertFalse(WorldAdminValue.objects.filter(key="gold_22k", value__isnull=False).exists())

    def test_the_phone_gets_it_with_source_and_date(self):
        self.post("/owner/world", {"action": "value", "key": "gold_22k", "value": "152500"})
        t = W.today(self.u, "bn")
        g = t["cards"]["gold"]
        self.assertEqual(g["rows"][0]["bdt"], 152500.0)
        self.assertIn("বাজুস", g["source"])
        self.assertTrue(g["updated"])
        self.assertFalse(g["stale"])
        a = OwnerAudit.objects.get(action="world.value", target="world:value:gold_22k")
        self.assertEqual(a.after["value"], 152500.0)


class EveryNavPageOpensInBanglaWithoutSecrets(Base):
    def test_all_nav_pages(self):
        for slug in ("sports_cricket", "sports_football", "anthropic"):
            I.save(slug, {"api_key": SECRET})
            Integration.objects.filter(slug=slug).update(status="working")
        home = self.c.get("/owner/")
        self.assertEqual(home.status_code, 200)
        links = sorted(set(re.findall(r'href="(/owner/[^"#?]*)"', home.content.decode())))
        links = [h for h in links if not h.startswith("/owner/assets/") and h != "/owner/logout"]
        self.assertGreater(len(links), 45, links)
        bad = []
        for h in links:
            r = self.c.get(h, {"lang": "bn"})
            body = r.content.decode("utf-8", "replace")
            if r.status_code != 200:
                bad.append("%s -> %s" % (h, r.status_code))
            elif not re.search(r"[ঀ-৿]", body) or 'lang="bn"' not in body:
                bad.append("%s not Bangla" % h)
            if SECRET in body:
                bad.append("%s SHOWS A SECRET" % h)
        self.assertEqual(bad, [], "\n".join(bad))
