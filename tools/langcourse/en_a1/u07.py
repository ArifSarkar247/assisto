from enlib import Unit

U = Unit(7, "ঢাকায় পথ খোঁজা ও যাতায়াত", "Finding your way in Dhaka: directions and transport",
         "শহরের জায়গার নাম বলতে পারবেন (bank, mosque, pharmacy, metro station …), ভদ্রভাবে পথ জিজ্ঞেস করতে পারবেন, সহজ নির্দেশনা "
         "বুঝতে ও দিতে পারবেন (turn left, go straight), জায়গা বোঝাতে near, next to, opposite, between, behind, in front of ব্যবহার "
         "করতে পারবেন, আর রিকশা, সিএনজি, বাস ও মেট্রোরেলে যাতায়াতের সহজ কথা বলতে পারবেন।",
         "Name places in the city (bank, mosque, pharmacy, metro station …), ask the way politely, understand and give simple "
         "directions (turn left, go straight), say where things are with near, next to, opposite, between, behind and in front "
         "of, and talk simply about travelling by rickshaw, CNG, bus and Metro Rail.")

# ------------------------------------------------------------------ vocab 1: places
L = U.lesson("vocab", "শব্দ: শহরের জায়গা", "Words: places in the city",
             intro=("ঢাকায় পথ জিজ্ঞেস করলে মানুষ সাধারণত কাছের পরিচিত জায়গা দিয়ে বোঝায় — ব্যাংক, মসজিদ, ফার্মেসি, মার্কেট। এই নামগুলো "
                    "ইংরেজিতে শিখুন; অনেকগুলো বাংলাতেও ইংরেজি নামেই চলে।",
                    "When you ask the way in Dhaka, people usually explain with well-known places nearby — a bank, a mosque, a "
                    "pharmacy, a market. Learn these names in English; many are used in Bangla too."))
L.noun("bank", "ব্যাংক", "ব্যাংক", "a place that keeps your money safe",
       ("The bank is on this road.", "ব্যাংকটা এই রাস্তায়।", "You can find the bank along this road."), plural="banks")
L.noun("mosque", "মস্ক", "মসজিদ", "a building where Muslims pray",
       ("The mosque is opposite the market.", "মসজিদটা মার্কেটের উল্টো দিকে।", "The mosque faces the market across the road."),
       plural="mosques")
L.noun("market", "মার্কেট", "মার্কেট, বাজার", "a place with many shops",
       ("New Market is a big market in Dhaka.", "নিউ মার্কেট ঢাকার একটা বড় মার্কেট।", "New Market in Dhaka has lots of shops."),
       plural="markets")
L.noun("bus stop", "বাস স্টপ", "বাস স্ট্যান্ড, বাস থামার জায়গা", "the place where a bus stops for people",
       ("Wait at the bus stop.", "বাস স্ট্যান্ডে অপেক্ষা করুন।", "Stand at the place where the bus stops."), plural="bus stops")
L.noun("metro station", "মেট্রো স্টেশন", "মেট্রো স্টেশন", "a stop of the Metro Rail in Dhaka",
       ("The metro station is near Farmgate.", "মেট্রো স্টেশনটা ফার্মগেটের কাছে।", "You can find the station close to Farmgate."),
       plural="metro stations")
L.noun("pharmacy", "ফার্মেসি", "ফার্মেসি, ওষুধের দোকান", "a shop that sells medicine",
       ("Is there a pharmacy near here?", "কাছে কি কোনো ফার্মেসি আছে?", "Can I buy medicine close to this place?"), plural="pharmacies")
L.noun("road", "রোড", "রাস্তা", "a way for cars, buses and rickshaws",
       ("This road is very busy.", "এই রাস্তায় খুব ভিড়।", "Lots of traffic uses this road."), plural="roads")
L.noun("restaurant", "রেস্টুরেন্ট", "রেস্টুরেন্ট", "a place where you pay to eat a meal",
       ("We eat lunch at a restaurant in Dhanmondi.", "আমরা ধানমন্ডির একটা রেস্টুরেন্টে দুপুরের খাবার খাই।",
        "We have our midday meal at an eating place in Dhanmondi."), plural="restaurants")
L.noun("post office", "পোস্ট অফিস", "পোস্ট অফিস, ডাকঘর", "a place where you send letters and parcels",
       ("The post office is behind the bank.", "পোস্ট অফিসটা ব্যাংকের পেছনে।", "Go round the bank and you find the post office."),
       plural="post offices")
L.noun("police station", "পুলিশ স্টেশন", "থানা", "the office of the police in an area",
       ("The police station is next to the school.", "থানাটা স্কুলের পাশে।", "The police office and the school stand side by side."),
       plural="police stations")
L.noun("corner", "কর্নার", "মোড়, কোণ", "the place where two roads meet",
       ("The pharmacy is on the corner.", "ফার্মেসিটা মোড়ে।", "You find the pharmacy where the two roads meet."), plural="corners")
L.noun("traffic jam", "ট্রাফিক জ্যাম", "যানজট", "a long line of cars and buses that move very slowly",
       ("There is a big traffic jam in Mohakhali.", "মহাখালীতে বড় যানজট।", "Cars hardly move in Mohakhali now."), plural="traffic jams")
L.noun("footbridge", "ফুটব্রিজ", "ফুটওভার ব্রিজ", "a bridge for people to walk over a busy road",
       ("Take the footbridge over the road.", "ফুটওভার ব্রিজ দিয়ে রাস্তা পার হোন।", "Walk over the road on the bridge for people."),
       plural="footbridges")
L.noun("shopping mall", "শপিং মল", "শপিং মল", "a large building with many shops inside",
       ("Bashundhara has a very big shopping mall.", "বসুন্ধরায় একটা খুব বড় শপিং মল আছে।", "There is a huge building full of shops in Bashundhara."),
       plural="shopping malls")

# ------------------------------------------------------------------ vocab 2: transport and directions
L = U.lesson("vocab", "শব্দ: যানবাহন ও দিক", "Words: transport and directions",
             intro=("ঢাকায় রিকশা, সিএনজি, বাস আর মেট্রোরেল — সবকিছুর ইংরেজি শিখুন, আর পথ বোঝানোর ছোট শব্দগুলো: left, right, "
                    "straight, near, next to, opposite।",
                    "Rickshaw, CNG, bus and Metro Rail — learn the English for getting around Dhaka, and the small direction "
                    "words: left, right, straight, near, next to, opposite."))
L.noun("rickshaw", "রিকশা", "রিকশা", "a small vehicle with three wheels that a man pedals",
       ("I take a rickshaw to school.", "আমি রিকশায় স্কুলে যাই।", "A rickshaw carries me to school."), plural="rickshaws")
L.noun("CNG", "সিএনজি", "সিএনজি অটোরিকশা", "a green three-wheeler taxi that runs on gas",
       ("A CNG is fast, but a rickshaw is cheap.", "সিএনজি দ্রুত, কিন্তু রিকশা সস্তা।", "A CNG gets you there quickly; a rickshaw costs less."),
       plural="CNGs")
L.noun("metro", "মেট্রো", "মেট্রোরেল", "the electric train in Dhaka that runs above the road",
       ("The metro is very fast.", "মেট্রোরেল খুব দ্রুত।", "The electric train is very quick."), plural="metros")
L.noun("ticket", "টিকিট", "টিকিট", "a paper or card that shows you paid for a trip",
       ("I buy a ticket at the metro station.", "আমি মেট্রো স্টেশনে টিকিট কিনি।", "I pay for my trip at the station."), plural="tickets")
L.phrase("turn left", "টার্ন লেফট", "বাঁ দিকে ঘুরুন", "go to the left side",
         ("Turn left at the mosque.", "মসজিদের কাছে বাঁ দিকে ঘুরুন।", "At the mosque, go to the left."))
L.phrase("turn right", "টার্ন রাইট", "ডান দিকে ঘুরুন", "go to the right side",
         ("Turn right after the bank.", "ব্যাংকের পরে ডান দিকে ঘুরুন।", "Past the bank, go to the right."))
L.phrase("go straight", "গো স্ট্রেইট", "সোজা যান", "keep moving forward without turning",
         ("Go straight for five minutes.", "পাঁচ মিনিট সোজা যান।", "Walk forward for 5 minutes."))
L.word("prep", "near", "নিয়ার", "কাছে", "a short way from",
       ("The school is near the bus stop.", "স্কুলটা বাস স্ট্যান্ডের কাছে।", "The school is a short walk from the bus stop."))
L.phrase("next to", "নেক্সট টু", "পাশে", "right beside",
         ("The pharmacy is next to the bank.", "ফার্মেসিটা ব্যাংকের পাশে।", "The pharmacy and the bank stand side by side."))
L.word("prep", "opposite", "অপোজিট", "উল্টো দিকে, মুখোমুখি", "on the other side of the road, facing",
       ("The hospital is opposite the park.", "হাসপাতালটা পার্কের উল্টো দিকে।", "The hospital faces the park across the road."))
L.word("prep", "between", "বিটুইন", "মাঝখানে", "in the middle of two things",
       ("The bank is between the mosque and the school.", "ব্যাংকটা মসজিদ আর স্কুলের মাঝখানে।",
        "The mosque is on one side of the bank and the school on the other."))
L.word("prep", "behind", "বিহাইন্ড", "পেছনে", "at the back of",
       ("The bus stop is behind the market.", "বাস স্ট্যান্ডটা মার্কেটের পেছনে।", "Go round the market to find the bus stop."))
L.phrase("in front of", "ইন ফ্রন্ট অফ", "সামনে", "at the front of; facing",
         ("Wait in front of the bank.", "ব্যাংকের সামনে অপেক্ষা করুন।", "Stand at the front of the bank."))
L.verb("wait", "ওয়েট", "অপেক্ষা করা", "to stay until someone comes or something happens",
       ("I wait for the bus at eight o'clock.", "আমি আটটায় বাসের জন্য অপেক্ষা করি।", "At 8:00 I stand at the stop for the bus."),
       s3="waits", ing="waiting", past="waited")
L.adj("fast", "ফাস্ট", "দ্রুত", "moving quickly",
      ("The metro is fast, but the bus is slow.", "মেট্রো দ্রুত, কিন্তু বাস ধীরে চলে।", "The train is quick; the bus takes time."))
L.noun("fare", "ফেয়ার", "ভাড়া (যাত্রার)", "the money you pay for a ride",
       ("The rickshaw fare is fifty taka.", "রিকশাভাড়া পঞ্চাশ টাকা।", "You pay 50 taka for the rickshaw ride."), plural="fares")

# ------------------------------------------------------------------ phrases
L = U.lesson("phrases", "বাক্যাংশ: পথ জিজ্ঞেস করা ও বোঝানো", "Phrases: asking and giving directions")
L.phrase("Excuse me, how do I get to the bank?", "এক্সকিউজ মি, হাউ ডু আই গেট টু দ্য ব্যাংক", "শুনছেন, ব্যাংকে কীভাবে যাব?",
         "Sorry to bother you — which way is the bank?",
         ("Excuse me, how do I get to the bank on Mirpur Road?", "শুনছেন, মিরপুর রোডের ব্যাংকে কীভাবে যাব?",
          "Sorry, which way is the bank on Mirpur Road?"))
L.phrase("Where is the nearest pharmacy?", "হোয়্যার ইজ দ্য নিয়ারেস্ট ফার্মেসি", "সবচেয়ে কাছের ফার্মেসি কোথায়?",
         "Which pharmacy is closest to here?",
         ("Excuse me, where is the nearest pharmacy?", "শুনছেন, সবচেয়ে কাছের ফার্মেসি কোথায়?", "Sorry, which pharmacy is closest to here?"))
L.phrase("Is it far?", "ইজ ইট ফার", "এটা কি দূরে?", "Is it a long way from here?",
         ("Is it far from here?", "এটা কি এখান থেকে দূরে?", "Is it a long way from this place?"))
L.phrase("It's about ten minutes on foot.", "ইটস অ্যাবাউট টেন মিনিটস অন ফুট", "হেঁটে প্রায় দশ মিনিট।",
         "You can walk there in around 10 minutes.",
         ("It's about ten minutes on foot from the bus stop.", "বাস স্ট্যান্ড থেকে হেঁটে প্রায় দশ মিনিট।",
          "From the bus stop you can walk there in around 10 minutes."))
L.phrase("Take the second road on the left.", "টেক দ্য সেকেন্ড রোড অন দ্য লেফট", "বাঁ দিকের দ্বিতীয় রাস্তায় ঢুকুন।",
         "Go into road number two on your left.",
         ("Go straight and take the second road on the left.", "সোজা গিয়ে বাঁ দিকের দ্বিতীয় রাস্তায় ঢুকুন।",
          "Walk forward, then go into road number two on your left."))
L.phrase("Don't cross here.", "ডোন্ট ক্রস হিয়ার", "এখানে রাস্তা পার হবেন না।", "Do not go over the road at this place.",
         ("Don't cross here. Go to the corner.", "এখানে পার হবেন না। মোড়ে যান।", "Do not go over the road at this spot; use the corner."))
L.phrase("How much is it to Gulshan?", "হাউ মাচ ইজ ইট টু গুলশান", "গুলশান যেতে কত ভাড়া?", "What is the fare to Gulshan?",
         ("Rickshaw! How much is it to Gulshan?", "এই রিকশা! গুলশান কত?", "Rickshaw driver, what is the fare to Gulshan?"))
L.phrase("Please stop here.", "প্লিজ স্টপ হিয়ার", "এখানে থামুন, দয়া করে।", "I want to get off at this place.",
         ("Please stop here, next to the pharmacy.", "দয়া করে এখানে, ফার্মেসির পাশে থামুন।", "I want to get off at this place, beside the pharmacy."))
L.phrase("Which bus goes to Motijheel?", "হুইচ বাস গোজ টু মতিঝিল", "কোন বাস মতিঝিল যায়?", "What bus can take me to Motijheel?",
         ("Excuse me, which bus goes to Motijheel?", "শুনছেন, কোন বাস মতিঝিল যায়?", "Sorry, what bus can take me to Motijheel?"))
L.phrase("I'm lost.", "আইম লস্ট", "আমি পথ হারিয়ে ফেলেছি।", "I have lost my way.",
         ("Sorry, I'm lost. Where is the metro station?", "দুঃখিত, আমি পথ হারিয়ে ফেলেছি। মেট্রো স্টেশন কোথায়?",
          "Sorry, I have lost my way. Which way is the station?"))

# ------------------------------------------------------------------ sentences
L = U.lesson("sentences", "বাক্য: কোথায় কী আছে", "Sentences: where things are")
L.sentence("The bank is next to the hospital.", "দ্য ব্যাংক ইজ নেক্সট টু দ্য হসপিটাল", "ব্যাংকটা হাসপাতালের পাশে।",
           "The bank and the hospital stand side by side.",
           ("The bank is next to the hospital, on Mirpur Road.", "ব্যাংকটা মিরপুর রোডে, হাসপাতালের পাশে।",
            "On Mirpur Road, the bank and the hospital stand side by side."))
L.sentence("The mosque is opposite the school.", "দ্য মস্ক ইজ অপোজিট দ্য স্কুল", "মসজিদটা স্কুলের উল্টো দিকে।",
           "The mosque faces the school across the road.",
           ("The mosque is opposite the school, near the park.", "মসজিদটা স্কুলের উল্টো দিকে, পার্কের কাছে।",
            "The mosque faces the school across the road, close to the park."))
L.sentence("Go straight and turn right at the corner.", "গো স্ট্রেইট অ্যান্ড টার্ন রাইট অ্যাট দ্য কর্নার", "সোজা গিয়ে মোড়ে ডান দিকে ঘুরুন।",
           "Walk forward, then go right where the roads meet.",
           ("Go straight and turn right at the corner, then stop.", "সোজা গিয়ে মোড়ে ডান দিকে ঘুরুন, তারপর থামুন।",
            "Walk forward, go right where the roads meet, and then wait there."))
L.sentence("I take the metro to work.", "আই টেক দ্য মেট্রো টু ওয়ার্ক", "আমি মেট্রোতে করে কাজে যাই।",
           "The electric train carries me to my job.",
           ("I take the metro to work because it is fast.", "আমি মেট্রোতে কাজে যাই, কারণ এটা দ্রুত।",
            "The electric train is quick, so I use it to get to my job."))
L.sentence("The bus stop is in front of the market.", "দ্য বাস স্টপ ইজ ইন ফ্রন্ট অফ দ্য মার্কেট", "বাস স্ট্যান্ডটা মার্কেটের সামনে।",
           "You find the bus stop at the front of the market.",
           ("The bus stop is in front of the market, opposite the bank.", "বাস স্ট্যান্ডটা মার্কেটের সামনে, ব্যাংকের উল্টো দিকে।",
            "You find the bus stop at the front of the market, facing the bank."))
L.sentence("There is a pharmacy between the bank and the restaurant.", "দেয়ার ইজ আ ফার্মেসি বিটুইন দ্য ব্যাংক অ্যান্ড দ্য রেস্টুরেন্ট",
           "ব্যাংক আর রেস্টুরেন্টের মাঝখানে একটা ফার্মেসি আছে।",
           "You can find a pharmacy with the bank on one side and the restaurant on the other.",
           ("Yes, there is a pharmacy between the bank and the restaurant.", "হ্যাঁ, ব্যাংক আর রেস্টুরেন্টের মাঝখানে একটা ফার্মেসি আছে।",
            "Yes, a pharmacy stands with the bank on one side and the restaurant on the other."))
L.sentence("My office is behind the post office.", "মাই অফিস ইজ বিহাইন্ড দ্য পোস্ট অফিস", "আমার অফিস পোস্ট অফিসের পেছনে।",
           "Go round the post office and you find my office.",
           ("My office is behind the post office, in a new building.", "আমার অফিস পোস্ট অফিসের পেছনে, একটা নতুন দালানে।",
            "Go round the post office and you find my office in a recently built block."))
L.sentence("Rickshaws are slow, but they are cheap.", "রিকশজ আর স্লো, বাট দে আর চিপ", "রিকশা ধীরে চলে, কিন্তু সস্তা।",
           "A rickshaw takes time, but it costs little.",
           ("Rickshaws are slow in a traffic jam, but they are cheap.", "যানজটে রিকশা ধীরে চলে, কিন্তু সস্তা।",
            "In heavy traffic a rickshaw takes time, but it costs little."))

# ------------------------------------------------------------------ grammar: prepositions of place + imperatives
L = U.lesson(
    "grammar", "ব্যাকরণ: জায়গা বোঝানোর শব্দ ও নির্দেশনা", "Grammar: prepositions of place and instructions",
    explain=(
        "১) জায়গা বোঝাতে: in (ভেতরে: in Dhaka, in the bank), on (রাস্তার ধারে বা ওপরে: on Mirpur Road, on the corner), "
        "at (নির্দিষ্ট জায়গায়: at the bus stop), near (কাছে), next to (ঠিক পাশে), opposite (উল্টো দিকে), "
        "between A and B (দুটোর মাঝখানে), behind (পেছনে), in front of (সামনে)।\n"
        "২) বাংলায় এই শব্দ পরে বসে ('ব্যাংকের পাশে'), কিন্তু ইংরেজিতে আগে: next to the bank। 'the bank next to' ভুল।\n"
        "৩) next to-তে to লাগে, in front of-এ of লাগে; কিন্তু opposite, behind, near-এর পরে আর কিছু লাগে না: "
        "'opposite of the school' ভুল, 'opposite the school' ঠিক।\n"
        "৪) নির্দেশনা দিতে ক্রিয়ার মূল রূপ দিয়ে বাক্য শুরু করুন (imperative): Turn left. Go straight. Stop here. শুরুতে you লাগে না।\n"
        "৫) নিষেধ করতে Don't + ক্রিয়া: Don't cross here. ভদ্রভাবে বলতে please যোগ করুন: Please turn right.\n"
        "৬) অপরিচিত কাউকে পথ জিজ্ঞেস করার আগে Excuse me বলুন: Excuse me, how do I get to the metro station?",
        "1) To say where: in (inside: in Dhaka, in the bank), on (along a road or on top: on Mirpur Road, on the corner), "
        "at (a point: at the bus stop), near, next to (right beside), opposite (facing, across), between A and B, "
        "behind, in front of.\n"
        "2) Bangla puts this word after the place ('banker pashe'); English puts it before: next to the bank. "
        "'the bank next to' is wrong.\n"
        "3) next to needs to and in front of needs of, but opposite, behind and near need nothing more: "
        "'opposite of the school' is wrong, 'opposite the school' is right.\n"
        "4) To give directions, start with the base verb (imperative): Turn left. Go straight. Stop here. You need no 'you'.\n"
        "5) To tell someone to stop doing something, use Don't + verb: Don't cross here. Add please to be polite: "
        "Please turn right.\n"
        "6) Before you ask a stranger the way, say Excuse me: Excuse me, how do I get to the metro station?"),
    table=[["next to", "next to the bank", "ব্যাংকের পাশে"],
           ["opposite", "opposite the bank", "ব্যাংকের উল্টো দিকে"],
           ["between", "between the bank and the school", "ব্যাংক আর স্কুলের মাঝখানে"],
           ["behind", "behind the bank", "ব্যাংকের পেছনে"],
           ["in front of", "in front of the bank", "ব্যাংকের সামনে"],
           ["imperative", "Turn left. / Don't cross here.", "বাঁ দিকে ঘুরুন। / এখানে পার হবেন না।"]])
L.phrase("next to the bank", "নেক্সট টু দ্য ব্যাংক", "ব্যাংকের পাশে", "right beside the bank",
         ("My shop is next to the bank.", "আমার দোকান ব্যাংকের পাশে।", "My shop and the bank are side by side."))
L.phrase("opposite the school", "অপোজিট দ্য স্কুল", "স্কুলের উল্টো দিকে", "across the road, facing the school",
         ("The bus stop is opposite the school.", "বাস স্ট্যান্ডটা স্কুলের উল্টো দিকে।", "The bus stop faces the school across the road."))
L.phrase("between the bank and the mosque", "বিটুইন দ্য ব্যাংক অ্যান্ড দ্য মস্ক", "ব্যাংক আর মসজিদের মাঝখানে",
         "with the bank on one side and the mosque on the other",
         ("The post office is between the bank and the mosque.", "পোস্ট অফিসটা ব্যাংক আর মসজিদের মাঝখানে।",
          "The post office stands with the bank on one side and the mosque on the other."))
L.phrase("in front of the hospital", "ইন ফ্রন্ট অফ দ্য হসপিটাল", "হাসপাতালের সামনে", "at the front of the hospital",
         ("CNGs wait in front of the hospital.", "হাসপাতালের সামনে সিএনজি দাঁড়িয়ে থাকে।", "CNG taxis stand at the front of the hospital."))
L.phrase("Turn left. Go straight.", "টার্ন লেফট · গো স্ট্রেইট", "বাঁ দিকে ঘুরুন। সোজা যান। (ক্রিয়া দিয়ে শুরু)",
         "instructions begin with the verb, without 'you'",
         ("Turn left. Go straight. The bank is on the corner.", "বাঁ দিকে ঘুরুন। সোজা যান। ব্যাংকটা মোড়ে।",
          "Go to the left, then forward; the bank is where the roads meet."))
L.phrase("Don't stop here.", "ডোন্ট স্টপ হিয়ার", "এখানে থামবেন না।", "Do not stop at this place.",
         ("Don't stop here, please. Stop at the corner.", "দয়া করে এখানে থামবেন না। মোড়ে থামুন।",
          "Please do not stop at this spot; stop where the roads meet."))
L.mcq("grammar", "কোনটা ঠিক?", "Which is correct?",
      ["The bank is opposite of the school.", "The bank is opposite the school.", "The bank opposite is the school."], 1,
      "opposite-এর পরে of লাগে না।", "opposite needs no of.")
L.gap("grammar", "খালি জায়গায় সঠিক শব্দ লিখুন।", "Write the missing word.", "The bus stop is in front ___ the market.", ["of"],
      "in front of — of লাগবে।", "in front of — you need of.")
L.mcq("grammar", "রিকশাওয়ালাকে বাঁ দিকে যেতে বলবেন। কোনটা ঠিক?", "You tell a rickshaw puller to go left. Which is correct?",
      ["You turn left please.", "Turn left, please.", "Turning left please."], 1,
      "নির্দেশনা ক্রিয়ার মূল রূপ দিয়ে শুরু: Turn left, please।", "Instructions start with the base verb: Turn left, please.")
L.order("grammar", "শব্দ সাজিয়ে বাক্য বানান।", "Put the words in order to make a sentence.",
        ["The", "pharmacy", "is", "next", "to", "the", "bank."],
        "জায়গার শব্দ (next to) জায়গার নামের আগে বসে।", "The place word (next to) goes before the place.")

# ------------------------------------------------------------------ reading
L = U.lesson(
    "reading", "পড়া: বন্ধুর বাসায় যাওয়ার পথ", "Reading: the way to a friend's flat",
    text=("Hi Nabil! Welcome to Dhaka. My flat is in Dhanmondi. Take the metro from Uttara to Farmgate. At Farmgate, take "
          "a CNG or a rickshaw to Dhanmondi Road 8. The fare is about one hundred and fifty taka. Tell the driver to stop "
          "at the traffic light in front of the big mosque. Then walk. Go straight for two minutes and turn left at the "
          "corner. My building is on the right. It is next to a pharmacy and opposite a small park. There is a good "
          "restaurant behind my building. Call me if you are lost! Mehedi",
          "হাই নাবিল! ঢাকায় স্বাগতম। আমার ফ্ল্যাট ধানমন্ডিতে। উত্তরা থেকে ফার্মগেট পর্যন্ত মেট্রোতে আসো। ফার্মগেট থেকে সিএনজি বা রিকশা "
          "নিয়ে ধানমন্ডি রোড ৮-এ আসো। ভাড়া প্রায় ১৫০ টাকা। চালককে বড় মসজিদের সামনের ট্রাফিক বাতিতে থামতে বলো। তারপর হাঁটো। "
          "দুই মিনিট সোজা গিয়ে মোড়ে বাঁ দিকে ঘোরো। আমার দালানটা ডান দিকে। এটা একটা ফার্মেসির পাশে আর একটা ছোট পার্কের উল্টো "
          "দিকে। আমার দালানের পেছনে একটা ভালো রেস্টুরেন্ট আছে। পথ হারালে আমাকে ফোন কোরো! মেহেদি",
          "Mehedi tells Nabil how to reach his flat in Dhanmondi: metro to Farmgate, then a CNG or rickshaw to Road 8, stop "
          "at the traffic light by the big mosque, walk straight, turn left; the building is next to a pharmacy and opposite "
          "a park."))
L.noun("traffic light", "ট্রাফিক লাইট", "ট্রাফিক বাতি, সিগন্যাল", "lights that tell cars when to stop and when to go",
       ("Stop at the traffic light.", "ট্রাফিক বাতিতে থামুন।", "Wait where the red light is."), plural="traffic lights")
L.verb("cross", "ক্রস", "পার হওয়া (রাস্তা)", "to go from one side of a road to the other",
       ("Cross the road at the traffic light.", "ট্রাফিক বাতিতে রাস্তা পার হোন।", "Go over the road where the lights are."),
       s3="crosses", ing="crossing", past="crossed")
L.verb("tell", "টেল", "বলা (কাউকে কিছু)", "to give information to someone",
       ("Tell the driver to stop here.", "চালককে এখানে থামতে বলুন।", "Ask the driver to pull up at this spot."),
       s3="tells", ing="telling", past="told")
L.phrase("on the right", "অন দ্য রাইট", "ডান দিকে", "at your right-hand side",
         ("The bank is on the right.", "ব্যাংকটা ডান দিকে।", "You see the bank at your right-hand side."))
L.tf("reading", "মেহেদির বাসা উত্তরায়।", "Mehedi's flat is in Uttara.", False,
     "লেখায় আছে: My flat is in Dhanmondi — ধানমন্ডিতে।", "The text says: My flat is in Dhanmondi.")
L.mcq("reading", "মেহেদির দালানের পাশে কী?", "What is next to Mehedi's building?", ["a pharmacy", "a park", "a restaurant"], 0,
      "It is next to a pharmacy — পার্কটা উল্টো দিকে, রেস্টুরেন্ট পেছনে।", "It is next to a pharmacy; the park is opposite, the restaurant behind.")
L.tf("reading", "নাবিল উত্তরা থেকে ফার্মগেট পর্যন্ত মেট্রোতে যাবে।", "Nabil takes the metro from Uttara to Farmgate.", True,
     "Take the metro from Uttara to Farmgate।", "Take the metro from Uttara to Farmgate.")

# ------------------------------------------------------------------ listening
L = U.lesson(
    "listening", "শোনা: হাসপাতালের পথ", "Listening: the way to the hospital",
    script=[
        ("A", "Excuse me, how do I get to the hospital?", "শুনছেন, হাসপাতালে কীভাবে যাব?", "Sorry, which way is the hospital?"),
        ("B", "The hospital? Go straight on this road.", "হাসপাতাল? এই রাস্তা ধরে সোজা যান।", "The hospital? Walk forward along this road."),
        ("A", "Is it far?", "এটা কি দূরে?", "Is it a long way?"),
        ("B", "No, it's about five minutes on foot.", "না, হেঁটে প্রায় পাঁচ মিনিট।", "Not really; you can walk there in around 5 minutes."),
        ("B", "Turn right at the second corner.", "দ্বিতীয় মোড়ে ডান দিকে ঘুরুন।", "Go right where the second road meets this one."),
        ("A", "Turn right at the second corner. OK.", "দ্বিতীয় মোড়ে ডানে। ঠিক আছে।", "Right at the second corner. Got it."),
        ("B", "The hospital is opposite a big park, next to a bank.", "হাসপাতালটা একটা বড় পার্কের উল্টো দিকে, একটা ব্যাংকের পাশে।",
         "The hospital faces a big park and stands beside a bank."),
        ("A", "Thanks a lot!", "অনেক ধন্যবাদ!", "Many thanks!"),
        ("B", "You're welcome.", "কোনো ব্যাপার না।", "It was a pleasure to help."),
    ])
L.phrase("You're welcome.", "ইউআর ওয়েলকাম", "কোনো ব্যাপার না। (ধন্যবাদের উত্তরে)", "a polite answer when someone thanks you",
         ("Thanks a lot! You're welcome.", "অনেক ধন্যবাদ! কোনো ব্যাপার না।", "Many thanks! It was a pleasure."))
L.phrase("Thanks a lot!", "থ্যাংকস আ লট", "অনেক ধন্যবাদ!", "Many thanks!",
         ("Thanks a lot, Karim!", "অনেক ধন্যবাদ, করিম!", "Many thanks, Karim!"))
L.adj("far", "ফার", "দূরে", "a long way away",
      ("The hospital is not far from here.", "হাসপাতালটা এখান থেকে দূরে না।", "The hospital is not a long way from this place."))
L.listen("শুনুন: হাসপাতাল হেঁটে কত দূর?", "Listen: how far is the hospital on foot?",
         "No, it's about five minutes on foot.", ["5 minutes", "15 minutes", "50 minutes"], 0,
         "about five minutes on foot = হেঁটে প্রায় ৫ মিনিট।", "about five minutes on foot.")
L.listen("শুনুন: কোথায় ডান দিকে ঘুরতে হবে?", "Listen: where do you turn right?",
         "Turn right at the second corner.", ["at the first corner", "at the second corner", "at the bank"], 1,
         "at the second corner = দ্বিতীয় মোড়ে।", "at the second corner.")
L.listen("শুনুন: হাসপাতালের উল্টো দিকে কী?", "Listen: what is opposite the hospital?",
         "The hospital is opposite a big park, next to a bank.", ["a bank", "a park", "a mosque"], 1,
         "opposite a big park = একটা বড় পার্কের উল্টো দিকে; ব্যাংকটা পাশে।", "opposite a big park; the bank is next to it.")

# ------------------------------------------------------------------ writing
L = U.lesson(
    "writing", "লেখা: বাসার পথের নির্দেশনা", "Writing: directions to your home",
    task=("একজন বন্ধুকে মেসেজ লিখুন: বাস স্ট্যান্ড বা মেট্রো স্টেশন থেকে আপনার বাসায় কীভাবে আসবে। সোজা যাওয়া, ডানে/বাঁয়ে ঘোরা, "
          "কত মিনিট, আর বাসার পাশে বা সামনে কী আছে — সব লিখুন।",
          "Write a message to a friend: how to get to your home from the bus stop or metro station. Include going straight, "
          "turning right or left, how many minutes, and what is next to or in front of your home."),
    min_words=30,
    checks=[(["go straight"], "go straight লিখেছেন", "You wrote go straight"),
            (["turn left", "turn right"], "ডানে/বাঁয়ে ঘোরার কথা লিখেছেন", "You wrote turn left/right"),
            (["next to", "opposite", "between", "behind", "in front of", "near"], "জায়গার শব্দ ব্যবহার করেছেন", "You used a place word"),
            (["rickshaw", "cng", "metro", "bus", "on foot", "walk"], "কীভাবে আসবে লিখেছেন", "You wrote how to travel"),
            (["minutes"], "কত মিনিট লিখেছেন", "You wrote how many minutes")],
    model=("Hi Rafi! Get off the bus at Mirpur 10. Go straight for five minutes and turn left at the pharmacy. My home is in "
           "the building opposite the mosque, next to a small shop. You can also take a rickshaw from the bus stop. See you soon!",
           "হাই রাফি! মিরপুর ১০-এ বাস থেকে নামো। পাঁচ মিনিট সোজা গিয়ে ফার্মেসির কাছে বাঁ দিকে ঘোরো। আমার বাসা মসজিদের উল্টো দিকের "
           "দালানে, একটা ছোট দোকানের পাশে। বাস স্ট্যান্ড থেকে রিকশাও নিতে পারো। শিগগির দেখা হবে!",
           "The writer tells Rafi to get off at Mirpur 10, walk straight, turn left at the pharmacy and find the building "
           "opposite the mosque, or take a rickshaw."))
L.sentence("Get off the bus at Farmgate.", "গেট অফ দ্য বাস অ্যাট ফার্মগেট", "ফার্মগেটে বাস থেকে নামুন।", "Leave the bus when it stops at Farmgate.",
           ("Get off the bus at Farmgate and take a rickshaw.", "ফার্মগেটে বাস থেকে নেমে একটা রিকশা নিন।",
            "Leave the bus at Farmgate, then ride a rickshaw."))
L.sentence("My home is near the metro station.", "মাই হোম ইজ নিয়ার দ্য মেট্রো স্টেশন", "আমার বাসা মেট্রো স্টেশনের কাছে।",
           "I live a short walk from the station.",
           ("My home is near the metro station in Mirpur.", "আমার বাসা মিরপুরের মেট্রো স্টেশনের কাছে।", "I live a short walk from the Mirpur station."))

# ------------------------------------------------------------------ speaking
L = U.lesson(
    "speaking", "বলা: পথ জিজ্ঞেস করুন", "Speaking: ask the way",
    task=("আপনি একজন অপরিচিত মানুষের কাছে পথ জিজ্ঞেস করছেন — জোরে বলুন: Excuse me দিয়ে শুরু করুন, একটা জায়গায় কীভাবে যাবেন "
          "জিজ্ঞেস করুন, দূরে কি না জিজ্ঞেস করুন, শোনা নির্দেশনা আবার বলে মিলিয়ে নিন, শেষে ধন্যবাদ দিন।",
          "You are asking a stranger the way — say aloud: start with Excuse me, ask how to get to a place, ask if it is far, "
          "repeat the directions you heard to check, and say thank you."),
    checks=[(["excuse me"], "Excuse me দিয়ে শুরু করেছেন", "You started with Excuse me"),
            (["how do i get to", "where is"], "পথ জিজ্ঞেস করেছেন", "You asked the way"),
            (["is it far"], "দূরে কি না জিজ্ঞেস করেছেন", "You asked if it is far"),
            (["turn left", "turn right", "go straight"], "নির্দেশনা বলেছেন", "You said the directions"),
            (["thank you", "thanks"], "ধন্যবাদ দিয়েছেন", "You said thank you")],
    model=("Excuse me, how do I get to the metro station? Is it far? So I go straight and turn right at the bank. "
           "The station is opposite the market. Thank you very much!",
           "শুনছেন, মেট্রো স্টেশনে কীভাবে যাব? এটা কি দূরে? তাহলে আমি সোজা গিয়ে ব্যাংকের কাছে ডান দিকে ঘুরব। স্টেশনটা মার্কেটের "
           "উল্টো দিকে। অনেক ধন্যবাদ!",
           "The speaker asks the way to the metro station, asks if it is far, repeats the directions and says thanks."))
L.phrase("Can you show me on the map?", "ক্যান ইউ শো মি অন দ্য ম্যাপ", "ম্যাপে একটু দেখিয়ে দেবেন?", "Could you point to it on the map?",
         ("Excuse me, can you show me on the map?", "শুনছেন, ম্যাপে একটু দেখিয়ে দেবেন?", "Sorry, could you point to it on the map?"))
L.phrase("So I turn right at the bank?", "সো আই টার্ন রাইট অ্যাট দ্য ব্যাংক", "তাহলে আমি ব্যাংকের কাছে ডান দিকে ঘুরব?",
         "Do you mean I go right at the bank?",
         ("So I go straight and turn right at the bank?", "তাহলে আমি সোজা গিয়ে ব্যাংকের কাছে ডান দিকে ঘুরব?",
          "Do you mean I walk forward and go right at the bank?"))

# ------------------------------------------------------------------ unit test
T = U.test
T.mcq("vocab", "'pharmacy' মানে কী?", "What does 'pharmacy' mean?",
      ["ওষুধের দোকান / a shop that sells medicine", "হাসপাতাল / a place for sick people", "ব্যাংক / a place for money"], 0,
      "pharmacy = ফার্মেসি, ওষুধের দোকান।", "pharmacy = a shop that sells medicine.")
T.mcq("vocab", "'opposite' মানে কী?", "What does 'opposite' mean?",
      ["পাশে / right beside", "উল্টো দিকে / on the other side, facing", "পেছনে / at the back"], 1,
      "opposite = উল্টো দিকে, মুখোমুখি।", "opposite = on the other side, facing.")
T.mcq("vocab", "ঢাকায় উঁচু লাইনে চলা দ্রুত বৈদ্যুতিক ট্রেনকে কী বলে?", "What is the fast electric train in Dhaka called?",
      ["rickshaw", "CNG", "metro"], 2, "metro = মেট্রোরেল।", "metro = the Metro Rail.")
T.gap("grammar", "খালি জায়গায় সঠিক শব্দ লিখুন।", "Write the missing word.", "The bus stop is next ___ the bank.", ["to"],
      "next to — to লাগবে।", "next to — you need to.")
T.mcq("grammar", "কোনটা ঠিক?", "Which is correct?",
      ["The mosque is opposite of the park.", "The mosque is opposite the park.", "The mosque the park opposite is."], 1,
      "opposite-এর পরে সরাসরি জায়গা, of নয়।", "opposite is followed directly by the place, with no of.")
T.mcq("grammar", "রিকশাওয়ালাকে এখানে থামতে বলুন। কোনটা ঠিক?", "Ask the rickshaw puller to stop here. Which is correct?",
      ["Please stop here.", "You stops here.", "Please stopping here."], 0,
      "নির্দেশনা: please + ক্রিয়ার মূল রূপ।", "Instruction: please + base verb.")
T.gap("grammar", "নিষেধ করুন: খালি জায়গায় লিখুন।", "Tell someone not to do it: write the missing word.",
      "___ cross the road here.", ["Don't", "Do not"], "নিষেধ = Don't + ক্রিয়া।", "To tell someone not to: Don't + verb.")
T.listen("শুনুন: মসজিদের কাছে কোন দিকে যেতে হবে?", "Listen: which way do you go at the mosque?",
         "Go straight and turn left at the mosque.", ["left", "right", "straight"], 0,
         "turn left at the mosque = মসজিদের কাছে বাঁ দিকে।", "turn left at the mosque.")
T.listen("শুনুন: ফার্মেসি কোথায়?", "Listen: where is the pharmacy?",
         "The pharmacy is between the bank and the restaurant.",
         ["behind the bank", "between the bank and the restaurant", "opposite the restaurant"], 1,
         "between the bank and the restaurant = ব্যাংক আর রেস্টুরেন্টের মাঝখানে।", "between the bank and the restaurant.")
T.listen("শুনুন: রিকশাভাড়া কত?", "Listen: what is the rickshaw fare?", "Rickshaw to Banani? That's eighty taka.",
         ["18 taka", "80 taka", "8 taka"], 1, "eighty = ৮০।", "eighty = 80.")
T.tf("reading", "পড়ুন: 'Metro: Uttara North to Motijheel. First train 7:10 am.' — মেট্রো উত্তরা থেকে মতিঝিল যায়।",
     "Read: 'Metro: Uttara North to Motijheel. First train 7:10 am.' — The metro goes from Uttara to Motijheel.", True,
     "Uttara North to Motijheel = উত্তরা থেকে মতিঝিল।", "Uttara North to Motijheel.")
T.mcq("reading", "পড়ুন: 'The post office is behind the school.' — পোস্ট অফিস কোথায়?",
      "Read: 'The post office is behind the school.' — Where is the post office?",
      ["স্কুলের সামনে / in front of the school", "স্কুলের পেছনে / behind the school", "স্কুলের পাশে / next to the school"], 1,
      "behind = পেছনে।", "behind = at the back of.")
T.type("writing", "ইংরেজিতে লিখুন: 'ডান দিকে ঘুরুন।'", "Write in English: tell someone to go to the right.",
       ["Turn right.", "Turn right"], "Turn right.", "Turn right.")
T.order("writing", "শব্দ সাজিয়ে প্রশ্ন বানান।", "Put the words in order to make a question.",
        ["Excuse", "me,", "where", "is", "the", "bank?"],
        "Excuse me দিয়ে শুরু, তারপর where + is + জায়গা।", "Start with Excuse me, then where + is + place.")

if __name__ == "__main__":
    U.save()
