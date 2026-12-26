from enlib import Unit

U = Unit(6, "রাইটিং টাস্ক ১: চার্ট ও গ্রাফের বর্ণনা", "Writing Task 1: describing charts and graphs",
         "লাইন গ্রাফ, বার চার্ট বা টেবিলের মূল প্রবণতা (বাড়া, কমা, স্থির থাকা) বর্ণনা করতে পারবেন; সংখ্যা ও তুলনা ঠিকভাবে লিখতে পারবেন "
         "(from … to …, by, twice as many); টাস্ক ১-এর কাঠামো মেনে (ভূমিকা, overview, বিবরণ) প্রায় ১৫০ শব্দের রিপোর্ট লিখতে পারবেন।",
         "Describe the main trends of a line graph, a bar chart or a table (rise, fall, stay the same); write numbers and comparisons "
         "correctly (from … to …, by, twice as many); write a report of about 150 words in the Task 1 structure (introduction, overview, details).")

# ------------------------------------------------------------------ vocab 1: trends
L = U.lesson("vocab", "শব্দ: প্রবণতা — বাড়া, কমা, স্থির থাকা", "Words: trends — rise, fall, stay the same",
             intro=("টাস্ক ১-এ একই শব্দ বারবার না লিখে বিকল্প শব্দ ব্যবহার করুন: increase / rise / grow, decrease / fall / drop। এই ইউনিটের সব সংখ্যা Assisto-র বানানো উদাহরণ।",
                    "In Task 1 do not repeat one word; use alternatives: increase / rise / grow, decrease / fall / drop. All figures in this "
                    "unit are Assisto's own example numbers."))
L.verb("rise", "রাইজ", "বাড়া, ওঠা", "to go up",
       ("Prices rose in 2022.", "২০২২ সালে দাম বেড়েছিল।", "Prices went up in 2022."), s3="rises", ing="rising", past="rose", forms=["risen"])
L.verb("fall", "ফল", "কমা, নেমে যাওয়া (সংখ্যা)", "to go down",
       ("The number of visitors fell in the rainy season.", "বর্ষায় দর্শনার্থীর সংখ্যা কমে গিয়েছিল।", "Fewer people visited in the monsoon."),
       s3="falls", ing="falling", past="fell", forms=["fallen", "fewer"])
L.verb("drop", "ড্রপ", "হঠাৎ কমে যাওয়া", "to fall, often quickly",
       ("Sales dropped by 10 percent.", "বিক্রি ১০ শতাংশ কমে গিয়েছিল।", "Sales went down by 10 percent."), s3="drops", ing="dropping", past="dropped",
       forms=["sales"])
L.verb("decrease", "ডিক্রিজ", "কমা, হ্রাস পাওয়া", "to become smaller in number",
       ("The use of letters decreased over the years.", "বছরের পর বছর চিঠির ব্যবহার কমেছে।", "People wrote fewer letters as time passed."),
       s3="decreases", ing="decreasing", past="decreased", forms=["passed"])
L.phrase("remain stable", "রিমেইন স্টেবল", "স্থির থাকা", "to stay at the same level",
         ("The price of rice remained stable in 2023.", "২০২৩ সালে চালের দাম স্থির ছিল।", "The price of rice stayed at one level in 2023."),
         forms=["remained", "stable"])
L.verb("double", "ডাবল", "দ্বিগুণ হওয়া", "to become two times bigger",
       ("The number of users doubled in five years.", "পাঁচ বছরে ব্যবহারকারীর সংখ্যা দ্বিগুণ হয়েছে।", "In five years the number of users became two times bigger."),
       s3="doubles", ing="doubling", past="doubled")
L.noun("peak", "পিক", "সর্বোচ্চ বিন্দু", "the highest point",
       ("Visitors reached a peak in December.", "ডিসেম্বরে দর্শনার্থী সর্বোচ্চে পৌঁছায়।", "The number of visitors was highest in December."), plural="peaks",
       forms=["highest"])
L.noun("trend", "ট্রেন্ড", "প্রবণতা", "the general direction of change",
       ("The main trend is upward.", "মূল প্রবণতা ঊর্ধ্বমুখী।", "In general the numbers go up."), plural="trends", forms=["upward", "general"])
L.adj("sharp", "শার্প", "হঠাৎ ও বড় (পরিবর্তন)", "big and fast",
      ("There was a sharp rise in prices.", "দামে হঠাৎ বড় বৃদ্ধি হয়েছিল।", "Prices went up a lot and fast."), forms=["sharply"])
L.adj("gradual", "গ্র্যাজুয়াল", "ধীরে ধীরে", "slow and steady",
      ("There was a gradual increase in users.", "ব্যবহারকারী ধীরে ধীরে বেড়েছিল।", "The number of users went up slowly and steadily."),
      forms=["gradually", "steadily", "increase"])
L.adj("slight", "স্লাইট", "সামান্য", "small",
      ("There was a slight fall in 2020.", "২০২০ সালে সামান্য কমেছিল।", "The number went down a little in 2020."), forms=["slightly"])
L.word("adv", "sharply", "শার্পলি", "হঠাৎ অনেকটা", "quickly and by a lot",
       ("The price of onions rose sharply.", "পেঁয়াজের দাম হঠাৎ অনেক বেড়ে গিয়েছিল।", "Onions became much more expensive very fast."))
L.word("adv", "steadily", "স্টেডিলি", "স্থিরভাবে, একটানা", "at an even speed, without stopping",
       ("The number of students grew steadily.", "ছাত্রছাত্রীর সংখ্যা একটানা বেড়েছে।", "The number of students went up at an even speed."),
       forms=["even", "stopping"])

# ------------------------------------------------------------------ vocab 2: charts and numbers
L = U.lesson("vocab", "শব্দ: চার্ট, সংখ্যা ও তুলনা", "Words: charts, numbers and comparisons",
             intro=("চার্টের ধরন চিনুন: line graph, bar chart, pie chart, table। শতাংশ, অনুপাত আর তুলনার শব্দ রিপোর্টে খুব কাজে লাগে।",
                    "Know the chart types: line graph, bar chart, pie chart, table. Words for percentages, proportions and comparisons are "
                    "very useful in a report."))
L.noun("line graph", "লাইন গ্রাফ", "রেখাচিত্র", "a chart with lines that show change over time",
       ("The line graph shows internet users from 2015 to 2025.", "রেখাচিত্রটা ২০১৫ থেকে ২০২৫ পর্যন্ত ইন্টারনেট ব্যবহারকারী দেখায়।",
        "The chart with lines gives internet users between 2015 and 2025."), plural="line graphs")
L.noun("bar chart", "বার চার্ট", "স্তম্ভচিত্র", "a chart with bars of different heights",
       ("The bar chart compares five cities.", "স্তম্ভচিত্রটা পাঁচটা শহরের তুলনা করে।", "The chart with bars puts five cities side by side."),
       plural="bar charts", forms=["bars", "heights", "side"])
L.noun("pie chart", "পাই চার্ট", "বৃত্তচিত্র", "a round chart divided into parts like a cake",
       ("The pie chart shows how families spend their money.", "বৃত্তচিত্রটা দেখায় পরিবারগুলো টাকা কীভাবে খরচ করে।", "The round chart gives how families use their money."),
       plural="pie charts", forms=["round", "divided", "cake", "parts"])
L.noun("table", "টেবল", "সারণি, টেবিল (তথ্যের)", "information in rows and columns",
       ("The table gives the price of rice in four years.", "সারণিতে চার বছরের চালের দাম দেওয়া আছে।", "The rows and columns show the rice price in four years."),
       plural="tables", forms=["rows", "columns"])
L.noun("figure", "ফিগার", "সংখ্যা, পরিসংখ্যান", "a number in a report",
       ("The figure for 2025 is the highest.", "২০২৫ সালের সংখ্যাটা সবচেয়ে বেশি।", "The number for 2025 is the biggest."), plural="figures")
L.noun("proportion", "প্রোপোরশন", "অনুপাত, অংশ", "a part of a whole, often as a percentage",
       ("A large proportion of students use phones to study.", "ছাত্রছাত্রীদের একটা বড় অংশ পড়ার জন্য ফোন ব্যবহার করে।", "Many of the students study with phones."),
       plural="proportions", forms=["whole", "percentage"])
L.noun("period", "পিরিয়ড", "সময়কাল", "a length of time",
       ("Over the period, the number doubled.", "পুরো সময়কালে সংখ্যাটা দ্বিগুণ হয়েছিল।", "During this time the number became two times bigger."),
       plural="periods", forms=["doubled", "double"])
L.verb("compare", "কম্পেয়ার", "তুলনা করা", "to show how two or more things are the same or different",
       ("The chart compares men and women.", "চার্টটা পুরুষ ও নারীর তুলনা করে।", "The chart shows men and women side by side."),
       s3="compares", ing="comparing", past="compared", forms=["men", "women"])
L.verb("show", "শো", "দেখানো", "to let people see something",
       ("The graph shows a clear rise.", "গ্রাফটা একটা স্পষ্ট বৃদ্ধি দেখায়।", "In the graph you can see numbers going up clearly."),
       s3="shows", ing="showing", past="showed", forms=["shown", "graph", "clearly"])
L.phrase("twice as many", "টোয়াইস অ্যাজ মেনি", "দ্বিগুণ (গোনা যায় এমন)", "two times the number",
         ("There were twice as many users in 2025 as in 2020.", "২০২০-এর তুলনায় ২০২৫-এ দ্বিগুণ ব্যবহারকারী ছিল।", "The 2025 number of users was two times the 2020 number."))
L.phrase("from … to …", "ফ্রম … টু", "… থেকে … পর্যন্ত", "the starting and the ending number or time",
         ("Users rose from 30 million to 90 million.", "ব্যবহারকারী ৩০ মিলিয়ন থেকে ৯০ মিলিয়নে উঠেছিল।", "The number of users went up, starting at 30 million and ending at 90 million."),
         )
L.phrase("by 20 percent", "বাই টোয়েন্টি পারসেন্ট", "২০ শতাংশ (পরিবর্তনের পরিমাণ)", "the size of the change: 20 percent",
         ("Sales grew by 20 percent.", "বিক্রি ২০ শতাংশ বেড়েছিল।", "Sales went up; the change was 20 percent."))
L.word("adv", "overall", "ওভারঅল", "সব মিলিয়ে", "when you look at everything together",
       ("Overall, the number of users increased.", "সব মিলিয়ে ব্যবহারকারীর সংখ্যা বেড়েছে।", "Looking at everything, the number of users went up."))

# ------------------------------------------------------------------ phrases
L = U.lesson("phrases", "বাক্যাংশ: টাস্ক ১-এর রিপোর্টের ভাষা", "Phrases: the language of a Task 1 report")
L.phrase("The graph shows …", "দ্য গ্রাফ শোজ", "গ্রাফটা দেখায় … (ভূমিকা)", "a way to start: what the chart is about",
         ("The graph shows the number of tourists from 2018 to 2024.", "গ্রাফটা ২০১৮ থেকে ২০২৪ পর্যন্ত পর্যটকের সংখ্যা দেখায়।",
          "The chart is about how many tourists came between 2018 and 2024."))
L.phrase("Overall, it is clear that …", "ওভারঅল, ইট ইজ ক্লিয়ার দ্যাট", "সব মিলিয়ে স্পষ্ট যে … (overview)", "a way to give the general picture",
         ("Overall, it is clear that prices went up.", "সব মিলিয়ে স্পষ্ট যে দাম বেড়েছে।", "In general, the prices became higher."), forms=["picture"])
L.phrase("There was a sharp rise in …", "দেয়ার ওয়াজ আ শার্প রাইজ ইন", "… এ হঠাৎ বড় বৃদ্ধি হয়েছিল", "the number went up a lot and fast",
         ("There was a sharp rise in internet use in 2020.", "২০২০ সালে ইন্টারনেট ব্যবহারে হঠাৎ বড় বৃদ্ধি হয়েছিল।", "Internet use went up a lot and fast in 2020."))
L.phrase("reached a peak of …", "রিচড আ পিক অফ", "সর্বোচ্চ … তে পৌঁছেছিল", "got to its highest point at …",
         ("Visitors reached a peak of 5,000 in December.", "ডিসেম্বরে দর্শনার্থী সর্বোচ্চ ৫,০০০-এ পৌঁছেছিল।", "The highest number of visitors was 5,000, in December."))
L.phrase("compared with", "কম্পেয়ার্ড উইথ", "… এর তুলনায়", "when you look at it next to",
         ("Compared with 2020, sales were better in 2025.", "২০২০-এর তুলনায় ২০২৫-এ বিক্রি ভালো ছিল।", "Sales in 2025 were better than in 2020."))
L.phrase("while", "হোয়াইল", "অন্যদিকে, যেখানে (তুলনায়)", "used to compare two different facts",
         ("Rice prices rose, while fish prices fell.", "চালের দাম বেড়েছে, অন্যদিকে মাছের দাম কমেছে।", "Rice became more expensive, but fish became cheaper."))
L.phrase("the highest · the lowest", "দ্য হায়েস্ট · দ্য লোয়েস্ট", "সবচেয়ে বেশি · সবচেয়ে কম", "the top and the bottom figures",
         ("Dhaka had the highest number, and Barishal the lowest.", "ঢাকায় সংখ্যা সবচেয়ে বেশি, আর বরিশালে সবচেয়ে কম।", "Dhaka was top and Barishal was bottom."),
         forms=["lowest", "bottom", "top"])
L.phrase("In conclusion, …", "ইন কনক্লুশন", "উপসংহারে, … (রচনার শেষে)", "a way to begin the last part of an essay",
         ("In conclusion, the number of users grew a lot.", "উপসংহারে, ব্যবহারকারীর সংখ্যা অনেক বেড়েছে।", "To finish: the number of users went up a lot."),
         forms=["conclusion"])

# ------------------------------------------------------------------ sentences
L = U.lesson("sentences", "বাক্য: গ্রাফের বর্ণনা", "Sentences: describing a graph")
L.sentence("The number of internet users rose steadily from 2015 to 2025.", "দ্য নাম্বার অফ ইন্টারনেট ইউজার্স রোজ স্টেডিলি ফ্রম টোয়েন্টি ফিফটিন টু টোয়েন্টি টোয়েন্টি-ফাইভ",
           "২০১৫ থেকে ২০২৫ পর্যন্ত ইন্টারনেট ব্যবহারকারীর সংখ্যা একটানা বেড়েছে।", "Between 2015 and 2025 more and more people used the internet, year after year.",
           ("The graph shows that the number of internet users rose steadily from 2015 to 2025.", "গ্রাফ দেখায় যে ২০১৫ থেকে ২০২৫ পর্যন্ত ইন্টারনেট ব্যবহারকারীর সংখ্যা একটানা বেড়েছে।",
            "The graph shows more and more people used the internet between 2015 and 2025."))
L.sentence("The price of onions doubled in 2019.", "দ্য প্রাইস অফ অনিয়নস ডাবলড ইন টোয়েন্টি নাইনটিন", "২০১৯ সালে পেঁয়াজের দাম দ্বিগুণ হয়েছিল।",
           "In 2019 onions became two times more expensive.",
           ("The table shows that the price of onions doubled in 2019.", "সারণি দেখায় যে ২০১৯ সালে পেঁয়াজের দাম দ্বিগুণ হয়েছিল।",
            "The table shows that in 2019 onions became two times more expensive."))
L.sentence("Rice production remained stable between 2021 and 2023.", "রাইস প্রোডাকশন রিমেইনড স্টেবল বিটুইন টোয়েন্টি টোয়েন্টি-ওয়ান অ্যান্ড টোয়েন্টি টোয়েন্টি-থ্রি",
           "২০২১ থেকে ২০২৩ সালের মধ্যে ধানের উৎপাদন স্থির ছিল।", "From 2021 to 2023 the amount of rice grown stayed at one level.",
           ("After a rise, rice production remained stable between 2021 and 2023.", "বৃদ্ধির পরে ২০২১ থেকে ২০২৩ সালের মধ্যে ধানের উৎপাদন স্থির ছিল।",
            "After going up, the amount of rice grown stayed at one level from 2021 to 2023."), forms=["production"])
L.sentence("Dhaka had twice as many visitors as Sylhet.", "ঢাকা হ্যাড টোয়াইস অ্যাজ মেনি ভিজিটরস অ্যাজ সিলেট", "ঢাকায় সিলেটের দ্বিগুণ দর্শনার্থী ছিল।",
           "The number of visitors in Dhaka was two times the number in Sylhet.",
           ("In 2024, Dhaka had twice as many visitors as Sylhet.", "২০২৪ সালে ঢাকায় সিলেটের দ্বিগুণ দর্শনার্থী ছিল।",
            "In 2024, the number of visitors in Dhaka was two times the number in Sylhet."))
L.sentence("There was a slight fall in sales in 2020.", "দেয়ার ওয়াজ আ স্লাইট ফল ইন সেলস ইন টোয়েন্টি টোয়েন্টি", "২০২০ সালে বিক্রি সামান্য কমেছিল।",
           "Sales went down a little in 2020.",
           ("Because of the pandemic, there was a slight fall in sales in 2020.", "মহামারির কারণে ২০২০ সালে বিক্রি সামান্য কমেছিল।",
            "Because of the pandemic, sales went down a little in 2020."), forms=["pandemic"])
L.sentence("Overall, the figures for women increased more than those for men.", "ওভারঅল, দ্য ফিগার্স ফর উইমেন ইনক্রিজড মোর দ্যান দোজ ফর মেন",
           "সব মিলিয়ে নারীদের সংখ্যা পুরুষদের চেয়ে বেশি বেড়েছে।", "In general, the women's numbers went up more than the men's.",
           ("Overall, the figures for women increased more than those for men.", "সব মিলিয়ে নারীদের সংখ্যা পুরুষদের চেয়ে বেশি বেড়েছে।",
            "Looking at everything, the women's numbers went up more than the men's."))

# ------------------------------------------------------------------ grammar
L = U.lesson(
    "grammar", "ব্যাকরণ: প্রবণতা বর্ণনা — rose sharply / a sharp rise, from … to …, by", "Grammar: describing trends — rose sharply / a sharp rise, from … to …, by",
    explain=(
        "১) একই কথা দুইভাবে: ক্রিয়া + ক্রিয়াবিশেষণ — Users rose sharply; অথবা There was + a + বিশেষণ + বিশেষ্য — There was a sharp rise in users। দুটো মিশিয়ে লিখলে লেখা বৈচিত্র্যময় হয়।\n"
        "২) ক্রিয়াবিশেষণ (-ly): sharply, gradually, steadily, slightly, significantly। বিশেষণ: sharp, gradual, steady, slight।\n"
        "৩) সংখ্যার প্রিপোজিশন: from 30 to 90 (শুরু ও শেষ), by 20 percent (পরিবর্তনের পরিমাণ), at 50 (একটা সংখ্যায় স্থির), reached a peak of 5,000।\n"
        "৪) চার্টের সময় অতীত হলে past simple (rose, fell, remained); ভবিষ্যতের পূর্বাভাস হলে is expected to rise।\n"
        "৫) কাঠামো: ভূমিকা (প্রশ্নটা প্যারাফ্রেজ) → overview (মূল দুই প্রবণতা, সংখ্যা ছাড়া) → দুই অনুচ্ছেদে বিবরণ (সংখ্যাসহ তুলনা)। টাস্ক ১-এ নিজের মতামত নয়।\n"
        "৬) সাধারণ ভুল: 'increased from 30 until 90' (ঠিক: from 30 to 90), 'rose with 20 percent' (ঠিক: by 20 percent), 'There was a sharply rise' (ঠিক: a sharp rise)।",
        "1) The same idea two ways: verb + adverb — Users rose sharply; or There was + a + adjective + noun — There was a sharp rise in users. "
        "Mixing both makes your writing varied.\n"
        "2) Adverbs (-ly): sharply, gradually, steadily, slightly, significantly. Adjectives: sharp, gradual, steady, slight.\n"
        "3) Prepositions with numbers: from 30 to 90 (start and end), by 20 percent (the size of the change), at 50 (stable at one number), "
        "reached a peak of 5,000.\n"
        "4) If the chart is about the past, use the past simple (rose, fell, remained); for forecasts, is expected to rise.\n"
        "5) Structure: introduction (paraphrase the question) → overview (the two main trends, no numbers) → two paragraphs of details "
        "(comparisons with numbers). No personal opinion in Task 1.\n"
        "6) Common mistakes: 'increased from 30 until 90' (right: from 30 to 90), 'rose with 20 percent' (right: by 20 percent), 'There was a "
        "sharply rise' (right: a sharp rise)."),
    table=[["verb + adverb", "rose sharply · fell slightly", "Users rose sharply in 2020."],
           ["noun phrase", "a sharp rise · a slight fall", "There was a sharp rise in users."],
           ["numbers", "from … to … · by … · a peak of …", "It rose from 30 to 90, by 200 percent."]])
L.phrase("rose sharply · a sharp rise", "রোজ শার্পলি · আ শার্প রাইজ", "ক্রিয়া + -ly অথবা a + বিশেষণ + বিশেষ্য", "two ways to describe one change",
         ("Prices rose sharply. There was a sharp rise in prices.", "দাম হঠাৎ অনেক বেড়েছিল। দামে হঠাৎ বড় বৃদ্ধি হয়েছিল।", "Both sentences say prices went up a lot and fast."))
L.phrase("fell slightly · a slight fall", "ফেল স্লাইটলি · আ স্লাইট ফল", "সামান্য কমেছিল · সামান্য হ্রাস", "a small change down, said two ways",
         ("Sales fell slightly in May.", "মে মাসে বিক্রি সামান্য কমেছিল।", "Sales went down a little in May."))
L.phrase("from 30 to 90 · by 20 percent", "ফ্রম থার্টি টু নাইনটি · বাই টোয়েন্টি পারসেন্ট", "শুরু ৩০ থেকে শেষ ৯০ (from … to …) · পরিবর্তনের পরিমাণ ২০ শতাংশ (by)",
         "the start (30) and the end (90), and the size of a change (20 percent)",
         ("It rose from 40 to 60, by 50 percent.", "এটা ৪০ থেকে ৬০-এ উঠেছিল, ৫০ শতাংশ।", "It went up, starting at 40 and ending at 60, a 50 percent change."))
L.phrase("is expected to rise", "ইজ এক্সপেক্টেড টু রাইজ", "বাড়বে বলে আশা করা হচ্ছে (পূর্বাভাস)", "a forecast: people think it will go up",
         ("The number of users is expected to rise.", "ব্যবহারকারীর সংখ্যা বাড়বে বলে আশা করা হচ্ছে।", "People think the number of users will go up."),
         forms=["expected", "expect"])
L.gap("grammar", "ঠিক শব্দ লিখুন।", "Fill in the gap.", "Users increased from 20 million ___ 50 million.", ["to"],
      "from … to …।", "from … to ….")
L.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["There was a sharply rise in prices.", "There was a sharp rise in prices.", "There was sharp rising of prices."], 1,
      "a + বিশেষণ (sharp) + বিশেষ্য (rise)।", "a + adjective (sharp) + noun (rise).")
L.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["Sales grew with 10 percent.", "Sales grew by 10 percent.", "Sales grew of 10 percent."], 1,
      "পরিবর্তনের পরিমাণ: by।", "The size of the change: by.")
L.gap("grammar", "বন্ধনীর শব্দের ক্রিয়াবিশেষণ লিখুন: (gradual)", "Write the adverb: (gradual)", "The number rose ___ over ten years.", ["gradually"],
      "gradual + ly = gradually।", "gradual + ly = gradually.")

# ------------------------------------------------------------------ reading
L = U.lesson(
    "reading", "পড়া: একটা নমুনা রিপোর্ট (Assisto-র বানানো তথ্য)", "Reading: a model report (Assisto's example data)",
    text=("MODEL TASK 1 REPORT (example figures by Assisto)\nThe line graph shows the percentage of households in three cities that "
          "used mobile money from 2016 to 2024.\nOverall, the use of mobile money increased in all three cities, and Dhaka had the "
          "highest figures throughout the period.\nIn 2016, 30 percent of households in Dhaka used mobile money, compared with 20 "
          "percent in Chattogram and only 10 percent in Rangpur. Over the next four years, the figure for Dhaka rose sharply to 60 "
          "percent, while the figures for the other two cities grew gradually.\nAfter 2020, Dhaka remained stable at about 60 percent. "
          "In contrast, Rangpur saw the biggest change, rising from 25 percent to 55 percent by 2024. Chattogram reached 50 percent in "
          "the same year.",
          "নমুনা টাস্ক ১ রিপোর্ট (Assisto-র বানানো সংখ্যা)\nরেখাচিত্রটা ২০১৬ থেকে ২০২৪ পর্যন্ত তিনটা শহরে মোবাইল ব্যাংকিং ব্যবহারকারী পরিবারের শতাংশ দেখায়।\n"
          "সব মিলিয়ে তিন শহরেই মোবাইল ব্যাংকিংয়ের ব্যবহার বেড়েছে, আর পুরো সময়কালে ঢাকার সংখ্যা ছিল সবচেয়ে বেশি।\n২০১৬ সালে ঢাকার ৩০ শতাংশ পরিবার মোবাইল ব্যাংকিং "
          "ব্যবহার করত, চট্টগ্রামে ২০ শতাংশ আর রংপুরে মাত্র ১০ শতাংশ। পরের চার বছরে ঢাকার সংখ্যা হঠাৎ বেড়ে ৬০ শতাংশ হয়, অন্য দুই শহরে ধীরে ধীরে বাড়ে।\n"
          "২০২০-এর পরে ঢাকা প্রায় ৬০ শতাংশে স্থির থাকে। বিপরীতে রংপুরে সবচেয়ে বড় পরিবর্তন, ২০২৪ সালের মধ্যে ২৫ থেকে ৫৫ শতাংশ। একই বছর চট্টগ্রাম ৫০ শতাংশে পৌঁছায়।",
          "A model report on example data: mobile money use grew in Dhaka, Chattogram and Rangpur from 2016 to 2024; Dhaka rose sharply to "
          "60 percent by 2020 and then stayed stable; Rangpur changed most (25 to 55 percent); Chattogram reached 50 percent."))
L.noun("household", "হাউসহোল্ড", "পরিবার, খানা (একসাথে থাকা মানুষ)", "all the people who live together in one home",
       ("Most households have a mobile phone.", "বেশিরভাগ পরিবারে মোবাইল ফোন আছে।", "In most homes people have a mobile phone."), plural="households")
L.word("prep", "throughout", "থ্রুআউট", "পুরো সময় ধরে", "during the whole time",
       ("Dhaka was highest throughout the period.", "পুরো সময়কাল জুড়ে ঢাকা সবচেয়ে বেশি ছিল।", "Dhaka was top during the whole time."))
L.phrase("in contrast", "ইন কন্ট্রাস্ট", "বিপরীতে", "used to show a big difference",
         ("Dhaka stayed stable. In contrast, Rangpur rose.", "ঢাকা স্থির ছিল। বিপরীতে রংপুর বেড়েছিল।", "Dhaka stayed at one level, but Rangpur went up."))
L.noun("percentage", "পারসেন্টেজ", "শতাংশ (হার)", "an amount shown as part of 100",
       ("The percentage of users grew every year.", "ব্যবহারকারীর শতাংশ প্রতি বছর বেড়েছে।", "The share of users out of 100 went up every year."), plural="percentages",
       forms=["share"])
L.tf("reading", "পুরো সময়কালে ঢাকার সংখ্যা সবচেয়ে বেশি ছিল।", "Dhaka had the highest figures for the whole period.", True,
     "Dhaka had the highest figures throughout the period।", "Dhaka had the highest figures throughout the period.")
L.mcq("reading", "কোন শহরে সবচেয়ে বড় পরিবর্তন হয়েছিল?", "Which city saw the biggest change?", ["Dhaka", "Chattogram", "Rangpur"], 2,
      "Rangpur saw the biggest change (২৫ → ৫৫ শতাংশ)।", "Rangpur saw the biggest change (25 to 55 percent).")
L.tf("reading", "২০২০-এর পরে ঢাকার সংখ্যা হঠাৎ বেড়েছিল।", "After 2020 the figure for Dhaka rose sharply.", False,
     "After 2020, Dhaka remained stable — স্থির ছিল।", "After 2020, Dhaka remained stable.")

# ------------------------------------------------------------------ listening
L = U.lesson(
    "listening", "শোনা: শিক্ষকের টাস্ক ১ পরামর্শ", "Listening: a teacher's advice on Task 1",
    script=[
        ("Teacher", "In Task 1 you have about twenty minutes, and you must write at least 150 words.",
         "টাস্ক ১-এ আপনার প্রায় বিশ মিনিট, আর কমপক্ষে ১৫০ শব্দ লিখতে হবে।", "Task 1 gives you about 20 minutes, and you need 150 words or more."),
        ("Teacher", "Start by paraphrasing the question. Don't copy it word for word.", "প্রশ্নটা প্যারাফ্রেজ করে শুরু করুন। হুবহু কপি করবেন না।",
         "Begin by saying the question in your own words; never copy it exactly."),
        ("Teacher", "The most important part is the overview. Many students forget it. Write two main trends, with no numbers.",
         "সবচেয়ে গুরুত্বপূর্ণ অংশ overview। অনেক ছাত্রছাত্রী এটা ভুলে যায়। দুটো মূল প্রবণতা লিখুন, কোনো সংখ্যা ছাড়া।",
         "The overview matters most and many students forget it: two main trends, and no numbers."),
        ("Teacher", "Then give details and compare the figures. Use the past tense if the dates are in the past.",
         "তারপর বিবরণ দিন আর সংখ্যার তুলনা করুন। তারিখগুলো অতীতের হলে অতীত কাল ব্যবহার করুন।", "Next, add details and compare numbers; past dates need past verbs."),
        ("Teacher", "And remember, Task 1 is not an essay. Don't give your opinion.", "আর মনে রাখুন, টাস্ক ১ রচনা নয়। নিজের মতামত দেবেন না।",
         "Also, Task 1 is a report, so keep your own opinion out."),
    ])
L.phrase("at least 150 words", "অ্যাট লিস্ট ওয়ান ফিফটি ওয়ার্ডস", "কমপক্ষে ১৫০ শব্দ", "150 words or more",
         ("Task 1 needs at least 150 words.", "টাস্ক ১-এ কমপক্ষে ১৫০ শব্দ লাগে।", "In Task 1 you write 150 words or more."))
L.phrase("word for word", "ওয়ার্ড ফর ওয়ার্ড", "হুবহু", "using exactly the same words",
         ("Don't copy the question word for word.", "প্রশ্ন হুবহু কপি করবেন না।", "Do not copy the exact words of the question."), forms=["copy"])
L.noun("overview", "ওভারভিউ", "সংক্ষিপ্ত সার (মূল প্রবণতা)", "a short summary of the main points",
       ("The overview gives the two main trends.", "overview দুটো মূল প্রবণতা জানায়।", "The summary gives the two most important changes."), plural="overviews",
       forms=["summary"])
L.listen("শুনুন: টাস্ক ১-এ কমপক্ষে কত শব্দ?", "Listen: how many words must you write in Task 1?",
         "In Task 1 you have about twenty minutes, and you must write at least 150 words.", ["120", "150", "250"], 1, "at least 150 words।", "at least 150 words.")
L.listen("শুনুন: সবচেয়ে গুরুত্বপূর্ণ অংশ কোনটা?", "Listen: what is the most important part?",
         "The most important part is the overview. Many students forget it. Write two main trends, with no numbers.",
         ["the introduction", "the overview", "the conclusion"], 1, "The most important part is the overview।", "The most important part is the overview.")
L.listen("শুনুন: টাস্ক ১-এ কী করবেন না?", "Listen: what should you not do in Task 1?",
         "And remember, Task 1 is not an essay. Don't give your opinion.", ["compare figures", "give your opinion", "use the past tense"], 1,
         "Don't give your opinion।", "Don't give your opinion.")

# ------------------------------------------------------------------ writing
L = U.lesson(
    "writing", "লেখা: একটা টাস্ক ১ রিপোর্ট (প্রায় ১৫০ শব্দ)", "Writing: a Task 1 report (about 150 words)",
    task=("নিচের তথ্য (Assisto-র বানানো) নিয়ে প্রায় ১৫০ শব্দের রিপোর্ট লিখুন। টেবিল: একটা অনলাইন দোকানে মাসিক অর্ডার, ২০২৪ — জানুয়ারি ২,০০০; মার্চ ৩,০০০; "
          "মে ২,৮০০; জুলাই ৫,০০০ (ঈদের মাস); সেপ্টেম্বর ৩,২০০; নভেম্বর ৩,৫০০। কাঠামো: ভূমিকা, overview (সংখ্যা ছাড়া), দুই অনুচ্ছেদে বিবরণ। মতামত নয়।",
          "Write a report of about 150 words on this data (Assisto's example). Table: monthly orders at an online shop, 2024 — January 2,000; "
          "March 3,000; May 2,800; July 5,000 (Eid month); September 3,200; November 3,500. Structure: introduction, overview (no numbers), "
          "two paragraphs of details. No opinion."),
    min_words=150,
    checks=[(["the table shows", "the table gives", "the table illustrates"], "ভূমিকা (প্যারাফ্রেজ)", "Introduction (paraphrase)"),
            (["overall"], "overview", "Overview"),
            (["rose", "increased", "grew", "fell", "dropped", "decreased"], "প্রবণতার ক্রিয়া", "Trend verbs"),
            (["peak", "the highest", "the lowest"], "সর্বোচ্চ/সর্বনিম্ন", "Highest or lowest point"),
            (["from ", " to ", " by "], "সংখ্যার প্রিপোজিশন", "Number prepositions")],
    model=("The table shows the number of orders that an online shop received each month in 2024.\nOverall, orders increased over the "
           "year, and there was a clear peak in July, the month of Eid.\nIn January the shop received 2,000 orders. This figure rose to "
           "3,000 in March, before it fell slightly to 2,800 in May. In July, orders rose sharply and reached a peak of 5,000, which was "
           "two and a half times the January figure.\nAfter Eid, orders dropped to 3,200 in September. However, they grew gradually again "
           "and reached 3,500 in November, which was 1,500 more than at the start of the year.",
           "টেবিলটা ২০২৪ সালে একটা অনলাইন দোকানের প্রতি মাসের অর্ডারের সংখ্যা দেখায়।\nসব মিলিয়ে বছর জুড়ে অর্ডার বেড়েছে, আর জুলাইয়ে, ঈদের মাসে, স্পষ্ট সর্বোচ্চ বিন্দু ছিল।\n"
           "জানুয়ারিতে দোকানটা ২,০০০ অর্ডার পায়। মার্চে এটা বেড়ে ৩,০০০ হয়, তারপর মে মাসে সামান্য কমে ২,৮০০। জুলাইয়ে অর্ডার হঠাৎ অনেক বেড়ে সর্বোচ্চ ৫,০০০-এ পৌঁছায়, "
           "যা জানুয়ারির আড়াই গুণ।\nঈদের পরে সেপ্টেম্বরে অর্ডার কমে ৩,২০০ হয়। তবে আবার ধীরে ধীরে বেড়ে নভেম্বরে ৩,৫০০-তে পৌঁছায়, যা বছরের শুরুর চেয়ে ১,৫০০ বেশি।",
           "A model report: orders grew over 2024 with a peak of 5,000 in July (Eid), from 2,000 in January; a dip after Eid and a gradual "
           "rise to 3,500 by November."),
    ai_feedback={"kind": "writing", "task": "t1"})
L.sentence("Orders rose sharply and reached a peak of 5,000 in July.", "অর্ডার্স রোজ শার্পলি অ্যান্ড রিচড আ পিক অফ ফাইভ থাউজ্যান্ড ইন জুলাই",
           "জুলাইয়ে অর্ডার হঠাৎ অনেক বেড়ে সর্বোচ্চ ৫,০০০-এ পৌঁছায়।", "In July the number of orders went up fast to its highest point, 5,000.",
           ("At Eid, orders rose sharply and reached a peak of 5,000 in July.", "ঈদের সময় জুলাইয়ে অর্ডার হঠাৎ অনেক বেড়ে সর্বোচ্চ ৫,০০০-এ পৌঁছায়।",
            "At Eid, in July, the number of orders went up fast to its highest point, 5,000."), forms=["orders", "order"])
L.sentence("Overall, orders increased over the year.", "ওভারঅল, অর্ডার্স ইনক্রিজড ওভার দ্য ইয়ার", "সব মিলিয়ে বছর জুড়ে অর্ডার বেড়েছে।",
           "Looking at the whole year, the shop got more and more orders.",
           ("Overall, orders increased over the year, with a peak in July.", "সব মিলিয়ে বছর জুড়ে অর্ডার বেড়েছে, জুলাইয়ে সর্বোচ্চ।",
            "Looking at the whole year, the shop got more orders, most of all in July."))

# ------------------------------------------------------------------ speaking
L = U.lesson(
    "speaking", "বলা: একটা চার্ট মুখে বর্ণনা", "Speaking: describe a chart aloud",
    task=("জোরে বলুন (প্রায় এক মিনিট): আপনার জীবনের একটা সংখ্যা কয়েক বছরে কীভাবে বদলেছে বলুন — যেমন আপনার মাসিক মোবাইল খরচ, এলাকার বাজারে চালের দাম, বা "
          "আপনার পড়ার ঘণ্টা। শুরু ও শেষের সংখ্যা (from … to …), একটা হঠাৎ পরিবর্তন (sharply), একটা স্থির সময় (remained stable) আর overall দিয়ে সারাংশ।",
          "Say aloud (about one minute): describe how a number in your life changed over a few years — for example your monthly phone bill, "
          "the price of rice in your market, or your study hours. Give the start and end figures (from … to …), one sudden change (sharply), "
          "one stable time (remained stable) and a summary with overall."),
    checks=[(["from ", " to "], "from … to …", "from … to …"),
            (["sharply", "a sharp", "suddenly"], "হঠাৎ পরিবর্তন", "A sudden change"),
            (["remained stable", "stayed the same", "stable"], "স্থির সময়", "A stable time"),
            (["overall"], "overall দিয়ে সারাংশ", "A summary with overall"),
            (["rose", "fell", "increased", "decreased", "went up", "went down"], "প্রবণতার ক্রিয়া", "Trend verbs")],
    model=("I'd like to describe my monthly phone bill. In 2021 it was 300 taka. It remained stable for about a year. Then, in 2023, it "
           "rose sharply to 800 taka, because I started online classes and used a lot of data. Last year it fell slightly to 700 taka. "
           "Overall, my bill more than doubled from 2021 to 2025.",
           "আমি আমার মাসিক মোবাইল বিলের কথা বলতে চাই। ২০২১ সালে এটা ছিল ৩০০ টাকা। প্রায় এক বছর স্থির ছিল। তারপর ২০২৩ সালে হঠাৎ বেড়ে ৮০০ টাকা হয়, কারণ আমি অনলাইন ক্লাস "
           "শুরু করে অনেক ডেটা ব্যবহার করতাম। গত বছর সামান্য কমে ৭০০ টাকা। সব মিলিয়ে ২০২১ থেকে ২০২৫ সালে আমার বিল দ্বিগুণের বেশি হয়েছে।",
           "The speaker's phone bill was stable at 300 taka, rose sharply to 800 taka in 2023 because of online classes, fell slightly to "
           "700 taka, and more than doubled overall."),
    ai_feedback={"kind": "speaking", "part": "p2"})
L.sentence("It rose sharply to 800 taka in 2023.", "ইট রোজ শার্পলি টু এইট হান্ড্রেড টাকা ইন টোয়েন্টি টোয়েন্টি-থ্রি", "২০২৩ সালে এটা হঠাৎ বেড়ে ৮০০ টাকা হয়।",
           "In 2023 it went up fast to 800 taka.",
           ("My phone bill rose sharply to 800 taka in 2023.", "২০২৩ সালে আমার মোবাইল বিল হঠাৎ বেড়ে ৮০০ টাকা হয়।", "In 2023 my phone bill went up fast to 800 taka."))
L.sentence("My bill more than doubled.", "মাই বিল মোর দ্যান ডাবলড", "আমার বিল দ্বিগুণের বেশি হয়েছে।", "My bill became over two times bigger.",
           ("From 2021 to 2025, my bill more than doubled.", "২০২১ থেকে ২০২৫ সালে আমার বিল দ্বিগুণের বেশি হয়েছে।", "From 2021 to 2025, my bill became over two times bigger."))

# ------------------------------------------------------------------ unit test
T = U.test
T.mcq("vocab", "'remain stable' মানে কী?", "What does 'remain stable' mean?", ["স্থির থাকা / stay at the same level", "হঠাৎ বাড়া / rise sharply",
      "কমে যাওয়া / fall"], 0, "remain stable = স্থির থাকা।", "remain stable = stay at the same level.")
T.mcq("vocab", "'peak' মানে কী?", "What does 'peak' mean?", ["সর্বোচ্চ বিন্দু / the highest point", "সর্বনিম্ন / the lowest point", "গড় / the average"], 0,
      "peak = সর্বোচ্চ বিন্দু।", "peak = the highest point.")
T.mcq("vocab", "বৃত্তের মতো চার্টকে বলে …", "A round chart divided into parts is a …", ["bar chart", "line graph", "pie chart"], 2, "pie chart।", "pie chart.")
T.gap("grammar", "ঠিক শব্দ লিখুন।", "Fill in the gap.", "Prices rose ___ 15 percent last year.", ["by"], "পরিবর্তনের পরিমাণ: by।", "The size of the change: by.")
T.gap("grammar", "বন্ধনীর শব্দের ক্রিয়াবিশেষণ লিখুন: (sharp)", "Write the adverb: (sharp)", "The number of users rose ___.", ["sharply"],
      "sharp + ly।", "sharp + ly.")
T.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["There was a slightly fall in 2020.", "There was a slight fall in 2020.", "There was slight falling in 2020."], 1,
      "a + বিশেষণ slight + বিশেষ্য fall।", "a + adjective slight + noun fall.")
T.mcq("grammar", "টাস্ক ১-এ কোনটা লিখবেন না?", "What should you not write in Task 1?", ["Overall, sales increased.", "In my opinion, this is a great shop.",
      "The table shows the number of orders."], 1, "টাস্ক ১-এ মতামত নয়।", "No opinion in Task 1.")
T.listen("শুনুন: সংখ্যাটা কত থেকে কত হলো?", "Listen: what were the start and end figures?", "The figure rose from forty to seventy percent.",
         ["14 to 17 percent", "40 to 70 percent", "40 to 17 percent"], 1, "from forty to seventy = ৪০ থেকে ৭০।", "from forty to seventy.")
T.listen("শুনুন: কখন সর্বোচ্চ ছিল?", "Listen: when was the peak?", "Sales reached a peak in April and then fell.",
         ["in April", "in August", "in March"], 0, "a peak in April।", "a peak in April.")
T.listen("শুনুন: পরিবর্তনটা কেমন ছিল?", "Listen: what kind of change was it?", "There was a gradual increase over the whole period.",
         ["a sharp fall", "a gradual increase", "no change"], 1, "a gradual increase।", "a gradual increase.")
T.tf("reading", "পড়ুন: '2020: 40%. 2025: 80%.' — বক্তব্য: 'The figure doubled.'",
     "Read: '2020: 40%. 2025: 80%.' — Statement: 'The figure doubled.'", True, "৪০ থেকে ৮০ = দ্বিগুণ।", "40 to 80 = doubled.")
T.mcq("reading", "পড়ুন: 'Dhaka 60%, Rangpur 30%.' — কোন বাক্যটা ঠিক?", "Read: 'Dhaka 60%, Rangpur 30%.' — Which sentence is correct?",
      ["Rangpur had twice as many as Dhaka.", "Dhaka had twice the figure of Rangpur.", "They were the same."], 1, "৬০ = ৩০ × ২।", "60 = 30 × 2.")
T.type("writing", "অন্যভাবে লিখুন: 'Prices rose sharply.' (There was …)", "Rewrite: 'Prices rose sharply.' (start with There was)",
       ["There was a sharp rise in prices.", "There was a sharp rise in prices", "There was a sharp increase in prices."],
       "There was a sharp rise in prices।", "There was a sharp rise in prices.")
T.order("writing", "শব্দ সাজিয়ে বাক্য বানান।", "Put the words in order to make a sentence.",
        ["Users", "rose", "from", "30", "to", "90", "million."], "কর্তা + ক্রিয়া + from … to …।", "Subject + verb + from … to ….")

if __name__ == "__main__":
    U.save()
