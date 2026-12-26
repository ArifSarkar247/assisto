from enlib import Unit

U = Unit(7, "রাইটিং টাস্ক ২: মতামতের রচনা", "Writing Task 2: the opinion essay",
         "টাস্ক ২-এর প্রশ্নের ধরন (মতামত, সুবিধা-অসুবিধা, সমস্যা-সমাধান) চিনতে পারবেন; চার অনুচ্ছেদের কাঠামোয় (ভূমিকা, দুটো মূল অনুচ্ছেদ, উপসংহার) "
         "প্রায় ২৫০ শব্দের রচনা পরিকল্পনা ও লিখতে পারবেন; সংযোগ শব্দ (however, therefore, in addition) আর if দিয়ে ফলাফলের বাক্য ঠিকভাবে লিখতে পারবেন।",
         "Recognise Task 2 question types (opinion, advantages and disadvantages, problem and solution); plan and write an essay of about 250 "
         "words in four paragraphs (introduction, two body paragraphs, conclusion); use linking words (however, therefore, in addition) and "
         "if-sentences about results correctly.")

# ------------------------------------------------------------------ vocab 1: essay language
L = U.lesson("vocab", "শব্দ: রচনার ভাষা", "Words: essay language",
             intro=("টাস্ক ২-এ একটা বিষয়ে আপনার মত যুক্তি ও উদাহরণ দিয়ে লিখতে হয়। এই শব্দগুলো প্রশ্ন বুঝতে আর পরিষ্কারভাবে লিখতে সাহায্য করবে।",
                    "In Task 2 you give your view on a topic with reasons and examples. These words help you understand the question and "
                    "write clearly."))
L.noun("opinion", "ওপিনিয়ন", "মতামত", "what you think about something",
       ("In my opinion, public transport is better.", "আমার মতে, গণপরিবহন ভালো।", "I think buses and trains are better."), plural="opinions",
       forms=["public", "transport"])
L.verb("agree", "অ্যাগ্রি", "একমত হওয়া", "to have the same opinion",
       ("I agree that cities are too crowded.", "আমি একমত যে শহরগুলো খুব ভিড়।", "I think the same: cities have too many people."),
       s3="agrees", ing="agreeing", past="agreed")
L.verb("disagree", "ডিসঅ্যাগ্রি", "দ্বিমত করা", "to have a different opinion",
       ("I disagree with this idea.", "আমি এই ভাবনার সাথে দ্বিমত করি।", "My opinion is different from this idea."),
       s3="disagrees", ing="disagreeing", past="disagreed")
L.noun("argument", "আর্গুমেন্ট", "যুক্তি", "a reason that supports an opinion",
       ("The main argument for working from home is time.", "বাসা থেকে কাজের পক্ষে মূল যুক্তি সময়।", "The best reason to work at home is that it saves time."),
       plural="arguments", forms=["supports"])
L.verb("support", "সাপোর্ট", "সমর্থন করা", "to agree with and help an idea or a person",
       ("Give an example to support your argument.", "যুক্তির সমর্থনে একটা উদাহরণ দিন।", "Show a case that helps your reason."),
       s3="supports", ing="supporting", past="supported")
L.noun("benefit", "বেনিফিট", "উপকার, সুফল", "a good result or an advantage",
       ("One benefit of technology is speed.", "প্রযুক্তির একটা সুফল হলো গতি।", "A good result of technology is that things are fast."),
       plural="benefits")
L.noun("drawback", "ড্রব্যাক", "ত্রুটি, অসুবিধা", "a disadvantage",
       ("A drawback of the city is pollution.", "শহরের জীবনের একটা অসুবিধা দূষণ।", "One bad point of life in a city is dirty air."), plural="drawbacks")
L.noun("society", "সোসাইটি", "সমাজ", "people living together in one country or community",
       ("Education is important for society.", "শিক্ষা সমাজের জন্য গুরুত্বপূর্ণ।", "Teaching matters for all the people in a country."),
       plural="societies", forms=["community"])
L.noun("government", "গভর্নমেন্ট", "সরকার", "the group of people who run a country",
       ("The government should build more schools.", "সরকারের আরও স্কুল তৈরি করা উচিত।", "The people who run the country should build more schools."),
       plural="governments", forms=["run"])
L.noun("issue", "ইস্যু", "সমস্যা, বিষয়", "an important problem or topic",
       ("Traffic is a serious issue in Dhaka.", "যানজট ঢাকার একটা গুরুতর সমস্যা।", "Traffic is a big problem in Dhaka."), plural="issues", forms=["serious"])
L.adj("serious", "সিরিয়াস", "গুরুতর", "very bad or important",
      ("Air pollution is a serious problem.", "বায়ুদূষণ একটা গুরুতর সমস্যা।", "Dirty air is a very bad problem."))
L.adj("essential", "এসেনশিয়াল", "অপরিহার্য", "completely necessary",
      ("Clean water is essential for health.", "সুস্বাস্থ্যের জন্য পরিষ্কার পানি অপরিহার্য।", "People must have clean water to be healthy."), forms=["health"])
L.word("adv", "therefore", "দেয়ারফোর", "সুতরাং, তাই", "for this reason (formal)",
       ("Buses are cheap; therefore, many people use them.", "বাস সস্তা; তাই অনেকে বাস ব্যবহার করেন।", "Buses cost little, so lots of people take them."))

# ------------------------------------------------------------------ vocab 2: work, cities and young people
L = U.lesson("vocab", "শব্দ: কাজ, শহর ও তরুণ প্রজন্ম", "Words: work, cities and young people",
             intro=("টাস্ক ২-এর সাধারণ বিষয়: কাজ ও প্রযুক্তি, শহর ও যাতায়াত, শিক্ষা, তরুণ প্রজন্ম, পরিবেশ। এই শব্দগুলো দিয়ে উদাহরণ দিতে পারবেন।",
                    "Common Task 2 topics: work and technology, cities and transport, education, young people, the environment. Use these "
                    "words for your examples."))
L.phrase("work from home", "ওয়ার্ক ফ্রম হোম", "বাসা থেকে কাজ করা", "to do your job at home instead of an office",
         ("Many people now work from home two days a week.", "অনেকে এখন সপ্তাহে দুই দিন বাসা থেকে কাজ করেন।", "Lots of people now do their jobs at home on two days a week."))
L.noun("commute", "কমিউট", "প্রতিদিন অফিসে যাতায়াত", "the trip to work and back every day",
       ("My commute takes two hours a day.", "আমার প্রতিদিনের যাতায়াতে দুই ঘণ্টা লাগে।", "Going to work and back takes me two hours daily."), plural="commutes")
L.noun("employee", "এমপ্লয়ি", "কর্মচারী", "a person who works for a company",
       ("The company has two hundred employees.", "কোম্পানিটার দুইশো কর্মচারী।", "Two hundred people work for the company."), plural="employees")
L.noun("employer", "এমপ্লয়ার", "নিয়োগকর্তা", "a person or a company that pays people to work",
       ("Employers want workers with computer skills.", "নিয়োগকর্তারা কম্পিউটার দক্ষতাসম্পন্ন কর্মী চান।", "Companies look for workers who can use computers."),
       plural="employers", forms=["look"])
L.noun("young people", "ইয়াং পিপল", "তরুণেরা", "people between about 15 and 25",
       ("Young people spend a lot of time online.", "তরুণেরা অনেক সময় অনলাইনে কাটায়।", "Teenagers and people in their twenties are on the internet a lot."),
       plural="-", forms=["teenagers", "twenties"])
L.noun("social media", "সোশ্যাল মিডিয়া", "সামাজিক মাধ্যম", "websites and apps where people share messages and photos",
       ("Social media can waste a lot of time.", "সামাজিক মাধ্যমে অনেক সময় নষ্ট হতে পারে।", "Apps for sharing photos can use up many hours."),
       plural="-", forms=["websites", "share", "waste"])
L.noun("public transport", "পাবলিক ট্রান্সপোর্ট", "গণপরিবহন", "buses, trains and the metro that everyone can use",
       ("Better public transport would reduce traffic.", "ভালো গণপরিবহন যানজট কমাত।", "More good buses and trains would mean less traffic."), plural="-")
L.noun("cost of living", "কস্ট অফ লিভিং", "জীবনযাত্রার খরচ", "how much money you need for food, rent and bills",
       ("The cost of living in Dhaka is high.", "ঢাকায় জীবনযাত্রার খরচ বেশি।", "Food, rent and bills in Dhaka need a lot of money."), plural="-")
L.verb("solve", "সলভ", "সমাধান করা", "to find an answer to a problem",
       ("The metro can help solve the traffic problem.", "মেট্রো যানজট সমস্যার সমাধানে সাহায্য করতে পারে।", "The metro can be part of the answer to the traffic problem."),
       s3="solves", ing="solving", past="solved")
L.verb("encourage", "এনকারেজ", "উৎসাহ দেওয়া", "to give someone the wish or the courage to do something",
       ("Parents should encourage children to read.", "মা-বাবার উচিত শিশুদের পড়তে উৎসাহ দেওয়া।", "Parents should help children want to read."),
       s3="encourages", ing="encouraging", past="encouraged", forms=["courage", "wish"])
L.adj("flexible", "ফ্লেক্সিবল", "নমনীয়, পরিবর্তনযোগ্য", "able to change easily",
      ("Working from home gives flexible hours.", "বাসা থেকে কাজে সময় নিজের মতো ঠিক করা যায়।", "At home you can change your work hours easily."))
L.adj("lonely", "লোনলি", "নিঃসঙ্গ", "sad because you are alone",
      ("Some people feel lonely when they work from home.", "বাসা থেকে কাজ করলে কেউ কেউ নিঃসঙ্গ বোধ করেন।", "Some home workers are sad because they are alone."))
L.adj("affordable", "অ্যাফোর্ডেবল", "সাশ্রয়ী, সামর্থ্যের মধ্যে", "cheap enough for people to buy",
      ("We need more affordable homes in cities.", "শহরে আরও সাশ্রয়ী বাসা দরকার।", "Cities need more homes that people can pay for."))

# ------------------------------------------------------------------ phrases
L = U.lesson("phrases", "বাক্যাংশ: রচনার কাঠামো", "Phrases: the structure of an essay")
L.phrase("Some people believe that …", "সাম পিপল বিলিভ দ্যাট", "কেউ কেউ মনে করেন যে … (ভূমিকায় বিষয় তুলে ধরা)", "a way to introduce one side of the topic",
         ("Some people believe that working from home is better.", "কেউ কেউ মনে করেন বাসা থেকে কাজ করা ভালো।", "One group thinks that working at home is better."),
         forms=["believe", "group"])
L.phrase("This essay will argue that …", "দিস এসে উইল আর্গু দ্যাট", "এই রচনায় দেখানো হবে যে … (নিজের অবস্থান)", "a way to give your position in the introduction",
         ("This essay will argue that public transport is the best solution.", "এই রচনায় দেখানো হবে যে গণপরিবহনই সবচেয়ে ভালো সমাধান।",
          "The writer's position is that buses and trains are the best answer."), forms=["argue", "position", "writer"])
L.phrase("Firstly, …", "ফার্স্টলি", "প্রথমত, …", "the first point",
         ("Firstly, working from home saves time.", "প্রথমত, বাসা থেকে কাজ করলে সময় বাঁচে।", "The first point is that home working saves time."))
L.phrase("In addition, …", "ইন অ্যাডিশন", "এছাড়া, …", "another point that adds to the first",
         ("In addition, it reduces traffic.", "এছাড়া, এতে যানজট কমে।", "Another point: it means less traffic."))
L.phrase("Secondly, …", "সেকেন্ডলি", "দ্বিতীয়ত, …", "the second point",
         ("Secondly, a worker in Uttara can save three hours a day.", "দ্বিতীয়ত, উত্তরার একজন কর্মী দিনে তিন ঘণ্টা বাঁচাতে পারেন।", "The next point: a worker in Uttara can save three hours daily."))
L.phrase("On the other hand, …", "অন দ্য আদার হ্যান্ড", "অন্যদিকে, … (বিপরীত মত)", "the opposite view",
         ("On the other hand, some workers feel lonely.", "অন্যদিকে, কিছু কর্মী নিঃসঙ্গ বোধ করেন।", "But some workers are sad because they are alone."))
L.phrase("To sum up, …", "টু সাম আপ", "সংক্ষেপে, … (উপসংহার)", "a way to start the conclusion",
         ("To sum up, the benefits are greater than the drawbacks.", "সংক্ষেপে, সুফলগুলো অসুবিধার চেয়ে বেশি।", "In short, the good points are bigger than the bad points."),
         forms=["greater", "short"])
L.phrase("I strongly believe that …", "আই স্ট্রংলি বিলিভ দ্যাট", "আমি দৃঢ়ভাবে বিশ্বাস করি যে …", "a strong way to give your opinion",
         ("I strongly believe that every child should learn to swim.", "আমি দৃঢ়ভাবে বিশ্বাস করি প্রতিটা শিশুর সাঁতার শেখা উচিত।", "My firm opinion: every child should learn to swim."),
         forms=["strongly", "firm"])

# ------------------------------------------------------------------ sentences
L = U.lesson("sentences", "বাক্য: মূল অনুচ্ছেদের বাক্য", "Sentences: body paragraph sentences")
L.sentence("If more people work from home, there will be less traffic.", "ইফ মোর পিপল ওয়ার্ক ফ্রম হোম, দেয়ার উইল বি লেস ট্রাফিক",
           "আরও মানুষ বাসা থেকে কাজ করলে যানজট কমবে।", "More home workers will mean fewer cars on the road.",
           ("In big cities, if more people work from home, there will be less traffic.", "বড় শহরে আরও মানুষ বাসা থেকে কাজ করলে যানজট কমবে।",
            "In big cities, more home workers will mean fewer cars on the road."), forms=["less", "fewer", "cars"])
L.sentence("The main benefit is that employees save time.", "দ্য মেইন বেনিফিট ইজ দ্যাট এমপ্লয়িজ সেভ টাইম", "প্রধান সুফল হলো কর্মীদের সময় বাঁচে।",
           "The biggest good point is that workers have more free hours.",
           ("For workers in Dhaka, the main benefit is that employees save time.", "ঢাকার কর্মীদের জন্য প্রধান সুফল হলো তাঁদের সময় বাঁচে।",
            "For workers in Dhaka, the biggest good point is more free hours."), forms=["save", "saves"])
L.sentence("However, some people feel lonely at home.", "হাউএভার, সাম পিপল ফিল লোনলি অ্যাট হোম", "তবে কেউ কেউ বাসায় নিঃসঙ্গ বোধ করেন।",
           "But at home some workers are sad because they are alone.",
           ("Working from home is convenient. However, some people feel lonely at home.", "বাসা থেকে কাজ সুবিধাজনক। তবে কেউ কেউ বাসায় নিঃসঙ্গ বোধ করেন।",
            "Working at home is easy, but some people are sad and alone."))
L.sentence("The government should invest in public transport.", "দ্য গভর্নমেন্ট শুড ইনভেস্ট ইন পাবলিক ট্রান্সপোর্ট", "সরকারের গণপরিবহনে বিনিয়োগ করা উচিত।",
           "The state should spend money on buses and trains.",
           ("To solve the traffic problem, the government should invest in public transport.", "যানজট সমাধানে সরকারের গণপরিবহনে বিনিয়োগ করা উচিত।",
            "To solve the traffic problem, the state should spend money on buses and trains."), forms=["invest"])
L.sentence("Therefore, I believe the advantages are greater.", "দেয়ারফোর, আই বিলিভ দ্য অ্যাডভান্টেজেস আর গ্রেটার", "সুতরাং, আমি মনে করি সুবিধাগুলোই বেশি।",
           "For this reason, my view is that the good points are bigger.",
           ("Therefore, I believe the advantages are greater than the disadvantages.", "সুতরাং, আমি মনে করি সুবিধাগুলো অসুবিধার চেয়ে বেশি।",
            "For this reason, my view is that the good points are bigger than the bad points."))
L.sentence("Young people should spend less time on social media.", "ইয়াং পিপল শুড স্পেন্ড লেস টাইম অন সোশ্যাল মিডিয়া", "তরুণদের সামাজিক মাধ্যমে কম সময় কাটানো উচিত।",
           "Teenagers should use photo-sharing apps for fewer hours.",
           ("For their health, young people should spend less time on social media.", "স্বাস্থ্যের জন্য তরুণদের সামাজিক মাধ্যমে কম সময় কাটানো উচিত।",
            "For their health, teenagers should use photo-sharing apps for fewer hours."), forms=["photo-sharing"])

# ------------------------------------------------------------------ grammar
L = U.lesson(
    "grammar", "ব্যাকরণ: সংযোগ শব্দ ও if দিয়ে ফলাফল (first conditional)", "Grammar: linking words and if for results (first conditional)",
    explain=(
        "১) সংযোগ শব্দ রচনাকে যুক্তিপূর্ণ করে। যোগ: In addition, Moreover, Also। বিপরীত: However, On the other hand, Although। ফলাফল: Therefore, As a result, So। "
        "উদাহরণ: For example, For instance।\n"
        "২) বিরামচিহ্ন: However / Therefore / In addition বাক্যের শুরুতে বসলে পরে কমা: However, some people disagree। although দুই অংশ জোড়ে: Although it is "
        "cheap, it is slow (but নয়)।\n"
        "৩) first conditional (ভবিষ্যতের সম্ভাব্য ফল): If + present simple, will + মূল রূপ। If the government builds more metro lines, traffic will fall। "
        "if অংশে will বসে না — 'If it will rain' ভুল।\n"
        "৪) সাধারণ সত্য (zero conditional): If + present, present: If people exercise, they stay healthy।\n"
        "৫) রচনার কাঠামো: ভূমিকা (প্রশ্ন প্যারাফ্রেজ + নিজের অবস্থান) → মূল অনুচ্ছেদ ১ (একটা মূল ভাব + ব্যাখ্যা + উদাহরণ) → মূল অনুচ্ছেদ ২ → উপসংহার (মত আবার, নতুন যুক্তি নয়)।\n"
        "৬) সাধারণ ভুল: 'However the price is high' (কমা দিন), 'Although it is cheap, but …' (but বাদ), 'If more people will use buses' (ঠিক: use), "
        "প্রতিটা বাক্যে একই সংযোগ শব্দ (বৈচিত্র্য আনুন)।",
        "1) Linking words make an essay logical. Adding: In addition, Moreover, Also. Contrast: However, On the other hand, Although. Result: "
        "Therefore, As a result, So. Examples: For example, For instance.\n"
        "2) Punctuation: after However / Therefore / In addition at the start of a sentence use a comma: However, some people disagree. "
        "although joins two parts: Although it is cheap, it is slow (no but).\n"
        "3) First conditional (a possible future result): If + present simple, will + base form. If the government builds more metro lines, "
        "traffic will fall. No will in the if part — 'If it will rain' is wrong.\n"
        "4) General truths (zero conditional): If + present, present: If people exercise, they stay healthy.\n"
        "5) Essay structure: introduction (paraphrase the question + your position) → body 1 (one main idea + explanation + example) → body 2 "
        "→ conclusion (your view again, no new argument).\n"
        "6) Common mistakes: 'However the price is high' (add a comma), 'Although it is cheap, but …' (drop but), 'If more people will use "
        "buses' (right: use), the same linker in every sentence (vary them)."),
    table=[["add / contrast", "In addition, · However, · On the other hand,", "However, some people disagree."],
           ["result", "Therefore, · As a result,", "Buses are cheap; therefore, many people use them."],
           ["first conditional", "If + present, will + base", "If the city builds more lines, traffic will fall."]])
L.phrase("However, … · Therefore, …", "হাউএভার · দেয়ারফোর", "তবে, … · সুতরাং, … (বাক্যের শুরুতে, পরে কমা)", "linkers for contrast and result, followed by a comma",
         ("The flat is big. However, it is far from my office.", "ফ্ল্যাটটা বড়। তবে আমার অফিস থেকে দূরে।", "The flat is large, but it is a long way from my office."))
L.phrase("If + present, will + verb", "ইফ প্রেজেন্ট, উইল ভার্ব", "যদি + বর্তমান, will + মূল রূপ (সম্ভাব্য ফল)", "a possible result in the future",
         ("If you study every day, you will improve.", "প্রতিদিন পড়লে তোমার উন্নতি হবে।", "Daily study will make you better."))
L.phrase("If people exercise, they stay healthy.", "ইফ পিপল এক্সারসাইজ, দে স্টে হেলদি", "মানুষ ব্যায়াম করলে সুস্থ থাকে (সাধারণ সত্য)।",
         "a general truth: exercise keeps people healthy",
         ("If people exercise, they stay healthy and live longer.", "মানুষ ব্যায়াম করলে সুস্থ থাকে আর বেশি দিন বাঁচে।", "Exercise keeps people well and helps them live longer."),
         forms=["longer", "keeps"])
L.phrase("Although it is cheap, it is slow.", "অলদো ইট ইজ চিপ, ইট ইজ স্লো", "যদিও সস্তা, তবুও ধীর (but লাগবে না)।", "It is cheap, but it is slow.",
         ("Although the bus is cheap, it is slow.", "যদিও বাস সস্তা, তবুও ধীর।", "The bus is cheap, but it is slow."))
L.gap("grammar", "বন্ধনীর ক্রিয়ার সঠিক রূপ লিখুন: (build)", "Write the right form: (build)", "If the city ___ more metro lines, traffic will fall.", ["builds"],
      "if অংশে present simple: builds।", "Present simple in the if part: builds.")
L.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["If it will rain, we will stay home.", "If it rains, we will stay home.", "If it rains, we stay will home."], 1,
      "if অংশে will নয়।", "No will in the if part.")
L.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["However the plan is expensive.", "However, the plan is expensive.", "However, but the plan is expensive."], 1,
      "However-এর পরে কমা।", "A comma after However.")
L.mcq("grammar", "কোন সংযোগ শব্দটা ফলাফল বোঝায়?", "Which linker shows a result?", ["In addition", "Therefore", "For example"], 1,
      "Therefore = সুতরাং (ফল)।", "Therefore = a result.")

# ------------------------------------------------------------------ reading
L = U.lesson(
    "reading", "পড়া: একটা নমুনা টাস্ক ২ রচনা (Assisto-র লেখা)", "Reading: a model Task 2 essay (written by Assisto)",
    text=("QUESTION: Some people think that working from home is better for employees and employers. To what extent do you agree?\n"
          "MODEL ANSWER (by Assisto):\nIn recent years, more and more companies have allowed their staff to work from home. Some people "
          "believe this is better for everyone. This essay will argue that working from home has more advantages, although it is not "
          "suitable for every job.\nFirstly, working from home saves time and money. In Dhaka, for example, many employees spend two or "
          "three hours a day in traffic. If they work at home, they can use this time to rest, study or be with their families. In "
          "addition, employers can save money on office rent and electricity.\nOn the other hand, there are some drawbacks. Some workers "
          "feel lonely, and it can be difficult to work in a small, noisy flat. Moreover, jobs such as nursing or factory work cannot be "
          "done from home.\nTo sum up, I believe that working from home is a good idea for many office jobs. Therefore, companies should "
          "offer flexible plans, for instance two or three days at home each week.",
          "প্রশ্ন: কেউ কেউ মনে করেন বাসা থেকে কাজ করা কর্মী ও নিয়োগকর্তা — দুজনের জন্যই ভালো। আপনি কতটা একমত?\nনমুনা উত্তর (Assisto-র লেখা):\n"
          "সাম্প্রতিক বছরগুলোতে দিন দিন বেশি কোম্পানি কর্মীদের বাসা থেকে কাজের সুযোগ দিচ্ছে। কেউ কেউ মনে করেন এটা সবার জন্য ভালো। এই রচনায় দেখানো হবে যে "
          "বাসা থেকে কাজের সুবিধাই বেশি, যদিও এটা সব কাজের জন্য উপযুক্ত নয়।\nপ্রথমত, বাসা থেকে কাজে সময় ও টাকা বাঁচে। যেমন ঢাকায় অনেক কর্মী দিনে দুই-তিন ঘণ্টা "
          "যানজটে কাটান। বাসায় কাজ করলে তাঁরা এই সময় বিশ্রাম, পড়াশোনা বা পরিবারের সাথে কাটাতে পারেন। এছাড়া নিয়োগকর্তাদের অফিস ভাড়া ও বিদ্যুতের খরচ বাঁচে।\n"
          "অন্যদিকে কিছু অসুবিধাও আছে। কিছু কর্মী নিঃসঙ্গ বোধ করেন, আর ছোট, কোলাহলপূর্ণ ফ্ল্যাটে কাজ করা কঠিন হতে পারে। তাছাড়া নার্সিং বা কারখানার কাজের মতো কাজ বাসা থেকে করা যায় না।\n"
          "সংক্ষেপে, আমি মনে করি অনেক অফিসের কাজের জন্য বাসা থেকে কাজ ভালো ভাবনা। তাই কোম্পানিগুলোর নমনীয় ব্যবস্থা দেওয়া উচিত, যেমন সপ্তাহে দুই-তিন দিন বাসায়।",
          "A model opinion essay: working from home saves time (Dhaka traffic) and money (office costs), but some workers feel lonely and some "
          "jobs cannot be done at home; the writer supports flexible plans of two or three home days a week."))
L.adj("suitable", "স্যুটেবল", "উপযুক্ত", "right for a person or a purpose",
      ("This job is not suitable for working from home.", "এই কাজটা বাসা থেকে করার উপযুক্ত নয়।", "This job cannot be done well at home."), forms=["purpose"])
L.word("adv", "moreover", "মোরওভার", "তাছাড়া, এর ওপর", "in addition (formal)",
       ("The flat is cheap. Moreover, it is near my office.", "ফ্ল্যাটটা সস্তা। তাছাড়া আমার অফিসের কাছে।", "The flat is cheap, and it is also close to my office."))
L.verb("offer", "অফার", "প্রস্তাব দেওয়া, সুযোগ দেওয়া", "to say you will give something",
       ("The company offers flexible hours.", "কোম্পানিটা নমনীয় কাজের সময়ের সুযোগ দেয়।", "The company lets staff choose their hours."),
       s3="offers", ing="offering", past="offered", forms=["lets", "choose"])
L.phrase("To what extent do you agree?", "টু হোয়াট এক্সটেন্ট ডু ইউ অ্যাগ্রি", "আপনি কতটা একমত?", "How much do you agree with this?",
         ("Working from home is better. To what extent do you agree?", "বাসা থেকে কাজ ভালো। আপনি কতটা একমত?", "Working at home is better. How much do you agree with this?"),
         forms=["extent"])
L.tf("reading", "লেখক মনে করেন সব কাজই বাসা থেকে করা যায়।", "The writer thinks every job can be done from home.", False,
     "it is not suitable for every job; nursing or factory work cannot be done from home।", "it is not suitable for every job; nursing or factory work cannot be done from home.")
L.mcq("reading", "দ্বিতীয় অনুচ্ছেদের মূল ভাব কী?", "What is the main idea of the second paragraph?",
      ["Working from home saves time and money.", "Some workers feel lonely.", "Factories need workers."], 0,
      "Firstly, working from home saves time and money।", "Firstly, working from home saves time and money.")
L.mcq("reading", "লেখক কোম্পানিগুলোকে কী পরামর্শ দেন?", "What does the writer advise companies to do?",
      ["close their offices", "offer flexible plans", "pay more rent"], 1, "companies should offer flexible plans।", "companies should offer flexible plans.")

# ------------------------------------------------------------------ listening
L = U.lesson(
    "listening", "শোনা: রচনার পরিকল্পনা (শিক্ষক ও ছাত্রী)", "Listening: planning an essay (teacher and student)",
    script=[
        ("Teacher", "Before you write, spend five minutes on a plan. What's the question about?", "লেখার আগে পাঁচ মিনিট পরিকল্পনায় দাও। প্রশ্নটা কী নিয়ে?",
         "Use five minutes to plan before writing. What is the topic of the question?"),
        ("Student", "It asks if the government should spend more money on public transport or on new roads.",
         "জানতে চায় সরকারের গণপরিবহনে বেশি খরচ করা উচিত, নাকি নতুন রাস্তায়।", "It asks whether the state should spend more on buses and trains or on new roads."),
        ("Teacher", "Good. What's your opinion?", "ভালো। তোমার মত কী?", "Good. What do you think?"),
        ("Student", "I think public transport is better, because new roads soon fill with cars.", "আমার মনে হয় গণপরিবহন ভালো, কারণ নতুন রাস্তা শিগগির গাড়িতে ভরে যায়।",
         "Buses and trains are better, I think, as new roads soon have too many cars."),
        ("Teacher", "Then you need two main ideas, one for each body paragraph, and an example for each.", "তাহলে দুটো মূল ভাব লাগবে, প্রতিটা মূল অনুচ্ছেদে একটা, আর প্রতিটার একটা উদাহরণ।",
         "Then plan two main points, one per body paragraph, each with an example."),
        ("Student", "My example could be the Dhaka metro. It carries thousands of people every hour.", "আমার উদাহরণ হতে পারে ঢাকা মেট্রো। এটা প্রতি ঘণ্টায় হাজার হাজার মানুষ বহন করে।",
         "The Dhaka metro can be my example: it moves many thousands of people each hour."),
        ("Teacher", "Excellent. And keep ten minutes at the end to check your grammar and spelling.", "চমৎকার। আর শেষে ব্যাকরণ ও বানান যাচাইয়ের জন্য দশ মিনিট রাখো।",
         "Great. Also save ten minutes at the end for checking grammar and spelling."),
    ])
L.noun("plan", "প্ল্যান", "পরিকল্পনা (রচনার খসড়া)", "a short list of your ideas before you write",
       ("Make a plan before you write the essay.", "রচনা লেখার আগে একটা পরিকল্পনা করুন।", "List your ideas before you write the essay."), plural="plans",
       forms=["list"])
L.verb("carry", "ক্যারি", "বহন করা", "to take people or things from one place to another",
       ("The metro carries thousands of people.", "মেট্রো হাজার হাজার মানুষ বহন করে।", "The metro moves many thousands of people."),
       s3="carries", ing="carrying", past="carried", forms=["moves"])
L.adj("excellent", "এক্সেলেন্ট", "চমৎকার", "very good",
      ("Your plan is excellent.", "তোমার পরিকল্পনাটা চমৎকার।", "Your plan is very good."))
L.listen("শুনুন: পরিকল্পনায় কত মিনিট দেওয়া উচিত?", "Listen: how many minutes should you spend on a plan?",
         "Before you write, spend five minutes on a plan. What's the question about?", ["five minutes", "ten minutes", "fifteen minutes"], 0,
         "spend five minutes on a plan।", "spend five minutes on a plan.")
L.listen("শুনুন: ছাত্রীর মত কী?", "Listen: what is the student's opinion?",
         "I think public transport is better, because new roads soon fill with cars.", ["New roads are better.", "Public transport is better.", "Both are bad."], 1,
         "I think public transport is better।", "I think public transport is better.")
L.listen("শুনুন: শেষে দশ মিনিট কেন রাখতে হবে?", "Listen: why keep ten minutes at the end?",
         "Excellent. And keep ten minutes at the end to check your grammar and spelling.",
         ["to write a new paragraph", "to check grammar and spelling", "to read the question again"], 1, "to check your grammar and spelling।",
         "to check your grammar and spelling.")

# ------------------------------------------------------------------ writing
L = U.lesson(
    "writing", "লেখা: একটা টাস্ক ২ রচনা (প্রায় ২৫০ শব্দ)", "Writing: a Task 2 essay (about 250 words)",
    task=("প্রশ্ন (Assisto-র লেখা): 'Some people think that young people should spend less time on social media and more time on sport and "
          "family. To what extent do you agree?' প্রায় ২৫০ শব্দের রচনা লিখুন: ভূমিকা (প্যারাফ্রেজ + নিজের অবস্থান), দুটো মূল অনুচ্ছেদ (প্রতিটায় একটা মূল ভাব, ব্যাখ্যা, "
          "বাংলাদেশের একটা উদাহরণ), উপসংহার। অন্তত চারটা ভিন্ন সংযোগ শব্দ আর একটা if-বাক্য ব্যবহার করুন।",
          "Question (written by Assisto): 'Some people think that young people should spend less time on social media and more time on sport "
          "and family. To what extent do you agree?' Write an essay of about 250 words: introduction (paraphrase + your position), two body "
          "paragraphs (one main idea, explanation and an example from Bangladesh each) and a conclusion. Use at least four different linking "
          "words and one if-sentence."),
    min_words=250,
    checks=[(["i agree", "i disagree", "this essay will argue", "i believe", "in my opinion"], "নিজের অবস্থান", "Your position"),
            (["firstly", "first of all", "to begin with"], "প্রথম মূল ভাব", "A first main idea"),
            (["however", "on the other hand", "although"], "বিপরীত মত", "A contrast"),
            (["for example", "for instance", "such as"], "উদাহরণ", "An example"),
            (["to sum up", "in conclusion", "overall"], "উপসংহার", "A conclusion"),
            (["if "], "if-বাক্য", "An if-sentence")],
    model=("Nowadays many teenagers spend several hours a day on their phones. Some people argue that they should use social media less "
           "and spend more time on sport and with their families. I strongly agree with this view, although social media has some benefits.\n"
           "Firstly, too much time online is bad for young people's health. Many students in Dhaka stay awake late at night watching videos, "
           "so they feel tired in class. If they played cricket or football in the afternoon instead, they would sleep better and be "
           "healthier. In addition, sport teaches teamwork and patience.\nSecondly, family time is important for young people. In many "
           "Bangladeshi homes, grandparents live with the family and have a lot to teach. However, when everyone looks at a screen during "
           "dinner, these conversations disappear.\nOn the other hand, social media can be useful. For example, students share notes and "
           "learn about jobs online. Therefore, the answer is balance, not a total ban.\nTo sum up, I believe young people should limit their "
           "social media time, for instance to one hour a day, and use the extra time for sport and their families.",
           "আজকাল অনেক কিশোর-কিশোরী দিনে কয়েক ঘণ্টা ফোনে কাটায়। কেউ কেউ বলেন তাদের সামাজিক মাধ্যম কম ব্যবহার করে খেলাধুলা ও পরিবারের সাথে বেশি সময় কাটানো উচিত। "
           "আমি এই মতের সাথে দৃঢ়ভাবে একমত, যদিও সামাজিক মাধ্যমের কিছু সুফল আছে।\nপ্রথমত, অনলাইনে বেশি সময় তরুণদের স্বাস্থ্যের জন্য খারাপ। ঢাকার অনেক ছাত্রছাত্রী রাত জেগে "
           "ভিডিও দেখে, তাই ক্লাসে ক্লান্ত থাকে। বিকেলে ক্রিকেট বা ফুটবল খেললে তারা ভালো ঘুমাত ও বেশি সুস্থ থাকত। এছাড়া খেলাধুলা দলগত কাজ আর ধৈর্য শেখায়।\n"
           "দ্বিতীয়ত, তরুণদের জন্য পরিবারের সময় গুরুত্বপূর্ণ। বাংলাদেশের অনেক বাসায় দাদা-দাদি পরিবারের সাথে থাকেন, তাঁদের অনেক কিছু শেখানোর আছে। তবে রাতের খাবারের সময় "
           "সবাই স্ক্রিনে তাকিয়ে থাকলে এই আলাপগুলো হারিয়ে যায়।\nঅন্যদিকে, সামাজিক মাধ্যম কাজেরও হতে পারে। যেমন, ছাত্রছাত্রীরা অনলাইনে নোট শেয়ার করে আর চাকরির খবর পায়। "
           "তাই সমাধান হলো ভারসাম্য, পুরোপুরি নিষেধ নয়।\nসংক্ষেপে, আমি মনে করি তরুণদের সামাজিক মাধ্যমের সময় সীমিত করা উচিত, যেমন দিনে এক ঘণ্টা, আর বাড়তি সময় খেলাধুলা ও পরিবারকে দেওয়া উচিত।",
           "A model essay that agrees: too much screen time harms health (late nights in Dhaka) while sport builds teamwork; family time with "
           "grandparents matters; social media has uses, so balance (one hour a day) is better than a ban."),
    ai_feedback={"kind": "writing", "task": "t2"})
L.sentence("I strongly agree with this view.", "আই স্ট্রংলি অ্যাগ্রি উইথ দিস ভিউ", "আমি এই মতের সাথে দৃঢ়ভাবে একমত।", "My opinion is firmly the same as this one.",
           ("Although social media has benefits, I strongly agree with this view.", "যদিও সামাজিক মাধ্যমের সুফল আছে, আমি এই মতের সাথে দৃঢ়ভাবে একমত।",
            "Social media has good points, but my opinion is firmly the same as this one."), forms=["firmly"])
L.sentence("The answer is balance, not a total ban.", "দ্য আনসার ইজ ব্যালান্স, নট আ টোটাল ব্যান", "সমাধান হলো ভারসাম্য, পুরোপুরি নিষেধ নয়।",
           "We need a sensible amount, and not a complete stop.",
           ("Therefore, the answer is balance, not a total ban.", "তাই সমাধান হলো ভারসাম্য, পুরোপুরি নিষেধ নয়।", "So we need a sensible amount, and not a complete stop."),
           forms=["balance", "ban", "sensible", "complete"])

# ------------------------------------------------------------------ speaking
L = U.lesson(
    "speaking", "বলা: একটা বিতর্কিত বিষয়ে মত (Part 3-ধাঁচ)", "Speaking: an opinion on a debate topic (Part 3 style)",
    task=("জোরে উত্তর দিন (প্রতিটা ৩০-৪০ সেকেন্ড): Should the government spend more on public transport or on new roads? Is working from home good "
          "for society? প্রতিটা উত্তরে মত, একটা কারণ, একটা উদাহরণ, একটা বিপরীত দিক (However …) আর একটা if-বাক্য দিন।",
          "Answer aloud (30-40 seconds each): Should the government spend more on public transport or on new roads? Is working from home good "
          "for society? In each answer give your opinion, a reason, an example, the other side (However …) and an if-sentence."),
    checks=[(["i think", "in my opinion", "i believe", "i strongly"], "মত দিয়েছেন", "You gave an opinion"),
            (["because", "the main reason"], "কারণ", "A reason"),
            (["for example", "for instance"], "উদাহরণ", "An example"),
            (["however", "on the other hand", "although"], "বিপরীত দিক", "The other side"),
            (["if "], "if-বাক্য", "An if-sentence")],
    model=("In my opinion, the government should spend more on public transport, because new roads soon fill with cars. For example, the "
           "Dhaka metro carries thousands of people every hour. However, some areas still need better roads. If the city builds more metro "
           "lines, traffic will fall and the air will be cleaner. As for working from home, I think it's good for society, although some "
           "people feel lonely.",
           "আমার মতে সরকারের গণপরিবহনে বেশি খরচ করা উচিত, কারণ নতুন রাস্তা শিগগির গাড়িতে ভরে যায়। যেমন, ঢাকা মেট্রো প্রতি ঘণ্টায় হাজার হাজার মানুষ বহন করে। তবে কিছু এলাকায় এখনো "
           "ভালো রাস্তা দরকার। শহর আরও মেট্রো লাইন বানালে যানজট কমবে আর বাতাস পরিষ্কার হবে। বাসা থেকে কাজের ব্যাপারে, আমার মনে হয় এটা সমাজের জন্য ভালো, যদিও কেউ কেউ নিঃসঙ্গ বোধ করেন।",
           "A Part 3 style answer: spend on public transport (the metro carries thousands an hour), some areas still need roads, more metro "
           "lines will cut traffic; working from home is good for society despite loneliness."),
    ai_feedback={"kind": "speaking", "part": "p3"})
L.phrase("As for …", "অ্যাজ ফর", "আর … এর ব্যাপারে", "a way to move to the next topic",
         ("As for working from home, I think it's good.", "আর বাসা থেকে কাজের ব্যাপারে, আমার মনে হয় ভালো।", "About the next topic, working at home: I think it is good."))
L.sentence("If the city builds more metro lines, traffic will fall.", "ইফ দ্য সিটি বিল্ডস মোর মেট্রো লাইনস, ট্রাফিক উইল ফল",
           "শহর আরও মেট্রো লাইন বানালে যানজট কমবে।", "More metro routes will mean less traffic.",
           ("I'm sure that if the city builds more metro lines, traffic will fall.", "আমি নিশ্চিত, শহর আরও মেট্রো লাইন বানালে যানজট কমবে।",
            "I'm sure more metro routes will mean less traffic."), forms=["builds"])

# ------------------------------------------------------------------ unit test
T = U.test
T.mcq("vocab", "'drawback' মানে কী?", "What does 'drawback' mean?", ["অসুবিধা / a disadvantage", "সুফল / a benefit", "উদাহরণ / an example"], 0,
      "drawback = অসুবিধা।", "drawback = a disadvantage.")
T.mcq("vocab", "'commute' মানে কী?", "What does 'commute' mean?", ["প্রতিদিন কাজে যাতায়াত / the trip to work and back", "ছুটি / a holiday",
      "বেতন / a salary"], 0, "commute = কাজে যাতায়াত।", "commute = the trip to work and back.")
T.mcq("vocab", "কোনটা ফলাফল বোঝায়?", "Which word shows a result?", ["However", "Therefore", "Although"], 1, "Therefore = সুতরাং।", "Therefore = for this reason.")
T.gap("grammar", "বন্ধনীর ক্রিয়ার সঠিক রূপ লিখুন: (study)", "Write the right form: (study)", "If you ___ every day, you will pass.", ["study"],
      "if অংশে present simple: study।", "Present simple in the if part: study.")
T.gap("grammar", "ঠিক শব্দ লিখুন।", "Fill in the gap.", "If the government builds more schools, more children ___ learn to read.", ["will"],
      "ফলাফল অংশে will।", "will in the result part.")
T.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["Although it is cheap, but it is slow.", "Although it is cheap, it is slow.", "Although cheap, so it is slow."], 1,
      "although-এর সাথে but নয়।", "No but with although.")
T.mcq("grammar", "উপসংহার শুরু করতে কোনটা?", "Which phrase starts a conclusion?", ["Firstly,", "To sum up,", "For example,"], 1, "To sum up = সংক্ষেপে।", "To sum up.")
T.listen("শুনুন: লেখার আগে কী করতে হবে?", "Listen: what should you do before writing?", "Always make a short plan before you start writing.",
         ["check spelling", "make a short plan", "count the words"], 1, "make a short plan।", "make a short plan.")
T.listen("শুনুন: বক্তা কী মনে করেন?", "Listen: what does the speaker think?", "I disagree. In my view, new roads are not the answer.",
         ["New roads are the answer.", "New roads are not the answer.", "Roads and buses are the same."], 1, "new roads are not the answer।",
         "new roads are not the answer.")
T.listen("শুনুন: টাস্ক ২-এ কমপক্ষে কত শব্দ?", "Listen: how many words do you need in Task 2?", "For Task 2 you need at least two hundred and fifty words.",
         ["150", "200", "250"], 2, "two hundred and fifty = ২৫০।", "two hundred and fifty = 250.")
T.tf("reading", "পড়ুন: 'Moreover, the metro is cheap.' — Moreover মানে বিপরীত কথা।", "Read: 'Moreover, the metro is cheap.' — Moreover shows a contrast.", False,
     "Moreover = তাছাড়া (যোগ), বিপরীত নয়।", "Moreover adds a point; it is not a contrast.")
T.mcq("reading", "পড়ুন: 'Working from home saves time. However, some people feel lonely.' — দ্বিতীয় বাক্যটা কী?",
      "Read: 'Working from home saves time. However, some people feel lonely.' — What is the second sentence?",
      ["an example", "a drawback", "a conclusion"], 1, "However … lonely = একটা অসুবিধা।", "However … lonely = a drawback.")
T.type("writing", "ইংরেজিতে লিখুন: 'আমার মতে, গণপরিবহন ভালো।' (In my opinion …)", "Write in English: 'I think buses and trains are better.' (start with In my opinion)",
       ["In my opinion, public transport is better.", "In my opinion public transport is better.", "In my opinion, public transport is better"],
       "In my opinion, public transport is better।", "In my opinion, public transport is better.")
T.order("writing", "শব্দ সাজিয়ে বাক্য বানান।", "Put the words in order to make a sentence.",
        ["If", "it", "rains,", "we", "will", "stay", "home."], "If + present, will + মূল রূপ।", "If + present, will + base form.")

if __name__ == "__main__":
    U.save()
