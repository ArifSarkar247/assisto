# ফোনে সাহায্য (রিমোট সাপোর্ট) — Google Play ঘোষণা (আপনার কাজ, মোট ~২৫ মিনিট)

মকআপ ০৪ আপনার অনুমোদিত (২৪ Dec)। স্থায়ী নিয়ম: **শুধু "স্ক্রিন দেখা + তীর আঁকা + কথা বলা"**। সাহায্যকারী কখনো মায়ের ফোনে কিছু চাপতে পারেন না। এখানে কোনো Accessibility সার্ভিস নেই, কোনো input injection নেই। এগুলো ঢুকলে CI বিল্ড থামিয়ে দেয় (দুটো গার্ড টেস্ট নিচে)।

এই কাগজটা আগের `owner_actions/SCREEN_SHARE_PLAY_BN.md`-এর **বাড়তি অংশ**, তার বদলে নয়। দুটো কাজ একই ফর্মে একবারেই জমা হয়।

---

## ১. কেন লাগে (সহজ কথায়)
- **Media projection (স্ক্রিন শেয়ার):** মায়ের স্ক্রিন ছেলের ফোনে যায় একটা সাধারণ My Circle ভিডিও কলের ভেতর দিয়ে। Android-এ স্ক্রিন শেয়ার চলার সময় "media projection" ধরনের foreground service চালু রাখতে হয়। Play এটা লেখা আর ভিডিও ছাড়া মানে না। ঘোষণা জমা না হওয়া পর্যন্ত Play বিল্ড থেকে এটা বাদ থাকে (`PLAY_SCREEN_SHARE = false`, android.yml)। তাই Play-তে এখন রিমোট সাপোর্টের স্ক্রিন অংশও নেই।
- **Usage access (PACKAGE_USAGE_STATS):** শেয়ারের সময় সামনে কোন অ্যাপ খোলা, Assisto শুধু সেটা দেখে। bKash, Nagad, Rocket, Upay, ব্যাংক, কার্ড বা পাসওয়ার্ডের অ্যাপ সামনে এলে ছেলের ফোনে ছবি কালো হয়ে যায়। এটা একটা "বিশেষ অনুমতি"। মা নিজে Settings-এ চালু করেন, Assisto একা পারে না। Play-তে এর জন্য আলাদা ফর্ম **এখন নেই**, তবে রিভিউয়ার প্রশ্ন করলে নিচের ইংরেজি লেখাটা দেবেন।
  - মা Usage access চালু না করলে **নিরাপদ নিয়ম** চলে: Assisto থেকে বের হলেই ছবি ঢাকা থাকে। পাতায় এটা খোলাখুলি লেখা থাকে।
  - যে অ্যাপ নিজে স্ক্রিনশট বন্ধ রাখে (FLAG_SECURE, যেমন bKash, Nagad ও বেশিরভাগ ব্যাংক অ্যাপ), Android সেটা শেয়ারে এমনিতেই কালো দেখায়।
- **Accessibility:** ব্যবহার করি না, করবও না। Play-এর Accessibility ফর্ম জমা দেবেন না। কেউ জিজ্ঞেস করলে উত্তর: "No AccessibilityService, no input injection."

## ২. কী প্রমাণ আছে (CI)
- `app/test/remote_support_no_control_guard_test.dart`: app কোড, Android overlay, pubspec বা android.yml-এ AccessibilityService, BIND_ACCESSIBILITY_SERVICE, dispatchGesture, injectInputEvent, INJECT_EVENTS ইত্যাদি এলে বিল্ড ফেল করে।
- `core.tests_remote_support.NoControlGuardTests` + `test_no_control_endpoint_or_field`: সার্ভারে কোনো "control" ঘর বা endpoint নেই (চাইলে 404)।
- `app/test/remote_support_test.dart`: bKash সামনে এলে এক টিকের মধ্যে (~০.৩ সেকেন্ড) ছবি কালো হয়। ছেলের ফোনে শুধু "ঢাকা আছে" যায়, কোন অ্যাপ তা কখনো যায় না। Settings-এ ফিরলে আবার দেখা যায়।
- e2e (row60 গ্রুপ): `rs1_offer_consent_no_control_decline`, `rs2_code_yes_live_pointer_end`।

## ৩. ডেমো ভিডিও (৩০–৬০ সেকেন্ড, ওয়েবসাইটের APK দিয়ে; ধাপগুলো SCREEN_SHARE_PLAY_BN.md-এর মতো)
1. ছেলের ফোন: My Circle → মা → তথ্য পাতা → **ফোনে সাহায্য** → **মাকে ফোনে সাহায্য করুন**।
2. মায়ের ফোনে "ফোনে সাহায্য নিন" পাতা খোলে। তালিকা দেখান: দেখতে পারবেন / তীর আঁকতে পারবেন / কথা বলতে পারবেন / **কিছু চাপতে পারবেন না**। সবুজ লাইন: "bKash, Nagad, ব্যাংক… নিজে থেকেই ঢাকা"।
3. **হ্যাঁ, দেখাব** → Android-এর নিজের ডায়ালগ → **Start now**।
4. ছেলের ফোনে মায়ের স্ক্রিন দেখা যায় (Settings খুলে দেখান)। ছেলে Settings-এর একটা লাইনে চাপ দেন → লাল তীর।
5. মা একটা ব্যাংক বা bKash অ্যাপ খোলেন → ছেলের ফোনে **"ওঁর স্ক্রিন এখন ঢাকা"**। (রেকর্ডিংয়ে আসল টাকা বা PIN দেখাবেন না, অ্যাপটা শুধু খুলবেন।)
6. মা লাল বার বা নোটিফিকেশনের **Stop** চাপেন → সব বন্ধ।
7. YouTube-এ **Unlisted** আপলোড। শিরোনাম: `Assisto – help on the phone: screen sharing with privacy cover (Play declaration)`।

## ৪. Play Console-এ (SCREEN_SHARE_PLAY_BN.md-এর ধাপ ৪ একই, শুধু লেখা বদলাবে)
**App content → Foreground service permissions → Media projection** → কাজের ধরন: **User-initiated screen sharing**। **Description** বক্সে নিচের লেখা হুবহু পেস্ট করুন। Video বক্সে ৩ নম্বরের লিংক দিন। তারপর **Save** → **Send changes for review** (শুধু আপনি চাপবেন)। জমা হলে লিডকে জানান। পরের বিল্ডে `PLAY_SCREEN_SHARE = true` করা হবে।

### পেস্ট করার ইংরেজি লেখা — Media projection (Description)
```
Assisto uses a foreground service of type mediaProjection only for user-initiated screen sharing inside a private 1-to-1 My Circle video call with a family member or close contact. There are two places it is used:
1) "Share screen" during a video call.
2) "Help on the phone": a family member (for example a son) can SEE his mother's screen, DRAW arrows on his own copy and TALK to her, to show her where to tap. He can never tap or control anything on her phone. Assisto has no Accessibility service and no input injection.

How it starts: the person who shares always decides on her own phone. Assisto shows a full-screen explanation (what the helper can see, that he cannot tap anything, that bank / mobile-money / password screens are covered, and that one tap stops it). She taps "Yes, show". Then Android's system screen-capture consent dialog appears. Only after she accepts it does Assisto start the mediaProjection foreground service and capture the screen.

Why a foreground service is needed: Android requires a running mediaProjection foreground service while the screen is captured, so sharing continues when she opens another app (for example Settings) to be helped.

What the user sees: Android's screen-sharing indicator, an ongoing notification with a "Stop sharing" button, and a red "You're sharing your screen - Stop" bar in Assisto.

Privacy: while she shares, banking, mobile-money (bKash, Nagad, Rocket, Upay), card and password apps are blacked out of the shared picture (Android blacks out FLAG_SECURE windows; Assisto also covers known financial apps). The helper only learns "the screen is covered", never which app. Each session has a time limit (30 minutes by default, 60 at most, 15 for someone outside her circle) and ends with the call.

When it stops: Stop on the call screen or the notification, Android's own control or screen lock, the end of the call or of the session, or the time limit. The service never starts at app launch or in the background and never restarts itself.

Data: the screen goes only to the other person in the call over the call's encrypted WebRTC connection (DTLS-SRTP). Assisto does not record, store or upload the shared screen. The server keeps only who helped, when and for how long, which the person who was helped can see in the app.
```

### পেস্ট করার ইংরেজি লেখা — Usage access (শুধু রিভিউয়ার জিজ্ঞেস করলে)
```
PACKAGE_USAGE_STATS (Usage access) is requested only on the "Help on the phone" screen, before a user shares her screen with a family member, with this explanation: "Turn on Usage access for Assisto. Assisto then knows which app is open and covers bKash, Nagad, bank and password apps. Without it, your screen is covered whenever you leave Assisto."
It is used only while she is sharing her screen, to read which app is in the foreground (about every 0.3 seconds) so that banking, mobile-money, card and password apps are blacked out of the shared picture. The app name never leaves the phone: the helper only sees "covered". Usage data is not stored, uploaded, used for ads or analytics. The user can turn it off at any time in Android Settings; sharing then stays safe by covering the screen whenever she leaves Assisto.
```

### অ্যাপের ভেতরের prominent disclosure (ইতিমধ্যে অ্যাপে আছে)
- সম্মতির পাতা (04_remote_ask): "দেখতে পারবেন · তীর দিয়ে দেখাতে পারবেন · কথা বলতে পারবেন · **আপনার হয়ে কিছু চাপতে পারবেন না**" এবং সবুজ লাইন "bKash, Nagad, ব্যাংক বা পাসওয়ার্ডের পাতা নিজে থেকেই ঢাকা থাকবে…"। এর পরেই Android-এর ডায়ালগ আসে।
- Usage access কার্ড (`rsUsageTitle` / `rsUsageBody`): কেন লাগে, আর চালু না করলে কী হয়।

## ৫. আপনার সিদ্ধান্ত (০১৬, ২৪ Dec): হ্যাঁ
- সাহায্য-সেশন চলার সময় মায়ের দিক থেকে শুধু সেই সাহায্যকারীর কাছে স্ক্রিন বহনকারী কল ভিডিও প্ল্যান ছাড়াই চলে। ব্যবহারকারী বাড়তি কিছু দেখেন না।
- কল আগে সরাসরি (P2P) জোড়ার চেষ্টা করে। আমাদের TURN relay শুধু তখনই, যখন সরাসরি পথ পাওয়া যায় না (ICE fallback)।
- relay হওয়া মিনিট সবচেয়ে খারাপ বিটরেটে (প্রতি দিকে ১.৫৫ Mbit/s, ≥৳১২৫/$) Profit Guard-এর "video" খরচে লেখা হয়।
- একজনের মাসে ফ্রি relay সর্বোচ্চ ১২০ মিনিট। Profit Guard "over" হলে (খরচ নেট আয়ের ৬০%-এর বেশি, অর্থাৎ ৪০% নিয়ম ভাঙলে) এই ছাড় বন্ধ হয়ে যায়।
- সেশন শেষ হলে ফ্রি কলটাও শেষ হয়।
- টেস্ট: `RelayProfitGuardTests` (৫টা, এর একটা সবচেয়ে খারাপ মাসের ৪০% হিসাব প্রমাণ করে) আর `ScreenCallTests`।
