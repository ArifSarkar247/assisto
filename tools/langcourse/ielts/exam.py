"""IELTS-style mini practice test (assisto.lp.exam/1) — all of it Assisto's own writing; no exam paper, past paper or
sample paper is used. Four skills: listening 2 parts / 10 questions, reading 2 parts / 10 questions, writing 2 tasks,
speaking 3 parts. Practice only: no band, score or result is promised."""
import json
import os

from enlib import WT, spread

OUT = os.path.join(WT, "exam-p1-1.json")


def bi(bn, en):
    return {"bn": bn, "en": en}


def lq(i, tts, pbn, pen, opts, ans, xbn, xen):
    return {"id": i, "type": "listen_mcq", "skill": "listening", "tts": tts, "prompt": bi(pbn, pen),
            "options": opts, "answer": ans, "explain": bi(xbn, xen)}


def rtf(i, pbn, pen, ans, xbn, xen):
    return {"id": i, "type": "tf", "skill": "reading", "prompt": bi(pbn, pen), "answer": ans, "explain": bi(xbn, xen)}


def rmcq(i, pbn, pen, opts, ans, xbn, xen):
    return {"id": i, "type": "mcq", "skill": "reading", "prompt": bi(pbn, pen), "options": opts, "answer": ans,
            "explain": bi(xbn, xen)}


def chk(any_, bn, en):
    return {"any": any_, "bn": bn, "en": en}


CALL = [
    "Good afternoon, Riverside Language Centre. How can I help you?",
    "Hello. I'd like to join your evening English course. Could you tell me when the next course starts?",
    "Yes, the next course starts on the ninth of March. Sorry, the eleventh of March. It's on Mondays and Wednesdays.",
    "And what time are the classes?",
    "From six thirty to eight thirty in the evening. The course lasts ten weeks.",
    "How much is it?",
    "It's twelve thousand taka, but students get a fifteen percent discount.",
    "Great. Can I take your name, please?",
    "Yes, it's Farhana Islam. That's F-A-R-H-A-N-A.",
    "Thank you. Please bring a photo and your NID on the first day.",
]

TALK = [
    "Welcome to the Green City Project. I'll start by explaining where everything is.",
    "As you come in through the main gate, the information desk is on your left.",
    "The new solar garden is in the middle of the site, and the café is opposite it.",
    "Most visitors think the recycling centre is next to the car park, but in fact it is behind the café.",
    "Moving on to times: the site is open every day except Friday, from nine to five.",
    "Finally, the guided tour starts at eleven, not ten, and it takes about forty-five minutes.",
]
TALK = [t.replace("café", "cafe") for t in TALK]

listening = {
    "id": "listening", "skill": "listening", "minutes": 20, "title": bi("লিসেনিং", "Listening"),
    "parts": [
        {"id": "h1", "plays": 1,
         "instructions": bi("একটা ফোনালাপ শুনবেন, একবার (আসল পরীক্ষার মতো)। ভাষা কেন্দ্রের ফর্মের পাঁচটা প্রশ্নের উত্তর বেছে নিন। সংশোধন খেয়াল করুন।",
                            "You will hear a phone call once (as in the real test). Choose the answers to five questions about a language centre "
                            "form. Listen for corrections."),
         "questions": [
             lq("h1-1", CALL[1] + "\n" + CALL[2], "কোর্স কবে শুরু?", "When does the course start?", ["9 March", "11 March", "19 March"], 1,
                "\"Sorry, the eleventh of March\" — সংশোধনের পরে ১১ মার্চ।", "\"Sorry, the eleventh of March\" — after the correction."),
             lq("h1-2", CALL[2], "সপ্তাহের কোন দিন ক্লাস?", "Which days are the classes?", ["Mondays and Wednesdays", "Sundays and Tuesdays", "Fridays"], 0,
                "\"It's on Mondays and Wednesdays\"।", "\"It's on Mondays and Wednesdays\"."),
             lq("h1-3", CALL[3] + "\n" + CALL[4], "কোর্স কত সপ্তাহের?", "How many weeks does the course last?", ["eight", "ten", "twelve"], 1,
                "\"The course lasts ten weeks\"।", "\"The course lasts ten weeks\"."),
             lq("h1-4", CALL[5] + "\n" + CALL[6], "ছাত্রছাত্রীরা কত ছাড় পায়?", "What discount do students get?", ["5 percent", "15 percent", "50 percent"], 1,
                "\"students get a fifteen percent discount\"।", "\"students get a fifteen percent discount\"."),
             lq("h1-5", CALL[9], "প্রথম দিন কী আনতে হবে?", "What must she bring on the first day?",
                ["a photo and her NID", "the course fee", "a pen and a book"], 0, "\"bring a photo and your NID\"।", "\"bring a photo and your NID\"."),
         ]},
        {"id": "h2", "plays": 1,
         "instructions": bi("একটা প্রকল্পের গাইডের কথা শুনবেন, একবার। পাঁচটা প্রশ্নের উত্তর বেছে নিন। 'but in fact'-এর মতো ফাঁদ খেয়াল করুন।",
                            "You will hear a guide talk about a project, once. Choose the answers to five questions. Watch for traps like "
                            "'but in fact'."),
         "questions": [
             lq("h2-1", TALK[1], "তথ্যকেন্দ্র কোথায়?", "Where is the information desk?", ["on the left of the main gate", "opposite the cafe", "behind the car park"], 0,
                "\"the information desk is on your left\"।", "\"the information desk is on your left\"."),
             lq("h2-2", TALK[2], "সৌর বাগান কোথায়?", "Where is the solar garden?", ["near the gate", "in the middle of the site", "behind the cafe"], 1,
                "\"in the middle of the site\"।", "\"in the middle of the site\"."),
             lq("h2-3", TALK[3], "রিসাইক্লিং কেন্দ্র আসলে কোথায়?", "Where is the recycling centre really?", ["next to the car park", "behind the cafe", "opposite the gate"], 1,
                "\"but in fact it is behind the cafe\" — car park ফাঁদ।", "\"but in fact it is behind the cafe\" — the car park is the trap."),
             lq("h2-4", TALK[4], "কোন দিন বন্ধ?", "Which day is it closed?", ["Friday", "Saturday", "Sunday"], 0,
                "\"every day except Friday\" — শুক্রবার বন্ধ।", "\"every day except Friday\"."),
             lq("h2-5", TALK[5], "গাইডেড ট্যুর কয়টায় শুরু?", "What time does the guided tour start?", ["at ten", "at eleven", "at forty-five past ten"], 1,
                "\"starts at eleven, not ten\"।", "\"starts at eleven, not ten\"."),
         ]},
    ],
}

reading = {
    "id": "reading", "skill": "reading", "minutes": 25, "title": bi("রিডিং", "Reading"),
    "parts": [
        {"id": "l1",
         "instructions": bi("লেখাটা পড়ুন। প্রতিটা বক্তব্য True (মেলে), False (উল্টো) না Not Given (লেখায় নেই) বেছে নিন।",
                            "Read the text. For each statement choose True (it agrees), False (it says the opposite) or Not Given (the text does "
                            "not say)."),
         "text": {
             "target": ("FLOATING GARDENS OF BANGLADESH\nIn the low, wet lands of southern Bangladesh, some farmers grow vegetables on "
                        "floating gardens. These gardens are made from water plants, which are tied together to make a thick bed. Soil "
                        "and old leaves are put on top, and then seeds are planted. Because the gardens float, they rise and fall with the "
                        "water, so crops are not lost in floods.\nThe method is very old; it is believed that farmers have used it for "
                        "hundreds of years. Today, as floods become more common, the method is getting new attention. Some experts say it "
                        "could help farmers in other countries with similar problems. However, making a floating garden is hard work, and "
                        "a new bed is needed every year."),
             "bn": ("বাংলাদেশের ভাসমান বাগান\nদক্ষিণ বাংলাদেশের নিচু, ভেজা জমিতে কিছু কৃষক ভাসমান বাগানে সবজি চাষ করেন। জলজ উদ্ভিদ একসাথে বেঁধে মোটা বেড বানিয়ে এই বাগান তৈরি হয়। "
                    "ওপরে মাটি আর পুরোনো পাতা দিয়ে বীজ লাগানো হয়। বাগান ভাসে বলে পানির সাথে ওঠানামা করে, তাই বন্যায় ফসল নষ্ট হয় না।\nপদ্ধতিটা খুব পুরোনো; মনে করা হয় কৃষকেরা "
                    "শত শত বছর ধরে এটা ব্যবহার করছেন। আজ বন্যা বেশি হওয়ায় পদ্ধতিটা নতুন করে মনোযোগ পাচ্ছে। কিছু বিশেষজ্ঞ বলেন এটা একই রকম সমস্যার অন্য দেশের কৃষকদেরও সাহায্য করতে পারে। "
                    "তবে ভাসমান বাগান বানানো কঠিন কাজ, আর প্রতি বছর নতুন বেড লাগে।"),
             "en": ("Farmers in southern Bangladesh grow vegetables on floating beds of water plants, soil and leaves; the gardens rise with "
                    "floods, so crops survive. The method is very old, is getting new attention as floods increase, and might help other "
                    "countries, but it is hard work and needs a new bed every year."),
         },
         "questions": [
             rtf("l1-1", "বক্তব্য: ভাসমান বাগান জলজ উদ্ভিদ দিয়ে তৈরি।", "Statement: Floating gardens are made from water plants.", True,
                 "made from water plants।", "made from water plants."),
             rtf("l1-2", "বক্তব্য: বন্যায় ভাসমান বাগানের ফসল নষ্ট হয়ে যায়।", "Statement: Crops on floating gardens are lost in floods.", False,
                 "so crops are not lost in floods — উল্টো।", "so crops are not lost in floods — the opposite."),
             rmcq("l1-3", "বক্তব্য: ভাসমান বাগানের সবজি বাজারে বেশি দামে বিক্রি হয়।", "Statement: Vegetables from floating gardens sell at higher prices.",
                  ["True", "False", "Not Given"], 2, "দামের কথা লেখায় নেই — Not Given।", "The text does not mention prices — Not Given."),
             rtf("l1-4", "বক্তব্য: পদ্ধতিটা সম্প্রতি আবিষ্কৃত।", "Statement: The method was invented recently.", False,
                 "The method is very old … hundreds of years।", "The method is very old … hundreds of years."),
             rtf("l1-5", "বক্তব্য: প্রতি বছর নতুন বেড বানাতে হয়।", "Statement: A new bed must be made every year.", True,
                 "a new bed is needed every year।", "a new bed is needed every year."),
         ]},
        {"id": "l2",
         "instructions": bi("লেখাটা পড়ুন। প্রতিটা অনুচ্ছেদের জন্য সঠিক শিরোনাম, আর পরের প্রশ্নগুলোর উত্তর বেছে নিন।",
                            "Read the text. Choose the right heading for each paragraph, and answer the questions after it."),
         "text": {
             "target": ("THE RISE OF ONLINE LEARNING\nA. Ten years ago, most students in Bangladesh studied only in classrooms. Online "
                        "courses existed, but few people used them, because internet connections were slow and expensive.\nB. Since then, "
                        "cheaper mobile data and better phones have changed the situation. Today thousands of students watch video "
                        "lessons, join live classes and take practice tests on their phones.\nC. Online learning has clear benefits. "
                        "Students in villages can access the same lessons as students in Dhaka, and they can study at any time.\nD. "
                        "However, there are problems. Some students find it hard to stay motivated without a teacher in the room, and "
                        "power cuts can stop a live class. Teachers say that the best results come from a mix of online and classroom study."),
             "bn": ("অনলাইন শিক্ষার উত্থান\nক. দশ বছর আগে বাংলাদেশের বেশিরভাগ ছাত্রছাত্রী শুধু ক্লাসরুমে পড়ত। অনলাইন কোর্স ছিল, কিন্তু খুব কম মানুষ ব্যবহার করত, কারণ ইন্টারনেট ছিল ধীর ও দামি।\n"
                    "খ. এরপর সস্তা মোবাইল ডেটা আর ভালো ফোন অবস্থা বদলে দিয়েছে। আজ হাজার হাজার ছাত্রছাত্রী ফোনে ভিডিও লেসন দেখে, লাইভ ক্লাসে যোগ দেয় আর প্র্যাকটিস টেস্ট দেয়।\n"
                    "গ. অনলাইন শিক্ষার স্পষ্ট সুফল আছে। গ্রামের ছাত্রছাত্রীরা ঢাকার ছাত্রছাত্রীদের মতো একই লেসন পায়, আর যেকোনো সময় পড়তে পারে।\n"
                    "ঘ. তবে সমস্যাও আছে। শ্রেণিকক্ষে শিক্ষক না থাকলে কিছু ছাত্রছাত্রীর আগ্রহ ধরে রাখা কঠিন হয়, আর বিদ্যুৎ চলে গেলে লাইভ ক্লাস থেমে যায়। শিক্ষকেরা বলেন অনলাইন আর "
                    "ক্লাসরুম মিলিয়ে পড়লেই সবচেয়ে ভালো ফল আসে।"),
             "en": ("Online learning was rare ten years ago because the internet was slow and expensive; cheaper data and phones changed this. "
                    "It gives village students the same lessons at any time, but motivation and power cuts are problems; teachers recommend a mix."),
         },
         "questions": [
             rmcq("l2-1", "অনুচ্ছেদ A-র শিরোনাম", "Heading for paragraph A", ["Learning before the change", "Problems with power", "Why villages benefit"], 0,
                  "A দশ বছর আগের অবস্থা বলে।", "A describes the situation ten years ago."),
             rmcq("l2-2", "অনুচ্ছেদ B-র শিরোনাম", "Heading for paragraph B", ["Why things changed", "The best way to study", "Slow internet"], 0,
                  "B বলে কী কারণে বদলাল (cheaper data, better phones)।", "B explains why things changed (cheaper data, better phones)."),
             rmcq("l2-3", "অনুচ্ছেদ D-র শিরোনাম", "Heading for paragraph D", ["Equal chances for all", "Difficulties and advice", "The history of phones"], 1,
                  "D-তে সমস্যা আর শিক্ষকদের পরামর্শ।", "D gives problems and teachers' advice."),
             rmcq("l2-4", "গ্রামের ছাত্রছাত্রীদের সুবিধা কী?", "What is the benefit for village students?",
                  ["They pay less for data.", "They get the same lessons as students in Dhaka.", "They have more teachers."], 1,
                  "access the same lessons as students in Dhaka।", "access the same lessons as students in Dhaka."),
             rmcq("l2-5", "শিক্ষকদের মতে সবচেয়ে ভালো ফল কীভাবে?", "According to teachers, what gives the best results?",
                  ["only online study", "only classroom study", "a mix of online and classroom study"], 2,
                  "a mix of online and classroom study।", "a mix of online and classroom study."),
         ]},
    ],
}

writing = {
    "id": "writing", "skill": "writing", "minutes": 60, "title": bi("রাইটিং", "Writing"),
    "parts": [
        {"id": "s1",
         "instructions": bi("টাস্ক ১ (প্রায় ২০ মিনিট): তথ্যের বর্ণনা দিয়ে কমপক্ষে ১৫০ শব্দের রিপোর্ট লিখুন। মূল প্রবণতা বেছে নিন, তুলনা করুন। মতামত নয়।",
                            "Task 1 (about 20 minutes): write a report of at least 150 words describing the information. Select the main trends "
                            "and make comparisons. No opinion."),
         "task": bi("তথ্য (Assisto-র বানানো): একটা জেলায় ভাসমান বাগানের সংখ্যা — ২০১৬: ২০০; ২০১৮: ৩৫০; ২০২০: ৩৪০; ২০২২: ৭০০; ২০২৪: ৯০০। একই সময়ে বছরে বড় বন্যা: ২০১৬: ১; "
                    "২০১৮: ১; ২০২০: ২; ২০২২: ৩; ২০২৪: ৩।",
                    "Data (Assisto's example): the number of floating gardens in one district — 2016: 200; 2018: 350; 2020: 340; 2022: 700; "
                    "2024: 900. Big floods per year in the same years — 2016: 1; 2018: 1; 2020: 2; 2022: 3; 2024: 3."),
         "min_words": 150,
         "checks": [
             chk(["the table shows", "the data shows", "the figures show", "the table gives"], "ভূমিকা", "Introduction"),
             chk(["overall"], "overview", "Overview"),
             chk(["rose", "increased", "grew", "doubled"], "বৃদ্ধির ক্রিয়া", "Verbs of increase"),
             chk(["from ", " to ", " by "], "সংখ্যার প্রিপোজিশন", "Number prepositions"),
             chk(["flood"], "দুটো তথ্যের তুলনা", "Compares the two sets of data"),
         ],
         "model": {
             "target": ("The table shows the number of floating gardens in one district and the number of big floods each year between 2016 "
                        "and 2024.\nOverall, the number of floating gardens increased sharply over the period, and this rise happened at the "
                        "same time as floods became more frequent.\nIn 2016 there were 200 floating gardens and only one big flood. By 2018 "
                        "the number of gardens had risen to 350, and it then remained stable at about 340 in 2020, although there were two "
                        "floods that year.\nThe biggest change came after 2020. The number of gardens doubled to 700 in 2022 and reached 900 "
                        "in 2024, more than four times the 2016 figure. During these years the district had three big floods a year."),
             "bn": ("টেবিলটা ২০১৬ থেকে ২০২৪ সালের মধ্যে একটা জেলায় ভাসমান বাগানের সংখ্যা আর প্রতি বছরের বড় বন্যার সংখ্যা দেখায়।\nসব মিলিয়ে সময়কাল জুড়ে ভাসমান বাগানের সংখ্যা হঠাৎ "
                    "অনেক বেড়েছে, আর এই বৃদ্ধি ঘটেছে বন্যা বেশি হওয়ার সময়েই।\n২০১৬ সালে ২০০টা ভাসমান বাগান আর মাত্র একটা বড় বন্যা ছিল। ২০১৮ সালের মধ্যে বাগান বেড়ে ৩৫০ হয়, তারপর "
                    "২০২০-এ প্রায় ৩৪০-এ স্থির থাকে, যদিও সে বছর দুটো বন্যা হয়েছিল।\nসবচেয়ে বড় পরিবর্তন ২০২০-এর পরে। ২০২২-এ বাগানের সংখ্যা দ্বিগুণ হয়ে ৭০০ আর ২০২৪-এ ৯০০-তে পৌঁছায়, "
                    "যা ২০১৬-র চার গুণের বেশি। এই বছরগুলোতে জেলায় বছরে তিনটা বড় বন্যা হয়েছে।"),
             "en": ("A model report: floating gardens rose from 200 (2016) to 900 (2024), stable around 2020, then doubling; this matches "
                    "more frequent floods (from one to three a year)."),
         }},
        {"id": "s2",
         "instructions": bi("টাস্ক ২ (প্রায় ৪০ মিনিট): কমপক্ষে ২৫০ শব্দের রচনা লিখুন। নিজের মত যুক্তি ও উদাহরণ দিয়ে লিখুন।",
                            "Task 2 (about 40 minutes): write an essay of at least 250 words. Give your opinion with reasons and examples."),
         "task": bi("প্রশ্ন (Assisto-র লেখা): 'Some people think that online learning will replace classroom teaching in the future. To what extent "
                    "do you agree or disagree?'",
                    "Question (written by Assisto): 'Some people think that online learning will replace classroom teaching in the future. "
                    "To what extent do you agree or disagree?'"),
         "min_words": 250,
         "checks": [
             chk(["i agree", "i disagree", "this essay will argue", "in my opinion", "i believe"], "নিজের অবস্থান", "Your position"),
             chk(["firstly", "first of all", "to begin with"], "প্রথম যুক্তি", "A first argument"),
             chk(["however", "on the other hand", "although"], "বিপরীত দিক", "The other side"),
             chk(["for example", "for instance"], "উদাহরণ", "An example"),
             chk(["to sum up", "in conclusion"], "উপসংহার", "A conclusion"),
         ],
         "model": {
             "target": ("Online learning has grown very quickly in recent years, and some people believe that it will soon replace classroom "
                        "teaching. I disagree with this view, although I think online lessons will become an important part of education.\n"
                        "Firstly, online learning has clear advantages. Students in villages can watch the same lessons as students in "
                        "Dhaka, and they can study at any time. For example, a student who works in a shop during the day can take a course "
                        "at night. In addition, online courses are often cheaper.\nHowever, classrooms give students things that a screen "
                        "cannot. Teachers can see when a student is confused and explain again at once. Moreover, school is where children "
                        "make friends and learn to work in a team. If all lessons move online, many young people may feel lonely and lose "
                        "motivation. Power cuts and slow internet are also still common in many areas.\nTo sum up, I believe that online "
                        "learning will not replace classrooms. Instead, the best schools will probably mix both, using technology to support "
                        "good teachers rather than to replace them."),
             "bn": ("সাম্প্রতিক বছরগুলোতে অনলাইন শিক্ষা খুব দ্রুত বেড়েছে, আর কেউ কেউ মনে করেন এটা শিগগির ক্লাসরুমের পড়ানোর জায়গা নেবে। আমি এই মতের সাথে দ্বিমত করি, যদিও আমার মনে হয় "
                    "অনলাইন লেসন শিক্ষার একটা গুরুত্বপূর্ণ অংশ হবে।\nপ্রথমত, অনলাইন শিক্ষার স্পষ্ট সুবিধা আছে। গ্রামের ছাত্রছাত্রীরা ঢাকার ছাত্রছাত্রীদের মতো একই লেসন দেখতে পারে, আর যেকোনো "
                    "সময় পড়তে পারে। যেমন, দিনে দোকানে কাজ করা একজন ছাত্র রাতে কোর্স করতে পারে। এছাড়া অনলাইন কোর্স প্রায়ই সস্তা।\nতবে ক্লাসরুম ছাত্রছাত্রীদের এমন কিছু দেয় যা স্ক্রিন দিতে পারে না। "
                    "শিক্ষক বুঝতে পারেন কখন কোনো ছাত্র বিভ্রান্ত, আর সাথে সাথে আবার বুঝিয়ে দেন। তাছাড়া স্কুলেই শিশুরা বন্ধু বানায় আর দল হয়ে কাজ করতে শেখে। সব লেসন অনলাইনে গেলে অনেক তরুণ "
                    "নিঃসঙ্গ হয়ে আগ্রহ হারাতে পারে। অনেক এলাকায় এখনো বিদ্যুৎ চলে যাওয়া আর ধীর ইন্টারনেট সাধারণ ব্যাপার।\nসংক্ষেপে, আমি মনে করি অনলাইন শিক্ষা ক্লাসরুমের জায়গা নেবে না। বরং "
                    "সবচেয়ে ভালো স্কুলগুলো সম্ভবত দুটো মিলিয়ে চলবে, প্রযুক্তি দিয়ে ভালো শিক্ষকদের সাহায্য করবে, তাঁদের সরিয়ে দেবে না।"),
             "en": ("A model essay that disagrees: online learning gives equal access, flexibility and lower costs, but classrooms offer instant "
                    "help, friendship and teamwork, and power cuts remain; the best schools will mix both."),
         }},
    ],
}

speaking = {
    "id": "speaking", "skill": "speaking", "minutes": 14, "title": bi("স্পিকিং", "Speaking"),
    "parts": [
        {"id": "k1",
         "instructions": bi("Part 1 (৪-৫ মিনিট): পরিচিত বিষয়ে প্রশ্নের উত্তর দিন — প্রতিটা উত্তরে কারণ ও উদাহরণ।",
                            "Part 1 (4-5 minutes): answer questions on familiar topics — a reason and an example in every answer."),
         "task": bi("প্রশ্ন: Where do you live? Do you like it? What do you usually do in the evening? Do you prefer reading books or watching films? Why?",
                    "Questions: Where do you live? Do you like it? What do you usually do in the evening? Do you prefer reading books or watching films? Why?"),
         "checks": [
             chk(["i live", "i'm from", "i am from"], "কোথায় থাকেন", "Where you live"),
             chk(["because"], "কারণ", "A reason"),
             chk(["for example", "for instance", "such as"], "উদাহরণ", "An example"),
             chk(["usually", "every evening", "in the evening"], "সাধারণ অভ্যাস", "A usual habit"),
             chk(["i prefer", "i'd rather", "i like"], "পছন্দ", "A preference"),
         ],
         "model": {
             "target": ("I live in Uttara, in the north of Dhaka. I like it because it's quieter than the old city; for example, there are "
                        "parks near my flat. In the evening I usually help my son with his homework. I prefer watching films, because they "
                        "help my English listening, especially British films."),
             "bn": ("আমি ঢাকার উত্তরে উত্তরায় থাকি। জায়গাটা ভালো লাগে কারণ পুরান শহরের চেয়ে নিরিবিলি; যেমন, আমার ফ্ল্যাটের কাছে পার্ক আছে। সন্ধ্যায় সাধারণত ছেলের হোমওয়ার্কে সাহায্য করি। "
                    "সিনেমা দেখতে বেশি ভালো লাগে, কারণ এতে আমার ইংরেজি শোনার দক্ষতা বাড়ে, বিশেষ করে ব্রিটিশ সিনেমায়।"),
             "en": "Part 1 answers with reasons and examples: Uttara (quieter, parks), helping a son with homework, preferring films for listening practice.",
         }},
        {"id": "k2",
         "instructions": bi("Part 2 (৩-৪ মিনিট): এক মিনিট নোট নিন, তারপর এক থেকে দুই মিনিট একটানা বলুন।",
                            "Part 2 (3-4 minutes): take one minute for notes, then speak for one to two minutes without stopping."),
         "task": bi("কিউ কার্ড (Assisto-র লেখা): Describe a skill you learnt that is useful in your life. You should say: what the skill is, when and how you "
                    "learnt it, who helped you, and explain why it is useful.",
                    "Cue card (written by Assisto): Describe a skill you learnt that is useful in your life. You should say: what the skill is, "
                    "when and how you learnt it, who helped you, and explain why it is useful."),
         "checks": [
             chk(["i'm going to talk about", "i'd like to talk about", "i want to talk about"], "শুরু", "Opening"),
             chk(["ago", "when i was", "last year", "in 20"], "কখন শিখেছেন", "When you learnt it"),
             chk(["helped", "taught", "showed"], "কে সাহায্য করেছেন", "Who helped"),
             chk(["useful", "because", "the reason why"], "কেন কাজের", "Why it is useful"),
             chk(["looking back", "i'll never forget", "so ", "such a"], "সমৃদ্ধ ভাষা", "Richer language"),
         ],
         "model": {
             "target": ("I'm going to talk about cooking, a skill I learnt about five years ago, when I moved to Dhaka for university. At first "
                        "I only knew how to boil eggs, so I called my mother every evening and she taught me step by step on the phone. She "
                        "was so patient that she never laughed at my mistakes. Now I can cook rice, dal and fish curry. This skill is useful "
                        "because I save money and eat healthy food. Looking back, it also made me more independent and confident."),
             "bn": ("আমি রান্নার কথা বলব, প্রায় পাঁচ বছর আগে বিশ্ববিদ্যালয়ের জন্য ঢাকায় আসার পরে এই দক্ষতা শিখেছি। শুরুতে শুধু ডিম সেদ্ধ করতে পারতাম, তাই প্রতি সন্ধ্যায় মাকে ফোন করতাম, আর তিনি "
                    "ফোনে ধাপে ধাপে শেখাতেন। তিনি এত ধৈর্যশীল ছিলেন যে কখনো আমার ভুলে হাসেননি। এখন আমি ভাত, ডাল আর মাছের তরকারি রাঁধতে পারি। দক্ষতাটা কাজের কারণ টাকা বাঁচে আর স্বাস্থ্যকর খাবার "
                    "খাই। পেছন ফিরে তাকালে, এটা আমাকে আরও স্বাবলম্বী ও আত্মবিশ্বাসী করেছে।"),
             "en": ("A Part 2 answer: learning to cook five years ago with the mother's patient help by phone; useful for saving money and "
                    "eating well, and it built independence and confidence."),
         }},
        {"id": "k3",
         "instructions": bi("Part 3 (৪-৫ মিনিট): সাধারণ প্রশ্নে মত দিন, তুলনা করুন, ভবিষ্যৎ নিয়ে অনুমান করুন।",
                            "Part 3 (4-5 minutes): give opinions on general questions, compare, and speculate about the future."),
         "task": bi("প্রশ্ন: Which skills are most important for young people today? Are these different from the skills their parents needed? How might "
                    "schools teach skills differently in the future?",
                    "Questions: Which skills are most important for young people today? Are these different from the skills their parents "
                    "needed? How might schools teach skills differently in the future?"),
         "checks": [
             chk(["i think", "i'd say", "in my opinion", "i believe"], "মত", "An opinion"),
             chk(["compared with", "than", "in the past"], "তুলনা", "A comparison"),
             chk(["might", "could", "may", "will probably"], "অনুমান", "Speculation"),
             chk(["because", "the main reason"], "কারণ", "A reason"),
         ],
         "model": {
             "target": ("I'd say computer skills and English are the most important, because many jobs now need them. Compared with my parents' "
                        "generation, young people need more digital skills, while my parents needed practical skills like farming or repairing "
                        "things. In the future, schools might use more online tools and projects, so students could learn by doing, not only "
                        "by listening."),
             "bn": ("আমি বলব কম্পিউটার দক্ষতা আর ইংরেজি সবচেয়ে জরুরি, কারণ এখন অনেক চাকরিতে এগুলো লাগে। মা-বাবার প্রজন্মের তুলনায় তরুণদের বেশি ডিজিটাল দক্ষতা লাগে, যেখানে মা-বাবার লাগত "
                    "চাষাবাদ বা মেরামতের মতো হাতে-কলমে দক্ষতা। ভবিষ্যতে স্কুলগুলো হয়তো বেশি অনলাইন টুল আর প্রকল্প ব্যবহার করবে, যাতে ছাত্রছাত্রীরা শুধু শুনে নয়, করে শিখতে পারে।"),
             "en": ("Part 3 answers: computer skills and English matter most today, more digital than practical skills compared with parents, "
                    "and schools might teach through online tools and projects."),
         }},
    ],
}

exam = {
    "format": "assisto.lp.exam/1", "id": "iel-p1-exam-1", "lang": "iel", "level": "P1", "version": 1,
    "title": bi("IELTS-ধাঁচের মিনি প্র্যাকটিস টেস্ট ১", "IELTS-style mini practice test 1"),
    "label": bi("প্র্যাকটিস পরীক্ষা — Assisto-র নিজের লেখা IELTS-ধাঁচের অনুশীলন; আসল IELTS পরীক্ষা বা অফিসিয়াল ফল নয়, কোনো ব্যান্ড বা স্কোরের প্রতিশ্রুতি নেই",
                "Practice exam — Assisto's own IELTS-style practice; not the IELTS test or an official result, and no band or score is promised"),
    "pass_pct": 60,
    "modules": [listening, reading, writing, speaking],
}

spread(11, [q for m in exam["modules"] for p in m["parts"] for q in p.get("questions") or []])

if __name__ == "__main__":
    os.makedirs(WT, exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(exam, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    for m in exam["modules"]:
        print(m["id"], [(p["id"], len(p.get("questions") or [])) for p in m["parts"]])
