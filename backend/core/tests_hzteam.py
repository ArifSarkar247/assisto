"""hzteam (owner order 6 Dec): managed official profile (account switch),
HalalAdz publisher instant join, "HalalAdz Help" bot (one group only),
bin/set-secret. The HalalAdz HTTP call is ALWAYS mocked. Sample data only."""
import hashlib
import hmac
import base64
import json
import os
import subprocess
import sys
import tempfile
import uuid
from datetime import timedelta
from pathlib import Path
from unittest import mock

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey
from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from core import channels_service as CS
from core import device_sessions as DS
from core import halaladz as HZ
from core import halaladz_bot as B
from core import managed_profiles as MP
from core.models import (CircleGroupMember, CircleMessage, Community, CommunityGroup,
                         CommunityJoinRequest, CommunityMember, DeviceSession,
                         HalalAdzBotQuestion, HalalAdzLink, HalalAdzOfficial,
                         ManagedProfileManager, ManagedSwitchLog, SupportMessage, User)

V = "/api/v1"
SECRET = "dummy-test-secret-not-real"
SUPPORT = "dummy-support-secret-not-real-x"
ON = override_settings(HALALADZ_SHARED_SECRET=SECRET, HALALADZ_API_BASE="https://hz.invalid")
BOT_ON = override_settings(HALALADZ_SHARED_SECRET=SECRET, HALALADZ_SUPPORT_SECRET=SUPPORT,
                           HALALADZ_API_BASE="https://hz.invalid", HALALADZ_BOT_SYNC=True)


def mk(phone, name, **kw):
    return User.objects.create_user(name=name, phone=phone, password="pw12345!",
                                    language="bn", **kw)


def tok(raw):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION="Token %s" % raw, HTTP_ACCEPT_LANGUAGE="en")
    return c


def cl(u):
    c = APIClient()
    c.force_authenticate(u)
    return c


def official_community(owner):
    c = Community.objects.create(creator=owner, name="Sample Publisher Community",
                                 invite_code="sampxe23ab")
    ann = CommunityGroup.objects.create(community=c, creator=owner, kind="announcements",
                                        name="Announcements", announcements_only=True)
    help_g = CommunityGroup.objects.create(community=c, creator=owner, kind="topic",
                                           name="Help and questions", join_mode="request")
    tips = CommunityGroup.objects.create(community=c, creator=owner, kind="topic",
                                         name="Earning tips", join_mode="request")
    for g in (ann, help_g, tips):
        CommunityMember.objects.create(community=c, group=g, member=owner, role="admin")
        CS.ensure_circle_group(g)
    HalalAdzOfficial.objects.update_or_create(pk=1, defaults={"owner": owner,
                                                              "community": c})
    return c, ann, help_g, tips


# ------------------------------------------------------------------ A
class ManagedSwitchTests(TestCase):
    def setUp(self):
        cache.clear()
        self.team = mk("01710000101", "Sample Team")
        self.boss = mk("01710000102", "Sample Owner")
        self.other = mk("01710000103", "Someone Else")
        self.root = mk("01710000104", "Root", is_superuser=True, is_staff=True)
        ManagedProfileManager.objects.create(profile=self.team, manager=self.boss)
        raw, _ = DS.create(self.boss)
        self.boss_c = tok(raw)

    def _switch(self):
        r = self.boss_c.post("%s/managed/switch" % V, {"profile_id": self.team.id},
                             format="json")
        self.assertEqual(r.status_code, 200, r.content)
        return r.json()

    def test_profiles_list_and_switch_acts_as_profile(self):
        r = self.boss_c.get("%s/managed/profiles" % V)
        self.assertEqual([p["id"] for p in r.json()["profiles"]], [self.team.id])
        self.assertIsNone(r.json()["active"])
        j = self._switch()
        self.assertEqual(j["user"]["id"], self.team.id)
        self.assertEqual(j["ttl_s"], 4 * 3600)
        team_c = tok(j["token"])
        me = team_c.get("%s/me" % V)
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.json()["id"], self.team.id)
        act = team_c.get("%s/managed/profiles" % V).json()["active"]
        self.assertEqual(act["profile"]["id"], self.team.id)
        # the reply never names the personal account behind the switch
        self.assertNotIn("Sample Owner", json.dumps(act))
        log = ManagedSwitchLog.objects.get(action="switch")
        self.assertEqual((log.profile_id, log.manager_id), (self.team.id, self.boss.id))

    def test_not_a_manager_and_no_chain_and_legacy_token(self):
        raw, _ = DS.create(self.other)
        r = tok(raw).post("%s/managed/switch" % V, {"profile_id": self.team.id},
                          format="json")
        self.assertEqual(r.status_code, 404)
        self.assertTrue(ManagedSwitchLog.objects.filter(action="denied").exists())
        team_c = tok(self._switch()["token"])
        r = team_c.post("%s/managed/switch" % V, {"profile_id": self.team.id},
                        format="json")
        self.assertEqual(r.status_code, 403)      # no switch chains
        r = cl(self.boss).post("%s/managed/switch" % V, {"profile_id": self.team.id},
                               format="json")
        self.assertEqual(r.status_code, 403)      # needs a per-device session

    def test_managed_session_cannot_touch_security_money_push(self):
        team_c = tok(self._switch()["token"])
        for path in ("account/delete/request", "auth/set-password", "payments/checkout",
                     "credits/topup", "devices/register", "halaladz/link",
                     "owner/managed-managers"):
            r = team_c.post("%s/%s" % (V, path), {}, format="json")
            self.assertEqual(r.status_code, 403, path)
        self.assertTrue(MP.denied_path("/api/v1/account/security/email"))
        self.assertFalse(MP.denied_path("/api/v1/community/2/groups"))

    def test_back_revokes_and_expiry(self):
        j = self._switch()
        team_c = tok(j["token"])
        r = team_c.post("%s/managed/back" % V, {}, format="json")
        self.assertEqual(r.json(), {"ok": True, "was_managed": True})
        self.assertEqual(team_c.get("%s/me" % V).status_code, 401)
        self.assertEqual(self.boss_c.get("%s/me" % V).json()["id"], self.boss.id)
        j = self._switch()
        s = DeviceSession.objects.filter(user=self.team, revoked_at__isnull=True).get()
        DeviceSession.objects.filter(pk=s.pk).update(
            created_at=timezone.now() - MP.TTL - timedelta(minutes=1))
        self.assertEqual(tok(j["token"]).get("%s/me" % V).status_code, 401)
        s.refresh_from_db()
        self.assertEqual(s.revoke_reason, "managed_expired")

    def test_owner_admin_manages_the_list(self):
        root_raw, _ = DS.create(self.root)
        rc = tok(root_raw)
        r = rc.post("%s/owner/managed-managers" % V,
                    {"profile_id": str(self.team.id), "manager": str(self.other.id)},
                    format="json")
        self.assertEqual(r.status_code, 201, r.content)
        rows = rc.get("%s/owner/managed-managers" % V).json()["rows"]
        self.assertEqual(len(rows), 2)
        live = self._switch()
        row = ManagedProfileManager.objects.get(manager=self.boss)
        r = rc.post("%s/owner/managed-managers/%d/remove" % (V, row.id), {}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(tok(live["token"]).get("%s/me" % V).status_code, 401)
        self.assertEqual(self.boss_c.get("%s/owner/managed-managers" % V).status_code, 404)


# ------------------------------------------------------------------ B
@ON
class PublisherJoinTests(TestCase):
    def setUp(self):
        cache.clear()
        self.team = mk("01710000201", "Sample Team")
        self.c, self.ann, self.help, self.tips = official_community(self.team)
        self.pub = mk("01710000202", "Sample Publisher")
        self.adv = mk("01710000203", "Sample Advertiser")
        HalalAdzLink.objects.create(user=self.pub, hz_account_id="hz-1", is_publisher=True)
        HalalAdzLink.objects.create(user=self.adv, hz_account_id="hz-2")

    def test_parse_publisher_shapes(self):
        P = HZ.parse_publisher
        self.assertTrue(P({"account_type": "publisher"}))
        self.assertTrue(P({"role": "Publisher"}))
        self.assertTrue(P({"data": {"type": "publisher"}}))
        self.assertTrue(P({"is_publisher": True}))
        self.assertTrue(P({"account": {"account_role": ["advertiser", "publisher"]}}))
        self.assertFalse(P({"account_type": "advertiser"}))
        self.assertFalse(P({"hz_account_id": "x"}))
        self.assertFalse(P({"is_publisher": False}))

    def test_link_stores_publisher_flag(self):
        u = mk("01710000204", "New Pub")
        with mock.patch.object(HZ, "_post", return_value=(
                200, {"hz_account_id": "hz-9", "account_type": "publisher"})):
            r = cl(u).post("%s/halaladz/link" % V, {"code": "ab12cd34"}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertTrue(HalalAdzLink.objects.get(user=u).is_publisher)
        self.assertTrue(r.json()["account"]["is_publisher"])

    def test_join_by_link_publisher_instant_other_requests(self):
        r = cl(self.pub).post("%s/communities/join" % V, {"code": "sampxe23ab"},
                              format="json")
        self.assertEqual(r.json()["state"], "member", r.content)
        self.assertTrue(CircleGroupMember.objects.filter(
            group=self.ann.circle_group, member=self.pub, status="active").exists())
        r = cl(self.adv).post("%s/communities/join" % V, {"code": "sampxe23ab"},
                              format="json")
        self.assertEqual(r.json()["state"], "requested")
        self.assertTrue(CommunityJoinRequest.objects.filter(requester=self.adv,
                                                            state="pending").exists())

    def test_in_app_group_join(self):
        r = cl(self.pub).post("%s/community/group/%d/join" % (V, self.tips.id), {},
                              format="json")
        self.assertEqual(r.json()["action"], "joined", r.content)
        self.assertTrue(CommunityMember.objects.filter(group=self.ann, member=self.pub,
                                                       status="active").exists())
        CommunityMember.objects.create(community=self.c, group=self.ann, member=self.adv)
        r = cl(self.adv).post("%s/community/group/%d/join" % (V, self.tips.id), {},
                              format="json")
        self.assertEqual(r.json()["action"], "requested", r.content)
        v = cl(self.pub).get("%s/community/%d/groups" % (V, self.c.id)).json()
        self.assertTrue(v["community"]["instant_join"])

    def test_other_communities_unchanged(self):
        other = Community.objects.create(creator=self.team, name="Other", invite_code="thrw23abcd")
        CommunityGroup.objects.create(community=other, creator=self.team,
                                      kind="announcements", name="A")
        r = cl(self.pub).post("%s/communities/join" % V, {"code": "thrw23abcd"},
                              format="json")
        self.assertEqual(r.json()["state"], "requested")


# ------------------------------------------------------------------ C
def phone_key():
    k = X25519PrivateKey.generate()
    pub = k.public_key().public_bytes(serialization.Encoding.Raw,
                                      serialization.PublicFormat.Raw)
    return k, pub


def phone_seal(k, pub, peer_pub, text):
    key = B._pair_key(k, pub, peer_pub)
    nonce = os.urandom(12)
    ct = ChaCha20Poly1305(key).encrypt(nonce, text.encode(), B.key_id_of(pub).encode())
    return {"ciphertext": base64.b64encode(ct).decode(),
            "nonce": base64.b64encode(nonce).decode()}


def phone_open(k, pub, peer_pub, entry, kid):
    key = B._pair_key(k, pub, peer_pub)
    return ChaCha20Poly1305(key).decrypt(base64.b64decode(entry["nonce"]),
                                         base64.b64decode(entry["ciphertext"]),
                                         kid.encode()).decode()


@BOT_ON
class HelpBotTests(TestCase):
    def setUp(self):
        cache.clear()
        from core import e2_keys
        self.team = mk("01710000301", "Sample Team")
        self.c, self.ann, self.help, self.tips = official_community(self.team)
        self.asker = mk("01710000302", "Sample Asker")
        for g in (self.help, self.tips):
            HZ.join_now(g, self.asker)
        self.k, self.pub = phone_key()
        e2_keys.publish(self.asker, base64.b64encode(self.pub).decode(),
                        B.key_id_of(self.pub), B.SCHEME)
        self.tk, self.tpub = phone_key()
        e2_keys.publish(self.team, base64.b64encode(self.tpub).decode(),
                        B.key_id_of(self.tpub), B.SCHEME)
        self.bot, _ = B.setup(self.help.id)
        self.g = self.help.circle_group

    def _post(self, text, group=None):
        g = group or self.g
        per = {}
        for m in CircleGroupMember.objects.filter(group=g, status="active").exclude(
                member=self.asker):
            from core import e2_keys
            p, _, _ = e2_keys.key_of(m.member_id)
            per[str(m.id)] = phone_seal(self.k, self.pub, base64.b64decode(p), text)
        with self.captureOnCommitCallbacks(execute=True):
            r = cl(self.asker).post("%s/circle/groups/%d/messages" % (V, g.id), {
                "recipient_ids": [int(x) for x in per], "per_recipient": per,
                "sender_key_id": B.key_id_of(self.pub), "scheme": B.SCHEME,
                "client_msg_id": "local-%s" % uuid.uuid4().hex}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        return CircleMessage.objects.get(pk=r.json()["id"])

    def _bot_reply_text(self, q):
        rep = CircleMessage.objects.get(sender=self.bot, reply_to=q)
        mine = CircleGroupMember.objects.get(group=self.g, member=self.asker)
        bpub, kid = B.public_identity()
        return phone_open(self.k, self.pub, base64.b64decode(bpub),
                          rep.per_recipient[str(mine.id)], kid)

    def test_bot_only_in_help_group_and_visible(self):
        self.assertTrue(CircleGroupMember.objects.filter(group=self.g, member=self.bot,
                                                         status="active").exists())
        self.assertFalse(CircleGroupMember.objects.filter(member=self.bot).exclude(
            group=self.g).exists())
        roster = cl(self.asker).get("%s/circle/groups/%d/members" % (V, self.g.id)).json()
        bots = [r for r in roster["results"] if r["is_bot"]]
        self.assertEqual([b["name"] for b in bots], ["HalalAdz Help"])
        self.assertTrue(bots[0]["public_key"])
        self.help.refresh_from_db()
        self.assertIn(B.NOTICE[0], self.help.rules)
        gd = cl(self.asker).get("%s/circle/groups/%d" % (V, self.g.id)).json()
        self.assertEqual(gd["bot_notice"]["en"], B.NOTICE[1])

    def test_answer_once_signed_per_spec_without_user_data(self):
        seen = {}

        def fake(url, raw, headers, timeout=8):
            seen.update(url=url, raw=raw, body=json.loads(raw), headers=headers)
            return 200, {"status": "answered", "layer": "library", "lang": "bn",
                         "answer": "সম্মানিত পাবলিশার,\nSettings > Payout থেকে বিকাশ যোগ করুন।",
                         "entry_id": "payouts.method", "question_id": 41}

        with mock.patch.object(HZ, "_post", side_effect=fake):
            q = self._post("পেআউট মেথড কিভাবে যোগ করব?")
            B.process(q.id)          # a second run never replies twice
        self.assertTrue(seen["url"].endswith("/v1/integrations/assisto/support-answer"))
        self.assertEqual(set(seen["body"]), {"question", "lang", "community_id",
                                             "message_id", "addressed", "asker_ref",
                                             "test"})
        self.assertIs(seen["body"]["test"], False)          # a real member
        self.assertEqual(seen["body"]["lang"], "auto")
        self.assertTrue(seen["body"]["addressed"])
        ref = seen["body"]["asker_ref"]
        self.assertEqual(ref, B._asker_ref(self.asker.id))     # opaque hash, not the id
        self.assertRegex(ref, r"^u_[0-9a-f]{12}$")
        self.assertNotIn("01710000302", json.dumps(seen["body"]))
        ts, sig = seen["headers"]["X-HZ-Timestamp"], seen["headers"]["X-HZ-Signature"]
        want = hmac.new(B.support_secret().encode(), ts.encode() + b"." + seen["raw"],
                        hashlib.sha256).hexdigest()
        self.assertEqual(sig, "sha256=" + want)
        self.assertEqual(CircleMessage.objects.filter(sender=self.bot).count(), 1)
        self.assertIn("বিকাশ", self._bot_reply_text(q))
        self.assertEqual(HalalAdzBotQuestion.objects.get(message=q).state, "answered")

    def test_test_questions_are_marked(self):
        seen = {}

        def fake(url, raw, headers, timeout=8):
            seen.update(body=json.loads(raw))
            return 200, {"status": "answered", "answer": "Dear publisher,\nYes.",
                         "question_id": 9, "test": seen["body"]["test"]}

        with mock.patch.object(HZ, "_post", side_effect=fake):
            B.ask("prep-1", "Is joining free?", community_id=2, asker_id=5, test=True)
        self.assertIs(seen["body"]["test"], True)        # HalalAdz's own flag
        self.assertEqual(seen["body"]["message_id"], "prep-1")
        self.assertEqual(seen["body"]["community_id"], "assisto-2")
        self.assertNotIn("asker_ref", seen["body"])
        with mock.patch.object(HZ, "_post", side_effect=fake):   # members: false
            B.ask("asq_7", "Is joining free?", community_id=2, asker_id=5)
        self.assertIs(seen["body"]["test"], False)
        self.assertIn("asker_ref", seen["body"])

    def test_owner_and_team_questions_in_the_group_are_tests(self):
        seen = []

        def fake(url, raw, headers, timeout=8):
            seen.append(json.loads(raw)["test"])
            return 200, {"status": "answered", "answer": "Dear publisher,\nYes.",
                         "question_id": 9, "test": seen[-1]}

        o = HZ.official()
        self.assertFalse(B.is_team(o, self.asker))
        with mock.patch.object(HZ, "_post", side_effect=fake):
            self._post("Is joining HalalAdz free?")
        self.assertEqual(seen, [False])                  # a real member
        self.asker.is_staff = True
        self.asker.save(update_fields=["is_staff"])
        self.assertTrue(B.is_team(o, self.asker))
        with mock.patch.object(HZ, "_post", side_effect=fake):
            self._post("When do payments come?")
        self.assertEqual(seen, [False, True])

    def test_escalated_note_then_team_answer_by_poll(self):
        with mock.patch.object(HZ, "_post", return_value=(200, {
                "status": "escalated", "layer": None, "lang": "en",
                "answer": "Dear publisher,\nOur team has your question.",
                "question_id": 4182})):
            q = self._post("Can you raise the CPM rate for my niche?")
        row = HalalAdzBotQuestion.objects.get(message=q)
        self.assertEqual((row.state, row.hz_question_id), ("escalated", 4182))
        self.assertIn("Our team has your question", self._bot_reply_text(q))
        with mock.patch.object(B, "question_state", return_value=(200, {
                "question_id": 4182, "status": "answered", "layer": "owner",
                "answer": "Dear publisher,\nRates follow the advertiser auction."})) as gs:
            self.assertEqual(B.poll_escalated(), 1)
            self.assertEqual(B.poll_escalated(), 0)     # done: never twice
            gs.assert_called_once_with(4182)
        self.assertEqual(HalalAdzBotQuestion.objects.get(message=q).state, "team")
        self.assertEqual(CircleMessage.objects.filter(sender=self.bot).count(), 2)

    def test_refused_posted_ignored_silent(self):
        with mock.patch.object(HZ, "_post", return_value=(200, {
                "status": "refused", "layer": None, "lang": "en",
                "answer": "Dear publisher,\nWe do not give religious rulings here.",
                "question_id": 7})):
            q = self._post("Is this ad category halal?")
        self.assertIn("religious rulings", self._bot_reply_text(q))
        with mock.patch.object(HZ, "_post", return_value=(200, {
                "status": "ignored", "answer": None, "question_id": None})):
            q2 = self._post("Anyone here from Sylhet?")
        self.assertEqual(HalalAdzBotQuestion.objects.get(message=q2).state, "skipped")

    def test_error_rate_limit_or_off_hands_off_to_inbox(self):
        with mock.patch.object(HZ, "_post", return_value=(
                503, {"error": "support_api_off", "message": "off"})):
            q = self._post("How do I add a new ad unit?")
        self.assertEqual(self._bot_reply_text(q), B.HANDOFF[1])
        self.assertTrue(SupportMessage.objects.filter(
            ticket__user=self.asker, text__contains="new ad unit").exists())
        with mock.patch.object(HZ, "_post", return_value=(0, {})):
            q2 = self._post("Why is my site not approved yet?")
        self.assertEqual(HalalAdzBotQuestion.objects.get(message=q2).state, "handoff")

    def test_private_account_money_never_sent_to_api(self):
        with mock.patch.object(HZ, "_post") as p:
            q = self._post("আমার টাকা কেন আসেনি? আমার অ্যাকাউন্ট দেখুন")
            q2 = self._post("what is my password reset otp?")
            p.assert_not_called()
        self.assertIn("support@halaladz.com", self._bot_reply_text(q))
        self.assertIn("support@halaladz.com", self._bot_reply_text(q2))

    def test_not_a_question_and_other_groups_ignored(self):
        with mock.patch.object(HZ, "_post") as p:
            q = self._post("thanks everyone")
            self._post("How do I grow on YouTube?", group=self.tips.circle_group)
            p.assert_not_called()
        self.assertEqual(HalalAdzBotQuestion.objects.get(message=q).state, "skipped")
        self.assertFalse(CircleMessage.objects.filter(sender=self.bot).exists())

    @override_settings(HALALADZ_SUPPORT_SECRET="")
    def test_off_without_support_secret(self):
        with mock.patch.object(HZ, "_post") as p:
            self._post("How do I get paid?")
            p.assert_not_called()
        self.assertFalse(HalalAdzBotQuestion.objects.exists())


# ------------------------------------------------------------------ D
class SetSecretScriptTests(TestCase):
    SCRIPT = Path(__file__).resolve().parents[2] / "deploy" / "ops" / "set-secret"

    def _run(self, name, stdin, path):
        env = dict(os.environ, SECRETS_FILE=path, SET_SECRET_NO_RESTART="1")
        return subprocess.run([sys.executable, "-I", str(self.SCRIPT), name],
                              input=stdin, capture_output=True, text=True, env=env,
                              timeout=20)

    def test_writes_replaces_chmod_and_never_echoes(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "s.env")
            with open(p, "w") as f:
                f.write("KEEP=1\nHALALADZ_SUPPORT_SECRET=old-value\n")
            v = "sample-value-0123456789"
            r = self._run("HALALADZ_SUPPORT_SECRET", "%s\n%s\n" % (v, v), p)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertNotIn(v, r.stdout + r.stderr)
            body = open(p).read()
            self.assertIn("KEEP=1", body)
            self.assertEqual(body.count("HALALADZ_SUPPORT_SECRET="), 1)
            self.assertIn("HALALADZ_SUPPORT_SECRET=%s" % v, body)
            self.assertEqual(os.stat(p).st_mode & 0o777, 0o600)
            self.assertEqual(self._run("HALALADZ_SUPPORT_SECRET", "%s\nother-value-0123456\n" % v,
                                       p).returncode, 1)
            self.assertEqual(self._run("HALALADZ_SUPPORT_SECRET", "short\nshort\n",
                                       p).returncode, 1)
            self.assertEqual(self._run("DATABASE_URL", "%s\n%s\n" % (v, v), p).returncode, 2)


class HiddenManagerTests(TestCase):
    """hidden-admin (owner 7 Dec): a manager of the official profile stays an
    admin with their personal account but is never visible to anyone else."""

    def setUp(self):
        cache.clear()
        self.team = mk("01710000501", "Sample Team")
        self.c, self.ann, self.help, self.tips = official_community(self.team)
        self.boss = mk("01710000502", "Sample Boss")
        self.other = mk("01710000503", "Sample Member")
        from core.models import ManagedProfileManager
        ManagedProfileManager.objects.create(profile=self.team, manager=self.boss)
        for g in (self.ann, self.help, self.tips):
            HZ.join_now(g, self.boss)
            CommunityMember.objects.filter(group=g, member=self.boss).update(role="admin")
            CS.mirror_member(g, self.boss.id, "admin")
        for g in (self.ann, self.help):
            HZ.join_now(g, self.other)
        from core import e2_keys
        for u in (self.boss, self.other, self.team):
            e2_keys.publish(u, base64.b64encode(os.urandom(32)).decode(), "k%d" % u.id,
                            B.SCHEME)

    def _all_text(self, u):
        out = []
        for path in ("communities", "community/%d/members" % self.c.id,
                     "community/%d/groups" % self.c.id,
                     "circle/groups/%d" % self.help.circle_group_id,
                     "circle/groups/%d/members" % self.help.circle_group_id):
            r = cl(u).get("%s/%s" % (V, path))
            self.assertEqual(r.status_code, 200, (path, r.content))
            out.append(r.content.decode())
        return "\n".join(out)

    def test_member_sees_only_the_profile(self):
        txt = self._all_text(self.other)
        self.assertIn("Sample Team", txt)
        self.assertNotIn("Sample Boss", txt)
        self.assertNotIn("01710000502", txt)
        self.assertNotIn('"user_id": %d' % self.boss.id, txt.replace(":%d" % self.boss.id, ': %d' % self.boss.id))
        roster = cl(self.other).get("%s/circle/groups/%d/members" % (
            V, self.help.circle_group_id)).json()
        rows = roster if isinstance(roster, list) else roster.get("results", roster.get("members", []))
        self.assertNotIn(self.boss.id, [r["user_id"] for r in rows])
        gl = cl(self.other).get("%s/community/%d/groups" % (V, self.c.id)).json()
        self.assertEqual(gl["community"]["member_count"], 2)    # team + member
        r = self.client.get("/cm/%s" % self.c.invite_code)
        self.assertNotIn("Sample Boss", r.content.decode())

    def test_boss_sees_and_manages_but_never_posts_as_himself(self):
        txt = self._all_text(self.boss)
        self.assertIn("Sample Publisher Community", txt)
        gl = cl(self.boss).get("%s/community/%d/groups" % (V, self.c.id)).json()
        self.assertEqual(gl["viewer_role"], "admin")
        late = mk("01710000504", "Sample Late")
        r = cl(late).post("%s/communities/join" % V, {"code": self.c.invite_code},
                          format="json")
        jr = CommunityJoinRequest.objects.filter(requester=late).first()
        if jr is None:
            jr = CommunityJoinRequest.objects.create(group=self.tips, requester=late)
        r = cl(self.boss).post("%s/community/join-request/%d/approve" % (V, jr.id))
        self.assertEqual(r.status_code, 200, r.content)
        from rest_framework.authtoken.models import Token
        real = tok(Token.objects.get_or_create(user=self.boss)[0].key)
        for path in ("messages", "seen", "polls", "call"):
            r = real.post("%s/circle/groups/%d/%s" % (
                V, self.help.circle_group_id, path), {}, format="json")
            self.assertEqual(r.status_code, 403, (path, r.content))
        r = cl(self.boss).post("%s/community/group/%d/join" % (V, self.ann.id))
        self.assertEqual(r.status_code, 403, r.content)
        # an ordinary member still posts
        other = tok(Token.objects.get_or_create(user=self.other)[0].key)
        r = other.post("%s/circle/groups/%d/seen" % (
            V, self.help.circle_group_id), {}, format="json")
        self.assertNotEqual(r.status_code, 403, r.content)

    def test_other_communities_untouched(self):
        own = Community.objects.create(creator=self.boss, name="Boss family")
        g = CommunityGroup.objects.create(community=own, creator=self.boss, name="g")
        CommunityMember.objects.create(community=own, group=g, member=self.boss,
                                       role="admin")
        CS.ensure_circle_group(g)
        r = cl(self.boss).get("%s/community/%d/members" % (V, own.id))
        self.assertIn("Sample Boss", r.content.decode())
