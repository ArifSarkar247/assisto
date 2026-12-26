from enlib import Unit

U = Unit(5, "স্বাস্থ্য: শরীর, অসুখ ও পরামর্শ", "Health: the body, illness and advice",
         "শরীরের কোথায় ব্যথা বা কী সমস্যা তা ডাক্তার বা ফার্মেসিতে সহজ বাক্যে বলতে পারবেন; should / shouldn't দিয়ে পরামর্শ দিতে ও "
         "নিতে পারবেন; ওষুধ কখন, কতবার খেতে হবে বুঝতে পারবেন; ডেঙ্গু থেকে বাঁচার সহজ নির্দেশনা পড়তে পারবেন।",
         "Tell a doctor or a pharmacist simply where it hurts and what the problem is; give and take advice with should / "
         "shouldn't; understand when and how often to take a medicine; read simple advice about staying safe from dengue.")

# ------------------------------------------------------------------ vocab 1: the body
L = U.lesson("vocab", "শব্দ: শরীরের অঙ্গ", "Words: parts of the body",
             intro=("ব্যথার কথা বলতে শরীরের অঙ্গের নাম লাগে। ইংরেজিতে 'my' দিয়ে বলি: My back hurts (আমার পিঠে ব্যথা) — 'the back hurts' নয়।",
                    "To talk about pain you need the parts of the body. In English we use 'my': My back hurts — not 'the back hurts'."))
L.noun("head", "হেড", "মাথা", "the top part of the body, with the eyes and the mouth",
       ("My head is hot because of the fever.", "জ্বরের কারণে আমার মাথা গরম।", "The top of my body is hot from the fever."), plural="heads")
L.noun("back", "ব্যাক", "পিঠ, কোমর", "the part of the body behind you, from the neck to the legs",
       ("My back hurts after a long bus trip.", "লম্বা বাসযাত্রার পরে আমার পিঠে ব্যথা করে.", "After hours on a bus I have pain behind me."),
       plural="backs")
L.noun("stomach", "স্টমাক", "পেট", "the part inside the body where food goes",
       ("My stomach hurts after spicy food.", "ঝাল খাবারের পরে আমার পেট ব্যথা করে।", "Hot, spicy meals give me pain inside."), plural="stomachs")
L.noun("throat", "থ্রোট", "গলা (ভেতরের অংশ)", "the inside of the neck, where food and air go down",
       ("I have a sore throat.", "আমার গলা ব্যথা।", "The inside of my neck is painful."), plural="throats")
L.noun("tooth", "টুথ", "দাঁত (বহুবচন: teeth)", "one of the hard white things in your mouth",
       ("I clean my teeth twice a day.", "আমি দিনে দুবার দাঁত পরিষ্কার করি।", "Two times a day I clean my mouth."), plural="teeth")
L.noun("arm", "আর্ম", "হাত (কাঁধ থেকে কবজি)", "the long part of the body from the shoulder to the hand",
       ("He broke his arm playing cricket.", "ক্রিকেট খেলতে গিয়ে তার হাত ভেঙেছিল।", "His arm got broken in a cricket game."), plural="arms")
L.noun("leg", "লেগ", "পা (উরু থেকে গোড়ালি)", "one of the two long parts of the body that you walk on",
       ("My legs are tired after the walk.", "হাঁটার পরে আমার পা ক্লান্ত।", "After walking I want to rest my legs."), plural="legs")
L.noun("hand", "হ্যান্ড", "হাত (কবজি থেকে আঙুল)", "the part at the end of the arm with five fingers",
       ("Wash your hands before you eat.", "খাওয়ার আগে হাত ধুয়ে নিন।", "Clean your hands with water before a meal."), plural="hands")
L.noun("ear", "ইয়ার", "কান", "one of the two parts of the head that you hear with",
       ("My ear hurts a lot.", "আমার কানে খুব ব্যথা।", "There is strong pain in my ear."), plural="ears")
L.noun("body", "বডি", "শরীর", "all of a person, from the head to the feet",
       ("Exercise is good for your body.", "ব্যায়াম শরীরের জন্য ভালো।", "Moving and playing sport helps all of you."), plural="bodies")
L.verb("break", "ব্রেক", "ভাঙা", "to make something go into pieces",
       ("He broke his leg in a football match.", "ফুটবল খেলতে গিয়ে তার পা ভেঙেছিল।", "His leg cracked during a football game."),
       s3="breaks", ing="breaking", past="broke", forms=["broke", "broken"])
L.verb("wash", "ওয়াশ", "ধোয়া", "to clean with water and soap",
       ("I washed my hands with soap.", "আমি সাবান দিয়ে হাত ধুয়েছিলাম।", "I cleaned my hands with soap."),
       s3="washes", ing="washing", past="washed")
L.noun("soap", "সোপ", "সাবান", "a thing you use with water to clean your body",
       ("Wash your hands with soap and water.", "সাবান-পানি দিয়ে হাত ধুয়ে নিন।", "Clean your hands well with soap."), plural="-")

# ------------------------------------------------------------------ vocab 2: illness and medicine
L = U.lesson("vocab", "শব্দ: অসুখ, ওষুধ ও সুস্থ থাকা", "Words: illness, medicine and staying healthy",
             intro=("ডাক্তার ও ফার্মেসিতে এই শব্দগুলো সবসময় লাগে। ওষুধের পাতায় লেখা থাকে: twice a day (দিনে দুবার), after meals (খাওয়ার পরে)।",
                    "You always need these words at a doctor's or a pharmacy. A medicine label says: twice a day, after meals."))
L.noun("stomach ache", "স্টমাক এক", "পেটব্যথা", "pain in your stomach",
       ("I have a stomach ache after the street food.", "রাস্তার খাবার খেয়ে আমার পেটব্যথা।", "The food from the road gave me pain inside."),
       plural="stomach aches")
L.noun("toothache", "টুথএক", "দাঁতব্যথা", "pain in a tooth",
       ("I have a toothache, so I'm going to the dentist.", "আমার দাঁতব্যথা, তাই দাঁতের ডাক্তারের কাছে যাচ্ছি।",
        "One of my teeth is painful, so I'm going to the dentist."), plural="toothaches")
L.noun("dentist", "ডেন্টিস্ট", "দাঁতের ডাক্তার", "a doctor for teeth",
       ("The dentist checked my teeth.", "দাঁতের ডাক্তার আমার দাঁত পরীক্ষা করলেন।", "The doctor for teeth looked in my mouth."), plural="dentists")
L.noun("temperature", "টেম্পারেচার", "শরীরের তাপ, জ্বর", "how hot your body is; a high one is a fever",
       ("The nurse took my temperature.", "নার্স আমার জ্বর মাপলেন।", "The nurse checked how hot my body was."), plural="temperatures")
L.noun("tablet", "ট্যাবলেট", "ট্যাবলেট, বড়ি", "a small hard piece of medicine that you swallow",
       ("Take one tablet after meals.", "খাওয়ার পরে একটা ট্যাবলেট খাবেন।", "Swallow one small piece of medicine after food."), plural="tablets")
L.noun("prescription", "প্রেসক্রিপশন", "ব্যবস্থাপত্র, প্রেসক্রিপশন", "a paper from a doctor that says which medicine to take",
       ("Show the prescription at the pharmacy.", "ফার্মেসিতে প্রেসক্রিপশনটা দেখান।", "Give the doctor's paper to the pharmacy."),
       plural="prescriptions")
L.noun("mosquito", "মসকিটো", "মশা", "a small flying insect that bites; some carry dengue",
       ("Mosquitoes bite in the evening.", "সন্ধ্যায় মশা কামড়ায়।", "These small flying insects bite after the sun goes down."),
       plural="mosquitoes")
L.noun("dengue", "ডেঙ্গু", "ডেঙ্গু জ্বর", "an illness with a high fever that mosquitoes carry",
       ("Dengue is common in the rainy season.", "বর্ষাকালে ডেঙ্গু বেশি হয়।", "This mosquito illness happens a lot in the monsoon."), plural="-")
L.verb("bite", "বাইট", "কামড়ানো", "to cut into something with your teeth",
       ("A mosquito bit me on the arm.", "একটা মশা আমার হাতে কামড়েছিল।", "A small flying insect cut into my arm."),
       s3="bites", ing="biting", past="bit", forms=["bitten"])
L.adj("common", "কমন", "সাধারণ, প্রায়ই হয় এমন", "happening often or found in many places",
      ("Colds are common in winter.", "শীতে ঠান্ডা লাগা সাধারণ ব্যাপার।", "Lots of people get a cold in the cold season."))
L.adj("spicy", "স্পাইসি", "ঝাল, মসলাদার", "with a lot of hot taste, like chilli",
      ("This curry is very spicy.", "এই তরকারিটা খুব ঝাল।", "This dish has a lot of hot taste."))
L.adj("healthy", "হেলদি", "স্বাস্থ্যকর, সুস্থ", "good for your body; also, well and strong",
      ("Fruit and vegetables are healthy.", "ফল আর সবজি স্বাস্থ্যকর।", "Fruit and vegetables are good for your body."))
L.adj("dizzy", "ডিজি", "মাথা ঘোরা", "feeling that everything is turning around you",
      ("I feel dizzy in the hot sun.", "কড়া রোদে আমার মাথা ঘোরে।", "In the strong sun everything seems to turn round."))
L.noun("exercise", "এক্সারসাইজ", "ব্যায়াম", "moving your body to stay strong, like walking or sport",
       ("I do some exercise every morning.", "আমি প্রতিদিন সকালে কিছু ব্যায়াম করি।", "Each morning I move my body to stay strong."),
       plural="-")
L.verb("get better", "গেট বেটার", "সেরে ওঠা, ভালো হওয়া", "to become healthy again after an illness",
       ("I hope you get better soon.", "আশা করি তুমি শিগগির সেরে উঠবে।", "I want you to be well again in a short time."),
       s3="gets better", ing="getting better", past="got better")
L.word("adv", "twice", "টোয়াইস", "দুবার", "two times",
       ("Take this medicine twice a day.", "এই ওষুধ দিনে দুবার খাবেন।", "Use this medicine two times daily."))

# ------------------------------------------------------------------ phrases
L = U.lesson("phrases", "বাক্যাংশ: ডাক্তারের কাছে ও পরামর্শ", "Phrases: at the doctor's and giving advice")
L.phrase("How are you feeling today?", "হাউ আর ইউ ফিলিং টুডে", "আজ কেমন লাগছে?", "Is your health better or worse today?",
         ("Good morning, Rafi. How are you feeling today?", "শুভ সকাল, রাফি। আজ কেমন লাগছে?", "Good morning, Rafi. Is your health better or worse today?"))
L.phrase("I don't feel well.", "আই ডোন্ট ফিল ওয়েল", "আমার শরীরটা ভালো লাগছে না।", "I am not healthy today.",
         ("I don't feel well, so I'm going home.", "শরীরটা ভালো লাগছে না, তাই বাসায় যাচ্ছি।", "I am not healthy today, so I'm going home."))
L.phrase("It hurts here.", "ইট হার্টস হিয়ার", "এখানে ব্যথা করে।", "I have pain in this place.",
         ("Doctor, it hurts here, on the left.", "ডাক্তার সাহেব, এখানে ব্যথা করে, বাঁ দিকে।", "Doctor, I have pain in this place, on the left."))
L.phrase("You should rest.", "ইউ শুড রেস্ট", "আপনার বিশ্রাম নেওয়া উচিত।", "My advice is to stop and relax.",
         ("You have a fever. You should rest.", "আপনার জ্বর। আপনার বিশ্রাম নেওয়া উচিত।", "Your body is hot. My advice is to stop and relax."))
L.phrase("You shouldn't eat street food.", "ইউ শুডন্ট ইট স্ট্রিট ফুড", "আপনার রাস্তার খাবার খাওয়া উচিত নয়।",
         "My advice is: do not eat food from the road.",
         ("Your stomach hurts, so you shouldn't eat street food.", "আপনার পেট ব্যথা, তাই রাস্তার খাবার খাওয়া উচিত নয়।",
          "Your stomach is painful, so do not eat food from the road."))
L.phrase("Why don't you see a doctor?", "হোয়াই ডোন্ট ইউ সি আ ডক্টর", "ডাক্তার দেখাচ্ছ না কেন? (পরামর্শ)",
         "a friendly idea: why not visit a doctor?",
         ("You have a bad cough. Why don't you see a doctor?", "তোমার খুব কাশি। ডাক্তার দেখাচ্ছ না কেন?",
          "Your cough is bad. Why not visit a doctor?"))
L.phrase("after meals", "আফটার মিলস", "খাওয়ার পরে", "when you finish eating",
         ("Take two tablets after meals.", "খাওয়ার পরে দুটো ট্যাবলেট খাবেন।", "Swallow two tablets when you finish eating."))
L.phrase("Get well soon!", "গেট ওয়েল সুন", "তাড়াতাড়ি সুস্থ হয়ে ওঠো!", "I hope you are healthy again quickly!",
         ("I'm sorry you are sick. Get well soon!", "তুমি অসুস্থ শুনে খারাপ লাগছে। তাড়াতাড়ি সুস্থ হয়ে ওঠো!",
          "I'm sad you are ill. I hope you are healthy again quickly!"))

# ------------------------------------------------------------------ sentences
L = U.lesson("sentences", "বাক্য: সমস্যা বলা ও পরামর্শ দেওয়া", "Sentences: saying the problem and giving advice")
L.sentence("I have had a fever since Monday.", "আই হ্যাভ হ্যাড আ ফিভার সিন্স মানডে", "সোমবার থেকে আমার জ্বর।",
           "My body has been hot from Monday until now.",
           ("Doctor, I have had a fever since Monday.", "ডাক্তার সাহেব, সোমবার থেকে আমার জ্বর।",
            "Doctor, my body has been hot from Monday until now."))
L.sentence("You should drink a lot of water.", "ইউ শুড ড্রিংক আ লট অফ ওয়াটার", "আপনার প্রচুর পানি পান করা উচিত।",
           "My advice is to have many glasses of water.",
           ("It's very hot, so you should drink a lot of water.", "খুব গরম, তাই আপনার প্রচুর পানি পান করা উচিত।",
            "The weather is hot, so my advice is to have many glasses of water."))
L.sentence("You shouldn't go to work today.", "ইউ শুডন্ট গো টু ওয়ার্ক টুডে", "আজ আপনার কাজে যাওয়া উচিত নয়।",
           "My advice is: do not go to your job today.",
           ("You have a high fever. You shouldn't go to work today.", "আপনার অনেক জ্বর। আজ কাজে যাওয়া উচিত নয়।",
            "Your temperature is high. Do not go to your job today."))
L.sentence("Take one tablet three times a day.", "টেক ওয়ান ট্যাবলেট থ্রি টাইমস আ ডে", "দিনে তিনবার একটা করে ট্যাবলেট খাবেন।",
           "Swallow a tablet in the morning, at midday and at night.",
           ("Take one tablet three times a day for five days.", "পাঁচ দিন দিনে তিনবার একটা করে ট্যাবলেট খাবেন।",
            "Swallow a tablet in the morning, at midday and at night for five days."))
L.sentence("Should I come back next week?", "শুড আই কাম ব্যাক নেক্সট উইক", "আমি কি আগামী সপ্তাহে আবার আসব?",
           "Is it a good idea to see you again in seven days?",
           ("Thank you, doctor. Should I come back next week?", "ধন্যবাদ, ডাক্তার সাহেব। আমি কি আগামী সপ্তাহে আবার আসব?",
            "Thanks, doctor. Is it a good idea to see you again in seven days?"))
L.sentence("My little sister has dengue.", "মাই লিটল সিস্টার হ্যাজ ডেঙ্গু", "আমার ছোট বোনের ডেঙ্গু হয়েছে।",
           "The youngest girl in my family is ill with dengue.",
           ("My little sister has dengue, so she is in hospital.", "আমার ছোট বোনের ডেঙ্গু, তাই সে হাসপাতালে।",
            "The youngest girl in my family is ill with dengue, so she is in hospital."))

# ------------------------------------------------------------------ grammar
L = U.lesson(
    "grammar", "ব্যাকরণ: পরামর্শ — should, shouldn't, Why don't you …?", "Grammar: advice — should, shouldn't, Why don't you …?",
    explain=(
        "১) পরামর্শ দিতে should + ক্রিয়ার মূল রূপ: You should rest. She should see a doctor। বাংলায় '… করা উচিত'। "
        "should-এর পরে to বসে না, আর he/she-র পরেও should একই থাকে: 'He should to go' বা 'He shoulds go' ভুল।\n"
        "২) না-বাচক: shouldn't (= should not) + মূল রূপ: You shouldn't eat street food।\n"
        "৩) প্রশ্ন: Should I …? What should I do? — উত্তর: Yes, you should. / No, you shouldn't।\n"
        "৪) নরম পরামর্শ: Why don't you …? (Why don't you take a rest?) বা Maybe you should …।\n"
        "৫) ওষুধের নির্দেশে হুকুমের রূপ (imperative): Take one tablet. Don't drink cold water। কর্তা ছাড়া, মূল রূপ দিয়ে শুরু।\n"
        "৬) কতবার: once a day (দিনে একবার), twice a day (দুবার), three times a day (তিনবার)।",
        "1) To give advice use should + base form: You should rest. She should see a doctor. Bangla says '… kora uchit'. No to "
        "after should, and should stays the same after he/she: 'He should to go' or 'He shoulds go' is wrong.\n"
        "2) Negative: shouldn't (= should not) + base form: You shouldn't eat street food.\n"
        "3) Questions: Should I …? What should I do? — answers: Yes, you should. / No, you shouldn't.\n"
        "4) Softer advice: Why don't you …? (Why don't you take a rest?) or Maybe you should ….\n"
        "5) Medicine instructions use the imperative: Take one tablet. Don't drink cold water. No subject; start with the base form.\n"
        "6) How often: once a day, twice a day, three times a day."),
    table=[["advice", "should + base form", "You should rest. He should drink water."],
           ["negative", "shouldn't + base form", "You shouldn't eat street food."],
           ["soft advice", "Why don't you + base form?", "Why don't you see a doctor?"]])
L.phrase("you should · he should", "ইউ শুড · হি শুড", "পরামর্শ: should + মূল রূপ (… করা উচিত); he/she-র পরেও should",
         "advice: should + the base form, the same for every person",
         ("He should see a dentist.", "তার দাঁতের ডাক্তার দেখানো উচিত।", "My advice for him is a visit to a doctor for teeth."))
L.phrase("you shouldn't", "ইউ শুডন্ট", "না-বাচক পরামর্শ: … করা উচিত নয়", "negative advice: should not + base form",
         ("You shouldn't drink cold water with a sore throat.", "গলা ব্যথায় ঠান্ডা পানি পান করা উচিত নয়।",
          "With a painful throat, do not have cold water."))
L.phrase("What should I do?", "হোয়াট শুড আই ডু", "আমার কী করা উচিত?", "Please give me some advice. What is best?",
         ("I can't sleep at night. What should I do?", "রাতে ঘুমাতে পারি না। আমার কী করা উচিত?", "I can't get any sleep at night. What is best for me?"))
L.phrase("once a day · three times a day", "ওয়ান্স আ ডে · থ্রি টাইমস আ ডে", "দিনে একবার · দিনে তিনবার", "how often: one time or three times daily",
         ("Take this tablet once a day, at night.", "এই ট্যাবলেট দিনে একবার, রাতে খাবেন।", "Swallow this tablet one time daily, at night."))
L.gap("grammar", "should বা shouldn't লিখুন।", "Write should or shouldn't.", "You have a fever. You ___ go to school today.", ["shouldn't"],
      "জ্বর হলে স্কুলে যাওয়া উচিত নয়: shouldn't।", "With a fever, school is not a good idea: shouldn't.")
L.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["She should to rest.", "She shoulds rest.", "She should rest."], 2,
      "should + মূল রূপ; to বা -s নয়।", "should + base form; no to, no -s.")
L.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["What I should do?", "What should I do?", "What should I to do?"], 1,
      "প্রশ্ন: What + should + I + মূল রূপ।", "Question: What + should + I + base form.")
L.gap("grammar", "শূন্যস্থানে ঠিক শব্দ লিখুন।", "Fill in the gap.", "Why ___ you see a doctor?", ["don't"],
      "নরম পরামর্শ: Why don't you …?", "Soft advice: Why don't you …?")

# ------------------------------------------------------------------ reading
L = U.lesson(
    "reading", "পড়া: ডেঙ্গু থেকে নিরাপদ থাকুন", "Reading: stay safe from dengue",
    text=("STAY SAFE FROM DENGUE\nDengue is common in Bangladesh in the rainy season, from June to October. Mosquitoes carry "
          "it, and they usually bite in the early morning and in the evening.\nWhat should you do?\n- Don't keep water in old "
          "pots, tyres or flower pots. Mosquitoes grow in clean, still water.\n- Sleep under a mosquito net, also in the day.\n"
          "- Wear long sleeves and long trousers.\nWhen should you see a doctor?\nYou should see a doctor at once if you have a "
          "high fever, a bad headache, pain behind the eyes or red spots on the skin. Drink a lot of water, juice and saline. "
          "You shouldn't take painkillers without a doctor's advice.",
          "ডেঙ্গু থেকে নিরাপদ থাকুন\nবাংলাদেশে বর্ষাকালে, জুন থেকে অক্টোবর, ডেঙ্গু বেশি হয়। মশা এটা ছড়ায়, আর সাধারণত ভোরে ও সন্ধ্যায় কামড়ায়।\n"
          "কী করবেন?\n- পুরোনো পাত্র, টায়ার বা ফুলের টবে পানি জমতে দেবেন না। পরিষ্কার, জমা পানিতে মশা জন্মায়।\n- মশারির নিচে ঘুমান, দিনেও।\n"
          "- লম্বা হাতার জামা আর লম্বা প্যান্ট পরুন।\nকখন ডাক্তার দেখাবেন?\nঅনেক জ্বর, খুব মাথাব্যথা, চোখের পেছনে ব্যথা বা চামড়ায় লাল দাগ হলে "
          "সাথে সাথে ডাক্তার দেখান। প্রচুর পানি, জুস আর স্যালাইন খান। ডাক্তারের পরামর্শ ছাড়া ব্যথার ওষুধ খাবেন না।",
          "Dengue comes with the rainy season (June to October). Do not keep still water, sleep under a mosquito net and wear long "
          "clothes. See a doctor at once for a high fever, a bad headache, eye pain or red spots; drink lots of fluids and take no "
          "painkillers without advice."))
L.noun("mosquito net", "মসকিটো নেট", "মশারি", "a thin cloth over a bed that stops mosquitoes",
       ("Please sleep under a mosquito net.", "দয়া করে মশারির নিচে ঘুমান।", "Please use the thin cloth over the bed at night."),
       plural="mosquito nets")
L.noun("skin", "স্কিন", "চামড়া, ত্বক", "the outside of the body",
       ("The sun is bad for your skin.", "রোদ ত্বকের জন্য খারাপ।", "Strong sun hurts the outside of your body."), plural="-")
L.phrase("at once", "অ্যাট ওয়ান্স", "সাথে সাথে, এখনই", "immediately, now",
         ("You have a high fever. See a doctor at once.", "আপনার অনেক জ্বর। সাথে সাথে ডাক্তার দেখান।",
          "Your temperature is high. Visit a doctor now."))
L.noun("saline", "স্যালাইন", "স্যালাইন (খাবার স্যালাইন)", "water with salt and sugar that you drink when you are ill",
       ("Drink saline when you have a stomach ache.", "পেটব্যথা হলে স্যালাইন খান।", "Have salt and sugar water when your stomach hurts."),
       plural="-")
L.tf("reading", "মশা সাধারণত দুপুরে কামড়ায়।", "Mosquitoes usually bite at midday.", False,
     "they usually bite in the early morning and in the evening — ভোরে ও সন্ধ্যায়।", "they usually bite in the early morning and in the evening.")
L.mcq("reading", "মশা কোথায় জন্মায়?", "Where do mosquitoes grow?", ["in clean, still water", "in hot sand", "in dry clothes"], 0,
      "Mosquitoes grow in clean, still water।", "Mosquitoes grow in clean, still water.")
L.tf("reading", "ডাক্তারের পরামর্শ ছাড়া ব্যথার ওষুধ খাওয়া উচিত নয়।", "You shouldn't take painkillers without a doctor's advice.", True,
     "লেখায় আছে: You shouldn't take painkillers without a doctor's advice।", "The text says so.")

# ------------------------------------------------------------------ listening
L = U.lesson(
    "listening", "শোনা: ডাক্তারের চেম্বারে", "Listening: at the doctor's",
    script=[
        ("A", "Good morning. What's the matter?", "শুভ সকাল। কী সমস্যা?", "Good morning. What is wrong?"),
        ("B", "I don't feel well, doctor. I have a sore throat and a high temperature.", "শরীরটা ভালো না, ডাক্তার সাহেব। গলা ব্যথা আর অনেক জ্বর।",
         "I am ill, doctor. My throat is painful and my body is very hot."),
        ("A", "How long have you had the fever?", "কত দিন ধরে জ্বর?", "From when is your body hot?"),
        ("B", "Since Sunday. And I feel dizzy.", "রবিবার থেকে। আর মাথা ঘোরে।", "From Sunday. Also everything turns round."),
        ("A", "OK. Take one tablet three times a day, after meals. You should drink a lot of water and rest.",
         "ঠিক আছে। দিনে তিনবার খাওয়ার পরে একটা করে ট্যাবলেট খাবেন। প্রচুর পানি পান করুন আর বিশ্রাম নিন।",
         "Fine. Swallow a tablet after each of your three meals. Have lots of water and relax."),
        ("B", "Should I go to work tomorrow?", "আগামীকাল কি কাজে যাব?", "Is my job OK for tomorrow?"),
        ("A", "No, you shouldn't. Stay at home for three days. If the fever is still high, come back on Thursday.",
         "না, যাবেন না। তিন দিন বাসায় থাকুন। জ্বর তখনো বেশি থাকলে বৃহস্পতিবার আবার আসবেন।",
         "No. Be at home for three days. If your temperature is still high, see me again on Thursday."),
    ])
L.adj("sore", "সোর", "ব্যথাযুক্ত, টনটনে", "painful, often because of an illness",
      ("I have a sore throat and a cough.", "আমার গলা ব্যথা আর কাশি।", "My throat is painful and I cough."))
L.phrase("How long have you had …?", "হাউ লং হ্যাভ ইউ হ্যাড", "কত দিন ধরে … আছে?", "From what time have you had this problem?",
         ("How long have you had the cough?", "কত দিন ধরে কাশি?", "From what time have you had this cough?"))
L.phrase("Stay at home.", "স্টে অ্যাট হোম", "বাসায় থাকুন।", "Remain in your house.",
         ("You have a fever. Stay at home.", "আপনার জ্বর। বাসায় থাকুন।", "Your temperature is high. Remain in your house."))
L.listen("শুনুন: রোগীর কী কী সমস্যা?", "Listen: what are the patient's problems?",
         "I don't feel well, doctor. I have a sore throat and a high temperature.",
         ["a sore throat and a fever", "a toothache and a cough", "a stomach ache"], 0,
         "a sore throat and a high temperature — গলা ব্যথা ও জ্বর।", "a sore throat and a high temperature.")
L.listen("শুনুন: কতবার ট্যাবলেট খেতে হবে?", "Listen: how often should the patient take the tablet?",
         "OK. Take one tablet three times a day, after meals. You should drink a lot of water and rest.",
         ["once a day", "twice a day", "three times a day"], 2, "three times a day — দিনে তিনবার।", "three times a day.")
L.listen("শুনুন: রোগী কত দিন বাসায় থাকবে?", "Listen: how many days should the patient stay at home?",
         "No, you shouldn't. Stay at home for three days. If the fever is still high, come back on Thursday.",
         ["one day", "three days", "a week"], 1, "Stay at home for three days — তিন দিন।", "Stay at home for three days.")

# ------------------------------------------------------------------ writing
L = U.lesson(
    "writing", "লেখা: অসুস্থ বন্ধুকে পরামর্শের মেসেজ", "Writing: a message with advice for a sick friend",
    task=("আপনার বন্ধুর জ্বর আর গলা ব্যথা। তাকে একটা মেসেজ লিখুন (প্রায় ৫০ শব্দ): দুঃখ প্রকাশ করুন, should দিয়ে দুটো পরামর্শ, "
          "shouldn't দিয়ে একটা পরামর্শ, ডাক্তার দেখানোর কথা (Why don't you …?), আর শেষে শুভকামনা।",
          "Your friend has a fever and a sore throat. Write a message (about 50 words): say you are sorry, give two pieces of advice "
          "with should, one with shouldn't, suggest a doctor (Why don't you …?), and finish with good wishes."),
    min_words=50,
    checks=[(["sorry"], "দুঃখ প্রকাশ", "You said sorry"),
            (["you should"], "should দিয়ে পরামর্শ", "Advice with should"),
            (["shouldn't", "should not"], "shouldn't দিয়ে পরামর্শ", "Advice with shouldn't"),
            (["why don't you", "see a doctor", "go to the doctor"], "ডাক্তারের পরামর্শ", "You suggested a doctor"),
            (["get well soon", "feel better", "take care"], "শুভকামনা", "Good wishes")],
    model=("Hi Tasnim, I'm sorry you are sick! You should stay in bed and rest. You should drink a lot of warm water and "
           "lemon tea. You shouldn't eat cold or spicy food. If the fever is still high tomorrow, why don't you see a doctor? "
           "I can come with you. Get well soon! Anika",
           "হাই তাসনিম, তুমি অসুস্থ শুনে খারাপ লাগছে! তোমার বিছানায় থেকে বিশ্রাম নেওয়া উচিত। প্রচুর গরম পানি আর লেবু-চা খাওয়া উচিত। "
           "ঠান্ডা বা ঝাল খাবার খাওয়া উচিত নয়। আগামীকালও জ্বর বেশি থাকলে ডাক্তার দেখাচ্ছ না কেন? আমি তোমার সাথে যেতে পারি। "
           "তাড়াতাড়ি সুস্থ হয়ে ওঠো! আনিকা",
           "Anika tells sick Tasnim to rest, drink warm water and lemon tea, avoid cold and spicy food, and see a doctor if the "
           "fever stays; she offers to go with her and wishes her well."))
L.sentence("You should stay in bed and rest.", "ইউ শুড স্টে ইন বেড অ্যান্ড রেস্ট", "তোমার বিছানায় থেকে বিশ্রাম নেওয়া উচিত।",
           "My advice is to lie down and relax.",
           ("You have a fever, so you should stay in bed and rest.", "তোমার জ্বর, তাই বিছানায় থেকে বিশ্রাম নেওয়া উচিত।",
            "Your temperature is high, so my advice is to lie down and relax."))
L.sentence("I can come with you to the doctor.", "আই ক্যান কাম উইথ ইউ টু দ্য ডক্টর", "আমি তোমার সাথে ডাক্তারের কাছে যেতে পারি।",
           "It is OK for me to go to the doctor together with you.",
           ("If you want, I can come with you to the doctor.", "চাইলে আমি তোমার সাথে ডাক্তারের কাছে যেতে পারি।",
            "If you like, it is OK for me to go to the doctor together with you."))

# ------------------------------------------------------------------ speaking
L = U.lesson(
    "speaking", "বলা: ডাক্তারকে সমস্যা বলা", "Speaking: telling the doctor the problem",
    task=("জোরে বলুন (আপনি রোগী): শরীরের কোথায় ব্যথা বলুন, কবে থেকে (since …), আর কী কী লক্ষণ (জ্বর, মাথা ঘোরা, কাশি); "
          "তারপর ডাক্তারকে দুটো প্রশ্ন করুন: Should I …? আর How often should I take the medicine?",
          "Say aloud (you are the patient): say where it hurts, since when (since …) and your symptoms (fever, dizzy, cough); "
          "then ask the doctor two questions: Should I …? and How often should I take the medicine?"),
    checks=[(["hurts", "pain", "ache", "sore"], "কোথায় ব্যথা বলেছেন", "You said where it hurts"),
            (["since", "days", "yesterday", "last night"], "কবে থেকে বলেছেন", "You said since when"),
            (["fever", "temperature", "dizzy", "cough", "headache"], "লক্ষণ বলেছেন", "You named symptoms"),
            (["should i"], "Should I …? প্রশ্ন", "A Should I …? question"),
            (["how often", "how many"], "ওষুধ কতবার জিজ্ঞেস করেছেন", "You asked how often")],
    model=("Good morning, doctor. My stomach hurts here, on the right. I've had the pain since yesterday. I also have a fever "
           "and I feel dizzy. Should I stop eating rice? How often should I take the medicine?",
           "শুভ সকাল, ডাক্তার সাহেব। আমার পেটে এখানে ব্যথা, ডান দিকে। গতকাল থেকে ব্যথা। আমার জ্বরও আছে আর মাথা ঘোরে। আমি কি ভাত খাওয়া বন্ধ রাখব? "
           "ওষুধটা কতবার খাব?",
           "The patient says the stomach hurts on the right since yesterday, with a fever and dizziness, and asks about rice and "
           "how often to take the medicine."))
L.phrase("How often should I take it?", "হাউ অফেন শুড আই টেক ইট", "এটা কতবার খাব?", "How many times a day is this medicine for?",
         ("Thank you, doctor. How often should I take it?", "ধন্যবাদ, ডাক্তার সাহেব। এটা কতবার খাব?",
          "Thanks, doctor. How many times a day is this medicine for?"))
L.sentence("My stomach hurts on the right.", "মাই স্টমাক হার্টস অন দ্য রাইট", "আমার পেটের ডান দিকে ব্যথা।",
           "There is pain inside me on the right side.",
           ("Doctor, my stomach hurts on the right.", "ডাক্তার সাহেব, আমার পেটের ডান দিকে ব্যথা।", "Doctor, there is pain inside me on the right side."))

# ------------------------------------------------------------------ unit test
T = U.test
T.mcq("vocab", "'throat' মানে কী?", "What does 'throat' mean?", ["গলা / the inside of the neck", "পেট / the stomach", "কান / the ear"], 0,
      "throat = গলা।", "throat = the inside of the neck.")
T.mcq("vocab", "ডাক্তারের লেখা ওষুধের কাগজকে বলে …", "The doctor's paper that says which medicine to take is a …",
      ["receipt", "prescription", "ticket"], 1, "prescription = প্রেসক্রিপশন।", "prescription.")
T.mcq("vocab", "'twice a day' মানে কী?", "What does 'twice a day' mean?", ["দিনে একবার / once a day", "দিনে দুবার / two times a day",
      "দিনে তিনবার / three times a day"], 1, "twice = দুবার।", "twice = two times.")
T.gap("grammar", "should বা shouldn't লিখুন।", "Write should or shouldn't.", "You have a toothache. You ___ see a dentist.", ["should"],
      "দাঁতব্যথায় দাঁতের ডাক্তার দেখানো উচিত: should।", "With a toothache, see a dentist: should.")
T.gap("grammar", "শূন্যস্থানে ঠিক শব্দ লিখুন।", "Fill in the gap.", "He should ___ more water. (drink)", ["drink"],
      "should + মূল রূপ।", "should + base form.")
T.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["You should to rest.", "You should rest.", "You should resting."], 1,
      "should + rest।", "should + rest.")
T.mcq("grammar", "কোনটা ঠিক পরামর্শ?", "Which is good advice?", ["You shouldn't wash your hands.", "You should eat a lot of sugar.",
      "You shouldn't keep still water at home."], 2, "জমা পানিতে মশা জন্মায়।", "Mosquitoes grow in still water.")
T.listen("শুনুন: তার কোথায় ব্যথা?", "Listen: where does it hurt?", "I fell off my bicycle and now my arm hurts.",
         ["his leg", "his arm", "his back"], 1, "my arm hurts — হাতে।", "my arm hurts.")
T.listen("শুনুন: ডাক্তার কী পরামর্শ দিলেন?", "Listen: what does the doctor advise?", "You shouldn't eat spicy food for a week.",
         ["eat more fruit", "no spicy food", "walk every day"], 1, "You shouldn't eat spicy food — ঝাল খাবার নয়।", "You shouldn't eat spicy food.")
T.listen("শুনুন: কবে থেকে জ্বর?", "Listen: since when has she had a fever?", "I've had a fever since Tuesday night.",
         ["since Tuesday", "since Thursday", "since Sunday"], 0, "since Tuesday night — মঙ্গলবার রাত থেকে।", "since Tuesday night.")
T.tf("reading", "পড়ুন: 'Take 1 tablet twice a day after meals. Do not take with milk.' — ওষুধটা দুধের সাথে খাওয়া যাবে।",
     "Read: 'Take 1 tablet twice a day after meals. Do not take with milk.' — You can take it with milk.", False,
     "Do not take with milk — দুধের সাথে নয়।", "Do not take with milk.")
T.mcq("reading", "পড়ুন: 'Clinic open 9 am to 5 pm. Closed on Friday.' — ক্লিনিক কবে বন্ধ?",
      "Read: 'Clinic open 9 am to 5 pm. Closed on Friday.' — When is the clinic closed?", ["on Friday", "on Saturday", "at 9 am"], 0,
      "Closed on Friday — শুক্রবার বন্ধ।", "Closed on Friday.")
T.type("writing", "ইংরেজিতে লিখুন: 'আপনার বিশ্রাম নেওয়া উচিত।'", "Write in English: 'My advice is to relax.' (start with You should)",
       ["You should rest.", "You should rest", "You should relax."], "You should + rest।", "You should + rest.")
T.order("writing", "শব্দ সাজিয়ে প্রশ্ন বানান।", "Put the words in order to make a question.",
        ["What", "should", "I", "do?"], "প্রশ্নবোধক শব্দ + should + I + মূল রূপ।", "Question word + should + I + base form.")

if __name__ == "__main__":
    U.save()
