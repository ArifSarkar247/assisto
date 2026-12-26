from enlib import Unit

U = Unit(3, "পরিবার ও মানুষ", "Family and people",
         "পরিবারের সদস্যদের নাম বলতে পারবেন; কার কয়জন ভাইবোন বা সন্তান আছে জিজ্ঞেস করে উত্তর দিতে পারবেন (have, has); "
         "my, your, his, her, our, their আর 's দিয়ে কার জিনিস বা কার আত্মীয় বলতে পারবেন; সহজ বিশেষণ দিয়ে মানুষের চেহারা ও স্বভাব বর্ণনা করতে পারবেন।",
         "Name the people in your family; ask and answer how many brothers, sisters or children someone has (have, has); "
         "say whose family member or thing it is with my, your, his, her, our, their and 's; describe people with simple adjectives.")

# ------------------------------------------------------------------ vocab 1: family
L = U.lesson("vocab", "শব্দ: পরিবার", "Words: the family",
             intro=("বাংলায় চাচা, মামা, খালু, ফুপা — প্রত্যেকের আলাদা নাম। ইংরেজিতে এরা সবাই uncle; চাচি, মামি, খালা, ফুপু — সবাই aunt; "
                    "আর চাচাতো, মামাতো, খালাতো, ফুপাতো ভাইবোন সবাই cousin। কোন দিকের আত্মীয় বোঝাতে বলুন: my mother's brother (মামা)।",
                    "Bangla has a different word for each uncle and aunt. In English every one of them is an uncle or an aunt, and all "
                    "their children are cousins. To show which side, say: my mother's brother."))
L.noun("father", "ফাদার", "বাবা, আব্বা", "a man who has a child; your male parent",
       ("My father is a teacher.", "আমার বাবা একজন শিক্ষক।", "My dad's job is teaching."), plural="fathers")
L.noun("mother", "মাদার", "মা, আম্মা", "a woman who has a child; your female parent",
       ("My mother is a doctor.", "আমার মা একজন ডাক্তার।", "My mum works as a doctor."), plural="mothers")
L.noun("parents", "প্যারেন্টস", "মা-বাবা", "your mother and father together",
       ("My parents live in Rangpur.", "আমার মা-বাবা রংপুরে থাকেন।", "My mum and dad have their home in Rangpur."), plural="parents")
L.noun("brother", "ব্রাদার", "ভাই", "a boy or man with the same parents as you",
       ("I have one brother.", "আমার একজন ভাই আছে।", "There is a single boy in my family besides me."), plural="brothers")
L.noun("sister", "সিস্টার", "বোন", "a girl or woman with the same parents as you",
       ("My sister is a student.", "আমার বোন একজন ছাত্রী।", "My sister studies."), plural="sisters")
L.noun("son", "সান", "ছেলে (সন্তান)", "a male child of a parent",
       ("Their son is six years old.", "তাদের ছেলের বয়স ছয় বছর।", "Their boy's age is six."), plural="sons")
L.noun("daughter", "ডটার", "মেয়ে (সন্তান)", "a female child of a parent",
       ("Her daughter is a nurse.", "তার মেয়ে একজন নার্স।", "Her girl works as a nurse."), plural="daughters")
L.noun("husband", "হাজব্যান্ড", "স্বামী", "the man a woman is married to",
       ("Her husband is from Sylhet.", "তার স্বামী সিলেট থেকে এসেছেন।", "Her partner's home town is Sylhet."), plural="husbands")
L.noun("wife", "ওয়াইফ", "স্ত্রী", "the woman a man is married to",
       ("His wife is a teacher.", "তার স্ত্রী একজন শিক্ষিকা।", "His partner's job is teaching."), plural="wives")
L.noun("uncle", "আঙ্কেল", "চাচা, মামা, খালু, ফুপা — সবাই uncle", "the brother of your mother or father, or your aunt's husband",
       ("My uncle lives in Cumilla.", "আমার চাচা কুমিল্লায় থাকেন।", "My father's brother has his home in Cumilla."), plural="uncles")
L.noun("aunt", "আন্ট", "চাচি, মামি, খালা, ফুপু — সবাই aunt", "the sister of your mother or father, or your uncle's wife",
       ("My aunt is very kind.", "আমার খালা খুব ভালো মানুষ।", "My mother's sister is a nice person."), plural="aunts")
L.noun("cousin", "কাজিন", "চাচাতো, মামাতো, খালাতো বা ফুপাতো ভাই/বোন", "the child of your uncle or aunt",
       ("My cousin is my best friend.", "আমার খালাতো বোন আমার সবচেয়ে কাছের বন্ধু।", "My aunt's daughter is my closest friend."), plural="cousins")
L.noun("grandfather", "গ্র্যান্ডফাদার", "দাদা, নানা", "the father of your father or mother",
       ("My grandfather is seventy years old.", "আমার দাদার বয়স সত্তর বছর।", "My father's father is seventy."), plural="grandfathers")
L.noun("grandmother", "গ্র্যান্ডমাদার", "দাদি, নানি", "the mother of your father or mother",
       ("My grandmother lives with us.", "আমার দাদি আমাদের সাথে থাকেন।", "My father's mother shares our home."), plural="grandmothers")
L.noun("family", "ফ্যামিলি", "পরিবার", "parents, children and other relatives as a group",
       ("My family is big.", "আমার পরিবার বড়।", "There are a lot of people in my household."), plural="families")

# ------------------------------------------------------------------ vocab 2: describing people
L = U.lesson("vocab", "শব্দ: মানুষের বর্ণনা", "Words: describing people")
L.verb("have", "হ্যাভ", "থাকা (আমার আছে); he/she/it-এর সাথে has", "to own something or to be related to someone; has with he/she/it",
       ("I have two cousins.", "আমার দুজন কাজিন আছে।", "There are two cousins in my family."), s3="has", ing="having", past="had")
L.adj("tall", "টল", "লম্বা", "higher than most people", ("My brother is very tall.", "আমার ভাই খুব লম্বা।", "My brother is higher than most people."))
L.adj("short", "শর্ট", "খাটো; ছোট (চুল)", "lower than most people; also small in length",
      ("My grandmother is short.", "আমার দাদি খাটো।", "My grandmother is a small person."))
L.adj("young", "ইয়াং", "কম বয়সী, তরুণ", "at an early age of life", ("Our teacher is young.", "আমাদের শিক্ষক কম বয়সী।", "Our teacher is in his twenties."))
L.adj("old", "ওল্ড", "বয়স্ক; পুরনো", "having lived for many years; also used for things",
      ("My grandfather is old but very active.", "আমার দাদা বয়স্ক, কিন্তু খুব কর্মঠ।", "My grandfather has lived many years and still does a lot."))
L.adj("beautiful", "বিউটিফুল", "সুন্দর", "very nice to look at", ("Your sister is beautiful.", "তোমার বোন সুন্দর।", "Your sister is lovely to look at."))
L.adj("friendly", "ফ্রেন্ডলি", "মিশুক, বন্ধুসুলভ", "kind and easy to talk to", ("My uncle is friendly.", "আমার মামা মিশুক মানুষ।",
                                                                                   "My uncle is easy to talk to."))
L.adj("quiet", "কোয়ায়েট", "চুপচাপ, শান্ত", "speaking very little", ("My cousin is quiet.", "আমার কাজিন চুপচাপ।", "My cousin talks very little."))
L.adj("married", "ম্যারিড", "বিবাহিত", "having a husband or a wife", ("My sister is married.", "আমার বোন বিবাহিত।", "My sister has a husband."))
L.noun("hair", "হেয়ার", "চুল (গোনা যায় না — hairs নয়)", "what grows on your head; it stays singular here",
       ("My mother has long hair.", "আমার মায়ের লম্বা চুল।", "My mum's hair is long."))
L.noun("eye", "আই", "চোখ", "the part of the face you see with", ("She has big eyes.", "তার চোখ বড় বড়।", "Her eyes are large."), plural="eyes")
L.adj("black", "ব্ল্যাক", "কালো", "the darkest colour, like the night", ("He has black hair.", "তার চুল কালো।", "His hair is dark."))
L.adj("long", "লং", "লম্বা (দৈর্ঘ্যে)", "big from one end to the other", ("Her hair is long.", "তার চুল লম্বা।", "Her hair reaches far down."))

# ------------------------------------------------------------------ phrases
L = U.lesson("phrases", "বাক্যাংশ: পরিবার নিয়ে প্রশ্ন ও উত্তর", "Phrases: questions and answers about family")
L.phrase("How many brothers and sisters do you have?", "হাউ মেনি ব্রাদার্স অ্যান্ড সিস্টার্স ডু ইউ হ্যাভ",
         "আপনার কয়জন ভাইবোন?", "What is the number of brothers and sisters in your family?",
         ("Rafi, how many brothers and sisters do you have?", "রাফি, তোমার কয়জন ভাইবোন?", "Rafi, what is the number of your brothers and sisters?"))
L.phrase("I have two brothers and one sister.", "আই হ্যাভ টু ব্রাদার্স অ্যান্ড ওয়ান সিস্টার", "আমার দুই ভাই আর এক বোন।",
         "My family has two boys and a girl besides me.", ("I have two brothers and one sister, and I am the youngest.",
                                                           "আমার দুই ভাই আর এক বোন, আমি সবার ছোট।", "Besides me there are two boys and a girl; I am the baby of the family."))
L.phrase("Are you married?", "আর ইউ ম্যারিড", "আপনি কি বিবাহিত?", "Do you have a husband or a wife?",
         ("Excuse me, are you married?", "মাফ করবেন, আপনি কি বিবাহিত?", "Sorry, do you have a husband or a wife?"))
L.phrase("I have a son and a daughter.", "আই হ্যাভ আ সান অ্যান্ড আ ডটার", "আমার একটা ছেলে আর একটা মেয়ে।",
         "I am the parent of one boy and one girl.", ("I am married and I have a son and a daughter.", "আমি বিবাহিত, আমার একটা ছেলে আর একটা মেয়ে।",
                                                      "I have a wife, a boy and a girl."))
L.phrase("Who is this?", "হু ইজ দিস", "ইনি কে?", "Can you tell me this person's name?",
         ("Who is this in the photo?", "ছবিতে ইনি কে?", "Which person is this in the picture?"))
L.phrase("What is your mother's name?", "হোয়াট ইজ ইওর মাদার্স নেম", "আপনার মায়ের নাম কী?", "What do people call your mum?",
         ("Excuse me, what is your mother's name?", "মাফ করবেন, আপনার মায়ের নাম কী?", "Sorry, what is your mum called?"))
L.phrase("He looks like his father.", "হি লুকস লাইক হিজ ফাদার", "সে দেখতে তার বাবার মতো।", "His face is similar to his dad's face.",
         ("Sakib is tall. He looks like his father.", "সাকিব লম্বা। সে দেখতে তার বাবার মতো।", "Sakib is tall, just like his dad."))
L.phrase("I am an only child.", "আই অ্যাম অ্যান ওনলি চাইল্ড", "আমি মা-বাবার একমাত্র সন্তান।", "My parents have just one child: me.",
         ("I am an only child, so my cousins are like brothers.", "আমি একমাত্র সন্তান, তাই কাজিনরা আমার ভাইয়ের মতো।",
          "My parents have just me, so my cousins feel like brothers."))
L.phrase("We live together.", "উই লিভ টুগেদার", "আমরা একসাথে থাকি।", "We share one home.",
         ("My grandmother and my parents live together.", "আমার দাদি আর মা-বাবা একসাথে থাকেন।", "My grandmother shares a home with my parents."))
L.phrase("This is my family.", "দিস ইজ মাই ফ্যামিলি", "এ আমার পরিবার।", "Let me show you my relatives.",
         ("This is my family in Rajshahi.", "এ রাজশাহীতে আমার পরিবার।", "Here are my relatives in Rajshahi."))

# ------------------------------------------------------------------ sentences
L = U.lesson("sentences", "বাক্য: আমার পরিবার", "Sentences: my family")
L.sentence("My father is a farmer in Rangpur.", "মাই ফাদার ইজ আ ফার্মার ইন রংপুর", "আমার বাবা রংপুরে একজন কৃষক।",
           "My dad grows crops in Rangpur.", ("My father is a farmer in Rangpur and my mother is a teacher.",
                                               "আমার বাবা রংপুরে কৃষক আর মা শিক্ষিকা।", "My dad farms in Rangpur and my mum teaches."))
L.sentence("My sister's name is Mitu.", "মাই সিস্টার্স নেম ইজ মিতু", "আমার বোনের নাম মিতু।", "People call my sister Mitu.",
           ("My sister's name is Mitu and she is ten.", "আমার বোনের নাম মিতু, তার বয়স দশ।", "My sister is called Mitu and her age is ten."))
L.sentence("Our grandmother lives with us.", "আওয়ার গ্র্যান্ডমাদার লিভস উইথ আস", "আমাদের দাদি আমাদের সাথে থাকেন।",
           "Our father's mother shares our home.", ("Our grandmother lives with us in Dhanmondi.", "আমাদের দাদি ধানমন্ডিতে আমাদের সাথে থাকেন।",
                                                     "Our father's mother shares our home in Dhanmondi."))
L.sentence("My uncle has three children.", "মাই আঙ্কেল হ্যাজ থ্রি চিলড্রেন", "আমার চাচার তিনটা সন্তান।", "My father's brother is a parent of three.",
           ("My uncle has three children: two sons and a daughter.", "আমার চাচার তিন সন্তান: দুই ছেলে আর এক মেয়ে।",
            "My father's brother is a parent of two boys and a girl."))
L.sentence("Her husband is tall and friendly.", "হার হাজব্যান্ড ইজ টল অ্যান্ড ফ্রেন্ডলি", "তার স্বামী লম্বা আর মিশুক।",
           "The man she is married to is tall and easy to talk to.", ("Mina's husband is tall and friendly.", "মিনার স্বামী লম্বা আর মিশুক।",
                                                                       "The man Mina married is tall and easy to talk to."))
L.sentence("Their son is ten years old.", "দেয়ার সান ইজ টেন ইয়ার্স ওল্ড", "তাদের ছেলের বয়স দশ বছর।", "The age of their boy is ten.",
           ("Their son is ten years old and their daughter is seven.", "তাদের ছেলের বয়স দশ, মেয়ের সাত।", "Their boy is ten and their girl is seven."))
L.sentence("My brother is not married.", "মাই ব্রাদার ইজ নট ম্যারিড", "আমার ভাই এখনো বিয়ে করেনি।", "My brother has no wife.",
           ("My brother is not married, but my sister is.", "আমার ভাই বিয়ে করেনি, কিন্তু বোন বিবাহিত।", "My brother has no wife, but my sister has a husband."))
L.sentence("She has long black hair.", "শি হ্যাজ লং ব্ল্যাক হেয়ার", "তার লম্বা কালো চুল।", "Her hair is dark and goes far down.",
           ("My aunt is short and she has long black hair.", "আমার খালা খাটো, তার লম্বা কালো চুল।", "My aunt is a small woman with dark, long hair."))

# ------------------------------------------------------------------ grammar: possessives and have/has
L = U.lesson(
    "grammar", "ব্যাকরণ: my, his, her, 's আর have, has", "Grammar: my, his, her, 's and have, has",
    explain=(
        "১) কার জিনিস বা কার আত্মীয়: I → my, you → your, he → his, she → her, it → its, we → our, they → their। "
        "যেমন: my mother, your phone, our house।\n"
        "২) বাংলা 'তার' ছেলে-মেয়ে দুজনের জন্য, কিন্তু ইংরেজিতে আলাদা: ছেলের হলে his, মেয়ের হলে her। "
        "Rafi and his sister — Mina and her brother। 'Mina and his brother' ভুল।\n"
        "৩) নাম বা মানুষের পরে 's: Rafi's bag (রাফির ব্যাগ), my father's name (আমার বাবার নাম)। "
        "'the bag of Rafi' বা 'Rafi bag' বলবেন না।\n"
        "৪) have (আছে): I, you, we, they-এর সাথে have; he, she, it ও একজন মানুষের সাথে has। "
        "I have a brother. My uncle has three children. 'She have' বা 'My father have' ভুল।\n"
        "৫) প্রশ্ন ও না-বোধকে does/doesn't-এর পরে আবার have: Does she have a son? He doesn't have a car। 'Does she has' ভুল।",
        "1) To say whose: I → my, you → your, he → his, she → her, it → its, we → our, they → their. "
        "Example: my mother, your phone, our house.\n"
        "2) Bangla 'tar' is for a man or a woman, but English has his (a man's) and her (a woman's). "
        "Rafi and his sister — Mina and her brother. 'Mina and his brother' is wrong.\n"
        "3) Put 's after a name or a person: Rafi's bag, my father's name. Do not say 'the bag of Rafi' or 'Rafi bag'.\n"
        "4) have: I, you, we, they take have; he, she, it and one person take has. I have a brother. My uncle has three children. "
        "'She have' and 'My father have' are wrong.\n"
        "5) After does / doesn't use have again: Does she have a son? He doesn't have a car. 'Does she has' is wrong."),
    table=[["I", "my", "I have"], ["you", "your", "you have"], ["he", "his", "he has"], ["she", "her", "she has"],
           ["it", "its", "it has"], ["we", "our", "we have"], ["they", "their", "they have"], ["Rafi", "Rafi's", "Rafi has"]])
L.phrase("my bag · your bag", "মাই ব্যাগ · ইওর ব্যাগ", "আমার ব্যাগ · তোমার/আপনার ব্যাগ", "the bag that belongs to me · the one that belongs to you",
         ("This is my bag and that is your bag.", "এটা আমার ব্যাগ আর ওটা তোমার ব্যাগ।", "This bag belongs to me; that one belongs to you."))
L.phrase("his phone · her phone", "হিজ ফোন · হার ফোন", "তার (ছেলের) ফোন · তার (মেয়ের) ফোন", "a phone that belongs to a man · to a woman",
         ("Rafi has his phone and Mina has her phone.", "রাফির কাছে তার ফোন, মিনার কাছে তার ফোন।", "Each of them, Rafi and Mina, holds their own phone."))
L.phrase("our house · their house", "আওয়ার হাউস · দেয়ার হাউস", "আমাদের বাড়ি · তাদের বাড়ি", "the house that belongs to us · to them",
         ("Our house is small, but their house is big.", "আমাদের বাড়ি ছোট, কিন্তু তাদের বাড়ি বড়।", "We own a small house; they own a large one."))
L.phrase("Rafi's sister · my father's name", "রাফিজ সিস্টার · মাই ফাদার্স নেম", "রাফির বোন · আমার বাবার নাম — নাম বা মানুষের পরে 's",
         "'s after a name or a person shows whose it is",
         ("Rafi's sister is my friend.", "রাফির বোন আমার বন্ধু।", "The sister of Rafi is a friend of mine."))
L.phrase("I have · she has", "আই হ্যাভ · শি হ্যাজ", "আমার আছে · তার আছে — he, she, it-এর সাথে has",
         "have with I, you, we and they; has with he, she and it",
         ("I have a brother and she has two sisters.", "আমার একজন ভাই আছে, আর তার দুই বোন।", "There is one brother in my family and two sisters in hers."))
L.phrase("Does she have a son?", "ডাজ শি হ্যাভ আ সান", "তার কি ছেলে আছে? (does-এর পরে have, has নয়)", "a question with does uses have: is she the mother of a boy?",
         ("Does she have a son or a daughter?", "তার কি ছেলে, না মেয়ে?", "Is her child a boy or a girl?"))
L.gap("grammar", "have বা has লিখুন।", "Write have or has.", "Mina ___ two sisters.", ["has"],
      "Mina = she (একজন), তাই has।", "Mina = she (one person), so has.")
L.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["Her brother name is Rafi.", "Her brother's name is Rafi.", "She brother's name is Rafi."], 1,
      "তার (মেয়ের) = her, ভাইয়ের = brother's।", "Hers = her, the brother's name = brother's name.")
L.mcq("grammar", "নাদিয়া ও তার ভাই সম্পর্কে কোনটা ঠিক?", "Which is correct about Nadia and her brother?",
      ["Nadia and his brother are here.", "Nadia and her brother are here.", "Nadia and she brother are here."], 1,
      "নাদিয়া মেয়ে, তাই her brother।", "Nadia is a woman, so her brother.")
L.order("grammar", "শব্দ সাজিয়ে প্রশ্ন বানান।", "Put the words in order to make a question.", ["What", "is", "your", "father's", "name?"],
        "What + is + your father's name? — বাবার = father's।", "What + is + your father's name? — the father's name = father's name.")

# ------------------------------------------------------------------ reading
L = U.lesson(
    "reading", "পড়া: তাসনিমের পরিবার", "Reading: Tasnim's family",
    text=("My name is Tasnim. I live in Mirpur with my family. There are six people in my family: my grandmother, my parents, "
          "my two brothers and me. My father works in a bank. My mother is a nurse at a hospital. My brothers are Sakib and Rakib. "
          "Sakib is eighteen and Rakib is twelve. My grandmother is old, but she is very active. "
          "My uncle and aunt live in Cumilla. Their daughter, Anika, is my cousin and my best friend.",
          "আমার নাম তাসনিম। আমি পরিবারের সাথে মিরপুরে থাকি। আমার পরিবারে ছয়জন: দাদি, মা-বাবা, আমার দুই ভাই আর আমি। "
          "আমার বাবা একটা ব্যাংকে কাজ করেন। আমার মা একটা হাসপাতালের নার্স। আমার ভাইদের নাম সাকিব আর রাকিব। "
          "সাকিবের বয়স আঠারো, রাকিবের বারো। আমার দাদি বয়স্ক, কিন্তু খুব কর্মঠ। "
          "আমার চাচা-চাচি কুমিল্লায় থাকেন। তাঁদের মেয়ে আনিকা আমার কাজিন আর সবচেয়ে কাছের বন্ধু।",
          "Tasnim lives in Mirpur with her grandmother, her parents and her two brothers, Sakib (18) and Rakib (12). "
          "Her father works in a bank and her mother is a nurse. Her cousin Anika in Cumilla is her best friend."))
L.noun("nurse", "নার্স", "নার্স", "a person who looks after sick people in a hospital",
       ("My mother is a nurse.", "আমার মা একজন নার্স।", "My mum cares for sick people at work."), plural="nurses")
L.noun("hospital", "হসপিটাল", "হাসপাতাল", "a building where doctors and nurses help sick people",
       ("My aunt works at a hospital.", "আমার খালা একটা হাসপাতালে কাজ করেন।", "My aunt's job is in a place for sick people."), plural="hospitals")
L.adj("active", "অ্যাক্টিভ", "কর্মঠ, সচল", "busy and moving a lot", ("My grandmother is old but active.", "আমার দাদি বয়স্ক, কিন্তু কর্মঠ।",
                                                                     "My grandmother has lived many years but still does a lot."))
L.phrase("best friend", "বেস্ট ফ্রেন্ড", "সবচেয়ে কাছের বন্ধু", "the friend you like most",
         ("Anika is my best friend.", "আনিকা আমার সবচেয়ে কাছের বন্ধু।", "Of all my friends, I like Anika most."))
L.tf("reading", "তাসনিমের পরিবারে পাঁচজন।", "There are five people in Tasnim's family.", False,
     "লেখায় আছে There are six people — ছয়জন।", "The text says there are six people.")
L.mcq("reading", "আনিকা কে?", "Who is Anika?", ["Tasnim's cousin", "Tasnim's sister", "Tasnim's aunt"], 0,
      "Anika, is my cousin — সে তাসনিমের কাজিন।", "The text says Anika is my cousin.")
L.tf("reading", "তাসনিমের মা হাসপাতালে কাজ করেন।", "Tasnim's mother works at a hospital.", True,
     "My mother is a nurse at a hospital।", "My mother is a nurse at a hospital.")

# ------------------------------------------------------------------ listening
L = U.lesson(
    "listening", "শোনা: ফোনে পরিবারের ছবি", "Listening: a family photo on the phone",
    script=[
        ("A", "Who is this in the photo?", "ছবিতে ইনি কে?", "Which person is this in the picture?"),
        ("B", "This is my brother, Shahin.", "এ আমার ভাই, শাহিন।", "That is Shahin, my brother."),
        ("A", "He is very tall! How old is he?", "সে তো খুব লম্বা! তার বয়স কত?", "He is so tall! What is his age?"),
        ("B", "He is twenty-six, and he is married.", "তার বয়স ছাব্বিশ, আর সে বিবাহিত।", "His age is twenty-six and he has a wife."),
        ("A", "And who is the little girl?", "আর ছোট মেয়েটা কে?", "And the small girl — who is she?"),
        ("B", "That's his daughter, Joya. She is three.", "ও তার মেয়ে, জয়া। তার বয়স তিন।", "She is Joya, his girl; her age is three."),
        ("A", "She looks like her mother.", "সে দেখতে তার মায়ের মতো।", "Her face is like her mum's."),
        ("B", "Yes! Her mother is my sister-in-law, Lipi. She is from Sylhet.", "হ্যাঁ! তার মা আমার ভাবি, লিপি। সে সিলেটের মেয়ে।",
         "Right! Her mum, Lipi, is my brother's wife, and her home town is Sylhet."),
    ])
L.noun("photo", "ফটো", "ছবি (ক্যামেরা বা ফোনে তোলা)", "a picture you take with a camera or phone",
       ("This is a photo of my family.", "এটা আমার পরিবারের একটা ছবি।", "Here is a picture of my relatives."), plural="photos")
L.adj("little", "লিটল", "ছোট্ট", "small, often young", ("The little baby is my cousin.", "ছোট্ট বাচ্চাটা আমার কাজিন।", "That tiny child is my cousin."))
L.noun("sister-in-law", "সিস্টার-ইন-ল", "ভাবি; ননদ; শালি (ভাইয়ের স্ত্রী বা স্বামী/স্ত্রীর বোন)", "your brother's wife, or the sister of your husband or wife",
       ("My sister-in-law is from Sylhet.", "আমার ভাবি সিলেটের মেয়ে।", "My brother's wife has her home town in Sylhet."), plural="sisters-in-law")
L.listen("শুনুন: শাহিনের বয়স কত?", "Listen: how old is Shahin?", "He is twenty-six, and he is married.", ["26", "36", "62"], 0,
         "twenty-six = ২৬।", "twenty-six = 26.")
L.listen("শুনুন: জয়া কে?", "Listen: who is Joya?", "That's his daughter, Joya. She is three.", ["his sister", "his daughter", "his wife"], 1,
         "his daughter = তার মেয়ে।", "his daughter.")
L.listen("শুনুন: জয়ার মা কোথা থেকে এসেছেন?", "Listen: where is Joya's mother from?",
         "Her mother is my sister-in-law, Lipi. She is from Sylhet.", ["Dhaka", "Sylhet", "Khulna"], 1,
         "She is from Sylhet = সে সিলেটের।", "She is from Sylhet.")

# ------------------------------------------------------------------ writing
L = U.lesson(
    "writing", "লেখা: আমার পরিবার", "Writing: my family",
    task=("আপনার পরিবার নিয়ে ৫-৬টি বাক্য লিখুন: পরিবারে কয়জন, বাবা বা মা কী করেন, ভাইবোনের নাম ও বয়স, একজন আত্মীয়ের বর্ণনা। "
          "have/has আর his/her ঠিকভাবে ব্যবহার করুন।",
          "Write 5-6 sentences about your family: how many people, what your father or mother does, your brothers' or sisters' "
          "names and ages, and a description of one relative. Use have/has and his/her correctly."),
    min_words=30,
    checks=[(["there are", "people in my family", "we are"], "পরিবারে কয়জন লিখেছেন", "You wrote how many people are in your family"),
            (["my father", "my mother", "my parents"], "মা বা বাবার কথা লিখেছেন", "You wrote about your father or mother"),
            (["brother", "sister", "cousin"], "ভাইবোন বা কাজিনের কথা লিখেছেন", "You wrote about a brother, sister or cousin"),
            (["i have", "has"], "have/has ব্যবহার করেছেন", "You used have/has"),
            (["his", "her", "their", "'s"], "his/her/their বা 's ব্যবহার করেছেন", "You used his/her/their or 's")],
    model=("There are five people in my family. My father is a driver and my mother is a teacher. I have one brother and one sister. "
           "My brother's name is Rubel and he is fifteen years old. My sister is married and her husband is very friendly.",
           "আমার পরিবারে পাঁচজন। আমার বাবা গাড়িচালক আর মা শিক্ষিকা। আমার এক ভাই আর এক বোন। আমার ভাইয়ের নাম রুবেল, তার বয়স পনেরো বছর। "
           "আমার বোন বিবাহিত, আর তার স্বামী খুব মিশুক।",
           "A family of five: the father drives, the mother teaches; brother Rubel is fifteen, and the married sister has a friendly husband."))
L.sentence("There are five people in my family.", "দেয়ার আর ফাইভ পিপল ইন মাই ফ্যামিলি", "আমার পরিবারে পাঁচজন।",
           "My family has five members.", ("There are five people in my family, and we live in Badda.", "আমার পরিবারে পাঁচজন, আমরা বাড্ডায় থাকি।",
                                           "My family of five has its home in Badda."))
L.sentence("My brother has a son.", "মাই ব্রাদার হ্যাজ আ সান", "আমার ভাইয়ের একটা ছেলে আছে।", "My brother is the father of a boy.",
           ("My brother has a son, so I am an uncle.", "আমার ভাইয়ের একটা ছেলে আছে, তাই আমি চাচা।", "My brother is a dad, which makes me an uncle."))

# ------------------------------------------------------------------ speaking
L = U.lesson(
    "speaking", "বলা: পরিবারের ছবি দেখিয়ে পরিচয় দিন", "Speaking: show a family photo",
    task=("ফোনে পরিবারের একটা ছবি দেখিয়ে জোরে বলুন: তিনজন মানুষ কে (This is my …), তাঁদের বয়স, আর প্রত্যেকের একটা বর্ণনা "
          "(tall, young, kind …)। his/her আর he/she গুলিয়ে ফেলবেন না।",
          "Show a family photo on your phone and say aloud: who three people are (This is my …), their ages, and one description of "
          "each (tall, young, kind …). Do not mix up his/her and he/she."),
    checks=[(["this is my"], "পরিচয় দিয়েছেন (This is my …)", "You introduced someone (This is my …)"),
            (["he is", "she is", "he's", "she's"], "he/she ব্যবহার করেছেন", "You used he/she"),
            (["years old"], "বয়স বলেছেন", "You said an age"),
            (["tall", "short", "young", "old", "kind", "friendly", "beautiful", "quiet", "active"], "বর্ণনা দিয়েছেন", "You described someone"),
            (["his", "her"], "his/her ব্যবহার করেছেন", "You used his/her")],
    model=("This is my grandfather. He is seventy-two years old, but he is very active. This is my mother. She is forty-five years old "
           "and she is very kind. And this is my little cousin, Joya. Her hair is long and she is four years old.",
           "ইনি আমার দাদা। তাঁর বয়স বাহাত্তর বছর, কিন্তু খুব কর্মঠ। ইনি আমার মা। তাঁর বয়স পঁয়তাল্লিশ বছর, তিনি খুব দয়ালু। "
           "আর এ আমার ছোট্ট কাজিন জয়া। তার লম্বা চুল, বয়স চার বছর।",
           "The speaker shows a grandfather (72, active), a mother (45, kind) and a little cousin, Joya (4, long hair)."))
L.phrase("This is my grandfather.", "দিস ইজ মাই গ্র্যান্ডফাদার", "ইনি আমার দাদা।", "Let me introduce my father's father.",
         ("This is my grandfather. He is very old.", "ইনি আমার দাদা। তাঁর অনেক বয়স।", "Meet my father's father; he has lived many years."))
L.sentence("She is forty-five years old.", "শি ইজ ফোর্টি-ফাইভ ইয়ার্স ওল্ড", "তাঁর বয়স পঁয়তাল্লিশ বছর।", "Her age is forty-five.",
           ("My mother is kind. She is forty-five years old.", "আমার মা দয়ালু। তাঁর বয়স পঁয়তাল্লিশ বছর।", "My mum is a nice person; her age is forty-five."))

# ------------------------------------------------------------------ unit test
T = U.test
T.mcq("vocab", "'aunt' কে?", "Who is an 'aunt'?", ["চাচি, মামি, খালা বা ফুপু / your parent's sister or your uncle's wife",
                                                  "দাদা বা নানা / your parent's father", "কাজিন / your uncle's child"], 0,
      "aunt = চাচি, মামি, খালা, ফুপু — সবাই।", "aunt = any sister of your parents or your uncle's wife.")
T.mcq("vocab", "আপনার মামার ছেলে আপনার কী হয়?", "What is your mother's brother's son to you?", ["brother", "cousin", "uncle"], 1,
      "মামাতো ভাই = cousin।", "Your uncle's son is your cousin.")
T.mcq("vocab", "'tall'-এর উল্টো কোনটা?", "What is the opposite of 'tall'?", ["old", "short", "quiet"], 1,
      "tall (লম্বা) ↔ short (খাটো)।", "tall ↔ short.")
T.gap("grammar", "have বা has লিখুন।", "Write have or has.", "My parents ___ a small house.", ["have"],
      "my parents = they (একাধিক), তাই have।", "my parents = they, so have.")
T.gap("grammar", "his বা her লিখুন।", "Write his or her.", "Mina lives with ___ grandmother.", ["her"],
      "মিনা মেয়ে, তাই her।", "Mina is a woman, so her.")
T.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["Does he has a sister?", "Does he have a sister?", "Do he has a sister?"], 1,
      "does-এর পরে have।", "After does use have.")
T.listen("শুনুন: তার কয়জন ভাই?", "Listen: how many brothers does she have?", "I have three brothers and one sister.", ["1", "2", "3"], 2,
         "three brothers = তিন ভাই।", "three brothers.")
T.listen("শুনুন: লোকটির স্ত্রী কী কাজ করেন?", "Listen: what is the man's wife's job?", "My wife is a doctor. She works at a hospital in Khulna.",
         ["a nurse", "a teacher", "a doctor"], 2, "My wife is a doctor।", "My wife is a doctor.")
T.listen("শুনুন: রাফির বোনের নাম কী?", "Listen: what is Rafi's sister's name?", "Rafi's sister's name is Mukta. She is twelve.",
         ["Mitu", "Mukta", "Mina"], 1, "Rafi's sister's name is Mukta।", "Rafi's sister's name is Mukta.")
T.tf("reading", "পড়ুন: 'Jamal has two daughters. His wife is a teacher.' — জামালের দুই ছেলে।",
     "Read: 'Jamal has two daughters. His wife is a teacher.' — Jamal has two sons.", False,
     "two daughters = দুই মেয়ে, ছেলে নয়।", "two daughters, not sons.")
T.mcq("reading", "পড়ুন: 'Selim is Sumi's husband. Sumi's brother is Kamal.' — কামাল সেলিমের কী হয়?",
      "Read: 'Selim is Sumi's husband. Sumi's brother is Kamal.' — Who is Kamal to Selim?", ["his brother-in-law", "his son", "his uncle"], 0,
      "স্ত্রীর ভাই = brother-in-law (শালা)।", "Your wife's brother is your brother-in-law.")
T.type("writing", "ইংরেজিতে লিখুন: 'আমার একজন বোন আছে।'", "Write in English: 'I have a sister.'", ["I have a sister.", "I have one sister.", "I have a sister"],
       "I have a sister. — I-এর সাথে have।", "I have a sister. — I takes have.")
T.order("writing", "শব্দ সাজিয়ে বাক্য বানান।", "Put the words in order to make a sentence.", ["My", "mother's", "name", "is", "Parvin."],
        "My mother's name + is + নাম।", "My mother's name + is + the name.")

if __name__ == "__main__":
    U.save()
