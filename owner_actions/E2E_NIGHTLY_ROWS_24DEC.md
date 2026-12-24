# রাতের E2E প্রমাণ — H1 + H6 সারি (২৪ ডিসেম্বর)

এই সারিগুলোর আগে-লেখা এমুলেটর ফ্লো এখন **প্রতি রাতে main-এ** চলে। E2E_PROOF_BN.md অনুযায়ী টানা ৩ রাত সবুজ হলে ফোন-স্কোর ৭ পর্যন্ত উঠতে পারে। স্কোর দেবেন lead, main-এ ৩ রাত সবুজ হওয়ার পর। নিচে branch `ci/h1-nightly-rows`-এ হাতে চালানো প্রথম সবুজ রান দেওয়া আছে। এগুলো main-এর রাতের রান নয়।

## রাতের সময়সূচি (UTC / ঢাকা)

| রাতের job (workflow → shard) | cron UTC | ঢাকা | ভেতরে কী | সময় (মোটামুটি) |
|---|---|---|---|---|
| reality.yml (core + **ledger প্রতি রাতে**) | 30 20 | 02:30 | আগের সব group + ledger (ldg1–ldg4) | ledger ১৮ মিনিট, একটি বাড়তি runner |
| e2e.yml `nightly` (আগে থেকেই ছিল) | 0 21 | 03:00 | e2e (e2e1–e2e9), start+chanlink (cx1–**cx5**) | প্রতিটি ~২৩ মিনিট |
| e2e.yml `nightly-h1` | 0 22 | 04:00 | payproof, crmsec, bizasst, cvmock, learncert, adminfeed, recovery | ৭টি × ১৭–২৭ মিনিট, একসাথে সর্বোচ্চ ৪টি → ~৫০ মিনিট |
| notif-closed.yml | 15 0 | 06:15 | message, reminder, sos, family, **carecall**, alarm, front, reboot | ৪৬ মিনিট |
| e2e.yml `nightly-h6a` | 30 23 | 05:30 | agentvoice, privrows, mktmarket, jobtravel, quranproof | ৫টি × ২০–২৮ মিনিট → ~৫০ মিনিট |
| e2e.yml `nightly-h6b` | 0 1 | 07:00 | wedfarm, ridefood, safeplans, wakeads, callmoney + calls18w (দুই এমুলেটর) | ৬টি × ১৮–২৪ মিনিট → ~৪৫ মিনিট |
| cx-bubble.yml (বাংলা UI) | 45 1 | 07:45 | API 26/30/33/36 | ৪টি × ১৫–১৮ মিনিট |
| e2e.yml `nightly-h6c` | 30 2 | 08:30 | gcall3 (calls2emu), lk2emu (linkchan2emu) | ২৪–২৬ মিনিট |

প্রতিটি shard-এ একসাথে সর্বোচ্চ ৪টি emulator runner চলে (`max-parallel: 4`)। shard-গুলো আলাদা সময়ে চলে, তাই release gate-এর জন্য runner খালি থাকে। প্রতিটি job ৬ ঘণ্টার সীমার অনেক নিচে (timeout ৭৫–১২০ মিনিট)। RAM আগের মতোই: প্রতি runner-এ একটি এমুলেটর, ৪ GB। দুই-এমুলেটর rig আগের মতো চলে। Test Lab শুধু ০৩:০০-এর রানে চলে (Spark-এর দৈনিক কোটা)। কোনো shard হাতে চালাতে: e2e.yml → group `nightly-h1` / `nightly-h6a` / `nightly-h6b` / `nightly-h6c`।

## সারি → ফ্লো → রাতের job → প্রথম সবুজ রান (branch)

| সারি | ফ্লো | রাতের job | প্রথম সবুজ রান |
|---|---|---|---|
| 1 | e2e2 / e2e7 (e2e2c/r/l/m সহ) | e2e.yml `nightly` (e2e) | 51481044588 (main, ২৪ Dec রাতে নির্ধারিত রান) |
| 3 | gc3_three_way, gc3_netdrop, 18wg_core | e2e.yml `nightly-h6c` → gcall3 | 51653581213 |
| 3 | 18w_a–18w_d (calls-2emu) | e2e.yml `nightly-h6b` → calls18w | 51626543753 |
| 7 | pay01–pay05 | `nightly-h1` (start+payproof) | 51611874906 |
| 15 | cr1–cr5 (ba3 সহ) | `nightly-h1` (start+crmsec, start+bizasst) | 51611874906 |
| 16, 20 | ag1–ag6, va1–va5; pv2 | `nightly-h6a` (start+agentvoice, start+privrows) | 51653576552 |
| 17 | sec1–sec3 | `nightly-h1` (start+crmsec) | 51611874906 |
| 18 | cm1, cm2 | `nightly-h6b` (start+callmoney) | 51626543753 |
| 21 | e2e8 | e2e.yml `nightly` (e2e) | 51481044588 (main) |
| 21 | np5_carecall_fullscreen_closed (notifproof carecall) | notif-closed.yml | 51611886791 |
| 21 | pv1 | `nightly-h6a` (start+privrows) | 51653576552 |
| 23, 24 | mk1–mk5, mm1–mm5 | `nightly-h6a` (start+mktmarket) | 51653576552 |
| 25 | ba3 COD (ba1, ba2, ba4 সহ) | `nightly-h1` (start+bizasst) | 51611874906 |
| 26 | flow 33_booking_bot | reality.yml (flagproof, আগে থেকেই রাতের core-এ) | 51474353242 (main, নির্ধারিত রান) |
| 26 | pv3, ba4 | `nightly-h6a` / `nightly-h1` | 51653576552 / 51611874906 |
| 27, 34 | jh1–jh4, uw1–uw2 | `nightly-h6a` (start+jobtravel) | 51653576552 |
| 28, 29 | cv1–cv3, mi1–mi3 | `nightly-h1` (start+cvmock) | 51611874906 |
| 31 | qr1–qr4 | `nightly-h6a` (start+quranproof) | 51653576552 |
| 32 | lc1–lc3 | `nightly-h1` (start+learncert) | 51611874906 |
| 38, 51 | af6–af7 (38), af1–af5 (51) | `nightly-h1` (start+adminfeed) | 51611874906 |
| 42, 44 | we1–we4, fm1–fm3 | `nightly-h6b` (start+wedfarm) | 51626543753 |
| 43 | rf1–rf4 | `nightly-h6b` (start+ridefood) | 51626543753 |
| 45 | ldg1–ldg4 (ldg4 = B: আসল Bluetooth প্রিন্টার CI-তে নেই, এটা সৎভাবে লেখা আছে) | reality.yml `ledger` (এখন প্রতি রাতে) | 51611893114 |
| 47 | b0–b4 + ch1, **বাংলা UI** (খোলা চ্যাটের নিজের লেবেল বাংলায় কি না, এই যাচাই নতুন যোগ হয়েছে) | cx-bubble.yml | 51653586365 |
| 48 | cx1, cx2, **cx5_community_join (নতুন)**; lk2_channels | `nightly` (start+chanlink) + `nightly-h6c` (lk2emu) | 51611881082 + 51653581213 |
| 49 | sp1–sp4 | `nightly-h6b` (start+safeplans) | 51626543753 |
| 50 | cx3, cx4; lk2_link, lk2_unlink | `nightly` (start+chanlink) + `nightly-h6c` (lk2emu) | 51611881082 + 51653581213 |
| 52 | rec1 (gap-recovery) | `nightly-h1` (start+recovery) | 51611874906 |
| 54 | ad1–ad5 (wk1–wk2 সহ) | `nightly-h6b` (start+wakeads) | 51626543753 |

## কোন flake-এর মূল কারণ ঠিক করা হয়েছে

1. **qr3 (সারি 31):** নেট না থাকলে রমজানের সংরক্ষিত সময়সূচি দেখানোর কথা। কিন্তু অ্যাপ "সময় আনা যায়নি" দেখাচ্ছিল। কারণ: সার্ভার ঢাকার তারিখ ধরে দিন লেখে, আর ফোন খুঁজছিল নিজের টাইমজোনের তারিখে। ফলে UTC ১৮:০০–২৪:০০-এর মধ্যে মিল পাওয়া যেত না। এখন ফোনও ঢাকার দিন ধরে খোঁজে। মাসের তালিকায় "আজ" চিহ্নও একই ভুলে ছিল, সেটাও ঠিক। নতুন unit test যোগ হয়েছে।
2. **gc3_netdrop (সারি 3):** নেট ফিরে আসার সময় ফোন cellular↔Wi-Fi চারবার বদলায়। প্রতিবার বদলে সব লেগ নতুন করে negotiate হচ্ছিল, আর প্রতিটি নতুন চেষ্টা আগেরটাকে বাতিল করছিল। তাই আবার যুক্ত হতে ৪৫.৮ সেকেন্ড লাগছিল, সীমা ৩০ সেকেন্ড। এখন নেট ১.৫ সেকেন্ড স্থির থাকলে একবারই negotiate হয়। পরের রানে ২৩.৪ সেকেন্ড। নতুন unit test যোগ হয়েছে।
3. **cx-bubble বাংলা (সারি 47, API 26):** সাইন-ইনের পরে ভাষা বাছা হচ্ছিল, তাই অ্যাকাউন্টের "en" ফোনে বসে যাচ্ছিল। এখন CI-তে ভাষা আগে বাছা হয়, মানুষ যেমন ভাষার পাতায় করে। বাংলা লেবেলের যাচাই কড়াই রাখা হয়েছে।

কোনো টেস্ট বা assertion দুর্বল, skip বা মুছে ফেলা হয়নি। শুধু retry দিয়েও কিছু পার করানো হয়নি।
