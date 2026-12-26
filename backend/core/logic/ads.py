"""
ads.py — PURE helpers for the AdMob client config (slot a6).

No Django, no DB, no network. The view (core/views_ads.py) reads the owner's
AdMob integration + kill-switch flags + PricingConfig ad caps and passes them
in; this module validates the IDs and shapes what the app receives.

Rules the app enforces (mirrored in app/lib/ads/ad_rules.dart and
app/lib/ads/ad_placements.dart, unit-tested there):
  * Free plan only — Premium/Business/annual/founder/probashi/trial see ZERO
    ads (owner 25 Oct: not even an opt-in rewarded ad).
  * Never on SOS, safety, anti-theft, family alerts, calls, chats, chat lock,
    payment, login, onboarding or permission screens — the app uses an
    ALLOWLIST (only listed screens may show an ad; new screens get none).
  * App-open at most once per `appopen_min_gap_sec` (owner 26 Oct: default and
    floor 3 h), max 6/day.
  * The app ships with Google's TEST unit ids. REAL unit ids are sent only
    when the owner turns `admob_real_ids` on (after production launch and
    AdMob app approval). Until then impressions credit nothing and rewarded
    ads are not offered (Google's SSV can only verify real units).
"""
import re

# Google's official, public sample IDs (https://developers.google.com/admob/android/test-ads)
TEST_APP_ID = "ca-app-pub-3940256099942544~3347511713"
TEST_UNITS = {
    "app_open": "ca-app-pub-3940256099942544/9257395921",
    "rewarded": "ca-app-pub-3940256099942544/5224354917",
    "banner": "ca-app-pub-3940256099942544/6300978111",
    "interstitial": "ca-app-pub-3940256099942544/1033173712",
    # h1-home: native advanced (the video sample is .../1044960115)
    "native": "ca-app-pub-3940256099942544/2247696110",
}
TEST_PUBLISHER = "ca-app-pub-3940256099942544"

# admob (owner 25 Oct): Assisto's REAL AdMob app + unit ids. The app id is in
# the APK manifest (required by the SDK and by app-ads.txt); the unit ids are
# served by /ads/config only when `admob_real_ids` is on. A valid set saved in
# Owner Admin -> Integrations -> AdMob overrides these.
OWNER_APP_ID = "ca-app-pub-2506398550427515~5116255919"
OWNER_UNITS = {
    "app_open": "ca-app-pub-2506398550427515/1193237050",
    "rewarded": "ca-app-pub-2506398550427515/2426427676",
    "banner": "ca-app-pub-2506398550427515/4940910375",
    "interstitial": "ca-app-pub-2506398550427515/3547937658",
    "native": "ca-app-pub-2506398550427515/7259951959",
}

_APP_RE = re.compile(r"^ca-app-pub-\d{16}~\d{6,12}$")
# admobump (owner 2 Nov): the Owner Admin -> Integrations -> AdMob
# "Publisher ID" field; app-ads.txt is built ONLY from stored config (never a
# publisher id in git).
_PUBLISHER_RE = re.compile(r"^(?:ca-app-)?(pub-\d{16})$")
TEST_PUBLISHER_ID = "pub-3940256099942544"


def normalize_publisher_id(raw):
    """'pub-XXXXXXXXXXXXXXXX' (16 digits) or '' when invalid. Accepts the
    'ca-app-pub-…' spelling AdMob shows next to app ids; refuses Google's
    public test publisher."""
    m = _PUBLISHER_RE.match(str(raw or "").strip())
    if not m or m.group(1) == TEST_PUBLISHER_ID:
        return ""
    return m.group(1)
_UNIT_RE = re.compile(r"^ca-app-pub-\d{16}/\d{6,12}$")

# integration field -> client unit key
UNIT_FIELDS = {"app_open_unit": "app_open", "rewarded_unit": "rewarded",
               "banner_unit": "banner", "interstitial_unit": "interstitial",
               "native_unit": "native"}

# Screens where an ad must NEVER appear (server copy; the app has the same
# hard list and treats any unknown screen as blocked).
BLOCKED_SCREENS = (
    "sos", "safety", "emergency", "voice_sos", "fall_detect", "journey",
    "lost_stolen", "my_lost_phone", "security",
    "payment", "topup", "checkout", "plans", "payment_ladder",
    "login", "otp", "signup", "reset_password",
    "call", "circle_call", "incoming_call",
    # admob (owner 25 Oct)
    "antitheft", "anti_theft", "family_alert", "alerts", "chat", "chat_lock",
    "vault", "onboarding", "permission", "language_picker",
    # budget-remittance: family money screens
    "remittance", "budget_remittance",
    # banners-everywhere (owner 26 Oct): still never an ad here
    "safe_arrival", "safe_journey", "journey_live", "journey_settings",
    "fall_detection", "antitheft_alarm", "lost_phone", "family_alerts",
    "incoming_call", "in_call", "call_log", "call_history",
    "circle_chat", "group_chat", "chat_conversation", "messenger_chat",
    "chat_vault", "vault_pin", "checkout", "business_plans", "credits_topup",
    "sign_up", "password_reset", "language_pick", "ring_check",
    "account_security", "delete_account", "privacy",
    "train_tracker", "train_chat",
)
# Hard token fence (same idea as AdRules.blockedTokens in the app): a banner
# name containing one of these is dropped even if an owner types it.
BLOCKED_TOKENS = (
    "sos", "safety", "safe", "emergency", "fall_detect", "journey", "lost",
    "security", "theft", "alert", "alarm", "guard", "pay", "topup", "top_up",
    "checkout", "billing", "plans", "purchase", "login", "otp", "signup",
    "sign_up", "register", "password", "onboarding", "welcome", "permission",
    "language_pick", "ring_check", "call", "chat", "messenger", "conversation",
    "lock", "vault", "remit", "account", "delete", "privacy", "pin", "family",
    "location", "track", "kid", "live",
    # OWNER ADS FINAL (2 Nov) never list
    # owner fix 3 Nov (sjalarm): "train" left the fence — train search /
    # detail carry one banner; the train chat stays fenced
    "cctv", "vehicle", "missing", "blood", "train_chat", "destination", "budget",
    "money", "prepaid", "khata", "business", "sales", "invoice", "crm",
    "quran", "ramadan", "calorie", "food", "health", "medicine", "reminder",
    "note", "todo", "task", "school", "child",
    # cctvroles (CCTV Guard V3 L): NO ad on any CCTV screen, whatever its key
    "watchman", "shop_box", "shop_camera", "shop_eod", "installer", "camera",
    "phonecam",
    # ads-nine (REMAINING_WORK P2 #4): Family Care / elder, Care Call, Quran
    # ayah + Shikhi and subscription keys that carried none of the tokens above
    "famcare", "elder", "carecall", "ayah", "shikhi", "subscri", "fall_", "are_you_ok",
)
BANNER_MIN_REFRESH_SEC = 60


def is_blocked_screen(name):
    s = _s(name).lower()
    return not s or s in BLOCKED_SCREENS or any(t in s for t in BLOCKED_TOKENS)

# admob: the only screens an ad may appear on (the app has the same
# allowlist in ad_placements.dart; it can only narrow it from the server's
# banner_screens / interstitial_moments).
NATIVE_SCREENS = ("home",)
APP_OPEN_SCREENS = ("home",)
REWARDED_SCREENS = ("credits", "photo_studio")
# same tuples as core/logic/pricing.py (the owner can only narrow them)
# banners-everywhere (owner 26 Oct): one bottom banner on every normal
# Free-user feature screen (mirrors AdPlacements.bannerScreens).
BANNER_SCREENS = (
    # OWNER ADS FINAL (2 Nov): no ad on money / budget, reminders, notes /
    # tasks, health, CRM, business khata, prepaid meter or Ramadan pages
    "saved_items", "dictionary", "birthdays", "meetings",
    "jobs", "cv_builder", "contract",
    "all_services", "guide", "nearby", "quick_tools", "exam",
    "photo_gallery", "circle_list", "settings",
    # owner fix 3 Nov 02:55: Train Tracker search + detail (live map) only
    "train_search", "train_detail",
    # lpapp (owner 10 Nov PART B): Language Partner home + lists only
    "lp_home", "lp_hub", "lp_life", "lp_vocab",
    "mess_home",  # messv2 (adcontrol registry key): Mess and bachelor V2 screens (never the mess group chat)
)
# OWNER ADS FINAL (2 Nov): interstitials ONLY on the EXIT after a finished
# task — the ONE registry (mirrors AdExitPlacement in ad_placements.dart).
INTERSTITIAL_MOMENTS = (
    "photo_after_save", "scan_after_save", "cv_after_download",
    "lesson_after_finish", "interview_after_feedback", "student_after_practice",
    "article_after_read", "job_after_apply", "plan_after_save",
    "estimate_after_finish", "quick_tool_exit",
    # adcontrol (owner 10 Nov): owner-approved TRANSITION moments
    "exam_after_submit", "finance_after_export", "finance_month_report",
    "mess_month_report",
)
# pre-2-Nov ids (photo_saved / task_done): a stored list made only of these
# means "the defaults" (task_done is on the never list now)
LEGACY_INTERSTITIAL_MOMENTS = ("photo_saved", "task_done")
# adcontrol (owner 10 Nov 03:45, replaces the 2 Nov 800 s / 4 a day): max 1
# per 3 minutes; the daily cap is owner-editable (Owner Admin -> Ad control)
INTERSTITIAL_MIN_GAP_SEC = 180
INTERSTITIAL_MAX_PER_DAY = 12


def _s(v):
    return str(v or "").strip()


def interstitial_placements(stored):
    """The exit placements switched on. None / a pre-2-Nov list made only of
    legacy ids -> every registered placement; else only registered ids
    (anything unknown is dropped — the server can narrow, never add)."""
    if stored is None:
        return list(INTERSTITIAL_MOMENTS)
    parts = stored if isinstance(stored, (list, tuple)) else _s(stored).split(",")
    names = [_s(p).lower() for p in parts if _s(p)]
    if names and all(n in LEGACY_INTERSTITIAL_MOMENTS for n in names):
        return list(INTERSTITIAL_MOMENTS)
    return _csv(names, INTERSTITIAL_MOMENTS)


def is_test_id(v):
    return _s(v).startswith(TEST_PUBLISHER)


def validate_admob_ids(cfg):
    """(ok, detail). App ID + at least one unit must be well-formed REAL ids
    from the same publisher. Test ids are refused (they'd earn nothing)."""
    cfg = cfg or {}
    app_id = _s(cfg.get("app_id"))
    if not _APP_RE.match(app_id):
        return False, "App ID must look like ca-app-pub-XXXXXXXXXXXXXXXX~NNNNNNNNNN"
    if is_test_id(app_id):
        return False, "That is Google's TEST App ID — paste your real one"
    pub = app_id.split("~", 1)[0]
    units = 0
    for field in UNIT_FIELDS:
        v = _s(cfg.get(field))
        if not v:
            continue
        if not _UNIT_RE.match(v):
            return False, "%s must look like ca-app-pub-XXXXXXXXXXXXXXXX/NNNNNNNNNN" % field
        if is_test_id(v):
            return False, "%s is a Google TEST unit — paste your real one" % field
        if v.split("/", 1)[0] != pub:
            return False, "%s is from a different AdMob account than the App ID" % field
        units += 1
    if not units:
        return False, "Add at least one ad unit ID (rewarded or app-open)"
    return True, "IDs look valid — verified on first ad load"


# p2-money: app entry sources after which no app-open ad is ever shown.
BLOCKED_ENTRIES = ("notification", "deeplink", "call", "sos", "share",
                   "widget", "assist")

# h1-home: AdMob asks for >= 60 s between refreshes of one native slot.
HERO_MIN_REFRESH_SEC = 60


def home_native_size(value):
    """The home native card template: "compact" (default) or "large"."""
    v = _s(value).lower()
    return v if v in ("compact", "large") else "compact"


def hero_refresh_sec(value):
    """The home hero native-ad refresh, never faster than AdMob allows."""
    try:
        v = int(value)
    except (TypeError, ValueError):
        v = 90
    return max(HERO_MIN_REFRESH_SEC, min(3600, v))


_PHONE_SPLIT_RE = re.compile(r"[\s,;]+")


def phone_key(raw):
    """The last 10 digits of a BD phone (01XXXXXXXXX / +8801XXXXXXXXX -> the
    same key); '' when it is not a phone."""
    d = "".join(ch for ch in _s(raw) if ch.isdigit())[-10:]
    return d if len(d) == 10 else ""


def ad_test_phones(value):
    """Owner Admin -> Integrations -> AdMob "ad test phones" (comma / space /
    newline separated) -> set of 10-digit keys (max 50)."""
    out = []
    for part in _PHONE_SPLIT_RE.split(_s(value)):
        k = phone_key(part)
        if k and k not in out:
            out.append(k)
    return set(out[:50])


_DEVICE_RE = re.compile(r"^[A-Za-z0-9_-]{8,64}$")


def ump_test_devices(value):
    """Comma/space separated UMP hashed test-device ids -> clean list (max 20)."""
    out = []
    for part in re.split(r"[\s,;]+", _s(value)):
        if _DEVICE_RE.match(part) and part not in out:
            out.append(part)
    return out[:20]


def ump_debug_for(caps, admob_cfg, ump_device=""):
    """tl2: the UMP debug part of /ads/config for ONE device.

    The owner's "Force EEA consent (testing)" switch applies ONLY to the UMP
    test-device ids listed in Integrations -> AdMob (ump_test_devices), and
    only to the device that proves it is one of them by sending its own
    hashed id (?ump_device=, Google's MD5 of the ANDROID_ID, upper-case hex).
      * switch off, or no valid id listed -> no debug, no probe;
      * switch on + ids listed, no ump_device sent -> no debug, but
        consent_debug_probe=true (the app may ask again WITH its hash; a
        real user's hash only ever leaves the phone while testing is on);
      * ump_device listed -> debug EEA with exactly that one id;
      * ump_device NOT listed -> no debug (a real user never gets EEA debug).
    The allow-list itself is never sent to any phone."""
    caps = caps or {}
    listed = (ump_test_devices((admob_cfg or {}).get("ump_test_devices"))
              if caps.get("consent_debug_eea") else [])
    mine = _s(ump_device)
    mine = mine.upper() if _DEVICE_RE.match(mine) else ""
    hit = bool(mine) and mine in {d.upper() for d in listed}
    return {
        "consent_debug_eea": hit,
        "consent_test_devices": [mine] if hit else [],
        "consent_debug_probe": bool(listed) and not mine,
    }


def _csv(value, allowed):
    out = []
    parts = value if isinstance(value, (list, tuple)) else _s(value).split(",")
    for p in parts:
        p = _s(p).lower()
        if p in allowed and p not in out:
            out.append(p)
    return out


def serving_units(caps, admob_cfg=None, admob_working=False, force_test=False):
    """(real, app_id, units) — what the app may load right now.

    real=False (default until the owner turns `admob_real_ids` on): Google's
    public TEST units (any app id may load them). real=True: the owner's
    saved Integrations ids when they validate, else Assisto's OWNER ids.
    admob-connect (owner 17 Nov): `force_test` (the owner's / a tester's
    account) -> always Google's TEST units, so the owner never makes an
    invalid impression or click on his own real ads."""
    caps = caps or {}
    if force_test or not caps.get("admob_real_ids", False):
        return False, "", dict(TEST_UNITS)
    admob_cfg = admob_cfg or {}
    ok, _ = validate_admob_ids(admob_cfg)
    if admob_working and ok:
        units = dict(OWNER_UNITS)
        for field, key in UNIT_FIELDS.items():
            v = _s(admob_cfg.get(field))
            if v:
                units[key] = v
        return True, _s(admob_cfg.get("app_id")), units
    return True, OWNER_APP_ID, dict(OWNER_UNITS)


def client_config(*, plan, paid, admob_cfg, admob_working, flag_rewarded,
                  flag_app_open, ad_caps, hero_refresh=90, ad_control=None,
                  test_ads_only=False, ump_device=""):
    """The /ads/config payload.

    `configured` (= `real_ids`) is True only after the owner turned
    `admob_real_ids` on; until then `units` ARE Google's test units and the
    server credits nothing for an impression. Premium/Business: ads_enabled
    false and every placement off (zero ads)."""
    admob_cfg = admob_cfg or {}
    caps = ad_caps or {}
    paid = bool(paid)
    real, app_id, units = serving_units(caps, admob_cfg, admob_working,
                                        force_test=test_ads_only)
    gap = int(caps.get("appopen_min_gap_sec", 10800) or 0)
    from . import ad_control as AC
    ctl = AC.normalize(ad_control)
    i_gap = int(ctl["caps"]["interstitial_min_gap_sec"])

    def on(key):
        return bool(caps.get(key, True)) and not paid

    app_open_cap = int(caps.get("appopen_daily_cap", 0) or 0)
    inter_cap = min(INTERSTITIAL_MAX_PER_DAY,
                    int(ctl["caps"]["interstitial_daily_cap"]))
    rew_cap = int(caps.get("rewarded_daily_cap", 0) or 0)
    # adcontrol: the owner's per-placement switches (home native, app open)
    hero = (bool(caps.get("hero_enabled", False)) and not paid
            and ctl["placements"]["home"]["on"])
    # banners-everywhere: allowlist first, then the hard never-fence
    banner_screens = [b for b in _csv(caps.get("banner_screens", ",".join(BANNER_SCREENS)),
                                      BANNER_SCREENS) if not is_blocked_screen(b)]
    # adcontrol: the owner's per-placement switches decide (Ad control page)
    # (replaces the old ad_rewards.interstitial_moments list)
    moments = [m for m in AC.moments_on(ad_control) if m in INTERSTITIAL_MOMENTS]
    placements = {
        "app_open": (bool(flag_app_open) and on("place_app_open") and app_open_cap > 0
                     and ctl["placements"]["app_open"]["on"]),
        "native_home": hero,
        "banner": on("place_banner") and bool(banner_screens),
        "interstitial": on("place_interstitial") and inter_cap > 0 and bool(moments),
        # Google's SSV can only verify REAL rewarded units: never offered on
        # test ids (a test ad could never unlock anything — no showpiece).
        "rewarded": bool(flag_rewarded) and on("place_rewarded") and rew_cap > 0 and real,
    }
    return {
        "configured": real,
        "real_ids": real,
        # admob-connect: owner / tester account -> Google TEST ads only
        "test_ads_only": bool(test_ads_only),
        "ads_enabled": not paid,
        "app_id": app_id,
        "units": units,
        "test_app_id": TEST_APP_ID,
        "test_units": dict(TEST_UNITS),
        "plan": plan,
        "paid": paid,
        # personalised ads only when the owner allows it AND UMP consent does
        "personalized": bool(caps.get("admob_personalized", False)) and not paid,
        "placements": placements,
        "rewarded_enabled": placements["rewarded"],
        "app_open_enabled": placements["app_open"],
        "appopen_min_gap_sec": max(10800, gap),
        "appopen_daily_cap": app_open_cap,
        "appopen_min_bg_sec": max(5, min(3600, int(caps.get("appopen_min_bg_sec", 30) or 30))),
        "rewarded_daily_cap": rew_cap,
        "interstitial_min_gap_sec": max(INTERSTITIAL_MIN_GAP_SEC, i_gap),
        "interstitial_daily_cap": inter_cap,
        "banner_screens": banner_screens if placements["banner"] else [],
        # banners-everywhere: the app refreshes a banner no faster than this
        # (AdMob console auto-refresh for the banner unit stays OFF)
        "banner_refresh_sec": BANNER_MIN_REFRESH_SEC,
        "interstitial_moments": moments if placements["interstitial"] else [],
        "native_screens": list(NATIVE_SCREENS) if hero else [],
        "blocked_screens": list(BLOCKED_SCREENS),
        # o2-admin: hero ad slot (Free only); start muted unless owner says not
        "hero_enabled": hero,
        "hero_start_muted": bool(caps.get("hero_start_muted", True)),
        # h1-home: home hero native-ad refresh (admin: pricing home_hero)
        "hero_refresh_sec": hero_refresh_sec(hero_refresh),
        # owner feedback 27 Oct: the home native card shows at most this many
        # impressions a day on the device (the same cap the wallet uses)
        "native_daily_cap": max(0, min(50, int(caps.get("native_daily_cap", 20) or 0))),
        # owner 27 Oct: "compact" (default; unknown -> compact) | "large"
        "home_native_size": home_native_size(caps.get("home_native_size")),
        # l3-ump + tl2 (26 Dec): Google UMP debug knobs (Owner Admin -> Ads),
        # SERVER-SIDE allow-list: EEA debug geography only for a device whose
        # UMP hashed id is listed (see ump_debug_for); every other phone —
        # every real user — gets false and no ids. The list is never echoed.
        **ump_debug_for(caps, admob_cfg, ump_device),
        # p2-money: app-open rules (server re-checks every one in /ads/slot)
        "appopen_start_day": max(1, int(caps.get("appopen_start_day", 2) or 1)),
        "appopen_skip_after_s": max(5, min(15, int(caps.get("appopen_skip_after_s", 5) or 5))),
        "sponsors_enabled": bool(caps.get("sponsors_enabled", True)) and not paid,
        "community_sponsored_enabled": bool(caps.get("community_sponsored_enabled", True))
                                       and not paid,
        "community_sponsored_min_members": int(caps.get("community_sponsored_min_members", 500)
                                               or 500),
        "offers_enabled": bool(caps.get("offers_enabled", True)),
        "offer_notif_daily_cap": int(caps.get("offer_notif_daily_cap", 2) or 0),
        "blocked_entries": list(BLOCKED_ENTRIES),
        # adcontrol (owner 10 Nov): THE per-placement registry state. The app
        # shows an ad only where this says on (safety rows: only when on
        # explicitly; no config = no ad). Paid plans: every row off.
        "control": AC.client_payload(ad_control, paid),
    }


# ------------------------------------------------------------ event logging
# POST /ads/event {placement, format, kind: impression|click|paid, ...}
# exit = Ad impact: the app went to the background right after an
# interstitial closed (aggregate count only)
EVENT_KINDS = ("impression", "click", "paid", "exit")
FORMATS = ("app_open", "native", "banner", "interstitial", "rewarded")
_PLACEMENT_RE = re.compile(r"^[a-z][a-z0-9_]{1,39}$")
_CURRENCY_RE = re.compile(r"^[A-Z]{3}$")
PRECISIONS = ("unknown", "estimated", "publisher_provided", "precise")
# one paid event is ONE impression's value; above this it is not believable
MAX_PAID_MICROS = 50 * 1000000


_EVENT_ID_RE = re.compile(r"^[A-Za-z0-9_-]{8,64}$")


def clean_event_id(v):
    """The app's per-ad-instance id (16 hex chars today) or '' (old builds /
    junk). One loaded SDK ad object = one id: the server counts at most one
    impression, one click and one paid value per id."""
    v = _s(v)
    return v if _EVENT_ID_RE.match(v) else ""


def dedupe_key(user_id, placement, kind, event_id):
    """sha256 of (user, placement, kind, ad instance id) — the server-side
    dedupe key (no readable user or device id is stored)."""
    import hashlib
    raw = "%s|%s|%s|%s" % (user_id, placement, kind, event_id)
    return hashlib.sha256(raw.encode()).hexdigest()


def minute_bucket(now):
    """Old builds send no ad id: their clicks dedupe per placement per minute."""
    return "m" + now.strftime("%Y%m%d%H%M")


def clean_event(d):
    """Validate one client ad event. (event_dict, None) or (None, reason)."""
    d = d if isinstance(d, dict) else {}
    kind = _s(d.get("kind")).lower()
    if kind not in EVENT_KINDS:
        return None, "bad_kind"
    fmt = _s(d.get("format")).lower()
    if fmt not in FORMATS:
        return None, "bad_format"
    placement = _s(d.get("placement")).lower()
    if not _PLACEMENT_RE.match(placement):
        return None, "bad_placement"
    out = {"kind": kind, "format": fmt, "placement": placement,
           "value_micros": 0, "currency": "", "precision": "",
           "event_id": clean_event_id(d.get("ad_event_id"))}
    if kind == "paid":
        try:
            v = int(d.get("value_micros"))
        except (TypeError, ValueError):
            return None, "bad_value"
        if v < 0 or v > MAX_PAID_MICROS:
            return None, "bad_value"
        cur = _s(d.get("currency")).upper()
        if not _CURRENCY_RE.match(cur):
            return None, "bad_currency"
        prec = _s(d.get("precision")).lower()
        out.update(value_micros=v, currency=cur,
                   precision=prec if prec in PRECISIONS else "unknown")
    return out, None


def placement_report(rows):
    """rows: [{placement, format, impressions, clicks, paid_events,
    revenue_micros, currency}] -> per-placement totals, highest revenue first.
    Revenue stays per currency (AdMob reports in the account currency)."""
    by = {}
    exits = {}
    for r in rows or []:
        if (r.get("format") or "") == "exit":
            # Ad impact rows: `impressions` counts "app closed right after"
            pl = r.get("placement") or ""
            exits[pl] = exits.get(pl, 0) + int(r.get("impressions") or 0)
            continue
        key = (r.get("placement") or "", r.get("format") or "")
        a = by.setdefault(key, {"placement": key[0], "format": key[1],
                                "impressions": 0, "clicks": 0, "paid_events": 0,
                                "revenue": {}})
        a["impressions"] += int(r.get("impressions") or 0)
        a["clicks"] += int(r.get("clicks") or 0)
        a["paid_events"] += int(r.get("paid_events") or 0)
        cur = r.get("currency") or ""
        if cur:
            a["revenue"][cur] = a["revenue"].get(cur, 0) + int(r.get("revenue_micros") or 0)
    out = []
    for a in by.values():
        a["revenue_text"] = ", ".join("%s %.2f" % (c, m / 1e6)
                                      for c, m in sorted(a["revenue"].items())) or "—"
        a["ctr_pct"] = (round(100.0 * a["clicks"] / a["impressions"], 2)
                        if a["impressions"] else 0.0)
        a["exits"] = exits.get(a["placement"], 0) if a["format"] == "interstitial" else 0
        a["exit_pct"] = (round(100.0 * min(a["exits"], a["impressions"]) / a["impressions"], 1)
                         if a["impressions"] else 0.0)
        out.append(a)
    out.sort(key=lambda a: (-sum(a["revenue"].values()), -a["impressions"], a["placement"]))
    return out


def ad_impact(report):
    """OWNER ADS FINAL (2 Nov) "Ad impact": EVERY registered interstitial
    exit placement on its own row — impressions, estimated income (Google's
    onPaidEvent values, per currency) and the share of ad views after which
    the app was closed within seconds. `report` = placement_report(...)."""
    by = {r["placement"]: r for r in report or [] if r.get("format") == "interstitial"}
    out = []
    for pid in INTERSTITIAL_MOMENTS:
        r = by.get("interstitial_" + pid) or {}
        out.append({"placement": pid,
                    "impressions": int(r.get("impressions") or 0),
                    "revenue_text": r.get("revenue_text") or "—",
                    "exits": int(r.get("exits") or 0),
                    "exit_pct": float(r.get("exit_pct") or 0.0)})
    return out
