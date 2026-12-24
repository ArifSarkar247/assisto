"""
Anti-theft Batch 5 — lost/stolen server-side.

SERVER IS THE SOURCE OF TRUTH (see views_security). The native engine reports
heartbeats and captured events here; it cannot grant itself a capability. In
particular, turning OFF lost mode is the Section-8 sensitive action
'turn_off_lost' and MUST go through POST security/action — never this file.

Everything here is honest and coarse: we never fabricate a location, a SIM
number, or a police station. When we don't know, we say so.
"""
from datetime import timedelta

from django.conf import settings
from django.http import FileResponse, Http404, HttpResponse
from django.utils import timezone

from rest_framework import status
from rest_framework.parsers import JSONParser, MultiPartParser, FormParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import (ProtectedPhone, PhoneHeartbeat, CapturedEvent,
                     CircleMember, NotifEvent, HEARTBEAT_RETENTION_HOURS)
from .i18n import req_lang, pick
from .logic import security as sec
from .views_security import _primary_phone, _notify_owner_and_circle


# --------------------------------------------------------------------------
# shared helpers
# --------------------------------------------------------------------------

# "went dark": see core/logic/antitheft.went_dark_threshold_min (several
# missed check-ins + a floor + a grace window; longer when the engine reports
# the phone is battery-optimised). at-heartbeat (owner 24 Oct).
TRAIL_LIMIT = 50           # recent heartbeats returned in the lost-phone view
MAX_EVENTS_PER_BATCH = 50  # rows-3-11: one store-and-forward batch
# rows-3-11 (Bangla): the evidence pack's status / event names in Bangla
PDF_STATUS_BN = {"owned": "নিজের ফোন", "reported_stolen": "চুরি বলে জানানো",
                 "transfer_pending": "হস্তান্তর চলছে", "transferred": "হস্তান্তর হয়েছে"}
PDF_KIND_BN = {"intruder_photo": "অনুপ্রবেশকারীর ছবি", "sim_change": "সিম বদলেছে",
               "failed_unlock": "ভুল আনলক চেষ্টা", "low_battery_loc": "চার্জ কম (অবস্থানসহ)",
               "airplane_guard": "এয়ারপ্লেন মোড চালু"}
MAX_PHOTO_BYTES = 5 * 1024 * 1024   # rows-3-11: one evidence photo


def _f(v):
    """Parse a float-ish value; '' / None -> None."""
    if v in (None, ""):
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _i(v):
    if v in (None, ""):
        return None
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


def _went_dark_since(phone, now=None):
    """Return the datetime the phone likely went dark, else None.

    A phone is "dark" if it is armed AND we have a last heartbeat AND the gap
    since the phone was last seen (heartbeat OR any engine delivery) exceeds
    antitheft.went_dark_threshold_min(interval, battery_optimised). We return the
    last-seen time (so the UI can say "last seen at ..."). A phone that never
    reported a heartbeat is NOT considered dark (we have nothing to compare)."""
    now = now or timezone.now()
    from .logic import antitheft as _at
    engine_on, last_ingest, caps = False, None, {}
    try:  # b6-antitheft: an enabled native engine also counts as "watching"
        eng = phone.engine
        engine_on = bool(eng.enabled)
        last_ingest = eng.last_ingest_at
        caps = eng.capabilities or {}
    except Exception:
        engine_on = False
    if not (phone.armed or engine_on) or not phone.last_heartbeat_at:
        return None
    # at-heartbeat: ANY delivery from the engine (an event batch too) proves
    # the phone is alive, not only a heartbeat row.
    seen = _at.last_seen_at(phone.last_heartbeat_at, last_ingest)
    threshold = _at.went_dark_threshold_min(
        phone.heartbeat_interval_min, _at.battery_optimised(caps))
    if (now - seen) > timedelta(minutes=threshold):
        return seen
    return None


def _photo_url(request, ev):
    if ev.photo:
        try:
            return request.build_absolute_uri(ev.photo.url)
        except Exception:
            return None
    return None


def _lost_phone_payload(request, phone, viewer_is_owner):
    """The "My lost phone" view data. Coarse + honest."""
    now = timezone.now()
    dark_since = _went_dark_since(phone, now)
    last_loc = None
    if phone.last_lat is not None and phone.last_lng is not None:
        last_loc = {"lat": phone.last_lat, "lng": phone.last_lng,
                    "at": phone.last_heartbeat_at.isoformat()
                    if phone.last_heartbeat_at else None}
    trail = [{"lat": h.lat, "lng": h.lng, "at": h.at.isoformat()}
             for h in phone.heartbeats.all()[:TRAIL_LIMIT]
             if h.lat is not None and h.lng is not None]
    # rows-3-11 (privacy): intruder photos, IMEIs and SIM / number details
    # are the OWNER's. A circle member helping while the phone is lost sees
    # where it is and what happened — never the thief's face, the IMEIs or a
    # number. The owner's photos load through the auth-checked
    # security/event/<id>/photo (the app's path); no bearer media link that
    # anyone holding it could open is put in this answer any more.
    from .logic.antitheft import helper_safe_data
    events = []
    for e in phone.captured_events.all()[:TRAIL_LIMIT]:
        if not viewer_is_owner and (e.photo or e.kind == "intruder_photo"):
            continue
        row = {"kind": e.kind,
               "data": e.data if viewer_is_owner else helper_safe_data(e.data),
               "at": (e.at or e.created_at).isoformat(),
               "photo_url": None}
        if viewer_is_owner:
            row["id"] = e.id
            row["has_photo"] = bool(e.photo)
        events.append(row)
    sim = None
    sc = phone.captured_events.filter(kind="sim_change").order_by("-created_at").first()
    if sc:
        sim = dict(sc.data or {}) if viewer_is_owner else helper_safe_data(sc.data)
        sim["at"] = (sc.at or sc.created_at).isoformat()
    return {
        "imei1": phone.imei1 if viewer_is_owner else None,
        "imei2": phone.imei2 if viewer_is_owner else None,
        "model": phone.model_name,
        "armed": phone.armed,
        "lost_mode": phone.lost_mode,
        "frozen": sec.is_frozen(phone, now),
        "went_dark_at": dark_since.isoformat() if dark_since else None,
        "last_location": last_loc,
        "trail": trail,
        "events": events,
        "sim_change": sim,
        "status": phone.status,
        "viewer": "owner" if viewer_is_owner else "circle",
    }


# --------------------------------------------------------------------------
# POST security/heartbeat  — the native engine phones home (offline-first)
# --------------------------------------------------------------------------

class HeartbeatView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        phone = _primary_phone(request.user)
        now = timezone.now()
        lat = _f(request.data.get("lat"))
        lng = _f(request.data.get("lng"))
        battery = _i(request.data.get("battery"))
        network = str(request.data.get("network", ""))[:16]

        PhoneHeartbeat.objects.create(
            phone=phone, lat=lat, lng=lng, battery=battery, network=network)
        PhoneHeartbeat.prune(phone)

        phone.last_heartbeat_at = now
        if lat is not None and lng is not None:
            phone.last_lat = lat
            phone.last_lng = lng
        # Phone is alive again — clear the went-dark latch so a future gap can
        # re-alert, and close the went-dark alert(s) (at-heartbeat).
        if phone.went_dark_alerted:
            try:
                from .views_antitheft import resolve_went_dark
                resolve_went_dark(phone)
            except Exception:
                pass
        phone.went_dark_alerted = False
        phone.save(update_fields=["last_heartbeat_at", "last_lat", "last_lng",
                                  "went_dark_alerted", "updated_at"])

        # Return the current actionable state so the device can react even if it
        # goes offline right after.
        return Response({
            "lost_mode": phone.lost_mode,
            "lost_message": phone.lost_message,
            "lost_contact": phone.lost_contact,
            "armed": phone.armed,
            "frozen": sec.is_frozen(phone, now),
            "heartbeat_interval_min": phone.heartbeat_interval_min,
        })


# --------------------------------------------------------------------------
# POST security/events  — store-and-forward captured evidence
#   JSON:       {events:[{kind,data,at}]}
#   multipart:  file=<photo> + kind + data(JSON string)  (single intruder photo)
# --------------------------------------------------------------------------

class CapturedEventsView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser, MultiPartParser, FormParser]
    VALID = {k for k, _ in CapturedEvent.KINDS}
    # kind -> theft signal to register (freeze). Not every kind freezes.
    SIGNAL_FOR = {"sim_change": "sim_change", "airplane_guard": "snatch"}

    def _parse_at(self, raw):
        if not raw:
            return timezone.now()
        from django.utils.dateparse import parse_datetime
        try:
            dt = parse_datetime(raw) if isinstance(raw, str) else raw
            return dt or timezone.now()
        except Exception:
            return timezone.now()

    def _store(self, phone, kind, data, at, photo=None):
        return CapturedEvent.objects.create(
            phone=phone, kind=kind, data=data or {}, at=at, photo=photo)

    def post(self, request):
        phone = _primary_phone(request.user)
        now = timezone.now()
        created, signalled = [], set()

        uploaded = request.FILES.get("file") or request.FILES.get("photo")
        if uploaded is not None:
            # rows-3-11: an evidence photo is a small camera JPEG/PNG — never
            # an unbounded file of any kind on the server's disk
            if getattr(uploaded, "size", 0) > MAX_PHOTO_BYTES:
                return Response({"ok": False, "reason": "photo_too_large",
                                 "max_bytes": MAX_PHOTO_BYTES},
                                status=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE)
            head = uploaded.read(8)
            uploaded.seek(0)
            if not (head.startswith(b"\xff\xd8\xff")
                    or head.startswith(b"\x89PNG\r\n\x1a\n")):
                return Response({"ok": False, "reason": "not_a_photo"},
                                status=status.HTTP_400_BAD_REQUEST)
            # multipart single-event variant (intruder photo, usually)
            kind = str(request.data.get("kind", "intruder_photo"))
            if kind not in self.VALID:
                return Response({"ok": False, "reason": "bad_kind"},
                                status=status.HTTP_400_BAD_REQUEST)
            raw = request.data.get("data")
            if isinstance(raw, str):
                import json
                try:
                    raw = json.loads(raw)
                except Exception:
                    raw = {}
            ev = self._store(phone, kind, raw or {},
                             self._parse_at(request.data.get("at")), photo=uploaded)
            created.append(ev)
            if kind in self.SIGNAL_FOR:
                signalled.add(self.SIGNAL_FOR[kind])
        else:
            events = request.data.get("events") or []
            if not isinstance(events, list):
                return Response({"ok": False, "reason": "events_not_list"},
                                status=status.HTTP_400_BAD_REQUEST)
            for e in events[:MAX_EVENTS_PER_BATCH]:   # rows-3-11: bounded
                kind = str((e or {}).get("kind", ""))
                if kind not in self.VALID:
                    continue
                ev = self._store(phone, kind, (e or {}).get("data") or {},
                                 self._parse_at((e or {}).get("at")))
                created.append(ev)
                if kind in self.SIGNAL_FOR:
                    signalled.add(self.SIGNAL_FOR[kind])

        if not created:
            return Response({"ok": False, "reason": "no_valid_events"},
                            status=status.HTTP_400_BAD_REQUEST)

        # A SIM change / airplane-guard / snatch freezes the handset.
        for signal in signalled:
            sec.register_signal(phone, signal, now)
        if signalled:
            phone.save()

        # Alert owner + circle ONCE per batch.
        kinds = sorted({e.kind for e in created})
        _notify_owner_and_circle(
            request.user,
            "New evidence captured on your phone",
            f"Assisto stored {len(created)} evidence item(s) "
            f"({', '.join(kinds)}) from your protected phone. "
            + ("Sensitive actions are now frozen for safety. "
               if signalled else "")
            + "Open Assisto > My lost phone to review.",
            meta={"kinds": kinds, "count": len(created),
                  "frozen": bool(signalled), "at": now.isoformat()})

        return Response({
            "ok": True,
            "stored": len(created),
            "frozen": sec.is_frozen(phone, now),
            "frozen_until": phone.frozen_until.isoformat() if phone.frozen_until else None,
        })


# --------------------------------------------------------------------------
# POST security/lost-mode  {on:bool, message?, contact?, reward?}
#   ON  = protective, no delay.
#   OFF = must go through security/action ('turn_off_lost') -> 409 here.
# --------------------------------------------------------------------------

class LostModeView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        phone = _primary_phone(request.user)
        on = request.data.get("on")
        on = bool(on) if isinstance(on, bool) else str(on).lower() in ("1", "true", "yes", "on")

        if not on:
            # Turning OFF lost mode is the sensitive 'turn_off_lost' action; it
            # cannot be done directly here (a thief must not be able to clear it).
            return Response(
                {"ok": False, "reason": "use_security_action",
                 "action": "turn_off_lost", "endpoint": "security/action",
                 "detail": "Turning off lost mode is a protected action: POST "
                           "security/action {action:'turn_off_lost', pin, lat, lng}."},
                status=status.HTTP_409_CONFLICT)

        now = timezone.now()
        was_on = bool(phone.lost_mode)
        phone.lost_mode = True
        if request.data.get("message") is not None:
            phone.lost_message = str(request.data.get("message"))[:2000]
        if request.data.get("contact") is not None:
            phone.lost_contact = str(request.data.get("contact"))[:120]
        if request.data.get("reward") is not None:
            phone.lost_reward = str(request.data.get("reward"))[:160]
        if phone.lost_since is None:
            phone.lost_since = now
        phone.save()

        if was_on and NotifEvent.objects.filter(
                user=request.user, type="security",
                meta__lost_since=phone.lost_since.isoformat()).exists():
            # rows-3-11 (privacy / no spam): this lost episode was already
            # announced — a second "on" (message edit, a retry) never tells
            # the whole circle again; the first alert stands.
            return Response({"ok": True, "lost_mode": True,
                             "lost_since": phone.lost_since.isoformat()})
        when = now.strftime("%Y-%m-%d %H:%M")
        _notify_owner_and_circle(
            request.user,
            "Lost mode turned on",
            f"Lost mode was turned on for your phone around {when}. The device "
            f"will show your contact message and keep reporting its location. "
            f"Open Assisto > My lost phone to help track it.",
            route="security/lost-phone",
            meta={"lost_since": phone.lost_since.isoformat()})

        return Response({"ok": True, "lost_mode": True,
                         "lost_since": phone.lost_since.isoformat()})


# --------------------------------------------------------------------------
# GET security/lost-phone  — the "My lost phone" view
#   Owner always. A circle member (accepted) OR the family_approver may read it
#   ONLY while lost_mode OR went-dark is active (so family can help track).
# --------------------------------------------------------------------------

class LostPhoneView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        pid = request.query_params.get("phone_id")
        if pid:
            # qs: a non-numeric id was a 500; same 404 as an unknown phone.
            phone = (ProtectedPhone.objects.filter(pk=_i(pid)).first()
                     if _i(pid) is not None else None)
            if phone is None:
                return Response({"ok": False, "reason": "not_found"},
                                status=status.HTTP_404_NOT_FOUND)
        else:
            phone = ProtectedPhone.objects.filter(
                owner=request.user).order_by("created_at").first()
            if phone is None:
                phone = _primary_phone(request.user)

        is_owner = phone.owner_id == request.user.id
        if not is_owner:
            # Family-help path: must be an accepted circle member OR the
            # family_approver of THIS phone, AND the phone must actually be
            # lost/dark right now (so this is never a general tracking backdoor).
            now = timezone.now()
            active = phone.lost_mode or (_went_dark_since(phone, now) is not None)
            if not active:
                return Response({"ok": False, "reason": "not_active"},
                                status=status.HTTP_403_FORBIDDEN)
            # qs: a contact the owner BLOCKED (state stays "accepted",
            # blocked=True) must never read the location trail, and the
            # family approver must still be an accepted, unblocked member.
            is_member = CircleMember.objects.filter(
                user=phone.owner, peer_user=request.user, state="accepted",
                blocked=False).exists()
            appr = phone.family_approver if phone.family_approver_id else None
            is_approver = (appr is not None
                           and appr.peer_user_id == request.user.id
                           and appr.state == "accepted" and not appr.blocked)
            if not (is_member or is_approver):
                return Response({"ok": False, "reason": "forbidden"},
                                status=status.HTTP_403_FORBIDDEN)

        return Response(_lost_phone_payload(request, phone, is_owner))


# --------------------------------------------------------------------------
# GET security/event/<id>/photo  — owner-only evidence photo stream
# --------------------------------------------------------------------------

class CapturedPhotoView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        ev = CapturedEvent.objects.filter(pk=pk).first()
        if ev is None or ev.phone.owner_id != request.user.id or not ev.photo:
            raise Http404
        return FileResponse(ev.photo.open("rb"))


# ==========================================================================
# RECOVERY HELPERS  (/api/v1/recovery/...)  — mostly text; auth required.
# NEVER fabricate data: unknown values are left as clear placeholders.
# ==========================================================================

def _vault_sims(user):
    """Best-effort old SIM numbers from the user's document vault, else []. We
    look for SIM/phone numbers stored in a vault doc's structured details; if
    none, we return [] and the draft prints a blank placeholder (honest)."""
    try:
        from .models import Document
    except Exception:
        return []
    out = []
    for d in Document.objects.filter(user=user):
        det = d.details or {}
        for k, v in det.items():
            kl = str(k).lower()
            if ("sim" in kl or "msisdn" in kl or "mobile" in kl
                    or "phone" in kl) and v:
                out.append(str(v))
    return out


def _vault_serial(user):
    """Best-effort device serial number from the vault device record (IMEIs can
    be re-flashed, but the serial is a second anchor for the evidence pack)."""
    try:
        from .models import Document
    except Exception:
        return ""
    for d in Document.objects.filter(user=user, doc_type="device"):
        det = d.details or {}
        for k, v in det.items():
            if "serial" in str(k).lower() and v:
                return str(v)
    return ""


def _when_place(phone):
    """(when_text, place_text) from last_location + went_dark — honest/coarse."""
    ds = _went_dark_since(phone)
    when = ds.strftime("%Y-%m-%d %H:%M") if ds else (
        phone.lost_since.strftime("%Y-%m-%d %H:%M") if phone.lost_since else "")
    place = ""
    if phone.last_lat is not None and phone.last_lng is not None:
        place = f"{phone.last_lat:.5f}, {phone.last_lng:.5f}"
    return when, place


class GdDraftView(APIView):
    """GET recovery/gd-draft -> {text}: a ready-to-paste General Diary draft."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        lang = req_lang(request)
        phone = _primary_phone(request.user)
        sims = _vault_sims(request.user)
        serial = _vault_serial(request.user)
        when, place = _when_place(phone)
        name = getattr(request.user, "name", "") or ""

        serial_en = serial or "(write the serial number from Settings > About)"
        serial_bn = serial or "(সেটিংস > ফোন সম্পর্কে থেকে সিরিয়াল নম্বর লিখুন)"
        imei1 = phone.imei1 or pick(lang, "(জানা নেই)", "(unknown)")
        imei2 = phone.imei2 or pick(lang, "(জানা নেই)", "(নেই)" if False else "(none)")
        model = phone.model_name or pick(lang, "(জানা নেই)", "(unknown)")
        sim_line = ", ".join(sims) if sims else pick(
            lang, "(পুরোনো সিম নম্বর এখানে লিখুন)", "(write your old SIM number(s) here)")
        when = when or pick(lang, "(আনুমানিক সময় লিখুন)", "(write the approximate time)")
        place = place or pick(lang, "(স্থান লিখুন)", "(write the place)")

        if lang == "en":
            text = (
                f"To\nThe Officer-in-Charge\n[Police Station]\n\n"
                f"Subject: General Diary for a lost/stolen mobile phone\n\n"
                f"Sir,\n"
                f"I, {name or '[your name]'}, respectfully state that my mobile "
                f"phone went missing on/around {when} near {place}.\n\n"
                f"Phone details:\n"
                f"  Model: {model}\n"
                f"  IMEI 1: {imei1}\n"
                f"  IMEI 2: {imei2}\n"
                f"  Serial number: {serial_en}\n"
                f"  SIM number(s): {sim_line}\n\n"
                f"The phone was protected by the Assisto app. Server-side evidence "
                f"(a recent location trail and any SIM-change record) is available "
                f"and can be produced on request.\n\n"
                f"I request a General Diary be recorded so I can inform my mobile "
                f"operator and request an IMEI block.\n\n"
                f"Yours faithfully,\n{name or '[your name]'}\n"
                f"[your phone] [date]")
        else:
            text = (
                f"বরাবর\nভারপ্রাপ্ত কর্মকর্তা\n[থানার নাম]\n\n"
                f"বিষয়: হারানো/চুরি হওয়া মোবাইল ফোন সম্পর্কে সাধারণ ডায়েরি\n\n"
                f"জনাব,\n"
                f"আমি {name or '[আপনার নাম]'} বিনীতভাবে জানাচ্ছি যে, আমার মোবাইল "
                f"ফোনটি আনুমানিক {when} সময়ে {place} এলাকার কাছে হারিয়ে যায়।\n\n"
                f"ফোনের বিবরণ:\n"
                f"  মডেল: {model}\n"
                f"  IMEI ১: {imei1}\n"
                f"  IMEI ২: {imei2}\n"
                f"  সিরিয়াল নম্বর: {serial_bn}\n"
                f"  সিম নম্বর: {sim_line}\n\n"
                f"ফোনটি Assisto অ্যাপ দিয়ে সুরক্ষিত ছিল। সার্ভারে সংরক্ষিত প্রমাণ "
                f"(সাম্প্রতিক অবস্থানের তথ্য ও সিম পরিবর্তনের রেকর্ড) প্রয়োজনে "
                f"সরবরাহ করা সম্ভব।\n\n"
                f"অনুগ্রহ করে একটি সাধারণ ডায়েরি লিপিবদ্ধ করুন, যাতে আমি আমার "
                f"মোবাইল অপারেটরকে জানিয়ে IMEI ব্লক করার অনুরোধ করতে পারি।\n\n"
                f"নিবেদক,\n{name or '[আপনার নাম]'}\n"
                f"[আপনার ফোন] [তারিখ]")
        return Response({"text": text})


class SpLetterView(APIView):
    """GET recovery/sp-letter -> {text}: escalation letter to the District SP."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        lang = req_lang(request)
        phone = _primary_phone(request.user)
        when, place = _when_place(phone)
        name = getattr(request.user, "name", "") or ""
        gd = phone.gd_number or pick(lang, "(জিডি নম্বর লিখুন)", "(write your GD number)")
        model = phone.model_name or pick(lang, "(জানা নেই)", "(unknown)")
        imei1 = phone.imei1 or pick(lang, "(জানা নেই)", "(unknown)")

        if lang == "en":
            text = (
                f"To\nThe Superintendent of Police (SP)\n[District]\n\n"
                f"Subject: Request for assistance recovering a stolen mobile phone "
                f"(GD No. {gd})\n\n"
                f"Respected Sir,\n"
                f"With reference to General Diary No. {gd}, my phone ({model}, "
                f"IMEI {imei1}) was lost/stolen on/around {when} near {place}. "
                f"Despite filing the GD, the phone has not yet been recovered.\n\n"
                f"The device is protected by the Assisto app, which has preserved a "
                f"recent location trail and SIM-change evidence. I respectfully "
                f"request your office to direct the concerned station to pursue the "
                f"IMEI block with the operator and to make use of the available "
                f"location evidence.\n\n"
                f"I am ready to provide all evidence and cooperate fully.\n\n"
                f"Yours faithfully,\n{name or '[your name]'}\n[your phone] [date]")
        else:
            text = (
                f"বরাবর\nপুলিশ সুপার (এসপি)\n[জেলা]\n\n"
                f"বিষয়: চুরি হওয়া মোবাইল ফোন উদ্ধারে সহায়তার আবেদন "
                f"(জিডি নং {gd})\n\n"
                f"শ্রদ্ধেয় মহোদয়,\n"
                f"সাধারণ ডায়েরি নং {gd} এর সূত্রে জানাচ্ছি যে, আমার ফোনটি "
                f"({model}, IMEI {imei1}) আনুমানিক {when} সময়ে {place} এলাকার "
                f"কাছে হারিয়ে/চুরি হয়ে যায়। জিডি করার পরও এখনো ফোনটি উদ্ধার "
                f"হয়নি।\n\n"
                f"ফোনটি Assisto অ্যাপ দিয়ে সুরক্ষিত এবং অ্যাপে সাম্প্রতিক "
                f"অবস্থানের তথ্য ও সিম পরিবর্তনের প্রমাণ সংরক্ষিত আছে। অনুগ্রহ "
                f"করে সংশ্লিষ্ট থানাকে অপারেটরের মাধ্যমে IMEI ব্লক করার এবং "
                f"সংরক্ষিত অবস্থানের তথ্য কাজে লাগানোর নির্দেশ দিন।\n\n"
                f"আমি সকল প্রমাণ সরবরাহ করতে এবং সম্পূর্ণ সহযোগিতা করতে প্রস্তুত।\n\n"
                f"নিবেদক,\n{name or '[আপনার নাম]'}\n[আপনার ফোন] [তারিখ]")
        return Response({"text": text})


class EvidencePdfView(APIView):
    """GET recovery/evidence.pdf -> a PDF evidence pack. Owner-only. Reuses the
    same reportlab mechanism as MoneyReportExportView; falls back to text."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        from .i18n import pick, req_lang
        lang = req_lang(request)
        phone = _primary_phone(request.user)  # owner's own primary phone
        when, place = _when_place(phone)
        unk = pick(lang, "(অজানা)", "(unknown)")
        title = pick(lang, "Assisto — হারানো / চুরি হওয়া ফোনের প্রমাণপত্র",
                     "ASSISTO — LOST / STOLEN PHONE EVIDENCE PACK")
        gen = timezone.localtime(timezone.now()).strftime("%Y-%m-%d %H:%M %Z")
        facts = [
            ("row", pick(lang, "মালিক", "Owner"), getattr(request.user, "name", "") or unk),
            ("row", pick(lang, "মডেল", "Model"), phone.model_name or unk),
            ("row", "IMEI 1", phone.imei1 or unk),
            ("row", "IMEI 2", phone.imei2 or unk),
            ("row", pick(lang, "জিডি নম্বর", "GD number"),
             phone.gd_number or pick(lang, "(করা হয়নি)", "(not filed)")),
            ("row", pick(lang, "অবস্থা", "Status"),
             # rows-3-11 (Bangla): the Bangla pack says it in Bangla (it
             # printed "owned · armed True · lost mode False")
             pick(lang, "%s · সুরক্ষা %s · হারানো মোড %s" % (
                 PDF_STATUS_BN.get(phone.status, phone.status),
                 "চালু" if phone.armed else "বন্ধ",
                 "চালু" if phone.lost_mode else "বন্ধ"),
                 f"{phone.status} · armed {phone.armed} · lost mode {phone.lost_mode}")),
            ("row", pick(lang, "শেষ দেখা (আনুমানিক)", "Approx. last seen"),
             f"{when or unk} · {place or unk}"),
        ]
        trail_items = []
        trail = [h for h in phone.heartbeats.all()[:TRAIL_LIMIT]
                 if h.lat is not None and h.lng is not None]
        for h in trail:
            trail_items.append(("b", f"{h.at.strftime('%Y-%m-%d %H:%M')}  "
                                     f"{h.lat:.5f}, {h.lng:.5f}  "
                                     f"(battery {h.battery if h.battery is not None else '?'}%, "
                                     f"{h.network or '?'})"))
        if not trail_items:
            trail_items.append(pick(lang, "(কোনো অবস্থান রেকর্ড নেই)",
                                    "(no location heartbeats recorded)"))
        ev_items = []
        for e in list(phone.captured_events.all()[:TRAIL_LIMIT]):
            t = (e.at or e.created_at).strftime("%Y-%m-%d %H:%M")
            kind = pick(lang, PDF_KIND_BN.get(e.kind, e.kind), e.kind)
            ev_items.append(("b", f"{t}  {kind}  {e.data or {}}"))
        if not ev_items:
            ev_items.append(pick(lang, "(কোনো ঘটনা ধরা পড়েনি)", "(no captured events)"))
        sig_items = [("b", f"{s.get('at', '?')}  {s.get('kind', '?')}")
                     for s in (phone.signals or [])] or [pick(lang, "(নেই)", "(none)")]
        note = pick(lang,
                    "এই প্রমাণপত্র Assisto সার্ভারের নিজস্ব রেকর্ড থেকে তৈরি। "
                    "(অজানা) লেখা মান কখনো ধরা পড়েনি — লুকানো হয়নি।",
                    "This pack is generated from Assisto's own server records. "
                    "Values marked (unknown) were never captured — not withheld.")
        sections = [
            (pick(lang, "ফোনের তথ্য", "Phone"), facts),
            (pick(lang, "সাম্প্রতিক অবস্থানের পথ", "Location trail (recent heartbeats)"), trail_items),
            (pick(lang, "ধরা পড়া ঘটনা", "Captured events"), ev_items),
            (pick(lang, "চুরির সংকেত", "Theft signals"), sig_items),
        ]
        try:
            from . import pdf_bn
            pdf = pdf_bn.report(title, [pick(lang, "তৈরি: ", "Generated: ") + gen],
                                sections, lang=lang, note=note)
            resp = HttpResponse(pdf, content_type="application/pdf")
            resp["Content-Disposition"] = 'attachment; filename="assisto-evidence.pdf"'
            return resp
        except Exception:  # noqa: BLE001 — plain text, never a 500
            lines = [title, gen, ""]
            for head, items in sections:
                lines.append(head)
                lines += ["  " + " ".join(str(x) for x in (it[1:] if isinstance(it, tuple) else [it]))
                          for it in items]
            return HttpResponse("\n".join(lines + ["", note]), content_type="text/plain")


class PoliceStationsView(APIView):
    """GET recovery/police-stations?lat&lng -> nearest REAL police stations.

    truth (owner FINAL ORDER 27 Oct): this used to answer from a curated
    one-station sample (Shahbag, Dhaka) for every user in Bangladesh. It now
    uses the same live layer as Nearby (core.nearby: Google Places when the
    owner's key works, else OpenStreetMap Overpass, cached + rate-limited,
    with the licence attribution). No location, or the source is down ->
    available:false with an honest reason — never a sample station."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        lang = req_lang(request)
        lat = _f(request.query_params.get("lat"))
        lng = _f(request.query_params.get("lng"))
        if lat is None or lng is None:
            return Response({"available": False,
                             "reason": "no_location",
                             "stations": [],
                             "message": pick(lang,
                                "অবস্থান দিলে কাছের থানা দেখানো যাবে।",
                                "Share a location to see nearby police stations.")})
        from . import nearby as nb
        try:
            results, source = nb.search(lat, lng, "police", lang=lang)
        except Exception:
            return Response({"available": False, "reason": "source_down",
                             "stations": [],
                             "message": pick(lang,
                                "এখন থানার তালিকা আনা গেল না। জরুরি হলে ৯৯৯-এ কল করুন।",
                                "Couldn't load police stations now. In an emergency call 999.")})
        stations = [{
            "name": p.get("name") or "",
            "lat": p.get("lat"), "lng": p.get("lon"),
            "phone": p.get("phone"),
            "distance_m": p.get("distance_m"),
            "directions": p.get("maps"),
        } for p in results]
        return Response({
            "available": bool(stations),
            "reason": "" if stations else "none_found",
            "source": source,                     # 'places' | 'osm'
            "attribution": nb.attribution(source),
            "stations": stations,
        })
