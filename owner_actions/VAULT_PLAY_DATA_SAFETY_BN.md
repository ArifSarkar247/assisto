# ডকুমেন্ট ভল্ট — Play "Data safety" ফর্মে যা বদলাবে (মালিকের কাজ)

> মালিক নিজে Play Console-এ জমা দেবেন (নিয়ম: Play ফর্ম মালিক জমা দেন, CC নয়)।
> এটা আইনি পরামর্শ নয়। জমা দেওয়ার দিন Google-এর Data safety সহায়তা-পাতার লেখা একবার মিলিয়ে নিন।
> সিদ্ধান্ত: inbox ০১৭ (২৫ ডিসেম্বর) — "ভল্ট নতুন করে বানাও", ফোন-ফার্স্ট।

## এক লাইনে
কাগজ (পাসপোর্ট, NID, লাইসেন্স…) এখন থেকে **ফোনেই এনক্রিপ্ট করে** থাকে। ব্যবহারকারী নিজে ব্যাকআপ চালু না করলে
কিছুই সার্ভারে যায় না; চালু করলে যায় শুধু **এন্ড-টু-এন্ড এনক্রিপ্টেড** কপি, যা Assisto খুলতে পারে না।

## কখন বদলাবেন (গুরুত্বপূর্ণ — আগে বদলাবেন না)
1. **এখন (internal + closed টেস্ট চলছে): কিছুই বদলাবেন না।** প্রোডাকশনের ফোনগুলো এখনো পুরোনো ভল্ট চালায়,
   আর অনেকের পুরোনো কপি সার্ভারে আছে (এখন সার্ভারে এনক্রিপ্ট করা, শুধু মালিক নিজে খুলতে পারেন)।
   তাই আজকের ঘোষণা ("Files and docs" ও "Photos" সংগ্রহ করা হয়) **সঠিক** — ওটাই থাকবে।
2. **প্রোডাকশনে ফোন-ফার্স্ট বিল্ড যাওয়ার দিন:** নিচের "নতুন উত্তর" জমা দিন।
3. পুরোনো সার্ভার কপি যতদিন কিছু ব্যবহারকারীর থাকে (তাঁরা এখনো "এই ফোনে আনুন" চাপেননি), ততদিন
   "Files and docs — collected" রাখাই নিরাপদ। লিড প্রতি সপ্তাহে সংখ্যা দেবেন
   (`Document.objects.filter(e2e=False).exclude(file="").count()` — শুধু সংখ্যা, কোনো নাম/ফাইল নয়)।
   সংখ্যা ০ হলে তবেই "collected" তুলে দেওয়ার কথা ভাববেন।

## নতুন উত্তর (প্রোডাকশনের দিন, পুরোনো কপি তখনো থাকলে)
Play Console → App content → Data safety → Data types:

| ঘর | আজকের উত্তর | নতুন উত্তর |
|---|---|---|
| Files and docs | Collected, optional, App functionality | **Collected, optional, App functionality** (একই) — কারণ পুরোনো সার্ভার কপি এখনো কারো কারো আছে |
| Photos | Collected, optional, App functionality | একই |
| Is this data processed ephemerally? | No | No |
| Is collection required or optional? | Optional | Optional |
| Encrypted in transit | Yes | Yes |
| Users can request deletion | Yes | Yes |

**শুধু এই লেখাটা বদলাবেন** (Privacy policy / অ্যাপ বিবরণের ভল্ট অংশ, বাংলা ও ইংরেজি):

- বাংলা: "ডকুমেন্ট ভল্টের কাগজ আপনার ফোনেই এনক্রিপ্ট করে রাখা হয়। আপনি নিজে ব্যাকআপ চালু না করলে কিছুই আমাদের সার্ভারে যায় না। ব্যাকআপ চালু করলে শুধু এন্ড-টু-এন্ড এনক্রিপ্টেড কপি যায় — আপনার পাসফ্রেজ ছাড়া কেউ (Assisto-ও না) তা খুলতে পারে না। আগের সংস্করণে রাখা কপি আমাদের সার্ভারে এনক্রিপ্ট করে রাখা আছে; আপনি "এই ফোনে আনুন" চাপলে আর নিশ্চিত করলে সেগুলো মুছে দেওয়া হয়।"
- English: "Document Vault files are encrypted and kept on your phone. Nothing reaches our servers unless you turn on backup yourself. With backup on, only an end-to-end encrypted copy is uploaded — no one, including Assisto, can open it without your passphrase. Copies saved by older versions are kept encrypted on our servers; when you tap "Move to this phone" and confirm, they are deleted."

## পরে (সব পুরোনো কপি চলে গেলে) — শুধু তখন
- Google-এর নিয়মে ফোনের ভেতরেই থাকা ডেটা "collected" নয়, আর এন্ড-টু-এন্ড এনক্রিপ্টেড পাঠানো ডেটাও
  ঘোষণার বাইরে রাখার সুযোগ আছে। তখন "Files and docs" ঘরটি তুলে দেওয়া যাবে **যদি** অ্যাপের অন্য কোনো
  অংশ (যেমন সাপোর্ট টিকিটের স্ক্রিনশট, বিলের ছবি, CV) ফাইল সংগ্রহ না করে। অন্য অংশ করলে ঘরটি থাকবে —
  শুধু উদ্দেশ্যের তালিকা থেকে ভল্ট বাদ যাবে।
- এই ধাপের আগে লিডকে বলুন পুরো অ্যাপের ফাইল-সংগ্রহের তালিকা মিলিয়ে দিতে।

## একসাথে যা হালনাগাদ হবে (লিডের কাজ, প্রোডাকশনের দিনে)
- `backend/web/site_content.py` (ভল্টের লাইন: এখন লেখা "recoverable, not end-to-end encrypted") → উপরের নতুন লেখা।
- `backend/web/legal_content.py` (Privacy policy-র "Document Vault files" লাইন) → উপরের নতুন লেখা।
- `owner_actions/legal/data_safety_summary.md` → "Encryption" লাইনে যোগ: "Document Vault: encrypted on the device; optional backup is end-to-end encrypted."

## যা কখনো বদলাবে না
- Assisto-র অ্যাডমিন, লগ বা কোনো কর্মী কারো কাগজ দেখতে পারে না (সার্ভারের কপি এখন এনক্রিপ্টেড; শুধু মালিকের নিজের লগইন খোলে)।
- ব্যবহারকারী নিজে নিশ্চিত না করলে তাঁর কোনো সার্ভার কপি মোছা হয় না; মুছলে অ্যাপ তাঁকে জানায়।
