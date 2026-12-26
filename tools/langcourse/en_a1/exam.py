import json
import os

from enlib import WT

OUT = os.path.join(WT, "exam-a1-1.json")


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


def wt(i, pbn, pen, ans, xbn, xen):
    return {"id": i, "type": "type", "skill": "writing", "prompt": bi(pbn, pen), "answer": ans, "explain": bi(xbn, xen)}


def chk(any_, bn, en):
    return {"any": any_, "bn": bn, "en": en}


listening = {
    "id": "listening", "skill": "listening", "minutes": 20, "title": bi("শোনা", "Listening"),
    "parts": [
        {"id": "h1", "plays": 2,
         "instructions": bi("ছয়টা ছোট কথোপকথন শুনবেন, প্রতিটা দুইবার। প্রতিটা প্রশ্নে সঠিক উত্তরটা বেছে নিন।",
                            "You will hear six short conversations, each twice. Choose the correct answer for each question."),
         "questions": [
             lq("h1-1", "A: Excuse me, how much is this shirt?\nB: It is five hundred taka.\nA: Five hundred? OK, I will take it.",
                "দোকানে শার্টের দাম কত?", "How much is the shirt in the shop?", ["150 taka", "500 taka", "550 taka"], 1,
                "বিক্রেতা বলেন \"It is five hundred taka\" — পাঁচশো টাকা।", "The seller says \"It is five hundred taka\"."),
             lq("h1-2", "A: Excuse me, where is the bank?\nB: Go straight and turn left. The bank is next to the pharmacy.\nA: Next to the pharmacy. Thank you!",
                "ব্যাংক কোথায়?", "Where is the bank?", ["next to the pharmacy", "opposite the school", "behind the mosque"], 0,
                "\"The bank is next to the pharmacy\" — ফার্মেসির পাশে।", "\"The bank is next to the pharmacy\"."),
             lq("h1-3", "A: What time is the meeting today?\nB: It is at half past ten.\nA: Half past ten? Not at ten?\nB: No, at half past ten.",
                "আজ মিটিং কয়টায়?", "What time is the meeting today?", ["10:00", "10:30", "11:30"], 1,
                "\"half past ten\" = সাড়ে দশটা, মানে ১০:৩০।", "\"half past ten\" = 10:30."),
             lq("h1-4", "A: Hello, Rafi! How is your family?\nB: Fine, thanks. My sister is a doctor now. She works in a hospital in Sylhet.\nA: That is great!",
                "রাফির বোন কোথায় কাজ করেন?", "Where does Rafi's sister work?", ["in a school in Sylhet", "in a hospital in Sylhet", "in a bank in Dhaka"], 1,
                "\"She works in a hospital in Sylhet\" — সিলেটের একটা হাসপাতালে।", "\"She works in a hospital in Sylhet\"."),
             lq("h1-5", "A: Can I have a cup of tea, please?\nB: Sorry, we have no tea today. We have coffee and juice.\nA: OK, a juice, please.",
                "লোকটা শেষে কী নেন?", "What does the man have in the end?", ["tea", "coffee", "juice"], 2,
                "চা নেই, তাই তিনি বলেন \"a juice, please\" — জুস।", "There is no tea, so he says \"a juice, please\"."),
             lq("h1-6", "A: When is your English class?\nB: It is on Sunday and Tuesday.\nA: In the morning?\nB: No, in the evening, at six o'clock.",
                "ইংরেজি ক্লাস কবে?", "When is the English class?", ["Sunday and Tuesday evening", "Sunday and Thursday morning", "Saturday and Tuesday evening"], 0,
                "\"on Sunday and Tuesday\" আর \"in the evening, at six o'clock\" — রবিবার ও মঙ্গলবার সন্ধ্যায়।",
                "\"on Sunday and Tuesday\" and \"in the evening, at six o'clock\"."),
         ]},
        {"id": "h2", "plays": 1,
         "instructions": bi("চারটা ঘোষণা শুনবেন (স্টেশন, দোকান, এয়ারপোর্ট, মেট্রো), প্রতিটা একবার। বাক্যটা সত্য না মিথ্যা বলুন।",
                            "You will hear four public announcements (station, shop, airport, metro), each once. Say whether the sentence is true or false."),
         "questions": [
             ltf("h2-1", "Attention, please. The train to Chattogram is thirty minutes late today. It leaves from platform five. We are sorry.",
                 "কমলাপুর স্টেশনের ঘোষণা। সত্য না মিথ্যা: চট্টগ্রামের ট্রেন আজ সময়মতো ছাড়ছে।",
                 "Announcement at Kamalapur station. True or false: the train to Chattogram is on time today.", False,
                 "\"thirty minutes late\" — ট্রেন ৩০ মিনিট দেরিতে, তাই মিথ্যা।", "\"thirty minutes late\" — the train is late, so false."),
             ltf("h2-2", "Dear customers, today all rice is ten percent cheaper. You can pay with cash, card or bKash.",
                 "দোকানের ঘোষণা। সত্য না মিথ্যা: আজ চালের দাম কম।",
                 "Announcement in a shop. True or false: rice is cheaper today.", True,
                 "\"all rice is ten percent cheaper\" — চাল ১০% সস্তা, তাই সত্য।", "\"all rice is ten percent cheaper\" — so true."),
             ltf("h2-3", "Passengers for the flight to Cox's Bazar, please go to gate number three. The flight leaves at four o'clock.",
                 "শাহজালাল এয়ারপোর্টের ঘোষণা। সত্য না মিথ্যা: কক্সবাজারের ফ্লাইট গেট ৩ থেকে।",
                 "Announcement at Shahjalal airport. True or false: the flight to Cox's Bazar leaves from gate 3.", True,
                 "\"go to gate number three\" — গেট ৩, তাই সত্য।", "\"go to gate number three\" — so true."),
             ltf("h2-4", "The next train to Motijheel comes in two minutes. Please stand behind the yellow line.",
                 "মেট্রো স্টেশনের ঘোষণা। সত্য না মিথ্যা: পরের ট্রেন ১০ মিনিট পরে আসবে।",
                 "Announcement at a metro station. True or false: the next train comes in 10 minutes.", False,
                 "\"in two minutes\" — দুই মিনিট পরে, দশ নয়; তাই মিথ্যা।", "\"in two minutes\" — not ten, so false."),
         ]},
        {"id": "h3", "plays": 2,
         "instructions": bi("পাঁচটা ফোন বা ভয়েস মেসেজ শুনবেন, প্রতিটা দুইবার। সঠিক উত্তরটা বেছে নিন।",
                            "You will hear five phone or voice messages, each twice. Choose the correct answer."),
         "questions": [
             lq("h3-1", "Hello, Ms Akter. This is City Language Centre. Your class on Monday is not at nine o'clock. It is at eleven o'clock. Thank you.",
                "ভয়েস মেসেজ শুনুন। সোমবার ক্লাস কয়টায়?", "Listen to the voice message. What time is the class on Monday?",
                ["at nine o'clock", "at ten o'clock", "at eleven o'clock"], 2,
                "\"It is at eleven o'clock\" — এগারোটায়; নয়টায় নয়।", "\"It is at eleven o'clock\" — not nine."),
             lq("h3-2", "Hi, Tania. It is Mina. I am at the market now. Do you need eggs or bread? Please call me back. Bye!",
                "ভয়েস মেসেজ শুনুন। মিনা এখন কোথায়?", "Listen to the voice message. Where is Mina now?",
                ["at home", "at the market", "at work"], 1,
                "\"I am at the market now\" — বাজারে।", "\"I am at the market now\"."),
             lq("h3-3", "Good afternoon. This is Dr Rahman's office. Your appointment is on Wednesday, the fifth of March, at three o'clock.",
                "ভয়েস মেসেজ শুনুন। ডাক্তারের অ্যাপয়েন্টমেন্ট কবে?", "Listen to the voice message. When is the doctor's appointment?",
                ["Wednesday at three o'clock", "Thursday at three o'clock", "Wednesday at five o'clock"], 0,
                "\"on Wednesday … at three o'clock\" — বুধবার তিনটায়। fifth = মাসের ৫ তারিখ, সময় নয়।",
                "\"on Wednesday … at three o'clock\". The fifth is the date, not the time."),
             lq("h3-4", "Hello, Karim. This is your delivery man. I am outside your house in Mirpur. Your parcel is two hundred and fifty taka. Please come down.",
                "ভয়েস মেসেজ শুনুন। পার্সেলের জন্য কত টাকা দিতে হবে?", "Listen to the voice message. How much is the parcel?",
                ["205 taka", "250 taka", "520 taka"], 1,
                "\"two hundred and fifty taka\" = ২৫০ টাকা।", "\"two hundred and fifty taka\" = 250 taka."),
             lq("h3-5", "Hi, Nabil. It is Sakib. I am sorry, I am ill today. I cannot come to work. I am at home. See you tomorrow.",
                "ভয়েস মেসেজ শুনুন। সাকিব আজ কাজে আসছেন না কেন?", "Listen to the voice message. Why is Sakib not coming to work today?",
                ["He is ill.", "He is on holiday.", "His bus is late."], 0,
                "\"I am ill today\" — তিনি অসুস্থ।", "\"I am ill today\"."),
         ]},
    ],
}

reading = {
    "id": "reading", "skill": "reading", "minutes": 25, "title": bi("পড়া", "Reading"),
    "parts": [
        {"id": "l1",
         "instructions": bi("দুটো ছোট ই-মেইল পড়ুন। প্রতিটা বাক্য সত্য না মিথ্যা বলুন।",
                            "Read the two short e-mails. Say whether each sentence is true or false."),
         "text": {
             "target": ("Dear Nadia,\nI have no English class tomorrow. My teacher is ill. In the morning I go to the bank. "
                        "In the afternoon I am free. Do you want to have tea with me at four o'clock? The tea shop is near the bus stop.\n"
                        "Best wishes,\nRupa\n"
                        "Hi Rupa,\nYes, I would love to! But at four o'clock I am still at work. Is five o'clock OK? "
                        "My brother Imran comes too. He wants to learn English!\nSee you tomorrow,\nNadia"),
             "bn": ("প্রিয় নাদিয়া,\nকাল আমার ইংরেজি ক্লাস নেই। আমার শিক্ষক অসুস্থ। সকালে আমি ব্যাংকে যাব। বিকেলে আমি ফ্রি। "
                    "চারটায় আমার সাথে চা খাবে? চায়ের দোকানটা বাসস্ট্যান্ডের কাছে।\nশুভেচ্ছা,\nরুপা\n"
                    "হাই রুপা,\nহ্যাঁ, খুব ভালো লাগবে! কিন্তু চারটায় আমি তখনো কাজে থাকব। পাঁচটায় হবে? "
                    "আমার ভাই ইমরানও আসবে। সে ইংরেজি শিখতে চায়!\nকাল দেখা হবে,\nনাদিয়া"),
             "en": ("Rupa has no class tomorrow and invites Nadia for tea at four near the bus stop. "
                    "Nadia works until later, asks for five o'clock and will bring her brother Imran, who wants to learn English."),
         },
         "questions": [
             rtf("l1-1", "সত্য না মিথ্যা: কাল রুপার ইংরেজি ক্লাস নেই।", "True or false: Rupa has no English class tomorrow.", True,
                 "\"I have no English class tomorrow\" — শিক্ষক অসুস্থ।", "\"I have no English class tomorrow\" — the teacher is ill."),
             rtf("l1-2", "সত্য না মিথ্যা: রুপা বিকেলে ব্যাংকে যায়।", "True or false: Rupa goes to the bank in the afternoon.", False,
                 "\"In the morning I go to the bank\" — সকালে; বিকেলে সে ফ্রি।", "\"In the morning I go to the bank\" — in the afternoon she is free."),
             rtf("l1-3", "সত্য না মিথ্যা: চায়ের দোকান বাসস্ট্যান্ডের কাছে।", "True or false: the tea shop is near the bus stop.", True,
                 "\"The tea shop is near the bus stop\"।", "\"The tea shop is near the bus stop\"."),
             rtf("l1-4", "সত্য না মিথ্যা: নাদিয়া চারটায় আসতে পারবে।", "True or false: Nadia can come at four o'clock.", False,
                 "\"at four o'clock I am still at work\" — সে পাঁচটায় আসতে চায়।", "\"at four o'clock I am still at work\" — she asks for five."),
             rtf("l1-5", "সত্য না মিথ্যা: ইমরান ইংরেজি শিখতে চায়।", "True or false: Imran wants to learn English.", True,
                 "\"He wants to learn English!\"", "\"He wants to learn English!\""),
         ]},
        {"id": "l2",
         "instructions": bi("পাঁচটা পরিস্থিতি। প্রতিটার জন্য দুটো ছোট বিজ্ঞাপন পড়ুন এবং ঠিকটা বেছে নিন।",
                            "Five situations. For each, read the two small ads and choose the right one."),
         "questions": [
             rmcq("l2-1", "আপনি দিনে কাজ করেন, তাই সন্ধ্যায় ইংরেজি শিখতে চান। কোন বিজ্ঞাপনটা আপনার জন্য?",
                  "You work during the day, so you want to learn English in the evening. Which ad is for you?",
                  ["English class: Sunday to Thursday, 9 am to 12 noon.", "Evening English: Monday and Wednesday, 7 pm to 9 pm."], 1,
                  "সন্ধ্যার ক্লাস: 7 pm to 9 pm — সন্ধ্যা ৭টা থেকে ৯টা।", "The evening class is 7 pm to 9 pm."),
             rmcq("l2-2", "আপনি ছাত্র, বিশ্ববিদ্যালয়ের কাছে একটা সস্তা রুম খুঁজছেন। কোনটা?",
                  "You are a student looking for a cheap room near the university. Which one?",
                  ["Room for a student, 4,000 taka a month, 5 minutes to the university.", "Big family flat, 3 bedrooms, 35,000 taka a month, with a garden."], 0,
                  "৪,০০০ টাকার রুম, বিশ্ববিদ্যালয় থেকে ৫ মিনিট — ছাত্রের জন্য সস্তা ও কাছে।",
                  "The 4,000 taka room is cheap and 5 minutes from the university."),
             rmcq("l2-3", "আপনার মোবাইল ফোন ভেঙে গেছে, শুক্রবার ঠিক করাতে চান। কোন দোকান?",
                  "Your mobile phone is broken and you want to fix it on Friday. Which shop?",
                  ["Phone repair: open every day, Friday too, 10 am to 10 pm.", "Phone repair: Saturday to Thursday only. Closed on Friday."], 0,
                  "যে দোকানের বিজ্ঞাপনে লেখা \"open every day, Friday too\" — সেটা শুক্রবারও খোলা।", "The shop whose ad says \"open every day, Friday too\" is open on Friday."),
             rmcq("l2-4", "আপনি বিকাশে টাকা দিতে চান, ক্যাশ নেই। কোন রেস্তোরাঁ?",
                  "You want to pay with bKash; you have no cash. Which restaurant?",
                  ["Rice and curry, 120 taka. Cash only.", "Rice and curry, 130 taka. Pay with cash, card or bKash."], 1,
                  "দ্বিতীয় বিজ্ঞাপনে লেখা আছে, ক্যাশ, কার্ড বা বিকাশে দেওয়া যায়; প্রথমটায় শুধু ক্যাশ (Cash only)।", "The second ad says \"Pay with cash, card or bKash\"."),
             rmcq("l2-5", "আপনি ড্রাইভার হিসেবে কাজ খুঁজছেন। কোন বিজ্ঞাপন?",
                  "You are looking for work as a driver. Which ad?",
                  ["We need a driver for an office in Gulshan. Call 01711-000000.", "We need a cook for a restaurant in Banani. Call 01811-000000."], 0,
                  "\"We need a driver\" — ড্রাইভার দরকার; দ্বিতীয়টা রাঁধুনির জন্য।", "\"We need a driver\" — the second ad is for a cook."),
         ]},
        {"id": "l3",
         "instructions": bi("পাঁচটা সাইন বা নোটিশ পড়ুন। বাক্যটা সত্য না মিথ্যা বলুন।",
                            "Read the five signs or notices. Say whether the sentence is true or false."),
         "questions": [
             rtf("l3-1", "অফিসের সাইন: \"Reception: 2nd floor, Room 204\"। সত্য না মিথ্যা: রিসেপশন নিচতলায়।",
                 "Sign in an office: \"Reception: 2nd floor, Room 204\". True or false: reception is on the ground floor.", False,
                 "2nd floor = দোতলার ওপরের তলা (ব্রিটিশ নিয়মে নিচতলা ground floor, তার ওপরে 1st floor)। তাই মিথ্যা।",
                 "2nd floor is two floors above the ground floor, so false."),
             rtf("l3-2", "ক্লিনিকের দরজায়: \"Closed on Friday\"। সত্য না মিথ্যা: শুক্রবার আপনি ডাক্তার দেখাতে পারবেন।",
                 "On a clinic door: \"Closed on Friday\". True or false: you can see the doctor on Friday.", False,
                 "closed = বন্ধ, শুক্রবার ক্লিনিক বন্ধ।", "closed means the clinic does not open on Friday."),
             rtf("l3-3", "বাসে: \"Seats 1 to 6 are for women, children and older people\"। সত্য না মিথ্যা: এই আসনগুলো মহিলাদের জন্যও।",
                 "On a bus: \"Seats 1 to 6 are for women, children and older people\". True or false: these seats are also for women.", True,
                 "\"for women, children and older people\" — মহিলা, শিশু ও বয়স্কদের জন্য।", "\"for women, children and older people\"."),
             rtf("l3-4", "দোকানে: \"Today 20% off all shoes\"। সত্য না মিথ্যা: আজ জুতার দাম বেশি।",
                 "In a shop: \"Today 20% off all shoes\". True or false: shoes are more expensive today.", False,
                 "20% off = ২০% ছাড়, দাম কম।", "20% off means the price is lower."),
             rtf("l3-5", "পার্কে: \"Please do not walk on the grass\"। সত্য না মিথ্যা: ঘাসের ওপর হাঁটা নিষেধ।",
                 "In a park: \"Please do not walk on the grass\". True or false: you must not walk on the grass.", True,
                 "\"do not walk on the grass\" — ঘাসে হাঁটবেন না।", "\"do not walk on the grass\"."),
         ]},
    ],
}

writing = {
    "id": "writing", "skill": "writing", "minutes": 20, "title": bi("লেখা", "Writing"),
    "parts": [
        {"id": "s1",
         "instructions": bi("টেক্সটটা পড়ুন। জাসিমের জন্য ভাষা কোর্সের ভর্তি ফর্মের পাঁচটা ঘর পূরণ করুন।",
                            "Read the text. Fill in five boxes of the language course registration form for Jasim."),
         "text": {
             "target": ("Jasim Uddin is from Rangpur. He is 26 years old and lives in Dhaka now, at House 12, Road 5, Mohammadpur. "
                        "His mobile number is 01711-000000. He speaks Bangla and a little English. "
                        "Jasim works in a garment factory in the day. He wants an English class in the evening."),
             "bn": ("জাসিম উদ্দিন রংপুর থেকে এসেছেন। তার বয়স ২৬ বছর, এখন তিনি ঢাকায় থাকেন, বাড়ি ১২, রোড ৫, মোহাম্মদপুর। "
                    "তার মোবাইল নম্বর 01711-000000। তিনি বাংলা আর একটু ইংরেজি বলেন। "
                    "জাসিম দিনে একটা পোশাক কারখানায় কাজ করেন। তিনি সন্ধ্যায় একটা ইংরেজি ক্লাস চান।"),
             "en": ("Jasim Uddin, 26, from Rangpur, now lives in Mohammadpur, Dhaka. His mobile is 01711-000000. "
                    "He speaks Bangla and some English, works in a garment factory by day and wants an evening English class."),
         },
         "questions": [
             wt("s1-1", "ফর্ম: First name (প্রথম নাম) — কী লিখবেন?", "Form: First name — what do you write?", ["Jasim"],
                "First name = প্রথম নাম: Jasim। Surname (পদবি) হলো Uddin।", "First name: Jasim. The surname is Uddin."),
             wt("s1-2", "ফর্ম: Surname (পদবি, শেষ নাম) — কী লিখবেন?", "Form: Surname — what do you write?", ["Uddin"],
                "Surname = পদবি, শেষ নাম: Uddin।", "Surname = family name: Uddin."),
             wt("s1-3", "ফর্ম: Home town (নিজের জেলা/শহর) — কী লিখবেন?", "Form: Home town — what do you write?", ["Rangpur"],
                "\"Jasim Uddin is from Rangpur\" — বড় হাতের R দিয়ে Rangpur।", "\"Jasim Uddin is from Rangpur\" — with a capital R."),
             wt("s1-4", "ফর্ম: Mobile number — কী লিখবেন?", "Form: Mobile number — what do you write?",
                ["01711-000000", "01711000000", "01711 000000"],
                "\"His mobile number is 01711-000000\"।", "\"His mobile number is 01711-000000\"."),
             wt("s1-5", "ফর্ম: Class time (morning / evening) — কী লিখবেন?", "Form: Class time (morning / evening) — what do you write?",
                ["evening", "Evening", "in the evening"],
                "\"He wants an English class in the evening\" — সন্ধ্যায়, কারণ দিনে তিনি কাজ করেন।",
                "\"He wants an English class in the evening\" — he works in the day."),
         ]},
        {"id": "s2",
         "instructions": bi("একটা ছোট ই-মেইল লিখুন (প্রায় ৩০ শব্দ)। তিনটা বিষয়ই লিখতে হবে। শুরুতে সম্বোধন আর শেষে শুভেচ্ছা দিন।",
                            "Write a short e-mail (about 30 words). Cover all three points. Start with a greeting and end with a closing."),
         "task": bi("আপনি অসুস্থ, কাল ইংরেজি ক্লাসে যেতে পারবেন না। আপনার শিক্ষক Mr Hasan-কে লিখুন: (১) কেন আসতে পারবেন না, "
                    "(২) হোমওয়ার্ক কী জানতে চান, (৩) কবে আবার আসবেন।",
                    "You are ill and cannot come to your English class tomorrow. Write to your teacher, Mr Hasan: (1) why you cannot come, "
                    "(2) ask about the homework, (3) when you will come back."),
         "min_words": 30,
         "checks": [
             chk(["dear mr hasan", "dear sir", "hello mr hasan", "hi mr hasan"], "সম্বোধন (Dear Mr Hasan)", "Greeting (Dear Mr Hasan)"),
             chk(["i am ill", "i'm ill", "i am sick", "i'm sick", "i have a fever", "cannot come", "can't come"],
                 "কেন আসতে পারবেন না (I am ill …)", "Why you cannot come (I am ill …)"),
             chk(["homework"], "হোমওয়ার্কের প্রশ্ন", "Asks about the homework"),
             chk(["next week", "on monday", "on sunday", "on tuesday", "on wednesday", "on thursday", "on saturday", "come back", "see you"],
                 "কবে আবার আসবেন", "When you will come back"),
         ],
         "model": {
             "target": ("Dear Mr Hasan,\nI am sorry, but I cannot come to class tomorrow. I am ill and I have a fever. "
                        "What is the homework, please? I can come back on Sunday.\nBest wishes,\nMitu"),
             "bn": ("প্রিয় জনাব হাসান,\nদুঃখিত, কাল আমি ক্লাসে আসতে পারব না। আমি অসুস্থ, আমার জ্বর। "
                    "দয়া করে বলবেন, হোমওয়ার্ক কী? আমি রবিবার আবার আসতে পারব।\nশুভেচ্ছা,\nমিতু"),
             "en": ("Mitu writes to Mr Hasan: she has a fever and will miss tomorrow's class, asks for the homework "
                    "and says she will return on Sunday."),
         }},
    ],
}

speaking = {
    "id": "speaking", "skill": "speaking", "minutes": 15, "title": bi("বলা", "Speaking"),
    "parts": [
        {"id": "k1",
         "instructions": bi("নিজের পরিচয় দিন। পরীক্ষক শুনছেন — স্পষ্ট করে, পুরো বাক্যে বলুন।",
                            "Introduce yourself. The examiner is listening — speak clearly, in full sentences."),
         "task": bi("এই বিষয়গুলো বলুন: নাম, বয়স, কোথা থেকে এসেছেন, কোথায় থাকেন, ভাষা, পেশা, শখ।",
                    "Talk about: name, age, where you are from, where you live, languages, job, hobby."),
         "checks": [
             chk(["my name is", "i am", "i'm"], "নাম বলা (My name is …)", "Says the name (My name is …)"),
             chk(["years old"], "বয়স বলা (I am … years old.)", "Says the age (I am … years old.)"),
             chk(["i am from", "i'm from", "i live in"], "কোথা থেকে / কোথায় থাকেন", "Where from / where you live"),
             chk(["i speak", "i work", "i am a", "i'm a", "i like"], "ভাষা, পেশা বা শখ", "Languages, job or hobby"),
         ],
         "model": {
             "target": ("Hello! My name is Shirin Akter. I am twenty-four years old. I am from Jashore, but I live in Dhaka now. "
                        "I speak Bangla and a little English. I am a nurse. I like cooking and reading."),
             "bn": ("হ্যালো! আমার নাম শিরিন আক্তার। আমার বয়স ২৪ বছর। আমি যশোর থেকে এসেছি, কিন্তু এখন ঢাকায় থাকি। "
                    "আমি বাংলা আর একটু ইংরেজি বলি। আমি একজন নার্স। আমি রান্না করতে আর পড়তে ভালোবাসি।"),
             "en": ("Shirin Akter, 24, from Jashore, lives in Dhaka, speaks Bangla and some English, works as a nurse "
                    "and enjoys cooking and reading."),
         }},
        {"id": "k2",
         "instructions": bi("বিষয়: \"Food and shopping\"। কার্ডের শব্দ দিয়ে সঙ্গীকে প্রশ্ন করুন, তারপর সঙ্গীর প্রশ্নের উত্তর দিন।",
                            "Topic: \"Food and shopping\". Ask your partner a question with each word card, then answer your partner's question."),
         "task": bi("শব্দ কার্ড: breakfast · favourite food · cook · market · drink। অন্তত দুটো প্রশ্ন করুন আর দুটো উত্তর দিন।",
                    "Word cards: breakfast · favourite food · cook · market · drink. Ask at least two questions and give two answers."),
         "checks": [
             chk(["what do you", "do you", "where do you", "what is your"], "প্রশ্ন করা (What do you …? Do you …?)", "Asks a question (What do you …? Do you …?)"),
             chk(["breakfast", "favourite food", "favorite food"], "খাবারের শব্দ কার্ড ব্যবহার", "Uses a food word card"),
             chk(["market", "cook", "drink"], "বাজার/রান্না/পানীয়ের কার্ড ব্যবহার", "Uses the market, cook or drink card"),
             chk(["i eat", "i like", "i drink", "i cook", "i buy", "i go"], "উত্তর দেওয়া (I eat … / I like …)", "Gives an answer (I eat … / I like …)"),
         ],
         "model": {
             "target": ("What do you eat for breakfast? I eat bread and eggs. What is your favourite food? My favourite food is "
                        "rice and fish curry. Where do you buy vegetables? I go to the market on Friday."),
             "bn": ("সকালের নাশতায় আপনি কী খান? আমি রুটি আর ডিম খাই। আপনার প্রিয় খাবার কী? আমার প্রিয় খাবার "
                    "ভাত আর মাছের তরকারি। আপনি সবজি কোথায় কেনেন? আমি শুক্রবার বাজারে যাই।"),
             "en": ("Two people ask and answer about breakfast (bread and eggs), favourite food (rice and fish curry) "
                    "and shopping (the market on Friday)."),
         }},
        {"id": "k3",
         "instructions": bi("ছবির কার্ড দেখে ভদ্রভাবে অনুরোধ করুন। সঙ্গী উত্তর দেবেন; আপনিও সঙ্গীর অনুরোধের উত্তর দিন।",
                            "Look at the picture cards and make polite requests. Your partner answers; you also answer your partner's request."),
         "task": bi("ছবির কার্ড: জানালা খোলা · কলম দেওয়া · আবার বলা · আস্তে বলা। \"Can you … please?\" দিয়ে অনুরোধ করুন, উত্তর দিন, ধন্যবাদ দিন।",
                    "Picture cards: open the window · give a pen · say it again · speak slowly. Ask with \"Can you … please?\", answer, and say thank you."),
         "checks": [
             chk(["can you", "could you"], "ভদ্র অনুরোধ (Can you …?)", "Polite request (Can you …?)"),
             chk(["please"], "please বলা", "Says please"),
             chk(["yes, of course", "of course", "sure", "no problem", "here you are"], "অনুরোধের উত্তর (Of course!)", "Answers a request (Of course!)"),
             chk(["thank you", "thanks"], "ধন্যবাদ দেওয়া", "Says thank you"),
         ],
         "model": {
             "target": ("Can you open the window, please? Yes, of course. Thank you! Can you speak slowly, please? "
                        "Sure, no problem. Can you give me a pen, please? Here you are. Thanks!"),
             "bn": ("দয়া করে জানালাটা খুলবেন? জি, অবশ্যই। ধন্যবাদ! দয়া করে আস্তে বলবেন? "
                    "অবশ্যই, কোনো সমস্যা নেই। দয়া করে আমাকে একটা কলম দেবেন? এই নিন। ধন্যবাদ!"),
             "en": ("Three polite requests (open the window, speak slowly, give a pen), each answered kindly and followed by thanks."),
         }},
    ],
}

exam = {
    "format": "assisto.lp.exam/1", "id": "en-a1-exam-1", "lang": "en", "level": "A1", "version": 1,
    "title": bi("ইংরেজি A1 প্র্যাকটিস পরীক্ষা ১", "English A1 practice exam 1"),
    "label": bi("প্র্যাকটিস পরীক্ষা — Assisto-র নিজের লেখা, অফিসিয়াল পরীক্ষা বা সার্টিফিকেট নয়",
                "Practice exam — written by Assisto, not an official exam or certificate"),
    "pass_pct": 60,
    "modules": [listening, reading, writing, speaking],
}

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(exam, fh, ensure_ascii=False, indent=1)
    fh.write("\n")
for m in exam["modules"]:
    print(m["id"], [(p["id"], len(p.get("questions") or [])) for p in m["parts"]])
