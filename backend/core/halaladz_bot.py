"""hzteam (owner order 6 Dec) — the "HalalAdz Help" bot in ONE group.

WHY THIS IS SAFE FOR E2E: group messages are sealed PER MEMBER (per_recipient,
X25519 + HKDF-SHA256 + ChaCha20-Poly1305, scheme x25519-xchacha-fallback-v1;
app/lib/crypto/e2e.dart). There is no shared group key. The bot is an
ordinary, VISIBLE member ("HalalAdz Help · বট") of exactly ONE group — the
official community's "Help and questions" group (HalalAdzOfficial.help_group).
Phones seal a copy to it only because it is a member there; in every other
group, chat or call it is not a member, so nothing is ever sealed to it and
nothing else changes. Its private key is never stored: it is derived on the
server from HALALADZ_SUPPORT_SECRET (HKDF, own label). The group's info and
rules say plainly that the bot reads messages in this group.

Flow (OFF until HALALADZ_SUPPORT_SECRET is set):
  member posts in the help group -> after commit, in a thread:
  open the bot's copy -> not a question -> nothing;
  about ONE person's account / money / password / OTP -> fixed "message us
  privately" reply (never sent to HalalAdz);
  else POST {HALALADZ_API_BASE}/v1/integrations/assisto/support-answer
  {question_id, question, lang} (NO user id / phone / name), signed with
  X-HZ-Timestamp + X-HZ-Signature = hex HMAC-SHA256(SUPPORT secret, "<ts>.<body>")
  -> {answer, confidence 0..1, handoff}
  confidence >= 0.7 and not handoff -> the answer (as a reply to the question);
  else / error / timeout -> "the team will answer soon" + the question goes to
  the HalalAdz support inbox (SupportTicket topic=halaladz, Owner Admin).
  Max ONE bot reply per question (HalalAdzBotQuestion unique message).
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import logging
import re
import threading
import time

from django.conf import settings
from django.db import IntegrityError, transaction

from . import halaladz as HZ

log = logging.getLogger("core.halaladz")

SCHEME = "x25519-xchacha-fallback-v1"
ANSWER_PATH = "/v1/integrations/assisto/support-answer"
MIN_CONFIDENCE = 0.7
ANSWER_TIMEOUT_S = 10
QUESTION_MAX = 2000
ANSWER_MAX = 1800
BOT_NAME = "HalalAdz Help"
BOT_EMAIL = "help-bot@halaladz.invalid"
LOGO = "https://lifeassisto.com/site/halaladz-logo.png"

NOTICE = ("এই গ্রুপের বার্তা HalalAdz Help বট পড়ে, যাতে প্রশ্নের উত্তর দিতে পারে। "
          "ব্যক্তিগত অ্যাকাউন্ট, টাকা, পাসওয়ার্ড বা OTP এখানে লিখবেন না।",
          "Messages in this group are read by the HalalAdz Help bot so it can "
          "answer questions. Never post your own account, money, password or OTP here.")
HANDOFF = ("HalalAdz টিম শিগগিরই উত্তর দেবে।",
           "The HalalAdz team will answer soon.")
PRIVATE = ("এটি আপনার ব্যক্তিগত অ্যাকাউন্ট বা টাকার বিষয় — গ্রুপে নয়। অনুগ্রহ করে "
           "Assisto-তে HalalAdz সাপোর্টে ব্যক্তিগতভাবে লিখুন বা support@halaladz.com-এ "
           "ইমেইল করুন। কখনো কাউকে পাসওয়ার্ড বা OTP দেবেন না — HalalAdz কখনো তা চায় না।",
           "This is about your own account or money, so please don't discuss it in "
           "the group. Message HalalAdz support privately in Assisto or e-mail "
           "support@halaladz.com. Never share your password or OTP with anyone — "
           "HalalAdz never asks for them.")

_BN = re.compile(r"[ঀ-৿]")
_Q_WORDS = re.compile(
    r"(\?|؟|^\s*(how|what|why|when|where|which|who|can|could|is|are|do|does|"
    r"will|should|any)\b|কিভাবে|কীভাবে|কি\s|কী\s|কেন|কখন|কোথায়|কোথায়|কত|কোন|"
    r"পারি|যাবে|হবে\s*কি|জানতে চাই|বলবেন|সাহায্য)", re.IGNORECASE)
_PRIVATE = re.compile(
    r"(password|passcode|\botp\b|pin code|পাসওয়ার্ড|পাসওয়ার্ড|ওটিপি|পিন কোড|"
    r"\bmy (account|payment|payout|balance|earning|earnings|money|withdraw\w*|"
    r"invoice|wallet|bkash|nagad|bank)\b|"
    r"\b(i|we) (did ?n.t|have ?n.t|not) (get|got|receive|received) (my )?"
    r"(payment|money|payout)|"
    r"আমার\s*(অ্যাকাউন্ট|একাউন্ট|এ্যাকাউন্ট|পেমেন্ট|টাকা|ব্যালেন্স|আয়|আয়|উইথড্র|"
    r"বিকাশ|নগদ|ব্যাংক|ইনভয়েস)|টাকা\s*পাইনি|পেমেন্ট\s*পাইনি|"
    r"\b01[3-9]\d{8}\b|[০-৯]{11})", re.IGNORECASE)
_ASKS_SECRET = re.compile(
    r"(send|share|give|tell|enter|type)\W+(\w+\W+){0,4}(password|otp|pin)|"
    r"(পাসওয়ার্ড|পাসওয়ার্ড|ওটিপি|পিন)\W+(\w+\W+){0,3}(দিন|পাঠান|বলুন|লিখুন)",
    re.IGNORECASE)


# ----------------------------------------------------------------- settings
def support_secret():
    return str(getattr(settings, "HALALADZ_SUPPORT_SECRET", "") or "")


def enabled():
    return bool(support_secret())


def lang_of(text):
    return "bn" if _BN.search(text or "") else "en"


def pick(lang, pair):
    return pair[0] if lang == "bn" else pair[1]


def is_question(text):
    return bool(_Q_WORDS.search(text or ""))


def is_private(text):
    return bool(_PRIVATE.search(text or ""))


# ------------------------------------------------------------------- crypto
def _keypair():
    """(private X25519 key object, raw public bytes) — derived, never stored."""
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey
    from cryptography.hazmat.primitives.kdf.hkdf import HKDF
    seed = HKDF(algorithm=hashes.SHA256(), length=32,
                salt=b"assisto-halaladz-help-bot-v1",
                info=b"x25519-identity").derive(support_secret().encode("utf-8"))
    priv = X25519PrivateKey.from_private_bytes(seed)
    pub = priv.public_key().public_bytes(serialization.Encoding.Raw,
                                         serialization.PublicFormat.Raw)
    return priv, pub


def key_id_of(pub: bytes) -> str:
    return hashlib.sha256(pub).hexdigest()[:12]


def public_identity():
    _, pub = _keypair()
    return base64.b64encode(pub).decode("ascii"), key_id_of(pub)


def _pair_key(priv, my_pub: bytes, peer_pub: bytes) -> bytes:
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PublicKey
    from cryptography.hazmat.primitives.kdf.hkdf import HKDF
    shared = priv.exchange(X25519PublicKey.from_public_bytes(peer_pub))
    lo, hi = (my_pub, peer_pub) if my_pub < peer_pub else (peer_pub, my_pub)
    info = ("assisto-circle-%s" % SCHEME).encode("utf-8") + lo + hi
    return HKDF(algorithm=hashes.SHA256(), length=32, salt=bytes(32),
                info=info).derive(shared)


def seal(plaintext: str, peer_pub_b64: str):
    """One per-recipient entry {ciphertext, nonce} from the bot to a member."""
    import os

    from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305
    priv, pub = _keypair()
    key = _pair_key(priv, pub, base64.b64decode(peer_pub_b64))
    nonce = os.urandom(12)
    ct = ChaCha20Poly1305(key).encrypt(nonce, plaintext.encode("utf-8"),
                                       key_id_of(pub).encode("utf-8"))
    return {"ciphertext": base64.b64encode(ct).decode("ascii"),
            "nonce": base64.b64encode(nonce).decode("ascii")}


def open_copy(entry, sender_pub_b64s, sender_key_id):
    """The plaintext of the bot's per_recipient entry, or None."""
    from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305
    if not isinstance(entry, dict) or not entry.get("ciphertext"):
        return None
    priv, pub = _keypair()
    try:
        nonce = base64.b64decode(entry.get("nonce") or "")
        blob = base64.b64decode(entry["ciphertext"])
    except Exception:  # noqa: BLE001
        return None
    for spub in sender_pub_b64s:
        try:
            key = _pair_key(priv, pub, base64.b64decode(spub))
            pt = ChaCha20Poly1305(key).decrypt(nonce, blob,
                                               str(sender_key_id or "").encode("utf-8"))
            return pt.decode("utf-8")
        except Exception:  # noqa: BLE001
            continue
    return None


# -------------------------------------------------------------- setup (cmd)
def help_circle_group():
    """(official, CircleGroup) of the help group, or (official, None)."""
    o = HZ.official()
    if o is None or not o.help_group_id or not o.bot_user_id:
        return o, None
    from .models import CommunityGroup
    cg = CommunityGroup.objects.filter(pk=o.help_group_id).select_related(
        "circle_group").first()
    return o, (cg.circle_group if cg is not None else None)


def setup(help_group_id):
    """Create/refresh the bot member in ONE community group (idempotent).
    Run by `manage.py halaladz_bot --group <id>` after the secret is set."""
    from django.contrib.auth import get_user_model

    from . import channels_service as CS
    from . import e2_keys
    from .models import CommunityGroup, CommunityMember, HalalAdzOfficial
    if not enabled():
        raise ValueError("HALALADZ_SUPPORT_SECRET is not set")
    o = HZ.official()
    if o is None or not o.community_id:
        raise ValueError("official community not set up")
    cg = CommunityGroup.objects.filter(pk=help_group_id,
                                       community_id=o.community_id).first()
    if cg is None or cg.kind == "announcements":
        raise ValueError("help group must be a topic group of the official community")
    U = get_user_model()
    bot = o.bot_user or U.objects.filter(email=BOT_EMAIL).first()
    if bot is None:   # no password: nobody can sign in as the bot
        bot = U.objects.create_user(name=BOT_NAME, email=BOT_EMAIL, password=None)
    bot.set_unusable_password()
    bot.name = BOT_NAME
    if hasattr(bot, "photo_link"):
        bot.photo_link = LOGO
    bot.save()
    pub_b64, kid = public_identity()
    e2_keys.publish(bot, pub_b64, kid, SCHEME)
    # ONLY this group: drop the bot from any other group it might be in.
    CommunityMember.objects.filter(member=bot).exclude(group=cg).update(status="left")
    from .models import CircleGroupMember
    old = o.help_group
    if old is not None and old.pk != cg.pk and old.circle_group_id:
        CircleGroupMember.objects.filter(group_id=old.circle_group_id,
                                         member=bot).update(status="left")
    m, _ = CommunityMember.objects.get_or_create(
        community=cg.community, group=cg, member=bot,
        defaults={"role": "member", "status": "active"})
    if m.status != "active":
        m.status = "active"
        m.save(update_fields=["status"])
    CS.mirror_member(cg, bot.id, "member")
    if NOTICE[0] not in (cg.rules or ""):
        cg.rules = ((cg.rules or "").rstrip() + "\n\n" + NOTICE[0] + "\n" + NOTICE[1]).strip()
        cg.save(update_fields=["rules"])
    HalalAdzOfficial.objects.filter(pk=o.pk).update(help_group=cg, bot_user=bot)
    return bot, cg


def bot_user_id():
    o = HZ.official()
    return o.bot_user_id if (o is not None and enabled()) else None


def notice_for_circle_group(circle_group_id):
    """{bn, en} honesty line for the help group's E2E chat, else None."""
    if not enabled():
        return None
    o, g = help_circle_group()
    if g is None or g.id != circle_group_id:
        return None
    return {"bn": NOTICE[0], "en": NOTICE[1], "bot_user_id": o.bot_user_id}


def notice_for_community_group(group_id):
    if not enabled():
        return None
    o = HZ.official()
    if o is None or o.help_group_id != group_id or not o.bot_user_id:
        return None
    return {"bn": NOTICE[0], "en": NOTICE[1], "bot_user_id": o.bot_user_id}


# ------------------------------------------------------------ the HTTP call
def ask(question_id, question, lang):
    """(answer, confidence, handoff) or None on any error / timeout."""
    raw = json.dumps({"question_id": question_id, "question": question[:QUESTION_MAX],
                      "lang": lang}, separators=(",", ":"), ensure_ascii=False
                     ).encode("utf-8")
    ts = int(time.time())
    sig = hmac.new(support_secret().encode("utf-8"),
                   str(ts).encode("ascii") + b"." + raw, hashlib.sha256).hexdigest()
    headers = {"Content-Type": "application/json", "User-Agent": "Assisto-HalalAdz/1",
               "X-HZ-Timestamp": str(ts), "X-HZ-Signature": sig}
    status_, js = HZ._post(HZ.api_base() + ANSWER_PATH, raw, headers,
                           timeout=ANSWER_TIMEOUT_S)
    if status_ != 200 or not isinstance(js, dict):
        return None
    ans = js.get("answer")
    try:
        conf = float(js.get("confidence"))
    except (TypeError, ValueError):
        conf = 0.0
    handoff = js.get("handoff") is True
    if not isinstance(ans, str) or not ans.strip():
        return None
    return ans.strip()[:ANSWER_MAX], max(0.0, min(conf, 1.0)), handoff


# ------------------------------------------------------------- processing
def on_group_message(group, message):
    """Cheap gate from the group POST; the work runs after commit, threaded."""
    try:
        if not enabled() or message.content_type != "text":
            return
        o, g = help_circle_group()
        if g is None or g.id != group.id or message.sender_id == o.bot_user_id:
            return
    except Exception:  # noqa: BLE001
        return
    mid = message.id
    if getattr(settings, "HALALADZ_BOT_SYNC", False):
        transaction.on_commit(lambda: process(mid))
    else:
        transaction.on_commit(lambda: threading.Thread(
            target=_safe_process, args=(mid,), daemon=True,
            name="hz-help-bot").start())


def _safe_process(mid):
    try:
        process(mid)
    except Exception as e:  # noqa: BLE001
        log.warning("hz bot: failed %s", type(e).__name__)
    finally:
        from django.db import connection
        connection.close()


def process(mid):
    from . import e2_keys
    from .models import CircleGroupMember, CircleMessage, HalalAdzBotQuestion
    x = CircleMessage.objects.filter(pk=mid).select_related("sender", "group").first()
    if x is None or x.group_id is None:
        return None
    o, g = help_circle_group()
    if g is None or g.id != x.group_id or x.sender_id == o.bot_user_id:
        return None
    try:
        with transaction.atomic():
            q = HalalAdzBotQuestion.objects.create(message=x, state="new")
    except IntegrityError:
        return None          # already handled: max ONE reply per question
    bot_m = CircleGroupMember.objects.filter(group=g, member_id=o.bot_user_id,
                                             status="active").first()
    per = x.per_recipient if isinstance(x.per_recipient, dict) else {}
    entry = per.get(str(bot_m.id)) if bot_m else None
    row = e2_keys.key_row(x.sender)
    pubs = []
    if row is not None and row.public_key:
        pubs.append(row.public_key)
    pubs += [h["public_key"] for h in e2_keys.key_history(row)]
    text = open_copy(entry, pubs, x.sender_key_id)
    if not text or not text.strip():
        return _done(q, "skipped")
    text = text.strip()
    lang = lang_of(text)
    if is_private(text):
        return _done(q, "private", reply=_reply(o, g, x, pick(lang, PRIVATE)))
    if not is_question(text):
        return _done(q, "skipped")
    got = ask("asq_%d" % x.id, text, lang)
    if got is not None:
        ans, conf, handoff = got
        if conf >= MIN_CONFIDENCE and not handoff and not _ASKS_SECRET.search(ans):
            return _done(q, "answered", conf, _reply(o, g, x, ans))
    _forward(x.sender, text, g)
    return _done(q, "handoff", got[1] if got else None,
                 _reply(o, g, x, pick(lang, HANDOFF)))


def _done(q, state, conf=None, reply=None):
    q.state, q.confidence, q.reply = state, conf, reply
    q.save(update_fields=["state", "confidence", "reply"])
    return q


def _reply(o, g, question, text):
    """Seal `text` from the bot to every active member with a key; store it
    as a reply to `question`; notify like any group message."""
    from . import e2_keys, push
    from .models import CircleGroupMember, CircleMessage
    bot = o.bot_user
    _, kid = public_identity()
    per, ids = {}, []
    for m in CircleGroupMember.objects.filter(group=g, status="active").exclude(
            member_id=bot.id):
        pub, _k, _s = e2_keys.key_of(m.member_id)
        if not pub:
            continue
        try:
            per[str(m.id)] = seal(text, pub)
            ids.append(m.id)
        except Exception:  # noqa: BLE001
            continue
    if not per:
        return None
    first = per[str(ids[0])]
    msg = CircleMessage.objects.create(
        member=None, sender=bot, group=g, recipient_ids=ids, content_type="text",
        ciphertext=first["ciphertext"], nonce=first["nonce"], sender_key_id=kid,
        scheme=SCHEME, per_recipient=per, reply_to=question,
        client_msg_id="hzbot-%d" % question.id)
    push.hook_group_message(bot, g, msg)
    return msg


def _forward(asker, text, g):
    """The question goes to the HalalAdz support inbox (Owner Admin)."""
    from django.utils import timezone

    from .models import SupportMessage
    t = HZ.thread_for(asker)
    SupportMessage.objects.create(
        ticket=t, sender="user", author=asker,
        text=("[গ্রুপের প্রশ্ন · %s] %s" % (g.name or "Help", text))[:HZ.SUPPORT_TEXT_MAX])
    t.unread_owner = t.unread_owner + 1
    t.resolved = False
    t.last_at = timezone.now()
    t.save(update_fields=["unread_owner", "resolved", "last_at"])
