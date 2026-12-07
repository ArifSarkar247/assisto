"""halaladz: Owner Admin -> HalalAdz support inbox. Every HalalAdz support
thread (SupportTicket topic="halaladz") in one list — unread first, unread
counts, open / resolved filter — and a thread page with photos + voice notes
(signed, expiring media links), quick replies, a free reply and Resolve.
Each reply / resolve goes to the owner audit log."""
from django.http import Http404
from django.views.decorators.http import require_http_methods

from . import security as S
from .base import done, owner_view, page, to_int

FILTERS = ("open", "resolved", "all")

L = {
    "bn": {"title": "HalalAdz সাপোর্ট", "open": "খোলা", "resolved": "সমাধান হয়েছে",
           "all": "সব", "unread": "না-পড়া", "none": "এখনো কোনো বার্তা নেই।",
           "user": "ব্যবহারকারী", "linked": "HalalAdz অ্যাকাউন্ট", "last": "শেষ বার্তা",
           "reply": "উত্তর পাঠান", "quick": "দ্রুত উত্তর", "resolve": "সমাধান হয়েছে চিহ্ন দিন",
           "reopen": "আবার খুলুন", "back": "← সব বার্তা", "you": "আপনি",
           "photo": "ছবি", "voice": "ভয়েস", "placeholder": "উত্তর লিখুন…",
           "off": "HALALADZ_SHARED_SECRET সেট না থাকায় ব্যবহারকারীরা এখন নতুন বার্তা পাঠাতে পারছেন না।"},
    "en": {"title": "HalalAdz support", "open": "Open", "resolved": "Resolved",
           "all": "All", "unread": "Unread", "none": "No messages yet.",
           "user": "User", "linked": "HalalAdz account", "last": "Last message",
           "reply": "Send reply", "quick": "Quick replies", "resolve": "Mark resolved",
           "reopen": "Re-open", "back": "← All threads", "you": "You",
           "photo": "Photo", "voice": "Voice", "placeholder": "Write a reply…",
           "off": "HALALADZ_SHARED_SECRET is not set, so users can't send new messages now."},
}


def _l(request):
    return L["en" if getattr(request, "owner_lang", "bn") == "en" else "bn"]


@require_http_methods(["GET"])
@owner_view(perm="act_support")
def hz_inbox(request):
    from core import halaladz as HZ
    from core.models import SupportTicket
    from core.views_halaladz import inbox_rows
    st = request.GET.get("status") or "open"
    if st not in FILTERS:
        st = "open"
    rows = [HZ.ticket_dict(t, with_user=True) for t in inbox_rows(st)]
    unread = sum(SupportTicket.objects.filter(topic=HZ.TOPIC)
                 .values_list("unread_owner", flat=True))
    return page(request, "owner/halaladz_inbox.html", {
        "rows": rows, "st": st, "filters": FILTERS, "L": _l(request),
        "unread_total": unread, "enabled": HZ.enabled()}, nav="halaladz")


@require_http_methods(["GET"])
@owner_view(perm="act_support")
def hz_thread(request, pk):
    from core import halaladz as HZ
    from core.models import SupportTicket
    t = SupportTicket.objects.filter(pk=pk, topic=HZ.TOPIC).select_related("user").first()
    if t is None:
        raise Http404
    if t.unread_owner:
        t.unread_owner = 0
        t.save(update_fields=["unread_owner"])
    lang = getattr(request, "owner_lang", "bn")
    quick = [en if lang == "en" else bn for bn, en in HZ.QUICK_REPLIES]
    return page(request, "owner/halaladz_thread.html", {
        "t": HZ.ticket_dict(t, with_user=True), "L": _l(request),
        "msgs": [HZ.message_dict(m) for m in t.messages.all()],
        "quick": quick}, nav="halaladz")


@require_http_methods(["POST"])
@owner_view(perm="act_support")
def hz_thread_act(request, pk):
    from core import halaladz as HZ
    from core.models import SupportTicket
    t = SupportTicket.objects.filter(pk=pk, topic=HZ.TOPIC).select_related("user").first()
    if t is None:
        raise Http404
    back = "/owner/halaladz-support/%d" % t.pk
    action = request.POST.get("action") or ""
    if action == "reply":
        m = HZ.owner_reply(t, request.owner, request.POST.get("text") or "")
        S.audit(request, request.owner, "halaladz.reply", "support:%s" % t.pk,
                after={"ok": m is not None}, ok=m is not None)
        return done(back, "saved" if m is not None else "invalid")
    if action in ("resolve", "reopen"):
        t.resolved = action == "resolve"
        if t.resolved:
            t.unread_owner = 0
        t.save(update_fields=["resolved", "unread_owner"])
        S.audit(request, request.owner, "halaladz." + action, "support:%s" % t.pk)
        return done(back)
    return done(back, "invalid")


# ---- hzteam (6 Dec): managed official profiles (account switch) ----------
ML = {
    "bn": {"title": "ম্যানেজড প্রোফাইল", "profile": "অফিসিয়াল প্রোফাইল",
           "manager": "ম্যানেজার (নিজের ব্যক্তিগত অ্যাকাউন্ট)", "add": "ম্যানেজার যোগ করুন",
           "remove": "সরান", "pid": "প্রোফাইলের আইডি",
           "mgr": "ম্যানেজারের আইডি, ফোন বা ইমেইল",
           "none": "এখনো কোনো ম্যানেজার নেই। যোগ করলে তিনি নিজের ফোন থেকে "
                   "অফিসিয়াল প্রোফাইল হিসেবে চালাতে পারবেন (ড্রয়ার → সুইচ)।",
           "log": "সাম্প্রতিক সুইচ (অডিট)",
           "how": "সুইচ ৪ ঘণ্টা চলে; সদস্যরা কখনো ম্যানেজারের ব্যক্তিগত প্রোফাইল দেখে না। "
                  "সরালে চালু সুইচও সাথে সাথে বন্ধ হয়।"},
    "en": {"title": "Managed profiles", "profile": "Official profile",
           "manager": "Manager (their own personal account)", "add": "Add manager",
           "remove": "Remove", "pid": "Profile ID", "mgr": "Manager's ID, phone or e-mail",
           "none": "No managers yet. Add one and they can act as the official "
                   "profile from their own phone (drawer → switch).",
           "log": "Recent switches (audit)",
           "how": "A switch lasts 4 hours; members never see the manager's personal "
                  "profile. Removing a manager also ends their live switch at once."},
}


@require_http_methods(["GET", "POST"])
@owner_view(perm="owner")
def managed_profiles(request):
    from django.utils import timezone

    from core import managed_profiles as MP
    from core.models import DeviceSession, ManagedProfileManager, ManagedSwitchLog
    from core.views_managed import _find
    back = "/owner/managed-profiles"
    if request.method == "POST":
        action = request.POST.get("action") or ""
        if action == "add":
            prof = _find(request.POST.get("profile_id"))
            mgr = _find(request.POST.get("manager"))
            if prof is None or mgr is None or prof.pk == mgr.pk:
                return done(back, "invalid")
            ManagedProfileManager.objects.get_or_create(
                profile=prof, manager=mgr, defaults={"added_by": request.owner})
            MP.log("add", prof, mgr, None, request)
            S.audit(request, request.owner, "managed.add",
                    "profile:%s" % prof.pk, after={"manager": mgr.pk})
            return done(back)
        if action == "remove":
            r = ManagedProfileManager.objects.filter(
                pk=to_int(request.POST.get("id"), 0)).first()
            if r is None:
                return done(back, "invalid")
            live = ManagedSwitchLog.objects.filter(
                manager=r.manager, profile=r.profile, action="switch",
                session__revoked_at__isnull=True).values_list("session_id", flat=True)
            DeviceSession.objects.filter(pk__in=list(live)).update(
                revoked_at=timezone.now(), revoke_reason="managed_removed")
            MP.log("remove", r.profile, r.manager, None, request)
            S.audit(request, request.owner, "managed.remove",
                    "profile:%s" % r.profile_id, after={"manager": r.manager_id})
            r.delete()
            return done(back)
        return done(back, "invalid")
    rows = ManagedProfileManager.objects.select_related("profile", "manager").order_by(
        "profile_id", "id")
    log = ManagedSwitchLog.objects.select_related("profile", "manager")[:50]
    lang = "en" if getattr(request, "owner_lang", "bn") == "en" else "bn"
    return page(request, "owner/managed_profiles.html", {
        "rows": rows, "log": log, "L": ML[lang]}, nav="managed")
