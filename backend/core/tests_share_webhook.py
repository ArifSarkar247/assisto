"""sharehook (22 Dec): Telegram = Assisto app. The A1-A6 envelope on the
existing Assisto Share receiver (core/share.py + core/share_v2.py).

Owner order 22 Dec "Finished means": a test reaches the admin group exactly
once; edit and delete work; a wrong signature is refused; a non-VIP user
cannot read VIP; one side down then back delivers without doubles."""
import base64
import hashlib
import hmac
import json
import time
from unittest import mock

from django.test import override_settings

from core import share as SH
from core import share_v2 as V2
from core.models import (CircleGroupMember, CircleMessage, ShareCard, ShareEvent,
                         ShareSeenSig)
from core.tests_share import PNG, ShareBase, _signal, _user

ONE = "one-url-secret-test"
SINGLE = override_settings(SHARE_WEBHOOK_SECRET=ONE)


def _raw(body):
    return json.dumps(body).encode("utf-8")


def _sign(secret, raw, ts=None):
    ts = str(int(ts if ts is not None else time.time()))
    sig = hmac.new(secret.encode(), ts.encode() + b"." + raw, hashlib.sha256).hexdigest()
    return {"HTTP_X_ASSISTO_SIGNATURE": "sha256=" + sig, "HTTP_X_ASSISTO_TIMESTAMP": ts}


def env(channel, event_id, version=1, action="create", kind="post", **extra):
    d = {"event_id": event_id, "version": version, "action": action, "kind": kind,
         "channel": channel, "tier": channel.upper(), "sent_at": "2026-12-22T09:30:00Z",
         "text": {"bn": "বাংলা লেখা %s v%d" % (event_id, version),
                  "en": "English text %s v%d" % (event_id, version)},
         "disclaimer": "Not investment advice."}
    d.update(extra)
    return d


def sig_env(channel, event_id, version=1, action="create", status="open", **extra):
    return env(channel, event_id, version, action, kind="signal", event="new_signal",
               signal={"code": "GP", "name": "Grameenphone", "buy_zone_low": 310,
                       "buy_zone_high": 315, "stop_loss": 300, "targets": [330, 340],
                       "take_profit": 330, "score": 87,
                       "reason": {"bn": "ভলিউম বেড়েছে", "en": "Volume up"},
                       "status": status,
                       "chart_url": "https://shareassisto.halaladz.com/chart/GP"},
               **extra)


@SINGLE
class WebhookBase(ShareBase):
    def post1(self, body, secret=ONE, ts=None, channel=None, raw=None, hdr=None):
        """POST to the single URL /api/v1/share/webhook."""
        raw = raw if raw is not None else _raw(body)
        h = hdr if hdr is not None else _sign(secret, raw, ts)
        h = dict(h, HTTP_X_ASSISTO_CHANNEL=channel or body.get("channel", ""))
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post("/api/v1/share/webhook", data=raw,
                                    content_type="application/json", **h), h

    def send(self, body, **kw):
        r, _h = self.post1(body, **kw)
        self.assertEqual(r.status_code, 200, r.content)
        return r.json()

    def cards(self, **kw):
        return ShareCard.objects.exclude(kind="vip_offer").filter(**kw)

    def bot_msgs(self, group):
        return CircleMessage.objects.filter(group=group, content_type="card").exclude(
            client_msg_id__startswith="share-%d-" % self.c.offer_card_id)

    def vip_user(self, name="Vip", phone="01711000011"):
        u = self._keyed(_user(name, phone))
        SH.extend(u, 30)
        return u


class SignatureTests(WebhookBase):
    def test_good_signature_accepted_once_admin_test(self):
        """A test from Share reaches the ADMIN group exactly once (even while
        the switch is OFF) and Owner Admin still sees "test received"."""
        self.c.enabled = False
        self.c.save()
        body = env("admin", "test-1", kind="test")
        j = self.send(body)
        self.assertFalse(j["duplicate"])
        ev = ShareEvent.objects.get()
        self.assertEqual((ev.event_id, ev.version, ev.kind, ev.state), ("test-1", 1, "test", "test"))
        self.assertEqual(self.bot_msgs(self.adm_g).count(), 1)
        snap = self.open_card(self.bot_msgs(self.adm_g).get(), self.owner)["card"]
        self.assertIn("test-1", snap["text"])
        # Share retries the same event (new ts = new signature): one post
        j = self.send(body)
        self.assertTrue(j["duplicate"])
        self.assertEqual(self.bot_msgs(self.adm_g).count(), 1)
        self.assertEqual(ShareEvent.objects.count(), 1)

    def test_wrong_signature_401(self):
        r, _ = self.post1(env("admin", "x"), secret="wrong")
        self.assertEqual((r.status_code, r.json()["reason"]), (401, "bad_signature"))
        self.assertFalse(ShareEvent.objects.exists())

    def test_body_changed_after_signing_401(self):
        raw = _raw(env("admin", "x"))
        hdr = _sign(ONE, raw)
        r, _ = self.post1(env("admin", "x"), raw=raw.replace(b"x", b"y"), hdr=hdr)
        self.assertEqual(r.status_code, 401)

    def test_stale_ts_401(self):
        r, _ = self.post1(env("admin", "x"), ts=time.time() - 301)
        self.assertEqual((r.status_code, r.json()["reason"]), (401, "stale"))
        r, _ = self.post1(env("admin", "x"), ts=time.time() + 301)
        self.assertEqual(r.status_code, 401)
        self.assertFalse(ShareEvent.objects.exists())

    def test_replayed_signature_refused(self):
        body = env("admin", "rp-1", kind="test")
        r1, hdr = self.post1(body)
        self.assertEqual(r1.status_code, 200)
        r2, _ = self.post1(body, hdr=hdr)       # the exact same bytes + signature
        self.assertEqual(r2.status_code, 200)
        self.assertTrue(r2.json()["replay"])
        self.assertTrue(r2.json()["duplicate"])
        self.assertEqual(ShareEvent.objects.count(), 1)
        self.assertEqual(ShareSeenSig.objects.count(), 1)

    def test_failed_store_then_same_signed_retry_posts_once(self):
        """A delivery that crashed before it was stored is NOT a replay: the
        retry with the same signed bytes is stored and posted exactly once."""
        body = env("admin", "crash-1", kind="test")
        raw = _raw(body)
        hdr = _sign(ONE, raw)
        real = ShareEvent.objects.create
        calls = []

        def flaky(**kw):
            calls.append(1)
            if len(calls) == 1:
                raise RuntimeError("db down")
            return real(**kw)
        with mock.patch.object(ShareEvent.objects, "create", side_effect=flaky):
            with self.assertRaises(RuntimeError):
                self.post1(body, raw=raw, hdr=hdr)
        self.assertFalse(ShareEvent.objects.exists())
        self.assertFalse(ShareSeenSig.objects.exists())
        r, _ = self.post1(body, raw=raw, hdr=hdr)      # Share's retry, same bytes
        self.assertEqual(r.status_code, 200, r.content)
        self.assertFalse(r.json()["duplicate"])
        self.assertEqual(ShareEvent.objects.count(), 1)
        self.assertEqual(self.bot_msgs(self.adm_g).count(), 1)
        r, _ = self.post1(body, raw=raw, hdr=hdr)      # now it is a replay
        self.assertTrue(r.json()["replay"])
        self.assertEqual(self.bot_msgs(self.adm_g).count(), 1)

    def test_channel_header_must_match_body(self):
        r, _ = self.post1(env("vip", "c-1"), channel="admin")
        self.assertEqual((r.status_code, r.json()["reason"]), (400, "channel_mismatch"))
        r, _ = self.post1(env("free", "c-2"), channel="free")
        self.assertEqual((r.status_code, r.json()["reason"]), (400, "unknown_channel"))
        self.assertFalse(ShareEvent.objects.exists())

    @override_settings(SHARE_WEBHOOK_SECRET="", SHARE_SECRET_VIP="", SHARE_SECRET_PUBLIC="",
                       SHARE_SECRET_ADMIN="")
    def test_503_when_secret_unset(self):
        r, _ = self.post1(env("admin", "x"), secret="anything")
        self.assertEqual((r.status_code, r.json()["reason"]), (503, "not_configured"))
        self.assertFalse(ShareEvent.objects.exists())

    @override_settings(SHARE_SECRET_ADMIN="")
    def test_per_channel_url_falls_back_to_shared_secret(self):
        r = self.hook("admin", env("admin", "fb-1", kind="test"), secret=ONE)
        self.assertEqual(r.status_code, 200, r.content)
        # and the per-channel URL still takes its own secret where set
        r = self.hook("vip", env("vip", "fb-2"))
        self.assertEqual(r.status_code, 200, r.content)

    def test_bad_envelope_400(self):
        for bad, why in ((dict(version=0), "bad_version"), (dict(action="zap"), "bad_action"),
                         (dict(event_id="x" * 81), "bad_event_id")):
            r, _ = self.post1(dict(env("admin", "b"), **bad))
            self.assertEqual((r.status_code, r.json()["reason"]), (400, why))
        r, _ = self.post1(env("admin", "u", kind="signal_update"))
        self.assertEqual(r.json()["reason"], "parent_required")


class CurrentContractTests(WebhookBase):
    def test_current_contract_test_event_admin(self):
        """Today's Share (no event_id): event=test on the admin channel."""
        body = {"event": "test", "channel": "admin", "tier": "ADMIN", "ref": "test:9f3a1c",
                "sent_at": "2026-12-22T09:30:00Z", "message": "TEST event from Assisto Share.",
                "disclaimer": "Not investment advice."}
        self.send(body)
        ev = ShareEvent.objects.get()
        self.assertEqual((ev.event_id, ev.state), ("test:test:9f3a1c:admin", "test"))
        self.assertEqual(self.bot_msgs(self.adm_g).count(), 1)
        self.assertTrue(self.send(body)["duplicate"])
        self.assertEqual(self.bot_msgs(self.adm_g).count(), 1)

    def test_current_contract_signal_vip_derives_event_id(self):
        vip = self.vip_user()
        self.send(_signal("vip"))
        ev = ShareEvent.objects.get()
        self.assertEqual(ev.event_id, "new_signal:GP:2026-12-16:vip")
        self.assertEqual(ev.kind, "")
        self.assertEqual(self.bot_msgs(self.vip_g).count(), 1)
        self.assertEqual(self.open_card(self.bot_msgs(self.vip_g).get(), vip)["card"]["kind"],
                         "signal")
        self.assertTrue(self.send(_signal("vip"))["duplicate"])

    def test_test_to_public_never_posted(self):
        self.send(env("public", "t-pub", kind="test"))
        self.assertEqual(ShareEvent.objects.get().state, "test")
        self.assertEqual(self.cards().count(), 0)


class VersionTests(WebhookBase):
    def test_same_event_twice_one_post(self):
        self.send(env("public", "p-1"))
        self.assertTrue(self.send(env("public", "p-1"))["duplicate"])
        self.assertEqual(self.cards(event_key="p-1").count(), 1)
        self.assertEqual(self.bot_msgs(self.pub_g).count(), 1)

    def test_v2_edit_updates_same_card_v1_late_ignored(self):
        pushes = []
        with mock.patch("core.push.is_available", return_value=True), \
                mock.patch("core.push.safe_push",
                           side_effect=lambda u, *a, **k: pushes.append(u.id) or True):
            self.send(sig_env("public", "s-1"))
            self.assertEqual(pushes.count(self.member.id), 1)
            msg = self.bot_msgs(self.pub_g).get()
            self.assertIsNone(msg.edited_at)
            body = sig_env("public", "s-1", version=3, action="edit")
            body["signal"]["stop_loss"] = 305
            self.send(body)
            # v2 (never seen) delivered late, after v3: ignored, logged
            late = sig_env("public", "s-1", version=2, action="edit")
            late["signal"]["stop_loss"] = 299
            self.assertFalse(self.send(late)["duplicate"])
            # v1 re-delivered (Share retry): the stored (event_id, version) -> duplicate
            self.assertTrue(self.send(dict(sig_env("public", "s-1"),
                                           sent_at="2026-12-22T09:31:00Z"))["duplicate"])
        self.assertEqual(pushes.count(self.member.id), 1)          # no push for edits
        self.assertEqual(self.bot_msgs(self.pub_g).count(), 1)      # the same message
        msg.refresh_from_db()
        self.assertIsNotNone(msg.edited_at)
        card = self.cards(event_key="s-1").get()
        self.assertEqual(card.version, 3)
        snap = self.open_card(msg, self.member)["card"]
        self.assertEqual(snap["signal"]["stop_loss"], 305.0)
        self.assertEqual(snap["state_url"], "/api/v1/share/cards/%d" % card.id)
        self.assertEqual(snap["signal"]["targets"], [330.0, 340.0])
        self.assertEqual(snap["actions"][0]["url"], "https://shareassisto.halaladz.com/chart/GP")
        fresh = self.api(self.member).get("/api/v1/share/cards/%d" % card.id).json()["card"]
        self.assertEqual(fresh["signal"]["stop_loss"], 305.0)
        self.assertEqual(fresh["levels"]["entry"], 312.5)            # buy-zone middle
        states = dict(ShareEvent.objects.values_list("version", "error"))
        self.assertEqual(list(ShareEvent.objects.filter(state="ignored", error="old_version")
                              .values_list("version", flat=True)), [2])
        self.assertEqual(states[3], "edited")
        self.assertEqual(ShareEvent.objects.filter(event_id="s-1").count(), 3)

    def test_edit_arriving_first_posts_once(self):
        self.send(env("public", "e-1", version=3, action="edit"))
        self.send(env("public", "e-1", version=1))
        self.send(env("public", "e-1", version=2, action="edit"))
        self.assertEqual(self.bot_msgs(self.pub_g).count(), 1)
        self.assertEqual(self.cards(event_key="e-1").get().version, 3)
        snap = self.open_card(self.bot_msgs(self.pub_g).get(), self.member)["card"]
        self.assertIn("v3", snap["text"])

    def test_delete_hides(self):
        self.send(env("public", "d-1", kind="news"))
        card = self.cards(event_key="d-1").get()
        msg = card.message
        self.send(env("public", "d-1", version=2, action="delete", kind="news"))
        msg.refresh_from_db()
        card.refresh_from_db()
        self.assertTrue(card.deleted)
        self.assertEqual(msg.deleted, "everyone")
        self.assertEqual((msg.ciphertext, msg.per_recipient), ("", None))
        st = self.api(self.member).get("/api/v1/share/cards/%d" % card.id).json()["card"]
        self.assertTrue(st["hidden"])
        listed = self.api(self.member).get(
            "/api/v1/circle/groups/%d/messages" % self.pub_g.id).json()["results"]
        row = [x for x in listed if x["id"] == msg.id][0]
        self.assertEqual((row["deleted"], row["ciphertext"]), ("everyone", ""))
        # a later edit of a deleted post never brings it back
        self.send(env("public", "d-1", version=3, action="edit", kind="news"))
        card.refresh_from_db()
        self.assertTrue(card.deleted)
        self.assertEqual(self.bot_msgs(self.pub_g).exclude(deleted="everyone").count(), 0)

    def test_delete_before_create_never_posts(self):
        self.send(env("public", "dc-1", version=2, action="delete"))
        self.send(env("public", "dc-1", version=1))
        self.assertEqual(self.bot_msgs(self.pub_g).count(), 0)
        self.assertTrue(self.cards(event_key="dc-1").get().deleted)

    def test_image_base64_and_url(self):
        b64 = base64.b64encode(PNG).decode()
        self.send(env("public", "im-1", kind="brief",
                      image={"format": "png", "encoding": "base64", "data": b64}))
        card = self.cards(event_key="im-1").get()
        self.assertEqual(bytes(card.image), PNG)
        self.assertNotIn("data", ShareEvent.objects.get(event_id="im-1").payload["image"])
        with mock.patch.object(V2, "fetch_image", return_value=PNG) as f:
            self.send(env("public", "im-2", kind="news",
                          image_url="https://shareassisto.halaladz.com/img/a.png"))
        f.assert_called_once()
        self.assertEqual(bytes(self.cards(event_key="im-2").get().image), PNG)

    def test_image_url_rules(self):
        ok = V2.image_host_ok
        self.assertTrue(ok("https://shareassisto.halaladz.com/x.png"))
        for bad in ("http://shareassisto.halaladz.com/x.png", "https://evil.com/x.png",
                    "https://shareassisto.halaladz.com.evil.com/x.png",
                    "https://user:pw@shareassisto.halaladz.com/x.png",
                    "https://127.0.0.1/x.png", "file:///etc/passwd", ""):
            self.assertFalse(ok(bad), bad)
            self.assertIsNone(V2.fetch_image(bad))

        class R:
            status = 200
            headers = {}

            def __init__(self, b):
                self.b = b

            def read(self, n):
                return self.b[:n]

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

        class Op:
            def __init__(self, b):
                self.b = b

            def open(self, req, timeout=None):
                return R(self.b)
        url = "https://shareassisto.halaladz.com/x.png"
        self.assertEqual(V2.fetch_image(url, opener=Op(PNG)), PNG)
        self.assertIsNone(V2.fetch_image(url, opener=Op(b"<html>")))
        self.assertIsNone(V2.fetch_image(url, opener=Op(PNG + b"\0" * V2.MAX_IMAGE)))


class UpdateTests(WebhookBase):
    def upd(self, eid, parent, version=1, action="create", typ="tp", level=1):
        return env("vip", eid, version, action, kind="signal_update",
                   parent_event_id=parent, signal={"code": "GP"},
                   update={"type": typ, "level": level, "price": 330, "net_return": 0.06,
                           "at": "2026-12-22T10:00:00Z"},
                   text={"bn": "টার্গেট ১ ছুঁয়েছে", "en": "Target 1 hit"})

    def test_signal_update_changes_parent_and_replies(self):
        vip = self.vip_user()
        self.send(sig_env("vip", "sg-1"))
        parent = self.cards(event_key="sg-1").get()
        self.send(self.upd("up-1", "sg-1"))
        parent.refresh_from_db()
        self.assertEqual(parent.data["status"], "tp1_hit")
        self.assertEqual(len(parent.data["updates"]), 1)
        child = self.cards(event_key="up-1").get()
        # never a reply_to (app 10422 would quote the card's raw JSON); the
        # link is parent_card_id in the reply card
        self.assertIsNone(child.message.reply_to_id)
        self.assertEqual(child.data["parent_card_id"], parent.id)
        psnap = self.open_card(parent.message, vip)["card"]
        self.assertEqual(psnap["signal"]["status"], "tp1_hit")
        self.assertEqual(len(psnap["signal"]["updates"]), 1)
        # the sealed copy is in the reader's language (vip's account is bn);
        # the fresh card follows the app language (Accept-Language en)
        self.assertEqual(vip.language, "bn")
        self.assertEqual(self.open_card(child.message, vip)["card"]["text"], "টার্গেট ১ ছুঁয়েছে")
        self.assertEqual(self.api(vip).get("/api/v1/share/cards/%d" % child.id)
                         .json()["card"]["text"], "Target 1 hit")
        # the update is deleted: the reply goes, the parent forgets it
        self.send(self.upd("up-1", "sg-1", version=2, action="delete"))
        parent.refresh_from_db()
        self.assertEqual(parent.data["updates"], [])

    def test_signal_card_v11_fields_and_lines_bn_en(self):
        """contract §11: levels.buy_zone_*, levels.targets(+_hit), score, line
        roles, status badge, https chart link — with every fact also sent as
        a text line in the reader's language."""
        vip = self.vip_user()
        self.send(sig_env("vip", "sg-11"))
        self.send(self.upd("up-11", "sg-11"))
        parent = self.cards(event_key="sg-11").get()
        child = self.cards(event_key="up-11").get()
        en = self.api(vip).get("/api/v1/share/cards/%d" % parent.id).json()["card"]
        bnc = self.api(vip)
        bnc.credentials(HTTP_ACCEPT_LANGUAGE="bn")
        bn = bnc.get("/api/v1/share/cards/%d" % parent.id).json()["card"]
        for c in (en, bn):
            lv = c["levels"]
            self.assertEqual((lv["buy_zone_low"], lv["buy_zone_high"]), (310.0, 315.0))
            self.assertEqual(lv["targets"], [330.0, 340.0])
            self.assertEqual(lv["targets_hit"], 1)
            self.assertEqual(lv["target"], 330.0)
            self.assertEqual(lv["entry"], 312.5)
            self.assertEqual(c["score"], 87.0)
            self.assertEqual(c["badge"]["tone"], "good")
            self.assertEqual(c["actions"][0]["type"], "link")
            self.assertTrue(c["actions"][0]["url"].startswith("https://shareassisto.halaladz.com/"))
            roles = [ln.get("role") for ln in c["lines"]]
            for r in ("zone", "targets", "score", "reason"):
                self.assertIn(r, roles)
            self.assertEqual(roles.count("targets"), 2)
        en_t = [ln["text"] for ln in en["lines"]]
        bn_t = [ln["text"] for ln in bn["lines"]]
        self.assertIn("Buy zone ৳310–315", en_t)
        self.assertIn("Target 1: ৳330 ✓", en_t)
        self.assertIn("Target 2: ৳340", en_t)
        self.assertIn("Score 87/100", en_t)
        self.assertIn("Reason: Volume up", en_t)
        self.assertIn("কেনার জোন ৳310–315", bn_t)
        self.assertIn("টার্গেট ১: ৳330 ✓", bn_t)
        self.assertIn("টার্গেট ২: ৳340", bn_t)
        self.assertIn("স্কোর 87/100", bn_t)
        self.assertIn("কারণ: ভলিউম বেড়েছে", bn_t)
        self.assertEqual(en["badge"]["text"], "Target 1 hit")
        # the reply: no reply_to, linked by parent_card_id
        self.assertIsNone(child.message.reply_to_id)
        cj = self.api(vip).get("/api/v1/share/cards/%d" % child.id).json()["card"]
        self.assertEqual(cj["parent_card_id"], parent.id)
        # a non-https chart url is never sent
        self.send(dict(sig_env("vip", "sg-12"), signal=dict(
            sig_env("vip", "x")["signal"], chart_url="http://shareassisto.halaladz.com/c")))
        c12 = self.cards(event_key="sg-12").get()
        j = self.api(vip).get("/api/v1/share/cards/%d" % c12.id).json()["card"]
        self.assertEqual(j["actions"], [])

    def test_update_before_parent_waits_then_applies(self):
        self.send(self.upd("up-9", "sg-9"))
        ev = ShareEvent.objects.get(event_id="up-9")
        self.assertEqual((ev.state, ev.error), ("waiting", "parent_missing"))
        self.assertEqual(self.cards().count(), 0)
        self.send(sig_env("vip", "sg-9"))
        ev.refresh_from_db()
        self.assertEqual(ev.state, "done")
        parent = self.cards(event_key="sg-9").get()
        self.assertEqual(parent.data["status"], "tp1_hit")
        child = self.cards(event_key="up-9").get()
        # never a reply_to (app 10422 would quote the card's raw JSON); the
        # link is parent_card_id in the reply card
        self.assertIsNone(child.message.reply_to_id)
        self.assertEqual(child.data["parent_card_id"], parent.id)
        self.assertEqual(self.bot_msgs(self.vip_g).count(), 2)

    def test_waiting_update_requeued_by_tick(self):
        self.send(self.upd("up-7", "sg-7"))
        self.assertEqual(V2.requeue_waiting(), 0)          # parent still missing
        ShareCard.objects.create(kind="signal", channel="vip", group=self.vip_g,
                                 event_key="sg-7", version=1, data={"v2": True})
        self.assertEqual(V2.requeue_waiting(), 1)
        self.assertEqual(ShareEvent.objects.get(event_id="up-7").state, "queued")


class AccessTests(WebhookBase):
    """Server-side: a non-VIP user cannot read, search or get a push for VIP
    or admin posts; a public member reads public posts."""

    def test_non_vip_cannot_read_search_or_get_push(self):
        vip = self.vip_user()
        pushes = []
        with mock.patch("core.push.is_available", return_value=True), \
                mock.patch("core.push.safe_push",
                           side_effect=lambda u, *a, **k: pushes.append(u.id) or True):
            self.send(sig_env("vip", "acc-v", image={"format": "png", "encoding": "base64",
                                                     "data": base64.b64encode(PNG).decode()}))
            self.send(env("admin", "acc-a", kind="test"))
        vcard = self.cards(event_key="acc-v").get()
        acard = self.cards(event_key="acc-a").get()
        # push: the VIP member yes, the public-only member never
        self.assertIn(vip.id, pushes)
        self.assertNotIn(self.member.id, pushes)
        # no sealed copy for the non-member (the server cannot decrypt either)
        for card in (vcard, acard):
            mids = set(CircleGroupMember.objects.filter(
                group=card.group, member=self.member).values_list("id", flat=True))
            self.assertFalse(mids & set(int(k) for k in card.message.per_recipient))
        api = self.api(self.member)
        for g in (self.vip_g, self.adm_g):
            self.assertEqual(api.get("/api/v1/circle/groups/%d/messages" % g.id).status_code,
                             404)
        for card in (vcard, acard):
            self.assertEqual(api.get("/api/v1/share/cards/%d" % card.id).status_code, 404)
            self.assertEqual(api.get("/api/v1/share/cards/%d/image" % card.id).status_code,
                             404)
            self.assertEqual(api.post("/api/v1/share/cards/%d/act" % card.id,
                                      {"action": "approve"}, format="json").status_code, 404)
        # joining is refused on the server (VIP only by buying; admin by Owner Admin)
        for cg in (self.c.vip_group, self.c.admin_group):
            r = api.post("/api/v1/community/group/%d/join" % cg.id, {}, format="json")
            self.assertEqual(r.status_code, 403, r.content)
        # "search": the admin community and its groups are not listed for him
        self.assertEqual(api.get("/api/v1/community/%d/groups" % self.c.admin_community_id)
                         .status_code, 404)
        home = api.get("/api/v1/share/home").json()
        self.assertNotIn("admin", [g["key"] for g in home["groups"]])
        # the VIP member reads it
        vapi = self.api(vip)
        self.assertEqual(vapi.get("/api/v1/share/cards/%d" % vcard.id).status_code, 200)
        self.assertEqual(vapi.get("/api/v1/circle/groups/%d/messages" % self.vip_g.id)
                         .status_code, 200)
        self.assertEqual(vapi.get("/api/v1/share/cards/%d" % acard.id).status_code, 404)

    def test_vip_expired_loses_access_and_push(self):
        vip = self.vip_user()
        from django.utils import timezone
        from core.models import ShareVip
        ShareVip.objects.filter(user=vip).update(expires_at=timezone.now())
        SH.vip_sweep()
        pushes = []
        with mock.patch("core.push.is_available", return_value=True), \
                mock.patch("core.push.safe_push",
                           side_effect=lambda u, *a, **k: pushes.append(u.id) or True):
            self.send(sig_env("vip", "exp-1"))
        self.assertNotIn(vip.id, pushes)
        card = self.cards(event_key="exp-1").get()
        self.assertEqual(self.api(vip).get("/api/v1/share/cards/%d" % card.id).status_code, 404)

    def test_public_member_reads_public(self):
        self.send(env("public", "pub-1", kind="brief"))
        card = self.cards(event_key="pub-1").get()
        api = self.api(self.member)
        r = api.get("/api/v1/share/cards/%d" % card.id)
        self.assertEqual(r.status_code, 200)
        self.assertIn("pub-1", r.json()["card"]["text"])
        self.assertEqual(api.get("/api/v1/circle/groups/%d/messages" % self.pub_g.id)
                         .status_code, 200)
        self.assertIn("pub-1", self.open_card(card.message, self.member)["card"]["text"])

    def test_public_off_until_owner_switches_on(self):
        self.c.enabled = False
        self.c.save()
        self.send(env("public", "off-1"))
        self.send(env("vip", "off-2"))
        self.assertEqual(set(ShareEvent.objects.values_list("state", flat=True)), {"off"})
        self.assertEqual(self.cards().count(), 0)
