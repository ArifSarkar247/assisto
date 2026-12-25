"""
pricing.py — the PURE, deterministic engine behind Assisto's SERVER-SIDE
PRICING config (Business Model, Build 1 of N; plan at .phaseB/BUSINESS_MODEL_PLAN.md).

This is the numeric counterpart to `admin_flags.py`. admin_flags is CONTRACTUALLY
barred from pricing ("NEVER HOLDS MONEY / NEVER SERVER-SIDE PRICING"); all plan
prices, included credits, annual discount, per-action credit costs and the
margin target live HERE and are persisted in the `PricingConfig` single row.

Like admin_flags.py this module is PURE: no Django, no DB, no network, no clock,
no AI. It is the SINGLE SOURCE OF TRUTH for:

  * the shipped DEFAULTS (Premium ৳199, Business ৳999, Free ৳0; the approved
    credit-cost-per-action table; margin 0.40),
  * normalize(data) — project an arbitrary stored dict onto the known shape,
    filling defaults,
  * credit_cost(action, cfg) / credits_for(action, qty, cfg) — read the config,
  * recompute_from_provider_cost(action, cfg) — the AUTO-RE-PRICING helper:
    ceil(provider_cost * (1 + margin) / credit_bdt) credits, keeping margin,
  * plan_public(lang, cfg) — build the localized public plans list from config
    (REPLACES the hard-coded Free/Premium/Business entries in core/plans.py),
  * validate_edit(data) — margin >= 0, prices >= 0, credits >= 0.

The server is the authority; a Dart mirror (if any) is advisory for UX only.
"""
import math

from . import home_defaults as HD
from . import photo_studio as _PS
from . import chat_vision as _CV
from . import payments_cfg as _PAY   # pay1
from . import billing_cfg as _BILL   # billing-v2
from . import bizagent as _BA        # p1-bizagent: seller plans
from . import entitlements as _ENT   # plans-v2
from . import sms_margin as _SMSM   # bizauto: SMS 40 % floor
from . import probashi_plan as _PB   # probashi-plan
from .. import ai_config as _AIR      # ai-router: models, caps, prices
from . import pricing_40 as _P40      # pricing-40: chat modes (default OFF)
from . import cctv_plan as _CCTV     # cctvprice: CCTV plan (Play), cost guards
from . import legacy_price as _LGP   # legacy-price: digital legacy SMS/call guard
from . import ai_levels as _AIL     # aifinal PART 3
from . import safe_plans as _SAFE    # safeplans: Child / Safe Family / School Safe
from . import plan_book as _BOOK     # plansprep: the one source of plan numbers

# --------------------------------------------------------------- currency basis
# Prices are stored in whole TAKA (BDT), matching core/plans.py `price` (e.g. 199).
# Provider costs are stored in USD (matching core/ai.py PRICES). The auto-reprice
# helper converts USD -> credits using usd_bdt (৳/USD) and credit_bdt (৳ a single
# credit is "worth" for pricing math).

CUR = "BDT"

# One canonical credit is priced at ৳ this much for provider-cost -> credits math.
DEFAULT_CREDIT_BDT = 1.0
DEFAULT_USD_BDT = 120.0
DEFAULT_MARGIN = 0.40          # >= 0.40 required

# ---- plan definitions (localized name/desc/benefits mirror core/plans.py) ----
# Free / Premium / Business are now driven by config. probashi + founder stay in
# core/plans.py (folded per the plan note); annual discount is a % on Premium.

_PLAN_META = {
    "free": {
        "name_bn": "ফ্রি", "name_en": "Free",
        "desc_bn": "শুরু করার জন্য — নিরাপত্তা সবসময় ফ্রি।",
        "desc_en": "To get started — safety is always free.",
        "benefits_bn": ["AI: ক্রেডিট প্যাক কিনে বা বিজ্ঞাপন দেখে", "রিমাইন্ডার, ভল্ট, হিসাব",
                        "জরুরি SOS ও স্ক্যাম সতর্কতা (ফ্রি)"],
        "benefits_en": ["AI with credit packs or rewarded ads", "Reminders, documents, money",
                        "Emergency SOS & scam alerts (free)"],
    },
    "premium": {
        "name_bn": "প্রিমিয়াম", "name_en": "Premium",
        "desc_bn": "প্রতি মাসে AI ক্রেডিট, বিজ্ঞাপন নেই — পরিবারের যত্ন একসাথে।",
        "desc_en": "Monthly AI credits, no ads — care for your family together.",
        "benefits_bn": ["প্রতি মাসে AI ক্রেডিট (স্ক্যান ও সহকারী)", "বিজ্ঞাপন নেই",
                        "৫ জন পর্যন্ত কানেক্টেড সার্কেল ও কেয়ারগিভার ড্যাশবোর্ড",
                        "স্মার্ট দৈনিক ব্রিফিং"],
        "benefits_en": ["Monthly AI credits (scans & assistant)", "No ads",
                        "Up to 5-member Circle & caregiver dashboard",
                        "Smart daily briefings"],
    },
    "business": {
        "name_bn": "বিজনেস", "name_en": "Business",
        "desc_bn": "ছোট ব্যবসা ও বিক্রয় দলের জন্য।",
        "desc_en": "For small businesses and sales teams.",
        # owner 26 Oct: only what is really built is promised. "Team seats"
        # returns when Team members passes all 9 Definition-of-Done checks.
        "benefits_bn": ["প্রতি মাসে AI ক্রেডিট", "বিজনেস মোড: ক্যাটালগ ও অর্ডার",
                        "AI CRM (Axon Dynamics)"],
        "benefits_en": ["Monthly AI credits", "Business mode: catalog & orders",
                        "AI CRM (Axon Dynamics)"],
    },
}

# pricing-40 (owner final, 27 Oct night): two NEW plans. Shipped at price 0
# = not for sale and not listed; the pricing_27oct preset sets their prices.
_PLAN_META["plus"] = {
    "name_bn": "প্লাস", "name_en": "Plus",
    "desc_bn": "কম দামে স্মার্ট AI চ্যাট।",
    "desc_en": "Smart AI chat at a small price.",
    "benefits_bn": ["প্রতি মাসে AI ক্রেডিট", "দিনে ১০টি ফ্রি দ্রুত উত্তর", "বিজ্ঞাপন নেই"],
    "benefits_en": ["Monthly AI credits", "10 free quick replies a day", "No ads"],
}
_PLAN_META["premium_pro"] = {
    "name_bn": "প্রিমিয়াম প্রো", "name_en": "Premium Pro",
    "desc_bn": "প্রতিটি চ্যাটে সবচেয়ে শক্তিশালী AI, সাথে এজেন্ট কাজ।",
    "desc_en": "Our strongest AI on every chat, plus agent tasks.",
    "benefits_bn": ["প্রতি মাসে AI ক্রেডিট", "দিনে ১০টি ফ্রি দ্রুত উত্তর", "বিজ্ঞাপন নেই",
                    "প্রিমিয়ামের সব সুবিধা"],
    "benefits_en": ["Monthly AI credits", "10 free quick replies a day", "No ads",
                    "Everything in Premium"],
}

# order the public catalog is rendered in
PLAN_ORDER = ("free", "premium", "business")
# listed only while their price > 0 (pricing-40 preset)
NEW_PLAN_ORDER = ("plus", "premium_pro")

# ---------------------------------------------------------------- action table
# Approved credit-cost-per-action map. Each action: provider_cost (USD, our best
# estimate of the external spend) and credits (what the user is charged). The
# credits column is the APPROVED table from the plan; provider_cost seeds the
# auto-reprice helper. ai_msg_* mirror core/ai.py TIER_MODEL (cheap/medium/strong).
_ACTION_DEFAULTS = {
    # ai messages — cheap (haiku) vs advanced (sonnet/opus)
    "ai_msg_cheap":        {"provider_cost": 0.002, "credits": 1},
    "ai_msg_medium":       {"provider_cost": 0.015, "credits": 3},
    "ai_msg_strong":       {"provider_cost": 0.030, "credits": 6},
    # non-AI costly actions
    "scan_ocr":            {"provider_cost": 0.004, "credits": 2},
    "photo_enhance":       {"provider_cost": 0.004, "credits": 2},
    "video_min":           {"provider_cost": 0.002, "credits": 1},
    "remote_support_min":  {"provider_cost": 0.004, "credits": 2},
    "ivr_call":            {"provider_cost": 0.006, "credits": 3},
    # bizauto: 2 credits per SMS part — the 40 % rule on the cheapest credit
    # (core/logic/sms_margin; normalize() lifts it further if the owner's SMS
    # cost or credit prices ever need more, never lower).
    "sms":                 {"provider_cost": 0.002, "credits": 2},
    "voice_clone":         {"provider_cost": 0.010, "credits": 5},
    "ai_sales":            {"provider_cost": 0.006, "credits": 3},
    # Shop loss-prevention (Part 4): Business includes 4 edge cameras; each
    # extra camera (or server-mode camera) costs credits. No provider cost —
    # it is an entitlement charge, priced so the owner tunes it from /admin/pricing.
    "shop_extra_camera":   {"provider_cost": 0.0,   "credits": 20},
    # Live view (a2-cctv): P2P is FREE; only a minute relayed through our TURN
    # server (when a direct path fails) costs credits. Per started minute.
    "shop_live_relay_min": {"provider_cost": 0.002, "credits": 1},
    # Vehicle tracking (v1-vehicle): one paired GPS tracker for 30 days.
    # provider_cost = our server + bandwidth + DB share per vehicle-month
    # (~US$0.15); the SIM in the tracker is the owner's own. Admin-editable.
    "vehicle_tracking_month": {"provider_cost": 0.15, "credits": 50},
    # kidswatch (owner idea 2): one kids GPS watch in FULL mode for 30 days
    # (live map, 30-day history, voice messages at 0 credits each). Our cost:
    # server + bandwidth + DB + encrypted voice storage share, ~US$0.12 per
    # watch-month (owner_actions/KIDS_WATCH_BN.md). NET floor =
    # ceil(0.12*120/0.60) = 24; 30 keeps >= 40%. SOS + school-mode alerts are
    # SAFETY and never charged (safety-only mode when unpaid).
    "kids_watch_month":    {"provider_cost": 0.12, "credits": 30},
    # one optional Bangla transcript of a <= 15 s watch voice note (speech API
    # ~US$0.006/min -> 0.0015; booked at 0.003). Paid plans only, 20 a day.
    "kids_voice_transcript": {"provider_cost": 0.003, "credits": 1},
    # ps1-photo: Photo Studio CLOUD jobs, per image. provider_cost is the
    # owner's best estimate (USD/image); the live job uses the larger of this
    # and the connected provider's own "cost per image" field, so a stale table
    # can never make an edit loss-making. On-device enhance has no row (no cost).
    "photo_enhance_cloud": {"provider_cost": 0.01, "credits": 3},
    "photo_prompt_edit":   {"provider_cost": 0.04, "credits": 9},
    "photo_generate":      {"provider_cost": 0.04, "credits": 9},
    # d1-photo: heavy restore jobs. colorize / old_restore run on OUR server
    # CPU (~4-15 s of a 2-vCPU box ≈ US$0.0003 at on-demand prices; the table
    # carries a 10x safety margin so the job is always priced, never "free");
    # deblur runs on a pay-per-use GPU API (the live job uses the larger of
    # this and the Admin "cost per run").
    "photo_colorize":      {"provider_cost": 0.003, "credits": 2},
    "photo_old_restore":   {"provider_cost": 0.005, "credits": 3},
    "photo_deblur":        {"provider_cost": 0.01, "credits": 3},
    # h1-home: one cloud vision answer about a photo in chat (Claude / OpenAI /
    # Gemini vision). The live call uses the larger of this estimate and the
    # connected provider's own "cost per image" field.
    "chat_vision_image":   {"provider_cost": 0.01, "credits": 3},
    # p4-world: one live web-search AI answer with numbered sources. Search
    # (Brave ~$0.005 / Tavily ~$0.008) + a cheap-tier LLM (~$0.006).
    # NET floor = ceil(0.015*120/0.60) = 3; margin rule = 3; 4 keeps >=40%.
    "web_answer":          {"provider_cost": 0.015, "credits": 4},
    # agent-core: ONE planner call of the Assisto agent (plan, re-plan or final
    # answer) through the AI router, main class. Priced for the most expensive
    # default (Opus 5.5: ~3,500 in + 400 out tokens = $0.022) so no model
    # choice can make a run loss-making: NET floor = ceil(0.022*120/0.60) = 5;
    # the 40%-of-pack-credit rule (AGENT_CORE_DESIGN_BN.md §11) = 7. Tool steps
    # over our own DB cost 0 credits (they count against the run's step cap).
    "agent_plan":          {"provider_cost": 0.022, "credits": 7},
    # p2plan: one AI advice pass over the rule-built daily plan (cheap tier,
    # ~1,200 in + 300 out tokens ≈ $0.004). NET floor = ceil(0.004*120/0.60)
    # = 1; 2 keeps the 40% margin rule. The template plan itself is free.
    "day_plan_polish":     {"provider_cost": 0.004, "credits": 2},
    # g1-bizagent: the seller's agent looks at a customer PHOTO with a cloud
    # vision model (only when the free perceptual match is not sure) and
    # transcribes a customer VOICE NOTE. The live call books the larger of
    # this estimate and the provider's own cost field (Profit Guard).
    "ai_sales_vision":     {"provider_cost": 0.012, "credits": 6},
    "ai_sales_voice":      {"provider_cost": 0.006, "credits": 3},
    # retention1: one automated in-app (Assisto) message from a business to
    # its own customer. No provider cost (push + one row) -> 0 credits, but
    # capped per customer / per business per day (pricing "retention" block).
    # SMS automations use the "sms" row per SMS part; WhatsApp templates are
    # charged by Meta category through seller_agent.wa_cost_bdt (webhook).
    "retention_in_app":    {"provider_cost": 0.0,   "credits": 0},
    # ai-reply-core (owner 17 Nov): ONE AI reply job — 2-3 short suggestions
    # (My Circle Suggest mode / a notification) or one Busy / Full-auto reply.
    # Cheap tier, inputs clipped (text 1,000 chars, 5 context lines), output
    # capped at 220 tokens: ~2,300 in + 220 out on the dearest cheap model
    # ≈ $0.003, booked at $0.004. NET floor = ceil(0.004*120/0.60) = 1 and
    # the plan_book per-credit cap (৳0.669) = ceil(0.004*125/0.669) = 1.
    "ai_reply_suggest":    {"provider_cost": 0.004, "credits": 1},
    # meetings (mockup 05 yes, 24 Dec): ONE AI summary (minutes) of a team
    # meeting. The live price is computed per meeting by
    # views_meetings.minutes_price from the LIVE router (medium-tier model of
    # every main-class provider, its price row, the thinking headroom of the
    # configured effort) on the meeting's own notes, so the worst case keeps
    # >= 40 % profit (plan_book.level_credits) and the app shows it BEFORE
    # use; this row is only the floor: a tiny meeting on the default Opus
    # slot (~1k in + 2.5k out tokens = $0.055) -> ceil(0.055*125/0.669) = 11.
    "meeting_minutes":     {"provider_cost": 0.055, "credits": 11},
    "ai_reply_auto":       {"provider_cost": 0.004, "credits": 1},
}

# retention1: retention-automation server maximums (admin-editable via
# /admin/pricing "retention" block). The owner of a business may only LOWER
# the caps; these bounds keep an edit from ever making them unlimited.
_RETENTION_DEFAULTS = {
    "max_per_customer_day": 1,     # automated messages per customer per day
    "max_per_customer_week": 2,    # ... per customer per 7 days
    "max_business_daily": 100,     # ... per business per day (all customers)
    "attribution_days": 7,         # a purchase within N days counts for the message
    "max_automations": 10,         # per business
    "max_audience_scan": 5000,     # customers examined per automation per run
    # bizauto: the shared message-safety knobs (core/logic/msg_guard) used by
    # EVERY business→customer sender (retention, crmauto, tagada / CRM SMS,
    # AI-sales follow-ups). Quiet window in Asia/Dhaka hours; the bounds keep
    # it covering at least 22:00-08:00 whatever the owner types.
    "quiet_start_hour": 21,        # nothing automated from this hour ...
    "quiet_end_hour": 9,           # ... until this hour
    "max_all_per_customer_day": 2, # ALL business messages to one customer / day
}
_RETENTION_BOUNDS = {
    "max_per_customer_day": (1, 1),
    "max_per_customer_week": (1, 2),
    "max_business_daily": (1, 1000),
    "attribution_days": (1, 30),
    "max_automations": (1, 20),
    "max_audience_scan": (100, 20000),
    "quiet_start_hour": (20, 22),
    "quiet_end_hour": (8, 10),
    "max_all_per_customer_day": (1, 3),
}


def _norm_retention(raw, base):
    raw = raw if isinstance(raw, dict) else {}
    out = {}
    for k, dflt in base.items():
        lo, hi = _RETENTION_BOUNDS[k]
        out[k] = max(lo, min(hi, _int(raw.get(k), dflt)))
    return out


def retention_cfg(cfg):
    """The normalized retention-automation block of a pricing config."""
    return _n(cfg)["retention"]

# p4-world: Unseen World knobs (admin-editable via /admin/pricing "world").
_WORLD_DEFAULTS = {
    "web_answers_per_day": 30,     # per user, a hard cap (nothing unlimited)
    "answer_cache_hours": 3,       # same question+lang reuses the answer, free
    "news_interval_min": 30,       # RSS refresh
    "sports_interval_min": 5,      # live-score refresh
    "sports_max_calls_day": 100,   # per sports API — the free-plan ceiling
    "job_alerts_per_day": 1,       # owner rule: notifications capped
}
_WORLD_BOUNDS = {
    "web_answers_per_day": (1, 200),
    "answer_cache_hours": (0, 48),
    "news_interval_min": (10, 720),
    "sports_interval_min": (2, 120),
    "sports_max_calls_day": (0, 100000),
    "job_alerts_per_day": (0, 3),
}


def _norm_world(raw, base):
    raw = raw if isinstance(raw, dict) else {}
    out = {}
    for k, dflt in base.items():
        lo, hi = _WORLD_BOUNDS[k]
        out[k] = max(lo, min(hi, _int(raw.get(k), dflt)))
    return out


def world_cfg(cfg):
    """The normalized Unseen World block of a pricing config."""
    return _n(cfg)["world"]

# Vehicle tracking knobs (admin-editable via /admin/pricing "vehicle" block).
# (min, max) bounds keep a bad edit from ever making the tracker unsafe.
_VEHICLE_DEFAULTS = {
    "retention_days": 30,            # position history kept this long
    "moving_interval_s": 5,          # report every N s while moving
    "parked_interval_s": 180,        # ... and every N s while parked
    "pair_window_min": 10,           # device must connect within N min of pairing
    "cutoff_max_speed_kmh": 5,       # engine cut only below this speed
    "cutoff_max_fix_age_s": 120,     # ... and only with a fix this fresh
    "command_timeout_s": 120,        # sent -> failed if no device reply
    "online_window_s": 600,          # seen within N s = online
    "max_packets_per_min": 240,      # per-device rate limit (abuse guard)
}
_VEHICLE_BOUNDS = {
    "retention_days": (1, 365), "moving_interval_s": (5, 600),
    "parked_interval_s": (10, 3600), "pair_window_min": (2, 60),
    "cutoff_max_speed_kmh": (1, 10), "cutoff_max_fix_age_s": (30, 600),
    "command_timeout_s": (30, 900), "online_window_s": (60, 3600),
    "max_packets_per_min": (30, 3000),
}

# Shop module knobs (admin-editable via /admin/pricing "shop" block).
#   eod_tolerance_poisha  end-of-day cash count may differ by this before a
#                         "please check" (default ৳50 = 5000 poisha)
#   live_max_session_s    hard cap on one live-view session (default 10 min)
#   cctv1 watchman limits (all bounded, never unlimited):
#   watchman_group_min        repeats of camera+type inside N min = ONE alert
#   watchman_daily_alert_cap  alerts per site per day (the rest are counted only)
#   watchman_tasks_per_hour   gateway checks/scans an owner may queue per site
#   watchman_snapshot_kb      biggest snapshot upload accepted (then shrunk)
#   booking-bot limits (item I; all bounded, never unlimited):
#   booking_ip_per_hour       public bookings one IP may make per hour
#   booking_phone_per_day     bookings one phone may make per day (all businesses)
#   booking_biz_per_day       online bookings one business accepts per day
#   booking_sms_per_biz_day   SMS reminders per business per day (paid: "sms")
#   booking_max_reminders     reminders per booking (24 h + 2 h = 2 max)
#   budget-remittance limits (flag budget_remittance; all bounded):
#   remit_entries_per_day     remittance + spending entries one user may add per day
#   remit_entries_max         remittance entries kept per user
#   remit_bills_max           bills paid from remittance per user
#   remit_exports_per_day     CSV / text exports per user per day
_SHOP_DEFAULTS = {"eod_tolerance_poisha": 5000, "live_max_session_s": 600,
                  "watchman_group_min": 10, "watchman_daily_alert_cap": 30,
                  "watchman_tasks_per_hour": 20, "watchman_snapshot_kb": 1024,
                  "booking_ip_per_hour": 10, "booking_phone_per_day": 5,
                  "booking_biz_per_day": 200, "booking_sms_per_biz_day": 50,
                  "booking_max_reminders": 2,
                  "remit_entries_per_day": 40, "remit_entries_max": 5000,
                  "remit_bills_max": 30, "remit_exports_per_day": 10}
_SHOP_BOUNDS = {"watchman_group_min": (1, 120),
                "watchman_daily_alert_cap": (1, 500),
                "watchman_tasks_per_hour": (1, 200),
                "watchman_snapshot_kb": (64, 4096),
                "booking_ip_per_hour": (1, 100),
                "booking_phone_per_day": (1, 20),
                "booking_biz_per_day": (1, 2000),
                "booking_sms_per_biz_day": (0, 500),
                "booking_max_reminders": (0, 2),
                "remit_entries_per_day": (5, 500),
                "remit_entries_max": (100, 20000),
                "remit_bills_max": (1, 100),
                "remit_exports_per_day": (1, 50)}

# Business plan includes this many edge cameras at no credit cost; beyond it,
# each camera is charged `shop_extra_camera`. Non-Business plans get 0 included.
BUSINESS_INCLUDED_CAMERAS = 4

# tier (core/ai.py) -> action id
TIER_ACTION = {
    "cheap": "ai_msg_cheap",
    "medium": "ai_msg_medium",
    "strong": "ai_msg_strong",
}


# ---------------------------------------------------------------- v2 packs / fees / storage
# Business Model Build 2. 1 credit == ৳1 face (credit_bdt). Packs grant bonus
# credits (buy more, get more) and NEVER expire (core/credits.py rule B:
# only plan allowance expires). `valid_months` is a legacy admin field that
# nothing enforces; the app does not show it (truth: never promise it).
_TOPUP_PACKS = [
    {"id": "p20",  "price": 20,  "credits": 20,  "valid_months": 12},
    {"id": "p50",  "price": 50,  "credits": 55,  "valid_months": 12},
    {"id": "p100", "price": 100, "credits": 115, "valid_months": 12},
    {"id": "p200", "price": 200, "credits": 240, "valid_months": 12},
]

# Revenue fees used for the NET-margin guarantee. NET revenue a plan actually
# keeps = price * (1 - play_fee - gateway_fee - vat). All admin-editable.
DEFAULT_PLAY_FEE = 0.15          # store (Play/App Store) cut
DEFAULT_GATEWAY_FEE = 0.02       # bkash/nagad/sslcommerz gateway cut
DEFAULT_VAT = 0.00               # VAT / tax withheld
# DEFAULTS of the two NET-margin guarantees. Both are admin-editable under
# cfg["guarantees"] (bounded by GUARANTEE_BOUNDS); every reader goes through
# net_floor(cfg) / pool_cap(cfg), never these literals directly.
MARGIN_NET_FLOOR = 0.60          # every action's credit-value must be >= cost / 0.60
POOL_CAP_PCT_OF_NET = 0.60       # included-pool face value must be <= 60% of NET plan rev
GUARANTEE_BOUNDS = {"margin_net_floor": (0.10, 0.90),
                    "pool_cap_pct_of_net": (0.0, 1.0)}

# Other business limits (admin-editable under cfg["limits"]).
# p2-money: owner order — a 3-day Premium trial the user STARTS from a button
# (once per user, no card), not an automatic sign-up trial.
DEFAULT_TRIAL_DAYS = 3
DEFAULT_TRIAL_CREDITS = 15
DEFAULT_PROBASHI_PRICE_USD = 4.99

# Referral points economy (admin-editable under cfg["referral"]); mirrors the
# defaults in core.logic.referral.
_REFERRAL_DEFAULTS = {
    "points_per_referral": 50,
    "welcome_bonus_points": 20,
    "points_per_premium_day": 25,
    "min_redeem_points": 25,
    "monthly_referral_cap": 20,
    "max_redeem_days": 400,
    # p5-growth: invite-code referral (core.growth). AI credits for BOTH, only
    # after the invitee is ACTIVATED (active on `invite_activation_days`
    # different days within 14 days of signup + phone). Credits are never cash.
    "invite_credits_inviter": 20,
    "invite_credits_invitee": 10,
    "invite_monthly_cap": 10,          # rewarded invites per inviter per month
    "invite_claim_days": 14,           # code accepted up to N days after signup
    "invite_activation_days": 2,
    # p5-growth: automatic Founding Member seats — the first N activated
    # accounts get a numbered badge + a one-time credit perk. 0 = off.
    "founding_auto_seats": 500,
    "founding_seat_credits": 20,
}

# p5-growth: (min, max) for the growth knobs — a typo can never open an
# unlimited giveaway.
_GROWTH_BOUNDS = {
    "invite_credits_inviter": (0, 500),
    "invite_credits_invitee": (0, 500),
    "invite_monthly_cap": (0, 1000),
    "invite_claim_days": (1, 90),
    "invite_activation_days": (1, 14),
    "founding_auto_seats": (0, 100000),
    "founding_seat_credits": (0, 500),
}

# Storage we pay for per GB per month (৳). Used by the plan margin check: a
# plan's worst case is its FULL storage quota in use. ~US$0.025/GB-mo object
# storage at ৳120/USD. Admin-editable ("storage_cost_bdt_per_gb_month").
DEFAULT_STORAGE_COST_BDT_PER_GB_MONTH = 3.0

# Plans sold yearly (price = monthly * 12 * (1 - annual_discount_pct)). Each
# one must pass the same NET-margin guard as its monthly plan (see
# plan_margin_report / validate_edit).
ANNUAL_PLANS = ("premium",)

GB = 1024 ** 3


# ---- o1-otp ---- OTP limits (admin-editable under cfg["otp"]); bounds clamp.
_OTP_DEFAULTS = {
    "ttl_seconds": 300,            # code life: 5 minutes
    "resend_cooldown_seconds": 60,
    "max_attempts": 5,             # wrong codes per challenge, then lockout
    "lockout_minutes": 30,
    "per_phone_per_hour": 5,
    "per_ip_per_hour": 20,
    "per_device_per_hour": 10,
    "per_email_per_hour": 5,       # smsotp: email OTP codes per address
    "proof_ttl_seconds": 600,      # otp_proof life: 10 minutes, single use
}
_OTP_BOUNDS = {
    "ttl_seconds": (60, 1800), "resend_cooldown_seconds": (15, 900),
    "max_attempts": (1, 10), "lockout_minutes": (1, 1440),
    "per_phone_per_hour": (1, 50), "per_ip_per_hour": (1, 500),
    "per_device_per_hour": (1, 100), "proof_ttl_seconds": (60, 3600),
    "per_email_per_hour": (1, 50),
}


# ---- smsotp ---- SMS routing + per-purpose per-day caps + email caps
# (Owner Admin → Pricing → "sms" / "email"; flat scalars so the generic
# section editor shows them). 0 = that purpose is OFF. Bounds clamp.
SMS_GATEWAY_SLUGS = ("sms_ssl_wireless", "sms_bulksmsbd", "sms_alpha",
                     "sms_infobip", "sms_twilio", "sms")
_SMS_DEFAULTS = {
    "primary": "",                 # integration slug; blank = first CONNECTED
    "secondary": "",               # optional failover gateway slug
    "default_cost_per_segment_bdt": 0.35,   # when the gateway entry has none
    "max_segments": 4,             # longer messages are refused
    # OTP (login / reset / delete / section 8) — company cost, free to user
    "otp_per_phone_day": 10, "otp_per_user_day": 10, "otp_global_day": 3000,
    # phone verify (sign-up / change number / booking) — company cost
    "verify_per_phone_day": 6, "verify_per_user_day": 6, "verify_global_day": 2000,
    # ledger due reminders — charged to the business owner as credits
    "tagada_per_phone_day": 1, "tagada_per_user_day": 200,
    "tagada_per_business_day": 200, "tagada_global_day": 5000,
    # crm100: a seller's own 1:1 message to one customer from the CRM (the
    # seller taps Send on each one) — charged like tagada, same STOP + quiet
    # hours guard; never marketing blasts (bulk = one card per customer)
    "crm_per_phone_day": 1, "crm_per_user_day": 100,
    "crm_per_business_day": 100, "crm_global_day": 3000,
    # safety (SOS / journey / family alerts) — free, strict, company cost
    "safety_per_phone_day": 6, "safety_per_user_day": 20, "safety_global_day": 1000,
    # tagada2: Assisto-sent tagada SMS are paid in SMS PARTS (core/sms_wallet),
    # never AI credits. Business plan monthly allowance (proposal, owner
    # approves — owner_actions/SMS_PACKS_BN.md), the low-balance prompt line,
    # and the SMS-pack switch (0 = packs NOT sold even when Play verifies them).
    "business_monthly_parts": 30, "low_balance_parts": 10, "packs_on_sale": 0,
}
_SMS_INT_BOUNDS = {
    "business_monthly_parts": (0, 2000), "low_balance_parts": (0, 500),
    "packs_on_sale": (0, 1),
    "max_segments": (1, 10),
    "otp_per_phone_day": (0, 50), "otp_per_user_day": (0, 50), "otp_global_day": (0, 100000),
    "verify_per_phone_day": (0, 50), "verify_per_user_day": (0, 50),
    "verify_global_day": (0, 100000),
    "tagada_per_phone_day": (0, 5), "tagada_per_user_day": (0, 1000),
    "tagada_per_business_day": (0, 1000), "tagada_global_day": (0, 200000),
    "crm_per_phone_day": (0, 3), "crm_per_user_day": (0, 500),
    "crm_per_business_day": (0, 500), "crm_global_day": (0, 100000),
    "safety_per_phone_day": (0, 30), "safety_per_user_day": (0, 100),
    "safety_global_day": (0, 50000),
}
_EMAIL_DEFAULTS = {
    "provider": "smtp",            # pluggable sender (smtp now; "ses" later)
    # Gmail consumer accounts allow ~500 recipients/day (Google Workspace
    # ~2000): stay under it so Google never suspends the company mailbox.
    "daily_cap": 400,
    "near_cap_pct": 90,            # from here the app is told to prefer SMS
    # emailrel: priority under the cap — reports / marketing (bulk) stop at
    # this %, notices at near_cap_pct, codes + security mail use the rest
    "bulk_cap_pct": 70,
}


def _norm_sms(raw, base):
    raw = raw if isinstance(raw, dict) else {}
    out = {}
    for k in ("primary", "secondary"):
        v = str(raw.get(k, base[k]) or "").strip()
        out[k] = v if v in SMS_GATEWAY_SLUGS else ""
    out["default_cost_per_segment_bdt"] = round(max(0.0, min(50.0, _num(
        raw.get("default_cost_per_segment_bdt"), base["default_cost_per_segment_bdt"]))), 4)
    for k, (lo, hi) in _SMS_INT_BOUNDS.items():
        out[k] = max(lo, min(hi, _int(raw.get(k), base[k])))
    return out


def _norm_email(raw, base):
    raw = raw if isinstance(raw, dict) else {}
    prov = str(raw.get("provider", base["provider"]) or "smtp").strip().lower()
    return {"provider": prov if prov in ("smtp",) else "smtp",
            "daily_cap": max(0, min(2000, _int(raw.get("daily_cap"), base["daily_cap"]))),
            "near_cap_pct": max(50, min(100, _int(raw.get("near_cap_pct"),
                                                  base["near_cap_pct"]))),
            "bulk_cap_pct": max(0, min(100, _int(raw.get("bulk_cap_pct"),
                                                 base.get("bulk_cap_pct", 70))))}


def sms_cfg(cfg):
    return _n(cfg)["sms"]


def email_cfg(cfg):
    return _n(cfg)["email"]


def _norm_otp(raw, base):
    raw = raw if isinstance(raw, dict) else {}
    out = {}
    for k, (lo, hi) in _OTP_BOUNDS.items():
        out[k] = max(lo, min(hi, _int(raw.get(k), base[k])))
    return out


def otp_limits(cfg):
    """Normalized OTP limits dict."""
    return _n(cfg)["otp"]


def DEFAULTS():
    """The shipped default config dict (deep copy each call — never share refs)."""
    return {
        "plans": {
            # v2: Business 999 -> 499, Premium 199, Free 0. Monthly included
            # credit POOL (granted monthly, reset not accumulated — no rollover):
            # Free 0, Premium 90, Business 240. NOTHING is unlimited in any
            # plan (owner decision 2026-10): unlimited_ai is always False and
            # normalize() forces it so, whatever the stored row says.
            "free":     {"price": 0,   "credits": 0,   "unlimited_ai": False,
                         "ads": True,  "family": 0,
                         "storage_bytes": 1 * GB},
            "premium":  {"price": 199, "credits": 90,  "unlimited_ai": False,
                         "ads": False, "family": 5,
                         "storage_bytes": 5 * GB},
            "business": {"price": 499, "credits": 240, "unlimited_ai": False,
                         "ads": False, "family": 0,
                         "storage_bytes": 15 * GB},
            # pricing-40: not for sale (price 0) until the owner-approved preset
            "plus":     {"price": 0,   "credits": 0,   "unlimited_ai": False,
                         "ads": False, "family": 0,
                         "storage_bytes": 2 * GB},
            "premium_pro": {"price": 0, "credits": 0,  "unlimited_ai": False,
                            "ads": False, "family": 5,
                            "storage_bytes": 10 * GB},
        },
        "topup_packs": [dict(p) for p in _TOPUP_PACKS],
        # % off 12 months of Premium. NOTE (a6 annual margin check): at 20%
        # the yearly NET (1586) does NOT cover 12 months of the included pool
        # under POOL_CAP_PCT_OF_NET (1080 > 951.5) — max safe is 9%. Shipped
        # price left unchanged; /admin/pricing reports it as a WARNING for the
        # owner to decide (see margin_warnings / plan_margin_report).
        "annual_discount_pct": 20,
        "storage_cost_bdt_per_gb_month": DEFAULT_STORAGE_COST_BDT_PER_GB_MONTH,
        "action_costs": {k: dict(v) for k, v in _ACTION_DEFAULTS.items()},
        "margin": DEFAULT_MARGIN,
        "credit_bdt": DEFAULT_CREDIT_BDT,
        "usd_bdt": DEFAULT_USD_BDT,
        # NET-revenue fee structure (admin-editable)
        "play_fee": DEFAULT_PLAY_FEE,
        "gateway_fee": DEFAULT_GATEWAY_FEE,
        "vat": DEFAULT_VAT,
        # ad-funded wallet (free users) — admin-editable, deliberately tiny
        # defaults before we have real BD fill-rate / eCPM data.
        "ad_rewards": {
            "ecpm_bdt": 30.0,          # BD eCPM floor (৳ per 1000 impressions)
            "revenue_share": 0.70,     # credit the user at <=70% of the floor
            # admob (owner 25 Oct): app-open at most once per hour and at
            # most 6 a day (the AdMob console caps it at 1/hour too), from
            # day 2 after sign-up, skippable after 5 s. Bounded (AD_BOUNDS).
            "appopen_min_gap_sec": 10800,
            "appopen_daily_cap": 6,
            "appopen_start_day": 2,
            "appopen_skip_after_s": 5,
            # only on a return from the background after >= N seconds
            "appopen_min_bg_sec": 30,
            "rewarded_daily_cap": 5,
            # OWNER ADS FINAL (2 Nov): interstitials only on the exit after a
            # finished task, >= 800 s apart, max 4 a day
            "interstitial_daily_cap": 4,
            "interstitial_min_gap_sec": 800,
            "native_daily_cap": 20,
            # owner 27 Oct: the home native card's template — "compact"
            # (AdMob SMALL, ~90-110 dp; default) or "large" (MEDIUM, the old
            # big card). Switchable in Owner Admin -> Ads, no app update.
            "home_native_size": "compact",
            # admob (owner 25 Oct): the home native card (the h1 hero slot,
            # BELOW the shortcuts) is ON for Free users, always with an "Ad"
            # label; video starts MUTED by default.
            "hero_enabled": True,
            # ---- admob ---- server switches. The app ships with Google TEST
            # unit ids; the REAL unit ids are sent only after the owner turns
            # admob_real_ids on (after production launch + AdMob app
            # approval) — no app update needed.
            "admob_real_ids": False,
            # personalised ads OFF by default (non-personalised requests
            # only); when ON, Google UMP consent still decides per user.
            "admob_personalized": False,
            "place_app_open": True,
            "place_banner": True,
            "place_interstitial": True,
            "place_rewarded": True,
            # which of the app's banner-ready list pages may show a banner
            # (comma separated; names the app does not allow are dropped)
            # banners-everywhere: a fresh config enables every app banner page
            "banner_screens": ",".join(BANNER_SCREENS),
            # which natural breaks may show an interstitial
            "interstitial_moments": ",".join(INTERSTITIAL_MOMENTS),
            # ---- /admob ----
            "hero_start_muted": True,
            # l3-ump: force Google UMP's EEA debug geography (testing only;
            # Google honours it only on the AdMob integration's UMP test
            # devices). OFF = real geography.
            "consent_debug_eea": False,
            # p2-money: direct sponsors first, AdMob fills empty slots.
            "sponsors_enabled": True,
            # Telegram-style "Sponsored" post at the END of a large
            # community/channel (member/follower count >= threshold).
            "community_sponsored_enabled": True,
            "community_sponsored_min_members": 500,
            "community_sponsored_daily_cap": 6,
            # brand offers by interest: offer notifications per user per day,
            # and whether Premium users ever get them (default: never).
            "offers_enabled": True,
            "offer_notif_daily_cap": 2,
            "offers_premium_notifs": False,
        },
        # daily profit guard thresholds (admin-editable)
        "profit_guard": {
            "spend_cap_pct": 0.60,     # variable cost <= 60% of NET revenue
            "approach_pct": 0.80,      # 'near' at 80% of that cap
        },
        # owner P&L fixed overhead per day (Build 3) — ৳/day server + infra cost,
        # admin-editable. Default ~৳300/day (a small cloud box) as a sensible
        # starting figure the owner tunes from the /admin/pnl dashboard.
        "fixed_cost_per_day": 300.0,
        # owner DEFAULT home quick buttons (6 ChatNav route keys) — shown to
        # users who have not customized their own (core.logic.home_defaults).
        "home_quick_defaults": list(HD.DEFAULT),
        # NET-margin guarantees (admin-editable, bounded)
        "guarantees": {"margin_net_floor": MARGIN_NET_FLOOR,
                       "pool_cap_pct_of_net": POOL_CAP_PCT_OF_NET},
        # plan/trial/camera limits (admin-editable)
        "limits": {
            "trial_days": DEFAULT_TRIAL_DAYS,
            "trial_credits": DEFAULT_TRIAL_CREDITS,
            # p2-money: start the trial automatically at sign-up (old
            # behaviour) or only from the "Start free trial" button (default).
            "trial_on_signup": False,
            "business_included_cameras": BUSINESS_INCLUDED_CAMERAS,
            # a3-voice: YouTube Data API voice lookups per user per day (each
            # search = 100 of the free 10,000 daily quota units). 0 = off.
            "voice_youtube_daily": 40,
            # c1-contacts: manual find-by-number lookups per user per hour
            # (anti-enumeration). Contacts match is a separate batch call.
            "contact_lookups_per_hour": 30,
            # f1-founders: free Premium months a "Founding Member" grant gives,
            # and the in-app feedback rate limit (per user).
            "founding_member_months": 12,
            "feedback_per_hour": 5,
            # Owner Admin disk alert: banner + owner alert when the server's
            # root disk is at/over this percent used (core.disk_alert).
            "disk_alert_pct": 80,
            "feedback_per_day": 20,
            # t1-ticks: My Circle needs at least this app build (ticks,
            # receipts, calls). Older builds get "Update Assisto"; peers on an
            # older build get an honest banner. Published in app/latest.
            "my_circle_min_version": 183,
            # mr1: My Circle message requests — messages a stranger may send
            # before the recipient accepts, and new requests per sender per
            # day (abuse cap).
            "message_request_max_msgs": 3,   # connect-flow: owner 25 Oct
            "message_requests_per_day": 20,
            # connect-flow: new requests one person may RECEIVE per day
            "message_requests_per_recipient_day": 50,
            # md1: My Circle E2E media (ciphertext caps per file, per-user
            # daily upload volume + uploads/hour, and blob retention: days
            # after every recipient downloaded it / absolute max days).
            "circle_media_photo_max_mb": 16,
            "circle_media_voice_max_mb": 16,
            "circle_media_doc_max_mb": 100,    # viewonce: owner 3 Nov (files <= 100 MB)
            "circle_media_video_max_mb": 25,   # viewonce: owner 3 Nov (720p, <= 25 MB)
            "circle_media_daily_mb": 300,
            "circle_media_uploads_per_hour": 300,   # viewonce: 30-photo albums
            "circle_media_keep_days": 30,
            "circle_media_max_days": 90,
            # viewonce (owner My Circle order 3 Nov, part F): video <= 3 min
            # compressed on the phone to 720p, voice <= 15 min, 30 photos at
            # once; view-once server copy deleted after 14 days unopened.
            "circle_media_video_max_seconds": 180,
            "circle_media_video_height": 720,
            "circle_media_voice_max_seconds": 900,
            "circle_media_photos_per_send": 30,
            "circle_media_view_once_days": 14,
            # carecall (owner 4 Nov): Care Call fair limits (free; more
            # schedules = Safe Family plan proposal, PRICING_PLAN_BN.md)
            "carecall_active_per_setter": 10,
            "carecall_rings_per_receiver_day": 20,
            "carecall_voice_max_seconds": 30,
            "carecall_text_max_chars": 300,
        },
        "probashi_price_usd": DEFAULT_PROBASHI_PRICE_USD,
        # 0 = use the server env AI_DAILY_BUDGET_USD kill-switch default
        "ai_daily_budget_usd": 0.0,
        "ai_user_daily_limit": 0,
        "referral": dict(_REFERRAL_DEFAULTS),
        "shop": dict(_SHOP_DEFAULTS),
        "cctv_plan": _CCTV.defaults(),     # cctvprice
        "legacy": _LGP.defaults(),         # legacy-price (owner 24 Dec)
        "safe_plans": _SAFE.defaults(),    # safeplans
        # o1-otp: OTP limits (admin-editable)
        "otp": dict(_OTP_DEFAULTS),
        "sms": dict(_SMS_DEFAULTS),        # smsotp
        "email": dict(_EMAIL_DEFAULTS),    # smsotp
        "vehicle": dict(_VEHICLE_DEFAULTS),
        # ps1-photo: Photo Studio knobs (core/logic/photo_studio.py)
        "photo_studio": _PS.defaults(),
        # h1-home: image-in-chat knobs + the home hero native-ad refresh
        "chat_vision": _CV.defaults(),
        "ai_router": _AIR.defaults(),          # ai-router (Owner Admin -> AI)
        "home_hero": _CV.hero_defaults(),
        # pay1: payment channels, switches, fees, per-channel prices
        "payments": _PAY.defaults(),
        "billing": _BILL.defaults(),     # billing-v2
        # p1-bizagent: seller AI-agent plans (monthly AI replies), trial,
        # WhatsApp per-message cost, per-channel kill switches
        "seller_agent": _BA.cfg_defaults(),
        "world": dict(_WORLD_DEFAULTS),   # p4-world
        "retention": dict(_RETENTION_DEFAULTS),   # retention1
        # plans-v2 (owner 27 Oct): Free / Premium / Business limits + the
        # 7-day Business trial, used only while feature flag plans_v2 is ON.
        "plans_v2": _ENT.defaults(),
        # pricing-40 (owner 27 Oct): quick/smart/pro chat modes, free quick
        # quota, input/output caps, annual credit months. DISABLED until the
        # owner approves (manage.py apply_pricing_preset pricing_27oct).
        "credit_model": _P40.credit_model_defaults(),
        "ai_levels": _AIL.defaults(),            # aifinal PART 3
        # probashi-plan (owner 27 Oct): seats, shared pool, caps, cooldown
        "probashi_plan": _PB.defaults(),
        # plansprep (owner 9 Nov 10:20): ON = every plan / pack / action
        # credit number is DERIVED by core.logic.plan_book (never typed), no
        # drip, 12-month packs, legacy packs off sale. OFF (default) = as before.
        "pricing_v2": _BOOK.block_defaults(),
    }


def _num(v, fallback):
    try:
        if isinstance(v, bool):      # bool is an int subclass — reject it as a number
            return fallback
        f = float(v)
    except (TypeError, ValueError, OverflowError):
        return fallback
    # owner-admin-checks: NaN / inf ("nan", "1e999") are not prices — they
    # crashed int() (500 on /owner/pricing) and Postgres JSONB rejects NaN
    return f if math.isfinite(f) else fallback


def _int(v, fallback):
    n = _num(v, None)
    return int(n) if n is not None else fallback


def _bool(v, fallback):
    if isinstance(v, bool):
        return v
    if v in (1, 0):
        return bool(v)
    if isinstance(v, str) and v.lower() in ("true", "false", "1", "0"):
        return v.lower() in ("true", "1")
    return fallback


# speedproof: every read helper below re-normalized the config it was given,
# and callers pass the SAME normalized dict to dozens of helpers per request
# (CI: one payments catalog listing = 1078 normalize() calls; GET
# payments/config 1.5-2.3 s). _n() returns a dict normalize() itself produced
# as is (re-normalizing its own output changes nothing); anything else is
# normalized as before. normalize() itself always builds a fresh dict.
_NORMALIZED = []


def _n(cfg):
    for d in _NORMALIZED:
        if d is cfg:
            return cfg
    return normalize(cfg)


def normalize(data):
    """Project an arbitrary stored dict onto the known config shape, filling
    defaults for anything missing / malformed. Never mutates `data`. Pure.
    (speedproof: the result is remembered by identity for the read helpers.)"""
    out = _normalize(data)
    _NORMALIZED.append(out)
    del _NORMALIZED[:-16]
    return out


def _normalize(data):
    d = data or {}
    base = DEFAULTS()

    # plans
    plans = {}
    for pid, pdef in base["plans"].items():
        raw = (d.get("plans") or {}).get(pid) or {}
        plans[pid] = {
            "price": max(0, _int(raw.get("price"), pdef["price"])),
            "credits": max(0, _int(raw.get("credits"), pdef["credits"])),
            # Owner decision: no plan is ever unlimited. A stored live row may
            # still carry unlimited_ai: true from before — it is IGNORED here,
            # so no data migration is needed and nothing downstream can see it.
            "unlimited_ai": False,
            "ads": _bool(raw.get("ads"), pdef["ads"]),
            "family": max(0, _int(raw.get("family"), pdef["family"])),
            "storage_bytes": max(0, _int(raw.get("storage_bytes"),
                                         pdef["storage_bytes"])),
            # owner 26 Oct: an explicit yearly price (৳2490 / ৳4990, the
            # Play Console "annual" base plan). 0 = derive from the discount.
            "annual_price": max(0, _int(raw.get("annual_price"), 0)),
        }

    # topup packs — keep the known shape; owner may edit price/credits/validity.
    packs = []
    raw_packs = d.get("topup_packs")
    src = raw_packs if isinstance(raw_packs, list) and raw_packs else base["topup_packs"]
    for p in src:
        if not isinstance(p, dict) or not p.get("id"):
            continue
        packs.append({
            "id": str(p["id"])[:16],
            "price": max(0, _int(p.get("price"), 0)),
            "credits": max(0, _int(p.get("credits"), 0)),
            "valid_months": max(1, _int(p.get("valid_months"), 12)),
        })
    if not packs:
        packs = [dict(p) for p in base["topup_packs"]]

    # action costs
    costs = {}
    for aid, adef in base["action_costs"].items():
        raw = (d.get("action_costs") or {}).get(aid) or {}
        costs[aid] = {
            "provider_cost": max(0.0, _num(raw.get("provider_cost"), adef["provider_cost"])),
            "credits": max(0, _int(raw.get("credits"), adef["credits"])),
        }
    # keep any owner-added custom actions too (future-proof), clamped
    for aid, raw in (d.get("action_costs") or {}).items():
        if aid not in costs and isinstance(raw, dict):
            costs[aid] = {
                "provider_cost": max(0.0, _num(raw.get("provider_cost"), 0.0)),
                "credits": max(0, _int(raw.get("credits"), 1)),
            }

    annual_disc = max(0, min(90, _int(d.get("annual_discount_pct"),
                                      base["annual_discount_pct"])))
    usd_bdt = max(0.01, _num(d.get("usd_bdt"), base["usd_bdt"]))
    sms_block = _norm_sms(d.get("sms"), base["sms"])
    # bizauto: an SMS part can never be sold below the owner's 40 % rule
    if "sms" in costs:
        _cost = max(float(sms_block.get("default_cost_per_segment_bdt") or 0),
                    costs["sms"]["provider_cost"] * usd_bdt)
        costs["sms"]["credits"] = max(costs["sms"]["credits"], _SMSM.credits_per_part(
            _cost, _SMSM.cheapest_bdt_per_credit(plans, packs, annual_disc)))

    out = {
        "plans": plans,
        "topup_packs": packs,
        "annual_discount_pct": annual_disc,
        "action_costs": costs,
        "margin": max(0.0, _num(d.get("margin"), base["margin"])),
        "credit_bdt": max(0.01, _num(d.get("credit_bdt"), base["credit_bdt"])),
        "usd_bdt": usd_bdt,
        "play_fee": max(0.0, min(0.95, _num(d.get("play_fee"), base["play_fee"]))),
        "gateway_fee": max(0.0, min(0.95, _num(d.get("gateway_fee"),
                                               base["gateway_fee"]))),
        "vat": max(0.0, min(0.95, _num(d.get("vat"), base["vat"]))),
        "ad_rewards": _norm_ad_rewards(d.get("ad_rewards"), base["ad_rewards"]),
        # adcontrol (owner 10 Nov): per-placement on/off + type + caps
        "ad_control": _ad_control_norm(d.get("ad_control")),
        "profit_guard": _norm_profit_guard(d.get("profit_guard"),
                                           base["profit_guard"]),
        "fixed_cost_per_day": max(0.0, _num(d.get("fixed_cost_per_day"),
                                            base["fixed_cost_per_day"])),
        "storage_cost_bdt_per_gb_month": max(0.0, _num(
            d.get("storage_cost_bdt_per_gb_month"),
            base["storage_cost_bdt_per_gb_month"])),
        "home_quick_defaults": HD.normalize(d.get("home_quick_defaults")),
        "guarantees": _norm_guarantees(d.get("guarantees"), base["guarantees"]),
        "limits": _norm_limits(d.get("limits"), base["limits"]),
        "probashi_price_usd": round(max(0.0, _num(d.get("probashi_price_usd"),
                                                  base["probashi_price_usd"])), 2),
        "ai_daily_budget_usd": max(0.0, _num(d.get("ai_daily_budget_usd"),
                                             base["ai_daily_budget_usd"])),
        "ai_user_daily_limit": max(0, _int(d.get("ai_user_daily_limit"),
                                           base["ai_user_daily_limit"])),
        "referral": _norm_referral(d.get("referral"), base["referral"]),
        "shop": _norm_shop(d.get("shop"), base["shop"]),
        "cctv_plan": _CCTV.normalize_cfg(d.get("cctv_plan")),   # cctvprice
        "legacy": _LGP.normalize_cfg(d.get("legacy")),   # legacy-price
        "safe_plans": _SAFE.normalize_cfg(d.get("safe_plans")),   # safeplans
        "otp": _norm_otp(d.get("otp"), base["otp"]),
        "sms": sms_block,                                     # smsotp
        "email": _norm_email(d.get("email"), base["email"]),  # smsotp
        "vehicle": _norm_vehicle(d.get("vehicle"), base["vehicle"]),
        "photo_studio": _PS.normalize_cfg(d.get("photo_studio")),
        "chat_vision": _CV.normalize_cfg(d.get("chat_vision")),
        "ai_router": _AIR.normalize(d.get("ai_router")),   # ai-router
        "home_hero": _CV.normalize_hero(d.get("home_hero")),
        "payments": _PAY.normalize(d.get("payments")),   # pay1
        "billing": _BILL.normalize(d.get("billing")),    # billing-v2
        "seller_agent": _BA.cfg_normalize(d.get("seller_agent")),   # p1
        "world": _norm_world(d.get("world"), base["world"]),   # p4-world
        "retention": _norm_retention(d.get("retention"), base["retention"]),
        "plans_v2": _ENT.normalize(d.get("plans_v2")),
        "credit_model": _P40.normalize_credit_model(d.get("credit_model")),
        "ai_levels": _AIL.normalize(d.get("ai_levels")),   # aifinal PART 3
        "probashi_plan": _PB.normalize(d.get("probashi_plan")),
        "pricing_v2": _BOOK.normalize_block(d.get("pricing_v2")),
    }
    if out["pricing_v2"]["on"]:
        _BOOK.derive(out, _legacy_floor)
    return out


def _legacy_floor(aid, row, cfg):
    """The shipped NET-floor credits of one action row (pure; for plan_book)."""
    if row.get("provider_cost", 0) <= 0:
        return 0
    cost = row["provider_cost"] * cfg["usd_bdt"]
    if aid == "sms":       # the real per-part SMS cost the owner set, if higher
        cost = max(cost, float((cfg.get("sms") or {}).get("default_cost_per_segment_bdt") or 0))
    need = cost / cfg["guarantees"]["margin_net_floor"]
    return max(1, int(math.ceil(need / cfg["credit_bdt"])))


def _norm_vehicle(raw, base):
    raw = raw if isinstance(raw, dict) else {}
    out = {}
    for k, (lo, hi) in _VEHICLE_BOUNDS.items():
        out[k] = max(lo, min(hi, _int(raw.get(k), base[k])))
    return out


def vehicle_cfg(cfg):
    """The normalized vehicle-tracking knobs (bounded)."""
    return _n(cfg)["vehicle"]


def _norm_shop(raw, base):
    raw = raw if isinstance(raw, dict) else {}
    return {
        "eod_tolerance_poisha": max(0, _int(raw.get("eod_tolerance_poisha"),
                                            base["eod_tolerance_poisha"])),
        # 60 s .. 30 min — never unbounded
        "live_max_session_s": max(60, min(1800, _int(raw.get("live_max_session_s"),
                                                     base["live_max_session_s"]))),
        **{k: max(lo, min(hi, _int(raw.get(k), base.get(k, _SHOP_DEFAULTS[k]))))
           for k, (lo, hi) in _SHOP_BOUNDS.items()},
    }


def _norm_guarantees(raw, base):
    raw = raw if isinstance(raw, dict) else {}
    out = {}
    for k, (lo, hi) in GUARANTEE_BOUNDS.items():
        out[k] = max(lo, min(hi, _num(raw.get(k), base[k])))
    return out


def _norm_limits(raw, base):
    raw = raw if isinstance(raw, dict) else {}
    return {
        "trial_days": max(0, min(90, _int(raw.get("trial_days"), base["trial_days"]))),
        "trial_credits": max(0, _int(raw.get("trial_credits"), base["trial_credits"])),
        "trial_on_signup": _bool(raw.get("trial_on_signup"),
                                 base.get("trial_on_signup", False)),
        "business_included_cameras": max(0, min(64, _int(
            raw.get("business_included_cameras"), base["business_included_cameras"]))),
        "voice_youtube_daily": max(0, min(500, _int(
            raw.get("voice_youtube_daily"), base.get("voice_youtube_daily", 40)))),
        "contact_lookups_per_hour": max(1, min(500, _int(
            raw.get("contact_lookups_per_hour"),
            base.get("contact_lookups_per_hour", 30)))),
        "founding_member_months": max(1, min(120, _int(
            raw.get("founding_member_months"), base.get("founding_member_months", 12)))),
        "feedback_per_hour": max(1, min(100, _int(
            raw.get("feedback_per_hour"), base.get("feedback_per_hour", 5)))),
        "feedback_per_day": max(1, min(500, _int(
            raw.get("feedback_per_day"), base.get("feedback_per_day", 20)))),
        "disk_alert_pct": max(50, min(99, _int(
            raw.get("disk_alert_pct"), base.get("disk_alert_pct", 80)))),
        "my_circle_min_version": max(0, min(1000000, _int(
            raw.get("my_circle_min_version"),
            base.get("my_circle_min_version", 183)))),
        "message_request_max_msgs": max(1, min(50, _int(
            raw.get("message_request_max_msgs"),
            base.get("message_request_max_msgs", 3)))),
        "message_requests_per_day": max(1, min(500, _int(
            raw.get("message_requests_per_day"),
            base.get("message_requests_per_day", 20)))),
        "message_requests_per_recipient_day": max(1, min(1000, _int(
            raw.get("message_requests_per_recipient_day"),
            base.get("message_requests_per_recipient_day", 50)))),
        # md1 (bounded: a typo can never open an unlimited upload)
        **{k: max(lo, min(hi, _int(raw.get(k), base.get(k, dv))))
           for k, lo, hi, dv in _MD1_LIMITS},
    }


# md1: (key, min, max, default) for the My Circle media limits.
_MD1_LIMITS = (
    ("circle_media_photo_max_mb", 1, 64, 16),
    ("circle_media_voice_max_mb", 1, 64, 16),
    ("circle_media_doc_max_mb", 1, 200, 100),     # viewonce: owner 3 Nov
    ("circle_media_video_max_mb", 1, 100, 25),    # viewonce: owner 3 Nov
    ("circle_media_daily_mb", 10, 5000, 300),
    ("circle_media_uploads_per_hour", 5, 1000, 300),   # viewonce
    ("circle_media_keep_days", 1, 365, 30),
    ("circle_media_max_days", 1, 365, 90),
    # viewonce (owner 3 Nov, part F + G) — bounded, never unlimited
    ("circle_media_video_max_seconds", 10, 1800, 180),
    ("circle_media_video_height", 360, 1080, 720),
    ("circle_media_voice_max_seconds", 60, 3600, 900),
    ("circle_media_photos_per_send", 1, 100, 30),
    ("circle_media_view_once_days", 1, 30, 14),
    # carecall (owner 4 Nov) — bounded, never unlimited
    ("carecall_active_per_setter", 1, 100, 10),
    ("carecall_rings_per_receiver_day", 1, 200, 20),
    ("carecall_voice_max_seconds", 5, 120, 30),
    ("carecall_text_max_chars", 40, 1000, 300),
)


def _norm_referral(raw, base):
    raw = raw if isinstance(raw, dict) else {}
    out = {k: max(0, _int(raw.get(k), v)) for k, v in base.items()}
    out["points_per_premium_day"] = max(1, out["points_per_premium_day"])
    out["min_redeem_points"] = max(1, out["min_redeem_points"])
    out["max_redeem_days"] = max(1, out["max_redeem_days"])
    for k, (lo, hi) in _GROWTH_BOUNDS.items():
        if k in out:
            out[k] = max(lo, min(hi, out[k]))
    return out


def net_floor(cfg):
    """The admin-editable NET-margin floor (default 0.60)."""
    return _n(cfg)["guarantees"]["margin_net_floor"]


def pool_cap(cfg):
    """The admin-editable included-pool cap as a share of NET revenue (0.60)."""
    return _n(cfg)["guarantees"]["pool_cap_pct_of_net"]


def limits(cfg):
    """The normalized business limits dict (trial, cameras)."""
    return _n(cfg)["limits"]


# p2-money: (min, max) for every numeric ad knob. normalize() clamps into
# these; validate_edit refuses an edit outside them ("bad_ad_cap") so the
# owner sees the mistake instead of a silent clamp. Nothing is unlimited.
AD_BOUNDS = {
    "ecpm_bdt": (0, 5000),
    "appopen_min_gap_sec": (10800, 86400),
    "appopen_daily_cap": (0, 6),
    "appopen_start_day": (1, 30),
    "appopen_skip_after_s": (5, 15),
    "rewarded_daily_cap": (0, 20),
    "interstitial_daily_cap": (0, 4),
    "interstitial_min_gap_sec": (800, 86400),
    "appopen_min_bg_sec": (5, 3600),
    "native_daily_cap": (0, 50),
    "community_sponsored_min_members": (50, 10000000),
    "community_sponsored_daily_cap": (0, 20),
    "offer_notif_daily_cap": (0, 5),
}
AD_BOOLS = ("hero_enabled", "hero_start_muted", "consent_debug_eea",
            "sponsors_enabled", "community_sponsored_enabled",
            "offers_enabled", "offers_premium_notifs",
            # admob
            "admob_real_ids", "admob_personalized", "place_app_open",
            "place_banner", "place_interstitial", "place_rewarded")

# admob: the app's banner-ready list pages and interstitial natural breaks
# (mirrors app/lib/ads/ad_placements.dart). The server can switch each one
# off; it can never add a screen the app does not allow.
# banners-everywhere (owner 26 Oct): one bottom banner on every normal
# Free-user feature screen (mirrors AdPlacements.bannerScreens).
# OWNER ADS FINAL (2 Nov): one source of truth in core/logic/ads.py
from .ads import (BANNER_SCREENS, INTERSTITIAL_MOMENTS,  # noqa: E402
                  LEGACY_INTERSTITIAL_MOMENTS)
AD_LISTS = {"banner_screens": BANNER_SCREENS,
            "interstitial_moments": INTERSTITIAL_MOMENTS}
# one-of settings: the FIRST value is the default; anything else -> it
HOME_NATIVE_SIZES = ("compact", "large")
AD_CHOICES = {"home_native_size": HOME_NATIVE_SIZES}


def norm_ad_choice(key, raw):
    """An ad one-of setting, normalised: unknown / empty -> the default."""
    allowed = AD_CHOICES[key]
    v = str(raw if raw is not None else "").strip().lower()
    return v if v in allowed else allowed[0]


def _norm_ad_list(raw, allowed, fallback):
    """'a, b' / ['a','b'] -> 'a,b' keeping only names the app allows."""
    if raw is None:
        return fallback
    parts = raw if isinstance(raw, (list, tuple)) else str(raw).replace(";", ",").split(",")
    out = []
    for p in parts:
        p = str(p).strip().lower()
        if p in allowed and p not in out:
            out.append(p)
    return ",".join(out)


def _ad_control_norm(raw):
    from .ad_control import normalize as _n
    return _n(raw)


def _norm_ad_rewards(raw, base):
    raw = raw if isinstance(raw, dict) else {}
    out = {
        "ecpm_bdt": max(0.0, min(5000.0, _num(raw.get("ecpm_bdt"), base["ecpm_bdt"]))),
        "revenue_share": max(0.0, min(0.70, _num(raw.get("revenue_share"),
                                                 base["revenue_share"]))),
    }
    for k, (lo, hi) in AD_BOUNDS.items():
        if k == "ecpm_bdt":
            continue
        out[k] = max(lo, min(hi, _int(raw.get(k), base[k])))
    for k in AD_BOOLS:
        out[k] = _bool(raw.get(k), base[k])
    for k, allowed in AD_LISTS.items():
        v = raw.get(k)
        if k == "interstitial_moments" and v is not None:
            names = [str(p).strip().lower()
                     for p in (v if isinstance(v, (list, tuple)) else str(v).split(","))
                     if str(p).strip()]
            # a pre-2-Nov list (photo_saved / task_done only) -> the defaults
            if names and all(n in LEGACY_INTERSTITIAL_MOMENTS for n in names):
                v = None
        out[k] = _norm_ad_list(v, allowed, base[k])
    for k in AD_CHOICES:
        out[k] = norm_ad_choice(k, raw.get(k, base.get(k)))
    return out


def ad_bounds_problems(raw):
    """[] or ["bad_ad_cap"] for a proposed ad_rewards dict (pure)."""
    if raw is None:
        return []
    if not isinstance(raw, dict):
        return ["bad_ad_cap"]
    for k, (lo, hi) in AD_BOUNDS.items():
        if k in raw:
            v = _num(raw.get(k), None)
            if v is None or v < lo or v > hi:
                return ["bad_ad_cap"]
    if "revenue_share" in raw:
        v = _num(raw.get("revenue_share"), None)
        if v is None or v < 0 or v > 0.70:
            return ["bad_ad_cap"]
    return []


def _norm_profit_guard(raw, base):
    raw = raw if isinstance(raw, dict) else {}
    return {
        "spend_cap_pct": max(0.0, min(1.0, _num(raw.get("spend_cap_pct"),
                                                base["spend_cap_pct"]))),
        "approach_pct": max(0.0, min(1.0, _num(raw.get("approach_pct"),
                                               base["approach_pct"]))),
    }


# ---------------------------------------------------------------- v2 helpers

def topup_packs(cfg):
    """The list of purchasable credit packs from config."""
    return _n(cfg)["topup_packs"]


def pack_by_id(pack_id, cfg):
    """One pack dict by id, or None."""
    for p in _n(cfg)["topup_packs"]:
        if p["id"] == pack_id:
            return p
    return None


def storage_quota_bytes(plan_id, cfg):
    """Base storage quota (bytes) for a config-backed plan; 0 if unknown."""
    row = _n(cfg)["plans"].get(plan_id)
    return int(row["storage_bytes"]) if row else 0


def net_fraction(cfg):
    """The fraction of a plan's gross price the business keeps after store cut,
    gateway fee and VAT. BD prices INCLUDE VAT (Google remits it; the fee is
    taken on the VAT-free amount), so: (1 - play_fee - gateway_fee) / (1 + vat).
    Owner 26 Oct: vat 0.15 -> ~0.72 (both fees counted: the worst route)."""
    cfg = _n(cfg)
    keep = (1.0 - cfg["play_fee"] - cfg["gateway_fee"]) / (1.0 + cfg["vat"])
    return max(0.0001, keep)


def net_plan_revenue(plan_id, cfg):
    """NET ৳ a plan actually earns per month = price * net_fraction."""
    cfg = _n(cfg)
    row = cfg["plans"].get(plan_id)
    if not row:
        return 0.0
    return float(row["price"]) * net_fraction(cfg)


def action_credit_floor(action, cfg):
    """Minimum credits an action MUST charge to hold the NET-margin guarantee:
    credit ৳-value >= provider_cost ÷ MARGIN_NET_FLOOR (0.60), expressed in
    credits. provider_cost is USD; converted to ৳ via usd_bdt, divided by
    credit_bdt. Returns ceil(...) credits (0 for an unknown/free action)."""
    cfg = _n(cfg)
    row = cfg["action_costs"].get(action)
    if not row or row["provider_cost"] <= 0:
        return 0
    cost_bdt = row["provider_cost"] * cfg["usd_bdt"]
    need_face_bdt = cost_bdt / cfg["guarantees"]["margin_net_floor"]
    return max(1, int(math.ceil(need_face_bdt / cfg["credit_bdt"])))


# ---------------------------------------------------------------- cost reads

def credit_cost(action, cfg):
    """Credits charged for ONE unit of `action`. Unknown action -> 0 (never
    accidentally charge for something unpriced)."""
    cfg = _n(cfg)
    row = cfg["action_costs"].get(action)
    return int(row["credits"]) if row else 0


def credits_for(action, qty, cfg):
    """Credits for `qty` units of `action` (qty clamped to >= 1)."""
    return credit_cost(action, cfg) * max(1, int(qty or 1))


def recompute_from_provider_cost(action, cfg):
    """AUTO-RE-PRICING helper on the NET basis (Build 2). Given the action's
    provider_cost (USD), return the credit count that holds BOTH:

      * the legacy margin target:  price_bdt = cost_bdt * (1 + margin)
      * the NET-margin guarantee:  credit ৳-value >= cost_bdt / MARGIN_NET_FLOOR

    We take the stricter (larger) of the two so an action can never break the
    60%-NET floor. Pure; >=1 for any priced action, 0 for an unknown one."""
    cfg = _n(cfg)
    row = cfg["action_costs"].get(action)
    if not row or row["provider_cost"] <= 0:
        return 0
    bdt_cost = row["provider_cost"] * cfg["usd_bdt"]
    margin_credits = math.ceil(bdt_cost * (1.0 + cfg["margin"]) / cfg["credit_bdt"])
    net_credits = action_credit_floor(action, cfg)   # the NET-floor minimum
    return max(1, int(margin_credits), int(net_credits))


def recompute_all(cfg):
    """Return a NEW normalized cfg whose every action `credits` is recomputed
    from provider_cost to hold the margin. Used by auto-reprice mode."""
    cfg = _n(cfg)
    out = {k: (dict(v) if isinstance(v, dict) else v) for k, v in cfg.items()}
    out["plans"] = {k: dict(v) for k, v in cfg["plans"].items()}
    out["action_costs"] = {}
    for aid, row in cfg["action_costs"].items():
        new_credits = recompute_from_provider_cost(aid, cfg)
        out["action_costs"][aid] = {"provider_cost": row["provider_cost"],
                                    "credits": new_credits or row["credits"]}
    return out


# ---------------------------------------------------------------- validation

def validate_edit(data):
    """Return a list of problem codes for a proposed config; empty == OK.

    Codes: 'margin_negative', 'margin_below_target', 'price_negative',
    'credits_negative', 'provider_cost_negative', 'bad_credit_basis',
    'unlimited_not_allowed' (a plan edit tried to set unlimited_ai: true),
    'bad_fee' (fees out of [0,1) or summing >=1), 'action_breaks_margin'
    (an action charges fewer credits than the NET-margin floor requires), and
    'pool_exceeds_net' (a plan's monthly included-pool face value > 60% of its
    NET revenue). The last two are the Build-2 NET-margin guarantee."""
    d = data or {}
    problems = []
    margin = _num(d.get("margin"), None)
    if margin is not None:
        if margin < 0:
            problems.append("margin_negative")
        elif margin < DEFAULT_MARGIN:
            problems.append("margin_below_target")
    for pid, raw in (d.get("plans") or {}).items():
        if isinstance(raw, dict):
            # owner decision: nothing is unlimited — refuse an edit that tries
            if _bool(raw.get("unlimited_ai"), False):
                problems.append("unlimited_not_allowed")
            if _num(raw.get("price"), 0) < 0:
                problems.append("price_negative")
            if _num(raw.get("credits"), 0) < 0:
                problems.append("credits_negative")
    for aid, raw in (d.get("action_costs") or {}).items():
        if isinstance(raw, dict):
            if _num(raw.get("provider_cost"), 0) < 0:
                problems.append("provider_cost_negative")
            if _num(raw.get("credits"), 0) < 0:
                problems.append("credits_negative")
    cb = _num(d.get("credit_bdt"), None)
    if cb is not None and cb <= 0:
        problems.append("bad_credit_basis")
    g = d.get("guarantees")
    if g is not None:
        if not isinstance(g, dict):
            problems.append("bad_guarantee")
        else:
            for k, (lo, hi) in GUARANTEE_BOUNDS.items():
                if k in g:
                    v = _num(g.get(k), None)
                    if v is None or v < lo or v > hi:
                        problems.append("bad_guarantee")
    for sect in ("limits", "referral", "vehicle", "retention"):
        sv = d.get(sect)
        if sv is None:
            continue
        if not isinstance(sv, dict):
            problems.append("limit_negative")
            continue
        for k, v in sv.items():
            if isinstance(v, bool):      # p2-money: on/off switches (trial_on_signup)
                continue
            n = _num(v, None)
            if n is None or n < 0:
                problems.append("limit_negative")
    for k in ("probashi_price_usd", "ai_daily_budget_usd", "ai_user_daily_limit"):
        if k in d:
            n = _num(d.get(k), None)
            if n is None or n < 0:
                problems.append("price_negative")
    if "billing" in d:                       # billing-v2 bounds
        problems.extend(_BILL.problems(d.get("billing")))
    if "safe_plans" in d:                    # safeplans bounds
        problems.extend(_SAFE.problems(d.get("safe_plans")))
    if "home_quick_defaults" in d:
        problems.extend(HD.validate(d.get("home_quick_defaults")))
    if "plans_v2" in d:
        problems.extend(_ENT.problems(d.get("plans_v2")))
    if "photo_studio" in d:
        problems.extend(_PS.validate_cfg(d.get("photo_studio")))
    if "ad_rewards" in d:
        problems.extend(ad_bounds_problems(d.get("ad_rewards")))
    for blk in ("chat_vision", "home_hero"):
        if blk in d:
            problems.extend(_CV.validate_cfg(d.get(blk), blk))

    # ---- Build 2: NET fee sanity + per-action margin + pool cap ----
    cfg = normalize(d)              # fills defaults so partial edits still validate
    for fkey in ("play_fee", "gateway_fee", "vat"):
        fv = _num(d.get(fkey), None)
        if fv is not None and (fv < 0 or fv >= 1):
            problems.append("bad_fee")
    # tolerance: 0.6 + 0.3 + 0.1 == 0.9999999999999999 in floats
    if (cfg["play_fee"] + cfg["gateway_fee"] + cfg["vat"]) >= 1.0 - 1e-9:
        problems.append("bad_fee")

    # every priced action's credits must be >= the NET-margin floor
    for aid, row in cfg["action_costs"].items():
        floor = action_credit_floor(aid, cfg)
        if floor and row["credits"] < floor:
            problems.append("action_breaks_margin")
            break

    # a plan's monthly included-pool face value must not exceed 60% of NET rev
    for pid, row in cfg["plans"].items():
        net = net_plan_revenue(pid, cfg)
        pool_face = row["credits"] * cfg["credit_bdt"]
        if net > 0 and pool_face > cfg["guarantees"]["pool_cap_pct_of_net"] * net:
            problems.append("pool_exceeds_net")
            break

    # p1-bizagent: every seller plan must keep the margin target after the
    # gateway fee at worst-case AI cost (all replies used).
    if "seller_agent" in d:
        problems.extend(_BA.validate_cfg(d.get("seller_agent"), cfg))

    # NOTE: annual-plan margins are reported as WARNINGS (margin_warnings),
    # not blocking problems — owner decision pending on the annual discount.
    return list(dict.fromkeys(problems))   # ordered-unique


def margin_warnings(cfg):
    """Non-blocking pricing-check warnings for /admin/pricing. One dict per
    failing plan row: {code, plan, period, ...numbers}. Codes:
      'annual_pool_exceeds_net' — 12 months of included pool face value
          > POOL_CAP_PCT_OF_NET of the yearly NET (after fees + VAT);
      'annual_cost_exceeds_net' — worst-case pool cost + full storage quota
          > MARGIN_NET_FLOOR of the yearly NET;
      'monthly_cost_exceeds_net' — same cost check on a monthly plan.
    Annual rows carry max_safe_discount_pct so the owner sees the fix."""
    out = []
    for row in plan_margin_report(cfg):
        yr = row["period"] == "yr"
        checks = []
        if yr and not row["pool_ok"]:
            checks.append("annual_pool_exceeds_net")
        if not row["cost_ok"]:
            checks.append("annual_cost_exceeds_net" if yr
                          else "monthly_cost_exceeds_net")
        for code in checks:
            w = {"code": code, "plan": row["plan"], "period": row["period"],
                 "price": row["price"], "net": row["net"],
                 "pool_face": row["pool_face"], "pool_cap": row["pool_cap"],
                 "cost": row["cost"], "cost_cap": row["cost_cap"]}
            if yr:
                w["discount_pct"] = row.get("discount_pct")
                w["max_safe_discount_pct"] = row.get("max_safe_discount_pct")
                w["applied_discount_pct"] = row.get("applied_discount_pct")
            out.append(w)
        if (yr and not _fixed_annual(row["plan"], cfg)
                and row.get("discount_pct", 0) > row.get("max_safe_discount_pct", 0)):
            # (an explicit owner annual_price is sold as-is: nothing is clamped)
            # p2-money: the app sells the CLAMPED price; say so to the owner.
            out.append({"code": "annual_discount_clamped", "plan": row["plan"],
                        "period": "yr", "discount_pct": row["discount_pct"],
                        "max_safe_discount_pct": row["max_safe_discount_pct"],
                        "applied_discount_pct": row.get("applied_discount_pct"),
                        "applied_price": row.get("applied_price"),
                        "price": row["price"]})
    # cctvprice: an owner edit of the CCTV cost guards / assumptions that
    # drops any camera tier or add-on below 40 % worst case is flagged here
    try:
        cp = _CCTV.profit_table((cfg or {}).get("cctv_plan"))
        if not cp["ok"]:
            out.append({"code": "cctv_below_40", "plan": "cctv", "period": "mo",
                        "min_pct": cp["min_pct"],
                        "per_camera_cost": cp["per_camera_cost"]})
    except Exception:
        pass
    # cctv-a: the same for the 7-day free trial (per camera brand, the
    # trial's cost carried by the trials that convert) — e.g. a real DoLynk
    # price typed in Owner Admin that the trial cannot carry
    try:
        tr = _CCTV.trial_profit_rows((cfg or {}).get("cctv_plan"))
        if not tr["ok"]:
            out.append({"code": "cctv_trial_below_40", "plan": "cctv", "period": "trial",
                        "below": ["%s:%s" % b for b in tr["below"]],
                        "min_pct": min(r["pct"] for r in tr["rows"])})
    except Exception:
        pass
    # safeplans: an owner edit that drops a safety plan below 40 % worst case
    try:
        sp = _SAFE.profit_table((cfg or {}).get("safe_plans"))
        if not sp["ok"]:
            out.append({"code": "safe_plans_below_40", "plan": ",".join(sp["fails"]),
                        "period": "mo", "min_pct": sp["min_pct"]})
    except Exception:
        pass
    return out


# ---------------------------------------------------------------- plan margins

def annual_price_at(plan_id, cfg, disc):
    """Yearly price (whole ৳) of a plan at `disc` % off 12 months. Pure."""
    cfg = _n(cfg)
    row = cfg["plans"].get(plan_id)
    if not row:
        return 0
    disc = max(0, min(90, int(disc)))
    return int(round(row["price"] * 12 * (100 - disc) / 100.0))


def _fixed_annual(plan_id, cfg):
    """The owner's explicit yearly price for a plan, or 0 (= derive)."""
    row = _n(cfg)["plans"].get(plan_id) or {}
    return int(row.get("annual_price") or 0)


def stored_annual_price(plan_id, cfg):
    """The yearly price at the owner's STORED discount (what the margin report
    checks — may be unsafe; never what we sell). An explicit annual_price is
    the owner's own number and is checked as-is."""
    return _fixed_annual(plan_id, cfg) or annual_price_at(
        plan_id, cfg, _n(cfg)["annual_discount_pct"])


def effective_annual_discount_pct(plan_id, cfg):
    """p2-money: the discount we actually OFFER = the owner's stored discount
    clamped to max_safe_annual_discount_pct. The stored value is never
    changed; Owner Admin shows the warning while it is above the safe max.
    With an explicit annual_price it is that price's real (floored) saving."""
    cfg = _n(cfg)
    fixed = _fixed_annual(plan_id, cfg)
    if fixed:
        full = cfg["plans"][plan_id]["price"] * 12
        return max(0, int(100 * (full - fixed) // full)) if full else 0
    return min(cfg["annual_discount_pct"], max_safe_annual_discount_pct(plan_id, cfg))


def annual_price(plan_id, cfg):
    """Yearly price (whole ৳) we SELL = the owner's explicit annual_price when
    set, else monthly * 12 * (1 - discount), where the discount is ALWAYS
    clamped to the safe-margin maximum (p2-money)."""
    return _fixed_annual(plan_id, cfg) or annual_price_at(
        plan_id, cfg, effective_annual_discount_pct(plan_id, cfg))


def _storage_cost_month(row, cfg):
    gb = float(row.get("storage_bytes", 0) or 0) / GB
    return gb * cfg["storage_cost_bdt_per_gb_month"]


def _margin_row(plan_id, period, price, months, row, cfg):
    net = float(price) * net_fraction(cfg)
    pool_face = row["credits"] * cfg["credit_bdt"] * months
    pool_cap = POOL_CAP_PCT_OF_NET * net
    # worst-case provider cost of the pool: every priced action holds the NET
    # floor, so a credit costs us at most MARGIN_NET_FLOOR of its face value.
    pool_cost = pool_face * MARGIN_NET_FLOOR
    storage_cost = _storage_cost_month(row, cfg) * months
    cost = pool_cost + storage_cost
    cost_cap = MARGIN_NET_FLOOR * net
    paid = price > 0
    return {
        "plan": plan_id, "period": period, "price": price,
        "net": round(net, 2),
        "pool_face": round(pool_face, 2), "pool_cap": round(pool_cap, 2),
        "pool_ok": (not paid) or pool_face <= pool_cap + 1e-9,
        "storage_cost": round(storage_cost, 2),
        "cost": round(cost, 2), "cost_cap": round(cost_cap, 2),
        "cost_ok": (not paid) or cost <= cost_cap + 1e-9,
        "margin_pct": round(100.0 * (1 - cost / net), 1) if net > 0 else None,
    }


def max_safe_annual_discount_pct(plan_id, cfg):
    """Largest whole % annual discount at which `plan_id`'s yearly NET still
    passes both the pool cap and the cost cap. 0 when even 0% fails."""
    cfg = _n(cfg)
    if plan_id not in cfg["plans"]:
        return 0
    for disc in range(90, -1, -1):
        r = _margin_row(plan_id, "yr", annual_price_at(plan_id, cfg, disc), 12,
                        cfg["plans"][plan_id], cfg)
        if r["pool_ok"] and r["cost_ok"]:
            return disc
    return 0


def plan_margin_report(cfg):
    """The admin pricing check: one row per monthly plan and per ANNUAL plan —
    NET revenue (after play/gateway fees + VAT), included-pool face value vs
    the POOL_CAP_PCT_OF_NET cap, and worst-case cost (pool at the
    MARGIN_NET_FLOOR cost ratio + full storage quota) vs MARGIN_NET_FLOOR of
    NET. Annual rows also carry max_safe_discount_pct. Pure."""
    cfg = _n(cfg)
    out = []
    for pid in PLAN_ORDER:
        row = cfg["plans"][pid]
        out.append(_margin_row(pid, "mo", row["price"], 1, row, cfg))
    for pid in ANNUAL_PLANS:
        row = cfg["plans"].get(pid)
        if not row:
            continue
        # the row checks the owner's STORED discount (so the warning stays
        # visible); what is sold is clamped (applied_discount_pct).
        r = _margin_row(pid, "yr", stored_annual_price(pid, cfg), 12, row, cfg)
        r["discount_pct"] = cfg["annual_discount_pct"]
        r["max_safe_discount_pct"] = max_safe_annual_discount_pct(pid, cfg)
        r["applied_discount_pct"] = effective_annual_discount_pct(pid, cfg)
        r["applied_price"] = annual_price(pid, cfg)
        out.append(r)
    return out


# ---------------------------------------------------------------- plans_public

_BN_DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")


def _bn_num(n):
    return str(int(n)).translate(_BN_DIGITS)


def plan_benefits(pid, lang, cfg):
    """Localized benefit lines for a config-backed plan, with every NUMBER
    taken from the live config (never a hardcoded "15 scans" that drifts from
    the real pool). Lines that state a number are rebuilt here; the rest come
    from _PLAN_META."""
    cfg = _n(cfg)
    s = cfg["plans"][pid]
    bn = lang == "bn"
    lines = list(_PLAN_META[pid]["benefits_" + ("bn" if bn else "en")])
    if pid == "free":
        n = s["credits"]
        if n > 0:
            first = (f"প্রতি মাসে {_bn_num(n)} AI ক্রেডিট" if bn
                     else f"{n} AI credits / month")
        else:
            first = ("AI: ক্রেডিট প্যাক কিনে বা বিজ্ঞাপন দেখে" if bn
                     else "AI with credit packs or rewarded ads")
        lines[0] = first
        # famcare (owner 28 Oct): family safety is free on every plan.
        if len(lines) > 2:
            lines[2] = ("পরিবারের নিরাপত্তা সবসময় ফ্রি: ৫ জন পরিবার, SOS, পরিবার ও স্ক্যাম সতর্কতা"
                        if bn else
                        "Family safety always free: 5 family members, SOS, family & scam alerts")
    elif pid in ("premium", "business", "plus", "premium_pro"):
        n = s["credits"]
        lines[0] = (f"প্রতি মাসে {_bn_num(n)} AI ক্রেডিট (স্ক্যান ও সহকারী)" if bn
                    else f"{n} AI credits / month (scans & assistant)")
        msg = _P40.plan_message_line(pid, n, cfg, bn)
        if msg:
            lines[0] = msg
            # the message line already says "+ 10 free quick replies a day":
            # never list it a second time (seen live on Premium Pro, 28 Oct)
            dup = "ফ্রি দ্রুত উত্তর" if bn else "free quick replies"
            if dup in msg:
                lines = [lines[0]] + [x for x in lines[1:] if dup not in x]
        if _BOOK.is_on(cfg):
            # plansprep: 1 credit = 1 Normal or Better answer, Best = 11
            best = n // max(1, _BOOK.level_credit_table(cfg).get("best", 11))
            lines[0] = (f"প্রতি মাসে {_bn_num(n)} AI ক্রেডিট — {_bn_num(n)}টি Normal/Better "
                        f"বা {_bn_num(best)}টি Best উত্তর" if bn else
                        f"{n} AI credits a month — {n} Normal/Better or {best} Best answers")
            lines = [lines[0]] + [x for x in lines[1:]
                                  if ("ফ্রি দ্রুত উত্তর" if bn else "free quick replies") not in x]
    if pid == "premium":
        fam = s["family"]
        if fam > 0:
            lines[2] = (f"{_bn_num(fam)} জন পর্যন্ত কানেক্টেড সার্কেল ও কেয়ারগিভার ড্যাশবোর্ড"
                        if bn else
                        f"Up to {fam}-member Circle & caregiver dashboard")
        else:
            lines.pop(2)
    return lines


def _annual_benefits(lang, cfg):
    """Premium's lines; with the credit model on, the message line counts the
    YEAR's credits (10x monthly), never the monthly plan's number."""
    lines = plan_benefits("premium", lang, cfg)
    if _BOOK.is_on(cfg):
        yearly = _BOOK.annual_credits_total(annual_price("premium", cfg), "premium")
        lines[0] = (f"বছরে {_bn_num(yearly)} AI ক্রেডিট (প্রতি মাসে ভাগ করে)" if lang == "bn"
                    else f"{yearly} AI credits a year (given monthly)")
        return lines
    cm = cfg["credit_model"]
    if cm["enabled"]:
        yearly = cfg["plans"]["premium"]["credits"] * cm["annual_credit_months"]
        msg = _P40.plan_message_line("premium", yearly, cfg, lang == "bn", year=True)
        if msg:
            lines[0] = msg
    return lines


def plan_public(lang, cfg):
    """Build the localized public plans list from config. REPLACES the hard-coded
    Free/Premium/Business entries in core/plans.py. probashi/founder are handled
    by core/plans.py (founder hidden; probashi appended there)."""
    from ..i18n import pick
    cfg = _n(cfg)
    out = []
    order = PLAN_ORDER + tuple(p for p in NEW_PLAN_ORDER if cfg["plans"][p]["price"] > 0)
    for pid in order:
        s = cfg["plans"][pid]
        meta = _PLAN_META[pid]
        entry = {
            "id": pid,
            "name": pick(lang, meta["name_bn"], meta["name_en"]),
            "price": s["price"], "cur": CUR, "period": "mo",
            "desc": pick(lang, meta["desc_bn"], meta["desc_en"]),
            "benefits": plan_benefits(pid, lang, cfg),
            "unlimited_ai": s["unlimited_ai"], "ads": s["ads"],
            "family": s["family"], "credits": s["credits"],
            "storage_bytes": s["storage_bytes"],
        }
        out.append(entry)
    # annual (Premium yearly with discount) — derived, not a separate plan row
    prem = cfg["plans"]["premium"]
    # p2-money: never offer more than the safe-margin discount
    disc = effective_annual_discount_pct("premium", cfg)
    yearly = annual_price("premium", cfg)
    out.append({
        "id": "annual",
        "name": pick(lang, "বার্ষিক (প্রিমিয়াম)", "Annual (Premium)"),
        "price": yearly, "cur": CUR, "period": "yr",
        "desc": pick(lang, f"প্রিমিয়াম — বছরে, {_bn_num(disc)}% সাশ্রয়।",
                     f"Premium — yearly, save {disc}%."),
        "benefits": _annual_benefits(lang, cfg),
        "unlimited_ai": False, "ads": False, "family": prem["family"],
        # the monthly pool every month (pricing-40 enabled: x annual_credit_months/12)
        "credits": (_BOOK.annual_credits_total(yearly, "premium") // 12 if _BOOK.is_on(cfg)
                    else prem["credits"] * cfg["credit_model"]["annual_credit_months"] // 12
                    if cfg["credit_model"]["enabled"] else prem["credits"]),
        "discount_pct": disc,
        "monthly_equiv": round(yearly / 12.0, 2),
    })
    return out


def make_audit_entry(path, old, new, actor, reason, at_iso):
    """Build ONE append-only audit entry for a pricing edit. Caller supplies the
    timestamp + actor; the engine never reads a clock or identity."""
    return {
        "path": path, "old": old, "new": new,
        "actor": actor, "reason": (reason or "").strip(), "at": at_iso,
    }
