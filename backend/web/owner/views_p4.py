"""p4-world: Owner Admin → Unseen World. Data-source status (last refresh,
errors, calls + cost today, on/off), key readiness, web-answer cost, and the
owner-entered gold/fuel prices (every edit audited)."""
from datetime import date

from django.http import Http404
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from . import security as S
from .base import done, owner_view, page, to_num


def _T(request):
    from .i18n import strings
    return strings(getattr(request, "owner_lang", "bn"))


@require_http_methods(["GET", "POST"])
@owner_view()
def world(request):
    from core import world_service as W
    from core.logic import world_feeds as WF
    T = _T(request)
    ctx, status = {}, 200
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "feed":
            slug = request.POST.get("slug", "")
            on = request.POST.get("on") == "1"
            try:
                before, after = W.set_feed_enabled(slug, on)
            except ValueError:
                raise Http404
            S.audit(request, request.owner, "world.feed", "world:feed:%s" % slug,
                    before={"enabled": before}, after={"enabled": after})
            return done("/owner/world")
        if action == "value":
            key = request.POST.get("key", "")
            if key not in WF.ADMIN_VALUES:
                raise Http404
            raw = request.POST.get("value", "").strip()
            val = None
            if raw:
                n = to_num(raw)
                if n is None or n <= 0 or n > 10_000_000:
                    ctx["problems"] = [T["p_invalid_number"]]
                    status = 400
                else:
                    val = n
            eff = None
            d = request.POST.get("effective_date", "").strip()
            # e2e-51-38: "today" is Bangladesh's today (the server clock is
            # UTC: a price typed at 01:00 Dhaka was dated YESTERDAY), and a
            # price can't take effect in the future (a typo would show a
            # future date on every phone and never turn "may have changed")
            today = timezone.localdate()
            if d and status == 200:
                try:
                    eff = date.fromisoformat(d)
                except ValueError:
                    ctx["problems"] = [T["p_invalid_number"]]
                    status = 400
                else:
                    if eff > today:
                        ctx["problems"] = [T["p_future_date"]]
                        status = 400
            if status == 200:
                before, after = W.set_admin_value(request.owner, key, val, eff or (today if val else None))
                S.audit(request, request.owner, "world.value", "world:value:%s" % key,
                        before=before, after=after)
                return done("/owner/world")
        else:
            raise Http404
    st = W.status_rows()
    lang = getattr(request, "owner_lang", "bn")
    values = []
    for r in W.admin_rows():
        meta = WF.ADMIN_VALUES[r["key"]]
        src = WF.ADMIN_SOURCES[meta[2]]
        values.append(dict(r, label=meta[0] if lang == "bn" else meta[1], url=src[2]))
    ctx.update({"feeds": st["feeds"], "keys": sorted(st["keys"].items()), "web": st["web"],
                "values": values})
    return page(request, "owner/world.html", ctx, status=status, nav="world")


# ---- p2plan ---- Owner Admin → estimator rates (owner-curated, with source +
# date; never invented "market prices"). Linked from the world page.
@require_http_methods(["GET", "POST"])
@owner_view()
def estimate_rates(request):
    from core import views_p2plan as V
    from core.logic import estimate_templates as ET
    T = _T(request)
    ctx, status = {}, 200
    if request.method == "POST":
        key = request.POST.get("key", "")
        if key not in {k[0] for k in ET.rate_keys()}:
            raise Http404
        raw = request.POST.get("value", "").strip()
        src = request.POST.get("source", "").strip()
        val, eff = None, None
        if raw:
            n = to_num(raw)
            if n is None or n <= 0 or n > 100_000_000:
                ctx["problems"] = [T["p_invalid_number"]]
                status = 400
            else:
                val = n
        d = request.POST.get("effective_date", "").strip()
        if d and status == 200:
            try:
                eff = date.fromisoformat(d)
            except ValueError:
                ctx["problems"] = [T["p_invalid_number"]]
                status = 400
        if status == 200 and val is not None and (not src or eff is None):
            ctx["problems"] = [T["er_need_source"]]
            status = 400
        if status == 200:
            before, after = V.set_estimate_rate(request.owner, key, val, src, eff)
            S.audit(request, request.owner, "estimate.rate", "estimate:rate:%s" % key,
                    before=before, after=after)
            return done("/owner/estimate-rates")
    lang = getattr(request, "owner_lang", "bn")
    rates = V.estimate_rates()
    rows = []
    for key, tid, lid, kind, lbn, len_, _ub, _ue in ET.rate_keys():
        r = rates.get(key) or {}
        rows.append({"key": key, "label": lbn if lang == "bn" else len_,
                     "value": r.get("value"), "source": r.get("source", ""),
                     "date": r.get("date", "")})
    ctx["rows"] = rows
    return page(request, "owner/estimate_rates.html", ctx, status=status, nav="world")
