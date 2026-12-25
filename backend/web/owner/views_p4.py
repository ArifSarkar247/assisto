"""p4-world: Owner Admin → Unseen World. Data-source status (last refresh,
errors, calls + cost today, on/off), key readiness, web-answer cost, the
owner-entered gold/fuel prices, and (vision-5/8) the official Ramadan dates and
the official TCB/DAM market prices (CSV paste) — every edit audited."""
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
        elif action == "ramadan":
            # vision-5: the committee's official Ramadan start (+ Eid)
            from core import ramadan_official as RO
            start = eid = None
            bad = False
            for name in ("start", "eid"):
                raw = request.POST.get(name, "").strip()
                if raw:
                    try:
                        d = date.fromisoformat(raw)
                    except ValueError:
                        bad = True
                        continue
                    if name == "start":
                        start = d
                    else:
                        eid = d
            probs = ["ramadan_bad_date"] if bad else RO.validate(start, eid)
            if probs:
                ctx["problems"] = [T[k] for k in probs]
                status = 400
            else:
                before, after = RO.save(request.owner, start, eid,
                                        request.POST.get("note", ""))
                S.audit(request, request.owner, "ramadan.official", "world:ramadan",
                        before=before, after=after)
                return done("/owner/world")
        elif action == "ramadan_table":
            # new-5 (Ramadan 2027): the official IFB 64-district timetable,
            # pasted (never scraped) with its source + publication date
            from core import ramadan_table as RT
            pub = None
            raw = request.POST.get("published", "").strip()
            if raw:
                try:
                    pub = date.fromisoformat(raw)
                except ValueError:
                    pub = None
            source = request.POST.get("source", "")
            probs = [(0, k) for k in RT.validate_meta(source, pub)]
            rows, ignored = [], 0
            if not probs:
                rows, probs, ignored = RT.parse(request.POST.get("table", ""), ref=pub)
                if not rows and not probs:
                    probs = [(0, "rt_empty")]
            if rows:
                before, after = RT.add_rows(request.owner, rows, source, pub)
                S.audit(request, request.owner, "ramadan.table", "world:ramadan_table",
                        before=before, after=dict(after, added=len(rows)))
            if probs:
                msgs = []
                for n, k in probs[:30]:
                    msgs.append(((T["op_line"] % n) + " " if n else "") + T[k])
                ctx.update(problems=msgs, rt_saved=len(rows), rt_ignored=ignored,
                           rt_text=request.POST.get("table", ""),
                           rt_source=source, rt_published=raw)
                status = 400
            else:
                return done("/owner/world#ramadan")
        elif action == "ramadan_table_on":
            from core import ramadan_table as RT
            on = request.POST.get("on") == "1"
            probs, before, after = RT.set_on(request.owner, on)
            if probs:
                ctx["problems"] = [T[k] for k in probs]
                status = 400
            else:
                S.audit(request, request.owner, "ramadan.table.on" if on else "ramadan.table.off",
                        "world:ramadan_table", before=before, after=after)
                return done("/owner/world#ramadan")
        elif action == "ramadan_table_clear":
            from core import ramadan_table as RT
            if request.POST.get("confirm") != "1":
                ctx["problems"] = [T["m_confirm_needed"]]
                status = 400
            else:
                before, after = RT.clear(request.owner)
                S.audit(request, request.owner, "ramadan.table.clear", "world:ramadan_table",
                        before=before, after=after)
                return done("/owner/world#ramadan")
        elif action == "prices":
            # vision-8: official prices (TCB / DAM) pasted as CSV — never scraped
            from core import official_prices as OP
            rows, probs = OP.parse_csv(request.POST.get("csv", ""))
            if not rows and not probs:
                probs = [(0, "op_empty")]
            if rows:
                res = OP.save_rows(request.owner, rows)
                S.audit(request, request.owner, "prices.official", "world:prices",
                        before={}, after=dict(res, rows=[
                            {"source": r["source"], "item": r["item"], "unit": r["unit"],
                             "min": str(r["min"]), "max": str(r["max"]),
                             "as_of": r["as_of"].isoformat()} for r in rows[:50]]))
            if probs:
                msgs = []
                for n, k in probs[:20]:
                    key = k if k.startswith("op_") else "op_" + k
                    msgs.append(((T["op_line"] % n) + " " if n else "") + T[key])
                ctx["problems"] = msgs
                ctx["csv"] = request.POST.get("csv", "")
                ctx["op_saved"] = len(rows)
                status = 400
            else:
                return done("/owner/world")
        elif action == "price_del":
            from core import official_prices as OP
            try:
                pk = int(request.POST.get("id", ""))
            except ValueError:
                raise Http404
            before = OP.delete_row(pk)
            if before is None:
                raise Http404
            S.audit(request, request.owner, "prices.official.delete", "world:prices:%d" % pk,
                    before=before, after={})
            return done("/owner/world")
        else:
            raise Http404
    from core import official_prices as OP
    from core import ramadan_official as RO
    rs = RO.stored()
    ctx.update({"ramadan": {"start": rs["start"].isoformat() if rs["start"] else "",
                            "eid": rs["eid"].isoformat() if rs["eid"] else "",
                            "note": rs["note"], "info": RO.info()},
                "rt": _rt_ctx(),
                "prices": OP.owner_rows()})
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


def _rt_ctx():
    """new-5: the official sehri/iftar table's state for the Ramadan card."""
    from core import ramadan_table as RT
    sm = RT.summary()
    sm["missing_names"] = ", ".join(bn for bn, _en in sm["missing"][:64])
    sm["check"] = RT.dhaka_check()
    return sm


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
