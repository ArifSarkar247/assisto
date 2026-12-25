from enlib import Unit

U = Unit(10, "তারিখ, ক্যালেন্ডার, আবহাওয়া ও উৎসব", "Dates, calendar, weather and festivals",
         "মাসের নাম ও ক্রমবাচক সংখ্যা (first, second …) দিয়ে তারিখ বলতে ও লিখতে পারবেন; জন্মদিন ও উৎসব কবে জিজ্ঞেস করতে ও বলতে পারবেন; "
         "আজকের আবহাওয়া ও বাংলাদেশের ঋতু নিয়ে সহজ কথা বলতে পারবেন; সময়ের আগে in, on, at ঠিকভাবে ব্যবহার করতে পারবেন।",
         "Say and write dates with month names and ordinal numbers (first, second …); ask and say when a birthday or a "
         "festival is; talk simply about today's weather and the seasons of Bangladesh; use in, on and at correctly with time.")

# ------------------------------------------------------------------ vocab 1: months and dates
L = U.lesson("vocab", "শব্দ: মাস ও তারিখ", "Words: months and dates",
             intro=("ইংরেজিতে মাসের নাম সবসময় বড় হাতের অক্ষরে শুরু হয়: January, May। তারিখ লেখা যায় 16 December, "
                    "আর পড়া হয় 'the sixteenth of December'।",
                    "English month names always start with a capital letter: January, May. A date is written 16 December and "
                    "read 'the sixteenth of December'."))
L.noun("January", "জানুয়ারি", "জানুয়ারি", "the first month of the year, January",
       ("School starts in January.", "জানুয়ারিতে স্কুল শুরু হয়।", "The school year begins in January."))
L.noun("February", "ফেব্রুয়ারি", "ফেব্রুয়ারি", "the second month of the year, February",
       ("February has twenty-eight days.", "ফেব্রুয়ারিতে ২৮ দিন।", "There are 28 days in February."))
L.noun("March", "মার্চ", "মার্চ", "the third month of the year, after February",
       ("Independence Day is on 26 March.", "স্বাধীনতা দিবস ২৬ মার্চ।", "We celebrate independence on 26 March."))
L.noun("April", "এপ্রিল", "এপ্রিল", "the fourth month of the year, April",
       ("Pohela Boishakh is on 14 April.", "পহেলা বৈশাখ ১৪ এপ্রিল।", "The Bangla New Year is on 14 April."))
L.noun("May", "মে", "মে", "the fifth month of the year, after April",
       ("May is very hot in Bangladesh.", "বাংলাদেশে মে মাসে খুব গরম।", "In Bangladesh the weather in May is very hot."))
L.noun("June", "জুন", "জুন", "the sixth month of the year, June",
       ("The monsoon starts in June.", "জুন মাসে বর্ষাকাল শুরু হয়।", "The rainy season begins in June."))
L.noun("July", "জুলাই", "জুলাই", "the seventh month of the year, July",
       ("July is in the rainy season.", "জুলাই বর্ষাকালের মাস।", "July comes in the monsoon."))
L.noun("August", "অগাস্ট", "আগস্ট", "the eighth month of the year, August",
       ("My birthday is in August.", "আমার জন্মদিন আগস্টে।", "I was born in August."))
L.noun("September", "সেপ্টেম্বর", "সেপ্টেম্বর", "the ninth month of the year, September",
       ("My exam is in September.", "আমার পরীক্ষা সেপ্টেম্বরে।", "I have a test in September."))
L.noun("October", "অক্টোবর", "অক্টোবর", "the tenth month of the year, October",
       ("Durga Puja is in October this year.", "এ বছর দুর্গাপূজা অক্টোবরে।", "This year the Durga Puja festival comes in October."))
L.noun("November", "নভেম্বর", "নভেম্বর", "the eleventh month of the year, November",
       ("Winter starts in November.", "নভেম্বরে শীত শুরু হয়।", "The cold season begins in November."))
L.noun("December", "ডিসেম্বর", "ডিসেম্বর", "the twelfth and last month of the year, December",
       ("It is cold in December.", "ডিসেম্বরে ঠান্ডা পড়ে।", "December has cold weather."))
L.noun("month", "মান্থ", "মাস", "one of the twelve parts of a year",
       ("There are twelve months in a year.", "এক বছরে বারো মাস।", "A year has 12 months."), plural="months")
L.noun("calendar", "ক্যালেন্ডার", "ক্যালেন্ডার, দিনপঞ্জি", "a page or app that shows the days, weeks and months",
       ("The date is on the calendar.", "তারিখটা ক্যালেন্ডারে আছে।", "You can see the date on the wall chart of days."),
       plural="calendars")
L.noun("date", "ডেট", "তারিখ", "the day and the month, like 16 December",
       ("Please write the date here.", "দয়া করে এখানে তারিখ লিখুন।", "Put the day and month in this box, please."), plural="dates")
L.noun("birthday", "বার্থডে", "জন্মদিন", "the day you were born, every year",
       ("Today is my birthday!", "আজ আমার জন্মদিন!", "I was born on this day!"), plural="birthdays")

# ------------------------------------------------------------------ vocab 2: ordinal numbers
L = U.lesson("vocab", "শব্দ: ক্রমবাচক সংখ্যা (প্রথম, দ্বিতীয় …)", "Words: ordinal numbers (first, second …)",
             intro=("তারিখ পড়তে ক্রমবাচক সংখ্যা লাগে: 1st = first, 2nd = second, 3rd = third, বাকিগুলোতে সাধারণত -th (4th = fourth)। "
                    "21st = twenty-first, 31st = thirty-first। th-এর উচ্চারণে জিভ দাঁতের মাঝে রাখুন।",
                    "Dates need ordinal numbers: 1st = first, 2nd = second, 3rd = third, most others add -th (4th = fourth). "
                    "21st = twenty-first, 31st = thirty-first. For th, put your tongue between your teeth."))
L.word("num", "sixteenth", "সিক্সটিন্থ", "ষোড়শ (১৬তম)", "number sixteen in order (16th)",
       ("Victory Day is on the sixteenth of December.", "বিজয় দিবস ১৬ ডিসেম্বর।", "Victory Day is 16 December."))
L.word("num", "second", "সেকেন্ড", "দ্বিতীয় (২য়)", "number two in order (2nd)",
       ("February is the second month.", "ফেব্রুয়ারি দ্বিতীয় মাস।", "February comes after January."))
L.word("num", "third", "থার্ড", "তৃতীয় (৩য়)", "number three in order (3rd)",
       ("Today is the third of June.", "আজ ৩ জুন।", "Today is 3 June."))
L.word("num", "fourth", "ফোর্থ", "চতুর্থ (৪র্থ)", "number four in order (4th)",
       ("April is the fourth month.", "এপ্রিল চতুর্থ মাস।", "April comes after March."))
L.word("num", "fifth", "ফিফথ", "পঞ্চম (৫ম)", "number five in order (5th)",
       ("May is the fifth month of the year.", "মে বছরের পঞ্চম মাস।", "May comes after April."))
L.word("num", "tenth", "টেনথ", "দশম (১০ম)", "number ten in order (10th)",
       ("October is the tenth month.", "অক্টোবর দশম মাস।", "October comes after September."))
L.word("num", "twelfth", "টুয়েলফথ", "দ্বাদশ (১২তম)", "number twelve in order (12th)",
       ("December is the twelfth month.", "ডিসেম্বর দ্বাদশ মাস।", "December is the last month."))
L.word("num", "twentieth", "টোয়েন্টিয়েথ", "বিংশ (২০তম)", "number twenty in order (20th)",
       ("My birthday is on the twentieth of July.", "আমার জন্মদিন ২০ জুলাই।", "I was born on 20 July."))
L.word("num", "twenty-first", "টোয়েন্টি-ফার্স্ট", "একুশতম (২১তম)", "number twenty-one in order (21st)",
       ("The twenty-first of February is Language Martyrs' Day.", "একুশে ফেব্রুয়ারি ভাষা শহীদ দিবস।",
        "On 21 February we remember the language martyrs."))
L.word("num", "thirty-first", "থার্টি-ফার্স্ট", "একত্রিশতম (৩১তম)", "number thirty-one in order (31st)",
       ("My exam is on the thirty-first of May.", "আমার পরীক্ষা ৩১ মে।", "I have a test on 31 May."))

# ------------------------------------------------------------------ vocab 3: weather, seasons, festivals
L = U.lesson("vocab", "শব্দ: আবহাওয়া, ঋতু ও উৎসব", "Words: weather, seasons and festivals",
             intro=("আবহাওয়া বলতে ইংরেজিতে It is … লাগে: It is hot. It is raining। বাংলার মতো শুধু 'গরম' বলা নয় — "
                    "'Hot today' নয়, It is hot today।",
                    "For weather English needs It is …: It is hot. It is raining. Not just 'Hot today' as in Bangla — "
                    "say It is hot today."))
L.noun("weather", "ওয়েদার", "আবহাওয়া", "how hot, wet or windy it is outside",
       ("The weather is nice today.", "আজ আবহাওয়া ভালো।", "It is pleasant outside today."))
L.adj("hot", "হট", "গরম", "very warm",
      ("It is hot in April.", "এপ্রিলে গরম পড়ে।", "April has very warm weather."))
L.adj("cool", "কুল", "হালকা ঠান্ডা, শীতল", "a little cold, in a pleasant way",
      ("The morning is cool in November.", "নভেম্বরে সকালটা হালকা ঠান্ডা।", "November mornings are pleasantly fresh."))
L.adj("rainy", "রেইনি", "বৃষ্টির, বর্ষার", "with a lot of rain",
      ("It is a rainy day.", "আজ বৃষ্টির দিন।", "Today it rains a lot."))
L.adj("sunny", "সানি", "রোদেলা", "with bright sunshine",
      ("Today is sunny and hot.", "আজ রোদ আর গরম।", "Today the sun shines and it is very warm."))
L.adj("windy", "উইন্ডি", "বাতাসের, ঝড়ো হাওয়ার", "with a lot of strong moving air",
      ("It is windy in Cox's Bazar.", "কক্সবাজারে খুব বাতাস।", "There is strong wind at Cox's Bazar."))
L.adj("cloudy", "ক্লাউডি", "মেঘলা", "with grey clouds in the sky",
      ("It is cloudy today.", "আজ আকাশ মেঘলা।", "Today the sky is grey."))
L.verb("rain", "রেইন", "বৃষ্টি হওয়া", "when water falls from the sky",
       ("It rains every day in July.", "জুলাই মাসে প্রতিদিন বৃষ্টি হয়।", "In July there is rain on most days."),
       s3="rains", ing="raining", past="rained")
L.noun("season", "সিজন", "ঋতু, মৌসুম", "a part of the year with its own weather",
       ("Bangladesh has six seasons.", "বাংলাদেশে ছয়টি ঋতু।", "There are six seasons in Bangladesh."), plural="seasons")
L.noun("summer", "সামার", "গ্রীষ্মকাল", "the hottest season of the year",
       ("Summer is very hot in Dhaka.", "ঢাকায় গ্রীষ্মকাল খুব গরম।", "In Dhaka the summer is very hot."), plural="summers")
L.noun("monsoon", "মনসুন", "বর্ষাকাল", "the rainy season, from about June to October",
       ("In the monsoon it rains every day.", "বর্ষাকালে প্রতিদিন বৃষ্টি হয়।", "During the rainy season there is rain daily."),
       plural="monsoons")
L.noun("winter", "উইন্টার", "শীতকাল", "the coldest season of the year",
       ("Winter is cold in Rangpur.", "রংপুরে শীতকাল ঠান্ডা।", "In Rangpur the coldest season is really cold."), plural="winters")
L.noun("festival", "ফেস্টিভ্যাল", "উৎসব", "a special time when people celebrate together",
       ("Eid is a happy festival in Bangladesh.", "ঈদ বাংলাদেশে আনন্দের উৎসব।", "In Bangladesh Eid is a joyful celebration."),
       plural="festivals")
L.phrase("Victory Day", "ভিক্টরি ডে", "বিজয় দিবস", "the day Bangladesh celebrates its victory in 1971",
         ("Victory Day is a holiday.", "বিজয় দিবস ছুটির দিন।", "Offices and schools close for Victory Day."))
L.verb("celebrate", "সেলিব্রেট", "উদযাপন করা, পালন করা", "to do something special for a happy day",
       ("We celebrate Pohela Boishakh in April.", "আমরা এপ্রিলে পহেলা বৈশাখ উদযাপন করি।", "Pohela Boishakh is our April celebration."),
       s3="celebrates", ing="celebrating", past="celebrated")

# ------------------------------------------------------------------ phrases
L = U.lesson("phrases", "বাক্যাংশ: তারিখ, আবহাওয়া ও শুভেচ্ছা", "Phrases: dates, weather and good wishes")
L.phrase("When is your birthday?", "হোয়েন ইজ ইওর বার্থডে", "আপনার জন্মদিন কবে?", "On which date were you born?",
         ("Rafi, when is your birthday?", "রাফি, তোমার জন্মদিন কবে?", "Rafi, on which date were you born?"))
L.phrase("My birthday is on 5 May.", "মাই বার্থডে ইজ অন ফিফথ মে", "আমার জন্মদিন ৫ মে।", "I was born on 5 May.",
         ("My birthday is on 5 May, in the summer.", "আমার জন্মদিন ৫ মে, গ্রীষ্মকালে।", "I was born on 5 May, in the hot season."))
L.phrase("What's the date today?", "হোয়াটস দ্য ডেট টুডে", "আজ কত তারিখ?", "Which day of the month is it today?",
         ("Excuse me, what's the date today?", "শুনছেন, আজ কত তারিখ?", "Sorry, which day of the month is it today?"))
L.phrase("What's the weather like?", "হোয়াটস দ্য ওয়েদার লাইক", "আবহাওয়া কেমন?", "Is it hot, cold or rainy outside?",
         ("What's the weather like in Sylhet?", "সিলেটে আবহাওয়া কেমন?", "Is it hot, cold or rainy in Sylhet?"))
L.phrase("It's very hot today.", "ইটস ভেরি হট টুডে", "আজ খুব গরম।", "The temperature is high today.",
         ("It's very hot today. Drink water.", "আজ খুব গরম। পানি পান করুন।", "The temperature is high today, so have some water."))
L.phrase("It's raining.", "ইটস রেইনিং", "বৃষ্টি হচ্ছে।", "Rain is falling now.",
         ("It's raining in Dhaka now.", "ঢাকায় এখন বৃষ্টি হচ্ছে।", "Rain is falling in Dhaka at the moment."))
L.phrase("Happy New Year!", "হ্যাপি নিউ ইয়ার", "শুভ নববর্ষ!", "a greeting for the first day of the year",
         ("Happy New Year, Mina!", "শুভ নববর্ষ, মিনা!", "Best wishes for the new year, Mina!"))
L.phrase("Eid Mubarak!", "ঈদ মোবারক", "ঈদ মোবারক!", "a greeting for the Eid festival",
         ("Eid Mubarak, Mr Rahman!", "ঈদ মোবারক, জনাব রহমান!", "Happy Eid to you, Mr Rahman!"))
L.phrase("Happy birthday!", "হ্যাপি বার্থডে", "শুভ জন্মদিন!", "a greeting on someone's special day of birth",
         ("Happy birthday, Nadia!", "শুভ জন্মদিন, নাদিয়া!", "Many happy returns of the day, Nadia!"))
L.phrase("See you on Friday!", "সি ইউ অন ফ্রাইডে", "শুক্রবার দেখা হবে!", "We will meet again on Friday!",
         ("Bye, Tom! See you on Friday!", "বাই টম! শুক্রবার দেখা হবে!", "Goodbye, Tom! We will meet again on Friday!"))

# ------------------------------------------------------------------ sentences
L = U.lesson("sentences", "বাক্য: তারিখ, ঋতু ও উৎসব", "Sentences: dates, seasons and festivals")
L.sentence("My birthday is on 12 March.", "মাই বার্থডে ইজ অন টুয়েলফথ মার্চ", "আমার জন্মদিন ১২ মার্চ।", "I was born on 12 March.",
           ("My birthday is on 12 March, in the summer.", "আমার জন্মদিন ১২ মার্চ, গ্রীষ্মকালে।", "I was born on 12 March, in the hot season."))
L.sentence("Pohela Boishakh is the first day of the Bangla year.", "পহেলা বৈশাখ ইজ দ্য ফার্স্ট ডে অফ দ্য বাংলা ইয়ার",
           "পহেলা বৈশাখ বাংলা বছরের প্রথম দিন।", "Pohela Boishakh starts the Bangla calendar.",
           ("Pohela Boishakh is the first day of the Bangla year, and we celebrate it.", "পহেলা বৈশাখ বাংলা বছরের প্রথম দিন, আর আমরা দিনটা উদযাপন করি।",
            "Pohela Boishakh starts the Bangla calendar, and we celebrate it."))
L.sentence("We celebrate Eid with our family.", "উই সেলিব্রেট ঈদ উইথ আওয়ার ফ্যামিলি", "আমরা পরিবারের সাথে ঈদ উদযাপন করি।",
           "Eid is a family time for us.",
           ("We celebrate Eid with our family in Bogura.", "আমরা বগুড়ায় পরিবারের সাথে ঈদ উদযাপন করি।", "Eid is a family time for us in Bogura."))
L.sentence("It is cool in the morning in winter.", "ইট ইজ কুল ইন দ্য মর্নিং ইন উইন্টার", "শীতকালে সকালে হালকা ঠান্ডা থাকে।",
           "Winter mornings are fresh and a little cold.",
           ("It is cool in the morning in winter, so I drink hot tea.", "শীতকালে সকালে ঠান্ডা থাকে, তাই আমি গরম চা খাই।",
            "Winter mornings are fresh, so I have a hot cup of tea."))
L.sentence("The exam is on Sunday at ten o'clock.", "দি এক্সাম ইজ অন সানডে অ্যাট টেন ও'ক্লক", "পরীক্ষা রবিবার দশটায়।",
           "The test takes place at ten on Sunday.",
           ("The exam is on Sunday at ten o'clock in the morning.", "পরীক্ষা রবিবার সকাল দশটায়।", "The test takes place at ten am on Sunday."))
L.sentence("Christmas is on 25 December.", "ক্রিসমাস ইজ অন টোয়েন্টি-ফিফথ ডিসেম্বর", "বড়দিন ২৫ ডিসেম্বর।",
           "Christians celebrate on 25 December.",
           ("Christmas is on 25 December, and it is a holiday.", "বড়দিন ২৫ ডিসেম্বর, আর দিনটা ছুটি।", "Christians celebrate on 25 December, a public holiday."))
L.sentence("It is not raining today.", "ইট ইজ নট রেইনিং টুডে", "আজ বৃষ্টি হচ্ছে না।", "Today there is no rain.",
           ("It is not raining today, so we can go out.", "আজ বৃষ্টি হচ্ছে না, তাই আমরা বাইরে যেতে পারি।", "There is no rain today, so we can go outside."))
L.sentence("We don't go to school on Friday.", "উই ডোন্ট গো টু স্কুল অন ফ্রাইডে", "আমরা শুক্রবার স্কুলে যাই না।",
           "Friday is not a school day for us.",
           ("We don't go to school on Friday or on Victory Day.", "আমরা শুক্রবার আর বিজয় দিবসে স্কুলে যাই না।",
            "Friday and Victory Day are not school days for us."))

# ------------------------------------------------------------------ grammar: in / on / at
L = U.lesson(
    "grammar", "ব্যাকরণ: সময়ের আগে in, on, at", "Grammar: in, on, at with time",
    explain=(
        "১) বাংলায় সময় বোঝাতে শব্দের শেষে -এ, -তে বা -য় যোগ করি: জানুয়ারিতে, সোমবারে, পাঁচটায়। ইংরেজিতে শব্দের আগে "
        "আলাদা ছোট শব্দ বসে — in, on অথবা at — আর কোনটা বসবে, তা সময়ের ধরনের ওপর নির্ভর করে।\n"
        "২) in: মাস, বছর, ঋতু আর দিনের বড় অংশ — in May, in 2027, in winter, in the morning, in the evening।\n"
        "৩) on: বার আর তারিখ, বিশেষ দিন — on Friday, on 16 December, on my birthday, on Eid day।\n"
        "৪) at: ঘড়ির সময় আর রাত — at 5 o'clock, at ten thirty, at night, at noon।\n"
        "৫) সাধারণ ভুল: 'in Monday' (ঠিক: on Monday), 'on January' (ঠিক: in January), 'in 5 o'clock' (ঠিক: at 5 o'clock), "
        "'in night' (ঠিক: at night)। today, tomorrow, every day, this week-এর আগে কিছুই বসে না — 'on today' ভুল।\n"
        "৬) প্রশ্ন: কবে? = When is …? (When is your birthday?) কয়টায়? = What time is …? (What time is the class?)",
        "1) Bangla adds an ending for time: January-te, Sombar-e, panchta-y. English puts a small separate word before the "
        "time — in, on or at — and which one depends on the kind of time.\n"
        "2) in: months, years, seasons and long parts of the day — in May, in 2027, in winter, in the morning, in the evening.\n"
        "3) on: days and dates, special days — on Friday, on 16 December, on my birthday, on Eid day.\n"
        "4) at: clock times and night — at 5 o'clock, at ten thirty, at night, at noon.\n"
        "5) Common mistakes: 'in Monday' (right: on Monday), 'on January' (right: in January), 'in 5 o'clock' (right: at "
        "5 o'clock), 'in night' (right: at night). Nothing goes before today, tomorrow, every day or this week — "
        "'on today' is wrong.\n"
        "6) Questions: When is …? (When is your birthday?) What time is …? (What time is the class?)"),
    table=[["in", "months, years, seasons, parts of the day", "in May, in 2027, in winter, in the morning"],
           ["on", "days, dates, special days", "on Friday, on 16 December, on my birthday"],
           ["at", "clock times, night", "at 5 o'clock, at night, at noon"]])
L.phrase("in May · in winter · in the morning", "ইন মে · ইন উইন্টার · ইন দ্য মর্নিং", "in: মাস, বছর, ঋতু, দিনের অংশ (মে মাসে, শীতকালে, সকালে)",
         "in: for months, years, seasons and parts of the day",
         ("I study in the morning.", "আমি সকালে পড়াশোনা করি।", "My study time is early in the day."))
L.phrase("on Friday · on 16 December", "অন ফ্রাইডে · অন সিক্সটিন্থ ডিসেম্বর", "on: বার ও তারিখ (শুক্রবারে, ১৬ ডিসেম্বরে)",
         "on: for days and dates, like Friday or 16 December",
         ("The meeting is on Friday.", "মিটিং শুক্রবার।", "We meet on Friday."))
L.phrase("at 5 o'clock · at night", "অ্যাট ফাইভ ও'ক্লক · অ্যাট নাইট", "at: ঘড়ির সময় ও রাত (৫টায়, রাতে)",
         "at: for clock times and night, like 5 o'clock",
         ("I finish work at 5 o'clock.", "আমি ৫টায় কাজ শেষ করি।", "My work ends at 5 pm."))
L.phrase("on my birthday · on Eid day", "অন মাই বার্থডে · অন ঈদ ডে", "বিশেষ দিনেও on: জন্মদিনে, ঈদের দিনে",
         "on: also for special days, like a birthday",
         ("We visit our family on Eid day.", "ঈদের দিন আমরা আত্মীয়দের বাসায় যাই।", "On the day of Eid we go to see our relatives."))
L.phrase("today · tomorrow · every day", "টুডে · টুমরো · এভরি ডে", "এগুলোর আগে in/on/at বসে না: আজ, কাল, প্রতিদিন — 'on today' ভুল",
         "words used alone, without in, on or at: today, tomorrow",
         ("I have an exam tomorrow.", "কাল আমার পরীক্ষা।", "My test is the next day."))
L.phrase("When is …? · What time is …?", "হোয়েন ইজ · হোয়াট টাইম ইজ", "প্রশ্ন: কবে? = When is …? কয়টায়? = What time is …?",
         "questions about the day or the clock time: When is …? What time is …?",
         ("When is Eid this year?", "এ বছর ঈদ কবে?", "On which date is Eid this year?"))
L.gap("grammar", "in, on বা at লিখুন।", "Write in, on or at.", "My birthday is ___ June.", ["in"],
      "মাসের আগে in: in June।", "Before a month use in: in June.")
L.mcq("grammar", "কোনটা ঠিক?", "Which is correct?",
      ["The class starts in 9 o'clock.", "The class starts on 9 o'clock.", "The class starts at 9 o'clock."], 2,
      "ঘড়ির সময়ের আগে at।", "Before a clock time use at.")
L.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["I go there on today.", "I go there today.", "I go there in today."], 1,
      "today-র আগে কিছু বসে না।", "Nothing goes before today.")
L.gap("grammar", "in, on বা at লিখুন।", "Write in, on or at.", "Victory Day is ___ 16 December.", ["on"],
      "তারিখের আগে on: on 16 December।", "Before a date use on: on 16 December.")

# ------------------------------------------------------------------ reading
L = U.lesson(
    "reading", "পড়া: বাংলাদেশের ঋতু", "Reading: the seasons of Bangladesh",
    text=("Bangladesh has six seasons, but most people talk about three: summer, the rainy season and winter. Summer is from "
          "March to June. It is very hot, and in April and May there are sometimes storms. The rainy season starts in June. "
          "It rains a lot in July and August, and the rivers are full. Winter is from November to February. It is cold in "
          "the morning and at night, especially in the north. People drink hot tea and eat pitha. Many festivals are in "
          "winter and spring, for example Victory Day on 16 December and Pohela Boishakh on 14 April.",
          "বাংলাদেশে ছয়টি ঋতু, কিন্তু বেশিরভাগ মানুষ তিনটির কথা বলেন: গ্রীষ্ম, বর্ষা আর শীত। গ্রীষ্মকাল মার্চ থেকে জুন। খুব গরম পড়ে, "
          "আর এপ্রিল-মে মাসে মাঝে মাঝে ঝড় হয়। বর্ষাকাল শুরু হয় জুনে। জুলাই আর আগস্টে অনেক বৃষ্টি হয়, নদীগুলো ভরে যায়। "
          "শীতকাল নভেম্বর থেকে ফেব্রুয়ারি। সকালে আর রাতে ঠান্ডা থাকে, বিশেষ করে উত্তরাঞ্চলে। মানুষ গরম চা খায় আর পিঠা খায়। "
          "অনেক উৎসব শীত আর বসন্তে, যেমন ১৬ ডিসেম্বর বিজয় দিবস আর ১৪ এপ্রিল পহেলা বৈশাখ।",
          "Bangladesh has three main seasons: a hot summer from March to June, a rainy season from June with full rivers in "
          "July and August, and a cold winter from November to February. Victory Day (16 December) and Pohela Boishakh "
          "(14 April) are big festivals."))
L.noun("river", "রিভার", "নদী", "a long line of water that goes to the sea",
       ("The Padma is a river in Bangladesh.", "পদ্মা বাংলাদেশের একটা নদী।", "The Padma flows through Bangladesh."), plural="rivers")
L.noun("storm", "স্টর্ম", "ঝড়", "very strong wind and rain",
       ("There is a storm today.", "আজ ঝড় হচ্ছে।", "Strong wind and rain are here today."), plural="storms")
L.noun("north", "নর্থ", "উত্তর (দিক)", "the direction at the top of a map",
       ("Rangpur is in the north of Bangladesh.", "রংপুর বাংলাদেশের উত্তরে।", "Rangpur is at the top of the map of Bangladesh."))
L.adj("full", "ফুল", "ভরা, পূর্ণ", "holding as much as it can",
      ("The rivers are full in August.", "আগস্টে নদীগুলো ভরা থাকে।", "In August the rivers hold a lot of water."))
L.tf("reading", "শীতকাল নভেম্বর থেকে ফেব্রুয়ারি।", "Winter is from November to February.", True,
     "লেখায় আছে: Winter is from November to February।", "The text says: Winter is from November to February.")
L.mcq("reading", "জুলাই-আগস্টে কী হয়?", "What happens in July and August?", ["It rains a lot.", "It is very cold.", "There are many festivals."], 0,
      "It rains a lot in July and August — অনেক বৃষ্টি হয়।", "It rains a lot in July and August.")
L.tf("reading", "বিজয় দিবস ১৪ এপ্রিল।", "Victory Day is on 14 April.", False,
     "Victory Day on 16 December; 14 April হলো পহেলা বৈশাখ।", "Victory Day is on 16 December; 14 April is Pohela Boishakh.")

# ------------------------------------------------------------------ listening
L = U.lesson(
    "listening", "শোনা: পহেলা বৈশাখের পরিকল্পনা", "Listening: plans for Pohela Boishakh",
    script=[
        ("A", "Rupa, when is Pohela Boishakh this year?", "রুপা, এ বছর পহেলা বৈশাখ কবে?", "Rupa, on which date is Pohela Boishakh this year?"),
        ("B", "It's on Tuesday, 14 April.", "মঙ্গলবার, ১৪ এপ্রিল।", "It falls on Tuesday, 14 April."),
        ("A", "Do we have a holiday?", "আমাদের কি ছুটি আছে?", "Is it a day off for us?"),
        ("B", "Yes, there is no school on that day.", "হ্যাঁ, সেদিন স্কুল নেই।", "Yes, schools are not open that day."),
        ("A", "What's the weather like in April?", "এপ্রিলে আবহাওয়া কেমন থাকে?", "Is April hot, cold or rainy?"),
        ("B", "It's very hot and sunny, but sometimes it rains in the afternoon.", "খুব গরম আর রোদ থাকে, তবে মাঝে মাঝে বিকেলে বৃষ্টি হয়।",
         "Hot and bright, with some rain after lunch now and then."),
        ("A", "Let's go to the fair in the morning, then.", "তাহলে চলো সকালে মেলায় যাই।", "So we can visit the fair early in the day."),
        ("B", "Good idea! We can meet at eight o'clock.", "ভালো বুদ্ধি! আমরা আটটায় দেখা করতে পারি।", "I like that plan! We can meet at eight."),
    ])
L.noun("fair", "ফেয়ার", "মেলা", "an outdoor event with shops, food and games",
       ("There is a fair in our city.", "আমাদের শহরে একটা মেলা হচ্ছে।", "Our city has an outdoor event with shops and games."),
       plural="fairs")
L.phrase("Good idea!", "গুড আইডিয়া", "ভালো বুদ্ধি!", "I like that plan!",
         ("Let's go to the fair. Good idea!", "চলো মেলায় যাই। ভালো বুদ্ধি!", "We can visit the fair. I like that plan!"))
L.phrase("this year", "দিস ইয়ার", "এ বছর", "in the twelve months we are in now",
         ("Pohela Boishakh is on Tuesday this year.", "এ বছর পহেলা বৈশাখ মঙ্গলবার।", "This year Pohela Boishakh falls on Tuesday."))
L.listen("শুনুন: পহেলা বৈশাখ কবে?", "Listen: when is Pohela Boishakh?", "It's on Tuesday, 14 April.",
         ["Tuesday, 14 April", "Thursday, 14 April", "Tuesday, 4 April"], 0, "Tuesday, 14 April = মঙ্গলবার, ১৪ এপ্রিল।",
         "Tuesday, 14 April.")
L.listen("শুনুন: এপ্রিলে আবহাওয়া কেমন?", "Listen: what is the weather like in April?",
         "It's very hot and sunny, but sometimes it rains in the afternoon.", ["hot and sunny", "cold and windy", "cool and cloudy"], 0,
         "very hot and sunny = খুব গরম আর রোদ।", "very hot and sunny.")
L.listen("শুনুন: তারা কয়টায় দেখা করবে?", "Listen: what time will they meet?", "Good idea! We can meet at eight o'clock.",
         ["at 8 o'clock", "at 9 o'clock", "at 4 o'clock"], 0, "at eight o'clock = আটটায়।", "at eight o'clock.")

# ------------------------------------------------------------------ writing
L = U.lesson(
    "writing", "লেখা: আমার প্রিয় উৎসব", "Writing: my favourite festival",
    task=("আপনার প্রিয় উৎসব বা বিশেষ দিন নিয়ে ৫-৬টি বাক্য লিখুন (প্রায় ৩০ শব্দ): উৎসবের নাম, তারিখ (on দিয়ে), সেই সময়ের আবহাওয়া, "
          "আর সেদিন আপনারা কী করেন। in, on, at ঠিকভাবে ব্যবহার করুন।",
          "Write 5-6 sentences (about 30 words) about your favourite festival or special day: its name, the date (with on), "
          "the weather at that time, and what you do on that day. Use in, on and at correctly."),
    min_words=30,
    checks=[(["festival", "eid", "pohela boishakh", "victory day", "puja", "christmas", "birthday", "new year"],
             "উৎসবের নাম লিখেছেন", "You named the festival"),
            (["is on", "it's on", "it is on"], "তারিখ লিখেছেন (on দিয়ে)", "You wrote the date (with on)"),
            (["hot", "cold", "cool", "sunny", "rainy", "windy", "cloudy", "weather"], "আবহাওয়া লিখেছেন", "You wrote about the weather"),
            (["we celebrate", "we visit", "we eat", "we go", "we wear", "i celebrate", "i visit", "i go", "i wear"],
             "কী করেন লিখেছেন", "You wrote what you do"),
            (["in the morning", "in the evening", "in the afternoon", "at night", "o'clock"], "in/at দিয়ে সময় লিখেছেন",
             "You used in/at with a time")],
    model=("My favourite festival is Pohela Boishakh. It is on 14 April. The weather is very hot and sunny. In the morning we "
           "wear new clothes and go to a fair. We eat panta bhat and fish. At night we visit our grandparents.",
           "আমার সবচেয়ে প্রিয় উৎসব পহেলা বৈশাখ। এটা ১৪ এপ্রিল। আবহাওয়া খুব গরম আর রোদেলা। সকালে আমরা নতুন জামা পরে মেলায় যাই। "
           "আমরা পান্তা ভাত আর মাছ খাই। রাতে দাদা-দাদির বাসায় যাই।",
           "The writer loves Pohela Boishakh on 14 April: hot, sunny weather, new clothes, a fair, panta bhat and fish, and a "
           "night visit to the grandparents."))
L.sentence("My favourite festival is Eid.", "মাই ফেভারিট ফেস্টিভ্যাল ইজ ঈদ", "আমার সবচেয়ে প্রিয় উৎসব ঈদ।", "Eid is the festival I like most.",
           ("My favourite festival is Eid, because I meet my family.", "আমার সবচেয়ে প্রিয় উৎসব ঈদ, কারণ পরিবারের সবার সাথে দেখা হয়।",
            "Eid is the festival I like most, because I see my family."))
L.sentence("We wear new clothes on Eid day.", "উই ওয়্যার নিউ ক্লোদস অন ঈদ ডে", "ঈদের দিন আমরা নতুন জামা পরি।",
           "On Eid day everyone puts on new clothes.",
           ("We wear new clothes on Eid day and visit our family.", "ঈদের দিন আমরা নতুন জামা পরি আর আত্মীয়দের বাসায় যাই।",
            "On Eid day we put on new clothes and see our family."))

# ------------------------------------------------------------------ speaking
L = U.lesson(
    "speaking", "বলা: জন্মদিন, আজকের তারিখ ও আবহাওয়া", "Speaking: birthdays, today's date and the weather",
    task=("জোরে বলুন: একজন বন্ধুকে তার জন্মদিন জিজ্ঞেস করুন (When is your birthday?), নিজের জন্মদিন বলুন (on দিয়ে), "
          "আজকের বার ও তারিখ বলুন, আজকের আবহাওয়া বলুন, আর আপনার প্রিয় ঋতু বলুন।",
          "Say aloud: ask a friend about their birthday (When is your birthday?), say your own birthday (with on), say "
          "today's day and date, describe today's weather and say your favourite season."),
    checks=[(["when is your birthday", "when's your birthday"], "জন্মদিন জিজ্ঞেস করেছেন", "You asked about a birthday"),
            (["my birthday is"], "নিজের জন্মদিন বলেছেন", "You said your birthday"),
            (["today is"], "আজকের বার/তারিখ বলেছেন", "You said today's day or date"),
            (["hot", "cold", "cool", "sunny", "rainy", "raining", "windy", "cloudy"], "আবহাওয়া বলেছেন", "You described the weather"),
            (["summer", "winter", "monsoon", "rainy season", "spring"], "ঋতু বলেছেন", "You named a season")],
    model=("When is your birthday, Sakib? My birthday is on 3 October. Today is Sunday, 25 December. It is cool and sunny "
           "today. My favourite season is winter.",
           "সাকিব, তোমার জন্মদিন কবে? আমার জন্মদিন ৩ অক্টোবর। আজ রবিবার, ২৫ ডিসেম্বর। আজ হালকা ঠান্ডা আর রোদ। "
           "আমার সবচেয়ে প্রিয় ঋতু শীতকাল।",
           "The speaker asks Sakib about his birthday, says theirs is on 3 October, gives today's date (Sunday, 25 December), "
           "the cool, sunny weather and a favourite season, winter."))
L.phrase("My favourite season is winter.", "মাই ফেভারিট সিজন ইজ উইন্টার", "আমার সবচেয়ে প্রিয় ঋতু শীতকাল।",
         "Of all the seasons I like winter most.",
         ("My favourite season is winter, because it is cool.", "আমার সবচেয়ে প্রিয় ঋতু শীতকাল, কারণ তখন হালকা ঠান্ডা থাকে।",
          "I like winter most because the weather is fresh."))
L.sentence("Today is Sunday, 25 December.", "টুডে ইজ সানডে, টোয়েন্টি-ফিফথ ডিসেম্বর", "আজ রবিবার, ২৫ ডিসেম্বর।",
           "This day is Sunday, 25 December.",
           ("Today is Sunday, 25 December, and it is Christmas.", "আজ রবিবার, ২৫ ডিসেম্বর, আজ বড়দিন।",
            "This day is Sunday, 25 December — Christmas Day."))

# ------------------------------------------------------------------ unit test
T = U.test
T.mcq("vocab", "বছরের নবম মাস কোনটা?", "Which is the ninth month of the year?", ["November", "September", "October"], 1,
      "September = নবম মাস।", "September is the ninth month.")
T.mcq("vocab", "'21st' কীভাবে পড়বেন?", "How do you read '21st'?", ["twenty-one", "twenty-first", "twentieth"], 1,
      "21st = twenty-first (একুশতম)।", "21st = twenty-first.")
T.mcq("vocab", "'monsoon' মানে কী?", "What does 'monsoon' mean?",
      ["বর্ষাকাল / the rainy season", "শীতকাল / the cold season", "উৎসব / a festival"], 0,
      "monsoon = বর্ষাকাল।", "monsoon = the rainy season.")
T.gap("grammar", "in, on বা at লিখুন।", "Write in, on or at.", "The class starts ___ 10 o'clock.", ["at"],
      "ঘড়ির সময়ের আগে at।", "Before a clock time use at.")
T.gap("grammar", "in, on বা at লিখুন।", "Write in, on or at.", "We have a holiday ___ Friday.", ["on"],
      "বারের আগে on।", "Before a day use on.")
T.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["It is cold on January.", "It is cold in January.", "It is cold at January."], 1,
      "মাসের আগে in।", "Before a month use in.")
T.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["I sleep in night.", "I sleep on night.", "I sleep at night."], 2,
      "রাতের আগে at: at night।", "Use at night.")
T.listen("শুনুন: মেয়েটির জন্মদিন কবে?", "Listen: when is the girl's birthday?", "My birthday is on the second of August.",
         ["2 August", "12 August", "2 April"], 0, "the second of August = ২ আগস্ট।", "the second of August = 2 August.")
T.listen("শুনুন: আজ আবহাওয়া কেমন?", "Listen: what is the weather like today?", "It's cloudy and windy today. Maybe it will rain.",
         ["sunny and hot", "cloudy and windy", "cool and sunny"], 1, "cloudy and windy = মেঘলা আর বাতাস।", "cloudy and windy.")
T.listen("শুনুন: মিটিং কবে?", "Listen: when is the meeting?", "The meeting is on Monday at three o'clock.",
         ["Monday at 3", "Sunday at 3", "Monday at 8"], 0, "on Monday at three o'clock = সোমবার ৩টা।", "on Monday at three o'clock.")
T.tf("reading", "পড়ুন: 'Pohela Boishakh is on 14 April. People wear red and white.' — পহেলা বৈশাখ ১৪ এপ্রিল।",
     "Read: 'Pohela Boishakh is on 14 April. People wear red and white.' — Pohela Boishakh is on 14 April.", True,
     "লেখায় আছে on 14 April।", "The text says on 14 April.")
T.mcq("reading", "পড়ুন: 'Winter is from November to February. It is cold at night.' — রাতে আবহাওয়া কেমন?",
      "Read: 'Winter is from November to February. It is cold at night.' — What is it like at night?",
      ["hot", "cold", "rainy"], 1, "It is cold at night।", "It is cold at night.")
T.type("writing", "ইংরেজিতে লিখুন: 'আপনার জন্মদিন কবে?'", "Write in English: 'On which date were you born?' (start with When)",
       ["When is your birthday?", "When's your birthday?", "When is your birthday"], "When is your birthday?", "When is your birthday?")
T.order("writing", "শব্দ সাজিয়ে বাক্য বানান।", "Put the words in order to make a sentence.",
        ["Victory", "Day", "is", "on", "16", "December."], "উৎসবের নাম + is + on + তারিখ।", "Name of the day + is + on + the date.")

if __name__ == "__main__":
    U.save()
