"""feature-flags: ONE server switch per user-facing feature (owner rule 26 Oct,
owner_actions/DEFINITION_OF_DONE_BN.md): a feature is visible only when all
9 Definition-of-Done checks pass; until then it sits behind its flag — and the
Google Play build can hide it separately, so the Play production application
(8 Nov) is never blocked by a half-done feature.

Registry (here) -> DB rows (core.models.FeatureFlag, edited in Owner Admin →
Features) -> GET /api/v1/features (per user + flavour) -> the app's ONE
central check (app/lib/feature_flags.dart) used by the drawer, ChatNav
routes, deep links / pushes, home quick buttons and every other entry point.

Resolution for one feature, one request:
  * on  = enabled_all AND (enabled_play when the request is the Play build)
          AND the user falls inside rollout_pct (stable hash of key:user id);
  * an owner (superuser) / staff account, a user id on the feature's
    allow-list, or a global PREVIEW TESTER (preview-testers: Owner Admin →
    Features → Preview testers) ALWAYS sees it ("preview") — so the owner
    and his testers can test a hidden feature on a real phone, Play build
    included.
A missing DB row = the registry default below. Registry defaults keep TODAY's
behaviour: everything visible today stays visible on deploy; features that
are not visible today (code-gated showpieces, upcoming big-week features)
start hidden.

The Dart mirror (app/lib/feature_registry.dart) carries the same keys, routes
and defaults for a first run with no network; core.tests_feature_flags checks
both files stay in lock-step.

Medical features are NOT here: the Play build hides them at compile time
(app/lib/feature_gates.dart kMedicalFeaturesAllowed), unchanged.
"""
import hashlib
import json
import time

# (key, section, label EN, label BN, default visible, app routes it owns)
REGISTRY = (
    ('my_circle', 'circle', 'My Circle', 'আমার সার্কেল', True, ('circle', 'circle_add', 'messages', 'groups', 'status', 'circle_privacy')),
    ('calls', 'circle', 'Circle calls', 'সার্কেল কল', True, ('circle_calls',)),
    ('reminders', 'reminders_memory', 'Reminders', 'রিমাইন্ডার', True, ('reminders',)),
    ('birthdays', 'reminders_memory', 'Birthdays & memorable days', 'জন্মদিন ও স্মরণীয় দিন', True, ('birthdays',)),
    ('meetings', 'reminders_memory', 'Meetings & appointments', 'মিটিং ও অ্যাপয়েন্টমেন্ট', True, ('meetings',)),
    ('notes', 'reminders_memory', 'Notes/Tasks', 'নোট/কাজ', True, ('notes',)),
    ('memory', 'reminders_memory', 'AI knows', 'AI জানে', True, ('memory',)),
    ('saved_items', 'reminders_memory', 'Saved', 'সংরক্ষিত', True, ()),
    ('money', 'my_account', 'Account & Finance', 'হিসাব ও অর্থ', True, ('money',)),
    ('budget', 'my_account', 'Budget', 'বাজেট', True, ('budget',)),
    ('budget_remittance', 'my_account', 'Budget and Remittance (money from abroad)', 'বাজেট ও রেমিট্যান্স (বিদেশ থেকে আসা টাকা)', False, ('remittance',)),
    ('tax_zakat', 'my_account', 'Tax & Zakat', 'কর ও যাকাত', True, ('tax',)),
    ('money_wrapped', 'my_account', 'Money Wrapped', 'টাকার রিক্যাপ', True, ('wrapped',)),
    ('money_voice', 'my_account', 'Money by voice', 'মুখে বলে খরচ লেখা', True, ('money_voice',)),
    ('subscriptions', 'my_account', 'Subscriptions', 'সাবস্ক্রিপশন', True, ('subscriptions',)),
    ('finance_tools', 'my_account', 'Finance tools', 'ফিন্যান্স টুল', True, ('finance',)),
    ('payment_ladder', 'my_account', 'Payment Ladder', 'পেমেন্ট ল্যাডার', True, ('payment_ladder',)),
    ('mess_accounting', 'my_account', 'Mess & bachelor accounting', 'মেস ও ব্যাচেলর হিসাব', True, ()),
    ('expense_split', 'my_account', 'Split expenses', 'খরচ ভাগাভাগি', True, ()),
    ('samity', 'my_account', 'Samity', 'সমিতি', True, ()),
    ('house_rent', 'my_account', 'House rent', 'বাড়ি ভাড়া', True, ()),
    ('prepaid_meter', 'my_account', 'Prepaid meters', 'প্রিপেইড মিটার', True, ('prepaid_meter',)),
    ('domestic_staff', 'my_account', 'Household staff & driver', 'গৃহকর্মী ও ড্রাইভার', True, ()),
    ('savings_challenge', 'my_account', 'Savings challenge', 'সঞ্চয় চ্যালেঞ্জ', True, ()),
    ('spending_advice', 'my_account', 'Spending insights (rule-based)', 'খরচের পর্যবেক্ষণ (নিয়মভিত্তিক)', True, ()),
    ('price_radar', 'my_account', 'Market price radar', 'বাজার দাম রাডার', True, ()),
    ('family', 'family_safety', 'Family', 'পরিবার', True, ('family',)),
    ('nominee', 'family_safety', 'Nominee access', 'নমিনি অ্যাক্সেস', True, ('nominee',)),
    ('safe_journey', 'family_safety', 'Safe Journey', 'নিরাপদ যাত্রা', True, ('journey', 'safety')),
    ('emergency', 'family_safety', 'Emergency', 'জরুরি', True, ('emergency', 'voice_sos', 'emergency_hub')),
    ('scam_check', 'family_safety', 'Scam protection', 'প্রতারণা সুরক্ষা', True, ('scam',)),
    ('fall_detect', 'family_safety', 'Accident / fall detection', 'দুর্ঘটনা/পতন শনাক্তকরণ', False, ('fall_detect',)),
    ('anti_theft', 'family_safety', 'Anti-theft (lost phone, safety check-up, ownership, sell, used-phone check)', 'চুরি-রোধ (হারানো ফোন, নিরাপত্তা চেক-আপ, মালিকানা, বিক্রি, পুরনো ফোন যাচাই)', True, ('lost_stolen', 'my_lost_phone', 'watched_phones', 'recovery', 'phone_safety', 'security', 'sell_phone', 'used_phone_check')),
    ('cctv_watchman', 'family_safety', 'CCTV watchman (Shop Box)', 'সিসিটিভি ওয়াচম্যান (শপ বক্স)', True, ('shop_box',)),
    # launch (owner 27 Oct): CCTV + vehicle tracking are LAUNCH features, not
    # previews — visible by default once their E2E passed (tests_e2e_cctv).
    ('home_watchman', 'family_safety', 'Home & shop watchman (CCTV AI)', 'বাড়ি ও দোকানের পাহারাদার (CCTV AI)', True, ('watchman', 'watchman_inbox')),
    # cashguard (owner 28 Oct): an old phone on the shop Wi-Fi reads a shop IP
    # camera and runs the cash-zone check on the phone. OFF until a real-phone
    # proof (owner order); opened from the Smart Cash Guard screen, no route.
    ('guard_box_mode', 'family_safety', 'Guard Box (old phone watches the shop camera)', 'গার্ড বক্স (পুরনো ফোন দোকানের ক্যামেরা দেখে)', False, ()),
    ('disaster_alerts', 'family_safety', 'Disaster alerts', 'দুর্যোগ সতর্কতা', True, ('disaster',)),
    ('blood_donor', 'family_safety', 'Blood donors', 'রক্তদাতা নেটওয়ার্ক', True, ()),
    ('kid_school', 'family_safety', 'School corner', 'স্কুল কর্নার', True, ()),
    # kidswatch (owner idea 2, 28 Oct): kids 4G GPS watch on the open "3G"
    # (SeTracker / Wonlex) protocol + Child School Mode (watch = automatic,
    # phone = one big check-in button). OFF until the owner's real-watch test.
    ('kids_watch', 'family_safety', 'Kids watch & School Mode', 'বাচ্চাদের ঘড়ি ও স্কুল-মোড', False, ('kids_watch',)),
    # missing (owner 2 Nov): Missing person alert — family posts, verified gates
    # (adult GD / child guardian), pushes only to opted-in nearby users,
    # private tips, I-am-safe. OFF until the owner's two-phone test.
    ('missing_alert', 'family_safety', 'Missing person alert', 'নিখোঁজ সতর্কতা', False, ('missing_alert',)),
    # blood (owner 2 Nov): Blood donor panel — opt-in donors (separate consent,
    # coarse area), urgent requests pushed to eligible donors nearby, private
    # in-app contact, verified badge. Free forever. OFF until the two-phone test.
    # ownerfix (3 Nov): the ONE blood donor feature; 'blood_donor' = old-link alias route
    ('blood_donors', 'family_safety', 'Blood donor panel', 'রক্তদাতা প্যানেল', False, ('blood_panel', 'blood_donor')),
    # train (owner priority C, 2 Nov): crowdsourced live trains + estimate +
    # 16318 SMS + per-train chat; destination alarm (offline geofence). OFF
    # until the owner's real-train two-phone test. Free, no ads.
    ('train_tracker', 'daily_life', 'Train tracker', 'ট্রেন ট্র্যাকার', False, ('train_tracker',)),
    ('dest_alarm', 'daily_life', 'Destination alarm', 'গন্তব্য অ্যালার্ম', False, ('dest_alarm',)),
    # flag-itag (W7, owner approved the iTag purchase 17 Nov): Bluetooth iTag
    # key finder — pair, ring, "left behind" while Assisto is open, tag button
    # rings the phone, battery. All on the phone (no server data). OFF until
    # the owner's real-tag test (owner_actions/ITAG_FIRST_TEST_BN.md).
    ('itag_tags', 'daily_life', 'Bluetooth tag (iTag)', 'ব্লুটুথ ট্যাগ (iTag)', False, ('itag_tags',)),
    # sjalarm (owner Safe Journey order 3 Nov): OWNER-ONLY trip recorder —
    # real GPS traces for the destination-alarm CI replay. Keep OFF for all;
    # the owner / staff / allow-list see it as a preview. Owns no route.
    ('trip_recorder', 'daily_life', 'Trip recorder (owner only)', 'ট্রিপ রেকর্ডার (শুধু মালিক)', False, ()),
    # sjalarm: turn ON for all only after checking the train timetable against
    # the official Bangladesh Railway one — removes "schedule not verified".
    # Read as enabled_all (an owner preview never hides the label). No route.
    ('train_schedule_verified', 'daily_life', 'Train schedule verified by owner', 'ট্রেনের সময়সূচি মালিক যাচাই করেছেন', False, ()),
    # kidaudio (owner 2 Nov PART 1 b): child emergency audio — only during an
    # active emergency, verified parent, under-18 child, advance consent by
    # both, visible notification, 3 min, audit both sides. OFF until the
    # owner's two-phone test.
    ('child_emergency_audio', 'family_safety', 'Child emergency audio', 'শিশুর জরুরি অডিও', False, ('kid_audio',)),
    ('contacts', 'contacts', 'Contacts', 'কন্টাক্টস', True, ('contacts',)),
    ('voice_assistant', 'daily_life', 'Assisto Voice', 'Assisto ভয়েস', True, ('voice_assistant', 'voice_settings')),
    ('documents', 'daily_life', 'Documents', 'ডকুমেন্টস', True, ('documents',)),
    ('service_guide', 'daily_life', 'Service guide', 'সেবা গাইড', True, ('guide',)),
    ('nearby', 'daily_life', 'Nearby', 'কাছেপিঠে', True, ('nearby',)),
    # cityapp (owner 9 Nov 11:45): City Service — which bus / metro gate / fare, Dhaka first.
    ('city_service', 'daily_life', 'City Service', 'সিটি সার্ভিস', True, ('city',)),
    # nearby (owner 3 Nov 18:50): Assisto business listings with a clearly
    # labelled Sponsored placement in GENERAL nearby only (never emergency).
    ('nearby_sponsored', 'daily_life', 'Nearby: Sponsored business listings', 'কাছেপিঠে: Sponsored ব্যবসা', False, ()),
    # unseen-rename (owner 27 Oct): the Today / Jobs / Expats / Students /
    # Farmers / Government-services hub is "Daily info and services". Its
    # flag was `unseen_world` until this rename; that key now belongs to the
    # REAL Unseen World travel feature below (default OFF). Migration
    # 0099_daily_info_flag carries the owner's old row over; LEGACY_KEYS
    # keeps old apps (which still ask for `unseen_world`) showing the hub.
    ('daily_info', 'daily_life', 'Daily info and services', 'আজকের তথ্য ও সেবা', True, ('daily_today',)),   # p3feed: Today feed route
    ('unseen_bangladesh', 'daily_life', 'Unseen Bangladesh', 'অদেখা বাংলাদেশ', True, ('unseen',)),
    ('dictionary', 'daily_life', 'Dictionary', 'অভিধান', True, ('dictionary',)),
    ('ramadan', 'daily_life', 'Ramadan mode', 'রমজান মোড', True, ('ramadan',)),
    # p3faith (owner PART 3, 3 Nov): offline Quran — Tanzil Arabic (CC BY 3.0,
    # verbatim) + Pickthall 1930 English (public domain); Bangla waits for a
    # licence. Hidden until the owner's licence decision + phone check.
    ('quran', 'daily_life', 'Quran', 'কুরআন', False, ('quran',)),
    # quranread (owner order 3 Nov 11:45, part B): learn to read the Quran,
    # Noorani-method order, our own lessons, Tanzil Uthmani text, no audio
    # until a licensed Qari recording exists. EXPERIMENTAL until a qualified
    # Qari reviews the lessons; hidden until then.
    ('quran_learn', 'daily_life', 'Learn to read Quran', 'কুরআন পড়া শিখি', False, ('quran_learn',)),
    ('watch_feed', 'daily_life', 'Watch feed', 'ওয়াচ ফিড', True, ('watch_feed',)),
    ('exam_result', 'daily_life', 'Exam result', 'পরীক্ষার ফলাফল', True, ('exam',)),
    ('photo_studio', 'daily_life', 'Photo Studio', 'ফটো স্টুডিও', True, ('photo_studio', 'photo_enhance')),
    ('ride_food', 'daily_life', 'Ride & food', 'রাইড ও খাবার', True, ('ride_food',)),
    ('vehicles', 'daily_life', 'My Vehicles', 'আমার গাড়ি', True, ('vehicles',)),
    ('vehicle_tracking', 'daily_life', 'Live tracking', 'লাইভ ট্র্যাকিং', True, ('vehicle_tracking', 'car_mode')),
    # veh100 (owner 28 Oct): remote engine cut stays OFF until a real
    # relay-wired tracker passed the stopped-only test on a real vehicle.
    # Server-enforced (views_vehicle refuses 'feature_off'); owns no route.
    ('vehicle_engine_cut', 'daily_life', 'Remote engine cut (stopped vehicles only)', 'দূর থেকে ইঞ্জিন বন্ধ (শুধু থামা গাড়িতে)', False, ()),
    ('student_corner', 'daily_life', 'Student corner', 'স্টুডেন্ট কর্নার', True, ()),
    ('wedding_events', 'daily_life', 'Wedding & events', 'বিয়ে ও অনুষ্ঠান', True, ()),
    ('qurbani', 'daily_life', 'Qurbani & Eid planner', 'কোরবানি ও ঈদ পরিকল্পনা', True, ()),
    ('probashi', 'daily_life', 'Probashi corner', 'প্রবাসী কর্নার', True, ()),
    # p3guides (owner PART 3, 3 Nov): official extras in Probashi corner
    # (helplines, WEWB welfare, remittance real-cost check, SOS abroad) and
    # Student corner (study timer, official scholarship/admission/board links
    # + save-a-deadline). OFF until the owner's phone test; owns no route.
    ('official_corners', 'daily_life', 'Probashi & Student official extras', 'প্রবাসী ও স্টুডেন্ট কর্নারের অফিশিয়াল অংশ', False, ()),
    ('farmer_mode', 'daily_life', 'Farmer mode', 'কৃষক মোড', True, ()),
    ('wellness', 'daily_life', 'Water, sleep & diet', 'পানি, ঘুম ও খাবার', True, ()),
    ('fitness', 'daily_life', 'Fitness partner', 'ফিটনেস সঙ্গী', True, ()),
    # p2food (owner PART 2): food photo -> calories from a cited table. OFF until proven.
    ('food_calories', 'daily_life', 'Food calories (photo)', 'খাবারের ক্যালরি (ছবি)', False, ()),
    ('smartwatch', 'daily_life', 'Smartwatch & fitness', 'স্মার্টওয়াচ ও ফিটনেস', True, ()),
    ('daily_challenges', 'daily_life', 'Daily challenge', 'দৈনিক চ্যালেঞ্জ', True, ()),
    ('contract_analyzer', 'daily_life', 'Contract analyzer', 'চুক্তি বিশ্লেষক', True, ('contract',)),
    ('language_partner', 'daily_life', 'Language partner', 'ভাষা শেখার সঙ্গী', True, ()),
    # p2lang (owner PART 2, 3 Nov): IELTS practice inside Language Partner —
    # speaking/writing checklists + AI estimate (credits), original reading,
    # official listening links, pronunciation check. OFF until real-phone proof.
    ('language_packs', 'daily_life', 'Language courses (8 languages) + IELTS', 'ভাষা কোর্স (৮টি ভাষা) + IELTS', False, ()),
    # learncert (owner 3 Nov 11:45 part C): Assisto learning certificate for
    # Language Partner + Learn to read Quran (verify QR on lifeassisto.com).
    # OFF until the owner's real-phone proof; /verify/<code> always answers.
    ('learning_certificate', 'daily_life', 'Learning certificate', 'শেখার সনদ', False, ()),
    ('daily_brief', 'daily_life', 'Daily brief', 'দৈনিক ব্রিফ', True, ()),
    ('doc_scanner', 'daily_life', 'Document scanner', 'ডকুমেন্ট স্ক্যানার', True, ()),
    ('transcription', 'daily_life', 'Calls & voice notes', 'কল ও ভয়েস নোট', True, ()),
    ('travel_planner', 'daily_life', 'Travel planner', 'ভ্রমণ পরিকল্পনা', True, ()),
    ('voice_mood', 'daily_life', 'Mood & energy journal', 'মন ও প্রাণশক্তির ডায়েরি', True, ()),
    ('proactive_ai', 'daily_life', 'Proactive helper', 'প্রোঅ্যাকটিভ সহায়তা', True, ()),
    ('area_community', 'daily_life', 'Area community', 'এলাকার কমিউনিটি', False, ()),
    # p2tools: offline daily calculators + converters (default OFF until proven)
    ('daily_tools', 'daily_life', 'Daily tools & converters', 'দৈনন্দিন টুল ও রূপান্তর', False, ()),
    ('agent_studio', 'work', 'Agent Studio', 'এজেন্ট স্টুডিও', False, ('agent_studio',)),
    # agent-core (owner final order 27 Oct, PART 2): the server-side Assisto
    # agent (goal -> plan -> act -> observe, typed tools, one-tap approvals,
    # audit). OFF until the live eval meets the bar (AGENT_CORE_DESIGN_BN.md
    # §15). WP-APP: the hidden agent screen + approval inbox (preview for
    # owner / staff / allow-listed testers only while OFF).
    ('agent_core', 'work', 'Assisto Agent (goals, plans, approvals)', 'Assisto এজেন্ট (লক্ষ্য, পরিকল্পনা, অনুমোদন)', False, ('agent_core', 'agent_approvals')),
    ('task_manager', 'work', 'Task Manager', 'টাস্ক ম্যানেজার', True, ('task_manager',)),
    ('cost_estimator', 'work', 'Cost & time estimator', 'খরচ ও সময় হিসাব', True, ()),
    ('mock_interview', 'work', 'Mock interview', 'মক ইন্টারভিউ', True, ()),
    ('quick_tools', 'work', 'Quick tools', 'কুইক টুলস', True, ()),
    ('blog_writer', 'work', 'Blog & script writing', 'ব্লগ ও স্ক্রিপ্ট লেখা', True, ()),
    ('jobs', 'work', 'Job hunter', 'জব হান্টার', True, ('jobs',)),
    ('cv_builder', 'work', 'CV Builder', 'সিভি বিল্ডার', True, ('cv', 'resume')),
    # p2career (owner PART 2 rows 2.2-2.4, 3 Nov): CV PDF/print + formats +
    # AI polish, Job Hunter legal sources (Careerjet API, Greenhouse/Lever/RSS
    # the user adds) + saved searches + deadline reminders, role-based mock
    # interview with voice + rubric/AI feedback. OFF until proven.
    ('career_plus', 'work', 'Career tools: CV PDF, job sources, role interview', 'ক্যারিয়ার টুল: সিভি PDF, চাকরির উৎস, পদভিত্তিক ইন্টারভিউ', False, ()),
    ('ai_inbox', 'work', 'AI Inbox', 'AI ইনবক্স', True, ('inbox',)),
    ('pa_secretary', 'work', 'Personal Secretary (PS)', 'পার্সোনাল সেক্রেটারি (পিএস)', True, ()),
    # pssec (owner Part 2.1, 2 Nov): PS Today brief, My Circle invites /
    # follow-up nudges, pick up tasks from pasted messages. OFF until proven.
    ('ps_secretary', 'work', 'PS: Today brief + pick-up', 'পিএস: আজকের ব্রিফ + কাজ তোলা', False, ()),
    # p2plan (owner PART 2, 3 Nov): AI daily planner — today's time-blocked
    # plan from tasks + PS meetings + reminders + bills (+ prayer times);
    # template without AI, optional AI advice. OFF until proven.
    ('ai_daily_planner', 'work', 'AI daily planner', 'AI দৈনিক পরিকল্পনা', False, ('day_planner',)),
    ('business', 'business', 'Business', 'বিজনেস', True, ('business', 'bargain_rules', 'business_plans', 'khata')),
    ('crm', 'business', 'CRM', 'CRM', True, ('crm',)),
    ('business_agent', 'business', 'AI sales agent', 'AI সেলস এজেন্ট', True, ('sales_agent',)),
    # ledger (owner Part 1 f, 2 Nov): double-entry books fed by POS / khata /
    # expenses — trial balance, P&L, balance sheet. OFF until all 9 DoD checks.
    ('accounting_v2', 'business', 'Business accounting (double-entry books)', 'ব্যবসার পূর্ণ হিসাব (ডাবল-এন্ট্রি খাতা)', False, ('books',)),
    ('booking_bot', 'business', 'Booking bot (appointments)', 'বুকিং বট (অ্যাপয়েন্টমেন্ট)', False, ('booking', 'my_bookings')),
    ('offers', 'business', 'Offers & brands', 'অফার ও ব্র্যান্ড', True, ('offers',)),
    ('referral', 'business', 'Referral points', 'রেফারেল পয়েন্ট', True, ('referral',)),
    ('retention_auto', 'business', 'Retention automation (thank-you, we-miss-you, due, back-in-stock, birthday)', 'রিটেনশন অটোমেশন (ধন্যবাদ, ফিরে আসুন, বাকি, স্টকে এসেছে, জন্মদিন)', False, ('retention_auto', 'retention_inbox')),
    # mktengine (owner P3-D, 3 Nov): Marketing Engine v1 — questionnaire ->
    # approvable marketing system from REAL catalog / sales / CRM numbers;
    # follow-ups go out through retention automation. OFF until proven.
    ('marketing_engine', 'business', 'Marketing engine (plan, content, campaigns, follow-ups)', 'মার্কেটিং ইঞ্জিন (পরিকল্পনা, কনটেন্ট, ক্যাম্পেইন, ফলো-আপ)', False, ('marketing_engine',)),
    # invdesign (owner item 1, 3 Nov): invoice designs by business type —
    # suggested template, logo/accent/footer, bn+en paper, sale details
    # (serial/IMEI, table, token), Mushak-6.3 layout. OFF until proven; owns
    # no route (the invoice screens stay where they are).
    ('invoice_designs', 'business', 'Invoice designs (by business type, logo, colours, bilingual)', 'ইনভয়েস ডিজাইন (ব্যবসার ধরন, লোগো, রং, দুই ভাষা)', False, ()),
    # plans-v2 (owner 27 Oct): the Free / Premium / Business matrix, CRM
    # limits and the 7-day Business trial (core.entitlements_service). A
    # POLICY switch: OFF = every gate behaves exactly as before. Owns no route.
    ('plans_v2', 'business', 'Plans v2 (Free / Premium / Business limits, 7-day Business trial)', 'প্ল্যান v2 (ফ্রি / প্রিমিয়াম / বিজনেস সীমা, ৭ দিনের বিজনেস ট্রায়াল)', False, ()),
    # probashi-plan (owner 27 Oct): the expat family plan — payer Premium +
    # 3-4 family seats in Bangladesh, shared credit pool, family dashboard,
    # monthly report (core/probashi_plan.py). Hidden until all 9 DoD checks.
    ('probashi_plan', 'family_safety', 'Probashi family plan (expat pays, family in Bangladesh gets Premium)', 'প্রবাসী পরিবার প্ল্যান (বিদেশ থেকে পেমেন্ট, দেশের পরিবার প্রিমিয়াম পায়)', False, ('probashi_plan',)),
    ('corporate_meetings', 'upcoming', 'Corporate meetings (group video, screen share)', 'কর্পোরেট মিটিং (গ্রুপ ভিডিও, স্ক্রিন শেয়ার)', False, ()),
    ('remote_support', 'upcoming', 'Remote support', 'রিমোট সাপোর্ট', False, ()),
    ('marketing', 'upcoming', 'Marketing automation', 'মার্কেটিং অটোমেশন', False, ()),
    ('retention', 'upcoming', 'Retention automation', 'রিটেনশন অটোমেশন', False, ()),
    ('booking', 'upcoming', 'Appointment booking bot', 'অ্যাপয়েন্টমেন্ট বুকিং বট', False, ()),
    # amarket (owner master order 3 Nov, P3-E): Assisto Market v1 — buyers
    # post a need, owner-approved Business sellers send sealed offers,
    # rule-based ranking, group-buy, COD only, Dhaka only. Hidden until a
    # real pilot (owner decisions: owner_actions/FEATURE_CARD_ASSISTO_MARKET_BN.md).
    # p3docs (owner PART 3, 3 Nov): Documents vault END-TO-END lock — PIN /
    # biometric / recovery-code / trusted-person wraps of the document key,
    # sealed uploads (server holds only ciphertext) and time-limited
    # encrypted share links (/d/<token>#key). Hidden until a two-phone test.
    ('vault_e2e', 'daily_life', 'Documents end-to-end lock + expiring share links', 'ডকুমেন্টস এন্ড-টু-এন্ড তালা + মেয়াদি শেয়ার লিংক', False, ()),
    # vault-phone-first (owner 017, 25 Dec): Documents live ENCRYPTED ON THE
    # PHONE; backup optional and end-to-end; renewal reminders computed on the
    # phone (offline); "move my documents to this phone" for old server
    # copies (deleted only after the user's own confirm). Internal + closed
    # first (MIN_BUILD in views_features.py).
    ('vault_phone_first', 'daily_life', 'Documents on this phone (encrypted) + optional E2E backup', 'ডকুমেন্টস এই ফোনে (এনক্রিপ্টেড) + ঐচ্ছিক এন্ড-টু-এন্ড ব্যাকআপ', False, ()),
    # task-calendar (mockup 79, owner yes inbox 031): List | Calendar on a project page; OFF until the lead flips it after green tests
    ('task_calendar', 'work', 'Task manager: calendar view', 'টাস্ক ম্যানেজার: ক্যালেন্ডার ভিউ', False, ()),

    # shop-offers (REMAINING_WORK new-1, 26 Dec): a VERIFIED shop puts its
    # own offer code on the public Offers page (code, end date, source line,
    # rough area only; 3 reports hold it). OFF until the owner's yes on
    # mockup 80; app screens come after that yes.
    ('shop_offers_public', 'upcoming', 'Shop offers on the Offers page (verified shops)', 'অফার পাতায় দোকানের অফার (যাচাই-করা দোকান)', False, ()),

    # sales-setup (REMAINING_WORK new-2, 26 Dec): the 5-minute AI sales shop
    # setup interview (delivery, address, hours, payment, returns; rule-based,
    # no AI cost; nothing saved before the owner's Save). OFF until the
    # owner's yes on mockup 81; app screen comes after that yes.
    ('sales_setup_interview', 'upcoming', 'AI sales: 5-minute shop setup interview', 'AI সেলস: ৫ মিনিটে দোকান সেটআপ', False, ()),

    # ps-suggest (mockup 82, owner yes inbox 031): OFF EVERYWHERE (internal + closed too, previews never enable it) until the owner submits the Play notification-access declaration
    ('ps_notif_suggest', 'work', 'PS: reminder suggestions from chat notifications', 'পিএস: চ্যাট নোটিফিকেশন থেকে রিমাইন্ডারের প্রস্তাব', False, ()),

    # farm-listing (REMAINING_WORK new-6, 26 Dec): farmers list a crop /
    # animal / produce; buyers send a contact request; phones shared only
    # after the farmer accepts. OFF until the owner's yes on mockup 83.
    ('farmer_listing', 'upcoming', 'Farmer listings (contact by request)', 'কৃষকের বিজ্ঞাপন (অনুরোধে যোগাযোগ)', False, ()),

    # vehicle-sale (REMAINING_WORK new-11, 26 Dec): sell a vehicle safely —
    # one-time code/QR, the tracker moves only when the buyer accepts, the
    # seller's history never reaches the buyer, blocked after a theft-like
    # signal (7 days), engine cut-off after the new owner re-verifies the
    # label. OFF until the owner's yes on mockup 84.
    ('vehicle_safe_sale', 'upcoming', 'Sell a vehicle safely (tracker hand-over)', 'গাড়ি নিরাপদে বিক্রি (ট্র্যাকার হস্তান্তর)', False, ()),
    ('assisto_market', 'upcoming', 'Assisto Market (post a need, verified sellers offer)', 'Assisto Market (চাহিদা দিন, যাচাই করা বিক্রেতারা অফার দেন)', False, ('market',)),
    # The REAL Unseen World (owner 27 Oct): travel discovery — Bangladesh
    # divisions/districts/spots first, then countries. Not built yet; plan:
    # owner_actions/UNSEEN_WORLD_PLAN_BN.md. Hidden until all 9 DoD checks.
    # safeplans (owner order 3 Nov 18:40): Child Plan / Safe Family / School
    # Safe, monthly safety credits (no rollover), prepaid request packs,
    # guardian-only rewarded unlocks. SOS / danger / school alerts stay free
    # whatever this switch says. Hidden until the Play products exist.
    ('safe_plans', 'family_safety', 'Safety plans (Child / Safe Family / School)', 'নিরাপত্তা প্ল্যান (চাইল্ড / সেফ ফ্যামিলি / স্কুল)', False, ('safe_plans',)),
    # carecall (owner order 4 Nov 01:50): Care Call — a family care reminder
    # call that rings a loved one full-screen in the setter's own voice; no
    # answer -> retry after 10 min -> the setter is told. LIVE for 8 Nov.
    ('care_call', 'family_safety', 'Care Call (family care reminder call)', 'কেয়ার কল (পরিবারের যত্নের রিমাইন্ডার কল)', True, ('carecall',)),
    # fcbrain (owner decision 9 Nov 14:20): Family Care auto arrive/leave with
    # the phone's own BACKGROUND watch (native location service). OFF until
    # the owner approves the Play declaration + video. While OFF, auto arrive
    # works only while Assisto is open (or a Safe Journey runs) and the card
    # turns honestly gray ("No news") otherwise. App switch, owns no route.
    ('family_auto_arrival', 'family_safety', 'Family arrival news in the background', 'পেছনে চলা পরিবারের পৌঁছানোর খবর', False, ()),
    ('unseen_world', 'upcoming', 'Unseen World (travel discovery)', 'অদেখা দুনিয়া (ভ্রমণ আবিষ্কার)', False, ()),
    # home_v2 (owner final home design, 26 Oct): ON = the new home (header,
    # Discover, 12 shortcuts, Ask Assisto card, bottom bar with Assisto Voice);
    # OFF = the previous home, unchanged (fallback for one week). App shell
    # switch, so it owns no route.
    ('home_v2', 'app_shell', 'New home (v2)', 'নতুন হোম (v2)', True, ()),
    # smsswitch (owner Play decision 5, 9 Nov): Money from notifications —
    # the part that reads SMS-app notifications from bank / wallet sender ids.
    # Wallet-APP notifications (bKash, Nagad ...) are NOT behind this switch.
    # Default ON (today's behaviour). OFF = the phone ignores those
    # notifications unread and drops waiting ones (never saved or sent); the
    # app re-reads it on open / resume and every 3 hours. A KILL switch: an
    # owner/staff "preview" of OFF counts as OFF in the app. Owns no route.
    ('money_notif_sms', 'my_account', 'Money from bank/wallet SMS notifications', 'ব্যাংক/ওয়ালেট SMS নোটিফিকেশন থেকে টাকার হিসাব', True, ()),
    # ai-reply-core (owner 17 Nov): AI reply. ai_reply = My Circle per-person
    # modes (Suggest / Busy / Full auto); ai_reply_notif = suggested replies
    # on other apps' message notifications (lane 2). Both OFF until the owner
    # turns them on. They own no route (a chat menu entry / a settings row).
    ('ai_reply', 'circle', 'AI reply in My Circle (suggest / busy / full auto)', 'আমার সার্কেলে AI উত্তর (প্রস্তাব / ব্যস্ত / পুরো অটো)', False, ()),
    ('ai_reply_notif', 'circle', 'AI reply suggestions on message notifications', 'মেসেজ নোটিফিকেশনে AI উত্তরের প্রস্তাব', False, ()),
)

SECTIONS = (
    ("circle", "My Circle", "আমার সার্কেল"),
    ("reminders_memory", "Reminders & Memory", "রিমাইন্ডার ও মেমোরি"),
    ("my_account", "Account & Finance", "হিসাব ও অর্থ"),
    ("family_safety", "Family & Safety", "পরিবার ও নিরাপত্তা"),
    ("contacts", "Contacts", "কন্টাক্টস"),
    ("daily_life", "Daily Life", "দৈনন্দিন জীবন"),
    ("work", "Work", "কাজ"),
    ("business", "Business", "ব্যবসা"),
    ("upcoming", "Upcoming (big-week plan)", "আসছে (বড় সপ্তাহের পরিকল্পনা)"),
    ("app_shell", "App shell", "অ্যাপের কাঠামো"),
)

# The 9 Definition-of-Done checks, in the order of DEFINITION_OF_DONE_BN.md.
DOD_CHECKS = (
    ("Full real journey on two accounts (first run, empty, errors, retry, offline, slow net)",
     "দুই অ্যাকাউন্টে পুরো আসল যাত্রা (প্রথমবার, খালি, ত্রুটি, আবার চেষ্টা, ইন্টারনেট নেই, ধীর ইন্টারনেট)"),
    ("Every button really works (no placeholder, no 'coming soon')",
     "প্রতিটি বোতাম আসল কাজ করে (জায়গা-রাখা লেখা বা 'শীঘ্রই আসছে' নেই)"),
    ("Bangla + English complete, 200% font, dark mode, 48dp buttons",
     "বাংলা ও ইংরেজি সম্পূর্ণ, ২০০% ফন্ট, ডার্ক মোড, ৪৮dp বোতাম"),
    ("Runs on a 2 GB phone, every screen under 1 second",
     "২ GB ফোনে চলে, প্রতিটি স্ক্রিন ১ সেকেন্ডের কম"),
    ("Server limits, cost and abuse guards (rate limit, daily cap, credits / Profit Guard)",
     "সার্ভারে সীমা, খরচ ও অপব্যবহার-রোধ (রেট লিমিট, দৈনিক সীমা, ক্রেডিট / Profit Guard)"),
    ("Privacy, permissions and Play declarations ready",
     "গোপনীয়তা, অনুমতি ও Play-ঘোষণা তৈরি"),
    ("Automated tests + reality-audit flow pass",
     "স্বয়ংক্রিয় টেস্ট + রিয়ালিটি-অডিট ফ্লো পাস"),
    ("Short in-app guide (a new user understands in 30 seconds)",
     "ছোট অ্যাপ-ভেতরের গাইড (নতুন ব্যবহারকারী ৩০ সেকেন্ডে বোঝেন)"),
    ("Owner can test it in 10 minutes (Bangla steps in STATUS)",
     "মালিক ১০ মিনিটে পরীক্ষা করতে পারেন (STATUS-এ বাংলায় ধাপ)"),
)
N_CHECKS = len(DOD_CHECKS)
STATUSES = ("done", "in_progress", "hidden")
MAX_ALLOW = 200            # tester ids per feature
# preview-testers (owner 17 Nov "nothing stays hidden from me"): ONE global
# list of tester accounts who see EVERY off feature as a preview, exactly like
# the owner. Stored as the allow_user_ids of a reserved FeatureFlag row (no
# migration); the key is never in REGISTRY, so it is never a feature.
PREVIEW_TESTERS_KEY = "_preview_testers"
MAX_PREVIEW_TESTERS = 50
CACHE_TTL = 30             # seconds; the saving worker drops its copy at once

# truth (owner FINAL ORDER 27 Oct: "no demo or fake data anywhere, real
# licensed data sources, honest empty states, never promise what is not
# built"). A feature whose ONLY content is a data source we do not have yet is
# hidden by CODE until that source exists — independent of its DB flag, so no
# live flag is touched and it reappears by itself once the source is real.
# The owner / staff / allow-listed testers still get it as a "preview".
#   source -> zero-arg check (True = a real source is connected and served)
def _src_dictionary():
    from .logic import dictionary
    return not dictionary.is_sample()


SOURCES = {
    # licensed / open dictionary dataset loaded (logic.dictionary.load_dataset);
    # until then only ~20 hand-written sample words exist.
    "dictionary_dataset": _src_dictionary,
    # a real mail fetch path. None is built: connecting Google only flips a
    # flag, no message is ever fetched, so the inbox would only promise.
    "mail_fetch": lambda: False,
}
SOURCE_REQUIRED = {
    "dictionary": "dictionary_dataset",
    "ai_inbox": "mail_fetch",
}


def sources_ready():
    """{source: bool}. A broken check counts as 'not ready' (never shows a
    feature on an error)."""
    out = {}
    for name, fn in SOURCES.items():
        try:
            out[name] = bool(fn())
        except Exception:
            out[name] = False
    return out


def source_missing(key, ready=None):
    """True when `key` needs a data source that is not connected yet."""
    src = SOURCE_REQUIRED.get(key)
    if not src:
        return False
    ready = sources_ready() if ready is None else ready
    return not ready.get(src, False)


KEYS = tuple(r[0] for r in REGISTRY)
_BY_KEY = {r[0]: r for r in REGISTRY}
ROUTE_FEATURE = {route: r[0] for r in REGISTRY for route in r[5]}

# unseen-rename: a key whose MEANING changed. Apps built before the rename
# gate the daily info hub on `unseen_world` and do not send `fv`, so they get
# the daily_info answer under the old name. Apps that send `fv=2` (the rename
# build on) get every key with its real meaning (`unseen_world` = travel).
FEATURES_V = 2
LEGACY_KEYS = {"unseen_world": "daily_info"}   # old name -> key it meant


def is_known(key):
    return key in _BY_KEY


def meta(key):
    k, section, en, bn, on, routes = _BY_KEY[key]
    return {"key": k, "section": section, "label_en": en, "label_bn": bn,
            "default_on": on, "routes": list(routes)}


def default_row(key):
    """The registry default for a feature that has no DB row yet."""
    on = _BY_KEY[key][4]
    return {"enabled_all": on, "enabled_play": on, "rollout_pct": 100,
            "allow_user_ids": [], "dod_status": "in_progress" if on else "hidden"}


# ------------------------------------------------------------------ rows
_cache = {"at": 0.0, "rows": None, "testers": ()}


def invalidate():
    _cache["at"], _cache["rows"], _cache["testers"] = 0.0, None, ()


def _clean_ids(v):
    out = []
    for x in (v or []):
        try:
            i = int(x)
        except (TypeError, ValueError):
            continue
        if i > 0 and i not in out:
            out.append(i)
    return out[:MAX_ALLOW]


def rows():
    """{key: resolved row dict} for every registry key (DB row or default),
    cached per process for CACHE_TTL seconds."""
    now = time.monotonic()
    if _cache["rows"] is not None and now - _cache["at"] < CACHE_TTL:
        return _cache["rows"]
    from .models import FeatureFlag
    out = {k: default_row(k) for k in KEYS}
    testers = ()
    try:
        for f in FeatureFlag.objects.filter(key__in=KEYS + (PREVIEW_TESTERS_KEY,)):
            if f.key == PREVIEW_TESTERS_KEY:
                testers = tuple(_clean_ids(f.allow_user_ids)[:MAX_PREVIEW_TESTERS])
                continue
            out[f.key] = {"enabled_all": f.enabled_all, "enabled_play": f.enabled_play,
                          "rollout_pct": max(0, min(100, f.rollout_pct)),
                          "allow_user_ids": _clean_ids(f.allow_user_ids),
                          "dod_status": f.dod_status}
    except Exception:
        # DB trouble must never take features away: serve the defaults
        # (today's behaviour) and retry on the next request.
        return out
    _cache["at"], _cache["rows"], _cache["testers"] = now, out, testers
    return out


def preview_testers():
    """User ids of the global preview testers (cached with rows())."""
    rows()
    return tuple(_cache.get("testers") or ())


def ensure_seeded():
    """Create the missing rows with their registry defaults + the proposed
    DoD audit (core.feature_audit). Never changes an existing row."""
    from .models import FeatureFlag
    from . import feature_audit as FA
    have = set(FeatureFlag.objects.values_list("key", flat=True))
    new = []
    for k in KEYS:
        if k in have:
            continue
        d = default_row(k)
        a = FA.AUDIT.get(k) or {}
        new.append(FeatureFlag(
            key=k, enabled_all=d["enabled_all"], enabled_play=d["enabled_play"],
            rollout_pct=100, allow_user_ids=[], dod_status=d["dod_status"],
            dod_checks=FA.checks_bools(k),
            note=a.get("note_en", ""), note_bn=a.get("note_bn", "")))
    if new:
        FeatureFlag.objects.bulk_create(new, ignore_conflicts=True)
        invalidate()
    return len(new)


# ------------------------------------------------------------ resolution
def in_rollout(key, user_id, pct):
    if pct >= 100:
        return True
    if pct <= 0 or not user_id:
        return False
    h = hashlib.sha256(("%s:%s" % (key, user_id)).encode()).hexdigest()
    return int(h[:8], 16) % 100 < pct


def is_privileged(user):
    return bool(getattr(user, "is_authenticated", False) and user.is_active
                and (user.is_superuser or user.is_staff))


def is_preview_tester(user):
    """preview-testers: an active signed-in account on the global list."""
    uid = getattr(user, "pk", None) if getattr(user, "is_authenticated", False) else None
    return bool(uid and getattr(user, "is_active", True) and uid in preview_testers())


def is_preview_user(user):
    """Owner / staff / global preview tester: sees every off feature."""
    return is_privileged(user) or is_preview_tester(user)


def resolve(user=None, play=False):
    """(features {key: bool}, preview [keys visible ONLY because the user is
    the owner / staff / an allow-listed tester]).
    speed4252: once per read-only request (core.req_memo)."""
    from .req_memo import memo
    uid = getattr(user, "pk", None) if getattr(user, "is_authenticated", False) else None
    return memo(("ff.resolve", uid, bool(play)), lambda: _resolve(user, play))


def _resolve(user=None, play=False):
    authed = getattr(user, "is_authenticated", False)
    uid = getattr(user, "pk", None) if authed else None
    priv = is_privileged(user)
    feats, preview = {}, []
    ready = sources_ready()
    all_rows = rows()
    # preview-testers: a global tester sees every off feature, like the owner
    priv = priv or is_preview_tester(user)
    for k, r in all_rows.items():
        on = (r["enabled_all"] and (r["enabled_play"] or not play)
              and in_rollout(k, uid, r["rollout_pct"])
              and not source_missing(k, ready))   # truth: no source, no entry
        if not on and (priv or (uid and uid in r["allow_user_ids"])):
            on = True
            preview.append(k)
        feats[k] = on
    # probashi-plan: a live Probashi family (payer or seat member) gets budget
    # & remittance turned on (owner 27 Oct). Only when the plan flag is on.
    if feats.get("probashi_plan") and not feats.get("budget_remittance") and uid:
        try:
            from . import probashi_plan as PB
            if PB.in_live_family(user):
                feats["budget_remittance"] = True
        except Exception:
            pass
    return feats, preview


def is_on(key, user=None, play=False):
    """Server-side check for other code (unknown key -> True: a typo never
    hides a feature)."""
    if key not in _BY_KEY:
        return True
    return resolve(user, play)[0][key]


def payload(user=None, play=False, fv=1):
    feats, preview = resolve(user, play)
    if fv < FEATURES_V:
        preview = [k for k in preview if k not in LEGACY_KEYS]
        for old, new in LEGACY_KEYS.items():
            feats[old] = feats[new]
            if new in preview:
                preview.append(old)
    return {"v": 1, "flavour": "play" if play else "apk",
            "features": feats, "preview": sorted(preview)}


def etag(body):
    raw = json.dumps(body, sort_keys=True, separators=(",", ":")).encode()
    return '"ff-%s"' % hashlib.sha256(raw).hexdigest()[:20]


# ------------------------------------------------------------ owner edits
def status_pct(checks):
    c = [bool(x) for x in (checks or [])][:N_CHECKS]
    return round(100 * sum(c) / N_CHECKS)


def validate(form):
    """Owner form -> (clean dict, problems list). Pure."""
    problems = []
    try:
        pct = int(str(form.get("rollout_pct", "100")).strip())
    except (TypeError, ValueError):
        pct = -1
    if not 0 <= pct <= 100:
        problems.append("rollout_pct")
    ids = []
    raw = str(form.get("allow_user_ids", "") or "")
    for part in raw.replace("\n", ",").replace(" ", ",").split(","):
        part = part.strip()
        if not part:
            continue
        if not part.isdigit() or int(part) <= 0:
            problems.append("allow_user_ids")
            break
        if int(part) not in ids:
            ids.append(int(part))
    if len(ids) > MAX_ALLOW:
        problems.append("allow_user_ids")
    checks = [bool(form.get("dod_%d" % i)) for i in range(N_CHECKS)]
    status = form.get("dod_status") or "in_progress"
    if status not in STATUSES:
        problems.append("dod_status")
    elif status == "done" and not all(checks):
        # owner rule: never DONE before all 9 checks pass
        problems.append("dod_not_complete")
    clean = {"enabled_all": bool(form.get("enabled_all")),
             "enabled_play": bool(form.get("enabled_play")),
             "rollout_pct": max(0, min(100, pct)), "allow_user_ids": ids,
             "dod_status": status, "dod_checks": checks,
             "note": str(form.get("note", "") or "")[:2000],
             "note_bn": str(form.get("note_bn", "") or "")[:2000]}
    return clean, problems


# ------------------------------------------------- preview-testers (owner)
def _mask_phone(p):
    p = str(p or "")
    if len(p) < 7:
        return "•••"
    return p[:6] + "•" * (len(p) - 8) + p[-2:]


def mask_account(user):
    """Masked contact for the owner page: never the full phone / email."""
    from .email_sender import mask_email
    if getattr(user, "phone", None):
        return _mask_phone(user.phone)
    if getattr(user, "email", None):
        return mask_email(user.email) or "•••"
    return "•••"


def find_accounts(raw):
    """Owner text (phones / emails, comma / semicolon / new-line separated)
    -> (active user ids in order, number of entries that matched nobody).
    Pure lookups only; nothing is saved here."""
    from .email_sender import normalize_email
    from .models import User
    from .phone import canonical_phone
    ids, missing = [], 0
    text = str(raw or "")
    for sep in (";", "\n", "\r"):
        text = text.replace(sep, ",")
    for part in text.split(","):
        part = part.strip()
        if not part:
            continue
        u = None
        if "@" in part:
            e = normalize_email(part)
            if e:
                u = User.objects.filter(email__iexact=e, is_active=True).first()
        else:
            cands = [c for c in (canonical_phone(part), part.replace(" ", "")) if c]
            u = User.objects.filter(phone__in=cands, is_active=True).first()
        if u is None:
            missing += 1
        elif u.pk not in ids:
            ids.append(u.pk)
    return ids, missing


def tester_rows():
    """[{id, masked}] of the current preview testers, for the owner page."""
    from .models import User
    ids = list(preview_testers())
    by = {u.pk: u for u in User.objects.filter(pk__in=ids)}
    return [{"id": i, "masked": mask_account(by[i]) if i in by else "—"}
            for i in ids]


def save_preview_testers(ids, by=None):
    """Store the global tester list (reserved row; created on first save)."""
    from .models import FeatureFlag
    ids = _clean_ids(ids)[:MAX_PREVIEW_TESTERS]
    f, _ = FeatureFlag.objects.get_or_create(
        key=PREVIEW_TESTERS_KEY,
        defaults={"enabled_all": False, "enabled_play": False, "rollout_pct": 0,
                  "dod_status": "hidden", "note": "Global preview testers (not a feature)"})
    f.allow_user_ids = ids
    if by is not None:
        f.updated_by = by
    f.save()
    invalidate()
    return ids
