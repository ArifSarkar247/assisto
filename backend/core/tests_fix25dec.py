"""fix-25dec (owner order 25 Dec 2026, backend only).

Bug 1: a hidden manager (owner's personal account in the HalalAdz official
community) opened a group, got 403 use_official_profile on POST .../seen and
the group came back unread. Now: read_by only (his badge clears), never a
CircleReceipt / delivered_to / realtime event; the 403 stays for the app.

Bug 2: the Share signal card — disclaimer {bn, en} in the viewer's language
(also the old cards that stored the dict as text, and our own when it was
cut off), prices at most 2 decimals, no stop-loss line / status_text, no
target-1 line until a target is hit, status "pending" in bn + en.

Sample data only; never a real account."""
import re
from unittest import mock

from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.test import SimpleTestCase
from rest_framework.authtoken.models import Token

from core import b2_badges as B2
from core import share as SH
from core import share_v2 as V2
from core.models import (CircleGroup, CircleGroupMember, CircleMessage,
                         CircleReceipt, Community, CommunityGroup,
                         CommunityMember, ShareCard)
from core import tests_hzteam as HZT
from core.tests_hzteam import cl, tok
from core.tests_share_webhook import WebhookBase, sig_env

V = "/api/v1"


class HiddenManagerSeenTests(HZT.HiddenManagerTests):
    """Reuses the hidden-manager setUp (official community, `boss` = hidden
    admin, `other` = ordinary member). The parent's tests run here too —
    they must keep passing unchanged."""

    def setUp(self):
        super().setUp()
        self.g = CircleGroup.objects.get(pk=self.help.circle_group_id)
        self.msgs = [CircleMessage.objects.create(group=self.g, sender=self.other,
                                                  ciphertext="x%d" % i)
                     for i in range(3)]

    def _state(self):
        for x in self.msgs:
            x.refresh_from_db()
        return {"unread": B2.group_unread(self.boss, self.g),
                "receipts": CircleReceipt.objects.filter(user=self.boss).count(),
                "delivered": [self.boss.id in (x.delivered_to or []) for x in self.msgs],
                "read": [self.boss.id in (x.read_by or []) for x in self.msgs]}

    def _membership(self):
        return (sorted(CircleGroupMember.objects.filter(member=self.boss)
                       .values_list("group_id", "role", "status")),
                sorted(CommunityMember.objects.filter(member=self.boss)
                       .values_list("group_id", "role")))

    def test_hidden_seen_keeps_403_but_clears_unread_without_receipt(self):
        self.assertEqual(self._state()["unread"], 3)
        before = self._membership()
        real = tok(Token.objects.get_or_create(user=self.boss)[0].key)
        with mock.patch("core.views_c3_msg.publish_receipts") as pub:
            r = real.post("%s/circle/groups/%d/seen" % (V, self.g.id), {}, format="json")
        # the installed app needs the 403 to show the hidden-admin note
        self.assertEqual(r.status_code, 403, r.content)
        self.assertIn("use_official_profile", r.content.decode())
        st = self._state()
        self.assertEqual(st["unread"], 0)
        self.assertEqual(st["read"], [True, True, True])
        self.assertEqual(st["receipts"], 0)
        self.assertEqual(st["delivered"], [False, False, False])
        pub.assert_not_called()
        # owner rule: membership / admin state never changes
        self.assertEqual(self._membership(), before)
        # a message that arrives later: the next seen call clears it too
        x = CircleMessage.objects.create(group=self.g, sender=self.other, ciphertext="y")
        r = real.post("%s/circle/groups/%d/seen" % (V, self.g.id), {}, format="json")
        self.assertEqual(r.status_code, 403, r.content)
        x.refresh_from_db()
        self.assertIn(self.boss.id, x.read_by)
        self.assertEqual(CircleReceipt.objects.filter(user=self.boss).count(), 0)

    def test_hidden_other_posts_still_refused_and_write_nothing(self):
        real = tok(Token.objects.get_or_create(user=self.boss)[0].key)
        for path in ("messages", "polls", "call"):
            r = real.post("%s/circle/groups/%d/%s" % (V, self.g.id, path), {},
                          format="json")
            self.assertEqual(r.status_code, 403, (path, r.content))
        self.assertEqual(self._state()["read"], [False, False, False])

    def test_receipts_paths_write_read_by_only(self):
        ids = [x.id for x in self.msgs]
        boss = cl(self.boss)
        # circle/receipts/sync: delivered for everything -> nothing here
        r = boss.post("%s/circle/receipts/sync" % V, {}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(self._state()["receipts"], 0)
        self.assertEqual(self._state()["delivered"], [False, False, False])
        # circle/receipts delivered -> nothing; seen -> read_by only
        r = boss.post("%s/circle/receipts" % V, {"delivered": ids[:1]}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(self._state()["receipts"], 0)
        r = boss.post("%s/circle/receipts" % V, {"seen": ids[:1]}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        st = self._state()
        self.assertEqual((st["read"], st["receipts"]), ([True, False, False], 0))
        # circle/chats/unread (Mark as read)
        r = boss.post("%s/circle/chats/unread" % V,
                      {"chat_kind": "group", "chat_id": self.g.id, "unread": False},
                      format="json")
        self.assertEqual(r.status_code, 200, r.content)
        st = self._state()
        self.assertEqual((st["read"], st["receipts"], st["unread"]),
                         ([True, True, True], 0, 0))
        # read-all
        x = CircleMessage.objects.create(group=self.g, sender=self.other, ciphertext="z")
        r = boss.post("%s/messenger/read-all" % V, {}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        x.refresh_from_db()
        self.assertIn(self.boss.id, x.read_by)
        self.assertNotIn(self.boss.id, x.delivered_to or [])
        self.assertEqual(CircleReceipt.objects.filter(user=self.boss).count(), 0)

    def test_normal_member_still_gets_receipt(self):
        x = CircleMessage.objects.create(group=self.g, sender=self.team, ciphertext="m")
        other = tok(Token.objects.get_or_create(user=self.other)[0].key)
        r = other.post("%s/circle/groups/%d/seen" % (V, self.g.id), {}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        rc = CircleReceipt.objects.get(user=self.other, message=x)
        self.assertIsNotNone(rc.delivered_at)
        self.assertIsNotNone(rc.seen_at)
        x.refresh_from_db()
        self.assertIn(self.other.id, x.read_by)
        self.assertIn(self.other.id, x.delivered_to)

    def test_boss_own_group_still_gets_receipts(self):
        own = Community.objects.create(creator=self.other, name="Sample family")
        cg = CommunityGroup.objects.create(community=own, creator=self.other, name="fam")
        from core import channels_service as CS
        from core import halaladz as HZ
        CommunityMember.objects.create(community=own, group=cg, member=self.other,
                                       role="admin")
        CS.ensure_circle_group(cg)
        cg.refresh_from_db()
        HZ.join_now(cg, self.boss)
        x = CircleMessage.objects.create(group_id=cg.circle_group_id, sender=self.other,
                                         ciphertext="f")
        real = tok(Token.objects.get_or_create(user=self.boss)[0].key)
        r = real.post("%s/circle/groups/%d/seen" % (V, cg.circle_group_id), {},
                      format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertTrue(CircleReceipt.objects.filter(user=self.boss, message=x,
                                                     seen_at__isnull=False).exists())

    def test_hidden_groups_found_with_one_query(self):
        from core.hidden_admins import hidden_circle_groups
        cg_ids = [self.ann.circle_group_id, self.help.circle_group_id,
                  self.tips.circle_group_id]
        with CaptureQueriesContext(connection) as q:
            got = hidden_circle_groups(self.boss.id, cg_ids + [999999])
        self.assertEqual(len(q.captured_queries), 1)
        self.assertEqual(got, set(cg_ids))
        self.assertEqual(hidden_circle_groups(self.other.id, cg_ids), set())


class ShareCardFixTests(WebhookBase):
    def card(self, user, ev, lang="en"):
        c = self.api(user)
        c.credentials(HTTP_ACCEPT_LANGUAGE=lang)
        pk = self.cards(event_key=ev).get().id
        return c.get("/api/v1/share/cards/%d" % pk).json()["card"]

    def test_disclaimer_dict_shows_only_viewer_language(self):
        vip = self.vip_user()
        self.send(sig_env("vip", "d-1", disclaimer={"bn": "বাংলা সতর্কতা।",
                                                    "en": "English warning."}))
        en, bn = self.card(vip, "d-1", "en"), self.card(vip, "d-1", "bn")
        self.assertEqual(en["disclaimer"], "English warning.")
        self.assertEqual(bn["disclaimer"], "বাংলা সতর্কতা।")
        self.assertNotIn("{", en["fallback_text"] + bn["fallback_text"])
        self.assertIsInstance(self.cards(event_key="d-1").get().data["disclaimer"], dict)

    def test_old_cards_dict_text_and_cut_off(self):
        old = str({"bn": "পুরনো সতর্কতা।", "en": "Old warning."})
        a = ShareCard.objects.create(kind="signal", channel="vip", group=self.vip_g,
                                     data={"code": "GP", "disclaimer": old,
                                           "levels": {"entry": 300}})
        self.assertEqual(SH.card_dict(a, lang="en")["disclaimer"], "Old warning.")
        self.assertEqual(SH.card_dict(a, lang="bn")["disclaimer"], "পুরনো সতর্কতা।")
        b = ShareCard.objects.create(kind="signal", channel="vip", group=self.vip_g,
                                     data={"v2": True, "kind": "signal", "code": "GP",
                                           "disclaimer": old[:25]})
        self.assertEqual(SH.card_dict(b, lang="en")["disclaimer"], SH.DISCLAIMER_EN)
        self.assertEqual(SH.card_dict(b, lang="bn")["disclaimer"], SH.DISCLAIMER_BN)
        # a plain one-language text keeps the old rule
        c = ShareCard.objects.create(kind="signal", channel="vip", group=self.vip_g,
                                     data={"code": "GP", "disclaimer": "Plain text."})
        self.assertEqual(SH.card_dict(c, lang="en")["disclaimer"], "Plain text.")
        self.assertEqual(SH.card_dict(c, lang="bn")["disclaimer"],
                         SH.DISCLAIMER_BN + "\nPlain text.")

    def test_prices_two_decimals(self):
        self.assertEqual(SH.fmt(400.696166), "400.7")
        self.assertEqual(SH.fmt(312.5), "312.5")
        self.assertEqual(SH.fmt(-0.001), "0")
        vip = self.vip_user()
        body = sig_env("vip", "p-1")
        body["signal"] = dict(body["signal"], buy_zone_low=400.696166,
                              buy_zone_high=405.123456, stop_loss=390.555555,
                              targets=[420.987654, 430.111111], take_profit=420.987654,
                              status="tp1_hit")
        body.pop("text")
        self.send(body)
        many = re.compile(r"\d\.\d{3,}")
        for lang in ("en", "bn"):
            c = self.card(vip, "p-1", lang)
            lv, sg = c["levels"], c["signal"]
            self.assertEqual((lv["buy_zone_low"], lv["buy_zone_high"]), (400.7, 405.12))
            self.assertEqual((lv["stop_loss"], lv["target"]), (390.56, 420.99))
            self.assertEqual(lv["entry"], 402.91)
            self.assertEqual(lv["targets"], [420.99, 430.11])
            self.assertEqual((sg["buy_zone_low"], sg["buy_zone_high"], sg["stop_loss"]),
                             (400.7, 405.12, 390.56))
            self.assertEqual(sg["targets"], [420.99, 430.11])
            text = " ".join(ln["text"] for ln in c["lines"]) + " " + c["fallback_text"]
            self.assertIsNone(many.search(text), text)
        self.assertIn("Buy zone ৳400.7–405.12",
                      [ln["text"] for ln in self.card(vip, "p-1")["lines"]])
        # an old-contract (v1) card too
        old = ShareCard.objects.create(kind="signal", channel="vip", group=self.vip_g,
                                       data={"code": "GP", "levels": {
                                           "entry": 400.696166, "stop_loss": 390.555555,
                                           "target": 420.987654}})
        d = SH.card_dict(old, lang="en")
        self.assertEqual((d["levels"]["entry"], d["levels"]["stop_loss"],
                          d["levels"]["target"]), (400.7, 390.56, 420.99))
        self.assertIn("entry 400.7", d["fallback_text"])

    def test_no_stop_loss_line_no_status_text_target1_after_hit(self):
        vip = self.vip_user()
        self.send(sig_env("vip", "s-1", status="open"))
        for lang in ("en", "bn"):
            c = self.card(vip, "s-1", lang)
            texts = [ln["text"] for ln in c["lines"]]
            self.assertFalse([t for t in texts if "Stop loss" in t or "স্টপ লস" in t],
                             texts)
            self.assertIsNone(c["status_text"])
            self.assertEqual(c["levels"]["stop_loss"], 300.0)     # the tile
            self.assertTrue(c["badge"]["text"])                    # the badge
            roles = [ln.get("role") for ln in c["lines"]]
            self.assertEqual(roles.count("targets"), 1)
        en_t = [ln["text"] for ln in self.card(vip, "s-1")["lines"]]
        self.assertIn("Target 2: ৳340", en_t)
        self.assertFalse([t for t in en_t if t.startswith("Target 1")], en_t)
        self.send(sig_env("vip", "s-1", version=2, action="edit", status="tp1_hit"))
        en_t = [ln["text"] for ln in self.card(vip, "s-1")["lines"]]
        self.assertIn("Target 1: ৳330 ✓", en_t)
        self.assertIn("Target 2: ৳340", en_t)

    def test_status_pending_bn_en(self):
        self.assertEqual(V2.status_text("pending", "en"), "Pending")
        self.assertEqual(V2.status_text("pending", "bn"), "অপেক্ষায়")
        vip = self.vip_user()
        self.send(sig_env("vip", "q-1", status="pending"))
        self.assertEqual(self.card(vip, "q-1", "en")["badge"]["text"], "Pending")
        self.assertEqual(self.card(vip, "q-1", "bn")["badge"]["text"], "অপেক্ষায়")


class DeployCheckCommandTests(WebhookBase):
    def test_fix25dec_check_passes_and_keeps_nothing(self):
        from io import StringIO

        from django.core.management import call_command

        from core.models import Community, User
        self.send(sig_env("vip", "dc-1", disclaimer={"bn": "বাংলা।", "en": "English."}))
        users, comms = User.objects.count(), Community.objects.count()
        out = StringIO()
        call_command("fix25dec_check", stdout=out)
        txt = out.getvalue()
        self.assertIn("RESULT: PASS", txt, txt)
        self.assertNotIn("FAIL", txt, txt)
        self.assertEqual((User.objects.count(), Community.objects.count()), (users, comms))


class FallbackTextPriceRoundingTests(SimpleTestCase):
    """fix-25dec follow-up: the deploy check found card 9's fallback_text
    still carrying Share's raw "Stop 400.696 · Target 491.206"."""

    def test_long_decimals_rounded_short_ones_untouched(self):
        from core.share import round_prices_in_text as r
        self.assertEqual(r("Entry 436.9 · Stop 400.696 · Target 491.206"),
                         "Entry 436.9 · Stop 400.7 · Target 491.21")
        self.assertEqual(r("score 50 · 12.5% · 400.70 · 1,234"), "score 50 · 12.5% · 400.70 · 1,234")
        self.assertEqual(r(""), "")
        self.assertEqual(r(None), "")
