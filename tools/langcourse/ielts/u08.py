from enlib import Unit

U = Unit(8, "স্পিকিং Part 2 ও 3: কিউ কার্ড ও আলোচনা", "Speaking Parts 2 and 3: cue cards and discussion",
         "এক মিনিটের প্রস্তুতিতে নোট নিয়ে কিউ কার্ডের বিষয়ে প্রায় দুই মিনিট একটানা বলতে পারবেন (কে/কী, কখন, কোথায়, কেন); অতীতের ঘটনা ক্রম মেনে বলতে "
         "পারবেন; Part 3-এ সাধারণ প্রশ্নে মত দিতে, তুলনা করতে আর ভবিষ্যৎ নিয়ে অনুমান করতে পারবেন (might, may, could)।",
         "Take notes in one minute and speak for about two minutes on a cue card topic (who or what, when, where, why); tell a past event in "
         "order; in Part 3 give opinions on general questions, compare, and speculate about the future (might, may, could).")

# ------------------------------------------------------------------ vocab 1: describing people and events
L = U.lesson("vocab", "শব্দ: মানুষ ও স্মরণীয় ঘটনার বর্ণনা", "Words: describing people and memorable events",
             intro=("Part 2-এর কার্ড প্রায়ই বলে 'Describe a person who …' বা 'Describe an event …'। A2-এর kind, funny-র চেয়ে সমৃদ্ধ শব্দ ব্যবহার করলে কথা আরও স্বাভাবিক শোনায়।",
                    "Part 2 cards often say 'Describe a person who …' or 'Describe an event …'. Richer words than A2 kind or funny make your "
                    "speech sound more natural."))
L.adj("generous", "জেনারাস", "উদার, দানশীল", "happy to give money, time or help",
      ("My uncle is very generous with his time.", "আমার চাচা নিজের সময় দিতে খুব উদার।", "My uncle gladly gives his time to others."), forms=["gladly", "others"])
L.adj("patient", "পেশেন্ট", "ধৈর্যশীল", "able to wait or help without getting angry",
      ("A good teacher is patient with slow learners.", "ভালো শিক্ষক ধীরগতির শিক্ষার্থীদের প্রতি ধৈর্যশীল।", "A good teacher stays calm with learners who need more time."),
      forms=["learners", "calm"])
L.adj("confident", "কনফিডেন্ট", "আত্মবিশ্বাসী", "sure about your own abilities",
      ("After the course I felt more confident.", "কোর্সের পরে আমি আরও আত্মবিশ্বাসী বোধ করেছি।", "After the course I was more sure of myself."))
L.adj("hard-working", "হার্ড-ওয়ার্কিং", "পরিশ্রমী", "always working a lot",
      ("My mother is the most hard-working person I know.", "আমার মা আমার চেনা সবচেয়ে পরিশ্রমী মানুষ।", "My mother works more than all the people I know."))
L.verb("admire", "অ্যাডমায়ার", "শ্রদ্ধা করা, প্রশংসা করা", "to respect and like someone very much",
       ("I admire my grandfather for his honesty.", "সততার জন্য আমি দাদাকে শ্রদ্ধা করি।", "I respect my grandfather a lot because he is honest."),
       s3="admires", ing="admiring", past="admired", forms=["honesty", "respect"])
L.noun("influence", "ইনফ্লুয়েন্স", "প্রভাব", "the power to change how someone thinks or acts",
       ("My teacher had a big influence on my life.", "আমার জীবনে শিক্ষকের বড় প্রভাব ছিল।", "My teacher changed my life a lot."), plural="influences",
       forms=["power", "acts"])
L.adj("memorable", "মেমোরেবল", "স্মরণীয়", "special and easy to remember",
      ("My sister's wedding was a memorable day.", "বোনের বিয়ে একটা স্মরণীয় দিন ছিল।", "My sister's wedding was a day I will always remember."))
L.noun("occasion", "অকেশন", "উপলক্ষ, অনুষ্ঠান", "a special event or time",
       ("Eid is a happy occasion for families.", "ঈদ পরিবারের জন্য আনন্দের উপলক্ষ।", "Eid is a special happy time for families."), plural="occasions")
L.noun("achievement", "অ্যাচিভমেন্ট", "অর্জন, সাফল্য", "something good you did with effort",
       ("Passing the exam was my best achievement.", "পরীক্ষায় পাস করা আমার সবচেয়ে বড় অর্জন।", "My greatest success was passing the exam."),
       plural="achievements", forms=["effort", "success", "greatest"])
L.verb("celebrate", "সেলিব্রেট", "উদ্‌যাপন করা", "to do something special for a happy event",
       ("We celebrated my result with a family dinner.", "আমার ফল আমরা পরিবারের সাথে রাতের খাবার খেয়ে উদ্‌যাপন করেছিলাম।", "My family had a special dinner for my result."),
       s3="celebrates", ing="celebrating", past="celebrated")
L.verb("surprise", "সারপ্রাইজ", "অবাক করা", "to do something unexpected for someone",
       ("My friends surprised me with a cake.", "বন্ধুরা কেক দিয়ে আমাকে অবাক করেছিল।", "My friends gave me an unexpected cake."),
       s3="surprises", ing="surprising", past="surprised", forms=["unexpected", "cake"])
L.adj("proud", "প্রাউড", "গর্বিত", "pleased about something good you or your family did",
      ("My parents were proud of my result.", "আমার ফলে মা-বাবা গর্বিত ছিলেন।", "My parents were pleased with my good result."), forms=["pleased"])
L.word("adv", "unfortunately", "আনফরচুনেটলি", "দুর্ভাগ্যবশত", "sadly",
       ("Unfortunately, it rained on the day of the trip.", "দুর্ভাগ্যবশত, ভ্রমণের দিন বৃষ্টি হয়েছিল।", "Sadly, there was rain on the day of the trip."))

# ------------------------------------------------------------------ vocab 2: speaking skills
L = U.lesson("vocab", "শব্দ: বলার দক্ষতা ও কৌশল", "Words: speaking skills and strategies",
             intro=("স্পিকিংয়ের চারটা দিক নিয়ে সাধারণত কথা হয়: fluency (সাবলীলতা), vocabulary (শব্দভান্ডার), grammar (ব্যাকরণ), pronunciation (উচ্চারণ)। "
                    "নিখুঁত হওয়ার চেয়ে থেমে না গিয়ে স্পষ্ট বলা বেশি জরুরি।",
                    "Speaking is usually discussed in four areas: fluency, vocabulary, grammar and pronunciation. Speaking clearly without "
                    "stopping matters more than being perfect."))
L.noun("cue card", "কিউ কার্ড", "কিউ কার্ড (বিষয় ও প্রশ্নের কার্ড)", "a card with a topic and points to talk about",
       ("Read the cue card and make notes.", "কিউ কার্ড পড়ে নোট নিন।", "Look at the topic card and write short notes."), plural="cue cards",
       forms=["notes", "points"])
L.noun("note", "নোট", "নোট (ছোট লেখা)", "a few words that help you remember",
       ("You have one minute to make notes.", "নোট নেওয়ার জন্য এক মিনিট পাবেন।", "There is one minute for writing short reminders."), plural="notes",
       forms=["reminders"])
L.noun("fluency", "ফ্লুয়েন্সি", "সাবলীলতা", "speaking smoothly without many stops",
       ("Practice every day to improve your fluency.", "সাবলীলতা বাড়াতে প্রতিদিন অনুশীলন করুন।", "Practise daily to speak more smoothly."), plural="-",
       forms=["practice", "practise", "smoothly", "stops"])
L.noun("pronunciation", "প্রোনানসিয়েশন", "উচ্চারণ", "the way you say words",
       ("Clear pronunciation is more important than accent.", "উচ্চারণ স্পষ্ট হওয়া উচ্চারণের টানের চেয়ে বেশি জরুরি।", "Saying words clearly matters more than your accent."),
       plural="-", forms=["accent"])
L.noun("vocabulary", "ভোকাবুলারি", "শব্দভান্ডার", "all the words you know",
       ("Reading helps your vocabulary.", "পড়লে শব্দভান্ডার বাড়ে।", "Reading helps you know more words."), plural="-")
L.verb("hesitate", "হেজিটেট", "দ্বিধা করা, থেমে যাওয়া", "to stop for a moment because you feel unsure",
       ("Try not to hesitate for too long.", "বেশিক্ষণ থেমে যাবেন না।", "Do not pause for too long."), s3="hesitates", ing="hesitating", past="hesitated",
       forms=["pauses", "pause"])
L.verb("express", "এক্সপ্রেস", "প্রকাশ করা", "to show your ideas or feelings in words",
       ("Express your opinion clearly.", "নিজের মত স্পষ্টভাবে প্রকাশ করুন।", "Say what you think in a clear way."), s3="expresses", ing="expressing", past="expressed")
L.verb("speculate", "স্পেকুলেট", "অনুমান করা", "to guess about something uncertain",
       ("In Part 3 you may need to speculate about the future.", "Part 3-এ ভবিষ্যৎ নিয়ে অনুমান করতে হতে পারে।", "In Part 3 you might guess what will happen later."),
       s3="speculates", ing="speculating", past="speculated", forms=["guess"])
L.word("adv", "probably", "প্রোবাবলি", "সম্ভবত", "very likely",
       ("Cities will probably get bigger.", "শহরগুলো সম্ভবত আরও বড় হবে।", "It is very likely that cities will grow."), forms=["likely"])
L.word("adv", "definitely", "ডেফিনিটলি", "নিশ্চিতভাবে", "certainly",
       ("I will definitely visit Sylhet again.", "আমি নিশ্চিতভাবে আবার সিলেট যাব।", "I am sure I will visit Sylhet again."), forms=["certainly", "doubt"])
L.phrase("might · may · could", "মাইট · মে · কুড", "হয়তো (নিশ্চিত নয় এমন সম্ভাবনা)", "words for something possible but uncertain",
         ("In the future, robots might do many jobs.", "ভবিষ্যতে হয়তো রোবট অনেক কাজ করবে।", "Later, robots will possibly do lots of jobs."), forms=["robots", "possibly"])
L.phrase("Let me think.", "লেট মি থিংক", "একটু ভেবে বলি।", "Give me a moment to think.",
         ("That's a difficult question. Let me think.", "কঠিন প্রশ্ন। একটু ভেবে বলি।", "That question is hard. Give me a moment to think."))
L.phrase("That's an interesting question.", "দ্যাটস অ্যান ইন্টারেস্টিং কোয়েশ্চন", "প্রশ্নটা মজার (ভাবার সময় নেওয়া)।", "a natural way to get time to think",
         ("That's an interesting question. I think it depends.", "প্রশ্নটা মজার। আমার মনে হয় নির্ভর করে।", "Good question; I think the answer changes with the situation."),
         forms=["situation"])

# ------------------------------------------------------------------ phrases
L = U.lesson("phrases", "বাক্যাংশ: Part 2-এর দুই মিনিট", "Phrases: the two minutes of Part 2")
L.phrase("I'm going to talk about …", "আইম গোয়িং টু টক অ্যাবাউট", "আমি … নিয়ে বলব (শুরু)", "a clear way to start your Part 2 talk",
         ("I'm going to talk about my grandmother.", "আমি আমার নানিকে নিয়ে বলব।", "My talk is about my grandmother."))
L.phrase("The reason why …", "দ্য রিজন হোয়াই", "যে কারণে …", "the cause of …",
         ("The reason why I admire her is her patience.", "যে কারণে আমি তাঁকে শ্রদ্ধা করি তা হলো তাঁর ধৈর্য।", "I respect her because she is patient."), forms=["patience"])
L.phrase("I'll never forget …", "আইল নেভার ফরগেট", "আমি কখনো … ভুলব না", "I will never lose the memory of …",
         ("I'll never forget the day I passed my exam.", "যেদিন পরীক্ষায় পাস করেছিলাম সেদিনটা কখনো ভুলব না।", "I will not lose the memory of the day I passed my exam."),
         forms=["memory"])
L.phrase("It happened about two years ago.", "ইট হ্যাপেনড অ্যাবাউট টু ইয়ার্স অ্যাগো", "প্রায় দুই বছর আগে ঘটেছিল।", "The event took place around two years before now.",
         ("It happened about two years ago, in winter.", "প্রায় দুই বছর আগে, শীতকালে ঘটেছিল।", "The event took place around two years before now, in winter."),
         forms=["event", "took", "place"])
L.phrase("What I remember most is …", "হোয়াট আই রিমেম্বার মোস্ট ইজ", "সবচেয়ে বেশি যা মনে আছে তা হলো …", "the part of the memory that is strongest",
         ("Of the whole trip, what I remember most is the food.", "পুরো ভ্রমণের মধ্যে সবচেয়ে বেশি মনে আছে খাবারের কথা।", "The food is the strongest part of my memory of the trip."), forms=["strongest"])
L.phrase("Looking back, …", "লুকিং ব্যাক", "পেছন ফিরে তাকালে, … (এখনকার ভাবনা)", "thinking about it now",
         ("Looking back, it was the best decision of my life.", "পেছন ফিরে তাকালে, এটা আমার জীবনের সবচেয়ে ভালো সিদ্ধান্ত ছিল।", "Thinking about it now, it was my best choice ever."),
         forms=["decision", "ever"])
L.phrase("Anyway, …", "এনিওয়ে", "যাই হোক, … (মূল কথায় ফেরা)", "a word to go back to the main point",
         ("Anyway, the most important thing is that I learnt a lot.", "যাই হোক, সবচেয়ে জরুরি কথা হলো আমি অনেক শিখেছি।", "Back to the main point: I learnt a lot."), forms=["learnt"])
L.phrase("I'd say …", "আইড সে", "আমি বলব … (মত নরমভাবে)", "a soft way to give an opinion",
         ("I'd say young people are more confident today.", "আমি বলব আজকের তরুণেরা বেশি আত্মবিশ্বাসী।", "My view is that young people are surer of themselves now."),
         forms=["surer", "themselves"])

# ------------------------------------------------------------------ sentences
L = U.lesson("sentences", "বাক্য: কিউ কার্ডের উত্তর", "Sentences: answering a cue card")
L.sentence("I'm going to talk about a teacher who changed my life.", "আইম গোয়িং টু টক অ্যাবাউট আ টিচার হু চেঞ্জড মাই লাইফ",
           "আমি এমন একজন শিক্ষকের কথা বলব যিনি আমার জীবন বদলে দিয়েছেন।", "My talk is about the teacher who made my life different.",
           ("For this card, I'm going to talk about a teacher who changed my life.", "এই কার্ডের জন্য আমি এমন একজন শিক্ষকের কথা বলব যিনি আমার জীবন বদলে দিয়েছেন।",
            "For this card, my talk is about the teacher who made my life different."), forms=["life", "changed"])
L.sentence("She was my maths teacher when I was in class nine.", "শি ওয়াজ মাই ম্যাথস টিচার হোয়েন আই ওয়াজ ইন ক্লাস নাইন", "আমি নবম শ্রেণিতে থাকতে তিনি আমার অঙ্কের শিক্ষক ছিলেন।",
           "She taught me maths in year nine at school.",
           ("Her name was Mrs Begum, and she was my maths teacher when I was in class nine.", "তাঁর নাম ছিল মিসেস বেগম, আমি নবম শ্রেণিতে থাকতে তিনি আমার অঙ্কের শিক্ষক ছিলেন।",
            "Her name was Mrs Begum; she taught me maths in year nine at school."), forms=["taught", "year"])
L.sentence("She was so patient that nobody was afraid to ask questions.", "শি ওয়াজ সো পেশেন্ট দ্যাট নোবডি ওয়াজ আফ্রেইড টু আস্ক কোয়েশ্চনস",
           "তিনি এত ধৈর্যশীল ছিলেন যে প্রশ্ন করতে কেউ ভয় পেত না।", "Because of her calm way, no student was scared to ask.",
           ("In class, she was so patient that nobody was afraid to ask questions.", "ক্লাসে তিনি এত ধৈর্যশীল ছিলেন যে প্রশ্ন করতে কেউ ভয় পেত না।",
            "In class, because of her calm way, no student was scared to ask."))
L.sentence("Thanks to her, I started to enjoy maths.", "থ্যাংকস টু হার, আই স্টার্টেড টু এনজয় ম্যাথস", "তাঁর কারণেই আমি অঙ্ক উপভোগ করতে শুরু করি।",
           "Because of her help, maths became fun for me.",
           ("Thanks to her, I started to enjoy maths and chose engineering.", "তাঁর কারণেই আমি অঙ্ক উপভোগ করতে শুরু করি আর ইঞ্জিনিয়ারিং বেছে নিই।",
            "Because of her help, maths became fun for me and I chose engineering."), forms=["thanks", "chose"])
L.sentence("In the future, more people might work from home.", "ইন দ্য ফিউচার, মোর পিপল মাইট ওয়ার্ক ফ্রম হোম", "ভবিষ্যতে হয়তো আরও মানুষ বাসা থেকে কাজ করবেন।",
           "Possibly, later on, a bigger number of people will do their jobs at home.",
           ("I'd say that in the future, more people might work from home.", "আমি বলব ভবিষ্যতে হয়তো আরও মানুষ বাসা থেকে কাজ করবেন।",
            "My view: possibly a bigger number of people will do their jobs at home later on."), forms=["later"])
L.sentence("Compared with my parents' generation, we have more choices.", "কম্পেয়ার্ড উইথ মাই পেরেন্টস' জেনারেশন, উই হ্যাভ মোর চয়েসেস",
           "মা-বাবার প্রজন্মের তুলনায় আমাদের বেশি সুযোগ আছে।", "We can choose from more options than people of my parents' age.",
           ("Compared with my parents' generation, we have more choices in education.", "মা-বাবার প্রজন্মের তুলনায় শিক্ষায় আমাদের বেশি সুযোগ আছে।",
            "We can choose from more options in education than people of my parents' age."), forms=["generation", "choices", "options", "choose", "age"])

# ------------------------------------------------------------------ grammar
L = U.lesson(
    "grammar", "ব্যাকরণ: অনুমান ও তুলনা — might, may, could; so … that", "Grammar: speculating and comparing — might, may, could; so … that",
    explain=(
        "১) Part 3-এ ভবিষ্যৎ বা অজানা বিষয়ে অনুমান: might / may / could + মূল রূপ (হয়তো)। In the future, robots might do many jobs। নিশ্চিত হলে will, প্রায় নিশ্চিত হলে "
        "will probably।\n"
        "২) might/may/could-এর পরে to বা -s নয়: 'It might to rain', 'He mays come' ভুল।\n"
        "৩) ফলাফল জোর দিয়ে: so + বিশেষণ + that: She was so patient that nobody was afraid। বিশেষ্যের সাথে such: It was such a good day that …।\n"
        "৪) প্রজন্মের তুলনা: Compared with …, … বা than: Young people today have more choices than their parents did।\n"
        "৫) Part 2-এ কাল মেলান: অতীতের ঘটনা past simple (I went, She taught), পটভূমি past continuous (It was raining), এখনকার ভাবনা present (Looking back, I think …)।\n"
        "৬) সাধারণ ভুল: 'Maybe robots will might …' (একটাই যথেষ্ট), 'so patient so nobody …' (ঠিক: so patient that), মুখস্থ উত্তর — স্বাভাবিকভাবে বলুন।",
        "1) In Part 3 speculate about the future or unknown things: might / may / could + base form. In the future, robots might do many jobs. "
        "If you are sure use will; almost sure, will probably.\n"
        "2) No to and no -s after might/may/could: 'It might to rain', 'He mays come' are wrong.\n"
        "3) Stressing a result: so + adjective + that: She was so patient that nobody was afraid. With a noun use such: It was such a good day "
        "that ….\n"
        "4) Comparing generations: Compared with …, … or than: Young people today have more choices than their parents did.\n"
        "5) In Part 2 match the tenses: the past event in the past simple (I went, She taught), background in the past continuous (It was "
        "raining), your view now in the present (Looking back, I think …).\n"
        "6) Common mistakes: 'Maybe robots will might …' (one is enough), 'so patient so nobody …' (right: so patient that), learnt-by-heart "
        "answers — speak naturally."),
    table=[["speculating", "might / may / could + base form", "In the future, robots might do many jobs."],
           ["result", "so + adjective + that · such a + noun + that", "She was so patient that nobody was afraid."],
           ["comparing", "compared with … · more … than", "We have more choices than our parents did."]])
L.phrase("might do · may change · could become", "মাইট ডু · মে চেঞ্জ · কুড বিকাম", "হয়তো করবে · বদলাতে পারে · হতে পারে (অনুমান)", "possible future results",
         ("Prices might rise next year.", "আগামী বছর দাম হয়তো বাড়বে।", "Possibly prices will go up next year."))
L.phrase("so patient that …", "সো পেশেন্ট দ্যাট", "এত ধৈর্যশীল যে …", "a result that comes from being very patient",
         ("The film was so funny that we laughed all night.", "সিনেমাটা এত মজার ছিল যে আমরা সারা রাত হেসেছি।", "Because the film was very funny, we laughed all night."))
L.phrase("such a good day that …", "সাচ আ গুড ডে দ্যাট", "এমন ভালো দিন যে … (বিশেষ্যের সাথে such)", "a result after such + a noun",
         ("It was such a good day that I took a hundred photos.", "এমন ভালো দিন ছিল যে আমি একশো ছবি তুলেছিলাম।", "Because the day was great, I took 100 photos."))
L.phrase("more … than our parents did", "মোর … দ্যান আওয়ার পেরেন্টস ডিড", "মা-বাবার চেয়ে বেশি … (প্রজন্মের তুলনা)", "a comparison between generations",
         ("We travel more than our parents did.", "আমরা মা-বাবার চেয়ে বেশি ভ্রমণ করি।", "We go on more trips than people of our parents' age."))
L.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["In the future, people might to live longer.", "In the future, people might live longer.",
      "In the future, people mights live longer."], 1, "might + মূল রূপ।", "might + base form.")
L.gap("grammar", "শূন্যস্থানে ঠিক শব্দ লিখুন।", "Fill in the gap.", "She was so kind ___ everyone loved her.", ["that"],
      "so + বিশেষণ + that।", "so + adjective + that.")
L.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["It was so a nice trip that I want to go again.", "It was such a nice trip that I want to go again.",
      "It was such nice trip so I want to go again."], 1, "বিশেষ্যের সাথে such a।", "such a with a noun.")
L.mcq("grammar", "Part 2-এ অতীতের ঘটনার জন্য কোন কাল?", "Which tense is best for the past event in Part 2?", ["present simple", "past simple", "future"], 1,
      "অতীতের ঘটনা → past simple।", "A past event → past simple.")

# ------------------------------------------------------------------ reading
L = U.lesson(
    "reading", "পড়া: কিউ কার্ড ও এক মিনিটের নোট", "Reading: a cue card and one-minute notes",
    text=("CUE CARD (written by Assisto)\nDescribe a person who has helped you in your life. You should say:\n- who the person is\n- "
          "how you know them\n- how they helped you\nand explain why this help was important to you.\n"
          "ONE-MINUTE NOTES (a student's example):\nWho: Uncle Jamal, mother's brother, electrician, Khulna.\nHow I know: lived with his family "
          "for two years after HSC.\nHow he helped: paid my college fees when Father was ill; taught me to fix fans; drove me to my first job "
          "interview.\nWhy important: without him, no degree; I learnt to be hard-working and generous.\n"
          "TIP: Write key words only, not full sentences. Use the four points in order, and if you finish early, add a short story or an "
          "example. Speak until the examiner stops you.",
          "কিউ কার্ড (Assisto-র লেখা)\nআপনার জীবনে সাহায্য করেছেন এমন একজন মানুষের বর্ণনা দিন। বলবেন:\n- মানুষটা কে\n- কীভাবে তাঁকে চেনেন\n- তিনি কীভাবে সাহায্য করেছেন\n"
          "আর ব্যাখ্যা করুন কেন এই সাহায্য আপনার কাছে গুরুত্বপূর্ণ ছিল।\nএক মিনিটের নোট (একজন ছাত্রের উদাহরণ):\nকে: জামাল মামা, মায়ের ভাই, ইলেকট্রিশিয়ান, খুলনা।\n"
          "কীভাবে চিনি: এইচএসসির পরে দুই বছর তাঁর পরিবারের সাথে থেকেছি।\nকীভাবে সাহায্য: বাবা অসুস্থ থাকার সময় কলেজের ফি দিয়েছেন; পাখা ঠিক করা শিখিয়েছেন; প্রথম চাকরির "
          "ইন্টারভিউতে নিয়ে গেছেন।\nকেন জরুরি: তিনি না থাকলে ডিগ্রি হতো না; পরিশ্রমী আর উদার হতে শিখেছি।\nপরামর্শ: শুধু মূল শব্দ লিখুন, পুরো বাক্য নয়। চারটা বিষয় ক্রম মেনে বলুন, "
          "আগে শেষ হয়ে গেলে একটা ছোট গল্প বা উদাহরণ যোগ করুন। পরীক্ষক না থামানো পর্যন্ত বলতে থাকুন।",
          "An Assisto cue card ('Describe a person who has helped you') with a student's notes about Uncle Jamal, who paid college fees, "
          "taught electrical skills and drove him to an interview; tips: key words only, follow the points, add a story, speak until stopped."))
L.noun("fee", "ফি", "ফি, বেতন (পড়াশোনার)", "money you pay for a course or a service",
       ("My uncle paid my college fees.", "মামা আমার কলেজের ফি দিয়েছিলেন।", "My uncle gave the money for my college course."), plural="fees")
L.word("prep", "without", "উইদাউট", "ছাড়া", "lacking",
       ("Without his help, I could not finish my degree.", "তাঁর সাহায্য ছাড়া আমি ডিগ্রি শেষ করতে পারতাম না।", "If he had not helped, my degree would not be finished."),
       forms=["finished"])
L.verb("finish", "ফিনিশ", "শেষ করা", "to come to the end of something",
       ("If you finish early, add an example.", "আগে শেষ হলে একটা উদাহরণ যোগ করুন।", "When you end before the time, give one more case."),
       s3="finishes", ing="finishing", past="finished")
L.word("adv", "early", "আর্লি", "আগেই, সময়ের আগে", "before the usual or planned time",
       ("I finished my talk early.", "আমি সময়ের আগেই কথা শেষ করেছিলাম।", "My talk ended before the planned time."))
L.tf("reading", "নোটে পুরো বাক্য লেখা উচিত।", "You should write full sentences in your notes.", False,
     "Write key words only, not full sentences — শুধু মূল শব্দ।", "Write key words only, not full sentences.")
L.mcq("reading", "জামাল মামা কীভাবে সাহায্য করেছিলেন?", "How did Uncle Jamal help?",
      ["He paid the college fees.", "He gave him a car.", "He found him a flat in Dhaka."], 0, "paid my college fees।", "paid my college fees.")
L.mcq("reading", "আগে শেষ হয়ে গেলে কী করবেন?", "What should you do if you finish early?",
      ["stop and wait", "add a short story or an example", "ask a new question"], 1, "add a short story or an example।", "add a short story or an example.")

# ------------------------------------------------------------------ listening
L = U.lesson(
    "listening", "শোনা: Part 3-এর আলোচনা", "Listening: a Part 3 discussion",
    script=[
        ("Examiner", "We've been talking about people who help others. Do you think people help each other less today than in the past?",
         "আমরা অন্যকে সাহায্য করা মানুষদের কথা বলছিলাম। আপনার কি মনে হয় আগের চেয়ে আজ মানুষ একে অপরকে কম সাহায্য করে?", "Do people help one another less now than before?"),
        ("Candidate", "That's an interesting question. I'd say it depends on where you live. In villages, neighbours still help each other a lot.",
         "প্রশ্নটা মজার। আমি বলব এটা কোথায় থাকেন তার ওপর নির্ভর করে। গ্রামে প্রতিবেশীরা এখনো একে অপরকে অনেক সাহায্য করেন।", "Good question; it depends on the place. In villages neighbours still help a lot."),
        ("Candidate", "However, in big cities like Dhaka people are so busy that they often don't know their neighbours.",
         "তবে ঢাকার মতো বড় শহরে মানুষ এত ব্যস্ত যে প্রায়ই প্রতিবেশীদের চেনেন না।", "But in big cities people are very busy and often never meet their neighbours."),
        ("Examiner", "How might technology change this in the future?", "ভবিষ্যতে প্রযুক্তি এটা কীভাবে বদলাতে পারে?", "What changes could technology bring later?"),
        ("Candidate", "Well, it could help. For example, apps might connect people who need help with volunteers nearby.",
         "আচ্ছা, সাহায্য করতে পারে। যেমন, অ্যাপ হয়তো সাহায্যপ্রার্থীদের কাছের স্বেচ্ছাসেবকদের সাথে যুক্ত করবে।", "It could help; apps might link people in need with helpers close by."),
        ("Candidate", "On the other hand, if people only meet online, they may become lonelier.",
         "অন্যদিকে, মানুষ যদি শুধু অনলাইনে দেখা করে, তারা হয়তো আরও নিঃসঙ্গ হয়ে পড়বে।", "But people who meet only on the internet may feel more alone."),
    ])
L.noun("volunteer", "ভলান্টিয়ার", "স্বেচ্ছাসেবক", "a person who helps others without pay",
       ("Many volunteers helped after the flood.", "বন্যার পরে অনেক স্বেচ্ছাসেবক সাহায্য করেছিলেন।", "Lots of people gave free help after the flood."), plural="volunteers",
       forms=["pay"])
L.phrase("each other", "ইচ আদার", "একে অপরকে", "one another",
         ("Neighbours in villages help each other.", "গ্রামে প্রতিবেশীরা একে অপরকে সাহায্য করেন।", "In villages neighbours help one another."), forms=["another"])
L.verb("connect", "কানেক্ট", "যুক্ত করা", "to join or link people or things",
       ("The app connects patients with doctors.", "অ্যাপটা রোগীদের ডাক্তারের সাথে যুক্ত করে।", "The app links sick people and doctors."),
       s3="connects", ing="connecting", past="connected", forms=["links", "link"])
L.listen("শুনুন: পরীক্ষার্থীর মতে গ্রামে কী হয়?", "Listen: what does the candidate say about villages?",
         "That's an interesting question. I'd say it depends on where you live. In villages, neighbours still help each other a lot.",
         ["Neighbours never meet.", "Neighbours still help each other a lot.", "People move to cities."], 1,
         "In villages, neighbours still help each other a lot।", "In villages, neighbours still help each other a lot.")
L.listen("শুনুন: বড় শহরে মানুষ প্রতিবেশীদের চেনে না কেন?", "Listen: why don't people in big cities know their neighbours?",
         "However, in big cities like Dhaka people are so busy that they often don't know their neighbours.",
         ["They are very busy.", "They are shy.", "They move every year."], 0, "so busy that … — খুব ব্যস্ত।", "so busy that … — they are very busy.")
L.listen("শুনুন: শুধু অনলাইনে দেখা হলে কী হতে পারে?", "Listen: what may happen if people only meet online?",
         "On the other hand, if people only meet online, they may become lonelier.", ["They may become lonelier.", "They may become richer.", "They may travel more."], 0,
         "they may become lonelier।", "they may become lonelier.")

# ------------------------------------------------------------------ writing
L = U.lesson(
    "writing", "লেখা: কিউ কার্ডের জন্য নোট ও উত্তর", "Writing: notes and an answer for a cue card",
    task=("কিউ কার্ড (Assisto-র লেখা): 'Describe a memorable event in your life. You should say: what it was, when and where it happened, who was "
          "with you, and explain why it was memorable.' প্রথমে এক মিনিটে মূল শব্দের নোট লিখুন, তারপর প্রায় ১৫০ শব্দের পূর্ণ উত্তর লিখুন (past simple ও past continuous, "
          "একটা so … that, শেষে Looking back …)। তারপর জোরে বলে সময় মাপুন — দুই মিনিটের কাছাকাছি।",
          "Cue card (written by Assisto): 'Describe a memorable event in your life. You should say: what it was, when and where it happened, who "
          "was with you, and explain why it was memorable.' First write key-word notes in one minute, then a full answer of about 150 words (past "
          "simple and past continuous, one so … that, Looking back … at the end). Then say it aloud and time it — close to two minutes."),
    min_words=150,
    checks=[(["i'm going to talk about", "i'd like to talk about", "i want to talk about"], "শুরুর বাক্য", "An opening sentence"),
            (["ago", "last year", "in 20", "when i was"], "কখন", "When"),
            (["was ", "were "], "অতীতের পটভূমি", "Past background"),
            (["so ", "such a"], "so … that / such", "so … that / such"),
            (["looking back", "i'll never forget", "the reason why"], "কেন স্মরণীয়", "Why it was memorable")],
    model=("I'm going to talk about the day my brother graduated from university. It happened about two years ago, in Rajshahi. My whole "
           "family travelled there by train the night before. On the morning of the ceremony it was raining, and we were worried, but the "
           "sun came out just before it started. My brother looked so proud that my mother started to cry. After the ceremony we had lunch "
           "at a small restaurant near the campus, and my father made a short speech. What I remember most is the happiness on my parents' "
           "faces, because they worked very hard to pay for his studies. Looking back, it was the day I decided to go to university too.",
           "আমি সেই দিনটার কথা বলব যেদিন আমার ভাই বিশ্ববিদ্যালয় থেকে স্নাতক হয়েছিল। প্রায় দুই বছর আগে, রাজশাহীতে। আমার পুরো পরিবার আগের রাতে ট্রেনে সেখানে গিয়েছিল। অনুষ্ঠানের "
           "সকালে বৃষ্টি হচ্ছিল, আমরা চিন্তিত ছিলাম, কিন্তু শুরুর ঠিক আগে রোদ উঠল। ভাইকে এত গর্বিত দেখাচ্ছিল যে মা কেঁদে ফেললেন। অনুষ্ঠানের পরে ক্যাম্পাসের কাছে একটা ছোট রেস্তোরাঁয় "
           "দুপুরের খাবার খেলাম, বাবা ছোট একটা বক্তৃতা দিলেন। সবচেয়ে বেশি মনে আছে মা-বাবার মুখের আনন্দ, কারণ তাঁরা ভাইয়ের পড়াশোনার খরচ চালাতে অনেক পরিশ্রম করেছেন। পেছন ফিরে "
           "তাকালে, সেদিনই আমি ঠিক করেছিলাম আমিও বিশ্ববিদ্যালয়ে যাব।",
           "A model Part 2 answer about a brother's graduation in Rajshahi two years ago: rain then sun, a proud brother and a crying mother, "
           "lunch and a speech, parents' happiness after hard work, and the speaker's own decision to go to university."),
    ai_feedback={"kind": "speaking", "part": "p2"})
L.sentence("My brother looked so proud that my mother started to cry.", "মাই ব্রাদার লুকড সো প্রাউড দ্যাট মাই মাদার স্টার্টেড টু ক্রাই",
           "ভাইকে এত গর্বিত দেখাচ্ছিল যে মা কেঁদে ফেললেন।", "Seeing my brother so pleased with himself made my mother cry.",
           ("At the ceremony, my brother looked so proud that my mother started to cry.", "অনুষ্ঠানে ভাইকে এত গর্বিত দেখাচ্ছিল যে মা কেঁদে ফেললেন।",
            "At the ceremony, seeing my brother so pleased made my mother cry."), forms=["looked", "ceremony", "himself", "seeing"])
L.sentence("Looking back, it was the day I decided to go to university.", "লুকিং ব্যাক, ইট ওয়াজ দ্য ডে আই ডিসাইডেড টু গো টু ইউনিভার্সিটি",
           "পেছন ফিরে তাকালে, সেদিনই আমি বিশ্ববিদ্যালয়ে যাওয়ার সিদ্ধান্ত নিয়েছিলাম।", "Thinking about it now, that day I made my choice to study at university.",
           ("Looking back, it was the day I decided to go to university too.", "পেছন ফিরে তাকালে, সেদিনই আমিও বিশ্ববিদ্যালয়ে যাওয়ার সিদ্ধান্ত নিয়েছিলাম।",
            "Thinking about it now, that day I also made my choice to study at university."))

# ------------------------------------------------------------------ speaking
L = U.lesson(
    "speaking", "বলা: পূর্ণ Part 2 + Part 3 অনুশীলন", "Speaking: a full Part 2 + Part 3 practice",
    task=("কিউ কার্ড (Assisto-র লেখা): 'Describe a person you admire. You should say: who they are, how you know them, what they do, and explain why you "
          "admire them.' এক মিনিট নোট নিন, তারপর প্রায় দুই মিনিট বলুন। এরপর Part 3: 'Are role models more important for young people today? How might role models "
          "change in the future?' — মত, কারণ, তুলনা আর might/could দিয়ে অনুমান।",
          "Cue card (written by Assisto): 'Describe a person you admire. You should say: who they are, how you know them, what they do, and explain "
          "why you admire them.' Take one minute for notes, then speak for about two minutes. Then Part 3: 'Are role models more important for "
          "young people today? How might role models change in the future?' — opinion, reasons, comparison and speculation with might/could."),
    checks=[(["i'm going to talk about", "i'd like to talk about", "i want to talk about"], "শুরু", "Opening"),
            (["admire", "respect"], "শ্রদ্ধার কারণ", "Why you admire them"),
            (["patient", "generous", "hard-working", "confident", "kind", "honest"], "স্বভাবের শব্দ", "Character words"),
            (["might", "could", "may"], "অনুমান (might/could)", "Speculation (might/could)"),
            (["compared with", "than", "in the past"], "তুলনা", "A comparison")],
    model=("I'm going to talk about my aunt, who is a doctor in a government hospital in Mymensingh. I've known her all my life, of course. "
           "She works very long hours, but she is always patient with her patients, and she treats poor families for free on Fridays. I admire "
           "her because she is so generous that she never thinks about money first. As for role models, I'd say they are more important "
           "today, because young people see so many people online. In the future, role models might be people from social media, so we could "
           "need to teach young people how to choose good ones.",
           "আমি আমার খালার কথা বলব, তিনি ময়মনসিংহের একটা সরকারি হাসপাতালের ডাক্তার। অবশ্যই, সারা জীবন ধরে তাঁকে চিনি। তিনি অনেক লম্বা সময় কাজ করেন, কিন্তু রোগীদের প্রতি সবসময় "
           "ধৈর্যশীল, আর শুক্রবারে গরিব পরিবারগুলোর বিনা পয়সায় চিকিৎসা করেন। আমি তাঁকে শ্রদ্ধা করি কারণ তিনি এত উদার যে কখনো আগে টাকার কথা ভাবেন না। আদর্শ মানুষ প্রসঙ্গে, আমি বলব "
           "আজ এর গুরুত্ব বেশি, কারণ তরুণেরা অনলাইনে অনেক মানুষ দেখে। ভবিষ্যতে হয়তো সামাজিক মাধ্যমের মানুষেরাই আদর্শ হবেন, তাই তরুণদের ভালো আদর্শ বেছে নিতে শেখানো দরকার হতে পারে।",
           "The speaker admires an aunt, a patient and generous doctor in Mymensingh who treats poor families free on Fridays, then argues role "
           "models matter more today and might come from social media in future."),
    ai_feedback={"kind": "speaking", "part": "p2"})
L.noun("role model", "রোল মডেল", "আদর্শ মানুষ, রোল মডেল", "a person whose behaviour others want to copy",
       ("My aunt is my role model.", "আমার খালা আমার আদর্শ।", "I want to be like my aunt."), plural="role models", forms=["behaviour", "copy"])
L.sentence("She is so generous that she never thinks about money first.", "শি ইজ সো জেনারাস দ্যাট শি নেভার থিংকস অ্যাবাউট মানি ফার্স্ট",
           "তিনি এত উদার যে কখনো আগে টাকার কথা ভাবেন না।", "Because she gives so much, money is never her first thought.",
           ("I admire her because she is so generous that she never thinks about money first.", "আমি তাঁকে শ্রদ্ধা করি কারণ তিনি এত উদার যে কখনো আগে টাকার কথা ভাবেন না।",
            "I respect her: she gives so much that money is never her first thought."), forms=["thought", "thinks"])

# ------------------------------------------------------------------ unit test
T = U.test
T.mcq("vocab", "'generous' মানে কী?", "What does 'generous' mean?", ["উদার / happy to give", "অলস / lazy", "লাজুক / shy"], 0,
      "generous = উদার।", "generous = happy to give.")
T.mcq("vocab", "'fluency' মানে কী?", "What does 'fluency' mean?", ["সাবলীলতা / speaking smoothly", "উচ্চারণ / pronunciation", "শব্দভান্ডার / vocabulary"], 0,
      "fluency = সাবলীলতা।", "fluency = speaking smoothly.")
T.mcq("vocab", "Part 2-এ নোট নেওয়ার সময় কত?", "How long do you have for notes in Part 2?", ["ten seconds", "one minute", "five minutes"], 1,
      "এক মিনিট।", "one minute.")
T.gap("grammar", "শূন্যস্থানে ঠিক শব্দ লিখুন।", "Fill in the gap.", "The day was so hot ___ we stayed inside.", ["that"], "so … that।", "so … that.")
T.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["Robots might to do our jobs.", "Robots might do our jobs.", "Robots mights do our jobs."], 1,
      "might + মূল রূপ।", "might + base form.")
T.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["It was such a nice day that we went out.", "It was so a nice day that we went out.",
      "It was such nice day so we went out."], 0, "such a + বিশেষ্য + that।", "such a + noun + that.")
T.gap("grammar", "বন্ধনীর ক্রিয়ার অতীত রূপ লিখুন: (teach)", "Write the past form: (teach)", "She ___ me maths in class nine.", ["taught"],
      "teach → taught।", "teach → taught.")
T.listen("শুনুন: পরীক্ষার্থী কার কথা বলবেন?", "Listen: who is the candidate going to talk about?", "I'm going to talk about my grandfather, who was a farmer.",
         ["his father", "his grandfather", "his teacher"], 1, "my grandfather।", "my grandfather.")
T.listen("শুনুন: ঘটনাটা কবে ঘটেছিল?", "Listen: when did it happen?", "It happened about three years ago, during Eid.",
         ["three years ago", "three months ago", "last week"], 0, "about three years ago।", "about three years ago.")
T.listen("শুনুন: বক্তা ভবিষ্যৎ নিয়ে কী অনুমান করেন?", "Listen: what does the speaker guess about the future?", "In the future, more people might live alone.",
         ["More people might live alone.", "Cities will be smaller.", "Families will be bigger."], 0, "might live alone।", "might live alone.")
T.tf("reading", "পড়ুন: 'Speak until the examiner stops you.' — আপনি এক মিনিট পরে থেমে যাবেন।",
     "Read: 'Speak until the examiner stops you.' — You should stop after one minute.", False,
     "পরীক্ষক না থামানো পর্যন্ত বলুন।", "Speak until the examiner stops you.")
T.mcq("reading", "পড়ুন: 'Write key words only.' — কোনটা ভালো নোট?", "Read: 'Write key words only.' — Which is a good note?",
      ["My uncle is a very kind man who lives in Khulna.", "uncle – Khulna – kind – fees", "I am going to talk about my uncle."], 1,
      "শুধু মূল শব্দ।", "Key words only.")
T.type("writing", "ইংরেজিতে লিখুন: 'আমি আমার মাকে নিয়ে বলব।' (I'm going to talk about …)", "Write in English: 'My talk is about my mother.' (start with I'm going to talk about)",
       ["I'm going to talk about my mother.", "I am going to talk about my mother.", "I'm going to talk about my mother"],
       "I'm going to talk about my mother।", "I'm going to talk about my mother.")
T.order("writing", "শব্দ সাজিয়ে বাক্য বানান।", "Put the words in order to make a sentence.",
        ["In", "the", "future,", "prices", "might", "rise."], "সময় + কর্তা + might + মূল রূপ।", "Time + subject + might + base form.")

if __name__ == "__main__":
    U.save()
