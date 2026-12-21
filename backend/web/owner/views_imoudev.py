"""cctvconnect (owner order 9 Nov 17:20): Owner Admin -> Imou test cameras.
The owner adds HIS OWN Imou camera (e.g. a Ranger 2C on his desk) by the
sticker's serial number + Safety Code, bound to Assisto's Imou developer
account (bindDevice; the code is used once, never stored), after ticking the
on-screen consent. The camera lands on the owner's own CCTV place as an
"owner test device"; live, alarms and snapshots then work in the app like
any Imou camera. "Unlink" calls unBindDevice. No video or picture is ever
shown on this page (admin never sees video) — serials and states only."""
from django.http import HttpResponseRedirect
from django.views.decorators.http import require_http_methods

from . import security as S
from .base import owner_view, page, to_int

L = {
    "bn": {"title": "Imou পরীক্ষার ক্যামেরা", "serial": "সিরিয়াল নম্বর (SN)",
           "code": "Safety Code (স্টিকারে লেখা)", "name": "নাম (ঐচ্ছিক)", "add": "যুক্ত করুন",
           "unlink": "সরান (unbind)", "none": "এখনো কোনো পরীক্ষার ক্যামেরা নেই।",
           "intro": "আপনার নিজের Imou ক্যামেরা (যেমন Ranger 2C) Assisto-র Imou ডেভেলপার অ্যাকাউন্টে যুক্ত করুন। "
                    "কোডটি একবারই ব্যবহার হয়, কোথাও রাখা হয় না। ক্যামেরাটি আপনার নিজের CCTV জায়গায় \"মালিকের পরীক্ষার ডিভাইস\" হিসেবে আসবে — "
                    "লাইভ, সতর্কতা ও ছবি অ্যাপে দেখুন। গ্রাহকের ক্যামেরা তাঁর উপস্থিতি ও সম্মতি ছাড়া কখনো এভাবে যুক্ত করবেন না।",
           "off": "Imou চাবি এখনো সবুজ নয় — Integrations → Imou → Test আগে চাপুন।",
           "state": "অবস্থা", "cams": "ক্যামেরা", "lat": "সতর্কতা পৌঁছাতে",
           "rt_title": "আসল পরীক্ষা — ধাপে ধাপে ফল", "rt_none": "এখনো কোনো ধাপ চালানো হয়নি — ফোনে ক্যামেরা যুক্ত করে লাইভ খুলুন, ক্যামেরার সামনে হাঁটুন।",
           "rt_log": "লগ (নতুন আগে)", "rt_report": "সমস্যা হলে এই লেখাটি কপি করে পাঠান (কোনো গোপন তথ্য নেই)",
           "rt_clear": "নতুন করে পরীক্ষা শুরু (লগ মুছুন)", "rt_cleared": "লগ মোছা হয়েছে",
           "rt_play": "প্লেব্যাক পরীক্ষা (শেষ ১০ মিনিট)", "rt_time": "সময়", "rt_step": "ধাপ", "rt_result": "ফল", "rt_detail": "বিস্তারিত", "ok": "যুক্ত হয়েছে", "removed": "সরানো হয়েছে"},
    "en": {"title": "Imou test cameras", "serial": "Serial number (SN)",
           "code": "Safety Code (on the sticker)", "name": "Name (optional)", "add": "Link",
           "unlink": "Unlink (unbind)", "none": "No test camera yet.",
           "intro": "Link your OWN Imou camera (e.g. a Ranger 2C) to Assisto's Imou developer account. "
                    "The code is used once and never stored. It appears on your own CCTV place as an "
                    "\"owner test device\" — watch live, alerts and snapshots in the app. Never link a "
                    "customer's camera this way without them present and agreeing.",
           "off": "The Imou keys are not green yet — press Integrations → Imou → Test first.",
           "state": "State", "cams": "Cameras", "lat": "Alert delay",
           "rt_title": "Real test — result of each step", "rt_none": "No step run yet — link the camera on the phone, open live, walk in front of the camera.",
           "rt_log": "Log (newest first)", "rt_report": "If something fails, copy this text and send it (no secrets in it)",
           "rt_clear": "Start a fresh test (clear the log)", "rt_cleared": "Log cleared",
           "rt_play": "Test playback (last 10 min)", "rt_time": "Time", "rt_step": "Step", "rt_result": "Result", "rt_detail": "Detail", "ok": "Linked", "removed": "Unlinked"},
}


def _owner_site(user):
    from core.models import ShopSite
    site = ShopSite.objects.filter(owner=user).order_by("created").first()
    if site is None:
        site = ShopSite.objects.create(owner=user, name="Owner test (Imou)", kind="home")
    return site


def rows_for(user, lang="en"):
    from core.models import CctvCloudLink
    out = []
    for l in CctvCloudLink.objects.filter(site__owner=user, provider="imou",
                                          mode="device_code").exclude(status="revoked"):
        for s in l.serials or []:
            qs = l.site.cameras.filter(vendor_ref__startswith="%s:" % s)
            cams = qs.count()
            # imou-real: alarm push latency (camera -> Assisto), last + median
            lats = sorted(x for c in qs.only("compat") for x in
                          ((c.compat or {}).get("imou_latency_s") or []) if isinstance(x, (int, float)))
            last = [x for c in qs.only("compat") for x in ((c.compat or {}).get("imou_latency_s") or [])[-1:]]
            out.append({"link": l.id, "serial": s, "site": l.site.name, "status": l.status,
                        "cameras": cams, "cam_id": qs.values_list("id", flat=True).first(),
                        "latency": _lat_text(last[-1], lats, lang) if lats and last else "—",
                        "test": s in ((l.state or {}).get("owner_test") or [])})
    return out


@require_http_methods(["GET", "POST"])
@owner_view()
def imou_devices(request):
    from core import cctv_connect_views as V
    from core.logic import cctv_connect as CC
    lang = getattr(request, "owner_lang", "bn")
    lab = L.get(lang, L["bn"])
    msg, err = "", ""
    if request.method == "POST":
        act = request.POST.get("action", "")
        if act == "add":
            site = _owner_site(request.owner)
            try:
                link, devs = V.devbind(request.owner, site, "imou", request.POST.get("serial"),
                                       request.POST.get("code"), request.POST.get("consent"))
                items = [{"serial": d["serial"], "channel": c["no"],
                          "name": request.POST.get("name", "")[:100]}
                         for d in devs for c in d["channels"]] or [
                    {"serial": CC.base.clean_serial(request.POST.get("serial")), "channel": 0,
                     "name": request.POST.get("name", "")[:100]}]
                V.import_items(link, request.owner, items, lang)
                msg = lab["ok"]
            except V.BindRefused as e:
                err = e.bn if lang == "bn" else e.en
        elif act == "test_playback":
            # imou-rt: ask Imou for a playback address of the last 10 minutes
            # of the owner's OWN camera; only the result is shown (no video
            # on this page) and it lands in the real-test log
            msg = playback_probe(request.owner, request.POST.get("camera"), lang)
        elif act == "clear_rt":
            # imou-rt: start a fresh real test (only the owner's own places)
            from core.models import ShopSite
            from core.cctv_act_views import guard_update
            from core.logic import cctv_realtest as RT
            for site in ShopSite.objects.filter(owner=request.owner):
                guard_update(site, RT.KEY, lambda v: v.update(ev=[]))
            msg = lab["rt_cleared"]
        elif act == "unlink":
            from core.models import CctvCloudLink
            link = CctvCloudLink.objects.filter(pk=to_int(request.POST.get("link"), 0), site__owner=request.owner,
                                                provider="imou").first()
            if link is not None:
                V.revoke_link(link)
                S.audit(request, request.owner, "imou.unlink", "cctv_link:%s" % link.pk)
                msg = lab["removed"]
        if not err:
            return HttpResponseRedirect("/owner/imou-devices?m=" + msg)
    return page(request, "owner/imou_devices.html",
                {"L": lab, "rows": rows_for(request.owner, lang), "on": CC.enabled("imou"),
                 "consent": V.CONSENT_TEXT[0] if lang == "bn" else V.CONSENT_TEXT[1],
                 "err": err, "usage": _usage(lang), "rt": realtest_view(request.owner, lang)},
                nav="imou_devices")


def playback_probe(user, camera_id, lang):
    import time as _t
    from core import cctv_connect_views as V
    from core.logic import cctv_connect as CC
    from core.logic import cctv_realtest as RT
    from core.models import ShopCamera
    cid = str(camera_id or "").strip()
    cam = (ShopCamera.objects.filter(pk=int(cid), site__owner=user, vendor="imou")
           .select_related("site").first() if cid.isdigit() else None)
    if cam is None:
        return "—"
    t0 = _t.monotonic()
    now = _t.time()
    try:
        out = V.stream_for(cam, "playback", start=now - 600, end=now - 30)
    except CC.ConnectError as e:
        RT.record(cam.site, "playback", False, e.code, vendor="imou", camera_id=cam.id,
                  decision="admin_probe", ms=int((_t.monotonic() - t0) * 1000))
        return RT.hint(e.code, lang) or e.code
    ok = out.get("proto") == "hls" and bool(out.get("url"))
    RT.record(cam.site, "playback", ok, "" if ok else str(out.get("proto") or "no_stream"),
              vendor="imou", camera_id=cam.id, proto=out.get("proto"),
              host=RT.host_of(out.get("url")), records=len(out.get("records") or []),
              source=out.get("source"), decision="admin_probe",
              ms=int((_t.monotonic() - t0) * 1000))
    return "OK HLS" if ok else (RT.hint(out.get("proto"), lang) or str(out.get("proto")))


def realtest_view(user, lang):
    """imou-rt: the owner's own real-test checklist + log + copyable report.
    Only this owner's places; secrets never stored (see cctv_realtest)."""
    from datetime import datetime, timedelta
    from core.models import ShopSite
    from core.logic import cctv_realtest as RT
    evs = []
    for site in ShopSite.objects.filter(owner=user).only("id", "guard", "owner"):
        evs.extend(RT.events(site))
    evs.sort(key=lambda e: float(e.get("t") or 0))
    lab = RT.LABELS["bn" if lang == "bn" else "en"]
    bd = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")
    checks = []
    for c, row in RT.checklist(evs).items():
        state = "todo" if row["ok"] is None else ("pass" if row["ok"] else "fail")
        checks.append({"key": c, "label": lab[c], "state": state, "state_label": lab[state]})
    rows = []
    for e in reversed(evs[-40:]):
        ts = (datetime.utcfromtimestamp(float(e.get("t") or 0)) + timedelta(hours=6)).strftime(
            "%d/%m %H:%M:%S")
        rows.append({"time": ts.translate(bd) if lang == "bn" else ts, "vendor": e.get("vendor", ""),
                     "step": e.get("step", ""), "ok": bool(e.get("ok")), "code": e.get("code", ""),
                     "detail": RT.describe(e, lang)})
    return {"checks": checks, "rows": rows, "report": RT.report_text(evs, lang) if evs else "",
            "any": bool(evs)}


def _lat_text(last, lats, lang):
    if lang == "bn":
        bd = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")
        return ("শেষ %.1f সে. · মাঝামাঝি %.1f সে. · %dটি সতর্কতা" % (
            last, lats[len(lats) // 2], len(lats))).translate(bd)
    return "last %.1f s · median %.1f s · %d alerts" % (last, lats[len(lats) // 2], len(lats))


def _usage(lang):
    """imou-real: this month's free-quota use (requests / pushes / data)."""
    try:
        from core.logic.cctv_connect import quota as Q
        return Q.text("imou", lang)
    except Exception:  # noqa: BLE001
        return ""
