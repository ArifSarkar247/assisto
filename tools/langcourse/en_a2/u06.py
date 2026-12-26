from enlib import Unit

U = Unit(6, "কাজ ও চাকরি: নিয়ম, বিজ্ঞাপন ও আবেদন", "Work and jobs: rules, adverts and applying",
         "নিজের কাজ, সময় ও দায়িত্বের কথা বলতে পারবেন; কাজের নিয়ম বোঝাতে পারবেন (have to, don't have to, must, mustn't); "
         "সহজ চাকরির বিজ্ঞাপন পড়ে বুঝতে পারবেন; ছোট আবেদন ই-মেইল লিখতে ও সাক্ষাৎকারে সহজ প্রশ্নের উত্তর দিতে পারবেন।",
         "Talk about your job, hours and duties; explain rules at work (have to, don't have to, must, mustn't); understand a simple "
         "job advert; write a short application email and answer simple questions in an interview.")

# ------------------------------------------------------------------ vocab 1: jobs and the workplace
L = U.lesson("vocab", "শব্দ: কর্মস্থল ও চাকরি", "Words: the workplace and jobs",
             intro=("চাকরির বিজ্ঞাপন ও অফিসে এই শব্দগুলো খুব দরকারি: salary (বেতন), colleague (সহকর্মী), shift (পালা), experience (অভিজ্ঞতা)।",
                    "These words are very useful in job adverts and at work: salary, colleague, shift, experience."))
L.noun("salary", "স্যালারি", "বেতন", "the money you get for your job every month",
       ("My salary is 25,000 taka a month.", "আমার বেতন মাসে ২৫,০০০ টাকা।", "I get 25,000 taka for my job every month."), plural="salaries")
L.noun("colleague", "কলিগ", "সহকর্মী", "a person who works with you",
       ("My colleagues are very friendly.", "আমার সহকর্মীরা খুব বন্ধুসুলভ।", "The people I work with are very kind."), plural="colleagues")
L.noun("manager", "ম্যানেজার", "ব্যবস্থাপক, ম্যানেজার", "a person who is in charge of workers or a shop",
       ("The manager checks our work every day.", "ম্যানেজার প্রতিদিন আমাদের কাজ দেখেন।", "The person in charge looks at our work daily."),
       plural="managers")
L.noun("customer", "কাস্টমার", "গ্রাহক, ক্রেতা", "a person who buys something from a shop or a company",
       ("The shop had a lot of customers on Friday.", "শুক্রবার দোকানে অনেক ক্রেতা ছিল।", "Many people bought things at the shop on Friday."),
       plural="customers")
L.noun("shift", "শিফট", "পালা, শিফট (কাজের সময়)", "a fixed period of work, for example at night",
       ("This week I work the night shift.", "এই সপ্তাহে আমি রাতের শিফটে কাজ করি।", "My work hours this week are at night."), plural="shifts")
L.noun("experience", "এক্সপেরিয়েন্স", "অভিজ্ঞতা", "the knowledge you get from doing a job for some time",
       ("She has three years of experience.", "তার তিন বছরের অভিজ্ঞতা আছে।", "She has done this work for three years."), plural="-")
L.noun("interview", "ইন্টারভিউ", "সাক্ষাৎকার, ইন্টারভিউ", "a meeting where a company asks you questions for a job",
       ("I have a job interview on Sunday.", "রবিবার আমার একটা চাকরির ইন্টারভিউ আছে।", "A company is going to ask me questions on Sunday."),
       plural="interviews")
L.verb("apply", "অ্যাপ্লাই", "আবেদন করা", "to ask in writing for a job or a place",
       ("I applied for a job in a bank.", "আমি একটা ব্যাংকে চাকরির জন্য আবেদন করেছিলাম।", "I wrote to a bank to ask for work."),
       s3="applies", ing="applying", past="applied")
L.verb("earn", "আর্ন", "আয় করা, উপার্জন করা", "to get money for your work",
       ("He earns more money now.", "সে এখন বেশি আয় করে।", "He gets a higher salary now."), s3="earns", ing="earning", past="earned")
L.noun("advert", "অ্যাডভার্ট", "বিজ্ঞাপন", "a notice in a newspaper or online that tells people about a job or a thing to buy",
       ("I saw a job advert in the newspaper.", "আমি পত্রিকায় একটা চাকরির বিজ্ঞাপন দেখেছিলাম।", "There was a notice about a job in the newspaper."),
       plural="adverts")
L.noun("newspaper", "নিউজপেপার", "খবরের কাগজ, পত্রিকা", "printed pages with the news of the day",
       ("My father reads the newspaper every morning.", "বাবা প্রতিদিন সকালে পত্রিকা পড়েন।", "Each morning my father reads the printed news."),
       plural="newspapers")
L.noun("CV", "সিভি", "সিভি, জীবনবৃত্তান্ত", "a short list of your education, jobs and skills",
       ("Please send your CV by email.", "দয়া করে ই-মেইলে আপনার সিভি পাঠান।", "Please email the list of your education and jobs."),
       plural="CVs")
L.noun("skill", "স্কিল", "দক্ষতা", "something you can do well because you learnt it",
       ("You need computer skills for this job.", "এই চাকরির জন্য কম্পিউটারের দক্ষতা দরকার।",
        "You need to use a computer well for this job."), plural="skills")
L.adj("full-time", "ফুল-টাইম", "পূর্ণকালীন (পুরো সময়ের)", "working all the normal hours of a week",
      ("It is a full-time job, six days a week.", "এটা পূর্ণকালীন চাকরি, সপ্তাহে ছয় দিন।", "You work all the normal hours, six days a week."))
L.adj("part-time", "পার্ট-টাইম", "খণ্ডকালীন", "working only some hours of the day or the week",
      ("Many students have part-time jobs.", "অনেক ছাত্রছাত্রী খণ্ডকালীন কাজ করে।", "Lots of students work only some hours a week."))

# ------------------------------------------------------------------ vocab 2: rules and safety
L = U.lesson("vocab", "শব্দ: নিয়ম ও নিরাপত্তা", "Words: rules and safety",
             intro=("কারখানা ও অফিসে নিয়ম থাকে। নোটিশে লেখা থাকে: must (করতেই হবে), mustn't (করা যাবে না), no smoking (ধূমপান নিষেধ)।",
                    "Factories and offices have rules. Notices say: must, mustn't, no smoking."))
L.noun("rule", "রুল", "নিয়ম", "something that says what you must do",
       ("Please read the rules.", "দয়া করে নিয়মগুলো পড়ুন।", "Please look at the list of what to do."), plural="rules")
L.noun("helmet", "হেলমেট", "হেলমেট", "a hard hat that keeps your head safe",
       ("You must wear a helmet on a motorbike.", "মোটরসাইকেলে হেলমেট পরতেই হবে।", "On a motorbike you need a hard hat."), plural="helmets")
L.adj("safe", "সেফ", "নিরাপদ", "free from danger",
      ("This building is safe.", "এই ভবনটা নিরাপদ।", "Everyone is free from danger in this building."))
L.noun("ID card", "আইডি কার্ড", "পরিচয়পত্র", "a card with your name and photo that shows who you are",
       ("Show your ID card at the gate.", "গেটে পরিচয়পত্র দেখান।", "Give the card with your photo to the guard at the gate."),
       plural="ID cards")
L.noun("gate", "গেট", "ফটক, গেট", "a door in a wall or a fence",
       ("We meet at the factory gate at seven.", "আমরা সাতটায় কারখানার গেটে দেখা করি।", "At seven we come together at the way into the factory."), plural="gates")
L.phrase("on time", "অন টাইম", "ঠিক সময়ে, সময়মতো", "at the right time",
         ("Please come to work on time.", "দয়া করে সময়মতো কাজে আসুন।", "Please arrive at your job at the right time."))
L.noun("day off", "ডে অফ", "ছুটির দিন", "a day when you stay away from work",
       ("Friday is my day off.", "শুক্রবার আমার ছুটির দিন।", "I stay away from work on Friday."), plural="days off")
L.noun("training", "ট্রেনিং", "প্রশিক্ষণ", "lessons that teach you how to do a job",
       ("New workers get two weeks of training.", "নতুন কর্মীরা দুই সপ্তাহ প্রশিক্ষণ পায়।", "New workers have lessons for two weeks."),
       plural="-")
L.verb("smoke", "স্মোক", "ধূমপান করা", "to breathe in smoke from a cigarette",
       ("You mustn't smoke in the factory.", "কারখানায় ধূমপান করা যাবে না।", "Cigarettes are not allowed in the factory."),
       s3="smokes", ing="smoking", past="smoked")
L.verb("allow", "অ্যালাউ", "অনুমতি দেওয়া", "to let someone do something",
       ("Phones are not allowed in the meeting.", "মিটিংয়ে ফোন চলবে না।", "You cannot use phones in the meeting."),
       s3="allows", ing="allowing", past="allowed")
L.noun("contract", "কন্ট্রাক্ট", "চুক্তিপত্র", "a paper you sign that says the rules of your job",
       ("Read the contract before you sign it.", "সই করার আগে চুক্তিপত্রটা পড়ুন।", "Check every line of the job paper before you sign."),
       plural="contracts")
L.verb("wear a mask", "ওয়্যার আ মাস্ক", "মাস্ক পরা", "to cover your nose and mouth",
       ("In the hospital you have to wear a mask.", "হাসপাতালে মাস্ক পরতে হয়।", "In the hospital you must cover your nose and mouth."),
       s3="wears a mask", ing="wearing a mask", past="wore a mask", forms=["mask", "masks"])
L.adj("necessary", "নেসেসারি", "প্রয়োজনীয়, দরকারি", "needed; you must have or do it",
      ("Is a uniform necessary?", "ইউনিফর্ম কি দরকারি?", "Do we need a uniform?"))

# ------------------------------------------------------------------ phrases
L = U.lesson("phrases", "বাক্যাংশ: কাজ নিয়ে কথা", "Phrases: talking about work")
L.phrase("Which company do you work for?", "হুইচ কোম্পানি ডু ইউ ওয়ার্ক ফর", "আপনি কোন কোম্পানিতে কাজ করেন?", "What is the name of your employer?",
         ("Nice to meet you. Which company do you work for?", "আপনার সাথে পরিচিত হয়ে ভালো লাগল। আপনি কোন কোম্পানিতে কাজ করেন?",
          "Nice to meet you. What is the name of your employer?"))
L.phrase("I work for a bank.", "আই ওয়ার্ক ফর আ ব্যাংক", "আমি একটা ব্যাংকে চাকরি করি।", "A bank is my employer.",
         ("I work for a bank in Motijheel.", "আমি মতিঝিলের একটা ব্যাংকে চাকরি করি।", "A bank in Motijheel is my employer."))
L.phrase("I'm in charge of …", "আইম ইন চার্জ অফ", "আমি … দায়িত্বে আছি", "I manage …; it is my duty",
         ("I'm in charge of ten workers.", "আমি দশজন কর্মীর দায়িত্বে আছি।", "I manage ten workers."))
L.phrase("I have to start at eight.", "আই হ্যাভ টু স্টার্ট অ্যাট এইট", "আমাকে আটটায় কাজ শুরু করতে হয়।", "My job begins at eight; it is a rule.",
         ("I have to start at eight, so I get up at six.", "আমাকে আটটায় কাজ শুরু করতে হয়, তাই ছয়টায় উঠি।",
          "My job begins at eight, so I wake up at six."))
L.phrase("You don't have to …", "ইউ ডোন্ট হ্যাভ টু", "আপনাকে … করতে হবে না (দরকার নেই)", "it is not necessary to …",
         ("You don't have to wear a uniform.", "আপনাকে ইউনিফর্ম পরতে হবে না।", "A uniform is not necessary."))
L.phrase("You mustn't …", "ইউ মাস্ন্ট", "আপনি … করতে পারবেন না (নিষেধ)", "it is not allowed to …",
         ("You mustn't use your phone at work.", "কাজের সময় ফোন ব্যবহার করা যাবে না।", "Using your phone at work is not allowed."))
L.phrase("I'd like to apply for the job.", "আইড লাইক টু অ্যাপ্লাই ফর দ্য জব", "আমি চাকরিটার জন্য আবেদন করতে চাই।", "I want to ask for this work.",
         ("I saw your advert. I'd like to apply for the job.", "আপনাদের বিজ্ঞাপন দেখেছি। আমি চাকরিটার জন্য আবেদন করতে চাই।",
          "Your advert was in front of me. I want to ask for this work."))
L.phrase("When can you start?", "হোয়েন ক্যান ইউ স্টার্ট", "আপনি কবে থেকে শুরু করতে পারবেন?", "From which day can you begin work?",
         ("We like your CV. When can you start?", "আপনার সিভি আমাদের পছন্দ হয়েছে। কবে থেকে শুরু করতে পারবেন?",
          "Your CV is good. From which day can you begin work?"))

# ------------------------------------------------------------------ sentences
L = U.lesson("sentences", "বাক্য: কাজের নিয়ম ও দায়িত্ব", "Sentences: rules and duties at work")
L.sentence("We have to wear a uniform.", "উই হ্যাভ টু ওয়্যার আ ইউনিফর্ম", "আমাদের ইউনিফর্ম পরতে হয়।",
           "A uniform is a rule for us.",
           ("In the factory we have to wear a uniform.", "কারখানায় আমাদের ইউনিফর্ম পরতে হয়।", "In the factory a uniform is a rule for us."))
L.sentence("She has to work on Saturdays.", "শি হ্যাজ টু ওয়ার্ক অন স্যাটারডেজ", "তাকে শনিবারেও কাজ করতে হয়।",
           "Saturday is a work day for her; it is a rule.",
           ("She has to work on Saturdays, but Friday is free.", "তাকে শনিবারেও কাজ করতে হয়, কিন্তু শুক্রবার ছুটি।",
            "Saturday is a work day for her, but Friday is free."))
L.sentence("He doesn't have to come on Friday.", "হি ডাজন্ট হ্যাভ টু কাম অন ফ্রাইডে", "তাকে শুক্রবার আসতে হয় না।",
           "Coming to work on Friday is not necessary for him.",
           ("He doesn't have to come on Friday, because it is his day off.", "তাকে শুক্রবার আসতে হয় না, কারণ সেটা তার ছুটির দিন।",
            "Coming on Friday is not necessary for him, because it is his day off."))
L.sentence("You must show your ID card.", "ইউ মাস্ট শো ইওর আইডি কার্ড", "আপনাকে অবশ্যই পরিচয়পত্র দেখাতে হবে।",
           "It is a strong rule: everyone shows the card with their photo.",
           ("At the gate you must show your ID card.", "গেটে আপনাকে অবশ্যই পরিচয়পত্র দেখাতে হবে।",
            "At the gate it is a strong rule: everyone shows the card with their photo."))
L.sentence("You mustn't smoke here.", "ইউ মাস্ন্ট স্মোক হিয়ার", "এখানে ধূমপান করা নিষেধ।", "Cigarettes are not allowed in this place.",
           ("This is a hospital. You mustn't smoke here.", "এটা হাসপাতাল। এখানে ধূমপান নিষেধ।", "This is a hospital. Cigarettes are not allowed in this place."))
L.sentence("Do you have to work at night?", "ডু ইউ হ্যাভ টু ওয়ার্ক অ্যাট নাইট", "আপনাকে কি রাতে কাজ করতে হয়?", "Is night work a rule for you?",
           ("Do you have to work at night in the hospital?", "হাসপাতালে আপনাকে কি রাতে কাজ করতে হয়?", "Is night work a rule for you in the hospital?"))

# ------------------------------------------------------------------ grammar
L = U.lesson(
    "grammar", "ব্যাকরণ: have to, don't have to, must, mustn't", "Grammar: have to, don't have to, must, mustn't",
    explain=(
        "১) কাজের নিয়ম বা দরকার: have to / has to + মূল রূপ। I have to start at eight. She has to wear a uniform। "
        "he/she/it-এর সাথে has to।\n"
        "২) দরকার নেই (করলেও চলে, না করলেও চলে): don't have to / doesn't have to। You don't have to wear a tie।\n"
        "৩) must = খুব জোরালো নিয়ম বা নিজের মনে করা দরকার: You must show your ID card। must-এর পরে to নেই, -s নেই।\n"
        "৪) mustn't = নিষেধ, করা যাবে না: You mustn't smoke here।\n"
        "৫) সবচেয়ে বড় ভুল: don't have to ≠ mustn't! 'You don't have to come' = আসার দরকার নেই (চাইলে আসতে পারেন); "
        "'You mustn't come' = আসা নিষেধ।\n"
        "৬) প্রশ্ন ও অতীত: Do you have to …? Does she have to …? অতীতে had to: Yesterday I had to work late।",
        "1) Rules and needs at work: have to / has to + base form. I have to start at eight. She has to wear a uniform. "
        "Use has to with he/she/it.\n"
        "2) Not necessary (you can do it or not): don't have to / doesn't have to. You don't have to wear a tie.\n"
        "3) must = a very strong rule or your own strong feeling: You must show your ID card. No to and no -s after must.\n"
        "4) mustn't = it is not allowed: You mustn't smoke here.\n"
        "5) The biggest mistake: don't have to is not mustn't! 'You don't have to come' = it is not necessary (you can come if you "
        "like); 'You mustn't come' = coming is not allowed.\n"
        "6) Questions and past: Do you have to …? Does she have to …? Past: had to — Yesterday I had to work late."),
    table=[["necessary", "have to / has to · must", "I have to start at eight. You must show your ID."],
           ["not necessary", "don't / doesn't have to", "You don't have to wear a tie."],
           ["not allowed", "mustn't", "You mustn't smoke here."]])
L.phrase("I have to · she has to", "আই হ্যাভ টু · শি হ্যাজ টু", "করতে হয় (নিয়ম/দরকার); he/she-র সাথে has to",
         "it is necessary: have to, or has to after he and she",
         ("My brother has to get up at five.", "আমার ভাইকে পাঁচটায় উঠতে হয়।", "My brother must wake up at five."))
L.phrase("you don't have to", "ইউ ডোন্ট হ্যাভ টু", "করার দরকার নেই (চাইলে করতে পারেন)", "it is not necessary",
         ("You don't have to pay. It's free.", "টাকা দিতে হবে না। এটা ফ্রি।", "Paying is not necessary. It costs nothing."))
L.phrase("you must · you mustn't", "ইউ মাস্ট · ইউ মাস্ন্ট", "অবশ্যই করতে হবে · করা যাবে না (নিষেধ)", "a strong rule, and something not allowed",
         ("You must stop at a red light. You mustn't cross.", "লাল বাতিতে অবশ্যই থামতে হবে। পার হওয়া যাবে না।",
          "Stopping at a red light is a rule. Crossing is not allowed."))
L.phrase("I had to", "আই হ্যাড টু", "আমাকে করতে হয়েছিল (have to-এর অতীত)", "the past of have to",
         ("Yesterday I had to work late.", "গতকাল আমাকে দেরি পর্যন্ত কাজ করতে হয়েছিল।", "The day before today my job went on until late."))
L.gap("grammar", "have to বা has to লিখুন।", "Write have to or has to.", "My sister ___ work on Saturdays.", ["has to"],
      "my sister = she → has to।", "my sister = she → has to.")
L.mcq("grammar", "'আপনাকে টাকা দিতে হবে না, এটা ফ্রি' — কোনটা?", "'It's free; paying is not necessary.' Which one?",
      ["You mustn't pay.", "You don't have to pay.", "You must pay."], 1,
      "দরকার নেই = don't have to। mustn't মানে নিষেধ।", "Not necessary = don't have to. mustn't means not allowed.")
L.mcq("grammar", "'এখানে ধূমপান নিষেধ' — কোনটা?", "'Smoking is not allowed here.' Which one?",
      ["You don't have to smoke here.", "You mustn't smoke here.", "You have to smoke here."], 1,
      "নিষেধ = mustn't।", "Not allowed = mustn't.")
L.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["He must to wear a helmet.", "He musts wear a helmet.", "He must wear a helmet."], 2,
      "must + মূল রূপ, to বা -s নয়।", "must + base form, no to, no -s.")

# ------------------------------------------------------------------ reading
L = U.lesson(
    "reading", "পড়া: চাকরির বিজ্ঞাপন — ডেলিভারি রাইডার", "Reading: a job advert — delivery rider",
    text=("JOB: DELIVERY RIDER (Dhaka)\nFastBox, a home delivery company, needs ten riders for Mirpur, Uttara and Dhanmondi.\n"
          "What you have to do: pick up parcels from our office and deliver them to customers' homes. You have to collect cash "
          "or check the payment.\nWhat we need: you must have a motorbike and a driving licence. You must be 20 to 40 years "
          "old. You don't have to have experience; we give one week of free training.\nRules: you must wear a helmet at all "
          "times. You mustn't use your phone while you ride.\nPay: 18,000 taka a month + 20 taka for every delivery. Shifts: "
          "8 am to 4 pm or 2 pm to 10 pm. One day off every week.\nApply: send your CV by 15 March.",
          "চাকরি: ডেলিভারি রাইডার (ঢাকা)\nহোম ডেলিভারি কোম্পানি FastBox-এর মিরপুর, উত্তরা ও ধানমন্ডির জন্য দশজন রাইডার দরকার।\n"
          "কী করতে হবে: আমাদের অফিস থেকে পার্সেল নিয়ে গ্রাহকের বাসায় পৌঁছে দেওয়া। নগদ টাকা নিতে হবে বা পেমেন্ট যাচাই করতে হবে।\n"
          "কী লাগবে: মোটরসাইকেল আর ড্রাইভিং লাইসেন্স থাকতেই হবে। বয়স ২০ থেকে ৪০ হতে হবে। অভিজ্ঞতা লাগবে না; আমরা এক সপ্তাহ ফ্রি প্রশিক্ষণ দিই।\n"
          "নিয়ম: সবসময় হেলমেট পরতেই হবে। চালানোর সময় ফোন ব্যবহার করা যাবে না।\n"
          "বেতন: মাসে ১৮,০০০ টাকা + প্রতি ডেলিভারিতে ২০ টাকা। শিফট: সকাল ৮টা থেকে বিকেল ৪টা অথবা দুপুর ২টা থেকে রাত ১০টা। সপ্তাহে এক দিন ছুটি।\n"
          "আবেদন: ১৫ মার্চের মধ্যে সিভি পাঠান।",
          "A delivery company needs ten riders in Dhaka. Riders must have a motorbike and a licence and be 20 to 40; experience is "
          "not needed (free training). Helmets always, no phone while riding. Pay: 18,000 taka a month plus 20 taka per delivery; "
          "two shifts; one day off a week; apply by 15 March."))
L.noun("parcel", "পার্সেল", "পার্সেল, মোড়ক", "a thing in a box or a bag that you send by post or delivery",
       ("A parcel came for you today.", "আজ তোমার জন্য একটা পার্সেল এসেছে।", "A box was delivered for you today."), plural="parcels")
L.verb("deliver", "ডেলিভার", "পৌঁছে দেওয়া", "to take things to a person's home or office",
       ("They deliver food to our office.", "তারা আমাদের অফিসে খাবার পৌঁছে দেয়।", "They bring meals to our office."),
       s3="delivers", ing="delivering", past="delivered")
L.noun("driving licence", "ড্রাইভিং লাইসেন্স", "ড্রাইভিং লাইসেন্স", "a card that shows you can drive by law",
       ("You must have a driving licence to ride a motorbike.", "মোটরসাইকেল চালাতে ড্রাইভিং লাইসেন্স থাকতেই হবে।",
        "By law you need this card to ride a motorbike."), plural="driving licences")
L.noun("motorbike", "মোটরবাইক", "মোটরসাইকেল", "a bicycle with an engine",
       ("My cousin rides a motorbike to work.", "আমার কাজিন মোটরসাইকেলে কাজে যায়।", "My cousin goes to work on a bike with an engine."),
       plural="motorbikes")
L.tf("reading", "এই চাকরিতে অভিজ্ঞতা থাকতেই হবে।", "You must have experience for this job.", False,
     "You don't have to have experience — অভিজ্ঞতা লাগবে না; প্রশিক্ষণ দেওয়া হয়।", "You don't have to have experience — training is given.")
L.mcq("reading", "চালানোর সময় কী করা নিষেধ?", "What is not allowed while you ride?", ["wearing a helmet", "using your phone", "collecting cash"], 1,
      "You mustn't use your phone while you ride।", "You mustn't use your phone while you ride.")
L.mcq("reading", "প্রতি ডেলিভারিতে রাইডার বাড়তি কত পায়?", "How much extra does a rider get for every delivery?",
      ["18 taka", "20 taka", "40 taka"], 1, "+ 20 taka for every delivery।", "+ 20 taka for every delivery.")

# ------------------------------------------------------------------ listening
L = U.lesson(
    "listening", "শোনা: একটা চাকরির ইন্টারভিউ", "Listening: a job interview",
    script=[
        ("A", "Good morning, Ms Akter. Please sit down. Why do you want this job?", "শুভ সকাল, মিস আক্তার। বসুন। আপনি এই চাকরিটা কেন চান?",
         "Good morning, Ms Akter. Take a seat. What is your reason for wanting this job?"),
        ("B", "I like working with customers, and I have two years of experience in a shop.",
         "আমি গ্রাহকদের সাথে কাজ করতে পছন্দ করি, আর একটা দোকানে আমার দুই বছরের অভিজ্ঞতা আছে।",
         "I enjoy helping people who buy things, and I worked in a shop for two years."),
        ("A", "Good. In this job you have to work in shifts, sometimes until ten at night. Is that OK?",
         "ভালো। এই চাকরিতে শিফটে কাজ করতে হয়, মাঝে মাঝে রাত দশটা পর্যন্ত। আপনার কি সমস্যা হবে?",
         "Good. This job has fixed work periods, sometimes until 10 pm. Is that fine for you?"),
        ("B", "Yes, that's fine. Do I have to wear a uniform?", "জি, ঠিক আছে। আমাকে কি ইউনিফর্ম পরতে হবে?", "Yes, no problem. Is a uniform a rule?"),
        ("A", "Yes, you do. We give you two shirts. You don't have to buy them.", "জি, হবে। আমরা দুটো শার্ট দিই। আপনাকে কিনতে হবে না।",
         "Yes, it is. We give you two shirts. Buying them is not necessary."),
        ("B", "Great. When can I start?", "দারুণ। আমি কবে থেকে শুরু করতে পারব?", "Good. From which day can I begin?"),
        ("A", "Next Sunday, the first of June.", "আগামী রবিবার, ১ জুন।", "On Sunday next week, 1 June."),
    ])
L.phrase("Thank you for coming.", "থ্যাংক ইউ ফর কামিং", "আসার জন্য ধন্যবাদ।", "It is kind of you to be here.",
         ("Good morning, Ms Akter. Thank you for coming.", "শুভ সকাল, মিস আক্তার। আসার জন্য ধন্যবাদ।", "Good morning, Ms Akter. It is kind of you to be here."))
L.phrase("Is that OK?", "ইজ দ্যাট ওকে", "এতে কি আপনার সমস্যা নেই?", "Is that fine for you?",
         ("We start at seven. Is that OK?", "আমরা সাতটায় শুরু করি। এতে সমস্যা নেই তো?", "Work begins at seven. Is that fine for you?"))
L.phrase("Why do you want this job?", "হোয়াই ডু ইউ ওয়ান্ট দিস জব", "আপনি এই চাকরিটা কেন চান?", "What is your reason for wanting this work?",
         ("Tell me, why do you want this job?", "বলুন তো, আপনি এই চাকরিটা কেন চান?", "Tell me, what is your reason for wanting this work?"))
L.listen("শুনুন: মিস আক্তারের কত বছরের অভিজ্ঞতা?", "Listen: how many years of experience does Ms Akter have?",
         "I like working with customers, and I have two years of experience in a shop.", ["one year", "two years", "ten years"], 1,
         "two years of experience — দুই বছর।", "two years of experience.")
L.listen("শুনুন: ইউনিফর্মের শার্ট কি কিনতে হবে?", "Listen: does she have to buy the uniform shirts?",
         "Yes, you do. We give you two shirts. You don't have to buy them.", ["Yes, she has to.", "No, she doesn't have to.", "She must buy one."], 1,
         "You don't have to buy them — কিনতে হবে না, কোম্পানি দেয়।", "You don't have to buy them — the company gives them.")
L.listen("শুনুন: সে কবে শুরু করবে?", "Listen: when is she going to start?", "Next Sunday, the first of June.",
         ["Sunday, 1 June", "Monday, 1 June", "Sunday, 1 July"], 0, "Next Sunday, the first of June — রবিবার, ১ জুন।",
         "Next Sunday, the first of June.")

# ------------------------------------------------------------------ writing
L = U.lesson(
    "writing", "লেখা: চাকরির আবেদন ই-মেইল", "Writing: an email to apply for a job",
    task=("উপরের ডেলিভারি রাইডারের বিজ্ঞাপন (অথবা আপনার পছন্দের চাকরি) দেখে আবেদন ই-মেইল লিখুন (প্রায় ৬০ শব্দ): কোন চাকরি চান, "
          "নিজের পরিচয়, অভিজ্ঞতা ও দক্ষতা, কোন শিফটে কাজ করতে পারবেন, কবে থেকে শুরু করতে পারবেন, আর সিভি সংযুক্ত — এই কথা।",
          "Write an email to apply for the delivery rider job above (or a job you like), about 60 words: which job, who you are, "
          "your experience and skills, which shift you can work, when you can start, and that your CV is attached."),
    min_words=60,
    checks=[(["dear", "hello"], "সম্বোধন", "Greeting"),
            (["apply for", "applying for", "i would like the job", "i'd like the job"], "কোন চাকরি চান", "Which job"),
            (["experience", "i worked", "i have worked", "skills"], "অভিজ্ঞতা বা দক্ষতা", "Experience or skills"),
            (["start", "available"], "কবে শুরু করতে পারবেন", "When you can start"),
            (["cv", "attached", "attach"], "সিভির কথা", "Mentions the CV")],
    model=("Dear Sir or Madam,\nI would like to apply for the job of delivery rider in Mirpur. My name is Rubel Hossain and "
           "I am 24 years old. I have a motorbike and a driving licence. I worked for a food delivery company for one year, so I "
           "know the roads of Mirpur very well. I can work the morning shift. I can start on 1 April. My CV is attached.\n"
           "Yours faithfully,\nRubel Hossain",
           "জনাব/জনাবা,\nআমি মিরপুরে ডেলিভারি রাইডারের চাকরির জন্য আবেদন করতে চাই। আমার নাম রুবেল হোসেন, বয়স ২৪ বছর। আমার মোটরসাইকেল আর "
           "ড্রাইভিং লাইসেন্স আছে। আমি এক বছর একটা খাবার ডেলিভারি কোম্পানিতে কাজ করেছি, তাই মিরপুরের রাস্তা খুব ভালো চিনি। আমি সকালের শিফটে "
           "কাজ করতে পারব। ১ এপ্রিল থেকে শুরু করতে পারব। আমার সিভি সংযুক্ত করা হলো।\nবিনীত,\nরুবেল হোসেন",
           "Rubel, 24, applies to be a delivery rider in Mirpur: he has a motorbike and a licence, one year of delivery experience, "
           "can work mornings, can start on 1 April and attaches his CV."))
L.phrase("Dear Sir or Madam,", "ডিয়ার স্যার অর ম্যাডাম", "জনাব/জনাবা, (নাম না জানলে আনুষ্ঠানিক সম্বোধন)",
         "a formal way to start a letter when the name is unknown to you",
         ("Dear Sir or Madam, I would like to apply for the job.", "জনাব/জনাবা, আমি চাকরিটার জন্য আবেদন করতে চাই।",
          "To the person reading this: I want to ask for the job."))
L.sentence("My CV is attached.", "মাই সিভি ইজ অ্যাটাচড", "আমার সিভি সংযুক্ত করা হলো।", "You can find my CV with this email.",
           ("Thank you for reading. My CV is attached.", "পড়ার জন্য ধন্যবাদ। আমার সিভি সংযুক্ত করা হলো।",
            "Thanks for reading. You can find my CV with this email."))

# ------------------------------------------------------------------ speaking
L = U.lesson(
    "speaking", "বলা: আমার কাজ ও কাজের নিয়ম", "Speaking: my job and the rules at work",
    task=("জোরে বলুন: আপনি কী কাজ করেন (বা করতে চান), কোথায়, কখন শুরু ও শেষ; কাজের দুটো নিয়ম (have to / must), একটা জিনিস যা করতে "
          "হয় না (don't have to), আর একটা নিষেধ (mustn't)।",
          "Say aloud: what job you do (or want to do), where, when you start and finish; two rules at work (have to / must), one "
          "thing you don't have to do (don't have to) and one thing that is not allowed (mustn't)."),
    checks=[(["i work", "i am a", "i'm a", "i want to be"], "পেশা বলেছেন", "You said your job"),
            (["start", "finish", "o'clock"], "সময় বলেছেন", "You said the hours"),
            (["have to", "has to", "must "], "নিয়ম (have to/must)", "A rule (have to/must)"),
            (["don't have to", "doesn't have to"], "দরকার নেই (don't have to)", "Not necessary (don't have to)"),
            (["mustn't", "must not"], "নিষেধ (mustn't)", "Not allowed (mustn't)")],
    model=("I'm a nurse. I work in a hospital in Mohakhali. I start at eight and I finish at four. I have to wear a uniform and "
           "I must wash my hands very often. I don't have to work on Fridays. We mustn't use our phones near the patients.",
           "আমি একজন নার্স। মহাখালীর একটা হাসপাতালে কাজ করি। আটটায় শুরু করি, চারটায় শেষ করি। আমাকে ইউনিফর্ম পরতে হয় আর খুব ঘন ঘন হাত ধুতে হয়। "
           "শুক্রবার কাজ করতে হয় না। রোগীদের কাছে আমাদের ফোন ব্যবহার করা নিষেধ।",
           "A nurse in Mohakhali works eight to four, must wear a uniform and wash her hands often, does not work on Fridays and "
           "cannot use her phone near patients."))
L.sentence("I start at eight and finish at four.", "আই স্টার্ট অ্যাট এইট অ্যান্ড ফিনিশ অ্যাট ফোর", "আমি আটটায় শুরু করে চারটায় শেষ করি।",
           "My work hours are from eight until four.",
           ("At the hospital I start at eight and finish at four.", "হাসপাতালে আমি আটটায় শুরু করে চারটায় শেষ করি।",
            "At the hospital my work hours are from eight until four."))
L.sentence("We mustn't use our phones near the patients.", "উই মাস্ন্ট ইউজ আওয়ার ফোনস নিয়ার দ্য পেশেন্টস",
           "রোগীদের কাছে আমাদের ফোন ব্যবহার করা নিষেধ।", "Phones are not allowed close to the sick people.",
           ("It is a rule: we mustn't use our phones near the patients.", "এটা নিয়ম: রোগীদের কাছে আমাদের ফোন ব্যবহার করা নিষেধ।",
            "It is a rule: phones are not allowed close to the sick people."))

# ------------------------------------------------------------------ unit test
T = U.test
T.mcq("vocab", "'salary' মানে কী?", "What does 'salary' mean?", ["বেতন / money for your job", "ছুটি / a day off", "সহকর্মী / a colleague"], 0,
      "salary = বেতন।", "salary = money for your job.")
T.mcq("vocab", "যে মানুষ আপনার সাথে কাজ করে সে আপনার …", "A person who works with you is your …", ["customer", "colleague", "manager"], 1,
      "colleague = সহকর্মী।", "colleague = a person who works with you.")
T.mcq("vocab", "'apply for a job' মানে কী?", "What does 'apply for a job' mean?", ["চাকরি ছেড়ে দেওয়া / leave a job",
      "চাকরির জন্য আবেদন করা / ask for a job in writing", "চাকরিতে বেতন বাড়ানো / earn more"], 1,
      "apply = আবেদন করা।", "apply = ask in writing.")
T.gap("grammar", "have to বা has to লিখুন।", "Write have to or has to.", "Doctors often ___ work at night.", ["have to"],
      "doctors = they → have to।", "doctors = they → have to.")
T.gap("grammar", "শূন্যস্থানে ঠিক শব্দ লিখুন।", "Fill in the gap.", "You ___ smoke in the hospital. It's not allowed.", ["mustn't", "must not"],
      "নিষেধ = mustn't।", "Not allowed = mustn't.")
T.mcq("grammar", "'টাই পরার দরকার নেই' — কোনটা?", "'A tie is not necessary.' Which one?", ["You mustn't wear a tie.", "You don't have to wear a tie.",
      "You have to wear a tie."], 1, "দরকার নেই = don't have to।", "Not necessary = don't have to.")
T.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["She have to start at nine.", "She has to start at nine.", "She has to starts at nine."], 1,
      "she → has to + মূল রূপ।", "she → has to + base form.")
T.listen("শুনুন: সে কোন শিফটে কাজ করে?", "Listen: which shift does he work?", "This month I work the night shift, from ten to six.",
         ["the morning shift", "the night shift", "the day shift"], 1, "the night shift — রাতের শিফট।", "the night shift.")
T.listen("শুনুন: চাকরিতে কী করতে হয় না?", "Listen: what doesn't she have to do?", "I have to answer the phone, but I don't have to work on Fridays.",
         ["answer the phone", "work on Fridays", "wear a uniform"], 1, "I don't have to work on Fridays।", "I don't have to work on Fridays.")
T.listen("শুনুন: বেতন কত?", "Listen: what is the salary?", "The salary is twenty-two thousand taka a month.",
         ["12,000 taka", "22,000 taka", "20,000 taka"], 1, "twenty-two thousand = ২২,০০০।", "twenty-two thousand = 22,000.")
T.tf("reading", "পড়ুন: 'NO PHONES IN THE FACTORY. Leave your phone at the gate.' — কারখানায় ফোন নেওয়া যায়।",
     "Read: 'NO PHONES IN THE FACTORY. Leave your phone at the gate.' — You can take your phone into the factory.", False,
     "NO PHONES IN THE FACTORY — ফোন নিষেধ।", "NO PHONES IN THE FACTORY — phones are not allowed.")
T.mcq("reading", "পড়ুন: 'Part-time job: 4 hours a day, Saturday to Wednesday.' — দিনে কত ঘণ্টা কাজ?",
      "Read: 'Part-time job: 4 hours a day, Saturday to Wednesday.' — How many hours a day?", ["4 hours", "8 hours", "5 hours"], 0,
      "4 hours a day — দিনে ৪ ঘণ্টা।", "4 hours a day.")
T.type("writing", "ইংরেজিতে লিখুন: 'আমাকে আটটায় কাজ শুরু করতে হয়।' (I have to …)",
       "Write in English: 'My job must begin at eight.' (start with I have to)",
       ["I have to start at eight.", "I have to start work at eight.", "I have to start at 8.", "I have to start at eight o'clock."],
       "I have to + start + at eight।", "I have to + start + at eight.")
T.order("writing", "শব্দ সাজিয়ে বাক্য বানান।", "Put the words in order to make a sentence.",
        ["You", "don't", "have", "to", "pay."], "কর্তা + don't have to + মূল রূপ।", "Subject + don't have to + base form.")

if __name__ == "__main__":
    U.save()
