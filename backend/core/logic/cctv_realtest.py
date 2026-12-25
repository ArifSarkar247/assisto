"""cctv_realtest.py — the owner's REAL camera test, step by step (owner
order 6 Dec: "make the Imou real test easy and provable; a failure must be
debuggable without the owner explaining").

Every real step on the OWNER'S OWN camera writes one short line here:
link, camera online, live, live end (seconds), playback (HLS or not), alarm
push (latency, person?, photo?), a push for a camera that is not linked.
Owner Admin -> "Imou test cameras" shows the checklist, the log and a plain
report to copy (owner_actions/IMOU_REAL_TEST_BN.md).

Privacy / safety rules (hard):
  * ONLY sites whose owner is the Assisto owner / admin (superuser or staff)
    — a customer's camera never writes here.
  * Only short codes and numbers: never a URL with its signed query (host
    only), never a safety code / password / token / key, serial shown as its
    last 4 characters only.
  * Never raises: bookkeeping must never break live view or an alert.

Stored in ShopSite.guard["_realtest"] = {"ev": [newest last, max 80]} — no
migration.
"""
import logging
import time
from urllib.parse import urlparse

log = logging.getLogger("assisto.shop")

KEY = "_realtest"
MAX_EVENTS = 80
FAST_ALERT_S = 10.0          # owner's bar: an alert reaches Assisto "within seconds"

STEPS = ("link", "online", "live", "live_end", "recordings", "playback", "alert",
         "push_unlinked")
# one checklist row per thing the owner must see on the phone
CHECKS = ("link", "online", "live", "recordings", "playback_hls", "alert", "alert_person",
          "alert_photo", "alert_fast")

_META_KEYS = {"latency_s": float, "human": bool, "photo": bool, "proto": str,
              "host": str, "ms": int, "seconds": int, "mb": float, "source": str,
              "decision": str, "records": int, "hd": bool, "devices": int,
              "channels": int}


def eligible(site):
    """The owner's / admin's own place only (never a customer's)."""
    try:
        u = site.owner
        return bool(getattr(u, "is_superuser", False) or getattr(u, "is_staff", False))
    except Exception:  # noqa: BLE001
        return False


def tail4(serial):
    s = str(serial or "").strip()
    return ("…" + s[-4:]) if s else ""


def host_of(url):
    try:
        return (urlparse(str(url or "")).hostname or "")[:80]
    except ValueError:
        return ""


def _clean_meta(meta):
    out = {}
    for k, v in (meta or {}).items():
        t = _META_KEYS.get(k)
        if t is None or v is None:
            continue
        try:
            out[k] = t(v) if t is not str else str(v)[:40]
        except (TypeError, ValueError):
            continue
    return out


def _clean_code(code):
    return "".join(ch for ch in str(code or "") if ch.isalnum() or ch in "_-.")[:32]


def record(site, step, ok, code="", vendor="imou", serial="", camera_id=None, now=None, **meta):
    """One step result for the owner's own camera. Returns the event or None."""
    try:
        if site is None or step not in STEPS or not eligible(site):
            return None
        ev = {"t": round(float(now if now is not None else time.time()), 1), "step": step,
              "ok": bool(ok), "vendor": str(vendor or "")[:12]}
        c = _clean_code(code)
        if c:
            ev["code"] = c
        if serial:
            ev["sn"] = tail4(serial)
        if camera_id:
            ev["cam"] = int(camera_id)
        ev.update(_clean_meta(meta))
        from ..cctv_act_views import guard_update

        def add(val):
            evs = list(val.get("ev") or [])
            evs.append(ev)
            val["ev"] = evs[-MAX_EVENTS:]
        guard_update(site, KEY, add)
        return ev
    except Exception:  # noqa: BLE001
        log.debug("realtest record failed", exc_info=True)
        return None


def record_alert(site, vendor, decision, row, at_epoch=None, now_epoch=None, serial="",
                 camera_id=None, human=False, photo=False):
    """cctv-a: the "alert" line for a brand-cloud alarm that did NOT come
    through the Imou callback (EZVIZ poll, DoLynk push / poll, an Imou OAuth
    poll, Hik-Connect), so the owner's real-test checklist turns green for
    EZVIZ and Dahua too. `decision` / `row` are SV._ingest_event's answer.
    Latency = when Assisto had it minus the camera's own event time.
    Never raises."""
    try:
        decision = decision or {}
        grouped = bool(decision.get("grouped"))
        why = ("raised" if row is not None and not grouped else "grouped" if grouped else
               str(decision.get("reason") or decision.get("why") or "not_raised"))
        ok = row is not None or grouped
        lat = None
        if at_epoch:
            now_epoch = float(now_epoch if now_epoch is not None else time.time())
            lat = round(max(0.0, now_epoch - float(at_epoch)), 1)
        return record(site, "alert", ok, "" if ok else why, vendor=vendor, serial=serial,
                      camera_id=camera_id, latency_s=lat, human=bool(human),
                      photo=bool(photo), decision=why)
    except Exception:  # noqa: BLE001
        return None


def site_for_serial(provider, serial):
    """The owner's / admin's site whose link holds this device serial (a push
    for a camera that is not imported yet), else None — never a customer's."""
    try:
        from ..models import CctvCloudLink
        sn = str(serial or "").strip().upper()
        if not sn:
            return None
        for l in CctvCloudLink.objects.filter(provider=provider).exclude(
                status="revoked").select_related("site", "site__owner"):
            if sn in [str(x).upper() for x in (l.serials or [])] and eligible(l.site):
                return l.site
    except Exception:  # noqa: BLE001
        return None
    return None


def events(site):
    g = site.guard if isinstance(getattr(site, "guard", None), dict) else {}
    return list((g.get(KEY) or {}).get("ev") or [])


def checklist(evs, vendor=None):
    """{check: {"ok": True/False/None, "last": event|None}} — None = not tried."""
    evs = [e for e in evs if vendor is None or e.get("vendor") == vendor]
    out = {c: {"ok": None, "last": None} for c in CHECKS}

    def mark(c, ok, e):
        cur = out[c]
        # once passed it stays passed (later failures still show in the log)
        cur["ok"] = True if (cur["ok"] is True or ok) else False
        cur["last"] = e
    for e in evs:
        s, ok = e.get("step"), bool(e.get("ok"))
        if s == "link":
            mark("link", ok, e)
        elif s == "online":
            mark("online", ok, e)
        elif s == "live":
            mark("live", ok, e)
        elif s == "recordings":
            # the list loaded AND it had something to play
            mark("recordings", ok and int(e.get("records") or 0) > 0, e)
        elif s == "playback":
            mark("playback_hls", ok and e.get("proto") == "hls", e)
        elif s == "alert":
            mark("alert", ok, e)
            if ok:
                mark("alert_person", bool(e.get("human")), e)
                mark("alert_photo", bool(e.get("photo")), e)
                lat = e.get("latency_s")
                if lat is not None:
                    mark("alert_fast", float(lat) <= FAST_ALERT_S, e)
    return out


LABELS = {
    "bn": {"link": "ক্যামেরা যুক্ত হলো", "online": "ক্যামেরা অনলাইন", "live": "লাইভ খুলল",
           "recordings": "'আগের ক্লিপ'-এ SD রেকর্ডিংয়ের তালিকা এল",
           "playback_hls": "আগের ভিডিও (প্লেব্যাক) চলল", "alert": "সতর্কতা Assisto-তে এল",
           "alert_person": "সতর্কতায় 'মানুষ' চেনা গেল", "alert_photo": "সতর্কতায় ছবি এল",
           "alert_fast": "সতর্কতা ১০ সেকেন্ডের মধ্যে",
           "pass": "পাস", "fail": "ফেল", "todo": "এখনো চেষ্টা হয়নি"},
    "en": {"link": "Camera linked", "online": "Camera online", "live": "Live opened",
           "recordings": "Past clips listed the SD recordings",
           "playback_hls": "Playback video played", "alert": "Alert reached Assisto",
           "alert_person": "Alert recognised a person", "alert_photo": "Alert had a photo",
           "alert_fast": "Alert within 10 seconds",
           "pass": "PASS", "fail": "FAIL", "todo": "not tried yet"},
}

# what a failure code most likely means, in the owner's words
HINTS = {
    "bn": {"vendor_wrong_code": "Safety Code ভুল — স্টিকারের কোড আবার দেখুন",
           "vendor_taken": "ক্যামেরা এখনো Imou Life-এ আছে — আগে সেখান থেকে Delete Device",
           "vendor_offline": "ক্যামেরা অনলাইনে নেই — বিদ্যুৎ ও Wi-Fi দেখুন",
           "DV1007": "ক্যামেরা অনলাইনে নেই — বিদ্যুৎ ও Wi-Fi দেখুন",
           "LV1002": "ক্যামেরা অনলাইনে নেই", "no_stream": "Imou ভিডিও-লিংক দেয়নি",
           "sdk_only": "Imou এই ক্যামেরার প্লেব্যাক-লিংক দেয় না (SD কার্ড/ক্লাউড রেকর্ডিং দেখুন)",
           "DV1026": "এই মডেলে প্লেব্যাক-লিংক নেই", "OP1021": "প্লেব্যাক-লিংক পাওয়া যায়নি — SD কার্ডে রেকর্ডিং আছে কি?",
           "unknown_camera": "সতর্কতা এসেছে কিন্তু ক্যামেরাটি Assisto-তে যুক্ত নয়",
           "not_configured": "Imou চাবি সবুজ নয় — Integrations → Imou → Test",
           "relay_cap": "এই মাসের লাইভ-ডেটা সীমা শেষ", "live_limit": "একসাথে বেশি লাইভ খোলা"},
    "en": {"vendor_wrong_code": "Safety Code wrong — re-read the sticker",
           "vendor_taken": "Camera still in Imou Life — Delete Device there first",
           "vendor_offline": "Camera offline — check power and Wi-Fi",
           "DV1007": "Camera offline — check power and Wi-Fi",
           "LV1002": "Camera offline", "no_stream": "Imou gave no video link",
           "sdk_only": "Imou gives no playback link for this camera (check SD card / cloud recording)",
           "DV1026": "This model has no playback link", "OP1021": "No playback link — is there a recording on the SD card?",
           "unknown_camera": "An alert arrived but this camera is not linked in Assisto",
           "not_configured": "Imou keys not green — Integrations → Imou → Test",
           "relay_cap": "This month's live-data limit is used up", "live_limit": "Too many live views open"},
}


def hint(code, lang="bn"):
    """The owner-words reason for a code; adapter hints ("wrong_code",
    "taken", "offline") read the same as their "vendor_" forms."""
    h = HINTS["bn" if lang == "bn" else "en"]
    c = str(code or "")
    return h.get(c) or h.get("vendor_" + c, "")


def describe(e, lang="bn"):
    """One short, secret-free line for the log table / report."""
    parts = []
    for k in ("sn", "proto", "source", "host", "decision"):
        if e.get(k):
            parts.append(str(e[k]))
    if e.get("latency_s") is not None:
        parts.append("%.1f s" % float(e["latency_s"]))
    if e.get("ms") is not None:
        parts.append("%d ms" % int(e["ms"]))
    if e.get("seconds") is not None:
        parts.append("%d s live" % int(e["seconds"]))
    if e.get("human") is not None:
        parts.append(("person" if e["human"] else "motion"))
    if e.get("photo") is not None:
        parts.append("photo" if e["photo"] else "no photo")
    if e.get("devices") is not None:
        parts.append("%d device(s)" % int(e["devices"]))
    if e.get("records") is not None:
        parts.append("%d recording(s)" % int(e["records"]))
    h = hint(e.get("code"), lang)
    if h:
        parts.append(h)
    return " · ".join(parts)


def report_text(evs, lang="bn", tz=None):
    """Plain text the owner copies when something fails — codes and numbers
    only (checked by tests: no URL query, no code, no key)."""
    from datetime import datetime, timedelta
    L = LABELS["bn" if lang == "bn" else "en"]
    off = timedelta(hours=6)          # Dhaka
    lines = ["Assisto CCTV real test report"]
    for c, row in checklist(evs).items():
        state = L["todo"] if row["ok"] is None else (L["pass"] if row["ok"] else L["fail"])
        lines.append("- %s: %s" % (L[c], state))
    lines.append("")
    for e in evs[-25:]:
        ts = (datetime.utcfromtimestamp(float(e.get("t") or 0)) + off).strftime("%d %b %H:%M:%S")
        lines.append("%s %s %s %s %s" % (ts, e.get("vendor", ""), e.get("step", ""),
                                         "OK" if e.get("ok") else "FAIL " + str(e.get("code") or ""),
                                         describe(e, lang)))
    return "\n".join(lines)
