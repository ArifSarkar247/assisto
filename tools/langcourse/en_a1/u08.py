from enlib import Unit

U = Unit(8, "স্কুল ও কাজ", "School and work",
         "নিজের ও অন্যের পেশা, কাজের জায়গা আর পড়াশোনার বিষয় বলতে পারবেন; কাজ কখন শুরু ও শেষ হয় বলতে পারবেন; "
         "do/does দিয়ে প্রশ্ন করতে ও don't/doesn't দিয়ে না-বোধক বাক্য বলতে পারবেন; ক্লাসে না বুঝলে আবার বলতে অনুরোধ করতে পারবেন।",
         "Say what you and other people do for work, where you work and what you study; say when work starts and "
         "finishes; ask questions with do/does and make negatives with don't/doesn't; ask a teacher to repeat in class.")

# ------------------------------------------------------------------ vocab 1: jobs and work places
L = U.lesson("vocab", "শব্দ: পেশা ও কাজের জায়গা", "Words: jobs and work places",
             intro=("ইংরেজিতে পেশার আগে a বা an লাগে: I am a driver, she is an engineer। বাংলায় 'আমি ড্রাইভার' বলি, "
                    "কিন্তু ইংরেজিতে 'I am driver' ভুল।",
                    "In English a job needs a or an before it: I am a driver, she is an engineer. Bangla says 'ami driver', "
                    "but 'I am driver' is wrong in English."))
L.noun("engineer", "ইঞ্জিনিয়ার", "প্রকৌশলী, ইঞ্জিনিয়ার", "a person who plans and builds machines, roads or buildings",
       ("My brother is an engineer.", "আমার ভাই একজন ইঞ্জিনিয়ার।", "My brother plans and builds things."), plural="engineers")
L.noun("electrician", "ইলেকট্রিশিয়ান", "ইলেকট্রিশিয়ান, বিদ্যুৎ মিস্ত্রি", "a person who repairs lights, fans and wires",
       ("The electrician is from Cumilla.", "ইলেকট্রিশিয়ান কুমিল্লার লোক।", "The man who repairs our lights comes from Cumilla."),
       plural="electricians")
L.noun("driver", "ড্রাইভার", "চালক, ড্রাইভার", "a person whose job is driving a car, bus or truck",
       ("The bus driver is from Bogura.", "বাসের চালক বগুড়ার লোক।", "The man who drives the bus comes from Bogura."),
       plural="drivers")
L.noun("tailor", "টেইলর", "দর্জি", "a person who makes or repairs clothes",
       ("The tailor is in New Market.", "দর্জির দোকান নিউ মার্কেটে।", "The man who makes clothes works in New Market."),
       plural="tailors")
L.noun("garment worker", "গার্মেন্ট ওয়ার্কার", "পোশাক কারখানার শ্রমিক", "a person who makes clothes in a factory",
       ("My sister is a garment worker in Gazipur.", "আমার বোন গাজীপুরে পোশাক কারখানায় কাজ করে।",
        "My sister makes clothes in a factory in Gazipur."), plural="garment workers")
L.noun("farmer", "ফার্মার", "কৃষক", "a person who grows rice, vegetables or other food",
       ("My father is a farmer in Rangpur.", "আমার বাবা রংপুরের একজন কৃষক।", "My father grows food on his land in Rangpur."),
       plural="farmers")
L.noun("police officer", "পুলিশ অফিসার", "পুলিশ কর্মকর্তা", "a person who keeps people safe and stops crime",
       ("Her father is a police officer.", "তার বাবা একজন পুলিশ কর্মকর্তা।", "Her father works for the police."),
       plural="police officers")
L.noun("cook", "কুক", "রাঁধুনি, বাবুর্চি", "a person who makes food as a job",
       ("He is a cook in Gulshan.", "তিনি গুলশানে বাবুর্চির কাজ করেন।", "His job is making food in Gulshan."), plural="cooks")
L.noun("office", "অফিস", "অফিস, কার্যালয়", "a room or building where people work at desks",
       ("My office is in Motijheel.", "আমার অফিস মতিঝিলে।", "I work in a building in Motijheel."), plural="offices")
L.noun("factory", "ফ্যাক্টরি", "কারখানা", "a building where people make things with machines",
       ("The factory is in Ashulia.", "কারখানাটা আশুলিয়ায়।", "The place where they make things is in Ashulia."),
       plural="factories")
L.noun("boss", "বস", "বস, ঊর্ধ্বতন কর্মকর্তা", "the person who is in charge of you at work",
       ("My boss is a kind woman.", "আমার বস একজন ভালো মনের মহিলা।", "The lady in charge of me at work is nice."),
       plural="bosses")
L.noun("meeting", "মিটিং", "সভা, মিটিং", "a time when people come together to talk about work",
       ("The meeting is in the office.", "মিটিংটা অফিসে।", "We talk about work together in the office."), plural="meetings")
L.noun("job", "জব", "চাকরি, কাজ", "the work you do to earn money",
       ("Do you like your job?", "আপনার চাকরি কি আপনার ভালো লাগে?", "Are you happy with your work?"), plural="jobs")

# ------------------------------------------------------------------ vocab 2: school and study
L = U.lesson("vocab", "শব্দ: স্কুল ও পড়াশোনা", "Words: school and study",
             intro=("পড়াশোনার শব্দ। খেয়াল করুন: he, she-এর সাথে ক্রিয়ায় -s বা -es লাগে — she teaches, he studies, "
                    "Nabil finishes।",
                    "Words for school and study. Note: with he and she the verb takes -s or -es — she teaches, he studies, "
                    "Nabil finishes."))
L.verb("learn", "লার্ন", "শেখা", "to get new knowledge or a new skill",
       ("I learn English on my phone.", "আমি ফোনে ইংরেজি শিখি।", "My phone helps me get better at English."),
       s3="learns", ing="learning", past="learned")
L.verb("study", "স্টাডি", "পড়াশোনা করা", "to read and work hard to know a subject",
       ("Nabil studies at night.", "নাবিল রাতে পড়াশোনা করে।", "Nabil does his school work late in the day."),
       s3="studies", ing="studying", past="studied")
L.verb("teach", "টিচ", "পড়ানো, শেখানো", "to help other people learn",
       ("Ms Das teaches English.", "মিস দাস ইংরেজি পড়ান।", "Ms Das gives English lessons."),
       s3="teaches", ing="teaching", past="taught")
L.verb("start", "স্টার্ট", "শুরু করা, শুরু হওয়া", "to begin",
       ("School starts at eight.", "স্কুল আটটায় শুরু হয়।", "The school day begins at eight."),
       s3="starts", ing="starting", past="started")
L.verb("finish", "ফিনিশ", "শেষ করা, শেষ হওয়া", "to end; to complete something",
       ("I finish work at five.", "আমি পাঁচটায় কাজ শেষ করি।", "My working day ends at five."),
       s3="finishes", ing="finishing", past="finished")
L.noun("subject", "সাবজেক্ট", "বিষয় (পড়ার)", "something you learn at school, like maths or science",
       ("English is my favourite subject.", "ইংরেজি আমার সবচেয়ে প্রিয় বিষয়।", "Of all my lessons I like English most."),
       plural="subjects")
L.noun("maths", "ম্যাথস", "গণিত, অঙ্ক", "the school subject about numbers",
       ("Maths is easy for Rafi.", "রাফির কাছে গণিত সহজ।", "Rafi finds numbers simple."))
L.noun("science", "সায়েন্স", "বিজ্ঞান", "the subject about nature, like physics and biology",
       ("I study science at college.", "আমি কলেজে বিজ্ঞান পড়ি।", "My college subject is science."))
L.noun("exam", "এক্সাম", "পরীক্ষা", "a test of what you know",
       ("My exam is on Sunday.", "আমার পরীক্ষা রবিবার।", "I have a test on Sunday."), plural="exams")
L.noun("homework", "হোমওয়ার্ক", "বাড়ির কাজ", "school work that you do at home",
       ("I do my homework in the evening.", "আমি সন্ধ্যায় বাড়ির কাজ করি।", "After school, in the evening, I do my school tasks."))
L.adj("easy", "ইজি", "সহজ", "simple to do or to understand",
      ("This exam is easy.", "এই পরীক্ষাটা সহজ।", "This test is simple."))
L.adj("difficult", "ডিফিকাল্ট", "কঠিন", "hard to do or to understand",
      ("Science is difficult for me.", "আমার কাছে বিজ্ঞান কঠিন।", "I find science hard."))
L.noun("college", "কলেজ", "কলেজ", "a place to study after school, for example for HSC",
       ("My sister studies at a college in Dhaka.", "আমার বোন ঢাকার একটা কলেজে পড়ে।", "My sister is a college student in Dhaka."),
       plural="colleges")
L.adj("favourite", "ফেভারিট", "সবচেয়ে প্রিয়", "the one you like most",
      ("Maths is my favourite subject.", "গণিত আমার সবচেয়ে প্রিয় বিষয়।", "I like maths more than all other lessons."))

# ------------------------------------------------------------------ phrases
L = U.lesson("phrases", "বাক্যাংশ: কাজ ও ক্লাসের কথা", "Phrases: talking about work and class")
L.phrase("What do you do?", "হোয়াট ডু ইউ ডু", "আপনি কী কাজ করেন?", "What is your job?",
         ("Nice to meet you. What do you do?", "পরিচিত হয়ে ভালো লাগল। আপনি কী কাজ করেন?", "Glad to know you. What is your job?"))
L.phrase("I work as a driver.", "আই ওয়ার্ক অ্যাজ আ ড্রাইভার", "আমি ড্রাইভারের কাজ করি।", "My job is driving.",
         ("I work as a driver in Dhaka.", "আমি ঢাকায় ড্রাইভারের কাজ করি।", "My job is driving a car in Dhaka."))
L.phrase("Where do you work?", "হোয়্যার ডু ইউ ওয়ার্ক", "আপনি কোথায় কাজ করেন?", "What is the place of your job?",
         ("Where do you work, Karim?", "করিম, আপনি কোথায় কাজ করেন?", "Karim, what is the place of your job?"))
L.phrase("I work at a factory.", "আই ওয়ার্ক অ্যাট আ ফ্যাক্টরি", "আমি একটা কারখানায় কাজ করি।", "My job is in a factory.",
         ("I work at a factory in Savar.", "আমি সাভারের একটা কারখানায় কাজ করি।", "My job is in a factory in Savar."))
L.phrase("What do you study?", "হোয়াট ডু ইউ স্টাডি", "আপনি কী নিয়ে পড়াশোনা করছেন?", "Which subject is your course?",
         ("You are a student. What do you study?", "আপনি তো ছাত্র। কী নিয়ে পড়ছেন?", "You go to college. Which subject is your course?"))
L.phrase("I don't understand.", "আই ডোন্ট আন্ডারস্ট্যান্ড", "আমি বুঝতে পারছি না।", "It is not clear to me.",
         ("Sorry, I don't understand.", "দুঃখিত, আমি বুঝতে পারছি না।", "Sorry, it is not clear to me."))
L.phrase("Could you say that again, please?", "কুড ইউ সে দ্যাট অ্যাগেইন, প্লিজ", "আবার বলবেন, দয়া করে?",
         "Can you repeat it for me?",
         ("Excuse me, could you say that again, please?", "শুনছেন, আবার বলবেন, দয়া করে?", "Sorry, can you repeat it for me?"))
L.phrase("What does 'boss' mean?", "হোয়াট ডাজ বস মিন", "'boss' মানে কী?", "Can you explain the word 'boss'?",
         ("Excuse me, what does 'boss' mean?", "শুনছেন, 'boss' মানে কী?", "Sorry, can you explain the word 'boss'?"))
L.phrase("Good luck with your exam!", "গুড লাক উইথ ইওর এক্সাম", "পরীক্ষার জন্য শুভকামনা!", "I hope your test goes well!",
         ("Bye, Sumi! Good luck with your exam!", "বাই সুমি! পরীক্ষার জন্য শুভকামনা!", "Goodbye, Sumi! I hope your test goes well!"))
L.phrase("Let's start.", "লেটস স্টার্ট", "চলুন শুরু করি।", "We can begin now.",
         ("Good morning, class. Let's start.", "শুভ সকাল সবাইকে। চলুন শুরু করি।", "Hello, students. We can begin now."))

# ------------------------------------------------------------------ sentences
L = U.lesson("sentences", "বাক্য: কাজ ও পড়াশোনা", "Sentences: work and study")
L.sentence("My mother is a nurse.", "মাই মাদার ইজ আ নার্স", "আমার মা একজন নার্স।", "My mother takes care of sick people as her job.",
           ("My mother is a nurse and my father is a driver.", "আমার মা নার্স আর বাবা ড্রাইভার।",
            "My mother cares for patients and my father drives."))
L.sentence("Rafi works in a garment factory.", "রাফি ওয়ার্কস ইন আ গার্মেন্ট ফ্যাক্টরি", "রাফি একটা পোশাক কারখানায় কাজ করে।",
           "Rafi's job is in a factory that makes clothes.",
           ("Rafi works in a garment factory in Ashulia.", "রাফি আশুলিয়ার একটা পোশাক কারখানায় কাজ করে।",
            "Rafi makes clothes in a factory in Ashulia."))
L.sentence("I study English at college.", "আই স্টাডি ইংলিশ অ্যাট কলেজ", "আমি কলেজে ইংরেজি পড়ি।", "English is my subject at college.",
           ("I study English at college in Sylhet.", "আমি সিলেটের কলেজে ইংরেজি পড়ি।", "English is my subject at a college in Sylhet."))
L.sentence("Our meeting starts at ten o'clock.", "আওয়ার মিটিং স্টার্টস অ্যাট টেন ও'ক্লক", "আমাদের মিটিং দশটায় শুরু হয়।",
           "We begin the meeting at ten.",
           ("Our meeting starts at ten o'clock in the office.", "আমাদের মিটিং অফিসে দশটায় শুরু হয়।",
            "We begin the meeting in the office at ten."))
L.sentence("She teaches maths at a school in Sylhet.", "শি টিচেস ম্যাথস অ্যাট আ স্কুল ইন সিলেট", "তিনি সিলেটের একটা স্কুলে গণিত পড়ান।",
           "Her job is giving maths lessons to children in Sylhet.",
           ("She teaches maths at a school in Sylhet, and she likes her job.", "তিনি সিলেটের একটা স্কুলে গণিত পড়ান, আর কাজটা তাঁর ভালো লাগে।",
            "She gives maths lessons in Sylhet and enjoys it."))
L.sentence("I finish work at six in the evening.", "আই ফিনিশ ওয়ার্ক অ্যাট সিক্স ইন দি ইভনিং", "আমি সন্ধ্যা ছয়টায় কাজ শেষ করি।",
           "My working day ends at six pm.",
           ("I finish work at six in the evening and go home.", "আমি সন্ধ্যা ছয়টায় কাজ শেষ করে বাসায় যাই।",
            "At six pm my work ends and I go home."))
L.sentence("My boss is not in the office today.", "মাই বস ইজ নট ইন দি অফিস টুডে", "আমার বস আজ অফিসে নেই।",
           "My manager is not at work today.",
           ("My boss is not in the office today. He is in Chattogram.", "আমার বস আজ অফিসে নেই। তিনি চট্টগ্রামে।",
            "My manager is not at work today because he is in Chattogram."))
L.sentence("We have an exam on Thursday.", "উই হ্যাভ অ্যান এক্সাম অন থার্সডে", "আমাদের বৃহস্পতিবার পরীক্ষা আছে।",
           "There is a test for us on Thursday.",
           ("We have an exam on Thursday, so we study every day.", "আমাদের বৃহস্পতিবার পরীক্ষা, তাই আমরা প্রতিদিন পড়ি।",
            "Our test is on Thursday, so we study daily."))

# ------------------------------------------------------------------ grammar: do / does
L = U.lesson(
    "grammar", "ব্যাকরণ: do / does — না-বোধক ও প্রশ্ন", "Grammar: do / does — negatives and questions",
    explain=(
        "১) বাংলায় প্রশ্ন করতে শুধু 'কি' যোগ করি: 'তুমি কি চা পছন্দ করো?' ইংরেজিতে সাধারণ বর্তমান কালের প্রশ্নে শুরুতে Do বা Does লাগে: "
        "Do you like tea? শুধু 'You like tea?' বলা ভুল।\n"
        "২) I, you, we, they-এর সাথে do; he, she, it ও একজনের নামের সাথে does। Does থাকলে মূল ক্রিয়ায় আর -s বসে না: "
        "Does she work here? — 'Does she works here?' ভুল।\n"
        "৩) না-বোধক: don't (do not) বা doesn't (does not) + ক্রিয়ার মূল রূপ। I don't work on Friday. He doesn't work on Friday। "
        "'He don't work' আর 'He doesn't works' দুটোই ভুল।\n"
        "৪) ছোট উত্তর: Do you work here? — Yes, I do. / No, I don't. Does she teach? — Yes, she does. / No, she doesn't। "
        "'Yes, I work' বা শুধু 'Yes' না বলে ছোট উত্তর দিলে শুনতে ভদ্র লাগে।\n"
        "৫) কোথায়, কী, কখন জানতে চাইলে প্রশ্নবোধক শব্দ আগে, তারপর do/does: Where do you work? What does your father do?",
        "1) Bangla makes a question by adding 'ki': 'tumi ki cha pochondo koro?' In the present simple, English starts the "
        "question with Do or Does: Do you like tea? Just 'You like tea?' is wrong.\n"
        "2) do with I, you, we, they; does with he, she, it and one person's name. After Does the main verb has no -s: "
        "Does she work here? — 'Does she works here?' is wrong.\n"
        "3) Negative: don't (do not) or doesn't (does not) + the base verb. I don't work on Friday. He doesn't work on Friday. "
        "'He don't work' and 'He doesn't works' are both wrong.\n"
        "4) Short answers: Do you work here? — Yes, I do. / No, I don't. Does she teach? — Yes, she does. / No, she doesn't. "
        "A short answer sounds more polite than just 'Yes'.\n"
        "5) For where, what or when, the question word comes first, then do/does: Where do you work? What does your father do?"),
    table=[["I / you / we / they", "don't work", "Do you work?", "Yes, I do. / No, I don't."],
           ["he / she / it", "doesn't work", "Does she work?", "Yes, she does. / No, she doesn't."]])
L.phrase("I don't · you don't · they don't", "আই ডোন্ট · ইউ ডোন্ট · দে ডোন্ট",
         "না-বোধক: I, you, we, they-এর সাথে don't + ক্রিয়ার মূল রূপ", "negative with I, you, we, they: don't + the verb",
         ("I don't work on Friday.", "আমি শুক্রবার কাজ করি না।", "Friday is not a working day for me."))
L.phrase("he doesn't · she doesn't", "হি ডাজন্ট · শি ডাজন্ট", "না-বোধক: he, she, it-এর সাথে doesn't, ক্রিয়ায় আর -s নেই",
         "negative with he, she, it: doesn't + the verb without -s",
         ("She doesn't teach science.", "তিনি বিজ্ঞান পড়ান না।", "Science is not the subject she teaches."))
L.phrase("Do you …? · Do they …?", "ডু ইউ · ডু দে", "প্রশ্ন: I, you, we, they-এর জন্য শুরুতে Do — Do you …?",
         "questions with you, we, they start with Do — Do you work?",
         ("Do you study at night?", "তুমি কি রাতে পড়াশোনা করো?", "Is night your study time?"))
L.phrase("Does he …? · Does she …?", "ডাজ হি · ডাজ শি", "প্রশ্ন: he, she, it-এর জন্য শুরুতে Does, ক্রিয়ায় -s নেই — Does she …?",
         "questions with he, she, it start with Does and the verb loses -s — Does she work?",
         ("Does he work in a factory?", "সে কি কারখানায় কাজ করে?", "Is his job in a factory?"))
L.phrase("Yes, I do. · No, I don't.", "ইয়েস, আই ডু · নো, আই ডোন্ট", "Do-প্রশ্নের ছোট উত্তর: হ্যাঁ, … / না, …",
         "short answers to a Do question: yes or no",
         ("Do you like your job? Yes, I do.", "তোমার চাকরি কি ভালো লাগে? হ্যাঁ, লাগে।", "Are you happy at work? I am."))
L.phrase("Yes, she does. · No, she doesn't.", "ইয়েস, শি ডাজ · নো, শি ডাজন্ট", "Does-প্রশ্নের ছোট উত্তর: হ্যাঁ, … / না, …",
         "short answers to a Does question: yes or no",
         ("Does she teach English? No, she doesn't.", "তিনি কি ইংরেজি পড়ান? না, পড়ান না।",
          "Is English her teaching subject? No, it is not."))
L.gap("grammar", "do/does-এর সঠিক না-বোধক রূপ লিখুন।", "Write the correct negative of do/does.", "He ___ work on Friday.",
      ["doesn't", "does not"], "he-এর সাথে doesn't, তারপর ক্রিয়ার মূল রূপ work।", "he takes doesn't, then the base verb work.")
L.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["Does she works here?", "Does she work here?", "Do she work here?"], 1,
      "she-এর প্রশ্নে Does, আর Does থাকলে ক্রিয়ায় -s বসে না।", "A question with she takes Does, and after Does the verb has no -s.")
L.mcq("grammar", "বাংলা 'তুমি কি চা পছন্দ করো?' — ইংরেজিতে কোনটা ঠিক?", "Bangla 'tumi ki cha pochondo koro?' — which English is correct?",
      ["You like tea?", "Do you like tea?", "Are you like tea?"], 1,
      "সাধারণ বর্তমান কালের প্রশ্নে শুরুতে Do লাগে।", "A present simple question starts with Do.")
L.order("grammar", "শব্দ সাজিয়ে প্রশ্ন বানান।", "Put the words in order to make a question.",
        ["Where", "does", "your", "father", "work?"],
        "প্রশ্নবোধক শব্দ (Where) + does + কর্তা (your father) + ক্রিয়া (work)।", "Question word (Where) + does + subject (your father) + verb (work).")

# ------------------------------------------------------------------ reading
L = U.lesson(
    "reading", "পড়া: নুসরাতের দিন", "Reading: Nusrat's day",
    text=("My name is Nusrat. I am twenty-four years old and I live in Gazipur. I am a garment worker. I start work at eight "
          "in the morning and I finish at five. My factory is big, and my boss is kind. In the evening I study English at a "
          "centre near my house. I learn new words every day on my phone. My husband Liton doesn't work in a factory. He is a "
          "driver. He drives a CNG in Gazipur. On Friday we don't work, so we visit my parents.",
          "আমার নাম নুসরাত। আমার বয়স ২৪ বছর, আমি গাজীপুরে থাকি। আমি পোশাক কারখানার শ্রমিক। আমি সকাল আটটায় কাজ শুরু করি আর পাঁচটায় শেষ করি। "
          "আমার কারখানাটা বড়, আর আমার বস ভালো মানুষ। সন্ধ্যায় আমি বাসার কাছের একটা সেন্টারে ইংরেজি পড়ি। প্রতিদিন ফোনে নতুন শব্দ শিখি। "
          "আমার স্বামী লিটন কারখানায় কাজ করে না। সে ড্রাইভার। সে গাজীপুরে সিএনজি চালায়। শুক্রবার আমরা কাজ করি না, তাই মা-বাবার সাথে দেখা করতে যাই।",
          "Nusrat, 24, is a garment worker in Gazipur who works from eight to five and studies English in the evening. "
          "Her husband Liton drives a CNG. On Friday they visit her parents."))
L.noun("centre", "সেন্টার", "কেন্দ্র, সেন্টার (শেখার জায়গা)", "a place where people go for one purpose, like classes",
       ("The English centre is near my house.", "ইংরেজি শেখার সেন্টারটা আমার বাসার কাছে।", "The place for English classes is close to my home."),
       plural="centres")
L.phrase("every day", "এভরি ডে", "প্রতিদিন", "on all days, daily",
         ("I learn English every day.", "আমি প্রতিদিন ইংরেজি শিখি।", "Daily, I study some English."))
L.verb("drive", "ড্রাইভ", "চালানো (গাড়ি)", "to make a car, bus or CNG move",
       ("He drives a CNG in Gazipur.", "সে গাজীপুরে সিএনজি চালায়।", "His job is driving a CNG in Gazipur."),
       s3="drives", ing="driving", past="drove")
L.verb("visit", "ভিজিট", "দেখা করতে যাওয়া, বেড়াতে যাওয়া", "to go and see a person or a place",
       ("We visit my parents on Friday.", "আমরা শুক্রবার আমার মা-বাবার সাথে দেখা করতে যাই।", "On Friday we go to see my mother and father."),
       s3="visits", ing="visiting", past="visited")
L.tf("reading", "নুসরাত সকাল আটটায় কাজ শুরু করেন।", "Nusrat starts work at eight in the morning.", True,
     "লেখায় আছে: I start work at eight in the morning।", "The text says: I start work at eight in the morning.")
L.mcq("reading", "লিটন কী কাজ করেন?", "What is Liton's job?", ["driver", "garment worker", "teacher"], 0,
      "He is a driver. He drives a CNG — লিটন ড্রাইভার।", "He is a driver. He drives a CNG.")
L.tf("reading", "শুক্রবার নুসরাত কারখানায় কাজ করেন।", "Nusrat works in the factory on Friday.", False,
     "On Friday we don't work — শুক্রবার তারা কাজ করেন না।", "On Friday we don't work.")

# ------------------------------------------------------------------ listening
L = U.lesson(
    "listening", "শোনা: হাসপাতালে নতুন সহকর্মী", "Listening: a new colleague at the hospital",
    script=[
        ("A", "Hello, I'm Selim. Are you new here?", "হ্যালো, আমি সেলিম। আপনি কি এখানে নতুন?", "Hi, my name is Selim. Is this your first day?"),
        ("B", "Yes, I'm Farzana. I'm the new nurse.", "জি, আমি ফারজানা। আমি নতুন নার্স।", "That's right, I am Farzana, the new nurse."),
        ("A", "Nice to meet you, Farzana. Do you live near the hospital?", "পরিচিত হয়ে ভালো লাগল, ফারজানা। আপনি কি হাসপাতালের কাছে থাকেন?",
         "Glad to know you, Farzana. Is your home close to the hospital?"),
        ("B", "No, I don't. I live in Badda. I come by bus.", "না, থাকি না। আমি বাড্ডায় থাকি। বাসে আসি।",
         "My home is not close; it is in Badda, so I take a bus."),
        ("A", "What time do you start work?", "আপনি কয়টায় কাজ শুরু করেন?", "When does your working day begin?"),
        ("B", "I start at seven in the morning.", "আমি সকাল সাতটায় শুরু করি।", "My work begins at seven am."),
        ("A", "Do you work on Friday?", "আপনি কি শুক্রবার কাজ করেন?", "Is Friday a working day for you?"),
        ("B", "No, I don't. I work from Saturday to Thursday.", "না, করি না। আমি শনিবার থেকে বৃহস্পতিবার কাজ করি।",
         "Friday is not a working day; I work Saturday until Thursday."),
    ])
L.phrase("Are you new here?", "আর ইউ নিউ হিয়ার", "আপনি কি এখানে নতুন?", "Is this your first time in this place?",
         ("Hello! Are you new here?", "হ্যালো! আপনি কি এখানে নতুন?", "Hi! Is this your first time in this place?"))
L.phrase("What time do you start work?", "হোয়াট টাইম ডু ইউ স্টার্ট ওয়ার্ক", "আপনি কয়টায় কাজ শুরু করেন?",
         "When does your working day begin?",
         ("What time do you start work, Selim?", "সেলিম, আপনি কয়টায় কাজ শুরু করেন?", "Selim, when does your working day begin?"))
L.phrase("from Saturday to Thursday", "ফ্রম স্যাটারডে টু থার্সডে", "শনিবার থেকে বৃহস্পতিবার", "all the days from Saturday until Thursday",
         ("I work from Saturday to Thursday.", "আমি শনিবার থেকে বৃহস্পতিবার কাজ করি।", "My working days are Saturday until Thursday."))
L.listen("শুনুন: ফারজানা কী কাজ করেন?", "Listen: what is Farzana's job?", "Yes, I'm Farzana. I'm the new nurse.",
         ["a nurse", "a doctor", "a cook"], 0, "I'm the new nurse = আমি নতুন নার্স।", "I'm the new nurse.")
L.listen("শুনুন: ফারজানা কোথায় থাকেন?", "Listen: where does Farzana live?", "No, I don't. I live in Badda. I come by bus.",
         ["Banani", "Badda", "Mirpur"], 1, "I live in Badda = আমি বাড্ডায় থাকি।", "I live in Badda.")
L.listen("শুনুন: তিনি কয়টায় কাজ শুরু করেন?", "Listen: what time does she start work?", "I start at seven in the morning.",
         ["at 7 am", "at 8 am", "at 11 am"], 0, "seven in the morning = সকাল ৭টা।", "seven in the morning = 7 am.")

# ------------------------------------------------------------------ writing
L = U.lesson(
    "writing", "লেখা: আমার কাজ বা পড়াশোনা", "Writing: my job or my studies",
    task=("নিজের কাজ বা পড়াশোনা নিয়ে ৫-৬টি বাক্য লিখুন: আপনি কী করেন (a/an সহ), কোথায় করেন, কয়টায় শুরু করেন, কয়টায় শেষ করেন, "
          "আর একটা না-বোধক বাক্য (don't/doesn't দিয়ে)।",
          "Write 5-6 sentences about your job or studies: what you do (with a/an), where, when you start, when you finish, "
          "and one negative sentence (with don't/doesn't)."),
    min_words=25,
    checks=[(["i am a", "i am an", "i'm a", "i'm an", "i work as"], "পেশা লিখেছেন (a/an সহ)", "You wrote your job (with a/an)"),
            (["i work in", "i work at", "i study at", "i study in"], "কোথায় লিখেছেন", "You wrote where"),
            (["i start"], "কখন শুরু লিখেছেন", "You wrote when you start"),
            (["i finish"], "কখন শেষ লিখেছেন", "You wrote when you finish"),
            (["don't", "doesn't", "do not", "does not"], "না-বোধক বাক্য লিখেছেন", "You wrote a negative sentence")],
    model=("I am a shopkeeper. I work in a small shop in Mirpur. I start work at nine in the morning and I finish at ten at "
           "night. I sell rice, oil and tea. I don't work on Friday afternoon.",
           "আমি একজন দোকানদার। আমি মিরপুরে একটা ছোট দোকানে কাজ করি। আমি সকাল নয়টায় কাজ শুরু করি আর রাত দশটায় শেষ করি। "
           "আমি চাল, তেল আর চা বিক্রি করি। শুক্রবার বিকেলে আমি কাজ করি না।",
           "A shopkeeper in Mirpur works from nine am to ten pm, sells rice, oil and tea, and has Friday afternoon off."))
L.sentence("I work as a nurse in Dhanmondi.", "আই ওয়ার্ক অ্যাজ আ নার্স ইন ধানমন্ডি", "আমি ধানমন্ডিতে নার্সের কাজ করি।",
           "My job is caring for patients in Dhanmondi.",
           ("I work as a nurse in Dhanmondi and I start at seven.", "আমি ধানমন্ডিতে নার্সের কাজ করি, সাতটায় শুরু করি।",
            "I care for patients in Dhanmondi from seven am."))
L.sentence("My day off is Friday.", "মাই ডে অফ ইজ ফ্রাইডে", "আমার ছুটির দিন শুক্রবার।", "Friday is my free day from work.",
           ("My day off is Friday, so I visit my parents.", "আমার ছুটির দিন শুক্রবার, তাই মা-বাবার সাথে দেখা করতে যাই।",
            "Friday is my free day, and I go to see my mother and father."))

# ------------------------------------------------------------------ speaking
L = U.lesson(
    "speaking", "বলা: বন্ধুর কাজ নিয়ে প্রশ্ন করুন", "Speaking: ask a friend about work",
    task=("একজন বন্ধুকে জোরে প্রশ্ন করুন ও উত্তর দিন: What do you do? Where do you work? Do you work on Friday? — তারপর তার "
          "পরিবারের একজনকে নিয়ে Does দিয়ে একটা প্রশ্ন করুন ও ছোট উত্তর দিন।",
          "Ask a friend aloud and answer: What do you do? Where do you work? Do you work on Friday? — then ask one Does "
          "question about someone in the family and give a short answer."),
    checks=[(["what do you do", "where do you work", "what do you study"], "কাজ নিয়ে প্রশ্ন করেছেন", "You asked about work"),
            (["do you"], "Do you দিয়ে প্রশ্ন করেছেন", "You asked a Do you question"),
            (["does he", "does she", "does your"], "Does দিয়ে প্রশ্ন করেছেন", "You asked a Does question"),
            (["yes, i do", "no, i don't", "yes, she does", "no, she doesn't", "yes, he does", "no, he doesn't"],
             "ছোট উত্তর দিয়েছেন", "You gave a short answer"),
            (["i work", "i study", "i am a", "i'm a"], "নিজের কাজ বলেছেন", "You said your job")],
    model=("What do you do, Rubel? I am a driver. Where do you work? I work in Tejgaon. Do you work on Friday? No, I don't. "
           "Does your sister work? Yes, she does. She is a teacher.",
           "রুবেল, তুমি কী কাজ করো? আমি ড্রাইভার। কোথায় কাজ করো? আমি তেজগাঁওয়ে কাজ করি। শুক্রবার কি কাজ করো? না, করি না। "
           "তোমার বোন কি কাজ করে? হ্যাঁ, করে। সে শিক্ষিকা।",
           "Rubel drives in Tejgaon and has Friday off; his sister works as a teacher."))
L.phrase("What does your brother do?", "হোয়াট ডাজ ইওর ব্রাদার ডু", "আপনার ভাই কী কাজ করেন?", "What is your brother's job?",
         ("Rafi, what does your brother do?", "রাফি, তোমার ভাই কী কাজ করে?", "Rafi, what is your brother's job?"))
L.sentence("He works in an office in Motijheel.", "হি ওয়ার্কস ইন অ্যান অফিস ইন মতিঝিল", "তিনি মতিঝিলের একটা অফিসে কাজ করেন।",
           "His job is at an office in Motijheel.",
           ("He works in an office in Motijheel and he finishes at five.", "তিনি মতিঝিলের একটা অফিসে কাজ করেন, পাঁচটায় শেষ করেন।",
            "His job is at an office in Motijheel until five."))

# ------------------------------------------------------------------ unit test
T = U.test
T.mcq("vocab", "যিনি অসুস্থ মানুষের হাসপাতালে সেবা করেন, তিনি কে?", "Who takes care of sick people in a hospital?",
      ["a farmer", "a nurse", "a driver"], 1, "nurse = নার্স।", "nurse = a person who cares for sick people.")
T.mcq("vocab", "'factory' মানে কী?", "What does 'factory' mean?",
      ["কারখানা / a building where people make things", "অফিস / a room with desks", "দোকান / a place to buy things"], 0,
      "factory = কারখানা।", "factory = a building where people make things.")
T.mcq("vocab", "'difficult'-এর উল্টো কোনটা?", "What is the opposite of 'difficult'?", ["easy", "favourite", "new"], 0,
      "difficult = কঠিন, easy = সহজ।", "difficult = hard, easy = simple.")
T.gap("grammar", "do/does-এর সঠিক রূপ লিখুন।", "Write do or does.", "___ your mother work in an office?", ["Does", "does"],
      "your mother = she, তাই Does।", "your mother = she, so Does.")
T.gap("grammar", "সঠিক না-বোধক রূপ লিখুন।", "Write the correct negative.", "We ___ have class on Friday.", ["don't", "do not"],
      "we-এর সাথে don't।", "we takes don't.")
T.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["He don't teach maths.", "He doesn't teach maths.", "He doesn't teaches maths."], 1,
      "he-এর সাথে doesn't + ক্রিয়ার মূল রূপ (teach)।", "he takes doesn't + the base verb (teach).")
T.mcq("grammar", "'Do you study science?' — ঠিক ছোট উত্তর কোনটা?", "'Do you study science?' — which short answer is correct?",
      ["Yes, I study.", "Yes, I do.", "Yes, I am."], 1, "Do-প্রশ্নের ছোট উত্তর: Yes, I do।", "A Do question gets: Yes, I do.")
T.listen("শুনুন: লোকটি কী কাজ করেন?", "Listen: what is the man's job?", "I am a police officer. I work in Uttara.",
         ["a police officer", "a cook", "an engineer"], 0, "I am a police officer।", "I am a police officer.")
T.listen("শুনুন: ক্লাস কয়টায় শুরু হয়?", "Listen: what time does the class start?", "The English class starts at nine and finishes at eleven.",
         ["at 9", "at 11", "at 7"], 0, "starts at nine = নয়টায় শুরু।", "starts at nine.")
T.listen("শুনুন: শিলা কি শুক্রবার কাজ করেন?", "Listen: does Shila work on Friday?", "Shila doesn't work on Friday. She visits her parents.",
         ["Yes, she does.", "No, she doesn't.", "Only in the morning."], 1,
         "doesn't work on Friday = শুক্রবার কাজ করেন না।", "She doesn't work on Friday.")
T.tf("reading", "পড়ুন: 'Kamal is a cook. He works in a hotel in Banani.' — কামাল একজন ড্রাইভার।",
     "Read: 'Kamal is a cook. He works in a hotel in Banani.' — Kamal is a driver.", False,
     "Kamal is a cook = কামাল বাবুর্চি।", "Kamal is a cook.")
T.mcq("reading", "পড়ুন: 'Mitu studies science. Her favourite subject is maths.' — মিতুর সবচেয়ে প্রিয় বিষয় কী?",
      "Read: 'Mitu studies science. Her favourite subject is maths.' — What is Mitu's favourite subject?",
      ["science", "maths", "English"], 1, "Her favourite subject is maths।", "Her favourite subject is maths.")
T.type("writing", "ইংরেজিতে লিখুন: 'আপনি কী কাজ করেন?'", "Write in English: 'What is your job?' (start with What do …)",
       ["What do you do?", "What do you do"], "What do you do?", "What do you do?")
T.order("writing", "শব্দ সাজিয়ে বাক্য বানান।", "Put the words in order to make a sentence.",
        ["She", "doesn't", "work", "on", "Friday."], "কর্তা + doesn't + ক্রিয়া + সময়।", "Subject + doesn't + verb + time.")

if __name__ == "__main__":
    U.save()
