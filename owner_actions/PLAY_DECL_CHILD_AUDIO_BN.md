# শিশুর জরুরি অডিও — Play Console ঘোষণা (মালিকের কাজ, খসড়া)

শাখা `ci/design-1-batch-e` · ২৫ ডিসেম্বর ২০২৬ · আপনার সিদ্ধান্ত inbox ০১৭ (মকআপ ৫৭, শর্তসহ হ্যাঁ)।
**Play Console-এ আপনি নিজে বসাবেন** — এজেন্ট Play Console-এ কিছুই বদলায়নি। সুইচ `child_emergency_audio` **বন্ধ থাকবে** যতক্ষণ না (ক) Play এই ঘোষণা মেনে নেয় এবং (খ) দুই ফোনে আসল পরীক্ষা হয়।

## আগে জানুন: Google Play-র কোন নিয়মে পড়ে
- **Stalkerware নীতি:** গোপনে কারও কথা শোনা বা নজরদারি নিষেধ। ব্যতিক্রম শুধু অভিভাবকের অ্যাপ, যদি সবসময় দেখা যায় কী হচ্ছে, যাঁর ওপর চলছে তিনি জানেন, আর অ্যাপ নিজেকে লুকায় না। Assisto এখানে "parental / family safety" বিভাগে পড়ে।
- **Families / শিশু নীতি:** শিশুর তথ্য নিয়ে বাড়তি সতর্কতা; বিজ্ঞাপন নেই (এই পাতাগুলোতে কোনো বিজ্ঞাপন নেই — কোডে সব সময় বন্ধ, inbox ০১৭)।
- **Microphone / Foreground service (microphone):** কল চলার সময় মাইক্রোফোন ব্যবহার আর একটি স্থায়ী নোটিফিকেশন।

## অ্যাপ সত্যি যা করে (কোড ও টেস্ট দিয়ে প্রমাণ)
| শর্ত (inbox ০১৭) | কোডে কীভাবে | টেস্ট |
|---|---|---|
| ১. শুধু সন্তানের SOS-এর পরে (অথবা সন্তানের ফোনে দেখানো "ঠিক আছো?"-র উত্তর না এলে) | এখন শুধু SOS: ফোনের SOS বা সন্তানের নিজের ঘড়ির SOS। পড়ে যাওয়ার সতর্কতা ও যাত্রায় দেরির "ঠিক আছো?" **এখন গোনা হয় না** — সন্তানের ফোনে প্রশ্নটি পর্দায় দেখানো হয়েছে, এমন প্রমাণ এখনো নেই | `core/tests_owner017.py` (১), `core/tests_kidaudio.py` |
| ২. চলাকালে সন্তানের ফোনে স্থায়ী নোটিস + ছোট শব্দ, সন্তান বন্ধ করতে পারে | নোটিস না দেখালে অডিও শুরুই হয় না (সার্ভার মানে না); শুরুতে দুটি ছোট "বিপ"; নোটিসে ও কল-পাতায় "বন্ধ করুন" | `core/tests_owner017.py` (২), `app/test/kid_audio_test.dart` |
| ৩. ৩ মিনিটে নিজে বন্ধ; রেকর্ড/সংরক্ষণ নয়; অডিওতে AI নয় | সার্ভার ৩ মিনিটে কল কেটে দেয়; অডিও শুধু সরাসরি কল (ফোন থেকে ফোন), কোথাও জমা হয় না; কোনো AI/লেখায়-রূপান্তর নেই | `core/tests_owner017.py` (৩), `app/test/kid_audio_test.dart` |
| ৪. সন্তানের নিজের ফোনে সম্মতি; দুই অভিভাবক ও সন্তান তালিকা দেখেন | সন্তান নিজের ফোনে নিজের জন্মসাল মিলিয়ে "রাজি"; বাবা/মা তার বদলে রাজি হতে পারেন না; প্রতিটি অনুরোধ (মানা হলেও) তালিকায় — অনুরোধকারী অভিভাবক, অন্য যাচাই-করা অভিভাবক ও সন্তান সবাই দেখেন | `core/tests_owner017.py` (৪) |
| ৫. Play-র নীতি | এই ফাইল + নিচের লেখা | — |
| বাড়তি | শুধু ১৮-র নিচে (দুজনেই জন্মসাল দেন), শুধু যাচাই-করা বাবা/মা (দুই দিকের সার্কেল সম্পর্ক), প্রতি জরুরি অবস্থায় সর্বোচ্চ ৩ বার, যেকোনো পক্ষ যেকোনো সময় সম্মতি তুলে নিতে পারে, অ্যাপ নিজেকে লুকায় না, ঘড়ি = সাধারণ ফোন কল (শোনার কোনো গোপন কমান্ড নেই) | `core/tests_kidaudio.py` |

## Play Console-এ যা বসাবেন (ইংরেজি, হুবহু কপি করুন)

### App content → Permissions declaration / Foreground service (microphone)
> Assisto uses the microphone during in-app calls between family members only. The "Child emergency audio" feature is an emergency safety call, not monitoring: it can start only after the child has pressed SOS on their own phone or watch, only for a parent whose family link the child confirmed, only for a child under 18 who has agreed in advance on their own device, and it can be withdrawn by the child at any time. When it starts, the child's phone plays a short tone and shows a persistent notification ("Emergency: your parent is listening") with a Stop button for the whole call; without that notification the audio cannot start. It ends by itself after 3 minutes. Nothing is recorded or stored, and no AI processes the audio. Every request, granted or refused, is listed for the child and for every verified parent in the family.

### Policy declaration (if Play asks about surveillance / stalkerware)
> Assisto is a family safety app. It never listens secretly and never hides itself or its notifications. Emergency audio is opt-in for both the parent and the child (the child confirms on their own device), works only after the child's own SOS, is always announced on the child's screen with a tone and a persistent notification with Stop, is limited to 3 minutes, is never recorded, and is fully logged for the child. It cannot be used on adults: it stops working on its own when the child turns 18.

### Data safety (যোগ করুন)
| তথ্য | কেন | শেয়ার |
|---|---|---|
| Audio — সরাসরি কল (জমা হয় না) | জরুরি অবস্থায় অভিভাবক শুনতে পারেন | শুধু সেই কল; কোথাও সংরক্ষণ নয়, AI নয়, বিক্রি নয় |
| App activity — অনুরোধের তালিকা (সময়, কে, কত সেকেন্ড, মানা হলে কারণ) | সন্তান ও অভিভাবকের দেখার জন্য | শুধু সন্তান ও সেই পরিবারের যাচাই-করা অভিভাবক |

চিহ্ন: **Optional** (ঐচ্ছিক ফিচার), **Encrypted in transit**, ব্যবহারকারী মুছতে বলতে পারেন।

### Store listing-এ এক লাইন (বাংলা)
> **শিশুর জরুরি অডিও:** সন্তান SOS চাপলে, সন্তানের আগে-দেওয়া সম্মতিতে, বাবা/মা ৩ মিনিট পর্যন্ত আশপাশের শব্দ শুনতে পারেন — সন্তানের ফোনে শব্দ আর নোটিস দেখা যায়, সন্তান যেকোনো সময় বন্ধ করতে পারে, কিছুই রেকর্ড হয় না।

## আপনার ধাপ (ক্রমে)
1. Play Console → App content → ওপরের তিনটি লেখা বসান → Submit।
2. Play-র উত্তর এলে আমাদের জানান (inbox-এ এক লাইন)।
3. দুই ফোনে আসল পরীক্ষা: সন্তানের ফোনে SOS → অভিভাবক "এখনই শুনুন" → সন্তানের ফোনে বিপ + নোটিস → "বন্ধ করুন" কাজ করে → ৩ মিনিটে নিজে বন্ধ → দুই অভিভাবক ও সন্তানের তালিকায় আছে।
4. তারপরই Owner Admin → ফিচার সুইচ → `child_emergency_audio` চালু।

## যা এখনো বাকি (সৎ কথা)
- **শর্ত ১-এর দ্বিতীয় অংশ** ("ঠিক আছো?"-র উত্তর না এলে): এখনো চালু নয়। চালু করতে সন্তানের ফোনকে জানাতে হবে "প্রশ্নটি পর্দায় দেখানো হয়েছে" — তা তৈরি হলে আলাদা নকশা ও আপনার হ্যাঁ লাগবে। ততদিন শুধু SOS।
- Play-র অনুমোদন ও দুই ফোনের পরীক্ষা ছাড়া সুইচ বন্ধই থাকবে।
