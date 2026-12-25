from enlib import Unit

U = Unit(11, "ফর্ম, ব্যক্তিগত তথ্য ও ডাক্তারের অ্যাপয়েন্টমেন্ট", "Forms, personal details and appointments",
         "সহজ ফর্মে নিজের নাম, পদবি, জন্মতারিখ, ঠিকানা, জাতীয়তা, পেশা ও সই লিখতে পারবেন; ফর্মের প্রশ্ন বুঝে মুখে উত্তর দিতে পারবেন; "
         "ডাক্তারের অ্যাপয়েন্টমেন্ট নিতে ও সহজ অসুখের কথা বলতে পারবেন; can / can't দিয়ে কী পারেন, কী পারেন না বলতে, "
         "অনুরোধ ও অনুমতি চাইতে পারবেন।",
         "Fill in a simple form with your name, surname, date of birth, address, nationality, job and signature; understand "
         "and answer form questions aloud; make a doctor's appointment and say what is wrong; use can / can't for what you "
         "can and cannot do, for requests and for permission.")

# ------------------------------------------------------------------ vocab 1: form fields
L = U.lesson("vocab", "শব্দ: ফর্মের ঘর", "Words: boxes on a form",
             intro=("ব্যাংক, স্কুল, ক্লিনিক, ভিসা — সব জায়গায় ইংরেজি ফর্ম। প্রথমে ঘরগুলোর নাম চিনুন। মনে রাখুন: first name = নিজের নাম, "
                    "surname = পদবি বা পারিবারিক নাম; ফর্মে প্রায়ই BLOCK CAPITALS (সব বড় হাতের অক্ষর) চাওয়া হয়।",
                    "Banks, schools, clinics, visas — English forms are everywhere. First learn the names of the boxes. Remember: "
                    "first name = your own name, surname = your family name; forms often ask for BLOCK CAPITALS."))
L.noun("application form", "অ্যাপ্লিকেশন ফর্ম", "আবেদনপত্র, আবেদনের ফর্ম", "a form you fill in to ask for a job, a place or a service",
       ("Please fill in this application form.", "দয়া করে এই আবেদনের ফর্মটা পূরণ করুন।", "Write your details on this paper to apply, please."), plural="application forms")
L.verb("fill in", "ফিল ইন", "পূরণ করা (ফর্ম)", "to write the answers in the boxes",
       ("I fill in the form at the clinic.", "আমি ক্লিনিকে ফর্মটা পূরণ করি।", "At the clinic I write my details on the paper."),
       s3="fills in", ing="filling in", past="filled in")
L.noun("first name", "ফার্স্ট নেম", "নিজের নাম (প্রথম নাম)", "your own name, the one before the family name",
       ("My first name is Rafi.", "আমার প্রথম নাম রাফি।", "Rafi is my given name."), plural="first names")
L.noun("surname", "সারনেম", "পদবি, পারিবারিক নাম", "your family name, the last part of your name",
       ("My surname is Hossain.", "আমার পদবি হোসেন।", "Hossain is my family name."), plural="surnames")
L.noun("date of birth", "ডেট অভ বার্থ", "জন্মতারিখ", "the day, month and year you were born",
       ("My date of birth is 12 March 2001.", "আমার জন্মতারিখ ১২ মার্চ ২০০১।", "I was born on 12 March 2001."),
       plural="dates of birth")
L.noun("home address", "হোম অ্যাড্রেস", "বাসার ঠিকানা", "the place where you live, written for letters",
       ("My home address is Mirpur 10, Dhaka.", "আমার বাসার ঠিকানা মিরপুর ১০, ঢাকা।", "I live in Mirpur 10, Dhaka."), plural="home addresses")
L.noun("nationality", "ন্যাশনালিটি", "জাতীয়তা", "the country you belong to as a citizen",
       ("My nationality is Bangladeshi.", "আমার জাতীয়তা বাংলাদেশি।", "I am a citizen of Bangladesh."), plural="nationalities")
L.noun("occupation", "অকুপেশন", "পেশা", "your job or work, a formal word used on forms",
       ("Occupation: teacher.", "পেশা: শিক্ষক।", "Job: teaching."), plural="occupations")
L.noun("signature", "সিগনেচার", "সই, স্বাক্ষর", "your name written in your own special way",
       ("Write your signature here.", "এখানে আপনার সই দিন।", "Put your special name mark in this place."), plural="signatures")
L.verb("sign", "সাইন", "সই করা", "to write your signature",
       ("Please sign the form.", "দয়া করে ফর্মে সই করুন।", "Write your signature on the paper, please."),
       s3="signs", ing="signing", past="signed")
L.noun("marital status", "ম্যারিটাল স্ট্যাটাস", "বৈবাহিক অবস্থা", "the form box that asks if you are married or single",
       ("Marital status: single.", "বৈবাহিক অবস্থা: অবিবাহিত।", "Form box: the person is single."))
L.adj("single", "সিঙ্গেল", "অবিবাহিত", "without a husband or a wife",
      ("My brother is single.", "আমার ভাই অবিবাহিত।", "My brother lives without a wife."))
L.noun("capital letter", "ক্যাপিটাল লেটার", "বড় হাতের অক্ষর", "a big letter like A, B or C",
       ("Write your name with a capital letter.", "আপনার নাম বড় হাতের অক্ষর দিয়ে লিখুন।", "Make the first letter of your name big."),
       plural="capital letters")
L.noun("block capitals", "ব্লক ক্যাপিটালস", "সব বড় হাতের অক্ষরে লেখা", "writing every letter big, like RAFI",
       ("Write your name in block capitals.", "আপনার নাম সব বড় হাতের অক্ষরে লিখুন।", "Write every letter of your name big."))
L.noun("NID number", "এনআইডি নাম্বার", "জাতীয় পরিচয়পত্র (এনআইডি) নম্বর", "the number on your Bangladesh national ID card",
       ("Write your NID number on the form.", "ফর্মে আপনার এনআইডি নম্বর লিখুন।", "Put your national ID card number on the paper."),
       plural="NID numbers")

# ------------------------------------------------------------------ vocab 2: health and abilities
L = U.lesson("vocab", "শব্দ: অসুখ, ডাক্তার ও যা পারি", "Words: health, the doctor and things I can do",
             intro=("ডাক্তারের কাছে ছোট কথাই যথেষ্ট: I have a headache. I have a fever. বাংলায় 'আমার মাথাব্যথা' — ইংরেজিতে have লাগে, "
                    "আর headache-এর আগে a। শেষে কিছু কাজের শব্দ (swim, drive, ride) — can দিয়ে বলবেন কী পারেন।",
                    "At the doctor's, short sentences are enough: I have a headache. I have a fever. Bangla says 'amar mathabyatha' — "
                    "English needs have, and a before headache. At the end: action words (swim, drive, ride) to say what you can do."))
L.noun("headache", "হেডেক", "মাথাব্যথা", "a pain in your head",
       ("I have a headache today.", "আজ আমার মাথাব্যথা।", "My head hurts today."), plural="headaches")
L.noun("fever", "ফিভার", "জ্বর", "a high body temperature when you are ill",
       ("My friend has a fever.", "আমার বন্ধুর জ্বর।", "My friend is hot and ill."), plural="fevers")
L.noun("cough", "কফ", "কাশি", "the noise when air comes out of your chest hard",
       ("I have a bad cough.", "আমার খুব কাশি।", "I cough a lot."), plural="coughs")
L.noun("cold", "কোল্ড", "সর্দি, ঠান্ডা লাগা", "a small illness with a wet nose",
       ("She has a cold.", "ওর সর্দি লেগেছে।", "Her nose is running."), plural="colds")
L.noun("medicine", "মেডিসিন", "ওষুধ", "something you take to get well",
       ("This medicine is for your cough.", "এই ওষুধটা আপনার কাশির জন্য।", "This drug will help your cough."), plural="medicines")
L.noun("appointment", "অ্যাপয়েন্টমেন্ট", "অ্যাপয়েন্টমেন্ট, সাক্ষাতের সময়", "a fixed time to see a doctor or an officer",
       ("I have an appointment at ten.", "দশটায় আমার অ্যাপয়েন্টমেন্ট আছে।", "I must see the doctor at ten."), plural="appointments")
L.noun("clinic", "ক্লিনিক", "ক্লিনিক", "a small place where doctors see sick people",
       ("The clinic is in Mohammadpur.", "ক্লিনিকটা মোহাম্মদপুরে।", "The small medical centre is in Mohammadpur."), plural="clinics")
L.adj("sick", "সিক", "অসুস্থ", "ill, unwell",
      ("I am sick today.", "আজ আমি অসুস্থ।", "I am ill today."))
L.verb("hurt", "হার্ট", "ব্যথা করা", "to give pain",
       ("It hurts here.", "এখানে ব্যথা করছে।", "I have pain in this place."), s3="hurts", ing="hurting", past="hurt")
L.verb("help", "হেল্প", "সাহায্য করা", "to make something easier for someone",
       ("Can you help me, please?", "আপনি কি আমাকে একটু সাহায্য করবেন?", "Could you do something for me, please?"),
       s3="helps", ing="helping", past="helped")
L.verb("come", "কাম", "আসা", "to move to the place where the speaker is",
       ("Can I come tomorrow?", "আমি কি কাল আসতে পারি?", "Is the next day all right for my visit?"),
       s3="comes", ing="coming", past="came")
L.verb("swim", "সুইম", "সাঁতার কাটা", "to move through water with your arms and legs",
       ("Can you swim? Yes, I can.", "তুমি কি সাঁতার কাটতে পারো? হ্যাঁ, পারি।", "Are you able to swim? Yes."),
       s3="swims", ing="swimming", past="swam")
L.verb("carry", "ক্যারি", "বহন করা, বয়ে নেওয়া", "to hold something and take it with you",
       ("Can you carry this box?", "তুমি কি এই বাক্সটা বয়ে নিতে পারবে?", "Are you able to take this box in your hands?"),
       s3="carries", ing="carrying", past="carried")
L.verb("ride", "রাইড", "চালানো (সাইকেল, মোটরসাইকেল)", "to sit on and control a bicycle or a motorbike",
       ("Can you ride a bicycle?", "তুমি কি সাইকেল চালাতে পারো?", "Are you able to use a bicycle?"),
       s3="rides", ing="riding", past="rode")

# ------------------------------------------------------------------ phrases
L = U.lesson("phrases", "বাক্যাংশ: ফর্ম ও অ্যাপয়েন্টমেন্ট", "Phrases: forms and appointments")
L.phrase("Can you spell that, please?", "ক্যান ইউ স্পেল দ্যাট, প্লিজ", "দয়া করে বানানটা বলবেন?", "Please say the letters of that word?",
         ("Hossain? Can you spell that, please?", "হোসেন? দয়া করে বানানটা বলবেন?", "Hossain? Could you give me the letters, please?"))
L.phrase("What is your date of birth?", "হোয়াট ইজ ইওর ডেট অভ বার্থ", "আপনার জন্মতারিখ কত?", "On which day were you born?",
         ("Thank you. What is your date of birth?", "ধন্যবাদ। আপনার জন্মতারিখ কত?", "Thanks. On which day were you born?"))
L.phrase("Please write in block capitals.", "প্লিজ রাইট ইন ব্লক ক্যাপিটালস", "দয়া করে সব বড় হাতের অক্ষরে লিখুন।",
         "Use only big letters, please.",
         ("Please write in block capitals, like RAFI.", "দয়া করে সব বড় হাতের অক্ষরে লিখুন, যেমন RAFI।",
          "Use big letters only, for example RAFI."))
L.phrase("Sign here, please.", "সাইন হিয়ার, প্লিজ", "দয়া করে এখানে সই করুন।", "Put your signature in this place.",
         ("Thank you. Sign here, please.", "ধন্যবাদ। দয়া করে এখানে সই করুন।", "Thanks. Put your signature in this place."))
L.phrase("I'd like to make an appointment.", "আইড লাইক টু মেক অ্যান অ্যাপয়েন্টমেন্ট", "আমি একটা অ্যাপয়েন্টমেন্ট নিতে চাই।",
         "I want a time to see the doctor.",
         ("Hello, I'd like to make an appointment.", "হ্যালো, আমি একটা অ্যাপয়েন্টমেন্ট নিতে চাই।", "Hi, I want to book a time with the doctor."))
L.phrase("Can I see the doctor today?", "ক্যান আই সি দ্য ডক্টর টুডে", "আমি কি আজ ডাক্তার দেখাতে পারি?", "Is a visit to the doctor possible today?",
         ("Excuse me, can I see the doctor today?", "শুনছেন, আমি কি আজ ডাক্তার দেখাতে পারি?", "Sorry, is a visit to the doctor possible today?"))
L.phrase("What's the matter?", "হোয়াটস দ্য ম্যাটার", "কী সমস্যা?", "What is wrong with you?",
         ("Are you sick? What's the matter?", "তুমি কি অসুস্থ? কী সমস্যা?", "Are you ill? What is wrong?"))
L.phrase("I have a headache.", "আই হ্যাভ আ হেডেক", "আমার মাথাব্যথা করছে।", "My head hurts.",
         ("I have a headache and a fever.", "আমার মাথাব্যথা আর জ্বর।", "My head hurts and my body is hot."))
L.phrase("Please take a seat.", "প্লিজ টেক আ সিট", "দয়া করে বসুন।", "Sit down, please.",
         ("Good morning. Please take a seat.", "শুভ সকাল। দয়া করে বসুন।", "Hello. Sit down, please."))
L.phrase("Sorry, I can't.", "সরি, আই কান্ট", "দুঃখিত, আমি পারব না।", "I am afraid I am not able to.",
         ("Can you come today? Sorry, I can't.", "তুমি কি আজ আসতে পারবে? দুঃখিত, আমি পারব না।",
          "Are you free to come today? I am afraid I am not able to."))

# ------------------------------------------------------------------ sentences
L = U.lesson("sentences", "বাক্য: তথ্য দেওয়া ও যা পারি", "Sentences: giving details and saying what I can do")
L.sentence("My surname is Akter.", "মাই সারনেম ইজ আক্তার", "আমার পদবি আক্তার।", "Akter is my family name.",
           ("My first name is Mitu and my surname is Akter.", "আমার নাম মিতু, পদবি আক্তার।", "I am Mitu, and my family name is Akter."))
L.sentence("I am a nurse by occupation.", "আই অ্যাম আ নার্স বাই অকুপেশন", "পেশায় আমি একজন নার্স।", "My job is nursing.",
           ("I am a nurse by occupation and I work in a clinic.", "পেশায় আমি নার্স, একটা ক্লিনিকে কাজ করি।",
            "My job is nursing at a clinic."))
L.sentence("My phone number is 01711-000000.", "মাই ফোন নাম্বার ইজ ০১৭১১-০০০০০০",
           "আমার ফোন নম্বর 01711-000000।", "You can call me on 01711-000000.",
           ("Here is my number. My phone number is 01711-000000.", "এই যে আমার নম্বর। আমার ফোন নম্বর 01711-000000।",
            "Please ring me on 01711-000000."))
L.sentence("I can speak Bangla and English.", "আই ক্যান স্পিক বাংলা অ্যান্ড ইংলিশ", "আমি বাংলা আর ইংরেজি বলতে পারি।",
           "I am able to talk in Bangla and English.",
           ("I can speak Bangla and English, but I can't drive.", "আমি বাংলা আর ইংরেজি বলতে পারি, কিন্তু গাড়ি চালাতে পারি না।",
            "I talk in Bangla and English, but I am not able to drive."))
L.sentence("My sister can't drive.", "মাই সিস্টার কান্ট ড্রাইভ", "আমার বোন গাড়ি চালাতে পারে না।", "My sister is not able to drive a car.",
           ("My sister can't drive, but she can swim.", "আমার বোন গাড়ি চালাতে পারে না, কিন্তু সাঁতার কাটতে পারে।",
            "My sister does not drive a car, but she is able to swim."))
L.sentence("Can you help me with this form?", "ক্যান ইউ হেল্প মি উইথ দিস ফর্ম", "এই ফর্মটায় আমাকে একটু সাহায্য করবেন?",
           "Could you show me how to fill in this paper?",
           ("Excuse me, can you help me with this form?", "শুনছেন, এই ফর্মটায় আমাকে একটু সাহায্য করবেন?",
            "Sorry, could you show me how to fill in this paper?"))
L.sentence("The doctor can see you at four.", "দ্য ডক্টর ক্যান সি ইউ অ্যাট ফোর", "ডাক্তার আপনাকে চারটায় দেখতে পারবেন।",
           "Your time with the doctor is at four o'clock.",
           ("Yes, the doctor can see you at four today.", "জি, ডাক্তার আজ চারটায় আপনাকে দেখতে পারবেন।",
            "Yes, your time with the doctor is at four o'clock today."))
L.sentence("I can't come to class today.", "আই কান্ট কাম টু ক্লাস টুডে", "আমি আজ ক্লাসে আসতে পারব না।",
           "I am not able to be in class today.",
           ("I am sick, so I can't come to class today.", "আমি অসুস্থ, তাই আজ ক্লাসে আসতে পারব না।",
            "I am ill and not able to be in class today."))

# ------------------------------------------------------------------ grammar: can / can't + question words
L = U.lesson(
    "grammar", "ব্যাকরণ: can / can't আর প্রশ্নের শব্দ", "Grammar: can / can't and question words",
    explain=(
        "১) can মানে 'পারা' — কোনো কাজ করার ক্ষমতা: I can swim. (আমি সাঁতার কাটতে পারি।) না-বোধক: can't = cannot — I can't drive.\n"
        "২) can-এর পরে ক্রিয়ার মূল রূপ, সাথে কিছু যোগ হয় না: I can swim — 'I can swimming' বা 'I can to swim' ভুল।\n"
        "৩) can সব কর্তার সাথে একই থাকে: I can, he can, she can, they can। 'He cans' বা 'He can drives' ভুল — "
        "he/she-এর -s নিয়ম can-এ খাটে না।\n"
        "৪) প্রশ্ন: can কর্তার আগে — Can you help me? (অনুরোধ) Can I come in? (অনুমতি)। 'Can I to come in?' ভুল। "
        "ছোট উত্তর: Yes, I can. / No, I can't.\n"
        "৫) প্রশ্নের শব্দ (wh-) বাক্যের শুরুতে: What (কী), Where (কোথায়), When (কখন), Who (কে), How old (বয়স কত), "
        "How many (কয়টা)। বাংলায় প্রশ্নের শব্দ মাঝে বসে ('তোমার নাম কী?'), ইংরেজিতে প্রথমে: What is your name?\n"
        "৬) ফর্মের প্রশ্ন প্রায়ই এরকম: What is your surname? When is your date of birth? Where do you live? How many children do you have?",
        "1) can means ability, being able to do something: I can swim. Negative: can't = cannot — I can't drive.\n"
        "2) After can use the base verb with nothing added: I can swim — 'I can swimming' and 'I can to swim' are wrong.\n"
        "3) can is the same for every subject: I can, he can, she can, they can. 'He cans' and 'He can drives' are wrong — "
        "the he/she -s rule does not work with can.\n"
        "4) Questions: can comes before the subject — Can you help me? (a request) Can I come in? (permission). "
        "'Can I to come in?' is wrong. Short answers: Yes, I can. / No, I can't.\n"
        "5) Question words come first: What, Where, When, Who, How old, How many. Bangla puts the question word in the middle "
        "('tomar nam ki?'), English puts it first: What is your name?\n"
        "6) Form questions often look like this: What is your surname? When is your date of birth? Where do you live? "
        "How many children do you have?"),
    table=[["I / you / he / she / we / they", "can swim", "can't swim", "Can you swim?"],
           ["What", "কী", "What is your name?", ""], ["Where", "কোথায়", "Where do you live?", ""],
           ["When", "কখন", "When can you come?", ""], ["Who", "কে", "Who is your doctor?", ""],
           ["How old · How many", "বয়স কত · কয়টা", "How old are you? How many children do you have?", ""]])
L.phrase("I can · she can · they can", "আই ক্যান · শি ক্যান · দে ক্যান", "পারি · পারে · পারে (can সবার জন্য একই)",
         "can is the same for every subject",
         ("I can cook and she can sing.", "আমি রান্না করতে পারি আর ও গান গাইতে পারে।", "Cooking is easy for me and singing is easy for her."))
L.phrase("I can't · he can't", "আই কান্ট · হি কান্ট", "না-বোধক: পারি না · পারে না", "the negative: cannot",
         ("I can't swim and he can't drive.", "আমি সাঁতার কাটতে পারি না আর সে গাড়ি চালাতে পারে না।",
          "I am not able to swim and he is not able to drive."))
L.phrase("can + verb: can swim", "ক্যান + ভার্ব: ক্যান সুইম", "can-এর পরে ক্রিয়ার মূল রূপ (to বা -ing নয়)",
         "after can, only the base verb",
         ("My friend Rafi can swim.", "আমার বন্ধু রাফি সাঁতার কাটতে পারে।", "Rafi, a friend of mine, is able to swim."))
L.phrase("Can you …? · Can I …?", "ক্যান ইউ · ক্যান আই", "অনুরোধ ও অনুমতি: আপনি কি … করবেন? · আমি কি … পারি?",
         "a request or asking for permission: Can you help? Can I go?",
         ("Can you help me? Can I come in?", "আপনি কি আমাকে সাহায্য করবেন? আমি কি ভেতরে আসতে পারি?",
          "Will you help me? Is it all right to enter?"))
L.phrase("What · Where · When · Who", "হোয়াট · হোয়্যার · হোয়েন · হু", "কী · কোথায় · কখন · কে", "question words for thing, place, time and person",
         ("Who is your doctor and where is the clinic?", "আপনার ডাক্তার কে, আর ক্লিনিকটা কোথায়?",
          "Which doctor do you see, and in which place is the clinic?"))
L.phrase("How old · How many", "হাউ ওল্ড · হাউ মেনি", "বয়স কত · কয়টা / কতজন", "question words for age and for number",
         ("How old are you and how many children do you have?", "আপনার বয়স কত, আর আপনার কয়টা সন্তান?",
          "What is your age, and what is the number of your kids?"))
L.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["Can I to come in?", "Can I come in?", "Can I coming in?"], 1,
      "can-এর পরে শুধু মূল রূপ: Can I come in?", "After can, only the base verb: Can I come in?")
L.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["He cans drive.", "He can drives.", "He can drive."], 2,
      "can সবার জন্য একই, আর পরের ক্রিয়ায় -s নেই: He can drive।", "can never changes and the verb after it has no -s: He can drive.")
L.gap("grammar", "রাফি রোজ সাঁতার কাটে। can বা can't লিখুন।", "Rafi swims every day. Write can or can't.", "Rafi ___ swim.", ["can"],
      "রোজ সাঁতার কাটে, মানে সে পারে: Rafi can swim।", "He swims every day, so he is able to: Rafi can swim.")
L.order("grammar", "শব্দ সাজিয়ে অনুরোধ বানান।", "Put the words in order to make a request.", ["Can", "you", "help", "me?"],
        "অনুরোধে can প্রথমে, তারপর কর্তা (you), তারপর ক্রিয়া (help)।", "In a request can comes first, then the subject (you), then the verb (help).")

# ------------------------------------------------------------------ reading
L = U.lesson(
    "reading", "পড়া: ক্লিনিকের নোটিশ ও ফর্ম", "Reading: a clinic notice and form",
    text=("CITY CLINIC, MOHAMMADPUR\nNew patients: please fill in the form at the front desk. Write your name in block capitals. "
          "Our receptionist can help you. The doctor can see patients from Saturday to Thursday. The clinic is closed on Friday.\n"
          "PATIENT FORM\nFirst name: RUPA\nSurname: BEGUM\nDate of birth: 4 June 1990\nOccupation: shop owner\n"
          "Problem: I have a fever and a bad cough. I can't sleep at night.\nSignature: Rupa Begum",
          "সিটি ক্লিনিক, মোহাম্মদপুর\nনতুন রোগী: দয়া করে সামনের ডেস্কে ফর্মটা পূরণ করুন। নাম সব বড় হাতের অক্ষরে লিখুন। "
          "আমাদের রিসেপশনিস্ট আপনাকে সাহায্য করতে পারবেন। ডাক্তার শনিবার থেকে বৃহস্পতিবার রোগী দেখেন। শুক্রবার ক্লিনিক বন্ধ।\n"
          "রোগীর ফর্ম\nনিজের নাম: রুপা\nপদবি: বেগম\nজন্মতারিখ: ৪ জুন ১৯৯০\nপেশা: দোকানের মালিক\n"
          "সমস্যা: আমার জ্বর আর খুব কাশি। রাতে ঘুমাতে পারি না।\nসই: রুপা বেগম",
          "A clinic notice says new patients fill in a form in big letters; the doctor works Saturday to Thursday and the "
          "clinic is shut on Friday. Rupa Begum, a shop owner born on 4 June 1990, has a fever and a cough and cannot sleep."))
L.noun("patient", "পেশেন্ট", "রোগী", "a person a doctor looks after",
       ("The doctor can see ten patients today.", "ডাক্তার আজ দশজন রোগী দেখতে পারবেন।", "Today the doctor has time for ten sick people."),
       plural="patients")
L.noun("receptionist", "রিসেপশনিস্ট", "রিসেপশনিস্ট, অভ্যর্থনাকর্মী", "the person at the front desk who helps visitors",
       ("The receptionist can help you with the form.", "রিসেপশনিস্ট আপনাকে ফর্মে সাহায্য করতে পারবেন।",
        "The front-desk worker will show you how to fill in the paper."), plural="receptionists")
L.noun("pain", "পেইন", "ব্যথা", "the feeling when a part of your body hurts",
       ("I have a pain here.", "আমার এখানে ব্যথা।", "It hurts in this place."), plural="pains")
L.adj("closed", "ক্লোজড", "বন্ধ", "shut, the opposite of open",
      ("The clinic is closed on Friday.", "শুক্রবার ক্লিনিক বন্ধ থাকে।", "On Friday the clinic is shut."))
L.tf("reading", "নতুন রোগীরা ফর্মে নাম সব বড় হাতের অক্ষরে লেখেন।", "New patients write their name in block capitals.", True,
     "নোটিশে আছে: Write your name in block capitals।", "The notice says: Write your name in block capitals.")
L.mcq("reading", "কোন দিন ক্লিনিক বন্ধ?", "On which day is the clinic closed?", ["Saturday", "Thursday", "Friday"], 2,
      "The clinic is closed on Friday = শুক্রবার বন্ধ।", "The clinic is closed on Friday.")
L.mcq("reading", "রুপার সমস্যা কী?", "What is Rupa's problem?", ["a headache", "a fever and a cough", "a cold"], 1,
      "ফর্মে আছে: I have a fever and a bad cough।", "The form says: I have a fever and a bad cough.")

# ------------------------------------------------------------------ listening
L = U.lesson(
    "listening", "শোনা: ফোনে অ্যাপয়েন্টমেন্ট", "Listening: an appointment on the phone",
    script=[
        ("A", "Good morning, City Clinic. How can I help you?", "শুভ সকাল, সিটি ক্লিনিক। কীভাবে সাহায্য করতে পারি?",
         "Hello, this is City Clinic. What do you need?"),
        ("B", "Good morning. I'd like to make an appointment, please.", "শুভ সকাল। আমি একটা অ্যাপয়েন্টমেন্ট নিতে চাই।",
         "Hello. I want a time to see the doctor."),
        ("A", "Of course. What's your name?", "অবশ্যই। আপনার নাম কী?", "Sure. Tell me your name?"),
        ("B", "Jamal Sarkar.", "জামাল সরকার।", "My name is Jamal Sarkar."),
        ("A", "Sarkar? Can you spell that, please?", "সরকার? দয়া করে বানানটা বলবেন?", "Sarkar? Please give me the letters?"),
        ("B", "S, A, R, K, A, R.", "S, A, R, K, A, R।", "The letters are S, A, R, K, A, R."),
        ("A", "Thank you. What's the matter, Mr Sarkar?", "ধন্যবাদ। কী সমস্যা, জনাব সরকার?", "Thanks. What is wrong, Mr Sarkar?"),
        ("B", "I have a bad headache and a fever.", "আমার খুব মাথাব্যথা আর জ্বর।", "My head hurts a lot and my body is hot."),
        ("A", "The doctor can see you today at five.", "ডাক্তার আজ পাঁচটায় আপনাকে দেখতে পারবেন।", "Your time with the doctor is today at five."),
        ("B", "Five is fine. Thank you very much.", "পাঁচটা ঠিক আছে। অনেক ধন্যবাদ।", "That time is good for me. Thanks a lot."),
    ])
L.phrase("Five is fine.", "ফাইভ ইজ ফাইন", "পাঁচটা ঠিক আছে।", "That time works for me.",
         ("Can you come at five? Five is fine.", "আপনি কি পাঁচটায় আসতে পারবেন? পাঁচটা ঠিক আছে।", "Is five o'clock possible? Yes, that time works."))
L.adj("bad", "ব্যাড", "খারাপ, বেশি (ব্যথা বা অসুখ)", "the opposite of good; also strong, when you talk about pain",
      ("I have a bad cold.", "আমার খুব সর্দি লেগেছে।", "My cold is strong."))
L.phrase("Thank you very much.", "থ্যাংক ইউ ভেরি মাচ", "অনেক ধন্যবাদ।", "thanks a lot",
         ("Thank you very much, doctor.", "অনেক ধন্যবাদ, ডাক্তার সাহেব।", "Thanks a lot, doctor."))
L.listen("শুনুন: রোগীর পদবির বানান কী?", "Listen: how do you spell the patient's surname?", "S, A, R, K, A, R.",
         ["SARKER", "SARKAR", "SIRKAR"], 1, "বানান S, A, R, K, A, R = SARKAR।", "The spelling S, A, R, K, A, R = SARKAR.")
L.listen("শুনুন: জনাব সরকারের কী সমস্যা?", "Listen: what is wrong with Mr Sarkar?", "I have a bad headache and a fever.",
         ["a cough and a cold", "a headache and a fever", "a bad back"], 1,
         "headache and a fever = মাথাব্যথা আর জ্বর।", "a headache and a fever.")
L.listen("শুনুন: অ্যাপয়েন্টমেন্ট কয়টায়?", "Listen: what time is the appointment?", "The doctor can see you today at five.",
         ["at four", "at nine", "at five"], 2, "today at five = আজ পাঁচটায়।", "today at five.")

# ------------------------------------------------------------------ writing
L = U.lesson(
    "writing", "লেখা: শিক্ষককে ছোট বার্তা", "Writing: a short message to your teacher",
    task=("আপনি অসুস্থ। আপনার ইংরেজি শিক্ষক Mr Hossain-কে ৪–৫ বাক্যের বার্তা লিখুন: সম্ভাষণ, কী অসুখ (I have …), "
          "আজ আসতে পারবেন না (I can't …), কাল আসতে পারবেন কি না জিজ্ঞেস করুন (Can I …?), ধন্যবাদ ও নিজের নাম।",
          "You are sick. Write a 4–5 sentence message to your English teacher, Mr Hossain: a greeting, what is wrong (I have …), "
          "that you cannot come today (I can't …), ask if you can come tomorrow (Can I …?), thanks and your name."),
    min_words=20,
    checks=[(["dear", "hello", "good morning"], "সম্ভাষণ দিয়েছেন", "You wrote a greeting"),
            (["i have a", "i am sick"], "অসুখের কথা লিখেছেন", "You wrote what is wrong"),
            (["i can't", "i cannot", "i can not"], "আসতে পারবেন না লিখেছেন (can't)", "You wrote that you can't come"),
            (["can i"], "অনুমতি চেয়েছেন (Can I …?)", "You asked for permission (Can I …?)"),
            (["thank you", "thanks"], "ধন্যবাদ দিয়েছেন", "You said thank you")],
    model=("Dear Mr Hossain, I am sick today. I have a fever and a bad cough. I can't come to class today. "
           "Can I come tomorrow? Thank you. Mitu Akter",
           "প্রিয় জনাব হোসেন, আজ আমি অসুস্থ। আমার জ্বর আর খুব কাশি। আজ আমি ক্লাসে আসতে পারব না। "
           "আমি কি কাল আসতে পারি? ধন্যবাদ। মিতু আক্তার",
           "Mitu tells her teacher she is ill with a fever and a cough, cannot come today, asks to come the next day and says thanks."))
L.word("adj", "Dear", "ডিয়ার", "প্রিয় (চিঠি বা ই-মেইলের শুরুতে)", "the polite first word of a letter or an email",
       ("Dear Ms Das, I am sick today.", "প্রিয় মিস দাস, আজ আমি অসুস্থ।", "To Ms Das: I am ill today."))
L.sentence("Can I come tomorrow?", "ক্যান আই কাম টুমরো", "আমি কি কাল আসতে পারি?", "Is it all right if I come the next day?",
           ("I can't come today. Can I come tomorrow?", "আমি আজ আসতে পারব না। আমি কি কাল আসতে পারি?",
            "Today is not possible for me. Is the next day all right?"))

# ------------------------------------------------------------------ speaking
L = U.lesson(
    "speaking", "বলা: ক্লিনিকের রিসেপশনে", "Speaking: at the clinic reception",
    task=("ক্লিনিকের রিসেপশনে জোরে বলুন: সম্ভাষণ, অ্যাপয়েন্টমেন্ট চান, নিজের নাম ও পদবির বানান, জন্মতারিখ, "
          "আর কী সমস্যা (I have …)। শেষে জিজ্ঞেস করুন আজ ডাক্তার দেখাতে পারবেন কি না।",
          "Say aloud at a clinic reception: a greeting, ask for an appointment, your name and the spelling of your surname, "
          "your date of birth and what is wrong (I have …). Finally ask if you can see the doctor today."),
    checks=[(["appointment"], "অ্যাপয়েন্টমেন্ট চেয়েছেন", "You asked for an appointment"),
            (["my name is", "my surname is", "i am"], "নাম বলেছেন", "You said your name"),
            (["date of birth", "i was born"], "জন্মতারিখ বলেছেন", "You said your date of birth"),
            (["i have a", "i have"], "সমস্যা বলেছেন", "You said what is wrong"),
            (["can i see", "can i"], "can দিয়ে জিজ্ঞেস করেছেন", "You asked with can")],
    model=("Good afternoon. I'd like to make an appointment, please. My name is Shahin Khan. My surname is Khan, K, H, A, N. "
           "My date of birth is 2 May 1985. I have a bad cough. Can I see the doctor today?",
           "শুভ অপরাহ্ন। আমি একটা অ্যাপয়েন্টমেন্ট নিতে চাই। আমার নাম শাহীন খান। আমার পদবি খান, K, H, A, N। "
           "আমার জন্মতারিখ ২ মে ১৯৮৫। আমার খুব কাশি। আমি কি আজ ডাক্তার দেখাতে পারি?",
           "Shahin Khan, born on 2 May 1985, asks for an appointment, spells his surname, says he has a cough and asks to see the doctor today."))
L.sentence("My surname is Khan, K, H, A, N.", "মাই সারনেম ইজ খান, কে, এইচ, এই, এন", "আমার পদবি খান — K, H, A, N।",
           "My family name is Khan; the letters are K, H, A, N.",
           ("Thank you. My surname is Khan, K, H, A, N.", "ধন্যবাদ। আমার পদবি খান — K, H, A, N।", "Thanks. My family name, Khan, is spelled K, H, A, N."))
L.sentence("I was born on 2 May 1985.", "আই ওয়াজ বর্ন অন টু মে নাইনটিন এইটি ফাইভ", "আমার জন্ম ২ মে ১৯৮৫।",
           "My date of birth is 2 May 1985.",
           ("My name is Shahin and I was born on 2 May 1985.", "আমার নাম শাহীন, আমার জন্ম ২ মে ১৯৮৫।",
            "I am Shahin and my date of birth is 2 May 1985."))

# ------------------------------------------------------------------ unit test
T = U.test
T.mcq("vocab", "ফর্মে 'surname' মানে কী?", "On a form, what is 'surname'?",
      ["পদবি / family name", "নিজের নাম / first name", "সই / signature"], 0,
      "surname = পদবি, নামের শেষ অংশ।", "surname = family name, the last part of a name.")
T.mcq("vocab", "'Please write in block capitals.' — কোনটা ঠিক?", "'Please write in block capitals.' — which is right?",
      ["Rafi Islam", "rafi islam", "RAFI ISLAM"], 2, "block capitals = সব বড় হাতের অক্ষর।", "block capitals = every letter big.")
T.mcq("vocab", "'fever' মানে কী?", "What does 'fever' mean?", ["জ্বর / high body temperature", "কাশি / cough", "মাথাব্যথা / headache"], 0,
      "fever = জ্বর।", "fever = a high body temperature.")
T.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["I can swimming.", "I can swim.", "I can to swim."], 1,
      "can-এর পরে মূল রূপ: I can swim।", "After can, the base verb: I can swim.")
T.gap("grammar", "প্রশ্নের শব্দ লিখুন: বয়স জানতে চান।", "Write the question word: you want to know the age.", "How ___ are you?", ["old"],
      "বয়স = How old।", "age = How old.")
T.gap("grammar", "প্রশ্নের শব্দ লিখুন: জায়গা জানতে চান।", "Write the question word: you want to know the place.",
      "___ do you live?", ["Where", "where"], "জায়গা = Where (কোথায়)।", "place = Where.")
T.mcq("grammar", "অনুমতি চাইতে কোনটা ঠিক?", "Which asks for permission correctly?",
      ["Can I sit here?", "I can sit here?", "Can I to sit here?"], 0, "প্রশ্নে can প্রথমে: Can I sit here?", "In a question can comes first: Can I sit here?")
T.listen("শুনুন: মেয়েটির জন্মতারিখ কোনটা?", "Listen: what is the woman's date of birth?", "My date of birth is the fifth of July, nineteen ninety-eight.",
         ["5 June 1998", "5 July 1998", "15 July 1989"], 1, "fifth of July, nineteen ninety-eight = ৫ জুলাই ১৯৯৮।",
         "the fifth of July, nineteen ninety-eight = 5 July 1998.")
T.listen("শুনুন: লোকটা কী পারে না?", "Listen: what can't the man do?", "I can ride a motorbike, but I can't drive a car.",
         ["ride a motorbike", "drive a car", "swim"], 1, "I can't drive a car = আমি গাড়ি চালাতে পারি না।", "I can't drive a car.")
T.listen("শুনুন: পদবি কী?", "Listen: what is the surname?", "My first name is Nabil. My surname is Chowdhury.",
         ["Nabil", "Chowdhury", "Hossain"], 1, "My surname is Chowdhury।", "My surname is Chowdhury.")
T.tf("reading", "পড়ুন: 'Name: Liton Das. Married: no.' — লিটন বিবাহিত।",
     "Read: 'Name: Liton Das. Married: no.' — Liton is married.", False,
     "Married: no = বিবাহিত নন, মানে single।", "Married: no = he is single.")
T.mcq("reading", "পড়ুন: 'Dr Rahman can see patients on Sunday and Tuesday, from 6 pm.' — ডাক্তার কোন দিন রোগী দেখেন?",
      "Read: 'Dr Rahman can see patients on Sunday and Tuesday, from 6 pm.' — On which days does he see patients?",
      ["Sunday and Tuesday", "Saturday and Monday", "every day"], 0, "on Sunday and Tuesday = রবিবার ও মঙ্গলবার।", "on Sunday and Tuesday.")
T.type("writing", "ইংরেজিতে লিখুন: 'আমি সাঁতার কাটতে পারি না।'", "Write in English: 'I can't swim.' (Bangla: ami santar katte pari na)",
       ["I can't swim.", "I cannot swim.", "I can't swim", "I cannot swim"], "I can't swim.", "I can't swim.")
T.order("writing", "শব্দ সাজিয়ে প্রশ্ন বানান।", "Put the words in order to make a question.", ["What", "is", "your", "surname?"],
        "প্রশ্নের শব্দ (What) প্রথমে, তারপর is।", "The question word (What) first, then is.")

if __name__ == "__main__":
    U.save()
