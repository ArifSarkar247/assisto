# আপনার পুরোনো পরিকল্পনা বনাম আজকের অ্যাপ — ফাঁকের হিসাব (২৪ Dec ২০২৬)

**আদেশ:** মালিক, ২৪ Dec, অংশ ৩: "পুরোনো নোট (২ Nov-এর হাতে লেখা নোট, আইডিয়ার তালিকা) থেকে যা এখনো অ্যাপে নেই, কোড দেখে মিলিয়ে REMAINING_WORK-এ যোগ করো, সৎ পরিকল্পনাসহ, তারপর বানাও।"

**কী দেখা হয়েছে:** `origin/main` (0f2e9be53)-এর কোড (`app/lib`, `app/android_overlay`, `backend/core`, `backend/web`), git log, বাকি রাখা শাখা (`ci/hik-direct-engine`, `ci/legacy-inactivity`, `ci/meeting-engine`, `ci/remote-support-engine`, `ci/design-*`), আর **লাইভ সার্ভারের সুইচ** (`https://api.lifeassisto.com/api/v1/features`, Play-সংস্করণ ও APK-সংস্করণ দুটোই, লগইন ছাড়া পড়া — সাধারণ ব্যবহারকারী যা পান)। মিলিয়ে দেখা হয়েছে `REMAINING_WORK_BN.md` (২৪ Dec)-এর সঙ্গে।

**উৎস:** `OWNER_VISION_CHECKLIST_BN.md` (৬২টি আইটেম, ৪ Nov), `OWNER_VISION_CHECKLIST_ORDER_4NOV_0222.md`, সব `OWNER_*.md` আদেশ (৬৬টি ফাইল), `archive/QUEUE_until_9nov.md`, `archive/RESUME_PLAN_until_9nov.md`, `PART2_PART3_TABLE_BN.md`, `TOP10_MONEY_FEATURES_BN.md`, `BIG_WEEK_PLAN_BN.md`, `NEW_SERVER_START.md` §৭ (পুরোনো রোডম্যাপ), `ASSISTO_REPORT.md` (১৪ Oct-এর রোডম্যাপ), `mockups/README_BN.md`।

## ২ Nov-এর হাতে লেখা নোট — পাওয়া গেছে কি?

**সৎ উত্তর: আপনার হাতে লেখা আসল পাতা (ছবি বা স্ক্যান) রিপোজিটরিতে নেই।** ছবি/PDF খুঁজে দেখা হয়েছে — নেই। যা আছে তা হলো সেই নোটের **লিখিত রূপ**, যা ২ Nov সকালে `.phaseB/QUEUE.md`-এ তোলা হয়েছিল:
- কমিট `e6d5c1182` (২ Nov ০৪:৫৯ UTC) — "OWNER BACKLOG ORDER (2 Nov)": আগে ব্লকার, তারপর প্রথম অগ্রাধিকার (A1 My Circle, A2 নিখোঁজ সতর্কতা, B রক্তদাতা, C ট্রেন), তারপর **পার্ট ১** (a–i: চোরের ছবি, শিশুর জরুরি অডিও, GPS চিপ, "কোথায় কিনবেন", অ্যাকাউন্টের ধরন, লিস্টেড-কোম্পানি হিসাব, ইনভয়েস, CRM, AI সেলস)।
- কমিট `90e3fa5ef` — **পার্ট ২** (২.১–২.১০: পিএস, সিভি, জব হান্টার, মক ইন্টারভিউ, টাস্ক ম্যানেজার, খরচ অনুমানক, কুইক টুলস, ভাষা সঙ্গী, খাবারের ক্যালরি, AI দৈনিক প্ল্যানার)।
- কমিট `04ab816b2` — **পার্ট ৩** (৩.১–৩.১৪: হোম ফিড, ডকুমেন্ট, সেবা-গাইড, দৈনিক তথ্য, রমজান, কুরআন, প্রবাসী, ছাত্র, ভ্রমণ, বিয়ে, রাইড-খাবার, কৃষক, অদেখা দুনিয়া, কমিউনিটি)।
- এখন এগুলো আছে `owner_actions/archive/QUEUE_until_9nov.md` আর `PART2_PART3_TABLE_BN.md`-এ।

**"আইডিয়ার তালিকা / রোডম্যাপ":** আলাদা কোনো "ideas roadmap" ফাইল নেই। যা পাওয়া গেছে: (১) আপনার "আইডিয়া ১" (অভিভাবকের অনুরোধে যাত্রা) ও "আইডিয়া ২" (শিশুর স্কুল-মোড + 4G ঘড়ি) — STATUS ও git log-এ; (২) `TOP10_MONEY_FEATURES_BN.md` (২৭ Oct)-এর নতুন আইডিয়া (চুক্তির ঝুঁকি, ইউটিলিটি গার্ড, ছেলের গলায় ভয়েস কল); (৩) `BIG_WEEK_PLAN_BN.md` (A–I + "পরে"); (৪) `NEW_SERVER_START.md` §৭ আর `ASSISTO_REPORT.md`-এর ১৪ Oct রোডম্যাপ (গাড়ি বিক্রি, iOS প্রস্তুতি)।

## মোট হিসাব

**মোট ১১২টি আইটেম মেলানো হয়েছে: ✅ অ্যাপে আছে ৫৮ · 🟡 আংশিক ১৫ · ❌ নেই ২ · ⏳ মালিকের অপেক্ষায় ৩৭।**

- ভিশন চেকলিস্টের ৬২টি: ✅ ২৫ · 🟡 ৯ · ❌ ০ · ⏳ ২৮ (৪ Nov-এ ছিল ✅ ৩ · 🟡 ৫০ · ❌ ৯ — তখন ✅ মানে ছিল "আসল ফোনে প্রমাণ")।
- ২ Nov নোটের বাড়তি ২২টি: ✅ ১৬ · 🟡 ৪ · ⏳ ২।
- আইডিয়া ও পুরোনো রোডম্যাপের ১৩টি: ✅ ৭ · 🟡 ১ · ❌ ২ · ⏳ ৩।
- ৪ Nov-এর পরের আদেশের ১৫টি: ✅ ১০ · 🟡 ১ · ⏳ ৪।

**চিহ্নের মানে (এই ফাইলে):**
- ✅ **অ্যাপে আছে** = কোড main-এ আছে আর লাইভ সুইচ সাধারণ ব্যবহারকারীর জন্য চালু। **এর মানে ৯/১০ নয়** — কোয়ালিটি বোর্ডে ৬১টি সারির একটিও এখনো ৯ নয়, কারণ আসল-ফোন প্রমাণ (Test Lab চাবি + আপনার পরীক্ষা) বাকি।
- 🟡 **আংশিক** = মূল অংশ আছে, কিন্তু আপনার চাওয়া কোনো নির্দিষ্ট অংশ কোডে নেই।
- ❌ **নেই** = কোডে কিছুই নেই।
- ⏳ **মালিক** = কোড তৈরি (main-এ বা শাখায়), কিন্তু আপনার একটি ধাপ ছাড়া ব্যবহারকারী পান না (সুইচ, নকশায় "হ্যাঁ", চাবি, Meta অনুমোদন, যন্ত্র কেনা, খরচের সিদ্ধান্ত)।

> **সবচেয়ে বড় সৎ খবর:** লাইভ সার্ভারে **Play-তে ৩৫টি সুইচ বন্ধ** (APK-তে ৩৪টি)। আপনার স্থায়ী নিয়ম "৮ Nov থেকে সব ফিচার চালু, কিছু লুকানো নয়" — কিন্তু আজও এগুলো সাধারণ ব্যবহারকারী দেখেন না: `agent_core`, `agent_studio`, `ai_inbox`, `ai_reply`, `ai_reply_notif`, `area_community`, `assisto_market`, `booking`, `career_plus`, `child_emergency_audio`, `corporate_meetings`, `dictionary`, `fall_detect`, `family_auto_arrival`, `food_calories`, `guard_box_mode` (শুধু Play), `invoice_designs`, `itag_tags`, `kids_watch`, `language_packs`, `learning_certificate`, `marketing`, `marketing_engine`, `nearby_sponsored`, `plans_v2`, `probashi_plan`, `quran`, `quran_learn`, `remote_support`, `retention`, `safe_plans`, `train_schedule_verified`, `train_tracker`, `trip_recorder`, `vehicle_engine_cut`। REMAINING_WORK-এ এদের মধ্যে শুধু `quran` আর `blood_donors`-এর কথা আছে। তাই নিচে নতুন আইটেম "নতুন-১৪"।

---

## ক) ভিশন চেকলিস্টের ৬২টি আইটেম

| নম্বর | ফিচার | অবস্থা | প্রমাণ | কী বাকি |
|---|---|---|---|---|
| ১ | কলের পরে নোট (SIM + WhatsApp/Messenger কল শেষে কার্ড, রেকর্ড নয়) | ✅ | `app/android_overlay/.../notiflisten/AssistoNotifListener.kt`, `NotifAllow.kt` (`VOIP_CALL_APPS`), `app/lib/notiflisten/callmoney_screens.dart`; বোর্ড সারি ১৮ = ৫; ৭৯১f619f5 | আসল ফোন + Play নোটিফিকেশন-অ্যাক্সেস ঘোষণা (মালিক) — REMAINING-এ আছে |
| ২ | নোটিফিকেশন থেকে টাকার হিসাব (bKash/Nagad/Rocket/ব্যাংক, READ_SMS নয়) | ✅ | `NotifAllow.kt` (অনুমোদিত অ্যাপের তালিকা), `NotifListenService.monthlyByWallet` (প্রতি ওয়ালেটের মাসিক সারাংশ) | আসল নোটিফিকেশনে পরীক্ষা (মালিক) |
| ৩ | "Hey Assisto" ওয়েক ওয়ার্ড | ✅ | `wake_disclosure_screen.dart`, `voice_assistant_settings_screen.dart`; বোর্ড ১৯ = ৫ | Realme-এ ১০/১০ + ব্যাটারি; নকশা ০২-এ আপনার হ্যাঁ — REMAINING P2#২-এ আছে |
| ৪ | ভয়েস ও টেক্সট অ্যাকশন (SIM কল, My Circle, WhatsApp প্রিফিল, অ্যালার্ম…) | ✅ | বোর্ড ২০; agentvoice ১২/১২ (50990714006) | আসল ফোন প্রমাণ — REMAINING-এ আছে |
| ৫ | AI চ্যাট রিবিল্ড | ✅ | বোর্ড ১ = ৫; ২২ Dec লাইভ (ক্রেডিট ফেরত, ভাষা) | রাতের আসল-মডেল পরীক্ষার খরচ-সিদ্ধান্ত (মালিক) |
| ৬ | Muse-ধরনের সক্রিয় এজেন্ট (সকালের ব্রিফ, লক্ষ্য → কাজ) | ⏳মালিক | কোড `backend/core/agentcore/`, `app/lib/screens/agent_core/`; লাইভে `agent_core` বন্ধ | ~$৫-এর আসল-মডেল পরীক্ষায় হ্যাঁ → সুইচ চালু |
| ৭ | Agent Core (AF-1…AF-19) | ⏳মালিক | AF-1…AF-6 কোডে বন্ধ (agent-eval 50880172673) | একই — `agent_eval --live` অনুমতি |
| ৮ | My Circle চ্যাট | ✅ | বোর্ড ২ = ৭ | দুই ফোন + Test Lab |
| ৯ | ভয়েস/ভিডিও কল + PiP + গ্রুপ কল | ✅ | `group_call_screen.dart`, বোর্ড ৩ = ৫ | ৩-ফোন পরীক্ষা; ৫+ জনে SFU খরচ (মালিক) |
| ১০ | নিরাপদ যাত্রা | ✅ | বোর্ড ৪ = ৭ | দুই ফোনে যাত্রা (মালিক) |
| ১১ | পরিবারের SOS ও Family Care | ✅ | বোর্ড ১০ = ৭; ভাগের খাতা (0183) | নকশা ১৯-এ হ্যাঁ + দুই ফোন |
| ১২ | চুরি-রোধ / হারানো ফোন | ✅ | `AssistoDeviceAdminReceiver.kt`, `antitheft/`; বোর্ড ১১ = ৫ | দুই ফোনে SIM-বদল/লক/ছবি (মালিক) |
| ১৩ | CCTV (শপ বক্স, পুরোনো ফোন = ক্যামেরা, সতর্কতা, প্রমাণ-প্যাক) | ✅ | `screens/watchman/`, `shopbox/PhoneCamService.kt`; বোর্ড ৯ = ৫ | Guard Box Play-তে বন্ধ (`guard_box_mode`, ক্যামেরা-FGS ঘোষণা) + আসল ক্যামেরা পরীক্ষা (মালিক) |
| ১৪ | গাড়ি ট্র্যাকিং | ✅ | `app/lib/vehicle/`, `vehicle_service.py`; বোর্ড ১২ = ৭ | আসল ST-906 (মালিক); ইঞ্জিন-বন্ধ সুইচ বন্ধ |
| ১৫ | রিমাইন্ডার ও নোট | ✅ | বোর্ড ১৩ = ৭ | ColorOS/MIUI আসল ফোন |
| ১৬ | খাতা, বাকির তাগাদা, accounting_v2, ইনভয়েস | ✅ | `accounting_v2` লাইভে চালু; বোর্ড ৮ | থার্মাল প্রিন্টার পরীক্ষা (মালিক) |
| ১৭ | AI সেলস সহকারী | ⏳মালিক | `SellerChannel.KINDS`-এ `assisto` (অ্যাপের ভেতরে) + Messenger/IG/WhatsApp; `ai_inbox` বন্ধ | Meta App Review; নকশা ২৩ |
| ১৮ | CRM + অটোমেশন (win-back ৩০/৬০/৯০, রিফিল, মতামত) | ⏳মালিক | `logic/retention.py` (৩০/৬০/৯০ ধাপ); `retention`, `marketing` বন্ধ | সুইচ + Meta টেমপ্লেট |
| ১৯ | ফটো স্টুডিও | ⏳মালিক | `photo_studio_screen.dart`; বোর্ড ২২ | ছবির AI প্রোভাইডার/খরচ; নকশা ২৪ |
| ২০ | কেয়ার কল | ✅ | `app/lib/carecall/` (নিজের গলার ক্লিপ `cc_recorder.dart`) | লক-স্ক্রিনে ColorOS/MIUI (মালিক) |
| ২১ | প্ল্যান ও ক্রেডিট | ✅ | বোর্ড ৭ = ৬; `plans_v2` বন্ধ | Play license-tester দিয়ে আসল কেনা (মালিক) |
| ২২ | অ্যাকাউন্ট রিকভারি (PART 8, ৭ পয়েন্ট) | 🟡 | `account_security_screen.dart`, `account_recovery_screens.dart` (৪৮ ঘণ্টা হোল্ড, পরিবারের নিশ্চিতকরণ), `account_recovery.py`; বোর্ড ৫২ = ৬ | **"Google দিয়ে এক ট্যাপে যাচাই" নেই** (পাতায় সৎভাবে লেখা "Google সাইন-ইন নেই") → **নতুন-৯** |
| ২৩ | কাছের জরুরি তালিকা (Nearby) | ✅ | বোর্ড ৫৩ = ৭ | আসল ফোন |
| ২৪ | পার্সোনাল সেক্রেটারি (PS) | 🟡 | `screens/pa/` (২৫টি পাতা, কর্পোরেট বস মোডসহ), `ps_pickup_sheet.dart` | মেসেজ থেকে কাজ তোলা **শুধু কপি-পেস্ট করলে**; অনুমতি-দেওয়া চ্যাট নোটিফিকেশন থেকে নিজে প্রস্তাব নেই → **নতুন-৪** |
| ২৫ | অ্যাপ চালু হয় (Realme 9i) | ✅ | বিল্ড ১০৩ মালিক-নিশ্চিত; বোর্ড ৫৫ | Test Lab ম্যাট্রিক্স |
| ২৬ | Play লিস্টিং + production | ⏳মালিক | 10378 production-এ, 10436 internal/closed-এ | নতুন বিল্ড production-এ তোলা — শুধু আপনার সিদ্ধান্ত |
| ২৭ | ইমেইল (SMTP) | ✅ | `email_sender.py`; বোর্ড ৫৮ | — |
| ২৮ | ওয়েবসাইট | ✅ | বোর্ড ৫৭ | v3 প্রিভিউতে "লাইভ OK" (মালিক) |
| ২৯ | Business AI Real Impact (৪–৫ স্তম্ভ) | 🟡 | `BUSINESS_AI_AUDIT_BN.md`; কুরিয়ার (`bizagent_couriers`), বাল্ক-দাম (`market.py`), দৈনিক রিপোর্ট (`bizagent_daily`) | **AI সেলস ব্রেইনের ৪টি অংশ নেই** (নিচে ঘ-৯) → **নতুন-২**; বাকিটা Meta |
| ৩০ | জব হান্টার | ⏳মালিক | `job_hunter.py`, Careerjet/ReliefWeb অ্যাডাপ্টার; `career_plus` বন্ধ | ReliefWeb appname; নকশা ০৭/২০; সুইচ |
| ৩১ | সিভি বিল্ডার | ⏳মালিক | `cv_builder_screen.dart`; `career_plus` বন্ধ | "ads line" মানে কী — আপনার উত্তর; সুইচ |
| ৩২ | মক ইন্টারভিউ | ⏳মালিক | `mock_interview_screen.dart`; `career_plus` বন্ধ | সুইচ |
| ৩৩ | মার্কেটিং ইঞ্জিন "প্রচার" | ⏳মালিক | `screens/mktengine/`; `marketing_engine` বন্ধ | Meta; নকশা ০৮ (অফার কোড) |
| ৩৪ | Assisto Market (বিড, গ্রুপ-বাই, COD) | ⏳মালিক | `market.py` (র‍্যাংকিং, বাল্ক টিয়ার); `assisto_market` বন্ধ | আইনি M1–M7; নকশা ০৮/২০ |
| ৩৫ | COD কনফার্মেশন | 🟡 | বোর্ড ২৫ = ৬ | আসল পেজে চলা Meta-নির্ভর (REMAINING P2#৮-এ আছে) |
| ৩৬ | অ্যাপয়েন্টমেন্ট বুকিং বট | ⏳মালিক | `screens/booking/`; `booking` বন্ধ | নকশা ২৫; সুইচ |
| ৩৭ | অফার ও কুপন খোঁজা | 🟡 | `offers_screens.dart`, `OfferPrefs`/`OfferNotifLog` (ব্র্যান্ডের অফার, দিনে সর্বোচ্চ ২টি) | **কুপন কোড, দোকানের নিজের অফার + বুস্ট, এলাকার অফার-সতর্কতা নেই**; বোর্ডে সারিও নেই → **নতুন-১** |
| ৩৮ | ভাষা সঙ্গী (৮ ভাষা, IELTS, উচ্চারণ) | ⏳মালিক | `screens/lp2/` (১১টি ফাইল), `ielts_screen.dart`; `language_partner` চালু কিন্তু **`language_packs` (৮ ভাষা + IELTS) বন্ধ** | ভাষাভাষী রিভিউ + সুইচ |
| ৩৯ | কুরআন + নূরানী + রমজান | ⏳মালিক | `app/lib/quran/` (আরবি Tanzil, QuranEnc বাংলা/ইংরেজি, তিলাওয়াত, তাফসির); `quran`, `quran_learn` বন্ধ; রমজান চালু | ক্বারি রিভিউ + সুইচ (আপনার সিদ্ধান্ত); রমজান ২০২৭ → **নতুন-৫** |
| ৪০ | লার্নিং সার্টিফিকেট | ⏳মালিক | `learn_cert_screen.dart`; `learning_certificate` বন্ধ | উত্তর-চাবির সিদ্ধান্ত |
| ৪১ | প্রবাসী প্ল্যান + কর্নার + বাজেট | ⏳মালিক | কর্নার ও বাজেট চালু; `probashi_plan` বন্ধ | দেশভিত্তিক দাম অনুমোদন + Play পণ্য |
| ৪২ | অদেখা দুনিয়া | ⏳মালিক | `unseen_world_screen.dart`, সুইচ চালু | সাইটের অনুমতি/উৎস (A/B/C) |
| ৪৩ | ট্র্যাকার চিপ / iTag | ⏳মালিক | `screens/itag/`, `ItagEngine.kt`; `itag_tags` বন্ধ | আসল iTag-এ ১৩ ধাপ |
| ৪৪ | টাস্ক ম্যানেজার, খরচ অনুমানক, কুইক টুলস, AI প্ল্যানার | 🟡 | `task_manager_screen.dart` (সাব-টাস্ক, শেয়ার, ভয়েস), `day_planner_screen.dart` (চালু), `cost_estimator.py` | **টাস্কের ক্যালেন্ডার ভিউ নেই** → **নতুন-৭**; **অনুমানকে আসল বাজারদর নেই** (শুধু ব্যবহারকারীর সংখ্যা) → **নতুন-৮** |
| ৪৫ | খাবারের ছবি → ক্যালরি | ⏳মালিক | `food_calories_screen.dart`; `food_calories` বন্ধ | ভিশন প্রোভাইডার + নকশা ২৬ |
| ৪৬ | হোম লাইভ ফিড (ডলার, সোনা, খেলা) | 🟡 | `world_service.py`, `tests_p3feed.py` (ডলার/সোনা মালিক-লেখা, পুরোনো হলে "stale") | খেলার স্কোর লাইসেন্স-চাবি ছাড়া নেই; মোবাইল প্যাকেজ অফার নেই — homefeed REMAINING P1#১০-এ আছে |
| ৪৭ | ডকুমেন্ট ভল্ট (লিখে যোগ, বায়োমেট্রিক, রিকভারি) | ✅ | `vault_screen.dart` (`_add` লিখে যোগ), `vault/vault_lock.dart`, `vault_recovery_screen.dart` | আসল ফোন |
| ৪৮ | সেবা-গাইড, ছাত্র, ভ্রমণ, বিয়ে, রাইড-খাবার, কৃষক | 🟡 | বিয়ে: অতিথি/বাজেট/ভেন্ডর/কার্ড/দিনের সূচি (`wedding_events_screen.dart`); গাইড, ছাত্র, ভ্রমণ চালু | **কৃষক মোডে ৩টি অংশ নেই** (নিচে খ-২২) → **নতুন-৬** |
| ৪৯ | ইনভয়েস ডিজাইন (ব্যবসার ধরন অনুযায়ী) | ⏳মালিক | কোড আছে; `invoice_designs` বন্ধ | সুইচ + প্রিন্টার পরীক্ষা |
| ৫০ | রক্তদাতা, ট্রেন ব্যানার, হোমের বিজ্ঞাপন | ⏳মালিক | রক্তদাতা চালু; `train_tracker` বন্ধ | আপনার আদেশ (১৭ Nov J): Rangpur Express + ২টি ট্রেন closed-এ দেখে সুইচ |
| ৫১ | ভাসমান চ্যাট বাবল | ✅ | বোর্ড ৪৭ | ColorOS প্রমাণ |
| ৫২ | চ্যানেল, কমিউনিটি, ভিউ-ওয়ান্স | ✅ | বোর্ড ৪৮; `area_community` বন্ধ | দুই ফোন |
| ৫৩ | Owner Admin + ভিশন চেকলিস্ট পাতা | 🟡 | পাতা আছে (`backend/web/owner/boards.py`, কমিট 10331a64a) | পাতাটা `OWNER_VISION_CHECKLIST_BN.md` পড়ে — ফাইলটা **৪ Nov-এর পর আর হালনাগাদ হয়নি**, তাই Owner Admin আজও "✅ ৩ · 🟡 ৫০ · ❌ ৯" দেখায় → **নতুন-১৫** |
| ৫৪ | সেফটি প্ল্যান + ম্যাপ-খরচ + দুই অভিভাবক | ⏳মালিক | `guardian2_panel.dart`; `safe_plans` বন্ধ | Play পণ্য ৫টি |
| ৫৫ | বিজ্ঞাপন (AdMob) | ✅ | ১৪ Dec থেকে আসল বিজ্ঞাপন; `AD_MEDIATION_SETUP_BN.md` | UMP আসল ফোনে |
| ৫৬ | রিমোট সাপোর্ট | ⏳মালিক | শাখা `ci/remote-support-engine` (ba19383c, ২৯ টেস্ট) | নকশা ০৪-এ হ্যাঁ + শুধু-দেখা না নিয়ন্ত্রণ |
| ৫৭ | ভিডিও মিটিং (কর্পোরেট) | ⏳মালিক | শাখা `ci/meeting-engine` (dc27ff9c, ৩১ টেস্ট) | নকশা ০৫-এ হ্যাঁ + ৮+ জনে SFU খরচ |
| ৫৮ | ডিজিটাল উত্তরাধিকার | ⏳মালিক | শাখা `ci/legacy-inactivity` (b73d0b79, ২৫ টেস্ট) | নকশা ০৬-এ হ্যাঁ + ৪টি সিদ্ধান্ত |
| ৫৯ | বাচ্চাদের ঘড়ি + স্কুল-মোড | ⏳মালিক | `kid_school_screen.dart` (চালু), `screens/kids_watch/`; `kids_watch` বন্ধ | ঘড়ি কেনা |
| ৬০ | সন্তানের জরুরি অডিও | ⏳মালিক | `screens/kid_audio/`; `child_emergency_audio` বন্ধ | ঘড়ির দিকের সিদ্ধান্ত |
| ৬১ | Hikvision/Dahua সরাসরি | ⏳মালিক | শাখা `ci/hik-direct-engine` (d58565ad, ২২ টেস্ট) | নকশা ০৩-এ হ্যাঁ |
| ৬২ | লিংকড ডিভাইস / এনক্রিপ্টেড ব্যাকআপ | ✅ | বোর্ড ৫০ | দুই ফোন |

## খ) ২ Nov-এর নোট — চেকলিস্টে আলাদা নেই এমন ২২টি

| নম্বর | ফিচার | অবস্থা | প্রমাণ | কী বাকি |
|---|---|---|---|---|
| ১ | A1 My Circle: ক্লিকযোগ্য লিংক, প্রিভিউ, নিরাপদ-লিংক; পরিবার/অন্যরা; অনেক-থেকে-অনেক অভিভাবক | ✅ | `circle_guardians_screen.dart`; QUEUE "DONE (board 63-70)" | — |
| ২ | A2 নিখোঁজ সতর্কতা + খুঁজে পাওয়ার শেয়ার | ✅ | `app/lib/screens/missing/`; `missing_alert` লাইভে চালু | দুই ফোন |
| ৩ | পার্ট ১-a চোরের সেলফি, SIM-বদল, আনইনস্টল-চেষ্টার সতর্কতা | ✅ | `AssistoDeviceAdminReceiver.kt`, `intruder_consent_screen.dart`, `logic/antitheft.py` | দুই ফোন |
| ৪ | পার্ট ১-d "কোথায় কিনবেন" লিংক | ✅ | `app/lib/widgets/where_to_buy.dart` | — |
| ৫ | পার্ট ১-e অ্যাকাউন্টের ধরন (ব্যক্তিগত/ব্যবসা/দুটোই) | ✅ | `app/lib/widgets/account_mode_ui.dart` | — |
| ৬ | পার্ট ১-f লিস্টেড-কোম্পানি মানের হিসাব | ✅ | `accounting_v2` চালু | — |
| ৭ | পার্ট ১-i Facebook/Instagram কমেন্টের উত্তর | ⏳মালিক | কোড আছে (ad-safety গার্ডসহ) | Meta App Review |
| ৮ | ২.১ PA → পিএস নাম বদল, সবার জন্য পিএস, কর্পোরেট বস | ✅ | b275; `screens/pa/` (বোর্ড প্যাক, VIP, মিটিং মিনিটস…), `ps_secretary` চালু | WhatsApp থেকে নিজে-তোলা → নতুন-৪ |
| ৯ | ২.৫ টাস্ক ম্যানেজার (সাব-টাস্ক, শেয়ার, ক্যালেন্ডার, ভয়েস) | 🟡 | `task_manager_screen.dart` (সাব-টাস্ক `subtasksOf`, `/tasks/shared`, `voice_input`) | ক্যালেন্ডার ভিউ নেই (রিমাইন্ডারে আছে, টাস্কে নেই) → নতুন-৭ |
| ১০ | ২.৬ খরচ ও সময় অনুমানক — আসল স্থানীয় দাম | 🟡 | `cost_estimator.py` ("কখনো দাম বানায় না"), টেমপ্লেট `/estimate/templates` | অফিসিয়াল দামের উৎস নেই → নতুন-৮ |
| ১১ | ২.৭ কুইক টুলস | ✅ | `quick_tools_screen.dart`, `daily_tools` চালু | — |
| ১২ | ২.১০ AI দৈনিক প্ল্যানার | ✅ | `day_planner_screen.dart`, `ai_daily_planner` চালু | — |
| ১৩ | ৩.৩ সেবা-গাইড (ধাপে ধাপে, অফিসিয়াল লিংক) | ✅ | `guide_screen.dart`, `logic/guides.py` | ফি-র স্ক্রিনশট (মালিক) |
| ১৪ | ৩.৪ দৈনিক তথ্য ও সেবা | ✅ | `daily_tools_screen.dart`, `world_service.py` | — |
| ১৫ | ৩.৫ রমজান ট্র্যাকার — **সময়সীমা জানুয়ারি ২০২৭** | 🟡 | `ramadan_screen.dart`: ৬৪ জেলার সেহরি/ইফতার (`ramadan_district.dart`), রোজার খাতা, দোয়া, যাকাত, আসল অ্যালার্ম; `ramadan` চালু | ২০২৭-এর শুরুর তারিখ এখন **আনুমানিক** (`approx_next_ramadan`, "approximate: True"); চাঁদ দেখা কমিটির তারিখ Owner Admin থেকে সবার ফোনে পাঠানোর উপায় নেই → নতুন-৫ |
| ১৬ | ৩.৭ প্রবাসী কর্নার | ✅ | `official_corners` চালু | দুই ফোন |
| ১৭ | ৩.৮ ছাত্র কর্নার | ✅ | `student_corner_screen.dart` | — |
| ১৮ | ৩.৯ ভ্রমণ প্ল্যানার | ✅ | `travel_planner_screen.dart` | একসাথে এডিট = নকশা ০১ (মালিক) |
| ১৯ | ৩.১০ বিয়ে ও ইভেন্ট (অতিথি, বাজেট, ভেন্ডর, আমন্ত্রণ, দিনের পরিকল্পনা) | ✅ | `wedding_events_screen.dart` (`InvitationCardScreen`, `WeddingScheduleTab`) | দুই ফোনে RSVP |
| ২০ | ৩.১১ রাইড ও খাবার | ✅ | `ride_food_screen.dart` | — |
| ২১ | ৩.১৪ My Circle কমিউনিটি — "শুধু পরিকল্পনা, মালিক পরে বলবেন" | ⏳মালিক | — | আপনার ব্যাখ্যা এখনো আসেনি |
| ২২ | ৩.১২ কৃষক মোড (ফসল, গবাদিপশুর খাবার বয়স+ওজনে, টিকা, DAM দাম, তালিকাভুক্ত কৃষক) | 🟡 | `logic/farmer_mode.py` (খাতা, টিকার সময়), `farmer/farmer_help.dart` (ফসলের ক্যালেন্ডার, DAM সাইট খোলে — দাম দেখায় না) | **গবাদিপশুর খাবারের হিসাব নেই, DAM দাম নেই, কৃষক/পশুর তালিকা + অনুরোধে যোগাযোগ নেই** → নতুন-৬ |

## গ) আপনার আইডিয়া ও পুরোনো রোডম্যাপ — ১৩টি

| নম্বর | ফিচার | অবস্থা | প্রমাণ | কী বাকি |
|---|---|---|---|---|
| ১ | আইডিয়া ১: অভিভাবকের অনুরোধে যাত্রা | ✅ | `backend/core/guardian_journey.py`, `guardian_request_screen.dart` (কমিট 5e023e646, 7c7654ff1) | দুই ফোন |
| ২ | আইডিয়া ২: শিশুর স্কুল-মোড | ✅ | `kid_school_screen.dart` | ঘড়ির অংশ = ক-৫৯ |
| ৩ | টপ১০ #১: মা-বাবাকে ছেলের রেকর্ড করা গলায় ওষুধের কল (অ্যাপে) | ✅ | কেয়ার কলে নিজের গলা (`carecall/cc_recorder.dart`, `CareCallVoice`) | — |
| ৪ | টপ১০ #১-খ: স্মার্টফোন নেই এমন মা-বাবাকে আসল ফোন-কল (IVR); সেহরির জাগানো কল | ⏳মালিক | `core/integrations.py`-তে `"ivr"` শুধু সিম (available=False); রমজান পাতায় "চাবি লাগবে" লেখা | IVR প্রোভাইডার + প্রতি মিনিট খরচের সিদ্ধান্ত → নতুন-১৩ |
| ৫ | টপ১০ #৮: চুক্তির কাগজের ঝুঁকি (ছবি/PDF, সহজ বাংলায় ধারা) | 🟡 | `contract_analyzer_screen.dart` — শুধু **নিয়মভিত্তিক** (পর্দায় লেখা "নিয়মভিত্তিক, AI নয়") | AI ব্যাখ্যা, PDF, ছবি, ক্রেডিট নেই → নতুন-৩ |
| ৬ | টপ১০ #৯: প্রিপেইড বিদ্যুৎ/গ্যাস গার্ড | ✅ | `prepaid_meter_screen.dart` (DESCO… বাছাই, bKash/Nagad Pay Bill ধাপ), `management/commands/meter_low_alerts.py` (কম-ব্যালান্স push) | অ্যাপের ভেতরে রিচার্জ = ekPay চুক্তি (পরে, মালিক) |
| ৭ | টপ১০ #১০: প্রবাসী বাজেট ও রেমিট্যান্স | ✅ | `screens/remittance/`, `budget_remittance` চালু | — |
| ৮ | বিগ উইক E: CRM-এ ইমেইল পাঠানো/আসা, খোলা-গোনা; F: নিউজলেটার | ❌ | রিটেনশনের চ্যানেল শুধু `in_app`, `whatsapp`, `messenger`, `sms` (`logic/retention.py` লাইন ৫০–৫৩); ইমেইল চ্যানেল নেই | → নতুন-১০ |
| ৯ | বিগ উইক "পরে": SOS-এর SMS বিকল্প (সার্ভার থেকে) | ⏳মালিক | ফোনের নিজের SIM দিয়ে নেট-ছাড়া SOS আছে (fed2a784) | SMS গেটওয়ে — REMAINING P0#৩-এ আছে |
| ১০ | বিগ উইক "পরে": কম-ডেটা মোড | ✅ | `app/lib/perf/low_data.dart`, `calls/call_data_prefs.dart` | — |
| ১১ | বিগ উইক "পরে": অ্যাপের ভেতরে ব্যবসার সাথে চ্যাট | ✅ | `SellerChannel` kind `assisto` (My Circle দোকান-চ্যাট) | — |
| ১২ | পুরোনো রোডম্যাপ (Oct, Batch 7): গাড়ি নিরাপদে বিক্রি (Sell-my-vehicle) | ❌ | ফোনের জন্য আছে (`sell_my_phone_screen.dart`); গাড়ির জন্য কোডে কিছু নেই | → নতুন-১১ |
| ১৩ | পুরোনো রোডম্যাপ (১৪ Oct): iOS প্রস্তুতি | ⏳মালিক | কিছু নেই; পরে আর কোনো আদেশে আসেনি | Apple অ্যাকাউন্ট (~$৯৯/বছর) + Mac-এ বিল্ড — আপনি চাইলে তবেই → নতুন-১৬ |

## ঘ) ৪ Nov-এর পরের আদেশ — ১৫টি

| নম্বর | ফিচার (আদেশ) | অবস্থা | প্রমাণ | কী বাকি |
|---|---|---|---|---|
| ১ | নিজস্ব ম্যাপ + Google ভিউ (১০ Nov) | ✅ | `maplibre_gl`, `app/lib/city/map/`, `CITY_MAP_LICENSE_BN.md` | — |
| ২ | প্রতিটি পেইড ফিচারে কেনার বোতাম + ৭ দিনের ট্রায়াল (১০ Nov) | ✅ | `PAID_FEATURES_BUY_BUTTONS_BN.md`, `PLAY_TRIAL_OFFER_BN.md` | Play Console-এ ট্রায়াল অফার (মালিক) |
| ৩ | Discover কার্ড Owner Admin থেকে (১০ Nov) | ✅ | migration `0167_discms` | — |
| ৪ | দ্রুত চালু + অফলাইন-আগে (১০ Nov) | ✅ | `APP_START_SPEED_BN.md` | — |
| ৫ | All Services সাফাই, এক কাজ = এক টাইল (১০ Nov) | ✅ | CI গার্ড (ডুপ্লিকেট টাইল) | — |
| ৬ | বিজ্ঞাপন নিয়ন্ত্রণ + মিডিয়েশন + বিনামূল্যের AI-র টাকার নিয়ম (১০ Nov) | ✅ | `AD_MEDIATION_SETUP_BN.md` (Meta AN + AppLovin) | AdMob অ্যাকাউন্টের ধাপ (মালিক) |
| ৭ | AI উত্তর: নোটিফিকেশনে প্রস্তাব + My Circle-এ মোড (১৭ Nov) | ⏳মালিক | `AiReplyAllow.kt`, `AiReplyCore.kt`; `ai_reply`, `ai_reply_notif` বন্ধ | Play নোটিফিকেশন-অ্যাক্সেস ঘোষণা + সুইচ |
| ৮ | My Circle গ্রুপ কল (১৭ Nov) | ✅ | `group_call_screen.dart`, দুই-এমুলেটর ৯/৯ (50966348139) | ৩-ফোন পরীক্ষা |
| ৯ | AI সেলস ব্রেইন — ৮টি জ্ঞানের উৎস (১৭ Nov) | 🟡 | `AI_SALES_BRAIN_BN.md`: তৈরি ২ · আংশিক ৬; তারপর কোডে নতুন কিছু আসেনি (git log-এ নেই) | দোকানের ঠিকানার ঘর, ৫-মিনিটের AI সেটআপ ইন্টারভিউ, দামের তালিকার ছবি থেকে অনেক পণ্য, Page পোস্ট/ক্যাপশন ও পুরোনো ইনবক্স আনা → নতুন-২ |
| ১০ | ট্রেন ট্র্যাকার V2 (১৭ Nov) | ⏳মালিক | `train_engine.py`, `logic/train_live.py`, `train_paste_screen.dart`; `train_tracker` বন্ধ | আপনার Rangpur Express পরীক্ষা; tp7 আসল ফোন |
| ১১ | ট্র্যাকার নিজে-যোগের উইজার্ড (১৮ Nov) | ⏳মালিক | নকশা তৈরি ১৮ Nov (`owner_actions/shots/tracker_wizard/`, কমিট 8415afc41); অ্যাপে আংশিক: সেটআপ-SMS বোতাম ও জোড়া লাগানো (`app/lib/vehicle/veh_setup.dart`) | **নকশাটা আজকের "হ্যাঁ-র অপেক্ষা" তালিকায় (০১–০৮, ১৯–২৬) নেই** — হারিয়ে গেছে → নতুন-১২ |
| ১২ | Play In-App Review (১৮ Nov) | ✅ | `in_app_review` 2.0.10, `services/review_prompt_impl.dart` | — |
| ১৩ | Play-র বাইরে টেস্ট অ্যাপ "Assisto Test" (১৭ Nov) | ✅ | `.github/workflows/staging.yml` | — |
| ১৪ | ওয়েবসাইট SEO (১৭ Nov) | ✅ | `SEO_PLAN_BN.md` | Search Console ধাপ (মালিক) |
| ১৫ | Play ASO (১৮ Nov) | ⏳মালিক | `PLAY_ASO_BN.md` | Console-এ পেস্ট (মালিক) |

---

## REMAINING_WORK-এ নতুন যোগ

নিচের ১৬টি আইটেম কোডে নেই বা অর্ধেক, আর `REMAINING_WORK_BN.md`-এ (২৪ Dec) নেই। আকার: ছোট = ১–২ দিন, মাঝারি = ৩–৫ দিন, বড় = ৫+ দিন (আমাদের কাজের দিন, CI-সহ)। **নতুন পাতা লাগলে নিয়ম একটাই: আগে নকশা, আপনার "হ্যাঁ", তারপর main-এ।** ইঞ্জিন (সার্ভার/লজিক) আগে সুইচ বন্ধ রেখে শাখায় বানানো যায়।

### নতুন-১ · অফার ও কুপন — কুপন কোড, দোকানের নিজের অফার, এলাকার সতর্কতা (চেকলিস্ট ৩৭)
- **আজ যা আছে:** ব্র্যান্ডের অফার-ফিড, পছন্দের বিভাগ, দিনে সর্বোচ্চ ২টি নোটিফিকেশন।
- **ধাপ:** (১) সার্ভারে "অফার" মডেলে কুপন কোড, শেষ তারিখ, বিভাগ, উৎস ও যাচাইয়ের তারিখ; (২) Assisto Business দোকান নিজের অফার দেবে (প্রচারের নকশা ০৮-এর "অফার কোড" এখানেই মেলে); (৩) বুস্ট = Business ক্রেডিট দিয়ে (Play নিয়মে অ্যাপে আলাদা টাকা নেওয়া যাবে না); (৪) এলাকার অফার-সতর্কতা শুধু অ্যাপ খোলা অবস্থায় মোটা লোকেশনে (Play ঝুঁকি কম); (৫) কোয়ালিটি বোর্ডে নতুন সারি।
- **নতুন পাতা:** হ্যাঁ — "অফারের বিস্তারিত + কোড কপি" আর "দোকানের অফার দিন" → নকশা + আপনার হ্যাঁ।
- **আপনার জিনিস:** অ্যাফিলিয়েট চুক্তি (যেমন Daraz) ঐচ্ছিক; বুস্টের দাম অনুমোদন।
- **আকার:** মাঝারি (৪–৫ দিন)।

### নতুন-২ · AI সেলস ব্রেইনের অনুপস্থিত ৪ অংশ (চেকলিস্ট ২৯, আদেশ ১৭ Nov)
- **এখনই বানানো যায়:** (ক) দোকানের ঠিকানার আলাদা ঘর (এখন FAQ থেকে আন্দাজ); (খ) ডেলিভারি চার্জ না দিলে "৳০" না বলে "দোকান শীঘ্রই জানাবে"; (গ) ৫-মিনিটের AI সেটআপ ইন্টারভিউ — প্রশ্ন করে ঘর ভরানো (ডেলিভারি, ঠিকানা, সময়, পেমেন্ট, ফেরত-নীতি)।
- **চাবির পরে:** দামের তালিকা/মেনুর ছবি থেকে একসাথে অনেক পণ্য (ভিশন প্রোভাইডার — আপনার খরচ-সিদ্ধান্ত, REMAINING P2#১০-এর সাথে একই)।
- **Meta-র পরে:** Page-এর পোস্ট ও ক্যাপশন আনা, সংযোগের আগের ইনবক্স থেকে শেখা।
- **নতুন পাতা:** ইন্টারভিউটা নতুন ধাপ → নকশা (নকশা ২৩-এর সাথে জুড়ে দেওয়া যায়)।
- **আকার:** এখনকার অংশ মাঝারি (৩ দিন); বাকিটা চাবি/Meta-র পরে ২–৩ দিন।

### নতুন-৩ · চুক্তি বিশ্লেষকে আসল AI (টপ১০ #৮)
- **ধাপ:** (১) পেস্ট করা লেখা বা PDF-এর লেখা (ছবি নয়) AI দিয়ে প্রতিটি ঝুঁকির ধারা সহজ বাংলায়; (২) প্রতি পাতা ৫ ক্রেডিট, ডকুমেন্টে কমপক্ষে ১০ (৪০% লাভের নিয়মে); উত্তর কাটা পড়লে ক্রেডিট ফেরত; (৩) প্রতিটি ফলের ওপরে "এটা আইনি পরামর্শ নয়"; নিয়মভিত্তিক স্ক্যান ফ্রি থাকবে; (৪) ছবি থেকে লেখা (OCR) পরে — ভিশন প্রোভাইডারের সিদ্ধান্তের সাথে।
- **নতুন পাতা:** না, বিদ্যমান পাতায় ফলের কার্ড বদলাবে → আগে-পরের স্ক্রিনশট দেখিয়ে আপনার হ্যাঁ।
- **আপনার জিনিস:** কিছু না (AI চাবি আছে)।
- **আকার:** ছোট-মাঝারি (২–৩ দিন)।

### নতুন-৪ · পিএস: অনুমতি-দেওয়া চ্যাট নোটিফিকেশন থেকে তারিখ/কাজের প্রস্তাব (চেকলিস্ট ২৪, পার্ট ২.১)
- **আজ যা আছে:** মেসেজ কপি-পেস্ট করলে ফোনেই তারিখ/সময় বের করে (`ps_extract.dart`), "হ্যাঁ, যোগ করুন" চাপলে তবেই সেভ। AI উত্তরের নোটিফিকেশন-লিসেনারও তৈরি (`AiReplyAllow.kt`), সুইচ বন্ধ।
- **ধাপ:** একই লিসেনার, একই অ্যাপ-তালিকা ও একই সম্মতি; ব্যবহারকারী "পিএস প্রস্তাব" আলাদা চালু করবেন; মেসেজে তারিখ/সময় পেলে **ফোনেই** ছোট প্রস্তাব-নোটিফিকেশন ("শুক্রবার ৩টায় মিটিং — রিমাইন্ডার দেব?"); লেখা সার্ভারে যায় না; ব্যাংক/OTP/টাকা/SOS কখনো না।
- **নতুন পাতা:** প্রস্তাব-নোটিফিকেশন ও সেটিংসের সারি → নকশা + হ্যাঁ।
- **আপনার জিনিস:** Play নোটিফিকেশন-অ্যাক্সেস ঘোষণা (AI উত্তরের সাথে একসাথে)।
- **আকার:** মাঝারি (৩–৪ দিন)।

### নতুন-৫ · রমজান ২০২৭ প্রস্তুতি — **সময়সীমা জানুয়ারি ২০২৭** (পার্ট ৩.৫)
- **ধাপ:** (১) Owner Admin-এ "রমজানের অফিসিয়াল শুরুর তারিখ" ঘর (জাতীয় চাঁদ দেখা কমিটির ঘোষণা) — দেওয়ার আগে অ্যাপ "আনুমানিক" লেখা দেখাবে, দেওয়ার পর সবার ফোনে ঠিক তারিখ ও ৩০ দিনের টেবিল; (২) জানুয়ারির মধ্যে ৬৪ জেলার টেবিল IFB-র প্রকাশিত সূচির সাথে মেলানো (আগের ১৯ Feb ২০২৬ ঢাকার মান টেস্টে বাঁধা); (৩) রমজান শুরুর আগের দিন একবার push (চুপ থাকার সময় বাদে); (৪) সেহরির অ্যালার্ম আসল ফোনে (মালিক ৫ মিনিট)।
- **নতুন পাতা:** না (Owner Admin-এ একটি ঘর)।
- **আপনার জিনিস:** কমিটির ঘোষণার দিন তারিখটা বসানো।
- **আকার:** ছোট (১–২ দিন)।

### নতুন-৬ · কৃষক মোডের ৩টি অংশ (পার্ট ৩.১২)
- **ধাপ:** (১) গবাদিপশুর খাবারের হিসাব: পশুর ধরন + বয়স + ওজন → দৈনিক খাবার, প্রাণিসম্পদ অধিদপ্তরের (DLS) প্রকাশিত নির্দেশিকা থেকে, উৎস ও তারিখসহ; (২) DAM বাজারদর: খোলা ফিড নেই, তাই আপাতত Owner Admin-এ লেখা দাম (সোনার দামের মতো, পুরোনো হলে "stale") — নতুন-৮-এর সাথে একই ব্যবস্থা; (৩) তালিকাভুক্ত কৃষক/পশু — "অনুরোধে যোগাযোগ" (নম্বর কখনো সরাসরি দেখানো নয়, অনুরোধ গ্রহণ করলে তবেই)।
- **নতুন পাতা:** খাবারের হিসাব ও তালিকা → নকশা + হ্যাঁ।
- **আপনার জিনিস:** DAM দাম কে বসাবেন (আপনি/স্টাফ)।
- **আকার:** বড় (৫–৬ দিন; তালিকা অংশ সবচেয়ে বড়)।

### নতুন-৭ · টাস্ক ম্যানেজারে ক্যালেন্ডার ভিউ (পার্ট ২.৫)
- **ধাপ:** রিমাইন্ডারের ক্যালেন্ডার উইজেট (`widgets/rem_calendar.dart`) আবার ব্যবহার; শেষ-তারিখ অনুযায়ী টাস্ক মাস/সপ্তাহে; একটি দিনে চাপলে সেই দিনের টাস্ক; শেয়ার করা টাস্কও দেখাবে।
- **নতুন পাতা:** ভিউ বদলের বোতাম → ছোট নকশা + হ্যাঁ।
- **আকার:** ছোট (১ দিন)।

### নতুন-৮ · খরচ অনুমানক ও দাম-রাডারে অফিসিয়াল বাজারদর (পার্ট ২.৬)
- **ধাপ:** (১) সার্ভারে "অফিসিয়াল দাম" টেবিল: জিনিস, একক, দাম, উৎস (TCB-র দৈনিক ঢাকার খুচরা দাম, DAM), তারিখ; (২) Owner Admin-এ বসানো/হালনাগাদ (স্ক্র্যাপ নয়, আপনার নিয়মে); (৩) অনুমানকের টেমপ্লেটে "অফিসিয়াল দাম বসান" বোতাম, দামের পাশে উৎস ও তারিখ; পুরোনো হলে "stale"; (৪) কৃষক মোড একই টেবিল পড়বে।
- **নতুন পাতা:** না (বিদ্যমান পাতায় একটি লাইন + Owner Admin ফর্ম) → আগে-পরের স্ক্রিনশট।
- **আপনার জিনিস:** কে, কত দিন পরপর দাম বসাবেন।
- **আকার:** ছোট-মাঝারি (২–৩ দিন)।

### নতুন-৯ · অ্যাকাউন্ট নিরাপত্তায় "Google দিয়ে যাচাই" (PART 8 পয়েন্ট ১)
- **ধাপ:** Google দিয়ে ইমেইল যাচাই (লগইন নয়) → যাচাই করা ইমেইল রিকভারিতে ব্যবহার; এখনকার সৎ লেখা "Google সাইন-ইন নেই" তখন সরবে।
- **নতুন পাতা:** না (বিদ্যমান পাতায় বোতাম; আপনার ৩ Nov-এর অনুমোদিত নকশায় ছিল)।
- **আপনার জিনিস:** Google Cloud/Firebase-এ OAuth ক্লায়েন্ট + Play সাইনিং SHA যোগ (৫ মিনিট, নির্দেশনা লিখে দেওয়া হবে)।
- **আকার:** ছোট (চাবির পর ১–২ দিন)।

### নতুন-১০ · CRM ও প্রচারে ইমেইল চ্যানেল (বিগ উইক E/F)
- **ধাপ:** রিটেনশন/প্রচারে পঞ্চম চ্যানেল "ইমেইল": খসড়া AI, এক ট্যাপে অনুমোদন, প্রতিটি ইমেইলে আনসাবস্ক্রাইব লিংক, মাসিক সীমা, পৌঁছানো/খোলা গোনা, ফল CRM-এ। Gmail SMTP দিয়ে বাল্ক পাঠানো ঠিক নয় (সীমা ও স্প্যাম) — তাই আলাদা পাঠানোর ব্যবস্থা।
- **নতুন পাতা:** চ্যানেল বাছাইয়ে একটি অপশন → ছোট নকশা।
- **আপনার জিনিস:** ইমেইল প্রোভাইডার বাছাই (মাসে ~$১০–৩৫, আনুমানিক) + পাঠানোর ডোমেইনে SPF/DKIM/DMARC DNS রেকর্ড।
- **আকার:** মাঝারি (৩–৪ দিন, চাবির পরে)।

### নতুন-১১ · গাড়ি নিরাপদে বিক্রি (Sell-my-vehicle, পুরোনো রোডম্যাপ)
- **ধাপ:** ফোন বিক্রির মতো: বিক্রেতা QR/কোড দেয় → ক্রেতা গ্রহণ করলে ট্র্যাকার ও গাড়ি নতুন মালিকের অ্যাকাউন্টে; পুরোনো মালিকের ইতিহাস ক্রেতা দেখবে না; চুরির রিপোর্ট বা ৭ দিনের চুরি-সংকেত থাকলে আটকানো; ইঞ্জিন-বন্ধ ক্ষমতা হস্তান্তরের সময় নতুন করে যাচাই।
- **নতুন পাতা:** হ্যাঁ → নকশা + হ্যাঁ।
- **আকার:** মাঝারি (৩–৪ দিন)।

### নতুন-১২ · ট্র্যাকার নিজে-যোগের উইজার্ড — হারিয়ে যাওয়া নকশা ফেরত আনা (আদেশ ১৮ Nov)
- **সমস্যা:** নকশা ১৮ Nov থেকে তৈরি (`owner_actions/shots/tracker_wizard/README.md`), কিন্তু `mockups/README_BN.md`-এর আজকের অপেক্ষার তালিকায় নেই, REMAINING_WORK-এও নেই। অ্যাপে আংশিক অংশ আছে (সেটআপ-SMS, জোড়া লাগানো)।
- **ধাপ:** (১) নকশাটা অপেক্ষার তালিকায় নম্বরসহ তোলা; (২) আপনার হ্যাঁ পেলে: সমর্থিত যন্ত্রের তালিকা + কোথায় কিনবেন, বারকোড স্ক্যান, GP/Robi, প্রি-ফিল্ড SMS (ব্যবহারকারী Send চাপেন), প্রথম প্যাকেট পর্যন্ত অপেক্ষার পাতা, আগে Assisto চ্যাটে সাহায্য; (৩) একই নিজে-যোগ ধারা CCTV-তে।
- **আপনার জিনিস:** নকশায় "হ্যাঁ"।
- **আকার:** মাঝারি (হ্যাঁ-র পর ৩–৪ দিন)।

### নতুন-১৩ · IVR: স্মার্টফোন ছাড়া মা-বাবাকে কেয়ার কল + সেহরির জাগানো কল (টপ১০ #১)
- **ধাপ:** BTRC-লাইসেন্সধারী স্থানীয় ভয়েস-কল প্রোভাইডার যুক্ত (`integrations.py`-এর `ivr` জায়গা তৈরি আছে); কেয়ার কলের নিজের গলার ক্লিপ আসল ফোন-কলে বাজবে; "১ চাপুন = খেয়েছি"; খরচ প্রতি মিনিটে ক্রেডিট (৪০% নিয়ম)।
- **নতুন পাতা:** না (কেয়ার কলে "ফিচার ফোন" অপশন) → ছোট নকশা।
- **আপনার জিনিস:** প্রোভাইডার চুক্তি; খরচ আনুমানিক ৳০.৪০–১.০০/মিনিট (কোটেশন নিন); বিদেশি CPaaS নেবেন না (৳১২–৩০/মিনিট)।
- **আকার:** মাঝারি (চুক্তির পর ৩ দিন)।

### নতুন-১৪ · Play-তে বন্ধ ৩৫টি সুইচ — এক তালিকা, এক সিদ্ধান্ত
- **সমস্যা:** আপনার নিয়ম "কিছু লুকানো নয়", অথচ ৩৫টি ফিচার সাধারণ ব্যবহারকারী পান না (তালিকা ওপরে)। REMAINING-এ শুধু `quran`, `blood_donors`-এর কথা আছে।
- **ধাপ:** প্রতিটি সুইচের জন্য এক লাইন: কেন বন্ধ (Play ঘোষণা / আসল যন্ত্র / নকশা / আপনার সিদ্ধান্ত), চালুর আগে কী প্রমাণ লাগবে, আর ঠিক ক্লিক (Owner Admin → Feature switches → `enabled_play`)। যেগুলোর কোনো বাধা পাওয়া যাবে না (যাচাই করতে হবে — যেমন `dictionary`, `invoice_designs`) সেগুলো "চালু করার সুপারিশ" হিসেবে আলাদা।
- **নতুন পাতা:** না (শুধু ডক; সুইচ ঘোরানো আপনার)।
- **আকার:** ছোট (½–১ দিন)।

### নতুন-১৫ · ভিশন চেকলিস্ট হালনাগাদ + প্রতিদিন ২১:০০ (চেকলিস্ট ৫৩)
- **সমস্যা:** Owner Admin-এর "Vision checklist" পাতা `OWNER_VISION_CHECKLIST_BN.md` পড়ে, যা ৪ Nov-এর পর বদলায়নি — তাই আপনি পুরোনো সংখ্যা দেখছেন। আপনার আদেশ ছিল প্রতিদিন ২১:০০-এ হালনাগাদ।
- **ধাপ:** এই ফাইলের অবস্থা দিয়ে চেকলিস্টের "অবস্থা" কলাম ও মোট হিসাব হালনাগাদ (একই চিহ্ন, তারিখসহ); তারপর প্রতিদিনের STATUS-এর সাথে একই সময়ে হালনাগাদ।
- **আকার:** ছোট (½ দিন)।

### নতুন-১৬ · iOS — শুধু আপনার সিদ্ধান্তের জন্য লেখা (পুরোনো রোডম্যাপ, ১৪ Oct)
- ৪ Nov-এর পরে কোনো আদেশে আসেনি; কোডে কিছু নেই। লাগবে Apple Developer অ্যাকাউন্ট (~$৯৯/বছর), Mac-এ CI বিল্ড, নেটিভ অংশগুলো (কল, চুরি-রোধ, নোটিফিকেশন-লিসেনার) iOS-এ অনেকটাই সম্ভব নয়।
- **আকার:** বড় (কয়েক সপ্তাহ)। আপনি "হ্যাঁ" না বললে কাজ শুরু হবে না।

### সংক্ষেপে — এখনই কোনটা শুরু করা যায়
| নতুন | এখনই শুরু? | কারণ |
|---|---|---|
| ৩, ৫, ৮, ১৪, ১৫ | **হ্যাঁ** | নতুন পাতা নেই, মালিকের চাবি লাগে না |
| ২ (ঠিকানা, ৳০-র ভুল, ইন্টারভিউর ইঞ্জিন), ৪ (ইঞ্জিন), ৬ (খাবারের হিসাবের ইঞ্জিন), ১, ৭, ১১ | **ইঞ্জিন + নকশা হ্যাঁ**, পাতা main-এ যাবে আপনার হ্যাঁ-র পরে | নতুন পাতা |
| ৯, ১০, ১২, ১৩, ১৬ | **না** — আগে আপনার ধাপ | চাবি / DNS / নকশায় হ্যাঁ / চুক্তি / সিদ্ধান্ত |

---

## English appendix — ready-to-paste helper briefs (buildable now)

Common rules for every brief: work in your own worktree on a `ci/<lane>` branch from `origin/main`; CI-only tests/builds (no local Flutter/Gradle runs); new screens stay off `main` until the owner says yes to a mockup (put mockups in `owner_actions/mockups/` with the next free number and add them to the waiting list in `mockups/README_BN.md`); Bangla + English strings; every number with a source + date; 40% profit rule for anything that costs credits; one Bangla line in STATUS; never push `main`.

**N-3 contract-ai** — Add real AI clause explanations to the contract analyzer (`app/lib/screens/contract_analyzer_screen.dart`, server side next to the rule engine). Input: pasted text or the text layer of a PDF (no OCR). Output per risky clause: plain-Bangla explanation + what to ask before signing, with "not legal advice" on top. Charge 5 credits/page, min 10/document via the existing credits path; refund when the answer is cut; rule-based scan stays free. Tests: charge once, refund on cut, never-legal-advice banner, Bangla/English by the user's language. Before/after screenshots for owner OK.

**N-5 ramadan-2027** — Owner Admin field "official Ramadan start date" (server setting, audited); `/ramadan/times|month` use it when set and keep `approximate: true` until then (`backend/core/logic/ramadan.py`, `approx_next_ramadan`). One push the evening before day 1 (quiet hours respected). Re-check the 64-district IFB-method tables against the 2026 pinned Dhaka value; add a test that the app shows "approximate" vs "official". Deadline: merged and live before 31 Jan 2027.

**N-8 official-prices** — New `OfficialPrice` table (item, unit, price_poisha, source in {TCB, DAM}, as_of) + Owner Admin entry form + `/prices/official` read API with stale-after-N-days like owner-entered gold. Cost estimator templates get "use official price" (shows source + date); price radar shows the official line next to the user's logs. No scraping. SQL ceiling test + byte-identical golden for existing responses.

**N-14 switch-ledger** — Doc only: `owner_actions/PLAY_SWITCHES_OFF_BN.md` — for each of the 35 Play-OFF flags (read live from `/api/v1/features` with `X-Assisto-Flavour: play`): why it is off, proof needed before ON, exact Owner Admin clicks, and a "recommend ON now" column for flags with no blocker. Cross-link REMAINING_WORK rows. No code, no flag changes.

**N-15 vision-refresh** — Refresh `owner_actions/OWNER_VISION_CHECKLIST_BN.md` status column and the totals line from `owner_actions/VISION_GAP_24DEC_BN.md` (same item numbers, date 24 Dec); keep the format that `backend/web/owner/boards.py:parse_vision` parses (check `backend/web/tests_adminboards.py` still passes in CI). Add the refresh to the daily 21:00 STATUS routine.

**N-2a sales-brain-now** — In `bizagent`: (1) dedicated shop address field (model + setup form + rules layer uses it instead of FAQ guessing); (2) when delivery charge is unset, the AI says the shop will confirm instead of "৳0" (fix at the facts builder; `models.py` default noted in `AI_SALES_BRAIN_BN.md` §1); (3) server engine for a 5-minute setup interview (question list → fills fields, resumable), behind the existing seller-setup flag. UI for the interview = mockup only (attach to mockup 23). Tests for each.

**N-4 ps-from-notifications (engine)** — Reuse the ai-reply notification listener (`AiReplyAllow.kt` package list, same consent) and `app/lib/ps/ps_extract.dart` on the phone: when an allowed chat notification contains a date/time/task, raise a local suggestion notification "add reminder?" — nothing uploaded, never for bank/OTP/money/SOS (reuse `blockedText`). New sub-switch under `ai_reply_notif`, default OFF. Mockup for the suggestion + settings row. Kotlin/Dart rule mirror test like the existing package-list test.

**N-6a livestock-feed (engine)** — Pure function in `backend/core/logic/farmer_mode.py` (+ Dart mirror): animal type + age + weight → daily feed (roughage/concentrate/water) from the published DLS guide, with source + date strings; refuse out-of-range inputs honestly. DAM prices come from N-8's table. Farmer list with "contact on request" = mockup only. Tests pin the guide numbers.

**N-1 offers-coupons (engine + mockup)** — Extend the offers backend: coupon code, expiry, category, source + verified_at; business-owned offers from Assisto Business with boost paid in Business credits (no in-app money for boosts); area alert only while the app is open, coarse location. Add a QUALITY_BOARD row proposal. Mockups: offer detail with copy-code, "add my shop offer". Keep `offers` flag behaviour unchanged until owner yes.

**N-7 task-calendar (mockup first)** — Mockup a month/week calendar toggle in `task_manager_screen.dart` reusing `widgets/rem_calendar.dart` (own + shared tasks by due date). After owner yes: build + e2e (date-only tasks not "late" before midnight, shared tasks visible).

**N-11 sell-vehicle (engine + mockup)** — Mirror the sell-my-phone sale flow (`registry/*`, `sale/*` endpoints) for vehicles/trackers: seller code/QR → buyer accepts → tracker ownership moves; buyer never sees the seller's history; blocked by an active theft report or 7-day theft signal; engine-cut rights re-verified after transfer. Server engine + tests on a `ci/` branch behind a new OFF flag; screens = mockup.
