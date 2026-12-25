from enlib import Unit

U = Unit(8, "অভিজ্ঞতা: Have you ever …?", "Experiences: Have you ever …?",
         "জীবনে কী কী করেছেন বা কখনো করেননি তা বলতে পারবেন (present perfect: I have been, I've never …); অন্যকে Have you ever …? "
         "দিয়ে প্রশ্ন করতে পারবেন; নির্দিষ্ট সময় বললে past simple-এ বদলাতে পারবেন (I went there in 2022)।",
         "Say what you have done or have never done in your life (present perfect: I have been, I've never …); ask others Have you "
         "ever …?; switch to the past simple when you give a time (I went there in 2022).")

# ------------------------------------------------------------------ vocab 1: verbs and their third form
L = U.lesson("vocab", "শব্দ: ক্রিয়ার তৃতীয় রূপ (been, flown, written)", "Words: verbs and their third form (been, flown, written)",
             intro=("present perfect-এ ক্রিয়ার তৃতীয় রূপ (past participle) লাগে: see → saw → seen, fly → flew → flown। নিয়মিত ক্রিয়ায় "
                    "তৃতীয় রূপ অতীতের মতোই: visit → visited → visited। প্রতিটা কার্ডে তিন রূপই দেখুন।",
                    "The present perfect needs the third form (past participle): see → saw → seen, fly → flew → flown. For regular "
                    "verbs it is the same as the past: visit → visited → visited. Look at all three forms on each card."))
L.verb("fly", "ফ্লাই", "ওড়া; বিমানে যাওয়া", "to move through the air; to travel by plane",
       ("I have never flown in a plane.", "আমি কখনো বিমানে চড়িনি।", "A plane trip is something I have not done."),
       s3="flies", ing="flying", past="flew", forms=["flew", "flown"])
L.verb("try", "ট্রাই", "চেষ্টা করা; চেখে দেখা", "to do or taste something to see what it is like",
       ("Have you ever tried hilsa?", "আপনি কি কখনো ইলিশ খেয়ে দেখেছেন?", "Is hilsa a fish you have eaten?"),
       s3="tries", ing="trying", past="tried", forms=["tried"])
L.verb("taste", "টেস্ট", "স্বাদ নেওয়া, চেখে দেখা", "to put a little food in your mouth to know its flavour",
       ("Taste this dal. Is it too spicy?", "ডালটা চেখে দেখো। বেশি ঝাল?", "Have a little of this dal. Is it too hot?"),
       s3="tastes", ing="tasting", past="tasted")
L.verb("write", "রাইট", "লেখা", "to put words on paper or on a screen",
       ("I have written a letter to my uncle.", "আমি চাচাকে একটা চিঠি লিখেছি।", "A letter to my uncle is ready."),
       s3="writes", ing="writing", past="wrote", forms=["wrote", "written"])
L.verb("hear", "হিয়ার", "শোনা (কানে আসা)", "to get sounds with your ears",
       ("Have you heard this song?", "তুমি কি এই গানটা শুনেছ?", "Do you know this song?"),
       s3="hears", ing="hearing", past="heard", forms=["heard"])
L.verb("know", "নো", "জানা, চেনা", "to have information in your head; to have met a person before",
       ("I have known Rafi since school.", "স্কুল থেকে আমি রাফিকে চিনি।", "Rafi and I have been friends from our school days."),
       s3="knows", ing="knowing", past="knew", forms=["knew", "known"])
L.verb("give", "গিভ", "দেওয়া", "to put something in a person's hand or let them have it",
       ("My father gave me a new phone.", "বাবা আমাকে একটা নতুন ফোন দিয়েছিলেন।", "I got a new phone from my father."),
       s3="gives", ing="giving", past="gave", forms=["gave", "given"])
L.noun("letter", "লেটার", "চিঠি", "a written message that you send by post",
       ("I wrote a letter to my grandmother.", "আমি নানিকে একটা চিঠি লিখেছিলাম।", "I sent my grandmother a written message."),
       plural="letters")
L.phrase("been", "বিন", "be-র তৃতীয় রূপ; have been to = গিয়েছি (ঘুরে এসেছি)", "the third form of be; have been to = have visited",
         ("I have been to Sylhet three times.", "আমি তিনবার সিলেট গিয়েছি।", "I have visited Sylhet on three trips."))
L.phrase("seen · eaten · done", "সিন · ইটেন · ডান", "see, eat, do-র তৃতীয় রূপ", "the third forms of see, eat and do",
         ("I have done my homework.", "আমি হোমওয়ার্ক করে ফেলেছি।", "My homework is finished."))
L.phrase("gone · met · won", "গন · মেট · ওয়ান", "go, meet, win-এর তৃতীয় রূপ", "the third forms of go, meet and win",
         ("Our team has won the cup!", "আমাদের দল কাপ জিতেছে!", "Our team is the winner of the cup!"))
L.noun("team", "টিম", "দল", "a group of people who play or work together",
       ("Our cricket team has eleven players.", "আমাদের ক্রিকেট দলে এগারোজন খেলোয়াড়।", "Eleven people play together in our cricket group."),
       plural="teams")

# ------------------------------------------------------------------ vocab 2: experiences
L = U.lesson("vocab", "শব্দ: নতুন অভিজ্ঞতা", "Words: new experiences",
             intro=("জীবনের অভিজ্ঞতার কথা বলতে: abroad (বিদেশে), famous (বিখ্যাত), exciting (রোমাঞ্চকর), once/twice (একবার/দুবার)।",
                    "To talk about life experiences: abroad, famous, exciting, once, twice."))
L.word("adv", "abroad", "অ্যাব্রড", "বিদেশে", "in or to another country",
       ("My uncle has worked abroad for ten years.", "আমার চাচা দশ বছর ধরে বিদেশে কাজ করছেন।", "My uncle's job has been in another country for ten years."))
L.adj("foreign", "ফরেন", "বিদেশি", "from another country",
      ("Have you ever met a foreign tourist?", "আপনি কি কখনো কোনো বিদেশি পর্যটকের সাথে পরিচিত হয়েছেন?",
       "Is there a visitor from another country that you have met?"))
L.noun("world", "ওয়ার্ল্ড", "পৃথিবী, বিশ্ব", "all the countries and people on earth",
       ("I want to travel around the world.", "আমি সারা পৃথিবী ঘুরতে চাই।", "My dream is to visit many countries on earth."), plural="-")
L.adj("famous", "ফেমাস", "বিখ্যাত", "known by a lot of people",
      ("Cox's Bazar has a famous beach.", "কক্সবাজারে একটা বিখ্যাত সৈকত আছে।", "Lots of people know the beach at Cox's Bazar."))
L.adj("exciting", "এক্সাইটিং", "রোমাঞ্চকর, উত্তেজনাপূর্ণ", "making you feel very happy and full of energy",
      ("The cricket match was very exciting.", "ক্রিকেট ম্যাচটা খুব রোমাঞ্চকর ছিল।", "The cricket game made us very happy and full of energy."))
L.adj("amazing", "অ্যামেজিং", "অসাধারণ, চমৎকার", "very surprising and very good",
      ("The view from the hill was amazing.", "পাহাড় থেকে দৃশ্যটা অসাধারণ ছিল।", "What we saw from the hill was wonderful."))
L.adj("scary", "স্কেয়ারি", "ভয়ের, ভয়ংকর", "making you afraid",
      ("The storm at night was scary.", "রাতের ঝড়টা ভয়ের ছিল।", "The storm at night made us afraid."))
L.word("adv", "once", "ওয়ান্স", "একবার", "one time",
       ("I have been to Chattogram once.", "আমি একবার চট্টগ্রাম গিয়েছি।", "I have visited Chattogram one time."))
L.word("adv", "ever", "এভার", "কখনো (প্রশ্নে: জীবনে কোনো সময়)", "at any time in your life (in questions)",
       ("Have you ever been to India?", "আপনি কি কখনো ভারতে গিয়েছেন?", "Is India a country you have visited at any time?"))
L.noun("museum", "মিউজিয়াম", "জাদুঘর", "a building where you can see old or interesting things",
       ("We visited the National Museum in Shahbagh.", "আমরা শাহবাগে জাতীয় জাদুঘর দেখতে গিয়েছিলাম।",
        "We saw the big building of old things in Shahbagh."), plural="museums", forms=["National"])
L.noun("zoo", "জু", "চিড়িয়াখানা", "a place where people can see wild animals",
       ("The children loved the zoo in Mirpur.", "মিরপুরের চিড়িয়াখানা বাচ্চাদের খুব ভালো লেগেছিল।",
        "The kids enjoyed the animal park in Mirpur a lot."), plural="zoos")
L.noun("stadium", "স্টেডিয়াম", "স্টেডিয়াম", "a large place for sports with seats all around",
       ("I have watched a match at the stadium.", "আমি স্টেডিয়ামে একটা ম্যাচ দেখেছি।", "I have seen a game at the big sports ground."),
       plural="stadiums")
L.noun("horse", "হর্স", "ঘোড়া", "a large animal that people ride",
       ("Have you ever ridden a horse?", "তুমি কি কখনো ঘোড়ায় চড়েছ?", "Is a horse something you have sat on and ridden?"),
       plural="horses", forms=["ridden"])

# ------------------------------------------------------------------ phrases
L = U.lesson("phrases", "বাক্যাংশ: অভিজ্ঞতা নিয়ে প্রশ্ন ও উত্তর", "Phrases: asking and answering about experiences")
L.phrase("Have you ever …?", "হ্যাভ ইউ এভার", "আপনি কি কখনো … করেছেন?", "a question about your life up to now: Have you ever done it?",
         ("Have you ever eaten hilsa from the Padma?", "আপনি কি কখনো পদ্মার ইলিশ খেয়েছেন?", "Is Padma hilsa a fish you have eaten?"))
L.phrase("Yes, I have. · No, I haven't.", "ইয়েস, আই হ্যাভ · নো, আই হ্যাভন্ট", "হ্যাঁ, করেছি। · না, করিনি।",
         "short answers to Have you …?: yes or no",
         ("Have you seen the new metro? No, I haven't.", "নতুন মেট্রো দেখেছ? না, দেখিনি।", "Is the new metro something you know? No, not yet."))
L.phrase("I've never …", "আইভ নেভার", "আমি কখনো … করিনি", "at no time in my life have I …",
         ("I've never been abroad.", "আমি কখনো বিদেশে যাইনি।", "At no time in my life have I visited another country."))
L.phrase("How many times?", "হাউ মেনি টাইমস", "কতবার?", "What is the number of times?",
         ("You've been to Cox's Bazar? How many times?", "তুমি কক্সবাজার গিয়েছ? কতবার?", "You have visited Cox's Bazar? On how many trips?"))
L.phrase("When did you go?", "হোয়েন ডিড ইউ গো", "কবে গিয়েছিলেন?", "At what time was your trip?",
         ("You've been to India? When did you go?", "আপনি ভারতে গিয়েছেন? কবে গিয়েছিলেন?", "You have visited India? At what time was your trip?"))
L.phrase("How was it?", "হাউ ওয়াজ ইট", "কেমন ছিল?", "Was it good or bad? Please describe it.",
         ("You went to the zoo? How was it?", "তুমি চিড়িয়াখানায় গিয়েছিলে? কেমন ছিল?", "You visited the zoo? Was it good or bad?"))
L.phrase("It was amazing!", "ইট ওয়াজ অ্যামেজিং", "অসাধারণ ছিল!", "It was wonderful!",
         ("How was the boat trip? It was amazing!", "নৌকাভ্রমণ কেমন ছিল? অসাধারণ ছিল!", "Did you like the boat trip? It was wonderful!"))
L.phrase("Not yet.", "নট ইয়েট", "এখনো না।", "It has not happened up to now.",
         ("Have you tried the new restaurant? Not yet.", "নতুন রেস্তোরাঁটা চেখে দেখেছ? এখনো না।",
          "Is the new restaurant a place you know? It has not happened up to now."))

# ------------------------------------------------------------------ sentences
L = U.lesson("sentences", "বাক্য: আমার জীবনের অভিজ্ঞতা", "Sentences: experiences in my life")
L.sentence("I have been to Cox's Bazar twice.", "আই হ্যাভ বিন টু কক্স'স বাজার টোয়াইস", "আমি দুবার কক্সবাজার গিয়েছি।",
           "I have visited Cox's Bazar on two trips.",
           ("I have been to Cox's Bazar twice, and I love it.", "আমি দুবার কক্সবাজার গিয়েছি, আর জায়গাটা খুব ভালোবাসি।",
            "I have visited Cox's Bazar on two trips, and I love the place."))
L.sentence("She has never flown in a plane.", "শি হ্যাজ নেভার ফ্লোন ইন আ প্লেন", "সে কখনো বিমানে চড়েনি।",
           "A plane trip is something she has not done.",
           ("My grandmother is seventy, but she has never flown in a plane.", "আমার নানির বয়স সত্তর, কিন্তু তিনি কখনো বিমানে চড়েননি।",
            "My grandmother is 70, but a plane trip is something she has not done."))
L.sentence("Have you ever met a famous person?", "হ্যাভ ইউ এভার মেট আ ফেমাস পার্সন", "আপনি কি কখনো কোনো বিখ্যাত মানুষের সাথে দেখা করেছেন?",
           "Is there a well-known person you have met?",
           ("Tell me, have you ever met a famous person?", "বলুন তো, আপনি কি কখনো কোনো বিখ্যাত মানুষের সাথে দেখা করেছেন?",
            "Tell me, is there a well-known person you have met?"))
L.sentence("We have lived in Dhaka for five years.", "উই হ্যাভ লিভড ইন ঢাকা ফর ফাইভ ইয়ার্স", "আমরা পাঁচ বছর ধরে ঢাকায় থাকি।",
           "Our home has been in Dhaka for five years, and it still is.",
           ("We have lived in Dhaka for five years, in Mirpur.", "আমরা পাঁচ বছর ধরে ঢাকার মিরপুরে থাকি।",
            "Our home has been in Mirpur, Dhaka, for five years, and it still is."))
L.sentence("I went to Sylhet in 2022.", "আই ওয়েন্ট টু সিলেট ইন টোয়েন্টি টোয়েন্টি-টু", "আমি ২০২২ সালে সিলেট গিয়েছিলাম।",
           "My trip to Sylhet was in 2022.",
           ("I have been to Sylhet. I went there in 2022.", "আমি সিলেট গিয়েছি। ২০২২ সালে গিয়েছিলাম।",
            "I have visited Sylhet. My trip was in 2022."))
L.sentence("He has gone to the market.", "হি হ্যাজ গন টু দ্য মার্কেট", "সে বাজারে গেছে (এখনো ফেরেনি)।",
           "He is at the market now and will come back later.",
           ("Karim isn't here. He has gone to the market.", "করিম এখানে নেই। সে বাজারে গেছে।",
            "Karim is not in the house. He is at the market now and will come back later."))

# ------------------------------------------------------------------ grammar
L = U.lesson(
    "grammar", "ব্যাকরণ: present perfect — ever, never, been / gone", "Grammar: present perfect — ever, never, been / gone",
    explain=(
        "১) জীবনের অভিজ্ঞতা (কবে, তা বলছি না): have / has + ক্রিয়ার তৃতীয় রূপ। I have visited Sylhet. She has eaten sushi। "
        "he/she/it-এর সাথে has।\n"
        "২) প্রশ্ন: Have you ever …? (কখনো …?) — Yes, I have. / No, I haven't। না-বাচক: I have never … বা I haven't …।\n"
        "৩) সময় বললেই past simple: I have been to Sylhet. I went there in 2022 (in 2022 / last year / two years ago-এর সাথে "
        "present perfect নয়)। 'I have visited Sylhet last year' ভুল।\n"
        "৪) been vs gone: He has been to Dhaka = ঢাকায় গিয়ে ফিরে এসেছে; He has gone to Dhaka = ঢাকায় গেছে, এখনো সেখানে।\n"
        "৫) for / since (এখনো চলছে): I have lived here for five years / since 2020।\n"
        "৬) সাধারণ ভুল: 'I have went' (ঠিক: I have gone/been), 'Did you ever …?' (ঠিক: Have you ever …?), 'She have seen' "
        "(ঠিক: She has seen)।",
        "1) Life experiences (we do not say when): have / has + the third form of the verb. I have visited Sylhet. She has eaten "
        "sushi. Use has with he/she/it.\n"
        "2) Questions: Have you ever …? — Yes, I have. / No, I haven't. Negative: I have never … or I haven't ….\n"
        "3) When you say the time, use the past simple: I have been to Sylhet. I went there in 2022 (no present perfect with in "
        "2022 / last year / two years ago). 'I have visited Sylhet last year' is wrong.\n"
        "4) been vs gone: He has been to Dhaka = he went and came back; He has gone to Dhaka = he went and is still there.\n"
        "5) for / since (still true now): I have lived here for five years / since 2020.\n"
        "6) Common mistakes: 'I have went' (right: I have gone/been), 'Did you ever …?' (right: Have you ever …?), 'She have seen' "
        "(right: She has seen)."),
    table=[["experience", "have/has + third form", "I have visited Sylhet. She has flown to Dubai."],
           ["question", "Have you ever + third form?", "Have you ever eaten hilsa? Yes, I have."],
           ["with a time", "past simple", "I went there in 2022. We met last year."]])
L.phrase("I have visited · she has seen", "আই হ্যাভ ভিজিটেড · শি হ্যাজ সিন", "have/has + তৃতীয় রূপ (করেছি, দেখেছে)",
         "have or has + the third form of the verb",
         ("She has seen the sea three times.", "সে তিনবার সমুদ্র দেখেছে।", "She has visited the sea on three trips."))
L.phrase("I haven't · she hasn't", "আই হ্যাভন্ট · শি হ্যাজন্ট", "না-বাচক: করিনি, করেনি", "the negative: have not, has not",
         ("I haven't tried hilsa.", "আমি ইলিশ চেখে দেখিনি।", "Hilsa is not a food I have eaten."))
L.phrase("has been to · has gone to", "হ্যাজ বিন টু · হ্যাজ গন টু", "গিয়ে ফিরে এসেছে · গেছে (এখনো সেখানে)",
         "visited and came back, or went and is still there",
         ("Mina has gone to Khulna. She'll be back on Sunday.", "মিনা খুলনা গেছে। রবিবার ফিরবে।",
          "Mina is in Khulna now. She'll return on Sunday."))
L.phrase("for five years · since 2020", "ফর ফাইভ ইয়ার্স · সিন্স টোয়েন্টি টোয়েন্টি", "পাঁচ বছর ধরে · ২০২০ থেকে",
         "for a length of time, since a starting point like 2020",
         ("I have worked here since 2020.", "আমি ২০২০ থেকে এখানে কাজ করছি।", "My job here started in 2020 and goes on now."))
L.gap("grammar", "have বা has লিখুন।", "Write have or has.", "My brother ___ never been abroad.", ["has"],
      "my brother = he → has।", "my brother = he → has.")
L.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["Did you ever eat hilsa?", "Have you ever eaten hilsa?", "Have you ever ate hilsa?"], 1,
      "Have + ever + তৃতীয় রূপ eaten।", "Have + ever + third form eaten.")
L.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["I have visited Sylhet last year.", "I visited Sylhet last year.",
      "I have visit Sylhet last year."], 1, "last year থাকলে past simple।", "With last year use the past simple.")
L.gap("grammar", "বন্ধনীর ক্রিয়ার তৃতীয় রূপ লিখুন: (write)", "Write the third form: (write)", "I have ___ three emails today.", ["written"],
      "write → wrote → written।", "write → wrote → written.")

# ------------------------------------------------------------------ reading
L = U.lesson(
    "reading", "পড়া: অফিসের জরিপ — Have you ever …?", "Reading: an office survey — Have you ever …?",
    text=("OUR OFFICE SURVEY: HAVE YOU EVER …?\nThis month we asked 40 people in our office about their experiences.\n"
          "- 31 people have been to Cox's Bazar, but only 9 have been to Saint Martin's Island.\n- 18 people have flown in a "
          "plane. 12 of them have travelled abroad, usually to India, Thailand or Saudi Arabia.\n- Only 5 people have never "
          "eaten hilsa from the Padma. Most people say it is the best fish in the world!\n- 22 people have watched a cricket "
          "match at the stadium in Mirpur.\n- Nobody has ridden a horse, but 3 people have ridden an elephant in Sylhet.\n"
          "Our manager, Mr Rahman, has done everything on the list. Last year he went to Nepal and climbed a mountain!",
          "আমাদের অফিসের জরিপ: আপনি কি কখনো …?\nএই মাসে আমরা অফিসের ৪০ জনকে তাঁদের অভিজ্ঞতা নিয়ে জিজ্ঞেস করেছি।\n"
          "- ৩১ জন কক্সবাজার গিয়েছেন, কিন্তু মাত্র ৯ জন সেন্ট মার্টিন দ্বীপে গিয়েছেন।\n- ১৮ জন বিমানে চড়েছেন। তাঁদের ১২ জন বিদেশে গেছেন, "
          "সাধারণত ভারত, থাইল্যান্ড বা সৌদি আরবে।\n- মাত্র ৫ জন কখনো পদ্মার ইলিশ খাননি। বেশিরভাগ মানুষ বলেন এটা পৃথিবীর সবচেয়ে ভালো মাছ!\n"
          "- ২২ জন মিরপুর স্টেডিয়ামে ক্রিকেট ম্যাচ দেখেছেন।\n- কেউ ঘোড়ায় চড়েননি, কিন্তু ৩ জন সিলেটে হাতিতে চড়েছেন।\n"
          "আমাদের ম্যানেজার জনাব রহমান তালিকার সব কিছুই করেছেন। গত বছর তিনি নেপাল গিয়ে একটা পাহাড়ে উঠেছিলেন!",
          "An office survey of 40 people: 31 have been to Cox's Bazar, 18 have flown, 12 have been abroad, only 5 have never eaten "
          "Padma hilsa, 22 have watched cricket at Mirpur, nobody has ridden a horse, and the manager has done everything."))
L.noun("survey", "সার্ভে", "জরিপ", "a list of questions that you ask many people",
       ("We did a survey of our customers.", "আমরা আমাদের ক্রেতাদের ওপর একটা জরিপ করেছিলাম।", "We asked our customers a list of questions."),
       plural="surveys")
L.noun("hilsa", "হিলসা", "ইলিশ মাছ", "the famous river fish of Bangladesh",
       ("Hilsa is expensive in the market this year.", "এ বছর বাজারে ইলিশের দাম বেশি।", "The famous river fish costs a lot at the market this year."),
       plural="-")
L.noun("mountain", "মাউন্টেন", "পর্বত, বড় পাহাড়", "a very high hill",
       ("He has climbed a mountain in Nepal.", "সে নেপালে একটা পর্বতে উঠেছে।", "He has gone up a very high hill in Nepal."),
       plural="mountains", forms=["Nepal"])
L.word("pron", "nobody", "নোবডি", "কেউ না", "not one person",
       ("Nobody has ridden a horse.", "কেউ ঘোড়ায় চড়েনি।", "Not one person has sat on a horse."))
L.tf("reading", "অফিসের সবাই কক্সবাজার গিয়েছেন।", "Everyone in the office has been to Cox's Bazar.", False,
     "31 people have been to Cox's Bazar — ৪০ জনের মধ্যে ৩১ জন, সবাই নয়।", "31 of 40 people — not everyone.")
L.mcq("reading", "কতজন কখনো পদ্মার ইলিশ খাননি?", "How many people have never eaten Padma hilsa?", ["5", "9", "18"], 0,
      "Only 5 people have never eaten hilsa।", "Only 5 people have never eaten hilsa.")
L.mcq("reading", "গত বছর ম্যানেজার কী করেছিলেন?", "What did the manager do last year?",
      ["He rode an elephant.", "He climbed a mountain in Nepal.", "He went to Saint Martin's Island."], 1,
      "Last year he went to Nepal and climbed a mountain।", "Last year he went to Nepal and climbed a mountain.")

# ------------------------------------------------------------------ listening
L = U.lesson(
    "listening", "শোনা: দুই বন্ধুর অভিজ্ঞতার গল্প", "Listening: two friends talk about experiences",
    script=[
        ("A", "Ruma, have you ever been abroad?", "রুমা, তুমি কি কখনো বিদেশে গিয়েছ?", "Ruma, have you visited another country?"),
        ("B", "Yes, I have. I've been to India twice.", "হ্যাঁ, গিয়েছি। দুবার ভারতে গিয়েছি।", "Yes. I have visited India on two trips."),
        ("A", "Really? When did you go?", "সত্যি? কবে গিয়েছিলে?", "Is that true? At what time were the trips?"),
        ("B", "The first time was in 2019, with my parents. We went to Kolkata by train.",
         "প্রথমবার ২০১৯ সালে, মা-বাবার সাথে। আমরা ট্রেনে কলকাতা গিয়েছিলাম।", "First in 2019 with my mother and father; we took the train to Kolkata."),
        ("A", "Have you ever flown in a plane?", "তুমি কি কখনো বিমানে চড়েছ?", "Is a plane trip something you have done?"),
        ("B", "No, I haven't. I'm a bit scared! What about you, Habib?", "না, চড়িনি। একটু ভয় পাই! আর তোমার কী খবর, হাবিব?",
         "Not yet. Flying makes me a little afraid! And you, Habib?"),
        ("A", "I've never been abroad, but I've flown to Cox's Bazar. It was amazing!",
         "আমি কখনো বিদেশে যাইনি, কিন্তু বিমানে কক্সবাজার গিয়েছি। অসাধারণ ছিল!", "Another country, not yet; but I have taken a plane to Cox's Bazar. It was wonderful!"),
    ])
L.word("adv", "really", "রিয়েলি", "সত্যি; খুব", "in truth; also, very",
       ("Really? You've been to India?", "সত্যি? তুমি ভারতে গিয়েছ?", "Is that true? You have visited India?"))
L.phrase("the first time", "দ্য ফার্স্ট টাইম", "প্রথমবার", "on the first occasion",
         ("The first time I saw the sea, I was ten.", "প্রথমবার যখন সমুদ্র দেখি, আমার বয়স ছিল দশ।", "On the first occasion I saw the sea, I was ten."))
L.adj("scared", "স্কেয়ার্ড", "ভীত, ভয় পাওয়া", "afraid",
      ("My little brother is scared of the dark.", "আমার ছোট ভাই অন্ধকারে ভয় পায়।", "My little brother is afraid when the lights are off."),
      forms=["dark"])
L.listen("শুনুন: রুমা কতবার ভারতে গিয়েছে?", "Listen: how many times has Ruma been to India?", "Yes, I have. I've been to India twice.",
         ["once", "twice", "three times"], 1, "I've been to India twice — দুবার।", "I've been to India twice.")
L.listen("শুনুন: রুমা প্রথমবার কবে গিয়েছিল?", "Listen: when did Ruma go the first time?",
         "The first time was in 2019, with my parents. We went to Kolkata by train.", ["in 2009", "in 2019", "in 2021"], 1,
         "The first time was in 2019।", "The first time was in 2019.")
L.listen("শুনুন: হাবিব বিমানে কোথায় গিয়েছে?", "Listen: where has Habib flown to?",
         "I've never been abroad, but I've flown to Cox's Bazar. It was amazing!", ["to India", "to Cox's Bazar", "to Sylhet"], 1,
         "I've flown to Cox's Bazar।", "I've flown to Cox's Bazar.")

# ------------------------------------------------------------------ writing
L = U.lesson(
    "writing", "লেখা: অনলাইন বন্ধুকে অভিজ্ঞতার কথা", "Writing: experiences for an online friend",
    task=("একজন অনলাইন বন্ধুকে একটা ছোট ই-মেইল লিখুন (প্রায় ৬০ শব্দ): দুটো জিনিস যা আপনি করেছেন (I have …), একটা যা কখনো করেননি "
          "(I've never …), একটা অভিজ্ঞতার সময় ও বিবরণ past simple-এ (I went … in …, It was …), আর বন্ধুকে একটা Have you ever …? প্রশ্ন।",
          "Write a short email to an online friend (about 60 words): two things you have done (I have …), one thing you have never done "
          "(I've never …), the time and details of one experience in the past simple (I went … in …, It was …), and a Have you ever …? "
          "question for your friend."),
    min_words=60,
    checks=[(["i have ", "i've "], "have + তৃতীয় রূপ", "have + third form"),
            (["never"], "কখনো করেননি এমন জিনিস", "Something you have never done"),
            (["in 20", "last year", "ago", "last month"], "একটা নির্দিষ্ট সময় (past simple)", "A time (past simple)"),
            (["it was", "was amazing", "was exciting", "was beautiful"], "কেমন ছিল লিখেছেন", "You said what it was like"),
            (["have you ever"], "Have you ever …? প্রশ্ন", "A Have you ever …? question")],
    model=("Hi Sara,\nThanks for your email! I have been to many places in Bangladesh. I have seen the tea gardens in Sylhet and I "
           "have swum in the sea at Cox's Bazar. I went to Cox's Bazar last year with my cousins. It was amazing! But I've never "
           "flown in a plane. Have you ever been to Asia? You should visit Bangladesh!\nBest wishes,\nNusrat",
           "হাই সারা,\nতোমার ই-মেইলের জন্য ধন্যবাদ! আমি বাংলাদেশের অনেক জায়গায় গিয়েছি। সিলেটের চা-বাগান দেখেছি আর কক্সবাজারে সমুদ্রে সাঁতার কেটেছি। "
           "গত বছর কাজিনদের সাথে কক্সবাজার গিয়েছিলাম। অসাধারণ ছিল! কিন্তু আমি কখনো বিমানে চড়িনি। তুমি কি কখনো এশিয়ায় এসেছ? তোমার "
           "বাংলাদেশে আসা উচিত!\nশুভেচ্ছা,\nনুসরাত",
           "Nusrat tells Sara she has seen Sylhet's tea gardens and swum at Cox's Bazar (last year, amazing), has never flown, and "
           "asks whether Sara has been to Asia."))
L.sentence("I have seen the tea gardens in Sylhet.", "আই হ্যাভ সিন দ্য টি গার্ডেনস ইন সিলেট", "আমি সিলেটের চা-বাগান দেখেছি।",
           "The tea farms of Sylhet are a place I have visited.",
           ("I have seen the tea gardens in Sylhet, and they are beautiful.", "আমি সিলেটের চা-বাগান দেখেছি, খুব সুন্দর।",
            "The tea farms of Sylhet are a place I have visited, and they are lovely."))
L.sentence("You should visit Bangladesh!", "ইউ শুড ভিজিট বাংলাদেশ", "তোমার বাংলাদেশে আসা উচিত!", "My advice: come and see Bangladesh!",
           ("You have never been to Asia? You should visit Bangladesh!", "তুমি কখনো এশিয়ায় আসোনি? তোমার বাংলাদেশে আসা উচিত!",
            "You have never seen Asia? My advice: come and see Bangladesh!"))

# ------------------------------------------------------------------ speaking
L = U.lesson(
    "speaking", "বলা: Have you ever …? খেলা", "Speaking: the Have you ever …? game",
    task=("জোরে বলুন: সঙ্গীকে চারটা Have you ever …? প্রশ্ন করুন (বিমানে চড়া, ইলিশ খাওয়া, চিড়িয়াখানা, বিখ্যাত মানুষ)। তারপর নিজের দুটো "
          "অভিজ্ঞতা বলুন — একটা হ্যাঁ (I have …) আর একটা না (I've never …) — আর হ্যাঁ-বাচকটার সময় ও কেমন ছিল past simple-এ বলুন।",
          "Say aloud: ask your partner four Have you ever …? questions (fly in a plane, eat hilsa, the zoo, a famous person). Then say "
          "two experiences of your own — one yes (I have …) and one no (I've never …) — and give the time and what it was like for "
          "the yes one in the past simple."),
    checks=[(["have you ever"], "Have you ever …? প্রশ্ন", "Have you ever …? questions"),
            (["i have ", "i've been", "i've seen", "i've eaten"], "হ্যাঁ-বাচক অভিজ্ঞতা", "A yes experience"),
            (["never", "haven't"], "না-বাচক অভিজ্ঞতা", "A no experience"),
            (["in 20", "last year", "ago", "when i was"], "সময় বলেছেন (past simple)", "A time (past simple)"),
            (["it was", "was amazing", "was scary", "was exciting"], "কেমন ছিল বলেছেন", "What it was like")],
    model=("Have you ever flown in a plane? Have you ever eaten hilsa? Have you ever been to the zoo? Have you ever met a famous "
           "person? I have been to the zoo in Mirpur. I went there two years ago with my nephew. It was exciting! But I've never "
           "met a famous person.",
           "তুমি কি কখনো বিমানে চড়েছ? কখনো ইলিশ খেয়েছ? কখনো চিড়িয়াখানায় গিয়েছ? কখনো কোনো বিখ্যাত মানুষের সাথে দেখা হয়েছে? আমি মিরপুরের "
           "চিড়িয়াখানায় গিয়েছি। দুই বছর আগে ভাগ্নের সাথে গিয়েছিলাম। খুব মজার ছিল! কিন্তু কখনো কোনো বিখ্যাত মানুষের সাথে দেখা হয়নি।",
           "The speaker asks four Have you ever questions, says they have been to the zoo in Mirpur (two years ago, exciting) and "
           "have never met a famous person."))
L.sentence("I went there two years ago.", "আই ওয়েন্ট দেয়ার টু ইয়ার্স অ্যাগো", "আমি দুই বছর আগে সেখানে গিয়েছিলাম।",
           "My visit to that place was two years before now.",
           ("I've been to the zoo. I went there two years ago.", "আমি চিড়িয়াখানায় গিয়েছি। দুই বছর আগে গিয়েছিলাম।",
            "I have visited the zoo. My visit was two years before now."))
L.sentence("I've never met a famous person.", "আইভ নেভার মেট আ ফেমাস পার্সন", "আমার কখনো কোনো বিখ্যাত মানুষের সাথে দেখা হয়নি।",
           "A well-known person is someone I have not met at any time.",
           ("I've seen many cricket players on TV, but I've never met a famous person.", "টিভিতে অনেক ক্রিকেটার দেখেছি, কিন্তু কখনো কোনো বিখ্যাত মানুষের সাথে দেখা হয়নি।",
            "Many cricket players were on my TV, but a well-known person is someone I have not met."))

# ------------------------------------------------------------------ unit test
T = U.test
T.mcq("vocab", "'fly'-এর তৃতীয় রূপ কোনটা?", "What is the third form of 'fly'?", ["flied", "flown", "flew"], 1,
      "fly → flew → flown।", "fly → flew → flown.")
T.mcq("vocab", "'abroad' মানে কী?", "What does 'abroad' mean?", ["বিদেশে / in another country", "বাসায় / at home", "গ্রামে / in a village"], 0,
      "abroad = বিদেশে।", "abroad = in another country.")
T.mcq("vocab", "যে জায়গায় পুরোনো বা আকর্ষণীয় জিনিস দেখা যায় …", "A building where you can see old or interesting things is a …",
      ["stadium", "museum", "zoo"], 1, "museum = জাদুঘর।", "museum.")
T.gap("grammar", "have বা has লিখুন।", "Write have or has.", "___ you ever ridden a horse?", ["Have"],
      "you → Have you ever …?", "you → Have you ever …?")
T.gap("grammar", "বন্ধনীর ক্রিয়ার তৃতীয় রূপ লিখুন: (eat)", "Write the third form: (eat)", "I have never ___ sushi.", ["eaten"],
      "eat → ate → eaten।", "eat → ate → eaten.")
T.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["She have been to India.", "She has been to India.", "She has went to India."], 1,
      "she → has + been।", "she → has + been.")
T.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["I have seen him yesterday.", "I saw him yesterday.", "I have see him yesterday."], 1,
      "yesterday থাকলে past simple।", "With yesterday use the past simple.")
T.listen("শুনুন: সে কতবার সিলেট গিয়েছে?", "Listen: how many times has she been to Sylhet?", "I've been to Sylhet three times. I love the tea gardens.",
         ["once", "twice", "three times"], 2, "three times — তিনবার।", "three times.")
T.listen("শুনুন: লোকটা কখনো কী করেনি?", "Listen: what has the man never done?", "I've travelled a lot by train, but I've never flown.",
         ["travelled by train", "flown", "seen the sea"], 1, "I've never flown — কখনো বিমানে চড়েনি।", "I've never flown.")
T.listen("শুনুন: করিম এখন কোথায়?", "Listen: where is Karim now?", "Karim isn't at home. He has gone to Chattogram for work.",
         ["at home", "in Chattogram", "back from Chattogram"], 1, "He has gone to Chattogram — এখন সেখানে।",
         "He has gone to Chattogram — he is there now.")
T.tf("reading", "পড়ুন: 'Tanvir has lived in Uttara since 2018.' — তানভীর এখনো উত্তরায় থাকে।",
     "Read: 'Tanvir has lived in Uttara since 2018.' — Tanvir still lives in Uttara.", True,
     "has lived … since 2018 — এখনো চলছে।", "has lived … since 2018 — still true now.")
T.mcq("reading", "পড়ুন: 'I've been to Rangamati. I went there in 2021 and took a boat on the lake.' — সে কবে রাঙামাটি গিয়েছিল?",
      "Read: 'I've been to Rangamati. I went there in 2021 and took a boat on the lake.' — When did he go to Rangamati?",
      ["in 2012", "in 2021", "last week"], 1, "I went there in 2021।", "I went there in 2021.")
T.type("writing", "ইংরেজিতে লিখুন: 'আমি কখনো বিদেশে যাইনি।'", "Write in English: 'At no time have I visited another country.' (start with I've never)",
       ["I've never been abroad.", "I have never been abroad.", "I've never been abroad"], "I've never been abroad।", "I've never been abroad.")
T.order("writing", "শব্দ সাজিয়ে প্রশ্ন বানান।", "Put the words in order to make a question.",
        ["Have", "you", "ever", "eaten", "hilsa?"], "Have + you + ever + তৃতীয় রূপ?", "Have + you + ever + third form?")

if __name__ == "__main__":
    U.save()
