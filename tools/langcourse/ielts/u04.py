from enlib import Unit

U = Unit(4, "রিডিং: True / False / Not Given ও স্ক্যানিং", "Reading: True / False / Not Given and scanning",
         "লম্বা লেখায় দ্রুত নির্দিষ্ট তথ্য খুঁজে পেতে পারবেন (scanning — নাম, সংখ্যা, তারিখ); True, False আর Not Given-এর পার্থক্য বুঝে উত্তর দিতে পারবেন; "
         "লেখায় খুব বেশি আসা passive voice (is grown, was built) চিনতে ও ব্যবহার করতে পারবেন।",
         "Find specific information fast in a long text (scanning — names, numbers, dates); answer True, False and Not Given questions by "
         "telling them apart; recognise and use the passive voice that is common in reading texts (is grown, was built).")

# ------------------------------------------------------------------ vocab 1: environment and farming
L = U.lesson("vocab", "শব্দ: পরিবেশ ও কৃষি", "Words: the environment and farming",
             intro=("রিডিংয়ের লেখা প্রায়ই পরিবেশ, কৃষি, ইতিহাস বা বিজ্ঞান নিয়ে। বাংলাদেশের পাট, নদী আর ধান নিয়ে এই শব্দগুলো শিখুন।",
                    "Reading texts are often about the environment, farming, history or science. Learn these words through Bangladesh's "
                    "jute, rivers and rice."))
L.noun("crop", "ক্রপ", "ফসল", "a plant that farmers grow for food or money",
       ("Rice is the main crop in Bangladesh.", "ধান বাংলাদেশের প্রধান ফসল।", "Rice is the most important plant that farmers grow in Bangladesh."),
       plural="crops")
L.noun("jute", "জুট", "পাট", "a plant used to make strong bags and rope",
       ("Jute is called the golden fibre.", "পাটকে সোনালি আঁশ বলা হয়।", "People call this plant the golden fibre."), plural="-",
       forms=["called", "golden", "fibre", "rope"])
L.noun("farmer", "ফার্মার", "কৃষক", "a person who grows crops or keeps animals",
       ("Many farmers grow jute in the rainy season.", "অনেক কৃষক বর্ষায় পাট চাষ করেন।", "Lots of people on farms grow jute in the monsoon."),
       plural="farmers", forms=["farms", "farm"])
L.verb("grow", "গ্রো", "চাষ করা; বেড়ে ওঠা", "to plant and look after a crop; to become bigger",
       ("Tea is grown in the hills of Sylhet.", "সিলেটের পাহাড়ে চা চাষ হয়।", "Farmers plant tea in the hills of Sylhet."),
       s3="grows", ing="growing", past="grew", forms=["grown"])
L.verb("produce", "প্রডিউস", "উৎপাদন করা", "to make or grow something in large amounts",
       ("Bangladesh produces a lot of rice.", "বাংলাদেশ প্রচুর ধান উৎপাদন করে।", "Bangladesh grows a large amount of rice."),
       s3="produces", ing="producing", past="produced", forms=["amount", "large"])
L.verb("export", "এক্সপোর্ট", "রপ্তানি করা", "to sell goods to another country",
       ("Bangladesh exports clothes to many countries.", "বাংলাদেশ অনেক দেশে পোশাক রপ্তানি করে।", "Bangladesh sells clothes abroad to many countries."),
       s3="exports", ing="exporting", past="exported", forms=["goods"])
L.noun("product", "প্রডাক্ট", "পণ্য", "something that is made or grown to be sold",
       ("Jute bags are popular products in Europe.", "ইউরোপে পাটের ব্যাগ জনপ্রিয় পণ্য।", "People in Europe like to buy jute bags."),
       plural="products", forms=["europe"])
L.noun("environment", "এনভায়রনমেন্ট", "পরিবেশ", "the air, water and land around us",
       ("Plastic bags are bad for the environment.", "প্লাস্টিকের ব্যাগ পরিবেশের জন্য খারাপ।", "Plastic bags hurt the air, water and land."),
       plural="-")
L.noun("soil", "সয়েল", "মাটি", "the top layer of the ground where plants grow",
       ("The soil near the river is very rich.", "নদীর কাছের মাটি খুব উর্বর।", "The ground by the river is very good for plants."),
       plural="-", forms=["rich", "layer"])
L.noun("factory worker", "ফ্যাক্টরি ওয়ার্কার", "কারখানার শ্রমিক", "a person who works in a factory",
       ("Thousands of factory workers live in Gazipur.", "গাজীপুরে হাজার হাজার কারখানার শ্রমিক থাকেন।", "Many thousands of people who work in factories live in Gazipur."),
       plural="factory workers", forms=["thousands"])
L.noun("material", "ম্যাটেরিয়াল", "উপাদান", "what something is made from",
       ("Jute is a natural material.", "পাট একটা প্রাকৃতিক উপাদান।", "Jute is a thing from nature used to make goods."), plural="materials",
       forms=["natural", "nature"])
L.adj("natural", "ন্যাচারাল", "প্রাকৃতিক", "from nature",
      ("Jute bags are natural and strong.", "পাটের ব্যাগ প্রাকৃতিক ও মজবুত।", "Jute bags come from plants and are strong."))
L.word("adv", "recently", "রিসেন্টলি", "সম্প্রতি", "a short time ago",
       ("Jute has recently become popular again.", "পাট সম্প্রতি আবার জনপ্রিয় হয়েছে।", "A short time ago people started to like jute again."))

# ------------------------------------------------------------------ vocab 2: reading words
L = U.lesson("vocab", "শব্দ: রিডিংয়ের নির্দেশনা ও কৌশল", "Words: reading instructions and skills",
             intro=("True = লেখার সাথে মেলে; False = লেখার উল্টো; Not Given = লেখায় এ নিয়ে কিছু নেই। নিজের জ্ঞান নয়, শুধু লেখা দেখে উত্তর দিন।",
                    "True = it agrees with the text; False = the text says the opposite; Not Given = the text says nothing about it. Use only the "
                    "text, not your own knowledge."))
L.verb("scan", "স্ক্যান", "দ্রুত খুঁজে দেখা (নির্দিষ্ট তথ্য)", "to look quickly through a text for one piece of information",
       ("Scan the text for the year.", "সালটা খুঁজতে লেখাটা দ্রুত দেখুন।", "Look quickly through the text to find the year."),
       s3="scans", ing="scanning", past="scanned")
L.verb("skim", "স্কিম", "চোখ বুলিয়ে মূল ভাব বোঝা", "to read quickly to get the general idea",
       ("Skim the passage in two minutes.", "দুই মিনিটে অনুচ্ছেদটায় চোখ বুলিয়ে নিন।", "Read the text fast for its main idea in two minutes."),
       s3="skims", ing="skimming", past="skimmed", forms=["idea"])
L.noun("passage", "প্যাসেজ", "অনুচ্ছেদ, পাঠ্যাংশ", "a piece of writing that you read in a test",
       ("The first passage is about rivers.", "প্রথম অনুচ্ছেদটা নদী নিয়ে।", "The first text in the test is about rivers."), plural="passages")
L.noun("paragraph", "প্যারাগ্রাফ", "অনুচ্ছেদ (একটা অংশ)", "a group of sentences about one idea",
       ("The answer is in paragraph C.", "উত্তরটা অনুচ্ছেদ C-তে।", "You find the answer in part C of the text."), plural="paragraphs",
       forms=["sentences", "sentence"])
L.verb("agree with", "অ্যাগ্রি উইথ", "মিল থাকা, একমত হওয়া", "to say the same as",
       ("Does the statement agree with the text?", "বাক্যটা কি লেখার সাথে মেলে?", "Does the sentence say the same as the text?"),
       s3="agrees with", ing="agreeing with", past="agreed with", forms=["statement", "agree"])
L.noun("statement", "স্টেটমেন্ট", "বক্তব্য, বাক্য (প্রশ্নের)", "a sentence that says something is a fact",
       ("Read each statement carefully.", "প্রতিটা বক্তব্য মনোযোগ দিয়ে পড়ুন।", "Look closely at every sentence."), plural="statements")
L.noun("opposite", "অপজিট", "বিপরীত", "something completely different",
       ("Hot is the opposite of cold.", "গরম হলো ঠান্ডার বিপরীত।", "Hot and cold are completely different."), plural="opposites",
       forms=["completely"])
L.noun("synonym", "সিনোনিম", "সমার্থক শব্দ", "a word with the same meaning as another word",
       ("'Big' is a synonym of 'large'.", "'big' আর 'large' সমার্থক।", "'Big' and 'large' mean the same."), plural="synonyms", forms=["meaning"])
L.adj("main", "মেইন", "প্রধান", "the most important",
      ("What is the main idea of the passage?", "অনুচ্ছেদের মূল ভাব কী?", "What is the most important idea of the text?"))
L.noun("detail", "ডিটেইল", "খুঁটিনাটি তথ্য", "a small fact or piece of information",
       ("The question asks about a detail in paragraph B.", "প্রশ্নটা অনুচ্ছেদ B-র একটা খুঁটিনাটি নিয়ে।", "The question is about a small fact in part B."),
       plural="details")
L.word("adv", "only", "ওনলি", "শুধু, কেবল", "just",
       ("Use only the information in the text.", "শুধু লেখার তথ্য ব্যবহার করুন।", "Use just the text's information."))
L.noun("knowledge", "নলেজ", "জ্ঞান", "what you know",
       ("Don't use your knowledge of the topic.", "বিষয়টা নিয়ে নিজের জ্ঞান ব্যবহার করবেন না।", "Use the text, not what you know."), plural="-")
L.verb("mention", "মেনশন", "উল্লেখ করা", "to talk or write about something briefly",
       ("The text does not mention the price.", "লেখায় দামের উল্লেখ নেই।", "The price is not in the text."),
       s3="mentions", ing="mentioning", past="mentioned", forms=["briefly"])

# ------------------------------------------------------------------ phrases
L = U.lesson("phrases", "বাক্যাংশ: লেখার ভাষা", "Phrases: the language of texts")
L.phrase("It is believed that …", "ইট ইজ বিলিভড দ্যাট", "মনে করা হয় যে …", "many people think that …",
         ("It is believed that jute was first grown in Bengal.", "মনে করা হয় যে পাট প্রথম বাংলায় চাষ হয়েছিল।", "Many people think that Bengal grew jute first."),
         forms=["believed", "bengal"])
L.phrase("according to", "অ্যাকর্ডিং টু", "… এর মতে / … অনুযায়ী", "as said by",
         ("According to the text, rice needs a lot of water.", "লেখা অনুযায়ী, ধানের অনেক পানি লাগে।", "As the text says, rice needs much water."))
L.phrase("at the same time", "অ্যাট দ্য সেইম টাইম", "একই সময়ে; তবুও", "together; also, on the other hand",
         ("Jute is cheap. At the same time, it is strong.", "পাট সস্তা। আবার একই সঙ্গে মজবুত।", "Jute costs little and is also strong."))
L.phrase("such as", "সাচ অ্যাজ", "যেমন", "for example",
         ("Crops such as rice and jute need water.", "ধান আর পাটের মতো ফসলে পানি লাগে।", "Crops, for example rice and jute, need water."))
L.phrase("in the past", "ইন দ্য পাস্ট", "আগের দিনে, অতীতে", "at an earlier time",
         ("In the past, most families were farmers.", "আগের দিনে বেশিরভাগ পরিবার কৃষক ছিল।", "At an earlier time, most families worked on farms."))
L.phrase("as a result", "অ্যাজ আ রেজাল্ট", "ফলে", "because of this",
         ("Prices went down. As a result, farmers lost money.", "দাম কমে গেল। ফলে কৃষকেরা টাকা হারালেন।", "Prices fell, and because of this farmers lost money."),
         forms=["fell", "fall"])
L.phrase("more and more", "মোর অ্যান্ড মোর", "দিন দিন বেশি", "a growing number or amount",
         ("More and more people use jute bags.", "দিন দিন বেশি মানুষ পাটের ব্যাগ ব্যবহার করছেন।", "A growing number of people use jute bags."))
L.phrase("for this reason", "ফর দিস রিজন", "এই কারণে", "because of this",
         ("Plastic is harmful. For this reason, many shops sell jute bags.", "প্লাস্টিক ক্ষতিকর। এই কারণে অনেক দোকান পাটের ব্যাগ বিক্রি করে।",
          "Plastic causes harm, so lots of shops sell jute bags."), forms=["harmful", "harm", "causes"])

# ------------------------------------------------------------------ sentences
L = U.lesson("sentences", "বাক্য: লেখার মতো বাক্য (passive)", "Sentences: text-style sentences (passive)")
L.sentence("Jute is grown mainly in the north of Bangladesh.", "জুট ইজ গ্রোন মেইনলি ইন দ্য নর্থ অফ বাংলাদেশ", "পাট মূলত বাংলাদেশের উত্তরাঞ্চলে চাষ হয়।",
           "Farmers grow jute mostly in the top part of Bangladesh.",
           ("Today jute is grown mainly in the north of Bangladesh.", "আজ পাট মূলত বাংলাদেশের উত্তরাঞ্চলে চাষ হয়।",
            "Today farmers grow jute mostly in the top part of Bangladesh."), forms=["mainly", "mostly"])
L.sentence("The bridge was built in 2022.", "দ্য ব্রিজ ওয়াজ বিল্ট ইন টোয়েন্টি টোয়েন্টি-টু", "সেতুটা ২০২২ সালে তৈরি হয়েছিল।",
           "Workers finished the bridge in 2022.",
           ("The Padma Bridge was built in 2022.", "পদ্মা সেতু ২০২২ সালে তৈরি হয়েছিল।", "Workers finished the Padma Bridge in 2022."), forms=["built", "build"])
L.sentence("Most of the rice is eaten in the country.", "মোস্ট অফ দ্য রাইস ইজ ইটেন ইন দ্য কান্ট্রি", "বেশিরভাগ চাল দেশের ভেতরেই খাওয়া হয়।",
           "People in Bangladesh eat nearly all of their rice.",
           ("Bangladesh grows a lot, but most of the rice is eaten in the country.", "বাংলাদেশ অনেক ধান উৎপাদন করে, কিন্তু বেশিরভাগ চাল দেশের ভেতরেই খাওয়া হয়।",
            "Bangladesh grows a lot, but people here eat nearly all of it."), forms=["nearly"])
L.sentence("Jute bags are made by hand in many villages.", "জুট ব্যাগস আর মেইড বাই হ্যান্ড ইন মেনি ভিলেজেস", "অনেক গ্রামে পাটের ব্যাগ হাতে তৈরি হয়।",
           "In lots of villages people make jute bags with their hands.",
           ("In Rangpur, jute bags are made by hand in many villages.", "রংপুরে অনেক গ্রামে পাটের ব্যাগ হাতে তৈরি হয়।",
            "In Rangpur, people in lots of villages make jute bags with their hands."))
L.sentence("The text does not say how much the bags cost.", "দ্য টেক্সট ডাজ নট সে হাউ মাচ দ্য ব্যাগস কস্ট", "ব্যাগের দাম কত, লেখায় তা বলা নেই।",
           "The price of the bags is not in the text, so the answer is not given.",
           ("The text does not say how much the bags cost, so the answer is Not Given.", "ব্যাগের দাম কত লেখায় বলা নেই, তাই উত্তর Not Given।",
            "The price is not in the text, so the answer is Not Given."), forms=["text"])
L.sentence("This statement is false because the text says the opposite.", "দিস স্টেটমেন্ট ইজ ফলস বিকজ দ্য টেক্সট সেজ দ্য অপজিট",
           "বক্তব্যটা মিথ্যা, কারণ লেখায় উল্টোটা বলা আছে।", "The sentence is wrong as the text tells us the reverse.",
           ("Look at paragraph B: this statement is false because the text says the opposite.", "অনুচ্ছেদ B দেখুন: বক্তব্যটা মিথ্যা, কারণ লেখায় উল্টোটা বলা আছে।",
            "Look at part B: the sentence is wrong as the text tells us the reverse."), forms=["false", "reverse", "wrong"])

# ------------------------------------------------------------------ grammar
L = U.lesson(
    "grammar", "ব্যাকরণ: passive voice — is grown, was built", "Grammar: the passive voice — is grown, was built",
    explain=(
        "১) passive = কাজটা কে করল তার চেয়ে কী হলো সেটা জরুরি। গঠন: be + ক্রিয়ার তৃতীয় রূপ। Farmers grow jute (active) → Jute is grown (passive)। "
        "বাংলায় 'চাষ হয়, তৈরি হয়েছিল' — ঠিক এই ভাব।\n"
        "২) বর্তমান: am/is/are + তৃতীয় রূপ: Tea is grown in Sylhet. Jute bags are made by hand।\n"
        "৩) অতীত: was/were + তৃতীয় রূপ: The bridge was built in 2022. The houses were damaged by the flood।\n"
        "৪) কে করেছে বলতে চাইলে by: The book was written by a teacher। বেশিরভাগ সময় by বাদ থাকে।\n"
        "৫) রিডিংয়ে কৌশল: প্রশ্নে active থাকলে লেখায় passive খুঁজুন (Farmers grow jute ↔ Jute is grown by farmers) — অর্থ একই, তাই True।\n"
        "৬) সাধারণ ভুল: 'Jute is grow' (ঠিক: is grown), 'The bridge built in 2022' (ঠিক: was built), 'It was build' (ঠিক: was built)।",
        "1) The passive puts what happened before who did it. Form: be + the third form of the verb. Farmers grow jute (active) → Jute is "
        "grown (passive). Bangla 'chash hoy, toiri hoyechhilo' has the same idea.\n"
        "2) Present: am/is/are + third form: Tea is grown in Sylhet. Jute bags are made by hand.\n"
        "3) Past: was/were + third form: The bridge was built in 2022. The houses were damaged by the flood.\n"
        "4) To say who did it, add by: The book was written by a teacher. Most of the time by is left out.\n"
        "5) Reading strategy: if the question is active, look for a passive in the text (Farmers grow jute ↔ Jute is grown by farmers) — "
        "same meaning, so True.\n"
        "6) Common mistakes: 'Jute is grow' (right: is grown), 'The bridge built in 2022' (right: was built), 'It was build' (right: was built)."),
    table=[["present passive", "am/is/are + third form", "Tea is grown in Sylhet."],
           ["past passive", "was/were + third form", "The bridge was built in 2022."],
           ["with by", "… by + who", "The book was written by a teacher."]])
L.phrase("is grown · are made", "ইজ গ্রোন · আর মেইড", "বর্তমান passive: চাষ হয়, তৈরি হয়", "present passive forms",
         ("Silk is made in Rajshahi.", "রাজশাহীতে রেশম তৈরি হয়।", "People in Rajshahi make silk."))
L.phrase("was built · were damaged", "ওয়াজ বিল্ট · ওয়্যার ড্যামেজড", "অতীত passive: তৈরি হয়েছিল, ক্ষতিগ্রস্ত হয়েছিল", "past passive forms",
         ("Many houses were damaged by the cyclone.", "ঘূর্ণিঝড়ে অনেক বাড়ি ক্ষতিগ্রস্ত হয়েছিল।", "The cyclone hurt lots of houses."),
         forms=["damaged", "damage"])
L.phrase("by a teacher", "বাই আ টিচার", "একজন শিক্ষকের দ্বারা (কে করেছে)", "who did the action, after a passive",
         ("This book was written by a teacher from Khulna.", "এই বইটা খুলনার একজন শিক্ষকের লেখা।", "A teacher from Khulna wrote this book."))
L.phrase("Farmers grow jute. · Jute is grown by farmers.", "ফার্মার্স গ্রো জুট · জুট ইজ গ্রোন বাই ফার্মার্স", "active আর passive — অর্থ একই",
         "the same meaning in active and passive",
         ("People speak Bangla here. Bangla is spoken here.", "এখানে মানুষ বাংলা বলে। এখানে বাংলা বলা হয়।", "Both sentences say that Bangla is the language here."),
         forms=["spoken", "language"])
L.gap("grammar", "বন্ধনীর ক্রিয়ার তৃতীয় রূপ লিখুন: (grow)", "Write the third form: (grow)", "Tea is ___ in Sylhet.", ["grown"],
      "is + তৃতীয় রূপ grown।", "is + third form grown.")
L.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["The bridge built in 2022.", "The bridge was built in 2022.", "The bridge was build in 2022."], 1,
      "was + built।", "was + built.")
L.gap("grammar", "is, are, was বা were লিখুন।", "Write is, are, was or were.", "Many houses ___ damaged by the flood last year.", ["were"],
      "অতীত + বহুবচন → were।", "Past + plural → were.")
L.mcq("grammar", "'Farmers produce a lot of rice.'-এর passive কোনটা?", "Which is the passive of 'Farmers produce a lot of rice.'?",
      ["A lot of rice is produced by farmers.", "A lot of rice produces farmers.", "A lot of rice is produce by farmers."], 0,
      "is + produced + by farmers।", "is + produced + by farmers.")

# ------------------------------------------------------------------ reading
L = U.lesson(
    "reading", "পড়া: সোনালি আঁশের ফিরে আসা", "Reading: the return of the golden fibre",
    text=("THE RETURN OF THE GOLDEN FIBRE\nA. For centuries, jute has been grown in the wet lands of Bengal. In the past it was called "
          "the golden fibre, because it brought a lot of money to farmers and to the country. In the 1950s and 1960s, jute was the main "
          "product that Bangladesh sold to the world.\nB. Later, plastic bags became cheap and popular. As a result, demand for jute fell, "
          "and many jute mills were closed. Thousands of farmers stopped growing it.\nC. Recently, however, jute has become popular again. "
          "More and more people want natural materials, and some countries do not allow plastic shopping bags. Jute bags, shoes and even "
          "car parts are now made in Bangladesh and exported to Europe and Asia.\nD. Jute is also good for the environment. The plant "
          "grows in about four months, needs little fertiliser and improves the soil for the next crop.",
          "সোনালি আঁশের ফিরে আসা\nক. শত শত বছর ধরে বাংলার ভেজা জমিতে পাট চাষ হয়ে আসছে। আগে একে সোনালি আঁশ বলা হতো, কারণ এটা কৃষক আর দেশের জন্য অনেক টাকা আনত। "
          "১৯৫০ ও ১৯৬০-এর দশকে পাট ছিল বাংলাদেশের প্রধান রপ্তানি পণ্য।\nখ. পরে প্লাস্টিকের ব্যাগ সস্তা ও জনপ্রিয় হলো। ফলে পাটের চাহিদা কমে গেল, অনেক পাটকল বন্ধ হলো। "
          "হাজার হাজার কৃষক পাট চাষ ছেড়ে দিলেন।\nগ. তবে সম্প্রতি পাট আবার জনপ্রিয় হয়েছে। দিন দিন বেশি মানুষ প্রাকৃতিক উপাদান চান, আর কিছু দেশ প্লাস্টিকের শপিং ব্যাগ "
          "নিষিদ্ধ করেছে। পাটের ব্যাগ, জুতা, এমনকি গাড়ির যন্ত্রাংশ এখন বাংলাদেশে তৈরি হয়ে ইউরোপ ও এশিয়ায় রপ্তানি হচ্ছে।\nঘ. পাট পরিবেশের জন্যও ভালো। গাছটা প্রায় চার মাসে "
          "বড় হয়, সার কম লাগে, আর পরের ফসলের জন্য মাটি ভালো করে।",
          "Jute, once Bangladesh's main export (the golden fibre), lost its market to cheap plastic, and many mills closed. Now it is popular "
          "again: people want natural materials, some countries ban plastic bags, and jute products are exported. It also grows fast, needs "
          "little fertiliser and improves the soil."))
L.noun("demand", "ডিমান্ড", "চাহিদা", "how much people want to buy something",
       ("Demand for jute bags is growing.", "পাটের ব্যাগের চাহিদা বাড়ছে।", "People want to buy more jute bags."), plural="-")
L.noun("mill", "মিল", "কল, কারখানা (পাটকল)", "a factory where a material like jute or cotton is made",
       ("Many jute mills were closed.", "অনেক পাটকল বন্ধ হয়েছিল।", "Lots of jute factories shut."), plural="mills", forms=["cotton", "shut"])
L.noun("fertiliser", "ফার্টিলাইজার", "সার", "something you put on soil to help plants grow",
       ("Jute needs little fertiliser.", "পাটে সার কম লাগে।", "Jute grows well with only a small amount of plant food."), plural="-")
L.word("adv", "however", "হাউএভার", "তবে, তবুও", "but; used to show a different idea",
       ("Plastic is cheap. However, it harms the environment.", "প্লাস্টিক সস্তা। তবে এটা পরিবেশের ক্ষতি করে।", "Plastic costs little, but it hurts nature."),
       forms=["harms"])
L.tf("reading", "১৯৫০-৬০-এর দশকে পাট ছিল বাংলাদেশের প্রধান রপ্তানি পণ্য।", "In the 1950s and 1960s jute was Bangladesh's main export.", True,
     "অনুচ্ছেদ A: jute was the main product that Bangladesh sold to the world।", "Paragraph A: jute was the main product that Bangladesh sold to the world.")
L.tf("reading", "সব দেশ প্লাস্টিকের ব্যাগ নিষিদ্ধ করেছে।", "All countries have banned plastic bags.", False,
     "অনুচ্ছেদ C: some countries — কিছু দেশ, সব নয়।", "Paragraph C: some countries — not all.")
L.mcq("reading", "পাটের দাম এখন কত, সে সম্পর্কে লেখা কী বলে?", "What does the text say about the price of jute today?",
      ["It is higher than in the 1950s.", "It is lower than plastic.", "The text says nothing about it (Not Given)."], 2,
      "লেখায় আজকের দামের কথা নেই — Not Given।", "The text does not mention today's price — Not Given.")

# ------------------------------------------------------------------ listening
L = U.lesson(
    "listening", "শোনা: দুই ছাত্রের রিডিং কৌশল নিয়ে আলাপ", "Listening: two students discuss reading strategies",
    script=[
        ("Rafi", "I always run out of time in the reading test. What do you do?", "রিডিং পরীক্ষায় আমার সবসময় সময় ফুরিয়ে যায়। তুমি কী করো?",
         "I never have enough time in the reading test. What is your way?"),
        ("Mitu", "First I skim the passage for two minutes to get the main idea. Then I read the questions.",
         "প্রথমে দুই মিনিট অনুচ্ছেদে চোখ বুলিয়ে মূল ভাব বুঝি। তারপর প্রশ্ন পড়ি।", "I read the text fast for two minutes for the main idea, then the questions."),
        ("Rafi", "And for True, False, Not Given?", "আর True, False, Not Given-এর জন্য?", "What about True, False and Not Given?"),
        ("Mitu", "I underline the key words and scan for them. If the text says the opposite, it's False. If I can't find it at all, it's Not Given.",
         "মূল শব্দের নিচে দাগ দিয়ে সেগুলো খুঁজি। লেখায় উল্টো বললে False। একদমই খুঁজে না পেলে Not Given।",
         "I mark the key words and look for them; the reverse in the text means False, and nothing at all means Not Given."),
        ("Rafi", "Do you use your own knowledge?", "তুমি কি নিজের জ্ঞান ব্যবহার করো?", "Does what you know help you?"),
        ("Mitu", "Never. Only the text counts. And I don't spend more than twenty minutes on one passage.",
         "কখনো না। শুধু লেখাটাই হিসাব। আর এক অনুচ্ছেদে বিশ মিনিটের বেশি দিই না।", "No; just the text matters. I also give a text twenty minutes at most."),
    ])
L.phrase("run out of time", "রান আউট অফ টাইম", "সময় ফুরিয়ে যাওয়া", "to use all your time before you finish",
         ("Don't run out of time in the test.", "পরীক্ষায় সময় যেন ফুরিয়ে না যায়।", "Do not use all your time before the end of the test."), forms=["left"])
L.phrase("at all", "অ্যাট অল", "একদমই (না-বাচকে জোর দিতে)", "used to make a negative stronger",
         ("I can't find the answer at all.", "উত্তরটা একদমই খুঁজে পাচ্ছি না।", "There is no sign of the answer anywhere."), forms=["sign", "anywhere"])
L.verb("count", "কাউন্ট", "গোনা; গুরুত্ব রাখা", "to say numbers in order; also, to be important",
       ("Only the text counts.", "শুধু লেখাটাই হিসাব।", "Only the text is important."), s3="counts", ing="counting", past="counted")
L.listen("শুনুন: মিতু প্রথমে কী করে?", "Listen: what does Mitu do first?",
         "First I skim the passage for two minutes to get the main idea. Then I read the questions.",
         ["She reads the questions.", "She skims the passage.", "She writes the answers."], 1, "First I skim the passage।", "First I skim the passage.")
L.listen("শুনুন: লেখায় তথ্য একদমই না থাকলে উত্তর কী?", "Listen: what is the answer if the information is not in the text at all?",
         "I underline the key words and scan for them. If the text says the opposite, it's False. If I can't find it at all, it's Not Given.",
         ["True", "False", "Not Given"], 2, "If I can't find it at all, it's Not Given।", "If I can't find it at all, it's Not Given.")
L.listen("শুনুন: এক অনুচ্ছেদে মিতু সর্বোচ্চ কত মিনিট দেয়?", "Listen: what is the most time Mitu spends on one passage?",
         "Never. Only the text counts. And I don't spend more than twenty minutes on one passage.", ["ten minutes", "twenty minutes", "two minutes"], 1,
         "more than twenty minutes — সর্বোচ্চ বিশ মিনিট।", "no more than twenty minutes.")

# ------------------------------------------------------------------ writing
L = U.lesson(
    "writing", "লেখা: passive দিয়ে একটা প্রক্রিয়ার বর্ণনা", "Writing: describe a process with the passive",
    task=("একটা পরিচিত প্রক্রিয়ার বর্ণনা লিখুন passive দিয়ে (প্রায় ৭০ শব্দ) — যেমন চা কীভাবে তৈরি হয়, পাটের ব্যাগ কীভাবে বানানো হয়, বা ধান থেকে চাল। "
          "ধাপের শব্দ (first, then, after that, finally) আর অন্তত চারটা passive (is grown, are cut, is dried …) ব্যবহার করুন।",
          "Describe a process you know using the passive (about 70 words) — for example how tea is made, how jute bags are produced, or rice "
          "from the field to the plate. Use step words (first, then, after that, finally) and at least four passives (is grown, are cut, is dried …)."),
    min_words=70,
    checks=[(["first"], "First দিয়ে শুরু", "Starts with First"),
            (["then", "after that", "next"], "ধাপের শব্দ", "Step words"),
            (["is grown", "are grown", "is cut", "are cut", "is dried", "are dried", "is made", "are made", "is picked", "are picked",
              "is washed", "is sold", "are sold", "is packed", "are packed"], "passive", "Passive forms"),
            (["finally", "in the end"], "শেষ ধাপ", "A final step"),
            (["by "], "by দিয়ে কে করে", "by + who")],
    model=("Tea is grown on the hills of Sylhet. First, the young leaves are picked by hand, usually by women workers. Then the leaves are "
           "taken to a factory, where they are dried for several hours. After that, they are cut into small pieces and dried again with "
           "hot air. Next, the tea is checked and sorted by quality. Finally, it is packed in boxes and sold in Bangladesh and abroad.",
           "সিলেটের পাহাড়ে চা চাষ হয়। প্রথমে কচি পাতাগুলো হাতে তোলা হয়, সাধারণত নারী শ্রমিকেরা তোলেন। তারপর পাতাগুলো কারখানায় নিয়ে কয়েক ঘণ্টা শুকানো হয়। এরপর "
           "সেগুলো ছোট টুকরা করে কেটে আবার গরম বাতাসে শুকানো হয়। এরপর মান অনুযায়ী চা পরীক্ষা ও বাছাই করা হয়। সবশেষে বাক্সে প্যাক করে দেশে ও বিদেশে বিক্রি হয়।",
           "How tea is made in Sylhet: leaves are picked by hand, dried in a factory, cut and dried again, checked and sorted, and finally "
           "packed and sold."),
    ai_feedback={"kind": "writing", "task": "t1"})
L.sentence("The leaves are picked by hand.", "দ্য লিভস আর পিকড বাই হ্যান্ড", "পাতাগুলো হাতে তোলা হয়।", "Workers take the leaves off the plants with their hands.",
           ("In Sylhet, the tea leaves are picked by hand.", "সিলেটে চায়ের পাতাগুলো হাতে তোলা হয়।", "In Sylhet, workers take the tea leaves off with their hands."),
           forms=["leaves", "picked", "pick", "plants", "plant"])
L.sentence("Finally, the tea is packed and sold.", "ফাইনালি, দ্য টি ইজ প্যাকড অ্যান্ড সোল্ড", "সবশেষে চা প্যাক করে বিক্রি করা হয়।",
           "In the last step, workers put the tea in boxes and shops sell it.",
           ("Finally, the tea is packed and sold abroad.", "সবশেষে চা প্যাক করে বিদেশে বিক্রি করা হয়।", "In the last step, the tea goes into boxes and is sent abroad for sale."),
           forms=["sold", "sale", "sent", "boxes"])

# ------------------------------------------------------------------ speaking
L = U.lesson(
    "speaking", "বলা: আপনার এলাকার একটা পণ্য", "Speaking: a product from your area",
    task=("জোরে বলুন (প্রায় এক মিনিট): আপনার এলাকায় তৈরি বা চাষ হয় এমন একটা পণ্যের কথা বলুন (চা, আম, রেশম, পাট, মিষ্টি …) — কোথায় তৈরি/চাষ হয়, "
          "কীভাবে তৈরি হয় (দুটো passive), আগে কেমন ছিল (in the past) আর এখন কেমন, আর কেন এটা গুরুত্বপূর্ণ।",
          "Say aloud (about one minute): talk about a product made or grown in your area (tea, mangoes, silk, jute, sweets …) — where it is made "
          "or grown, how it is made (two passives), how it was in the past and how it is now, and why it is important."),
    checks=[(["is grown", "are grown", "is made", "are made", "is produced"], "passive দিয়ে বর্ণনা", "A description with the passive"),
            (["in the past", "years ago", "used to"], "আগের কথা", "The past"),
            (["now", "today", "these days"], "এখনকার কথা", "Now"),
            (["because", "important"], "কেন গুরুত্বপূর্ণ", "Why it is important"),
            (["such as", "for example"], "উদাহরণ", "An example")],
    model=("I'd like to talk about mangoes from Rajshahi. They are grown in big gardens, and they are picked in June and July. In the past, "
           "most mangoes were sold only in local markets, but now they are sent all over the country by courier, and some are exported. "
           "Mangoes are important because many families earn money from them, for example farmers and drivers.",
           "আমি রাজশাহীর আমের কথা বলতে চাই। এগুলো বড় বাগানে চাষ হয়, আর জুন-জুলাইয়ে পাড়া হয়। আগে বেশিরভাগ আম শুধু স্থানীয় বাজারে বিক্রি হতো, কিন্তু এখন কুরিয়ারে "
           "সারা দেশে পাঠানো হয়, কিছু রপ্তানিও হয়। আম গুরুত্বপূর্ণ কারণ অনেক পরিবার এ থেকে আয় করে, যেমন কৃষক আর চালকেরা।",
           "The speaker talks about Rajshahi mangoes: grown in gardens, picked in June and July, once sold only locally but now sent across "
           "the country and exported, and important for many families' income."),
    ai_feedback={"kind": "speaking", "part": "p2"})
L.sentence("Mangoes are grown in big gardens in Rajshahi.", "ম্যাঙ্গোজ আর গ্রোন ইন বিগ গার্ডেনস ইন রাজশাহী", "রাজশাহীতে বড় বড় বাগানে আম চাষ হয়।",
           "Farmers in Rajshahi grow mangoes in large gardens.",
           ("Most mangoes are grown in big gardens in Rajshahi.", "বেশিরভাগ আম রাজশাহীর বড় বড় বাগানে চাষ হয়।",
            "Farmers in Rajshahi grow most mangoes in large gardens."))
L.sentence("Now they are sent all over the country.", "নাউ দে আর সেন্ট অল ওভার দ্য কান্ট্রি", "এখন সেগুলো সারা দেশে পাঠানো হয়।",
           "These days people send them to every part of the country.",
           ("Now they are sent all over the country by courier.", "এখন সেগুলো কুরিয়ারে সারা দেশে পাঠানো হয়।",
            "These days companies send them to every part of the country."), forms=["courier", "companies"])

# ------------------------------------------------------------------ unit test
T = U.test
T.mcq("vocab", "'scan' মানে কী?", "What does 'scan' mean?", ["নির্দিষ্ট তথ্য দ্রুত খোঁজা / look quickly for one fact",
      "ধীরে প্রতিটা শব্দ পড়া / read every word slowly", "জোরে পড়া / read aloud"], 0, "scan = নির্দিষ্ট তথ্য খোঁজা।", "scan = look quickly for one fact.")
T.mcq("vocab", "লেখায় কোনো তথ্যই না থাকলে উত্তর …", "If the text has no information about it, the answer is …", ["True", "False", "Not Given"], 2,
      "Not Given।", "Not Given.")
T.mcq("vocab", "'export' মানে কী?", "What does 'export' mean?", ["রপ্তানি করা / sell to another country", "আমদানি করা / buy from abroad",
      "উৎপাদন করা / produce"], 0, "export = রপ্তানি।", "export = sell to another country.")
T.gap("grammar", "বন্ধনীর ক্রিয়ার তৃতীয় রূপ লিখুন: (make)", "Write the third form: (make)", "These bags are ___ by hand.", ["made"],
      "are + made।", "are + made.")
T.gap("grammar", "is, are, was বা were লিখুন।", "Write is, are, was or were.", "The museum ___ built in 1913.", ["was"],
      "অতীত + এক → was।", "Past + singular → was.")
T.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["Rice is grow in Bogura.", "Rice is grown in Bogura.", "Rice grown is in Bogura."], 1,
      "is + grown।", "is + grown.")
T.mcq("grammar", "'People speak English in many countries.'-এর passive?", "The passive of 'People speak English in many countries.'?",
      ["English is spoken in many countries.", "English speaks in many countries.", "English is speak in many countries."], 0,
      "is + spoken।", "is + spoken.")
T.listen("শুনুন: বক্তার মতে কোনটা সবচেয়ে জরুরি?", "Listen: what does the speaker say is most important?", "The most important thing is to read the instructions first.",
         ["to read the instructions first", "to answer fast", "to use a pencil"], 0, "read the instructions first।", "read the instructions first.")
T.listen("শুনুন: সেতুটা কবে তৈরি হয়েছিল?", "Listen: when was the bridge built?", "The old bridge was built in nineteen ninety-eight.",
         ["1989", "1998", "2008"], 1, "nineteen ninety-eight = ১৯৯৮।", "nineteen ninety-eight = 1998.")
T.listen("শুনুন: পাট কোথায় বেশি চাষ হয়?", "Listen: where is most jute grown?", "Most jute is grown in the north and the centre of the country.",
         ["in the south", "in the north and the centre", "in the hills"], 1, "in the north and the centre।", "in the north and the centre.")
T.tf("reading", "পড়ুন: 'Tea is grown in Sylhet and Chattogram.' — বক্তব্য: 'Tea is grown only in Sylhet.'",
     "Read: 'Tea is grown in Sylhet and Chattogram.' — Statement: 'Tea is grown only in Sylhet.'", False,
     "লেখায় চট্টগ্রামও আছে — only Sylhet মিথ্যা।", "The text also says Chattogram — only Sylhet is false.")
T.mcq("reading", "পড়ুন: 'The factory was opened in 2010.' — বক্তব্য: 'The factory has 500 workers.'",
      "Read: 'The factory was opened in 2010.' — Statement: 'The factory has 500 workers.'", ["True", "False", "Not Given"], 2,
      "শ্রমিকের সংখ্যা লেখায় নেই — Not Given।", "The number of workers is not in the text — Not Given.")
T.type("writing", "passive করুন: 'Workers built the bridge in 2022.'", "Make it passive: 'Workers built the bridge in 2022.'",
       ["The bridge was built in 2022.", "The bridge was built by workers in 2022.", "The bridge was built in 2022 by workers."],
       "The bridge was built in 2022।", "The bridge was built in 2022.")
T.order("writing", "শব্দ সাজিয়ে বাক্য বানান।", "Put the words in order to make a sentence.",
        ["Jute", "is", "grown", "in", "the", "north."], "জিনিস + is + তৃতীয় রূপ + জায়গা।", "Thing + is + third form + place.")

if __name__ == "__main__":
    U.save()
