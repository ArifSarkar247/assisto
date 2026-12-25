from enlib import Unit

U = Unit(1, "গত সপ্তাহ ও ছুটির গল্প: অতীতের কাজ", "Last weekend and holidays: talking about the past",
         "গত সপ্তাহান্ত, ছুটি বা কোনো ভ্রমণে কী করেছেন তা কয়েকটি সহজ বাক্যে বলতে ও লিখতে পারবেন; নিয়মিত (-ed) ও "
         "অনিয়মিত (went, had, saw) অতীত ক্রিয়া ব্যবহার করতে পারবেন; ঘটনাগুলো first, then, after that দিয়ে ক্রমে সাজাতে পারবেন।",
         "Describe what you did last weekend, on a holiday or on a trip in a few simple sentences; use regular (-ed) and "
         "irregular (went, had, saw) past verbs; put events in order with first, then and after that.")

# ------------------------------------------------------------------ vocab 1: regular past verbs
L = U.lesson("vocab", "শব্দ: নিয়মিত ক্রিয়া (-ed দিয়ে অতীত)", "Words: regular verbs (past with -ed)",
             intro=("A2-তে আমরা অতীতের গল্প বলি। বেশিরভাগ ক্রিয়ার অতীত রূপ হয় -ed যোগ করে: visit → visited, stay → stayed। "
                    "প্রতিটা কার্ডে ক্রিয়ার অতীত রূপটাও দেখুন।",
                    "At A2 we tell stories about the past. Most verbs make the past with -ed: visit → visited, stay → stayed. "
                    "Look at the past form on every card."))
L.noun("train", "ট্রেন", "ট্রেন, রেলগাড়ি", "a long line of carriages that runs on a railway",
       ("The train to Sylhet was full.", "সিলেটের ট্রেনটা ভরা ছিল।", "Every seat on the railway to Sylhet was taken."), plural="trains")
L.verb("travel", "ট্রাভেল", "ভ্রমণ করা, এক জায়গা থেকে অন্য জায়গায় যাওয়া", "to go from one place to another, often far",
       ("We travelled to Sylhet by train.", "আমরা ট্রেনে সিলেট গিয়েছিলাম।", "We went to Sylhet on the train."),
       s3="travels", ing="travelling", past="travelled")
L.verb("arrive", "অ্যারাইভ", "পৌঁছানো", "to reach a place at the end of a trip",
       ("The bus arrived at ten o'clock.", "বাসটা দশটায় পৌঁছেছিল।", "The bus reached the place at ten."),
       s3="arrives", ing="arriving", past="arrived")
L.verb("return", "রিটার্ন", "ফিরে আসা", "to come back to a place",
       ("I returned home on Sunday.", "আমি রবিবার বাড়ি ফিরেছিলাম।", "I came back home on Sunday."),
       s3="returns", ing="returning", past="returned")
L.verb("decide", "ডিসাইড", "ঠিক করা, সিদ্ধান্ত নেওয়া", "to choose what to do after thinking",
       ("We decided to go to the beach.", "আমরা সৈকতে যাওয়ার সিদ্ধান্ত নিয়েছিলাম।", "We chose to visit the beach."),
       s3="decides", ing="deciding", past="decided")
L.verb("plan", "প্ল্যান", "পরিকল্পনা করা", "to think about and organise something before it happens",
       ("My family planned a trip to Cox's Bazar.", "আমার পরিবার কক্সবাজারে একটা ভ্রমণের পরিকল্পনা করেছিল।",
        "My family organised a holiday at Cox's Bazar."), s3="plans", ing="planning", past="planned")
L.verb("relax", "রিল্যাক্স", "বিশ্রাম নেওয়া, আরাম করা", "to rest and feel calm",
       ("On Friday I relaxed at home.", "শুক্রবার আমি বাসায় বিশ্রাম নিয়েছিলাম।", "On Friday I rested in my house."),
       s3="relaxes", ing="relaxing", past="relaxed")
L.verb("shop", "শপ", "কেনাকাটা করা", "to go to shops and buy things",
       ("We shopped at New Market for Eid.", "ঈদের জন্য আমরা নিউ মার্কেটে কেনাকাটা করেছিলাম।",
        "We bought things at New Market for Eid."), s3="shops", ing="shopping", past="shopped")
L.verb("pack", "প্যাক", "(ব্যাগ) গোছানো", "to put clothes and things into a bag for a trip",
       ("I packed my bag the night before the trip.", "ভ্রমণের আগের রাতে আমি ব্যাগ গুছিয়েছিলাম।",
        "I put my clothes into my bag on the evening before we went."), s3="packs", ing="packing", past="packed")
L.verb("pick up", "পিক আপ", "কাউকে গিয়ে নিয়ে আসা", "to go and collect a person or a thing",
       ("My father picked me up at the station.", "বাবা আমাকে স্টেশন থেকে নিয়ে এসেছিলেন।",
        "My father came to the station to collect me."), s3="picks up", ing="picking up", past="picked up")
L.verb("climb", "ক্লাইম্ব", "ওঠা, বেয়ে ওঠা", "to go up a hill, a tree or stairs",
       ("We climbed a small hill near the lake.", "আমরা লেকের কাছে একটা ছোট পাহাড়ে উঠেছিলাম।",
        "We went up a little hill close to the lake."), s3="climbs", ing="climbing", past="climbed")
L.verb("rest", "রেস্ট", "জিরানো, বিশ্রাম করা", "to stop working or moving for a while",
       ("After lunch we rested in the hotel.", "দুপুরের খাবারের পরে আমরা হোটেলে জিরিয়েছিলাম।",
        "After our midday meal we took a break in the hotel."), s3="rests", ing="resting", past="rested")
L.word("adv", "ago", "অ্যাগো", "আগে (এখন থেকে পেছনে গুনে)", "before now; we use it after a length of time",
       ("I visited Rajshahi two years ago.", "আমি দুই বছর আগে রাজশাহী গিয়েছিলাম।", "My visit to Rajshahi was two years before now."))
L.noun("trip", "ট্রিপ", "ভ্রমণ, ছোট সফর", "a short journey to a place and back",
       ("Our school trip was to Sylhet.", "আমাদের স্কুলের ভ্রমণ ছিল সিলেটে।", "Our class went on a visit to Sylhet."),
       plural="trips")

# ------------------------------------------------------------------ vocab 2: irregular past verbs
L = U.lesson("vocab", "শব্দ: অনিয়মিত ক্রিয়া (went, saw, had)", "Words: irregular verbs (went, saw, had)",
             intro=("কিছু খুব দরকারি ক্রিয়ার অতীত রূপে -ed হয় না; রূপটা মুখস্থ করতে হয়: go → went, see → saw, have → had। "
                    "বাংলাভাষীদের সাধারণ ভুল 'goed' বা 'seed' — বলবেন না।",
                    "Some very common verbs do not use -ed in the past; you learn the form by heart: go → went, see → saw, "
                    "have → had. A common mistake is 'goed' or 'seed' — do not say them."))
L.verb("go", "গো", "যাওয়া", "to move to another place",
       ("Last Friday we went to the river.", "গত শুক্রবার আমরা নদীর ধারে গিয়েছিলাম।", "On Friday last week our trip was to the river."),
       s3="goes", ing="going", past="went", forms=["went", "gone"])
L.verb("see", "সি", "দেখা", "to notice something with your eyes",
       ("We saw a lot of boats on the river.", "আমরা নদীতে অনেক নৌকা দেখেছিলাম।", "There were many boats on the river in front of us."),
       s3="sees", ing="seeing", past="saw", forms=["saw", "seen"])
L.verb("take", "টেক", "নেওয়া; (ছবি) তোলা", "to get and carry something; also to make a photo",
       ("I took a lot of photos at the beach.", "আমি সৈকতে অনেক ছবি তুলেছিলাম।", "I made many pictures by the sea."),
       s3="takes", ing="taking", past="took", forms=["took", "taken"])
L.verb("get", "গেট", "পাওয়া; পৌঁছানো", "to receive something; also to reach a place",
       ("We got to the hotel at night.", "আমরা রাতে হোটেলে পৌঁছেছিলাম।", "We reached the hotel late in the evening."),
       s3="gets", ing="getting", past="got", forms=["got"])
L.verb("make", "মেক", "বানানো, তৈরি করা", "to build, cook or produce something",
       ("My aunt made dinner for us.", "খালা আমাদের জন্য রাতের খাবার বানিয়েছিলেন।", "My aunt cooked our evening meal."),
       s3="makes", ing="making", past="made", forms=["made"])
L.verb("meet", "মিট", "দেখা করা, সাক্ষাৎ হওয়া", "to come together with a person",
       ("I met my old friends in the village.", "গ্রামে আমার পুরোনো বন্ধুদের সাথে দেখা হয়েছিল।",
        "I saw my school friends again in the village."), s3="meets", ing="meeting", past="met", forms=["met"])
L.verb("bring", "ব্রিং", "নিয়ে আসা", "to carry something or come with someone to a place",
       ("She brought gifts for the children.", "সে বাচ্চাদের জন্য উপহার নিয়ে এসেছিল।",
        "She came with presents for the kids."), s3="brings", ing="bringing", past="brought", forms=["brought"])
L.verb("spend", "স্পেন্ড", "(সময়/টাকা) কাটানো বা খরচ করা", "to use time or money",
       ("We spent three days in Sylhet.", "আমরা সিলেটে তিন দিন কাটিয়েছিলাম।", "Our stay in Sylhet was three days long."),
       s3="spends", ing="spending", past="spent", forms=["spent"])
L.verb("feel", "ফিল", "অনুভব করা, (কেমন) লাগা", "to have an emotion or a feeling in the body",
       ("I felt very happy at the sea.", "সমুদ্রের ধারে আমার খুব আনন্দ লেগেছিল।", "I was full of joy by the sea."),
       s3="feels", ing="feeling", past="felt", forms=["felt"])
L.verb("lose", "লুজ", "হারানো", "to be unable to find something you had",
       ("I lost my ticket on the train.", "আমি ট্রেনে টিকিটটা হারিয়ে ফেলেছিলাম।", "My ticket went missing on the train."),
       s3="loses", ing="losing", past="lost", forms=["lost"])
L.verb("come back", "কাম ব্যাক", "ফিরে আসা", "to return to the place where you started",
       ("We came back on Monday night.", "আমরা সোমবার রাতে ফিরে এসেছিলাম।", "We got home again on Monday night."),
       s3="comes back", ing="coming back", past="came back", forms=["came"])
L.verb("forget", "ফরগেট", "ভুলে যাওয়া", "to lose a memory of something",
       ("I forgot my phone at home.", "আমি ফোনটা বাসায় ভুলে ফেলে এসেছিলাম।",
        "My phone stayed in the house by mistake."), s3="forgets", ing="forgetting", past="forgot", forms=["forgot", "forgotten"])
L.noun("village", "ভিলেজ", "গ্রাম", "a small place in the country with houses and farms",
       ("My grandparents live in a village near Bogura.", "আমার দাদা-দাদি বগুড়ার কাছে একটা গ্রামে থাকেন।",
        "My grandparents' home is in a small country place close to Bogura."), plural="villages")
L.noun("boat", "বোট", "নৌকা", "a small vehicle that moves on water",
       ("We crossed the river by boat.", "আমরা নৌকায় নদী পার হয়েছিলাম।", "We went over the river on the water."), plural="boats")
L.noun("hill", "হিল", "পাহাড়, টিলা", "a high area of land, smaller than a mountain",
       ("There are tea gardens on the hills in Sylhet.", "সিলেটে টিলার ওপর চা-বাগান আছে।",
        "Tea grows on the high land in Sylhet."), plural="hills")

# ------------------------------------------------------------------ phrases
L = U.lesson("phrases", "বাক্যাংশ: অতীতের সময় ও গল্প বলা", "Phrases: past time and telling a story")
L.phrase("last weekend", "লাস্ট উইকেন্ড", "গত সপ্তাহান্তে (গত শুক্র-শনিবার)", "on the Friday and Saturday before this week",
         ("What did you do last weekend?", "গত সপ্তাহান্তে আপনি কী করেছিলেন?", "How did you spend your days off before this week?"))
L.phrase("the day before yesterday", "দ্য ডে বিফোর ইয়েস্টারডে", "গত পরশু", "two days before today",
         ("I met Rupa the day before yesterday.", "গত পরশু রুপার সাথে দেখা হয়েছিল।", "I saw Rupa two days before today."))
L.phrase("two days ago", "টু ডেজ অ্যাগো", "দুই দিন আগে", "two days before now",
         ("My cousin arrived two days ago.", "আমার কাজিন দুই দিন আগে এসেছে।", "My cousin got here two days before now."))
L.phrase("How was your holiday?", "হাউ ওয়াজ ইওর হলিডে", "আপনার ছুটি কেমন কাটল?", "Did you have a good time on your days off?",
         ("Hi Nabil! How was your holiday?", "হাই নাবিল! তোমার ছুটি কেমন কাটল?", "Hi Nabil! Did your days off go well?"))
L.phrase("It was great!", "ইট ওয়াজ গ্রেট", "দারুণ ছিল!", "I had a very good time.",
         ("How was the trip? It was great!", "ভ্রমণ কেমন ছিল? দারুণ ছিল!", "Did you like the trip? I liked it a lot!"))
L.phrase("first … then … after that", "ফার্স্ট … দেন … আফটার দ্যাট", "প্রথমে … তারপর … এরপর", "words that put events in order",
         ("First we had breakfast, then we went to the beach.", "প্রথমে আমরা নাশতা করলাম, তারপর সৈকতে গেলাম।",
          "We ate in the morning and next we walked to the sea."))
L.phrase("in the end", "ইন দ্য এন্ড", "শেষ পর্যন্ত, অবশেষে", "finally, after everything else",
         ("In the end we came back by bus.", "শেষ পর্যন্ত আমরা বাসে ফিরে এলাম।", "Finally we returned on a bus."))
L.phrase("I had a good time.", "আই হ্যাড আ গুড টাইম", "আমার সময়টা ভালো কেটেছে।", "I enjoyed it.",
         ("Thank you for the dinner. I had a good time.", "রাতের খাবারের জন্য ধন্যবাদ। আমার সময়টা ভালো কেটেছে।",
          "Thanks for the meal. I enjoyed the evening."))

# ------------------------------------------------------------------ sentences
L = U.lesson("sentences", "বাক্য: আমার গত সপ্তাহান্ত", "Sentences: my last weekend")
L.sentence("Last Friday I visited my grandparents.", "লাস্ট ফ্রাইডে আই ভিজিটেড মাই গ্র্যান্ডপেরেন্টস",
           "গত শুক্রবার আমি দাদা-দাদির বাসায় গিয়েছিলাম।", "On Friday last week I went to see my grandmother and grandfather.",
           ("Last Friday I visited my grandparents in Cumilla.", "গত শুক্রবার আমি কুমিল্লায় দাদা-দাদির বাসায় গিয়েছিলাম।",
            "On Friday last week I saw my grandmother and grandfather in Cumilla."))
L.sentence("We went to the beach in the morning.", "উই ওয়েন্ট টু দ্য বিচ ইন দ্য মর্নিং", "আমরা সকালে সৈকতে গিয়েছিলাম।",
           "Early in the day our group walked to the sea.",
           ("We went to the beach in the morning and swam.", "আমরা সকালে সৈকতে গিয়ে সাঁতার কেটেছিলাম।",
            "Early in the day we walked to the sea and had a swim."))
L.sentence("I stayed at home and watched a film.", "আই স্টেইড অ্যাট হোম অ্যান্ড ওয়াচড আ ফিল্ম",
           "আমি বাসায় থেকে একটা সিনেমা দেখেছিলাম।", "I spent the time in my house with a movie.",
           ("On Saturday I stayed at home and watched a film.", "শনিবার আমি বাসায় থেকে একটা সিনেমা দেখেছিলাম।",
            "On Saturday I spent the time at home with a movie."))
L.sentence("The bus was late, so we arrived at night.", "দ্য বাস ওয়াজ লেট, সো উই অ্যারাইভড অ্যাট নাইট",
           "বাস দেরি করেছিল, তাই আমরা রাতে পৌঁছেছিলাম।", "Because of the slow bus we got there in the dark.",
           ("The bus was late, so we arrived at night in Khulna.", "বাস দেরি করেছিল, তাই আমরা রাতে খুলনায় পৌঁছেছিলাম।",
            "Because of the slow bus we got to Khulna in the dark."))
L.sentence("We had fish and rice for lunch.", "উই হ্যাড ফিশ অ্যান্ড রাইস ফর লাঞ্চ", "দুপুরে আমরা মাছ-ভাত খেয়েছিলাম।",
           "Our midday meal was fish with rice.",
           ("At the river we had fish and rice for lunch.", "নদীর ধারে দুপুরে আমরা মাছ-ভাত খেয়েছিলাম।",
            "By the river our midday meal was fish with rice."))
L.sentence("I felt tired but happy.", "আই ফেল্ট টায়ার্ড বাট হ্যাপি", "আমি ক্লান্ত কিন্তু খুশি ছিলাম।",
           "My body wanted rest, but I was glad.",
           ("After the long trip I felt tired but happy.", "লম্বা ভ্রমণের পরে আমি ক্লান্ত কিন্তু খুশি ছিলাম।",
            "After the long journey my body wanted rest, but I was glad."))

# ------------------------------------------------------------------ grammar
L = U.lesson(
    "grammar", "ব্যাকরণ: past simple — হ্যাঁ-বাচক বাক্য", "Grammar: past simple — positive sentences",
    explain=(
        "১) অতীতে শেষ হয়ে যাওয়া কাজের জন্য past simple: I visited, she went। বাংলায় ক্রিয়ার শেষে '-লাম, -লেন, -ছিল' "
        "বদলায়; ইংরেজিতে সব কর্তার জন্য একই রূপ — I went, he went, they went। he/she-র পরে -s লাগে না।\n"
        "২) নিয়মিত ক্রিয়া: -ed যোগ করুন — work → worked, visit → visited। শেষে e থাকলে শুধু -d: arrive → arrived। "
        "ব্যঞ্জন + y হলে y → ied: study → studied। ছোট শব্দে শেষ ব্যঞ্জন দুবার: stop → stopped, plan → planned।\n"
        "৩) অনিয়মিত ক্রিয়া মুখস্থ: go → went, see → saw, have → had, take → took, get → got, make → made, "
        "buy → bought, eat → ate, come → came, leave → left।\n"
        "৪) be-এর অতীত: I/he/she/it was, we/you/they were।\n"
        "৫) সময়ের শব্দ: yesterday, last week, last Friday, two days ago, in 2020। ago বসে সময়ের পরে: three years ago।\n"
        "৬) সাধারণ ভুল: 'I go yesterday' (ঠিক: I went yesterday), 'He wented' (ঠিক: He went), 'before two days' (ঠিক: two days ago)।",
        "1) Use the past simple for finished actions in the past: I visited, she went. Bangla changes the verb ending "
        "('-lam, -len, -chhilo'); English uses one form for every subject — I went, he went, they went. No -s after he/she.\n"
        "2) Regular verbs: add -ed — work → worked, visit → visited. After e add only -d: arrive → arrived. Consonant + y "
        "becomes -ied: study → studied. Short words double the last consonant: stop → stopped, plan → planned.\n"
        "3) Learn irregular verbs by heart: go → went, see → saw, have → had, take → took, get → got, make → made, "
        "buy → bought, eat → ate, come → came, leave → left.\n"
        "4) The past of be: I/he/she/it was, we/you/they were.\n"
        "5) Time words: yesterday, last week, last Friday, two days ago, in 2020. ago comes after the time: three years ago.\n"
        "6) Common mistakes: 'I go yesterday' (right: I went yesterday), 'He wented' (right: He went), 'before two days' "
        "(right: two days ago)."),
    table=[["regular", "verb + -ed", "visit → visited, arrive → arrived, study → studied, plan → planned"],
           ["irregular", "learn the form", "go → went, see → saw, have → had, buy → bought"],
           ["be", "was / were", "I was, she was · we were, they were"]])
L.phrase("visited · arrived · studied · planned", "ভিজিটেড · অ্যারাইভড · স্টাডিড · প্ল্যানড",
         "নিয়মিত অতীত: -ed, -d, -ied, দুই ব্যঞ্জন + ed", "regular past forms made with -ed",
         ("She studied English last year.", "সে গত বছর ইংরেজি পড়েছিল।", "English was her subject twelve months ago."))
L.phrase("went · saw · had · bought", "ওয়েন্ট · স' · হ্যাড · ব'ট", "অনিয়মিত অতীত (মুখস্থ করুন)",
         "irregular past forms, each learnt by heart",
         ("We went to the market and bought mangoes.", "আমরা বাজারে গিয়ে আম কিনেছিলাম।",
          "We walked to the market and paid for some mangoes."))
L.phrase("I was · they were", "আই ওয়াজ · দে ওয়্যার", "অতীতে 'ছিল': আমি, সে বা এটা ছিল → was; আমরা, তোমরা, তারা ছিল → were",
         "the past of am, is and are",
         ("I was at home, but my parents were in Sylhet.", "আমি বাসায় ছিলাম, কিন্তু মা-বাবা সিলেটে ছিলেন।",
          "I stayed in the house, but my mother and father were in Sylhet."))
L.phrase("three years ago", "থ্রি ইয়ার্স অ্যাগো", "তিন বছর আগে (ago বসে সময়ের পরে)", "a time that many years before now",
         ("We came to Dhaka three years ago.", "আমরা তিন বছর আগে ঢাকায় এসেছিলাম।", "Our family started living in Dhaka in an earlier year."))
L.gap("grammar", "বন্ধনীর ক্রিয়ার অতীত রূপ লিখুন: (visit)", "Write the past form of the verb: (visit)",
      "Last week I ___ my uncle in Bogura.", ["visited"], "নিয়মিত ক্রিয়া: visit + ed = visited।", "Regular verb: visit + ed = visited.")
L.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["We goed to the park.", "We went to the park.", "We go to the park yesterday."], 1,
      "go-এর অতীত went (অনিয়মিত)।", "The past of go is went (irregular).")
L.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["I met him before two days.", "I met him two days ago.", "I met him ago two days."], 1,
      "ago বসে সময়ের পরে: two days ago।", "ago comes after the time: two days ago.")
L.gap("grammar", "was বা were লিখুন।", "Write was or were.", "The children ___ very happy at the fair.", ["were"],
      "children = তারা (বহুবচন) → were।", "children = they (plural) → were.")

# ------------------------------------------------------------------ reading
L = U.lesson(
    "reading", "পড়া: কক্সবাজারে তিন দিন", "Reading: three days in Cox's Bazar",
    text=("Last month my family went to Cox's Bazar for three days. We left Dhaka at night by bus and arrived early in the "
          "morning. First we found a small hotel near the beach. Then we walked on the sand and my little brother swam in "
          "the sea. In the afternoon it rained, so we stayed in the hotel and played cards. The next day we went to Inani "
          "Beach and took a lot of photos. We ate fresh fish every evening. On the last day my mother bought some gifts at "
          "the market. In the end we came back home tired but very happy.",
          "গত মাসে আমার পরিবার তিন দিনের জন্য কক্সবাজার গিয়েছিল। আমরা রাতে বাসে ঢাকা ছেড়ে ভোরে পৌঁছেছিলাম। প্রথমে সৈকতের কাছে "
          "একটা ছোট হোটেল খুঁজে নিলাম। তারপর বালুর ওপর হাঁটলাম, আর আমার ছোট ভাই সমুদ্রে সাঁতার কাটল। বিকেলে বৃষ্টি হলো, তাই আমরা "
          "হোটেলে থেকে তাস খেললাম। পরের দিন ইনানী সৈকতে গিয়ে অনেক ছবি তুললাম। প্রতি সন্ধ্যায় আমরা তাজা মাছ খেতাম। শেষ দিনে মা "
          "বাজার থেকে কিছু উপহার কিনলেন। শেষ পর্যন্ত আমরা ক্লান্ত কিন্তু খুব খুশি হয়ে বাড়ি ফিরলাম।",
          "A family spent three days in Cox's Bazar: a night bus from Dhaka, a hotel near the beach, rain in the afternoon, "
          "photos at Inani Beach, fresh fish every evening, gifts on the last day, and a happy return home."))
L.noun("gift", "গিফট", "উপহার", "something you give to a person, for example on a birthday",
       ("I bought a gift for my sister.", "আমি বোনের জন্য একটা উপহার কিনেছিলাম।", "I paid for a present for my sister."), plural="gifts")
L.noun("hotel", "হোটেল", "হোটেল (থাকার জায়গা)", "a building where you pay to sleep when you travel",
       ("Our hotel was near the sea.", "আমাদের হোটেল সমুদ্রের কাছে ছিল।", "The place where we slept was close to the sea."), plural="hotels")
L.verb("find", "ফাইন্ড", "খুঁজে পাওয়া", "to see or get something after looking for it",
       ("We found a cheap hotel near the beach.", "আমরা সৈকতের কাছে একটা সস্তা হোটেল খুঁজে পেয়েছিলাম।",
        "We got a low-price place to stay close to the beach."), s3="finds", ing="finding", past="found", forms=["found"])
L.phrase("the next day", "দ্য নেক্সট ডে", "পরের দিন", "the day after the one we are talking about",
         ("The next day we went to the hills.", "পরের দিন আমরা পাহাড়ে গেলাম।", "On the following day our trip was to the hills."))
L.tf("reading", "পরিবারটা দিনে বাসে ঢাকা ছেড়েছিল।", "The family left Dhaka by bus during the day.", False,
     "লেখায় আছে: We left Dhaka at night — রাতে, দিনে নয়।", "The text says: We left Dhaka at night — not in the day.")
L.mcq("reading", "বৃষ্টির সময় তারা কী করেছিল?", "What did they do when it rained?",
      ["They swam in the sea.", "They stayed in the hotel and played cards.", "They went to the market."], 1,
      "it rained, so we stayed in the hotel and played cards।", "it rained, so we stayed in the hotel and played cards.")
L.tf("reading", "মা শেষ দিনে উপহার কিনেছিলেন।", "The mother bought gifts on the last day.", True,
     "On the last day my mother bought some gifts।", "On the last day my mother bought some gifts.")

# ------------------------------------------------------------------ listening
L = U.lesson(
    "listening", "শোনা: ছুটির পরে অফিসে", "Listening: back at the office after a holiday",
    script=[
        ("A", "Hi Tania! How was your holiday?", "হাই তানিয়া! তোমার ছুটি কেমন কাটল?", "Hi Tania! Did your days off go well?"),
        ("B", "It was great, thanks! I went to Sylhet with my husband.", "দারুণ, ধন্যবাদ! আমি স্বামীর সাথে সিলেট গিয়েছিলাম।",
         "Very good, thank you! My husband and I travelled to Sylhet."),
        ("A", "How did you travel?", "কীভাবে গেলে?", "Did you go by bus, train or plane?"),
        ("B", "We took the train. It left at seven in the morning and arrived at three.",
         "আমরা ট্রেনে গিয়েছিলাম। সকাল সাতটায় ছেড়ে তিনটায় পৌঁছেছিল।", "On the train: it went at 7 am and got there at 3 pm."),
        ("A", "What did you see there?", "সেখানে কী কী দেখলে?", "Which places did you visit?"),
        ("B", "We visited a tea garden and saw a beautiful lake. I took a lot of photos.",
         "আমরা একটা চা-বাগানে গিয়েছিলাম আর একটা সুন্দর লেক দেখেছিলাম। অনেক ছবি তুলেছি।",
         "A tea garden and a lovely lake, and I made many pictures."),
        ("A", "Lucky you! I stayed at home and cleaned the flat.", "তুমি ভাগ্যবান! আমি বাসায় থেকে ফ্ল্যাট পরিষ্কার করেছি।",
         "You were lucky! I spent the time cleaning my home."),
    ])
L.noun("tea garden", "টি গার্ডেন", "চা-বাগান", "a big farm on the hills where tea grows",
       ("There are many tea gardens in Sylhet.", "সিলেটে অনেক চা-বাগান আছে।", "Sylhet has a lot of farms where tea grows."),
       plural="tea gardens")
L.noun("lake", "লেক", "হ্রদ, বড় জলাশয়", "a large area of water with land all around it",
       ("We saw a beautiful lake.", "আমরা একটা সুন্দর লেক দেখেছিলাম।", "There was a lovely area of water in front of us."), plural="lakes")
L.phrase("Lucky you!", "লাকি ইউ", "তুমি ভাগ্যবান!", "Good things happened to you!",
         ("You went to Sylhet? Lucky you!", "তুমি সিলেট গিয়েছিলে? তুমি ভাগ্যবান!", "You visited Sylhet? That was good for you!"))
L.listen("শুনুন: তানিয়া কার সাথে সিলেট গিয়েছিল?", "Listen: who did Tania go to Sylhet with?",
         "It was great, thanks! I went to Sylhet with my husband.", ["with her husband", "with her sister", "with her boss"], 0,
         "I went to Sylhet with my husband — স্বামীর সাথে।", "I went to Sylhet with my husband.")
L.listen("শুনুন: ট্রেন কয়টায় পৌঁছেছিল?", "Listen: what time did the train arrive?",
         "We took the train. It left at seven in the morning and arrived at three.", ["at three", "at seven", "at eleven"], 0,
         "arrived at three — তিনটায় পৌঁছেছিল; seven হলো ছাড়ার সময়।", "arrived at three; seven was when it left.")
L.listen("শুনুন: অন্যজন ছুটিতে কী করেছিল?", "Listen: what did the other person do on the holiday?",
         "Lucky you! I stayed at home and cleaned the flat.", ["went to a lake", "cleaned the flat", "visited a tea garden"], 1,
         "I stayed at home and cleaned the flat — বাসায় থেকে ফ্ল্যাট পরিষ্কার।", "I stayed at home and cleaned the flat.")

# ------------------------------------------------------------------ writing
L = U.lesson(
    "writing", "লেখা: আমার শেষ ছুটি", "Writing: my last holiday",
    task=("আপনার শেষ ছুটি বা কোনো ভ্রমণ নিয়ে ৬-৮টি বাক্য লিখুন (প্রায় ৫০ শব্দ): কবে ও কোথায় গিয়েছিলেন, কার সাথে, কীভাবে, "
          "কী কী করেছিলেন (first, then, after that), আর কেমন লেগেছিল। অতীত রূপ ব্যবহার করুন।",
          "Write 6-8 sentences (about 50 words) about your last holiday or a trip: when and where you went, who with, how, "
          "what you did (first, then, after that) and how you felt. Use past forms."),
    min_words=50,
    checks=[(["last ", "ago", "yesterday", "in 20"], "কবে গিয়েছিলেন লিখেছেন", "You said when"),
            (["went", "travelled", "visited"], "কোথায় গিয়েছিলেন (went/visited)", "You said where (went/visited)"),
            (["with my", "with our", "with a friend", "alone"], "কার সাথে লিখেছেন", "You said who with"),
            (["first", "then", "after that", "in the end"], "ক্রমের শব্দ ব্যবহার করেছেন", "You used order words"),
            (["felt", "was great", "was beautiful", "had a good time", "enjoyed", "was happy", "were happy"],
             "কেমন লেগেছিল লিখেছেন", "You said how you felt")],
    model=("Two months ago I went to Rangamati with my friends. We travelled by bus and arrived in the afternoon. First we "
           "found a cheap hotel. Then we took a boat on Kaptai Lake and saw small islands. After that we ate fish curry at a "
           "local restaurant. I took a lot of photos. In the end we came back on Sunday. I felt tired but very happy.",
           "দুই মাস আগে আমি বন্ধুদের সাথে রাঙামাটি গিয়েছিলাম। আমরা বাসে গিয়ে বিকেলে পৌঁছেছিলাম। প্রথমে একটা সস্তা হোটেল খুঁজে নিলাম। "
           "তারপর কাপ্তাই লেকে নৌকায় চড়ে ছোট ছোট দ্বীপ দেখলাম। এরপর একটা স্থানীয় রেস্তোরাঁয় মাছের তরকারি খেলাম। আমি অনেক ছবি তুলেছি। "
           "শেষে আমরা রবিবার ফিরে এলাম। আমি ক্লান্ত কিন্তু খুব খুশি ছিলাম।",
           "Two months ago the writer went to Rangamati by bus with friends: a cheap hotel, a boat on Kaptai Lake, fish curry, "
           "many photos, back on Sunday, tired but happy."))
L.sentence("Two months ago I went to Rangamati.", "টু মান্থস অ্যাগো আই ওয়েন্ট টু রাঙামাটি", "দুই মাস আগে আমি রাঙামাটি গিয়েছিলাম।",
           "My trip to Rangamati was two months before now.",
           ("Two months ago I went to Rangamati with my friends.", "দুই মাস আগে আমি বন্ধুদের সাথে রাঙামাটি গিয়েছিলাম।",
            "My trip to Rangamati with my friends was two months before now."))
L.sentence("We took a boat on the lake.", "উই টুক আ বোট অন দ্য লেক", "আমরা লেকে নৌকায় চড়েছিলাম।",
           "We rode across the water in a small boat.",
           ("After lunch we took a boat on the lake.", "দুপুরের খাবারের পরে আমরা লেকে নৌকায় চড়েছিলাম।",
            "After our midday meal we rode across the water in a small boat."))

# ------------------------------------------------------------------ speaking
L = U.lesson(
    "speaking", "বলা: আপনার সপ্তাহান্ত কেমন কাটল?", "Speaking: how was your weekend?",
    task=("জোরে বলুন: একজন সহকর্মীকে জিজ্ঞেস করুন তার সপ্তাহান্ত কেমন কাটল, তারপর নিজের গত শুক্র ও শনিবারের কথা বলুন — "
          "কোথায় গিয়েছিলেন, কী করেছিলেন, কী খেয়েছিলেন, আর কেমন লেগেছিল। অন্তত চারটা অতীত ক্রিয়া ব্যবহার করুন।",
          "Say aloud: ask a colleague how their weekend was, then talk about your last Friday and Saturday — where you went, "
          "what you did, what you ate and how you felt. Use at least four past verbs."),
    checks=[(["how was your weekend", "how was your holiday", "what did you do"], "প্রশ্ন করেছেন", "You asked a question"),
            (["last friday", "last saturday", "last weekend", "on friday", "on saturday"], "দিনের নাম বলেছেন", "You named the days"),
            (["went", "visited", "stayed", "watched", "met", "saw"], "কী করেছিলেন বলেছেন", "You said what you did"),
            (["ate", "had"], "কী খেয়েছিলেন বলেছেন", "You said what you ate"),
            (["felt", "it was", "enjoyed", "had a good time"], "কেমন লেগেছিল বলেছেন", "You said how it was")],
    model=("How was your weekend, Imran? My weekend was nice. Last Friday I visited my aunt in Mirpur. We had chicken "
           "biryani for lunch. On Saturday I stayed at home and watched a cricket match. I felt relaxed. It was a good weekend.",
           "ইমরান, তোমার সপ্তাহান্ত কেমন কাটল? আমার সপ্তাহান্ত ভালো কেটেছে। গত শুক্রবার আমি মিরপুরে খালার বাসায় গিয়েছিলাম। "
           "দুপুরে আমরা মুরগির বিরিয়ানি খেয়েছিলাম। শনিবার বাসায় থেকে একটা ক্রিকেট ম্যাচ দেখেছিলাম। বেশ আরাম লেগেছিল। ভালো সপ্তাহান্ত ছিল।",
           "The speaker asks Imran about his weekend, then says they visited an aunt in Mirpur on Friday, had chicken biryani, "
           "watched cricket at home on Saturday and felt relaxed."))
L.phrase("Did you have a nice weekend?", "ডিড ইউ হ্যাভ আ নাইস উইকেন্ড", "আপনার সপ্তাহান্ত ভালো কেটেছে তো?",
         "Were your days off good?",
         ("Good morning, Rafi! Did you have a nice weekend?", "শুভ সকাল, রাফি! তোমার সপ্তাহান্ত ভালো কেটেছে তো?",
          "Good morning, Rafi! Were your days off good?"))
L.sentence("On Saturday I watched a cricket match.", "অন স্যাটারডে আই ওয়াচড আ ক্রিকেট ম্যাচ", "শনিবার আমি একটা ক্রিকেট ম্যাচ দেখেছিলাম।",
           "I saw a cricket game on Saturday.",
           ("On Saturday I watched a cricket match with my brother.", "শনিবার আমি ভাইয়ের সাথে একটা ক্রিকেট ম্যাচ দেখেছিলাম।",
            "My brother and I saw a cricket game on Saturday."))

# ------------------------------------------------------------------ unit test
T = U.test
T.mcq("vocab", "'arrive' মানে কী?", "What does 'arrive' mean?", ["পৌঁছানো / to reach a place", "ছেড়ে যাওয়া / to go away",
      "ভুলে যাওয়া / to not remember"], 0, "arrive = পৌঁছানো।", "arrive = to reach a place.")
T.mcq("vocab", "'buy'-এর অতীত রূপ কোনটা?", "What is the past of 'buy'?", ["buyed", "bought", "brought"], 1,
      "buy → bought। brought হলো bring-এর অতীত।", "buy → bought. brought is the past of bring.")
T.mcq("vocab", "'take'-এর অতীত রূপ কোনটা?", "What is the past of 'take'?", ["took", "taked", "taken"], 0,
      "take → took।", "take → took.")
T.gap("grammar", "বন্ধনীর ক্রিয়ার অতীত রূপ লিখুন: (plan)", "Write the past form: (plan)", "We ___ a trip to Bandarban.", ["planned"],
      "ছোট শব্দে শেষ ব্যঞ্জন দুবার: plan → planned।", "Short word, double the last consonant: plan → planned.")
T.gap("grammar", "বন্ধনীর ক্রিয়ার অতীত রূপ লিখুন: (go)", "Write the past form: (go)", "Last year she ___ to India.", ["went"],
      "go → went (অনিয়মিত)।", "go → went (irregular).")
T.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["He wented home.", "He go home yesterday.", "He went home yesterday."], 2,
      "went-এর পরে আর -ed নয়।", "went never takes -ed.")
T.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["They was at the beach.", "They were at the beach.", "They is at the beach yesterday."], 1,
      "they → were।", "they → were.")
T.listen("শুনুন: তারা কবে ফিরেছিল?", "Listen: when did they come back?", "We came back on Monday night, very tired.",
         ["on Monday night", "on Sunday morning", "on Friday night"], 0, "on Monday night = সোমবার রাতে।", "on Monday night.")
T.listen("শুনুন: সে সৈকতে কী করেছিল?", "Listen: what did she do at the beach?", "At the beach I took a lot of photos of the sea.",
         ["She swam.", "She took photos.", "She bought gifts."], 1, "I took a lot of photos — ছবি তুলেছিল।", "I took a lot of photos.")
T.listen("শুনুন: সে কত দিন আগে রাজশাহী গিয়েছিল?", "Listen: how long ago did he visit Rajshahi?", "I visited Rajshahi three weeks ago.",
         ["three days ago", "three weeks ago", "three years ago"], 1, "three weeks ago = তিন সপ্তাহ আগে।", "three weeks ago.")
T.tf("reading", "পড়ুন: 'Last Friday Mina stayed at home. She cooked and watched TV.' — মিনা শুক্রবার বাইরে গিয়েছিল।",
     "Read: 'Last Friday Mina stayed at home. She cooked and watched TV.' — Mina went out on Friday.", False,
     "She stayed at home — বাসায় ছিল, বাইরে যায়নি।", "She stayed at home — she did not go out.")
T.mcq("reading", "পড়ুন: 'First we had tea, then we climbed the hill.' — চায়ের পরে তারা কী করেছিল?",
      "Read: 'First we had tea, then we climbed the hill.' — What did they do after the tea?",
      ["They climbed the hill.", "They had lunch.", "They went home."], 0, "then we climbed the hill।", "then we climbed the hill.")
T.type("writing", "ইংরেজিতে লিখুন: 'আমি গতকাল আমার বন্ধুর সাথে দেখা করেছিলাম।' (I met …)",
       "Write in English: 'I saw my friend yesterday.' (start with I met)",
       ["I met my friend yesterday.", "I met my friend yesterday", "Yesterday I met my friend."],
       "meet → met; yesterday শেষে বা শুরুতে।", "meet → met; yesterday at the end or the start.")
T.order("writing", "শব্দ সাজিয়ে বাক্য বানান।", "Put the words in order to make a sentence.",
        ["We", "arrived", "in", "Sylhet", "two", "days", "ago."], "কর্তা + ক্রিয়া + জায়গা + সময় (ago শেষে)।",
        "Subject + verb + place + time (ago at the end).")

if __name__ == "__main__":
    U.save()
