"""
Monetization (P3) — plan definitions + entitlement helpers.

Prices/limits from spec §17 + owner's 23-Sept plan. Credits are consumable AI
units. NOTHING is unlimited in any plan (owner decision 2026-10): every paid
plan carries a monthly credit POOL (Premium 90, Business 240 — live values in
PricingConfig), granted once per calendar month by billing.grant_monthly_pool,
and every AI action debits credits. Safety actions stay free. New users may start a 3-day Premium trial once (p2-money; live length in limits.trial_days); with plans-v2 ON it is a 7-day BUSINESS trial (plans_v2.trial_days / trial_plan), still once per account, no card, no auto-charge. Rewarded ads grant +1 credit
(daily cap). Ads only on free, non-personalized, never on sensitive screens
(enforced in the app).
"""
from datetime import timedelta
from django.utils import timezone

# Probashi has no purchasable SKU (USD billing not built) -> not listed.
PUBLIC_PROBASHI = False

# credits == AI "scans" per month for credit-limited plans
PLANS = {
    "free":     {"name_bn": "ফ্রি", "name_en": "Free", "price": 0, "cur": "BDT", "period": "mo",
                 "credits": 15, "unlimited_ai": False, "ads": True, "family": 0,
                 "desc_bn": "শুরু করার জন্য — নিরাপত্তা সবসময় ফ্রি।", "desc_en": "To get started — safety is always free.",
                 "benefits_bn": ["AI: ক্রেডিট প্যাক কিনে বা বিজ্ঞাপন দেখে", "রিমাইন্ডার, ভল্ট, হিসাব", "জরুরি SOS ও স্ক্যাম সতর্কতা (ফ্রি)"],
                 "benefits_en": ["AI with credit packs or rewarded ads", "Reminders, documents, money", "Emergency SOS & scam alerts (free)"]},
    # NOTE (Business Model Build 1): Premium absorbs the former Family plan — it
    # now carries family=5 (5-member circle + caregiver dashboard). The standalone
    # "family" plan is REMOVED and existing Family subscribers are migrated to
    # Premium by migration 0039. Live prices/credits/ads come from PricingConfig
    # (core.logic.pricing); these literals are the DEFAULT/fallback only.
    "premium":  {"name_bn": "প্রিমিয়াম", "name_en": "Premium", "price": 199, "cur": "BDT", "period": "mo",
                 "credits": 90, "unlimited_ai": False, "ads": False, "family": 5,
                 "desc_bn": "প্রতি মাসে AI ক্রেডিট, বিজ্ঞাপন নেই — পরিবারের যত্ন একসাথে।", "desc_en": "Monthly AI credits, no ads — care for your family together.",
                 "benefits_bn": ["প্রতি মাসে AI ক্রেডিট (স্ক্যান ও সহকারী)", "বিজ্ঞাপন নেই", "৫ জন পর্যন্ত কানেক্টেড সার্কেল ও কেয়ারগিভার ড্যাশবোর্ড", "স্মার্ট দৈনিক ব্রিফিং"],
                 "benefits_en": ["Monthly AI credits (scans & assistant)", "No ads", "Up to 5-member Circle & caregiver dashboard", "Smart daily briefings"]},
    "probashi": {"name_bn": "প্রবাসী", "name_en": "Probashi", "price": 4.99, "cur": "USD", "period": "mo",
                 "credits": 90, "unlimited_ai": False, "ads": False, "family": 5,
                 "desc_bn": "বিদেশ থেকে দেশের পরিবারের যত্ন।", "desc_en": "Care for your family back home, from abroad.",
                 "benefits_bn": ["প্রিমিয়ামের সব সুবিধা", "দেশের পরিবারের জন্য দূর থেকে যত্ন", "USD বিলিং"],
                 "benefits_en": ["Everything in Premium", "Remote care for family in Bangladesh", "USD billing"]},
    "business": {"name_bn": "বিজনেস", "name_en": "Business", "price": 999, "cur": "BDT", "period": "mo",
                 "credits": 240, "unlimited_ai": False, "ads": False, "family": 0,
                 "desc_bn": "ছোট ব্যবসা ও বিক্রয় দলের জন্য।", "desc_en": "For small businesses and sales teams.",
                 "benefits_bn": ["প্রতি মাসে AI ক্রেডিট", "বিজনেস মোড: ক্যাটালগ ও অর্ডার", "AI CRM (Axon Dynamics)"],
                 "benefits_en": ["Monthly AI credits", "Business mode: catalog & orders", "AI CRM (Axon Dynamics)"]},
    "annual":   {"name_bn": "বার্ষিক (প্রিমিয়াম)", "name_en": "Annual (Premium)", "price": 1199, "cur": "BDT", "period": "yr",
                 "credits": 90, "unlimited_ai": False, "ads": False, "family": 0,
                 "desc_bn": "প্রিমিয়াম — বছরে, ২ মাস সাশ্রয়।", "desc_en": "Premium — yearly, save ~2 months.",
                 "benefits_bn": ["প্রিমিয়ামের সব সুবিধা", "বছরে একবার পেমেন্ট", "প্রায় ২ মাস ফ্রি"],
                 "benefits_en": ["Everything in Premium", "Pay once a year", "About 2 months free"]},
    # pricing-40 (owner final, 27 Oct night): live price/credits come from
    # PricingConfig (shipped at price 0 = not for sale until the preset).
    "plus":     {"name_bn": "প্লাস", "name_en": "Plus", "price": 0, "cur": "BDT", "period": "mo",
                 "credits": 70, "unlimited_ai": False, "ads": False, "family": 0,
                 "desc_bn": "কম দামে স্মার্ট AI চ্যাট।", "desc_en": "Smart AI chat at a small price.",
                 "benefits_bn": ["প্রতি মাসে AI ক্রেডিট", "বিজ্ঞাপন নেই"],
                 "benefits_en": ["Monthly AI credits", "No ads"]},
    "premium_pro": {"name_bn": "প্রিমিয়াম প্রো", "name_en": "Premium Pro", "price": 0, "cur": "BDT",
                    "period": "mo", "credits": 380, "unlimited_ai": False, "ads": False, "family": 5,
                    "desc_bn": "প্রতিটি চ্যাটে সবচেয়ে শক্তিশালী AI, সাথে এজেন্ট কাজ।",
                    "desc_en": "Our strongest AI on every chat, plus agent tasks.",
                    "benefits_bn": ["প্রিমিয়ামের সব সুবিধা", "প্রতি মাসে AI ক্রেডিট"],
                    "benefits_en": ["Everything in Premium", "Monthly AI credits"]},
    "founder":  {"name_bn": "ফাউন্ডার", "name_en": "Founder", "price": 0, "cur": "BDT", "period": "life",
                 "credits": 90, "unlimited_ai": False, "ads": False, "family": 5,
                 "desc_bn": "আজীবন — শুরুর সমর্থকদের জন্য।", "desc_en": "Lifetime — for early supporters.",
                 "benefits_bn": ["আজীবন প্রিমিয়াম — প্রতি মাসে AI ক্রেডিট", "প্রিমিয়ামের সব সুবিধা"],
                 "benefits_en": ["Lifetime Premium — monthly AI credits", "Everything in Premium"]},
}



def _sync_with_pricing_defaults():
    """plans-credits (one price source): the price/credit numbers above are
    only a shape. Every number is overwritten here from the pricing engine's
    shipped DEFAULTS (core.logic.pricing — the same table Owner Admin ->
    Plans & prices edits), so a fallback can never show a second, different
    price (the old "Premium 90 vs 160 / Business 499 vs 999" conflict).
    annual / founder / probashi are Premium-equivalent -> Premium's pool."""
    try:
        from .logic import pricing
        d = pricing.DEFAULTS()
    except Exception:  # noqa: BLE001 - import-time safety
        return
    rows = d.get("plans") or {}
    for pid, row in rows.items():
        # a plan shipped NOT for sale (price 0: Plus / Premium Pro until the
        # owner's preset) is never shown, so its shape numbers stay
        if pid in PLANS and (pid == "free" or row.get("price", 0) > 0):
            PLANS[pid]["price"] = row.get("price", PLANS[pid]["price"])
            PLANS[pid]["credits"] = row.get("credits", PLANS[pid]["credits"])
    prem = rows.get("premium") or {}
    for pid in ("annual", "founder", "probashi"):
        if pid in PLANS and "credits" in prem:
            PLANS[pid]["credits"] = prem["credits"]
    if "probashi_price_usd" in d:
        PLANS["probashi"]["price"] = d["probashi_price_usd"]


_sync_with_pricing_defaults()

# DEFAULTS only — live values come from PricingConfig (admin-editable in
# /admin/pricing): limits.trial_days / limits.trial_credits and
# ad_rewards.rewarded_daily_cap. Read them via the helpers below.
TRIAL_DAYS = 7
REWARDED_DAILY_CAP = 5


def _cfg():
    try:
        from . import billing
        return billing.cfg()
    except Exception:
        return None


def _v2(user):
    """plans-v2: is the new plan matrix ON for this account?"""
    if user is None:
        return False
    try:
        from . import entitlements_service as ES
        return ES.on(user)
    except Exception:
        return False


def trial_days(user=None):
    """Trial length. plans-v2 ON (for `user`): the Business trial length
    (plans_v2.trial_days, default 7); otherwise the old Premium trial
    (limits.trial_days, default 3) — unchanged."""
    c = _cfg()
    if c and _v2(user):
        return int(c["plans_v2"]["trial_days"])
    return int(c["limits"]["trial_days"]) if c else TRIAL_DAYS


def trial_plan(user=None):
    """What a running trial grants: "business" under plans-v2 (configurable),
    else the old Premium trial."""
    c = _cfg()
    if c and _v2(user):
        return c["plans_v2"]["trial_plan"]
    return "premium"


def trial_credits():
    c = _cfg()
    if c:
        return int(c["limits"]["trial_credits"])
    from .logic import pricing
    return int(pricing.DEFAULT_TRIAL_CREDITS)


def rewarded_daily_cap():
    c = _cfg()
    return int(c["ad_rewards"]["rewarded_daily_cap"]) if c else REWARDED_DAILY_CAP


def trial_active(user):
    return bool(user.trial_until and user.trial_until > timezone.now())


def lifetime_founder(user):
    """The legacy LIFETIME founder (plan "founder"): is_founder with no
    Founding Member grant date. A Founding Member (f1-founders, founder_since
    set) is entitled through plan/plan_until like any Premium user — the
    badge stays, the free Premium ends at founder_until."""
    return bool(user.is_founder and not getattr(user, "founder_since", None))


def founding_member(user):
    """Badge payload for /me: {"active", "lifetime", "since", "premium_until"}."""
    if not user.is_founder:
        # p5-growth: an automatic numbered Founding seat shows the same badge
        # (no free Premium attached — its perk was one-time credits).
        try:
            from .models import FoundingSeat
            seat = FoundingSeat.objects.filter(user_id=user.pk).first()
        except Exception:
            seat = None
        if seat is not None:
            return {"active": True, "lifetime": False,
                    "since": seat.granted_at.isoformat(), "premium_until": None,
                    "seat": seat.number}
        return {"active": False, "lifetime": False, "since": None, "premium_until": None}
    since = getattr(user, "founder_since", None)
    until = getattr(user, "founder_until", None)
    return {"active": True, "lifetime": since is None,
            "since": since.isoformat() if since else None,
            "premium_until": until.isoformat() if until else None}


TEST_PLAN_CHOICES = ("premium", "business")


def test_plan(user):
    """staging: the allow-listed TEST entitlement (settings
    ASSISTO_TEST_PLAN_USERS="<user id>:<plan>,..."), or "" when this account
    has none. Lets the owner test paid plans in the "Assisto Test" app, where
    purchases are disabled. NEVER a purchase: nothing is charged or recorded
    as paid, and it ends the moment the id leaves the list."""
    uid = getattr(user, "pk", None)
    if not uid:
        return ""
    try:
        from django.conf import settings
        raw = str(getattr(settings, "ASSISTO_TEST_PLAN_USERS", "") or "")
    except Exception:
        return ""
    for part in raw.replace(" ", "").split(","):
        sid, _, plan = part.partition(":")
        if sid.isdigit() and int(sid) == uid and plan in TEST_PLAN_CHOICES:
            return plan
    return ""


def plan_active(user):
    if lifetime_founder(user):
        return True
    if test_plan(user):
        return True
    return bool(user.plan_until and user.plan_until > timezone.now())


def effective_plan(user, member_premium=None):
    """What the user is actually entitled to right now. `member_premium`
    (bool) = the probashi family-seat answer when the caller already knows it
    (a bulk scan); None = look it up."""
    if lifetime_founder(user):
        return "founder"
    tp = test_plan(user)
    if tp:
        return tp
    if plan_active(user):
        # Family was folded into Premium (Build 1); any stray "family" row still
        # on a user maps to premium so their 5-member circle keeps working.
        if user.plan == "family":
            return "premium"
        if user.plan in PLANS:
            return user.plan
    # probashi-plan: a live family seat (payer's Probashi plan) = Premium
    if member_premium is not None:
        if member_premium:
            return "premium"
    else:
        try:
            from . import probashi_plan as PB
            if PB.member_premium(user):
                return "premium"
        except Exception:
            pass
    if trial_active(user):
        return "premium"          # full trial
    return "free"


def _config_plan(pid):
    """The PricingConfig view of a plan (price/credits/ads/family), or
    None if config isn't applicable (founder/annual/probashi stay literal). The
    server is authoritative: edits in /admin/pricing show here with no app change."""
    try:
        from . import billing
        return billing.cfg()["plans"].get(pid)
    except Exception:
        return None


def _benefits(pid, lang, spec):
    """Config-derived benefit lines for free/premium/business (numbers come
    from the live PricingConfig); founder / annual = Premium's lines (the
    Premium pool, plansprep: never a typed "90"); literal lines otherwise."""
    try:
        from .logic import pricing
        c = _cfg()
        if c is not None and pid in c["plans"]:
            return pricing.plan_benefits(pid, lang, c)
        if c is not None and pid in ("founder", "annual"):
            head = spec["benefits_" + lang][:1]
            return head + pricing.plan_benefits("premium", lang, c)
    except Exception:
        pass
    return spec["benefits_" + lang]


def entitlements(user, lang="bn"):
    from .i18n import pick
    try:
        from . import billing
        billing.ensure_monthly_pool(user)   # paid plans: this month's 90/240
    except Exception:
        pass
    p = effective_plan(user)
    spec = PLANS[p]
    # Prices/credits/ads/family come from PricingConfig when the plan is config-
    # backed (free/premium/business); founder/annual/probashi keep the literal.
    cp = _config_plan(p)
    ads = (cp["ads"] if cp else spec["ads"])
    max_family = cp["family"] if cp else spec["family"]
    # famcare (owner 28 Oct): safety is never paywalled — every plan keeps at
    # least 5 family members (SOS + family alerts are free on every plan).
    from .famcare import SAFETY_FAMILY_FREE
    max_family = max(SAFETY_FAMILY_FREE, int(max_family or 0))
    name = pick(lang, spec["name_bn"], spec["name_en"])
    if (trial_active(user) and not plan_active(user) and not lifetime_founder(user)
            and _v2(user)):
        # plans-v2: a free account on the trial sees WHICH plan it is trying
        tp = PLANS.get(trial_plan(user)) or spec
        name = pick(lang, tp["name_bn"], tp["name_en"])
    return {
        "plan": p,
        "name": name,
        "name_bn": spec["name_bn"],
        "desc": pick(lang, spec["desc_bn"], spec["desc_en"]),
        "benefits": _benefits(p, lang, spec),
        "unlimited_ai": False,        # nothing is unlimited (owner decision)
        "ads": ads and not trial_active(user),
        "max_family": max_family,
        "family_safety_free": True,   # famcare: 5 members + SOS + alerts, any plan
        "credits": user.ai_credits,
        "trial_active": trial_active(user),
        "trial_until": user.trial_until.isoformat() if user.trial_until else None,
        # p2-money: the "Start free trial" button (once per user)
        "trial_available": trial_available(user),
        "trial_days": trial_days(user),
        # plans-v2: what the trial grants (Business while the flag is ON) and
        # the Business-feature tier (founder = Business, trial = trial plan)
        "trial_plan": trial_plan(user),
        "plans_v2": _v2(user),
        "tier": _tier(user),
        "plan_until": user.plan_until.isoformat() if user.plan_until else None,
        # staging: an allow-listed TEST plan (not paid) — "" for everyone else
        "test_plan": test_plan(user),
    }


def _tier(user):
    try:
        from . import entitlements_service as ES
        return ES.tier(user)
    except Exception:
        return "free"


def plans_public(lang="bn"):
    """All purchasable plans, localised, for the paywall/Plans screen.

    Build 1: Free/Premium/Business (+ derived Annual) come from PricingConfig via
    the pure pricing.plan_public() — so the owner's /admin/pricing edits show in
    the app with NO app change. Family is removed from the catalog. probashi is
    appended from the literal; founder stays hidden."""
    from .i18n import pick
    from .logic import pricing
    from . import billing
    try:
        from .payments import catalog as _cat
        cfg = _cat.current_cfg()
    except Exception:  # noqa: BLE001
        cfg = billing.cfg()
    out = pricing.plan_public(lang, cfg)
    # pricing-40: a NEW plan (Plus, Premium Pro) is listed only once one of
    # its Play products is verified ACTIVE and it is for sale — never a plan
    # the user cannot buy.
    try:
        from .payments import catalog
        # speedproof: ONE config for every sku (each bare call re-read the
        # pricing row + normalized it: GET plans 1.6 s / 30 SQL in CI)
        sold = {s.rsplit("_", 1)[0] for s in catalog.all_skus(cfg)
                if catalog.price(s, "play", cfg) or catalog.price(s, "gateway", cfg)}
    except Exception:  # noqa: BLE001
        sold = set()
    out = [r for r in out if r.get("id") not in pricing.NEW_PLAN_ORDER or r.get("id") in sold]
    # owner 26 Oct: never sell what is not built. Probashi (USD billing) has
    # no purchasable SKU yet, so it is NOT listed until it does.
    s = PLANS.get("probashi") if PUBLIC_PROBASHI else None
    if s:
        c = _cfg()
        out.append({
            "id": "probashi", "name": pick(lang, s["name_bn"], s["name_en"]),
            "price": c["probashi_price_usd"] if c else s["price"], "cur": s["cur"], "period": s["period"],
            "desc": pick(lang, s["desc_bn"], s["desc_en"]),
            "benefits": s["benefits_" + lang], "unlimited_ai": False,
            "ads": s["ads"], "family": s["family"],
            # plansprep: the family's shared pool (never Premium's number)
            "credits": (c["probashi_plan"]["pool_credits"] if c else s["credits"]),
        })
    return out


def mark_your_price(user, rows):
    """pricing-40: for the plan the user is subscribed to right now, add
    your_price / your_currency / your_period = the price of their LAST paid
    order of that subscription (Google's real charge — a legacy-cohort price
    stays theirs after a base-plan price change). Other rows unchanged."""
    from .models import PaidOrder
    from .payments import play
    skus = play.active_sub_skus(user)
    if not skus:
        return rows
    out = []
    for r in rows:
        if not isinstance(r, dict):
            out.append(r)
            continue
        pid = "premium" if r.get("id") == "annual" else r.get("id")
        period = "yearly" if r.get("period") == "yr" else "monthly"
        sku = "%s_%s" % (pid, period)
        if sku in skus:
            o = (PaidOrder.objects.filter(user=user, sku=sku, kind="sub", status="paid")
                 .order_by("-purchased_at").first())
            if o is not None and o.price:
                r = dict(r, your_price=float(o.price), your_currency=o.currency,
                         current=True)
        out.append(r)
    return out


def trial_on_signup():
    c = _cfg()
    try:
        return bool(c["limits"].get("trial_on_signup", False)) if c else False
    except Exception:
        return False


def trial_available(user):
    """p2-money: may this user START the Premium trial now? Once per user
    (trial_until is set forever after — an expired trial is a used trial),
    Free users only, no card needed."""
    if user is None or getattr(user, "trial_until", None):
        return False
    if user.is_founder or plan_active(user):
        return False
    try:
        from . import trial_guard  # buyinside: once per shop too
        if trial_guard.shop_claimed("trial", user):
            return False
    except Exception:
        pass
    return trial_days(user) > 0


def start_trial_button(user, device_id=""):
    """POST /plans/trial/start -> (ok, reason). Server-enforced ONCE PER
    PERSON (owner 27 Oct): not again on the same account, the same device
    (hashed install / device id), the same phone number or the same email —
    even after deleting the account and signing up again (hashed
    FreeGrantClaim tombstones). Under the user row lock."""
    from django.db import transaction
    from .models import User
    from . import antifarm
    with transaction.atomic():
        u = User.objects.select_for_update().get(pk=user.pk)
        if u.trial_until:
            return False, "trial_used"
        # buyinside: once per person AND once per shop (trial_guard)
        from . import trial_guard
        if trial_guard.shop_claimed("trial", u):
            return False, "trial_used_shop"
        if not trial_available(u):
            return False, "not_eligible"
        keys = trial_guard.keys_for(u, device_id)
        if antifarm.claimed("trial", keys):
            return False, "trial_used_person"
        start_trial(u, device_id=device_id)
    user.refresh_from_db()
    return True, "ok"


def start_trial(user, device_id=""):
    """Start the ONE free trial (row-locked caller). No card, nothing to cancel:
    when trial_until passes the account simply returns to Free — the server
    never charges anyone at the end of a trial. Its credits are PLAN allowance
    with source=trial and expire when the trial ends (ledger expire row).
    plans-v2: length and plan follow trial_days(user) / trial_plan(user)."""
    if not user.trial_until:
        from . import antifarm, credits as CR
        days = trial_days(user)
        now = timezone.now()
        user.trial_until = now + timedelta(days=days)
        user.save(update_fields=["trial_until"])
        from . import trial_guard
        keys = trial_guard.keys_for(user, device_id)
        fresh = antifarm.claim("trial", keys)
        n = trial_credits()
        if n > 0 and fresh:
            CR.grant(user, CR.PLAN, n, reason="trial",
                     note=f"{days}-day {trial_plan(user)} trial start",
                     source_type="trial", source_id="trial:%d" % user.pk,
                     key="trial:%d" % user.pk, expires_at=user.trial_until, now=now)


def _grant(user, n, reason, note=""):
    """billing-v2: free credits through the bucketed engine (row lock, one
    ledger row)."""
    from . import credits as CR
    if n <= 0:
        return
    CR.grant(user, CR.REWARDED if reason == "rewarded" else CR.FREE, n, reason=reason,
             note=note, source_type=reason, source_id="%s:%d" % (reason, user.pk))


def grant_monthly_if_due(user):
    """Grant this month's free-plan credits once per calendar month."""
    from .models import CreditLedger
    if effective_plan(user) != "free":
        return
    now = timezone.now()
    last = (CreditLedger.objects.filter(user=user, reason="grant")
            .order_by("-created_at").first())
    if last and last.created_at.year == now.year and last.created_at.month == now.month:
        return
    cp = _config_plan("free")
    free_credits = cp["credits"] if cp else PLANS["free"]["credits"]
    _grant(user, free_credits, "grant", f"{now:%Y-%m} monthly")


def has_ai_quota(user):
    """True if the user may run an AI call now (has credits — no plan is
    unlimited)."""
    if user is None:
        return True
    grant_monthly_if_due(user)
    return (user.ai_credits or 0) > 0


def consume_credit(user, note="ai"):
    """Consume one credit (every plan is credit-limited)."""
    if user is None:
        return
    from . import credits as CR
    CR.spend(user, 1, note=note)


def reward_ad(user):
    """Grant +1 credit for watching a rewarded ad, up to a daily cap."""
    from .models import CreditLedger
    # Count against the LOCAL day. `created_at__date` is evaluated in the active
    # timezone (Asia/Dhaka), so the comparison date must also be the local date —
    # timezone.now().date() returns the UTC date and, after ~18:00 UTC (past
    # Dhaka midnight), would mismatch and silently reset the cap. Use localdate().
    today = timezone.localdate()
    today_rewards = CreditLedger.objects.filter(
        user=user, reason="rewarded", created_at__date=today).count()
    cap = rewarded_daily_cap()
    if today_rewards >= cap:
        return (False, max(0, cap - today_rewards))
    _grant(user, 1, "rewarded", "watched a rewarded ad")
    return (True, cap - today_rewards - 1)
