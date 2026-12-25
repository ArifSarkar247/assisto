from enlib import Unit

U = Unit(2, "সংখ্যা, বয়স, ফোন নম্বর ও টাকা", "Numbers, age, phone numbers and taka",
         "০ থেকে ১০০ এবং hundred, thousand পর্যন্ত গুনতে পারবেন; বয়স বলতে ও জিজ্ঞেস করতে পারবেন; ফোন নম্বর অঙ্ক ধরে ধরে বলতে "
         "ও বুঝতে পারবেন; দোকানে দাম জিজ্ঞেস করে টাকায় দাম বুঝতে পারবেন; এক আর একাধিক জিনিসের জন্য নামের সঠিক রূপ (book, books) ব্যবহার করতে পারবেন।",
         "Count from 0 to 100 and use hundred and thousand; ask and say ages; say and understand phone numbers digit by digit; "
         "ask prices in a shop and understand prices in taka; use the right noun form for one and for more than one (book, books).")

# ------------------------------------------------------------------ vocab 1: numbers
L = U.lesson("vocab", "শব্দ: সংখ্যা", "Words: numbers",
             intro=("দাম, বয়স, ফোন নম্বর, বাসের নম্বর — সব জায়গায় সংখ্যা লাগে। সবচেয়ে বড় ফাঁদ: thirteen (১৩) আর thirty (৩০), "
                    "fifteen (১৫) আর fifty (৫০)। -teen-এ শেষের অংশ লম্বা ও জোরে (থার্টিন), -ty-তে প্রথম অংশ জোরে (থার্টি)।",
                    "Prices, ages, phone numbers, bus numbers — numbers are everywhere. The biggest trap: thirteen (13) and thirty (30), "
                    "fifteen (15) and fifty (50). In -teen the end is long and strong (thir-TEEN); in -ty the start is strong (THIR-ty)."))
L.word("num", "one", "ওয়ান", "এক (১)", "the number 1",
       ("I have one brother.", "আমার একজন ভাই আছে।", "There is just a single brother in my family."))
L.word("num", "two", "টু", "দুই (২)", "the number 2",
       ("Two teas, please.", "দুই কাপ চা, দয়া করে।", "A pair of teas, please."))
L.word("num", "three", "থ্রি", "তিন (৩)", "the number 3",
       ("I have three sisters.", "আমার তিন বোন আছে।", "There are three girls in my family besides me."))
L.word("num", "eleven", "ইলেভেন", "এগারো (১১)", "the number 11",
       ("Eleven students are in my class.", "আমার ক্লাসে এগারোজন ছাত্রছাত্রী।", "My class has eleven students."))
L.word("num", "twelve", "টুয়েলভ", "বারো (১২)", "the number 12, also called a dozen",
       ("I have twelve eggs.", "আমার কাছে বারোটা ডিম আছে।", "There are twelve eggs with me."))
L.word("num", "thirteen", "থার্টিন", "তেরো (১৩)", "the number 13 — the stress is on -teen",
       ("My sister is thirteen years old.", "আমার বোনের বয়স তেরো বছর।", "My sister's age is thirteen."))
L.word("num", "thirty", "থার্টি", "ত্রিশ (৩০)", "the number 30 — the stress is on thir-",
       ("The rickshaw is thirty taka.", "রিকশাভাড়া ত্রিশ টাকা।", "You pay thirty taka for the rickshaw."))
L.word("num", "fourteen", "ফোর্টিন", "চৌদ্দ (১৪)", "the number 14",
       ("My brother is fourteen years old.", "আমার ভাইয়ের বয়স চৌদ্দ বছর।", "My brother's age is fourteen."))
L.word("num", "forty", "ফোর্টি", "চল্লিশ (৪০) — বানানে u নেই (fourty ভুল)", "the number 40 — spelt without u",
       ("My father is forty years old.", "আমার বাবার বয়স চল্লিশ বছর।", "My father's age is forty."))
L.word("num", "fifteen", "ফিফটিন", "পনেরো (১৫)", "the number 15",
       ("My cousin is fifteen years old.", "আমার কাজিনের বয়স পনেরো বছর।", "My cousin's age is fifteen."))
L.word("num", "fifty", "ফিফটি", "পঞ্চাশ (৫০)", "the number 50",
       ("One kilo of potatoes is fifty taka.", "এক কেজি আলু পঞ্চাশ টাকা।", "Potatoes cost fifty taka a kilo."))
L.word("num", "twenty-five", "টুয়েন্টি-ফাইভ", "পঁচিশ (২৫) — দশক আর একক মাঝে হাইফেন দিয়ে", "the number 25, written with a hyphen",
       ("I am twenty-five years old.", "আমার বয়স পঁচিশ বছর।", "My age is twenty-five."))
L.word("num", "hundred", "হান্ড্রেড", "একশো (১০০) — two hundred, কখনো two hundreds নয়", "the number 100; two hundred keeps the same form",
       ("The bag is two hundred taka.", "ব্যাগটা দুইশো টাকা।", "You pay two hundred taka for the bag."))
L.word("num", "thousand", "থাউজ্যান্ড", "হাজার (১,০০০)", "the number 1,000",
       ("This phone is ten thousand taka.", "এই ফোনটা দশ হাজার টাকা।", "The price of this mobile is ten thousand taka."))
L.phrase("one hundred thousand", "ওয়ান হান্ড্রেড থাউজ্যান্ড", "এক লাখ (১,০০,০০০) — ইংরেজিতে বলে one hundred thousand",
         "100,000; in Bangladesh people also say one lakh",
         ("The fridge is one hundred thousand taka.", "ফ্রিজটা এক লাখ টাকা।", "The price of the fridge is one lakh taka."))
L.word("num", "million", "মিলিয়ন", "দশ লাখ (১০,০০,০০০); ১ কোটি = ten million", "the number 1,000,000; ten million is one crore",
       ("Dhaka has many million people.", "ঢাকায় কয়েক কোটি মানুষ থাকে।", "A huge number of people live in Dhaka."))

# ------------------------------------------------------------------ vocab 2: age, phone, money
L = U.lesson("vocab", "শব্দ: বয়স, ফোন ও টাকা", "Words: age, phone and money")
L.noun("year", "ইয়ার", "বছর", "a period of twelve months",
       ("My son is six years old.", "আমার ছেলের বয়স ছয় বছর।", "My son's age is six."), plural="years")
L.noun("age", "এজ", "বয়স", "how many years old someone is",
       ("Please write your age here.", "দয়া করে এখানে আপনার বয়স লিখুন।", "Write how old you are in this box."), plural="ages")
L.noun("number", "নাম্বার", "সংখ্যা, নম্বর", "a figure such as 7 or 25; also a phone number",
       ("What is your number?", "আপনার নম্বর কত?", "Which phone number can I call?"), plural="numbers")
L.noun("money", "মানি", "টাকা-পয়সা", "what you use to buy things", ("I have no money today.", "আজ আমার কাছে টাকা নেই।",
                                                                 "My wallet is empty today; I have nothing to pay with."))
L.noun("taka", "টাকা", "টাকা (বাংলাদেশের মুদ্রা) — বহুবচনেও taka, takas নয়", "the money of Bangladesh; the plural is also taka",
       ("It is ten taka.", "এটা দশ টাকা।", "The price is ten taka."), plural="taka")
L.noun("price", "প্রাইস", "দাম", "how much money you pay for something",
       ("The price is good.", "দামটা ভালো।", "That is a fair amount to pay."), plural="prices")
L.adj("cheap", "চিপ", "সস্তা", "low in price", ("Potatoes are cheap today.", "আজ আলু সস্তা।", "Potatoes cost little today."))
L.adj("expensive", "এক্সপেনসিভ", "দামি", "high in price", ("This phone is expensive.", "এই ফোনটা দামি।", "This mobile costs a lot."))
L.verb("buy", "বাই", "কেনা", "to get something by paying money",
       ("I buy eggs and potatoes here.", "আমি এখান থেকে ডিম আর আলু কিনি।", "I get my eggs and potatoes in this place."), s3="buys", ing="buying", past="bought")
L.verb("pay", "পে", "টাকা দেওয়া, দাম দেওয়া", "to give money for something",
       ("I pay the shopkeeper.", "আমি দোকানদারকে টাকা দিই।", "I give the money to the shop owner."),
       s3="pays", ing="paying", past="paid")
L.noun("child", "চাইল্ড", "শিশু, সন্তান — বহুবচন children", "a young boy or girl; the plural is children",
       ("They have one child.", "তাদের একটা সন্তান।", "That couple has a single son or daughter."), plural="children")
L.noun("person", "পার্সন", "মানুষ, ব্যক্তি — বহুবচন people", "one man, woman or child; the plural is people",
       ("Only one person is here.", "এখানে মাত্র একজন মানুষ আছে।", "There is just a single human here."), plural="people")
L.noun("box", "বক্স", "বাক্স", "a container with flat sides", ("I have two boxes.", "আমার দুটো বাক্স আছে।",
                                                           "There is a pair of boxes with me."), plural="boxes")
L.noun("baby", "বেবি", "ছোট বাচ্চা, শিশু", "a very young child", ("The babies are very small.", "বাচ্চাগুলো খুব ছোট।", "The little ones are tiny."), plural="babies")

# ------------------------------------------------------------------ phrases
L = U.lesson("phrases", "বাক্যাংশ: বয়স, ফোন নম্বর ও দাম", "Phrases: age, phone numbers and prices")
L.phrase("How old are you?", "হাউ ওল্ড আর ইউ", "আপনার বয়স কত?", "What is your age?",
         ("Hi, Sakib! How old are you?", "হাই সাকিব! তোমার বয়স কত?", "Hello, Sakib! What is your age?"))
L.phrase("I am twenty years old.", "আই অ্যাম টুয়েন্টি ইয়ার্স ওল্ড", "আমার বয়স বিশ বছর। (I have twenty years ভুল)",
         "My age is twenty.", ("I am twenty years old and I am a student.", "আমার বয়স বিশ বছর, আমি একজন ছাত্র।",
                               "My age is twenty and I study."))
L.phrase("What is your phone number?", "হোয়াট ইজ ইওর ফোন নাম্বার", "আপনার ফোন নম্বর কত?", "Which number can I call you on?",
         ("Excuse me, what is your phone number?", "শুনছেন, আপনার ফোন নম্বর কত?", "Sorry, which number can I call you on?"))
L.phrase("My number is 01711 234567.", "মাই নাম্বার ইজ জিরো ওয়ান সেভেন ওয়ান ওয়ান, টু থ্রি ফোর ফাইভ সিক্স সেভেন",
         "আমার নম্বর 01711 234567।", "You can call me on 01711 234567.",
         ("Hello, Rafi! My number is 01711 234567.", "হ্যালো রাফি! আমার নম্বর 01711 234567।", "Hi, Rafi! You can reach me on 01711 234567."))
L.phrase("double five", "ডাবল ফাইভ", "দুটো পাঁচ পরপর (৫৫) — ফোন নম্বরে একই অঙ্ক দুবার থাকলে", "two fives in a row (55), said in phone numbers",
         ("My number is zero one seven double five.", "আমার নম্বর ০১৭৫৫।", "The digits of my number are zero, one, seven, five and five."))
L.phrase("Can you say that again, please?", "ক্যান ইউ সে দ্যাট অ্যাগেইন, প্লিজ", "আরেকবার বলবেন, দয়া করে?",
         "Could you repeat it, please?", ("Sorry, can you say that again, please?", "দুঃখিত, আরেকবার বলবেন, দয়া করে?",
                                          "Sorry, could you repeat it, please?"))
L.phrase("How much is it?", "হাউ মাচ ইজ ইট", "এটার দাম কত?", "What is the price?",
         ("This bag is nice. How much is it?", "ব্যাগটা সুন্দর। দাম কত?", "I like this bag. What is the price?"))
L.phrase("It's 250 taka.", "ইটস টু হান্ড্রেড অ্যান্ড ফিফটি টাকা", "এটা ২৫০ টাকা।", "The price is 250 taka.",
         ("The bag? It's 250 taka.", "ব্যাগটা? এটা ২৫০ টাকা।", "That bag costs 250 taka."))
L.phrase("That's too expensive.", "দ্যাটস টু এক্সপেনসিভ", "এটা খুব বেশি দামি।", "The price is higher than I want to pay.",
         ("Five hundred taka? That's too expensive.", "পাঁচশো টাকা? খুব বেশি দাম।", "Five hundred taka is more than I want to pay."))
L.phrase("Can I pay with bKash?", "ক্যান আই পে উইথ বিকাশ", "আমি কি বিকাশে টাকা দিতে পারি?", "Is it OK to use bKash for the money?",
         ("Can I pay with bKash or Nagad?", "আমি কি বিকাশ বা নগদে টাকা দিতে পারি?", "Is it OK to use bKash or Nagad?"))

# ------------------------------------------------------------------ sentences
L = U.lesson("sentences", "বাক্য: বয়স, দাম ও নম্বর", "Sentences: ages, prices and numbers")
L.sentence("Mina is nineteen years old.", "মিনা ইজ নাইনটিন ইয়ার্স ওল্ড", "মিনার বয়স উনিশ বছর।", "Mina's age is nineteen.",
           ("Mina is nineteen years old and her brother is fifteen.", "মিনার বয়স উনিশ বছর, তার ভাইয়ের পনেরো।",
            "Mina's age is nineteen; her brother's age is fifteen."))
L.sentence("The rickshaw is 60 taka.", "দ্য রিকশা ইজ সিক্সটি টাকা", "রিকশাভাড়া ৬০ টাকা।", "You pay 60 taka for the rickshaw ride.",
           ("The rickshaw is 60 taka to New Market.", "নিউ মার্কেট পর্যন্ত রিকশাভাড়া ৬০ টাকা।", "A rickshaw to New Market costs 60 taka."))
L.sentence("Twelve eggs are 150 taka.", "টুয়েলভ এগস আর ওয়ান হান্ড্রেড অ্যান্ড ফিফটি টাকা", "বারোটা ডিম ১৫০ টাকা।",
           "A dozen eggs cost 150 taka.", ("Twelve eggs are 150 taka today.", "আজ বারোটা ডিম ১৫০ টাকা।", "Today a dozen eggs cost 150 taka."))
L.sentence("There are 40 students in my class.", "দেয়ার আর ফোর্টি স্টুডেন্টস ইন মাই ক্লাস", "আমার ক্লাসে ৪০ জন ছাত্রছাত্রী।",
           "My class has 40 students.", ("There are 40 students in my class and one teacher.", "আমার ক্লাসে ৪০ জন ছাত্রছাত্রী আর একজন শিক্ষক।",
                                         "My class has 40 students and a single teacher."))
L.sentence("My phone number is 01819 456789.", "মাই ফোন নাম্বার ইজ জিরো ওয়ান এইট ওয়ান নাইন, ফোর ফাইভ সিক্স সেভেন এইট নাইন",
           "আমার ফোন নম্বর 01819 456789।", "You can reach me on 01819 456789.",
           ("Mina, my phone number is 01819 456789.", "মিনা, আমার ফোন নম্বর 01819 456789।", "Mina, you can reach me on 01819 456789."))
L.sentence("I have two children.", "আই হ্যাভ টু চিলড্রেন", "আমার দুটো সন্তান।", "I am the parent of a son or daughter and one more.",
           ("I have two children, a son and a daughter.", "আমার দুটো সন্তান, একটা ছেলে আর একটা মেয়ে।", "I am a parent of a boy and a girl."))
L.sentence("This bag is 1,200 taka.", "দিস ব্যাগ ইজ ওয়ান থাউজ্যান্ড টু হান্ড্রেড টাকা", "এই ব্যাগটা ১,২০০ টাকা।",
           "The price of this bag is 1,200 taka.", ("This bag is 1,200 taka, but that bag is cheap.", "এই ব্যাগটা ১,২০০ টাকা, কিন্তু ওই ব্যাগটা সস্তা।",
                                                    "This bag costs 1,200 taka; the other one costs little."))
L.sentence("Three people are in the shop.", "থ্রি পিপল আর ইন দ্য শপ", "দোকানে তিনজন মানুষ আছে।", "The shop has three customers inside.",
           ("Three people are in the shop now.", "এখন দোকানে তিনজন মানুষ আছে।", "At the moment the shop has three people inside."))

# ------------------------------------------------------------------ grammar: plural nouns
L = U.lesson(
    "grammar", "ব্যাকরণ: এক আর একাধিক — book, books", "Grammar: one and more than one — book, books",
    explain=(
        "১) বাংলায় সংখ্যার পরে নাম বদলায় না: 'দুইটা বই'। ইংরেজিতে একের বেশি হলে নামের রূপ বদলায়: one book, two books। "
        "'two book' বা 'many student' ভুল।\n"
        "২) বেশিরভাগ নামের শেষে -s: book → books, friend → friends।\n"
        "৩) শেষে s, x, sh, ch থাকলে -es: bus → buses, box → boxes, class → classes।\n"
        "৪) ব্যঞ্জন + y থাকলে y বাদ দিয়ে -ies: city → cities, baby → babies। কিন্তু স্বর + y হলে শুধু -s: boy → boys।\n"
        "৫) কয়েকটা নিজের মতো বদলায় — মুখস্থ করুন: man → men, woman → women, child → children, person → people।\n"
        "৬) taka-র বহুবচন নেই: one taka, fifty taka — 'fifty takas' ভুল। hundred আর thousand-ও সংখ্যার পরে বদলায় না: two hundred, five thousand।\n"
        "৭) one-এর পরে এক রূপ: one book; a/an-এর পরেও এক রূপ: a book — 'a books' ভুল।",
        "1) Bangla does not change the noun after a number ('duita boi'). English changes the noun for more than one: "
        "one book, two books. 'two book' and 'many student' are wrong.\n"
        "2) Most nouns add -s: book → books, friend → friends.\n"
        "3) After s, x, sh, ch add -es: bus → buses, box → boxes, class → classes.\n"
        "4) Consonant + y: drop y, add -ies: city → cities, baby → babies. Vowel + y just adds -s: boy → boys.\n"
        "5) Some change in their own way — learn them: man → men, woman → women, child → children, person → people.\n"
        "6) taka has no plural: one taka, fifty taka — 'fifty takas' is wrong. hundred and thousand do not change after a number: "
        "two hundred, five thousand.\n"
        "7) After one use the singular: one book; after a/an too: a book — 'a books' is wrong."),
    table=[["one (একটা)", "two, many (একাধিক)", "rule"], ["book", "books", "+ s"], ["bus, box", "buses, boxes", "+ es"],
           ["city, baby", "cities, babies", "y → ies"], ["man, woman", "men, women", "own form"],
           ["child, person", "children, people", "own form"], ["taka", "taka", "no change"]])
L.phrase("one book · two books", "ওয়ান বুক · টু বুকস", "একটা বই · দুটো বই — বেশিরভাগ নামের শেষে -s",
         "most nouns add -s when there is more than one",
         ("I have one book, but Rafi has two books.", "আমার একটা বই আছে, কিন্তু রাফির দুটো বই আছে।", "Rafi owns a pair of books; I own a single one."))
L.phrase("one bus · two buses", "ওয়ান বাস · টু বাসেস", "একটা বাস · দুটো বাস — s, x, sh, ch-এর পরে -es",
         "after s, x, sh or ch add -es",
         ("Two buses are at the station.", "স্টেশনে দুটো বাস আছে।", "A pair of buses is waiting at the station."))
L.phrase("one city · two cities", "ওয়ান সিটি · টু সিটিজ", "একটা শহর · দুটো শহর — ব্যঞ্জন + y হলে -ies",
         "a consonant before y: change y to -ies",
         ("Dhaka and Khulna are two big cities.", "ঢাকা আর খুলনা দুটো বড় শহর।", "Dhaka and Khulna are both large towns."))
L.phrase("one child · two children", "ওয়ান চাইল্ড · টু চিলড্রেন", "একটা শিশু · দুটো শিশু — নিজের মতো রূপ (man → men, woman → women)",
         "some plurals have their own form: child, children",
         ("My aunt has one child and my uncle has three children.", "আমার খালার একটা সন্তান আর মামার তিনটা সন্তান।",
          "My aunt is the mother of a single child; my uncle is the father of three."))
L.phrase("one person · five people", "ওয়ান পার্সন · ফাইভ পিপল", "একজন মানুষ · পাঁচজন মানুষ — person-এর বহুবচন people",
         "the plural of person is people",
         ("Five people are in my family.", "আমার পরিবারে পাঁচজন মানুষ।", "My family has five members."))
L.phrase("one taka · ten taka", "ওয়ান টাকা · টেন টাকা", "এক টাকা · দশ টাকা — taka-র কোনো -s নেই",
         "taka stays the same for more than one",
         ("The pen is ten taka.", "কলমটা দশ টাকা।", "That pen costs ten taka."))
L.gap("grammar", "বন্ধনীর শব্দের সঠিক রূপ লিখুন: (child)", "Write the correct form of the word in brackets: (child)",
      "I have two ___.", ["children"], "child-এর বহুবচন children — childs নয়।", "The plural of child is children, not childs.")
L.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["three book", "three books", "three bookes"], 1,
      "তিনের পরে বহুবচন; book-এ শুধু -s।", "After three use the plural; book just adds -s.")
L.mcq("grammar", "দোকানদার দাম বলছেন — কোনটা ঠিক?", "The shopkeeper says the price — which is correct?",
      ["It's 100 takas.", "It's 100 taka.", "It's 100 takaes."], 1,
      "taka-র বহুবচন নেই: 100 taka।", "taka has no plural: 100 taka.")
L.order("grammar", "শব্দ সাজিয়ে বাক্য বানান।", "Put the words in order to make a sentence.", ["Four", "people", "live", "here."],
        "four-এর পরে person নয়, people।", "After four use people, not person.")

# ------------------------------------------------------------------ reading
L = U.lesson(
    "reading", "পড়া: শুক্রবারের বাজার", "Reading: the Friday bazaar",
    text=("Rafi is twenty-three years old. He is a student in Dhaka. Every Friday he goes to the bazaar with his mother. "
          "Today they buy rice, eggs and vegetables. One kilo of rice is 70 taka. Twelve eggs are 150 taka. "
          "The vegetables are cheap today, only 80 taka. The total is 300 taka. Rafi pays the shopkeeper with bKash. "
          "His mother is happy, because the prices are good. Then they take a rickshaw home. The rickshaw is 50 taka.",
          "রাফির বয়স তেইশ বছর। সে ঢাকায় একজন ছাত্র। প্রতি শুক্রবার সে মায়ের সাথে বাজারে যায়। আজ তারা চাল, ডিম আর সবজি কেনে। "
          "এক কেজি চাল ৭০ টাকা। বারোটা ডিম ১৫০ টাকা। আজ সবজি সস্তা, মাত্র ৮০ টাকা। মোট ৩০০ টাকা। রাফি দোকানদারকে বিকাশে টাকা দেয়। "
          "তার মা খুশি, কারণ দাম ভালো। তারপর তারা রিকশায় বাসায় ফেরে। রিকশাভাড়া ৫০ টাকা।",
          "Rafi, a 23-year-old student, shops at the bazaar with his mother every Friday. Rice, eggs and vegetables cost "
          "300 taka in all, and he pays with bKash. The rickshaw home costs 50 taka."))
L.phrase("every Friday", "এভরি ফ্রাইডে", "প্রতি শুক্রবার", "on each Friday of the week",
         ("I buy eggs every Friday.", "আমি প্রতি শুক্রবার ডিম কিনি।", "Each Friday I get eggs."))
L.noun("kilo", "কিলো", "কেজি", "a kilogram, 1,000 grams", ("Two kilos of potatoes, please.", "দুই কেজি আলু, দয়া করে।", "I would like a pair of kilos of potatoes."), plural="kilos")
L.noun("total", "টোটাল", "মোট", "all the amounts added together",
       ("The total is 500 taka.", "মোট ৫০০ টাকা।", "Everything together costs 500 taka."), plural="totals")
L.noun("shopkeeper", "শপকিপার", "দোকানদার", "a person who has a shop and sells things",
       ("The shopkeeper is very kind.", "দোকানদার খুব ভালো মানুষ।", "The man who runs the shop is nice."), plural="shopkeepers")
L.tf("reading", "রাফির বয়স ২৩ বছর।", "Rafi is 23 years old.", True,
     "লেখায় আছে twenty-three years old = ২৩ বছর।", "The text says twenty-three years old.")
L.mcq("reading", "বারোটা ডিমের দাম কত?", "How much are twelve eggs?", ["50 taka", "150 taka", "300 taka"], 1,
      "Twelve eggs are 150 taka।", "Twelve eggs are 150 taka.")
L.tf("reading", "রাফি দোকানদারকে ক্যাশ টাকা দেয়।", "Rafi pays the shopkeeper in cash.", False,
     "লেখায় আছে, রাফি দোকানদারকে বিকাশে টাকা দেয়।", "The text says he pays with bKash.")

# ------------------------------------------------------------------ listening
L = U.lesson(
    "listening", "শোনা: মোবাইলের দোকানে নতুন সিম", "Listening: a new SIM card at a mobile shop",
    script=[
        ("A", "Hello! What is your name, please?", "হ্যালো! আপনার নাম কী, দয়া করে?", "Hi! Can you tell me your name?"),
        ("B", "My name is Polash Sarkar.", "আমার নাম পলাশ সরকার।", "I am Polash Sarkar."),
        ("A", "How old are you, Mr Sarkar?", "জনাব সরকার, আপনার বয়স কত?", "What is your age, Mr Sarkar?"),
        ("B", "I am thirty-four years old.", "আমার বয়স ৩৪ বছর।", "My age is 34."),
        ("A", "And what is your phone number now?", "আর এখন আপনার ফোন নম্বর কত?", "Which number do you use at the moment?"),
        ("B", "It's 01552 908877. Zero one double five two, nine zero eight, double eight, double seven.",
         "নম্বর 01552 908877।", "The number is 01552 908877."),
        ("A", "Thank you. The new SIM card is 300 taka.", "ধন্যবাদ। নতুন সিম কার্ড ৩০০ টাকা।", "Thanks. The new SIM costs 300 taka."),
        ("B", "Can I pay with bKash?", "আমি কি বিকাশে টাকা দিতে পারি?", "Is bKash OK for the money?"),
        ("A", "Of course. Please fill in this form too.", "অবশ্যই। দয়া করে এই ফর্মটাও পূরণ করুন।", "Sure. Please complete this paper as well."),
    ])
L.noun("SIM card", "সিম কার্ড", "সিম কার্ড", "the small chip in a phone that gives it a number",
       ("This is my new SIM card.", "এটা আমার নতুন সিম কার্ড।", "I got this phone chip recently."), plural="SIM cards")
L.phrase("Of course.", "অফ কোর্স", "অবশ্যই।", "Yes, certainly.",
         ("Can I pay with bKash? Of course.", "আমি কি বিকাশে দিতে পারি? অবশ্যই।", "Is bKash OK? Yes, certainly."))
L.noun("form", "ফর্ম", "ফর্ম (পূরণ করার কাগজ)", "a paper with boxes where you write your details",
       ("Please write your name on the form.", "দয়া করে ফর্মে আপনার নাম লিখুন।", "Put your name on the paper with boxes, please."),
       plural="forms")
L.listen("শুনুন: পলাশের বয়স কত?", "Listen: how old is Polash?", "I am thirty-four years old.", ["24", "34", "43"], 1,
         "thirty-four = ৩৪।", "thirty-four = 34.")
L.listen("শুনুন: তার ফোন নম্বর কোনটা?", "Listen: which is his phone number?",
         "It's 01552 908877. Zero one double five two, nine zero eight, double eight, double seven.",
         ["01552 908877", "01525 908877", "01552 980877"], 0,
         "double five = ৫৫, double eight = ৮৮, double seven = ৭৭।", "double five = 55, double eight = 88, double seven = 77.")
L.listen("শুনুন: নতুন সিম কার্ডের দাম কত?", "Listen: how much is the new SIM card?", "Thank you. The new SIM card is 300 taka.",
         ["30 taka", "300 taka", "3,000 taka"], 1, "three hundred = ৩০০।", "three hundred = 300.")

# ------------------------------------------------------------------ writing
L = U.lesson(
    "writing", "লেখা: নিজের তথ্য ও আজকের কেনাকাটা", "Writing: my details and today's shopping",
    task=("৫টি বাক্য লিখুন: আপনার নাম, বয়স (years old দিয়ে), ফোন নম্বর, কোথায় থাকেন, আর আজ কী কিনলেন ও দাম কত টাকা। "
          "সংখ্যার পরে নামের বহুবচন খেয়াল করুন।",
          "Write 5 sentences: your name, your age (with years old), your phone number, where you live, and something you buy "
          "today with its price in taka. Watch the plural after numbers."),
    min_words=25,
    checks=[(["my name is", "i am", "i'm"], "নাম লিখেছেন", "You wrote your name"),
            (["years old"], "বয়স লিখেছেন (years old)", "You wrote your age (years old)"),
            (["number is", "phone number"], "ফোন নম্বর লিখেছেন", "You wrote your phone number"),
            (["i live in"], "কোথায় থাকেন লিখেছেন", "You wrote where you live"),
            (["taka"], "দাম টাকায় লিখেছেন", "You wrote a price in taka")],
    model=("My name is Ruma Begum. I am thirty-two years old. My phone number is 01913 552244. I live in Mohammadpur. "
           "Today I buy two kilos of potatoes for 60 taka.",
           "আমার নাম রুমা বেগম। আমার বয়স বত্রিশ বছর। আমার ফোন নম্বর 01913 552244। আমি মোহাম্মদপুরে থাকি। "
           "আজ আমি ৬০ টাকায় দুই কেজি আলু কিনি।",
           "Ruma Begum, 32, lives in Mohammadpur; her number is 01913 552244, and today she buys potatoes for 60 taka."))
L.sentence("I am thirty years old.", "আই অ্যাম থার্টি ইয়ার্স ওল্ড", "আমার বয়স ত্রিশ বছর।", "My age is thirty.",
           ("I am thirty years old and my wife is twenty-eight.", "আমার বয়স ত্রিশ বছর, আর আমার স্ত্রীর আটাশ।",
            "My age is thirty; my wife's age is twenty-eight."))
L.sentence("Two kilos of potatoes are 60 taka.", "টু কিলোস অফ পটেটোজ আর সিক্সটি টাকা", "দুই কেজি আলু ৬০ টাকা।",
           "You pay 60 taka for two kilos of potatoes.", ("Today two kilos of potatoes are 60 taka.", "আজ দুই কেজি আলু ৬০ টাকা।",
                                                          "At the bazaar today, potatoes cost 60 taka for two kilos."))

# ------------------------------------------------------------------ speaking
L = U.lesson(
    "speaking", "বলা: দোকানে দরদাম করুন", "Speaking: ask the price in a shop",
    task=("দোকানে একটা জিনিসের দাম জিজ্ঞেস করুন (How much is it?), দাম বেশি হলে বলুন, কম দামে রাজি হতে বলুন, "
          "তারপর কীভাবে টাকা দেবেন বলুন এবং ধন্যবাদ দিন।",
          "In a shop, ask the price of something (How much is it?), say if it is too expensive, ask for a lower price, "
          "then say how you will pay and say thank you."),
    checks=[(["how much"], "দাম জিজ্ঞেস করেছেন", "You asked the price"),
            (["taka"], "টাকার অঙ্ক বলেছেন", "You said an amount in taka"),
            (["too expensive", "expensive"], "দাম বেশি বলেছেন", "You said it is expensive"),
            (["can i pay", "i pay", "bkash", "nagad", "cash"], "কীভাবে টাকা দেবেন বলেছেন", "You said how you pay"),
            (["thank you", "thanks"], "ধন্যবাদ দিয়েছেন", "You said thank you")],
    model=("Excuse me, how much is this bag? Eight hundred taka? That's too expensive. Please make it six hundred taka. "
           "OK, thank you. Can I pay with bKash?",
           "শুনছেন, এই ব্যাগটার দাম কত? আটশো টাকা? খুব বেশি দাম। দয়া করে ছয়শো টাকা করুন। ঠিক আছে, ধন্যবাদ। আমি কি বিকাশে টাকা দিতে পারি?",
           "A buyer asks the price of a bag, says eight hundred taka is too much, offers six hundred taka and asks to pay with bKash."))
L.phrase("Please make it 400 taka.", "প্লিজ মেক ইট ফোর হান্ড্রেড টাকা", "দয়া করে ৪০০ টাকা করুন।", "Can you lower the price to 400 taka, please?",
         ("It's 500? Please make it 400 taka.", "৫০০? দয়া করে ৪০০ টাকা করুন।", "Is it 500? Can you lower it to 400 taka?"))
L.phrase("Here you are.", "হিয়ার ইউ আর", "এই নিন। (কিছু হাতে দেওয়ার সময়)", "words you say when you give something to someone",
         ("Here you are, 400 taka.", "এই নিন, ৪০০ টাকা।", "Take this, it is 400 taka."))

# ------------------------------------------------------------------ unit test
T = U.test
T.mcq("vocab", "'forty' কত?", "What number is 'forty'?", ["14", "40", "44"], 1,
      "forty = ৪০; fourteen = ১৪।", "forty = 40; fourteen = 14.")
T.mcq("vocab", "১৫ ইংরেজিতে কী?", "What is 15 in English?", ["fifty", "fifteen", "five"], 1,
      "fifteen = ১৫, fifty = ৫০।", "fifteen = 15, fifty = 50.")
T.mcq("vocab", "'expensive' মানে কী?", "What does 'expensive' mean?", ["দামি / high in price", "সস্তা / low in price", "মোট / all together"], 0,
      "expensive = দামি।", "expensive = high in price.")
T.gap("grammar", "বন্ধনীর শব্দের সঠিক রূপ লিখুন: (box)", "Write the correct form of the word in brackets: (box)",
      "There are three ___ on the table.", ["boxes"], "x-এর পরে -es: boxes।", "After x add -es: boxes.")
T.gap("grammar", "বন্ধনীর শব্দের সঠিক রূপ লিখুন: (woman)", "Write the correct form of the word in brackets: (woman)",
      "Two ___ are at the door.", ["women"], "woman-এর বহুবচন women।", "The plural of woman is women.")
T.mcq("grammar", "বয়স বলতে কোনটা ঠিক?", "Which sentence gives an age correctly?",
      ["I have twenty years.", "I am twenty years old.", "I am twenty year old."], 1,
      "বয়স বলতে be + years old: I am twenty years old।", "For age use be + years old: I am twenty years old.")
T.listen("শুনুন: দাম কত?", "Listen: what is the price?", "This shirt is four hundred and fifty taka.", ["405 taka", "450 taka", "540 taka"], 1,
         "four hundred and fifty = ৪৫০।", "four hundred and fifty = 450.")
T.listen("শুনুন: নম্বরটা কোনটা?", "Listen: which is the number?", "My number is zero one seven double one, three four double six.",
         ["01711 3466", "01771 3466", "01711 3446"], 0, "double one = ১১, double six = ৬৬।", "double one = 11, double six = 66.")
T.listen("শুনুন: মেয়েটির বয়স কত?", "Listen: how old is the girl?", "My daughter is thirteen years old.", ["13", "30", "3"], 0,
         "thirteen = ১৩ (শেষের -teen জোরে)।", "thirteen = 13 (strong -teen).")
T.tf("reading", "পড়ুন: 'Onions: 50 taka a kilo. Potatoes: 30 taka a kilo.' — আলু পেঁয়াজের চেয়ে সস্তা।",
     "Read: 'Onions: 50 taka a kilo. Potatoes: 30 taka a kilo.' — Potatoes are cheaper than onions.", True,
     "আলু ৩০ টাকা, পেঁয়াজ ৫০ টাকা — আলু সস্তা।", "Potatoes are 30 taka and onions 50 taka, so potatoes are cheaper.")
T.mcq("reading", "পড়ুন: 'Name: Selim Khan. Age: 45. Phone: 01611 223344.' — সেলিমের বয়স কত?",
      "Read: 'Name: Selim Khan. Age: 45. Phone: 01611 223344.' — How old is Selim?", ["44", "45", "54"], 1,
      "Age = বয়স: 45।", "Age: 45.")
T.type("writing", "ইংরেজিতে লিখুন: 'এটার দাম কত?'", "Write in English: 'How much is it?'", ["How much is it?", "How much is it"],
       "How much is it?", "How much is it?")
T.order("writing", "শব্দ সাজিয়ে প্রশ্ন বানান।", "Put the words in order to make a question.", ["How", "old", "are", "you?"],
        "How old + be + কর্তা?", "How old + be + subject?")

if __name__ == "__main__":
    U.save()
