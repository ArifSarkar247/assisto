from enlib import Unit

U = Unit(2, "লিসেনিং: ফর্ম পূরণ — নাম, সংখ্যা, তারিখ (Part 1-ধাঁচ)", "Listening: completing a form — names, numbers, dates (Part 1 style)",
         "লিসেনিং Part 1-এর মতো ফোনালাপ শুনে ফর্মে নাম, বানান, ফোন নম্বর, তারিখ, ঠিকানা ও দাম লিখতে পারবেন; ভদ্র পরোক্ষ প্রশ্ন বুঝতে ও করতে "
         "পারবেন (Could you tell me …?); কথার মাঝে উত্তর বদলালে (No, sorry, it's …) তা ধরতে পারবেন।",
         "Complete a form from a Listening Part 1 style phone call: names and spelling, phone numbers, dates, addresses and prices; "
         "understand and ask polite indirect questions (Could you tell me …?); notice when a speaker corrects an answer (No, sorry, it's …).")

# ------------------------------------------------------------------ vocab 1: forms and bookings
L = U.lesson("vocab", "শব্দ: ফর্ম ও বুকিং", "Words: forms and bookings",
             intro=("Part 1-এ সাধারণত একটা ফর্ম বা নোট পূরণ করতে হয়: নাম, ঠিকানা, তারিখ, দাম। শোনার আগে ফাঁকা ঘরগুলো দেখে ভাবুন — কোথায় সংখ্যা, কোথায় নাম আসবে।",
                    "Part 1 usually asks you to complete a form or notes: name, address, date, price. Before you listen, look at the gaps "
                    "and guess — where a number comes, where a name comes."))
L.noun("booking", "বুকিং", "বুকিং, অগ্রিম ঠিক করা", "an arrangement to have a room, a seat or a table at a time",
       ("I'd like to make a booking for two nights.", "আমি দুই রাতের জন্য বুকিং করতে চাই।", "I want to arrange a room for two nights."),
       plural="bookings")
L.noun("reference number", "রেফারেন্স নাম্বার", "রেফারেন্স নম্বর", "a number that shows which booking or order is yours",
       ("Your reference number is BK4729.", "আপনার রেফারেন্স নম্বর BK4729।", "The number for your booking is BK4729."), plural="reference numbers")
L.noun("postcode", "পোস্টকোড", "পোস্ট কোড", "numbers or letters at the end of an address for the post",
       ("The postcode for Dhanmondi is 1209.", "ধানমন্ডির পোস্ট কোড ১২০৯।", "Letters to Dhanmondi use the number 1209."), plural="postcodes")
L.noun("deposit", "ডিপোজিট", "জামানত, অগ্রিম কিছু টাকা", "part of the price that you pay first to keep a booking",
       ("You pay a deposit of 20 percent now.", "এখন ২০ শতাংশ জামানত দিতে হবে।", "Pay 20 percent of the price first."), plural="deposits",
       forms=["percent"])
L.noun("surname", "সারনেম", "পদবি", "your family name", ("My surname is Chowdhury.", "আমার পদবি চৌধুরী।", "My family name is Chowdhury."),
       plural="surnames")
L.verb("spell", "স্পেল", "বানান করা", "to say or write the letters of a word in order",
       ("Could you spell your surname, please?", "আপনার পদবিটা বানান করে বলবেন?", "Will you say the letters of your family name?"),
       s3="spells", ing="spelling", past="spelt", forms=["spelled"])
L.noun("double room", "ডাবল রুম", "দুজনের ঘর", "a hotel room for two people",
       ("We need a double room with a sea view.", "আমাদের সমুদ্রমুখী একটা দুজনের ঘর দরকার।", "We want a room for two people that looks at the sea."),
       plural="double rooms")
L.noun("single room", "সিঙ্গল রুম", "একজনের ঘর", "a hotel room for one person",
       ("A single room is 3,500 taka a night.", "একজনের ঘর রাতপ্রতি ৩,৫০০ টাকা।", "A room for one person costs 3,500 taka each night."),
       plural="single rooms")
L.adj("available", "অ্যাভেইলেবল", "খালি, পাওয়া যায়", "free to use or to book",
      ("Is a double room available on Friday?", "শুক্রবার কি দুজনের ঘর খালি আছে?", "Can I book a room for two on Friday?"))
L.noun("facility", "ফ্যাসিলিটি", "সুবিধা (জায়গা বা সেবা)", "a place or a service for people to use, like a pool or a gym",
       ("The hotel has good facilities, for example a gym.", "হোটেলে ভালো সুবিধা আছে, যেমন জিম।", "The hotel offers useful services, for example a gym."),
       plural="facilities", forms=["gym", "pool"])
L.verb("confirm", "কনফার্ম", "নিশ্চিত করা", "to say that something is definitely arranged",
       ("We will confirm your booking by email.", "আমরা ই-মেইলে আপনার বুকিং নিশ্চিত করব।", "We will tell you by email that the booking is sure."),
       s3="confirms", ing="confirming", past="confirmed")
L.verb("organise", "অর্গানাইজ", "ব্যবস্থা করা, আয়োজন করা", "to plan something and get it ready",
       ("The hotel can organise a car from the airport.", "হোটেল এয়ারপোর্ট থেকে গাড়ির ব্যবস্থা করতে পারে।", "The hotel can get a car ready for you at the airport."),
       s3="organises", ing="organising", past="organised", forms=["car", "arrange", "arranged"])
L.noun("discount code", "ডিসকাউন্ট কোড", "ছাড়ের কোড", "a short word or number that gives you a lower price",
       ("Use the discount code STUDENT10.", "ছাড়ের কোড STUDENT10 ব্যবহার করুন।", "Type STUDENT10 to get a lower price."), plural="discount codes")

# ------------------------------------------------------------------ vocab 2: numbers, letters and dates
L = U.lesson("vocab", "শব্দ: সংখ্যা, অক্ষর ও তারিখ শোনা", "Words: hearing numbers, letters and dates",
             intro=("ইংরেজিতে ফোন নম্বর এক এক অঙ্ক করে বলা হয়; ০-কে বলে 'oh' বা 'zero', দুটো একই অঙ্ক পাশাপাশি হলে 'double' (55 = double five)। "
                    "thirteen আর thirty-র মতো শব্দ সাবধানে শুনুন — শেষের জোরটা আলাদা।",
                    "English phone numbers are said one digit at a time; 0 is 'oh' or 'zero', and two same digits together are 'double' "
                    "(55 = double five). Listen carefully to pairs like thirteen and thirty — the stress at the end is different."))
L.phrase("double five", "ডাবল ফাইভ", "দুটো পাঁচ (৫৫)", "the number 55 said digit by digit",
         ("My number is oh one seven double five.", "আমার নম্বর ০১৭৫৫…", "My phone number starts 01755."), forms=["oh"])
L.phrase("oh one seven", "ও ওয়ান সেভেন", "শূন্য এক সাত (০১৭)", "the start of a mobile number, 017",
         ("Mobile numbers here start with oh one.", "এখানে মোবাইল নম্বর শূন্য-এক দিয়ে শুরু হয়।", "Phone numbers in this country start 01."))
L.phrase("thirteen · thirty", "থার্টিন · থার্টি", "তেরো (১৩) · তিরিশ (৩০) — শেষের জোর শুনুন", "13 and 30: listen to the end of the word",
         ("The price is thirteen, not thirty.", "দামটা তেরো, তিরিশ নয়।", "The price is 13 and not 30."))
L.phrase("the fifteenth of March", "দ্য ফিফটিনথ অফ মার্চ", "১৫ মার্চ", "the date 15 March",
         ("We arrive on the fifteenth of March.", "আমরা ১৫ মার্চ পৌঁছাব।", "Our arrival date is 15 March."))
L.phrase("A for apple", "এ ফর অ্যাপল", "A — অ্যাপলের A (বানান স্পষ্ট করতে)", "a way to make a letter clear when you spell",
         ("That's R for rice, A for apple.", "R — রাইসের R, A — অ্যাপলের A।", "The letters are R, as in rice, and A, as in apple."), forms=["apple"])
L.noun("capital letter", "ক্যাপিটাল লেটার", "বড় হাতের অক্ষর", "a big letter like A, B, C",
       ("Write names with a capital letter.", "নাম বড় হাতের অক্ষর দিয়ে লিখুন।", "Start every name with a big letter."), plural="capital letters")
L.noun("digit", "ডিজিট", "অঙ্ক (০-৯)", "one of the numbers from 0 to 9",
       ("A mobile number has eleven digits here.", "এখানে মোবাইল নম্বরে এগারোটা অঙ্ক।", "A phone number here has eleven numbers from 0 to 9."),
       plural="digits")
L.noun("percent", "পারসেন্ট", "শতাংশ", "a part of a hundred, like 10 of 100",
       ("Students get 10 percent off.", "ছাত্রছাত্রীরা ১০ শতাংশ ছাড় পায়।", "Students get 10 percent off the price."), plural="-")
L.word("adv", "exactly", "এগজ্যাক্টলি", "ঠিক, একদম ঠিক", "precisely",
       ("The bus leaves at exactly six.", "বাস ঠিক ছয়টায় ছাড়ে।", "The bus goes at six on the dot."))
L.word("adv", "approximately", "অ্যাপ্রক্সিমেটলি", "প্রায়, আনুমানিক", "close to a number but maybe a little more or less",
       ("The trip takes approximately two hours.", "যাত্রায় প্রায় দুই ঘণ্টা লাগে।", "The travel time is about two hours."))
L.noun("address", "অ্যাড্রেস", "ঠিকানা", "the house number, road and area where someone lives",
       ("Could you tell me your address?", "আপনার ঠিকানাটা বলবেন?", "Where do you live, please?"), plural="addresses")
L.noun("total", "টোটাল", "মোট", "the whole amount when you add everything",
       ("The total is 7,000 taka for two nights.", "দুই রাতের মোট ৭,০০০ টাকা।", "Two nights cost 7,000 taka all together."), plural="totals")

# ------------------------------------------------------------------ phrases
L = U.lesson("phrases", "বাক্যাংশ: তথ্য চাওয়া ও সংশোধন", "Phrases: asking for information and correcting")
L.phrase("Could you tell me …?", "কুড ইউ টেল মি", "দয়া করে বলবেন …?", "Will you give me this information, please?",
         ("Could you tell me your phone number?", "দয়া করে আপনার ফোন নম্বরটা বলবেন?", "What is your phone number, please?"))
L.phrase("Do you know when …?", "ডু ইউ নো হোয়েন", "আপনি কি জানেন কখন …?", "What time is it, do you know?",
         ("Do you know when the office opens?", "আপনি কি জানেন অফিস কখন খোলে?", "What time does the office open, please?"), forms=["opens", "open"])
L.phrase("Sorry, it's …", "সরি, ইটস", "দুঃখিত, আসলে … (সংশোধন)", "a correction: the right information is …",
         ("It's on Monday. Sorry, it's on Tuesday.", "সোমবার। দুঃখিত, আসলে মঙ্গলবার।", "It is on Monday, and then a correction: Tuesday."))
L.phrase("How do you spell that?", "হাউ ডু ইউ স্পেল দ্যাট", "এটার বানান কী?", "What are the letters of that word?",
         ("Your name is Faruk? How do you spell that?", "আপনার নাম ফারুক? বানানটা কী?", "Your name is Faruk? What are its letters?"))
L.phrase("Let me check.", "লেট মি চেক", "একটু দেখে নিই।", "Give me a moment to look.",
         ("A double room on Friday? Let me check.", "শুক্রবার দুজনের ঘর? একটু দেখে নিই।", "A room for two on Friday? Give me a moment to look."),
         forms=["moment"])
L.phrase("Is that right?", "ইজ দ্যাট রাইট", "ঠিক আছে তো?", "Is that correct?",
         ("So that's two nights from Friday. Is that right?", "তাহলে শুক্রবার থেকে দুই রাত। ঠিক আছে তো?", "So it is two nights from Friday. Is that correct?"))
L.phrase("I'm afraid it's full.", "আইম আফ্রেইড ইটস ফুল", "দুঃখিত, জায়গা খালি নেই।", "Sorry, every place is taken.",
         ("A single room? I'm afraid it's full on Friday.", "একজনের ঘর? দুঃখিত, শুক্রবার খালি নেই।", "A room for one? Sorry, every room is taken on Friday."))
L.phrase("Can I take your name?", "ক্যান আই টেক ইওর নেম", "আপনার নামটা লিখে নিতে পারি?", "May I write down your name?",
         ("Thank you. Can I take your name, please?", "ধন্যবাদ। আপনার নামটা লিখে নিতে পারি?", "Thanks. May I write down your name?"))

# ------------------------------------------------------------------ sentences
L = U.lesson("sentences", "বাক্য: বুকিংয়ের ফোনালাপ", "Sentences: a booking phone call")
L.sentence("I'd like to book a double room for two nights.", "আইড লাইক টু বুক আ ডাবল রুম ফর টু নাইটস", "আমি দুই রাতের জন্য একটা দুজনের ঘর বুক করতে চাই।",
           "I want to arrange a room for two people for two nights.",
           ("Hello. I'd like to book a double room for two nights.", "হ্যালো। আমি দুই রাতের জন্য একটা দুজনের ঘর বুক করতে চাই।",
            "Hello. I want to arrange a room for two people for two nights."))
L.sentence("My surname is Haque, H-A-Q-U-E.", "মাই সারনেম ইজ হক, এইচ-এ-কিউ-ইউ-ই", "আমার পদবি হক, বানান H-A-Q-U-E।",
           "My family name is Haque, and these are its letters.",
           ("Sure. My surname is Haque, H-A-Q-U-E.", "অবশ্যই। আমার পদবি হক, বানান H-A-Q-U-E।", "Of course. My family name is Haque; these are its letters."),
           forms=["haque"])
L.sentence("The room costs 4,200 taka a night.", "দ্য রুম কস্টস ফোর থাউজ্যান্ড টু হান্ড্রেড টাকা আ নাইট", "ঘরের ভাড়া রাতপ্রতি ৪,২০০ টাকা।",
           "Each night in the room is 4,200 taka.",
           ("With breakfast, the room costs 4,200 taka a night.", "নাশতাসহ ঘরের ভাড়া রাতপ্রতি ৪,২০০ টাকা।", "With breakfast, each night is 4,200 taka."))
L.sentence("Could you tell me when breakfast is served?", "কুড ইউ টেল মি হোয়েন ব্রেকফাস্ট ইজ সার্ভড", "দয়া করে বলবেন, নাশতা কখন দেওয়া হয়?",
           "What time is breakfast, please?",
           ("One more thing: could you tell me when breakfast is served?", "আরেকটা কথা: দয়া করে বলবেন, নাশতা কখন দেওয়া হয়?",
            "One more question: what time is breakfast, please?"), forms=["served", "serve"])
L.sentence("We arrive on the twelfth of April.", "উই অ্যারাইভ অন দ্য টুয়েলফথ অফ এপ্রিল", "আমরা ১২ এপ্রিল পৌঁছাব।", "Our arrival date is 12 April.",
           ("We arrive on the twelfth of April, in the evening.", "আমরা ১২ এপ্রিল সন্ধ্যায় পৌঁছাব।", "Our arrival date is 12 April, in the evening."))
L.sentence("Your reference number is BK4729.", "ইওর রেফারেন্স নাম্বার ইজ বি কে ফোর সেভেন টু নাইন", "আপনার রেফারেন্স নম্বর BK4729।",
           "Use BK4729 to find your booking.",
           ("Please keep this: your reference number is BK4729.", "এটা রেখে দিন: আপনার রেফারেন্স নম্বর BK4729।", "Keep this, please: use BK4729 to find your booking."),
           forms=["keep", "bk4729"])

# ------------------------------------------------------------------ grammar
L = U.lesson(
    "grammar", "ব্যাকরণ: পরোক্ষ প্রশ্ন — Could you tell me where …?", "Grammar: indirect questions — Could you tell me where …?",
    explain=(
        "১) সরাসরি প্রশ্ন: Where is the hotel? ভদ্র পরোক্ষ প্রশ্ন: Could you tell me where the hotel is? খেয়াল করুন — পরোক্ষ প্রশ্নে কর্তা আগে, ক্রিয়া পরে "
        "(the hotel is), প্রশ্নের মতো উল্টো নয়।\n"
        "২) do/does/did উঠে যায়: What time does the bus leave? → Do you know what time the bus leaves?\n"
        "৩) হ্যাঁ/না প্রশ্নে if: Is the room free? → Could you tell me if the room is free?\n"
        "৪) শুরুর বাক্যাংশ: Could you tell me …? Do you know …? Can I ask …? I'd like to know …।\n"
        "৫) লিসেনিংয়ে এই প্রশ্নগুলোর পরেই উত্তর আসে — যেমন Could you tell me your address? শুনলে ঠিকানার ঘরটার জন্য তৈরি থাকুন।\n"
        "৬) সাধারণ ভুল: 'Could you tell me where is the hotel?' (ঠিক: where the hotel is), 'Do you know what time does it open?' "
        "(ঠিক: what time it opens)।",
        "1) Direct question: Where is the hotel? Polite indirect question: Could you tell me where the hotel is? Note — in an indirect "
        "question the subject comes first and then the verb (the hotel is), not the question order.\n"
        "2) do/does/did disappear: What time does the bus leave? → Do you know what time the bus leaves?\n"
        "3) For yes/no questions use if: Is the room free? → Could you tell me if the room is free?\n"
        "4) Starters: Could you tell me …? Do you know …? Can I ask …? I'd like to know ….\n"
        "5) In Listening the answer comes right after these questions — when you hear Could you tell me your address?, get ready for "
        "the address gap.\n"
        "6) Common mistakes: 'Could you tell me where is the hotel?' (right: where the hotel is), 'Do you know what time does it open?' "
        "(right: what time it opens)."),
    table=[["direct", "Where is the hotel?", "What time does the bus leave?"],
           ["indirect", "Could you tell me where the hotel is?", "Do you know what time the bus leaves?"],
           ["yes / no", "Could you tell me if …?", "Could you tell me if the room is free?"]])
L.phrase("Could you tell me where the hotel is?", "কুড ইউ টেল মি হোয়্যার দ্য হোটেল ইজ", "হোটেলটা কোথায় বলবেন? (কর্তা আগে, ক্রিয়া পরে)",
         "Where is the hotel, please?",
         ("Excuse me, could you tell me where the station is?", "শুনছেন, স্টেশনটা কোথায় বলবেন?", "Sorry, where is the station, please?"))
L.phrase("Do you know what time it opens?", "ডু ইউ নো হোয়াট টাইম ইট ওপেনস", "আপনি কি জানেন এটা কয়টায় খোলে? (does থাকে না)",
         "What time does it open, please?",
         ("Do you know what time the bank opens?", "আপনি কি জানেন ব্যাংক কয়টায় খোলে?", "When does the bank open, please?"))
L.phrase("Could you tell me if …?", "কুড ইউ টেল মি ইফ", "… কিনা বলবেন? (হ্যাঁ/না প্রশ্নে if)", "Is it true that …, please?",
         ("Could you tell me if breakfast is included?", "নাশতা ধরা আছে কিনা বলবেন?", "Is breakfast part of the price, please?"))
L.phrase("I'd like to know …", "আইড লাইক টু নো", "আমি জানতে চাই …", "a polite way to say I want to find out …",
         ("I'd like to know how much the deposit is.", "আমি জানতে চাই জামানত কত।", "Please, what is the deposit?"))
L.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["Could you tell me where is the bank?", "Could you tell me where the bank is?",
      "Could you tell me where does the bank?"], 1, "পরোক্ষ প্রশ্নে কর্তা আগে: the bank is।", "Indirect question: subject first, the bank is.")
L.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["Do you know what time the bus leaves?", "Do you know what time does the bus leave?",
      "Do you know what time leaves the bus?"], 0, "does উঠে যায়, leaves-এ -s।", "does goes; leaves takes -s.")
L.gap("grammar", "শূন্যস্থানে ঠিক শব্দ লিখুন।", "Fill in the gap.", "Could you tell me ___ the room is available?", ["if", "whether"],
      "হ্যাঁ/না প্রশ্ন → if।", "A yes/no question → if.")
L.order("grammar", "শব্দ সাজিয়ে প্রশ্ন বানান।", "Put the words in order to make a question.",
        ["Could", "you", "tell", "me", "where", "the", "station", "is?"], "Could you tell me + প্রশ্নবোধক শব্দ + কর্তা + ক্রিয়া।",
        "Could you tell me + question word + subject + verb.")

# ------------------------------------------------------------------ reading
L = U.lesson(
    "reading", "পড়া: লিসেনিং Part 1-এর কৌশল", "Reading: strategies for Listening Part 1",
    text=("FIVE TIPS FOR LISTENING PART 1 (by Assisto)\n1. Use the time before the recording to read the form. Ask yourself: is "
          "the missing word a name, a number, a date or a place?\n2. Listen for corrections. Speakers often change an answer: \"It's "
          "on the fourteenth… no, sorry, the fifteenth.\" Only the second answer is correct.\n3. Names are usually spelt for you, so "
          "write each letter carefully. Use capital letters for names and places.\n4. Numbers can be tricky. Thirteen and thirty sound "
          "similar, and \"double six\" means 66.\n5. Check the word limit. If the instruction says ONE WORD AND/OR A NUMBER, \"15 "
          "March\" is acceptable, but \"on 15 March\" is not.",
          "লিসেনিং Part 1-এর পাঁচটা কৌশল (Assisto)\n১. রেকর্ডিং শুরুর আগের সময়ে ফর্মটা পড়ুন। নিজেকে জিজ্ঞেস করুন: ফাঁকা ঘরে নাম, সংখ্যা, তারিখ না জায়গা আসবে?\n"
          "২. সংশোধন খেয়াল করুন। বক্তা প্রায়ই উত্তর বদলান: \"চৌদ্দ তারিখে… না, দুঃখিত, পনেরো।\" শুধু দ্বিতীয় উত্তরটাই ঠিক।\n"
          "৩. নাম সাধারণত বানান করে বলা হয়, তাই প্রতিটা অক্ষর সাবধানে লিখুন। নাম ও জায়গা বড় হাতের অক্ষরে।\n"
          "৪. সংখ্যায় ফাঁদ থাকে। thirteen আর thirty শুনতে কাছাকাছি, আর \"double six\" মানে ৬৬।\n"
          "৫. শব্দসীমা দেখুন। নির্দেশনায় ONE WORD AND/OR A NUMBER থাকলে \"15 March\" চলবে, কিন্তু \"on 15 March\" চলবে না।",
          "Five tips: read the form first and guess the kind of answer; listen for corrections (the second answer counts); write spelt "
          "names carefully with capitals; take care with numbers like thirteen/thirty and double six (66); check the word limit."))
L.noun("correction", "কারেকশন", "সংশোধন", "a change that makes something right",
       ("Listen for corrections in the recording.", "রেকর্ডিংয়ে সংশোধনগুলো খেয়াল করুন।", "Notice when a speaker changes an answer."), plural="corrections")
L.adj("tricky", "ট্রিকি", "জটিল, ফাঁদওয়ালা", "difficult, so you can easily make a mistake",
      ("Some numbers are tricky to hear.", "কিছু সংখ্যা শোনা জটিল।", "You can easily mishear some numbers."), forms=["mistake", "mishear"])
L.adj("similar", "সিমিলার", "কাছাকাছি, একই রকম", "almost the same",
      ("Thirteen and thirty are similar.", "thirteen আর thirty কাছাকাছি।", "Thirteen and thirty are almost the same."))
L.adj("acceptable", "অ্যাক্সেপ্টেবল", "গ্রহণযোগ্য", "good enough to be allowed",
      ("Is this answer acceptable?", "এই উত্তর কি গ্রহণযোগ্য?", "Is this answer allowed?"))
L.tf("reading", "বক্তা উত্তর বদলালে প্রথম উত্তরটাই ঠিক।", "When a speaker changes an answer, the first answer is correct.", False,
     "Only the second answer is correct — দ্বিতীয়টা ঠিক।", "Only the second answer is correct.")
L.mcq("reading", "'double six' মানে কী?", "What does 'double six' mean?", ["6", "66", "12"], 1, "double six means 66।", "double six means 66.")
L.tf("reading", "ONE WORD AND/OR A NUMBER হলে \"on 15 March\" গ্রহণযোগ্য।", "With ONE WORD AND/OR A NUMBER, \"on 15 March\" is acceptable.", False,
     "\"15 March\" is acceptable, but \"on 15 March\" is not।", "\"15 March\" is acceptable, but \"on 15 March\" is not.")

# ------------------------------------------------------------------ listening
L = U.lesson(
    "listening", "শোনা: গেস্ট হাউসে বুকিং (Part 1-ধাঁচ)", "Listening: booking a guest house (Part 1 style)",
    script=[
        ("Receptionist", "Good morning, Green Hill Guest House, Srimangal. How can I help you?", "শুভ সকাল, গ্রিন হিল গেস্ট হাউস, শ্রীমঙ্গল। কীভাবে সাহায্য করতে পারি?",
         "Good morning, this is Green Hill Guest House in Srimangal. What do you need?"),
        ("Caller", "Hello. I'd like to book a double room for the fourteenth of January. Sorry, the fifteenth.",
         "হ্যালো। আমি ১৪ জানুয়ারির জন্য একটা দুজনের ঘর বুক করতে চাই। দুঃখিত, ১৫ তারিখ।", "Hello. I want a room for two on 14 January; a correction: 15 January."),
        ("Receptionist", "For how many nights?", "কত রাতের জন্য?", "How long will you stay?"),
        ("Caller", "Three nights. Could you tell me how much it is?", "তিন রাত। দাম কত বলবেন?", "For three nights. What is the price, please?"),
        ("Receptionist", "It's 3,800 taka a night, with breakfast. Can I take your name?", "রাতপ্রতি ৩,৮০০ টাকা, নাশতাসহ। আপনার নামটা লিখে নিতে পারি?",
         "Each night is 3,800 taka with breakfast. May I write down your name?"),
        ("Caller", "Yes, it's Nasrin Talukder. That's T-A-L-U-K-D-E-R.", "জি, নাসরিন তালুকদার। বানান T-A-L-U-K-D-E-R।", "Nasrin Talukder; these are the letters of the family name."),
        ("Receptionist", "And your phone number?", "আর আপনার ফোন নম্বর?", "And how can we phone you?"),
        ("Caller", "It's oh one eight one nine, double four, seven two six three.", "০১৮১৯৪৪৭২৬৩।", "The number is 01819447263."),
    ])
L.noun("receptionist", "রিসেপশনিস্ট", "অভ্যর্থনাকারী", "a person who answers the phone and helps visitors at the front desk",
       ("The receptionist gave us the key.", "অভ্যর্থনাকারী আমাদের চাবি দিলেন।", "The person at the front desk handed us the key."),
       plural="receptionists", forms=["desk", "front", "handed"])
L.phrase("For how many nights?", "ফর হাউ মেনি নাইটস", "কত রাতের জন্য?", "How long will you stay?",
         ("A double room? For how many nights?", "দুজনের ঘর? কত রাতের জন্য?", "A room for two? How long will you stay?"))
L.phrase("with breakfast", "উইথ ব্রেকফাস্ট", "নাশতাসহ", "the morning meal is in the price",
         ("The price is 3,800 taka with breakfast.", "দাম ৩,৮০০ টাকা, নাশতাসহ।", "The morning meal is in the price of 3,800 taka."))
L.listen("শুনুন: বুকিং কোন তারিখের জন্য?", "Listen: which date is the booking for?",
         "Hello. I'd like to book a double room for the fourteenth of January. Sorry, the fifteenth.",
         ["14 January", "15 January", "50 January"], 1, "Sorry, the fifteenth — সংশোধনের পরে ১৫ জানুয়ারি।", "Sorry, the fifteenth — after the correction.")
L.listen("শুনুন: রাতপ্রতি দাম কত?", "Listen: how much is it a night?", "It's 3,800 taka a night, with breakfast. Can I take your name?",
         ["3,080 taka", "3,800 taka", "8,300 taka"], 1, "3,800 taka a night।", "3,800 taka a night.")
L.listen("শুনুন: ফোন নম্বরের মাঝের অংশ কী?", "Listen: what is in the middle of the phone number?",
         "It's oh one eight one nine, double four, seven two six three.", ["44", "4", "40"], 0, "double four = ৪৪।", "double four = 44.")

# ------------------------------------------------------------------ writing
L = U.lesson(
    "writing", "লেখা: ফর্ম পূরণ ও নিশ্চিতকরণের ই-মেইল", "Writing: a form and a confirmation email",
    task=("উপরের ফোনালাপ থেকে বুকিং ফর্মের তথ্য দিয়ে গেস্ট হাউসকে একটা ছোট ই-মেইল লিখুন (প্রায় ৬০ শব্দ): নাম ও বানান, তারিখ, কত রাত, ঘরের ধরন, "
          "ফোন নম্বর, আর দুটো পরোক্ষ প্রশ্ন (Could you tell me …? / I'd like to know …)।",
          "Using the information from the phone call above, write a short email to the guest house (about 60 words): name and spelling, "
          "date, number of nights, type of room, phone number, and two indirect questions (Could you tell me …? / I'd like to know …)."),
    min_words=60,
    checks=[(["dear", "hello"], "সম্বোধন", "Greeting"),
            (["talukder", "my name is"], "নাম", "Name"),
            (["15 january", "fifteenth of january", "january 15"], "তারিখ", "Date"),
            (["three nights", "3 nights"], "কত রাত", "Number of nights"),
            (["could you tell me", "i'd like to know", "i would like to know", "do you know"], "পরোক্ষ প্রশ্ন", "An indirect question")],
    model=("Dear Sir or Madam,\nI would like to confirm my booking of a double room for three nights from 15 January. My name is Nasrin "
           "Talukder (T-A-L-U-K-D-E-R), and my phone number is 01819447263. Could you tell me if you can arrange a car from Srimangal "
           "station? I'd also like to know what time breakfast is served.\nBest regards,\nNasrin Talukder",
           "জনাব/জনাবা,\nআমি ১৫ জানুয়ারি থেকে তিন রাতের জন্য একটা দুজনের ঘরের বুকিং নিশ্চিত করতে চাই। আমার নাম নাসরিন তালুকদার (T-A-L-U-K-D-E-R), "
           "ফোন নম্বর 01819447263। শ্রীমঙ্গল স্টেশন থেকে গাড়ির ব্যবস্থা করা যাবে কিনা বলবেন? নাশতা কয়টায় দেওয়া হয়, তাও জানতে চাই।\n"
           "শুভেচ্ছা,\nনাসরিন তালুকদার",
           "Nasrin confirms a double room for three nights from 15 January, gives her name, spelling and phone number, and asks politely "
           "about a car from the station and the breakfast time."),
    ai_feedback={"kind": "writing", "task": "t1"})
L.sentence("I would like to confirm my booking.", "আই উড লাইক টু কনফার্ম মাই বুকিং", "আমি আমার বুকিং নিশ্চিত করতে চাই।",
           "I want to make my room arrangement definite.",
           ("Dear Sir or Madam, I would like to confirm my booking.", "জনাব/জনাবা, আমি আমার বুকিং নিশ্চিত করতে চাই।",
            "To the reader: I want to make my room arrangement definite."), forms=["definite"])
L.phrase("Best regards,", "বেস্ট রিগার্ডস", "শুভেচ্ছা, (আনুষ্ঠানিক ই-মেইলের শেষে)", "a polite way to end a formal email",
         ("Thank you for your help. Best regards, Nasrin.", "সাহায্যের জন্য ধন্যবাদ। শুভেচ্ছা, নাসরিন।", "Thanks for helping. With good wishes, Nasrin."),
         forms=["regards", "wishes", "nasrin"])

# ------------------------------------------------------------------ speaking
L = U.lesson(
    "speaking", "বলা: ফোনে তথ্য দেওয়া ও নেওয়া", "Speaking: giving and asking for details on the phone",
    task=("জোরে বলুন (আপনি ফোন করছেন): একটা ভাষা কোর্স বা হোটেল বুক করুন — নাম বলে বানান করুন, ফোন নম্বর ইংরেজি নিয়মে বলুন (double, oh), তারিখ বলুন "
          "(the … of …), আর দুটো পরোক্ষ প্রশ্ন করুন। একবার নিজের ভুল সংশোধন করুন (Sorry, it's …)।",
          "Say aloud (you are calling): book a language course or a hotel — say and spell your name, say your phone number the English way "
          "(double, oh), give a date (the … of …) and ask two indirect questions. Correct yourself once (Sorry, it's …)."),
    checks=[(["my name is", "my surname is"], "নাম বলেছেন", "You gave your name"),
            (["double", "oh one", "zero one"], "ইংরেজি নিয়মে নম্বর", "A phone number the English way"),
            (["the first of", "the second of", "the fifth of", "the tenth of", "the fifteenth of", "the twentieth of", " of january", " of march", " of april"],
             "তারিখ (the … of …)", "A date (the … of …)"),
            (["could you tell me", "do you know", "i'd like to know"], "পরোক্ষ প্রশ্ন", "An indirect question"),
            (["sorry, it's", "sorry, i mean", "no, sorry"], "নিজের সংশোধন", "A self-correction")],
    model=("Hello, I'd like to book a place on your English course. My name is Rakib Hasan, that's H-A-S-A-N. My number is oh one seven "
           "one one, double three, five eight two nine. I'd like to start on the tenth of March. Sorry, it's the twelfth of March. Could "
           "you tell me how much the course is? And do you know if there is an evening class?",
           "হ্যালো, আপনাদের ইংরেজি কোর্সে একটা আসন বুক করতে চাই। আমার নাম রাকিব হাসান, বানান H-A-S-A-N। আমার নম্বর ০১৭১১৩৩৫৮২৯। আমি ১০ মার্চ শুরু করতে চাই। "
           "দুঃখিত, ১২ মার্চ। কোর্সের দাম কত বলবেন? আর সন্ধ্যার ক্লাস আছে কিনা জানেন?",
           "Rakib books an English course: spells his name, gives his number with 'double', corrects the date to 12 March and asks two "
           "polite questions about the price and an evening class."),
    ai_feedback={"kind": "speaking", "part": "p1"})
L.sentence("Sorry, it's the twelfth of March.", "সরি, ইটস দ্য টুয়েলফথ অফ মার্চ", "দুঃখিত, আসলে ১২ মার্চ।", "A correction: the date is 12 March.",
           ("I'd like to start on the tenth. Sorry, it's the twelfth of March.", "আমি ১০ তারিখে শুরু করতে চাই। দুঃখিত, আসলে ১২ মার্চ।",
            "I want to start on the 10th; a correction: the date is 12 March."))
L.sentence("Do you know if there is an evening class?", "ডু ইউ নো ইফ দেয়ার ইজ অ্যান ইভনিং ক্লাস", "সন্ধ্যার কোনো ক্লাস আছে কিনা জানেন?",
           "Is there a class after work, please?",
           ("I work in the day. Do you know if there is an evening class?", "আমি দিনে কাজ করি। সন্ধ্যার কোনো ক্লাস আছে কিনা জানেন?",
            "My job is in the day. Is there a class after work, please?"))

# ------------------------------------------------------------------ unit test
T = U.test
T.mcq("vocab", "'deposit' মানে কী?", "What does 'deposit' mean?", ["জামানত / money you pay first", "মোট / the total", "ছাড় / a discount"], 0,
      "deposit = আগে দেওয়া কিছু টাকা।", "deposit = part of the price you pay first.")
T.mcq("vocab", "'double seven' কোন সংখ্যা?", "Which number is 'double seven'?", ["7", "77", "14"], 1, "double seven = ৭৭।", "double seven = 77.")
T.mcq("vocab", "যিনি ফোন ধরেন ও অতিথিকে সাহায্য করেন …", "The person who answers the phone and helps guests is the …",
      ["receptionist", "examiner", "candidate"], 0, "receptionist = অভ্যর্থনাকারী।", "receptionist.")
T.gap("grammar", "শূন্যস্থানে ঠিক শব্দ লিখুন।", "Fill in the gap.", "Could you tell me ___ the bus is late?", ["if", "whether"],
      "হ্যাঁ/না → if।", "Yes/no → if.")
T.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["Do you know where is the bank?", "Do you know where the bank is?", "Do you know where does the bank?"], 1,
      "কর্তা আগে: the bank is।", "Subject first: the bank is.")
T.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["Could you tell me what time the class starts?", "Could you tell me what time does the class start?",
      "Could you tell me what time starts the class?"], 0, "does উঠে যায়: the class starts।", "No does: the class starts.")
T.gap("grammar", "বাক্যটা পরোক্ষ করুন।", "Make it indirect.", "Where is the station? Could you tell me where the station ___?", ["is"],
      "কর্তা + ক্রিয়া: the station is।", "Subject + verb: the station is.")
T.listen("শুনুন: পদবির বানান কী?", "Listen: how is the surname spelt?", "My surname is Mollah. That's M-O-L-L-A-H.",
         ["MOLAH", "MOLLAH", "MULLAH"], 1, "M-O-L-L-A-H।", "M-O-L-L-A-H.")
T.listen("শুনুন: কত শতাংশ ছাড়?", "Listen: what is the discount?", "Students get fifteen percent off, not fifty.",
         ["15 percent", "50 percent", "5 percent"], 0, "fifteen percent, not fifty।", "fifteen percent, not fifty.")
T.listen("শুনুন: ক্লাস কবে শুরু?", "Listen: when does the course start?", "The course starts on the third of May. Sorry, the fourth of May.",
         ["3 May", "4 May", "4 March"], 1, "সংশোধনের পরে: the fourth of May।", "After the correction: the fourth of May.")
T.tf("reading", "পড়ুন: 'Write NO MORE THAN TWO WORDS AND/OR A NUMBER.' — \"near the old bridge\" গ্রহণযোগ্য।",
     "Read: 'Write NO MORE THAN TWO WORDS AND/OR A NUMBER.' — \"near the old bridge\" is acceptable.", False,
     "চার শব্দ — দুইয়ের বেশি।", "Four words — more than two.")
T.mcq("reading", "পড়ুন: 'Room: 3,200 taka a night. Deposit: 1,000 taka.' — ২ রাতের মোট ভাড়া কত?",
      "Read: 'Room: 3,200 taka a night. Deposit: 1,000 taka.' — What is the room price for 2 nights?", ["3,200 taka", "6,400 taka", "7,400 taka"], 1,
      "3,200 × 2 = 6,400 টাকা (জামানত মোট ভাড়ার অংশ)।", "3,200 × 2 = 6,400 taka (the deposit is part of it).")
T.type("writing", "ইংরেজিতে লিখুন: 'আপনার পদবিটা বানান করে বলবেন?'", "Write in English: 'Will you say the letters of your family name?' (start with Could you)",
       ["Could you spell your surname, please?", "Could you spell your surname please?", "Could you spell your surname?"],
       "Could you spell your surname, please?", "Could you spell your surname, please?")
T.order("writing", "শব্দ সাজিয়ে প্রশ্ন বানান।", "Put the words in order to make a question.",
        ["Do", "you", "know", "what", "time", "it", "opens?"], "Do you know + what time + কর্তা + ক্রিয়া।", "Do you know + what time + subject + verb.")

if __name__ == "__main__":
    U.save()
