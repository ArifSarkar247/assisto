/// feature-flags: the on-device mirror of the backend feature registry
/// (backend/core/feature_flags.py REGISTRY). Keys, owned ChatNav routes and
/// defaults MUST stay in lock-step with it (backend core.tests_feature_flags
/// parses this file). Data only: no user-facing strings.
///
/// [kFeatureDefaults] = TODAY's visibility. The app uses it only on a first
/// run with no network (no cached server answer yet), so a deploy never makes
/// a visible feature disappear and a code-gated one never appears.
library;

/// Every feature key -> visible by default.
const Map<String, bool> kFeatureDefaults = {
  'my_circle': true,
  'calls': true,
  'reminders': true,
  'birthdays': true,
  'meetings': true,
  'notes': true,
  'memory': true,
  'saved_items': true,
  'money': true,
  'budget': true,
  'budget_remittance': false,
  'tax_zakat': true,
  'money_wrapped': true,
  'money_voice': true,
  'subscriptions': true,
  'finance_tools': true,
  'payment_ladder': true,
  'mess_accounting': true,
  'expense_split': true,
  'samity': true,
  'house_rent': true,
  'prepaid_meter': true,
  'domestic_staff': true,
  'savings_challenge': true,
  'spending_advice': true,
  'price_radar': true,
  'family': true,
  'nominee': true,
  'safe_journey': true,
  'emergency': true,
  'scam_check': true,
  'fall_detect': false,
  'anti_theft': true,
  'cctv_watchman': true,
  // launch (owner 27 Oct): CCTV + vehicle tracking are launch features.
  'home_watchman': true,
  // cashguard: Guard Box (old phone reads a shop IP camera) — OFF until proof.
  'guard_box_mode': false,
  'disaster_alerts': true,
  'blood_donor': true,
  'kid_school': true,
  // kidswatch: kids GPS watch + School Mode — OFF until the real-watch test.
  'kids_watch': false,
  // missing: Missing person alert — OFF until the owner's two-phone test.
  'missing_alert': false,
  // blood: Blood donor panel — OFF until the owner's two-phone test.
  'blood_donors': false,
  // train: Train tracker + destination alarm — OFF until the real-train test.
  'train_tracker': false,
  'dest_alarm': false,
  'trip_recorder': false,
  'train_schedule_verified': false,
  // flag-itag: Bluetooth iTag tag (pair, ring, left behind, find phone) — OFF until the real-tag test.
  'itag_tags': false,
  // kidaudio: child emergency audio — OFF until the owner's two-phone test.
  'child_emergency_audio': false,
  'contacts': true,
  'voice_assistant': true,
  'documents': true,
  'service_guide': true,
  'nearby': true,
  // cityapp (owner 9 Nov 11:45): City Service — launches ON.
  'city_service': true,
  // nearby (owner 3 Nov): Sponsored business listings — OFF by default.
  'nearby_sponsored': false,
  // unseen-rename (owner 27 Oct): the daily info hub (was `unseen_world`).
  'daily_info': true,
  'unseen_bangladesh': true,
  'dictionary': true,
  'ramadan': true,
  // p3faith: offline Quran (Tanzil Arabic + Pickthall) - OFF until the owner's licence decision.
  'quran': false,
  // quranread: learn to read Quran (Noorani order) - OFF until a Qari reviews.
  'quran_learn': false,
  'watch_feed': true,
  'exam_result': true,
  'photo_studio': true,
  'ride_food': true,
  'vehicles': true,
  'vehicle_tracking': true,
  // veh100: remote engine cut OFF until a real relay test (server-enforced).
  'vehicle_engine_cut': false,
  'student_corner': true,
  'wedding_events': true,
  'qurbani': true,
  'probashi': true,
  // p3guides (3 Nov): Probashi Help + Student Timer/Official tabs - OFF until the owner's phone test.
  'official_corners': false,
  'farmer_mode': true,
  'wellness': true,
  'fitness': true,
  // p2food: food photo -> calories — OFF until the owner's real-phone test.
  'food_calories': false,
  'smartwatch': true,
  'daily_challenges': true,
  'contract_analyzer': true,
  'language_partner': true,
  // p2lang: IELTS practice inside Language Partner — OFF until real-phone proof.
  'language_packs': false,
  // learncert: Assisto learning certificate — OFF until real-phone proof.
  'learning_certificate': false,
  'daily_brief': true,
  'doc_scanner': true,
  'transcription': true,
  'travel_planner': true,
  'voice_mood': true,
  'proactive_ai': true,
  'area_community': false,
  'daily_tools': false,
  'agent_studio': false,
  'agent_core': false,
  'task_manager': true,
  'cost_estimator': true,
  'mock_interview': true,
  'quick_tools': true,
  'blog_writer': true,
  'jobs': true,
  'cv_builder': true,
  'career_plus': false,
  'ai_inbox': true,
  'pa_secretary': true,
  'ps_secretary': false,
  // p2plan (owner PART 2): AI daily planner
  'ai_daily_planner': false,
  'business': true,
  'crm': true,
  'business_agent': true,
  // ledger (owner Part 1 f): double-entry business books
  'accounting_v2': false,
  'booking_bot': false,
  'offers': true,
  'referral': true,
  // retention1 (big-week H)
  'retention_auto': false,
  // mktengine (owner P3-D): Marketing Engine v1
  'marketing_engine': false,
  // invdesign (owner item 1): invoice designs by business type
  'invoice_designs': false,
  // plans-v2 (owner 27 Oct): Free / Premium / Business limits + trial
  'plans_v2': false,
  // probashi-plan (owner 27 Oct): expat family plan - hidden until 100.
  'probashi_plan': false,
  'corporate_meetings': false,
  'remote_support': false,
  'marketing': false,
  'retention': false,
  'booking': false,
  // p3docs (3 Nov): Documents end-to-end lock + expiring share links.
  'vault_e2e': false,
  'vault_phone_first': false,
  // safeplans (3 Nov): Child / Safe Family / School Safe plans.
  'safe_plans': false,
  // carecall (4 Nov): Care Call - family care reminder call, LIVE for 8 Nov.
  'care_call': true,
  // fcbrain (9 Nov): background arrival watch - OFF until the owner approves Play.
  'family_auto_arrival': false,
  // amarket (3 Nov): Assisto Market v1 - hidden until a real pilot.
  // task-calendar (mockup 79, owner yes inbox 031)
  'task_calendar': false,

  // ps-suggest (mockup 82, owner yes inbox 031)
  'ps_notif_suggest': false,
  'assisto_market': false,
  // shop-offers (26 Dec): verified shops' own offers on the Offers page.
  'shop_offers_public': false,

  // sales-setup (26 Dec): AI sales 5-minute shop setup interview.
  'sales_setup_interview': false,

  // farm-listing (26 Dec): farmer listings, contact by request.
  'farmer_listing': false,

  // vehicle-sale (26 Dec): sell a vehicle safely (tracker hand-over).
  'vehicle_safe_sale': false,
  // The REAL Unseen World travel feature (owner 27 Oct) - not built yet.
  'unseen_world': false,
  'home_v2': true,
  // smsswitch: SMS-app money notifications (server kill switch, no route)
  'money_notif_sms': true,
  // ai-reply-core: AI reply (My Circle modes / notification suggestions)
  'ai_reply': false,
  'ai_reply_notif': false,
};

/// truth (owner FINAL ORDER 27 Oct): features whose only content is a data
/// source that is not connected yet (backend feature_flags.SOURCE_REQUIRED).
/// The server hides them for normal users until the source exists; on a
/// first run with no server answer the app hides them too.
const Set<String> kFeatureNeedsSource = {'dictionary', 'ai_inbox'};

/// unseen-rename: GET /features?fv=2 = "this app knows `daily_info`", so the
/// server sends `unseen_world` with its NEW meaning (the travel feature).
/// Without fv (apps before the rename) the server sends the daily info hub's
/// answer under the old name `unseen_world` (backend FF.LEGACY_KEYS).
const int kFeaturesVersion = 2;

/// Old key -> the key it meant, for an answer from before the rename.
const Map<String, String> kLegacyFeatureKeys = {'unseen_world': 'daily_info'};

/// ChatNav route -> the feature that owns it. Routes not listed here (core
/// screens: settings, plans, legal, notifications, feedback, AI chat, the
/// medical routes gated by feature_gates.dart) are never hidden by a flag.
const Map<String, String> kRouteFeature = {
  'circle': 'my_circle',
  'circle_add': 'my_circle',
  'messages': 'my_circle',
  'channels': 'my_circle', // channels (2 Nov)
  'communities': 'my_circle', // channels (2 Nov)
  'groups': 'my_circle',
  'status': 'my_circle',
  'circle_privacy': 'my_circle',
  'circle_calls': 'calls',
  'reminders': 'reminders',
  // p2plan: task manager (push 'tasks') + AI daily planner
  'task_manager': 'task_manager',
  'day_planner': 'ai_daily_planner',
  'birthdays': 'birthdays',
  'meetings': 'meetings',
  'notes': 'notes',
  'memory': 'memory',
  'money': 'money',
  'budget': 'budget',
  'remittance': 'budget_remittance',
  'probashi_plan': 'probashi_plan',
  'tax': 'tax_zakat',
  'wrapped': 'money_wrapped',
  'money_voice': 'money_voice',
  'subscriptions': 'subscriptions',
  'finance': 'finance_tools',
  'payment_ladder': 'payment_ladder',
  'family': 'family',
  'nominee': 'nominee',
  'journey': 'safe_journey',
  'journey_watch': 'safe_journey', // journey100
  'journey_settings': 'safe_journey', // journey100
  'safety': 'safe_journey',
  'emergency': 'emergency',
  'voice_sos': 'emergency',
  'emergency_hub': 'emergency',
  'scam': 'scam_check',
  'fall_detect': 'fall_detect',
  'lost_stolen': 'anti_theft',
  'my_lost_phone': 'anti_theft',
  'watched_phones': 'anti_theft',
  'recovery': 'anti_theft',
  'phone_safety': 'anti_theft',
  'security': 'anti_theft',
  'sell_phone': 'anti_theft',
  'used_phone_check': 'anti_theft',
  'shop_box': 'cctv_watchman',
  'watchman': 'home_watchman',
  // cctvx: alerts passed to me / clips shared with me
  'watchman_inbox': 'home_watchman',
  'watchman_sos_live': 'home_watchman', // cctvarm
  'disaster': 'disaster_alerts',
  'contacts': 'contacts',
  'voice_assistant': 'voice_assistant',
  'voice_settings': 'voice_assistant',
  'documents': 'documents',
  'guide': 'service_guide',
  // p3feed: Today feed (a Discover card on Home can open it)
  'daily_today': 'daily_info',
  'nearby': 'nearby',
  // cityapp: City Service
  'city': 'city_service',
  'unseen': 'unseen_bangladesh',
  'dictionary': 'dictionary',
  'ramadan': 'ramadan',
  'quran': 'quran',
  'quran_learn': 'quran_learn',
  'watch_feed': 'watch_feed',
  'exam': 'exam_result',
  'photo_studio': 'photo_studio',
  'photo_enhance': 'photo_studio',
  'ride_food': 'ride_food',
  'vehicles': 'vehicles',
  'vehicle_tracking': 'vehicle_tracking',
  'car_mode': 'vehicle_tracking',
  'kids_watch': 'kids_watch',
  'missing_alert': 'missing_alert',
  'blood_panel': 'blood_donors',
  // ownerfix: old links -> the one panel
  'blood_donor': 'blood_donors',
  'train_tracker': 'train_tracker',
  'dest_alarm': 'dest_alarm',
  'itag_tags': 'itag_tags',
  'kid_audio': 'child_emergency_audio',
  'agent_studio': 'agent_studio',
  'agent_core': 'agent_core',
  'agent_approvals': 'agent_core',
  'jobs': 'jobs',
  'cv': 'cv_builder',
  'job_alerts': 'jobs', // mock07
  'resume': 'cv_builder',
  'inbox': 'ai_inbox',
  'business': 'business',
  'khata': 'business',
  'bargain_rules': 'business',
  'business_plans': 'business',
  'crm': 'crm',
  'booking': 'booking_bot',
  'market': 'assisto_market',
  'safe_plans': 'safe_plans',
  // carecall: Care Call home
  'carecall': 'care_call',
  'my_bookings': 'booking_bot',
  'books': 'accounting_v2',
  'acct': 'accounting_v2', // acctui
  'offers': 'offers',
  'referral': 'referral',
  // retention1: owner screen + the customer's shop messages
  'retention_auto': 'retention_auto',
  'retention_inbox': 'retention_auto',
  // mktengine: Marketing Engine v1
  'marketing_engine': 'marketing_engine',
  'sales_agent': 'business_agent',
  'prepaid_meter': 'prepaid_meter',
  'contract': 'contract_analyzer',
};
