from enlib import Unit

U = Unit(1, "হ্যালো! ইংরেজি ধ্বনি, সম্ভাষণ ও পরিচয়", "Hello! English sounds, greetings and introductions",
         "কঠিন ইংরেজি ধ্বনি (v, w, f, z, th, sh, st) আলাদা করে বলতে পারবেন, ইংরেজি অক্ষরের নাম দিয়ে নিজের নাম বানান করতে পারবেন, "
         "সম্ভাষণ করতে পারবেন, নিজের নাম, দেশ, শহর, পেশা ও ভাষা বলতে পারবেন এবং অন্যকে এসব জিজ্ঞেস করতে পারবেন।",
         "Say the hard English sounds (v, w, f, z, th, sh, st) clearly, spell your name with English letter names, "
         "greet people, say your name, country, city, job and languages, and ask others the same.")

# ------------------------------------------------------------------ sounds 1
L = U.lesson("letters", "ধ্বনি ১: v, b, w, f", "Sounds 1: v, b, w, f",
             intro=("বাংলায় 'ভ' আর 'ব' কাছাকাছি, তাই অনেকে very-কে 'ভেরি' বা 'বেরি' বলেন, water-কে 'ভাটার'। ইংরেজিতে v, b, w আর f "
                    "চারটা আলাদা ধ্বনি — ভুল বললে শব্দের মানেই বদলে যায় (vest আর best)। প্রতিটি শব্দ শুনুন, ধীরে বলুন, লিখুন।",
                    "Bangla 'ভ' and 'ব' are close, so many learners say 'bery' for very or 'vater' for water. In English v, b, w and f "
                    "are four different sounds — a wrong sound changes the word (vest and best). Listen, say slowly, write."))
L.sound("v: van", "ভ্যান", "v-এর ধ্বনি: নিচের ঠোঁট ওপরের দাঁতে হালকা ছুঁয়ে গলায় কম্পন — van (ভ্যান গাড়ি)",
        "the v sound: lower lip on the upper teeth, with voice — van",
        ("The van is very big.", "ভ্যানটা খুব বড়।", "The vehicle is large."), say="van")
L.sound("v: seven", "সেভেন", "শব্দের মাঝেও একই v: seven (সাত) — 'সেবেন' নয়",
        "the same v in the middle of a word: seven",
        ("My bus is number seven.", "আমার বাস সাত নম্বর।", "I take bus number seven."), say="seven")
L.sound("b: bus", "বাস", "b-এর ধ্বনি: দুই ঠোঁট বন্ধ করে হঠাৎ খুলুন — bus (বাস)",
        "the b sound: close both lips, then open them — bus",
        ("The bus is late.", "বাসটা দেরি করছে।", "The bus is behind schedule."), say="bus")
L.sound("v or b: vest, best", "ভেস্ট, বেস্ট", "v আর b আলাদা শব্দ বানায়: vest (গেঞ্জি) আর best (সবচেয়ে ভালো)",
        "v and b make different words: vest and best",
        ("This vest is the best.", "এই গেঞ্জিটাই সবচেয়ে ভালো।", "This vest is better than all the others."), say="vest, best")
L.sound("w: water", "ওয়াটার", "w-এর ধ্বনি: ঠোঁট গোল করে 'উ' দিয়ে শুরু, দাঁত ঠোঁট ছোঁবে না — water (পানি)",
        "the w sound: round your lips and start like 'oo' — water",
        ("Water, please.", "পানি দিন, দয়া করে।", "Can I have some water?"), say="water")
L.sound("w: work", "ওয়ার্ক", "w দিয়ে শুরু: work (কাজ) — 'ভার্ক' নয়",
        "a word that starts with w: work",
        ("I work in Dhaka.", "আমি ঢাকায় কাজ করি।", "My job is in Dhaka."), say="work")
L.sound("v or w: vest, west", "ভেস্ট, ওয়েস্ট", "v-তে দাঁত ঠোঁট ছোঁয়, w-তে ঠোঁট গোল: vest আর west (পশ্চিম)",
        "v uses the teeth on the lip, w uses round lips: vest and west",
        ("The sun goes down in the west.", "সূর্য পশ্চিমে ডোবে।", "Evening comes from the west side."), say="vest, west")
L.sound("f: five", "ফাইভ", "f-এর ধ্বনি: নিচের ঠোঁট ওপরের দাঁতে, শুধু বাতাস — five (পাঁচ); বাংলা 'ফ'-এর মতো প+হ নয়",
        "the f sound: lip on the teeth, only air — five",
        ("I have five friends.", "আমার পাঁচজন বন্ধু আছে।", "I know five good people."), say="five")
L.sound("ph: phone", "ফোন", "ph পড়া হয় f-এর মতো — phone (ফোন)", "ph sounds like f — phone",
        ("My phone is new.", "আমার ফোনটা নতুন।", "I got my mobile recently."), say="phone")
L.sound("f or p: fan, pan", "ফ্যান, প্যান", "f-এ ঠোঁট দাঁতে, p-তে দুই ঠোঁট: fan (পাখা) আর pan (কড়াই)",
        "f: lip on the teeth; p: both lips — fan and pan",
        ("Please turn on the fan.", "দয়া করে পাখাটা চালু করুন।", "Switch the fan on, please."), say="fan, pan")

# ------------------------------------------------------------------ sounds 2
L = U.lesson("letters", "ধ্বনি ২: z, j, th, s, sh, st", "Sounds 2: z, j, th, s, sh, st",
             intro=("বাংলায় z আর th নেই, আর স/শ অনেক সময় মিশে যায়। school-কে 'ইস্কুল', station-কে 'ইস্টিশন' বলাও খুব সাধারণ ভুল। "
                    "এই পাঠে জিভ আর দাঁতের জায়গা ঠিক করুন।",
                    "Bangla has no z and no th, and s/sh often mix. Saying 'ischool' for school or 'istation' for station is a very "
                    "common mistake. In this lesson you fix where your tongue and teeth go."))
L.sound("z: zero", "জিরো", "z-এর ধ্বনি: স-এর মতো কিন্তু গলায় গুনগুন কম্পন, জিভ দাঁতের পেছনে — zero (শূন্য)",
        "the z sound: a buzzing s, tongue behind the teeth — zero",
        ("My number starts with zero.", "আমার নম্বর শূন্য দিয়ে শুরু।", "The first digit of my number is zero."), say="zero")
L.sound("z: zoo", "জু", "z দিয়ে শুরু: zoo (চিড়িয়াখানা) — বাংলা 'জ'-এর মতো ধাক্কা নয়, টানা গুনগুন",
        "a word that starts with z: zoo — a long buzz, unlike a short j",
        ("We go to the zoo in Mirpur.", "আমরা মিরপুরের চিড়িয়াখানায় যাই।", "We visit the animal park in Mirpur."), say="zoo")
L.sound("j: job", "জব", "j = বাংলা 'জ' — job (চাকরি); z-এর সাথে গুলিয়ে ফেলবেন না", "j sounds the same as the Bangla j sound — job",
        ("I have a new job.", "আমার একটা নতুন চাকরি হয়েছে।", "I started work at a new place."), say="job")
L.sound("s as z: is, busy", "ইজ, বিজি", "অনেক শব্দে s পড়া হয় z-এর মতো: is, busy (ব্যস্ত), please",
        "s often sounds like z: is, busy, please",
        ("She is busy.", "সে ব্যস্ত।", "She has a lot to do."), say="is, busy")
L.sound("th: three", "থ্রি", "th (শুধু বাতাস): জিভের ডগা দুই দাঁতের মাঝে — three (তিন), thank; 'ট্রি' বা 'থ্রী' নয়",
        "th with air only: the tip of the tongue between the teeth — three",
        ("I have three sisters.", "আমার তিন বোন আছে।", "There are three girls in my family besides me."), say="three")
L.sound("th: this", "দিস", "th (গলায় কম্পন): জিভ দাঁতের মাঝে রেখে 'দ' — this, the, mother",
        "th with voice: tongue between the teeth — this, the, mother",
        ("This is my mother.", "ইনি আমার মা।", "Let me introduce my mother."), say="this")
L.sound("s or sh: see, she", "সি, শি", "s = 'স', sh = 'শ': see (দেখা) আর she (সে, মেয়েদের জন্য)",
        "s and sh make different words: see and she",
        ("She can see the bus.", "সে বাসটা দেখতে পাচ্ছে।", "The bus is in front of her eyes."), say="see, she")
L.sound("sh: shop", "শপ", "sh দিয়ে শুরু: shop (দোকান)", "a word that starts with sh: shop",
        ("The shop is open.", "দোকানটা খোলা।", "You can buy things there now."), say="shop")
L.sound("st: station", "স্টেশন", "st শুরুতে আগে 'ই' লাগাবেন না — station (স্টেশন), student; 'ইস্টিশন' নয়",
        "st at the start: begin straight with s + t — station",
        ("Kamalapur station is big.", "কমলাপুর স্টেশন বড়।", "Kamalapur railway station is large."), say="station")
L.sound("sc: school", "স্কুল", "sc/sk শুরুতে সরাসরি 'স্ক' — school (স্কুল), 'ইস্কুল' নয়",
        "sc at the start: say 'sk' straight away — school",
        ("My school is near my house.", "আমার স্কুল বাসার কাছে।", "I can walk from home to school."), say="school")

# ------------------------------------------------------------------ letter names
L = U.lesson("letters", "অক্ষরের নাম: নিজের নাম বানান করুন", "Letter names: spell your name",
             intro=("ফোনে, অফিসে বা ফর্মে প্রায়ই শুনবেন: 'Can you spell your name?' তখন অক্ষরের ইংরেজি নাম বলতে হয়। "
                    "এই দশটা অক্ষরে বাংলাভাষীরা বেশি ভুল করেন: E আর I, G আর J, A আর R, H, W, Y, Z।",
                    "On the phone, at an office or on a form you will often hear: 'Can you spell your name?' Then you say the "
                    "English letter names. Bangla speakers often mix these ten: E and I, G and J, A and R, H, W, Y, Z."))
L.sound("A a", "এই", "অক্ষর A — নাম 'এই' (বাংলা 'এ' নয়)", "Letter A — its name rhymes with 'day'",
        ("A as in apple.", "A, যেমন apple (আপেল)।", "Apple starts with A."), say="apple", write="A", typ="letter")
L.sound("E e", "ই", "অক্ষর E — নাম 'ই' (অনেকে ভুল করে 'এ' বলেন)", "Letter E — its name sounds like 'ee'",
        ("E as in email.", "E, যেমন email (ই-মেইল)।", "Email starts with E."), say="email", write="E", typ="letter")
L.sound("I i", "আই", "অক্ষর I — নাম 'আই' (চোখের eye-এর মতো)", "Letter I — its name sounds like 'eye'",
        ("I as in ice.", "I, যেমন ice (বরফ)।", "Ice starts with I."), say="ice", write="I", typ="letter")
L.sound("G g", "জি", "অক্ষর G — নাম 'জি'", "Letter G — its name sounds like 'jee'",
        ("G as in garden.", "G, যেমন garden (বাগান)।", "Garden starts with G."), say="garden", write="G", typ="letter")
L.sound("J j", "জে", "অক্ষর J — নাম 'জে' (G-এর 'জি' থেকে আলাদা)", "Letter J — its name rhymes with 'day'",
        ("J as in juice.", "J, যেমন juice (জুস)।", "Juice starts with J."), say="juice", write="J", typ="letter")
L.sound("H h", "এইচ", "অক্ষর H — নাম 'এইচ'", "Letter H — its name is 'aitch'",
        ("H as in house.", "H, যেমন house (বাড়ি)।", "House starts with H."), say="house", write="H", typ="letter")
L.sound("R r", "আর", "অক্ষর R — নাম 'আর' (লম্বা 'আ')", "Letter R — its name sounds like 'are'",
        ("R as in rice.", "R, যেমন rice (ভাত, চাল)।", "Rice starts with R."), say="rice", write="R", typ="letter")
L.sound("W w", "ডাবলিউ", "অক্ষর W — নাম 'ডাবলিউ' (দুটো U)", "Letter W — its name is 'double u'",
        ("W as in window.", "W, যেমন window (জানালা)।", "Window starts with W."), say="window", write="W", typ="letter")
L.sound("Y y", "ওয়াই", "অক্ষর Y — নাম 'ওয়াই'", "Letter Y — its name sounds like 'why'",
        ("Y as in yellow.", "Y, যেমন yellow (হলুদ)।", "Yellow starts with Y."), say="yellow", write="Y", typ="letter")
L.sound("Z z", "জেড", "অক্ষর Z — ব্রিটিশ নাম 'জেড' (আমেরিকায় 'জি')", "Letter Z — its British name is 'zed'",
        ("Z as in zero.", "Z, যেমন zero (শূন্য)।", "Zero starts with Z."), say="zero", write="Z", typ="letter")

# ------------------------------------------------------------------ vocab 1: greetings
L = U.lesson("vocab", "শব্দ: সম্ভাষণ ও ভদ্রতা", "Words: greetings and polite words",
             intro=("ইংরেজিতে দিনের সময় অনুযায়ী সম্ভাষণ বদলায়। খেয়াল করুন: 'Good night' দেখা হলে বলা হয় না — শুধু বিদায় বা ঘুমানোর সময়।",
                    "English greetings change with the time of day. Note: 'Good night' is not a hello — it is only for leaving or bedtime."))
L.word("interj", "Hello!", "হ্যালো", "হ্যালো! (যেকোনো সময়ের সম্ভাষণ)", "a greeting you can use at any time",
       ("Hello, I am Rafi.", "হ্যালো, আমি রাফি।", "Hi, my name is Rafi."))
L.word("interj", "Hi!", "হাই", "হাই! (বন্ধুদের সাথে, ঘরোয়া)", "a short, friendly greeting",
       ("Hi, Mina! How are you?", "হাই মিনা! কেমন আছ?", "Hello, Mina! Are you well?"))
L.phrase("Good morning!", "গুড মর্নিং", "শুভ সকাল! (দুপুর ১২টার আগে)", "a greeting before 12 noon",
         ("Good morning, Mr Rahman!", "শুভ সকাল, জনাব রহমান!", "Hello, Mr Rahman (in the morning)!"))
L.phrase("Good afternoon!", "গুড আফটারনুন", "শুভ অপরাহ্ন! (দুপুর ১২টা থেকে বিকেল পর্যন্ত)", "a greeting from noon until about 5 pm",
         ("Good afternoon, Ms Das!", "শুভ অপরাহ্ন, মিস দাস!", "Hello, Ms Das (after lunch)!"))
L.phrase("Good evening!", "গুড ইভনিং", "শুভ সন্ধ্যা! (সন্ধ্যায় দেখা হলে)", "a greeting when you meet someone in the evening",
         ("Good evening, Dr Ahmed!", "শুভ সন্ধ্যা, ডা. আহমেদ!", "Hello, Dr Ahmed (in the evening)!"))
L.phrase("Good night!", "গুড নাইট", "শুভ রাত্রি! (বিদায় বা ঘুমাতে যাওয়ার সময় — দেখা হলে নয়)",
         "said when you leave at night or go to bed, unlike a hello",
         ("Good night, see you tomorrow!", "শুভ রাত্রি, কাল দেখা হবে!", "Sleep well, we will meet the next day!"))
L.word("interj", "Goodbye!", "গুডবাই", "বিদায়!", "said when you leave someone",
       ("Goodbye, Mr Hossain!", "বিদায়, জনাব হোসেন!", "See you later, Mr Hossain!"))
L.phrase("See you tomorrow!", "সি ইউ টুমরো", "কাল দেখা হবে!", "we will meet again the next day",
         ("Bye, Nadia! See you tomorrow!", "বাই নাদিয়া! কাল দেখা হবে!", "Goodbye, Nadia, until the next day!"))
L.phrase("Thank you.", "থ্যাংক ইউ", "ধন্যবাদ।", "words that show you are grateful",
         ("Thank you, Mr Rahman.", "ধন্যবাদ, জনাব রহমান।", "Thanks a lot, Mr Rahman."))
L.word("adv", "please", "প্লিজ", "দয়া করে", "a polite word you add when you ask for something",
       ("Two teas, please.", "দুই কাপ চা, দয়া করে।", "Can I have two cups of tea?"))
L.word("interj", "Sorry!", "সরি", "দুঃখিত!", "a word that says you feel bad about a mistake",
       ("Sorry, I am late.", "দুঃখিত, আমার দেরি হয়ে গেছে।", "I apologise for coming late."))
L.phrase("Excuse me.", "এক্সকিউজ মি", "শুনছেন? মাফ করবেন। (কারো মনোযোগ চাইতে)", "polite words to get someone's attention",
         ("Excuse me, where is the bank?", "শুনছেন, ব্যাংকটা কোথায়?", "Sorry to bother you — which way is the bank?"))

# ------------------------------------------------------------------ vocab 2: people and places
L = U.lesson("vocab", "শব্দ: মানুষ, দেশ, শহর ও ভাষা", "Words: people, countries, cities and languages")
L.noun("name", "নেম", "নাম", "the word people call you", ("My name is Nadia.", "আমার নাম নাদিয়া।", "People call me Nadia."), plural="names")
L.noun("country", "কান্ট্রি", "দেশ", "a nation, like Bangladesh or India",
       ("My country is Bangladesh.", "আমার দেশ বাংলাদেশ।", "I am from Bangladesh."), plural="countries")
L.noun("city", "সিটি", "শহর", "a big town", ("Dhaka is a big city.", "ঢাকা একটা বড় শহর।", "Dhaka is a large town."), plural="cities")
L.verb("live", "লিভ", "থাকা, বাস করা", "to have your home in a place",
       ("I live in Mirpur.", "আমি মিরপুরে থাকি।", "My home is in Mirpur."), s3="lives", ing="living", past="lived")
L.word("prep", "from", "ফ্রম", "থেকে", "shows where someone or something comes from",
       ("I am from Sylhet.", "আমি সিলেট থেকে এসেছি।", "Sylhet is my home town."))
L.noun("student", "স্টুডেন্ট", "ছাত্র, ছাত্রী", "a person who studies at a school or university",
       ("I am a student.", "আমি একজন ছাত্র।", "I study at a school."), plural="students")
L.noun("teacher", "টিচার", "শিক্ষক, শিক্ষিকা", "a person whose job is teaching",
       ("She is a teacher.", "তিনি একজন শিক্ষিকা।", "Her job is teaching."), plural="teachers")
L.noun("doctor", "ডক্টর", "ডাক্তার", "a person who helps sick people get well",
       ("He is a doctor.", "তিনি একজন ডাক্তার।", "He treats sick people."), plural="doctors")
L.noun("friend", "ফ্রেন্ড", "বন্ধু", "a person you know well and like",
       ("Rafi is my friend.", "রাফি আমার বন্ধু।", "Rafi and I are close."), plural="friends")
L.noun("man", "ম্যান", "পুরুষ, লোক", "an adult male person", ("The man is from Khulna.", "লোকটা খুলনা থেকে এসেছে।",
                                                              "That man's home town is Khulna."), plural="men")
L.noun("woman", "উওম্যান", "নারী, মহিলা", "an adult female person",
       ("The woman is a doctor.", "মহিলাটি একজন ডাক্তার।", "That lady works as a doctor."), plural="women")
L.noun("language", "ল্যাংগুয়েজ", "ভাষা", "a way of speaking, like Bangla or English",
       ("I speak two languages.", "আমি দুটো ভাষা বলি।", "I can talk in two languages."), plural="languages")
L.adj("Bangladeshi", "বাংলাদেশি", "বাংলাদেশি", "from Bangladesh or about Bangladesh",
      ("I am Bangladeshi.", "আমি বাংলাদেশি।", "My nationality is Bangladeshi."))
L.verb("speak", "স্পিক", "বলা (কোনো ভাষা)", "to talk, to use a language",
       ("I speak Bangla and English.", "আমি বাংলা আর ইংরেজি বলি।", "I can talk in Bangla and English."),
       s3="speaks", ing="speaking", past="spoke")

# ------------------------------------------------------------------ phrases
L = U.lesson("phrases", "বাক্যাংশ: পরিচয়ের প্রশ্ন ও উত্তর", "Phrases: introduction questions and answers")
L.phrase("What is your name?", "হোয়াট ইজ ইওর নেম", "আপনার নাম কী?", "Can you tell me your name?",
         ("Hello! What is your name?", "হ্যালো! আপনার নাম কী?", "Hi! Can you tell me your name?"))
L.phrase("My name is Rafi.", "মাই নেম ইজ রাফি", "আমার নাম রাফি।", "People call me Rafi.",
         ("Hello, my name is Rafi.", "হ্যালো, আমার নাম রাফি।", "Hi, I am called Rafi."))
L.phrase("How are you?", "হাউ আর ইউ", "আপনি কেমন আছেন?", "Are you well? (a friendly question)",
         ("Good morning, Mina! How are you?", "শুভ সকাল মিনা! কেমন আছ?", "Morning, Mina! Are you well?"))
L.phrase("I am fine, thank you.", "আই অ্যাম ফাইন, থ্যাংক ইউ", "আমি ভালো আছি, ধন্যবাদ।", "I am well, thanks.",
         ("I am fine, thank you. And you?", "আমি ভালো আছি, ধন্যবাদ। আর আপনি?", "I am well, thanks. How about you?"))
L.phrase("And you?", "অ্যান্ড ইউ", "আর আপনি?", "How about you?",
         ("I am fine. And you?", "আমি ভালো আছি। আর আপনি?", "I am well. How about you?"))
L.phrase("Where are you from?", "হোয়্যার আর ইউ ফ্রম", "আপনি কোথা থেকে এসেছেন?", "Which country or city is your home?",
         ("Nice to meet you. Where are you from?", "পরিচিত হয়ে ভালো লাগল। আপনি কোথা থেকে এসেছেন?", "Glad to know you. Which place is your home?"))
L.phrase("I am from Bangladesh.", "আই অ্যাম ফ্রম বাংলাদেশ", "আমি বাংলাদেশ থেকে এসেছি।", "My country is Bangladesh.",
         ("I am from Bangladesh, from Dhaka.", "আমি বাংলাদেশ থেকে এসেছি, ঢাকা থেকে।", "My country is Bangladesh and my city is Dhaka."))
L.phrase("Nice to meet you.", "নাইস টু মিট ইউ", "আপনার সাথে পরিচিত হয়ে ভালো লাগল।", "I am glad to know you (said at a first meeting).",
         ("Hello, Karim. Nice to meet you.", "হ্যালো করিম। পরিচিত হয়ে ভালো লাগল।", "Hi, Karim. I am glad to know you."))
L.phrase("Where do you live?", "হোয়্যার ডু ইউ লিভ", "আপনি কোথায় থাকেন?", "Where is your home?",
         ("Where do you live, Tania?", "তানিয়া, তুমি কোথায় থাকো?", "Tania, where is your home?"))
L.phrase("Do you speak English?", "ডু ইউ স্পিক ইংলিশ", "আপনি কি ইংরেজি বলেন?", "Can you talk in English?",
         ("Excuse me, do you speak English?", "শুনছেন, আপনি কি ইংরেজি বলেন?", "Sorry to bother you, can you talk in English?"))

# ------------------------------------------------------------------ sentences
L = U.lesson("sentences", "বাক্য: নিজের ও অন্যের পরিচয়", "Sentences: about me and others")
L.sentence("My name is Tania Akter.", "মাই নেম ইজ তানিয়া আক্তার", "আমার নাম তানিয়া আক্তার।", "Tania Akter is my full name.",
           ("My name is Tania Akter and I am a student.", "আমার নাম তানিয়া আক্তার, আমি একজন ছাত্রী।", "I am Tania Akter and I study."))
L.sentence("I am from Chattogram.", "আই অ্যাম ফ্রম চট্টগ্রাম", "আমি চট্টগ্রাম থেকে এসেছি।", "My home town is Chattogram.",
           ("I am from Chattogram, but I live in Dhaka.", "আমি চট্টগ্রাম থেকে এসেছি, কিন্তু ঢাকায় থাকি।",
            "My home town is Chattogram; my home now is in Dhaka."))
L.sentence("I live in Dhaka now.", "আই লিভ ইন ঢাকা নাউ", "আমি এখন ঢাকায় থাকি।", "At present my home is in Dhaka.",
           ("I live in Dhaka now, in Uttara.", "আমি এখন ঢাকায় থাকি, উত্তরায়।", "At present my home is in Uttara, Dhaka."))
L.sentence("She is my friend Nadia.", "শি ইজ মাই ফ্রেন্ড নাদিয়া", "ও আমার বন্ধু নাদিয়া।", "Nadia is a friend of mine.",
           ("She is my friend Nadia. She is from Khulna.", "ও আমার বন্ধু নাদিয়া। সে খুলনা থেকে এসেছে।", "This is Nadia, a friend of mine from Khulna."))
L.sentence("He is a teacher.", "হি ইজ আ টিচার", "তিনি একজন শিক্ষক।", "His job is teaching.",
           ("Mr Hossain is my father. He is a teacher.", "জনাব হোসেন আমার বাবা। তিনি একজন শিক্ষক।", "My father, Mr Hossain, teaches."))
L.sentence("We are students.", "উই আর স্টুডেন্টস", "আমরা ছাত্রছাত্রী।", "We all study at school.",
           ("Rafi and I are friends. We are students.", "রাফি আর আমি বন্ধু। আমরা ছাত্র।", "Rafi and I are friends, and we both study."))
L.sentence("They are from Sylhet.", "দে আর ফ্রম সিলেট", "তারা সিলেট থেকে এসেছে।", "Their home town is Sylhet.",
           ("Ruma and Liton are my friends. They are from Sylhet.", "রুমা আর লিটন আমার বন্ধু। তারা সিলেট থেকে এসেছে।",
            "My friends Ruma and Liton have their homes in Sylhet."))
L.sentence("I speak Bangla and a little English.", "আই স্পিক বাংলা অ্যান্ড আ লিটল ইংলিশ", "আমি বাংলা আর একটু ইংরেজি বলি।",
           "Bangla is my language and my English is basic.",
           ("I speak Bangla and a little English, but I am learning.", "আমি বাংলা আর একটু ইংরেজি বলি, তবে শিখছি।",
            "My English is basic now, but it is getting better."))

# ------------------------------------------------------------------ grammar: be
L = U.lesson(
    "grammar", "ব্যাকরণ: be — am, is, are", "Grammar: be — am, is, are",
    explain=(
        "১) বাংলায় আমরা বলি 'আমি ছাত্র' — মাঝে কোনো ক্রিয়া নেই। ইংরেজিতে মাঝে be-এর একটি রূপ লাগবেই: I am a student। "
        "'I student' বা 'I a student' ভুল।\n"
        "২) কর্তা অনুযায়ী রূপ: I-এর সাথে am; he, she, it ও একজন মানুষ/একটা জিনিসের সাথে is; you, we, they ও একাধিকের সাথে are। "
        "যেমন: I am Rafi. Mina is a teacher. We are students.\n"
        "৩) বাংলা 'সে' ছেলে-মেয়ে দুজনের জন্যই, কিন্তু ইংরেজিতে আলাদা: ছেলে = he, মেয়ে = she, জিনিস = it। "
        "'My mother, he is a doctor' ভুল — My mother, she is… বা শুধু My mother is a doctor।\n"
        "৪) কথায় ছোট রূপ: I'm, you're, he's, she's, it's, we're, they're।\n"
        "৫) না-বোধক: be-এর পরে not — I am not, he is not (isn't), they are not (aren't)।\n"
        "৬) প্রশ্ন: be কর্তার আগে চলে যায় — You are a student. → Are you a student? She is from Dhaka. → Is she from Dhaka?",
        "1) Bangla says 'ami chhatro' (I student) with no verb. English always needs a form of be: I am a student. "
        "'I student' and 'I a student' are wrong.\n"
        "2) The form depends on the subject: am with I; is with he, she, it and one person or thing; are with you, we, they "
        "and more than one. Example: I am Rafi. Mina is a teacher. We are students.\n"
        "3) Bangla 'she' (সে) is for a man or a woman, but English has he (man), she (woman) and it (thing). "
        "'My mother, he is a doctor' is wrong — say My mother is a doctor.\n"
        "4) Short forms in speech: I'm, you're, he's, she's, it's, we're, they're.\n"
        "5) Negative: not after be — I am not, he is not (isn't), they are not (aren't).\n"
        "6) Questions: be moves before the subject — You are a student. → Are you a student? She is from Dhaka. → Is she from Dhaka?"),
    table=[["I", "am", "I'm", "I am not"], ["you", "are", "you're", "you aren't"], ["he / she / it", "is", "he's / she's / it's", "he isn't"],
           ["we", "are", "we're", "we aren't"], ["they", "are", "they're", "they aren't"]])
L.phrase("I am · you are", "আই অ্যাম · ইউ আর", "আমি … · তুমি / আপনি …", "be with I and with you: am and are",
         ("I am Rafi and you are Mina.", "আমি রাফি আর তুমি মিনা।", "My name is Rafi and your name is Mina."))
L.phrase("he is · she is · it is", "হি ইজ · শি ইজ · ইট ইজ", "সে (ছেলে) … · সে (মেয়ে) … · এটা …", "be with one person or one thing: is",
         ("He is my brother and she is my sister.", "ও আমার ভাই আর ও আমার বোন।", "That boy is my brother and that girl is my sister."))
L.phrase("we are · they are", "উই আর · দে আর", "আমরা … · তারা …", "be with more than one: are",
         ("We are students and they are teachers.", "আমরা ছাত্র আর তাঁরা শিক্ষক।", "We study and they teach."))
L.phrase("I'm · you're · he's · she's", "আইম · ইউআর · হিজ · শিজ", "ছোট রূপ, কথা বলার সময়: I am = I'm",
         "short forms used when speaking: I'm = I am",
         ("I'm Rafi. She's my friend.", "আমি রাফি। ও আমার বন্ধু।", "My name is Rafi and that girl is my friend."))
L.phrase("I am not · he isn't · they aren't", "আই অ্যাম নট · হি ইজন্ট · দে আরন্ট", "না-বোধক রূপ: আমি নই, সে নয়, তারা নয় — am not, isn't, aren't",
         "be with not: am not, is not, are not",
         ("I am not a doctor. He isn't a teacher.", "আমি ডাক্তার না। সে শিক্ষক না।", "I do not work as a doctor and he does not teach."))
L.phrase("Are you …? · Is she …?", "আর ইউ · ইজ শি", "প্রশ্ন: be আগে আসে — Are you …? Is she …?",
         "questions: be comes first — Are you a student?",
         ("Are you a student? Is she from Dhaka?", "তুমি কি ছাত্র? সে কি ঢাকা থেকে এসেছে?", "Do you study? Is Dhaka her home town?"))
L.gap("grammar", "be-এর সঠিক রূপ লিখুন।", "Write the correct form of be.", "She ___ a doctor.", ["is"],
      "she (একজন মেয়ে) — তাই is: She is a doctor.", "she is one person, so is: She is a doctor.")
L.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["I is a student.", "I am a student.", "I are a student."], 1,
      "I-এর সাথে সবসময় am।", "I always takes am.")
L.mcq("grammar", "বাংলা 'আমি ডাক্তার' — ইংরেজিতে কোনটা ঠিক?", "Bangla 'ami daktar' — which English is correct?",
      ["I doctor.", "I am doctor.", "I am a doctor."], 2,
      "be (am) লাগবে, আর একজন ডাক্তার = a doctor।", "You need be (am), and one doctor = a doctor.")
L.order("grammar", "শব্দ সাজিয়ে প্রশ্ন বানান।", "Put the words in order to make a question.", ["Are", "you", "a", "teacher?"],
        "প্রশ্নে be (Are) প্রথমে, তারপর কর্তা (you)।", "In a question be (Are) comes first, then the subject (you).")

# ------------------------------------------------------------------ reading
L = U.lesson(
    "reading", "পড়া: সুমির পরিচয়", "Reading: Sumi introduces herself",
    text=("Hello! My name is Sumi Rahman. I am from Rajshahi, but now I live in Dhaka. I am a student at Dhaka University. "
          "My friend Rupa is from Khulna. She is a student too. We are in the same class. Our teacher is Mr Hossain. "
          "He is very kind. We speak Bangla at home, and we speak English in class.",
          "হ্যালো! আমার নাম সুমি রহমান। আমি রাজশাহী থেকে এসেছি, কিন্তু এখন ঢাকায় থাকি। আমি ঢাকা বিশ্ববিদ্যালয়ের ছাত্রী। "
          "আমার বন্ধু রুপা খুলনা থেকে এসেছে। সে-ও ছাত্রী। আমরা একই ক্লাসে পড়ি। আমাদের শিক্ষক জনাব হোসেন। "
          "তিনি খুব দয়ালু। আমরা বাসায় বাংলা বলি, আর ক্লাসে ইংরেজি বলি।",
          "Sumi Rahman is from Rajshahi and studies at Dhaka University. Her friend Rupa, from Khulna, is in the same class. "
          "Their kind teacher is Mr Hossain. They use Bangla at home and English in class."))
L.noun("university", "ইউনিভার্সিটি", "বিশ্ববিদ্যালয়", "a place for study after college",
       ("I am a student at a university.", "আমি একটা বিশ্ববিদ্যালয়ের ছাত্র।", "I study at a university."), plural="universities")
L.noun("class", "ক্লাস", "ক্লাস, শ্রেণি", "a group of students who learn together",
       ("We are in the same class.", "আমরা একই ক্লাসে পড়ি।", "We study in one group."), plural="classes")
L.adj("kind", "কাইন্ড", "দয়ালু, ভালো মনের", "nice and helpful to other people",
      ("My teacher is very kind.", "আমার শিক্ষক খুব দয়ালু।", "My teacher is nice to everyone."))
L.word("adv", "too", "টু", "-ও (আমিও, সে-ও)", "also, as well",
       ("She is a student too.", "সে-ও ছাত্রী।", "She also studies."))
L.tf("reading", "সুমি এখন রাজশাহীতে থাকে।", "Sumi lives in Rajshahi now.", False,
     "লেখায় আছে: now I live in Dhaka — এখন সে ঢাকায় থাকে।", "The text says: now I live in Dhaka.")
L.mcq("reading", "রুপা কোথা থেকে এসেছে?", "Where is Rupa from?", ["Khulna", "Rajshahi", "Dhaka"], 0,
      "My friend Rupa is from Khulna।", "My friend Rupa is from Khulna.")
L.tf("reading", "জনাব হোসেন একজন শিক্ষক।", "Mr Hossain is a teacher.", True,
     "Our teacher is Mr Hossain — তিনি তাদের শিক্ষক।", "Our teacher is Mr Hossain.")

# ------------------------------------------------------------------ listening
L = U.lesson(
    "listening", "শোনা: ক্লাসের প্রথম দিন", "Listening: the first day in class",
    script=[
        ("A", "Good morning! Are you a new student?", "শুভ সকাল! তুমি কি নতুন ছাত্র?", "Morning! Is this your first day here?"),
        ("B", "Yes, I am. My name is Imran.", "জি, হ্যাঁ। আমার নাম ইমরান।", "Yes, it is. I am Imran."),
        ("A", "Nice to meet you, Imran. I am Ms Das, your teacher.", "পরিচিত হয়ে ভালো লাগল, ইমরান। আমি মিস দাস, তোমার শিক্ষিকা।",
         "Glad to know you, Imran. I will teach you; my name is Ms Das."),
        ("B", "Nice to meet you too.", "আপনার সাথেও পরিচিত হয়ে ভালো লাগল।", "I am glad to know you as well."),
        ("A", "Where are you from, Imran?", "ইমরান, তুমি কোথা থেকে এসেছ?", "Which place is your home, Imran?"),
        ("B", "I am from Cumilla, but I live in Uttara now.", "আমি কুমিল্লা থেকে এসেছি, কিন্তু এখন উত্তরায় থাকি।",
         "My home town is Cumilla; now my home is in Uttara."),
        ("A", "Do you speak English?", "তুমি কি ইংরেজি বলো?", "Can you talk in English?"),
        ("B", "A little. I speak Bangla and a little English.", "একটু। আমি বাংলা আর একটু ইংরেজি বলি।", "Not much. Bangla is my language and my English is basic."),
    ])
L.adj("new", "নিউ", "নতুন", "recently made, or here for the first time",
      ("Are you a new student?", "তুমি কি নতুন ছাত্র?", "Is this your first day as a student here?"))
L.phrase("Yes, I am.", "ইয়েস, আই অ্যাম", "জি, হ্যাঁ। (Are you …? প্রশ্নের ছোট উত্তর)", "a short answer to an 'Are you …?' question",
         ("Are you Imran? Yes, I am.", "তুমি কি ইমরান? জি, হ্যাঁ।", "Is your name Imran? It is."))
L.phrase("A little.", "আ লিটল", "একটু।", "only a small amount",
         ("Do you speak English? A little.", "তুমি কি ইংরেজি বলো? একটু।", "Can you talk in English? Only some."))
L.listen("শুনুন: ছাত্রের নাম কী?", "Listen: what is the student's name?", "Yes, I am. My name is Imran.",
         ["Imran", "Karim", "Rafi"], 0, "My name is Imran = আমার নাম ইমরান।", "My name is Imran.")
L.listen("শুনুন: ইমরান কোথা থেকে এসেছে?", "Listen: where is Imran from?", "I am from Cumilla, but I live in Uttara now.",
         ["Uttara", "Cumilla", "Sylhet"], 1, "from Cumilla = কুমিল্লা থেকে; Uttara-তে সে এখন থাকে।",
         "from Cumilla; Uttara is where he lives now.")
L.listen("শুনুন: মিস দাস কে?", "Listen: who is Ms Das?", "Nice to meet you, Imran. I am Ms Das, your teacher.",
         ["a student", "a doctor", "a teacher"], 2, "your teacher = তোমার শিক্ষিকা।", "your teacher.")

# ------------------------------------------------------------------ writing
L = U.lesson(
    "writing", "লেখা: নিজের পরিচয়", "Writing: about me",
    task=("নিজের সম্পর্কে ৫টি বাক্য লিখুন: নাম, কোথা থেকে এসেছেন, কোথায় থাকেন, আপনি ছাত্র না কী কাজ করেন, কোন কোন ভাষা বলেন। "
          "প্রতিটি বাক্যে be (am, is, are) বা ক্রিয়া থাকতে হবে।",
          "Write 5 sentences about yourself: your name, where you are from, where you live, whether you are a student or what "
          "your job is, and which languages you speak. Every sentence needs be (am, is, are) or a verb."),
    min_words=20,
    checks=[(["my name is", "i am", "i'm"], "নাম লিখেছেন", "You wrote your name"),
            (["i am from", "i'm from"], "কোথা থেকে এসেছেন লিখেছেন", "You wrote where you are from"),
            (["i live in"], "কোথায় থাকেন লিখেছেন", "You wrote where you live"),
            (["i am a", "i'm a", "i am an", "i'm an"], "পেশা লিখেছেন (a/an সহ)", "You wrote your job (with a/an)"),
            (["i speak"], "ভাষা লিখেছেন", "You wrote your languages")],
    model=("My name is Shila Roy. I am from Mymensingh. I live in Dhaka now. I am a nurse. I speak Bangla and a little English.",
           "আমার নাম শিলা রায়। আমি ময়মনসিংহ থেকে এসেছি। আমি এখন ঢাকায় থাকি। আমি একজন নার্স। আমি বাংলা আর একটু ইংরেজি বলি।",
           "Shila Roy is from Mymensingh, lives in Dhaka, works as a nurse and speaks Bangla and some English."))
L.sentence("I am a student from Bogura.", "আই অ্যাম আ স্টুডেন্ট ফ্রম বগুড়া", "আমি বগুড়ার একজন ছাত্র।", "I study, and my home town is Bogura.",
           ("I am a student from Bogura and I live in Mirpur.", "আমি বগুড়ার একজন ছাত্র, মিরপুরে থাকি।", "I study, I come from Bogura and my home is in Mirpur."))
L.sentence("I speak Bangla and English.", "আই স্পিক বাংলা অ্যান্ড ইংলিশ", "আমি বাংলা আর ইংরেজি বলি।", "I can talk in two languages: Bangla and English.",
           ("I speak Bangla and English at work.", "আমি কাজে বাংলা আর ইংরেজি বলি।", "At my job I use Bangla and English."))

# ------------------------------------------------------------------ speaking
L = U.lesson(
    "speaking", "বলা: নিজের ও বন্ধুর পরিচয় দিন", "Speaking: introduce yourself and a friend",
    task=("জোরে বলুন: সম্ভাষণ দিন, নিজের নাম ও শহর বলুন, তারপর একজন বন্ধুর পরিচয় দিন (This is my friend …, he/she is from …), "
          "শেষে 'Nice to meet you' বলুন।",
          "Say aloud: greet, say your name and city, then introduce a friend (This is my friend …, he/she is from …), "
          "and finish with 'Nice to meet you'."),
    checks=[(["hello", "hi", "good morning", "good afternoon", "good evening"], "সম্ভাষণ দিয়েছেন", "You greeted"),
            (["my name is", "i am", "i'm"], "নাম বলেছেন", "You said your name"),
            (["this is my friend", "this is"], "বন্ধুর পরিচয় দিয়েছেন", "You introduced your friend"),
            (["he is", "she is", "he's", "she's"], "he/she ঠিক ব্যবহার করেছেন", "You used he/she"),
            (["nice to meet you"], "Nice to meet you বলেছেন", "You said Nice to meet you")],
    model=("Hello! My name is Karim Khan. I am from Gazipur. This is my friend Sakib. He is from Bogura. He is a student. "
           "Nice to meet you!",
           "হ্যালো! আমার নাম করিম খান। আমি গাজীপুর থেকে এসেছি। এ আমার বন্ধু সাকিব। সে বগুড়া থেকে এসেছে। সে একজন ছাত্র। "
           "পরিচিত হয়ে ভালো লাগল!",
           "Karim Khan from Gazipur greets you and introduces his friend Sakib, a student from Bogura."))
L.phrase("This is my friend.", "দিস ইজ মাই ফ্রেন্ড", "এ আমার বন্ধু। (কারো পরিচয় করিয়ে দিতে)", "words to introduce a person you know",
         ("This is my friend Sakib.", "এ আমার বন্ধু সাকিব।", "Let me introduce Sakib, a friend of mine."))
L.sentence("She is from Barishal.", "শি ইজ ফ্রম বরিশাল", "সে বরিশাল থেকে এসেছে।", "Her home town is Barishal.",
           ("This is Joya. She is from Barishal.", "এ জয়া। সে বরিশাল থেকে এসেছে।", "Meet Joya; her home town is Barishal."))

# ------------------------------------------------------------------ unit test
T = U.test
T.mcq("vocab", "সন্ধ্যায় কারো সাথে দেখা হলে কী বলবেন?", "You meet someone in the evening. What do you say?",
      ["Good night!", "Good evening!", "Good morning!"], 1,
      "দেখা হলে Good evening; Good night শুধু বিদায় বা ঘুমের সময়।", "When you meet: Good evening. Good night is only for leaving or bedtime.")
T.mcq("vocab", "'teacher' মানে কী?", "What does 'teacher' mean?", ["শিক্ষক / a person who teaches", "ছাত্র / a person who studies",
                                                                  "ডাক্তার / a person who helps sick people"], 0,
      "teacher = শিক্ষক।", "teacher = a person who teaches.")
T.mcq("vocab", "কোন অক্ষরের নাম 'জে'?", "Which letter is called 'jay'?", ["G", "J", "Z"], 1,
      "J = জে, G = জি, Z = জেড।", "J = jay, G = jee, Z = zed.")
T.gap("grammar", "be-এর সঠিক রূপ লিখুন।", "Write the correct form of be.", "We ___ from Bangladesh.", ["are"],
      "we-এর সাথে are।", "we takes are.")
T.gap("grammar", "be-এর সঠিক রূপ লিখুন।", "Write the correct form of be.", "My father ___ a doctor.", ["is"],
      "my father = he (একজন), তাই is।", "my father = he (one person), so is.")
T.mcq("grammar", "আপনার মা সম্পর্কে কোনটা ঠিক?", "Which is correct about your mother?",
      ["He is a teacher.", "She is a teacher.", "She are a teacher."], 1,
      "মা = মেয়ে, তাই she; she-এর সাথে is।", "Mother is a woman, so she; she takes is.")
T.listen("শুনুন: লোকটা কোথা থেকে এসেছে?", "Listen: where is the man from?", "Hello, I am Habib. I am from Khulna.",
         ["Khulna", "Cumilla", "Dhaka"], 0, "I am from Khulna।", "I am from Khulna.")
T.listen("শুনুন: মেয়েটির নাম কী?", "Listen: what is the girl's name?", "Hi! My name is Anika. A, N, I, K, A.",
         ["Annika", "Anika", "Anita"], 1, "বানান A, N, I, K, A = Anika।", "The spelling A, N, I, K, A = Anika.")
T.listen("শুনুন: সে কী কাজ করে?", "Listen: what is her job?", "This is my sister Lipi. She is a nurse.",
         ["a teacher", "a student", "a nurse"], 2, "She is a nurse = সে একজন নার্স।", "She is a nurse.")
T.tf("reading", "পড়ুন: 'Rakib is from Sylhet. He lives in Banani now.' — রাকিব এখন সিলেটে থাকে।",
     "Read: 'Rakib is from Sylhet. He lives in Banani now.' — Rakib lives in Sylhet now.", False,
     "lives in Banani now = এখন বনানীতে থাকে।", "He lives in Banani now.")
T.mcq("reading", "পড়ুন: 'My name is Ruma. I am a doctor. I speak Bangla and English.' — রুমা কী কাজ করে?",
      "Read: 'My name is Ruma. I am a doctor. I speak Bangla and English.' — What is Ruma's job?",
      ["doctor", "teacher", "student"], 0, "I am a doctor।", "I am a doctor.")
T.type("writing", "ইংরেজিতে লিখুন: 'আপনার নাম কী?'", "Write in English: 'What is your name?' (as a question)",
       ["What is your name?", "What's your name?"], "What is your name?", "What is your name?")
T.order("writing", "শব্দ সাজিয়ে বাক্য বানান।", "Put the words in order to make a sentence.", ["I", "am", "from", "Rajshahi."],
        "কর্তা (I) + be (am) + from + জায়গা।", "Subject (I) + be (am) + from + place.")

if __name__ == "__main__":
    U.save()
