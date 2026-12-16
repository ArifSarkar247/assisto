"""share: Assisto Share receiver, routing, cards, admin review, VIP.

Owner order 16 Dec: good / bad / stale signature, duplicate, wrong channel,
switch OFF, VIP expiry (removal + reminders 3d / 1d once each), non-admin
tap refused, edit validation (buy and sell), double tap."""
import base64
import hashlib
import hmac
import json
import time
from datetime import timedelta
from io import StringIO
from unittest import mock

from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from core import e2_keys
from core import share as SH
from core.models import (CircleGroupMember, CircleMessage, ShareCard, ShareConfig,
                         ShareDecision, ShareEvent, User)

SECRETS = {"SHARE_SECRET_VIP": "vip-secret-test", "SHARE_SECRET_PUBLIC": "public-secret-test",
           "SHARE_SECRET_ADMIN": "admin-secret-test", "SHARE_BOT_SECRET": "bot-seed-test",
           "SHARE_API_KEY": "ask_test", "SHARE_SYNC": True, "SHARE_DECISION_URL": ""}
ON = override_settings(**SECRETS)
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64


def _x25519():
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey
    priv = X25519PrivateKey.generate()
    pub = priv.public_key().public_bytes(serialization.Encoding.Raw,
                                         serialization.PublicFormat.Raw)
    return priv, pub


def _user(name, phone):
    return User.objects.create_user(name=name, phone=phone, password="pw12345!",
                                    email="%s@t.invalid" % phone)


def _signed(secret, body, ts=None):
    ts = str(int(ts if ts is not None else time.time()))
    raw = json.dumps(body).encode("utf-8")
    sig = hmac.new(secret.encode(), ts.encode() + b"." + raw, hashlib.sha256).hexdigest()
    return raw, {"HTTP_X_ASSISTO_SIGNATURE": "sha256=" + sig, "HTTP_X_ASSISTO_TIMESTAMP": ts}


def _signal(channel="vip", code="GP", event="new_signal", **extra):
    d = {"event": event, "channel": channel, "tier": channel.upper(),
         "signal": {"code": code, "published_at": "2026-12-16", "verdict": "Buy setup",
                    "tier": channel, "confidence": 0.78, "entry": 312.5,
                    "stop_loss": 300.0, "take_profit": 340.0, "risk_reward": 2.2,
                    "horizon_days": 5, "expected_return": 0.07},
         "disclaimer": "Not investment advice. Test."}
    d.update(extra)
    return d


@ON
class ShareBase(TestCase):
    def setUp(self):
        self.owner = _user("Owner", "01711000003")
        self.owner.is_superuser = True
        self.owner.save()
        self.keys = {}
        call_command("share_setup", "--owner", str(self.owner.id), stdout=StringIO(),
                     stderr=StringIO())
        self.c = ShareConfig.objects.get(pk=1)
        self.c.enabled = True
        self.c.save()
        self.member = self._keyed(_user("Member", "01711000010"))
        self.c.refresh_from_db()
        SH.join_group(self.c.public_group, self.member)
        self.vip_g = self.c.vip_group.circle_group
        self.pub_g = self.c.public_group.circle_group
        self.adm_g = self.c.admin_group.circle_group
        self._keyed(self.owner)

    def _keyed(self, u):
        priv, pub = _x25519()
        self.keys[u.id] = (priv, pub)
        e2_keys.publish(u, base64.b64encode(pub).decode(), "k%d" % u.id, SH.SCHEME)
        return u

    def hook(self, channel, body, secret=None, ts=None, extra=None):
        raw, hdr = _signed(secret or SECRETS["SHARE_SECRET_" + channel.upper()], body, ts)
        hdr.update(extra or {})
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post("/api/integrations/share/%s" % channel, data=raw,
                                    content_type="application/json", **hdr)

    def api(self, u):
        c = APIClient()
        c.force_authenticate(u)
        c.credentials(HTTP_ACCEPT_LANGUAGE="en")
        return c

    def open_card(self, msg, user):
        """Decrypt the bot's sealed copy for `user` (as the app does)."""
        from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305

        from core.halaladz_bot import _pair_key
        gm = CircleGroupMember.objects.get(group=msg.group, member=user)
        e = msg.per_recipient[str(gm.id)]
        priv, pub = self.keys[user.id]
        bot_pub = base64.b64decode(SH.public_identity()[0])
        key = _pair_key(priv, pub, bot_pub)
        pt = ChaCha20Poly1305(key).decrypt(base64.b64decode(e["nonce"]),
                                           base64.b64decode(e["ciphertext"]),
                                           msg.sender_key_id.encode())
        return json.loads(pt.decode())


class ReceiverTests(ShareBase):
    def test_good_signature_posts_to_vip_group_only(self):
        vip = self._keyed(_user("Vip", "01711000011"))
        SH.extend(vip, 30)
        r = self.hook("vip", _signal("vip"))
        self.assertEqual(r.status_code, 200, r.content)
        self.assertFalse(r.json()["duplicate"])
        ev = ShareEvent.objects.get()
        self.assertEqual((ev.event, ev.ref, ev.channel, ev.state),
                         ("new_signal", "GP:2026-12-16", "vip", "done"))
        msgs = CircleMessage.objects.filter(content_type="card").exclude(
            client_msg_id__startswith="share-%d-" % self.c.offer_card_id)
        self.assertEqual([m.group_id for m in msgs], [self.vip_g.id])
        body = self.open_card(msgs[0], vip)
        self.assertEqual(body["type"], "card")
        self.assertEqual(body["card"]["kind"], "signal")
        self.assertEqual(body["card"]["levels"]["entry"], 312.5)
        self.assertIn("Not investment advice. Test.", body["card"]["disclaimer"])
        self.assertEqual(msgs[0].sender_id, self.c.bot_user_id)

    def test_bad_signature_refused(self):
        r = self.hook("vip", _signal("vip"), secret="wrong")
        self.assertEqual(r.status_code, 401)
        self.assertEqual(r.json()["reason"], "bad_signature")
        self.assertFalse(ShareEvent.objects.exists())

    def test_stale_refused(self):
        r = self.hook("public", _signal("public"), ts=time.time() - 301)
        self.assertEqual(r.status_code, 401)
        self.assertEqual(r.json()["reason"], "stale")
        self.assertFalse(ShareEvent.objects.exists())

    def test_duplicate_once(self):
        self.hook("public", _signal("public"))
        r = self.hook("public", _signal("public"))
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()["duplicate"])
        self.assertEqual(ShareEvent.objects.count(), 1)
        self.assertEqual(ShareCard.objects.exclude(kind="vip_offer").count(), 1)

    def test_alias_dedupes_with_canonical(self):
        self.hook("public", _signal("public", event="target_hit", outcome="target_hit",
                                    net_return=0.1))
        r = self.hook("public", _signal("public", event="tp_hit", outcome="target_hit"))
        self.assertTrue(r.json()["duplicate"])
        self.assertEqual(ShareEvent.objects.get().event, "target_hit")

    def test_wrong_channel_never_cross_posts(self):
        # a vip-signed body sent to the public URL: the public secret fails
        r = self.hook("public", _signal("vip"), secret=SECRETS["SHARE_SECRET_VIP"])
        self.assertEqual(r.status_code, 401)
        # a vip-signed body CLAIMING public, sent to the vip URL
        r = self.hook("vip", _signal("public"))
        self.assertEqual((r.status_code, r.json()["reason"]), (400, "channel_mismatch"))
        # a vip event signed with the public secret, sent to the public URL
        r = self.hook("public", _signal("vip"))
        self.assertEqual((r.status_code, r.json()["reason"]), (400, "channel_mismatch"))
        # header says public, URL + body say vip
        r = self.hook("vip", _signal("vip"), extra={"HTTP_X_ASSISTO_CHANNEL": "public"})
        self.assertEqual((r.status_code, r.json()["reason"]), (400, "channel_mismatch"))
        self.assertFalse(ShareEvent.objects.exists())
        # an admin review on the public channel is never posted anywhere
        r = self.hook("public", _signal("public", event="admin_review"))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(ShareEvent.objects.get().state, "ignored")
        self.assertEqual(ShareCard.objects.exclude(kind="vip_offer").count(), 0)

    def test_unknown_channel_404(self):
        r = self.hook("vip", _signal("vip"))
        self.assertEqual(r.status_code, 200)
        r = self.client.post("/api/integrations/share/free", data=b"{}",
                             content_type="application/json")
        self.assertEqual(r.status_code, 404)

    def test_switch_off_logs_but_posts_nothing(self):
        self.c.enabled = False
        self.c.save()
        r = self.hook("public", _signal("public"))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(ShareEvent.objects.get().state, "off")
        self.assertEqual(ShareCard.objects.exclude(kind="vip_offer").count(), 0)
        # the VIP card is hidden while OFF
        st = self.api(self.member).get("/api/v1/share/cards/%d" % self.c.offer_card_id)
        self.assertTrue(st.json()["card"]["hidden"])
        self.assertFalse(self.api(self.member).get("/api/v1/share/home").json()["enabled"])

    def test_test_event_logged_never_posted(self):
        r = self.hook("public", {"event": "test", "channel": "public", "tier": "PUBLIC",
                                 "ref": "test:9f3a", "message": "TEST"})
        self.assertEqual(r.status_code, 200)
        ev = ShareEvent.objects.get()
        self.assertEqual((ev.state, ev.ref), ("test", "test:9f3a"))
        self.assertEqual(ShareCard.objects.exclude(kind="vip_offer").count(), 0)

    def test_daily_brief_bangla_with_image(self):
        body = {"event": "daily_brief", "channel": "public", "tier": "PUBLIC",
                "date": "2026-12-16", "brief": {}, "text": {"en": "Market up", "bn": "বাজার বেড়েছে"},
                "image": {"format": "png", "encoding": "base64",
                          "data": base64.b64encode(PNG).decode()},
                "disclaimer": "Not investment advice."}
        self.hook("public", body)
        ev = ShareEvent.objects.get()
        self.assertEqual(ev.ref, "2026-12-16")
        self.assertNotIn("data", ev.payload["image"])
        card = ShareCard.objects.get(kind="brief")
        msg = card.message
        snap = self.open_card(msg, self.member)["card"]
        self.assertEqual(snap["text"], "বাজার বেড়েছে")
        self.assertTrue(snap["image"]["url"].endswith("/api/v1/share/cards/%d/image" % card.id))
        img = self.api(self.member).get("/api/v1/share/cards/%d/image" % card.id)
        self.assertEqual((img.status_code, img["Content-Type"]), (200, "image/png"))
        self.assertEqual(img.content, PNG)
        stranger = _user("Stranger", "01711000099")
        self.assertEqual(self.api(stranger).get(
            "/api/v1/share/cards/%d/image" % card.id).status_code, 404)


class AdminReviewTests(ShareBase):
    def review(self, side="buy"):
        body = {"event": "admin_review", "channel": "admin", "tier": "ADMIN",
                "ref": "rv:1:%s" % side, "reason": "Volume spike",
                "review": {"id": 77, "code": "GP", "published_at": "2026-12-16",
                           "side": side, "entry": 312.5,
                           "stop_loss": 300.0 if side == "buy" else 325.0,
                           "take_profit": 340.0 if side == "buy" else 290.0},
                "points": [301, 305.5, 310, 312.5], "disclaimer": "Not investment advice."}
        r = self.hook("admin", body)
        self.assertEqual(r.status_code, 200)
        return ShareCard.objects.get(kind="admin_review", data__ref="rv:1:%s" % side)

    def act(self, u, card, action, values=None):
        return self.api(u).post("/api/v1/share/cards/%d/act" % card.id,
                                {"action": action, "values": values or {}}, format="json")

    def test_card_shape_for_admin(self):
        card = self.review()
        snap = self.open_card(card.message, self.owner)["card"]
        self.assertEqual([a["id"] for a in snap["actions"]], ["approve", "edit", "reject"])
        self.assertEqual(snap["form"]["rule"], "buy_levels")
        self.assertEqual(snap["chart"]["points"][-1]["v"], 312.5)
        self.assertEqual(snap["state_url"], "/api/v1/share/cards/%d" % card.id)

    def test_non_admin_tap_refused(self):
        card = self.review()
        plain = self._keyed(_user("Plain", "01711000020"))
        CircleGroupMember.objects.create(group=self.adm_g, member=plain, role="member")
        r = self.act(plain, card, "approve")
        self.assertEqual((r.status_code, r.json()["reason"]), (403, "not_admin"))
        self.assertEqual(self.api(plain).get("/api/v1/share/cards/%d" % card.id)
                         .json()["card"]["actions"], [])
        # not in the group at all -> not found
        self.assertEqual(self.act(self.member, card, "approve").status_code, 404)
        card.refresh_from_db()
        self.assertEqual(card.decision, "")
        self.assertFalse(ShareDecision.objects.exists())

    def test_approve_then_double_tap_409(self):
        card = self.review()
        r = self.act(self.owner, card, "approve")
        self.assertEqual(r.status_code, 200, r.content)
        c = r.json()["card"]
        self.assertEqual(c["actions"], [])
        self.assertEqual(c["decided"]["decision"], "approve")
        self.assertEqual(c["decided"]["by_name"], SH.TEAM_NAME)   # hidden owner
        r2 = self.act(self.owner, card, "reject")
        self.assertEqual(r2.status_code, 409)
        self.assertEqual(r2.json()["card"]["decided"]["decision"], "approve")
        self.assertEqual(ShareDecision.objects.count(), 1)
        self.assertEqual(ShareDecision.objects.get().delivery, "pending")
        # fresh state renders decided
        g = self.api(self.owner).get("/api/v1/share/cards/%d" % card.id).json()["card"]
        self.assertEqual(g["decided"]["decision"], "approve")

    def test_edit_validation_buy(self):
        card = self.review("buy")
        r = self.act(self.owner, card, "save_approve",
                     {"entry": 312.5, "stop_loss": 320, "target": 300})
        self.assertEqual(r.status_code, 400)
        e = r.json()["errors"]
        self.assertEqual(set(e), {"stop_loss", "target"})
        self.assertIn("stop loss < entry < target", e["stop_loss"]["en"])
        r = self.act(self.owner, card, "save", {"entry": "", "stop_loss": -1, "target": 1})
        self.assertEqual(set(r.json()["errors"]), {"entry", "stop_loss"})
        r = self.act(self.owner, card, "save",
                     {"entry": 310, "stop_loss": 299, "target": 345, "note": "tighter"})
        self.assertEqual(r.status_code, 200)
        c = r.json()["card"]
        self.assertEqual(c["levels"]["entry"], 310.0)
        self.assertEqual([a["id"] for a in c["actions"]], ["approve", "edit", "reject"])
        # double tap on Save only -> one decision
        self.act(self.owner, card, "save",
                 {"entry": 310, "stop_loss": 299, "target": 345, "note": "tighter"})
        self.assertEqual(ShareDecision.objects.filter(action="save").count(), 1)
        r = self.act(self.owner, card, "save_approve",
                     {"entry": 310, "stop_loss": 299, "target": 345})
        self.assertEqual(r.json()["card"]["decided"]["decision"], "edit_approve")

    def test_edit_validation_sell(self):
        card = self.review("sell")
        self.assertEqual(self.open_card(card.message, self.owner)["card"]["form"]["rule"],
                         "sell_levels")
        r = self.act(self.owner, card, "save_approve",
                     {"entry": 312.5, "stop_loss": 300, "target": 340})
        self.assertEqual(set(r.json()["errors"]), {"stop_loss", "target"})
        self.assertIn("target < entry < stop loss", r.json()["errors"]["target"]["en"])
        r = self.act(self.owner, card, "save_approve",
                     {"entry": 312.5, "stop_loss": 325, "target": 290})
        self.assertEqual(r.status_code, 200)

    def test_delivery_pending_until_configured_then_delivered(self):
        card = self.review()
        self.act(self.owner, card, "approve")
        d = ShareDecision.objects.get()
        self.assertEqual((d.delivery, d.attempts), ("pending", 0))
        self.c.decision_url = "https://share.invalid/api/partner/decision"
        self.c.decision_template = json.dumps({"id": "{review_id}", "d": "{decision}",
                                               "sl": "{stop_loss}"})
        self.c.save()
        sent = []

        def fake_post(url, raw, headers, timeout):
            sent.append((url, json.loads(raw), headers))
            return 200, {}
        self.assertEqual(SH.retry_deliveries(post=fake_post), 1)
        d.refresh_from_db()
        self.assertEqual(d.delivery, "delivered")
        url, body, hdr = sent[0]
        self.assertEqual(body, {"id": 77, "d": "approve", "sl": 300.0})
        self.assertEqual(hdr["X-Api-Key"], "ask_test")
        ts = hdr["X-Assisto-Timestamp"]
        want = hmac.new(b"admin-secret-test", ts.encode() + b"." + json.dumps(
            body, separators=(",", ":")).encode(), hashlib.sha256).hexdigest()
        self.assertEqual(hdr["X-Assisto-Signature"], "sha256=" + want)

    def test_delivery_failure_backs_off(self):
        card = self.review()
        self.act(self.owner, card, "reject")
        self.c.decision_url = "https://share.invalid/x"
        self.c.save()
        SH.retry_deliveries(post=lambda *a: (503, {}))
        d = ShareDecision.objects.get()
        self.assertEqual((d.delivery, d.attempts, d.last_status), ("pending", 1, 503))
        self.assertGreater(d.next_at, timezone.now())
        self.assertEqual(SH.retry_deliveries(post=lambda *a: (200, {})), 0)  # not due yet


class VipTests(ShareBase):
    def test_price_not_set_never_free(self):
        st = self.api(self.member).get("/api/v1/share/vip").json()
        self.assertFalse(st["can_buy"])
        self.assertIsNone(st["price"]["credits"])
        r = self.api(self.member).post("/api/v1/share/vip/buy",
                                       {"product": "share_vip", "idem": "a"}, format="json")
        self.assertEqual((r.status_code, r.json()["reason"]), (409, "price_not_set"))
        card = self.api(self.member).get("/api/v1/share/cards/%d" % self.c.offer_card_id)
        a = card.json()["card"]["actions"][0]
        self.assertTrue(a["disabled"])
        self.assertEqual(a["label_en"], "Price not set yet")

    def test_buy_insufficient_then_ok_once(self):
        from core import billing
        self.c.vip_price_credits, self.c.vip_days = 500, 30
        self.c.save()
        cl = self.api(self.member)
        r = cl.post("/api/v1/share/vip/buy", {"product": "share_vip", "idem": "t1"}, format="json")
        self.assertEqual((r.status_code, r.json()["reason"]), (402, "insufficient"))
        self.assertEqual(r.json()["topup_route"], "credits")
        self.assertFalse(SH.vip_active(self.member))
        billing.credit(self.member, "topup", 800)
        r = cl.post("/api/v1/share/vip/buy", {"product": "share_vip", "idem": "t2"}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertTrue(r.json()["vip"]["active"])
        r2 = cl.post("/api/v1/share/vip/buy", {"product": "share_vip", "idem": "t2"}, format="json")
        self.assertTrue(r2.json()["duplicate"])
        self.member.refresh_from_db()
        self.assertEqual(self.member.ai_credits, 300)
        self.assertTrue(CircleGroupMember.objects.filter(
            group=self.vip_g, member=self.member, status="active").exists())

    def test_vip_join_gate(self):
        r = self.api(self.member).post(
            "/api/v1/community/group/%d/join" % self.c.vip_group_id)
        self.assertEqual((r.status_code, r.json()["detail"]), (403, "share_vip_only"))
        self.assertEqual(SH.join_block(self.c.vip_group, self.member), "share_vip_only")
        self.assertEqual(SH.join_block(self.c.admin_group, self.member), "share_admin_only")
        SH.extend(self.member, 3)
        self.assertIsNone(SH.join_block(self.c.vip_group, self.member))

    def test_expiry_reminders_once_each_and_removal(self):
        now = timezone.now()
        SH.extend(self.member, 30, now=now)
        sent = []
        with mock.patch.object(SH, "_push", side_effect=lambda u, k, *a, **kw: sent.append(k)):
            day = lambda d: now + timedelta(days=d)  # noqa: E731
            SH.vip_sweep(day(26))                      # 4 days left: nothing
            self.assertEqual(sent, [])
            SH.vip_sweep(day(27.5))                    # 2.5 days left: 3-day reminder
            SH.vip_sweep(day(27.6))                    # again: not twice
            self.assertEqual(sent, ["share_vip_reminder"])
            SH.vip_sweep(day(29.2))                    # 0.8 day left: 1-day reminder
            SH.vip_sweep(day(29.5))
            self.assertEqual(sent, ["share_vip_reminder"] * 2)
            self.assertTrue(CircleGroupMember.objects.filter(
                group=self.vip_g, member=self.member, status="active").exists())
            SH.vip_sweep(day(30.01))                   # expired: removed once
            SH.vip_sweep(day(30.5))
            self.assertEqual(sent, ["share_vip_reminder"] * 2 + ["share_vip_ended"])
        self.assertFalse(CircleGroupMember.objects.filter(
            group=self.vip_g, member=self.member, status="active").exists())
        # the owner / team / bot (admins) are never swept out
        self.assertTrue(CircleGroupMember.objects.filter(
            group=self.vip_g, member=self.owner, status="active").exists())
        # a removed member gets no new VIP card
        self.hook("vip", _signal("vip", code="BEXIMCO"))
        msg = ShareCard.objects.get(kind="signal").message
        gm = CircleGroupMember.objects.get(group=self.vip_g, member=self.member)
        self.assertNotIn(str(gm.id), msg.per_recipient)

    def test_new_member_gets_pinned_card_resealed(self):
        late = self._keyed(_user("Late", "01711000030"))
        r = self.api(late).post("/api/v1/share/join", {"group": "public"}, format="json")
        self.assertEqual(r.status_code, 200)
        offer = ShareCard.objects.get(pk=self.c.offer_card_id)
        snap = self.open_card(offer.message, late)["card"]
        self.assertEqual(snap["kind"], "vip_offer")
        self.assertTrue(offer.message.pinned)

    def test_home_lists_groups(self):
        h = self.api(self.member).get("/api/v1/share/home").json()
        self.assertTrue(h["enabled"])
        self.assertEqual([g["key"] for g in h["groups"]], ["public", "vip"])
        h = self.api(self.owner).get("/api/v1/share/home").json()
        self.assertEqual([g["key"] for g in h["groups"]], ["public", "vip", "admin"])


class SetupTests(ShareBase):
    def test_setup_idempotent_and_owner_hidden_admin(self):
        from core import hidden_admins
        call_command("share_setup", "--owner", str(self.owner.id), stdout=StringIO())
        c = ShareConfig.objects.get(pk=1)
        self.assertEqual((c.public_group_id, c.vip_group_id, c.admin_group_id),
                         (self.c.public_group_id, self.c.vip_group_id, self.c.admin_group_id))
        self.assertEqual(ShareCard.objects.filter(kind="vip_offer").count(), 1)
        for g in (self.pub_g, self.vip_g, self.adm_g):
            self.assertIn(self.owner.id, hidden_admins.hidden_ids_for_circle_group(g.id))
            self.assertTrue(CircleGroupMember.objects.filter(
                group=g, member=self.owner, role="admin", status="active").exists())
            self.assertTrue(g.announcements_only)
        self.assertEqual(self.c.bot_user.name, SH.BOT_NAME)
        self.assertFalse(self.c.bot_user.has_usable_password())


class AppAskTests(ShareBase):
    """Lead 16 Dec (app helper's asks): lists hide Share groups while OFF,
    the pinned VIP card stays on the first page, act_url, push group id."""

    def test_lists_hide_share_groups_while_off_except_admins(self):
        ids = lambda u: {g["id"] for g in self.api(u).get("/api/v1/circle/groups")  # noqa: E731
                         .json()["results"]}
        self.assertIn(self.pub_g.id, ids(self.member))
        self.c.enabled = False
        self.c.save()
        self.assertNotIn(self.pub_g.id, ids(self.member))
        self.assertTrue({self.pub_g.id, self.vip_g.id, self.adm_g.id} <= ids(self.owner))
        coms = {c["id"] for c in self.api(self.member).get("/api/v1/communities")
                .json()["results"]}
        self.assertNotIn(self.c.community_id, coms)
        r = self.api(self.member).get("/api/v1/community/%d/groups" % self.c.community_id)
        if r.status_code == 200:
            flat = json.dumps(r.json())
            self.assertNotIn("Assisto Share Market Analysis", flat)

    def test_offer_card_kept_on_first_page(self):
        SH.reseal_new_members(self.c)
        self.c.refresh_from_db()
        old = self.c.offer_card.message
        for i in range(SH.OFFER_KEEP_WITHIN + 1):
            self.hook("public", _signal("public", code="C%d" % i))
        later = timezone.now() + timedelta(hours=7)
        msg = SH.refresh_offer(self.c, now=later)
        self.assertIsNotNone(msg)
        self.assertFalse(CircleMessage.objects.filter(pk=old.pk).exists())
        self.pub_g.refresh_from_db()
        self.assertIn(msg.id, self.pub_g.pinned_ids)
        self.assertNotIn(old.id, self.pub_g.pinned_ids)
        self.assertEqual(self.open_card(msg, self.member)["card_id"], self.c.offer_card_id)
        self.assertIsNone(SH.refresh_offer(self.c, now=later))   # not again at once

    def test_act_url_on_every_card(self):
        self.hook("public", _signal("public"))
        card = ShareCard.objects.get(kind="signal")
        d = SH.card_dict(card, self.member, "en")
        self.assertEqual(d["act_url"], "/api/v1/share/cards/%d/act" % card.id)

    def test_vip_pushes_carry_group(self):
        SH.extend(self.member, 2)
        got = []
        with mock.patch("core.push.safe_push",
                        side_effect=lambda *a, **k: got.append(k["data"])):
            SH.vip_sweep()
            SH.vip_sweep(timezone.now() + timedelta(days=3))
        self.assertEqual(got[0], {"route": "share_vip", "chat_kind": "group",
                                  "chat_id": self.vip_g.id, "group_id": self.vip_g.id})
        self.assertEqual(got[-1]["group_id"], self.pub_g.id)
