# সার্ভার সতর্কতা চালু করা — মালিকের একটি ধাপ (২৪ ডিসেম্বর)

## কী হবে
- সার্ভার, ডাটাবেস বা কোনো কাজ (worker) বন্ধ/আটকে গেলে Healthchecks.io আপনাকে ইমেইল করবে।
- সার্ভারের ডিস্ক ৮৫% বা বেশি ভরলে আপনাকে ইমেইল যাবে (৬ ঘণ্টায় সর্বোচ্চ একবার)।

## আপনার কাজ: সার্ভারে এই একটি কমান্ড চালান

```
bash ~/assisto/migration/set_alert_contacts.sh
```

## এটি দুটি জিনিস জিজ্ঞেস করবে
1. **Alert email address** — যে ইমেইলে সতর্কতা চান (যেমন name@gmail.com)। লেখা দেখা যাবে।
2. **Healthchecks.io ping URL** — Healthchecks.io-তে আপনার check-এর "Ping URL" (https://hc-ping.com/... দিয়ে শুরু)। লেখার সময় **দেখা যাবে না** — এটাই স্বাভাবিক। কপি করে পেস্ট করুন, তারপর Enter।

আগে একবার দিয়ে থাকলে Enter চাপলেই আগের মান থেকে যায়।
এই দুটি মান শুধু সার্ভারের একটি গোপন ফাইলে থাকে (`~/.assisto_ops.env`) — কোথাও দেখানো বা লগ করা হয় না।

## "OK" দেখতে এমন
```
Saved to /home/ubuntu/.assisto_ops.env (chmod 600).
Backend reloaded (no downtime).
Sending one test alert email and one Healthchecks.io ping...
email: test alert sent to n***@gmail.com
ping: Healthchecks.io answered OK
watch: server healthy now — the 5-minute watch will keep pinging
OK

OK — check your inbox for 'Assisto owner: Test alert' and Healthchecks.io for one ping.
```
তারপর দেখুন:
- ইনবক্সে **"Assisto owner: Test alert"** নামে একটি মেইল এসেছে (না পেলে Spam দেখুন)।
- Healthchecks.io-তে check-টি **সবুজ (up)** হয়েছে।

## "NOT OK" এলে
`ERROR` লাইনে আসল কারণ লেখা থাকবে, যেমন:
- `email: NOT sent (email_not_configured)` → Owner Admin → Integrations → Email সংযোগ ঠিক নেই; আমাদের জানান।
- `ping: FAILED` → URL ভুল কপি হয়েছে; Healthchecks.io থেকে আবার কপি করে স্ক্রিপ্টটি আবার চালান।
- `watch: server NOT fully healthy now ...` → এখন সার্ভারের কোনো অংশে সমস্যা আছে (কারণ লেখা থাকবে); ঠিক না হওয়া পর্যন্ত ৫ মিনিটের ping যাবে না — তাই Healthchecks.io আপনাকে জানাবে। এটা ইচ্ছাকৃত।

আবার চালালে কোনো ক্ষতি নেই।
