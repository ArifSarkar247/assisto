from enlib import Unit

U = Unit(5, "রিডিং: শিরোনাম মেলানো ও বাক্য পূরণ; প্যারাফ্রেজ", "Reading: matching headings, sentence completion and paraphrase",
         "প্রতিটা অনুচ্ছেদের মূল ভাব ধরে শিরোনাম মেলাতে পারবেন; লেখার শব্দ দিয়ে বাক্য পূরণ করতে পারবেন (শব্দসীমা মেনে); প্রশ্নে একই কথা অন্য শব্দে "
         "বলা (paraphrase) চিনতে পারবেন; relative clause (who, which, that, where) দিয়ে লম্বা বাক্য বুঝতে ও লিখতে পারবেন।",
         "Match headings to paragraphs by finding each main idea; complete sentences with words from the text (within the word limit); "
         "recognise the same idea in different words (paraphrase); understand and write long sentences with relative clauses (who, "
         "which, that, where).")

# ------------------------------------------------------------------ vocab 1: technology and daily life
L = U.lesson("vocab", "শব্দ: প্রযুক্তি ও দৈনন্দিন জীবন", "Words: technology and daily life",
             intro=("রিডিংয়ে প্রযুক্তি একটা সাধারণ বিষয়। বাংলাদেশে মোবাইল ব্যাংকিং ও অনলাইন সেবা কীভাবে জীবন বদলেছে — এই শব্দগুলো দিয়ে পড়ুন।",
                    "Technology is a common reading topic. Read about how mobile banking and online services changed life in Bangladesh "
                    "with these words."))
L.noun("technology", "টেকনোলজি", "প্রযুক্তি", "machines and computer systems that people use to do things",
       ("Technology has changed how we shop.", "প্রযুক্তি আমাদের কেনাকাটার ধরন বদলে দিয়েছে।", "New machines and phones have changed the way we buy things."),
       plural="technologies", forms=["way", "systems"])
L.noun("service", "সার্ভিস", "সেবা", "work that a company or the government does for people",
       ("Many government services are now online.", "অনেক সরকারি সেবা এখন অনলাইনে।", "You can use lots of state services on the internet."),
       plural="services", forms=["government", "state"])
L.noun("user", "ইউজার", "ব্যবহারকারী", "a person who uses a product or a service",
       ("The app has ten million users.", "অ্যাপটার এক কোটি ব্যবহারকারী।", "Ten million people use the app."), plural="users")
L.noun("app", "অ্যাপ", "অ্যাপ", "a program on a phone",
       ("I pay my bills with an app.", "আমি একটা অ্যাপ দিয়ে বিল দিই।", "I use a phone program to pay my bills."), plural="apps", forms=["program"])
L.noun("rural area", "রুরাল এরিয়া", "গ্রামাঞ্চল", "the countryside, far from cities",
       ("Many people in rural areas use mobile money.", "গ্রামাঞ্চলের অনেক মানুষ মোবাইল ব্যাংকিং ব্যবহার করেন।", "Lots of people in the countryside use mobile money."),
       plural="rural areas", forms=["countryside"])
L.verb("access", "অ্যাক্সেস", "ব্যবহারের সুযোগ পাওয়া", "to be able to use or get something",
       ("Now farmers can access their money easily.", "এখন কৃষকেরা সহজে নিজের টাকা ব্যবহার করতে পারেন।", "Farmers can now get their money in a simple way."),
       s3="accesses", ing="accessing", past="accessed", forms=["easily", "simple"])
L.verb("allow", "অ্যালাউ", "সুযোগ দেওয়া", "to make it possible for someone to do something",
       ("The app allows users to send money in seconds.", "অ্যাপটা ব্যবহারকারীদের কয়েক সেকেন্ডে টাকা পাঠানোর সুযোগ দেয়।", "With the app people can send money very fast."),
       s3="allows", ing="allowing", past="allowed", forms=["seconds", "second"])
L.adj("convenient", "কনভিনিয়েন্ট", "সুবিধাজনক", "easy to use and saving time",
      ("Mobile money is very convenient.", "মোবাইল ব্যাংকিং খুব সুবিধাজনক।", "Mobile money is easy and saves time."))
L.adj("digital", "ডিজিটাল", "ডিজিটাল", "using computers and the internet",
      ("Bangladesh needs more digital services.", "বাংলাদেশ আরও ডিজিটাল সেবা চায়।", "Bangladesh wants more services on computers and the internet."))
L.noun("risk", "রিস্ক", "ঝুঁকি", "the chance that something bad will happen",
       ("Fraud is a big risk for new users.", "নতুন ব্যবহারকারীদের জন্য প্রতারণা বড় ঝুঁকি।", "Tricks to steal money are a danger for new users."),
       plural="risks", forms=["chance", "danger", "steal"])
L.noun("connection", "কানেকশন", "সংযোগ", "a link to the internet or a phone network",
       ("The internet connection in my village is slow.", "আমার গ্রামে ইন্টারনেট সংযোগ ধীর।", "The link to the internet in my village is slow."),
       plural="connections", forms=["link", "network"])
L.noun("population", "পপুলেশন", "জনসংখ্যা", "all the people who live in a place",
       ("Bangladesh has a population of about 170 million.", "বাংলাদেশের জনসংখ্যা প্রায় ১৭০ মিলিয়ন।", "About 170 million people live in Bangladesh."),
       plural="populations")
L.word("adv", "nowadays", "নাউঅ্যাডেজ", "আজকাল", "at the present time",
       ("Nowadays almost everyone has a mobile phone.", "আজকাল প্রায় সবার মোবাইল ফোন আছে।", "At present nearly every person has a mobile phone."),
       forms=["almost", "present"])

# ------------------------------------------------------------------ vocab 2: headings and paraphrase
L = U.lesson("vocab", "শব্দ: শিরোনাম ও প্যারাফ্রেজ", "Words: headings and paraphrase",
             intro=("প্রশ্নে লেখার শব্দ হুবহু থাকে না, থাকে সমার্থক শব্দ — একে বলে paraphrase। যেমন লেখায় 'cheap', প্রশ্নে 'low-cost'।",
                    "Questions rarely use the exact words of the text; they use synonyms — this is called paraphrase. For example, the "
                    "text says 'cheap' and the question says 'low-cost'."))
L.noun("heading", "হেডিং", "শিরোনাম", "a title at the top of a paragraph or a page",
       ("Choose the best heading for paragraph B.", "অনুচ্ছেদ B-র জন্য সবচেয়ে ভালো শিরোনাম বেছে নিন।", "Pick the best title for part B."),
       plural="headings", forms=["title", "pick"])
L.noun("paraphrase", "প্যারাফ্রেজ", "একই কথা অন্য শব্দে", "the same idea said in different words",
       ("'Low-cost' is a paraphrase of 'cheap'.", "'low-cost' হলো 'cheap'-এর প্যারাফ্রেজ।", "'Low-cost' says the same as 'cheap'."), plural="paraphrases",
       forms=["low-cost"])
L.adj("low-cost", "লো-কস্ট", "কম খরচের", "cheap",
      ("Mobile money is a low-cost service.", "মোবাইল ব্যাংকিং কম খরচের সেবা।", "Mobile money is a cheap service."))
L.verb("increase", "ইনক্রিজ", "বাড়া, বাড়ানো", "to become bigger in number or amount",
       ("The number of users increased quickly.", "ব্যবহারকারীর সংখ্যা দ্রুত বেড়েছে।", "The number of users went up fast."),
       s3="increases", ing="increasing", past="increased", forms=["quickly"])
L.verb("reduce", "রিডিউস", "কমানো", "to make something smaller or less",
       ("Online forms reduce waiting time.", "অনলাইন ফর্ম অপেক্ষার সময় কমায়।", "Forms on the internet make waiting time shorter."),
       s3="reduces", ing="reducing", past="reduced", forms=["waiting", "shorter"])
L.noun("advantage", "অ্যাডভান্টেজ", "সুবিধা", "a good point",
       ("One advantage of the app is speed.", "অ্যাপটার একটা সুবিধা হলো গতি।", "One good point of the app is that it is fast."),
       plural="advantages", forms=["speed"])
L.noun("disadvantage", "ডিসঅ্যাডভান্টেজ", "অসুবিধা", "a bad point",
       ("One disadvantage is the risk of fraud.", "একটা অসুবিধা হলো প্রতারণার ঝুঁকি।", "One bad point is the danger of tricks."),
       plural="disadvantages")
L.noun("solution", "সলিউশন", "সমাধান", "a way to solve a problem",
       ("Education is part of the solution.", "শিক্ষা সমাধানের একটা অংশ।", "Teaching people helps to solve the problem."),
       plural="solutions", forms=["education", "solve", "part"])
L.noun("effect", "ইফেক্ট", "প্রভাব", "a change that something causes",
       ("The internet has a big effect on young people.", "ইন্টারনেট তরুণদের ওপর বড় প্রভাব ফেলে।", "The internet changes young people a lot."),
       plural="effects")
L.verb("describe", "ডিসক্রাইব", "বর্ণনা করা", "to say what something is like",
       ("Paragraph C describes the problems.", "অনুচ্ছেদ C সমস্যাগুলোর বর্ণনা দেয়।", "Part C says what the problems are."),
       s3="describes", ing="describing", past="described")
L.verb("explain", "এক্সপ্লেইন", "ব্যাখ্যা করা", "to make something clear and easy to understand",
       ("The teacher explains why people trust the app.", "শিক্ষক ব্যাখ্যা করেন কেন মানুষ অ্যাপটাকে বিশ্বাস করে।", "The teacher makes clear the reason people trust the app."),
       s3="explains", ing="explaining", past="explained", forms=["trust", "clear", "understand"])
L.noun("example", "এগজাম্পল", "উদাহরণ", "one thing that shows what others are like",
       ("Give an example from the text.", "লেখা থেকে একটা উদাহরণ দিন।", "Show one case from the text."), plural="examples", forms=["case"])
L.noun("history", "হিস্ট্রি", "ইতিহাস", "what happened in the past",
       ("Paragraph A is about the history of mobile money.", "অনুচ্ছেদ A মোবাইল ব্যাংকিংয়ের ইতিহাস নিয়ে।", "Part A tells how mobile money started and grew."),
       plural="-")

# ------------------------------------------------------------------ phrases
L = U.lesson("phrases", "বাক্যাংশ: অনুচ্ছেদের কাজ বোঝা", "Phrases: what a paragraph does")
L.phrase("This paragraph is mainly about …", "দিস প্যারাগ্রাফ ইজ মেইনলি অ্যাবাউট", "এই অনুচ্ছেদ মূলত … নিয়ে", "the main idea of this part is …",
         ("This paragraph is mainly about the risks.", "এই অনুচ্ছেদ মূলত ঝুঁকি নিয়ে।", "The main idea of this part is the dangers."), forms=["mainly", "dangers"])
L.phrase("the first sentence", "দ্য ফার্স্ট সেনটেন্স", "প্রথম বাক্য (প্রায়ই মূল ভাব থাকে)", "the opening sentence, which often has the main idea",
         ("Read the first sentence of each paragraph.", "প্রতিটা অনুচ্ছেদের প্রথম বাক্য পড়ুন।", "Look at the opening line of every part."), forms=["opening", "line"])
L.phrase("in other words", "ইন আদার ওয়ার্ডস", "অন্যভাবে বললে", "said in a different way",
         ("It is low-cost. In other words, it is cheap.", "এটা কম খরচের। অন্যভাবে বললে, সস্তা।", "It costs little; that means it is cheap."))
L.phrase("on the other hand", "অন দ্য আদার হ্যান্ড", "অন্যদিকে", "used to give the opposite side",
         ("The app is fast. On the other hand, it needs the internet.", "অ্যাপটা দ্রুত। অন্যদিকে, এর জন্য ইন্টারনেট লাগে।", "The app is fast, but it needs the internet."),
         forms=["side"])
L.phrase("not only … but also …", "নট ওনলি … বাট অলসো", "শুধু … নয়, … ও", "both this and that, not just one",
         ("It is not only cheap but also safe.", "এটা শুধু সস্তা নয়, নিরাপদও।", "It is not just cheap; it is safe too."))
L.phrase("the number of …", "দ্য নাম্বার অফ", "… এর সংখ্যা", "how many … there are",
         ("The number of users is growing.", "ব্যবহারকারীর সংখ্যা বাড়ছে।", "There are more and more users."))
L.phrase("for instance", "ফর ইনস্ট্যান্স", "যেমন, উদাহরণস্বরূপ", "for example",
         ("Many services are online, for instance tax forms.", "অনেক সেবা অনলাইনে, যেমন করের ফর্ম।", "Lots of services are on the internet, for example tax forms."),
         forms=["tax"])
L.phrase("it is clear that …", "ইট ইজ ক্লিয়ার দ্যাট", "এটা স্পষ্ট যে …", "we can easily see that …",
         ("It is clear that technology helps farmers.", "এটা স্পষ্ট যে প্রযুক্তি কৃষকদের সাহায্য করে।", "We can easily see that technology helps farmers."))

# ------------------------------------------------------------------ sentences
L = U.lesson("sentences", "বাক্য: relative clause দিয়ে লম্বা বাক্য", "Sentences: long sentences with relative clauses")
L.sentence("Mobile money is a service that lets people send money by phone.", "মোবাইল মানি ইজ আ সার্ভিস দ্যাট লেটস পিপল সেন্ড মানি বাই ফোন",
           "মোবাইল ব্যাংকিং এমন একটা সেবা যা দিয়ে মানুষ ফোনে টাকা পাঠাতে পারে।", "With mobile money, people can send money with their phones.",
           ("In Bangladesh, mobile money is a service that lets people send money by phone.", "বাংলাদেশে মোবাইল ব্যাংকিং এমন একটা সেবা যা দিয়ে মানুষ ফোনে টাকা পাঠাতে পারে।",
            "In Bangladesh, mobile money means people can send money with their phones."), forms=["lets"])
L.sentence("Farmers who live far from banks use agents.", "ফার্মার্স হু লিভ ফার ফ্রম ব্যাংকস ইউজ এজেন্টস", "যে কৃষকেরা ব্যাংক থেকে দূরে থাকেন, তাঁরা এজেন্ট ব্যবহার করেন।",
           "Agents help the farmers whose homes are a long way from a bank.",
           ("In rural areas, farmers who live far from banks use agents.", "গ্রামাঞ্চলে যে কৃষকেরা ব্যাংক থেকে দূরে থাকেন, তাঁরা এজেন্ট ব্যবহার করেন।",
            "In the countryside, agents help farmers whose homes are a long way from a bank."), forms=["whose"])
L.sentence("The village where my grandmother lives has no bank.", "দ্য ভিলেজ হোয়্যার মাই গ্র্যান্ডমাদার লিভস হ্যাজ নো ব্যাংক",
           "নানি যে গ্রামে থাকেন, সেখানে কোনো ব্যাংক নেই।", "There is no bank in my grandmother's village.",
           ("The village where my grandmother lives has no bank, but it has two agents.", "নানি যে গ্রামে থাকেন সেখানে কোনো ব্যাংক নেই, তবে দুজন এজেন্ট আছেন।",
            "There is no bank in my grandmother's village, but there are two agents."))
L.sentence("The app, which is free, has millions of users.", "দ্য অ্যাপ, হুইচ ইজ ফ্রি, হ্যাজ মিলিয়নস অফ ইউজার্স", "অ্যাপটা বিনা মূল্যের, আর এর লাখ লাখ ব্যবহারকারী।",
           "The app is free of charge, and many millions of people use it.",
           ("The government app, which is free, has millions of users.", "সরকারি অ্যাপটা বিনা মূল্যের, আর এর লাখ লাখ ব্যবহারকারী।",
            "The state app is free of charge, and many millions of people use it."), forms=["millions"])
L.sentence("Online forms have reduced waiting times.", "অনলাইন ফর্মস হ্যাভ রিডিউসড ওয়েটিং টাইমস", "অনলাইন ফর্ম অপেক্ষার সময় কমিয়েছে।",
           "People now wait less because forms are on the internet.",
           ("At the passport office, online forms have reduced waiting times.", "পাসপোর্ট অফিসে অনলাইন ফর্ম অপেক্ষার সময় কমিয়েছে।",
            "At the passport office, people now wait less because forms are on the internet."))
L.sentence("The main disadvantage is the risk of fraud.", "দ্য মেইন ডিসঅ্যাডভান্টেজ ইজ দ্য রিস্ক অফ ফ্রড", "প্রধান অসুবিধা হলো প্রতারণার ঝুঁকি।",
           "The biggest bad point is the danger of tricks.",
           ("For older users, the main disadvantage is the risk of fraud.", "বয়স্ক ব্যবহারকারীদের জন্য প্রধান অসুবিধা হলো প্রতারণার ঝুঁকি।",
            "For older users, the biggest bad point is the danger of tricks."), forms=["older"])

# ------------------------------------------------------------------ grammar
L = U.lesson(
    "grammar", "ব্যাকরণ: relative clause — who, which, that, where", "Grammar: relative clauses — who, which, that, where",
    explain=(
        "১) relative clause দুটো বাক্যকে জোড়ে, আর কোনো মানুষ বা জিনিস সম্পর্কে তথ্য দেয়। বাংলায় 'যে … সে' কাঠামো; ইংরেজিতে who/which/that বসে বিশেষ্যের ঠিক পরে।\n"
        "২) who = মানুষ: Farmers who live far from banks use agents। which = জিনিস: The app which I use is free। that = মানুষ বা জিনিস দুটোতেই চলে।\n"
        "৩) where = জায়গা: The village where my grandmother lives has no bank।\n"
        "৪) কমা দিয়ে বাড়তি তথ্য (which, who — that নয়): The app, which is free, has millions of users। কমা বাদ দিলেও মূল বাক্য পূর্ণ থাকে।\n"
        "৫) রিডিংয়ে লম্বা বাক্য ভাঙুন: মূল বাক্য (Farmers use agents) আর বাড়তি তথ্য (who live far from banks) আলাদা করে পড়ুন।\n"
        "৬) সাধারণ ভুল: 'Farmers which live' (ঠিক: who), 'The village which my grandmother lives' (ঠিক: where … lives বা which … lives in), "
        "'The man who he works here' (ঠিক: who works — he দুবার নয়)।",
        "1) A relative clause joins two sentences and gives information about a person or a thing. Bangla uses 'je … se'; English puts "
        "who/which/that right after the noun.\n"
        "2) who = people: Farmers who live far from banks use agents. which = things: The app which I use is free. that = people or things.\n"
        "3) where = places: The village where my grandmother lives has no bank.\n"
        "4) Extra information with commas (which, who — not that): The app, which is free, has millions of users. Without the commas part, "
        "the main sentence is still complete.\n"
        "5) In reading, break long sentences: read the main sentence (Farmers use agents) and the extra information (who live far from banks) "
        "separately.\n"
        "6) Common mistakes: 'Farmers which live' (right: who), 'The village which my grandmother lives' (right: where … lives, or which … "
        "lives in), 'The man who he works here' (right: who works — not he again)."),
    table=[["people", "who / that", "Farmers who live far from banks use agents."],
           ["things", "which / that", "The app which I use is free."],
           ["places", "where", "The village where she lives has no bank."]])
L.phrase("farmers who live far away", "ফার্মার্স হু লিভ ফার অ্যাওয়ে", "যে কৃষকেরা দূরে থাকেন (মানুষ → who)", "people → who",
         ("Farmers who live far away use agents.", "যে কৃষকেরা দূরে থাকেন, তাঁরা এজেন্ট ব্যবহার করেন।", "Agents help the farmers with homes a long way off."))
L.phrase("the app which I use", "দ্য অ্যাপ হুইচ আই ইউজ", "যে অ্যাপটা আমি ব্যবহার করি (জিনিস → which/that)", "things → which or that",
         ("The app which I use is very simple.", "যে অ্যাপটা আমি ব্যবহার করি সেটা খুব সহজ।", "My phone program is very simple."))
L.phrase("the village where she lives", "দ্য ভিলেজ হোয়্যার শি লিভস", "যে গ্রামে সে থাকে (জায়গা → where)", "places → where",
         ("The village where she lives is near the river.", "সে যে গ্রামে থাকে সেটা নদীর কাছে।", "Her village is close to the river."))
L.phrase("…, which is free, …", "হুইচ ইজ ফ্রি", "কমা দিয়ে বাড়তি তথ্য: যা বিনা মূল্যের", "extra information between commas",
         ("The service, which is free, is very popular.", "সেবাটা, যা বিনা মূল্যের, খুব জনপ্রিয়।", "The service is free of charge and many people like it."))
L.gap("grammar", "who, which বা where লিখুন।", "Write who, which or where.", "The woman ___ helped me works at the bank.", ["who", "that"],
      "মানুষ → who।", "A person → who.")
L.gap("grammar", "who, which বা where লিখুন।", "Write who, which or where.", "This is the town ___ I was born.", ["where"],
      "জায়গা → where।", "A place → where.")
L.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["The phone which I bought it is new.", "The phone which I bought is new.",
      "The phone who I bought is new."], 1, "which-এর পরে it আবার নয়।", "No it again after which.")
L.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["Students which study hard pass.", "Students who study hard pass.", "Students where study hard pass."], 1,
      "মানুষ → who।", "People → who.")

# ------------------------------------------------------------------ reading
L = U.lesson(
    "reading", "পড়া: মোবাইল ব্যাংকিং কীভাবে বাংলাদেশ বদলাল", "Reading: how mobile money changed Bangladesh",
    text=("HOW MOBILE MONEY CHANGED BANGLADESH\nA. Twenty years ago, millions of people in Bangladesh, especially in rural areas, did not "
          "have a bank account. Banks were far away, and opening an account needed many papers. Workers who moved to cities had to send "
          "money home with friends or by post, which was slow and not always safe.\nB. Mobile money services, which started around 2011, "
          "changed this. With a simple phone and an ID card, anyone could open an account in minutes. Today the number of users is more "
          "than 200 million accounts.\nC. The services are convenient and low-cost. A garment worker in Gazipur can send money to her "
          "mother in a village in seconds, and the mother can take the cash from an agent who lives nearby.\nD. However, there are risks. "
          "Some users, especially older people, are tricked into giving their PIN to strangers on the phone. Experts say that education is "
          "the best solution: users who understand the rules are much safer.",
          "মোবাইল ব্যাংকিং কীভাবে বাংলাদেশ বদলাল\nক. বিশ বছর আগে বাংলাদেশের লাখো মানুষের, বিশেষ করে গ্রামাঞ্চলে, ব্যাংক অ্যাকাউন্ট ছিল না। ব্যাংক ছিল দূরে, আর অ্যাকাউন্ট খুলতে "
          "অনেক কাগজ লাগত। শহরে যাওয়া শ্রমিকদের বন্ধু বা ডাকের মাধ্যমে বাড়িতে টাকা পাঠাতে হতো, যা ধীর আর সবসময় নিরাপদ ছিল না।\nখ. ২০১১ সালের দিকে শুরু হওয়া মোবাইল "
          "ব্যাংকিং সেবা এটা বদলে দিল। একটা সাধারণ ফোন আর পরিচয়পত্র দিয়ে যে কেউ কয়েক মিনিটে অ্যাকাউন্ট খুলতে পারত। আজ অ্যাকাউন্টের সংখ্যা ২০ কোটির বেশি।\n"
          "গ. সেবাগুলো সুবিধাজনক আর কম খরচের। গাজীপুরের একজন পোশাক শ্রমিক কয়েক সেকেন্ডে গ্রামে মায়ের কাছে টাকা পাঠাতে পারেন, আর মা কাছেই থাকা একজন এজেন্টের কাছ থেকে "
          "নগদ তুলে নিতে পারেন।\nঘ. তবে ঝুঁকিও আছে। কিছু ব্যবহারকারী, বিশেষ করে বয়স্করা, ফোনে অচেনা লোককে পিন বলে প্রতারিত হন। বিশেষজ্ঞরা বলেন শিক্ষাই সবচেয়ে ভালো সমাধান: "
          "যে ব্যবহারকারীরা নিয়ম বোঝেন, তাঁরা অনেক বেশি নিরাপদ।",
          "Twenty years ago many rural people had no bank account and sent money slowly. Mobile money (from about 2011) let anyone open an "
          "account with a phone and an ID; there are now over 200 million accounts. It is convenient and cheap, but older users can be "
          "tricked; experts say education is the best solution."))
L.noun("stranger", "স্ট্রেঞ্জার", "অচেনা মানুষ", "a person who is unknown to you",
       ("Never give your PIN to a stranger.", "কখনো অচেনা কাউকে পিন দেবেন না।", "Your PIN is only for you, not for an unknown person."),
       plural="strangers", forms=["unknown"])
L.noun("expert", "এক্সপার্ট", "বিশেষজ্ঞ", "a person who knows a lot about a subject",
       ("Experts say education is important.", "বিশেষজ্ঞরা বলেন শিক্ষা গুরুত্বপূর্ণ।", "People who know the subject well say teaching matters."),
       plural="experts", forms=["teaching", "matters"])
L.word("adv", "nearby", "নিয়ারবাই", "কাছেই", "close to here",
       ("There is an agent nearby.", "কাছেই একজন এজেন্ট আছেন।", "An agent is close to here."))
L.verb("trick", "ট্রিক", "ঠকানো, প্রতারণা করা", "to make someone believe something false",
       ("Some callers trick old people.", "কিছু কলার বয়স্কদের ঠকায়।", "Some people on the phone fool older people."),
       s3="tricks", ing="tricking", past="tricked", forms=["callers", "fool", "tricked"])
L.mcq("reading", "অনুচ্ছেদ D-র সবচেয়ে ভালো শিরোনাম কোনটা?", "Which is the best heading for paragraph D?",
      ["The history of mobile money", "Dangers and a possible answer", "Why the service is cheap"], 1,
      "D-তে ঝুঁকি (risks) আর সমাধান (education) — Dangers and a possible answer।", "D talks about risks and a solution (education).")
L.tf("reading", "মোবাইল ব্যাংকিং সেবা ২০১১ সালের দিকে শুরু হয়েছিল।", "Mobile money services started around 2011.", True,
     "অনুচ্ছেদ B: which started around 2011।", "Paragraph B: which started around 2011.")
L.mcq("reading", "বাক্য পূরণ (এক শব্দ): Experts believe that ___ is the best solution.", "Complete with ONE WORD: Experts believe that ___ is the best solution.",
      ["technology", "education", "money"], 1, "Experts say that education is the best solution — say = believe (প্যারাফ্রেজ)।",
      "Experts say that education is the best solution — say is paraphrased as believe.")

# ------------------------------------------------------------------ listening
L = U.lesson(
    "listening", "শোনা: শিরোনাম মেলানোর কৌশল (শিক্ষকের টিপস)", "Listening: a teacher's tips for matching headings",
    script=[
        ("Teacher", "Matching headings is a question type that many students find difficult. Here are three tips.",
         "শিরোনাম মেলানো এমন একটা প্রশ্নের ধরন যা অনেক ছাত্রছাত্রীর কাছে কঠিন। এই নিন তিনটা টিপস।", "Many students think heading questions are hard; here are three tips."),
        ("Teacher", "First, read the headings before the text, and underline the key word in each one.",
         "প্রথমত, লেখার আগে শিরোনামগুলো পড়ুন আর প্রতিটার মূল শব্দের নিচে দাগ দিন।", "One: read the headings first and mark the key word in each."),
        ("Teacher", "Second, read the first and the last sentence of each paragraph, because the main idea is often there.",
         "দ্বিতীয়ত, প্রতিটা অনুচ্ছেদের প্রথম আর শেষ বাক্য পড়ুন, কারণ মূল ভাব প্রায়ই সেখানে থাকে।", "Two: read the opening and closing lines, as the main idea is often there."),
        ("Teacher", "Third, be careful with headings that use a word from the text. They are often wrong, because they match only one detail.",
         "তৃতীয়ত, যে শিরোনামে লেখার কোনো শব্দ হুবহু আছে, সেগুলোতে সাবধান। এগুলো প্রায়ই ভুল, কারণ শুধু একটা খুঁটিনাটির সাথে মেলে।",
         "Three: watch out for headings with the same word as the text; they often fit only one small fact."),
        ("Teacher", "The right heading usually uses different words with the same meaning. In other words, look for a paraphrase.",
         "ঠিক শিরোনাম সাধারণত একই অর্থের অন্য শব্দ ব্যবহার করে। অন্যভাবে বললে, প্যারাফ্রেজ খুঁজুন।", "The correct heading often says the same idea in other words."),
    ])
L.phrase("Here are three tips.", "হিয়ার আর থ্রি টিপস", "এই নিন তিনটা পরামর্শ।", "Now I will give you three pieces of advice.",
         ("Want to read faster? Here are three tips.", "দ্রুত পড়তে চান? এই নিন তিনটা পরামর্শ।", "Do you want to read faster? Now I will give you three pieces of advice."),
         forms=["tips", "tip", "faster", "pieces"])
L.phrase("be careful with", "বি কেয়ারফুল উইথ", "… নিয়ে সাবধান থাকুন", "pay attention to the danger of",
         ("Be careful with numbers like thirteen and thirty.", "thirteen আর thirty-র মতো সংখ্যায় সাবধান থাকুন।", "Pay attention to numbers like thirteen and thirty."),
         forms=["attention", "pay"])
L.verb("match", "ম্যাচ", "মেলানো, মিলে যাওয়া", "to be the same as, or to put two things that go together",
       ("Match each heading with a paragraph.", "প্রতিটা শিরোনাম একটা অনুচ্ছেদের সাথে মেলান।", "Put each heading with the right part of the text."),
       s3="matches", ing="matching", past="matched")
L.listen("শুনুন: শিক্ষকের প্রথম পরামর্শ কী?", "Listen: what is the teacher's first tip?",
         "First, read the headings before the text, and underline the key word in each one.",
         ["read the text twice", "read the headings first and underline key words", "start with the last paragraph"], 1,
         "read the headings before the text, and underline the key word।", "read the headings before the text, and underline the key word.")
L.listen("শুনুন: মূল ভাব প্রায়ই কোথায় থাকে?", "Listen: where is the main idea often found?",
         "Second, read the first and the last sentence of each paragraph, because the main idea is often there.",
         ["in the middle sentence", "in the first and the last sentence", "in the heading"], 1,
         "the first and the last sentence।", "the first and the last sentence.")
L.listen("শুনুন: লেখার শব্দ হুবহু থাকা শিরোনাম কেমন?", "Listen: what about headings that use a word from the text?",
         "Third, be careful with headings that use a word from the text. They are often wrong, because they match only one detail.",
         ["They are always right.", "They are often wrong.", "They are the easiest."], 1, "They are often wrong।", "They are often wrong.")

# ------------------------------------------------------------------ writing
L = U.lesson(
    "writing", "লেখা: অনুচ্ছেদের সারাংশ প্যারাফ্রেজ করে", "Writing: summarise a paragraph in your own words",
    task=("উপরের লেখার অনুচ্ছেদ C আর D নিজের ভাষায় সংক্ষেপে লিখুন (প্রায় ৬০ শব্দ): লেখার হুবহু বাক্য কপি করবেন না — সমার্থক শব্দ ব্যবহার করুন (convenient → easy, "
          "low-cost → cheap)। অন্তত দুটো relative clause (who, which, where) আর একটা on the other hand / however রাখুন।",
          "Summarise paragraphs C and D of the text above in your own words (about 60 words): do not copy sentences from the text — use synonyms "
          "(convenient → easy, low-cost → cheap). Include at least two relative clauses (who, which, where) and one on the other hand / however."),
    min_words=60,
    checks=[(["who ", "which ", "where ", "that "], "relative clause", "A relative clause"),
            (["however", "on the other hand", "but "], "বিপরীত ভাব", "A contrast"),
            (["cheap", "easy", "simple", "quick", "fast"], "সমার্থক শব্দ (প্যারাফ্রেজ)", "Synonyms (paraphrase)"),
            (["fraud", "trick", "danger", "risk"], "ঝুঁকির কথা", "Mentions the risk"),
            (["education", "learn", "teach", "understand"], "সমাধানের কথা", "Mentions the solution")],
    model=("Mobile money is easy and cheap to use. For example, a factory worker who lives in Gazipur can send money to her family in a "
           "few seconds, and her mother can collect it from an agent who lives close by. On the other hand, the service has dangers. Some "
           "older users, who do not know the rules, give their PIN to strangers. Experts think that teaching people is the answer.",
           "মোবাইল ব্যাংকিং ব্যবহার সহজ আর সস্তা। যেমন, গাজীপুরে থাকা একজন কারখানা-শ্রমিক কয়েক সেকেন্ডে পরিবারের কাছে টাকা পাঠাতে পারেন, আর তাঁর মা কাছেই থাকা একজন এজেন্টের কাছ থেকে "
           "তা তুলতে পারেন। অন্যদিকে, সেবাটার ঝুঁকি আছে। নিয়ম না জানা কিছু বয়স্ক ব্যবহারকারী অচেনা লোককে পিন দিয়ে দেন। বিশেষজ্ঞরা মনে করেন মানুষকে শেখানোই সমাধান।",
           "A paraphrased summary: mobile money is easy and cheap (a worker sends money home in seconds), but older users who do not know the "
           "rules can be tricked; teaching people is the answer."),
    ai_feedback={"kind": "writing", "task": "t2"})
L.sentence("A worker who lives in Gazipur can send money in seconds.", "আ ওয়ার্কার হু লিভস ইন গাজীপুর ক্যান সেন্ড মানি ইন সেকেন্ডস",
           "গাজীপুরে থাকা একজন শ্রমিক কয়েক সেকেন্ডে টাকা পাঠাতে পারেন।", "A Gazipur worker can transfer money very fast.",
           ("For example, a worker who lives in Gazipur can send money in seconds.", "যেমন, গাজীপুরে থাকা একজন শ্রমিক কয়েক সেকেন্ডে টাকা পাঠাতে পারেন।",
            "For example, a Gazipur worker can transfer money very fast."))
L.sentence("Experts think that teaching people is the answer.", "এক্সপার্টস থিংক দ্যাট টিচিং পিপল ইজ দ্য আনসার", "বিশেষজ্ঞরা মনে করেন মানুষকে শেখানোই সমাধান।",
           "Specialists believe that education solves the problem.",
           ("To stop fraud, experts think that teaching people is the answer.", "প্রতারণা থামাতে বিশেষজ্ঞরা মনে করেন মানুষকে শেখানোই সমাধান।",
            "To stop tricks, specialists believe that education solves the problem."), forms=["specialists", "solves"])

# ------------------------------------------------------------------ speaking
L = U.lesson(
    "speaking", "বলা: প্রযুক্তি ও আপনার জীবন", "Speaking: technology and your life",
    task=("জোরে বলুন (প্রায় এক মিনিট): একটা প্রযুক্তি বা অ্যাপ যেটা আপনি প্রতিদিন ব্যবহার করেন — কী সেটা (relative clause দিয়ে), কীভাবে আপনার জীবন সহজ করেছে "
          "(দুটো সুবিধা), একটা অসুবিধা (on the other hand), আর বয়স্কদের জন্য একটা পরামর্শ।",
          "Say aloud (about one minute): a technology or an app you use every day — what it is (with a relative clause), how it makes your life "
          "easier (two advantages), one disadvantage (on the other hand) and one piece of advice for older people."),
    checks=[(["which", "that", "who"], "relative clause", "A relative clause"),
            (["advantage", "convenient", "easy", "save time", "saves time", "cheap"], "সুবিধা", "Advantages"),
            (["on the other hand", "however", "disadvantage"], "অসুবিধা", "A disadvantage"),
            (["should", "never", "always"], "পরামর্শ", "Advice"),
            (["every day", "nowadays", "these days"], "প্রতিদিনের ব্যবহার", "Daily use")],
    model=("I'd like to talk about a map app which I use every day. It's an app that shows the traffic in Dhaka, so it saves me a lot of time. "
           "Another advantage is that it's free. On the other hand, it uses a lot of mobile data and battery. My advice for older people is "
           "that they should ask a family member to set it up first.",
           "আমি একটা ম্যাপ অ্যাপের কথা বলতে চাই, যেটা আমি প্রতিদিন ব্যবহার করি। এটা ঢাকার যানজট দেখায়, তাই আমার অনেক সময় বাঁচে। আরেকটা সুবিধা হলো এটা বিনা মূল্যের। "
           "অন্যদিকে, এটা অনেক মোবাইল ডেটা আর ব্যাটারি খরচ করে। বয়স্কদের জন্য আমার পরামর্শ, প্রথমে পরিবারের কাউকে দিয়ে সেট করিয়ে নিন।",
           "The speaker describes a free map app that shows Dhaka traffic and saves time, notes it uses data and battery, and advises older "
           "people to get help setting it up."),
    ai_feedback={"kind": "speaking", "part": "p2"})
L.sentence("It's an app that shows the traffic in Dhaka.", "ইটস অ্যান অ্যাপ দ্যাট শোজ দ্য ট্রাফিক ইন ঢাকা", "এটা এমন একটা অ্যাপ যা ঢাকার যানজট দেখায়।",
           "The app tells you about the traffic jams in Dhaka.",
           ("I use a map. It's an app that shows the traffic in Dhaka.", "আমি একটা ম্যাপ ব্যবহার করি। এটা এমন একটা অ্যাপ যা ঢাকার যানজট দেখায়।",
            "I use a map; the app tells you about the traffic jams in Dhaka."), forms=["shows", "show", "jams"])
L.sentence("They should ask a family member to set it up.", "দে শুড আস্ক আ ফ্যামিলি মেম্বার টু সেট ইট আপ", "তাঁদের উচিত পরিবারের কাউকে দিয়ে এটা সেট করিয়ে নেওয়া।",
           "My advice is that someone in the family helps them start it.",
           ("For older people, they should ask a family member to set it up.", "বয়স্কদের উচিত পরিবারের কাউকে দিয়ে এটা সেট করিয়ে নেওয়া।",
            "For older people, my advice is that someone in the family helps them start it."), forms=["member", "set", "someone"])

# ------------------------------------------------------------------ unit test
T = U.test
T.mcq("vocab", "'paraphrase' মানে কী?", "What does 'paraphrase' mean?", ["একই কথা অন্য শব্দে / the same idea in other words",
      "হুবহু কপি / an exact copy", "উল্টো কথা / the opposite"], 0, "paraphrase = অন্য শব্দে একই কথা।", "paraphrase = the same idea in other words.")
T.mcq("vocab", "'low-cost'-এর সমার্থক কোনটা?", "Which is a synonym of 'low-cost'?", ["expensive", "cheap", "slow"], 1, "low-cost = cheap।", "low-cost = cheap.")
T.mcq("vocab", "'disadvantage' মানে কী?", "What does 'disadvantage' mean?", ["সুবিধা / a good point", "অসুবিধা / a bad point", "সমাধান / a solution"], 1,
      "disadvantage = অসুবিধা।", "disadvantage = a bad point.")
T.gap("grammar", "who, which বা where লিখুন।", "Write who, which or where.", "The app ___ I use is free.", ["which", "that"],
      "জিনিস → which/that।", "A thing → which/that.")
T.gap("grammar", "who, which বা where লিখুন।", "Write who, which or where.", "That is the shop ___ I bought my phone.", ["where"],
      "জায়গা → where।", "A place → where.")
T.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["The teacher who she helped me is kind.", "The teacher who helped me is kind.",
      "The teacher which helped me is kind."], 1, "who + ক্রিয়া, she আবার নয়।", "who + verb, no she again.")
T.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["My phone, that is new, is fast.", "My phone, which is new, is fast.", "My phone, who is new, is fast."], 1,
      "কমা দিয়ে বাড়তি তথ্যে which (that নয়)।", "Extra information with commas: which, not that.")
T.listen("শুনুন: অনুচ্ছেদটা মূলত কী নিয়ে?", "Listen: what is the paragraph mainly about?", "This paragraph is mainly about the history of the internet in Bangladesh.",
         ["the risks of the internet", "the history of the internet", "the price of phones"], 1, "mainly about the history।", "mainly about the history.")
T.listen("শুনুন: বক্তা কোন সুবিধার কথা বলছেন?", "Listen: which advantage does the speaker mention?", "The biggest advantage is that it saves time.",
         ["It is cheap.", "It saves time.", "It is safe."], 1, "it saves time।", "it saves time.")
T.listen("শুনুন: কতজন ব্যবহারকারী?", "Listen: how many users are there?", "The number of users has reached fifty million.",
         ["15 million", "50 million", "5 million"], 1, "fifty million = ৫ কোটি।", "fifty million.")
T.tf("reading", "পড়ুন: 'The service is not only cheap but also safe.' — বক্তব্য: 'The service is cheap but unsafe.'",
     "Read: 'The service is not only cheap but also safe.' — Statement: 'The service is cheap but unsafe.'", False,
     "লেখায় safe বলা আছে — unsafe উল্টো।", "The text says safe — unsafe is the opposite.")
T.mcq("reading", "পড়ুন: 'Online forms have reduced waiting times.' — কোন বাক্যটা একই অর্থ?",
      "Read: 'Online forms have reduced waiting times.' — Which sentence means the same?",
      ["People wait longer because of online forms.", "People wait less because of online forms.", "Online forms are slow."], 1,
      "reduced waiting times = কম অপেক্ষা।", "reduced waiting times = people wait less.")
T.type("writing", "দুটো বাক্য who দিয়ে জুড়ুন: 'I have a friend. She works in a bank.'", "Join with who: 'I have a friend. She works in a bank.'",
       ["I have a friend who works in a bank.", "I have a friend who works in a bank"], "I have a friend who works in a bank।", "I have a friend who works in a bank.")
T.order("writing", "শব্দ সাজিয়ে বাক্য বানান।", "Put the words in order to make a sentence.",
        ["The", "village", "where", "she", "lives", "is", "small."], "জায়গা + where + কর্তা + ক্রিয়া + বাকিটা।", "Place + where + subject + verb + the rest.")

if __name__ == "__main__":
    U.save()
