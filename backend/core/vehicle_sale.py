"""vehicle-sale — REMAINING_WORK new-11 (old roadmap Batch 7; mockup 84,
waiting for the owner's yes). Sell a vehicle safely, the same way as
sell-my-phone (core.views_registry SaleCreate/Authorize/Accept):

  1. The OWNER of a paired vehicle tracker starts a sale -> a one-time code
     (8 letters/digits, no look-alike characters) + a QR token, valid 24 h.
     Only one open sale per tracker (a new one cancels the old).
  2. The BUYER (a different Assisto account) types the code / scans the QR
     and accepts. Ownership moves HERE and only here, in one transaction.
  3. Blocked (start AND accept) while a theft-like signal is fresh: in the
     last 7 days a device alarm (power cut / tow / tamper), a night-ignition
     alert, a tracker-silent alert, or an engine cut-off was requested.
  4. The buyer never sees the seller's past: positions, daily stats, share
     links, driver shifts, family/fleet grants, pending commands, geofences,
     alert settings and the seller's vehicle record link are removed; audit
     rows are DETACHED from the tracker (kept for safety, imei only) so the
     buyer's view has no history. The odometer stays (it belongs to the
     vehicle); the paid period stays with the tracker.
  5. Engine cut-off for the new owner works only after re-verifying the
     device: the last 6 digits of the IMEI printed on the tracker's label
     (proves the buyer has the vehicle in hand). 5 wrong tries lock it; the
     owner can then ask Assisto support.
Feature switch: vehicle_safe_sale (off until mockup 84 yes).
"""
import secrets
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from .i18n import pick

SALE_HOURS = 24
SIGNAL_DAYS = 7
MAX_CUT_TRIES = 5
_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"     # no 0/O, 1/I
THEFT_SIGNAL_ACTIONS = ("alert_device_alarm", "alert_night_ignition", "alert_tracker_silent")

MSG = {
    "not_found": ("এই গাড়ি বা কোড পাওয়া যায়নি।", "This vehicle or code was not found."),
    "not_owner": ("শুধু গাড়ির মালিক বিক্রি শুরু করতে পারেন।", "Only the vehicle's owner can start a sale."),
    "not_vehicle": ("এটি গাড়ির ট্র্যাকার নয়।", "This is not a vehicle tracker."),
    "not_paired": ("ট্র্যাকার এখনো যুক্ত হয়নি — আগে যুক্ত করুন।", "The tracker is not connected yet — connect it first."),
    "recent_theft_signal": ("গত ৭ দিনে চুরির মতো সংকেত (অ্যালার্ম, রাতে ইঞ্জিন চালু, ট্র্যাকার চুপ, বা ইঞ্জিন বন্ধের অনুরোধ) আছে — নিরাপত্তার জন্য এখন হস্তান্তর বন্ধ।",
                            "A theft-like signal in the last 7 days (alarm, night ignition, tracker silent, or an engine cut-off request) — the transfer is blocked for safety."),
    "buyer_must_differ": ("বিক্রেতা নিজে কিনতে পারবেন না — ক্রেতার Assisto অ্যাকাউন্ট থেকে কোড দিন।",
                          "The seller cannot buy their own vehicle — enter the code from the buyer's Assisto account."),
    "expired": ("কোডের মেয়াদ শেষ — বিক্রেতাকে নতুন কোড দিতে বলুন।", "The code has expired — ask the seller for a new one."),
    "closed": ("এই বিক্রি আর চালু নেই।", "This sale is no longer open."),
    "bad_label": ("লেবেলের শেষ ৬টি সংখ্যা মেলেনি।", "The last 6 digits on the label do not match."),
    "locked": ("অনেকবার ভুল হয়েছে — Assisto সাপোর্টে যোগাযোগ করুন।", "Too many wrong tries — contact Assisto support."),
    "not_needed": ("এই গাড়িতে আর যাচাই লাগবে না।", "No check is needed for this vehicle."),
}


def message(reason, lang="bn"):
    bn, en = MSG.get(reason, MSG["not_found"])
    return pick(lang, bn, en)


def _m():
    from . import models
    return models


def new_code():
    return "".join(secrets.choice(_ALPHABET) for _ in range(8))


def norm_code(raw):
    return "".join(ch for ch in str(raw or "").upper() if ch.isascii() and ch.isalnum())[:8]


def recent_theft_signal(tracker, now=None):
    M = _m()
    now = now or timezone.now()
    since = now - timedelta(days=SIGNAL_DAYS)
    if M.VehicleAuditLog.objects.filter(tracker=tracker, action__in=THEFT_SIGNAL_ACTIONS,
                                        at__gte=since).exists():
        return True
    return M.VehicleCommand.objects.filter(tracker=tracker, kind="engine_cut",
                                           created_at__gte=since).exists()


def _expire_old(tracker, now):
    _m().VehicleSale.objects.filter(tracker=tracker, state="open", expires_at__lt=now) \
        .update(state="expired")


def start(seller, tracker_id, now=None):
    """-> (VehicleSale, None) or (None, reason)."""
    M = _m()
    now = now or timezone.now()
    t = M.VehicleTracker.objects.filter(pk=tracker_id).first()
    if t is None:
        return None, "not_found"
    if t.owner_id != seller.id:
        # a family / fleet grantee may see the vehicle but never sell it;
        # anyone else learns nothing about it
        return None, ("not_owner" if t.grants.filter(grantee=seller).exists() else "not_found")
    if t.kind != "vehicle":
        return None, "not_vehicle"
    if t.state != "paired":
        return None, "not_paired"
    if recent_theft_signal(t, now):
        return None, "recent_theft_signal"
    with transaction.atomic():
        M.VehicleSale.objects.filter(tracker=t, state="open").update(state="cancelled")
        code = new_code()
        while M.VehicleSale.objects.filter(code=code, state="open").exists():
            code = new_code()
        sale = M.VehicleSale.objects.create(
            tracker=t, seller=seller, code=code, token=secrets.token_urlsafe(24),
            state="open", expires_at=now + timedelta(hours=SALE_HOURS))
    from . import vehicle_service as VS
    VS.audit(t, "sale_started", actor=seller, sale_id=sale.id)
    return sale, None


def cancel(seller, sale_id):
    s = _m().VehicleSale.objects.filter(pk=sale_id, seller=seller).first()
    if s is None:
        return None
    if s.state == "open":
        s.state = "cancelled"
        s.save(update_fields=["state"])
    return s


def _find_open(code="", token=""):
    VS_ = _m().VehicleSale
    qs = VS_.objects.select_related("tracker")
    if token:
        return qs.filter(token=str(token)[:48]).first()
    c = norm_code(code)
    if len(c) != 8:
        return None
    return qs.filter(code=c).order_by("-created_at").first()


def wipe_history(t):
    """Everything of the previous owner's that the new owner must not see."""
    M = _m()
    M.VehiclePosition.objects.filter(tracker=t).delete()
    M.VehicleDailyStat.objects.filter(tracker=t).delete()
    M.VehicleShareLink.objects.filter(tracker=t).delete()
    M.VehicleDriverShift.objects.filter(tracker=t).delete()
    M.VehicleAccessGrant.objects.filter(tracker=t).delete()
    M.VehicleCommand.objects.filter(tracker=t).delete()
    # audit rows stay for safety investigations, detached from the tracker
    M.VehicleAuditLog.objects.filter(tracker=t).update(tracker=None)
    M.SchoolPlan.objects.filter(chip=t).update(chip=None)


def accept(buyer, code="", token="", now=None):
    """The buyer accepts. -> (VehicleSale, None) or (None, reason)."""
    M = _m()
    now = now or timezone.now()
    sale = _find_open(code, token)
    if sale is None:
        return None, "not_found"
    if sale.seller_id == buyer.id:
        return None, "buyer_must_differ"
    if sale.state != "open":
        return None, "closed"
    if sale.expires_at < now:
        sale.state = "expired"
        sale.save(update_fields=["state"])
        return None, "expired"
    with transaction.atomic():
        sale = M.VehicleSale.objects.select_for_update().get(pk=sale.pk)
        if sale.state != "open":
            return None, "closed"
        t = M.VehicleTracker.objects.select_for_update().get(pk=sale.tracker_id)
        if t.owner_id != sale.seller_id:
            sale.state = "cancelled"
            sale.save(update_fields=["state"])
            return None, "closed"
        # the authoritative guard runs again at the moment of transfer
        if recent_theft_signal(t, now):
            return None, "recent_theft_signal"
        wipe_history(t)
        t.owner = buyer
        t.vehicle_record = None
        t.name = ""
        t.geofences = []
        t.alert_state = {}
        t.alert_prefs = {}
        t.approver = None
        t.cutoff_requires_approval = False
        t.speed_limit_kmh = 0
        t.save()
        sale.state = "accepted"
        sale.buyer = buyer
        sale.accepted_at = now
        sale.save(update_fields=["state", "buyer", "accepted_at"])
    from . import vehicle_service as VS
    VS.audit(t, "sale_received", actor=buyer, sale_id=sale.id)
    return sale, None


FLAG = "vehicle_safe_sale"


def switch_on_for(user_id):
    """Is vehicle_safe_sale on for this owner? Reads ONLY the process-cached
    switch rows (no query on a warm worker, no user fetch)."""
    if not user_id:
        return False
    try:
        from . import feature_flags as FF
        r = FF.rows().get(FLAG)
        if not r:
            return False
        if r["enabled_all"] and FF.in_rollout(FLAG, user_id, r["rollout_pct"]):
            return True
        return user_id in (r.get("allow_user_ids") or ()) or user_id in FF.preview_testers()
    except Exception:  # noqa: BLE001
        return False


def cut_needs_reverify(tracker):
    """True when this tracker changed hands through a VehicleSale and the new
    owner has not yet re-verified the device label (engine cut-off stays off
    until then). Switch off (today) -> False with NO database query, so the
    engine-cut path is exactly main's."""
    if not switch_on_for(tracker.owner_id):
        return False
    last = _m().VehicleSale.objects.filter(tracker=tracker, state="accepted") \
        .order_by("-accepted_at").first()
    return bool(last and last.buyer_id == tracker.owner_id and last.cut_verified_at is None)


def verify_cut(user, tracker_id, label_tail, now=None):
    """The new owner proves the tracker is in hand: the last 6 digits of the
    IMEI on the device label. -> (True, None) or (False, reason)."""
    M = _m()
    now = now or timezone.now()
    t = M.VehicleTracker.objects.filter(pk=tracker_id, owner=user).first()
    if t is None:
        return False, "not_found"
    with transaction.atomic():
        last = M.VehicleSale.objects.select_for_update().filter(
            tracker=t, state="accepted", buyer=user).order_by("-accepted_at").first()
        if last is None or last.cut_verified_at is not None:
            return False, "not_needed"
        if last.tries >= MAX_CUT_TRIES:
            return False, "locked"
        digits = "".join(ch for ch in str(label_tail or "")
                         .translate(str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")) if ch.isdigit())
        if len(digits) != 6 or not t.imei.endswith(digits):
            last.tries += 1
            last.save(update_fields=["tries"])
            return False, ("locked" if last.tries >= MAX_CUT_TRIES else "bad_label")
        last.cut_verified_at = now
        last.save(update_fields=["cut_verified_at"])
    return True, None


def sale_json(sale, lang, me=None):
    t = sale.tracker
    out = {"id": sale.id, "state": sale.state, "tracker_id": t.id,
           "expires_at": sale.expires_at.isoformat(),
           "buyer_gets": pick(lang, "গাড়ি, ট্র্যাকার, লাইভ লোকেশন — আজ থেকে",
                              "Vehicle, tracker, live location — from today"),
           "buyer_does_not_get": pick(lang, "বিক্রেতার আগের যাত্রা, ড্রাইভার, রিপোর্ট",
                                      "The seller's past trips, drivers, reports"),
           "cutoff_note": pick(lang, "ইঞ্জিন-বন্ধ ক্ষমতা ক্রেতা ট্র্যাকারের লেবেল যাচাই করলে তবেই চালু",
                               "Engine cut-off turns on only after the buyer checks the tracker's label")}
    if me is not None and sale.seller_id == me.id and sale.state == "open":
        out["code"] = sale.code
        out["token"] = sale.token
    return out
