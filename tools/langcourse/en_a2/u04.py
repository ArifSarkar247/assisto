from enlib import Unit

U = Unit(4, "ভ্রমণের পরিকল্পনা: টিকিট, স্টেশন ও ছুটি", "Travel plans: tickets, stations and holidays",
         "ছুটি বা ভ্রমণের পরিকল্পনা বলতে পারবেন (going to); ঠিক করা আয়োজনের কথা বলতে পারবেন (I'm leaving on Friday); "
         "স্টেশন, লঞ্চঘাট বা এয়ারপোর্টে টিকিট কিনতে ও সময়, প্ল্যাটফর্ম, আসন নিয়ে সহজ প্রশ্ন করতে পারবেন।",
         "Talk about holiday and travel plans (going to); talk about fixed arrangements (I'm leaving on Friday); buy a ticket at "
         "a station, a launch terminal or an airport and ask simple questions about times, platforms and seats.")

# ------------------------------------------------------------------ vocab 1: stations and tickets
L = U.lesson("vocab", "শব্দ: স্টেশন, লঞ্চ ও এয়ারপোর্ট", "Words: stations, launches and airports",
             intro=("বাংলাদেশে দূরের পথে মানুষ বাস, ট্রেন, লঞ্চ আর বিমানে যায়। টিকিট কাটা, আসন ও প্ল্যাটফর্মের শব্দগুলো শিখুন।",
                    "In Bangladesh people travel far by bus, train, launch and plane. Learn the words for tickets, seats and platforms."))
L.noun("platform", "প্ল্যাটফর্ম", "প্ল্যাটফর্ম", "the place in a station where you get on a train",
       ("The train leaves from platform three.", "ট্রেনটা তিন নম্বর প্ল্যাটফর্ম থেকে ছাড়বে।", "You get on the train at number three."),
       plural="platforms")
L.noun("seat", "সিট", "আসন, সিট", "a place where you sit on a bus, a train or a plane",
       ("My seat is next to the window.", "আমার সিট জানালার পাশে।", "I sit close to the window."), plural="seats")
L.noun("passenger", "প্যাসেঞ্জার", "যাত্রী", "a person who travels on a bus, a train, a boat or a plane",
       ("The launch had many passengers.", "লঞ্চে অনেক যাত্রী ছিল।", "Lots of people travelled on the launch."), plural="passengers")
L.noun("luggage", "লাগেজ", "মালপত্র, ব্যাগ-বাক্স", "the bags you take when you travel",
       ("Your luggage is under the seat.", "আপনার মালপত্র সিটের নিচে।", "Your bags are below where you sit."),
       plural="-")
L.noun("launch", "লঞ্চ", "লঞ্চ (নদীপথের বড় যাত্রীবাহী নৌকা)", "a big river boat for passengers, common in Bangladesh",
       ("We took the night launch to Barishal.", "আমরা রাতের লঞ্চে বরিশাল গিয়েছিলাম।", "We travelled to Barishal on the river boat at night."),
       plural="launches")
L.noun("airport", "এয়ারপোর্ট", "বিমানবন্দর", "a place where planes arrive and leave",
       ("The airport is in the north of Dhaka.", "বিমানবন্দর ঢাকার উত্তরে।", "Planes come and go from the top part of Dhaka."),
       plural="airports")
L.noun("flight", "ফ্লাইট", "ফ্লাইট, বিমানযাত্রা", "a trip on a plane",
       ("My flight to Chattogram is at nine.", "আমার চট্টগ্রামের ফ্লাইট নয়টায়।", "My plane to Chattogram goes at nine."), plural="flights")
L.noun("plane", "প্লেন", "বিমান, উড়োজাহাজ", "a machine with wings that flies in the sky",
       ("The plane arrived on time.", "বিমানটা ঠিক সময়ে পৌঁছেছিল।", "The flying machine got here at the right time."), plural="planes")
L.verb("book a ticket", "বুক আ টিকিট", "আগে থেকে টিকিট বুক করা (book a room = রুম বুক করা)", "to pay for a ticket or a room before you go",
       ("I booked two tickets for the train online.", "আমি অনলাইনে দুটো ট্রেনের টিকিট বুক করেছিলাম।",
        "I got two railway tickets on the internet before the trip."), s3="books a ticket", ing="booking a ticket", past="booked a ticket", forms=["book", "booked"])
L.verb("cancel", "ক্যানসেল", "বাতিল করা", "to say that a planned thing will stop happening",
       ("They cancelled the flight because of the storm.", "ঝড়ের কারণে তারা ফ্লাইট বাতিল করেছিল।",
        "Because of the storm, the plane trip was stopped."), s3="cancels", ing="cancelling", past="cancelled")
L.noun("delay", "ডিলে", "দেরি, বিলম্ব", "a time when something is later than planned",
       ("There is a delay of one hour.", "এক ঘণ্টা দেরি হচ্ছে।", "Everything is sixty minutes late."), plural="delays")
L.noun("counter", "কাউন্টার", "কাউন্টার (টিকিট বিক্রির জায়গা)", "a place in a station or a shop where you buy or ask",
       ("Buy your ticket at counter two.", "দুই নম্বর কাউন্টার থেকে টিকিট কিনুন।", "Pay for your ticket at window number two."),
       plural="counters")
L.noun("timetable", "টাইমটেবল", "সময়সূচি", "a list of the times when buses or trains leave and arrive",
       ("I checked the train timetable on my phone.", "আমি ফোনে ট্রেনের সময়সূচি দেখেছিলাম।",
        "I looked at the train times on my phone."), plural="timetables")

# ------------------------------------------------------------------ vocab 2: plans and the future
L = U.lesson("vocab", "শব্দ: পরিকল্পনা ও সামনের সময়", "Words: plans and the future",
             intro=("ভবিষ্যতের পরিকল্পনা বলতে সময়ের শব্দ লাগে: tomorrow, next week, tonight, soon। এগুলো বাক্যের শুরুতে বা শেষে বসে।",
                    "To talk about plans you need time words: tomorrow, next week, tonight, soon. They go at the start or the end."))
L.word("adv", "tomorrow", "টুমরো", "আগামীকাল", "the day after today",
       ("I'm going to visit my uncle tomorrow.", "আমি আগামীকাল চাচার বাসায় যাব।", "My plan is to see my uncle the day after today."))
L.phrase("next week", "নেক্সট উইক", "আগামী সপ্তাহে", "in the seven days after this week",
         ("We're going to travel to Khulna next week.", "আমরা আগামী সপ্তাহে খুলনা যাব।", "Our trip to Khulna is in the seven days after this week."))
L.word("adv", "tonight", "টুনাইট", "আজ রাতে", "this evening or night",
       ("The launch leaves tonight at nine.", "লঞ্চ আজ রাত নয়টায় ছাড়বে।", "The river boat goes this evening at nine."))
L.word("adv", "soon", "সুন", "শিগগির, অল্প সময় পরে", "in a short time from now",
       ("The train is coming soon.", "ট্রেন শিগগির আসছে।", "The train will be here in a short time."))
L.noun("passport", "পাসপোর্ট", "পাসপোর্ট", "a small book that you need to travel to another country",
       ("You need a passport to travel to India.", "ভারতে যেতে পাসপোর্ট লাগে।", "To go to India you must have this travel book."),
       plural="passports")
L.noun("visa", "ভিসা", "ভিসা", "a paper or stamp that lets you enter another country",
       ("My brother got a visa for India.", "আমার ভাই ভারতের ভিসা পেয়েছে।", "My brother can now enter India."), plural="visas")
L.verb("hope", "হোপ", "আশা করা", "to want something to happen",
       ("I hope the weather is good tomorrow.", "আশা করি আগামীকাল আবহাওয়া ভালো থাকবে।", "I want nice weather the day after today."),
       s3="hopes", ing="hoping", past="hoped")
L.noun("guest house", "গেস্ট হাউস", "গেস্ট হাউস (ছোট থাকার জায়গা)", "a small, cheap hotel, often in a house",
       ("We're going to stay at a guest house in Sylhet.", "আমরা সিলেটে একটা গেস্ট হাউসে থাকব।",
        "Our plan is to sleep at a small, cheap hotel in Sylhet."), plural="guest houses")
L.noun("view", "ভিউ", "দৃশ্য", "what you can see from a place",
       ("The room has a view of the sea.", "রুম থেকে সমুদ্রের দৃশ্য দেখা যায়।", "From the room you can see the sea."), plural="views")
L.noun("sunrise", "সানরাইজ", "সূর্যোদয়", "the time in the morning when the sun comes up",
       ("We're going to watch the sunrise from the hill.", "আমরা পাহাড় থেকে সূর্যোদয় দেখব।",
        "Our plan is to see the sun come up from the hill."), plural="sunrises")
L.noun("sunset", "সানসেট", "সূর্যাস্ত", "the time in the evening when the sun goes down",
       ("The sunset at the beach was beautiful.", "সৈকতে সূর্যাস্তটা সুন্দর ছিল।", "The sun went down in a lovely way at the beach."),
       plural="sunsets")
L.noun("tourist", "ট্যুরিস্ট", "পর্যটক", "a person who travels to a place for a holiday",
       ("Many tourists visit Cox's Bazar in winter.", "শীতে অনেক পর্যটক কক্সবাজারে যান।",
        "Lots of holiday visitors go to Cox's Bazar in the cold season."), plural="tourists")

# ------------------------------------------------------------------ phrases
L = U.lesson("phrases", "বাক্যাংশ: টিকিট কেনা ও পরিকল্পনা", "Phrases: buying tickets and making plans")
L.phrase("A ticket to Sylhet, please.", "আ টিকিট টু সিলেট, প্লিজ", "সিলেটের একটা টিকিট দিন, দয়া করে।", "I want to buy one ticket for Sylhet.",
         ("Good morning. A ticket to Sylhet, please.", "শুভ সকাল। সিলেটের একটা টিকিট দিন।", "Good morning. I want to buy one ticket for Sylhet."))
L.phrase("one way or return?", "ওয়ান ওয়ে অর রিটার্ন", "শুধু যাওয়া, নাকি যাওয়া-আসা?", "Do you want to go only, or go and come back?",
         ("A ticket to Khulna. One way or return?", "খুলনার টিকিট। শুধু যাওয়া, নাকি যাওয়া-আসা?",
          "A ticket for Khulna. Do you want to go only, or go and come back?"))
L.phrase("What time does it leave?", "হোয়াট টাইম ডাজ ইট লিভ", "এটা কয়টায় ছাড়ে?", "When does it start the trip?",
         ("The Chattogram bus. What time does it leave?", "চট্টগ্রামের বাস। এটা কয়টায় ছাড়ে?", "The bus for Chattogram. When does it start the trip?"))
L.phrase("Which platform is it?", "হুইচ প্ল্যাটফর্ম ইজ ইট", "কোন প্ল্যাটফর্মে?", "At which number do I get on the train?",
         ("Excuse me, the Sylhet train. Which platform is it?", "শুনছেন, সিলেটের ট্রেন। কোন প্ল্যাটফর্মে?",
          "Sorry, the train to Sylhet. At which number do I get on?"))
L.phrase("Is this seat free?", "ইজ দিস সিট ফ্রি", "এই সিটটা কি খালি?", "Can I sit here? Is anyone using it?",
         ("Excuse me, is this seat free?", "শুনছেন, এই সিটটা কি খালি?", "Sorry, can I sit here? Is anyone using it?"))
L.phrase("I'm going to …", "আইম গোয়িং টু", "আমি … করব (পরিকল্পনা আছে)", "my plan is to …",
         ("I'm going to visit Cox's Bazar in January.", "জানুয়ারিতে আমি কক্সবাজারে যাব।", "My plan is to see Cox's Bazar in January."))
L.phrase("Have a good trip!", "হ্যাভ আ গুড ট্রিপ", "ভালোভাবে যান! / শুভ যাত্রা!", "I hope your travel goes well!",
         ("You're leaving tonight? Have a good trip!", "আজ রাতে যাচ্ছ? শুভ যাত্রা!", "You go this evening? I hope your travel goes well!"))
L.phrase("What are you doing this weekend?", "হোয়াট আর ইউ ডুয়িং দিস উইকেন্ড", "এই সপ্তাহান্তে কী করছ?",
         "What are your plans for these days off?",
         ("Hi Mitu! What are you doing this weekend?", "হাই মিতু! এই সপ্তাহান্তে কী করছ?", "Hi Mitu! What are your plans for these days off?"))

# ------------------------------------------------------------------ sentences
L = U.lesson("sentences", "বাক্য: আমার ভ্রমণের পরিকল্পনা", "Sentences: my travel plans")
L.sentence("We're going to visit Sylhet next month.", "উইআর গোয়িং টু ভিজিট সিলেট নেক্সট মান্থ", "আমরা আগামী মাসে সিলেট যাব।",
           "Our plan is a trip to Sylhet in the month after this one.",
           ("We're going to visit Sylhet next month with our children.", "আমরা আগামী মাসে বাচ্চাদের নিয়ে সিলেট যাব।",
            "Our plan is a trip to Sylhet with the kids in the month after this one."))
L.sentence("I'm leaving on Friday morning.", "আইম লিভিং অন ফ্রাইডে মর্নিং", "আমি শুক্রবার সকালে রওনা দিচ্ছি।",
           "My trip starts early on Friday; it is all arranged.",
           ("I'm leaving on Friday morning by train.", "আমি শুক্রবার সকালে ট্রেনে রওনা দিচ্ছি।",
            "My railway trip starts early on Friday; it is all arranged."))
L.sentence("She's going to stay with her cousin.", "শিজ গোয়িং টু স্টে উইথ হার কাজিন", "সে তার কাজিনের বাসায় থাকবে।",
           "Her plan is to sleep at her cousin's home.",
           ("In Rajshahi she's going to stay with her cousin.", "রাজশাহীতে সে তার কাজিনের বাসায় থাকবে।",
            "In Rajshahi her plan is to sleep at her cousin's home."))
L.sentence("They aren't going to take the bus.", "দে আরন্ট গোয়িং টু টেক দ্য বাস", "তারা বাসে যাবে না।",
           "The bus is not part of their plan.",
           ("They aren't going to take the bus, because it is slow.", "তারা বাসে যাবে না, কারণ বাস ধীরে চলে।",
            "The bus is not in their plan, because it is slow."))
L.sentence("Are you going to book a hotel?", "আর ইউ গোয়িং টু বুক আ হোটেল", "তুমি কি হোটেল বুক করবে?",
           "Is a hotel room part of your plan?",
           ("Are you going to book a hotel near the beach?", "তুমি কি সৈকতের কাছে হোটেল বুক করবে?",
            "Is a hotel room close to the beach part of your plan?"))
L.sentence("The flight is delayed.", "দ্য ফ্লাইট ইজ ডিলেইড", "ফ্লাইট দেরিতে ছাড়বে।", "The plane will go later than planned.",
           ("The flight is delayed by two hours.", "ফ্লাইট দুই ঘণ্টা দেরিতে ছাড়বে।", "The plane will go two hours later than planned."))

# ------------------------------------------------------------------ grammar
L = U.lesson(
    "grammar", "ব্যাকরণ: ভবিষ্যতের পরিকল্পনা — going to ও ঠিক করা আয়োজন", "Grammar: future plans — going to and arrangements",
    explain=(
        "১) আগে থেকে ঠিক করা পরিকল্পনা: am/is/are + going to + ক্রিয়ার মূল রূপ। I'm going to visit Sylhet. She's going to buy a ticket। "
        "বাংলায় শুধু 'যাব, কিনব' — ইংরেজিতে be (am/is/are) বাদ দেবেন না: 'I going to visit' ভুল।\n"
        "২) না-বাচক: I'm not going to …, He isn't going to …, They aren't going to …।\n"
        "৩) প্রশ্ন: Are you going to …? Is she going to …? What are you going to do?\n"
        "৪) টিকিট কাটা, দিন-সময় ঠিক করা আয়োজনের জন্য present continuous-ও চলে: I'm leaving on Friday. We're meeting at six।\n"
        "৫) সময়ের শব্দ: tomorrow, tonight, next week, next month, this weekend, soon, on Friday।\n"
        "৬) সাধারণ ভুল: 'I am go to Sylhet tomorrow' (ঠিক: I'm going to Sylhet tomorrow / I'm going to go to Sylhet), "
        "'She going to buy' (ঠিক: She's going to buy), 'I'm going to visited' (ঠিক: visit)।\n"
        "৭) মনে রাখার সহজ উপায়: পরিকল্পনা আগে থেকেই মাথায় থাকলে going to, আর টিকিট কাটা বা দিন-সময় পাকা করা থাকলে -ing রূপ। "
        "দুটোই সামনের দিনের কথা বলে; হঠাৎ নেওয়া সিদ্ধান্তের জন্য পরে আমরা will শিখব (ইউনিট ৭)।",
        "1) Plans made before: am/is/are + going to + base form. I'm going to visit Sylhet. She's going to buy a ticket. Bangla "
        "just says 'jabo, kinbo' — in English do not drop be (am/is/are): 'I going to visit' is wrong.\n"
        "2) Negative: I'm not going to …, He isn't going to …, They aren't going to ….\n"
        "3) Questions: Are you going to …? Is she going to …? What are you going to do?\n"
        "4) For arrangements with a fixed day and time (tickets bought) we also use the present continuous: I'm leaving on "
        "Friday. We're meeting at six.\n"
        "5) Time words: tomorrow, tonight, next week, next month, this weekend, soon, on Friday.\n"
        "6) Common mistakes: 'I am go to Sylhet tomorrow' (right: I'm going to Sylhet tomorrow / I'm going to go to Sylhet), "
        "'She going to buy' (right: She's going to buy), 'I'm going to visited' (right: visit).\n"
        "7) An easy way to remember: a plan already in your head → going to; a ticket bought or a day and time fixed → the -ing "
        "form. Both talk about the future; for quick decisions we learn will later (unit 7)."),
    table=[["plan", "am/is/are + going to + base", "I'm going to visit Sylhet. Are you going to book?"],
           ["negative", "not going to", "She isn't going to come. They aren't going to take the bus."],
           ["arrangement", "am/is/are + -ing + time", "I'm leaving on Friday. We're meeting at six."]])
L.phrase("I'm going to · she's going to", "আইম গোয়িং টু · শিজ গোয়িং টু", "পরিকল্পনা: am/is/are + going to + মূল রূপ (করব, করবে)",
         "a plan: am, is or are + going to + the base form",
         ("She's going to buy a new phone.", "সে একটা নতুন ফোন কিনবে।", "Her plan is to get a new phone."))
L.phrase("I'm not going to · they aren't going to", "আইম নট গোয়িং টু · দে আরন্ট গোয়িং টু", "না-বাচক পরিকল্পনা: করব না, করবে না",
         "a negative plan: not going to",
         ("I'm not going to watch TV tonight.", "আজ রাতে আমি টিভি দেখব না।", "Watching TV is not in my plan this evening."))
L.phrase("Are you going to …?", "আর ইউ গোয়িং টু", "তুমি কি … করবে? (পরিকল্পনার প্রশ্ন)", "a question about someone's plan: Are you going to …?",
         ("Are you going to travel by launch?", "তুমি কি লঞ্চে যাবে?", "Is the river boat part of your plan?"))
L.phrase("I'm leaving on Friday.", "আইম লিভিং অন ফ্রাইডে", "আমি শুক্রবার রওনা দিচ্ছি (ঠিক করা আয়োজন)।",
         "My trip starts on Friday; the ticket is bought.",
         ("I'm leaving on Friday and coming back on Monday.", "আমি শুক্রবার রওনা দিয়ে সোমবার ফিরছি।",
          "My trip starts on Friday and ends on Monday; it is all arranged."))
L.gap("grammar", "শূন্যস্থানে am, is বা are লিখুন।", "Write am, is or are.", "We ___ going to visit our grandparents.", ["are"],
      "we → are going to।", "we → are going to.")
L.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["I going to book a hotel.", "I'm going to book a hotel.", "I'm going to booked a hotel."], 1,
      "am + going to + মূল রূপ book।", "am + going to + base form book.")
L.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["She isn't going to come.", "She not going to come.", "She isn't go to come."], 0,
      "না-বাচক: isn't going to + মূল রূপ।", "Negative: isn't going to + base form.")
L.order("grammar", "শব্দ সাজিয়ে প্রশ্ন বানান।", "Put the words in order to make a question.",
        ["What", "are", "you", "going", "to", "do?"], "প্রশ্নবোধক শব্দ + are + you + going to + মূল রূপ।",
        "Question word + are + you + going to + base form.")

# ------------------------------------------------------------------ reading
L = U.lesson(
    "reading", "পড়া: সুন্দরবন ভ্রমণের পরিকল্পনা", "Reading: a plan for a trip to the Sundarbans",
    text=("Hi Arif,\nGreat news! Our office is going to take a trip to the Sundarbans next month. We're leaving Dhaka on "
          "Thursday, 12 February, by night bus to Khulna. On Friday morning we're going to get on a tourist boat, and we're "
          "going to sleep on the boat for two nights. The guide says we're going to see deer, monkeys and lots of birds. "
          "Maybe we're going to see a tiger, but I don't think so! I'm not going to take my laptop, because there is no "
          "internet on the river. We're coming back on Sunday night. Do you want to come? The price is 9,500 taka. Please "
          "book before 1 February.\nBest wishes,\nSohel",
          "হাই আরিফ,\nদারুণ খবর! আমাদের অফিস আগামী মাসে সুন্দরবনে বেড়াতে যাচ্ছে। আমরা বৃহস্পতিবার, ১২ ফেব্রুয়ারি রাতের বাসে ঢাকা থেকে খুলনা "
          "রওনা দিচ্ছি। শুক্রবার সকালে একটা পর্যটক নৌকায় উঠব, আর দুই রাত নৌকাতেই ঘুমাব। গাইড বলেছেন আমরা হরিণ, বানর আর অনেক পাখি দেখব। "
          "হয়তো বাঘও দেখব, তবে আমার তা মনে হয় না! আমি ল্যাপটপ নেব না, কারণ নদীতে ইন্টারনেট নেই। আমরা রবিবার রাতে ফিরছি। তুমি কি আসতে চাও? "
          "দাম ৯,৫০০ টাকা। দয়া করে ১ ফেব্রুয়ারির আগে বুক করো।\nশুভেচ্ছা,\nসোহেল",
          "Sohel invites Arif on an office trip to the Sundarbans: a night bus to Khulna on Thursday 12 February, two nights on a "
          "tourist boat, animals and birds, back on Sunday night. It costs 9,500 taka; book before 1 February."))
L.noun("guide", "গাইড", "গাইড, পথপ্রদর্শক", "a person who shows tourists a place",
       ("Our guide told us about the old buildings.", "আমাদের গাইড পুরোনো ভবনগুলোর কথা বলেছিলেন।",
        "The man who showed us the place talked about the old buildings."), plural="guides")
L.noun("bird", "বার্ড", "পাখি", "an animal with wings and feathers that can fly",
       ("We saw a lot of birds near the lake.", "আমরা লেকের কাছে অনেক পাখি দেখেছিলাম।", "There were many flying animals close to the lake."),
       plural="birds")
L.word("adv", "maybe", "মেইবি", "হয়তো", "possibly; perhaps it will happen",
       ("Maybe we're going to see a lot of birds.", "হয়তো আমরা অনেক পাখি দেখব।", "Possibly there will be many birds in front of us."))
L.noun("animal", "অ্যানিমেল", "প্রাণী, জীবজন্তু", "a living thing such as a cow, a bird or a tiger",
       ("We saw a lot of animals on the trip.", "ভ্রমণে আমরা অনেক প্রাণী দেখেছিলাম।", "There were many creatures in front of us on the trip."),
       plural="animals")
L.tf("reading", "অফিসের দল শুক্রবার রাতে ঢাকা ছাড়বে।", "The office group is leaving Dhaka on Friday night.", False,
     "We're leaving Dhaka on Thursday — বৃহস্পতিবার, শুক্রবার নয়।", "We're leaving Dhaka on Thursday — not Friday.")
L.mcq("reading", "সোহেল ল্যাপটপ নেবে না কেন?", "Why isn't Sohel going to take his laptop?",
      ["It is too heavy.", "There is no internet on the river.", "The guide says no."], 1,
      "because there is no internet on the river।", "because there is no internet on the river.")
L.mcq("reading", "কবের আগে বুক করতে হবে?", "Before which date must people book?", ["12 February", "1 February", "10 February"], 1,
      "Please book before 1 February।", "Please book before 1 February.")

# ------------------------------------------------------------------ listening
L = U.lesson(
    "listening", "শোনা: কমলাপুর স্টেশনের কাউন্টারে", "Listening: at the counter in Kamalapur station",
    script=[
        ("A", "Good morning. Two tickets to Chattogram for tomorrow, please.", "শুভ সকাল। আগামীকালের জন্য চট্টগ্রামের দুটো টিকিট দিন।",
         "Good morning. I want two tickets for Chattogram for the day after today."),
        ("B", "One way or return?", "শুধু যাওয়া, নাকি যাওয়া-আসা?", "Go only, or go and come back?"),
        ("A", "One way. What time does the morning train leave?", "শুধু যাওয়া। সকালের ট্রেন কয়টায় ছাড়ে?", "Go only. When does the early train start?"),
        ("B", "At seven fifteen. It arrives in Chattogram at one o'clock.", "সাতটা পনেরোয়। চট্টগ্রাম পৌঁছায় একটায়।",
         "At 7:15. It gets to Chattogram at 1 pm."),
        ("A", "Fine. Can we have seats next to the window?", "ঠিক আছে। জানালার পাশে সিট পাওয়া যাবে?", "Good. Is it OK to sit close to the window?"),
        ("B", "Yes. That's 1,400 taka for two tickets. Platform four.", "হ্যাঁ। দুটো টিকিট ১,৪০০ টাকা। চার নম্বর প্ল্যাটফর্ম।",
         "Yes. Two tickets cost 1,400 taka. Number four."),
        ("A", "Thank you very much.", "অনেক ধন্যবাদ।", "Thanks a lot."),
    ])
L.phrase("next to the window", "নেক্সট টু দ্য উইন্ডো", "জানালার পাশে", "close to the glass you can see out of",
         ("I like a seat next to the window.", "আমি জানালার পাশের সিট পছন্দ করি।", "I like to sit close to the glass."))
L.phrase("seven fifteen", "সেভেন ফিফটিন", "সাতটা পনেরো (৭:১৫)", "a quarter past seven, 7:15",
         ("The train leaves at seven fifteen.", "ট্রেনটা সাতটা পনেরোয় ছাড়ে।", "The train starts at a quarter past seven."))
L.phrase("Here are your tickets.", "হিয়ার আর ইওর টিকিটস", "এই যে আপনার টিকিট।", "Take your tickets, please.",
         ("Here are your tickets. Platform four.", "এই যে আপনার টিকিট। চার নম্বর প্ল্যাটফর্ম।", "Take your tickets, please. It is number four."))
L.listen("শুনুন: টিকিট কোন দিনের জন্য?", "Listen: which day are the tickets for?",
         "Good morning. Two tickets to Chattogram for tomorrow, please.", ["for today", "for tomorrow", "for next week"], 1,
         "for tomorrow — আগামীকাল।", "for tomorrow.")
L.listen("শুনুন: ট্রেন কয়টায় ছাড়ে?", "Listen: what time does the train leave?",
         "At seven fifteen. It arrives in Chattogram at one o'clock.", ["7:50", "7:15", "1:00"], 1,
         "seven fifteen = ৭:১৫; one o'clock হলো পৌঁছানোর সময়।", "seven fifteen = 7:15; one o'clock is when it arrives.")
L.listen("শুনুন: কোন প্ল্যাটফর্ম?", "Listen: which platform?", "Yes. That's 1,400 taka for two tickets. Platform four.",
         ["platform two", "platform four", "platform fourteen"], 1, "Platform four — চার নম্বর।", "Platform four.")

# ------------------------------------------------------------------ writing
L = U.lesson(
    "writing", "লেখা: ছুটির পরিকল্পনা নিয়ে বন্ধুকে ই-মেইল", "Writing: an email to a friend about your holiday plans",
    task=("বন্ধুকে একটা ই-মেইল লিখুন (প্রায় ৬০ শব্দ): পরের ছুটিতে কোথায় যাবেন (going to), কবে রওনা দিচ্ছেন (I'm leaving on …), "
          "কীভাবে যাবেন, কোথায় থাকবেন, কী করবেন, আর বন্ধুকে আসতে বলুন। শুরুতে সম্বোধন, শেষে বিদায়।",
          "Write an email to a friend (about 60 words): where you are going on your next holiday (going to), when you are leaving "
          "(I'm leaving on …), how you will travel, where you will stay, what you will do, and invite your friend. Start with a "
          "greeting and end with a closing."),
    min_words=60,
    checks=[(["hi ", "hello", "dear"], "সম্বোধন", "Greeting"),
            (["going to"], "going to দিয়ে পরিকল্পনা", "A plan with going to"),
            (["i'm leaving", "we're leaving", "i am leaving", "we are leaving"], "ঠিক করা আয়োজন (I'm leaving …)",
             "An arrangement (I'm leaving …)"),
            (["by bus", "by train", "by launch", "by plane", "by car"], "কীভাবে যাবেন", "How you travel"),
            (["do you want to come", "would you like to come", "can you come", "come with"], "বন্ধুকে আমন্ত্রণ", "You invited your friend")],
    model=("Hi Lipi,\nI have great news! My family is going to visit Cox's Bazar in January. We're leaving on Thursday night by "
           "bus. We're going to stay at a small guest house near the beach. I'm going to swim in the sea and watch the sunset "
           "every evening. My father is going to take us to Inani Beach too. Do you want to come with us?\nLove,\nShila",
           "হাই লিপি,\nদারুণ খবর আছে! আমার পরিবার জানুয়ারিতে কক্সবাজার যাচ্ছে। আমরা বৃহস্পতিবার রাতে বাসে রওনা দিচ্ছি। সৈকতের কাছে একটা "
           "ছোট গেস্ট হাউসে থাকব। আমি সমুদ্রে সাঁতার কাটব আর প্রতি সন্ধ্যায় সূর্যাস্ত দেখব। বাবা আমাদের ইনানী সৈকতেও নিয়ে যাবেন। "
           "তুমি কি আমাদের সাথে আসবে?\nভালোবাসা,\nশিলা",
           "Shila tells Lipi her family is going to Cox's Bazar in January by night bus, will stay at a guest house, swim and "
           "watch sunsets, visit Inani Beach, and invites Lipi."))
L.sentence("We're going to stay near the beach.", "উইআর গোয়িং টু স্টে নিয়ার দ্য বিচ", "আমরা সৈকতের কাছে থাকব।",
           "Our plan is to sleep close to the sea.",
           ("We're going to stay near the beach for four days.", "আমরা চার দিন সৈকতের কাছে থাকব।",
            "Our plan is to sleep close to the sea for four days."))
L.sentence("Do you want to come with us?", "ডু ইউ ওয়ান্ট টু কাম উইথ আস", "তুমি কি আমাদের সাথে আসতে চাও?", "Would you like to join us?",
           ("We're going to Sylhet. Do you want to come with us?", "আমরা সিলেট যাচ্ছি। তুমি কি আমাদের সাথে আসতে চাও?",
            "Our trip is to Sylhet. Would you like to join us?"))

# ------------------------------------------------------------------ speaking
L = U.lesson(
    "speaking", "বলা: এই সপ্তাহান্তে কী করছেন?", "Speaking: what are you doing this weekend?",
    task=("জোরে বলুন: বন্ধুকে জিজ্ঞেস করুন এই সপ্তাহান্তে সে কী করছে, তারপর নিজের তিনটা পরিকল্পনা বলুন (going to), একটা ঠিক করা "
          "আয়োজন বলুন (I'm meeting … at …), আর একটা কাজ যা করবেন না (I'm not going to …)।",
          "Say aloud: ask a friend what they are doing this weekend, then say three plans of your own (going to), one fixed "
          "arrangement (I'm meeting … at …) and one thing you are not going to do (I'm not going to …)."),
    checks=[(["what are you doing", "what are you going to do"], "প্রশ্ন করেছেন", "You asked a question"),
            (["going to"], "going to দিয়ে পরিকল্পনা", "A plan with going to"),
            (["i'm meeting", "i am meeting", "i'm leaving", "i'm visiting", "we're meeting"], "ঠিক করা আয়োজন", "A fixed arrangement"),
            (["not going to"], "না-বাচক পরিকল্পনা", "A negative plan"),
            (["on friday", "on saturday", "tomorrow", "tonight", "this weekend", "at "], "সময় বলেছেন", "You said a time")],
    model=("What are you doing this weekend, Sabbir? On Friday I'm going to visit my grandmother. I'm meeting my cousin at the "
           "bus stop at ten. On Saturday I'm going to clean my room and I'm going to cook dinner. I'm not going to watch TV all day!",
           "সাব্বির, এই সপ্তাহান্তে কী করছ? শুক্রবার আমি নানির বাসায় যাব। দশটায় বাসস্ট্যান্ডে কাজিনের সাথে দেখা করছি। শনিবার আমার "
           "ঘর পরিষ্কার করব আর রাতের খাবার রাঁধব। সারা দিন টিভি দেখব না!",
           "The speaker asks Sabbir about his weekend, then says they will visit their grandmother on Friday, are meeting a cousin "
           "at ten, will clean and cook on Saturday, and will not watch TV all day."))
L.sentence("I'm meeting my cousin at ten.", "আইম মিটিং মাই কাজিন অ্যাট টেন", "দশটায় আমি কাজিনের সাথে দেখা করছি।",
           "My cousin and I have a plan to see each other at ten.",
           ("I'm meeting my cousin at ten at the bus stop.", "দশটায় বাসস্ট্যান্ডে আমি কাজিনের সাথে দেখা করছি।",
            "My cousin and I have a plan to see each other at ten at the bus stop."))
L.sentence("I'm not going to watch TV all day.", "আইম নট গোয়িং টু ওয়াচ টিভি অল ডে", "আমি সারা দিন টিভি দেখব না।",
           "Watching TV for the whole day is not in my plan.",
           ("This weekend I'm not going to watch TV all day.", "এই সপ্তাহান্তে আমি সারা দিন টিভি দেখব না।",
            "This weekend, watching TV for the whole day is not in my plan."))

# ------------------------------------------------------------------ unit test
T = U.test
T.mcq("vocab", "'passenger' মানে কী?", "What does 'passenger' mean?", ["যাত্রী / a person who travels", "চালক / a driver",
      "গাইড / a person who shows a place"], 0, "passenger = যাত্রী।", "passenger = a person who travels.")
T.mcq("vocab", "আগে থেকে টিকিট নেওয়াকে বলে …", "Getting a ticket before you travel is to …", ["cancel", "book", "delay"], 1,
      "book = আগে থেকে বুক করা।", "book = get it before you go.")
T.mcq("vocab", "'sunrise' মানে কী?", "What does 'sunrise' mean?", ["সূর্যাস্ত / when the sun goes down", "সূর্যোদয় / when the sun comes up",
      "দৃশ্য / what you can see"], 1, "sunrise = সূর্যোদয়।", "sunrise = when the sun comes up.")
T.gap("grammar", "শূন্যস্থানে am, is বা are লিখুন।", "Write am, is or are.", "My father ___ going to buy the tickets.", ["is"],
      "my father = he → is।", "my father = he → is.")
T.gap("grammar", "শূন্যস্থানে ঠিক শব্দ লিখুন।", "Fill in the gap.", "I'm going ___ visit my aunt tomorrow.", ["to"],
      "going to + মূল রূপ।", "going to + base form.")
T.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["They going to travel by launch.", "They are going to travel by launch.",
      "They are going to travelled by launch."], 1, "are + going to + মূল রূপ।", "are + going to + base form.")
T.mcq("grammar", "ঠিক করা আয়োজনের জন্য কোনটা ভালো?", "Which is best for a fixed arrangement?",
      ["I leave tomorrow at six maybe.", "I'm leaving tomorrow at six.", "I left tomorrow at six."], 1,
      "আয়োজন: present continuous + সময়।", "Arrangement: present continuous + time.")
T.listen("শুনুন: তারা কোথায় যাচ্ছে?", "Listen: where are they going?", "Next month we're going to visit Rangpur.",
         ["Rajshahi", "Rangpur", "Rangamati"], 1, "we're going to visit Rangpur — রংপুর।", "we're going to visit Rangpur.")
T.listen("শুনুন: ফ্লাইটে কত দেরি?", "Listen: how long is the delay?", "Sorry, the flight to Sylhet is delayed by one hour.",
         ["one hour", "two hours", "ten minutes"], 0, "delayed by one hour — এক ঘণ্টা।", "delayed by one hour.")
T.listen("শুনুন: লঞ্চ কখন ছাড়ে?", "Listen: when does the launch leave?", "The launch to Barishal leaves tonight at eight thirty.",
         ["tonight at 8:30", "tomorrow at 8:30", "tonight at 6:30"], 0, "tonight at eight thirty = আজ রাত ৮:৩০।", "tonight at eight thirty.")
T.tf("reading", "পড়ুন: 'Train 701 to Sylhet: platform 2. Leaves 8:00. Delay: 20 minutes.' — ট্রেনটা দেরিতে ছাড়বে।",
     "Read: 'Train 701 to Sylhet: platform 2. Leaves 8:00. Delay: 20 minutes.' — The train will leave late.", True,
     "Delay: 20 minutes — ২০ মিনিট দেরি।", "Delay: 20 minutes.")
T.mcq("reading", "পড়ুন: 'Tomorrow I'm not going to work. I'm going to the doctor.' — আগামীকাল সে কোথায় যাবে?",
      "Read: 'Tomorrow I'm not going to work. I'm going to the doctor.' — Where is she going tomorrow?",
      ["to work", "to the doctor", "to the airport"], 1, "I'm going to the doctor।", "I'm going to the doctor.")
T.type("writing", "ইংরেজিতে লিখুন: 'আমি আগামী সপ্তাহে সিলেট যাব।' (I'm going to …)",
       "Write in English: 'My plan is a trip to Sylhet next week.' (start with I'm going to)",
       ["I'm going to visit Sylhet next week.", "I'm going to go to Sylhet next week.", "I'm going to travel to Sylhet next week.",
        "I am going to visit Sylhet next week.", "I am going to go to Sylhet next week."],
       "I'm going to + visit/go to + Sylhet + next week।", "I'm going to + visit/go to + Sylhet + next week.")
T.order("writing", "শব্দ সাজিয়ে বাক্য বানান।", "Put the words in order to make a sentence.",
        ["We", "are", "leaving", "on", "Friday."], "কর্তা + are + -ing + সময়।", "Subject + are + -ing + time.")

if __name__ == "__main__":
    U.save()
