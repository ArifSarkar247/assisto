"""aifinal (owner AI order 3 Nov 23:15, PART 3): Owner Admin -> AI answer
levels. Normal / Better / Best: provider, model, hard input/output caps, max
message length, credits (never below the computed 40 % worst-case minimum),
the on/off switch and which levels free + ad credits pay for. Per-provider
daily budget caps live on Owner Admin -> AI (shown here, linked). Every save
goes through pricing_apply (PricingConfig audit) AND OwnerAudit."""
from django.views.decorators.http import require_http_methods

from . import security as S
from .base import done, owner_view, page, to_float

INT_KEYS = ("in_cap", "out_cap", "max_chars", "history_turns", "credits", "per_day")
TOP_INT = ("welcome_credits", "ad_answers_per_ad")   # PART 4
L = {
    "bn": {"title": "AI উত্তরের লেভেল", "intro": "ব্যবহারকারী নিজে বেছে নেন: সাধারণ / ভালো / সেরা। কখনো নিজে থেকে দামি মডেলে যায় না; ব্যাকআপ শুধু একই বা সস্তা মডেলে। ক্রেডিট = সবচেয়ে খারাপ অবস্থার খরচ থেকে হিসাব (৪০% লাভ, VAT ১৫%, Play ফি ১৫%) — এর কমে রাখা যায় না।",
           "on": "লেভেল চালু (অ্যাপে পিকার দেখাবে)", "default": "ডিফল্ট লেভেল", "free": "ফ্রি ও বিজ্ঞাপনের ক্রেডিট যে লেভেলে চলে",
           "level": "লেভেল", "provider": "প্রোভাইডার", "model": "মডেল", "worst": "সবচেয়ে খারাপ খরচ", "min": "সর্বনিম্ন ক্রেডিট",
           "charged": "নেওয়া হয়", "profit": "লাভ % (খারাপ অবস্থা)", "caps": "প্রোভাইডারের দৈনিক খরচের সীমা (AI পাতায় বদলান)",
           "save": "সংরক্ষণ", "reason": "কারণ", "welcome": "নতুন ইউজারকে একবার ফ্রি ক্রেডিট (যাচাই করা ফোন + ডিভাইস প্রতি একবার)", "welcome_n": "কত ক্রেডিট", "ad_n": "একটি বিজ্ঞাপনে কয়টি সাধারণ উত্তর (শুধু প্রাপ্তবয়স্ক)", "ad_profit": "বিজ্ঞাপনের লাভ % (খারাপ অবস্থা, ন্যূনতম eCPM)", "exam": "রাতের AI পরীক্ষা (রাত ২টা–৫টা, খরচের সীমাসহ) — পাস ও জয়ের হার; কম হলে রিলিজ আটকায়", "exam_on": "পরীক্ষা চালু", "actions": "AI উত্তরের নিচে কাজের বোতাম (নির্দিষ্ট তালিকা থেকে, চাপ + নিশ্চিত করার পরেই চলে)", "per_day": "per_day = একজন ইউজার দিনে কয়টি উত্তর (০ = সীমা নেই)", "bad": "ভুল সংখ্যা", "rate": "USD→৳", "safe": "এক ক্রেডিটে সর্বোচ্চ AI খরচ ৳", "gemini": "Gemini মডেল (এক জায়গায়): লেখা = রাউটার + বাতিল মডেলের বদলে, ছবি, ভয়েস"},
    "en": {"title": "AI answer levels", "intro": "The user picks: Normal / Better / Best. Never auto-upgrades to a dearer model; fallback only to the same or a cheaper one. Credits come from the worst-case cost (40 % profit, VAT 15 %, Play fee 15 %) — they cannot be set lower.",
           "on": "Levels on (the app shows the picker)", "default": "Default level", "free": "Levels free + ad credits pay for",
           "level": "Level", "provider": "Provider", "model": "Model", "worst": "Worst-case cost", "min": "Minimum credits",
           "charged": "Charged", "profit": "Profit % (worst case)", "caps": "Provider daily spend caps (edit on the AI page)",
           "save": "Save", "reason": "Reason", "welcome": "Free credits once for a new user (once per verified phone + device)", "welcome_n": "Credits", "ad_n": "Normal answers per rewarded ad (adults only)", "ad_profit": "Ad profit % (worst case, floor eCPM)", "exam": "Nightly AI exam (02:00-05:00, cost-capped) — pass and win rate; below the minimum blocks a release", "exam_on": "Exam on", "actions": "Action buttons under AI answers (fixed list; run only after tap + confirm)", "per_day": "per_day = answers per user per day (0 = no limit)", "bad": "Invalid number", "rate": "USD→৳", "safe": "Max AI cost per credit ৳", "gemini": "Gemini models (one place): text = router + replaces a retired model, vision, voice"},
}


GEMINI_KINDS = ("text", "vision", "voice")


def _alerts():
    """geminifix: the last REAL provider error (402 billing / 404 retired
    model / 403) as a red Bangla + English line."""
    try:
        from core import ai_health as AH
        return AH.alerts()
    except Exception:  # noqa: BLE001
        return []


def _exam():
    from core import ai_exam as AE
    try:
        ok, why = AE.gate()
        return {"last": AE.last(), "gate_ok": ok, "gate_why": why, "cases": len(AE.load_cases())}
    except Exception:  # noqa: BLE001
        return {"last": {}, "gate_ok": False, "gate_why": "error", "cases": 0}


@require_http_methods(["GET", "POST"])
@owner_view(perm="payments", write_perm="owner")
def ai_levels(request):
    from core import ai_levels_service as ALS
    from core import ai_router as R
    from core.logic import ai_levels as AL
    from core.views_build61 import pricing_apply
    lang = getattr(request, "owner_lang", "bn")
    lab = L.get(lang, L["bn"])
    cur, _c = ALS.cfg(raw=True)   # geminioff: saved rows, never the Claude twins
    ctx, status = {}, 200
    if request.method == "POST":
        reason = request.POST.get("reason", "").strip()[:200] or "ai_levels"
        bad = []
        new = {"enabled": request.POST.get("enabled") == "on",
               "default": request.POST.get("default", cur["default"]),
               "free_credit_levels": [x for x in AL.LEVEL_IDS
                                      if request.POST.get("free_" + x) == "on"] or ["normal"],
               "levels": {}, "welcome_on": request.POST.get("welcome_on") == "on",
               "actions_on": request.POST.get("actions_on") == "on",
               "exam_on": request.POST.get("exam_on") == "on"}
        for k in ("exam_budget_usd", "exam_min_pass", "exam_min_win"):
            raw = request.POST.get(k, "").strip()
            v = to_float(raw) if raw else cur[k]
            if v is None:
                bad.append(k)
            else:
                new[k] = v
        for k in TOP_INT:
            raw = request.POST.get(k, "").strip()
            try:
                new[k] = int(raw) if raw else cur[k]
            except ValueError:
                bad.append(k)
        for lid in AL.LEVEL_IDS:
            row = dict(cur["levels"][lid])
            for k in INT_KEYS:
                raw = request.POST.get("%s_%s" % (lid, k), "").strip()
                if raw == "":
                    continue
                try:
                    row[k] = int(raw)
                except ValueError:
                    bad.append("%s_%s" % (lid, k))
            for k in ("provider", "model"):
                raw = request.POST.get("%s_%s" % (lid, k), "").strip()
                if raw:
                    row[k] = raw
            new["levels"][lid] = row
        gm = dict(cur.get("gemini_models") or {})
        for k in GEMINI_KINDS:
            raw = request.POST.get("gemini_" + k, "").strip().lower()
            if not raw:
                continue
            if AL._model_ok(raw) and raw.startswith("gemini"):
                gm[k] = raw
            else:
                bad.append("gemini_" + k)
        new["gemini_models"] = gm
        if bad:
            ctx["error"] = lab["bad"] + ": " + ", ".join(bad)
            status = 400
        else:
            ok, payload = pricing_apply(request.owner.id, {"config": {"ai_levels": new},
                                                           "reason": reason})
            if ok:
                S.audit(request, request.owner, "ai_levels.update", "ai_levels",
                        after={"enabled": new["enabled"], "_reason": reason})
                return done("/owner/ai-levels")
            ctx["error"] = ", ".join(payload.get("problems") or ["error"])
            status = 400
    cur, _c = ALS.cfg(raw=True)   # geminioff: saved rows, never the Claude twins
    ctx.update({"L": lab, "c": cur, "t": ALS.table(), "ids": AL.LEVEL_IDS,
                "providers": AL.PROVIDERS, "caps": R.cfg()["caps_usd"], "int_keys": INT_KEYS,
                "ad": ALS.ad_table(), "exam": _exam(), "ai_alerts": _alerts(),
                "gemini_kinds": [(k, cur["gemini_models"][k]) for k in GEMINI_KINDS]})
    return page(request, "owner/ai_levels.html", ctx, status=status, nav="ai_levels")
