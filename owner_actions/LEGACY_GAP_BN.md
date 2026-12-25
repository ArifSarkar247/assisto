# ডিজিটাল উত্তরাধিকার ("সাড়া না দিলে") — কী আছে, কী বাকি (২৪ Dec)

নকশা ০৬ (`06_legacy_inactivity`, `06_legacy_nominee_view`) — মালিকের হ্যাঁ ২৪ Dec (`owner_inbox/003`)। শাখা `ci/merge-03-06`।

## ১. মালিকের শর্ত ও কীভাবে মানা হচ্ছে

| শর্ত | কোথায় | প্রমাণ (টেস্ট) |
|---|---|---|
| ডিফল্ট ৬০ দিন, ব্যবহারকারী ৩০/৬০/৯০ বাছবেন | `backend/core/legacy_inactivity.py` (`WINDOW_DEFAULT`, `WINDOWS`), পাতা `app/lib/legacy/legacy_screens.dart` | `core.tests_legacy_inactivity.PaidStepsTests.test_default_window_60_and_timeline_from_real_waits`; অ্যাপ: `m0306_screens_test.dart` → "default 60 days, 30/60/90, ladder days from the server waits" |
| নোটিফিকেশন, ইমেইল, অ্যাপের ভেতরের ধাপ ফ্রি | পুশ + ইমেইল একসাথে যায় (`email_owner`), বিশ্বস্ত ও নমিনির অনুরোধ অ্যাপের ভেতরে | `test_free_email_step_goes_with_the_first_push`, `test_sms_call_steps_skipped_with_honest_note_when_gateway_not_set` (SMS বাদ পড়লেও পুশ+ইমেইল যায়, ধাপ এগোয়) |
| SMS ও কল শুধু তখনই, যখন SMS গেটওয়ে চালু **এবং** খরচ এককালীন দামের ভেতরে ঢাকা (Profit Guard, কমপক্ষে ৪০% লাভ) | `paid_steps()` + `backend/core/logic/legacy_price.py` (Owner Admin → Pricing → "legacy") | `test_sms_call_steps_skipped_with_honest_note_when_gateway_not_set`, `test_sms_needs_the_cost_covered_inside_the_one_time_price`, `test_profit_guard_margin_never_below_40_percent`, `test_when_allowed_the_sms_really_goes_through_the_gateway`, `test_production_senders_never_send_sms_or_calls`; অ্যাপ: "SMS/call step: honest skipped line unless the gateway is set AND the cost covered" |

**এখনকার অবস্থা (সৎ):** এককালীন দাম এখন ০ (ডিজিটাল উত্তরাধিকার আলাদা করে বিক্রি হয় না) → SMS/কল বন্ধ, পাতায় লেখা "আপাতত বাদ"। কল পাঠানোর কোনো ভয়েস-গেটওয়ে Assisto-তে নেই, তাই দাম ঢাকলেও কল "চালু হয়নি" দেখাবে — কখনো ভান করা হয় না।

## ২. সেরা অ্যাপের সাথে তুলনা (শুধু প্রমাণসহ)

তুলনা: **Google Inactive Account Manager** (৩–১৮ মাস নিষ্ক্রিয় থাকলে আগে ইমেইল/SMS-এ জিজ্ঞেস, তারপর সর্বোচ্চ ১০ জনকে বাছাই করা Google ডেটা ডাউনলোডের লিংক) ও **Apple Legacy Contact** (মৃত্যুর সনদ + অ্যাক্সেস কী দিয়ে Apple-এর যাচাই, তারপর iCloud-এর বেশিরভাগ ডেটা; Keychain/পাসওয়ার্ড নয়)।

**যেখানে আমরা এগিয়ে:**
1. **দুজন বিশ্বস্ত মানুষের "হ্যাঁ" ছাড়া কখনো খোলে না।** Google শুধু সময় দেখে খুলে দেয়; আমাদের এক জনের কথায় হয় না, যত দিনই যাক। প্রমাণ: `test_full_ladder_releases_only_chosen_parts_view_only_audited` ("one confirmation is never enough, however long it waits"), `test_stranger_cannot_confirm_and_no_early_confirm`।
2. **একবার অ্যাপ খুললেই সব বাতিল, খোলা থাকলেও ফেরত।** প্রমাণ: `test_any_activity_cancels_at_once`, `test_activity_seen_by_the_job_cancels_and_revokes_release`, `test_owner_cancels_at_every_step`; অ্যাপ: "running ladder: one tap on I'm here stops it"।
3. **শুধু দেখা, প্রতিটি দেখা লেখা থাকে, মালিক যেকোনো সময় বন্ধ করতে পারেন।** Google ডাউনলোড দেয় (কপি থেকে যায়); Apple-এ খোলার পর কে কী দেখল মালিকের পক্ষে দেখার উপায় নেই। প্রমাণ: `test_full_ladder_...` (view-only, ২টি `view` অডিট, revoke-এর পর খোলে না), `ApiTests.test_api_round_trip`; অ্যাপ: "nominee page: only the chosen parts open, view only; the rest locked"।
4. **সার্ভার বন্ধ থাকা বা ঘড়ির ভুলে সময় গোনা হয় না; রাতে কাউকে জাগানো হয় না।** প্রমাণ: `test_job_outage_is_not_counted`, `test_outage_inside_a_wait_extends_it`, `test_clock_jump_forward_releases_nothing`, `test_clock_backwards_skips_and_is_audited`, `test_one_step_per_run_and_daytime_only`।
5. **মুছে ফেলার অনুরোধ / বন্ধ অ্যাকাউন্টে কখনো খোলে না।** প্রমাণ: `test_deletion_pending_never_releases`, `test_suspended_account_resets_and_released_access_revoked`, `test_deleted_account_takes_everything_with_it`।
6. **পরিবারের বাস্তব জিনিস, Bangla-তে:** জরুরি কার্ড (রক্তের গ্রুপ, ওষুধ), ব্যাংক/বিকাশের শুধু নাম, শেষ চিঠি — Google/Apple এগুলোর ধারণাই রাখে না। NID নম্বর কখনো যায় না (`test_full_ladder_...` → "SECRET-NID" নেই)।

**যেখানে আমরা পিছিয়ে (সৎ তালিকা):**
1. **SMS/কল এখন বন্ধ** (উপরের শর্ত) — Google নিষ্ক্রিয়তার আগে SMS-এও জিজ্ঞেস করে। চালু করতে: মালিক SMS গেটওয়ে চালু করবেন **এবং** Owner Admin → Pricing → legacy-তে এককালীন দাম দেবেন (৫০০ টাকায় ৩ দফার খরচ ঢাকে — টেস্টে প্রমাণিত)। কলের জন্য ভয়েস-গেটওয়ে নেই।
2. **"সব PDF হিসেবে সেভ" বোতাম বানানো হয়নি** (মকআপে ছিল)। কারণ: একসাথে সব খুললে প্রতিটি অংশের দেখা অডিট হয় ও কপি থেকে যায় — মালিকের সিদ্ধান্ত লাগবে।
3. **মৃত্যু-সনদ ধরনের যাচাই নেই** (Apple করে) — আমাদের যাচাই = দীর্ঘ নিষ্ক্রিয়তা + দুজনের "হ্যাঁ" + ৭ দিনের অপেক্ষা।
4. **নমিনির ফোনে নোটিফিকেশন চাপলে সরাসরি এই পাতা খোলে না** — এখন নমিনি পাতায় "আপনার জন্য রাখা তথ্য" সারি দিয়ে ঢুকতে হয়।
5. **নিষ্ক্রিয়তার পর ডেটা মুছে ফেলার বিকল্প নেই** (Google দেয়)।
6. **সার্ভারের কাজ (cron) চালু হতে হবে:** `manage.py legacy_inactivity_tick` প্রতি ৫ মিনিটে — ডিপ্লয়ের সময় সার্ভারে যোগ করতে হবে, নইলে ধাপ এগোবে না।

## ৩. মকআপের সাথে পার্থক্য

- দিনগুলো সার্ভারের আসল অপেক্ষা থেকে: ৬০ / ৬৩ / ৬৬ / ৬৬ (মকআপে ৬৭ ও ৭০ ছিল)। শেষ ধাপ = "দুজনেই হ্যাঁ বললে ৭ দিনের অপেক্ষা" — আগে নমিনির "অনুরোধ" ধাপ নেই।
- "২ জনের সম্মতি লাগবে" — সুইচ নয়, সবসময় চালু (একজনের কথায় খোলা নিরাপদ নয়); পাশে "বেছে নিন" বোতাম।
- প্রথম ধাপে "নোটিফিকেশন ও ইমেইল" (ইমেইল ফ্রি ধাপ, মালিকের শর্ত)।
- নমিনির পাতায় শিরোনাম "{নাম}-এর রেখে যাওয়া তথ্য" (সম্পর্ক "বাবা" সার্ভারে নেই)।
