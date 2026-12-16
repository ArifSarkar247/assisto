"""share: Owner Admin -> Assisto Share. The ON/OFF switch, the VIP price,
the decision handler (URL, auth, payload template), webhook URLs per
channel, which keys are set (yes/no only — never a value), "test received"
(shown ONCE), recent events, decisions waiting for delivery, VIP grants by
hand and the admins of the Admin group. Every change is audited."""
import json

from django.views.decorators.http import require_http_methods

from . import security as S
from .base import done, owner_view, page, to_int

BACK = "/owner/share"

L = {
    "bn": {"title": "Assisto Share", "switch": "চালু / বন্ধ", "on": "চালু", "off": "বন্ধ",
           "turn_on": "চালু করুন", "turn_off": "বন্ধ করুন",
           "off_note": "বন্ধ থাকলে webhook যাচাই, লগ ও ডুপ্লিকেট বাছাই চলে, কিন্তু গ্রুপে কিছু "
                       "পোস্ট হয় না এবং অ্যাপে VIP কেনার কার্ড লুকানো থাকে।",
           "price": "VIP দাম", "credits": "ক্রেডিট (০ = এখনো ঠিক হয়নি)", "days": "দিন",
           "save": "সেভ", "handler": "সিদ্ধান্ত পাঠানোর ঠিকানা (Assisto Share)",
           "url": "URL (https://…)", "auth": "যাচাই", "tpl": "পেলোড টেমপ্লেট (JSON; ফাঁকা = ডিফল্ট)",
           "retry": "অপেক্ষমাণ সিদ্ধান্ত এখনই পাঠান", "hooks": "Webhook ঠিকানা (প্রতি চ্যানেল)",
           "keys": "চাবি সেট আছে কি (মান কখনো দেখানো হয় না)", "yes": "হ্যাঁ", "no": "না",
           "keys_how": "চাবি বসাতে সার্ভারে চালান: bash ~/assisto/migration/set_share_keys.sh",
           "test": "টেস্ট পাওয়া গেছে", "events": "সাম্প্রতিক ইভেন্ট", "none": "এখনো কিছু নেই।",
           "pending": "পাঠানোর অপেক্ষায় থাকা সিদ্ধান্ত", "grant": "হাতে VIP দিন",
           "user": "ব্যবহারকারীর আইডি, ফোন বা ইমেইল", "give": "দিন",
           "vips": "VIP সদস্য", "admins": "Admin গ্রুপের অ্যাডমিন", "add": "যোগ করুন",
           "remove": "সরান", "groups": "গ্রুপ", "not_setup": "গ্রুপ এখনো তৈরি হয়নি — "
           "সার্ভারে manage.py share_setup চালাতে হবে।"},
    "en": {"title": "Assisto Share", "switch": "On / off", "on": "ON", "off": "OFF",
           "turn_on": "Turn on", "turn_off": "Turn off",
           "off_note": "While OFF the webhook still verifies, logs and dedupes, but nothing is "
                       "posted to the groups and the app hides the VIP buy card.",
           "price": "VIP price", "credits": "Credits (0 = not set yet)", "days": "Days",
           "save": "Save", "handler": "Decision handler (to Assisto Share)",
           "url": "URL (https://…)", "auth": "Auth", "tpl": "Payload template (JSON; empty = default)",
           "retry": "Send waiting decisions now", "hooks": "Webhook URLs (one per channel)",
           "keys": "Keys set (values are never shown)", "yes": "yes", "no": "no",
           "keys_how": "To set keys run on the server: bash ~/assisto/migration/set_share_keys.sh",
           "test": "Test received", "events": "Recent events", "none": "Nothing yet.",
           "pending": "Decisions waiting for delivery", "grant": "Give VIP by hand",
           "user": "User id, phone or e-mail", "give": "Give",
           "vips": "VIP members", "admins": "Admin group admins", "add": "Add",
           "remove": "Remove", "groups": "Groups", "not_setup": "Groups not created yet — "
           "run manage.py share_setup on the server."},
}
AUTH_MODES = ("both", "api_key", "hmac", "none")


@require_http_methods(["GET", "POST"])
@owner_view(perm="owner")
def share_admin(request):
    from django.utils import timezone

    from core import share as SH
    from core.models import (CommunityMember, ShareDecision, ShareEvent, ShareVip)
    from core.views_managed import _find
    c = SH.cfg()
    if request.method == "POST":
        a = request.POST.get("action") or ""
        if a in ("on", "off"):
            before = c.enabled
            c.enabled = a == "on"
            c.save(update_fields=["enabled", "updated_at"])
            S.audit(request, request.owner, "share.switch", "share",
                    before={"enabled": before}, after={"enabled": c.enabled})
            return done(BACK)
        if a == "price":
            p, d = to_int(request.POST.get("credits"), -1), to_int(request.POST.get("days"), 0)
            if p < 0 or p > 1000000 or d < 1 or d > 366:
                return done(BACK, "invalid")
            before = {"credits": c.vip_price_credits, "days": c.vip_days}
            c.vip_price_credits, c.vip_days = p, d
            c.save(update_fields=["vip_price_credits", "vip_days", "updated_at"])
            S.audit(request, request.owner, "share.price", "share", before=before,
                    after={"credits": p, "days": d})
            return done(BACK)
        if a == "handler":
            url = (request.POST.get("url") or "").strip()
            mode = request.POST.get("auth") or "both"
            tpl = (request.POST.get("template") or "").strip()
            if (url and not url.startswith("https://")) or len(url) > 300 \
                    or mode not in AUTH_MODES:
                return done(BACK, "invalid")
            if tpl:
                try:
                    if not isinstance(json.loads(tpl), (dict, list)):
                        return done(BACK, "invalid")
                except ValueError:
                    return done(BACK, "invalid")
            c.decision_url, c.decision_auth, c.decision_template = url, mode, tpl
            c.save(update_fields=["decision_url", "decision_auth", "decision_template",
                                  "updated_at"])
            S.audit(request, request.owner, "share.handler", "share",
                    after={"url": url, "auth": mode, "template": bool(tpl)})
            return done(BACK)
        if a == "retry":
            n = SH.retry_deliveries(force=True)
            S.audit(request, request.owner, "share.retry", "share", after={"delivered": n})
            return done(BACK)
        if a == "grant":
            u = _find(request.POST.get("user"))
            days = to_int(request.POST.get("days"), 0)
            if u is None or days < 1 or days > 3650:
                return done(BACK, "invalid")
            r = SH.grant(u, days, by=request.owner, c=c)
            S.audit(request, request.owner, "share.vip_grant", "user:%s" % u.pk,
                    after={"days": days, "expires_at": r.expires_at.isoformat()})
            return done(BACK)
        if a in ("admin_add", "admin_remove"):
            if c.admin_group is None:
                return done(BACK, "invalid")
            u = _find(request.POST.get("user"))
            if u is None:
                return done(BACK, "invalid")
            if a == "admin_add":
                SH.join_group(c.admin_group, u, role="admin")
            else:
                protected = {c.team_user_id, c.bot_user_id, request.owner.pk}
                if u.pk in protected:
                    return done(BACK, "invalid")
                SH.leave_group(c.admin_group, u.pk, keep_admins=False)
            S.audit(request, request.owner, "share." + a, "user:%s" % u.pk)
            return done(BACK)
        return done(BACK, "invalid")
    tests = list(ShareEvent.objects.filter(state="test", test_seen=False).order_by("id")[:20])
    if tests:   # shown ONCE
        ShareEvent.objects.filter(pk__in=[t.pk for t in tests]).update(test_seen=True)
    events = ShareEvent.objects.defer("image", "payload")[:40]
    pending = ShareDecision.objects.exclude(delivery="delivered").select_related(
        "card").order_by("-id")[:40]
    now = timezone.now()
    vips = ShareVip.objects.filter(expires_at__gt=now).select_related("user").order_by(
        "expires_at")[:200]
    admins = []
    if c.admin_group is not None:
        admins = CommunityMember.objects.filter(group=c.admin_group, status="active",
                                                role="admin").select_related("member")
    lang = "en" if getattr(request, "owner_lang", "bn") == "en" else "bn"
    return page(request, "owner/share.html", {
        "L": L[lang], "c": c, "tests": tests, "events": events, "pending": pending,
        "vips": vips, "admins": admins, "keys": SH.keys_state(), "auth_modes": AUTH_MODES,
        "hooks": [(ch, SH.webhook_url(ch)) for ch in SH.CHANNELS],
        "groups": [(k, g) for k, g in (("public", c.public_group), ("vip", c.vip_group),
                                         ("admin", c.admin_group)) if g is not None],
        "env_url": bool(SH.decision_url(c)) and not c.decision_url,
    }, nav="share")
