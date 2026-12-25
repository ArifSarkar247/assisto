from enlib import Unit

U = Unit(5, "আমার দিন: দৈনিক রুটিন ও সময়", "My day: daily routine and time",
         "সময় জিজ্ঞেস করতে ও বলতে পারবেন (o'clock, half past, quarter to/past, am/pm), সপ্তাহের দিনের নাম বলতে পারবেন, "
         "নিজের ও অন্যের দৈনিক রুটিন সহজ বর্তমান কালে বলতে পারবেন (I work / he works), আর always, usually, sometimes, never "
         "ঠিক জায়গায় বসাতে পারবেন।",
         "Ask and tell the time (o'clock, half past, quarter to/past, am/pm), name the days of the week, describe your own and "
         "another person's daily routine in the present simple (I work / he works), and put always, usually, sometimes and "
         "never in the right place.")

# ------------------------------------------------------------------ vocab 1: routine
L = U.lesson("vocab", "শব্দ: প্রতিদিনের কাজ", "Words: things we do every day",
             intro=("ঘুম থেকে ওঠা থেকে ঘুমাতে যাওয়া পর্যন্ত — প্রতিদিনের কাজগুলো ইংরেজিতে বলতে শিখুন। অনেক কাজ দুই-তিন শব্দে বলা হয় "
                    "(get up, go to bed); পুরোটা একসাথে মুখস্থ করুন।",
                    "From getting up to going to bed — learn to say your everyday actions in English. Many actions use two or "
                    "three words (get up, go to bed); learn them as one piece."))
L.verb("get up", "গেট আপ", "ঘুম থেকে ওঠা", "to leave your bed after sleeping",
       ("I get up early.", "আমি সকাল সকাল ঘুম থেকে উঠি।", "I leave my bed at the start of the day."),
       s3="gets up", ing="getting up", past="got up")
L.verb("have breakfast", "হ্যাভ ব্রেকফাস্ট", "সকালের নাশতা করা", "to eat the first meal of the day",
       ("We have breakfast at home.", "আমরা বাসায় নাশতা করি।", "We eat our morning meal in our house."),
       s3="has breakfast", ing="having breakfast", past="had breakfast")
L.verb("go to work", "গো টু ওয়ার্ক", "কাজে যাওয়া", "to travel to your job",
       ("My father goes to work by bus.", "আমার বাবা বাসে করে কাজে যান।", "Dad takes the bus to his job."),
       s3="goes to work", ing="going to work", past="went to work")
L.verb("come home", "কাম হোম", "বাসায় ফেরা", "to arrive back at your house",
       ("I come home in the evening.", "আমি সন্ধ্যায় বাসায় ফিরি।", "I am back at my house after work, in the evening."),
       s3="comes home", ing="coming home", past="came home")
L.verb("cook a meal", "কুক আ মিল", "রান্না করা", "to make food hot and ready to eat",
       ("My mother cooks rice and fish.", "আমার মা ভাত আর মাছ রান্না করেন।", "Mum makes rice and fish for us."),
       s3="cooks a meal", ing="cooking a meal", past="cooked a meal")
L.verb("eat", "ইট", "খাওয়া", "to put food in your mouth and swallow it",
       ("We eat lunch at two o'clock.", "আমরা দুপুর দুইটায় খাবার খাই।", "Our midday meal is at 2 pm."),
       s3="eats", ing="eating", past="ate")
L.noun("lunch", "লাঞ্চ", "দুপুরের খাবার", "the meal in the middle of the day",
       ("We have lunch at home on Friday.", "শুক্রবার আমরা বাসায় দুপুরের খাবার খাই।", "Each Friday we eat our midday meal in our house."),
       plural="lunches")
L.noun("dinner", "ডিনার", "রাতের খাবার", "the main meal in the evening",
       ("We have dinner at nine.", "আমরা নয়টায় রাতের খাবার খাই।", "Our evening meal is at 9 pm."), plural="dinners")
L.verb("sleep", "স্লিপ", "ঘুমানো", "to rest with your eyes closed, usually at night",
       ("I sleep at eleven o'clock.", "আমি এগারোটায় ঘুমাই।", "I go to bed at 11 pm."), s3="sleeps", ing="sleeping", past="slept")
L.verb("say prayers", "সে প্রেয়ার্স", "নামাজ পড়া, প্রার্থনা করা", "to pray to God",
       ("My father says his prayers at the mosque.", "আমার বাবা মসজিদে নামাজ পড়েন।", "Dad prays at the mosque."),
       s3="says prayers", ing="saying prayers", past="said prayers")
L.verb("take a shower", "টেক আ শাওয়ার", "গোসল করা", "to wash your body under running water",
       ("I take a shower every morning.", "আমি প্রতিদিন সকালে গোসল করি।", "I wash my body each morning."),
       s3="takes a shower", ing="taking a shower", past="took a shower")
L.verb("walk", "ওয়াক", "হাঁটা, হেঁটে যাওয়া", "to move on foot",
       ("I walk to school.", "আমি হেঁটে স্কুলে যাই।", "I go to school on foot."), s3="walks", ing="walking", past="walked")
L.verb("go to bed", "গো টু বেড", "ঘুমাতে যাওয়া", "to lie down for the night",
       ("Rafi goes to bed late.", "রাফি দেরিতে ঘুমাতে যায়।", "Rafi lies down for the night after the usual time."),
       s3="goes to bed", ing="going to bed", past="went to bed")

# ------------------------------------------------------------------ vocab 2: time and days
L = U.lesson("vocab", "শব্দ: সময় ও সপ্তাহের দিন", "Words: time and the days of the week",
             intro=("ইংরেজিতে সময় বলার দুই উপায়: seven thirty বা half past seven। বাংলার 'সোয়া', 'সাড়ে', 'পৌনে' = quarter past, "
                    "half past, quarter to। দুপুর ১২টার আগে am, পরে pm। বাংলাদেশে শুক্রবার সাপ্তাহিক ছুটি।",
                    "English tells the time in two ways: seven thirty or half past seven. Bangla 'soa', 'sare', 'poune' = "
                    "quarter past, half past, quarter to. Before 12 noon say am, after it pm. In Bangladesh Friday is the "
                    "weekly holiday."))
L.noun("time", "টাইম", "সময়", "what the clock shows: hours and minutes",
       ("It is time for lunch.", "এখন দুপুরের খাবারের সময়।", "Lunch should start now."), plural="times")
L.word("adv", "o'clock", "ওক্লক", "-টা বাজে (ঠিক ঘণ্টায়)", "used for an exact hour: seven o'clock = 7:00",
       ("It is seven o'clock.", "এখন সাতটা বাজে।", "The time is 7:00."))
L.phrase("half past", "হাফ পাস্ট", "সাড়ে (ঘণ্টার পরে ৩০ মিনিট)", "thirty minutes after the hour: half past nine = 9:30",
         ("The class starts at half past nine.", "ক্লাস সাড়ে নয়টায় শুরু হয়।", "Class begins at 9:30."))
L.phrase("quarter past", "কোয়ার্টার পাস্ট", "সোয়া (ঘণ্টার পরে ১৫ মিনিট)", "fifteen minutes after the hour: quarter past eight = 8:15",
         ("It is quarter past eight.", "এখন সোয়া আটটা।", "The time is 8:15."))
L.phrase("quarter to", "কোয়ার্টার টু", "পৌনে (ঘণ্টার ১৫ মিনিট আগে)", "fifteen minutes before the hour: quarter to ten = 9:45",
         ("The bus comes at quarter to ten.", "বাস পৌনে দশটায় আসে।", "The bus arrives at 9:45."))
L.phrase("am · pm", "এ এম · পি এম", "am = রাত ১২টা থেকে দুপুর ১২টা; pm = দুপুর ১২টা থেকে রাত ১২টা",
         "am = from midnight to noon; pm = from noon to midnight",
         ("I get up at 6 am.", "আমি সকাল ৬টায় ঘুম থেকে উঠি।", "I leave my bed at 6 in the morning."))
L.noun("day", "ডে", "দিন", "a time of twenty-four hours; also the light part of it",
       ("I work six days a week.", "আমি সপ্তাহে ছয় দিন কাজ করি।", "I have one free day each week."), plural="days")
L.noun("week", "উইক", "সপ্তাহ", "seven days together",
       ("There are seven days in a week.", "এক সপ্তাহে সাত দিন।", "One week has 7 days."), plural="weeks")
L.noun("Friday", "ফ্রাইডে", "শুক্রবার", "Friday, the weekly holiday in Bangladesh",
       ("On Friday we go to the mosque.", "শুক্রবার আমরা মসজিদে যাই।", "Every Friday we visit the mosque."), plural="Fridays")
L.phrase("Saturday, Sunday, Monday", "স্যাটারডে, সানডে, মানডে", "শনিবার, রবিবার, সোমবার",
         "three days of the week: Saturday, Sunday and Monday",
         ("I have English class on Sunday and Monday.", "রবিবার আর সোমবার আমার ইংরেজি ক্লাস।", "My English lessons are on Sunday and Monday."))
L.phrase("Tuesday, Wednesday, Thursday", "টিউজডে, ওয়েনজডে, থার্সডে", "মঙ্গলবার, বুধবার, বৃহস্পতিবার",
         "the middle days of the week: Tuesday, Wednesday and Thursday",
         ("We have English class from Sunday to Thursday.", "রবিবার থেকে বৃহস্পতিবার আমাদের ইংরেজি ক্লাস হয়।",
          "Our English lessons run from Sunday until Thursday."))
L.word("adv", "early", "আর্লি", "সকাল সকাল, আগে আগে", "before the usual or planned time",
       ("My mother gets up early.", "আমার মা সকাল সকাল ঘুম থেকে ওঠেন।", "Mum leaves her bed at the start of the day."))
L.word("adv", "late", "লেট", "দেরিতে, দেরি", "after the right or usual time",
       ("The bus is late again.", "বাসটা আবার দেরি করছে।", "Once more the bus is behind time."))
L.verb("wake up", "ওয়েক আপ", "ঘুম ভাঙা, জেগে ওঠা", "to stop sleeping and open your eyes",
       ("I wake up at five, but I get up at six.", "আমার পাঁচটায় ঘুম ভাঙে, কিন্তু ছয়টায় বিছানা ছাড়ি।",
        "My eyes open at 5 am, but I leave my bed at 6 am."), s3="wakes up", ing="waking up", past="woke up")
L.noun("weekend", "উইকেন্ড", "সাপ্তাহিক ছুটি (বাংলাদেশে সাধারণত শুক্র ও শনিবার)", "the days at the end of the week when many people rest",
       ("We visit my grandmother at the weekend.", "সাপ্তাহিক ছুটিতে আমরা নানুর বাসায় যাই।", "On our days off we go to see Grandma."),
       plural="weekends")
L.noun("clock", "ক্লক", "ঘড়ি (দেয়ালের বা টেবিলের)", "a machine on a wall or table that shows the time",
       ("The clock says ten o'clock.", "ঘড়িতে দশটা বাজে।", "The time on the clock is 10:00."), plural="clocks")

# ------------------------------------------------------------------ phrases
L = U.lesson("phrases", "বাক্যাংশ: সময় জিজ্ঞেস করা ও বলা", "Phrases: asking and telling the time")
L.phrase("What time is it?", "হোয়াট টাইম ইজ ইট", "কয়টা বাজে?", "Can you tell me the time?",
         ("Excuse me, what time is it?", "শুনছেন, কয়টা বাজে?", "Sorry, can you tell me the time?"))
L.phrase("It's half past seven.", "ইটস হাফ পাস্ট সেভেন", "এখন সাড়ে সাতটা।", "The time is 7:30.",
         ("It's half past seven. We are late!", "এখন সাড়ে সাতটা। আমাদের দেরি হয়ে গেছে!", "The time is 7:30 and we are behind time!"))
L.phrase("What time do you get up?", "হোয়াট টাইম ডু ইউ গেট আপ", "আপনি কয়টায় ঘুম থেকে ওঠেন?", "At what hour do you leave your bed?",
         ("Rina, what time do you get up?", "রিনা, তুমি কয়টায় ঘুম থেকে ওঠো?", "Rina, at what hour do you leave your bed?"))
L.phrase("at six o'clock", "অ্যাট সিক্স ওক্লক", "ছয়টায়", "at 6:00 exactly",
         ("I get up at six o'clock.", "আমি ছয়টায় ঘুম থেকে উঠি।", "I leave my bed at 6:00."))
L.phrase("in the afternoon", "ইন দি আফটারনুন", "দুপুরে, বিকেলে", "during the part of the day after lunch",
         ("I walk in the park in the afternoon.", "আমি বিকেলে পার্কে হাঁটি।", "After lunch I take a walk among the trees."))
L.phrase("in the morning", "ইন দ্য মর্নিং", "সকালে", "during the early part of the day",
         ("I drink tea in the morning.", "আমি সকালে চা খাই।", "Each day starts with tea for me."))
L.phrase("at night", "অ্যাট নাইট", "রাতে", "when it is dark, after the evening",
         ("We sleep at night.", "আমরা রাতে ঘুমাই।", "We rest in the dark hours."))
L.phrase("on Friday", "অন ফ্রাইডে", "শুক্রবারে", "on the day called Friday",
         ("We eat lunch at home on Friday.", "শুক্রবারে আমরা বাসায় দুপুরের খাবার খাই।", "Each Friday we have our midday meal in our house."))
L.phrase("from nine to five", "ফ্রম নাইন টু ফাইভ", "নয়টা থেকে পাঁচটা", "between 9 am and 5 pm",
         ("I work from nine to five.", "আমি নয়টা থেকে পাঁচটা কাজ করি।", "My job hours are 9 am until 5 pm."))
L.phrase("What day is it today?", "হোয়াট ডে ইজ ইট টুডে", "আজ কী বার?", "Which day of the week is it now?",
         ("Rafi, what day is it today?", "রাফি, আজ কী বার?", "Rafi, which day of the week is it now?"))

# ------------------------------------------------------------------ sentences
L = U.lesson("sentences", "বাক্য: আমার আর অন্যদের দিন", "Sentences: my day and other people's days")
L.sentence("I get up at half past six.", "আই গেট আপ অ্যাট হাফ পাস্ট সিক্স", "আমি সাড়ে ছয়টায় ঘুম থেকে উঠি।", "I leave my bed at 6:30.",
           ("I get up at half past six and say my prayers.", "আমি সাড়ে ছয়টায় উঠি আর নামাজ পড়ি।", "I leave my bed at 6:30 and pray."))
L.sentence("My father goes to work at eight.", "মাই ফাদার গোজ টু ওয়ার্ক অ্যাট এইট", "আমার বাবা আটটায় কাজে যান।", "Dad leaves for his job at 8 am.",
           ("My father goes to work at eight by bus.", "আমার বাবা আটটায় বাসে করে কাজে যান।", "Dad takes the bus to his job at 8 am."))
L.sentence("My mother cooks dinner every evening.", "মাই মাদার কুকস ডিনার এভ্রি ইভনিং", "আমার মা প্রতিদিন সন্ধ্যায় রাতের খাবার রান্না করেন।",
           "Mum makes the evening meal each day.",
           ("My mother cooks dinner every evening at seven.", "আমার মা প্রতিদিন সন্ধ্যা সাতটায় রাতের খাবার রান্না করেন।",
            "Mum makes the evening meal each day at 7 pm."))
L.sentence("Karim finishes work at five.", "করিম ফিনিশেস ওয়ার্ক অ্যাট ফাইভ", "করিম পাঁচটায় কাজ শেষ করেন।", "Karim's job ends at 5 pm.",
           ("Karim finishes work at five and comes home at six.", "করিম পাঁচটায় কাজ শেষ করেন আর ছয়টায় বাসায় ফেরেন।",
            "Karim's job ends at 5 pm and he is back home at 6 pm."))
L.sentence("We always have dinner at nine.", "উই অলওয়েজ হ্যাভ ডিনার অ্যাট নাইন", "আমরা সবসময় নয়টায় রাতের খাবার খাই।",
           "Every day, our evening meal is at 9 pm.",
           ("We always have dinner at nine at home.", "আমরা সবসময় নয়টায় বাসায় রাতের খাবার খাই।",
            "Every day our evening meal is at 9 pm in our house."))
L.sentence("He never sleeps in the afternoon.", "হি নেভার স্লিপস ইন দি আফটারনুন", "সে কখনো দুপুরে ঘুমায় না।",
           "He does not rest after lunch at all.",
           ("He never sleeps in the afternoon because he works.", "সে কখনো দুপুরে ঘুমায় না, কারণ সে কাজ করে।",
            "He does not rest after lunch, because he is at his job."))
L.sentence("Rina gets up early on Sunday.", "রিনা গেটস আপ আর্লি অন সানডে", "রিনা রবিবার সকাল সকাল ঘুম থেকে ওঠে।",
           "On Sunday Rina leaves her bed at the start of the day.",
           ("Rina gets up early on Sunday and walks to school.", "রিনা রবিবার সকাল সকাল উঠে হেঁটে স্কুলে যায়।",
            "On Sunday Rina leaves her bed at dawn and goes to school on foot."))
L.sentence("It is quarter to nine.", "ইট ইজ কোয়ার্টার টু নাইন", "এখন পৌনে নয়টা।", "The time is 8:45.",
           ("It is quarter to nine and I am late for school.", "এখন পৌনে নয়টা, আর আমার স্কুলের দেরি হয়ে গেছে।",
            "The time is 8:45 and I am behind time for school."))

# ------------------------------------------------------------------ grammar: present simple, word order, frequency
L = U.lesson(
    "grammar", "ব্যাকরণ: present simple, শব্দের ক্রম ও always/never", "Grammar: present simple, word order and always/never",
    explain=(
        "১) প্রতিদিনের অভ্যাস, রুটিন বা সবসময় সত্য কথা বলতে present simple: I work, you work, we work, they work।\n"
        "২) he, she, it বা একজন মানুষ/একটা জিনিসের পরে ক্রিয়ার শেষে -s লাগে: he works, Mina cooks, the bus comes। "
        "বাংলাভাষীরা প্রায়ই এই -s ভুলে যান — 'He work in a bank' ভুল, 'He works in a bank' ঠিক।\n"
        "৩) বানানের নিয়ম: -sh, -ch, -s, -x, -o শেষে -es (wash → washes, watch → watches, go → goes); ব্যঞ্জন + y শেষে "
        "y বাদ দিয়ে -ies (study → studies); have → has।\n"
        "৪) শব্দের ক্রম: বাংলায় ক্রিয়া শেষে বসে ('আমি ভাত খাই'), কিন্তু ইংরেজিতে কর্তা + ক্রিয়া + কর্ম (S-V-O): I eat rice। "
        "'I rice eat' ভুল। সময় ও জায়গা সাধারণত শেষে: I eat rice at home every day।\n"
        "৫) always (সবসময়), usually (সাধারণত), sometimes (মাঝে মাঝে), never (কখনো না) সাধারণ ক্রিয়ার আগে বসে: "
        "I always get up early। কিন্তু be (am, is, are)-এর পরে: He is always late।\n"
        "৬) never নিজেই না-বোধক, তাই সাথে not লাগে না: 'I never don't sleep late' ভুল, 'I never sleep late' ঠিক।",
        "1) Use the present simple for habits, routines and things that are always true: I work, you work, we work, they work.\n"
        "2) After he, she, it or one person or thing the verb takes -s: he works, Mina cooks, the bus comes. Bangla speakers "
        "often forget this -s — 'He work in a bank' is wrong, 'He works in a bank' is right.\n"
        "3) Spelling: after -sh, -ch, -s, -x, -o add -es (wash → washes, watch → watches, go → goes); after a consonant + y "
        "change y to -ies (study → studies); have → has.\n"
        "4) Word order: Bangla puts the verb at the end ('ami bhat khai'), English uses subject + verb + object (S-V-O): "
        "I eat rice. 'I rice eat' is wrong. Time and place usually go last: I eat rice at home every day.\n"
        "5) always, usually, sometimes and never go before a normal verb: I always get up early. But after be "
        "(am, is, are): He is always late.\n"
        "6) never is already negative, so it takes no not: 'I never don't sleep late' is wrong, 'I never sleep late' is right."),
    table=[["I / you / we / they", "work", "wash", "study", "have"],
           ["he / she / it", "works", "washes", "studies", "has"],
           ["word order", "subject", "verb", "object", "time / place"],
           ["example", "I", "eat", "rice", "every day."]])
L.phrase("I work · he works", "আই ওয়ার্ক · হি ওয়ার্কস", "আমি কাজ করি · সে কাজ করে (he/she/it-এর পরে -s)",
         "present simple: the verb takes -s after he, she and it",
         ("I work in a shop and he works in a bank.", "আমি একটা দোকানে কাজ করি আর সে একটা ব্যাংকে কাজ করে।",
          "My job is at a shop; his job is at a bank."))
L.phrase("she washes · he goes", "শি ওয়াশেস · হি গোজ", "শব্দের শেষে sh, ch, s, x বা o থাকলে -es যোগ হয়: সে ধোয় = she washes, সে যায় = he goes",
         "add -es after sh, ch, s, x and o: washes, goes",
         ("Mina goes to school and Rafi goes to work.", "মিনা স্কুলে যায় আর রাফি কাজে যায়।", "Mina's day is at school; Rafi's day is at work."))
L.phrase("he studies · she has", "হি স্টাডিজ · শি হ্যাজ", "শেষে ব্যঞ্জনবর্ণ আর y থাকলে y বদলে -ies হয় (studies); আর have বদলে হয় has",
         "consonant + y becomes -ies; have becomes has",
         ("He studies at night and has breakfast late.", "সে রাতে পড়াশোনা করে আর দেরিতে নাশতা করে।",
          "He does his lessons in the dark hours and eats his morning meal after the usual time."))
L.phrase("I eat rice.", "আই ইট রাইস", "আমি ভাত খাই — ইংরেজিতে ক্রিয়া কর্তার ঠিক পরে (S-V-O)",
         "word order: the doer, then the action, then the thing",
         ("We eat rice and fish every day.", "আমরা প্রতিদিন ভাত আর মাছ খাই।", "Rice and fish are on our table each day."))
L.phrase("always · usually · sometimes", "অলওয়েজ · ইউজুয়ালি · সামটাইমস", "সবসময় · সাধারণত · মাঝে মাঝে",
         "how often: every time, most times, some of the time",
         ("I usually walk, but I sometimes take a rickshaw.", "আমি সাধারণত হাঁটি, তবে মাঝে মাঝে রিকশা নিই।",
          "Most days I go on foot, but some days I use a rickshaw."))
L.word("adv", "never", "নেভার", "কখনো না (সাথে আর not লাগে না)", "at no time; it already means not",
       ("He is never late.", "সে কখনো দেরি করে না।", "He is on time every day; he is never behind."))
L.gap("grammar", "cook-এর সঠিক রূপ লিখুন।", "Write the correct form of cook.", "My sister ___ dinner every day.", ["cooks"],
      "my sister = she (একজন), তাই ক্রিয়ায় -s: cooks।", "my sister = she (one person), so the verb takes -s: cooks.")
L.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["He go to school.", "He goes to school.", "He gos to school."], 1,
      "he-এর পরে -s, আর go-এর শেষে o তাই -es: goes।", "After he add -s; go ends in o, so -es: goes.")
L.mcq("grammar", "বাংলা 'আমি ভাত খাই' — ইংরেজিতে কোনটা ঠিক?", "Bangla 'ami bhat khai' — which English is correct?",
      ["I rice eat.", "I eat rice.", "Rice I eat."], 1,
      "ইংরেজিতে কর্তা + ক্রিয়া + কর্ম: I eat rice।", "English uses subject + verb + object: I eat rice.")
L.order("grammar", "শব্দ সাজিয়ে বাক্য বানান।", "Put the words in order to make a sentence.", ["I", "always", "get", "up", "early."],
        "always সাধারণ ক্রিয়ার (get up) আগে বসে।", "always goes before the normal verb (get up).")

# ------------------------------------------------------------------ reading
L = U.lesson(
    "reading", "পড়া: রুপার একটা দিন", "Reading: a day in Rupa's life",
    text=("Rupa is a nurse at a hospital in Mohakhali. Her day starts early. She gets up at half past five and says her "
          "prayers. Then she has breakfast with her family. She usually takes a bus to work, but sometimes she takes a "
          "rickshaw. Her work starts at seven o'clock and finishes at three. In the afternoon she sleeps for one hour. "
          "In the evening she cooks dinner for her children. On Friday she never goes to work. She stays at home with her family.",
          "রুপা মহাখালীর একটা হাসপাতালের নার্স। তার দিন শুরু হয় সকাল সকাল। সে সাড়ে পাঁচটায় ঘুম থেকে ওঠে আর নামাজ পড়ে। "
          "তারপর পরিবারের সাথে নাশতা করে। সে সাধারণত বাসে করে কাজে যায়, তবে মাঝে মাঝে রিকশা নেয়। তার কাজ সাতটায় শুরু হয় "
          "আর তিনটায় শেষ হয়। দুপুরে সে এক ঘণ্টা ঘুমায়। সন্ধ্যায় সে বাচ্চাদের জন্য রাতের খাবার রান্না করে। শুক্রবার সে কখনো "
          "কাজে যায় না। সে পরিবারের সাথে বাসায় থাকে।",
          "Rupa, a nurse in Mohakhali, gets up at 5:30, prays, has breakfast and goes to work by bus or rickshaw. She works "
          "from 7:00 to 3:00, rests for an hour, cooks dinner and spends Friday at home with her family."))
L.noun("hour", "আওয়ার", "ঘণ্টা", "sixty minutes",
       ("She sleeps for one hour.", "সে এক ঘণ্টা ঘুমায়।", "Her rest lasts sixty minutes."), plural="hours")
L.word("adv", "then", "দেন", "তারপর", "after that; next",
       ("I get up. Then I have breakfast.", "আমি ঘুম থেকে উঠি। তারপর নাশতা করি।", "First I leave my bed; after that I eat my morning meal."))
L.verb("stay", "স্টে", "থাকা (কোথাও থেকে যাওয়া)", "to remain in one place",
       ("On Friday I stay at home.", "শুক্রবার আমি বাসায় থাকি।", "Each Friday I remain in my house."), s3="stays", ing="staying", past="stayed")
L.noun("minute", "মিনিট", "মিনিট", "sixty seconds; a short time",
       ("The bus comes in ten minutes.", "বাস দশ মিনিটে আসবে।", "The bus will be here very soon, in 10 minutes."), plural="minutes")
L.tf("reading", "রুপা সাড়ে পাঁচটায় ঘুম থেকে ওঠে।", "Rupa gets up at half past five.", True,
     "লেখায় আছে: She gets up at half past five — সাড়ে পাঁচটা।", "The text says: She gets up at half past five.")
L.mcq("reading", "রুপার কাজ কয়টায় শুরু হয়?", "What time does Rupa's work start?", ["5:30", "7:00", "3:00"], 1,
      "Her work starts at seven o'clock = সাতটা।", "Her work starts at seven o'clock.")
L.tf("reading", "রুপা শুক্রবারে কাজে যায়।", "Rupa goes to work on Friday.", False,
     "On Friday she never goes to work — শুক্রবার সে কখনো কাজে যায় না।", "On Friday she never goes to work.")

# ------------------------------------------------------------------ listening
L = U.lesson(
    "listening", "শোনা: সাব্বিরের কাজের সময়", "Listening: Sabbir's working hours",
    script=[
        ("A", "Hi Sabbir! What time do you go to work?", "হাই সাব্বির! তুমি কয়টায় কাজে যাও?", "Hello Sabbir! When do you leave for your job?"),
        ("B", "I usually leave home at eight o'clock.", "আমি সাধারণত আটটায় বাসা থেকে বের হই।", "Most days I go out of my house at 8:00."),
        ("A", "And what time does your work start?", "আর তোমার কাজ কয়টায় শুরু হয়?", "And when does your job begin?"),
        ("B", "It starts at nine. I finish at five.", "নয়টায় শুরু হয়। আমি পাঁচটায় শেষ করি।", "It begins at 9:00 and ends at 5:00."),
        ("A", "Do you work on Saturday?", "তুমি কি শনিবার কাজ করো?", "Is Saturday a work day for you?"),
        ("B", "Yes, I work from Saturday to Thursday. Friday is my holiday.", "হ্যাঁ, শনিবার থেকে বৃহস্পতিবার কাজ করি। শুক্রবার আমার ছুটি।",
         "Yes, my work days are Saturday to Thursday; Friday is my free day."),
        ("A", "What do you do on Friday?", "শুক্রবার তুমি কী করো?", "How do you spend Friday?"),
        ("B", "I sleep late and play cricket with my friends.", "আমি দেরি করে ঘুমাই আর বন্ধুদের সাথে ক্রিকেট খেলি।",
         "I stay in bed longer and have a cricket game with my friends."),
    ])
L.verb("leave", "লিভ", "বের হওয়া, ছেড়ে যাওয়া", "to go out of a place",
       ("I leave home at eight o'clock.", "আমি আটটায় বাসা থেকে বের হই।", "I go out of my house at 8:00."),
       s3="leaves", ing="leaving", past="left")
L.noun("holiday", "হলিডে", "ছুটির দিন", "a free day away from work or school",
       ("Friday is my holiday.", "শুক্রবার আমার ছুটির দিন।", "I get Friday free from my job."), plural="holidays")
L.phrase("sleep late", "স্লিপ লেট", "দেরি করে ঘুমানো (সকালে দেরিতে ওঠা)", "to stay in bed after the usual time",
         ("On Friday I sleep late.", "শুক্রবার আমি দেরি করে ঘুমাই।", "Each Friday I stay in bed longer."))
L.listen("শুনুন: সাব্বির কয়টায় বাসা থেকে বের হয়?", "Listen: what time does Sabbir leave home?",
         "I usually leave home at eight o'clock.", ["7:00", "8:00", "9:00"], 1,
         "eight o'clock = আটটা।", "eight o'clock = 8:00.")
L.listen("শুনুন: সাব্বিরের কাজ কয়টায় শেষ হয়?", "Listen: what time does Sabbir finish work?",
         "It starts at nine. I finish at five.", ["5:00", "9:00", "4:00"], 0,
         "I finish at five = পাঁচটায় শেষ করি।", "I finish at five = 5:00.")
L.listen("শুনুন: সাব্বিরের ছুটি কোন দিন?", "Listen: which day is Sabbir's holiday?",
         "Yes, I work from Saturday to Thursday. Friday is my holiday.", ["Saturday", "Thursday", "Friday"], 2,
         "Friday is my holiday = শুক্রবার আমার ছুটি।", "Friday is my holiday.")

# ------------------------------------------------------------------ writing
L = U.lesson(
    "writing", "লেখা: আমার একটা দিন", "Writing: my day",
    task=("আপনার একটা সাধারণ দিন নিয়ে ৬টি বাক্য লিখুন: কয়টায় ঘুম থেকে ওঠেন, নাশতা, কাজে বা স্কুলে যাওয়া, দুপুর বা রাতের খাবার, "
          "কয়টায় ঘুমাতে যান। অন্তত একবার always, usually, sometimes বা never ব্যবহার করুন।",
          "Write 6 sentences about a normal day: when you get up, breakfast, going to work or school, lunch or dinner, and "
          "when you go to bed. Use always, usually, sometimes or never at least once."),
    min_words=30,
    checks=[(["i get up", "i usually get up", "i always get up"], "কয়টায় ওঠেন লিখেছেন", "You wrote when you get up"),
            (["o'clock", "half past", "quarter", " am", " pm"], "সময় লিখেছেন", "You wrote a time"),
            (["breakfast", "lunch", "dinner"], "খাবারের কথা লিখেছেন", "You wrote about a meal"),
            (["always", "usually", "sometimes", "never"], "always/usually/sometimes/never ব্যবহার করেছেন", "You used always/usually/sometimes/never"),
            (["go to bed", "sleep at", "i sleep"], "কখন ঘুমান লিখেছেন", "You wrote when you sleep")],
    model=("I get up at six o'clock. I always say my prayers in the morning. I have breakfast at half past seven. "
           "I usually go to work by bus. I have lunch at one o'clock. I go to bed at eleven.",
           "আমি ছয়টায় ঘুম থেকে উঠি। আমি সবসময় সকালে নামাজ পড়ি। আমি সাড়ে সাতটায় নাশতা করি। আমি সাধারণত বাসে করে কাজে যাই। "
           "আমি একটায় দুপুরের খাবার খাই। আমি এগারোটায় ঘুমাতে যাই।",
           "The writer gets up at 6:00, prays, has breakfast at 7:30, usually takes the bus to work, eats lunch at 1:00 and "
           "goes to bed at 11:00."))
L.sentence("I usually have lunch at one o'clock.", "আই ইউজুয়ালি হ্যাভ লাঞ্চ অ্যাট ওয়ান ওক্লক", "আমি সাধারণত একটায় দুপুরের খাবার খাই।",
           "Most days my midday meal is at 1 pm.",
           ("I usually have lunch at one o'clock at home.", "আমি সাধারণত একটায় বাসায় দুপুরের খাবার খাই।", "Most days I eat my midday meal at home at 1 pm."))
L.sentence("I go to bed at eleven.", "আই গো টু বেড অ্যাট ইলেভেন", "আমি এগারোটায় ঘুমাতে যাই।", "I lie down for the night at 11 pm.",
           ("I go to bed at eleven and get up at six.", "আমি এগারোটায় ঘুমাতে যাই আর ছয়টায় উঠি।", "I lie down at 11 pm and leave my bed at 6 am."))

# ------------------------------------------------------------------ speaking
L = U.lesson(
    "speaking", "বলা: অন্য একজনের দিন বলুন", "Speaking: tell someone else's day",
    task=("পরিবারের বা পরিচিত একজনের দিন জোরে বলুন (he/she দিয়ে, ক্রিয়ায় -s মনে রাখুন): কয়টায় ওঠেন, কী করেন, কয়টায় কাজে যান বা "
          "বাসায় ফেরেন, শুক্রবার কী করেন।",
          "Say aloud the day of someone in your family or someone you know (with he/she — remember the -s on the verb): when "
          "they get up, what they do, when they go to work or come home, and what they do on Friday."),
    checks=[(["he gets up", "she gets up"], "gets up (-s সহ) বলেছেন", "You said gets up (with -s)"),
            (["he goes", "she goes", "he cooks", "she cooks", "he works", "she works", "he has", "she has"],
             "he/she-এর সাথে ক্রিয়ায় -s বলেছেন", "You used he/she with an -s verb"),
            (["o'clock", "half past", "quarter"], "সময় বলেছেন", "You said a time"),
            (["comes home", "come home"], "বাসায় ফেরার কথা বলেছেন", "You said when they come home"),
            (["on friday"], "শুক্রবারের কথা বলেছেন", "You talked about Friday")],
    model=("This is my father. He gets up at five o'clock and says his prayers. He has breakfast at six. He goes to work "
           "at half past seven. He comes home at six. On Friday he stays at home with us.",
           "ইনি আমার বাবা। তিনি পাঁচটায় ঘুম থেকে ওঠেন আর নামাজ পড়েন। তিনি ছয়টায় নাশতা করেন। তিনি সাড়ে সাতটায় কাজে যান। "
           "তিনি ছয়টায় বাসায় ফেরেন। শুক্রবার তিনি আমাদের সাথে বাসায় থাকেন।",
           "The speaker's father gets up at 5:00, prays, has breakfast at 6:00, goes to work at 7:30, comes home at 6:00 "
           "and spends Friday at home."))
L.sentence("She comes home at six.", "শি কামস হোম অ্যাট সিক্স", "সে ছয়টায় বাসায় ফেরে।", "She is back in her house at 6 pm.",
           ("Mina comes home at six in the evening.", "মিনা সন্ধ্যা ছয়টায় বাসায় ফেরে।", "Mina is back in her house at 6 pm."))
L.sentence("He works from Sunday to Thursday.", "হি ওয়ার্কস ফ্রম সানডে টু থার্সডে", "সে রবিবার থেকে বৃহস্পতিবার কাজ করে।",
           "His work days are Sunday until Thursday.",
           ("Rafi works from Sunday to Thursday in a bank.", "রাফি রবিবার থেকে বৃহস্পতিবার একটা ব্যাংকে কাজ করে।",
            "Rafi's bank job runs from Sunday until Thursday."))

# ------------------------------------------------------------------ unit test
T = U.test
T.mcq("vocab", "'quarter to ten' মানে কয়টা?", "What time is 'quarter to ten'?", ["10:15", "9:45", "10:30"], 1,
      "quarter to = পৌনে: দশটার ১৫ মিনিট আগে = ৯:৪৫।", "quarter to = 15 minutes before: 9:45.")
T.mcq("vocab", "বাংলাদেশে সাপ্তাহিক ছুটি কোন দিন?", "Which day is the weekly holiday in Bangladesh?", ["Friday", "Monday", "Tuesday"], 0,
      "Friday = শুক্রবার।", "Friday is the weekly holiday.")
T.mcq("vocab", "'early' মানে কী?", "What does 'early' mean?",
      ["সকাল সকাল, আগে / before the usual time", "দেরিতে / after the usual time", "প্রতিদিন / each day"], 0,
      "early = সকাল সকাল, আগে; late = দেরিতে।", "early = before the usual time; late = after it.")
T.gap("grammar", "get up-এর সঠিক রূপ লিখুন।", "Write the correct form of get (up).", "Rafi ___ up at six.", ["gets"],
      "Rafi = he, তাই gets।", "Rafi = he, so gets.")
T.gap("grammar", "study-এর সঠিক রূপ লিখুন।", "Write the correct form of study.", "She ___ English at night.", ["studies"],
      "she-এর পরে, ব্যঞ্জন + y → -ies: studies।", "After she, consonant + y becomes -ies: studies.")
T.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["I eat every day rice.", "I rice eat every day.", "I eat rice every day."], 2,
      "কর্তা + ক্রিয়া + কর্ম, তারপর সময়: I eat rice every day।", "Subject + verb + object, then time: I eat rice every day.")
T.mcq("grammar", "কোনটা ঠিক?", "Which is correct?",
      ["I go always to school by bus.", "I always go to school by bus.", "I always goes to school by bus."], 1,
      "always ক্রিয়ার আগে; I-এর পরে -s নয়।", "always goes before the verb; no -s after I.")
T.listen("শুনুন: কয়টা বাজে?", "Listen: what time is it?", "It's half past eight.", ["8:30", "8:15", "7:30"], 0,
         "half past eight = সাড়ে আটটা = ৮:৩০।", "half past eight = 8:30.")
T.listen("শুনুন: সে কোন দিন কাজ করে না?", "Listen: which day does he not work?",
         "I never work on Friday. I work from Saturday to Thursday.", ["Friday", "Saturday", "Thursday"], 0,
         "I never work on Friday = শুক্রবার কখনো কাজ করি না।", "I never work on Friday.")
T.listen("শুনুন: মিনা কয়টায় নাশতা করে?", "Listen: what time does Mina have breakfast?",
         "Mina gets up at six, and she has breakfast at seven.", ["6:00", "7:00", "8:00"], 1,
         "she has breakfast at seven = সাতটায় নাশতা।", "she has breakfast at seven.")
T.tf("reading", "পড়ুন: 'Habib goes to work at nine and comes home at six.' — হাবিব নয়টায় বাসায় ফেরে।",
     "Read: 'Habib goes to work at nine and comes home at six.' — Habib comes home at nine.", False,
     "comes home at six = ছয়টায় বাসায় ফেরে; নয়টায় কাজে যায়।", "He comes home at six; he goes to work at nine.")
T.mcq("reading", "পড়ুন: 'Ruma usually walks to school, but on Monday she takes a rickshaw.' — সোমবার রুমা কীভাবে স্কুলে যায়?",
      "Read: 'Ruma usually walks to school, but on Monday she takes a rickshaw.' — How does Ruma go to school on Monday?",
      ["on foot", "by rickshaw", "by bus"], 1, "on Monday she takes a rickshaw = সোমবার রিকশায়।", "On Monday she takes a rickshaw.")
T.type("writing", "ইংরেজিতে লিখুন: 'কয়টা বাজে?'", "Write in English: ask for the time.", ["What time is it?", "What's the time?"],
       "What time is it?", "What time is it?")
T.order("writing", "শব্দ সাজিয়ে বাক্য বানান।", "Put the words in order to make a sentence.",
        ["My", "father", "goes", "to", "work", "at", "eight."],
        "কর্তা (My father) + ক্রিয়া (goes, -es সহ) + জায়গা + সময়।", "Subject (My father) + verb (goes, with -es) + place + time.")
T.type("writing", "ইংরেজিতে লিখুন: 'সে রাতের খাবার রান্না করে।' (he দিয়ে)", "Write in English with he: he makes the evening meal.",
       ["He cooks dinner.", "He cooks dinner"], "He cooks dinner — he-এর পরে cooks (-s সহ)।", "He cooks dinner — cooks with -s after he.")

if __name__ == "__main__":
    U.save()
