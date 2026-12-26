from enlib import Unit

U = Unit(9, "বাসা ভাড়া ও মেরামত: just, already, yet", "Renting a flat and repairs: just, already, yet",
         "টু-লেট বিজ্ঞাপন পড়ে বাসার ভাড়া, অগ্রিম ও বিল বুঝতে পারবেন; বাড়িওয়ালাকে সমস্যা (পানির কল, বিদ্যুৎ, এসি) জানাতে পারবেন; "
         "কোন কাজ এইমাত্র হলো, আগেই হয়ে গেছে বা এখনো হয়নি তা বলতে পারবেন (just, already, yet)।",
         "Read a to-let advert and understand the rent, the advance and the bills; tell a landlord about a problem (a tap, the "
         "electricity, the AC); say what has just happened, what is already done and what is not done yet (just, already, yet).")

# ------------------------------------------------------------------ vocab 1: renting
L = U.lesson("vocab", "শব্দ: বাসা ভাড়া", "Words: renting a flat",
             intro=("ঢাকায় বেশিরভাগ মানুষ ভাড়া বাসায় থাকেন। দেয়ালে 'TO-LET' লেখা দেখলে বুঝবেন বাসা খালি। এই শব্দগুলো বাড়িওয়ালার সাথে কথা বলতে লাগে।",
                    "In Dhaka most people rent their homes. A 'TO-LET' sign on a wall means a flat is free. You need these words to talk "
                    "to a landlord."))
L.noun("landlord", "ল্যান্ডলর্ড", "বাড়িওয়ালা", "the person who owns a flat and gets the rent",
       ("Our landlord lives on the fifth floor.", "আমাদের বাড়িওয়ালা পাঁচতলায় থাকেন।", "The owner of our building has a flat on the fifth floor."),
       plural="landlords")
L.noun("tenant", "টেন্যান্ট", "ভাড়াটে", "a person who pays rent to live in a flat",
       ("The new tenants moved in on Friday.", "নতুন ভাড়াটেরা শুক্রবার উঠেছেন।", "The new family who pay rent came on Friday."),
       plural="tenants")
L.noun("advance", "অ্যাডভান্স", "অগ্রিম ভাড়া", "money you pay before you move in, often two months' rent",
       ("The landlord asks for two months' advance.", "বাড়িওয়ালা দুই মাসের অগ্রিম চান।", "The owner asks for the rent of two months first."),
       plural="-")
L.noun("bill", "বিল", "বিল (বিদ্যুৎ, পানি, গ্যাস)", "a paper that says how much you must pay for a service",
       ("The electricity bill is high this month.", "এ মাসে বিদ্যুৎ বিল বেশি।", "We must pay a lot for power this month."), plural="bills")
L.noun("electricity", "ইলেকট্রিসিটি", "বিদ্যুৎ", "the power that makes lights and fans work",
       ("Is electricity included in the rent?", "ভাড়ার মধ্যে কি বিদ্যুৎ বিল ধরা আছে?", "Do we pay for power inside the rent?"), plural="-")
L.noun("neighbour", "নেইবার", "প্রতিবেশী", "a person who lives near you",
       ("Our neighbours are very kind.", "আমাদের প্রতিবেশীরা খুব ভালো।", "The people who live next to us are very nice."), plural="neighbours")
L.noun("furniture", "ফার্নিচার", "আসবাবপত্র", "tables, chairs, beds and other big things in a home",
       ("The flat comes with some furniture.", "ফ্ল্যাটে কিছু আসবাবপত্র আছে।", "There are some tables, chairs and beds in the flat."), plural="-")
L.noun("sofa", "সোফা", "সোফা", "a long soft seat for two or three people",
       ("We bought a new sofa for the living room.", "আমরা বসার ঘরের জন্য একটা নতুন সোফা কিনেছি।", "We got a new long seat for the living room."),
       plural="sofas")
L.noun("stairs", "স্টেয়ার্স", "সিঁড়ি", "steps that go up and down inside a building",
       ("The lift is broken, so we use the stairs.", "লিফট নষ্ট, তাই আমরা সিঁড়ি ব্যবহার করি।", "The lift is broken, so we walk up the steps."),
       plural="-")
L.noun("parking", "পার্কিং", "গাড়ি রাখার জায়গা", "a place to leave a car or a motorbike",
       ("The building has parking for two cars.", "ভবনে দুটো গাড়ি রাখার জায়গা আছে।", "There is space to leave two cars in the building."),
       plural="-", forms=["cars", "car"])
L.noun("security guard", "সিকিউরিটি গার্ড", "নিরাপত্তারক্ষী, দারোয়ান", "a person whose job is to keep a building safe",
       ("The security guard is at the gate at night.", "রাতে নিরাপত্তারক্ষী গেটে থাকেন।", "At night the man who keeps the building safe sits at the gate."),
       plural="security guards")
L.verb("move in", "মুভ ইন", "নতুন বাসায় ওঠা", "to start living in a new home",
       ("We moved in last week.", "আমরা গত সপ্তাহে নতুন বাসায় উঠেছি।", "We started living in our new home last week."),
       s3="moves in", ing="moving in", past="moved in")
L.adj("included", "ইনক্লুডেড", "অন্তর্ভুক্ত, ধরা আছে", "part of the price",
      ("Water is included in the rent.", "ভাড়ার মধ্যে পানির বিল ধরা আছে।", "The rent pays for the water too."))

# ------------------------------------------------------------------ vocab 2: problems and repairs
L = U.lesson("vocab", "শব্দ: বাসার সমস্যা ও মেরামত", "Words: problems and repairs at home",
             intro=("বাসায় কিছু নষ্ট হলে: The tap is leaking (কল দিয়ে পানি পড়ছে), The AC is broken (এসি নষ্ট)। মেরামতের লোক: plumber, electrician।",
                    "When something goes wrong at home: The tap is leaking, The AC is broken. The people who repair: plumber, electrician."))
L.noun("tap", "ট্যাপ", "পানির কল", "the thing you turn to get water",
       ("The tap in the kitchen is old.", "রান্নাঘরের কলটা পুরোনো।", "The kitchen tap has been there for many years."), plural="taps")
L.verb("leak", "লিক", "চুইয়ে পড়া, ফুটো দিয়ে পড়া", "to let water or gas come out through a small hole",
       ("The roof leaks when it rains.", "বৃষ্টি হলে ছাদ দিয়ে পানি পড়ে।", "Water comes in through the roof in the rain."),
       s3="leaks", ing="leaking", past="leaked")
L.adj("broken", "ব্রোকেন", "ভাঙা, নষ্ট", "out of order because something is wrong with it",
      ("The fan is broken again.", "পাখাটা আবার নষ্ট হয়েছে।", "Something is wrong with the fan again."))
L.verb("repair", "রিপেয়ার", "মেরামত করা", "to make a broken thing work again",
       ("The electrician repaired the light.", "ইলেকট্রিশিয়ান বাতিটা মেরামত করেছেন।", "The electrician made the light work again."),
       s3="repairs", ing="repairing", past="repaired")
L.verb("fix", "ফিক্স", "ঠিক করা", "to repair",
       ("Can you fix my phone?", "আমার ফোনটা ঠিক করে দিতে পারবেন?", "Is it possible for you to repair my phone?"),
       s3="fixes", ing="fixing", past="fixed")
L.noun("plumber", "প্লাম্বার", "প্লাম্বার, কলমিস্ত্রি", "a person who repairs water pipes and taps",
       ("I have called the plumber.", "আমি কলমিস্ত্রিকে ফোন করেছি।", "I have phoned the man who repairs taps."), plural="plumbers")
L.noun("AC", "এসি", "এসি, শীতাতপ যন্ত্র", "a machine that makes a room cool",
       ("The AC makes a lot of noise.", "এসিটা অনেক শব্দ করে।", "The cooling machine is very loud."), plural="ACs")
L.noun("noise", "নয়েজ", "শব্দ, আওয়াজ (বিরক্তিকর)", "a loud or bad sound",
       ("There is a lot of noise from the road.", "রাস্তা থেকে অনেক আওয়াজ আসে।", "The road is very loud."), plural="noises")
L.adj("noisy", "নয়েজি", "শব্দময়, কোলাহলপূর্ণ", "making a lot of noise",
      ("Our street is very noisy at night.", "রাতে আমাদের রাস্তায় খুব আওয়াজ হয়।", "Our road is loud at night."))
L.noun("wall", "ওয়াল", "দেয়াল", "one of the sides of a room or a building",
       ("There is a crack in the wall.", "দেয়ালে একটা ফাটল আছে।", "One side of the room has a crack."), plural="walls", forms=["crack"])
L.verb("paint", "পেইন্ট", "রং করা", "to put colour on a wall or a picture",
       ("The landlord has painted the flat.", "বাড়িওয়ালা ফ্ল্যাটটা রং করেছেন।", "The owner has put new colour on the walls."),
       s3="paints", ing="painting", past="painted")
L.verb("clean up", "ক্লিন আপ", "গুছিয়ে পরিষ্কার করা", "to make a place clean and tidy",
       ("We cleaned up the flat before Eid.", "ঈদের আগে আমরা ফ্ল্যাট গুছিয়ে পরিষ্কার করেছিলাম।", "We made our home clean and tidy before Eid."),
       s3="cleans up", ing="cleaning up", past="cleaned up")
L.noun("news", "নিউজ", "খবর", "new information about something that has happened",
       ("I have good news: I've got a job!", "আমার একটা ভালো খবর আছে: আমি চাকরি পেয়েছি!", "Something nice has happened: I've found work!"), plural="-")
L.noun("problem", "প্রবলেম", "সমস্যা", "something that is wrong and needs help",
       ("We have a problem with the water.", "পানি নিয়ে আমাদের একটা সমস্যা আছে।", "Something is wrong with the water."), plural="problems")

# ------------------------------------------------------------------ phrases
L = U.lesson("phrases", "বাক্যাংশ: বাড়িওয়ালার সাথে কথা", "Phrases: talking to the landlord")
L.phrase("How much is the rent?", "হাউ মাচ ইজ দ্য রেন্ট", "ভাড়া কত?", "What do I pay every month for the flat?",
         ("It's a nice flat. How much is the rent?", "ফ্ল্যাটটা সুন্দর। ভাড়া কত?", "The flat is nice. What do I pay every month for it?"))
L.phrase("Are the bills included?", "আর দ্য বিলস ইনক্লুডেড", "বিলগুলো কি ভাড়ার মধ্যে ধরা?", "Does the rent pay for water, gas and power too?",
         ("Fifteen thousand taka. Are the bills included?", "পনেরো হাজার টাকা। বিলগুলো কি ভাড়ার মধ্যে ধরা?",
          "Fifteen thousand taka. Does the rent pay for water, gas and power too?"))
L.phrase("When can I move in?", "হোয়েন ক্যান আই মুভ ইন", "আমি কবে উঠতে পারব?", "From which day can I live there?",
         ("I'll take the flat. When can I move in?", "ফ্ল্যাটটা নেব। কবে উঠতে পারব?", "I decide to rent the flat. From which day can I live there?"))
L.phrase("There's a problem with …", "দেয়ারস আ প্রবলেম উইথ", "… নিয়ে একটা সমস্যা হয়েছে", "something is wrong with …",
         ("There's a problem with the AC.", "এসি নিয়ে একটা সমস্যা হয়েছে।", "Something is wrong with the AC."))
L.phrase("It isn't working.", "ইট ইজন্ট ওয়ার্কিং", "এটা কাজ করছে না।", "It is broken; it does not run.",
         ("The lift isn't working again.", "লিফট আবার কাজ করছে না।", "The lift does not run again."))
L.phrase("Could you send someone?", "কুড ইউ সেন্ড সামওয়ান", "কাউকে পাঠাতে পারবেন?", "Can you ask a repair person to come?",
         ("The tap is leaking. Could you send someone?", "কল দিয়ে পানি পড়ছে। কাউকে পাঠাতে পারবেন?",
          "Water is coming out of the tap. Can you ask a repair person to come?"))
L.phrase("as soon as possible", "অ্যাজ সুন অ্যাজ পসিবল", "যত তাড়াতাড়ি সম্ভব", "very quickly, at the first chance",
         ("Please fix it as soon as possible.", "দয়া করে যত তাড়াতাড়ি সম্ভব ঠিক করে দিন।", "Please repair it very quickly."))
L.phrase("Don't worry.", "ডোন্ট ওয়ারি", "চিন্তা করবেন না।", "Everything will be fine; do not be afraid.",
         ("Don't worry. The plumber is coming today.", "চিন্তা করবেন না। কলমিস্ত্রি আজ আসছে।", "Everything will be fine; do not be afraid. The plumber is coming today."))

# ------------------------------------------------------------------ sentences
L = U.lesson("sentences", "বাক্য: কী হয়েছে, কী হয়নি", "Sentences: what has happened and what hasn't")
L.sentence("I've just paid the rent.", "আইভ জাস্ট পেইড দ্য রেন্ট", "আমি এইমাত্র ভাড়া দিলাম।", "A moment ago I gave the money for the flat.",
           ("I've just paid the rent by bKash.", "আমি এইমাত্র বিকাশে ভাড়া দিলাম।", "A moment ago I gave the money for the flat by bKash."))
L.sentence("The plumber has already fixed the tap.", "দ্য প্লাম্বার হ্যাজ অলরেডি ফিক্সড দ্য ট্যাপ", "কলমিস্ত্রি আগেই কলটা ঠিক করে দিয়েছে।",
           "The tap is working now; the repair happened before.",
           ("Good news: the plumber has already fixed the tap.", "ভালো খবর: কলমিস্ত্রি আগেই কলটা ঠিক করে দিয়েছে।",
            "Good news: the tap is working now; the repair happened before."))
L.sentence("The electrician hasn't come yet.", "দ্য ইলেকট্রিশিয়ান হ্যাজন্ট কাম ইয়েট", "ইলেকট্রিশিয়ান এখনো আসেননি।",
           "The electrician is not here; we are still waiting.",
           ("It's six o'clock and the electrician hasn't come yet.", "ছয়টা বাজে, ইলেকট্রিশিয়ান এখনো আসেননি।",
            "It is six and we are still waiting for the electrician; he is not here."))
L.sentence("Have you found a flat yet?", "হ্যাভ ইউ ফাউন্ড আ ফ্ল্যাট ইয়েট", "তুমি কি এখনো পর্যন্ত বাসা পেয়েছ?", "Do you have a new home now?",
           ("You're moving next month. Have you found a flat yet?", "তুমি আগামী মাসে বাসা বদলাচ্ছ। এখনো পর্যন্ত বাসা পেয়েছ?",
            "You are moving next month. Do you have a new home now?"))
L.sentence("We've lived here since 2021.", "উইভ লিভড হিয়ার সিন্স টোয়েন্টি টোয়েন্টি-ওয়ান", "আমরা ২০২১ থেকে এখানে থাকি।",
           "Our home has been here from 2021 until now.",
           ("We've lived here since 2021, and we like the area.", "আমরা ২০২১ থেকে এখানে থাকি, এলাকাটা আমাদের ভালো লাগে।",
            "Our home has been here from 2021 until now, and we like the area."))
L.sentence("The landlord has painted the walls.", "দ্য ল্যান্ডলর্ড হ্যাজ পেইন্টেড দ্য ওয়ালস", "বাড়িওয়ালা দেয়ালগুলো রং করেছেন।",
           "The owner put new colour on the walls, and now they look new.",
           ("Before we moved in, the landlord painted the walls.", "আমরা ওঠার আগে বাড়িওয়ালা দেয়ালগুলো রং করেছিলেন।",
            "Before we came to live there, the owner put new colour on the walls."))

# ------------------------------------------------------------------ grammar
L = U.lesson(
    "grammar", "ব্যাকরণ: present perfect — just, already, yet", "Grammar: present perfect — just, already, yet",
    explain=(
        "১) just = এইমাত্র: have/has + just + তৃতীয় রূপ। I've just paid the rent। just বসে have আর তৃতীয় রূপের মাঝে।\n"
        "২) already = আগেই (ভাবার আগেই হয়ে গেছে): The plumber has already fixed the tap। already-ও have আর তৃতীয় রূপের মাঝে।\n"
        "৩) yet = এখনো (না-বাচক) / এর মধ্যে (প্রশ্ন), বসে বাক্যের শেষে: He hasn't come yet. Have you paid yet?\n"
        "৪) ফলটা এখন গুরুত্বপূর্ণ: I've lost my key (এখন চাবি নেই)। সময় বললে আবার past simple: I lost my key yesterday।\n"
        "৫) ছোট রূপ: I've, you've, we've, they've, he's/she's (= has), hasn't, haven't।\n"
        "৬) সাধারণ ভুল: 'I have paid yet' (ঠিক: I have already paid / I haven't paid yet), 'He hasn't came' (ঠিক: come), "
        "'Did you pay the bill already?' — ব্রিটিশ ইংরেজিতে ভালো: Have you paid the bill yet?",
        "1) just = a very short time ago: have/has + just + third form. I've just paid the rent. just goes between have and the "
        "third form.\n"
        "2) already = before now (sooner than you thought): The plumber has already fixed the tap. already also goes between have "
        "and the third form.\n"
        "3) yet = up to now, in negatives and questions, at the end: He hasn't come yet. Have you paid yet?\n"
        "4) The result matters now: I've lost my key (I have no key now). With a time we use the past simple again: I lost my key "
        "yesterday.\n"
        "5) Short forms: I've, you've, we've, they've, he's/she's (= has), hasn't, haven't.\n"
        "6) Common mistakes: 'I have paid yet' (right: I have already paid / I haven't paid yet), 'He hasn't came' (right: come), "
        "'Did you pay the bill already?' — in British English say: Have you paid the bill yet?"),
    table=[["just", "have/has + just + third form", "I've just paid the rent."],
           ["already", "have/has + already + third form", "He has already fixed the tap."],
           ["yet", "haven't … yet · Have you … yet?", "She hasn't come yet. Have you paid yet?"]])
L.phrase("I've just …", "আইভ জাস্ট", "আমি এইমাত্র … করলাম", "a moment ago I …",
         ("I've just come home.", "আমি এইমাত্র বাসায় এলাম।", "A moment ago I got home."))
L.phrase("already", "অলরেডি", "আগেই, ইতোমধ্যে", "before now, sooner than expected",
         ("We've already eaten dinner.", "আমরা আগেই রাতের খাবার খেয়ে ফেলেছি।", "Our evening meal is finished before now."))
L.phrase("not … yet", "নট … ইয়েট", "এখনো … হয়নি (yet শেষে)", "up to now it has not happened",
         ("I haven't paid the gas bill yet.", "আমি এখনো গ্যাস বিল দিইনি।", "Up to now the gas bill is not paid."))
L.phrase("Have you … yet?", "হ্যাভ ইউ … ইয়েট", "তুমি কি এর মধ্যে … করেছ?", "a question: is it done now?",
         ("Have you called the landlord yet?", "তুমি কি এর মধ্যে বাড়িওয়ালাকে ফোন করেছ?", "Is the call to the landlord done now?"))
L.gap("grammar", "just, already বা yet লিখুন।", "Write just, already or yet.", "The plumber hasn't come ___.", ["yet"],
      "না-বাচক বাক্যের শেষে yet।", "yet at the end of a negative.")
L.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["I have paid yet the rent.", "I have already paid the rent.", "I have paid already yet."], 1,
      "already বসে have আর তৃতীয় রূপের মাঝে।", "already goes between have and the third form.")
L.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["She has just arrived.", "She has arrived just.", "She just has arrive."], 0,
      "has + just + তৃতীয় রূপ।", "has + just + third form.")
L.gap("grammar", "বন্ধনীর ক্রিয়ার তৃতীয় রূপ লিখুন: (find)", "Write the third form: (find)", "Have you ___ a new flat yet?", ["found"],
      "find → found → found।", "find → found → found.")

# ------------------------------------------------------------------ reading
L = U.lesson(
    "reading", "পড়া: টু-লেট বিজ্ঞাপন ও বাড়িওয়ালার মেসেজ", "Reading: a to-let advert and a message from the landlord",
    text=("TO-LET from 1 April\nFlat 3B, House 14, Road 7, Mohammadpur. 2 bedrooms, 2 bathrooms, a living room, a kitchen and a "
          "balcony. Third floor, with a lift. Gas, water and a security guard 24 hours. Rent: 22,000 taka a month. Bills are not "
          "included. Advance: two months. Families only. Call the landlord: 01711-000000.\n"
          "Message from the landlord, 28 March:\nDear Ms Sultana, welcome! I have already painted the flat, and the electrician "
          "has just checked the lights and the fans. The plumber hasn't fixed the kitchen tap yet, but he is coming tomorrow "
          "morning. I have left the keys with the security guard. Please pay the rent by the 5th of every month.",
          "টু-লেট — ১ এপ্রিল থেকে\nফ্ল্যাট ৩বি, বাড়ি ১৪, রোড ৭, মোহাম্মদপুর। ২টি শোবার ঘর, ২টি বাথরুম, একটি বসার ঘর, রান্নাঘর ও বারান্দা। "
          "তিনতলা, লিফট আছে। গ্যাস, পানি আর ২৪ ঘণ্টা নিরাপত্তারক্ষী। ভাড়া: মাসে ২২,০০০ টাকা। বিল ভাড়ার মধ্যে নয়। অগ্রিম: দুই মাস। শুধু পরিবার। "
          "বাড়িওয়ালাকে ফোন করুন: 01711-000000।\nবাড়িওয়ালার মেসেজ, ২৮ মার্চ:\nপ্রিয় মিস সুলতানা, স্বাগতম! আমি আগেই ফ্ল্যাট রং করে দিয়েছি, "
          "আর ইলেকট্রিশিয়ান এইমাত্র বাতি ও পাখাগুলো দেখে গেছেন। কলমিস্ত্রি এখনো রান্নাঘরের কল ঠিক করেননি, তবে তিনি আগামীকাল সকালে আসছেন। "
          "চাবি নিরাপত্তারক্ষীর কাছে রেখেছি। দয়া করে প্রতি মাসের ৫ তারিখের মধ্যে ভাড়া দেবেন।",
          "A two-bedroom flat in Mohammadpur for 22,000 taka a month plus bills, two months' advance, families only. The landlord has "
          "painted it, the electrician has just checked the lights, the plumber will fix the kitchen tap tomorrow, and the keys are "
          "with the guard. Rent is due by the 5th."))
L.adj("only", "ওনলি", "শুধু, কেবল", "just; for this group",
      ("This flat is for families only.", "এই ফ্ল্যাটটা শুধু পরিবারের জন্য।", "Just families can rent this flat."))
L.verb("lock", "লক", "তালা দেওয়া", "to close a door with a key",
       ("Please lock the door at night.", "দয়া করে রাতে দরজায় তালা দিন।", "Please close the door with a key at night."),
       s3="locks", ing="locking", past="locked")
L.noun("guard", "গার্ড", "পাহারাদার, দারোয়ান", "a person who watches a place and keeps it safe",
       ("The guard knows all the tenants.", "দারোয়ান সব ভাড়াটেকে চেনেন।", "The man at the gate knows everyone who rents a flat."), plural="guards")
L.noun("switch", "সুইচ", "সুইচ", "a small thing on the wall that you press to start a light or a fan",
       ("The switch for the fan is next to the door.", "পাখার সুইচ দরজার পাশে।", "You start the fan by the door."), plural="switches")
L.tf("reading", "ভাড়ার মধ্যে বিল ধরা আছে।", "The bills are included in the rent.", False,
     "Bills are not included — বিল আলাদা।", "Bills are not included.")
L.mcq("reading", "কোন কাজটা এখনো হয়নি?", "Which job hasn't happened yet?", ["painting the flat", "checking the lights", "fixing the kitchen tap"], 2,
      "The plumber hasn't fixed the kitchen tap yet।", "The plumber hasn't fixed the kitchen tap yet.")
L.mcq("reading", "চাবি কোথায়?", "Where are the keys?", ["with the security guard", "with the plumber", "in the kitchen"], 0,
      "I have left the keys with the security guard।", "I have left the keys with the security guard.")

# ------------------------------------------------------------------ listening
L = U.lesson(
    "listening", "শোনা: বাড়িওয়ালাকে ফোন", "Listening: a phone call to the landlord",
    script=[
        ("A", "Hello, Mr Chowdhury? This is Sumi from flat 4A.", "হ্যালো, জনাব চৌধুরী? আমি ৪এ ফ্ল্যাটের সুমি।", "Hello, Mr Chowdhury? Sumi from flat 4A is speaking."),
        ("B", "Hello, Sumi. How can I help?", "হ্যালো, সুমি। কীভাবে সাহায্য করতে পারি?", "Hello, Sumi. What do you need?"),
        ("A", "There's a problem with the bathroom. The tap is leaking, and water is on the floor.",
         "বাথরুমে একটা সমস্যা হয়েছে। কল দিয়ে পানি পড়ছে, মেঝেতে পানি।", "Something is wrong in the bathroom. Water comes out of the tap and the floor is wet."),
        ("B", "Oh no! Have you closed the main water tap yet?", "হায়! তুমি কি মূল পানির কলটা এর মধ্যে বন্ধ করেছ?", "Oh dear! Is the main water tap shut now?"),
        ("A", "Yes, I've just closed it.", "জি, এইমাত্র বন্ধ করলাম।", "Yes, a moment ago I shut it."),
        ("B", "Good. I've already called the plumber. He'll come at four o'clock today.",
         "ভালো। আমি আগেই কলমিস্ত্রিকে ফোন করেছি। তিনি আজ চারটায় আসবেন।", "Good. My call to the plumber is done. He is coming at 4 pm today."),
        ("A", "Thank you. And the AC in the bedroom isn't working too.", "ধন্যবাদ। আর শোবার ঘরের এসিটাও কাজ করছে না।", "Thanks. Also the AC in the bedroom is broken."),
        ("B", "OK, I'll send an electrician tomorrow morning.", "ঠিক আছে, আগামীকাল সকালে একজন ইলেকট্রিশিয়ান পাঠাব।", "Fine, an electrician will come the next morning."),
    ])
L.adj("main", "মেইন", "প্রধান, মূল", "the biggest or most important",
      ("The main road is very busy.", "প্রধান সড়কে খুব ভিড়।", "The biggest road has a lot of traffic."))
L.phrase("How can I help?", "হাউ ক্যান আই হেল্প", "কীভাবে সাহায্য করতে পারি?", "What do you need from me?",
         ("Hello, this is the landlord. How can I help?", "হ্যালো, আমি বাড়িওয়ালা বলছি। কীভাবে সাহায্য করতে পারি?",
          "Hello, the owner of the building is speaking. What do you need from me?"))
L.phrase("Oh no!", "ও নো", "ওহ না! (খারাপ খবর শুনে)", "what you say when you hear bad news; no good!",
         ("Oh no! I've lost my key!", "ওহ না! আমি চাবি হারিয়ে ফেলেছি!", "No good! My key is missing!"))
L.listen("শুনুন: বাথরুমে কী সমস্যা?", "Listen: what is the problem in the bathroom?",
         "There's a problem with the bathroom. The tap is leaking, and water is on the floor.",
         ["The light is broken.", "The tap is leaking.", "The door is broken."], 1, "The tap is leaking — কল দিয়ে পানি পড়ছে।", "The tap is leaking.")
L.listen("শুনুন: কলমিস্ত্রি কখন আসবে?", "Listen: when will the plumber come?",
         "Good. I've already called the plumber. He'll come at four o'clock today.", ["at 4 today", "at 4 tomorrow", "at 10 today"], 0,
         "at four o'clock today — আজ চারটায়।", "at four o'clock today.")
L.listen("শুনুন: শোবার ঘরে কী কাজ করছে না?", "Listen: what isn't working in the bedroom?",
         "Thank you. And the AC in the bedroom isn't working too.", ["the fan", "the AC", "the light"], 1,
         "the AC in the bedroom isn't working — এসি।", "the AC in the bedroom isn't working.")

# ------------------------------------------------------------------ writing
L = U.lesson(
    "writing", "লেখা: বাড়িওয়ালাকে সমস্যা জানানো", "Writing: a message to the landlord about a problem",
    task=("বাড়িওয়ালাকে একটা মেসেজ লিখুন (প্রায় ৫০ শব্দ): আপনি কে (ফ্ল্যাট নম্বর), কোন জিনিস নষ্ট (There's a problem with …), আপনি এইমাত্র "
          "বা আগেই কী করেছেন (just / already), কী এখনো হয়নি (yet), আর ভদ্রভাবে কাউকে পাঠাতে বলুন।",
          "Write a message to your landlord (about 50 words): who you are (flat number), what is broken (There's a problem with …), "
          "what you have just or already done (just / already), what has not happened yet (yet), and politely ask him to send someone."),
    min_words=50,
    checks=[(["flat"], "ফ্ল্যাট নম্বর", "Flat number"),
            (["problem", "broken", "isn't working", "leaking"], "সমস্যা লিখেছেন", "You described the problem"),
            (["just", "already"], "just / already", "just / already"),
            (["yet"], "yet দিয়ে বাক্য", "A sentence with yet"),
            (["could you", "can you", "please send"], "ভদ্র অনুরোধ", "A polite request")],
    model=("Dear Mr Rahman,\nThis is Rakib from flat 2C. There's a problem with the fan in the living room. It has stopped "
           "working, and it is very hot. I have already checked the switch, and I have just changed the fuse, but the fan hasn't "
           "started yet. Could you send an electrician as soon as possible, please?\nThank you,\nRakib",
           "প্রিয় জনাব রহমান,\nআমি ২সি ফ্ল্যাটের রাকিব। বসার ঘরের পাখায় একটা সমস্যা হয়েছে। এটা বন্ধ হয়ে গেছে, আর খুব গরম লাগছে। আমি আগেই "
           "সুইচ দেখেছি, আর এইমাত্র ফিউজ বদলেছি, কিন্তু পাখা এখনো চালু হয়নি। দয়া করে যত তাড়াতাড়ি সম্ভব একজন ইলেকট্রিশিয়ান পাঠাতে পারবেন?\n"
           "ধন্যবাদ,\nরাকিব",
           "Rakib in flat 2C tells the landlord the living-room fan has stopped; he has checked the switch and changed the fuse, but it "
           "still does not work, so he asks for an electrician soon."))
L.sentence("This is Rakib from flat 2C.", "দিস ইজ রাকিব ফ্রম ফ্ল্যাট টু সি", "আমি ২সি ফ্ল্যাটের রাকিব।", "My name is Rakib and I live in flat 2C.",
           ("Hello, Mr Rahman. This is Rakib from flat 2C.", "হ্যালো, জনাব রহমান। আমি ২সি ফ্ল্যাটের রাকিব।",
            "Hello, Mr Rahman. My name is Rakib and I live in flat 2C."))
L.sentence("The fan hasn't started yet.", "দ্য ফ্যান হ্যাজন্ট স্টার্টেড ইয়েট", "পাখাটা এখনো চালু হয়নি।", "The fan is still not on.",
           ("I've changed the fuse, but the fan hasn't started yet.", "আমি ফিউজ বদলেছি, কিন্তু পাখাটা এখনো চালু হয়নি।",
            "I've put in a new fuse, but up to now the fan is not on."), forms=["fuse", "changed"])

# ------------------------------------------------------------------ speaking
L = U.lesson(
    "speaking", "বলা: আমার বাসা ও নতুন খবর", "Speaking: my home and what has happened",
    task=("জোরে বলুন: আপনার বাসার বর্ণনা দিন (কোথায়, কয়টা ঘর, ভাড়া বা নিজের), কত দিন ধরে আছেন (for / since), আর বাসায় সম্প্রতি কী কী "
          "হয়েছে — একটা just, একটা already আর একটা yet দিয়ে।",
          "Say aloud: describe your home (where, how many rooms, rented or your own), how long you have lived there (for / since), and "
          "what has happened at home recently — one sentence with just, one with already and one with yet."),
    checks=[(["i live", "my flat", "my house", "our flat", "our house"], "বাসার কথা বলেছেন", "You talked about your home"),
            (["bedroom", "room", "kitchen", "balcony"], "ঘরের বর্ণনা", "You described the rooms"),
            (["for ", "since"], "for / since", "for / since"),
            (["just", "already"], "just / already", "just / already"),
            (["yet"], "yet দিয়ে বাক্য", "A sentence with yet")],
    model=("I live in a rented flat in Uttara. It has two bedrooms, a small kitchen and a balcony. We have lived there since 2022. "
           "The landlord has just painted the kitchen. I've already bought new curtains. But we haven't fixed the noisy AC yet.",
           "আমি উত্তরার একটা ভাড়া ফ্ল্যাটে থাকি। দুটো শোবার ঘর, একটা ছোট রান্নাঘর আর একটা বারান্দা আছে। আমরা ২০২২ থেকে সেখানে থাকি। "
           "বাড়িওয়ালা এইমাত্র রান্নাঘর রং করেছেন। আমি আগেই নতুন পর্দা কিনেছি। কিন্তু শব্দ করা এসিটা এখনো ঠিক করাইনি।",
           "The speaker rents a two-bedroom flat in Uttara (since 2022); the landlord has just painted the kitchen, new curtains are "
           "already bought, but the noisy AC is not fixed yet."))
L.noun("curtain", "কার্টেন", "পর্দা", "a long piece of cloth that covers a window",
       ("I've already bought new curtains.", "আমি আগেই নতুন পর্দা কিনেছি।", "New window cloths are already in my home."), plural="curtains")
L.sentence("We haven't fixed the noisy AC yet.", "উই হ্যাভন্ট ফিক্সড দ্য নয়েজি এসি ইয়েট", "আমরা শব্দ করা এসিটা এখনো ঠিক করাইনি।",
           "The loud AC is not repaired up to now.",
           ("It's very hot, and we haven't fixed the noisy AC yet.", "খুব গরম, আর আমরা শব্দ করা এসিটা এখনো ঠিক করাইনি।",
            "It is very hot, and up to now the loud AC is not repaired."))

# ------------------------------------------------------------------ unit test
T = U.test
T.mcq("vocab", "'landlord' মানে কী?", "What does 'landlord' mean?", ["বাড়িওয়ালা / the owner of a flat", "ভাড়াটে / a person who rents",
      "প্রতিবেশী / a neighbour"], 0, "landlord = বাড়িওয়ালা।", "landlord = the owner of a flat.")
T.mcq("vocab", "কল দিয়ে পানি পড়লে কাকে ডাকবেন?", "Who do you call when a tap is leaking?", ["an electrician", "a plumber", "a driver"], 1,
      "plumber = কলমিস্ত্রি।", "plumber.")
T.mcq("vocab", "'advance' মানে কী?", "What does 'advance' mean here?", ["অগ্রিম ভাড়া / rent you pay first", "বিদ্যুৎ বিল / the power bill",
      "আসবাব / furniture"], 0, "advance = অগ্রিম।", "advance = rent you pay first.")
T.gap("grammar", "just, already বা yet লিখুন।", "Write just, already or yet.", "Have you paid the electricity bill ___?", ["yet"],
      "প্রশ্নের শেষে yet।", "yet at the end of a question.")
T.gap("grammar", "just, already বা yet লিখুন।", "Write just, already or yet.", "Don't call him. I've ___ called him.", ["already"],
      "আগেই করা হয়ে গেছে: already।", "Done before: already.")
T.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["The plumber hasn't came yet.", "The plumber hasn't come yet.", "The plumber didn't come yet already."], 1,
      "hasn't + তৃতীয় রূপ come।", "hasn't + third form come.")
T.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["I've just finished.", "I've finished just.", "I just have finish."], 0,
      "have + just + তৃতীয় রূপ।", "have + just + third form.")
T.listen("শুনুন: ভাড়া কত?", "Listen: how much is the rent?", "The rent is eighteen thousand taka, and the bills are included.",
         ["8,000 taka", "18,000 taka", "80,000 taka"], 1, "eighteen thousand = ১৮,০০০।", "eighteen thousand = 18,000.")
T.listen("শুনুন: মেয়েটা এইমাত্র কী করেছে?", "Listen: what has the woman just done?", "I've just paid the gas bill by bKash.",
         ["paid the rent", "paid the gas bill", "called the landlord"], 1, "I've just paid the gas bill।", "I've just paid the gas bill.")
T.listen("শুনুন: লিফট কেমন?", "Listen: what about the lift?", "Sorry, the lift isn't working. Please use the stairs.",
         ["It's new.", "It isn't working.", "It's on the third floor."], 1, "the lift isn't working — লিফট চলছে না।", "the lift isn't working.")
T.tf("reading", "পড়ুন: 'TO-LET: 1 bedroom, 12,000 taka, water and gas included.' — এখানে পানির বিল আলাদা দিতে হবে।",
     "Read: 'TO-LET: 1 bedroom, 12,000 taka, water and gas included.' — You pay for water on top of the rent.", False,
     "water and gas included — ভাড়ার মধ্যে ধরা।", "water and gas included — in the rent.")
T.mcq("reading", "পড়ুন: 'I've already cleaned the kitchen, but I haven't cleaned the bathroom yet.' — কোনটা এখনো পরিষ্কার হয়নি?",
      "Read: 'I've already cleaned the kitchen, but I haven't cleaned the bathroom yet.' — What isn't clean yet?",
      ["the kitchen", "the bathroom", "the balcony"], 1, "I haven't cleaned the bathroom yet।", "I haven't cleaned the bathroom yet.")
T.type("writing", "ইংরেজিতে লিখুন: 'আমি এইমাত্র ভাড়া দিলাম।'", "Write in English: 'A moment ago I gave the money for the flat.' (start with I've just)",
       ["I've just paid the rent.", "I have just paid the rent.", "I've just paid the rent"], "I've just + paid + the rent।", "I've just + paid + the rent.")
T.order("writing", "শব্দ সাজিয়ে বাক্য বানান।", "Put the words in order to make a sentence.",
        ["The", "electrician", "hasn't", "come", "yet."], "কর্তা + hasn't + তৃতীয় রূপ + yet।", "Subject + hasn't + third form + yet.")

if __name__ == "__main__":
    U.save()
