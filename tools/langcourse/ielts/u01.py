from enlib import Unit

U = Unit(1, "পরীক্ষাটা চিনুন ও নিজের কথা বলুন (Speaking Part 1-ধাঁচ)", "Know the test and talk about yourself (Speaking Part 1 style)",
         "IELTS-ধাঁচের পরীক্ষার চার অংশ (Listening, Reading, Writing, Speaking), প্রতিটার সময় ও প্রশ্নের ধরন জানবেন; Speaking Part 1-এর মতো "
         "নিজের পড়াশোনা, কাজ, এলাকা ও শখ নিয়ে প্রশ্নের উত্তর দুই-তিন বাক্যে বাড়িয়ে বলতে পারবেন (কারণ ও উদাহরণসহ)।",
         "Know the four parts of an IELTS-style test (Listening, Reading, Writing, Speaking), their timing and question types; answer "
         "Speaking Part 1 style questions about your studies, work, home town and hobbies in two or three sentences, with a reason and "
         "an example.")

# ------------------------------------------------------------------ vocab 1: the test
L = U.lesson("vocab", "শব্দ: পরীক্ষার অংশ ও নির্দেশনা", "Words: parts of the test and instructions",
             intro=("পরীক্ষার নির্দেশনা ইংরেজিতে থাকে। এই শব্দগুলো চিনলে প্রশ্ন দ্রুত বুঝবেন। মনে রাখুন: এটা Assisto-র অনুশীলন — আসল পরীক্ষা নয়, "
                    "কোনো ব্যান্ড বা স্কোরের প্রতিশ্রুতিও নয়।",
                    "Test instructions are in English. Knowing these words helps you understand questions fast. Remember: this is "
                    "Assisto's practice — not the real test, and no band or score is promised."))
L.noun("test", "টেস্ট", "পরীক্ষা", "a set of questions that checks what you know or can do",
       ("The test checks four skills.", "পরীক্ষাটা চারটা দক্ষতা যাচাই করে।", "The exam looks at four abilities."), plural="tests",
       forms=["skills", "skill", "exam", "abilities"])
L.noun("task", "টাস্ক", "কাজ (পরীক্ষার একটা অংশ)", "a piece of work you must do in a test",
       ("Writing has two tasks.", "রাইটিংয়ে দুটো কাজ থাকে।", "In writing there are two pieces of work."), plural="tasks")
L.noun("section", "সেকশন", "অংশ, বিভাগ", "one of the parts that something is divided into",
       ("The test has four sections.", "পরীক্ষায় চারটা অংশ আছে।", "The test is divided into four parts."), plural="sections")
L.noun("instruction", "ইনস্ট্রাকশন", "নির্দেশনা", "words that tell you what to do",
       ("Read the instructions carefully.", "নির্দেশনা মনোযোগ দিয়ে পড়ুন।", "Look at what the test tells you to do, slowly and well."),
       plural="instructions", forms=["carefully"])
L.noun("question type", "কোয়েশ্চন টাইপ", "প্রশ্নের ধরন", "the kind of question, for example true or false",
       ("There are many question types in the reading section.", "রিডিং অংশে অনেক ধরনের প্রশ্ন থাকে।",
        "The reading part has lots of kinds of questions."), plural="question types")
L.noun("answer sheet", "আনসার শিট", "উত্তরপত্র", "the paper where you write your final answers",
       ("Write your answers on the answer sheet.", "উত্তরগুলো উত্তরপত্রে লিখুন।", "Put your final answers on the special paper."),
       plural="answer sheets")
L.noun("word limit", "ওয়ার্ড লিমিট", "শব্দসীমা", "the most words you are allowed to write",
       ("Check the word limit before you answer.", "উত্তর দেওয়ার আগে শব্দসীমা দেখে নিন।", "Look at how many words you may use before you answer."),
       plural="word limits")
L.verb("complete", "কমপ্লিট", "পূরণ করা, শেষ করা", "to fill in all the missing parts",
       ("Complete the form with one word.", "একটা শব্দ দিয়ে ফর্মটা পূরণ করুন।", "Fill in the form, using one word."),
       s3="completes", ing="completing", past="completed")
L.verb("choose", "চুজ", "বেছে নেওয়া", "to decide which one you want",
       ("Choose the correct letter, A, B or C.", "সঠিক অক্ষরটা বেছে নিন, A, B অথবা C।", "Decide which letter is right: A, B or C."),
       s3="chooses", ing="choosing", past="chose", forms=["chosen", "letter", "correct"])
L.verb("underline", "আন্ডারলাইন", "নিচে দাগ দেওয়া", "to draw a line under a word",
       ("Underline the key words in the question.", "প্রশ্নের মূল শব্দগুলোর নিচে দাগ দিন।", "Draw a line under the important words of the question."),
       s3="underlines", ing="underlining", past="underlined")
L.noun("key word", "কি ওয়ার্ড", "মূল শব্দ", "an important word that helps you find the answer",
       ("Find the key words first.", "আগে মূল শব্দগুলো খুঁজুন।", "Look first for the important words."), plural="key words")
L.noun("strategy", "স্ট্র্যাটেজি", "কৌশল", "a plan for how to do something well",
       ("A good strategy saves time.", "ভালো কৌশল সময় বাঁচায়।", "A clever plan helps you use less time."), plural="strategies", forms=["saves", "save"])
L.adj("academic", "অ্যাকাডেমিক", "একাডেমিক (উচ্চশিক্ষার জন্য)", "connected with study at a university",
      ("She is taking the academic test for university.", "সে বিশ্ববিদ্যালয়ের জন্য একাডেমিক পরীক্ষা দিচ্ছে।",
       "She is doing the university version of the test."), forms=["taking", "version"])
L.adj("general", "জেনারেল", "সাধারণ (জেনারেল ট্রেনিং: কাজ বা বসবাসের জন্য)", "for everyday life and work as well as study",
      ("My brother is taking the general test for work abroad.", "আমার ভাই বিদেশে কাজের জন্য জেনারেল পরীক্ষা দিচ্ছে।",
       "My brother is doing the everyday-life version for a job in another country."))

# ------------------------------------------------------------------ vocab 2: talking about yourself
L = U.lesson("vocab", "শব্দ: নিজের কথা — পড়াশোনা, কাজ, এলাকা", "Words: about you — studies, work, home town",
             intro=("Speaking Part 1-এ পরীক্ষক আপনার পড়াশোনা, কাজ, এলাকা আর শখ নিয়ে জিজ্ঞেস করেন। শুধু 'Yes' বা 'No' নয় — কারণ ও উদাহরণ দিয়ে বাড়ান।",
                    "In Speaking Part 1 the examiner asks about your studies, work, home town and hobbies. Do not say only 'Yes' or "
                    "'No' — add a reason and an example."))
L.noun("home town", "হোম টাউন", "নিজের এলাকা, জন্মস্থান", "the town where you were born or grew up",
       ("My home town is Bogura, in the north.", "আমার নিজের এলাকা বগুড়া, উত্তরে।", "I grew up in Bogura, in the north."), plural="home towns")
L.noun("subject", "সাবজেক্ট", "বিষয় (পড়াশোনার)", "something you study, like maths or history",
       ("My main subject is accounting.", "আমার মূল বিষয় হিসাববিজ্ঞান।", "At university I study accounting most."), plural="subjects",
       forms=["accounting", "history"])
L.verb("prefer", "প্রিফার", "বেশি পছন্দ করা", "to like one thing more than another",
       ("I prefer tea to coffee.", "আমি কফির চেয়ে চা বেশি পছন্দ করি।", "I like tea more than coffee."),
       s3="prefers", ing="preferring", past="preferred", forms=["coffee"])
L.noun("free time", "ফ্রি টাইম", "অবসর সময়", "time away from work or study",
       ("In my free time I read novels.", "অবসর সময়ে আমি উপন্যাস পড়ি।", "After work, I read long stories."),
       plural="-", forms=["novels"])
L.adj("crowded", "ক্রাউডেড", "ভিড়ে ঠাসা", "full of people",
      ("Dhaka is very crowded in the morning.", "সকালে ঢাকা খুব ভিড়ে ঠাসা থাকে।", "Dhaka is full of people in the morning."))
L.adj("peaceful", "পিসফুল", "শান্ত, নিরিবিলি", "quiet and calm",
      ("My village is green and peaceful.", "আমার গ্রাম সবুজ আর নিরিবিলি।", "My village is green, quiet and calm."))
L.adj("traditional", "ট্র্যাডিশনাল", "ঐতিহ্যবাহী", "following old ways that people have used for a long time",
      ("Pitha is a traditional winter food.", "পিঠা শীতের ঐতিহ্যবাহী খাবার।", "People have made pitha in winter for a very long time."),
      forms=["pitha"])
L.verb("improve", "ইমপ্রুভ", "উন্নতি করা", "to become better or make something better",
       ("I want to improve my English.", "আমি আমার ইংরেজির উন্নতি করতে চাই।", "I want my English to get better."),
       s3="improves", ing="improving", past="improved")
L.noun("career", "ক্যারিয়ার", "পেশাজীবন, ক্যারিয়ার", "the jobs you do during your working life",
       ("English is important for my career.", "আমার ক্যারিয়ারের জন্য ইংরেজি জরুরি।", "English matters for my working life."), plural="careers",
       forms=["important"])
L.adj("important", "ইমপর্ট্যান্ট", "গুরুত্বপূর্ণ", "having a big effect; it matters a lot",
      ("This exam is important for my future.", "এই পরীক্ষা আমার ভবিষ্যতের জন্য গুরুত্বপূর্ণ।", "This exam matters a lot for my life later."),
      forms=["future"])
L.word("adv", "especially", "ইস্পেশালি", "বিশেষ করে", "more than others",
       ("I love fruit, especially mangoes.", "আমি ফল ভালোবাসি, বিশেষ করে আম।", "I love fruit; mangoes most of all."))
L.word("conj", "although", "অলদো", "যদিও", "in spite of the fact that",
       ("Although it is crowded, I like Dhaka.", "যদিও ভিড়, তবুও আমার ঢাকা ভালো লাগে।", "Dhaka is crowded, but I still like it."))

# ------------------------------------------------------------------ phrases
L = U.lesson("phrases", "বাক্যাংশ: উত্তর বাড়ানো", "Phrases: extending your answer")
L.phrase("Well, …", "ওয়েল", "আচ্ছা, … (ভাবার জন্য একটু সময় নেওয়া)", "a short word to give you a second to think",
         ("Well, I think my home town is quite peaceful.", "আচ্ছা, আমার মনে হয় আমার এলাকা বেশ নিরিবিলি।", "Let me think: my home town is rather calm."),
         forms=["quite"])
L.phrase("The main reason is …", "দ্য মেইন রিজন ইজ", "প্রধান কারণ হলো …", "the most important cause is …",
         ("I like my job. The main reason is my colleagues.", "আমার চাকরি ভালো লাগে। প্রধান কারণ আমার সহকর্মীরা।",
          "I enjoy my work, mostly because of the people I work with."), forms=["reason"])
L.phrase("For example, …", "ফর এগজাম্পল", "উদাহরণস্বরূপ, …", "here is one case that shows it",
         ("I enjoy sport. For example, I play cricket every Friday.", "আমি খেলাধুলা পছন্দ করি। যেমন, প্রতি শুক্রবার ক্রিকেট খেলি।",
          "I like sport; one case is my cricket game each Friday."), forms=["sport", "example"])
L.phrase("It depends.", "ইট ডিপেন্ডস", "নির্ভর করে।", "the answer changes with the situation",
         ("Do I cook? It depends. On Fridays I do.", "আমি কি রান্না করি? নির্ভর করে। শুক্রবারে করি।",
          "Do I cook? The answer changes; on Fridays I do."))
L.phrase("To be honest, …", "টু বি অনেস্ট", "সত্যি বলতে, …", "I am telling you what I really think",
         ("To be honest, I don't like cold weather.", "সত্যি বলতে, ঠান্ডা আবহাওয়া আমার ভালো লাগে না।", "Truly, cold weather is not for me."))
L.phrase("Could you repeat the question, please?", "কুড ইউ রিপিট দ্য কোয়েশ্চন, প্লিজ", "প্রশ্নটা আরেকবার বলবেন?",
         "Will you say the question again?",
         ("Sorry, could you repeat the question, please?", "দুঃখিত, প্রশ্নটা আরেকবার বলবেন?", "Sorry, will you say the question again?"),
         forms=["repeat"])
L.phrase("I'm studying …", "আইম স্টাডিয়িং", "আমি … পড়ছি", "my subject at college or university is …",
         ("I'm studying business at a college in Khulna.", "আমি খুলনার একটা কলেজে ব্যবসায় শিক্ষা পড়ছি।",
          "My subject is business, at a college in Khulna."))
L.phrase("I'd like to …", "আইড লাইক টু", "আমি … করতে চাই (ভবিষ্যতের ইচ্ছা)", "my wish for the future is to …",
         ("After my degree I'd like to work in a bank.", "ডিগ্রির পরে আমি একটা ব্যাংকে কাজ করতে চাই।",
          "When my degree ends, my wish is a job at a bank."))

# ------------------------------------------------------------------ sentences
L = U.lesson("sentences", "বাক্য: Part 1-ধাঁচের ভালো উত্তর", "Sentences: good Part 1 style answers")
L.sentence("I'm from Sylhet, which is famous for its tea gardens.", "আইম ফ্রম সিলেট, হুইচ ইজ ফেমাস ফর ইটস টি গার্ডেনস",
           "আমি সিলেটের মানুষ, জায়গাটা চা-বাগানের জন্য বিখ্যাত।", "My home is Sylhet, a place well known for tea.",
           ("I'm from Sylhet, which is famous for its tea gardens and hills.", "আমি সিলেটের মানুষ, জায়গাটা চা-বাগান আর টিলার জন্য বিখ্যাত।",
            "My home is Sylhet, a place well known for tea and hills."))
L.sentence("I work as an accountant in a small company.", "আই ওয়ার্ক অ্যাজ অ্যান অ্যাকাউন্ট্যান্ট ইন আ স্মল কোম্পানি",
           "আমি একটা ছোট কোম্পানিতে হিসাবরক্ষকের কাজ করি।", "My job is keeping the money records of a small firm.",
           ("I work as an accountant in a small company in Motijheel.", "আমি মতিঝিলের একটা ছোট কোম্পানিতে হিসাবরক্ষকের কাজ করি।",
            "My job is keeping the money records of a small firm in Motijheel."), forms=["firm", "records"])
L.sentence("I like reading, especially history books.", "আই লাইক রিডিং, ইস্পেশালি হিস্ট্রি বুকস", "আমি পড়তে ভালোবাসি, বিশেষ করে ইতিহাসের বই।",
           "Reading is my hobby; books about the past most of all.",
           ("In my free time I like reading, especially history books.", "অবসরে আমি পড়তে ভালোবাসি, বিশেষ করে ইতিহাসের বই।",
            "When I am free, reading is my hobby; books about the past most of all."), forms=["past"])
L.sentence("Although my village is small, it is very beautiful.", "অলদো মাই ভিলেজ ইজ স্মল, ইট ইজ ভেরি বিউটিফুল",
           "যদিও আমার গ্রাম ছোট, তবুও খুব সুন্দর।", "My village is little, but it is lovely.",
           ("Although my village is small, it is very beautiful in the rainy season.", "যদিও আমার গ্রাম ছোট, বর্ষায় খুব সুন্দর লাগে।",
            "My village is little, but it is lovely in the monsoon."))
L.sentence("I'm learning English because I want to study abroad.", "আইম লার্নিং ইংলিশ বিকজ আই ওয়ান্ট টু স্টাডি অ্যাব্রড",
           "আমি ইংরেজি শিখছি কারণ বিদেশে পড়তে চাই।", "My reason for learning English is a plan to study in another country.",
           ("I'm learning English because I want to study abroad next year.", "আমি ইংরেজি শিখছি কারণ আগামী বছর বিদেশে পড়তে চাই।",
            "My reason for learning English is a plan to study in another country next year."))
L.sentence("I prefer living in a village to living in a city.", "আই প্রিফার লিভিং ইন আ ভিলেজ টু লিভিং ইন আ সিটি",
           "শহরের চেয়ে গ্রামে থাকতে আমার বেশি ভালো লাগে।", "Village life is more to my taste than city life.",
           ("I prefer living in a village to living in a city, because it is peaceful.", "শহরের চেয়ে গ্রামে থাকতে আমার বেশি ভালো লাগে, কারণ গ্রাম নিরিবিলি।",
            "Village life is more to my taste than city life, because it is calm."), forms=["taste"])

# ------------------------------------------------------------------ grammar
L = U.lesson(
    "grammar", "ব্যাকরণ: উত্তর বাড়ানো — because, so, although, which", "Grammar: longer answers — because, so, although, which",
    explain=(
        "১) Part 1-এ এক শব্দের উত্তর দুর্বল শোনায়। নিয়ম: উত্তর + কারণ (because) + উদাহরণ (for example)। প্রশ্ন: Do you like your job? — "
        "Yes, I do, because my colleagues are kind. For example, they help me with new tasks।\n"
        "২) so = তাই (ফল): It was raining, so I stayed at home। because = কারণ (কারণ বলে): I stayed at home because it was raining।\n"
        "৩) although = যদিও (বিপরীত কথা): Although Dhaka is crowded, I like it। বাংলার মতো 'যদিও … কিন্তু' একসাথে বলবেন না — "
        "'Although it is small, but it is nice' ভুল; but বাদ দিন।\n"
        "৪) which দিয়ে জায়গা বা জিনিসের বাড়তি তথ্য: I'm from Sylhet, which is famous for tea। মানুষের জন্য who: My father, who is a teacher, …\n"
        "৫) প্রশ্নের কাল মিলিয়ে উত্তর দিন: What do you do? (present) → I work …; Did you like school? (past) → Yes, I did …\n"
        "৬) সাধারণ ভুল: শুধু 'Yes.' বলে থেমে যাওয়া, 'Because …' দিয়ে আলাদা বাক্য শুরু করে অর্ধেক রেখে দেওয়া, মুখস্থ লম্বা উত্তর — পরীক্ষক স্বাভাবিক কথা শুনতে চান।",
        "1) In Part 1 a one-word answer sounds weak. Rule: answer + reason (because) + example (for example). Do you like your job? — Yes, "
        "I do, because my colleagues are kind. For example, they help me with new tasks.\n"
        "2) so = the result: It was raining, so I stayed at home. because = the reason: I stayed at home because it was raining.\n"
        "3) although = a contrast: Although Dhaka is crowded, I like it. Do not add but as in Bangla 'jodio … kintu' — 'Although it is "
        "small, but it is nice' is wrong; drop but.\n"
        "4) which adds information about a place or a thing: I'm from Sylhet, which is famous for tea. For people use who: My father, who "
        "is a teacher, …\n"
        "5) Match the tense of the question: What do you do? (present) → I work …; Did you like school? (past) → Yes, I did ….\n"
        "6) Common mistakes: stopping at 'Yes.', a half sentence that starts with 'Because …', long learnt-by-heart answers — the examiner "
        "wants natural speech."),
    table=[["reason", "because", "I like my job because my colleagues are kind."],
           ["result / contrast", "so · although", "It rained, so I stayed home. Although it is small, it is nice."],
           ["extra information", "which (things) · who (people)", "Sylhet, which is famous for tea · my father, who is a teacher"]])
L.phrase("answer + because + for example", "আনসার · বিকজ · ফর এগজাম্পল", "উত্তর + কারণ + উদাহরণ (উত্তর বাড়ানোর নিয়ম)",
         "a simple pattern for a longer answer",
         ("Yes, I like it, because it is peaceful. For example, there is no traffic.", "হ্যাঁ, ভালো লাগে, কারণ নিরিবিলি। যেমন, যানজট নেই।",
          "Yes, I enjoy it, as it is calm; there is no traffic, for one thing."))
L.phrase("although · so", "অলদো · সো", "যদিও (বিপরীত) · তাই (ফল)", "words for a contrast and a result",
         ("Although I was tired, I finished my homework, so I could sleep.", "যদিও ক্লান্ত ছিলাম, হোমওয়ার্ক শেষ করলাম, তাই ঘুমাতে পারলাম।",
          "I was tired but I finished my homework, and then I could sleep."))
L.phrase("which · who", "হুইচ · হু", "যা/যেটা (জিনিস, জায়গা) · যিনি (মানুষ)", "words that add information about a thing or a person",
         ("My mother, who is a nurse, works at night.", "আমার মা, যিনি একজন নার্স, রাতে কাজ করেন।", "My mother is a nurse and works at night."))
L.phrase("Do you …? · Yes, I do, because …", "ডু ইউ · ইয়েস, আই ডু, বিকজ", "প্রশ্নের কাল মিলিয়ে উত্তর + কারণ", "answer in the same tense and add a reason",
         ("Do you like cooking? Yes, I do, because it relaxes me.", "রান্না করতে ভালো লাগে? হ্যাঁ, লাগে, কারণ এতে মন শান্ত হয়।",
          "Is cooking fun for you? Yes, as it makes me calm."), forms=["relaxes", "cooking"])
L.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["Although it is small, but it is nice.", "Although it is small, it is nice.",
      "Although small, but nice it is."], 1, "although-এর সাথে but নয়।", "No but with although.")
L.gap("grammar", "because বা so লিখুন।", "Write because or so.", "I want to study abroad, ___ I am learning English.", ["so"],
      "ফল বলছে: so।", "It shows the result: so.")
L.gap("grammar", "which বা who লিখুন।", "Write which or who.", "I live in Rajshahi, ___ is famous for mangoes.", ["which"],
      "জায়গার তথ্য: which।", "Information about a place: which.")
L.mcq("grammar", "'Do you like your home town?' — সবচেয়ে ভালো উত্তর কোনটা?", "'Do you like your home town?' — which is the best answer?",
      ["Yes.", "Yes, I do, because it is green and peaceful. For example, I can walk by the river.", "Because green."], 1,
      "উত্তর + কারণ + উদাহরণ।", "Answer + reason + example.")

# ------------------------------------------------------------------ reading
L = U.lesson(
    "reading", "পড়া: পরীক্ষার চার অংশ এক নজরে", "Reading: the four parts of the test at a glance",
    text=("AN IELTS-STYLE TEST AT A GLANCE (a guide by Assisto)\nThe test has four parts. Listening takes about 30 minutes: you hear "
          "four recordings, only once, and answer 40 questions. Reading takes 60 minutes: three long texts and 40 questions, such as "
          "true, false or not given, matching headings and completing sentences. In the academic version the texts come from books "
          "and journals; in the general version they are about everyday life and work. Writing takes 60 minutes and has two tasks. "
          "Task 2, an essay, is longer and more important, so spend about 40 minutes on it. Speaking is a conversation of 11 to 14 "
          "minutes with an examiner, in three parts. Tip: in Listening and Reading, check the word limit, because a correct answer "
          "with too many words is marked wrong.",
          "এক নজরে IELTS-ধাঁচের পরীক্ষা (Assisto-র গাইড)\nপরীক্ষার চারটা অংশ। লিসেনিং প্রায় ৩০ মিনিট: চারটা রেকর্ডিং একবার করে শুনে ৪০টা প্রশ্নের "
          "উত্তর দেবেন। রিডিং ৬০ মিনিট: তিনটা লম্বা লেখা আর ৪০টা প্রশ্ন, যেমন true, false বা not given, শিরোনাম মেলানো আর বাক্য পূরণ। একাডেমিক "
          "সংস্করণে লেখাগুলো বই ও জার্নাল থেকে; জেনারেল সংস্করণে প্রতিদিনের জীবন ও কাজ নিয়ে। রাইটিং ৬০ মিনিট, দুটো কাজ। টাস্ক ২ (রচনা) লম্বা ও বেশি "
          "গুরুত্বপূর্ণ, তাই এতে প্রায় ৪০ মিনিট দিন। স্পিকিং পরীক্ষকের সাথে ১১ থেকে ১৪ মিনিটের কথোপকথন, তিন অংশে। পরামর্শ: লিসেনিং ও রিডিংয়ে "
          "শব্দসীমা দেখুন, কারণ ঠিক উত্তরেও বেশি শব্দ থাকলে ভুল ধরা হয়।",
          "A guide to the four parts: Listening (about 30 minutes, four recordings heard once, 40 questions), Reading (60 minutes, three "
          "texts, 40 questions), Writing (60 minutes, two tasks; give Task 2 about 40 minutes) and Speaking (11-14 minutes, three parts). "
          "Always check the word limit."))
L.noun("recording", "রেকর্ডিং", "রেকর্ডিং (রেকর্ড করা কথা)", "speech that was recorded so you can listen to it",
       ("You hear each recording only once.", "প্রতিটা রেকর্ডিং মাত্র একবার শুনবেন।", "Every piece of recorded speech plays one time."),
       plural="recordings")
L.verb("write an essay", "রাইট অ্যান এসে", "রচনা লেখা", "to write a piece that gives your ideas about a topic",
       ("In Task 2 you write an essay of 250 words.", "টাস্ক ২-এ ২৫০ শব্দের একটা রচনা লিখতে হয়।", "In Task 2 you give your ideas in 250 words."),
       s3="writes an essay", ing="writing an essay", past="wrote an essay", forms=["essay", "essays", "topic", "ideas"])
L.noun("examiner", "এগজামিনার", "পরীক্ষক", "a person who asks the questions or marks the test",
       ("The examiner asked me about my job.", "পরীক্ষক আমার চাকরি নিয়ে জিজ্ঞেস করেছিলেন।", "The person who tests me asked about my work."),
       plural="examiners")
L.phrase("not given", "নট গিভেন", "লেখায় দেওয়া নেই (সত্য-মিথ্যা বোঝা যায় না)", "the text does not say if it is true or false",
         ("The text does not say it, so the answer is not given.", "লেখায় এটা বলা নেই, তাই উত্তর not given।",
          "The text gives no information, so we cannot say true or false."))
L.tf("reading", "লিসেনিংয়ে প্রতিটা রেকর্ডিং দুবার শোনা যায়।", "In Listening you hear each recording twice.", False,
     "লেখায় আছে only once — মাত্র একবার।", "The text says only once.")
L.mcq("reading", "রাইটিং টাস্ক ২-এ প্রায় কত মিনিট দেওয়া উচিত?", "About how many minutes should you spend on Writing Task 2?",
      ["20 minutes", "40 minutes", "60 minutes"], 1, "spend about 40 minutes on it।", "spend about 40 minutes on it.")
L.tf("reading", "শব্দসীমার বেশি লিখলে ঠিক উত্তরও ভুল হতে পারে।", "A correct answer with too many words can be marked wrong.", True,
     "a correct answer with too many words is marked wrong।", "a correct answer with too many words is marked wrong.")

# ------------------------------------------------------------------ listening
L = U.lesson(
    "listening", "শোনা: Speaking Part 1-এর একটা নমুনা", "Listening: a sample of Speaking Part 1",
    script=[
        ("Examiner", "Let's talk about your home town. Where is your home town?", "চলুন আপনার এলাকা নিয়ে কথা বলি। আপনার এলাকা কোথায়?",
         "We can talk about the town you come from. Where is it?"),
        ("Candidate", "I'm from Rajshahi, which is in the north-west of Bangladesh. It's famous for mangoes and silk.",
         "আমি রাজশাহীর, বাংলাদেশের উত্তর-পশ্চিমে। জায়গাটা আম আর রেশমের জন্য বিখ্যাত।", "Rajshahi, in the north-west; it is well known for mangoes and silk."),
        ("Examiner", "What do you like about it?", "জায়গাটার কী আপনার ভালো লাগে?", "Which things do you enjoy there?"),
        ("Candidate", "Well, it's very clean and green, so it's a good place for families. For example, there is a long walk by the Padma river.",
         "আচ্ছা, শহরটা খুব পরিষ্কার আর সবুজ, তাই পরিবারের জন্য ভালো জায়গা। যেমন, পদ্মার পাড়ে লম্বা হাঁটার পথ আছে।",
         "It is clean and green, so families like it; for one thing, there is a long path by the Padma."),
        ("Examiner", "Is there anything you don't like?", "কিছু কি আপনার ভালো লাগে না?", "Is there a thing you dislike?"),
        ("Candidate", "To be honest, it's very hot in summer. Although I grew up there, I still find the heat difficult.",
         "সত্যি বলতে, গরমকালে খুব গরম। যদিও সেখানে বড় হয়েছি, তবুও গরমটা আমার কষ্টের লাগে।", "Truly, summer is very hot; I grew up there, but the heat is still hard for me."),
    ])
L.noun("candidate", "ক্যান্ডিডেট", "পরীক্ষার্থী", "a person who takes a test",
       ("Each candidate speaks for about twelve minutes.", "প্রত্যেক পরীক্ষার্থী প্রায় বারো মিনিট কথা বলেন।", "Every test taker talks for around twelve minutes."),
       plural="candidates")
L.noun("silk", "সিল্ক", "রেশম, সিল্ক", "soft, shiny cloth",
       ("Rajshahi is famous for silk.", "রাজশাহী রেশমের জন্য বিখ্যাত।", "Rajshahi is well known for soft, shiny cloth."), plural="-")
L.noun("heat", "হিট", "গরম, তাপ", "high temperature",
       ("I can't sleep in this heat.", "এই গরমে আমি ঘুমাতে পারি না।", "I can't sleep because the temperature is so high."), plural="-")
L.listen("শুনুন: পরীক্ষার্থীর এলাকা কিসের জন্য বিখ্যাত?", "Listen: what is the candidate's home town famous for?",
         "I'm from Rajshahi, which is in the north-west of Bangladesh. It's famous for mangoes and silk.",
         ["tea and hills", "mangoes and silk", "fish and rivers"], 1, "famous for mangoes and silk — আম আর রেশম।", "famous for mangoes and silk.")
L.listen("শুনুন: কেন শহরটা পরিবারের জন্য ভালো?", "Listen: why is the town good for families?",
         "Well, it's very clean and green, so it's a good place for families. For example, there is a long walk by the Padma river.",
         ["It is cheap.", "It is clean and green.", "It has big shops."], 1, "clean and green, so … good for families।", "clean and green, so … good for families.")
L.listen("শুনুন: পরীক্ষার্থীর কী ভালো লাগে না?", "Listen: what doesn't the candidate like?",
         "To be honest, it's very hot in summer. Although I grew up there, I still find the heat difficult.",
         ["the traffic", "the summer heat", "the rain"], 1, "it's very hot in summer — গ্রীষ্মের গরম।", "it's very hot in summer.")

# ------------------------------------------------------------------ writing
L = U.lesson(
    "writing", "লেখা: Part 1-এর উত্তর লিখে অনুশীলন", "Writing: write out your Part 1 answers",
    task=("Speaking Part 1-এর তিনটা প্রশ্নের উত্তর লিখুন, প্রতিটা ২-৩ বাক্যে (মোট প্রায় ৬০ শব্দ): Where is your home town? Do you work or study? "
          "What do you do in your free time? প্রতিটা উত্তরে because, for example, although বা which-এর অন্তত একটা ব্যবহার করুন। তারপর জোরে পড়ুন।",
          "Write answers to three Speaking Part 1 questions, 2-3 sentences each (about 60 words in all): Where is your home town? Do you "
          "work or study? What do you do in your free time? Use at least one of because, for example, although or which in each answer. "
          "Then read them aloud."),
    min_words=60,
    checks=[(["i'm from", "i am from", "my home town"], "এলাকার উত্তর", "Home town answer"),
            (["i work", "i study", "i'm studying", "i am studying"], "কাজ বা পড়াশোনার উত্তর", "Work or study answer"),
            (["free time", "i like", "i enjoy", "hobby"], "অবসরের উত্তর", "Free time answer"),
            (["because", "for example", "although", "which"], "উত্তর বাড়ানোর শব্দ", "Words that extend answers"),
            (["so ", "especially", "to be honest", "well,"], "স্বাভাবিক সংযোগ শব্দ", "Natural linking words")],
    model=("I'm from Cumilla, which is a busy city near Dhaka. It's famous for its sweets, especially rasmalai. I study accounting at a "
           "college, because I want to work in a bank. In my free time I play cricket with my friends. For example, last Friday we "
           "played for three hours, although it was very hot.",
           "আমি কুমিল্লার, ঢাকার কাছের একটা ব্যস্ত শহর। জায়গাটা মিষ্টির জন্য বিখ্যাত, বিশেষ করে রসমালাই। আমি একটা কলেজে হিসাববিজ্ঞান পড়ি, কারণ "
           "ব্যাংকে কাজ করতে চাই। অবসরে বন্ধুদের সাথে ক্রিকেট খেলি। যেমন, গত শুক্রবার খুব গরম থাকা সত্ত্বেও তিন ঘণ্টা খেলেছি।",
           "Three extended Part 1 answers: Cumilla (busy, famous for rasmalai), accounting studies to work in a bank, and cricket in free "
           "time (three hours last Friday despite the heat)."),
    ai_feedback={"kind": "speaking", "part": "p1"})
L.sentence("It's famous for its sweets, especially rasmalai.", "ইটস ফেমাস ফর ইটস সুইটস, ইস্পেশালি রসমালাই", "জায়গাটা মিষ্টির জন্য বিখ্যাত, বিশেষ করে রসমালাই।",
           "People know the town for desserts, most of all rasmalai.",
           ("Cumilla is famous for its sweets, especially rasmalai.", "কুমিল্লা মিষ্টির জন্য বিখ্যাত, বিশেষ করে রসমালাই।",
            "People know Cumilla for desserts, most of all rasmalai."), forms=["rasmalai", "sweets", "desserts"])
L.sentence("I study accounting because I want to work in a bank.", "আই স্টাডি অ্যাকাউন্টিং বিকজ আই ওয়ান্ট টু ওয়ার্ক ইন আ ব্যাংক",
           "আমি হিসাববিজ্ঞান পড়ি কারণ ব্যাংকে কাজ করতে চাই।", "My subject is accounting, as my plan is a bank job.",
           ("At college I study accounting because I want to work in a bank.", "কলেজে আমি হিসাববিজ্ঞান পড়ি কারণ ব্যাংকে কাজ করতে চাই।",
            "At college my subject is accounting, as my plan is a bank job."))

# ------------------------------------------------------------------ speaking
L = U.lesson(
    "speaking", "বলা: Speaking Part 1 অনুশীলন", "Speaking: Speaking Part 1 practice",
    task=("জোরে উত্তর দিন (প্রতিটা ২০-৩০ সেকেন্ড): Let's talk about your home town. Where is it? What do you like about it? Do you work or "
          "study? What do you enjoy doing at the weekend? প্রতিটা উত্তরে একটা কারণ আর একটা উদাহরণ দিন; দরকার হলে বলুন 'Could you repeat "
          "the question, please?'",
          "Answer aloud (20-30 seconds each): Let's talk about your home town. Where is it? What do you like about it? Do you work or study? "
          "What do you enjoy doing at the weekend? Give a reason and an example in every answer; if needed, say 'Could you repeat the "
          "question, please?'"),
    checks=[(["i'm from", "i am from", "my home town"], "এলাকা বলেছেন", "You named your home town"),
            (["because"], "কারণ দিয়েছেন", "You gave a reason"),
            (["for example", "for instance", "such as"], "উদাহরণ দিয়েছেন", "You gave an example"),
            (["i work", "i study", "i'm studying", "i am studying"], "কাজ/পড়াশোনা বলেছেন", "You talked about work or study"),
            (["weekend", "free time", "friday", "saturday"], "সপ্তাহান্তের কথা", "You talked about the weekend")],
    model=("I'm from Barishal, which is in the south. I like it because there are rivers everywhere; for example, you can travel by "
           "launch. I'm studying English at a language centre because I want to work abroad. At the weekend I enjoy cooking, especially "
           "fish curry, although I'm not a very good cook!",
           "আমি বরিশালের, দক্ষিণে। জায়গাটা ভালো লাগে কারণ সবখানে নদী; যেমন, লঞ্চে যাতায়াত করা যায়। আমি একটা ভাষা কেন্দ্রে ইংরেজি পড়ছি কারণ বিদেশে "
           "কাজ করতে চাই। সপ্তাহান্তে রান্না করতে ভালো লাগে, বিশেষ করে মাছের তরকারি, যদিও আমি খুব ভালো রাঁধুনি নই!",
           "A Part 1 style answer: Barishal (rivers, travel by launch), studying English to work abroad, cooking fish curry at weekends."),
    ai_feedback={"kind": "speaking", "part": "p1"})
L.phrase("Let's talk about …", "লেটস টক অ্যাবাউট", "চলুন … নিয়ে কথা বলি (পরীক্ষকের বাক্য)", "the examiner's way to start a new topic",
         ("Let's talk about your free time.", "চলুন আপনার অবসর নিয়ে কথা বলি।", "Now the topic is your free time."))
L.sentence("At the weekend I enjoy cooking.", "অ্যাট দ্য উইকেন্ড আই এনজয় কুকিং", "সপ্তাহান্তে আমি রান্না করতে ভালোবাসি।",
           "Cooking is my favourite thing on days off.",
           ("At the weekend I enjoy cooking, especially fish curry.", "সপ্তাহান্তে আমি রান্না করতে ভালোবাসি, বিশেষ করে মাছের তরকারি।",
            "Cooking is my favourite thing on days off, most of all fish curry."))

# ------------------------------------------------------------------ unit test
T = U.test
T.mcq("vocab", "'candidate' মানে কী?", "What does 'candidate' mean?", ["পরীক্ষার্থী / a person who takes a test", "পরীক্ষক / an examiner",
      "উত্তরপত্র / an answer sheet"], 0, "candidate = পরীক্ষার্থী।", "candidate = a person who takes a test.")
T.mcq("vocab", "'not given' মানে কী?", "What does 'not given' mean?", ["লেখায় বলা আছে, সত্য / true", "লেখায় উল্টো বলা / false",
      "লেখায় তথ্যই নেই / the text does not say"], 2, "not given = লেখায় তথ্য নেই।", "not given = the text does not say.")
T.mcq("vocab", "শব্দসীমাকে ইংরেজিতে বলে …", "The most words you may write is the …", ["word limit", "key word", "answer sheet"], 0,
      "word limit = শব্দসীমা।", "word limit.")
T.gap("grammar", "because বা so লিখুন।", "Write because or so.", "I stayed at home ___ it was raining.", ["because"],
      "কারণ বলছে: because।", "It gives the reason: because.")
T.gap("grammar", "which বা who লিখুন।", "Write which or who.", "My uncle, ___ is a doctor, lives in Sylhet.", ["who"],
      "মানুষ: who।", "A person: who.")
T.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["Although I was tired, but I studied.", "Although I was tired, I studied.",
      "Although tired, so I studied."], 1, "although-এর সাথে but বা so নয়।", "No but or so with although.")
T.mcq("grammar", "Part 1-এ সবচেয়ে ভালো উত্তর: 'Do you like cooking?'", "Best Part 1 answer: 'Do you like cooking?'",
      ["No.", "Yes, I do, because it relaxes me. For example, I cook biryani every Friday.", "Cooking."], 1,
      "উত্তর + কারণ + উদাহরণ।", "Answer + reason + example.")
T.listen("শুনুন: পরীক্ষার্থী কী পড়ছেন?", "Listen: what is the candidate studying?", "I'm studying computer science at a university in Dhaka.",
         ["business", "computer science", "English"], 1, "computer science।", "computer science.")
T.listen("শুনুন: পরীক্ষক এখন কোন বিষয়ে কথা বলবেন?", "Listen: what topic will the examiner talk about now?", "Now let's talk about music.",
         ["food", "music", "sport"], 1, "let's talk about music।", "let's talk about music.")
T.listen("শুনুন: পরীক্ষার্থী কী চাইলেন?", "Listen: what does the candidate ask for?", "Sorry, could you repeat the question, please?",
         ["more time", "the question again", "a pen"], 1, "could you repeat the question — প্রশ্নটা আবার।", "could you repeat the question.")
T.tf("reading", "পড়ুন: 'Writing has two tasks. Task 2 is longer and more important.' — টাস্ক ১ বেশি গুরুত্বপূর্ণ।",
     "Read: 'Writing has two tasks. Task 2 is longer and more important.' — Task 1 is more important.", False,
     "Task 2 is … more important।", "Task 2 is … more important.")
T.mcq("reading", "পড়ুন: 'Write NO MORE THAN TWO WORDS.' — কোন উত্তর গ্রহণযোগ্য?",
      "Read: 'Write NO MORE THAN TWO WORDS.' — Which answer is acceptable?", ["a small blue bag", "blue bag", "a very small blue bag"], 1,
      "দুই শব্দের বেশি নয়: blue bag।", "No more than two words: blue bag.")
T.type("writing", "ইংরেজিতে লিখুন: 'প্রশ্নটা আরেকবার বলবেন?' (Could you …)", "Write in English: 'Will you say the question again?' (start with Could you)",
       ["Could you repeat the question, please?", "Could you repeat the question please?", "Could you repeat the question?"],
       "Could you repeat the question, please?", "Could you repeat the question, please?")
T.order("writing", "শব্দ সাজিয়ে বাক্য বানান।", "Put the words in order to make a sentence.",
        ["I", "like", "fruit,", "especially", "mangoes."], "উত্তর + especially + উদাহরণ।", "Answer + especially + example.")

if __name__ == "__main__":
    U.save()
