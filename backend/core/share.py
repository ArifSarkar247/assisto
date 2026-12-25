"""share — Assisto Share (owner emergency order 16 Dec 2026).

Assisto Share (the producer, guide docs: "Assisto Share — App Integration
Guide") POSTs HMAC-signed webhooks; we post them as SERVER-DRIVEN CARDS
(docs/share_contract.md) into three My Circle groups through one bot
account, "Assisto Share Bot":

  channel public -> "Assisto Share Market Analysis" (anyone can join)
  channel vip    -> "Assisto Share VIP"             (active VIP only)
  channel admin  -> "Assisto Share Admin"           (owner + his admins)

NEVER cross-posted: each channel has its OWN signing secret and its own URL
(/api/integrations/share/<channel>); the body's `channel` (and the
X-Assisto-Channel header) must equal the URL channel.

Receiver (views_share.share_webhook): HMAC-SHA256 over "{ts}.{raw body}",
constant-time compare, +-300 s, dedupe on UNIQUE (event, ref, channel),
store, 200 at once; the posting runs after commit in a thread, with
`manage.py share_tick` (inside minute_jobs) as the backstop.

E2E: group messages are sealed PER MEMBER (no shared group key), exactly
like the HalalAdz Help bot (core/halaladz_bot.py). The bot's X25519 key is
derived on the server from SHARE_BOT_SECRET (own HKDF salt). Membership
added / removed by the server (VIP purchase / expiry) therefore needs no
re-key: the bot seals each new card to the CURRENT active members only, a
removed member gets nothing new, and a NEW member gets the pinned VIP card
and the recent cards re-sealed to their key (reseal_new_members).

Switch (ShareConfig.enabled, Owner Admin -> Assisto Share) OFF: the receiver
still verifies + logs + dedupes; nothing is posted; the VIP card is hidden.
"""
from __future__ import annotations

import base64
import hashlib
import ast
import hmac
import json
import logging
import math
import os
import re
import threading
import time
from datetime import timedelta

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone

log = logging.getLogger("core.share")

CHANNELS = ("vip", "public", "admin")
SCHEME = "x25519-xchacha-fallback-v1"
MAX_BODY = 12 * 1024 * 1024
MAX_IMAGE = 6 * 1024 * 1024
MAX_SKEW_S = 300
ALIASES = {"tp_hit": "target_hit", "sl_hit": "stop_hit"}
OUTCOME_EVENTS = ("target_hit", "stop_hit", "signal_closed")
POST_EVENTS = ("new_signal", "daily_brief", "admin_review") + OUTCOME_EVENTS
DECISIONS = ("approve", "reject", "save", "save_approve")
DELIVERY_MAX_ATTEMPTS = 20
RESEAL_RECENT = 20
RESEAL_DAYS = 7
BOT_NAME = "Assisto Share Bot"
BOT_EMAIL = "share-bot@assisto.invalid"
TEAM_NAME = "Assisto Share"
TEAM_EMAIL = "share-team@assisto.invalid"
PRODUCT = "share_vip"

DISCLAIMER_BN = ("বিনিয়োগ পরামর্শ নয়। DSE-এর তথ্য দেরিতে আসতে পারে; "
                 "সিদ্ধান্ত নিজের দায়িত্বে নিন।")
DISCLAIMER_EN = "Not investment advice. DSE market data may be delayed."

ERR = {
    "not_admin": ("শুধু গ্রুপ অ্যাডমিন এটি করতে পারেন।", "Only group admins can do this."),
    "already_decided": ("এটি আগেই সিদ্ধান্ত হয়ে গেছে।", "This was already decided."),
    "invalid": ("কিছু ঘর ঠিক নেই — নিচে দেখুন।", "Some fields are not right — see below."),
    "not_found": ("কার্ডটি পাওয়া যায়নি।", "Card not found."),
    "off": ("Assisto Share এখন বন্ধ আছে।", "Assisto Share is switched off right now."),
    "price_not_set": ("VIP-এর দাম এখনো ঠিক হয়নি।", "The VIP price is not set yet."),
    "insufficient": ("পর্যাপ্ত ক্রেডিট নেই — আগে ক্রেডিট কিনুন।",
                     "Not enough credits — buy credits first."),
    "guard_over": ("এই মুহূর্তে কেনা যাচ্ছে না, পরে আবার চেষ্টা করুন।",
                   "Can't buy right now, please try again later."),
    "bad_action": ("এই বোতামটি আর চলে না।", "This button no longer works."),
    "share_vip_only": ("এই গ্রুপে শুধু VIP সদস্যরা ঢুকতে পারেন — আগে VIP কিনুন।",
                       "Only VIP members can join this group — buy VIP first."),
    "share_admin_only": ("এই গ্রুপে শুধু অ্যাডমিনরা থাকেন।",
                         "Only admins are in this group."),
}
FIELD_ERR = {
    "required": ("এটি দিতে হবে", "This is required"),
    "positive": ("০-এর বেশি হতে হবে", "Must be more than 0"),
    "buy_order": ("কেনার জন্য: স্টপ লস < এন্ট্রি < টার্গেট",
                  "For a buy: stop loss < entry < target"),
    "sell_order": ("বিক্রির জন্য: টার্গেট < এন্ট্রি < স্টপ লস",
                   "For a sell: target < entry < stop loss"),
    "too_long": ("লেখাটি বেশি লম্বা", "This text is too long"),
}

DEFAULT_TEMPLATE = {
    "event": "admin_decision", "decision": "{decision}", "action": "{action}",
    "ref": "{ref}", "review_id": "{review_id}", "code": "{code}", "side": "{side}",
    "entry": "{entry}", "stop_loss": "{stop_loss}", "take_profit": "{target}",
    "original": {"entry": "{orig_entry}", "stop_loss": "{orig_stop_loss}",
                 "take_profit": "{orig_target}"},
    "note": "{note}", "decided_by": "{by_name}", "decided_at": "{at}",
    "assisto_card_id": "{card_id}", "decision_id": "{decision_id}",
}


def pick(lang, bn, en=None):
    if en is None:     # a (bn, en) pair
        bn, en = bn
    return bn if lang == "bn" else en


def err_body(reason, **extra):
    bn, en = ERR.get(reason, ERR["bad_action"])
    return dict({"ok": False, "reason": reason, "detail_bn": bn, "detail_en": en},
                **extra)


# ------------------------------------------------------------------ config
def cfg():
    from .models import ShareConfig
    c = ShareConfig.objects.filter(pk=1).first()
    if c is None:
        c, _ = ShareConfig.objects.get_or_create(pk=1)
    return c


def enabled(c=None):
    try:
        return bool((c or cfg()).enabled)
    except Exception:  # noqa: BLE001
        return False


def shared_secret():
    """sharehook: the one secret of the single URL /api/v1/share/webhook."""
    return str(getattr(settings, "SHARE_WEBHOOK_SECRET", "") or "")


def secret_for(channel):
    """The channel's own secret, else the shared one (sharehook)."""
    if channel not in CHANNELS:
        return ""
    own = str(getattr(settings, "SHARE_SECRET_" + channel.upper(), "") or "")
    return own or shared_secret()


def secrets_for(channel):
    """Every secret a delivery for `channel` may be signed with: its own
    (per-channel URL, old registration) and the shared one (single URL)."""
    if channel not in CHANNELS:
        return []
    out = []
    for sec in (str(getattr(settings, "SHARE_SECRET_" + channel.upper(), "") or ""),
                shared_secret()):
        if sec and sec not in out:
            out.append(sec)
    return out


def bot_secret():
    return str(getattr(settings, "SHARE_BOT_SECRET", "") or "")


def keys_state():
    """Which keys are set (booleans only — never a value)."""
    return {"api_key": bool(getattr(settings, "SHARE_API_KEY", "")),
            "secret_vip": bool(secret_for("vip")),
            "secret_public": bool(secret_for("public")),
            "secret_admin": bool(secret_for("admin")),
            "secret_shared": bool(shared_secret()),
            "bot": bool(bot_secret())}


def webhook_url(channel):
    base = "https://api.lifeassisto.com"
    return "%s/api/integrations/share/%s" % (base, channel)


# ------------------------------------------------------------------ receive
def verify(channel, raw, sig_header, ts_header, now=None):
    """None when the delivery is authentic and fresh, else a reason:
    not_configured | bad_signature | stale."""
    secs = secrets_for(channel)
    if not secs:
        return "not_configured"
    ts = str(ts_header or "").strip()
    got = str(sig_header or "").strip()
    if not ts or not got.lower().startswith("sha256="):
        return "bad_signature"
    got_b = got[7:].strip().lower().encode("utf-8", "replace")
    ok = False
    for sec in secs:   # every candidate is compared (constant time each)
        want = hmac.new(sec.encode("utf-8"), ts.encode("utf-8", "replace") + b"." + raw,
                        hashlib.sha256).hexdigest()
        ok = hmac.compare_digest(want.encode("ascii"), got_b) or ok
    if not ok:
        return "bad_signature"
    try:
        t = int(ts)
    except ValueError:
        return "stale"
    now = int(now if now is not None else time.time())
    if abs(now - t) > MAX_SKEW_S:
        return "stale"
    return None


def norm_event(name):
    n = str(name or "").strip().lower()[:32]
    return ALIASES.get(n, n)


def idem_ref(evt, raw=b""):
    """Guide §4: evt.ref, else "{code}:{published_at}" for signals, else the
    brief date; else (admin review without a ref) its review id; else a
    hash of the body."""
    r = evt.get("ref")
    if r not in (None, ""):
        return str(r)[:190]
    sig = evt.get("signal")
    if isinstance(sig, dict) and sig.get("code"):
        return ("%s:%s" % (sig.get("code"), sig.get("published_at") or ""))[:190]
    if evt.get("date"):
        return str(evt.get("date"))[:190]
    rv = evt.get("review")
    if isinstance(rv, dict) and rv.get("id") not in (None, ""):
        return ("review:%s" % rv.get("id"))[:190]
    return "sha:" + hashlib.sha256(raw).hexdigest()[:40]


def decode_image(obj):
    """bytes of a {format, encoding: base64, data} PNG/JPEG, else None."""
    if not isinstance(obj, dict):
        return None
    data = obj.get("data")
    if not isinstance(data, str) or not data:
        return None
    if len(data) > MAX_IMAGE * 4 // 3 + 16:
        return None
    if data.startswith("data:") and "," in data:
        data = data.split(",", 1)[1]
    try:
        b = base64.b64decode(data, validate=False)
    except Exception:  # noqa: BLE001
        return None
    if len(b) > MAX_IMAGE:
        return None
    if b[:8] == b"\x89PNG\r\n\x1a\n" or b[:3] == b"\xff\xd8\xff":
        return b
    return None


def image_ct(b):
    return "image/jpeg" if (b or b"")[:3] == b"\xff\xd8\xff" else "image/png"


def receive(channel, raw, headers, now=None):
    """(http status, json body). Fast: verify, refuse replays, dedupe-insert,
    schedule. `channel` None = the single URL (/api/v1/share/webhook): the
    channel then comes from X-Assisto-Channel (and must equal the body's)."""
    from . import share_v2 as V2
    from .models import ShareEvent
    hdr_ch = str(headers.get("channel") or "").strip().lower()
    single = channel is None
    if single:
        if hdr_ch not in CHANNELS:
            return 400, {"ok": False, "reason": "unknown_channel"}
        channel = hdr_ch
    if channel not in CHANNELS:
        return 404, {"ok": False, "reason": "unknown_channel"}
    raw = raw or b""
    if len(raw) > MAX_BODY:
        return 413, {"ok": False, "reason": "too_large"}
    why = verify(channel, raw, headers.get("sig"), headers.get("ts"), now=now)
    if why:
        log.warning("share hook %s: %s", channel, why)
        return (503 if why == "not_configured" else 401), {"ok": False, "reason": why}
    if V2.is_replay(headers.get("sig")):
        log.warning("share hook %s: replayed signature refused", channel)
        return 200, {"ok": True, "duplicate": True, "replay": True}
    try:
        evt = json.loads(raw.decode("utf-8"))
    except Exception:  # noqa: BLE001
        return 400, {"ok": False, "reason": "bad_json"}
    if not isinstance(evt, dict):
        return 400, {"ok": False, "reason": "bad_json"}
    body_ch = str(evt.get("channel") or "").strip().lower()
    if body_ch != channel or (hdr_ch and hdr_ch != channel):
        log.warning("share hook %s: channel mismatch body=%s header=%s",
                    channel, body_ch[:8], hdr_ch[:8])
        return 400, {"ok": False, "reason": "channel_mismatch"}
    env, bad = V2.envelope(evt, channel, raw)
    if bad:
        return 400, {"ok": False, "reason": bad}
    ev = norm_event(evt.get("event")) or env["kind"]
    if not ev:
        return 400, {"ok": False, "reason": "no_event"}
    if env["kind"]:
        ref = ("%s#v%d" % (env["event_id"], env["version"]))[:190]
    else:
        ref = idem_ref(evt, raw)
        env["event_id"] = V2.legacy_event_id(ev, ref, channel)
    img = None
    if isinstance(evt.get("image"), dict):
        img = decode_image(evt["image"])
        if img is not None and env["kind"] and len(img) > V2.MAX_IMAGE:
            img = None    # envelope: 2 MB cap (A5)
        evt = dict(evt)
        evt["image"] = {"format": (evt["image"].get("format") or "png"),
                        "present": img is not None}
    is_test = ev == "test" or env["kind"] == "test"
    if is_test:
        # tests are posted to the ADMIN group only; elsewhere logged only
        state = "queued" if channel == "admin" else "test"
    elif env["kind"] or ev in POST_EVENTS:
        state = "queued"
    else:
        state = "ignored"
    try:
        with transaction.atomic():
            row = ShareEvent.objects.create(
                event=ev[:32], ref=ref, channel=channel, state=state, payload=evt,
                image=img, event_id=env["event_id"], version=env["version"],
                action=env["action"], kind=env["kind"],
                parent_event_id=env["parent_event_id"], sent_at=env["sent_at"])
    except IntegrityError:
        V2.record_signature(headers.get("sig"))   # stored before: now a replay
        return 200, {"ok": True, "duplicate": True}
    # recorded only AFTER the row is stored, so a delivery that failed
    # before this point is accepted again on Share's retry (same bytes)
    V2.record_signature(headers.get("sig"))
    if state == "queued":
        schedule(row.id)
    return 200, {"ok": True, "duplicate": False, "id": row.id}


def schedule(event_id):
    if getattr(settings, "SHARE_SYNC", False):
        transaction.on_commit(lambda: process_event(event_id))
    else:
        transaction.on_commit(lambda: threading.Thread(
            target=_safe, args=(process_event, event_id), daemon=True,
            name="share-event").start())


def _safe(fn, *a):
    try:
        fn(*a)
    except Exception as e:  # noqa: BLE001
        log.warning("share: %s failed %s", getattr(fn, "__name__", "?"), type(e).__name__)
    finally:
        from django.db import connection
        connection.close()


# ------------------------------------------------------------------ crypto
def _keypair():
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey
    from cryptography.hazmat.primitives.kdf.hkdf import HKDF
    seed = HKDF(algorithm=hashes.SHA256(), length=32,
                salt=b"assisto-share-bot-v1",
                info=b"x25519-identity").derive(bot_secret().encode("utf-8"))
    priv = X25519PrivateKey.from_private_bytes(seed)
    pub = priv.public_key().public_bytes(serialization.Encoding.Raw,
                                         serialization.PublicFormat.Raw)
    return priv, pub


def public_identity():
    from .halaladz_bot import key_id_of
    _, pub = _keypair()
    return base64.b64encode(pub).decode("ascii"), key_id_of(pub)


def seal(plaintext, peer_pub_b64, kp=None):
    """One per-recipient entry {ciphertext, nonce} from the bot (same
    scheme + AAD as the HalalAdz Help bot / app/lib/crypto/e2e.dart)."""
    from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305

    from .halaladz_bot import _pair_key, key_id_of
    priv, pub = kp or _keypair()
    key = _pair_key(priv, pub, base64.b64decode(peer_pub_b64))
    nonce = os.urandom(12)
    ct = ChaCha20Poly1305(key).encrypt(nonce, plaintext.encode("utf-8"),
                                       key_id_of(pub).encode("utf-8"))
    return {"ciphertext": base64.b64encode(ct).decode("ascii"),
            "nonce": base64.b64encode(nonce).decode("ascii")}


# ------------------------------------------------------------------ groups
def group_for(channel, c=None):
    """The CircleGroup (E2E chat) of a channel, or None."""
    c = c or cfg()
    cg = {"public": c.public_group, "vip": c.vip_group,
          "admin": c.admin_group}.get(channel)
    return cg.circle_group if cg is not None else None


def channel_of_circle_group(gid, c=None):
    c = c or cfg()
    for ch in CHANNELS:
        g = group_for(ch, c)
        if g is not None and g.id == gid:
            return ch
    return None


def is_group_admin(group, user):
    from .models import CircleGroupMember
    if group is None or user is None:
        return False
    return CircleGroupMember.objects.filter(group=group, member=user, role="admin",
                                            status="active").exists()


def membership(group, user):
    from .models import CircleGroupMember
    if group is None or user is None:
        return None
    return CircleGroupMember.objects.filter(group=group, member=user,
                                            status="active").first()


def actor_name(card_group, user, c=None):
    """Hidden managers (the owner) act as the team name, never their own."""
    from . import hidden_admins
    c = c or cfg()
    try:
        if user.id in hidden_admins.hidden_ids_for_circle_group(card_group.id):
            return (c.team_user.name if c.team_user else TEAM_NAME) or TEAM_NAME
    except Exception:  # noqa: BLE001
        pass
    return (getattr(user, "name", "") or TEAM_NAME)[:100]


def join_block(community_group, user):
    """Reason the normal join flow must refuse (VIP / admin group), or None."""
    try:
        c = cfg()
    except Exception:  # noqa: BLE001
        return None
    gid = getattr(community_group, "id", None)
    if gid is None:
        return None
    if c.admin_group_id and gid == c.admin_group_id:
        return "share_admin_only"
    if c.vip_group_id and gid == c.vip_group_id and not vip_active(user):
        return "share_vip_only"
    return None


def join_group(community_group, user, role="member"):
    from .halaladz import join_now
    m = join_now(community_group, user)
    if role == "admin" and m.role != "admin":
        from . import channels_service as CS
        m.role = "admin"
        m.save(update_fields=["role"])
        CS.mirror_member(community_group, user.id, "admin")
    return m


def leave_group(community_group, user_id, keep_admins=True):
    """Server-side removal from a community group + its E2E chat. Admins
    (owner, team, bot) are never removed by the VIP sweep."""
    from .models import CircleGroupMember, CommunityMember
    q = CommunityMember.objects.filter(group=community_group, member_id=user_id,
                                       status="active")
    if keep_admins:
        q = q.exclude(role="admin")
    n = q.update(status="removed")
    if community_group.circle_group_id:
        cq = CircleGroupMember.objects.filter(group_id=community_group.circle_group_id,
                                              member_id=user_id, status="active")
        if keep_admins:
            cq = cq.exclude(role="admin")
        n += cq.update(status="removed")
    return n


# ------------------------------------------------------------------ cards
def _num(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def fmt(x):
    """A price / number for a text line: at most 2 decimals, no trailing
    zeros (fix-25dec: 400.696166 -> "400.7")."""
    v = _num(x)
    if v is None:
        return "—"
    s = ("%.2f" % v).rstrip("0").rstrip(".")
    return "0" if s == "-0" else s


def px(x):
    """fix-25dec: a price inside `levels` / the signal block — a number with
    at most 2 decimals (400.696166 -> 400.7); None / non-numbers unchanged."""
    v = _num(x)
    return round(v, 2) if v is not None else x


_LONG_DEC = None


def round_prices_in_text(s):
    """fix-25dec follow-up: Share's own message text (fallback_text, read by
    older app builds) can carry raw prices like "Stop 400.696"; round every
    number with 3+ decimals to at most 2 (400.696 -> 400.7). Integers and
    1-2 decimal numbers are left exactly as sent."""
    import re
    global _LONG_DEC
    if _LONG_DEC is None:
        _LONG_DEC = re.compile(r"(?<![\d.])(\d+\.\d{3,})(?![\d.])")
    return _LONG_DEC.sub(lambda m: fmt(m.group(1)), s or "")


def disclaimer_in(raw):
    """fix-25dec: what to STORE for a sent disclaimer — {bn, en} stays a
    dict (each side capped), anything else the old capped text."""
    if isinstance(raw, dict):
        return {"bn": str(raw.get("bn") or "")[:600],
                "en": str(raw.get("en") or "")[:600]}
    return str(raw or "")[:600]


def pct(x, signed=True):
    v = _num(x)
    if v is None:
        return "—"
    return ("%+.1f%%" if signed else "%.0f%%") % (v * 100)


def side_of(d):
    s = str(d.get("side") or "").lower()
    if s in ("buy", "sell"):
        return s
    v = str(d.get("verdict") or d.get("direction") or "").lower()
    return "sell" if ("sell" in v or "short" in v) else "buy"


def _levels_from(d):
    return {"entry": _num(d.get("entry")),
            "stop_loss": _num(d.get("stop_loss", d.get("sl"))),
            "target": _num(d.get("take_profit", d.get("target", d.get("tp"))))}


def _points(raw):
    """[{t, v}] from a list of numbers / [t, v] / {t|date, v|close|price}."""
    out = []
    if not isinstance(raw, list):
        return out
    for i, p in enumerate(raw[:500]):
        if isinstance(p, dict):
            v = _num(p.get("v", p.get("close", p.get("price"))))
            t = p.get("t", p.get("date", p.get("time", i)))
        elif isinstance(p, (list, tuple)) and len(p) >= 2:
            t, v = p[0], _num(p[1])
        else:
            t, v = i, _num(p)
        if v is not None:
            out.append({"t": str(t)[:32], "v": v})
    return out


def card_from_event(row, group):
    """A ShareCard (unsaved data dict ready) for a verified event row."""
    from .models import ShareCard
    evt = row.payload or {}
    sig = evt.get("signal") if isinstance(evt.get("signal"), dict) else {}
    data = {"event": row.event, "ref": row.ref, "tier": evt.get("tier") or "",
            "disclaimer": disclaimer_in(evt.get("disclaimer"))}
    if row.event == "new_signal":
        kind = "signal"
        data.update({k: sig.get(k) for k in (
            "code", "published_at", "verdict", "regime", "confidence", "risk_reward",
            "horizon_days", "expected_return")})
        data["levels"] = _levels_from(sig)
        data["side"] = side_of(sig)
    elif row.event in OUTCOME_EVENTS:
        kind = "outcome"
        data.update({k: sig.get(k) for k in ("code", "published_at", "status")})
        data.update({"outcome": evt.get("outcome") or row.event,
                     "net_return": evt.get("net_return", sig.get("outcome_return")),
                     "exit_price": evt.get("exit_price", sig.get("exit_price")),
                     "exit_date": evt.get("exit_date", sig.get("exit_date"))})
        data["levels"] = _levels_from(sig)
        data["side"] = side_of(sig)
    elif row.event == "daily_brief":
        kind = "brief"
        t = evt.get("text") if isinstance(evt.get("text"), dict) else {}
        data.update({"date": evt.get("date"), "text_bn": str(t.get("bn") or "")[:6000],
                     "text_en": str(t.get("en") or "")[:6000],
                     "image_note": str(evt.get("image_note") or "")[:300]})
    elif row.event == "admin_review":
        kind = "admin_review"
        rv = evt.get("review") if isinstance(evt.get("review"), dict) else {}
        src = rv or sig
        data.update({"code": src.get("code") or sig.get("code"),
                     "published_at": src.get("published_at") or sig.get("published_at"),
                     "verdict": src.get("verdict") or sig.get("verdict"),
                     "review_id": rv.get("id", evt.get("review_id")),
                     "reason": str(evt.get("reason") or rv.get("reason") or "")[:1000],
                     "confidence": src.get("confidence")})
        data["levels"] = _levels_from(src)
        data["side"] = side_of(src)
        data["points"] = _points(evt.get("points") or rv.get("points")
                                 or evt.get("price_points") or rv.get("price_points"))[:200]
    else:
        kind = "notice"
        data["text"] = str(evt.get("message") or "")[:2000]
    return ShareCard(kind=kind, channel=row.channel, group=group, event=row,
                     data=data, image=row.image)


def _badge(channel, lang):
    if channel == "vip":
        return {"text": "VIP", "tone": "vip"}
    if channel == "public":
        return {"text": pick(lang, "ফ্রি", "Free"), "tone": "public"}
    if channel == "admin":
        return {"text": pick(lang, "অ্যাডমিন রিভিউ", "Admin review"), "tone": "admin"}
    return None


def _disclaimer_pair(raw):
    """{bn, en} when Share sent the disclaimer per language: a dict (new
    cards) or, on cards stored before fix-25dec, the dict saved as its
    Python text "{'bn': ..., 'en': ...}" (read with ast.literal_eval). A
    text that was cut off (600-char cap) -> {} (= use our own). None when
    it is a plain one-language text."""
    if isinstance(raw, dict):
        return raw
    s = str(raw or "").strip()
    if not s.startswith("{"):
        return None
    try:
        v = ast.literal_eval(s)
    except (ValueError, SyntaxError, TypeError, MemoryError, RecursionError):
        v = None
    return v if isinstance(v, dict) else {}


def _disclaimer(d, lang):
    raw = d.get("disclaimer")
    pair = _disclaimer_pair(raw)
    if pair is not None:     # fix-25dec: only the viewer's language
        mine = str(pair.get("bn" if lang == "bn" else "en") or "").strip()
        return mine or (DISCLAIMER_BN if lang == "bn" else DISCLAIMER_EN)
    theirs = str(raw or "").strip() or DISCLAIMER_EN
    return (DISCLAIMER_BN + "\n" + theirs) if lang == "bn" else theirs


OUTCOME_TXT = {
    "target_hit": ("✅", "টার্গেট ছুঁয়েছে", "target hit"),
    "stop_hit": ("🛑", "স্টপ লস ছুঁয়েছে", "stop loss hit"),
    "time_expired": ("⏱", "সময় শেষে বন্ধ", "closed at time limit"),
    "manual_close": ("✋", "হাতে বন্ধ করা হয়েছে", "closed by hand"),
    "signal_closed": ("☑", "বন্ধ হয়েছে", "closed"),
}


def _api(path):
    return "/api/v1/share/" + path


def _abs(path):
    return "https://api.lifeassisto.com" + path


def card_dict(card, viewer=None, lang="bn", role=None, c=None, snapshot=False):
    """The contract §3 card for ONE viewer (texts in `lang`; actions only
    for admins; per-viewer VIP state for the offer card)."""
    c = c or cfg()
    d = card.data or {}
    out = {"id": card.id, "v": 1, "kind": card.kind, "channel": card.channel or None,
           "title": "", "subtitle": None, "badge": _badge(card.channel, lang),
           "lines": [], "text": None, "levels": None, "chart": None, "image": None,
           "disclaimer": _disclaimer(d, lang), "actions": [], "form": None,
           "decided": None, "status_text": None, "hidden": False,
           "fallback_text": "", "state_url": None,
           "act_url": _api("cards/%d/act" % card.id) if card.id else None,
           "created_at": card.created_at.isoformat() if card.created_at else None}
    lv = d.get("levels") or {}
    if card.image and not card.deleted:
        out["image"] = {"url": _abs(_api("cards/%d/image" % card.id)), "w": None, "h": None}
    if d.get("v2"):        # sharehook: envelope cards (share_v2)
        from . import share_v2 as V2
        V2.render(card, out, d, lang)
        out["fallback_text"] = round_prices_in_text(
            (out["fallback_text"] + "\n" + out["disclaimer"]).strip())
        return out

    def levels(values):
        return {"side": d.get("side") or "buy", "entry": px(values.get("entry")),
                "stop_loss": px(values.get("stop_loss")), "target": px(values.get("target")),
                "currency": "৳"}

    code = str(d.get("code") or "").strip() or "—"
    if card.kind == "signal":
        verdict = d.get("verdict") or pick(lang, "কেনার সেটআপ", "Buy setup")
        out["title"] = "%s · %s" % (code, verdict)
        out["subtitle"] = "%s · %s" % (d.get("published_at") or "", d.get("tier") or card.channel.upper())
        bits = []
        if _num(d.get("confidence")) is not None:
            bits.append(pick(lang, "আস্থা ", "Confidence ") + pct(d["confidence"], False))
        if _num(d.get("risk_reward")) is not None:
            bits.append("R:R " + fmt(d["risk_reward"]))
        if _num(d.get("horizon_days")) is not None:
            bits.append(pick(lang, "%s দিন", "%s days") % fmt(d["horizon_days"]))
        if bits:
            out["lines"].append({"text": " · ".join(bits), "style": "normal"})
        if _num(d.get("expected_return")) is not None:
            out["lines"].append({"text": pick(lang, "সম্ভাব্য আয় ", "Expected return ")
                                 + pct(d["expected_return"]), "style": "good"})
        if d.get("regime"):
            out["lines"].append({"text": pick(lang, "বাজারের ধরন: ", "Market regime: ")
                                 + str(d["regime"]), "style": "muted"})
        out["levels"] = levels(lv)
        out["fallback_text"] = "%s %s · entry %s · stop %s · target %s" % (
            code, verdict, fmt(lv.get("entry")), fmt(lv.get("stop_loss")), fmt(lv.get("target")))
    elif card.kind == "outcome":
        oc = str(d.get("outcome") or d.get("event") or "signal_closed")
        icon, bn, en = OUTCOME_TXT.get(oc, OUTCOME_TXT["signal_closed"])
        out["title"] = "%s %s · %s" % (icon, code, pick(lang, bn, en))
        out["subtitle"] = "%s · %s" % (d.get("published_at") or "", d.get("tier") or card.channel.upper())
        nr = _num(d.get("net_return"))
        if nr is not None:
            out["lines"].append({"text": pick(lang, "নিট ফল ", "Net ") + pct(nr),
                                 "style": "good" if nr > 0 else ("bad" if nr < 0 else "normal")})
        out["lines"].append({"text": pick(lang, "বের হওয়ার দাম %s · %s", "Exit %s · %s") % (
            fmt(d.get("exit_price")), d.get("exit_date") or "—"), "style": "muted"})
        out["levels"] = levels(lv)
        out["fallback_text"] = "%s %s · net %s" % (code, en, pct(nr))
    elif card.kind == "brief":
        out["title"] = pick(lang, "আজকের বাজার বিশ্লেষণ", "Daily market brief")
        out["subtitle"] = str(d.get("date") or "")
        out["text"] = d.get("text_bn") or d.get("text_en") or ""
        if not card.image and d.get("image_note"):
            out["lines"].append({"text": d["image_note"], "style": "muted"})
        out["fallback_text"] = (out["text"] or out["title"])[:1000]
    elif card.kind == "admin_review":
        _review(card, out, d, viewer, lang, role, c)
    elif card.kind == "vip_offer":
        _offer(card, out, viewer, lang, c, snapshot)
    else:
        out["title"] = d.get("title") or "Assisto Share"
        out["text"] = d.get("text") or ""
        out["fallback_text"] = out["text"] or out["title"]
    out["fallback_text"] = round_prices_in_text(
        (out["fallback_text"] + "\n" + out["disclaimer"]).strip())
    return out


def _review(card, out, d, viewer, lang, role, c):
    lv = dict(d.get("levels") or {})
    edited = d.get("edited") or {}
    cur = dict(lv, **{k: v for k, v in edited.items() if v is not None})
    code = str(d.get("code") or "").strip() or "—"
    side = d.get("side") or "buy"
    out["title"] = "%s · %s" % (code, pick(lang, "রিভিউ দরকার", "Needs review"))
    out["subtitle"] = "%s · %s" % (d.get("published_at") or "", pick(
        lang, "কেনা" if side == "buy" else "বিক্রি", "Buy" if side == "buy" else "Sell"))
    if d.get("reason"):
        out["lines"].append({"text": pick(lang, "কারণ: ", "Reason: ") + d["reason"],
                             "style": "normal"})
    if edited:
        out["lines"].append({"text": pick(lang, "অ্যাডমিন লেভেল বদলেছেন (আগে: %s / %s / %s)",
                                          "Levels edited by an admin (was %s / %s / %s)") % (
            fmt(lv.get("entry")), fmt(lv.get("stop_loss")), fmt(lv.get("target"))),
            "style": "muted"})
    if d.get("note"):
        out["lines"].append({"text": pick(lang, "নোট: ", "Note: ") + d["note"], "style": "muted"})
    out["levels"] = {"side": side, "entry": px(cur.get("entry")),
                     "stop_loss": px(cur.get("stop_loss")),
                     "target": px(cur.get("target")), "currency": "৳"}
    if card.image:
        out["chart"] = {"image_url": _abs(_api("cards/%d/image" % card.id))}
        out["image"] = None
    elif d.get("points"):
        out["chart"] = {"points": d["points"],
                        "marks": {k: cur.get(k) for k in ("entry", "stop_loss", "target")
                                  if cur.get(k) is not None}}
    out["state_url"] = _api("cards/%d" % card.id)
    if card.decision:
        verb = {"approve": ("অনুমোদন করেছেন", "Approved"),
                "edit_approve": ("বদলে অনুমোদন করেছেন", "Edited and approved"),
                "reject": ("বাতিল করেছেন", "Rejected")}.get(card.decision, ("", card.decision))
        at = timezone.localtime(card.decided_at) if card.decided_at else None
        when = at.strftime("%d %b %H:%M") if at else ""
        out["decided"] = {"decision": card.decision, "by_name": card.decided_by_name,
                          "at": card.decided_at.isoformat() if card.decided_at else None,
                          "text": (("%s %s · %s" % (card.decided_by_name, verb[0], when))
                                   if lang == "bn" else
                                   ("%s by %s · %s" % (verb[1], card.decided_by_name, when)))}
    last = card.decisions.order_by("-id").first() if card.pk else None
    if last is not None:
        out["status_text"] = {
            "pending": pick(lang, "Assisto Share-এ পাঠানোর অপেক্ষায়",
                            "Waiting to be sent to Assisto Share"),
            "delivered": pick(lang, "Assisto Share-এ পাঠানো হয়েছে", "Sent to Assisto Share"),
            "failed": pick(lang, "Assisto Share-এ পাঠানো যায়নি — টিম দেখছে",
                           "Could not reach Assisto Share — the team is on it"),
        }.get(last.delivery)
    admin = (role == "admin") if role is not None else is_group_admin(card.group, viewer)
    if admin and not card.decision:
        out["actions"] = [
            {"id": "approve", "label_bn": "অনুমোদন", "label_en": "Approve",
             "style": "primary", "type": "post", "disabled": False,
             "confirm_bn": None, "confirm_en": None, "url": None, "buy": None},
            {"id": "edit", "label_bn": "এডিট", "label_en": "Edit",
             "style": "secondary", "type": "edit_sheet", "disabled": False,
             "confirm_bn": None, "confirm_en": None, "url": None, "buy": None},
            {"id": "reject", "label_bn": "বাতিল", "label_en": "Reject",
             "style": "danger", "type": "post", "disabled": False,
             "confirm_bn": "এই সিগন্যাল বাতিল করবেন?", "confirm_en": "Reject this signal?",
             "url": None, "buy": None},
        ]
        out["form"] = {
            "title_bn": "লেভেল ঠিক করুন", "title_en": "Edit levels",
            "fields": [
                {"key": "entry", "label_bn": "এন্ট্রি", "label_en": "Entry",
                 "type": "number", "value": cur.get("entry"), "required": True},
                {"key": "stop_loss", "label_bn": "স্টপ লস", "label_en": "Stop loss",
                 "type": "number", "value": cur.get("stop_loss"), "required": True},
                {"key": "target", "label_bn": "টার্গেট", "label_en": "Target",
                 "type": "number", "value": cur.get("target"), "required": True},
                {"key": "note", "label_bn": "নোট", "label_en": "Note", "type": "text",
                 "value": d.get("note") or "", "required": False, "max_length": 500},
            ],
            "rule": "sell_levels" if side == "sell" else "buy_levels",
            "submit": [
                {"id": "save_approve", "label_bn": "সেভ করে অনুমোদন",
                 "label_en": "Save and approve", "style": "primary"},
                {"id": "save", "label_bn": "শুধু সেভ", "label_en": "Save only",
                 "style": "secondary"},
            ]}
    out["fallback_text"] = "%s review · entry %s · stop %s · target %s" % (
        code, fmt(cur.get("entry")), fmt(cur.get("stop_loss")), fmt(cur.get("target")))


def price_info(c, lang="bn"):
    p = int(c.vip_price_credits or 0)
    days = int(c.vip_days or 30)
    if p <= 0:
        return {"credits": None, "days": days,
                "text_bn": "দাম এখনো ঠিক হয়নি", "text_en": "Price not set yet"}
    return {"credits": p, "days": days,
            "text_bn": "%d ক্রেডিট / %d দিন" % (p, days),
            "text_en": "%d credits / %d days" % (p, days)}


def buy_params(c):
    p = int(c.vip_price_credits or 0)
    if p <= 0 or not c.enabled:
        return None
    days = int(c.vip_days or 30)
    return {"endpoint": _api("vip/buy"), "method": "POST", "product": PRODUCT,
            "price_credits": p, "days": days,
            "confirm_bn": "%d ক্রেডিট দিয়ে %d দিনের VIP কিনবেন?" % (p, days),
            "confirm_en": "Buy %d days of VIP for %d credits?" % (days, p)}


def _offer(card, out, viewer, lang, c, snapshot):
    out["state_url"] = _api("cards/%d" % card.id)
    out["badge"] = {"text": "VIP", "tone": "vip"}
    out["title"] = "Assisto Share VIP"
    out["lines"] = [
        {"text": pick(lang, "সব সিগন্যাল সাথে সাথে (ফ্রি গ্রুপে দিনে একটি, দেরিতে)",
                      "Every signal at once (the free group gets one a day, delayed)"),
         "style": "normal"},
        {"text": pick(lang, "প্রিমিয়াম দৈনিক বিশ্লেষণ ও প্রতিটি সিগন্যালের ফল",
                      "Premium daily brief and every signal's result"), "style": "normal"},
    ]
    pi = price_info(c, lang)
    out["lines"].append({"text": pick(lang, pi["text_bn"], pi["text_en"]), "style": "bold"})
    st = vip_row(viewer) if viewer is not None else None
    active = st is not None and st.expires_at > timezone.now()
    if active:
        at = timezone.localtime(st.expires_at).strftime("%d %b %Y")
        out["lines"].append({"text": pick(lang, "আপনার VIP চালু · %s পর্যন্ত",
                                          "Your VIP is on · until %s") % at, "style": "good"})
    bp = buy_params(c)
    if active:
        lbn, len_ = "VIP বাড়ান", "Extend VIP"
    else:
        lbn, len_ = "VIP কিনুন", "Buy VIP"
    if bp:
        lbn += " · %d ক্রেডিট" % bp["price_credits"]
        len_ += " · %d credits" % bp["price_credits"]
    else:
        lbn, len_ = "দাম এখনো ঠিক হয়নি", "Price not set yet"
    out["actions"] = [{"id": "buy_vip", "type": "buy", "style": "primary",
                       "label_bn": lbn, "label_en": len_, "disabled": bp is None,
                       "confirm_bn": None, "confirm_en": None, "url": None, "buy": bp}]
    out["hidden"] = not c.enabled
    out["fallback_text"] = "Assisto Share VIP · " + pick(lang, pi["text_bn"], pi["text_en"])


# ------------------------------------------------------------------ posting
def _payload(card, viewer, lang, role, c):
    return json.dumps({"type": "card", "v": 1, "card_id": card.id,
                       "card": card_dict(card, viewer, lang, role=role, c=c, snapshot=True)},
                      ensure_ascii=False, separators=(",", ":"))


def post_card(card, c=None, pin=False):
    """Seal the card from the bot to every ACTIVE member with a key, store
    it as one group message, notify. Returns the CircleMessage or None."""
    from . import e2_keys, push
    from .models import CircleGroup, CircleMessage, CircleGroupMember
    c = c or cfg()
    bot, g = c.bot_user, card.group
    if bot is None or g is None or not bot_secret():
        return None
    if card.pk is None:
        card.save()
    kp = _keypair()
    _, kid = public_identity()
    per, ids = {}, []
    for m in CircleGroupMember.objects.filter(group=g, status="active").exclude(
            member_id=bot.id).select_related("member"):
        pub, _k, _s = e2_keys.key_of(m.member_id)
        if not pub:
            continue
        try:
            per[str(m.id)] = seal(_payload(card, m.member, _lang(m.member), m.role, c), pub, kp)
            ids.append(m.id)
        except Exception:  # noqa: BLE001
            continue
    if not per:
        return None
    first = per[str(ids[0])]
    msg = CircleMessage.objects.create(
        member=None, sender=bot, group=g, recipient_ids=ids, content_type="card",
        ciphertext=first["ciphertext"], nonce=first["nonce"], sender_key_id=kid,
        scheme=SCHEME, per_recipient=per, client_msg_id=("share-%d-%d" % (card.id, int(time.time() * 1000)))[:64])
    card.message = msg
    card.save(update_fields=["message"])
    if pin:
        g = CircleGroup.objects.get(pk=g.pk)
        pins = [p for p in (g.pinned_ids or []) if p != msg.id][-4:] + [msg.id]
        g.pinned_ids = pins
        g.save(update_fields=["pinned_ids"])
        msg.pinned = True
        msg.save(update_fields=["pinned"])
    try:
        push.hook_group_message(bot, g, msg)
    except Exception:  # noqa: BLE001
        pass
    return msg


def _lang(user):
    return "en" if getattr(user, "language", "bn") == "en" else "bn"


def reseal_new_members(c=None, now=None):
    """A member who joined after a card was posted gets the pinned VIP card
    and the recent cards (last RESEAL_RECENT, RESEAL_DAYS) re-sealed to
    their key — the bot is the sender, so only the server can do it.
    Returns how many copies were added."""
    from . import e2_keys
    from .models import CircleGroupMember, ShareCard
    c = c or cfg()
    if not c.enabled or c.bot_user_id is None or not bot_secret():
        return 0
    now = now or timezone.now()
    kp, added = None, 0
    oc = c.offer_card
    if oc is not None and oc.message_id is None and oc.group_id:
        # nobody had a key when share_setup ran: post + pin it now
        if post_card(oc, c, pin=True) is not None:
            added += 1
    for ch in CHANNELS:
        g = group_for(ch, c)
        if g is None:
            continue
        members = list(CircleGroupMember.objects.filter(group=g, status="active").exclude(
            member_id=c.bot_user_id).select_related("member"))
        cards = list(ShareCard.objects.filter(
            group=g, message__isnull=False,
            created_at__gte=now - timedelta(days=RESEAL_DAYS)).select_related(
            "message").order_by("-id")[:RESEAL_RECENT])
        if c.offer_card_id and c.offer_card.group_id == g.id and c.offer_card.message_id \
                and all(x.id != c.offer_card_id for x in cards):
            cards.append(c.offer_card)
        pubs = {}     # member id -> key ('' = no key): one lookup per run

        def pub_of(m):
            if m.id not in pubs:
                pubs[m.id] = e2_keys.key_of(m.member_id)[0] or ""
            return pubs[m.id]
        for card in cards:
            msg = card.message
            per = dict(msg.per_recipient or {})
            missing = [m for m in members if str(m.id) not in per and pub_of(m)]
            if not missing:
                continue
            rids = list(msg.recipient_ids or [])
            for m in missing:
                kp = kp or _keypair()
                per[str(m.id)] = seal(_payload(card, m.member, _lang(m.member), m.role, c),
                                      pub_of(m), kp)
                if m.id not in rids:
                    rids.append(m.id)
                added += 1
            msg.per_recipient, msg.recipient_ids = per, rids
            msg.save(update_fields=["per_recipient", "recipient_ids"])
    return added


def process_event(event_id):
    """Post one queued event (idempotent: claimed by a state update)."""
    from .models import ShareEvent
    n = ShareEvent.objects.filter(pk=event_id, state="queued").update(state="working")
    if not n:
        return None
    row = ShareEvent.objects.get(pk=event_id)
    row.attempts += 1
    try:
        st, why = _process(row)
    except Exception as e:  # noqa: BLE001
        st, why = ("queued" if row.attempts < 5 else "failed"), type(e).__name__
        log.warning("share: event %s failed %s", event_id, why)
    if st == "done" and (row.event == "test" or row.kind == "test"):
        st = "test"       # Owner Admin shows "test received" (posted to admin)
    row.state, row.error = st, (why or "")[:200]
    row.processed_at = timezone.now()
    row.save(update_fields=["state", "error", "attempts", "processed_at", "card"])
    return row


def _process(row):
    if row.kind:           # sharehook: A1-A6 envelope (event_id/version/action)
        from . import share_v2 as V2
        return V2.process(row)
    c = cfg()
    # sharehook: the ADMIN group (owner + his admins only) is fed even while
    # the switch is OFF, so a test from Share is seen before anything goes
    # public; public / VIP stay off until the owner turns the switch on.
    if not c.enabled and row.channel != "admin":
        return "off", "switch_off"
    if row.event == "admin_review" and row.channel != "admin":
        return "ignored", "review_not_admin_channel"
    g = group_for(row.channel, c)
    if g is None:
        return "failed", "no_group"
    if c.bot_user_id is None or not bot_secret():
        return "failed", "no_bot"
    card = card_from_event(row, g)
    card.save()
    row.card = card
    msg = post_card(card, c)
    if msg is None:
        return "done", "no_recipients"
    return "done", ""


# ------------------------------------------------------------------ act
def validate_levels(values, side):
    """(clean dict, errors {field: reason})."""
    errors, clean = {}, {}
    for k in ("entry", "stop_loss", "target"):
        v = values.get(k)
        if v in (None, ""):
            errors[k] = "required"
            continue
        n = _num(v)
        if n is None:
            errors[k] = "required"
        elif n <= 0:
            errors[k] = "positive"
        else:
            clean[k] = n
    note = values.get("note")
    note = "" if note is None else str(note).strip()
    if len(note) > 500:
        errors["note"] = "too_long"
    clean["note"] = note[:500]
    if not errors:
        e, s, t = clean["entry"], clean["stop_loss"], clean["target"]
        if side == "sell":
            if not s > e:
                errors["stop_loss"] = "sell_order"
            if not t < e:
                errors["target"] = "sell_order"
        else:
            if not s < e:
                errors["stop_loss"] = "buy_order"
            if not t > e:
                errors["target"] = "buy_order"
    return clean, errors


def act(card_id, user, action, values, lang="bn"):
    """(http status, body). Admin-only, row-locked, idempotent."""
    from .models import ShareCard, ShareDecision
    values = values if isinstance(values, dict) else {}
    with transaction.atomic():
        card = ShareCard.objects.select_for_update().filter(pk=card_id).first()
        if card is None or card.group is None or membership(card.group, user) is None:
            return 404, err_body("not_found")
        if card.kind != "admin_review" or action not in DECISIONS:
            return 400, err_body("bad_action", card=card_dict(card, user, lang))
        if not is_group_admin(card.group, user):
            return 403, err_body("not_admin")
        if card.decision:
            return 409, err_body("already_decided", card=card_dict(card, user, lang))
        d = dict(card.data or {})
        if action in ("save", "save_approve"):
            clean, errors = validate_levels(values, d.get("side") or "buy")
            if errors:
                return 400, err_body("invalid", errors={
                    k: {"bn": FIELD_ERR[r][0], "en": FIELD_ERR[r][1]} for k, r in errors.items()},
                    card=card_dict(card, user, lang))
            d["edited"] = {k: clean[k] for k in ("entry", "stop_loss", "target")}
            d["note"] = clean["note"]
            card.data = d
        name = actor_name(card.group, user)
        now = timezone.now()
        if action != "save":
            card.decision = {"approve": "approve", "reject": "reject",
                             "save_approve": "edit_approve"}[action]
            card.decided_by, card.decided_by_name, card.decided_at = user, name, now
        last = card.decisions.order_by("-id").first()
        sent_values = {k: (d.get("edited") or {}).get(k) for k in ("entry", "stop_loss", "target")}
        sent_values["note"] = d.get("note") or ""
        if (action == "save" and last is not None and last.action == "save"
                and last.values == sent_values and (now - last.created_at).total_seconds() < 30):
            dec = last            # a double tap on "Save only": one decision
        else:
            dec = ShareDecision.objects.create(card=card, action=action, values=sent_values,
                                               by=user, by_name=name)
        card.save()
        did = dec.id
    _schedule_delivery(did)
    card.refresh_from_db()
    return 200, {"ok": True, "card": card_dict(card, user, lang)}


def _schedule_delivery(decision_id):
    if getattr(settings, "SHARE_SYNC", False):
        transaction.on_commit(lambda: deliver(decision_id))
    else:
        transaction.on_commit(lambda: threading.Thread(
            target=_safe, args=(deliver, decision_id), daemon=True,
            name="share-decision").start())


# ------------------------------------------------------------- delivery
def decision_url(c=None):
    c = c or cfg()
    return (c.decision_url or getattr(settings, "SHARE_DECISION_URL", "") or "").strip()


def _fill(tpl, ctx):
    if isinstance(tpl, dict):
        return {k: _fill(v, ctx) for k, v in tpl.items()}
    if isinstance(tpl, list):
        return [_fill(v, ctx) for v in tpl]
    if isinstance(tpl, str):
        m = re.fullmatch(r"\{(\w+)\}", tpl)
        if m and m.group(1) in ctx:
            return ctx[m.group(1)]
        return re.sub(r"\{(\w+)\}", lambda x: "" if ctx.get(x.group(1)) is None
                      else str(ctx.get(x.group(1), x.group(0))), tpl)
    return tpl


def template(c=None):
    c = c or cfg()
    try:
        t = json.loads(c.decision_template) if (c.decision_template or "").strip() else None
    except ValueError:
        t = None
    return t if isinstance(t, (dict, list)) else DEFAULT_TEMPLATE


def decision_payload(dec, c=None):
    card = dec.card
    d = card.data or {}
    lv = d.get("levels") or {}
    v = dec.values or {}
    final = {k: (v.get(k) if v.get(k) is not None else lv.get(k))
             for k in ("entry", "stop_loss", "target")}
    ctx = {"decision": {"approve": "approve", "reject": "reject", "save": "edit",
                        "save_approve": "edit_approve"}.get(dec.action, dec.action),
           "action": dec.action, "ref": d.get("ref") or "",
           "review_id": d.get("review_id") if d.get("review_id") is not None else (d.get("ref") or ""),
           "code": d.get("code") or "", "side": d.get("side") or "buy",
           "entry": final["entry"], "stop_loss": final["stop_loss"], "target": final["target"],
           "orig_entry": lv.get("entry"), "orig_stop_loss": lv.get("stop_loss"),
           "orig_target": lv.get("target"), "note": v.get("note") or "",
           "by_name": dec.by_name, "at": dec.created_at.isoformat(),
           "card_id": card.id, "decision_id": dec.id}
    return _fill(template(c), ctx)


def deliver(decision_id, now=None, post=None):
    """Send one decision to Assisto Share. No handler URL yet -> stays
    pending (no attempt counted). Returns the delivery state."""
    from .models import ShareDecision
    c = cfg()
    url = decision_url(c)
    now = now or timezone.now()
    with transaction.atomic():
        dec = ShareDecision.objects.select_for_update().select_related("card").filter(
            pk=decision_id).first()
        if dec is None or dec.delivery == "delivered":
            return dec.delivery if dec else None
        if not url:
            return "pending"
        if not url.startswith("https://"):
            dec.last_error = "url_not_https"
            dec.save(update_fields=["last_error"])
            return "pending"
        raw = json.dumps(decision_payload(dec, c), ensure_ascii=False,
                         separators=(",", ":")).encode("utf-8")
        hdr = {"Content-Type": "application/json", "User-Agent": "Assisto-Share/1",
               "X-Assisto-Event": "admin_decision", "X-Assisto-Channel": "admin"}
        mode = (c.decision_auth or "both").lower()
        key = str(getattr(settings, "SHARE_API_KEY", "") or "")
        if mode in ("api_key", "both") and key:
            hdr["X-Api-Key"] = key
        sec = secret_for("admin")
        if mode in ("hmac", "both") and sec:
            ts = str(int(time.time()))
            hdr["X-Assisto-Timestamp"] = ts
            hdr["X-Assisto-Signature"] = "sha256=" + hmac.new(
                sec.encode("utf-8"), ts.encode("ascii") + b"." + raw,
                hashlib.sha256).hexdigest()
        from .halaladz import _post
        code, _js = (post or _post)(url, raw, hdr, 10)
        dec.attempts += 1
        dec.last_status = int(code or 0)
        if 200 <= int(code or 0) < 300:
            dec.delivery, dec.delivered_at, dec.last_error = "delivered", now, ""
        else:
            dec.last_error = ("http_%s" % code) if code else "network"
            if dec.attempts >= DELIVERY_MAX_ATTEMPTS:
                dec.delivery = "failed"
            dec.next_at = now + timedelta(minutes=min(60, 2 ** min(dec.attempts, 6)))
        dec.save()
        return dec.delivery


def retry_deliveries(now=None, post=None, force=False):
    from django.db.models import Q

    from .models import ShareDecision
    if not decision_url():
        return 0
    now = now or timezone.now()
    q = ShareDecision.objects.filter(delivery="pending")
    if force:
        q = ShareDecision.objects.filter(delivery__in=("pending", "failed"))
        q.filter(delivery="failed").update(delivery="pending", attempts=0)
    else:
        q = q.filter(Q(next_at__isnull=True) | Q(next_at__lte=now))
    n = 0
    for did in list(q.order_by("id").values_list("id", flat=True)[:50]):
        if deliver(did, now=now, post=post) == "delivered":
            n += 1
    return n


# ------------------------------------------------------------------ VIP
def vip_row(user):
    from .models import ShareVip
    if user is None or not getattr(user, "pk", None):
        return None
    return ShareVip.objects.filter(user_id=user.pk).first()


def vip_active(user, now=None):
    r = vip_row(user)
    return r is not None and r.expires_at > (now or timezone.now())


def vip_state(user, lang="bn", c=None):
    c = c or cfg()
    r = vip_row(user)
    now = timezone.now()
    active = r is not None and r.expires_at > now
    vg = c.vip_group
    if active:
        at = timezone.localtime(r.expires_at).strftime("%d %b %Y")
        txt = pick(lang, "VIP চালু · %s পর্যন্ত" % at, "VIP on · until %s" % at)
    elif r is not None:
        txt = pick(lang, "VIP শেষ হয়েছে", "VIP ended")
    else:
        txt = pick(lang, "VIP নেই", "No VIP")
    bp = buy_params(c)
    return {"enabled": bool(c.enabled), "active": active,
            "expires_at": r.expires_at.isoformat() if r else None,
            "days_left": max(0, int((r.expires_at - now).total_seconds() // 86400)) if active else 0,
            "status_text": txt, "price": price_info(c, lang),
            "can_buy": bp is not None, "buy": bp,
            "vip_group_id": vg.circle_group_id if vg is not None else None}


def extend(user, days, c=None, now=None):
    """Add `days` to the user's VIP (from now or from the current expiry)
    and put them in the VIP group. Returns the ShareVip row."""
    from .models import ShareVip
    c = c or cfg()
    now = now or timezone.now()
    with transaction.atomic():
        r = ShareVip.objects.select_for_update().filter(user=user).first()
        base = max(now, r.expires_at) if r is not None else now
        exp = base + timedelta(days=int(days))
        if r is None:
            r = ShareVip.objects.create(user=user, expires_at=exp)
        else:
            r.expires_at = exp
            r.removed_for = None
            r.save(update_fields=["expires_at", "removed_for", "updated_at"])
    if c.vip_group is not None:
        join_group(c.vip_group, user)
    return r


def grant(user, days, by=None, c=None):
    """Owner Admin: give `days` of VIP by hand (logged as a purchase row)."""
    from .models import ShareVipPurchase
    days = max(1, min(int(days), 3650))
    r = extend(user, days, c)
    ShareVipPurchase.objects.create(user=user, idem="owner-%d-%d" % (
        int(time.time() * 1000), (by.pk if by else 0)), source="owner", days=days,
        credits=0, ok=True, granted_by=by, expires_after=r.expires_at)
    return r


def buy(user, product, idem, lang="bn"):
    """(http status, body) — credits (bought only) through billing.charge,
    the Profit Guard included; the same idem charges once."""
    from . import billing
    from .models import ShareVipPurchase
    c = cfg()
    if not c.enabled:
        return 503, err_body("off")
    if product != PRODUCT:
        return 400, err_body("bad_action")
    price, days = int(c.vip_price_credits or 0), int(c.vip_days or 30)
    if price <= 0:
        return 409, err_body("price_not_set")
    idem = (str(idem or "").strip() or "auto-%d" % int(time.time()))[:64]
    prev = ShareVipPurchase.objects.filter(user=user, idem=idem).first()
    if prev is not None and prev.ok:
        user.refresh_from_db(fields=["ai_credits"])
        return 200, {"ok": True, "duplicate": True, "vip": vip_state(user, lang, c),
                     "charged": prev.credits, "balance": int(user.ai_credits or 0)}
    try:
        with transaction.atomic():
            p = ShareVipPurchase.objects.create(user=user, idem=idem, source="buy",
                                                days=days, credits=price)
    except IntegrityError:
        return 409, err_body("bad_action")
    res = billing.charge(user, "share_vip", exact=price, paid_only=True,
                         note="Assisto Share VIP %d days" % days)
    if not res.get("ok") or int(res.get("charged") or 0) < price:
        p.delete()
        reason = res.get("reason") or "insufficient"
        if reason == "guard_over":
            return 429, err_body("guard_over")
        return 402, err_body("insufficient", need=price, balance=int(res.get("balance") or 0),
                             topup_route="credits")
    r = extend(user, days, c)
    p.ok, p.spend_ref, p.expires_after = True, str(res.get("spend_ref") or "")[:64], r.expires_at
    p.save(update_fields=["ok", "spend_ref", "expires_after"])
    return 200, {"ok": True, "vip": vip_state(user, lang, c), "charged": price,
                 "balance": int(res.get("balance") or 0)}


def _push(user, kind, tb, te, bb, be, group=None):
    """route share_vip opens My Circle; group_id / chat_id name the chat to
    open (the VIP group for reminders, the Market Analysis group — where
    the VIP card is — once VIP ended)."""
    from . import push
    data = {"route": "share_vip"}
    if group is not None:
        data.update({"chat_kind": "group", "chat_id": group.id, "group_id": group.id})
    return push.safe_push(user, kind, tb, te, bb, be, data=data)


def vip_sweep(now=None, c=None):
    """Reminders 3 days and 1 day before expiry (once each per expiry date)
    and removal from the VIP group at expiry. Returns counts."""
    from .models import ShareVip
    c = c or cfg()
    now = now or timezone.now()
    out = {"r3": 0, "r1": 0, "removed": 0}
    for r in ShareVip.objects.filter(expires_at__gt=now,
                                     expires_at__lte=now + timedelta(days=3)).select_related("user"):
        left = r.expires_at - now
        if left <= timedelta(days=1):
            if r.reminded_1d_for != r.expires_at:
                _push(r.user, "share_vip_reminder", "VIP কাল শেষ হবে", "VIP ends tomorrow",
                      "Assisto Share VIP চালু রাখতে আজই বাড়ান।",
                      "Extend today to keep Assisto Share VIP.", group=group_for("vip", c))
                r.reminded_1d_for = r.expires_at
                if r.reminded_3d_for != r.expires_at:
                    r.reminded_3d_for = r.expires_at
                r.save(update_fields=["reminded_1d_for", "reminded_3d_for"])
                out["r1"] += 1
        elif r.reminded_3d_for != r.expires_at:
            _push(r.user, "share_vip_reminder", "VIP ৩ দিনে শেষ হবে", "VIP ends in 3 days",
                  "Assisto Share VIP বাড়াতে Market Analysis গ্রুপের VIP কার্ডে চাপুন।",
                  "Tap the VIP card in the Market Analysis group to extend.",
                  group=group_for("vip", c))
            r.reminded_3d_for = r.expires_at
            r.save(update_fields=["reminded_3d_for"])
            out["r3"] += 1
    for r in ShareVip.objects.filter(expires_at__lte=now).select_related("user"):
        if r.removed_for == r.expires_at:
            continue
        if c.vip_group is not None:
            leave_group(c.vip_group, r.user_id)
        _push(r.user, "share_vip_ended", "VIP শেষ হয়েছে", "VIP ended",
              "আপনাকে VIP গ্রুপ থেকে সরানো হয়েছে। আবার কিনলে সাথে সাথে ফিরে আসবেন।",
              "You were removed from the VIP group. Buy again to come back at once.",
              group=group_for("public", c))
        r.removed_for = r.expires_at
        r.save(update_fields=["removed_for"])
        out["removed"] += 1
    return out


def requeue_stuck(now=None):
    """Events left 'queued' (thread died) or 'working' (> 10 min) -> posted
    by the tick. Returns how many were processed."""
    from .models import ShareEvent
    now = now or timezone.now()
    ShareEvent.objects.filter(state="working", received_at__lte=now - timedelta(minutes=10),
                              attempts__lt=5).update(state="queued")
    n = 0
    for eid in list(ShareEvent.objects.filter(
            state="queued", received_at__lte=now - timedelta(seconds=30)).order_by("id")
            .values_list("id", flat=True)[:20]):
        if process_event(eid) is not None:
            n += 1
    return n


def tick(now=None):
    """share_tick (inside minute_jobs). Cheap when nothing to do."""
    from . import share_v2 as V2
    out = {"waiting": V2.requeue_waiting()}
    out.update({"events": requeue_stuck(now), "deliveries": retry_deliveries(now)})
    c = cfg()
    out.update(vip_sweep(now, c))
    try:
        out["offer"] = 1 if refresh_offer(c, now) is not None else 0
    except Exception as e:  # noqa: BLE001
        log.warning("share: offer refresh failed %s", type(e).__name__)
        out["offer"] = 0
    try:
        out["resealed"] = reseal_new_members(c, now)
    except Exception as e:  # noqa: BLE001
        log.warning("share: reseal failed %s", type(e).__name__)
        out["resealed"] = 0
    return out


# ------------------------------------------------------------- hiding
def hidden_circle_group_ids(user, c=None):
    """While the switch is OFF the Share groups are left out of the group
    lists — except for that group's own admins (owner, team, admins he
    added), so the owner can still prepare and test. Never raises."""
    try:
        c = c or cfg()
        if c.enabled:
            return set()
        out = set()
        for ch in CHANNELS:
            g = group_for(ch, c)
            if g is not None and not is_group_admin(g, user):
                out.add(g.id)
        return out
    except Exception:  # noqa: BLE001
        return set()


def hidden_community_group_ids(user, c=None):
    try:
        c = c or cfg()
        if c.enabled:
            return set()
        hid = hidden_circle_group_ids(user, c)
        return {cg.id for cg in (c.public_group, c.vip_group, c.admin_group)
                if cg is not None and cg.circle_group_id in hid}
    except Exception:  # noqa: BLE001
        return set()


def hidden_community_ids(user, c=None):
    """Share communities whose every group is hidden for this user."""
    try:
        c = c or cfg()
        if c.enabled:
            return set()
        hid = hidden_community_group_ids(user, c)
        out = set()
        for com in (c.community, c.admin_community):
            if com is None:
                continue
            ids = set(com.groups.values_list("id", flat=True))
            if ids and ids <= hid:
                out.add(com.id)
        return out
    except Exception:  # noqa: BLE001
        return set()


OFFER_KEEP_WITHIN = 15        # messages: the pinned card stays on the first page
OFFER_MIN_GAP = timedelta(hours=6)


def refresh_offer(c=None, now=None, force=False):
    """Keep the pinned VIP card inside the first page of the Market Analysis
    chat: when more than OFFER_KEEP_WITHIN newer messages pushed it down
    (and its copy is older than OFFER_MIN_GAP), the bot posts the SAME card
    (same id, same state_url) again, pins the new copy and deletes the old
    copy. Returns the new message or None."""
    from .models import CircleGroup, CircleMessage
    c = c or cfg()
    oc = c.offer_card
    if not c.enabled or oc is None or oc.message_id is None or not bot_secret():
        return None
    now = now or timezone.now()
    old = oc.message
    if not force:
        if now - old.created_at < OFFER_MIN_GAP:
            return None
        newer = CircleMessage.objects.filter(group_id=old.group_id, id__gt=old.id).count()
        if newer <= OFFER_KEEP_WITHIN:
            return None
    msg = post_card(oc, c, pin=True)
    if msg is None:
        return None
    g = CircleGroup.objects.get(pk=old.group_id)
    g.pinned_ids = [p for p in (g.pinned_ids or []) if p != old.id]
    g.save(update_fields=["pinned_ids"])
    CircleMessage.objects.filter(pk=old.pk).delete()
    return msg


# ------------------------------------------------------------------ home
def home(user, lang="bn"):
    c = cfg()
    groups = []
    names = {"public": "Assisto Share Market Analysis", "vip": "Assisto Share VIP",
             "admin": "Assisto Share Admin"}
    for ch, cg in (("public", c.public_group), ("vip", c.vip_group), ("admin", c.admin_group)):
        if cg is None:
            continue
        joined = membership(cg.circle_group, user) is not None if cg.circle_group_id else False
        if ch == "admin" and not joined:
            continue
        groups.append({"key": ch, "name": cg.name or names[ch],
                       "community_id": cg.community_id, "community_group_id": cg.id,
                       "circle_group_id": cg.circle_group_id, "joined": joined,
                       "can_join": (ch == "public" and not joined and c.enabled)})
    return {"enabled": bool(c.enabled), "groups": groups, "vip": vip_state(user, lang, c)}


def join_public(user):
    c = cfg()
    if not c.enabled:
        return 503, err_body("off")
    if c.public_group is None:
        return 404, err_body("not_found")
    join_group(c.public_group, user)
    try:
        reseal_new_members(c)
    except Exception:  # noqa: BLE001
        pass
    return 200, {"ok": True, "circle_group_id": c.public_group.circle_group_id}
