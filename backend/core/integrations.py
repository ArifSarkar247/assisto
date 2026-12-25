"""
Integrations store — the keystone that lets the owner add API keys/accounts
later, one by one, WITHOUT code changes. Credentials are encrypted at rest
(Fernet); raw values are never returned to any client. A feature turns on
automatically when its integration's status becomes 'working'.

Security: owner-only (is_superuser), rate-limited + audit-logged at the view
layer. Fernet key lives in /home/ubuntu/.assisto_secrets.env (chmod 600), never
in git/logs.
"""
import contextvars
import os
import json
import re

from django.utils import timezone

# ---------------------------------------------------------------- encryption
_FERNET = None


def _fernet():
    global _FERNET
    if _FERNET is None:
        from cryptography.fernet import Fernet
        key = os.getenv("INTEGRATIONS_FERNET_KEY")
        if not key:
            raise RuntimeError("INTEGRATIONS_FERNET_KEY missing")
        _FERNET = Fernet(key.encode())
    return _FERNET


def _encrypt(data: dict) -> str:
    return _fernet().encrypt(json.dumps(data).encode()).decode()


def _decrypt(blob: str) -> dict:
    if not blob:
        return {}
    try:
        return json.loads(_fernet().decrypt(blob.encode()).decode())
    except Exception:
        return {}


# ---------------------------------------------------------------- registry
# Each: name, category, unlocks(bn/en), guide(bn/en steps), fields, test
def _f(key, label_bn, label_en, secret=True, write_only=False, choices=None):
    """write_only (qfkeys): a secret the card never shows again — not even its
    last 4 characters ("•••• saved"). choices: the card shows a drop-down
    and only these values are saved."""
    f = {"key": key, "label_bn": label_bn, "label_en": label_en, "secret": secret or write_only}
    if write_only:
        f["write_only"] = True
    if choices:
        f["choices"] = list(choices)
    return f


WRITE_ONLY_MASK = "•••• saved"


def masked_value(f, value):
    """What the owner may see of a saved value (never a write-only secret)."""
    value = str(value or "")
    if not value:
        return ""
    if f.get("write_only"):
        return WRITE_ONLY_MASK
    return "•••• " + value[-4:] if f.get("secret") else value


# Owner "how to connect" docs live in owner_actions/. One shared note maps every
# key → the feature it unlocks; the dashboard deep-links each service to it.
# These are repo-relative anchors so the page can show an honest "read the guide"
# link even when the file isn't web-served.
_DOC = "owner_actions/integrations.md"


REGISTRY = {
    "anthropic": {
        "name": "Anthropic (Claude) AI — main",
        "category": "AI",
        "unlocks_bn": "মূল AI: চ্যাট, সহকারী, এজেন্ট, জটিল কাজ (Owner Admin → AI প্রোভাইডার দেখুন)।",
        "unlocks_en": "Main AI: chat, assistant, agent and complex work (see Owner Admin → AI providers).",
        "guide_bn": ["console.anthropic.com-এ যান → API Keys → Create Key",
                     "Billing-এ ক্রেডিট যোগ করুন", "কি কপি করে নিচে পেস্ট করুন → Test",
                     "দৈনিক খরচের সীমা: Owner Admin → AI প্রোভাইডার"],
        "guide_en": ["Go to console.anthropic.com → API Keys → Create Key",
                     "Add credit under Billing", "Paste the key below → Test",
                     "Daily spend cap: Owner Admin → AI providers"],
        "fields": [_f("api_key", "API Key", "API Key")],
        "test": "test_anthropic",
    },
    "gemini": {
        "name": "Google Gemini AI — cheap tasks",
        "category": "AI",
        "unlocks_bn": "সস্তা ছোট কাজ (শ্রেণিবিন্যাস, ছোট উত্তর, সারাংশ) প্রথমে Gemini-তে; মূল কাজের শেষ ব্যাকআপ। Test পাস না করা পর্যন্ত ব্যবহার হবে না।",
        "unlocks_en": "Cheap small tasks (classify, short replies, summaries) go to Gemini first; last backup for main work. Used only after Test passes.",
        "guide_bn": ["aistudio.google.com → Get API Key", "নিচে পেস্ট → Test"],
        "guide_en": ["aistudio.google.com → Get API Key", "Paste below → Test"],
        "fields": [_f("api_key", "API Key", "API Key")],
        "test": "test_gemini",
    },
    "openai": {
        "name": "OpenAI (backup)",
        "category": "AI",
        "unlocks_bn": "ব্যাকআপ AI: Anthropic বা Gemini বন্ধ/ধীর/সীমায় থাকলে। Test পাস না করা পর্যন্ত ব্যবহার হবে না।",
        "unlocks_en": "Backup AI when Anthropic or Gemini is down, slow or capped. Used only after Test passes.",
        "guide_bn": ["platform.openai.com → API keys → Create", "পেস্ট → Test"],
        "guide_en": ["platform.openai.com → API keys → Create", "Paste → Test"],
        "fields": [_f("api_key", "API Key", "API Key")],
        "test": "test_openai",
    },
    "firebase": {
        "name": "Firebase (push notifications)",
        "category": "Messaging",
        "unlocks_bn": "ক্রস-ডিভাইস push (ওষুধ মিস→সন্তানকে, ফ্যামিলি শেয়ার)।",
        "unlocks_en": "Cross-device push (missed medicine → child, family share).",
        "guide_bn": ["Firebase Console → নতুন প্রজেক্ট → Android অ্যাপ (package com.assisto.assisto)",
                     "google-services.json ডাউনলোড", "Service account JSON তৈরি করুন",
                     "দুটো JSON নিচে পেস্ট করুন → Test"],
        "guide_en": ["Firebase Console → new project → Android app (com.assisto.assisto)",
                     "Download google-services.json", "Create a service-account JSON",
                     "Paste both JSONs below → Test"],
        "fields": [_f("google_services_json", "google-services.json", "google-services.json"),
                   _f("service_account_json", "Service account JSON", "Service account JSON")],
        "test": None,
    },
    "google_places": {
        "name": "Google Places / Maps",
        "category": "Location",
        "unlocks_bn": "কাছে রেস্টুরেন্ট/ফার্মেসি/ATM/হাসপাতাল; ম্যাপ নেভিগেশন।",
        "unlocks_en": "Nearby restaurants/pharmacy/ATM/hospital; map navigation.",
        "guide_bn": ["console.cloud.google.com → APIs: Places API + Maps SDK চালু",
                     "Credentials → API key তৈরি (Bangladesh-এ ভালো কাজ করে)", "পেস্ট → Test"],
        "guide_en": ["console.cloud.google.com → enable Places API + Maps SDK",
                     "Credentials → create API key (best for Bangladesh)", "Paste → Test"],
        "fields": [_f("api_key", "API Key", "API Key")],
        "test": "test_google_places",
    },
    # ---- mapscost ---- server key (never sent to phones) + the Android key
    "google_maps_server": {
        "name": "Google Maps — server key (Geocoding, Places New, Routes)",
        "category": "Location",
        "unlocks_bn": "ঠিকানা (ফোনে না পেলে), জায়গা খোঁজা, রাস্তায় সময় — শুধু আমাদের সার্ভার থেকে, দৈনিক সীমার ভেতরে (Owner Admin → Maps usage)। ফোনে কখনো যায় না।",
        "unlocks_en": "Address (when the phone has none), place search, road time — only from our server, inside the daily caps (Owner Admin → Maps usage). Never sent to phones.",
        "guide_bn": ["console.cloud.google.com → প্রজেক্ট assisto-play → APIs: Geocoding API, Places API (New), Routes API চালু",
                     "Credentials → Create credentials → API key → নাম 'assisto-server'",
                     "Application restrictions: IP addresses → আমাদের সার্ভারের IP",
                     "API restrictions: শুধু Geocoding API, Places API (New), Routes API",
                     "কি নিচে পেস্ট → Test (একটি ফ্রি-সীমার ভেতরের কল)"],
        "guide_en": ["console.cloud.google.com → project assisto-play → enable Geocoding API, Places API (New), Routes API",
                     "Credentials → Create credentials → API key → name it 'assisto-server'",
                     "Application restrictions: IP addresses → our server IP",
                     "API restrictions: only Geocoding API, Places API (New), Routes API",
                     "Paste the key below → Test (one call inside the free cap)"],
        "fields": [_f("api_key", "Server API Key", "Server API Key")],
        "test": "test_google_maps_server",
    },
    "google_maps_android": {
        "name": "Google Maps — Android key (Maps SDK, map display)",
        "category": "Location",
        "unlocks_bn": "অ্যাপের ভেতরে আসল ম্যাপ (Maps SDK, ফ্রি)। এই কি APK-তে বিল্ডের সময় ঢোকে (GitHub secret MAPS_ANDROID_KEY) — এখানে রাখা শুধু রেকর্ড; সার্ভার এটা কখনো ফোনে পাঠায় না।",
        "unlocks_en": "The real map inside the app (Maps SDK, free). This key goes into the APK at build time (GitHub secret MAPS_ANDROID_KEY) — kept here only as the record; the server never sends it to phones.",
        "guide_bn": ["Credentials → Create credentials → API key → নাম 'assisto-android'",
                     "Application restrictions: Android apps → Add → package com.assisto.assisto + SHA-1 (দুটোই যোগ করুন: Play App signing key-এর SHA-1 আর upload/ওয়েবসাইট APK কি-এর SHA-1)",
                     "API restrictions: শুধু Maps SDK for Android",
                     "কি নিচে পেস্ট করুন + GitHub → Settings → Secrets → MAPS_ANDROID_KEY-এ একই কি"],
        "guide_en": ["Credentials → Create credentials → API key → name it 'assisto-android'",
                     "Application restrictions: Android apps → Add → package com.assisto.assisto + SHA-1 (add both: the Play App signing key SHA-1 and the upload / website APK key SHA-1)",
                     "API restrictions: only Maps SDK for Android",
                     "Paste the key below + the same key in GitHub → Settings → Secrets → MAPS_ANDROID_KEY"],
        "fields": [_f("api_key", "Android API Key", "Android API Key")],
        "test": None,
    },
    # ---- /mapscost ----
    "spotify": {
        "name": "Spotify (new releases)",
        "category": "Media",
        "unlocks_bn": "প্রিয় শিল্পীর নতুন গান; গান চালানোর deep-link।",
        "unlocks_en": "Favourite-artist new releases; play deep-links.",
        "guide_bn": ["developer.spotify.com → Dashboard → Create app",
                     "Client ID + Client Secret কপি → পেস্ট → Test"],
        "guide_en": ["developer.spotify.com → Dashboard → Create app",
                     "Copy Client ID + Secret → paste → Test"],
        "fields": [_f("client_id", "Client ID", "Client ID", secret=False),
                   _f("client_secret", "Client Secret", "Client Secret")],
        "test": "test_spotify",
    },
    "youtube": {
        "name": "YouTube Data (optional)",
        "category": "Media",
        "unlocks_bn": "ভয়েসে “অমুকের অমুক গান চালাও” বললে ইউটিউবে সরাসরি গানটি চালু (key ছাড়া শুধু সার্চ ফল খোলে); প্রিয় শিল্পীর চ্যানেল watch।",
        "unlocks_en": "Voice “play <song> by <artist>” opens the exact YouTube video playing (without a key only search results open); artist channel watch.",
        "guide_bn": ["Google Cloud → YouTube Data API v3 চালু → API key", "key-টি শুধু YouTube Data API-তে সীমিত (restrict) করুন",
                     "পেস্ট → Test", "ফ্রি কোটা: দিনে ১০,০০০ ইউনিট; একটি সার্চ = ১০০ ইউনিট (≈১০০ সার্চ/দিন)"],
        "guide_en": ["Google Cloud → enable YouTube Data API v3 → API key", "Restrict the key to YouTube Data API",
                     "Paste → Test", "Free quota: 10,000 units/day; one search = 100 units (~100 searches/day)"],
        "fields": [_f("api_key", "API Key", "API Key")],
        "test": "test_youtube",
    },
    "admob": {
        "name": "Google AdMob",
        "category": "Monetization",
        "unlocks_bn": "non-personalized বিজ্ঞাপন + rewarded ad (১ extra স্ক্যান)। কখনো ভল্ট/হেলথ/ফ্যামিলি/ইমার্জেন্সি/পেমেন্ট স্ক্রিনে নয়।",
        "unlocks_en": "Non-personalized ads + rewarded ad (1 extra scan). Never on vault/health/family/emergency/payment screens.",
        "guide_bn": ["admob.google.com → অ্যাপ যোগ → Ad units (banner + rewarded)",
                     "App ID + unit IDs পেস্ট → Save"],
        "guide_en": ["admob.google.com → add app → Ad units (banner + rewarded)",
                     "Paste App ID + unit IDs → Save"],
        "fields": [_f("app_id", "AdMob App ID", "AdMob App ID", secret=False),
                   _f("banner_unit", "Banner unit ID", "Banner unit ID", secret=False),
                   _f("rewarded_unit", "Rewarded unit ID", "Rewarded unit ID", secret=False),
                   _f("app_open_unit", "App-open unit ID", "App-open unit ID", secret=False),
                   # ps1-photo: Photo Studio entry interstitial + SSV key note
                   _f("interstitial_unit", "Interstitial unit ID", "Interstitial unit ID", secret=False),
                   # h1-home: the home hero NATIVE ad (image or video, free plan only)
                   _f("native_unit", "Native unit ID (হোম হিরো)", "Native unit ID (home hero)", secret=False),
                   # l1-launch: lifeassisto.com/app-ads.txt (optional — derived from the App ID when blank)
                   _f("publisher_id", "Publisher ID (app-ads.txt, যেমন pub-XXXXXXXXXXXXXXXX)", "Publisher ID (app-ads.txt, e.g. pub-XXXXXXXXXXXXXXXX)", secret=False),
                   # l3-ump: hashed device ids from logcat ("Use new ConsentDebugSettings
                   # .Builder().addTestDeviceHashedId(...)") — testing only
                   # adcontrol (owner 10 Nov part F): mediation partners' own
                   # app-ads.txt lines (Meta Audience Network, AppLovin), one per line
                   _f("app_ads_extra", "app-ads.txt অতিরিক্ত লাইন (Meta / AppLovin; প্রতি লাইনে একটি বা ; দিয়ে আলাদা)", "app-ads.txt extra lines (Meta / AppLovin; one per line or separated by ;)", secret=False),
                   _f("ump_test_devices", "UMP টেস্ট ডিভাইস আইডি (কমা দিয়ে, শুধু পরীক্ষা)", "UMP test device IDs (comma-separated, testing only)", secret=False),
                   # admob-connect (owner 17 Nov): these accounts (and the
                   # owner/staff) always get Google TEST ads — no invalid clicks
                   _f("ad_test_phones", "শুধু টেস্ট বিজ্ঞাপন পাবে এমন ফোন নম্বর (টেস্টার; কমা দিয়ে)", "Phones that only ever get TEST ads (testers; comma-separated)", secret=False)],
        "test": "test_admob",
    },
    # pay1: Google Play Billing — server verification + RTDN (core/payments/play.py)
    "play_billing": {
        "name": "Google Play Billing",
        "category": "Monetization",
        "unlocks_bn": "Play স্টোর বিল্ডে Premium/Business সাবস্ক্রিপশন ও ক্রেডিট প্যাক কেনা (সার্ভারে যাচাই + RTDN)।",
        "unlocks_en": "Premium/Business subscriptions and credit packs in the Play build (server-verified + RTDN).",
        "guide_bn": ["Play Console → Monetize → Subscriptions: assisto_premium ও assisto_business (base plan: monthly, annual); In-app products: credits_p20, credits_p50, credits_p100, credits_p200",
                     "Google Cloud → Service account → JSON key; Play Console → Users and permissions → সেই ইমেইলকে Financial data + Manage orders অনুমতি দিন",
                     "Pub/Sub topic তৈরি → Play Console → Monetization setup → RTDN topic দিন; push subscription URL: https://api.lifeassisto.com/api/v1/payments/play/rtdn (authentication চালু)",
                     "নিচে JSON, package name, push audience, push service-account ইমেইল পেস্ট করুন → Save → Test",
                     "বিস্তারিত: owner_actions/PAYMENTS_SETUP.md"],
        "guide_en": ["Play Console → Monetize → Subscriptions: assisto_premium and assisto_business (base plans monthly, annual); In-app products: credits_p20, credits_p50, credits_p100, credits_p200",
                     "Google Cloud → service account → JSON key; Play Console → Users and permissions → give that email Financial data + Manage orders",
                     "Create a Pub/Sub topic → Play Console → Monetization setup → RTDN topic; push subscription URL https://api.lifeassisto.com/api/v1/payments/play/rtdn (enable authentication)",
                     "Paste the JSON, package name, push audience and push service-account email below → Save → Test",
                     "Details: owner_actions/PAYMENTS_SETUP.md"],
        "fields": [_f("service_account_json", "Service account JSON", "Service account JSON"),
                   _f("package_name", "প্যাকেজ নাম (com.assisto.assisto)", "Package name (com.assisto.assisto)", secret=False),
                   _f("rtdn_audience", "RTDN push audience", "RTDN push audience", secret=False),
                   _f("rtdn_sa_email", "RTDN push service-account ইমেইল", "RTDN push service-account email", secret=False),
                   _f("rtdn_token", "RTDN গোপন টোকেন (ঐচ্ছিক, ?token=)", "RTDN shared token (optional, ?token=)")],
        "test": "test_play_billing",
    },
    # playaudit2: Android App Links — lifeassisto.com/.well-known/assetlinks.json
    # (web.views.assetlinks). Play re-signs the app with the Play APP SIGNING
    # key, so its SHA-256 (not the upload key's) must be listed, or /photo/app,
    # /i/, /ch/, /cm/ links open the browser instead of the app. Public value.
    "android_app_links": {
        "name": "Android App Links (assetlinks.json)",
        "category": "Monetization",
        "unlocks_bn": "lifeassisto.com/ch/…, /cm/…, /i/…, /photo/app লিংক সরাসরি অ্যাপে খোলে (ব্রাউজারে নয়)।",
        "unlocks_en": "lifeassisto.com/ch/…, /cm/…, /i/…, /photo/app links open straight in the app (not the browser).",
        "guide_bn": ["Play Console → Assisto → Test and release → Setup → App signing",
                     "\"App signing key certificate\"-এর SHA-256 কপি করুন (Upload key-এরটা নয়) → নিচে পেস্ট → Save → Test",
                     "ওয়েবসাইট APK-র কী-ও রাখতে চাইলে কমা দিয়ে দুটো দিন"],
        "guide_en": ["Play Console → Assisto → Test and release → Setup → App signing",
                     "Copy the SHA-256 of the \"App signing key certificate\" (not the upload key) → paste below → Save → Test",
                     "To keep the website APK key too, give both, comma-separated"],
        "fields": [_f("sha256_fingerprints", "SHA-256 (কমা দিয়ে একাধিক)", "SHA-256 fingerprints (comma-separated)", secret=False)],
        "test": "test_android_app_links",
    },
    # pay1: EPS (Easy Payment System) hosted checkout — bKash / Nagad / cards
    "eps": {
        "name": "EPS payment gateway (bKash / Nagad / Card)",
        "category": "Payment",
        "unlocks_bn": "ওয়েবসাইট APK ও lifeassisto.com/premium-এ bKash/Nagad/কার্ডে Premium, Business ও ক্রেডিট কেনা।",
        "unlocks_en": "Premium, Business and credits via bKash/Nagad/card on the website APK and lifeassisto.com/premium.",
        "guide_bn": ["EPS মার্চেন্ট প্যানেল থেকে Merchant ID, Store ID, Username, Password, Hash Key নিন",
                     "প্রথমে mode = sandbox রাখুন, পরীক্ষা শেষে live লিখুন",
                     "EPS-কে এই URL গুলো দিন: Success/Fail/Cancel https://lifeassisto.com/pay/return , IPN https://api.lifeassisto.com/api/v1/payments/gateway/ipn",
                     "IPN key EPS দিলে সেটিও পেস্ট করুন → Save → Test",
                     "বিস্তারিত: owner_actions/PAYMENTS_SETUP.md"],
        "guide_en": ["From the EPS merchant panel: Merchant ID, Store ID, Username, Password, Hash Key",
                     "Keep mode = sandbox first; type live after testing",
                     "Give EPS these URLs: Success/Fail/Cancel https://lifeassisto.com/pay/return , IPN https://api.lifeassisto.com/api/v1/payments/gateway/ipn",
                     "Paste the IPN key if EPS gives one → Save → Test",
                     "Details: owner_actions/PAYMENTS_SETUP.md"],
        "fields": [_f("merchant_id", "Merchant ID", "Merchant ID", secret=False),
                   _f("store_id", "Store ID", "Store ID", secret=False),
                   _f("username", "Username", "Username", secret=False),
                   _f("password", "Password", "Password"),
                   _f("hash_key", "Hash Key", "Hash Key"),
                   _f("ipn_key", "IPN key (ঐচ্ছিক)", "IPN key (optional)"),
                   _f("mode", "মোড: sandbox / live", "Mode: sandbox / live", secret=False)],
        "test": "test_eps",
    },
    "bkash": {
        "name": "bKash Payment",
        "category": "Payment",
        "unlocks_bn": "বিল pay, সাবস্ক্রিপশন, ক্রেডিট টপ-আপ (bKash)।",
        "unlocks_en": "Bill pay, subscription, credit top-up (bKash).",
        "guide_bn": ["bKash merchant চুক্তি → API credentials",
                     "App key/secret + username/password পেস্ট → Test"],
        "guide_en": ["bKash merchant agreement → API credentials",
                     "Paste app key/secret + username/password → Test"],
        "fields": [_f("app_key", "App Key", "App Key"), _f("app_secret", "App Secret", "App Secret"),
                   _f("username", "Username", "Username", secret=False), _f("password", "Password", "Password")],
        "test": None,
    },
    "nagad": {"name": "Nagad Payment", "category": "Payment",
              "unlocks_bn": "বিল/সাবস্ক্রিপশন/টপ-আপ (Nagad)।", "unlocks_en": "Pay/subscribe/top-up (Nagad).",
              "guide_bn": ["Nagad merchant → API credentials → পেস্ট → Save"],
              "guide_en": ["Nagad merchant → API credentials → paste → Save"],
              "fields": [_f("merchant_id", "Merchant ID", "Merchant ID", secret=False), _f("public_key", "Public Key", "Public Key"), _f("private_key", "Private Key", "Private Key")],
              "test": None},
    "sslcommerz": {"name": "SSLCommerz", "category": "Payment",
                   "unlocks_bn": "কার্ড/MFS পেমেন্ট গেটওয়ে।", "unlocks_en": "Card/MFS payment gateway.",
                   "guide_bn": ["sslcommerz.com merchant → Store ID + Password → পেস্ট → Save"],
                   "guide_en": ["sslcommerz.com merchant → Store ID + Password → paste → Save"],
                   "fields": [_f("store_id", "Store ID", "Store ID", secret=False), _f("store_pass", "Store Password", "Store Password")],
                   "test": None},
    "ekpay": {"name": "ekPay", "category": "Payment",
              "unlocks_bn": "সরকারি/ইউটিলিটি বিল পেমেন্ট।", "unlocks_en": "Govt/utility bill payment.",
              "guide_bn": ["ekPay merchant → credentials → পেস্ট → Save"],
              "guide_en": ["ekPay merchant → credentials → paste → Save"],
              "fields": [_f("merchant_id", "Merchant ID", "Merchant ID", secret=False), _f("api_key", "API Key", "API Key")],
              "test": None},
    # o1-otp: config-driven HTTP adapter (core/sms_gateway.py) — one entry
    # covers SSL Wireless / BulkSMSBD / Alpha SMS / MiM SMS / Infobip / custom.
    # smsotp: one entry PER common gateway with exactly the fields its public
    # API needs (core/sms_gateway.GATEWAYS). Every entry: "Send test SMS" to a
    # number the owner types; CONNECTED only after a real test passes.
    # Primary / secondary + per-purpose caps: Owner Admin → Pricing → sms.
    "sms_ssl_wireless": {
        "name": "SMS — SSL Wireless (ISMS)", "category": "Messaging",
        "unlocks_bn": "SMS OTP, ফোন যাচাই, খাতার বাকি-রিমাইন্ডার (তাগাদা), সেফটি SMS।",
        "unlocks_en": "SMS OTP, phone verify, ledger due reminders (tagada), safety SMS.",
        "guide_bn": ["SSL Wireless ISMS প্যানেল (smsplus.sslwireless.com) → API Token ও SID কপি করুন",
                     "নিচে পেস্ট → Save → একটি নম্বর লিখে 'Send test SMS'",
                     "বিস্তারিত: owner_actions/SMS_EMAIL_SETUP_BN.md"],
        "guide_en": ["SSL Wireless ISMS panel (smsplus.sslwireless.com) → copy API Token and SID",
                     "Paste below → Save → type a number → Send test SMS",
                     "Details: owner_actions/SMS_EMAIL_SETUP_BN.md"],
        "fields": [_f("api_token", "API Token", "API Token"),
                   _f("sid", "SID (মাস্কিং/নন-মাস্কিং)", "SID (masking/non-masking)", secret=False),
                   _f("api_base", "API base (ঐচ্ছিক, ডিফল্ট smsplus.sslwireless.com)", "API base (optional, default smsplus.sslwireless.com)", secret=False),
                   _f("cost_per_segment_bdt", "প্রতি SMS-অংশের খরচ (৳)", "Cost per SMS segment (BDT)", secret=False)],
        "test": "test_sms_gateway"},
    "sms_bulksmsbd": {
        "name": "SMS — BulkSMSBD", "category": "Messaging",
        "unlocks_bn": "SMS OTP, ফোন যাচাই, খাতার বাকি-রিমাইন্ডার (তাগাদা), সেফটি SMS।",
        "unlocks_en": "SMS OTP, phone verify, ledger due reminders (tagada), safety SMS.",
        "guide_bn": ["bulksmsbd.net ড্যাশবোর্ড → Developer API → API Key কপি; Sender ID (অনুমোদিত)",
                     "নিচে পেস্ট → Save → একটি নম্বর লিখে 'Send test SMS'",
                     "বিস্তারিত: owner_actions/SMS_EMAIL_SETUP_BN.md"],
        "guide_en": ["bulksmsbd.net dashboard → Developer API → copy the API key; approved Sender ID",
                     "Paste below → Save → type a number → Send test SMS",
                     "Details: owner_actions/SMS_EMAIL_SETUP_BN.md"],
        "fields": [_f("api_key", "API Key", "API Key"),
                   _f("senderid", "Sender ID", "Sender ID", secret=False),
                   _f("api_url", "API URL (ঐচ্ছিক)", "API URL (optional)", secret=False),
                   _f("cost_per_segment_bdt", "প্রতি SMS-অংশের খরচ (৳)", "Cost per SMS segment (BDT)", secret=False)],
        "test": "test_sms_gateway"},
    "sms_alpha": {
        "name": "SMS — Alpha SMS (sms.net.bd)", "category": "Messaging",
        "unlocks_bn": "SMS OTP, ফোন যাচাই, খাতার বাকি-রিমাইন্ডার (তাগাদা), সেফটি SMS।",
        "unlocks_en": "SMS OTP, phone verify, ledger due reminders (tagada), safety SMS.",
        "guide_bn": ["sms.net.bd প্যানেল → API → API Key কপি; Sender ID (অনুমোদিত হলে, ঐচ্ছিক)",
                     "নিচে পেস্ট → Save → একটি নম্বর লিখে 'Send test SMS'",
                     "বিস্তারিত: owner_actions/SMS_EMAIL_SETUP_BN.md"],
        "guide_en": ["sms.net.bd panel → API → copy the API key; Sender ID (only if approved, optional)",
                     "Paste below → Save → type a number → Send test SMS",
                     "Details: owner_actions/SMS_EMAIL_SETUP_BN.md"],
        "fields": [_f("api_key", "API Key", "API Key"),
                   _f("sender_id", "Sender ID (ঐচ্ছিক)", "Sender ID (optional)", secret=False),
                   _f("cost_per_segment_bdt", "প্রতি SMS-অংশের খরচ (৳)", "Cost per SMS segment (BDT)", secret=False)],
        "test": "test_sms_gateway"},
    "sms_infobip": {
        "name": "SMS — Infobip", "category": "Messaging",
        "unlocks_bn": "SMS OTP, ফোন যাচাই, খাতার বাকি-রিমাইন্ডার (তাগাদা), সেফটি SMS।",
        "unlocks_en": "SMS OTP, phone verify, ledger due reminders (tagada), safety SMS.",
        "guide_bn": ["portal.infobip.com → হোমপেজে আপনার Base URL (xxxxx.api.infobip.com) ও API Key",
                     "Sender: অনুমোদিত alphanumeric নাম বা নম্বর",
                     "নিচে পেস্ট → Save → একটি নম্বর লিখে 'Send test SMS'"],
        "guide_en": ["portal.infobip.com → your Base URL (xxxxx.api.infobip.com) and API key on the homepage",
                     "Sender: an approved alphanumeric name or number",
                     "Paste below → Save → type a number → Send test SMS"],
        "fields": [_f("base_url", "Base URL (xxxxx.api.infobip.com)", "Base URL (xxxxx.api.infobip.com)", secret=False),
                   _f("api_key", "API Key", "API Key"),
                   _f("sender", "Sender", "Sender", secret=False),
                   _f("cost_per_segment_bdt", "প্রতি SMS-অংশের খরচ (৳)", "Cost per SMS segment (BDT)", secret=False)],
        "test": "test_sms_gateway"},
    "sms_twilio": {
        "name": "SMS — Twilio (international fallback)", "category": "Messaging",
        "unlocks_bn": "আন্তর্জাতিক ব্যাকআপ SMS গেটওয়ে (দেশি গেটওয়ে বন্ধ হলে)।",
        "unlocks_en": "International backup SMS gateway (when the local gateway is down).",
        "guide_bn": ["console.twilio.com → Account Info: Account SID ও Auth Token",
                     "From: SMS-সক্ষম Twilio নম্বর (+1…) বা Messaging Service SID (MG…)",
                     "নিচে পেস্ট → Save → একটি নম্বর লিখে 'Send test SMS'"],
        "guide_en": ["console.twilio.com → Account Info: Account SID and Auth Token",
                     "From: an SMS-capable Twilio number (+1…) or a Messaging Service SID (MG…)",
                     "Paste below → Save → type a number → Send test SMS"],
        "fields": [_f("account_sid", "Account SID", "Account SID", secret=False),
                   _f("auth_token", "Auth Token", "Auth Token"),
                   _f("from_number", "From (নম্বর বা MG…)", "From (number or MG…)", secret=False),
                   _f("cost_per_segment_bdt", "প্রতি SMS-অংশের খরচ (৳)", "Cost per SMS segment (BDT)", secret=False)],
        "test": "test_sms_gateway"},
    # smsotp: company email (OTP backup). Pluggable sender (core/email_sender);
    # Amazon SES can replace SMTP later without touching OTP code.
    "smtp_email": {
        "name": "Email — SMTP (Gmail) for OTP backup", "category": "Email",
        "unlocks_bn": "ইমেইলে লগইন/যাচাই কোড (SMS ব্যর্থ হলে বা ব্যবহারকারী চাইলে)।",
        "unlocks_en": "Login / verify codes by email (when SMS fails or the user chooses email).",
        "guide_bn": ["assistoaiagent@gmail.com-এ 2-Step Verification চালু করুন",
                     "myaccount.google.com/apppasswords → নাম 'Assisto' → ১৬ অক্ষরের App password কপি",
                     "Host smtp.gmail.com, Port 587, Username assistoaiagent@gmail.com, App password পেস্ট → Save",
                     "একটি ইমেইল লিখে 'Send test email' চাপুন",
                     "বিস্তারিত: owner_actions/SMS_EMAIL_SETUP_BN.md"],
        "guide_en": ["Turn on 2-Step Verification for assistoaiagent@gmail.com",
                     "myaccount.google.com/apppasswords → name it 'Assisto' → copy the 16-character app password",
                     "Host smtp.gmail.com, port 587, username assistoaiagent@gmail.com, paste the app password → Save",
                     "Type an email address and press Send test email",
                     "Details: owner_actions/SMS_EMAIL_SETUP_BN.md"],
        "fields": [_f("host", "SMTP host (smtp.gmail.com)", "SMTP host (smtp.gmail.com)", secret=False),
                   _f("port", "Port (587 STARTTLS)", "Port (587 STARTTLS)", secret=False),
                   _f("username", "ইউজারনেম (assistoaiagent@gmail.com)", "Username (assistoaiagent@gmail.com)", secret=False),
                   _f("app_password", "App password (১৬ অক্ষর)", "App password (16 characters)"),
                   _f("from_name", "প্রেরকের নাম (Assisto)", "From name (Assisto)", secret=False),
                   _f("from_email", "প্রেরকের ইমেইল (ঐচ্ছিক, ডিফল্ট ইউজারনেম)", "From email (optional, defaults to username)", secret=False)],
        "test": "test_smtp_email"},
    "sms": {"name": "SMS — Generic HTTP gateway (any BD gateway / advanced)", "category": "Messaging",
            "unlocks_bn": "OTP সাইন-আপ/লগইন, পাসওয়ার্ড রিসেট, অ্যাকাউন্ট ডিলিট ও সেকশন-৮ নিশ্চিতকরণ।",
            "unlocks_en": "OTP sign-up/login, password reset, account-delete and Section-8 confirmation.",
            "guide_bn": ["অন্য যেকোনো গেটওয়ে: API URL-এ {to} {text} {sender} {api_key} বসিয়ে টেমপ্লেট দিন, মেথড GET/POST, সফলতা regex",
                         "প্রোভাইডার লিখুন: ssl_wireless / bulksmsbd / alpha_sms / mim_sms / infobip / custom",
                         "API Key ও Sender ID (BTRC অনুমোদিত মাস্কিং নাম বা নন-মাস্কিং নম্বর) পেস্ট করুন",
                         "custom হলে API URL ও প্যারামিটারের নাম দিন",
                         "Balance URL অথবা টেস্ট ফোন নম্বর দিন → Save → Test",
                         "বিস্তারিত: owner_actions/SMS_EMAIL_SETUP_BN.md"],
            "guide_en": ["Any other gateway: an API URL template with {to} {text} {sender} {api_key}, method GET/POST, success regex",
                         "Provider: ssl_wireless / bulksmsbd / alpha_sms / mim_sms / infobip / custom",
                         "Paste API key + Sender ID (BTRC-approved masking name or non-masking number)",
                         "For custom: API URL + the gateway's parameter names",
                         "Add a balance URL or a test phone → Save → Test",
                         "Details: owner_actions/SMS_EMAIL_SETUP_BN.md"],
            "fields": [_f("provider", "প্রোভাইডার", "Provider", secret=False),
                       _f("api_key", "API Key / Token", "API Key / Token"),
                       _f("sender_id", "Sender ID / মাস্কিং", "Sender ID / masking", secret=False),
                       _f("username", "ইউজারনেম (যদি লাগে)", "Username (if required)", secret=False),
                       _f("api_url", "API URL (custom/override)", "API URL (custom/override)", secret=False),
                       _f("method", "মেথড GET/POST", "Method GET/POST", secret=False),
                       _f("body_format", "বডি form/json", "Body form/json", secret=False),
                       _f("param_to", "নম্বর প্যারামিটার", "Number param name", secret=False),
                       _f("param_message", "মেসেজ প্যারামিটার", "Message param name", secret=False),
                       _f("param_api_key", "কি প্যারামিটার", "Key param name", secret=False),
                       _f("param_sender", "সেন্ডার প্যারামিটার", "Sender param name", secret=False),
                       _f("body_template", "JSON বডি টেমপ্লেট", "JSON body template", secret=False),
                       _f("auth_header", "অথ হেডার", "Auth header", secret=False),
                       _f("number_format", "নম্বর ফরম্যাট 880/+880/0", "Number format 880/+880/0", secret=False),
                       _f("success_json", "সফলতা JSON (path=value)", "Success JSON (path=value)", secret=False),
                       _f("success_contains", "সফলতা টেক্সট", "Success text", secret=False),
                       _f("success_regex", "সফলতা regex (ঐচ্ছিক)", "Success regex (optional)", secret=False),
                       _f("cost_per_segment_bdt", "প্রতি SMS-অংশের খরচ (৳)", "Cost per SMS segment (BDT)", secret=False),
                       _f("balance_url", "ব্যালান্স URL", "Balance URL", secret=False),
                       _f("test_phone", "টেস্ট ফোন নম্বর", "Test phone number", secret=False),
                       _f("app_hash", "Android অ্যাপ হ্যাশ (ঐচ্ছিক)", "Android app hash (optional)", secret=False)],
            "test": "test_sms"},
    "ivr": {"name": "IVR / Voice call", "category": "Messaging",
            "unlocks_bn": "ফ্যামিলি কেয়ার ভয়েস কল রিমাইন্ডার।", "unlocks_en": "Family-care voice-call reminders.",
            "guide_bn": ["ভয়েস-কল প্রোভাইডার → credentials → পেস্ট → Save"],
            "guide_en": ["Voice-call provider → credentials → paste → Save"],
            "fields": [_f("api_key", "API Key", "API Key"), _f("caller_id", "Caller ID", "Caller ID", secret=False)],
            "test": None},
    "telegram": {"name": "Telegram Bot", "category": "Messaging",
                 "unlocks_bn": "টেলিগ্রাম বট: রিমাইন্ডার/অ্যালার্ট পাঠানো, বেসিক কমান্ড (/help, /balance, /remind) — টোকেন ছাড়া নিষ্ক্রিয় (sandbox)।",
                 "unlocks_en": "Telegram bot: push reminders/alerts, basic commands (/help, /balance, /remind) — inert until a token is set (sandbox).",
                 "guide_bn": ["@BotFather → /newbot → bot token কপি করুন → পেস্ট → Save",
                              "ওয়েবহুক: https://api.lifeassisto.com/api/v1/telegram/webhook"],
                 "guide_en": ["@BotFather → /newbot → copy the bot token → paste → Save",
                              "Webhook: https://api.lifeassisto.com/api/v1/telegram/webhook"],
                 "fields": [_f("bot_token", "Bot Token", "Bot Token")],
                 "test": None},
    "google_oauth": {"name": "Gmail / Google OAuth", "category": "Email",
                     "unlocks_bn": "AI Inbox, ইমেইল সহকারী, জব হান্টার (নিজের Gmail থেকে)।",
                     "unlocks_en": "AI Inbox, email assistant, job hunter (from user's own Gmail).",
                     "guide_bn": ["Google Cloud → OAuth consent + Credentials (Web) → Client ID/Secret",
                                  "redirect URI: এখনো লাগবে না — Gmail সংযোগ এখনো তৈরি হয়নি (ঠিকানা হবে lifeassisto.com-এ)", "পেস্ট → Save"],
                     "guide_en": ["Google Cloud → OAuth consent + Credentials (Web) → Client ID/Secret",
                                  "redirect URI: not needed yet — the Gmail connection is not built (it will be on lifeassisto.com)", "Paste → Save"],
                     "fields": [_f("client_id", "Client ID", "Client ID", secret=False), _f("client_secret", "Client Secret", "Client Secret")],
                     "test": None},
    "whatsapp": {"name": "Meta WhatsApp Cloud + Messenger", "category": "Business",
                 "unlocks_bn": "Business mode: WhatsApp/Messenger সেলস সহকারী; CRM lead capture।",
                 "unlocks_en": "Business mode: WhatsApp/Messenger sales assistant; CRM lead capture.",
                 "guide_bn": ["developers.facebook.com → App → WhatsApp → Phone number ID + permanent token",
                              "Business verification শেষ করুন", "পেস্ট → Test"],
                 "guide_en": ["developers.facebook.com → App → WhatsApp → Phone number ID + permanent token",
                              "Finish Business verification", "Paste → Test"],
                 "fields": [_f("phone_number_id", "Phone number ID", "Phone number ID", secret=False),
                            _f("access_token", "Access token", "Access token"),
                            _f("verify_token", "Webhook verify token", "Webhook verify token")],
                 "test": None},
    "courier": {"name": "Courier (Pathao/Steadfast/RedX)", "category": "Business",
                "unlocks_bn": "অর্ডার→কুরিয়ার বুকিং ও স্ট্যাটাস (Business mode)।",
                "unlocks_en": "Order→courier booking & status (Business mode).",
                "guide_bn": ["কুরিয়ার merchant API → credentials → পেস্ট → Save"],
                "guide_en": ["Courier merchant API → credentials → paste → Save"],
                "fields": [_f("provider", "Provider", "Provider", secret=False), _f("api_key", "API Key", "API Key")],
                "test": None},
    "health_connect": {"name": "Health Connect", "category": "Health",
                       "unlocks_bn": "হেলথ টাইমলাইন + স্মার্টওয়াচ ডেটা (Android)।",
                       "unlocks_en": "Health timeline + smartwatch data (Android).",
                       "guide_bn": ["ফোনে Health Connect অ্যাপ + অনুমতি (অ্যাপের ভেতর থেকে)।"],
                       "guide_en": ["Health Connect app on phone + in-app permission."],
                       "fields": [_f("enabled", "Enable (yes)", "Enable (yes)", secret=False)],
                       "test": None},
    "smart_home": {"name": "Smart home (Google Home / Tuya)", "category": "Smart home",
                   "unlocks_bn": "ভয়েসে ঘরের ডিভাইস নিয়ন্ত্রণ।", "unlocks_en": "Voice control of home devices.",
                   "guide_bn": ["Tuya/Google Home developer → credentials → পেস্ট → Save"],
                   "guide_en": ["Tuya/Google Home developer → credentials → paste → Save"],
                   "fields": [_f("provider", "Provider", "Provider", secret=False), _f("access_id", "Access ID", "Access ID"), _f("access_secret", "Access Secret", "Access Secret")],
                   "test": None},
    # cctvact: Tuya / Smart Life plugs, lights, sirens, locks for CCTV
    # automations (night intrusion -> lights + siren + warning; locks only
    # after the owner confirms). Steps: owner_actions/CCTV_TUYA_SETUP_BN.md
    "tuya": {"name": "Tuya / Smart Life (CCTV automations)", "category": "Smart home",
             "unlocks_bn": "রাতে কেউ ঢুকলে Smart Life-এর আলো, প্লাগ, সাইরেন নিজে চালু; লক শুধু মালিকের হ্যাঁ-তে।",
             "unlocks_en": "Night intrusion turns on Smart Life lights, plugs and sirens; locks only after the owner says yes.",
             "guide_bn": ["iot.tuya.com-এ অ্যাকাউন্ট → Cloud → Create Cloud Project (Smart Home)",
                          "Overview থেকে Access ID ও Access Secret কপি করুন, Data Center মনে রাখুন",
                          "নিচে পেস্ট → Save → Test (সবুজ হলে চালু)",
                          "বিস্তারিত: owner_actions/CCTV_TUYA_SETUP_BN.md"],
             "guide_en": ["Account at iot.tuya.com → Cloud → Create Cloud Project (Smart Home)",
                          "Copy Access ID and Access Secret from Overview; note the Data Center",
                          "Paste below → Save → Test (green = on)",
                          "Details: owner_actions/CCTV_TUYA_SETUP_BN.md"],
             "fields": [_f("access_id", "Access ID", "Access ID", secret=False),
                        _f("access_secret", "Access Secret", "Access Secret"),
                        _f("region", "ডেটা সেন্টার (in/eu/us/weu/eus/cn)",
                           "Data center (in/eu/us/weu/eus/cn)", secret=False)],
             "test": "test_tuya"},
    # cctv1: Imou cameras' OWN alarms (motion / human) + snapshot -> watchman
    # alerts. Without it Imou cameras still work through the local gateway
    # (RTSP with the safety code); only the cloud alarms stay off.
    "imou": {"name": "Imou Open Platform (CCTV watchman)", "category": "Smart home",
             "unlocks_bn": "Imou ক্যামেরার নিজের অ্যালার্ম (নড়াচড়া/মানুষ) ও স্ন্যাপশট সরাসরি ওয়াচম্যান সতর্কতায়।",
             "unlocks_en": "Imou cameras' own alarms (motion/human) + snapshot straight into watchman alerts.",
             "guide_bn": ["open.imoulife.com-এ Imou অ্যাকাউন্ট দিয়ে লগইন → Developer হোন",
                          "App Information → appId ও appSecret কপি করুন",
                          "নিচে পেস্ট → Save → Test (সবুজ হলে চালু)",
                          "বিস্তারিত: owner_actions/CCTV_IMOU_SETUP_BN.md"],
             "guide_en": ["Log in at open.imoulife.com with an Imou account → become a developer",
                          "App Information → copy appId and appSecret",
                          "Paste below → Save → Test (green = on)",
                          "Details: owner_actions/CCTV_IMOU_SETUP_BN.md"],
             "fields": [_f("app_id", "appId", "appId", secret=False),
                        _f("app_secret", "appSecret", "appSecret"),
                        _f("api_base", "API ঠিকানা (ঐচ্ছিক)", "API base (optional)", secret=False),
                        # cctvconnect: OAuth 2.0 project (owner 9 Nov) — a shop / home
                        # owner links his OWN Imou account in one tap
                        _f("oauth_ak", "OAuth Project Access Key", "OAuth Project Access Key"),
                        _f("oauth_sk", "OAuth Project Secret Key", "OAuth Project Secret Key"),
                        _f("oauth_h5_url", "OAuth User Authorization H5 Page (লিংক)",
                           "OAuth User Authorization H5 Page (link)", secret=False),
                        # owner 9 Nov 17:20: serial + Safety Code binds go to OUR
                        # developer account — owner / admin test cameras only
                        # unless this says "on"
                        _f("devbind_customers",
                           "গ্রাহকরাও সিরিয়াল + কোড দিয়ে যুক্ত করতে পারবেন? (on = হ্যাঁ; খালি = শুধু মালিক/অ্যাডমিন)",
                           "Customers may also link by serial + code? (on = yes; empty = owner/admin only)",
                           secret=False),
                        # imou-real (owner 17 Nov): flips to "Login with Imou" first
                        # (no delete from Imou Life) once ticket 483 is approved
                        _f("no_delete_default",
                           "মুছে ফেলা ছাড়া পথ ডিফল্ট? (on = অনুমোদনের পর 'Imou দিয়ে লগইন' প্রথমে; খালি = বন্ধ)",
                           "No-delete path as default? (on = after approval 'Login with Imou' comes first; empty = off)",
                           secret=False)],
             "test": "test_imou"},
    # dolynkcard (owner 9 Nov 18:12) + dolynkreal (owner 9 Nov 20:00, real
    # Doc Center): Dahua DoLynk Open IoT — product "Assisto CCTV" (Singapore).
    # Serial + device password (AES devCode, used once) adds a camera / NVR to
    # our product; live HLS, playback HLS, MP4 evidence, pushed alarms.
    "dolynk": {"name": "Dahua DoLynk (CCTV — Dahua / DMSS cameras)", "category": "Smart home",
               "unlocks_bn": "Dahua ক্যামেরা ও NVR/XVR — সিরিয়াল + ডিভাইসের পাসওয়ার্ড দিয়ে যোগ; লাইভ, প্লেব্যাক, ভিডিও ক্লিপ ও অ্যালার্ম Assisto-তে।",
               "unlocks_en": "Dahua cameras and NVR/XVR — add by serial + device password; live, playback, video clips and alarms in Assisto.",
               "guide_bn": ["open.dolynkcloud.com → Open IoT → প্রোডাক্ট \"Assisto CCTV\"",
                            "Access Key ও Secret Access Key কপি করুন",
                            "নিচে পেস্ট → Save → Test (\"DoLynk sign-in OK\" দেখালে চালু)",
                            "Message Subscription-এ নিচের Callback URL দিন",
                            "বিস্তারিত: owner_actions/CCTV_DEV_ACCOUNTS_BN.md (DAHUA DOLYNK NOW)"],
               "guide_en": ["open.dolynkcloud.com → Open IoT → product \"Assisto CCTV\"",
                            "Copy the Access Key and the Secret Access Key",
                            "Paste below → Save → Test (ON when it says \"DoLynk sign-in OK\")",
                            "Put the Callback URL below into Message Subscription",
                            "Details: owner_actions/CCTV_DEV_ACCOUNTS_BN.md (DAHUA DOLYNK NOW)"],
               "fields": [_f("access_key", "Access Key", "Access Key", secret=False),
                          _f("secret_key", "Secret Access Key", "Secret Access Key"),
                          _f("product_id", "Product ID (ঐচ্ছিক, ডিফল্ট 212808822)",
                             "Product ID (optional, default 212808822)", secret=False),
                          _f("api_base", "API ঠিকানা (ঐচ্ছিক, ডিফল্ট https://open-api-sg.dolynkcloud.com)",
                             "API base (optional, default https://open-api-sg.dolynkcloud.com)", secret=False),
                          _f("sign_mode", "সিগনেচার (খালি = simple, ডক অনুযায়ী; full = FAQ-এর পুরো রূপ)",
                             "Signature (empty = simple, as documented; full = the FAQ's full form)",
                             secret=False),
                          _f("media_hosts", "ভিডিও/ছবির বাড়তি ডোমেইন (ঐচ্ছিক, যেমন .example.com)",
                             "Extra video/picture domains (optional, e.g. .example.com)", secret=False),
                          _f("devbind_customers",
                             "গ্রাহকরাও সিরিয়াল + পাসওয়ার্ড দিয়ে যুক্ত করতে পারবেন? (on = হ্যাঁ; খালি = শুধু মালিক/অ্যাডমিন)",
                             "Customers may also link by serial + password? (on = yes; empty = owner/admin only)",
                             secret=False)],
               "test": "test_dolynk"},
    # dolynkreal: Open ARC — DMSS users keep DMSS and SHARE their device with
    # Assisto's alarm-company (ARC) account. Needs a SECOND product made in the
    # ARC (openConverter) console + an approved ARC account; OFF behind a switch.
    "dolynk_arc": {"name": "Dahua DoLynk ARC (DMSS users share with Assisto)", "category": "Smart home",
                   "unlocks_bn": "DMSS অ্যাপ রেখেই গ্রাহক তাঁর Dahua ডিভাইস Assisto-কে শেয়ার করবেন — অ্যালার্ম, ছবি ও রেকর্ডিং তালিকা Assisto-তে।",
                   "unlocks_en": "Customers keep DMSS and share their Dahua device with Assisto — alarms, snapshots and the recording list in Assisto.",
                   "guide_bn": ["open.dolynksecurity.com → openConverter → নতুন প্রোডাক্ট (Video Service Package)",
                                "ARC অ্যাকাউন্ট রেজিস্টার → Dahua দেশের দলের অনুমোদন",
                                "নিচে চাবি + ARC ইমেইল/পাসওয়ার্ড → switch-এ on → Save → Test",
                                "বিস্তারিত: owner_actions/CCTV_DEV_ACCOUNTS_BN.md (DAHUA DOLYNK NOW)"],
                   "guide_en": ["open.dolynksecurity.com → openConverter → new product (Video Service Package)",
                                "Register the ARC account → approval by Dahua's country team",
                                "Keys + ARC email/password below → switch on → Save → Test",
                                "Details: owner_actions/CCTV_DEV_ACCOUNTS_BN.md (DAHUA DOLYNK NOW)"],
                   "fields": [_f("access_key", "ARC প্রোডাক্টের Access Key", "ARC product Access Key", secret=False),
                              _f("secret_key", "ARC প্রোডাক্টের Secret Access Key", "ARC product Secret Access Key"),
                              _f("product_id", "ARC প্রোডাক্টের Product ID", "ARC product Product ID", secret=False),
                              _f("api_base", "API ঠিকানা (প্রোডাক্টের পাতায় যা লেখা)",
                                 "API base (as shown on the product page)", secret=False),
                              _f("arc_email", "ARC অ্যাকাউন্টের ইমেইল", "ARC account email", secret=False),
                              _f("arc_password", "ARC অ্যাকাউন্টের পাসওয়ার্ড", "ARC account password"),
                              _f("arc_on", "চালু? (on = হ্যাঁ; খালি = বন্ধ)", "Switch (on = yes; empty = off)",
                                 secret=False),
                              _f("devbind_customers",
                                 "গ্রাহকরাও শেয়ার করা ডিভাইস যুক্ত করতে পারবেন? (on = হ্যাঁ; খালি = শুধু মালিক/অ্যাডমিন)",
                                 "Customers may also link shared devices? (on = yes; empty = owner/admin only)",
                                 secret=False),
                              # imou-real: "share from DMSS" first once Dahua approves ARC
                              _f("no_delete_default",
                                 "মুছে ফেলা ছাড়া পথ ডিফল্ট? (on = অনুমোদনের পর 'DMSS থেকে শেয়ার' প্রথমে; খালি = বন্ধ)",
                                 "No-delete path as default? (on = after approval 'Share from DMSS' comes first; empty = off)",
                                 secret=False)],
                   "test": "test_dolynk_arc"},
    # cashguard: EZVIZ cameras' OWN alarms (polled every minute until EZVIZ
    # approves real-time push). Without it EZVIZ cameras still work through
    # the local gateway (RTSP/ONVIF).
    "ezviz": {"name": "EZVIZ Open Platform (CCTV cash guard)", "category": "Smart home",
              "unlocks_bn": "EZVIZ ক্যামেরার নিজের অ্যালার্ম (নড়াচড়া/মানুষ) ও ছবি সরাসরি পাহারাদার সতর্কতায়।",
              "unlocks_en": "EZVIZ cameras' own alarms (motion/human) + picture straight into watchman alerts.",
              "guide_bn": ["open.ezvizlife.com-এ EZVIZ অ্যাকাউন্ট দিয়ে লগইন → Developer হোন",
                           "My Application → AppKey ও Secret কপি করুন",
                           "নিচে পেস্ট → Save → Test (সবুজ হলে চালু)",
                           "সার্ভারে cron: ezviz_poll_alarms প্রতি মিনিটে",
                           "বিস্তারিত: owner_actions/CCTV_VENDOR_ACCOUNTS_BN.md"],
              "guide_en": ["Log in at open.ezvizlife.com with an EZVIZ account → become a developer",
                           "My Application → copy the AppKey and Secret",
                           "Paste below → Save → Test (green = on)",
                           "Server cron: ezviz_poll_alarms every minute",
                           "Details: owner_actions/CCTV_VENDOR_ACCOUNTS_BN.md"],
              "fields": [_f("app_key", "AppKey", "AppKey", secret=False),
                         _f("app_secret", "Secret", "Secret"),
                         _f("api_base", "API ঠিকানা (ঐচ্ছিক)", "API base (optional)", secret=False),
                         # imou-real (owner 17 Nov): EZVIZ had no customer switch —
                         # serial + code stayed owner/admin only with no way to open it
                         _f("devbind_customers",
                            "গ্রাহকরাও সিরিয়াল + কোড দিয়ে যুক্ত করতে পারবেন? (on = হ্যাঁ; খালি = শুধু মালিক/অ্যাডমিন)",
                            "Customers may also link by serial + code? (on = yes; empty = owner/admin only)",
                            secret=False),
                         _f("no_delete_default",
                            "মুছে ফেলা ছাড়া পথ ডিফল্ট? (on = অনুমোদনের পর 'EZVIZ দিয়ে লগইন' প্রথমে; খালি = বন্ধ)",
                            "No-delete path as default? (on = after approval 'Login with EZVIZ' comes first; empty = off)",
                            secret=False)],
              "test": "test_ezviz"},
    # quranview (owner 9 Nov 21:55): Quran Foundation Content API — per-ayah
    # audio + reciters, word-by-word (bn/en), transliteration. Server-side only;
    # cached max 6 days (QF terms: 7); never bundled; never used for training.
    "quran_foundation": {"name": "Quran Foundation API (Quran audio, word-by-word)", "category": "Media",
                         "unlocks_bn": "কুরআনের আয়াত-পাতায় ক্বারির অডিও (ক্বারি বাছাই, পুনরাবৃত্তি), শব্দে শব্দে অর্থ ও ইংরেজি উচ্চারণ।",
                         "unlocks_en": "Quran ayah view: reciter audio (reciter choice, repeat), word-by-word meaning and English transliteration.",
                         "guide_bn": ["api-docs.quran.foundation → Developer Console → Backend/server app",
                                      "Client ID ও Client Secret কপি করুন (Secret একবারই দেখায়)",
                                      "নিচে পেস্ট, পরিবেশ বাছুন (prelive কী = prelive) → Save → Test",
                                      "Test সবুজ = টোকেন + সূরা-তালিকা পাওয়া গেছে; তখনই অ্যাপে চালু",
                                      "production অনুমোদন এলে: production-এর Client ID/Secret পেস্ট, পরিবেশ production → Save → Test",
                                      "বিকল্প (সার্ভার টার্মিনাল): bash ~/assisto/migration/set_quran_keys.sh",
                                      "বিস্তারিত: owner_actions/QURAN_BILINGUAL_SPEC_BN.md (অংশ ৭)"],
                         "guide_en": ["api-docs.quran.foundation → Developer Console → Backend/server app",
                                      "Copy the Client ID and Client Secret (the secret is shown once)",
                                      "Paste below, pick the environment (prelive keys = prelive) → Save → Test",
                                      "Test green = token + chapter list received; the app uses it from then on",
                                      "When production is approved: paste the production Client ID/Secret, environment production → Save → Test",
                                      "Fallback (server terminal): bash ~/assisto/migration/set_quran_keys.sh",
                                      "Details: owner_actions/QURAN_BILINGUAL_SPEC_BN.md (section 7)"],
                         # qfkeys (owner 24 Dec): secret is write-only (never shown
                         # again, not even last 4); env is a prelive/production choice
                         "fields": [_f("client_id", "Client ID", "Client ID", secret=False),
                                    _f("client_secret", "Client Secret (একবার দিলে আর দেখা যাবে না)",
                                       "Client Secret (never shown again)", write_only=True),
                                    _f("env", "পরিবেশ: prelive (পরীক্ষা) / production (আসল)",
                                       "Environment: prelive (test) / production (live)", secret=False,
                                       choices=("prelive", "production"))],
                         "test": "test_quran_foundation"},
    # ---- cctvconnect (CCTV Guard V3 A1, 9 Nov) ---- brand clouds; each
    # connector is OFF until its key is saved here AND Test is green.
    "hikconnect": {"name": "Hikvision Hik-Connect OpenAPI (CCTV)", "category": "Smart home",
                   "unlocks_bn": "Hikvision DVR/NVR ও ক্যামেরা ক্লাউড দিয়ে যুক্ত: ডিভাইস তালিকা, লাইভ, প্লেব্যাক, ক্যামেরার নিজের AI সতর্কতা (AcuSense), হার্ডডিস্কের অবস্থা।",
                   "unlocks_en": "Hikvision DVR/NVR + cameras through the cloud: device list, live, playback, the camera's own AI alerts (AcuSense), disk health.",
                   "guide_bn": ["বিস্তারিত ধাপ: owner_actions/CCTV_DEV_ACCOUNTS_BN.md (অংশ ৩)",
                                "AppKey ও SecretKey নিচে পেস্ট → Save → Test (সবুজ হলে চালু)"],
                   "guide_en": ["Steps: owner_actions/CCTV_DEV_ACCOUNTS_BN.md (part 3)",
                                "Paste the AppKey and SecretKey below → Save → Test (green = on)"],
                   "fields": [_f("app_key", "AppKey", "AppKey", secret=False),
                              _f("app_secret", "SecretKey", "SecretKey"),
                              _f("api_base", "API ঠিকানা (অঞ্চল, ঐচ্ছিক)", "API base (region, optional)", secret=False)],
                   "test": "test_hikconnect"},
    "axon_erp": {"name": "Axon ERP (CRM onboarding)", "category": "Business",
                 "unlocks_bn": "AI CRM deal Won → Axon ERP-এ 1-click onboarding।",
                 "unlocks_en": "AI CRM deal Won → 1-click Axon ERP onboarding.",
                 "guide_bn": ["Axon ERP API base URL + token → পেস্ট → Save"],
                 "guide_en": ["Axon ERP API base URL + token → paste → Save"],
                 "fields": [_f("base_url", "Base URL", "Base URL", secret=False), _f("token", "API token", "API token")],
                 "test": None},
    "messenger": {"name": "Meta Messenger / Facebook Page", "category": "Business",
                  "unlocks_bn": "Business mode: Facebook Page/Messenger সেলস সহকারী; ইনবক্স→CRM lead।",
                  "unlocks_en": "Business mode: Facebook Page/Messenger sales assistant; inbox→CRM lead.",
                  "guide_bn": ["developers.facebook.com → App → Messenger → Page যুক্ত করুন",
                               "Page access token + Page ID + verify token কপি",
                               "webhook: https://api.lifeassisto.com/api/v1/bizagent/webhook/meta", "পেস্ট → Save"],
                  "guide_en": ["developers.facebook.com → App → Messenger → add your Page",
                               "Copy Page access token + Page ID + verify token",
                               "webhook: https://api.lifeassisto.com/api/v1/bizagent/webhook/meta", "Paste → Save"],
                  "fields": [_f("page_id", "Page ID", "Page ID", secret=False),
                             _f("page_name", "Page name", "Page name", secret=False),
                             _f("access_token", "Page access token", "Page access token"),
                             _f("verify_token", "Webhook verify token", "Webhook verify token")],
                  "test": None},
    "instagram": {"name": "Instagram (Business/Creator)", "category": "Business",
                  "unlocks_bn": "Business mode: Instagram DM সেলস সহকারী ও lead capture।",
                  "unlocks_en": "Business mode: Instagram DM sales assistant & lead capture.",
                  "guide_bn": ["Instagram কে একটি Facebook Page-এর সাথে যুক্ত করুন (Business/Creator)",
                               "developers.facebook.com → Instagram → access token কপি → পেস্ট → Save"],
                  "guide_en": ["Link the Instagram account to a Facebook Page (Business/Creator)",
                               "developers.facebook.com → Instagram → copy access token → paste → Save"],
                  "fields": [_f("ig_user_id", "IG user ID", "IG user ID", secret=False),
                             _f("access_token", "Access token", "Access token")],
                  "test": None},
    # ---- p1-bizagent ----
    "meta_app": {"name": "Meta app (Business AI Agent webhooks)", "category": "Business",
                 "unlocks_bn": "বিক্রেতাদের Facebook Page, Instagram ও WhatsApp মেসেজ Assisto-তে আসে; AI উত্তর দেয়।",
                 "unlocks_en": "Sellers' Facebook Page, Instagram and WhatsApp messages reach Assisto; the AI replies.",
                 "guide_bn": ["developers.facebook.com → My Apps → Create App (Business টাইপ)",
                              "App settings → Basic → App ID ও App Secret কপি",
                              "নিজের একটি verify token বানান (লম্বা র‍্যান্ডম লেখা)",
                              "Webhooks: https://api.lifeassisto.com/api/v1/bizagent/webhook/meta এবং /api/v1/bizagent/webhook/whatsapp",
                              "বিস্তারিত: owner_actions/BUSINESS_AGENT_SETUP.md; ১০ মিনিটের ফোন চেক: owner_actions/AI_SALES_REAL_DEVICE_CHECK_BN.md"],
                 "guide_en": ["developers.facebook.com → My Apps → Create App (Business type)",
                              "App settings → Basic → copy App ID and App Secret",
                              "Make your own verify token (a long random string)",
                              "Webhooks: https://api.lifeassisto.com/api/v1/bizagent/webhook/meta and /api/v1/bizagent/webhook/whatsapp",
                              "Details: owner_actions/BUSINESS_AGENT_SETUP.md; 10-minute phone check: owner_actions/AI_SALES_REAL_DEVICE_CHECK_BN.md"],
                 "fields": [_f("app_id", "App ID", "App ID", secret=False),
                            _f("app_secret", "App Secret", "App Secret"),
                            _f("verify_token", "Webhook verify token", "Webhook verify token"),
                            _f("graph_version", "Graph API version (খালি = v23.0)",
                               "Graph API version (blank = v23.0)", secret=False)],
                 "test": None},
    "courier_pathao": {"name": "Pathao Courier (owner-level fallback)", "category": "Business",
                       "unlocks_bn": "যে বিক্রেতা নিজের কী দেননি, তাদের জন্য Pathao বুকিং (ঐচ্ছিক)।",
                       "unlocks_en": "Pathao booking for sellers without their own key (optional).",
                       "guide_bn": ["merchant.pathao.com → Developer's API → Merchant API credentials", "পেস্ট → Save"],
                       "guide_en": ["merchant.pathao.com → Developer's API → Merchant API credentials", "Paste → Save"],
                       "fields": [_f("client_id", "Client ID", "Client ID", secret=False),
                                  _f("client_secret", "Client secret", "Client secret"),
                                  _f("username", "Merchant e-mail", "Merchant e-mail", secret=False),
                                  _f("password", "Merchant password", "Merchant password"),
                                  _f("store_id", "Store ID", "Store ID", secret=False),
                                  _f("sandbox", "Sandbox (yes/no)", "Sandbox (yes/no)", secret=False)],
                       "test": None},
    "courier_steadfast": {"name": "Steadfast Courier (owner-level fallback)", "category": "Business",
                          "unlocks_bn": "Steadfast বুকিং ও স্ট্যাটাস (ঐচ্ছিক)।",
                          "unlocks_en": "Steadfast booking & status (optional).",
                          "guide_bn": ["portal.packzy.com → API → API key + Secret key", "পেস্ট → Save"],
                          "guide_en": ["portal.packzy.com → API → API key + Secret key", "Paste → Save"],
                          "fields": [_f("api_key", "API key", "API key"),
                                     _f("secret_key", "Secret key", "Secret key")],
                          "test": None},
    "courier_redx": {"name": "RedX (owner-level fallback)", "category": "Business",
                     "unlocks_bn": "RedX পার্সেল বুকিং ও ট্র্যাকিং (ঐচ্ছিক)।",
                     "unlocks_en": "RedX parcel booking & tracking (optional).",
                     "guide_bn": ["redx.com.bd merchant → Developer API → access token", "পেস্ট → Save"],
                     "guide_en": ["redx.com.bd merchant → Developer API → access token", "Paste → Save"],
                     "fields": [_f("access_token", "Access token", "Access token"),
                                _f("pickup_store_id", "Pickup store ID", "Pickup store ID", secret=False),
                                _f("sandbox", "Sandbox (yes/no)", "Sandbox (yes/no)", secret=False)],
                     "test": None},
    # ---- /p1-bizagent ----
    "ocr": {"name": "OCR (document scanner)", "category": "AI",
            "unlocks_bn": "ডকুমেন্ট স্ক্যানার: ছবি/রসিদ→টেক্সট (বাংলা+ইংরেজি)।",
            "unlocks_en": "Document scanner: image/receipt → text (Bangla + English).",
            "guide_bn": ["OCR প্রোভাইডার (Google Vision/OCR.space) → API key → পেস্ট → Save",
                         "key ছাড়া on-device fallback চলে (কম নির্ভুল)"],
            "guide_en": ["OCR provider (Google Vision / OCR.space) → API key → paste → Save",
                         "Without a key an on-device fallback runs (less accurate)"],
            "fields": [_f("provider", "Provider", "Provider", secret=False), _f("api_key", "API Key", "API Key")],
            "test": None},
    "transcription": {"name": "Speech-to-text (STT / transcription)", "category": "AI",
                      "unlocks_bn": "ভয়েস কমান্ড, কল/মিটিং ট্রান্সক্রিপশন (দুই পক্ষকে জানানো হয়)।",
                      "unlocks_en": "Voice commands, call/meeting transcription (both parties notified).",
                      "guide_bn": ["STT প্রোভাইডার (Deepgram/Google STT/Whisper) → API key → পেস্ট → Save"],
                      "guide_en": ["STT provider (Deepgram / Google STT / Whisper) → API key → paste → Save"],
                      "fields": [_f("provider", "Provider", "Provider", secret=False), _f("api_key", "API Key", "API Key")],
                      "test": None},
    "voice_clone": {"name": "Voice clone (TTS)", "category": "AI",
                    "unlocks_bn": "নিজের অনুমোদিত কণ্ঠে AI রিপ্লাই/ব্রিফিং (self-verified)।",
                    "unlocks_en": "AI replies/briefing in the owner's self-verified cloned voice.",
                    "guide_bn": ["TTS প্রোভাইডার (ElevenLabs ইত্যাদি) → API key + voice ID → পেস্ট → Save"],
                    "guide_en": ["TTS provider (ElevenLabs etc) → API key + voice ID → paste → Save"],
                    "fields": [_f("api_key", "API Key", "API Key"), _f("voice_id", "Voice ID", "Voice ID", secret=False)],
                    "test": None},
    "weather": {"name": "Weather", "category": "Media",
                "unlocks_bn": "সকালের ব্রিফিং-এ আবহাওয়া।", "unlocks_en": "Weather in the morning briefing.",
                "guide_bn": ["openweathermap.org (বা অনুরূপ) → API key → পেস্ট → Save"],
                "guide_en": ["openweathermap.org (or similar) → API key → paste → Save"],
                "fields": [_f("provider", "Provider", "Provider", secret=False), _f("api_key", "API Key", "API Key")],
                "test": None},
    # ---- k1-wake ---- The old Picovoice entry is gone (its Free Tier ended on
    # 30 Jun 2026; we do not ship a paid per-user engine). "Hey Assisto" now
    # runs on openWakeWord with our own model, served from core/wakeword_models
    # (see views_voice.wake_config). It needs no owner key.
    # ---- ps1-photo ---- Photo Studio cloud image providers (edit / generate /
    # heavy enhance). Switchable: the owner connects one or more and picks the
    # active one in /admin/pricing photo_studio.provider ('' = first connected).
    # "Cost per image" is REQUIRED: Profit Guard prices every job from it (the
    # larger of it and the pricing table), and a provider with no cost is never
    # used — we never run a job we cannot price.
    "photo_gemini": {"name": "Gemini image editing (Photo Studio)", "category": "AI",
                     "unlocks_bn": "ফটো স্টুডিও: প্রম্পট দিয়ে এডিট/নতুন ছবি (ব্যাকগ্রাউন্ড, আকাশ, আলো, প্রোডাক্ট ফটো)।",
                     "unlocks_en": "Photo Studio: edit / generate by prompt (background, sky, lighting, product photo).",
                     "guide_bn": ["aistudio.google.com → Get API key (বিলিং চালু রাখুন)",
                                  "মডেল: gemini-2.5-flash-image (বা আপনার অ্যাকাউন্টে যেটি আছে)",
                                  "ছবি প্রতি খরচ (USD) Google-এর মূল্য তালিকা দেখে লিখুন → Save → Test"],
                     "guide_en": ["aistudio.google.com → Get API key (billing on)",
                                  "Model: gemini-2.5-flash-image (or the image model on your account)",
                                  "Enter cost per image (USD) from Google's price list → Save → Test"],
                     "fields": [_f("api_key", "API Key", "API Key"),
                                _f("model", "মডেল", "Model", secret=False),
                                _f("cost_per_image_usd", "ছবি প্রতি খরচ (USD)", "Cost per image (USD)", secret=False)],
                     "test": "test_gemini"},
    "photo_openai": {"name": "OpenAI images (Photo Studio)", "category": "AI",
                     "unlocks_bn": "ফটো স্টুডিও: OpenAI দিয়ে প্রম্পট এডিট/নতুন ছবি।",
                     "unlocks_en": "Photo Studio: prompt edit / generate with OpenAI.",
                     "guide_bn": ["platform.openai.com → API keys → Create (Images চালু থাকতে হবে)",
                                  "মডেল: gpt-image-1 (বা আপনার অ্যাকাউন্টের ইমেজ মডেল)",
                                  "ছবি প্রতি খরচ (USD) লিখুন → Save → Test"],
                     "guide_en": ["platform.openai.com → API keys → Create (Images enabled)",
                                  "Model: gpt-image-1 (or your account's image model)",
                                  "Enter cost per image (USD) → Save → Test"],
                     "fields": [_f("api_key", "API Key", "API Key"),
                                _f("model", "মডেল", "Model", secret=False),
                                _f("cost_per_image_usd", "ছবি প্রতি খরচ (USD)", "Cost per image (USD)", secret=False)],
                     "test": "test_openai"},
    "photo_replicate": {"name": "Replicate-class image models (Photo Studio)", "category": "AI",
                        "unlocks_bn": "ফটো স্টুডিও: ভারী এনহ্যান্স/এডিট (বাণিজ্যিক লাইসেন্সের মডেলই শুধু)।",
                        "unlocks_en": "Photo Studio: heavy enhance / edit (commercial-licence models only).",
                        "guide_bn": ["replicate.com → Account → API token",
                                     "মডেল version ID দিন — শুধু বাণিজ্যিক ব্যবহারযোগ্য লাইসেন্স (.phaseB/MODEL_LICENSES.md)",
                                     "ছবি প্রতি খরচ (USD) লিখুন → Save → Test"],
                        "guide_en": ["replicate.com → Account → API token",
                                     "Model version id — commercial-use licence only (.phaseB/MODEL_LICENSES.md)",
                                     "Enter cost per image (USD) → Save → Test"],
                        "fields": [_f("api_token", "API Token", "API Token"),
                                   _f("model", "মডেল version", "Model version", secret=False),
                                   _f("cost_per_image_usd", "ছবি প্রতি খরচ (USD)", "Cost per image (USD)", secret=False)],
                        "test": "test_replicate"},
    # ---- d1-photo ---- pay-per-use GPU for the heavy restore job that our CPU
    # server is too slow for (NAFNet deblur: 16 s at 768x576, 69 s at 1024x768
    # on the server). Hidden in the app until connected AND priced.
    "photo_restore_gpu": {"name": "GPU photo repair (Replicate) — Photo Studio deblur", "category": "AI",
                          "unlocks_bn": "ফটো স্টুডিও: ঝাপসা ছবি পরিষ্কার (NAFNet, MIT লাইসেন্স) — প্রতি কাজে টাকা।",
                          "unlocks_en": "Photo Studio: remove blur (NAFNet, MIT licence) — pay per run.",
                          "guide_bn": ["replicate.com → Account → API token",
                                       "replicate.com/megvii-research/nafnet → Versions → version ID কপি করুন",
                                       "Task: Image Debluring (GoPro) (খালি রাখলে এটাই)",
                                       "প্রতি কাজের খরচ (USD) লিখুন (Replicate পেজে GPU সময় × দাম) → Save → Test"],
                          "guide_en": ["replicate.com → Account → API token",
                                       "replicate.com/megvii-research/nafnet → Versions → copy the version id",
                                       "Task: Image Debluring (GoPro) (the default when empty)",
                                       "Enter cost per run (USD) from Replicate's GPU time × price → Save → Test"],
                          "fields": [_f("api_token", "API Token", "API Token"),
                                     _f("deblur_version", "NAFNet মডেল version", "NAFNet model version", secret=False),
                                     _f("deblur_task", "Task (ঐচ্ছিক)", "Task (optional)", secret=False),
                                     _f("cost_per_run_usd", "প্রতি কাজের খরচ (USD)", "Cost per run (USD)", secret=False),
                                     _f("enhance_version", "Premium HD: Real-ESRGAN মডেল version (ঐচ্ছিক)",
                                        "Premium HD: Real-ESRGAN model version (optional)", secret=False),
                                     _f("enhance_cost_usd", "Premium HD: প্রতি ছবির খরচ (USD)",
                                        "Premium HD: cost per image (USD)", secret=False)],
                          "test": "test_replicate"},
    # ---- /d1-photo ----
    # ---- photo-final ---- server-side provider switch for HD enhance (the app
    # never calls a provider). Rollout % per provider + daily spend cap live in
    # Owner Admin → Ads/Pricing (photo_studio block). Guide: owner_actions/PHOTO_GPU_SETUP_BN.md
    "photo_enhance_replicate": {"name": "Photo Studio HD enhance — Replicate (GPU, pay per second)", "category": "AI",
                                "unlocks_bn": "ফটো স্টুডিও HD এনহ্যান্স GPU-তে: Real-ESRGAN x2 — শুধু মালিক Pricing-এ realesrgan_allowed চালু করলে (weights-এর লাইসেন্স ধূসর)। GFPGAN কখনো নয়।",
                                "unlocks_en": "Photo Studio HD enhance on GPU: Real-ESRGAN x2 — only once the owner turns realesrgan_allowed on in Pricing (weights licence grey). Never GFPGAN.",
                                "guide_bn": ["replicate.com → Account → API tokens → Create token",
                                             "replicate.com/nightmareai/real-esrgan → Versions → version ID কপি করুন",
                                             "প্রতি সেকেন্ড GPU দাম (USD) ও ছবি প্রতি আনুমানিক খরচ (USD) লিখুন → Save → Test",
                                             "Owner Admin → Ads/Pricing → photo_studio.realesrgan_allowed ও rollout_replicate (%)"],
                                "guide_en": ["replicate.com → Account → API tokens → Create token",
                                             "replicate.com/nightmareai/real-esrgan → Versions → copy the version id",
                                             "Enter the GPU price per second (USD) and the estimated cost per image (USD) → Save → Test",
                                             "Owner Admin → Ads/Pricing → photo_studio.realesrgan_allowed and rollout_replicate (%)"],
                                "fields": [_f("api_token", "API Token", "API Token"),
                                           _f("upscale_version", "Real-ESRGAN মডেল version", "Real-ESRGAN model version", secret=False),
                                           _f("usd_per_second", "GPU দাম প্রতি সেকেন্ড (USD)", "GPU price per second (USD)", secret=False),
                                           _f("cost_per_image_usd", "ছবি প্রতি আনুমানিক খরচ (USD)", "Estimated cost per image (USD)", secret=False)],
                                "test": "test_replicate"},
    "photo_runpod": {"name": "Photo Studio HD enhance — RunPod Serverless", "category": "AI",
                     "unlocks_bn": "ফটো স্টুডিও HD এনহ্যান্স RunPod Serverless-এ (প্রতি সেকেন্ডে টাকা, ব্যবহার না হলে শূন্য)।",
                     "unlocks_en": "Photo Studio HD enhance on RunPod Serverless (per second, scales to zero).",
                     "guide_bn": ["runpod.io → Settings → API Keys → Create (Read/Write)",
                                  "Serverless → endpoint (tools/photo_train/serve_handler.py) → Endpoint ID কপি",
                                  "প্রতি সেকেন্ড দাম ও ছবি প্রতি আনুমানিক খরচ (USD) লিখুন → Save"],
                     "guide_en": ["runpod.io → Settings → API Keys → Create (Read/Write)",
                                  "Serverless → endpoint (tools/photo_train/serve_handler.py) → copy the Endpoint ID",
                                  "Enter price per second and estimated cost per image (USD) → Save"],
                     "fields": [_f("api_key", "API Key", "API Key"),
                                _f("endpoint_id", "Endpoint ID", "Endpoint ID", secret=False),
                                _f("model_version", "মডেল version (লগের জন্য)", "Model version (for the log)", secret=False),
                                _f("usd_per_second", "দাম প্রতি সেকেন্ড (USD)", "Price per second (USD)", secret=False),
                                _f("cost_per_image_usd", "ছবি প্রতি আনুমানিক খরচ (USD)", "Estimated cost per image (USD)", secret=False)],
                     "test": None},
    "photo_assisto_face": {"name": "Photo Studio — Assisto Face (own model, RunPod Serverless)", "category": "AI",
                           "unlocks_bn": "আমাদের নিজের 'Assisto Face' মডেল (Phase 2) — দক্ষিণ এশীয় মুখের জন্য।",
                           "unlocks_en": "Our own 'Assisto Face' model (Phase 2) — tuned for South Asian faces.",
                           "guide_bn": ["Phase 2 (নিজস্ব মডেল) — এখনো তৈরি হয়নি; পরিকল্পনা পরে আসবে"],
                           "guide_en": ["Phase 2 (own model) — not built yet; plan comes later"],
                           "fields": [_f("api_key", "API Key", "API Key"),
                                      _f("endpoint_id", "Endpoint ID", "Endpoint ID", secret=False),
                                      _f("model_version", "মডেল version", "Model version", secret=False),
                                      _f("usd_per_second", "দাম প্রতি সেকেন্ড (USD)", "Price per second (USD)", secret=False),
                                      _f("cost_per_image_usd", "ছবি প্রতি আনুমানিক খরচ (USD)", "Estimated cost per image (USD)", secret=False)],
                           "test": None},
    "photo_fal": {"name": "Photo Studio — fal.ai (Ultra HD for Premium + optional face upscaler)", "category": "AI",
                  "unlocks_bn": "প্রিমিয়ামে Ultra HD (মাসিক কোটা — খরচ প্ল্যানের দামের বেশি হবে না) এবং মালিক বেছে নিলে HD এনহ্যান্সে ফেস-আপস্কেলার (Topaz বা Clarity Crystal)।",
                  "unlocks_en": "Premium Ultra HD (monthly quota — cost never above the plan price) and, once the owner chooses, a face upscaler for HD enhance (Topaz or Clarity Crystal).",
                  "guide_bn": ["fal.ai → Dashboard → Keys → Add key",
                               "Ultra HD মডেল: clarityai/crystal-upscaler (খালি রাখলে এটাই) বা fal-ai/topaz/upscale/image",
                               "Ultra HD দাম প্রতি মেগাপিক্সেল (USD, fal.ai পেজ থেকে) লিখুন",
                               "ফেস-আপস্কেলার: Topaz দাম/ছবি বা Crystal দাম/MP লিখুন, তারপর Pricing → photo_studio.fal_face_model = topaz বা crystal এবং rollout_fal_face (%)",
                               "Save"],
                  "guide_en": ["fal.ai → Dashboard → Keys → Add key",
                               "Ultra HD model: clarityai/crystal-upscaler (the default when empty) or fal-ai/topaz/upscale/image",
                               "Enter the Ultra HD price per megapixel (USD, from the fal.ai page)",
                               "Face upscaler: enter the Topaz price per image or the Crystal price per MP, then Pricing → photo_studio.fal_face_model = topaz or crystal and rollout_fal_face (%)",
                               "Save"],
                  "fields": [_f("api_key", "API Key", "API Key"),
                             _f("model", "Ultra HD মডেল", "Ultra HD model", secret=False),
                             _f("usd_per_megapixel", "Ultra HD দাম প্রতি মেগাপিক্সেল (USD)", "Ultra HD price per megapixel (USD)", secret=False),
                             _f("cost_per_image_usd", "Ultra HD ছবি প্রতি ন্যূনতম খরচ (USD, ঐচ্ছিক)", "Ultra HD minimum cost per image (USD, optional)", secret=False),
                             _f("scale", "স্কেল (২)", "Scale (2)", secret=False),
                             _f("input_mp", "ইনপুট সর্বোচ্চ MP (১)", "Max input MP (1)", secret=False),
                             _f("topaz_usd_per_image", "Topaz দাম প্রতি ছবি (USD, যেমন 0.08)", "Topaz price per image (USD, e.g. 0.08)", secret=False),
                             _f("crystal_usd_per_megapixel", "Crystal দাম প্রতি মেগাপিক্সেল (USD, যেমন 0.016)", "Crystal price per megapixel (USD, e.g. 0.016)", secret=False)],
                  "test": None},
    # ---- /photo-final ----
    # ---- /ps1-photo ----
    # ---- h1-home ---- Image in chat: cloud VISION providers (read a photo and
    # answer a question about it). Switchable like Photo Studio: the active one
    # is /admin/pricing chat_vision.provider ('' = first ready). "Cost per
    # image" is REQUIRED — a provider without it is never used (we never run
    # an answer we cannot price). Images are never stored.
    "vision_claude": {"name": "Claude vision (image in chat)", "category": "AI",
                      "unlocks_bn": "চ্যাটে ছবি: ওষুধের বাক্স, বিল, গাছ, নথি পড়ে বিস্তারিত উত্তর।",
                      "unlocks_en": "Image in chat: detailed answers about medicine boxes, bills, plants, documents.",
                      "guide_bn": ["console.anthropic.com → API Keys → Create Key",
                                   "মডেল: claude-sonnet-5-5 (ডিফল্ট), বেশি নিখুঁত চাইলে claude-opus-5-5, সস্তা চাইলে claude-haiku-5-5",
                                   "ছবি প্রতি খরচ (USD) লিখুন → Save → Test"],
                      "guide_en": ["console.anthropic.com → API Keys → Create Key",
                                   "Model: claude-sonnet-5-5 (default), claude-opus-5-5 for best accuracy, claude-haiku-5-5 for lowest cost",
                                   "Enter cost per image (USD) → Save → Test"],
                      "fields": [_f("api_key", "API Key", "API Key"),
                                 _f("model", "মডেল", "Model", secret=False),
                                 _f("cost_per_image_usd", "ছবি প্রতি খরচ (USD)", "Cost per image (USD)", secret=False)],
                      "test": "test_anthropic"},
    "vision_openai": {"name": "OpenAI vision (image in chat)", "category": "AI",
                      "unlocks_bn": "চ্যাটে ছবি: OpenAI দিয়ে ছবি পড়ে উত্তর।",
                      "unlocks_en": "Image in chat: answers about a photo with OpenAI.",
                      "guide_bn": ["platform.openai.com → API keys → Create",
                                   "মডেল: আপনার অ্যাকাউন্টের ভিশন-সক্ষম মডেল (যেমন gpt-4o-mini)",
                                   "ছবি প্রতি খরচ (USD) লিখুন → Save → Test"],
                      "guide_en": ["platform.openai.com → API keys → Create",
                                   "Model: a vision-capable model on your account (e.g. gpt-4o-mini)",
                                   "Enter cost per image (USD) → Save → Test"],
                      "fields": [_f("api_key", "API Key", "API Key"),
                                 _f("model", "মডেল", "Model", secret=False),
                                 _f("cost_per_image_usd", "ছবি প্রতি খরচ (USD)", "Cost per image (USD)", secret=False)],
                      "test": "test_openai"},
    "vision_gemini": {"name": "Gemini vision (image in chat)", "category": "AI",
                      "unlocks_bn": "চ্যাটে ছবি: Gemini দিয়ে ছবি পড়ে উত্তর।",
                      "unlocks_en": "Image in chat: answers about a photo with Gemini.",
                      "guide_bn": ["aistudio.google.com → Get API key (বিলিং চালু রাখুন)",
                                   "মডেল: gemini-3.5-flash-lite (বা আপনার অ্যাকাউন্টের মডেল)",
                                   "ছবি প্রতি খরচ (USD) লিখুন → Save → Test"],
                      "guide_en": ["aistudio.google.com → Get API key (billing on)",
                                   "Model: gemini-3.5-flash-lite (or the model on your account)",
                                   "Enter cost per image (USD) → Save → Test"],
                      "fields": [_f("api_key", "API Key", "API Key"),
                                 _f("model", "মডেল", "Model", secret=False),
                                 _f("cost_per_image_usd", "ছবি প্রতি খরচ (USD)", "Cost per image (USD)", secret=False)],
                      "test": "test_gemini"},
    # ---- /h1-home ----
    # ---- g1-bizagent ---- customer voice notes in the seller's AI agent
    "voice_transcribe": {"name": "Voice-note transcription (Business AI agent)", "category": "AI",
                         "unlocks_bn": "বিজনেস AI এজেন্ট: গ্রাহকের ভয়েস মেসেজ লেখায় রূপান্তর করে উত্তর দেয়।",
                         "unlocks_en": "Business AI agent: turns a customer's voice note into text and answers it.",
                         "guide_bn": ["platform.openai.com → API keys → Create (Audio চালু থাকতে হবে)",
                                      "মডেল: gpt-4o-mini-transcribe (ডিফল্ট) বা whisper-1",
                                      "মিনিট প্রতি খরচ (USD) লিখুন → Save → Test"],
                         "guide_en": ["platform.openai.com → API keys → Create (Audio enabled)",
                                      "Model: gpt-4o-mini-transcribe (default) or whisper-1",
                                      "Enter cost per minute (USD) → Save → Test"],
                         "fields": [_f("api_key", "API Key", "API Key"),
                                    _f("model", "মডেল", "Model", secret=False),
                                    _f("cost_per_minute_usd", "মিনিট প্রতি খরচ (USD)", "Cost per minute (USD)", secret=False)],
                         "test": "test_openai"},
    # ---- /g1-bizagent ----
    "news": {"name": "News", "category": "Media",
             "unlocks_bn": "সকালের ব্রিফিং-এ খবরের শিরোনাম।", "unlocks_en": "Headlines in the morning briefing.",
             "guide_bn": ["newsapi.org (বা অনুরূপ) → API key → পেস্ট → Save (key ছাড়া RSS fallback)"],
             "guide_en": ["newsapi.org (or similar) → API key → paste → Save (RSS fallback if no key)"],
             "fields": [_f("provider", "Provider", "Provider", secret=False), _f("api_key", "API Key", "API Key")],
             "test": None},
    # ---- p4-world ---- Daily info and services: live web search answers, sports scores,
    # job alerts. Each is HIDDEN for users until connected (no fake data).
    "web_search": {
        "name": "Web search (live AI answers with sources)", "category": "AI",
        "unlocks_bn": "আজকের তথ্য ও সেবা → “যেকোনো প্রশ্ন”: লাইভ ওয়েব সার্চ করে সূত্রসহ ([১][২]) বাংলা/ইংরেজি উত্তর। প্রতি উত্তরে ক্রেডিট কাটে (web_answer)।",
        "unlocks_en": "Daily info and services → “Ask anything”: live web search answers with numbered sources [1][2], Bangla/English. Each answer costs credits (web_answer).",
        "guide_bn": ["প্রোভাইডার বাছুন: brave (api-dashboard.search.brave.com → API key) অথবা tavily (app.tavily.com → API key)",
                     "provider ঘরে brave বা tavily লিখুন, ওই প্রোভাইডারের key পেস্ট করুন",
                     "সার্চ প্রতি খরচ (USD) লিখুন — Brave ≈ 0.005, Tavily ≈ 0.008",
                     "AI উত্তরের জন্য Anthropic key আগে থেকেই থাকতে হবে → Save → Test",
                     "বিস্তারিত: owner_actions/UNSEEN_WORLD_KEYS_BN.md"],
        "guide_en": ["Pick a provider: brave (api-dashboard.search.brave.com → API key) or tavily (app.tavily.com → API key)",
                     "Type brave or tavily in Provider and paste that provider's key",
                     "Enter cost per search (USD) — Brave ≈ 0.005, Tavily ≈ 0.008",
                     "The Anthropic key must already be connected for the AI answer → Save → Test",
                     "Details: owner_actions/UNSEEN_WORLD_KEYS_BN.md"],
        "fields": [_f("provider", "প্রোভাইডার (brave / tavily)", "Provider (brave / tavily)", secret=False),
                   _f("brave_api_key", "Brave API key", "Brave API key"),
                   _f("tavily_api_key", "Tavily API key", "Tavily API key"),
                   _f("cost_per_search_usd", "সার্চ প্রতি খরচ (USD)", "Cost per search (USD)", secret=False)],
        "test": "test_web_search"},
    "sports_football": {
        "name": "Football live scores (API-Football)", "category": "Media",
        "unlocks_bn": "আজকের কার্ড: ফুটবলের লাইভ স্কোর (লাইসেন্সকৃত API)। key ছাড়া কার্ডটি লুকানো থাকে।",
        "unlocks_en": "Today cards: live football scores (licensed API). Hidden until a key is added.",
        "guide_bn": ["dashboard.api-football.com-এ অ্যাকাউন্ট খুলুন (ফ্রি: দিনে ১০০ কল)", "API key কপি → পেস্ট",
                     "কল প্রতি খরচ (USD) লিখুন (ফ্রি প্ল্যানে 0) → Save → Test"],
        "guide_en": ["Create an account at dashboard.api-football.com (free: 100 calls/day)", "Copy the API key → paste",
                     "Enter cost per call (USD) (0 on the free plan) → Save → Test"],
        "fields": [_f("api_key", "API Key", "API Key"),
                   _f("cost_per_call_usd", "কল প্রতি খরচ (USD)", "Cost per call (USD)", secret=False)],
        "test": "test_sports_football"},
    "sports_cricket": {
        "name": "Cricket live scores (CricketData.org)", "category": "Media",
        "unlocks_bn": "আজকের কার্ড: ক্রিকেটের লাইভ স্কোর (লাইসেন্সকৃত API)। key ছাড়া কার্ডটি লুকানো থাকে।",
        "unlocks_en": "Today cards: live cricket scores (licensed API). Hidden until a key is added.",
        "guide_bn": ["cricketdata.org-এ সাইন আপ → API key (ফ্রি: দিনে ১০০ হিট)", "key পেস্ট করুন",
                     "কল প্রতি খরচ (USD) লিখুন → Save → Test"],
        "guide_en": ["Sign up at cricketdata.org → API key (free: 100 hits/day)", "Paste the key",
                     "Enter cost per call (USD) → Save → Test"],
        "fields": [_f("api_key", "API Key", "API Key"),
                   _f("cost_per_call_usd", "কল প্রতি খরচ (USD)", "Cost per call (USD)", secret=False)],
        "test": "test_sports_cricket"},
    "jobs_careerjet": {
        "name": "Job alerts (Careerjet publisher API)", "category": "Media",
        "unlocks_bn": "চাকরির হাব: ব্যবহারকারীর বেছে নেওয়া ধরনে দিনে সর্বোচ্চ ১টি চাকরির সতর্কতা (শুধু শিরোনাম + লিংক)।",
        "unlocks_en": "Jobs hub: at most 1 job alert a day for the job types the user picked (title + link only).",
        "guide_bn": ["careerjet.com → Partners/Publishers → অ্যাকাউন্ট খুলুন", "Publisher API key কপি → পেস্ট → Save → Test"],
        "guide_en": ["careerjet.com → Partners/Publishers → create an account", "Copy the publisher API key → paste → Save → Test"],
        "fields": [_f("api_key", "Publisher API key", "Publisher API key")],
        "test": "test_jobs_careerjet"},
    "jobs_reliefweb": {
        "name": "NGO / UN jobs in Bangladesh (ReliefWeb API, UN OCHA)", "category": "Media",
        "unlocks_bn": "জব হান্টার: বাংলাদেশের এনজিও ও জাতিসংঘের চাকরি (শিরোনাম, সংস্থা, শহর, শেষ তারিখ + ReliefWeb-এর লিংক)। বিনা খরচে; শুধু অনুমোদিত appname লাগে।",
        "unlocks_en": "Job Hunter: NGO and UN jobs in Bangladesh (title, organisation, city, closing date + ReliefWeb link). Free; needs only an approved appname.",
        "guide_bn": ["apidoc.reliefweb.int → \"request an appname\" ফর্ম পূরণ করুন (অ্যাপ: Assisto, ব্যবহার: বাংলাদেশের চাকরির তালিকা লিংকসহ দেখানো)",
                     "ReliefWeb ইমেইলে অনুমোদন দিলে সেই appname এখানে পেস্ট করুন → Save → Test"],
        "guide_en": ["apidoc.reliefweb.int → fill the \"request an appname\" form (app: Assisto; use: show Bangladesh job listings with a link back)",
                     "When ReliefWeb approves it by email, paste that appname here → Save → Test"],
        "fields": [_f("appname", "Approved appname", "Approved appname", secret=False)],
        "test": "test_jobs_reliefweb"},
    # ---- /p4-world ----
    # ---- t9-turnscale ---- managed-TURN overflow (OFF by default)
    "turn_overflow": {
        "name": "Managed TURN overflow (Cloudflare Calls)", "category": "Calls",
        "unlocks_bn": "আমাদের কল-রিলে সার্ভার ভরে গেলে (বা বন্ধ থাকলে) বাড়তি কল Cloudflare-এর TURN দিয়ে চলবে। ডিফল্ট বন্ধ; এতে প্রতি GB খরচ আছে।",
        "unlocks_en": "When our own call relay is near full (or down), extra calls relay through Cloudflare's TURN. Off by default; it is billed per GB.",
        "guide_bn": ["dash.cloudflare.com → Calls → TURN → Create TURN key",
                     "Turn Token ID লিখুন (key_id) ও API Token পেস্ট করুন",
                     "mode: overflow (শুধু ভরে গেলে) বা always; threshold_pct: যেমন 70",
                     "enabled: on লিখুন → Save → Test (সফল হলে চালু হবে)",
                     "বন্ধ করতে enabled: off লিখে Save করুন"],
        "guide_en": ["dash.cloudflare.com → Calls → TURN → Create TURN key",
                     "Enter the Turn Token ID (key_id) and paste the API Token",
                     "mode: overflow (only when ours is near full) or always; threshold_pct e.g. 70",
                     "enabled: on → Save → Test (active only after a passing test)",
                     "To switch off: enabled: off → Save"],
        "fields": [_f("key_id", "Turn Token ID", "Turn Token ID", secret=False),
                   _f("api_token", "API Token", "API Token"),
                   _f("mode", "মোড (overflow/always)", "Mode (overflow/always)", secret=False),
                   _f("threshold_pct", "সীমা % (যেমন 70)", "Threshold % (e.g. 70)", secret=False),
                   _f("enabled", "চালু (on/off)", "Enabled (on/off)", secret=False)],
        "test": "test_turn_overflow"},
}


# ---------------------------------------------------------------- store API
# speed-16-37: a READ-ONLY request that asks about many integrations (GET
# photo-studio/config asked ~45 times: the image providers + AdMob, once per
# feature) reads the Integration table ONCE inside read_scope(); get() still
# decrypts a fresh dict per call. Outside the scope nothing changes. Never
# use it around code that saves an integration.
_ROWS_MEMO = contextvars.ContextVar("assisto_integration_rows_memo", default=None)


class read_scope:
    def __enter__(self):
        self._tok = _ROWS_MEMO.set({})
        return self

    def __exit__(self, *exc):
        _ROWS_MEMO.reset(self._tok)
        return False


def _first(slug):
    from .models import Integration
    memo = _ROWS_MEMO.get()
    if memo is None:
        return Integration.objects.filter(slug=slug).first()
    if "rows" not in memo:
        memo["rows"] = {o.slug: o for o in Integration.objects.all()}   # slug is unique
    return memo["rows"].get(slug)


def _row(slug):
    from .models import Integration
    obj, _ = Integration.objects.get_or_create(slug=slug)
    return obj


def get(slug: str) -> dict:
    """Decrypted config for a slug (for feature use). Empty dict if unset."""
    if slug not in REGISTRY:
        return {}
    obj = _first(slug)
    return _decrypt(obj.enc_blob) if obj else {}


def is_enabled(slug: str) -> bool:
    """A feature should use this to decide active vs 'Available when ___'."""
    obj = _first(slug)
    return bool(obj and obj.status == "working")


def save(slug: str, data: dict):
    if slug not in REGISTRY:
        raise ValueError("unknown integration")
    obj = _row(slug)
    # merge: keep existing secret fields the owner didn't re-enter (blank)
    cur = _decrypt(obj.enc_blob)
    merged = dict(cur)
    choices = {f["key"]: f["choices"] for f in REGISTRY[slug]["fields"] if f.get("choices")}
    for k, v in data.items():
        if k in choices and v not in ("", None):
            v = str(v).strip().lower()
            if v not in choices[k]:
                raise ValueError("bad choice")
        if v != "" and v is not None:
            merged[k] = v
    obj.enc_blob = _encrypt(merged)
    obj.save(update_fields=["enc_blob", "updated_at"])
    return obj


# smsotp: tests that accept a number / address the owner typed ("Send test")
TEST_TO_FNS = ("test_sms_gateway", "test_sms", "test_smtp_email")


def test(slug: str, test_to: str = "") -> tuple:
    """Run the connection test. Returns (status, detail). Honest: a feature
    without an automated test is marked 'working' only as 'saved' (verified on
    first real use). `test_to` = the phone / email the owner typed for a real
    "Send test SMS / email" (SMS and email entries only)."""
    meta = REGISTRY.get(slug)
    if not meta:
        return ("failing", "unknown integration")
    cfg = get(slug)
    if not cfg:
        return ("not_set", "কোনো তথ্য দেওয়া হয়নি / nothing entered")
    fn = meta.get("test")
    obj = _row(slug)
    if not fn:
        status, detail = ("working", "সেভ হয়েছে — প্রথম ব্যবহারে যাচাই হবে / saved — verified on first use")
    else:
        try:
            if fn in TEST_TO_FNS:
                ok, detail = globals()[fn](cfg, test_to=test_to, slug=slug)
            else:
                ok, detail = globals()[fn](cfg)
            status = "working" if ok else "failing"
        except Exception as e:  # noqa: BLE001
            status, detail = ("failing", str(e)[:280])
    detail = redact(slug, detail, cfg)
    obj.status = status
    obj.detail = detail[:300]
    obj.last_tested = timezone.now()
    obj.save(update_fields=["status", "detail", "last_tested", "updated_at"])
    return (status, detail)


def redact(slug, text, cfg=None):
    """imou-real: no saved secret value (or its last 4+ characters run) ever
    reaches a test detail, a log line or an exception text shown in Owner
    Admin — replaced by '***'."""
    text = str(text or "")
    meta = REGISTRY.get(slug) or {}
    cfg = cfg if cfg is not None else get(slug)
    for f in meta.get("fields") or []:
        v = str((cfg or {}).get(f["key"]) or "")
        if f.get("secret") and len(v) >= 6 and v in text:
            text = text.replace(v, "***")
    return text


# imou-real: the result of a REAL vendor call outside the Test button (a
# token refresh while working, the readiness check) — shown on the card so
# an old green never hides a key that stopped working. Never changes
# `status` (the feature gate): a passing call later clears it.
RUNTIME_FAIL = "runtime FAIL "
RUNTIME_OK = "runtime OK"
_RUNTIME_REPEAT_S = 300


def _code_of(detail):
    m = re.search(r"\b([A-Z]{2,4}\d{3,4}|http_\d{3}|\d{5}|no_token|bad_json|not_configured|"
                  r"missing keys|token_expired|network)\b", str(detail or ""))
    return m.group(1) if m else ""


def record_check(slug, ok, code="", source="token"):
    """Remember a real call's outcome on the integration card. ok=False with a
    short vendor code (never a message that could echo a key). Network
    blips are not the key's fault -> ignored. Never raises."""
    try:
        if slug not in REGISTRY:
            return None
        code = re.sub(r"[^A-Za-z0-9_]", "", str(code or ""))[:24]
        if not ok and (code in ("network", "") or code.startswith("http_5")):
            return None
        from .models import Integration
        obj = Integration.objects.filter(slug=slug).first()
        if obj is None:
            return None
        now = timezone.now()
        if ok:
            if not obj.detail.startswith(RUNTIME_FAIL):
                return None                    # nothing red to clear: no write
            detail = "%s · %s" % (RUNTIME_OK, source)
        else:
            detail = "%s%s · %s" % (RUNTIME_FAIL, code, source)
            if (obj.detail == detail and obj.last_tested and
                    (now - obj.last_tested).total_seconds() < _RUNTIME_REPEAT_S):
                return None
        Integration.objects.filter(pk=obj.pk).update(detail=detail[:300], last_tested=now)
        return detail
    except Exception:  # noqa: BLE001 - bookkeeping never breaks a camera call
        return None


def card_state(obj, lang="bn"):
    """(display status, badge) for the card: the LAST real result with its
    time — "১২:০৮ · OK" / "১২:০৮ · ব্যর্থ PRM0016"."""
    if obj is None:
        return "not_set", ""
    status, detail = obj.status, obj.detail or ""
    failed = status == "failing" or detail.startswith(RUNTIME_FAIL)
    if status == "working" and detail.startswith(RUNTIME_FAIL):
        status = "failing"
    if not obj.last_tested:
        return status, ""
    hm = timezone.localtime(obj.last_tested).strftime("%H:%M")
    if lang == "bn":
        hm = hm.translate(str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯"))
    if status == "not_set":
        return status, ""
    code = _code_of(detail) if failed else ""
    if failed:
        return status, ("%s · ব্যর্থ %s" % (hm, code) if lang == "bn" else "%s · failed %s" % (hm, code)).strip()
    return status, "%s · OK" % hm


def _status_label(status, lang):
    """Honest, owner-readable state. 'connected' means at least one key is saved
    and the last test (if any) did not fail; features gate on is_enabled()."""
    return {
        "working": ("সংযুক্ত / CONNECTED", "CONNECTED"),
        "failing": ("ব্যর্থ — ঠিক করুন / NOT WORKING", "NOT WORKING"),
        "not_set": ("সংযুক্ত নয় / NOT CONNECTED", "NOT CONNECTED"),
    }[status][0 if lang == "bn" else 1]


def list_all(lang="bn") -> list:
    """Owner-facing list: metadata + status + last-checked + how-to-connect doc,
    NEVER raw secrets (masked). Honest states only."""
    from .models import Integration
    rows = {o.slug: o for o in Integration.objects.all()}
    out = []
    for slug, meta in REGISTRY.items():
        obj = rows.get(slug)
        cfg = _decrypt(obj.enc_blob) if obj else {}
        fields = []
        any_set = False
        for f in meta["fields"]:
            has = bool(cfg.get(f["key"]))
            any_set = any_set or has
            fields.append({
                "key": f["key"],
                "label": f["label_bn"] if lang == "bn" else f["label_en"],
                "secret": f["secret"],
                "set": has,
                "masked": masked_value(f, cfg.get(f["key"])) if has else "",
                "write_only": bool(f.get("write_only")),
                "choices": f.get("choices") or [],
                "value": "" if f["secret"] else str(cfg.get(f["key"]) or ""),
            })
        status, badge = card_state(obj, lang)
        last = obj.last_tested if obj else None
        out.append({
            "slug": slug,
            "name": meta["name"],
            "category": meta["category"],
            "unlocks": meta["unlocks_bn"] if lang == "bn" else meta["unlocks_en"],
            "guide": meta["guide_bn"] if lang == "bn" else meta["guide_en"],
            "fields": fields,
            "status": status,
            "status_label": _status_label(status, lang),
            "connected": status == "working",
            "any_key_saved": any_set,
            "detail": obj.detail if obj else "",
            "badge": badge,
            "last_tested": last.isoformat() if last else "",
            "last_tested_human": (timezone.localtime(last).strftime("%Y-%m-%d %H:%M")
                                  if last else ("কখনো পরীক্ষা হয়নি / never checked"
                                                if lang == "bn" else "never checked")),
            "doc": _DOC,
            # cctvconnect: brand-cloud free-quota use this month ("" = none)
            "usage": _vendor_usage(slug, lang),
            # publicurl: the public https callback link + "Rotate" (owner only)
            "callback_url": _callback_url(slug, cfg),
            "testable": bool(meta.get("test")),
            # smsotp: entries with a "Send test SMS / email" box
            "test_to_kind": ("email" if meta.get("test") == "test_smtp_email" else
                             "phone" if meta.get("test") in ("test_sms_gateway", "test_sms")
                             else ""),
        })
    return out


def summary(lang="bn") -> dict:
    """Dashboard roll-up for the owner: counts per state + per category."""
    rows = list_all(lang)
    counts = {"connected": 0, "not_working": 0, "not_connected": 0, "total": len(rows)}
    by_cat = {}
    for r in rows:
        if r["status"] == "working":
            counts["connected"] += 1
        elif r["status"] == "failing":
            counts["not_working"] += 1
        else:
            counts["not_connected"] += 1
        c = by_cat.setdefault(r["category"], {"connected": 0, "total": 0})
        c["total"] += 1
        if r["status"] == "working":
            c["connected"] += 1
    return {"counts": counts, "by_category": by_cat}


# ---------------------------------------------------------------- tests
def test_anthropic(cfg):
    """Free check through the official SDK (list models — no tokens)."""
    key = cfg.get("api_key", "")
    if not key.startswith("sk-"):
        return (False, "কি ফরম্যাট ভুল / key format looks wrong")
    try:
        import anthropic
    except ImportError:
        return (False, "anthropic SDK missing")
    client = anthropic.Anthropic(api_key=key, timeout=15, max_retries=0)
    try:
        client.models.list(limit=1)
        return (True, "✓ কাজ করছে / working")
    except anthropic.RateLimitError:          # reached the API — key is valid
        return (True, "✓ কি বৈধ / key valid")
    except anthropic.APIStatusError as e:
        return (False, f"HTTP {e.status_code}")
    except anthropic.APIConnectionError:
        return (False, "সংযোগ হয়নি / connection failed")


def test_gemini(cfg):
    import urllib.request
    key = cfg.get("api_key", "")
    req = urllib.request.Request(
        "https://generativelanguage.googleapis.com/v1beta/models?pageSize=1",
        headers={"x-goog-api-key": key})
    try:
        urllib.request.urlopen(req, timeout=15)
    except urllib.error.HTTPError as e:
        return (False, f"HTTP {e.code}")
    try:
        from . import gemini_breaker as GB
        if GB.is_open():
            # geminioff: the key is fine but answers need prepaid credit; the
            # breaker's daily check turns Gemini back on by itself
            return (True, "✓ key works — answers paused: prepaid credit empty (402); "
                          "checked once a day")
    except Exception:  # noqa: BLE001
        pass
    return (True, "✓ working")


def test_openai(cfg):
    import urllib.request
    key = cfg.get("api_key", "")
    req = urllib.request.Request("https://api.openai.com/v1/models",
                                 headers={"Authorization": f"Bearer {key}"})
    try:
        urllib.request.urlopen(req, timeout=15)
        return (True, "✓ working")
    except urllib.error.HTTPError as e:
        return (False, f"HTTP {e.code}")


# placesnew (owner 3 Nov 19:55): new Google Cloud projects cannot enable the
# LEGACY Places web service (the old /place/ endpoints), so a valid key restricted to
# Places API (New) + Geocoding got REQUEST_DENIED. Test both APIs the app uses,
# each with its own result and Google's own reason; never echo the key.
_GOOGLE_REASON_BN = {
    "REQUEST_DENIED": "অনুরোধ বাতিল — এই কি-তে এই API চালু নেই বা কি-র সীমাবদ্ধতা মিলছে না",
    "PERMISSION_DENIED": "অনুমতি নেই — Cloud Console-এ এই API চালু করুন ও কি-র API তালিকায় যোগ করুন",
    "API_KEY_INVALID": "কি সঠিক নয়",
    "INVALID_ARGUMENT": "অনুরোধ ঠিক নয়",
    "OVER_QUERY_LIMIT": "দৈনিক সীমা শেষ বা বিলিং চালু নেই",
    "RESOURCE_EXHAUSTED": "দৈনিক সীমা শেষ বা বিলিং চালু নেই",
    "BILLING_DISABLED": "এই প্রজেক্টে বিলিং চালু নেই",
}


def _google_reason(status, message, key):
    msg = str(message or "").replace(key, "•••") if key else str(message or "")
    bn = _GOOGLE_REASON_BN.get(status or "", "Google ত্রুটি")
    return "%s (%s)%s" % (bn, status or "error", (" — " + msg[:160]) if msg else "")


def _google_call(req, key):
    import json as _j
    import urllib.request
    try:
        r = urllib.request.urlopen(req, timeout=15)
        return 200, _j.loads(r.read().decode("utf-8", "replace") or "{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, _j.loads(e.read().decode("utf-8", "replace") or "{}")
        except Exception:  # noqa: BLE001
            return e.code, {}
    except Exception as e:  # noqa: BLE001  (network: never include the URL — it may hold the key)
        return 0, {"error": {"status": "NETWORK", "message": type(e).__name__}}


def _test_places_new(key):
    import json as _j
    import urllib.request
    req = urllib.request.Request(
        "https://places.googleapis.com/v1/places:searchText",
        data=_j.dumps({"textQuery": "hospital Dhaka", "maxResultCount": 1}).encode(),
        headers={"Content-Type": "application/json", "X-Goog-Api-Key": key,
                 "X-Goog-FieldMask": "places.id"}, method="POST")
    code, body = _google_call(req, key)
    if code == 200 and "error" not in body:
        return True, "✓ Places API (New) চলছে / working"
    err = body.get("error") or {}
    return False, "Places API (New): " + _google_reason(err.get("status"), err.get("message"), key)


def _test_geocoding(key):
    import urllib.parse
    import urllib.request
    url = ("https://maps.googleapis.com/maps/api/geocode/json?" +
           urllib.parse.urlencode({"address": "Dhaka", "key": key}))
    code, body = _google_call(urllib.request.Request(url), key)
    st = body.get("status") or ((body.get("error") or {}).get("status"))
    if st in ("OK", "ZERO_RESULTS"):
        return True, "✓ Geocoding API চলছে / working"
    return False, "Geocoding API: " + _google_reason(
        st, body.get("error_message") or (body.get("error") or {}).get("message"), key)


def test_google_places(cfg):
    key = str(cfg.get("api_key", "")).strip()
    ok1, d1 = _test_places_new(key)
    ok2, d2 = _test_geocoding(key)
    return (ok1 and ok2, (d1 + " · " + d2).replace(key, "•••") if key else d1 + " · " + d2)


def test_google_maps_server(cfg):
    """mapscost: ONE reverse-geocode of Zero Point, Dhaka (inside the free
    monthly cap). Uses maps_cost.HTTP so CI mocks it."""
    import urllib.error
    import urllib.parse as _up
    from . import maps_cost as MC
    q = _up.urlencode({"latlng": "23.7286,90.4106", "key": cfg.get("api_key", "")})
    try:
        body = MC.HTTP("https://maps.googleapis.com/maps/api/geocode/json?" + q)
    except urllib.error.HTTPError as e:
        return (False, f"HTTP {e.code}")
    st = body.get("status")
    if st in ("OK", "ZERO_RESULTS"):
        return (True, "✓ working")
    return (False, ("%s %s" % (st or "error", body.get("error_message") or "")).strip()[:280])


def test_spotify(cfg):
    import urllib.request
    import urllib.parse
    import base64
    cid = cfg.get("client_id", "")
    sec = cfg.get("client_secret", "")
    auth = base64.b64encode(f"{cid}:{sec}".encode()).decode()
    req = urllib.request.Request(
        "https://accounts.spotify.com/api/token",
        data=urllib.parse.urlencode({"grant_type": "client_credentials"}).encode(),
        headers={"Authorization": f"Basic {auth}",
                 "Content-Type": "application/x-www-form-urlencoded"})
    try:
        urllib.request.urlopen(req, timeout=15)
        return (True, "✓ working")
    except urllib.error.HTTPError as e:
        return (False, f"HTTP {e.code}")


def test_admob(cfg):
    """Format check only (AdMob has no server-side 'ping'): App ID looks like
    ca-app-pub-<16 digits>~<digits>, each unit like ca-app-pub-<16>/<digits>.
    Google's public TEST IDs are refused so 'working' always means real IDs."""
    from .logic import ads as _ads
    ok, why = _ads.validate_admob_ids(cfg)
    return ok, why


# ---- playaudit2 ----
_SHA256_FP = re.compile(r"^[0-9A-F]{2}(:[0-9A-F]{2}){31}$")


def app_link_fingerprints(raw: str) -> list:
    """Comma/space separated SHA-256 cert fingerprints -> normalised list
    (upper-case AA:BB:… form; a bare 64-hex string gets its colons). Invalid
    entries are dropped, duplicates removed, order kept."""
    out = []
    for x in re.split(r"[,\s]+", raw or ""):
        x = x.strip().upper()
        if re.fullmatch(r"[0-9A-F]{64}", x):
            x = ":".join(x[i:i + 2] for i in range(0, 64, 2))
        if _SHA256_FP.match(x) and x not in out:
            out.append(x)
    return out


def test_android_app_links(cfg):
    raw = cfg.get("sha256_fingerprints", "")
    fps = app_link_fingerprints(raw)
    bad = [x for x in re.split(r"[,\s]+", raw or "")
           if x.strip() and not app_link_fingerprints(x)]
    if not fps:
        return (False, "SHA-256 ঠিক নয় (৩২ জোড়া হেক্স, যেমন AB:CD:…) / not a SHA-256 fingerprint")
    if bad:
        return (False, "কিছু মান ঠিক নয় / some values are not SHA-256 fingerprints")
    return (True, "✓ %d fingerprint(s) — lifeassisto.com/.well-known/assetlinks.json" % len(fps))


# ---- ps1-photo ----
def test_replicate(cfg):
    import urllib.request
    tok = cfg.get("api_token", "")
    req = urllib.request.Request("https://api.replicate.com/v1/account",
                                 headers={"Authorization": f"Bearer {tok}"})
    try:
        urllib.request.urlopen(req, timeout=15)
        return (True, "✓ working")
    except urllib.error.HTTPError as e:
        return (False, f"HTTP {e.code}")


def test_youtube(cfg):
    """a3-voice: one real search (costs 100 quota units)."""
    from . import views_voice
    key = (cfg.get("api_key") or "").strip()
    if not key:
        return (False, "API key missing")
    try:
        r = views_voice.youtube_search(key, "Bangla song")
    except Exception as e:  # noqa: BLE001
        return (False, str(e)[:200])
    return (True, "✓ working") if r else (False, "no result")


# ---- o1-otp ----
def test_sms(cfg, test_to="", slug="sms"):
    """Honest SMS gateway check (core/sms_gateway.HttpSmsAdapter.check): config
    complete + a real balance call OR one real test SMS. Never 'working' on a
    format check alone."""
    from .sms_gateway import HttpSmsAdapter
    return HttpSmsAdapter(cfg).check(test_to=test_to or None)


def test_sms_gateway(cfg, test_to="", slug=""):
    """smsotp: dedicated gateway entries — "Send test SMS" to the typed number
    (one real SMS), else the gateway's balance/account call."""
    from . import sms_gateway
    return sms_gateway.make(slug, cfg).check(test_to=test_to or None)


def test_smtp_email(cfg, test_to="", slug="smtp_email"):
    """smsotp: SMTP login check (STARTTLS + AUTH, no mail) or, with a typed
    address, ONE real test email."""
    from . import email_sender
    return email_sender.check(cfg, test_to=test_to or None)


# ---- pay1 ----
def test_eps(cfg):
    from .payments import eps
    g = eps.EpsGateway()
    g.c = cfg
    return g.test()


def test_play_billing(cfg):
    """Honest: a real OAuth token exchange with the pasted service account."""
    from .payments import play
    import json as _json
    sa = cfg.get("service_account_json")
    try:
        sa = _json.loads(sa) if isinstance(sa, str) else sa
    except ValueError:
        return False, "service account JSON is not valid JSON"
    if not (isinstance(sa, dict) and sa.get("client_email") and sa.get("private_key")):
        return False, "service account JSON needs client_email + private_key"
    c = {"sa": sa, "package_name": (cfg.get("package_name") or "com.assisto.assisto")}
    try:
        play.reset_cache()
        tok = play.access_token(c)
    except play.PlayError as e:
        return False, "Google OAuth: %s %s" % (e.reason, e.detail)
    except Exception as e:  # noqa: BLE001
        return False, "Google OAuth: %s" % type(e).__name__
    # A token is not enough: ask the purchases API about a fake token. Google
    # answers 400 "Invalid Value" only when the account MAY read purchases;
    # 401/403 = Play Console permission missing (or not yet propagated).
    try:
        from urllib.parse import quote
        url = "%s/%s/purchases/subscriptionsv2/tokens/permission-check" % (
            play.API, quote(c["package_name"], safe=""))
        st, _js = play._http("GET", url, None, {"Authorization": "Bearer " + tok})
    except Exception as e:  # noqa: BLE001
        return False, "Play API: %s" % type(e).__name__
    if st in (401, 403):
        return False, ("টোকেন ঠিক আছে, কিন্তু Play Console-এ কেনা দেখার অনুমতি নেই "
                       "(নতুন অ্যাকাউন্টে কয়েক ঘণ্টা লাগতে পারে) / token OK but no Play "
                       "Console permission for purchases yet (%s)" % sa["client_email"])
    return True, "✓ Google Play API টোকেন ও কেনা-যাচাইয়ের অনুমতি ঠিক / token + purchases permission OK (%s)" % sa["client_email"]
# ---- /pay1 ----
# ---- t9-turnscale ----
def test_turn_overflow(cfg):
    """Mint ONE short-lived (5 min) credential from Cloudflare Calls TURN with
    the saved key (real API call). Passing = the provider handed back a TURN
    entry with a username — only then can overflow switch on."""
    from . import turn_pool
    key_id = (cfg.get("key_id") or "").strip()
    token = (cfg.get("api_token") or "").strip()
    if not (key_id and token):
        return (False, "Turn Token ID and API Token are both needed")
    try:
        ice = turn_pool.cf_generate(key_id, token, 300)
    except Exception as e:  # noqa: BLE001
        return (False, ("provider error: %s" % e)[:200])
    if any("username" in e for e in ice):
        on = turn_pool._truthy(cfg.get("enabled"))
        return (True, "✓ credentials minted" + ("" if on else " — enabled is off, overflow stays OFF"))
    return (False, "no TURN credentials in the provider response")


# ---- p4-world ---- each test makes ONE real provider call via world_service.
def test_web_search(cfg):
    from . import world_service
    return world_service.test_search(cfg)


def test_sports_football(cfg):
    from . import world_service
    return world_service.test_sports("football", cfg)


def test_sports_cricket(cfg):
    from . import world_service
    return world_service.test_sports("cricket", cfg)


def test_jobs_careerjet(cfg):
    from . import world_service
    return world_service.test_careerjet(cfg)


def test_jobs_reliefweb(cfg):
    from . import career_service
    return career_service.test_reliefweb(cfg)
# ---- /p4-world ----


def test_imou(cfg, http=None):
    """cctv1: an access token proves appId + appSecret are right."""
    from .logic.imou import ImouClient, ImouError
    c = ImouClient(cfg.get("app_id"), cfg.get("app_secret"), cfg.get("api_base"),
                   http=http)
    try:
        c.call("accessToken")
    except ImouError as e:
        return False, "Imou: %s %s" % (e.code, e.msg)
    # cctvconnect: OAuth project keys, when saved, must be accepted too
    if cfg.get("oauth_ak") or cfg.get("oauth_sk") or cfg.get("oauth_h5_url"):
        from .logic import cctv_connect as CC
        ok, detail = CC.imou_oauth_check(cfg, http=http)
        return ok, "Imou access token OK; " + detail
    return True, "Imou access token OK"


DOLYNK_API_BASE = "https://open-api-sg.dolynkcloud.com"
DOLYNK_PRODUCT_ID = "212808822"


def test_dolynk(cfg, http=None):
    """dolynkreal: a SIGNED "Obtaining AppAccessToken" call with the saved
    keys (Doc Center "Calling API"). "DoLynk sign-in OK" switches the camera
    link on; any other answer shows the vendor's code (never a key)."""
    if not (cfg.get("access_key") or "").strip() or not (cfg.get("secret_key") or "").strip():
        return False, "DoLynk: Access Key and Secret Access Key are both needed"
    base = (cfg.get("api_base") or DOLYNK_API_BASE).strip().rstrip("/")
    if not base.startswith("https://") or not base.split("/")[2].endswith(".dolynkcloud.com"):
        return False, "DoLynk: API base must be an https://….dolynkcloud.com address"
    from .logic import cctv_connect as CC
    return CC.dolynk_signin(cfg, http=http)


def test_dolynk_arc(cfg, http=None):
    """dolynkreal: Open ARC — signed token + the ARC account login."""
    from .logic import cctv_connect as CC
    return CC.dolynk_signin(cfg, http=http, arc=True)


def test_tuya(cfg, http=None):
    """cctvact: a project token proves Access ID + Secret + data centre."""
    from .logic.tuya import TuyaClient, TuyaError
    c = TuyaClient(cfg.get("access_id"), cfg.get("access_secret"),
                   (cfg.get("region") or "in").strip().lower(), http=http)
    try:
        c.access_token()
    except TuyaError as e:
        return False, "Tuya: %s %s" % (e.code, e.msg)
    return True, "Tuya token OK (%s)" % c.region


def test_ezviz(cfg, http=None):
    """cashguard: an access token proves the AppKey + Secret are right."""
    from .logic.ezviz import EzvizClient, EzvizError, _token_cache
    c = EzvizClient(cfg.get("app_key"), cfg.get("app_secret"), cfg.get("api_base"),
                    http=http)
    _token_cache.pop(c.app_key, None)
    try:
        c.token()
    except EzvizError as e:
        return False, "EZVIZ: %s %s" % (e.code, e.msg)
    return True, "EZVIZ access token OK"


def test_quran_foundation(cfg, http=None):
    """quranview: a client-credentials token proves Client ID + Secret."""
    from .quran_bilingual import test_connection
    return test_connection(cfg, http=http)


# ---- cctvconnect ----
# owner 9 Nov 17:15: the Imou OAuth project "Assisto Camera Link" waits for
# Imou's permission (work ticket 483) — said on the card until keys exist
IMOU_OAUTH_PENDING = ("OAuth (এক ট্যাপে গ্রাহকের নিজের Imou অ্যাকাউন্ট): Imou-র অনুমোদনের অপেক্ষায় (টিকিট ৪৮৩) — "
                      "অনুমোদন এলে তিনটি OAuth ঘর পূরণ করে Test চাপুন",
                      "OAuth (customer's own Imou account in one tap): waiting for Imou approval "
                      "(ticket 483) — when approved, fill the three OAuth fields and press Test")


def _callback_url(slug, cfg):
    try:
        from . import callback_links as CL
        return CL.url(slug, cfg) if slug in CL.CALLBACK_SLUGS else ""
    except Exception:
        return ""


def _vendor_usage(slug, lang):
    if slug in ("dolynk", "dolynk_arc"):
        # the message-callback URL to paste into the DoLynk console (Message Subscription)
        try:
            from . import callback_links as CL
            url = CL.url(slug)                  # publicurl: the public https link
        except Exception:
            url = ""
        if not url:
            return ""
        line = ("DoLynk কনসোলের Message Subscription-এ এই Callback URL দিন: " if lang == "bn"
                else "Put this Callback URL into the DoLynk console (Message Subscription): ") + url
        try:
            from .logic.cctv_connect import quota as Q
            q = Q.text(slug, lang)
            if q:
                line += " · " + q
        except Exception:
            pass
        return line
    if slug not in ("imou", "ezviz"):
        return ""
    out = []
    try:
        cfg = get(slug) or {}
        if slug == "imou" and not all(cfg.get(k) for k in ("oauth_ak", "oauth_sk", "oauth_h5_url")):
            out.append(IMOU_OAUTH_PENDING[0] if lang == "bn" else IMOU_OAUTH_PENDING[1])
        if slug == "imou" and cfg.get("app_id"):
            # publicurl: Assisto registers this alarm link with Imou itself
            out.append("Imou অ্যালার্ম লিংক (Assisto নিজেই Imou-তে বসায়) নিচে দেখুন" if lang == "bn"
                       else "Imou alarm link (Assisto sets it in Imou itself): see below")
    except Exception:
        pass
    try:
        from .logic.cctv_connect import quota as Q
        t = Q.text(slug, lang)
        if t:
            out.append(t)
    except Exception:
        pass
    return " · ".join(out)


def test_hikconnect(cfg, http=None):
    """cctvconnect: an access token proves AppKey + SecretKey."""
    from .logic import cctv_connect as CC
    return CC.test_integration("hikconnect", cfg, http=http)

# ---- /cctvconnect ----
