from enlib import Unit

U = Unit(2, "স্কুলের দিন ও বড় হওয়া: জীবনের গল্প", "School days and growing up: my life story",
         "নিজের ছোটবেলা, স্কুলজীবন ও জীবনের বড় ঘটনা (জন্ম, স্কুল, চাকরি, বিয়ে) সহজ বাক্যে বলতে পারবেন; অতীত নিয়ে প্রশ্ন করতে "
         "(Did you …? Where did you …?) ও না-বাচক উত্তর (didn't) দিতে পারবেন; জন্মের তারিখ ও জায়গা বলতে পারবেন (I was born in …)।",
         "Talk simply about your childhood, school life and big life events (birth, school, job, marriage); ask questions about "
         "the past (Did you …? Where did you …?) and answer in the negative (didn't); say when and where you were born (I was born in …).")

# ------------------------------------------------------------------ vocab 1: school days
L = U.lesson("vocab", "শব্দ: স্কুলের দিন", "Words: school days",
             intro=("ছোটবেলার স্কুলের কথা বলতে এই শব্দগুলো লাগে। বাংলাদেশে primary school (প্রাথমিক), high school (মাধ্যমিক), "
                    "তারপর college — আর SSC, HSC পরীক্ষা।",
                    "You need these words to talk about your school days. In Bangladesh: primary school, high school, then "
                    "college — and the SSC and HSC exams."))
L.noun("primary school", "প্রাইমারি স্কুল", "প্রাথমিক বিদ্যালয়", "the first school for children from about six to ten",
       ("I went to a primary school in my village.", "আমি গ্রামের একটা প্রাথমিক বিদ্যালয়ে পড়তাম।",
        "As a small child I studied at the first school in my village."), plural="primary schools")
L.noun("high school", "হাই স্কুল", "উচ্চ বিদ্যালয় (মাধ্যমিক)", "the school for older children, until the SSC exam",
       ("My high school was near the river.", "আমার উচ্চ বিদ্যালয় নদীর কাছে ছিল।",
        "The school where I studied until the SSC was close to the river."), plural="high schools")
L.noun("classmate", "ক্লাসমেট", "সহপাঠী", "a person who studies in the same class as you",
       ("Rafi was my classmate in high school.", "রাফি উচ্চ বিদ্যালয়ে আমার সহপাঠী ছিল।",
        "Rafi and I studied in the same class in high school."), plural="classmates")
L.noun("uniform", "ইউনিফর্ম", "ইউনিফর্ম (স্কুলের পোশাক)", "the same clothes that all students wear",
       ("At my school every student had a uniform.", "আমার স্কুলে প্রত্যেক ছাত্রছাত্রীর ইউনিফর্ম ছিল।",
        "In my school each student had the same school clothes."), plural="uniforms")
L.noun("head teacher", "হেড টিচার", "প্রধান শিক্ষক", "the teacher who is the boss of a school",
       ("Our head teacher was very strict.", "আমাদের প্রধান শিক্ষক খুব কড়া ছিলেন।",
        "The boss of our school had a lot of rules."), plural="head teachers")
L.noun("prize", "প্রাইজ", "পুরস্কার", "something you get because you won or did very well",
       ("I won a prize for my drawing.", "আমি আঁকার জন্য একটা পুরস্কার জিতেছিলাম।",
        "My picture was the best, so I got an award."), plural="prizes")
L.noun("result", "রেজাল্ট", "ফল (পরীক্ষার)", "the mark or grade you get in an exam",
       ("My SSC result was very good.", "আমার এসএসসি পরীক্ষার ফল খুব ভালো ছিল।",
        "I got high marks in the SSC exam."), plural="results")
L.verb("pass", "পাস", "পাস করা (পরীক্ষায়)", "to do well enough in an exam",
       ("She passed the HSC exam in 2022.", "সে ২০২২ সালে এইচএসসি পাস করেছিল।", "She was successful in the HSC in 2022."),
       s3="passes", ing="passing", past="passed")
L.verb("fail", "ফেইল", "ফেল করা, অকৃতকার্য হওয়া", "to get too few marks in an exam",
       ("He failed his maths exam, but he passed the next year.", "সে অঙ্ক পরীক্ষায় ফেল করেছিল, কিন্তু পরের বছর পাস করেছিল।",
        "His maths marks were too low, but a year later he was successful."), s3="fails", ing="failing", past="failed")
L.verb("win", "উইন", "জেতা", "to be the best in a game or a competition",
       ("Our class won the football match.", "আমাদের ক্লাস ফুটবল ম্যাচটা জিতেছিল।", "Our class was the best in the football game."),
       s3="wins", ing="winning", past="won", forms=["won"])
L.verb("remember", "রিমেম্বার", "মনে রাখা, মনে পড়া", "to keep something in your mind from the past",
       ("I remember my first day at school.", "স্কুলের প্রথম দিনটা আমার মনে আছে।", "My first day at school is still in my mind."),
       s3="remembers", ing="remembering", past="remembered")
L.adj("strict", "স্ট্রিক্ট", "কড়া, কঠোর", "making people follow the rules",
      ("My father was strict about homework.", "বাবা হোমওয়ার্কের ব্যাপারে কড়া ছিলেন।",
       "My father made me do my homework every day."))
L.adj("naughty", "নটি", "দুষ্টু", "behaving badly, said about children",
      ("I was a naughty child.", "আমি দুষ্টু শিশু ছিলাম।", "As a small boy I often behaved badly."))

# ------------------------------------------------------------------ vocab 2: life events
L = U.lesson("vocab", "শব্দ: জীবনের বড় ঘটনা", "Words: life events",
             intro=("জীবনের গল্প বলতে: was born (জন্মেছিলাম), grew up (বড় হয়েছি), moved (চলে এসেছি), got a job (চাকরি পেয়েছি), "
                    "got married (বিয়ে হয়েছে)।",
                    "To tell your life story: was born, grew up, moved, got a job, got married."))
L.phrase("be born", "বি বর্ন", "জন্ম নেওয়া (অতীতে: was born / were born)", "to come into the world as a baby",
         ("I was born in Rangpur in 1998.", "আমি ১৯৯৮ সালে রংপুরে জন্মেছিলাম।", "My life started in Rangpur in 1998."))
L.verb("grow up", "গ্রো আপ", "বড় হওয়া", "to change from a child into an adult",
       ("I grew up in a small village.", "আমি একটা ছোট গ্রামে বড় হয়েছি।", "My childhood was in a little country place."),
       s3="grows up", ing="growing up", past="grew up", forms=["grew"])
L.verb("move", "মুভ", "(বাসা বা শহর) বদলে চলে যাওয়া", "to go to live in a new place",
       ("We moved to Dhaka when I was ten.", "আমার দশ বছর বয়সে আমরা ঢাকায় চলে এসেছিলাম।",
        "Our family came to live in Dhaka at my age of ten."), s3="moves", ing="moving", past="moved")
L.phrase("get a job", "গেট আ জব", "চাকরি পাওয়া", "to start working for a company or a person",
         ("My brother got a job in a bank.", "আমার ভাই একটা ব্যাংকে চাকরি পেয়েছিল।", "My brother started working at a bank."))
L.phrase("get married", "গেট ম্যারিড", "বিয়ে করা, বিয়ে হওয়া", "to become husband and wife",
         ("My parents got married in 1995.", "আমার মা-বাবার বিয়ে হয়েছিল ১৯৯৫ সালে।", "My mother and father became husband and wife in 1995."))
L.noun("childhood", "চাইল্ডহুড", "ছোটবেলা, শৈশব", "the time when you are a child",
       ("I had a happy childhood.", "আমার ছোটবেলা আনন্দের ছিল।", "My years as a child were happy."))
L.noun("wedding", "ওয়েডিং", "বিয়ের অনুষ্ঠান", "the party and ceremony when two people get married",
       ("My cousin's wedding was in December.", "আমার কাজিনের বিয়ে ছিল ডিসেম্বরে।",
        "My cousin got married at a big party in December."), plural="weddings")
L.verb("graduate", "গ্র্যাজুয়েট", "স্নাতক পাস করা (বিশ্ববিদ্যালয় শেষ করা)", "to finish a university degree",
       ("She graduated from Dhaka University.", "সে ঢাকা বিশ্ববিদ্যালয় থেকে স্নাতক পাস করেছিল।",
        "She finished her degree at Dhaka University."), s3="graduates", ing="graduating", past="graduated")
L.verb("become", "বিকাম", "হয়ে ওঠা, হওয়া", "to start to be something",
       ("My sister became a doctor.", "আমার বোন ডাক্তার হয়েছে।", "My sister is now a doctor after her studies."),
       s3="becomes", ing="becoming", past="became", forms=["became"])
L.verb("die", "ডাই", "মারা যাওয়া", "to stop living",
       ("My grandfather died in 2015.", "আমার দাদা ২০১৫ সালে মারা গেছেন।", "My grandfather's life ended in 2015."),
       s3="dies", ing="dying", past="died")
L.noun("degree", "ডিগ্রি", "(বিশ্ববিদ্যালয়ের) ডিগ্রি", "what you get when you finish a university course",
       ("He has a degree in English.", "তার ইংরেজিতে ডিগ্রি আছে।", "He finished a university course in English."), plural="degrees")
L.word("adv", "when", "হোয়েন", "যখন", "at the time that",
       ("When I was a child, I lived in Khulna.", "যখন আমি ছোট ছিলাম, তখন খুলনায় থাকতাম।",
        "In my early years my home was in Khulna."))

# ------------------------------------------------------------------ phrases
L = U.lesson("phrases", "বাক্যাংশ: অতীত নিয়ে প্রশ্ন ও উত্তর", "Phrases: questions and answers about the past")
L.phrase("Where were you born?", "হোয়্যার ওয়্যার ইউ বর্ন", "আপনি কোথায় জন্মেছেন?", "In which place did your life start?",
         ("Mina, where were you born?", "মিনা, তুমি কোথায় জন্মেছ?", "Mina, in which place did your life start?"))
L.phrase("Where did you grow up?", "হোয়্যার ডিড ইউ গ্রো আপ", "আপনি কোথায় বড় হয়েছেন?", "In which place did you spend your childhood?",
         ("Where did you grow up, in a city or a village?", "আপনি কোথায় বড় হয়েছেন, শহরে না গ্রামে?",
          "Was your childhood in a town or in the country?"))
L.phrase("Did you like school?", "ডিড ইউ লাইক স্কুল", "আপনার স্কুল ভালো লাগত?", "Was school a happy place for you?",
         ("Did you like school when you were a child?", "ছোটবেলায় আপনার স্কুল ভালো লাগত?", "As a child, was school a happy place for you?"))
L.phrase("Yes, I did. · No, I didn't.", "ইয়েস, আই ডিড · নো, আই ডিডন্ট", "হ্যাঁ, লাগত/করেছিলাম। · না, লাগত না/করিনি।",
         "short answers to a Did you …? question: yes or no",
         ("Did you pass? No, I didn't.", "তুমি কি পাস করেছিলে? না, করিনি।", "Were you successful? No, I wasn't."))
L.phrase("When I was a child …", "হোয়েন আই ওয়াজ আ চাইল্ড", "যখন আমি ছোট ছিলাম …", "in my early years …",
         ("When I was a child, I played cricket every day.", "যখন আমি ছোট ছিলাম, প্রতিদিন ক্রিকেট খেলতাম।",
          "In my early years I played cricket daily."))
L.phrase("What was your favourite subject?", "হোয়াট ওয়াজ ইওর ফেভারিট সাবজেক্ট", "আপনার প্রিয় বিষয় কী ছিল?",
         "Which subject did you like most at school?",
         ("At school, what was your favourite subject?", "স্কুলে আপনার প্রিয় বিষয় কী ছিল?", "Which subject did you like most at school?"))
L.phrase("I'm not sure.", "আইম নট শিওর", "আমি ঠিক নিশ্চিত নই।", "I do not know for certain.",
         ("It was in 2010, but I'm not sure.", "সেটা ২০১০ সালে, কিন্তু আমি ঠিক নিশ্চিত নই।",
          "It was in 2010, but I do not know for certain."))
L.phrase("a long time ago", "আ লং টাইম অ্যাগো", "অনেক দিন আগে", "many years before now",
         ("My grandmother told me about her village a long time ago.", "দাদি অনেক দিন আগে আমাকে তাঁর গ্রামের কথা বলেছিলেন।",
          "My grandmother talked to me about her village many years before now."))

# ------------------------------------------------------------------ sentences
L = U.lesson("sentences", "বাক্য: আমার জীবনের গল্প", "Sentences: my life story")
L.sentence("I was born in Rangpur.", "আই ওয়াজ বর্ন ইন রংপুর", "আমি রংপুরে জন্মেছিলাম।", "Rangpur is my place of birth.",
           ("I was born in Rangpur, but I live in Dhaka now.", "আমি রংপুরে জন্মেছিলাম, কিন্তু এখন ঢাকায় থাকি।",
            "Rangpur is my place of birth, but my home is in Dhaka today."))
L.sentence("I didn't like maths at school.", "আই ডিডন্ট লাইক ম্যাথস অ্যাট স্কুল", "স্কুলে আমার অঙ্ক ভালো লাগত না।",
           "Maths was not a happy subject for me as a student.",
           ("I didn't like maths, but I loved science.", "আমার অঙ্ক ভালো লাগত না, কিন্তু বিজ্ঞান খুব ভালো লাগত।",
            "Maths was not my subject, but science was my love."))
L.sentence("We didn't have a TV at home.", "উই ডিডন্ট হ্যাভ আ টিভি অ্যাট হোম", "আমাদের বাসায় টিভি ছিল না।",
           "There was no television in our house.",
           ("When I was a child, we didn't have a TV.", "আমি যখন ছোট ছিলাম, আমাদের টিভি ছিল না।",
            "In my early years there was no television in our house."))
L.sentence("Did you walk to school?", "ডিড ইউ ওয়াক টু স্কুল", "আপনি কি হেঁটে স্কুলে যেতেন?", "Was your way to school on foot?",
           ("Did you walk to school or go by bus?", "আপনি কি হেঁটে স্কুলে যেতেন, নাকি বাসে?",
            "Was your way to school on foot or on a bus?"))
L.sentence("My parents got married in 1995.", "মাই পেরেন্টস গট ম্যারিড ইন নাইনটিন নাইনটি-ফাইভ",
           "আমার মা-বাবার বিয়ে হয়েছিল ১৯৯৫ সালে।", "My mother and father had their wedding in 1995.",
           ("My parents got married in 1995 in Cumilla.", "আমার মা-বাবার বিয়ে হয়েছিল ১৯৯৫ সালে, কুমিল্লায়।",
            "My mother and father had their wedding in 1995, in Cumilla."))
L.sentence("She got a job after university.", "শি গট আ জব আফটার ইউনিভার্সিটি", "বিশ্ববিদ্যালয়ের পরে সে চাকরি পেয়েছিল।",
           "When her studies ended, she started work.",
           ("She got a job in a bank after university.", "বিশ্ববিদ্যালয়ের পরে সে একটা ব্যাংকে চাকরি পেয়েছিল।",
            "When her studies ended, she started work at a bank."))

# ------------------------------------------------------------------ grammar
L = U.lesson(
    "grammar", "ব্যাকরণ: past simple — না-বাচক ও প্রশ্ন (did, didn't)", "Grammar: past simple — negatives and questions (did, didn't)",
    explain=(
        "১) অতীতের না-বাচক বাক্যে didn't (= did not) + ক্রিয়ার মূল রূপ: I didn't go, she didn't like। didn't-এর পরে আর অতীত রূপ নয় — "
        "'I didn't went' ভুল।\n"
        "২) প্রশ্নে Did + কর্তা + মূল রূপ: Did you go? Did she pass? ছোট উত্তর: Yes, I did. / No, I didn't।\n"
        "৩) প্রশ্নবোধক শব্দ আগে: Where did you grow up? What did you study? When did they move?\n"
        "৪) be-এর সাথে did লাগে না: I wasn't at home. Were you happy? Where were you born?\n"
        "৫) জন্ম: 'I was born in 1998' — বাংলার মতো 'I born' বা 'I am born' বলবেন না।\n"
        "৬) সাধারণ ভুল: 'Did you went?' (ঠিক: Did you go?), 'I not liked' (ঠিক: I didn't like), 'Where you grew up?' "
        "(ঠিক: Where did you grow up?)।",
        "1) Past negatives use didn't (= did not) + the base form: I didn't go, she didn't like. Never a past form after "
        "didn't — 'I didn't went' is wrong.\n"
        "2) Questions: Did + subject + base form: Did you go? Did she pass? Short answers: Yes, I did. / No, I didn't.\n"
        "3) Question words come first: Where did you grow up? What did you study? When did they move?\n"
        "4) be does not use did: I wasn't at home. Were you happy? Where were you born?\n"
        "5) Birth: 'I was born in 1998' — not 'I born' or 'I am born'.\n"
        "6) Common mistakes: 'Did you went?' (right: Did you go?), 'I not liked' (right: I didn't like), 'Where you grew up?' "
        "(right: Where did you grow up?)."),
    table=[["negative", "didn't + base form", "I didn't go. She didn't like maths."],
           ["question", "Did + subject + base form", "Did you pass? Where did you grow up?"],
           ["be", "wasn't / weren't · Was …? Were …?", "I wasn't there. Where were you born?"]])
L.phrase("I didn't go · she didn't like", "আই ডিডন্ট গো · শি ডিডন্ট লাইক", "অতীতে না: didn't + মূল রূপ (যাইনি, পছন্দ করত না)",
         "past negative: didn't + the base form of the verb",
         ("I didn't go to school yesterday.", "গতকাল আমি স্কুলে যাইনি।", "I was not at school the day before today."))
L.phrase("Did you …? · Did she …?", "ডিড ইউ · ডিড শি", "অতীতের প্রশ্ন: Did + কর্তা + মূল রূপ (তুমি কি … করেছিলে?)",
         "a question about the past, like Did you go?",
         ("Did you see the match?", "তুমি কি ম্যাচটা দেখেছিলে?", "Was the match something you watched?"))
L.phrase("Where did you …? · What did you …?", "হোয়্যার ডিড ইউ · হোয়াট ডিড ইউ", "প্রশ্নবোধক শব্দ + did + কর্তা + মূল রূপ (কোথায় গিয়েছিলে? কী করেছিলে?)",
         "a question word, then did, the person and the base form, like Where did you go?",
         ("What did you study at university?", "আপনি বিশ্ববিদ্যালয়ে কী পড়েছিলেন?", "Which subject was your university course?"))
L.phrase("I was born in …", "আই ওয়াজ বর্ন ইন", "আমি … জন্মেছিলাম (born-এর আগে was লাগবে)", "my birth was in this place or year",
         ("I was born in 2001.", "আমি ২০০১ সালে জন্মেছিলাম।", "My birth year is 2001."))
L.gap("grammar", "শূন্যস্থানে ঠিক শব্দ লিখুন।", "Fill in the gap.", "I didn't ___ to the party. (go)", ["go"],
      "didn't-এর পরে মূল রূপ: go।", "After didn't use the base form: go.")
L.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["Did you went to college?", "Did you go to college?", "You did go college?"], 1,
      "Did + you + মূল রূপ go।", "Did + you + base form go.")
L.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["I born in Sylhet.", "I am born in Sylhet.", "I was born in Sylhet."], 2,
      "জন্ম: I was born।", "Birth: I was born.")
L.order("grammar", "শব্দ সাজিয়ে প্রশ্ন বানান।", "Put the words in order to make a question.",
        ["Where", "did", "you", "grow", "up?"], "প্রশ্নবোধক শব্দ + did + কর্তা + মূল রূপ।", "Question word + did + subject + base form.")

# ------------------------------------------------------------------ reading
L = U.lesson(
    "reading", "পড়া: নানির জীবনের গল্প", "Reading: my grandmother's life",
    text=("My grandmother, Rahima Begum, was born in a village near Barishal in 1955. Her family didn't have much money, and "
          "there was no school for girls in the village. She didn't go to high school, but her father taught her to read. "
          "She got married when she was eighteen and moved to Khulna. She had five children. In 1985 she started a small "
          "tailoring business at home, and she made clothes for the women of the area. She worked very hard. Now she is "
          "seventy years old and she lives with us in Dhaka. She often says: \"I didn't go to school, but all my children "
          "went to university.\"",
          "আমার নানি রহিমা বেগম ১৯৫৫ সালে বরিশালের কাছে একটা গ্রামে জন্মেছিলেন। তাঁর পরিবারের বেশি টাকা ছিল না, আর গ্রামে মেয়েদের "
          "কোনো স্কুল ছিল না। তিনি উচ্চ বিদ্যালয়ে যাননি, কিন্তু তাঁর বাবা তাঁকে পড়তে শিখিয়েছিলেন। আঠারো বছর বয়সে তাঁর বিয়ে হয় আর "
          "তিনি খুলনায় চলে যান। তাঁর পাঁচ সন্তান। ১৯৮৫ সালে তিনি বাসায় একটা ছোট দর্জির ব্যবসা শুরু করেন, এলাকার মেয়েদের জামা বানাতেন। "
          "তিনি খুব পরিশ্রম করতেন। এখন তাঁর বয়স সত্তর, তিনি আমাদের সাথে ঢাকায় থাকেন। তিনি প্রায়ই বলেন: \"আমি স্কুলে যাইনি, কিন্তু "
          "আমার সব সন্তান বিশ্ববিদ্যালয়ে গেছে।\"",
          "The writer's grandmother was born near Barishal in 1955. She never went to high school, but her father taught her to "
          "read. She married at eighteen, moved to Khulna, had five children and started a tailoring business at home in 1985. "
          "All her children went to university."))
L.noun("business", "বিজনেস", "ব্যবসা", "work where you make or sell things for money",
       ("My uncle has a small business in Bogura.", "বগুড়ায় আমার চাচার একটা ছোট ব্যবসা আছে।",
        "My uncle sells things for money in Bogura."), plural="businesses")
L.adj("hard", "হার্ড", "কঠিন; (work hard) খুব পরিশ্রম করা", "difficult; with a lot of effort",
      ("My mother worked very hard.", "আমার মা খুব পরিশ্রম করতেন।", "My mother did a lot of work every day."))
L.word("adv", "often", "অফেন", "প্রায়ই, ঘন ঘন", "many times",
       ("My grandmother often visits us.", "আমার নানি প্রায়ই আমাদের বাসায় আসেন।", "Many times my grandmother comes to see us."))
L.noun("area", "এরিয়া", "এলাকা", "a part of a city or a country",
       ("There are many shops in our area.", "আমাদের এলাকায় অনেক দোকান আছে।", "Our part of the city has a lot of shops."), plural="areas")
L.tf("reading", "নানি উচ্চ বিদ্যালয়ে পড়েছিলেন।", "The grandmother went to high school.", False,
     "She didn't go to high school — তিনি যাননি; বাবা পড়তে শিখিয়েছিলেন।", "She didn't go to high school — her father taught her.")
L.mcq("reading", "বিয়ের পরে তিনি কোথায় চলে যান?", "Where did she move after her wedding?", ["to Khulna", "to Dhaka", "to Barishal"], 0,
      "She got married … and moved to Khulna।", "She got married … and moved to Khulna.")
L.mcq("reading", "১৯৮৫ সালে তিনি কী শুরু করেন?", "What did she start in 1985?",
      ["a school for girls", "a tailoring business at home", "a job in a bank"], 1,
      "In 1985 she started a small tailoring business at home।", "In 1985 she started a small tailoring business at home.")

# ------------------------------------------------------------------ listening
L = U.lesson(
    "listening", "শোনা: পুরোনো সহপাঠীর সাথে দেখা", "Listening: meeting an old classmate",
    script=[
        ("A", "Excuse me, are you Sumi? Did you go to Cumilla High School?", "শুনছেন, আপনি কি সুমি? আপনি কি কুমিল্লা হাই স্কুলে পড়তেন?",
         "Sorry, is your name Sumi? Were you a student at Cumilla High School?"),
        ("B", "Yes, I did! Oh, Polash! I remember you!", "হ্যাঁ! ওহ, পলাশ! তোমাকে মনে আছে!", "Yes, that was my school! Oh, Polash! You are in my memory!"),
        ("A", "We were classmates in 2010. You won the drawing prize!", "২০১০ সালে আমরা সহপাঠী ছিলাম। তুমি আঁকার পুরস্কার জিতেছিলে!",
         "We studied in one class in 2010. Your picture got the award!"),
        ("B", "That's right. And you were very naughty!", "ঠিক। আর তুমি খুব দুষ্টু ছিলে!", "Yes. And you often behaved badly!"),
        ("A", "Ha! Did you go to university after school?", "হা! স্কুলের পরে কি বিশ্ববিদ্যালয়ে গিয়েছিলে?", "Ha! Did you study at a university after school?"),
        ("B", "No, I didn't. I became a nurse. And you?", "না, যাইনি। আমি নার্স হয়েছি। আর তুমি?", "No. My job now is nursing. What about you?"),
        ("A", "I studied engineering in Rajshahi. Now I work in Dhaka.", "আমি রাজশাহীতে ইঞ্জিনিয়ারিং পড়েছি। এখন ঢাকায় কাজ করি।",
         "My course was engineering in Rajshahi. Today my job is in Dhaka."),
    ])
L.noun("engineering", "ইঞ্জিনিয়ারিং", "প্রকৌশল (ইঞ্জিনিয়ারিং পড়া)", "the study of how to design machines, roads and buildings",
       ("My brother studied engineering at BUET.", "আমার ভাই বুয়েটে প্রকৌশল পড়েছে।",
        "My brother learnt to design machines and buildings at BUET."))
L.phrase("That's right.", "দ্যাটস রাইট", "ঠিক বলেছেন।", "Yes, what you say is true.",
         ("You were in class seven then. That's right.", "তখন তুমি সপ্তম শ্রেণিতে ছিলে। ঠিক বলেছ।",
          "You studied in year seven at that time. Yes, it is true."))
L.phrase("What about you?", "হোয়াট অ্যাবাউট ইউ", "আর আপনার কী খবর? (একই প্রশ্ন ফিরিয়ে)", "And you? (the same question back)",
         ("I'm a nurse. What about you?", "আমি নার্স। আর আপনি?", "My job is nursing. And you?"))
L.listen("শুনুন: তারা কোন সালে সহপাঠী ছিল?", "Listen: in which year were they classmates?",
         "We were classmates in 2010. You won the drawing prize!", ["2010", "2012", "2001"], 0,
         "We were classmates in 2010।", "We were classmates in 2010.")
L.listen("শুনুন: সুমি কী হয়েছে?", "Listen: what did Sumi become?", "No, I didn't. I became a nurse. And you?",
         ["a teacher", "a nurse", "an engineer"], 1, "I became a nurse — নার্স হয়েছে।", "I became a nurse.")
L.listen("শুনুন: পলাশ কোথায় ইঞ্জিনিয়ারিং পড়েছে?", "Listen: where did Polash study engineering?",
         "I studied engineering in Rajshahi. Now I work in Dhaka.", ["in Dhaka", "in Cumilla", "in Rajshahi"], 2,
         "I studied engineering in Rajshahi; Dhaka হলো এখনকার কাজের জায়গা।", "I studied engineering in Rajshahi; Dhaka is where he works now.")

# ------------------------------------------------------------------ writing
L = U.lesson(
    "writing", "লেখা: আমার জীবনের গল্প", "Writing: my life story",
    task=("নিজের জীবনের গল্প ৬-৮টি বাক্যে লিখুন (প্রায় ৫০ শব্দ): কোথায় ও কবে জন্মেছিলেন, কোথায় বড় হয়েছেন, স্কুলজীবন (একটা কাজ যা "
          "করতেন না — didn't), আর পরে কী হলো (চাকরি, পড়াশোনা, বিয়ে বা শহর বদল)।",
          "Write your life story in 6-8 sentences (about 50 words): where and when you were born, where you grew up, your "
          "school days (one thing you didn't do) and what happened later (a job, studies, marriage or a move)."),
    min_words=50,
    checks=[(["i was born"], "জন্ম লিখেছেন (I was born)", "You wrote your birth (I was born)"),
            (["grew up", "lived in", "when i was a child"], "কোথায় বড় হয়েছেন লিখেছেন", "You said where you grew up"),
            (["school", "college", "university"], "পড়াশোনার কথা লিখেছেন", "You wrote about school"),
            (["didn't", "did not", "wasn't", "weren't"], "একটা না-বাচক অতীত বাক্য", "You wrote a past negative"),
            (["got a job", "moved", "got married", "became", "graduated", "started"], "পরের ঘটনা লিখেছেন", "You wrote what happened later")],
    model=("I was born in Jashore in 1999. I grew up in a small town with my parents and two sisters. I went to a girls' high "
           "school near our house. I didn't like maths, but I loved English and drawing. After the HSC I moved to Dhaka and "
           "studied business. In 2023 I graduated, and now I work in an office in Motijheel.",
           "আমি ১৯৯৯ সালে যশোরে জন্মেছিলাম। মা-বাবা আর দুই বোনের সাথে একটা ছোট শহরে বড় হয়েছি। বাসার কাছে একটা বালিকা উচ্চ বিদ্যালয়ে "
           "পড়তাম। অঙ্ক ভালো লাগত না, কিন্তু ইংরেজি আর আঁকা খুব ভালো লাগত। এইচএসসির পরে ঢাকায় এসে ব্যবসায় শিক্ষা পড়েছি। ২০২৩ সালে "
           "স্নাতক পাস করেছি, এখন মতিঝিলের একটা অফিসে কাজ করি।",
           "Born in Jashore in 1999, the writer grew up in a small town, disliked maths but loved English and drawing, moved to "
           "Dhaka after the HSC, graduated in business in 2023 and now works in Motijheel."))
L.sentence("I grew up in a small town.", "আই গ্রু আপ ইন আ স্মল টাউন", "আমি একটা ছোট শহরে বড় হয়েছি।",
           "My childhood was in a little town.",
           ("I grew up in a small town near Jashore.", "আমি যশোরের কাছে একটা ছোট শহরে বড় হয়েছি।",
            "My childhood was in a little town close to Jashore."))
L.sentence("After the HSC I moved to Dhaka.", "আফটার দ্য এইচএসসি আই মুভড টু ঢাকা", "এইচএসসির পরে আমি ঢাকায় চলে এসেছিলাম।",
           "When my HSC exams ended, I went to live in Dhaka.",
           ("After the HSC I moved to Dhaka to study.", "এইচএসসির পরে পড়াশোনার জন্য আমি ঢাকায় চলে এসেছিলাম।",
            "When my HSC exams ended, I went to live in Dhaka for my studies."))

# ------------------------------------------------------------------ speaking
L = U.lesson(
    "speaking", "বলা: ছোটবেলা নিয়ে প্রশ্নোত্তর", "Speaking: questions about childhood",
    task=("জোরে বলুন: সঙ্গীকে তিনটা অতীতের প্রশ্ন করুন (Where were you born? Where did you grow up? Did you like school?), "
          "তারপর একই প্রশ্নগুলোর নিজের উত্তর দিন — অন্তত একটা উত্তর না-বাচক (No, I didn't. / I didn't …)।",
          "Say aloud: ask your partner three past questions (Where were you born? Where did you grow up? Did you like school?), "
          "then answer the same questions yourself — at least one answer in the negative (No, I didn't. / I didn't …)."),
    checks=[(["where were you born"], "জন্মস্থান জিজ্ঞেস করেছেন", "You asked where they were born"),
            (["did you"], "Did you …? প্রশ্ন করেছেন", "You asked a Did you …? question"),
            (["i was born"], "নিজের জন্মস্থান বলেছেন", "You said where you were born"),
            (["i grew up", "grew up"], "কোথায় বড় হয়েছেন বলেছেন", "You said where you grew up"),
            (["didn't", "did not"], "না-বাচক উত্তর দিয়েছেন", "You gave a negative answer")],
    model=("Where were you born? Where did you grow up? Did you like school? I was born in Sylhet. I grew up in a village "
           "near the tea gardens. Did I like school? No, I didn't. I didn't like the exams, but I liked my classmates.",
           "তুমি কোথায় জন্মেছ? কোথায় বড় হয়েছ? তোমার স্কুল ভালো লাগত? আমি সিলেটে জন্মেছি। চা-বাগানের কাছে একটা গ্রামে বড় হয়েছি। "
           "আমার কি স্কুল ভালো লাগত? না, লাগত না। পরীক্ষা ভালো লাগত না, তবে সহপাঠীদের ভালো লাগত।",
           "The speaker asks three questions, then says they were born in Sylhet, grew up in a village near the tea gardens and "
           "disliked the exams at school but liked their classmates."))
L.sentence("I didn't like the exams.", "আই ডিডন্ট লাইক দ্য এক্সামস", "আমার পরীক্ষা ভালো লাগত না।",
           "Tests were not a happy time for me.",
           ("I didn't like the exams, but I liked my classmates.", "আমার পরীক্ষা ভালো লাগত না, কিন্তু সহপাঠীদের ভালো লাগত।",
            "Tests were not a happy time for me, but my classmates were."))
L.sentence("Where were you born?", "হোয়্যার ওয়্যার ইউ বর্ন", "আপনি কোথায় জন্মেছেন?", "What is your place of birth?",
           ("Excuse me, where were you born?", "মাফ করবেন, আপনি কোথায় জন্মেছেন?", "Sorry, what is your place of birth?"))

# ------------------------------------------------------------------ unit test
T = U.test
T.mcq("vocab", "'classmate' মানে কী?", "What does 'classmate' mean?", ["সহপাঠী / a person in your class",
      "প্রধান শিক্ষক / the boss of a school", "চাচাতো ভাই / a cousin"], 0, "classmate = সহপাঠী।", "classmate = a person in your class.")
T.mcq("vocab", "'grow up'-এর অতীত রূপ কোনটা?", "What is the past of 'grow up'?", ["growed up", "grew up", "grown up"], 1,
      "grow → grew।", "grow → grew.")
T.mcq("vocab", "পরীক্ষায় খুব কম নম্বর পেলে আপনি …", "If you get very low marks in an exam, you …", ["pass", "win", "fail"], 2,
      "fail = ফেল করা।", "fail = get too few marks.")
T.gap("grammar", "শূন্যস্থানে ঠিক শব্দ লিখুন।", "Fill in the gap.", "She didn't ___ the exam. (pass)", ["pass"],
      "didn't + মূল রূপ।", "didn't + base form.")
T.gap("grammar", "শূন্যস্থানে ঠিক শব্দ লিখুন।", "Fill in the gap.", "___ you like school? Yes, I did.", ["Did"],
      "অতীতের প্রশ্ন Did দিয়ে।", "A past question starts with Did.")
T.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["Where did you grew up?", "Where you grew up?", "Where did you grow up?"], 2,
      "did + মূল রূপ grow।", "did + base form grow.")
T.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["I didn't went to school.", "I didn't go to school.", "I not went to school."], 1,
      "didn't + go।", "didn't + go.")
T.listen("শুনুন: লোকটা কোথায় জন্মেছিল?", "Listen: where was the man born?", "I was born in Mymensingh, but I grew up in Gazipur.",
         ["in Mymensingh", "in Gazipur", "in Dhaka"], 0, "I was born in Mymensingh; Gazipur-এ বড় হয়েছে।",
         "I was born in Mymensingh; he grew up in Gazipur.")
T.listen("শুনুন: সে কি বিশ্ববিদ্যালয়ে গিয়েছিল?", "Listen: did she go to university?", "No, I didn't go to university. I got a job after college.",
         ["Yes, she did.", "No, she didn't.", "She is there now."], 1, "No, I didn't go to university।", "No, I didn't go to university.")
T.listen("শুনুন: তাদের বিয়ে কবে হয়েছিল?", "Listen: when did they get married?", "We got married in 2019, in December.",
         ["in 2009", "in 2019", "in 2015"], 1, "in 2019 = ২০১৯ সালে।", "in 2019.")
T.tf("reading", "পড়ুন: 'Karim grew up in Khulna. He moved to Dhaka in 2015.' — করিম ঢাকায় বড় হয়েছে।",
     "Read: 'Karim grew up in Khulna. He moved to Dhaka in 2015.' — Karim grew up in Dhaka.", False,
     "He grew up in Khulna — খুলনায়, ঢাকায় পরে এসেছে।", "He grew up in Khulna; he came to Dhaka later.")
T.mcq("reading", "পড়ুন: 'Lipi didn't like maths, but she won a prize in science.' — লিপি কিসে পুরস্কার পেয়েছিল?",
      "Read: 'Lipi didn't like maths, but she won a prize in science.' — What did Lipi win a prize in?",
      ["maths", "science", "drawing"], 1, "she won a prize in science।", "she won a prize in science.")
T.type("writing", "ইংরেজিতে লিখুন: 'আমি ২০০০ সালে জন্মেছিলাম।'", "Write in English: 'My birth year is 2000.' (start with I was)",
       ["I was born in 2000.", "I was born in 2000"], "I was born in + সাল।", "I was born in + year.")
T.order("writing", "শব্দ সাজিয়ে বাক্য বানান।", "Put the words in order to make a sentence.",
        ["We", "didn't", "have", "a", "TV."], "কর্তা + didn't + মূল রূপ + বাকিটা।", "Subject + didn't + base form + the rest.")

if __name__ == "__main__":
    U.save()
