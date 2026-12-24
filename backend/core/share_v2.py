"""share_v2 — the A1-A6 envelope on top of core/share.py (sharehook, 22 Dec).

Share (QUESTIONS.md A1-A6, accepted 22 Dec) now sends every outbox post with
  event_id         stable id of the logical post (same on Telegram)
  version          +1 on every change (create = 1); the highest one wins
  action           create | edit | delete
  kind             signal | signal_update | brief | news | post | scorecard | test
  parent_event_id  (signal_update) the signal card it changes
  sent_at          ISO time the post was approved
  text {bn, en}    ready wording; image_url (https, allow-listed host, 2 MB)

How it lands (same bot, same three E2E groups, same app card renderer):
  * ONE ShareCard per (channel, event_id) — DB unique — so the same event_id
    never makes two posts, whatever order the versions arrive in.
  * create (or the first version we see, even an edit) -> the bot posts the
    card (one normal group push).
  * a higher version (edit) -> the card's data is replaced and the bot's
    SAME group message is re-sealed in place to the members who got it
    (edited_at set, like a member editing their own group text). No push.
    Every v2 card also carries `state_url`, so the app fetches the fresh
    card from GET share/cards/<id> anyway (contract §2 rule 2).
  * delete -> the card becomes a tombstone (GET card says hidden: true) and
    the group message is deleted for everyone (ciphertext gone, the app
    shows its normal "message deleted" bubble). A later/older version of a
    deleted post is ignored.
  * a lower or equal version than the one applied -> ignored, logged
    (state "ignored", error "old_version").
  * signal_update -> the parent signal card's status + `updates` change
    (parent re-sealed, no push) and the bot posts a short reply card under
    it (one push; NOT a reply_to — app 10422 quotes a card as raw JSON — the
    link is `parent_card_id` in the reply card). An update that arrives
    before its parent waits (state "waiting") and is applied as soon as
    the parent is posted (or by share_tick).
Processing is serialized on the ShareConfig row (low volume) so two
versions of one post never race.
"""
from __future__ import annotations

import hashlib
import ipaddress
import logging
import urllib.parse
import urllib.request
from datetime import timedelta
from datetime import timezone as dt_timezone

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from django.utils.dateparse import parse_datetime

log = logging.getLogger("core.share")

KINDS = ("signal", "signal_update", "brief", "news", "post", "scorecard", "test")
ACTIONS = ("create", "edit", "delete")
MAX_IMAGE = 2 * 1024 * 1024
IMAGE_TIMEOUT_S = 10
REPLAY_WINDOW = timedelta(minutes=10)
EVENT_ID_MAX = 80
CARD_KIND = {"test": "notice"}        # ShareCard.kind for each envelope kind
STATUS_TXT = {
    "pending": ("অপেক্ষায়", "Pending"),     # fix-25dec
    "open": ("চালু", "Open"),
    "entry_hit": ("এন্ট্রি হয়েছে", "Entry hit"),
    "stopped": ("স্টপ লস ছুঁয়েছে", "Stop loss hit"),
    "sl_hit": ("স্টপ লস ছুঁয়েছে", "Stop loss hit"),
    "closed": ("বন্ধ", "Closed"),
    "exited": ("বের হয়ে গেছে", "Exited"),
    "expired": ("মেয়াদ শেষ", "Expired"),
    "hit": ("টার্গেট ছুঁয়েছে", "Target hit"),
}
UPDATE_TXT = {
    "entry": ("✅", "এন্ট্রি হয়েছে", "Entry hit"),
    "tp": ("🎯", "টার্গেট %s ছুঁয়েছে", "Target %s hit"),
    "sl": ("🛑", "স্টপ লস ছুঁয়েছে", "Stop loss hit"),
    "exit": ("↩", "বের হয়ে গেছে", "Exited"),
    "closed": ("☑", "সিগন্যাল বন্ধ", "Signal closed"),
}
KIND_TITLE = {
    "brief": ("আজকের বাজার বিশ্লেষণ", "Daily market brief"),
    "news": ("বাজারের খবর", "Market news"),
    "post": ("Assisto Share", "Assisto Share"),
    "scorecard": ("ফলাফলের হিসাব", "Scorecard"),
    "test": ("টেস্ট বার্তা", "Test message"),
}


# ------------------------------------------------------------------ receive
def _sig_hash(sig_header):
    return hashlib.sha256(str(sig_header or "").strip().lower().encode("utf-8")).hexdigest()


def is_replay(sig_header):
    """True when this exact signature was RECORDED within the last 10 min.
    Read-only: a delivery that failed before it was stored (crash, 5xx,
    killed worker) is never recorded, so Share's retry with the same signed
    bytes is still accepted."""
    from .models import ShareSeenSig
    return ShareSeenSig.objects.filter(
        sig=_sig_hash(sig_header), seen_at__gte=timezone.now() - REPLAY_WINDOW).exists()


def record_signature(sig_header):
    """Remember a signature once its delivery is stored (or found to be a
    duplicate). Purges rows older than 10 min. Never raises."""
    from .models import ShareSeenSig
    now = timezone.now()
    try:
        ShareSeenSig.objects.filter(seen_at__lt=now - REPLAY_WINDOW).delete()
        ShareSeenSig.objects.update_or_create(sig=_sig_hash(sig_header),
                                              defaults={"seen_at": now})
    except Exception as e:  # noqa: BLE001
        log.warning("share: signature record failed %s", type(e).__name__)


def legacy_event_id(ev, ref, channel):
    """Old-contract payloads (no event_id): the guide's idempotency tuple."""
    eid = "%s:%s:%s" % (ev, ref, channel)
    if len(eid) > 120:
        eid = "h:" + hashlib.sha256(eid.encode("utf-8")).hexdigest()[:60]
    return eid


def _clean_id(v):
    s = str(v or "").strip()
    return s if 0 < len(s) <= EVENT_ID_MAX and s.isprintable() else ""


def envelope(evt, channel, raw):
    """({event_id, version, action, kind, parent_event_id, sent_at}, error).
    kind "" = an old-contract payload (event_id is derived by the caller)."""
    out = {"event_id": "", "version": 1, "action": "create", "kind": "",
           "parent_event_id": "", "sent_at": None}
    if evt.get("event_id") in (None, ""):
        return out, None
    eid = _clean_id(evt.get("event_id"))
    if not eid:
        return out, "bad_event_id"
    try:
        ver = int(evt.get("version", 1))
    except (TypeError, ValueError):
        return out, "bad_version"
    if not 1 <= ver <= 2_000_000_000:
        return out, "bad_version"
    act = str(evt.get("action") or "create").strip().lower()
    if act not in ACTIONS:
        return out, "bad_action"
    kind = str(evt.get("kind") or "").strip().lower()
    if kind not in KINDS:
        kind = "signal" if isinstance(evt.get("signal"), dict) and evt.get(
            "event") == "new_signal" else "post"
    parent = _clean_id(evt.get("parent_event_id")) if evt.get("parent_event_id") else ""
    if kind == "signal_update" and not parent:
        return out, "parent_required"
    sent = None
    if evt.get("sent_at"):
        try:
            sent = parse_datetime(str(evt.get("sent_at")))
        except ValueError:
            sent = None
        if sent is not None and timezone.is_naive(sent):
            sent = timezone.make_aware(sent, dt_timezone.utc)
    out.update(event_id=eid, version=ver, action=act, kind=kind,
               parent_event_id=parent, sent_at=sent)
    return out, None


# ------------------------------------------------------------------ image
class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):   # never follow to another host
        return None


def image_host_ok(url):
    try:
        u = urllib.parse.urlsplit(str(url or ""))
    except ValueError:
        return False
    hosts = [h.lower() for h in getattr(settings, "SHARE_IMAGE_HOSTS",
                                        ["shareassisto.halaladz.com"])]
    host = (u.hostname or "").lower()
    if u.scheme != "https" or not host or host not in hosts or u.username or u.password:
        return False
    try:
        ipaddress.ip_address(host)
        return False       # never a bare IP
    except ValueError:
        return True


def fetch_image(url, opener=None):
    """PNG/JPEG bytes from an allow-listed https URL (≤ 2 MB, 10 s), else None."""
    if not image_host_ok(url):
        return None
    try:
        op = opener or urllib.request.build_opener(_NoRedirect)
        req = urllib.request.Request(url, headers={"User-Agent": "Assisto-Share/1"})
        with op.open(req, timeout=IMAGE_TIMEOUT_S) as r:
            if int(getattr(r, "status", 200) or 200) != 200:
                return None
            n = r.headers.get("Content-Length") if getattr(r, "headers", None) else None
            if n and str(n).isdigit() and int(n) > MAX_IMAGE:
                return None
            b = r.read(MAX_IMAGE + 1)
    except Exception as e:  # noqa: BLE001
        log.warning("share: image fetch failed %s", type(e).__name__)
        return None
    if len(b) > MAX_IMAGE:
        return None
    if b[:8] == b"\x89PNG\r\n\x1a\n" or b[:3] == b"\xff\xd8\xff":
        return b
    return None


# ------------------------------------------------------------------ data
def _txt(v, n=6000):
    if isinstance(v, dict):
        return {"bn": str(v.get("bn") or "")[:n], "en": str(v.get("en") or "")[:n]}
    if isinstance(v, str) and v.strip():
        return {"bn": v[:n], "en": v[:n]}
    return {"bn": "", "en": ""}


def _targets(sig):
    from .share import _num
    t = sig.get("targets")
    out = []
    if isinstance(t, list):
        for x in t[:10]:
            v = _num(x.get("price") if isinstance(x, dict) else x)
            if v is not None:
                out.append(v)
    if not out:
        v = _num(sig.get("take_profit", sig.get("target")))
        if v is not None:
            out.append(v)
    return out


def _score(sig):
    from .share import _num
    s = _num(sig.get("score"))
    if s is None:
        c = _num(sig.get("confidence"))
        s = round(c * 100) if c is not None and c <= 1 else c
    return s


def _chart(url):
    u = str(url or "").strip()[:500]
    return u if image_host_ok(u) else ""


def card_data(row):
    """The ShareCard.data of one envelope event (facts only; texts are
    built per viewer in render())."""
    from .share import _levels_from, _num, disclaimer_in, side_of
    evt = row.payload or {}
    sig = evt.get("signal") if isinstance(evt.get("signal"), dict) else {}
    d = {"v2": True, "kind": row.kind, "event": row.event, "event_id": row.event_id,
         "tier": evt.get("tier") or row.channel.upper(),
         "disclaimer": disclaimer_in(evt.get("disclaimer")),
         "text": _txt(evt.get("text")),
         "title": _txt(evt.get("title"), 200),
         "sent_at": row.sent_at.isoformat() if row.sent_at else None}
    if row.kind == "signal":
        lv = _levels_from(sig)
        tg = _targets(sig)
        bzl, bzh = _num(sig.get("buy_zone_low")), _num(sig.get("buy_zone_high"))
        if lv["entry"] is None and bzl is not None:
            lv["entry"] = round((bzl + (bzh if bzh is not None else bzl)) / 2, 4)
        if tg:
            lv["target"] = tg[0]
        d.update({"code": str(sig.get("code") or "")[:20],
                  "name": str(sig.get("name") or "")[:120],
                  "buy_zone_low": bzl, "buy_zone_high": bzh,
                  "entry": _num(sig.get("entry")), "stop_loss": lv["stop_loss"],
                  "targets": tg, "score": _score(sig),
                  "reason": _txt(sig.get("reason"), 600),
                  "status": str(sig.get("status") or "open")[:20],
                  "chart_url": _chart(sig.get("chart_url") or evt.get("chart_url")),
                  "published_at": sig.get("published_at"),
                  "levels": lv, "side": side_of(sig), "updates": []})
    elif row.kind == "signal_update":
        up = evt.get("update") if isinstance(evt.get("update"), dict) else {}
        d.update({"parent_event_id": row.parent_event_id,
                  "code": str(sig.get("code") or evt.get("code") or "")[:20],
                  "status": str(sig.get("status") or "")[:20],
                  "update": {"type": str(up.get("type") or "")[:10].lower(),
                             "level": up.get("level"),
                             "price": _num(up.get("price")),
                             "net_return": _num(up.get("net_return",
                                                       evt.get("net_return"))),
                             "at": str(up.get("at") or "")[:40] or d["sent_at"]}})
    return d


def _status_after(update, given):
    if given:
        return given
    t = (update or {}).get("type")
    if t == "entry":
        return "entry_hit"
    if t == "tp":
        return "tp%s_hit" % (update.get("level") or 1)
    if t == "sl":
        return "stopped"
    if t == "exit":
        return "exited"
    if t == "closed":
        return "closed"
    return ""


def status_text(st, lang):
    from .share import pick
    st = str(st or "").lower()
    if st.startswith("tp") and st.endswith("_hit"):
        n = st[2:-4] or "1"
        return pick(lang, "টার্গেট %s ছুঁয়েছে" % n, "Target %s hit" % n)
    if st in STATUS_TXT:
        return pick(lang, STATUS_TXT[st])
    return st.replace("_", " ")


def _when(iso):
    try:
        t = parse_datetime(str(iso)) if iso else None
    except ValueError:
        t = None
    if t is None:
        return ""
    if timezone.is_naive(t):
        t = timezone.make_aware(t, dt_timezone.utc)
    return timezone.localtime(t).strftime("%d %b %H:%M")


def _price_range(lo, hi):
    from .share import fmt
    if lo is None:
        return fmt(hi)
    if hi is None or hi == lo:
        return fmt(lo)
    return "%s–%s" % (fmt(lo), fmt(hi))


def built_text(d, lang):
    """The ready wording when Share sent no text {bn, en}: one clear
    message from the signal fields (bn or en)."""
    from .share import fmt, pct, pick
    k = d.get("kind")
    if k == "signal":
        code = d.get("code") or "—"
        rows = ["%s%s" % (code, (" · " + d["name"]) if d.get("name") else "")]
        bz = _price_range(d.get("buy_zone_low"), d.get("buy_zone_high"))
        if bz != "—":
            rows.append(pick(lang, "কেনার জোন: ", "Buy zone: ") + bz)
        elif d.get("entry") is not None:
            rows.append(pick(lang, "এন্ট্রি: ", "Entry: ") + fmt(d.get("entry")))
        rows.append(pick(lang, "স্টপ লস: ", "Stop loss: ") + fmt(d.get("stop_loss")))
        if d.get("targets"):
            rows.append(pick(lang, "টার্গেট: ", "Targets: ")
                        + " · ".join(fmt(x) for x in d["targets"]))
        if d.get("score") is not None:
            rows.append(pick(lang, "স্কোর: ", "Score: ") + "%s/100" % fmt(d["score"]))
        r = (d.get("reason") or {}).get(lang) or (d.get("reason") or {}).get(
            "en" if lang == "bn" else "bn")
        if r:
            rows.append(pick(lang, "কারণ: ", "Reason: ") + r)
        rows.append(pick(lang, "অবস্থা: ", "Status: ") + status_text(d.get("status"), lang))
        if d.get("sent_at"):
            rows.append(pick(lang, "সময়: ", "Time: ") + _when(d["sent_at"]))
        if d.get("chart_url"):
            rows.append(pick(lang, "চার্ট: ", "Chart: ") + d["chart_url"])
        return "\n".join(rows)
    if k == "signal_update":
        up = d.get("update") or {}
        icon, bn, en = UPDATE_TXT.get(up.get("type"), ("•", "আপডেট", "Update"))
        lvl = up.get("level") if up.get("level") not in (None, "") else ""
        head = pick(lang, bn, en)
        if "%s" in head:
            head = head % lvl
        line = "%s %s · %s" % (icon, d.get("code") or "—", head.replace("  ", " "))
        bits = []
        if up.get("price") is not None:
            bits.append(pick(lang, "দাম ", "Price ") + fmt(up["price"]))
        if up.get("net_return") is not None:
            bits.append(pick(lang, "নিট ", "Net ") + pct(up["net_return"]))
        return line + ((" · " + " · ".join(bits)) if bits else "")
    return ""


def text_of(d, lang):
    t = d.get("text") or {}
    other = "en" if lang == "bn" else "bn"
    return (t.get(lang) or t.get(other) or built_text(d, lang) or "").strip()


def signal_block(card, d):
    """The structured signal card (A4) for app builds that draw it; old
    builds ignore unknown keys and draw title/lines/levels. Prices: at most
    2 decimals (fix-25dec)."""
    from .share import px
    return {"type": "signal", "code": d.get("code"), "name": d.get("name") or None,
            "buy_zone_low": px(d.get("buy_zone_low")),
            "buy_zone_high": px(d.get("buy_zone_high")),
            "entry": px(d.get("entry")), "stop_loss": px(d.get("stop_loss")),
            "targets": [px(x) for x in (d.get("targets") or [])], "score": d.get("score"),
            "reason": d.get("reason") or {"bn": "", "en": ""},
            "status": d.get("status") or "open", "chart_url": d.get("chart_url") or None,
            "sent_at": d.get("sent_at"), "updates": d.get("updates") or []}


BN_DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")


def bn_digits(s):
    return str(s).translate(BN_DIGITS)


def status_tone(st):
    """§11: open -> info, entry hit -> public, a target hit -> good,
    stopped -> bad, closed / expired -> no tone."""
    st = str(st or "").lower()
    if st == "open":
        return "info"
    if st == "entry_hit":
        return "public"
    if (st.startswith("tp") and st.endswith("_hit")) or st == "hit":
        return "good"
    if st in ("stopped", "sl_hit"):
        return "bad"
    return None


def targets_hit(d):
    """How many targets from the start are reached (status tpN_hit and the
    tp updates; never more than the targets sent)."""
    n = 0
    st = str(d.get("status") or "").lower()
    if st.startswith("tp") and st.endswith("_hit") and st[2:-4].isdigit():
        n = int(st[2:-4])
    for u in d.get("updates") or []:
        if u.get("type") == "tp":
            try:
                n = max(n, int(u.get("level") or 1))
            except (TypeError, ValueError):
                n = max(n, 1)
    return min(n, len(d.get("targets") or []))


def render(card, out, d, lang):
    """Fill the contract §3 card for a v2 (envelope) card."""
    from .share import _api, fmt, pct, pick, px
    k = d.get("kind")
    out["state_url"] = _api("cards/%d" % card.id) if card.id else None
    code = str(d.get("code") or "").strip() or "—"
    when = _when(d.get("sent_at"))
    if k == "signal":
        # contract §11 (v1.1): status = badge, time = subtitle, the facts as
        # text lines with a `role` (older builds show the lines; a v1.1 build
        # hides the lines whose part it draws natively) + optional levels.
        out["title"] = code + ((" · " + d["name"]) if d.get("name") else "")
        out["subtitle"] = when or None
        st_txt = status_text(d.get("status"), lang)
        if st_txt:
            out["badge"] = {"text": st_txt, "tone": status_tone(d.get("status"))}
        lo, hi = d.get("buy_zone_low"), d.get("buy_zone_high")
        if lo is not None or hi is not None:
            out["lines"].append({"text": pick(lang, "কেনার জোন ৳", "Buy zone ৳")
                                 + _price_range(lo, hi), "style": "bold", "role": "zone"})
        tg = d.get("targets") or []
        hit = targets_hit(d)
        # fix-25dec: the stop loss is drawn as a tile and the status as the
        # badge — no stop-loss line, no status_text. Target 1 is the target
        # tile, so its line only comes once a target is hit (with the ✓).
        for i, x in enumerate(tg[:6]):
            if i == 0 and hit == 0:
                continue
            n = str(i + 1)
            label = pick(lang, "টার্গেট %s: ৳" % bn_digits(n), "Target %s: ৳" % n)
            out["lines"].append({"text": label + fmt(x) + (" ✓" if i < hit else ""),
                                 "style": "good", "role": "targets"})
        sc = d.get("score")
        if sc is not None and 0 <= sc <= 100:
            out["score"] = sc
            out["lines"].append({"text": pick(lang, "স্কোর ", "Score ") + "%s/100" % fmt(sc),
                                 "style": "normal", "role": "score"})
        r = (d.get("reason") or {}).get(lang) or (d.get("reason") or {}).get(
            "en" if lang == "bn" else "bn")
        if r:
            out["lines"].append({"text": pick(lang, "কারণ: ", "Reason: ") + r,
                                 "style": "normal", "role": "reason"})
        for u in (d.get("updates") or [])[-5:]:
            out["lines"].append({"text": u.get("line_" + lang) or u.get("line_en") or "",
                                 "style": "muted"})
        lv = d.get("levels") or {}
        out["levels"] = {"side": d.get("side") or "buy", "entry": px(lv.get("entry")),
                         "stop_loss": px(d.get("stop_loss")), "target": px(lv.get("target")),
                         "currency": "৳"}
        if lo is not None and hi is not None and lo > 0 and hi > 0:
            out["levels"]["buy_zone_low"], out["levels"]["buy_zone_high"] = px(lo), px(hi)
        if tg:
            out["levels"]["targets"] = [px(x) for x in tg[:6]]
            out["levels"]["targets_hit"] = min(hit, len(tg[:6]))
        if (d.get("chart_url") or "").startswith("https://"):
            out["actions"] = [{"id": "chart", "type": "link", "style": "secondary",
                               "label_bn": "চার্ট দেখুন", "label_en": "Open chart",
                               "disabled": False, "confirm_bn": None, "confirm_en": None,
                               "url": d["chart_url"], "buy": None}]
        out["signal"] = signal_block(card, d)
        out["fallback_text"] = text_of(d, lang)
    elif k == "signal_update":
        icon, bn, en = UPDATE_TXT.get((d.get("update") or {}).get("type"),
                                      ("•", "আপডেট", "Update"))
        head = pick(lang, bn, en)
        if "%s" in head:
            head = head % ((d.get("update") or {}).get("level") or "")
        out["title"] = "%s %s · %s" % (icon, code, head)
        out["subtitle"] = when or None
        up = d.get("update") or {}
        if up.get("price") is not None:
            out["lines"].append({"text": pick(lang, "দাম ", "Price ") + fmt(up["price"]),
                                 "style": "normal"})
        nr = up.get("net_return")
        if nr is not None:
            out["lines"].append({"text": pick(lang, "নিট ফল ", "Net ") + pct(nr),
                                 "style": "good" if nr > 0 else ("bad" if nr < 0 else "normal")})
        t = (d.get("text") or {})
        out["text"] = (t.get(lang) or t.get("en" if lang == "bn" else "bn") or None)
        out["fallback_text"] = text_of(d, lang)
        out["parent_card_id"] = d.get("parent_card_id")
    else:
        tt = d.get("title") or {}
        out["title"] = (tt.get(lang) or tt.get("en" if lang == "bn" else "bn")
                        or pick(lang, KIND_TITLE.get(k, KIND_TITLE["post"])))
        out["subtitle"] = when or None
        out["text"] = text_of(d, lang) or None
        out["fallback_text"] = (out["text"] or out["title"])[:1000]
    if card.deleted:
        out["hidden"] = True


# ------------------------------------------------------------------ process
def _lock():
    from .models import ShareConfig
    ShareConfig.objects.select_for_update().filter(pk=1).first()


def prepare_image(row):
    """Download image_url once (outside the lock); keeps it on the row."""
    from .share import decode_image
    if row.image:
        return
    evt = row.payload or {}
    url = evt.get("image_url")
    b = fetch_image(url) if url else None
    if b is None and isinstance(evt.get("image"), dict) and evt["image"].get("data"):
        b = decode_image(evt["image"])
    if b is not None:
        row.image = b
        row.save(update_fields=["image"])


def _card(channel, event_id):
    from .models import ShareCard
    if not event_id:
        return None
    return ShareCard.objects.filter(channel=channel, event_key=event_id).first()


def reseal(card, c):
    """Re-seal the bot's existing group message with the card's CURRENT
    state, in place, to the members who got it and are still in the group
    (like a member editing their own group text). No push."""
    from . import chat_actions as CA
    from . import e2_keys
    from .models import CircleGroupMember
    from .share import _keypair, _lang, _payload, public_identity, seal
    msg = card.message
    if msg is None or msg.deleted == "everyone":
        return 0
    orig = set(str(k) for k in (msg.per_recipient or {}).keys())
    per, n, kp = {}, 0, _keypair()
    for m in CircleGroupMember.objects.filter(group_id=msg.group_id, status="active").exclude(
            member_id=c.bot_user_id).select_related("member"):
        if str(m.id) not in orig:
            continue
        pub = e2_keys.key_of(m.member_id)[0]
        if not pub:
            continue
        per[str(m.id)] = seal(_payload(card, m.member, _lang(m.member), m.role, c), pub, kp)
        n += 1
    if not per:
        return 0
    first = next(iter(per.values()))
    msg.per_recipient = per
    msg.recipient_ids = [int(k) for k in per]
    msg.ciphertext, msg.nonce = first["ciphertext"], first["nonce"]
    msg.sender_key_id = public_identity()[1]
    msg.edited_at = timezone.now()
    msg.save(update_fields=["per_recipient", "recipient_ids", "ciphertext", "nonce",
                            "sender_key_id", "edited_at"])
    CA.drop_all_copies(msg)
    return n


def _tombstone_message(card):
    from . import chat_actions as CA
    from .models import CircleGroup
    msg = card.message
    if msg is None or msg.deleted == "everyone":
        return
    g = CircleGroup.objects.filter(pk=msg.group_id).first()
    if g is not None and msg.id in (g.pinned_ids or []):
        g.pinned_ids = [p for p in g.pinned_ids if p != msg.id]
        g.save(update_fields=["pinned_ids"])
    CA.delete_for_everyone(msg)


def _apply_to_parent(parent, child_card, c, remove=False):
    """Put (or take back) one update on its parent signal card."""
    if parent is None or parent.deleted:
        return
    pd = dict(parent.data or {})
    ups = [u for u in (pd.get("updates") or []) if u.get("event_id") != child_card.event_key]
    if not remove:
        cd = child_card.data or {}
        up = dict(cd.get("update") or {})
        up.update({"event_id": child_card.event_key, "card_id": child_card.id,
                   "line_bn": built_text(cd, "bn"), "line_en": built_text(cd, "en")})
        ups.append(up)
        st = _status_after(cd.get("update"), cd.get("status"))
        if st:
            pd["status"] = st
    pd["updates"] = ups[-20:]
    parent.data = pd
    parent.save(update_fields=["data"])
    reseal(parent, c)


def process(row):
    """(state, error) for one envelope event. Caller holds no lock."""
    from .share import bot_secret, cfg, group_for
    prepare_image(row)
    with transaction.atomic():
        _lock()
        return _apply(row, cfg(), group_for, bot_secret)


def _apply(row, c, group_for, bot_secret):
    from .models import ShareCard
    from .share import post_card
    if not c.enabled and row.channel != "admin":
        return "off", "switch_off"
    if row.kind == "test" and row.channel != "admin":
        return "test", ""
    g = group_for(row.channel, c)
    if g is None:
        return "failed", "no_group"
    if c.bot_user_id is None or not bot_secret():
        return "failed", "no_bot"
    card = _card(row.channel, row.event_id)
    if card is not None and row.version <= card.version:
        log.info("share: %s v%d ignored (have v%d)", row.event_id[:40], row.version,
                 card.version)
        row.card = card
        return "ignored", "old_version"
    if card is not None and card.deleted:
        row.card = card
        return "ignored", "deleted"
    parent = None
    if row.kind == "signal_update":
        parent = _card(row.channel, row.parent_event_id)
        if parent is None and card is None and row.action != "delete":
            return "waiting", "parent_missing"
    if row.action == "delete":
        if card is None:     # delete before create: a tombstone keeps it gone
            card = ShareCard.objects.create(
                kind=CARD_KIND.get(row.kind, row.kind), channel=row.channel, group=g,
                event=row, data={"v2": True, "kind": row.kind, "event_id": row.event_id},
                event_key=row.event_id, version=row.version, deleted=True)
            row.card = card
            return "done", "deleted_before_create"
        card.deleted, card.version = True, row.version
        card.save(update_fields=["deleted", "version"])
        _tombstone_message(card)
        if card.kind == "signal_update":
            _apply_to_parent(_card(row.channel, (card.data or {}).get("parent_event_id")),
                             card, c, remove=True)
        row.card = card
        return "done", "deleted"
    data = card_data(row)
    if card is None:
        card = ShareCard(kind=CARD_KIND.get(row.kind, row.kind), channel=row.channel,
                         group=g, event=row, data=data, image=row.image,
                         event_key=row.event_id, version=row.version)
        if parent is not None:
            # NO reply_to on the bot message: app 10422 shows a quoted card's
            # raw JSON (contract §11). The link lives in the card data.
            card.data = dict(card.data, parent_card_id=parent.id)
        card.save()
        msg = post_card(card, c)      # the one push for this post
        if parent is not None:
            _apply_to_parent(parent, card, c)
        row.card = card
        _release_children(card, c)
        return "done", ("" if msg is not None else "no_recipients")
    # edit: same card, same message, re-sealed in place, no push
    if row.kind == "signal":
        data["updates"] = (card.data or {}).get("updates") or []
        sig = (row.payload or {}).get("signal")
        if not (isinstance(sig, dict) and sig.get("status")) and \
                (card.data or {}).get("status"):
            data["status"] = card.data["status"]
    if (card.data or {}).get("parent_card_id"):
        data["parent_card_id"] = card.data["parent_card_id"]
    card.data, card.version = data, row.version
    if row.image:
        card.image = row.image
    card.save(update_fields=["data", "version", "image"])
    if card.message_id is None:
        post_card(card, c)            # nobody had a key at create: post now
    else:
        reseal(card, c)
    if card.kind == "signal_update":
        _apply_to_parent(_card(row.channel, data.get("parent_event_id")), card, c)
    row.card = card
    return "done", "edited"


def _release_children(parent_card, c):
    """Updates that arrived before this post: apply them now (oldest first)."""
    from .models import ShareEvent
    from .share import bot_secret, group_for
    for ch in ShareEvent.objects.filter(state="waiting", channel=parent_card.channel,
                                        parent_event_id=parent_card.event_key).order_by(
            "event_id", "version", "id"):
        st, why = _apply(ch, c, group_for, bot_secret)
        ch.state, ch.error = st, (why or "")[:200]
        ch.processed_at = timezone.now()
        ch.save(update_fields=["state", "error", "processed_at", "card"])


def requeue_waiting():
    """share_tick: a waiting update whose parent now exists -> queued."""
    from .models import ShareCard, ShareEvent
    n = 0
    for ev in ShareEvent.objects.filter(state="waiting").order_by("id")[:50]:
        if ShareCard.objects.filter(channel=ev.channel, event_key=ev.parent_event_id).exists():
            n += ShareEvent.objects.filter(pk=ev.pk, state="waiting").update(state="queued")
    return n
