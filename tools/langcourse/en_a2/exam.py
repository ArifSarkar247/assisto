"""English A2 practice exam (assisto.lp.exam/1) — Assisto's own writing, in the public four-skill shape
(listening 4 parts / 20 questions, reading 4 parts / 20 questions, writing 2 tasks, speaking 3 tasks)."""
import json
import os

from enlib import WT, spread

OUT = os.path.join(WT, "exam-a2-1.json")


def bi(bn, en):
    return {"bn": bn, "en": en}


def lq(i, tts, pbn, pen, opts, ans, xbn, xen):
    return {"id": i, "type": "listen_mcq", "skill": "listening", "tts": tts, "prompt": bi(pbn, pen),
            "options": opts, "answer": ans, "explain": bi(xbn, xen)}


def ltf(i, tts, pbn, pen, ans, xbn, xen):
    return {"id": i, "type": "tf", "skill": "listening", "tts": tts, "prompt": bi(pbn, pen),
            "answer": ans, "explain": bi(xbn, xen)}


def rtf(i, pbn, pen, ans, xbn, xen):
    return {"id": i, "type": "tf", "skill": "reading", "prompt": bi(pbn, pen), "answer": ans, "explain": bi(xbn, xen)}


def rmcq(i, pbn, pen, opts, ans, xbn, xen):
    return {"id": i, "type": "mcq", "skill": "reading", "prompt": bi(pbn, pen), "options": opts, "answer": ans,
            "explain": bi(xbn, xen)}


def chk(any_, bn, en):
    return {"any": any_, "bn": bn, "en": en}


INTERVIEW = [
    "Today on City Radio we are talking to Shirin Akter. Shirin, you started a cooking school in Chattogram. When did you start it?",
    "I started it three years ago, in 2023. Before that I worked in a hotel kitchen for ten years.",
    "Who are your students?",
    "Most of them are young women, but we also have some men and a few students from abroad. At the moment we have forty students.",
    "What do they learn?",
    "They learn Bangladeshi dishes, like biryani and fish curry, and they also learn how to run a small food business.",
    "And what are your plans for next year?",
    "We're going to open a second school in Sylhet. I'm also going to write a cookbook, but I haven't started it yet!",
]

listening = {
    "id": "listening", "skill": "listening", "minutes": 25, "title": bi("শোনা", "Listening"),
    "parts": [
        {"id": "h1", "plays": 2,
         "instructions": bi("ছয়টা ছোট কথোপকথন শুনবেন, প্রতিটা দুইবার। প্রতিটা প্রশ্নে সঠিক উত্তর বেছে নিন।",
                            "You will hear six short conversations, each twice. Choose the correct answer for each question."),
         "questions": [
             lq("h1-1", "A: How was your trip to Sylhet?\nB: It was great, but the train was two hours late, so we arrived at midnight.",
                "ট্রেন কত দেরি করেছিল?", "How late was the train?", ["one hour", "two hours", "twelve hours"], 1,
                "\"the train was two hours late\" — দুই ঘণ্টা। midnight হলো পৌঁছানোর সময়।", "\"the train was two hours late\"; midnight was the arrival time."),
             lq("h1-2", "A: Which phone did you buy in the end?\nB: The black one. The white one had a better camera, but it was much more expensive.",
                "লোকটা কোন ফোন কিনেছিল?", "Which phone did the man buy?", ["the white one", "the black one", "neither phone"], 1,
                "\"The black one\" — কালোটা; সাদাটা বেশি দামি ছিল।", "\"The black one\"; the white one was more expensive."),
             lq("h1-3", "A: You don't look well. What's the matter?\nB: I've had a headache since this morning, and now I feel dizzy.\nA: You should go home and rest.",
                "মেয়েটার কী সমস্যা?", "What is the woman's problem?", ["a toothache", "a headache and dizziness", "a stomach ache"], 1,
                "\"a headache … I feel dizzy\" — মাথাব্যথা আর মাথা ঘোরা।", "\"a headache … I feel dizzy\"."),
             lq("h1-4", "A: What are you doing this weekend?\nB: On Friday I'm visiting my aunt in Gazipur, and on Saturday I'm going to clean the flat.",
                "শনিবার সে কী করবে?", "What is she going to do on Saturday?", ["visit her aunt", "clean the flat", "go to Gazipur"], 1,
                "\"on Saturday I'm going to clean the flat\"।", "\"on Saturday I'm going to clean the flat\"."),
             lq("h1-5", "A: Have you ever been abroad?\nB: Yes, I've been to India twice and to Nepal once. I went to Nepal last year.",
                "সে কতবার ভারতে গিয়েছে?", "How many times has he been to India?", ["once", "twice", "three times"], 1,
                "\"I've been to India twice\" — দুবার; নেপালে একবার।", "\"I've been to India twice\"; Nepal once."),
             lq("h1-6", "A: Excuse me, is this seat free?\nB: Sorry, my friend is sitting here. But the seat next to the window is free.",
                "কোন সিটটা খালি?", "Which seat is free?", ["the seat next to the window", "the seat of her friend", "no seat"], 0,
                "\"the seat next to the window is free\" — জানালার পাশেরটা।", "\"the seat next to the window is free\"."),
         ]},
        {"id": "h2", "plays": 1,
         "instructions": bi("চারটা ঘোষণা শুনবেন (স্টেশন, শপিং মল, হাসপাতাল, আবহাওয়া), প্রতিটা একবার। বাক্যটা সত্য না মিথ্যা বলুন।",
                            "You will hear four announcements (station, shopping mall, hospital, weather), each once. Say whether each sentence is true or false."),
         "questions": [
             ltf("h2-1", "Attention, please. The ten o'clock train to Rajshahi will leave from platform two, not platform five. We are sorry for the change.",
                 "সত্য না মিথ্যা: রাজশাহীর ট্রেন পাঁচ নম্বর প্ল্যাটফর্ম থেকে ছাড়বে।",
                 "True or false: the train to Rajshahi will leave from platform five.", False,
                 "\"from platform two, not platform five\" — দুই নম্বর থেকে।", "\"from platform two, not platform five\"."),
             ltf("h2-2", "Dear customers, the shopping mall will close in fifteen minutes. Please take your shopping to the nearest counter now.",
                 "সত্য না মিথ্যা: শপিং মল পনেরো মিনিট পরে বন্ধ হবে।", "True or false: the shopping mall will close in fifteen minutes.", True,
                 "\"will close in fifteen minutes\"।", "\"will close in fifteen minutes\"."),
             ltf("h2-3", "Visitors, please note: you mustn't use your phone in the children's ward. Visiting hours are from four to six in the afternoon.",
                 "সত্য না মিথ্যা: শিশুদের ওয়ার্ডে ফোন ব্যবহার করা যায়।", "True or false: you can use your phone in the children's ward.", False,
                 "\"you mustn't use your phone\" — নিষেধ।", "\"you mustn't use your phone\" — it is not allowed."),
             ltf("h2-4", "Here is the weather for tomorrow. It will be cold and foggy in the north in the morning, but it will be sunny everywhere in the afternoon.",
                 "সত্য না মিথ্যা: আগামীকাল বিকেলে সবখানে রোদ থাকবে।", "True or false: tomorrow afternoon it will be sunny everywhere.", True,
                 "\"it will be sunny everywhere in the afternoon\"।", "\"it will be sunny everywhere in the afternoon\"."),
         ]},
        {"id": "h3", "plays": 2,
         "instructions": bi("রেডিওতে একটা রান্নার স্কুলের মালিকের সাক্ষাৎকার শুনবেন, দুইবার। পাঁচটা প্রশ্নের উত্তর বেছে নিন।",
                            "You will hear a radio interview with the owner of a cooking school, twice. Choose the answers to five questions."),
         "questions": [
             lq("h3-1", INTERVIEW[0] + "\n" + INTERVIEW[1], "শিরিন কবে স্কুলটা শুরু করেছিলেন?", "When did Shirin start the school?",
                ["ten years ago", "three years ago", "last year"], 1,
                "\"I started it three years ago\" — তিন বছর আগে; দশ বছর তিনি হোটেলে কাজ করেছিলেন।",
                "\"I started it three years ago\"; she worked in a hotel for ten years."),
             lq("h3-2", INTERVIEW[1], "স্কুলের আগে শিরিন কী করতেন?", "What did Shirin do before the school?",
                ["She worked in a hotel kitchen.", "She was a teacher.", "She had a restaurant in Sylhet."], 0,
                "\"I worked in a hotel kitchen for ten years\"।", "\"I worked in a hotel kitchen for ten years\"."),
             lq("h3-3", INTERVIEW[2] + "\n" + INTERVIEW[3], "এখন কতজন ছাত্রছাত্রী?", "How many students are there now?", ["14", "40", "4"], 1,
                "\"At the moment we have forty students\" — ৪০ জন।", "\"At the moment we have forty students\"."),
             lq("h3-4", INTERVIEW[4] + "\n" + INTERVIEW[5], "রান্না ছাড়া ছাত্রছাত্রীরা আর কী শেখে?", "What else do the students learn, apart from cooking?",
                ["how to speak English", "how to run a small food business", "how to grow vegetables"], 1,
                "\"how to run a small food business\" — ছোট খাবারের ব্যবসা চালানো।", "\"how to run a small food business\"."),
             lq("h3-5", INTERVIEW[6] + "\n" + INTERVIEW[7], "আগামী বছর শিরিন কী করবেন?", "What is Shirin going to do next year?",
                ["open a school in Sylhet", "close the school", "move to Chattogram"], 0,
                "\"We're going to open a second school in Sylhet\"। বই লেখা এখনো শুরু হয়নি।",
                "\"We're going to open a second school in Sylhet\". She hasn't started the book yet."),
         ]},
        {"id": "h4", "plays": 2,
         "instructions": bi("পাঁচটা ভয়েস মেসেজ শুনবেন, প্রতিটা দুইবার। সঠিক উত্তর বেছে নিন।",
                            "You will hear five voice messages, each twice. Choose the correct answer."),
         "questions": [
             lq("h4-1", "Hi Rafi, it's Monir. I'm sorry, but I can't come to the meeting at three. My bus has broken down. Could we meet at five instead?",
                "মনির কয়টায় দেখা করতে চায়?", "What time does Monir want to meet?", ["at three", "at five", "at four"], 1,
                "\"Could we meet at five instead?\" — পাঁচটায়।", "\"Could we meet at five instead?\"."),
             lq("h4-2", "Hello, this is Green Bank. Your new card is ready. You can collect it from our Dhanmondi branch from Sunday. Please bring your NID.",
                "কার্ড নিতে কী নিয়ে যেতে হবে?", "What must the person bring to collect the card?", ["a photo", "the NID", "the old card"], 1,
                "\"Please bring your NID\"।", "\"Please bring your NID\"."),
             lq("h4-3", "Hi Mum. I've just arrived in Khulna. The trip was fine, but I've lost my umbrella on the bus! I'll call you tonight.",
                "ছেলে বাসে কী হারিয়েছে?", "What has the son lost on the bus?", ["his phone", "his umbrella", "his ticket"], 1,
                "\"I've lost my umbrella on the bus\"।", "\"I've lost my umbrella on the bus\"."),
             lq("h4-4", "Good morning, Mrs Das. This is the dentist's office. Your appointment is on Wednesday, not Tuesday, at half past eleven.",
                "দাঁতের ডাক্তারের অ্যাপয়েন্টমেন্ট কবে?", "When is the dentist's appointment?",
                ["Tuesday at 11:30", "Wednesday at 11:30", "Wednesday at 10:30"], 1,
                "\"on Wednesday, not Tuesday, at half past eleven\" — বুধবার ১১:৩০।", "\"on Wednesday, not Tuesday, at half past eleven\"."),
             lq("h4-5", "Hello, it's Lipi. We're having a picnic at the lake on Friday. Would you like to come? Please bring some fruit, and don't forget a hat. It will be hot!",
                "লিপি কী আনতে বলেছে?", "What does Lipi ask you to bring?", ["some fruit and a hat", "a cake and water", "chairs"], 0,
                "\"Please bring some fruit, and don't forget a hat\"।", "\"Please bring some fruit, and don't forget a hat\"."),
         ]},
    ],
}

reading = {
    "id": "reading", "skill": "reading", "minutes": 30, "title": bi("পড়া", "Reading"),
    "parts": [
        {"id": "l1",
         "instructions": bi("পাঁচটা নোটিশ বা মেসেজ পড়ুন। প্রতিটার নিচের বাক্যটা সত্য না মিথ্যা বলুন।",
                            "Read five notices or messages. Say whether the sentence under each one is true or false."),
         "questions": [
             rtf("l1-1", "নোটিশ: 'LIFT OUT OF ORDER. Please use the stairs. The engineer will come on Monday.' — লিফট আজ চলছে।",
                 "Notice: 'LIFT OUT OF ORDER. Please use the stairs. The engineer will come on Monday.' — The lift is working today.", False,
                 "OUT OF ORDER = নষ্ট, চলছে না।", "OUT OF ORDER = it is broken."),
             rtf("l1-2", "মেসেজ: 'Sorry, I'm going to be late. The traffic in Farmgate is terrible. Start the meeting without me. — Kamal' — কামাল চান মিটিং তাঁকে ছাড়াই শুরু হোক।",
                 "Message: 'Sorry, I'm going to be late. The traffic in Farmgate is terrible. Start the meeting without me. — Kamal' — Kamal wants the meeting to start without him.", True,
                 "Start the meeting without me।", "Start the meeting without me."),
             rtf("l1-3", "নোটিশ: 'Free eye test for people over 60. Every Thursday, 9 am to 1 pm.' — চোখ পরীক্ষার জন্য টাকা দিতে হবে।",
                 "Notice: 'Free eye test for people over 60. Every Thursday, 9 am to 1 pm.' — You have to pay for the eye test.", False,
                 "Free = বিনা মূল্যে।", "Free = no cost."),
             rtf("l1-4", "ওষুধের লেবেল: 'Take two tablets twice a day after meals. Don't drive after taking this medicine.' — দিনে মোট চারটা ট্যাবলেট খেতে হবে।",
                 "Medicine label: 'Take two tablets twice a day after meals. Don't drive after taking this medicine.' — You take four tablets a day in total.", True,
                 "two tablets × twice = ৪টা।", "two tablets × twice = four."),
             rtf("l1-5", "নোটিশ: 'TO-LET: 2-bedroom flat, 18,000 taka. Bills included. Students not allowed.' — ছাত্ররা এই ফ্ল্যাট ভাড়া নিতে পারে।",
                 "Notice: 'TO-LET: 2-bedroom flat, 18,000 taka. Bills included. Students not allowed.' — Students can rent this flat.", False,
                 "Students not allowed — ছাত্রদের জন্য নয়।", "Students not allowed."),
         ]},
        {"id": "l2",
         "instructions": bi("রুমানার ই-মেইলটা পড়ুন। প্রতিটা প্রশ্নের সঠিক উত্তর বেছে নিন।",
                            "Read Rumana's email. Choose the correct answer for each question."),
         "text": {
             "target": ("Hi Anika,\nI'm sorry I didn't write last week, but I was very busy. I've got a new job! I'm working for a travel "
                        "company in Banani. I started on 1 March, so I've been there for three weeks now. I help customers book hotels "
                        "and flights. My manager is strict but very kind, and my colleagues are friendly.\n"
                        "The only problem is the journey. I live in Mirpur, so I have to take the metro and then a bus. It takes more "
                        "than an hour. I'm going to look for a flat nearer my office next month.\n"
                        "Are you still coming to Dhaka in April? We could go to the new restaurant near my office. They make the best "
                        "kacchi biryani in the city!\nLove,\nRumana"),
             "bn": ("হাই আনিকা,\nগত সপ্তাহে লিখতে পারিনি বলে দুঃখিত, খুব ব্যস্ত ছিলাম। আমি নতুন চাকরি পেয়েছি! বনানীর একটা ট্রাভেল কোম্পানিতে কাজ করছি। "
                    "১ মার্চ শুরু করেছি, তাই এখন তিন সপ্তাহ হলো। গ্রাহকদের হোটেল আর ফ্লাইট বুক করতে সাহায্য করি। আমার ম্যানেজার কড়া কিন্তু খুব ভালো, "
                    "আর সহকর্মীরা বন্ধুসুলভ।\nএকমাত্র সমস্যা যাতায়াত। আমি মিরপুরে থাকি, তাই মেট্রো আর তারপর বাসে যেতে হয়। এক ঘণ্টার বেশি লাগে। "
                    "আগামী মাসে অফিসের কাছে একটা ফ্ল্যাট খুঁজব।\nতুমি কি এখনো এপ্রিলে ঢাকায় আসছ? আমরা আমার অফিসের কাছের নতুন রেস্তোরাঁয় যেতে পারি। "
                    "ওরা শহরের সবচেয়ে ভালো কাচ্চি বিরিয়ানি বানায়!\nভালোবাসা,\nরুমানা"),
             "en": ("Rumana started a new job at a travel company in Banani on 1 March. She likes her manager and colleagues, but the trip "
                    "from Mirpur takes over an hour, so she will look for a nearer flat next month. She invites Anika to a restaurant in April."),
         },
         "questions": [
             rmcq("l2-1", "রুমানা গত সপ্তাহে কেন লেখেনি?", "Why didn't Rumana write last week?", ["She was ill.", "She was very busy.", "She was abroad."], 1,
                  "I was very busy।", "I was very busy."),
             rmcq("l2-2", "রুমানা কত দিন ধরে নতুন চাকরিতে আছে?", "How long has Rumana had the new job?", ["one week", "three weeks", "three months"], 1,
                  "I've been there for three weeks now।", "I've been there for three weeks now."),
             rmcq("l2-3", "অফিসে তার কাজ কী?", "What is her job at the office?",
                  ["She drives tourists.", "She helps customers book hotels and flights.", "She cooks in a restaurant."], 1,
                  "I help customers book hotels and flights।", "I help customers book hotels and flights."),
             rmcq("l2-4", "রুমানার কী সমস্যা?", "What is Rumana's problem?",
                  ["Her manager is unkind.", "Her trip to work is long.", "Her salary is low."], 1,
                  "The only problem is the journey … more than an hour।", "The only problem is the journey … more than an hour."),
             rmcq("l2-5", "আগামী মাসে রুমানা কী করবে?", "What is Rumana going to do next month?",
                  ["look for a flat nearer her office", "change her job", "visit Anika"], 0,
                  "I'm going to look for a flat nearer my office next month।", "I'm going to look for a flat nearer my office next month."),
         ]},
        {"id": "l3",
         "instructions": bi("লেখাটা পড়ুন। প্রতিটা বাক্য সত্য না মিথ্যা বলুন।",
                            "Read the article. Say whether each sentence is true or false."),
         "text": {
             "target": ("PLANTING TREES IN OUR CITY\nLast year a group of students from a college in Rajshahi started a project called "
                        "\"One Student, One Tree\". The city was getting hotter every summer, and there were not enough trees near the "
                        "roads. So the students decided to plant trees. In the first month they planted five hundred young trees near "
                        "schools and bus stops. Every student had to water one tree twice a week.\nSome people laughed at them at first, "
                        "but now many shopkeepers help them. The city office has given them free water. So far the students have planted "
                        "more than three thousand trees. Next year they are going to start the same project in two more cities."),
             "bn": ("আমাদের শহরে গাছ লাগানো\nগত বছর রাজশাহীর একটা কলেজের একদল ছাত্রছাত্রী \"এক শিক্ষার্থী, এক গাছ\" নামে একটা প্রকল্প শুরু করে। "
                    "প্রতি গ্রীষ্মে শহর আরও গরম হচ্ছিল, আর রাস্তার পাশে যথেষ্ট গাছ ছিল না। তাই ছাত্রছাত্রীরা গাছ লাগানোর সিদ্ধান্ত নেয়। প্রথম মাসে তারা "
                    "স্কুল ও বাসস্ট্যান্ডের কাছে পাঁচশো চারা গাছ লাগায়। প্রত্যেক শিক্ষার্থীকে সপ্তাহে দুবার একটা গাছে পানি দিতে হতো।\nশুরুতে কেউ কেউ "
                    "তাদের নিয়ে হাসাহাসি করেছিল, কিন্তু এখন অনেক দোকানদার তাদের সাহায্য করেন। সিটি অফিস তাদের বিনা মূল্যে পানি দিয়েছে। এ পর্যন্ত "
                    "ছাত্রছাত্রীরা তিন হাজারের বেশি গাছ লাগিয়েছে। আগামী বছর তারা আরও দুটো শহরে একই প্রকল্প শুরু করবে।"),
             "en": ("College students in Rajshahi started \"One Student, One Tree\" because the city was getting hotter. They planted 500 trees "
                    "in the first month and water them twice a week. Shopkeepers and the city office now help. They have planted over 3,000 "
                    "trees and will start in two more cities next year."),
         },
         "questions": [
             rtf("l3-1", "প্রকল্পটা শুরু করেছিল একটা কলেজের ছাত্রছাত্রীরা।", "College students started the project.", True,
                 "a group of students from a college in Rajshahi।", "a group of students from a college in Rajshahi."),
             rtf("l3-2", "প্রথম মাসে তারা তিন হাজার গাছ লাগিয়েছিল।", "They planted three thousand trees in the first month.", False,
                 "প্রথম মাসে পাঁচশো; এ পর্যন্ত মোট তিন হাজারের বেশি।", "500 in the first month; more than 3,000 so far in total."),
             rtf("l3-3", "প্রত্যেক শিক্ষার্থী সপ্তাহে দুবার একটা গাছে পানি দিত।", "Every student watered one tree twice a week.", True,
                 "Every student had to water one tree twice a week।", "Every student had to water one tree twice a week."),
             rtf("l3-4", "শুরু থেকেই সবাই প্রকল্পটা পছন্দ করেছিল।", "Everyone liked the project from the start.", False,
                 "Some people laughed at them at first — শুরুতে কেউ কেউ হেসেছিল।", "Some people laughed at them at first."),
             rtf("l3-5", "আগামী বছর প্রকল্পটা আরও দুটো শহরে শুরু হবে।", "Next year the project will start in two more cities.", True,
                 "they are going to start the same project in two more cities।", "they are going to start the same project in two more cities."),
         ]},
        {"id": "l4",
         "instructions": bi("ছোট লেখাটার প্রতিটা ফাঁকের জন্য সঠিক শব্দ বেছে নিন।",
                            "Choose the right word for each gap in the short text."),
         "text": {
             "target": ("My name is Habib. I (1) ___ born in a small village near Bogura. When I was a child, we (2) ___ have electricity. "
                        "Now I live in Dhaka and I (3) ___ worked as a driver for six years. Dhaka is (4) ___ than my village, but it is "
                        "much noisier. Next year I (5) ___ going to visit my village with my children."),
             "bn": ("আমার নাম হাবিব। আমি বগুড়ার কাছে একটা ছোট গ্রামে জন্মেছিলাম। ছোটবেলায় আমাদের বিদ্যুৎ ছিল না। এখন আমি ঢাকায় থাকি, ছয় বছর ধরে "
                    "ড্রাইভারের কাজ করছি। ঢাকা আমার গ্রামের চেয়ে বড়, কিন্তু অনেক বেশি কোলাহল। আগামী বছর আমি বাচ্চাদের নিয়ে গ্রামে যাব।"),
             "en": ("Habib was born near Bogura, had no electricity as a child, has worked as a driver in Dhaka for six years and will visit "
                    "his village next year."),
         },
         "questions": [
             rmcq("l4-1", "ফাঁক (1)", "Gap (1)", ["am", "was", "were"], 1, "জন্ম: I was born।", "Birth: I was born."),
             rmcq("l4-2", "ফাঁক (2)", "Gap (2)", ["didn't", "don't", "weren't"], 0, "অতীতের না-বাচক: didn't have।", "Past negative: didn't have."),
             rmcq("l4-3", "ফাঁক (3)", "Gap (3)", ["has", "have", "am"], 1, "I + have + worked (… for six years)।", "I + have + worked (… for six years)."),
             rmcq("l4-4", "ফাঁক (4)", "Gap (4)", ["big", "bigger", "biggest"], 1, "তুলনা + than: bigger than।", "Comparison + than: bigger than."),
             rmcq("l4-5", "ফাঁক (5)", "Gap (5)", ["am", "will", "have"], 0, "পরিকল্পনা: I am going to।", "Plan: I am going to."),
         ]},
    ],
}

writing = {
    "id": "writing", "skill": "writing", "minutes": 30, "title": bi("লেখা", "Writing"),
    "parts": [
        {"id": "s1",
         "instructions": bi("একটা ছোট মেসেজ লিখুন (প্রায় ৩৫ শব্দ)। তিনটা বিষয়ই লিখতে হবে।",
                            "Write a short message (about 35 words). Cover all three points."),
         "task": bi("আপনার বন্ধু ইমরান আপনাকে শনিবার তার জন্মদিনের পার্টিতে দাওয়াত দিয়েছে, কিন্তু আপনি যেতে পারবেন না। ইমরানকে লিখুন: (১) দাওয়াতের জন্য "
                    "ধন্যবাদ, (২) কেন আসতে পারবেন না, (৩) অন্য একটা দিনে দেখা করার প্রস্তাব।",
                    "Your friend Imran has invited you to his birthday party on Saturday, but you can't go. Write to Imran: (1) thank him for the "
                    "invitation, (2) say why you can't come, (3) suggest meeting on another day."),
         "min_words": 35,
         "checks": [
             chk(["thank you for", "thanks for"], "দাওয়াতের জন্য ধন্যবাদ", "Thanks for the invitation"),
             chk(["can't come", "cannot come", "i'm sorry", "i'm afraid", "can't go"], "আসতে না পারার কথা", "Says you can't come"),
             chk(["because", "i have to", "i'm going to", "i'm visiting", "i'm working"], "কারণ", "Gives a reason"),
             chk(["shall we", "could we", "can we", "would you like to", "let's", "how about"], "অন্য দিনের প্রস্তাব", "Suggests another day"),
         ],
         "model": {
             "target": ("Hi Imran, thank you for inviting me to your party! I'm sorry, but I can't come on Saturday because I have to work "
                        "late. Could we meet on Sunday evening? I'll bring your present. Happy birthday! Sakib"),
             "bn": ("হাই ইমরান, পার্টিতে দাওয়াত দেওয়ার জন্য ধন্যবাদ! দুঃখিত, শনিবার আসতে পারব না, কারণ দেরি পর্যন্ত কাজ করতে হবে। রবিবার সন্ধ্যায় দেখা করতে পারি? "
                    "তোমার উপহার নিয়ে আসব। শুভ জন্মদিন! সাকিব"),
             "en": "Sakib thanks Imran, says he has to work late on Saturday, suggests Sunday evening and promises a present.",
         }},
        {"id": "s2",
         "instructions": bi("একটা ই-মেইল লিখুন (প্রায় ৭০ শব্দ)। শুরুতে সম্বোধন, শেষে বিদায়।",
                            "Write an email (about 70 words). Start with a greeting and end with a closing."),
         "task": bi("আপনার একজন অনলাইন বন্ধু জানতে চেয়েছে, গত ছুটিতে আপনি কী করেছিলেন। তাকে লিখুন: কোথায় গিয়েছিলেন ও কার সাথে, সেখানে কী কী করেছিলেন, "
                    "কেমন লেগেছিল, আর আগামী ছুটিতে কী করবেন (going to)।",
                    "An online friend asked what you did on your last holiday. Write to them: where you went and who with, what you did there, "
                    "how you felt and what you are going to do on your next holiday (going to)."),
         "min_words": 70,
         "checks": [
             chk(["hi ", "hello", "dear"], "সম্বোধন", "Greeting"),
             chk(["went", "visited", "travelled", "stayed"], "অতীতের ক্রিয়া (went, visited)", "Past verbs (went, visited)"),
             chk(["with my", "with our", "with a friend", "alone"], "কার সাথে", "Who with"),
             chk(["it was", "felt", "enjoyed", "had a good time", "was amazing", "was beautiful"], "কেমন লেগেছিল", "How you felt"),
             chk(["going to", "next holiday", "next year", "next month"], "পরের পরিকল্পনা (going to)", "Next plan (going to)"),
         ],
         "model": {
             "target": ("Hi Sara,\nThanks for your email. Last month I went to Sylhet with my family for four days. We stayed in a small guest "
                        "house near the tea gardens. We walked in the hills, visited a beautiful lake and took a boat. The food was "
                        "delicious, and the weather was cool. I had a great time! On my next holiday I'm going to visit Cox's Bazar, "
                        "because I want to swim in the sea.\nBest wishes,\nMitu"),
             "bn": ("হাই সারা,\nই-মেইলের জন্য ধন্যবাদ। গত মাসে আমি পরিবারের সাথে চার দিনের জন্য সিলেট গিয়েছিলাম। আমরা চা-বাগানের কাছে একটা ছোট গেস্ট হাউসে "
                    "ছিলাম। পাহাড়ে হেঁটেছি, একটা সুন্দর লেক দেখেছি আর নৌকায় চড়েছি। খাবার খুব মজার ছিল, আবহাওয়া ঠান্ডা। দারুণ সময় কেটেছে! পরের ছুটিতে "
                    "কক্সবাজার যাব, কারণ সমুদ্রে সাঁতার কাটতে চাই।\nশুভেচ্ছা,\nমিতু"),
             "en": ("Mitu spent four days in Sylhet with her family: a guest house near the tea gardens, walks, a lake and a boat, good food "
                    "and cool weather. Next she is going to Cox's Bazar to swim."),
         }},
    ],
}

speaking = {
    "id": "speaking", "skill": "speaking", "minutes": 15, "title": bi("বলা", "Speaking"),
    "parts": [
        {"id": "k1",
         "instructions": bi("পরীক্ষকের প্রশ্নের উত্তর দিন: নিজের পরিচয়, প্রতিদিনের জীবন আর একটা অতীত অভিজ্ঞতা। পুরো বাক্যে, স্পষ্ট করে বলুন।",
                            "Answer the examiner's questions: about yourself, your daily life and a past experience. Speak clearly, in full sentences."),
         "task": bi("এই বিষয়গুলো বলুন: আপনি কে ও কোথায় থাকেন, কী কাজ বা পড়াশোনা করেন, সাধারণ একটা দিন, আর গত সপ্তাহান্তে কী করেছিলেন।",
                    "Talk about: who you are and where you live, your work or studies, a normal day, and what you did last weekend."),
         "checks": [
             chk(["my name is", "i'm ", "i am "], "পরিচয়", "Introduces yourself"),
             chk(["i live", "i work", "i study"], "কোথায় থাকেন / কী করেন", "Where you live / what you do"),
             chk(["usually", "every day", "in the morning", "i get up"], "সাধারণ দিন", "A normal day"),
             chk(["last weekend", "last friday", "yesterday", "went", "visited"], "গত সপ্তাহান্ত (অতীত)", "Last weekend (past)"),
         ],
         "model": {
             "target": ("My name is Rubel and I live in Gazipur. I work in a garment factory as a supervisor. I usually get up at six and I "
                        "start work at eight. In the evening I play with my daughter. Last weekend I went to my village and visited my parents."),
             "bn": ("আমার নাম রুবেল, আমি গাজীপুরে থাকি। একটা পোশাক কারখানায় সুপারভাইজারের কাজ করি। সাধারণত ছয়টায় উঠি, আটটায় কাজ শুরু করি। সন্ধ্যায় মেয়ের সাথে খেলি। "
                    "গত সপ্তাহান্তে গ্রামে গিয়ে মা-বাবাকে দেখে এসেছি।"),
             "en": "Rubel from Gazipur, a factory supervisor, describes his normal day and his visit to his parents in the village last weekend.",
         }},
        {"id": "k2",
         "instructions": bi("বিষয়: \"Plans and the future\"। কার্ডের শব্দ দিয়ে সঙ্গীকে প্রশ্ন করুন, তারপর সঙ্গীর প্রশ্নের উত্তর দিন।",
                            "Topic: \"Plans and the future\". Ask your partner questions with the word cards, then answer your partner's questions."),
         "task": bi("শব্দ কার্ড: next weekend · next holiday · in five years · learn · buy। অন্তত তিনটা প্রশ্ন করুন (going to / will) আর তিনটা উত্তর দিন।",
                    "Word cards: next weekend · next holiday · in five years · learn · buy. Ask at least three questions (going to / will) and give three answers."),
         "checks": [
             chk(["are you going to", "what are you going to", "will you", "what will you"], "ভবিষ্যতের প্রশ্ন", "A question about the future"),
             chk(["next weekend", "next holiday", "in five years"], "কার্ডের সময়ের শব্দ", "Uses a time card"),
             chk(["i'm going to", "i am going to", "i will", "i'll", "i think"], "ভবিষ্যতের উত্তর", "A future answer"),
             chk(["learn", "buy"], "learn / buy কার্ড", "Uses the learn or buy card"),
         ],
         "model": {
             "target": ("What are you going to do next weekend? I'm going to visit my cousin in Narayanganj. Where are you going to go on your "
                        "next holiday? I'm going to go to Sylhet. What will you do in five years? I think I will have my own shop. Are you "
                        "going to learn something new? Yes, I'm going to learn to drive, and then I'll buy a motorbike."),
             "bn": ("আগামী সপ্তাহান্তে কী করবে? আমি নারায়ণগঞ্জে কাজিনের বাসায় যাব। পরের ছুটিতে কোথায় যাবে? সিলেট যাব। পাঁচ বছর পরে কী করবে? আমার মনে হয় "
                    "আমার নিজের দোকান থাকবে। নতুন কিছু শিখবে? হ্যাঁ, গাড়ি চালানো শিখব, তারপর একটা মোটরসাইকেল কিনব।"),
             "en": ("Two people ask and answer about plans: a visit to a cousin, a holiday in Sylhet, their own shop in five years, and learning "
                    "to drive and buying a motorbike."),
         }},
        {"id": "k3",
         "instructions": bi("একটা পরিস্থিতি নিয়ে সঙ্গীর সাথে আলোচনা করে সিদ্ধান্ত নিন। তুলনা করুন, পরামর্শ দিন, আর শেষে একটা বেছে নিন।",
                            "Discuss a situation with your partner and decide together. Compare, make suggestions and choose one in the end."),
         "task": bi("আপনাদের সহকর্মী অবসরে যাচ্ছেন। উপহারের তিনটা ভাবনা: একটা হাতঘড়ি (৩,০০০ টাকা), একটা গাছ আর সুন্দর টব (১,২০০ টাকা), একটা "
                    "ছবির অ্যালবাম (৮০০ টাকা)। তুলনা করুন (cheaper, better, the best), পরামর্শ দিন (Why don't we …? / We should …), আর একটা বেছে নিন।",
                    "Your colleague is retiring. Three gift ideas: a watch (3,000 taka), a plant in a nice pot (1,200 taka), a photo album (800 "
                    "taka). Compare them (cheaper, better, the best), make suggestions (Why don't we …? / We should …) and choose one."),
         "checks": [
             chk(["cheaper", "more expensive", "better", "the best", "the cheapest"], "তুলনা", "Compares"),
             chk(["why don't we", "we should", "let's", "shall we", "how about"], "পরামর্শ", "Makes a suggestion"),
             chk(["i think", "in my opinion", "i agree", "i don't agree", "you're right"], "মতামত", "Gives an opinion"),
             chk(["let's buy", "we'll buy", "ok, the", "we choose", "let's get"], "সিদ্ধান্ত", "Makes a decision"),
         ],
         "model": {
             "target": ("I think the watch is the best gift, but it's the most expensive. The photo album is cheaper, and it's more personal. "
                        "We should put photos of all of us in it. Why don't we buy the album and a plant? I agree, that's a great idea. "
                        "OK, let's buy the album and the plant."),
             "bn": ("আমার মনে হয় ঘড়িটা সবচেয়ে ভালো উপহার, কিন্তু সবচেয়ে দামি। ছবির অ্যালবামটা সস্তা, আর বেশি আন্তরিক। আমাদের সবার ছবি ওতে রাখা উচিত। "
                    "অ্যালবাম আর একটা গাছ কিনলে কেমন হয়? আমি একমত, দারুণ ভাবনা। ঠিক আছে, অ্যালবাম আর গাছটা কিনি।"),
             "en": ("The partners compare the gifts (the watch is the best but most expensive; the album is cheaper and more personal) and "
                    "decide to buy the album and the plant."),
         }},
    ],
}

exam = {
    "format": "assisto.lp.exam/1", "id": "en-a2-exam-1", "lang": "en", "level": "A2", "version": 1,
    "title": bi("ইংরেজি A2 প্র্যাকটিস পরীক্ষা ১", "English A2 practice exam 1"),
    "label": bi("প্র্যাকটিস পরীক্ষা — Assisto-র নিজের লেখা, অফিসিয়াল পরীক্ষা বা সার্টিফিকেট নয়",
                "Practice exam — written by Assisto, not an official exam or certificate"),
    "pass_pct": 60,
    "modules": [listening, reading, writing, speaking],
}

spread(7, [q for m in exam["modules"] for p in m["parts"] for q in p.get("questions") or []])

if __name__ == "__main__":
    os.makedirs(WT, exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(exam, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    for m in exam["modules"]:
        print(m["id"], [(p["id"], len(p.get("questions") or [])) for p in m["parts"]])
