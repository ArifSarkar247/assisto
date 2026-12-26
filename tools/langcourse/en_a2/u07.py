from enlib import Unit

U = Unit(7, "আবহাওয়ার পূর্বাভাস, প্রকৃতি ও ভবিষ্যৎ", "Weather forecasts, nature and the future",
         "রেডিও-টিভির সহজ আবহাওয়ার পূর্বাভাস ও ঘূর্ণিঝড়ের সতর্কবার্তা বুঝতে পারবেন; will / won't দিয়ে ভবিষ্যতের অনুমান বলতে পারবেন; "
         "সাথে সাথে নেওয়া সিদ্ধান্ত, সাহায্যের প্রস্তাব ও প্রতিশ্রুতি দিতে পারবেন (I'll …, Shall I …?); প্রকৃতি ও পরিবেশ নিয়ে সহজ কথা বলতে পারবেন।",
         "Understand a simple weather forecast and a cyclone warning on radio or TV; make predictions with will / won't; make quick "
         "decisions, offers and promises (I'll …, Shall I …?); talk simply about nature and the environment.")

# ------------------------------------------------------------------ vocab 1: weather and warnings
L = U.lesson("vocab", "শব্দ: পূর্বাভাস, ঝড় ও বন্যা", "Words: forecasts, storms and floods",
             intro=("বাংলাদেশে আবহাওয়ার খবর খুব জরুরি: ঘূর্ণিঝড়, বন্যা, শৈত্যপ্রবাহ। A1-এর hot, rainy, windy-র পরে এবার পূর্বাভাসের শব্দ।",
                    "Weather news matters a lot in Bangladesh: cyclones, floods, cold waves. After hot, rainy and windy at A1, here are "
                    "the words of a forecast."))
L.noun("forecast", "ফোরকাস্ট", "পূর্বাভাস", "what experts say the weather will be",
       ("The forecast says it will rain tomorrow.", "পূর্বাভাস বলছে আগামীকাল বৃষ্টি হবে।", "The weather news says there will be rain the day after today."),
       plural="forecasts")
L.noun("cyclone", "সাইক্লোন", "ঘূর্ণিঝড়", "a very strong storm with wind that goes round and round",
       ("A cyclone hit the coast last year.", "গত বছর উপকূলে একটা ঘূর্ণিঝড় আঘাত হেনেছিল।", "A very strong storm came to the coast last year."),
       plural="cyclones")
L.noun("coast", "কোস্ট", "উপকূল, সমুদ্রতীর", "the land next to the sea",
       ("Many people live on the coast.", "অনেক মানুষ উপকূলে থাকেন।", "Lots of people have homes by the sea."), plural="coasts")
L.noun("flood", "ফ্লাড", "বন্যা", "a lot of water that covers land that is usually dry",
       ("There was a flood in Sylhet in June.", "জুনে সিলেটে বন্যা হয়েছিল।", "In June water covered the land in Sylhet."), plural="floods")
L.noun("warning", "ওয়ার্নিং", "সতর্কবার্তা", "a message that says something bad may happen",
       ("Listen to the cyclone warning on the radio.", "রেডিওতে ঘূর্ণিঝড়ের সতর্কবার্তা শুনুন।", "Hear the storm message on the radio."),
       plural="warnings")
L.noun("shelter", "শেল্টার", "আশ্রয়কেন্দ্র", "a safe building where people go in a storm",
       ("We went to the cyclone shelter at night.", "আমরা রাতে ঘূর্ণিঝড় আশ্রয়কেন্দ্রে গিয়েছিলাম।",
        "We walked to the safe building for storms at night."), plural="shelters")
L.noun("radio", "রেডিও", "রেডিও", "a machine you listen to for news and music",
       ("My grandfather listens to the radio every morning.", "দাদা প্রতিদিন সকালে রেডিও শোনেন।",
        "Each morning my grandfather hears the news on his machine."), plural="radios")
L.noun("umbrella", "আমব্রেলা", "ছাতা", "a thing you hold over your head in the rain",
       ("Take an umbrella. It's cloudy.", "ছাতা নিয়ে যাও। মেঘলা।", "Carry something for the rain. There are clouds."), plural="umbrellas")
L.adj("wet", "ওয়েট", "ভেজা", "covered with water",
      ("My shirt is wet from the rain.", "বৃষ্টিতে আমার শার্ট ভিজে গেছে।", "The rain made my shirt full of water."))
L.adj("dry", "ড্রাই", "শুকনো", "with little water; the opposite of wet",
      ("Winter is cool and dry.", "শীতকাল ঠান্ডা আর শুকনো।", "The cold season is cool, with little rain."))
L.adj("foggy", "ফগি", "কুয়াশাচ্ছন্ন", "with thick cloud near the ground, so it is hard to see far",
      ("It's foggy in the morning in winter.", "শীতে সকালে কুয়াশা থাকে।", "Winter mornings have thick cloud near the ground."))
L.noun("power cut", "পাওয়ার কাট", "বিদ্যুৎ চলে যাওয়া (লোডশেডিং)", "a time when the electricity stops",
       ("There was a power cut in the storm.", "ঝড়ের সময় বিদ্যুৎ চলে গিয়েছিল।", "The electricity stopped during the storm."),
       plural="power cuts")
L.noun("thunder", "থান্ডার", "বজ্রপাতের শব্দ, মেঘের গর্জন", "the loud noise in the sky during a storm",
       ("The thunder woke up the baby.", "মেঘের গর্জনে বাচ্চাটা জেগে উঠেছিল।", "The loud noise of the storm made the baby wake."), plural="-")

# ------------------------------------------------------------------ vocab 2: nature and the environment
L = U.lesson("vocab", "শব্দ: প্রকৃতি ও পরিবেশ", "Words: nature and the environment",
             intro=("প্রকৃতি ও পরিবেশ নিয়ে কথা বলতে: tree, forest, air, plastic, rubbish। ঢাকার বায়ুদূষণ ও প্লাস্টিক নিয়ে সহজ বাক্য বলতে পারবেন।",
                    "To talk about nature and the environment: tree, forest, air, plastic, rubbish. You can say simple sentences about "
                    "air pollution and plastic in Dhaka."))
L.noun("tree", "ট্রি", "গাছ", "a tall plant with a wooden trunk and leaves",
       ("There is a big mango tree in our village.", "আমাদের গ্রামে একটা বড় আমগাছ আছে।", "Our village has a tall mango plant."), plural="trees")
L.noun("forest", "ফরেস্ট", "বন, জঙ্গল", "a large area with a lot of trees",
       ("Tigers live in the forest.", "বাঘ বনে থাকে।", "Tigers have their home among many trees."), plural="forests")
L.noun("tiger", "টাইগার", "বাঘ", "a big wild cat with orange and black lines",
       ("A tiger is a big, strong animal.", "বাঘ একটা বড়, শক্তিশালী প্রাণী।", "This striped wild cat is large and powerful."),
       plural="tigers")
L.noun("air", "এয়ার", "বাতাস, বায়ু", "what we breathe",
       ("The air in Dhaka is very dirty in winter.", "শীতে ঢাকার বাতাস খুব দূষিত।", "In the cold season what we breathe in Dhaka is unclean."),
       plural="-")
L.noun("pollution", "পলিউশন", "দূষণ", "dirt and smoke that make air, water or land bad",
       ("Pollution makes the air in Dhaka dirty.", "দূষণ ঢাকার বাতাস নোংরা করে।", "Smoke and dirt make what we breathe in Dhaka unclean."),
       plural="-")
L.noun("plastic", "প্লাস্টিক", "প্লাস্টিক", "a light material made from oil, used for bags and bottles",
       ("Plastic bags are bad for rivers.", "প্লাস্টিকের ব্যাগ নদীর জন্য খারাপ।", "Bags made from oil hurt rivers."), plural="-")
L.noun("rubbish", "রাবিশ", "ময়লা, আবর্জনা", "old things you put in the bin",
       ("Put your rubbish in the bin.", "ময়লা ডাস্টবিনে ফেলুন।", "Throw away your waste in the bin."), plural="-")
L.verb("put", "পুট", "রাখা, বসানো", "to move something to a place",
       ("I put the keys on the table.", "আমি চাবিগুলো টেবিলের ওপর রাখলাম।", "I left the keys on the table."),
       s3="puts", ing="putting", past="put")
L.noun("bin", "বিন", "ময়লার ঝুড়ি, ডাস্টবিন", "a box for rubbish",
       ("The bin is next to the door.", "ময়লার ঝুড়িটা দরজার পাশে।", "The box for waste is close to the door."), plural="bins")
L.verb("plant", "প্ল্যান্ট", "(গাছ) লাগানো", "to put a young tree or a seed in the ground",
       ("Our school planted fifty trees.", "আমাদের স্কুল পঞ্চাশটা গাছ লাগিয়েছিল।", "Our school put fifty young trees in the ground."),
       s3="plants", ing="planting", past="planted")
L.verb("protect", "প্রটেক্ট", "রক্ষা করা", "to keep safe from danger",
       ("We must protect our rivers.", "আমাদের নদীগুলো রক্ষা করতেই হবে।", "We must keep our rivers safe."),
       s3="protects", ing="protecting", past="protected")
L.verb("throw away", "থ্রো অ্যাওয়ে", "ফেলে দেওয়া", "to put something in the rubbish",
       ("Don't throw away plastic in the river.", "নদীতে প্লাস্টিক ফেলবেন না।", "Never put plastic in the river."),
       s3="throws away", ing="throwing away", past="threw away", forms=["threw", "thrown"])
L.noun("island", "আইল্যান্ড", "দ্বীপ", "land with water all around it",
       ("There is a small island in the river.", "নদীতে একটা ছোট দ্বীপ আছে।", "In the river there is a little piece of land with water around it."),
       plural="islands")
L.noun("sky", "স্কাই", "আকাশ", "the space above the earth where you see the sun and clouds",
       ("The sky is cloudy. It will rain soon.", "আকাশ মেঘলা। শিগগির বৃষ্টি হবে।", "The space above us is full of clouds. Rain will come in a short time."),
       plural="skies")

# ------------------------------------------------------------------ phrases
L = U.lesson("phrases", "বাক্যাংশ: পূর্বাভাস, সিদ্ধান্ত ও প্রস্তাব", "Phrases: forecasts, decisions and offers")
L.phrase("It will rain tomorrow.", "ইট উইল রেইন টুমরো", "আগামীকাল বৃষ্টি হবে।", "There is going to be rain the day after today.",
         ("The forecast says it will rain tomorrow.", "পূর্বাভাস বলছে আগামীকাল বৃষ্টি হবে।", "The weather news says there is going to be rain the day after today."))
L.phrase("I think it will be hot.", "আই থিংক ইট উইল বি হট", "আমার মনে হয় গরম পড়বে।", "My guess is high temperatures.",
         ("I think it will be hot in April.", "আমার মনে হয় এপ্রিলে গরম পড়বে।", "My guess is high temperatures in April."))
L.phrase("It won't be cold.", "ইট ওন্ট বি কোল্ড", "ঠান্ডা পড়বে না।", "The temperature will not be low.",
         ("Don't take a jacket. It won't be cold.", "জ্যাকেট নিয়ো না। ঠান্ডা পড়বে না।", "Leave the jacket. The temperature will not be low."))
L.phrase("I'll take an umbrella.", "আইল টেক অ্যান আমব্রেলা", "আমি ছাতা নিয়ে যাই (এইমাত্র ঠিক করলাম)।", "I decide now to carry something for the rain.",
         ("It's cloudy. I'll take an umbrella.", "মেঘলা। আমি ছাতা নিয়ে যাই।", "There are clouds. I decide now to carry something for the rain."))
L.phrase("Shall I close the window?", "শ্যাল আই ক্লোজ দ্য উইন্ডো", "জানালাটা বন্ধ করে দেব?", "Do you want me to shut the window?",
         ("It's very windy. Shall I close the window?", "খুব বাতাস। জানালাটা বন্ধ করে দেব?", "The wind is strong. Do you want me to shut the window?"))
L.phrase("I'll help you.", "আইল হেল্প ইউ", "আমি তোমাকে সাহায্য করব।", "I offer to give you a hand.",
         ("Your bag is heavy. I'll help you.", "তোমার ব্যাগ ভারী। আমি সাহায্য করছি।", "Your bag weighs a lot. I offer to give you a hand."))
L.phrase("I promise.", "আই প্রমিস", "কথা দিচ্ছি।", "You can be sure I will do it.",
         ("I'll call you every day. I promise.", "আমি প্রতিদিন তোমাকে ফোন করব। কথা দিচ্ছি।", "I'll phone you daily. You can be sure of it."))
L.phrase("probably", "প্রোবাবলি", "সম্ভবত", "very possibly; I think so",
         ("The flight will probably be late.", "ফ্লাইট সম্ভবত দেরি করবে।", "I think the plane will arrive after the planned time."))

# ------------------------------------------------------------------ sentences
L = U.lesson("sentences", "বাক্য: আবহাওয়া ও ভবিষ্যৎ", "Sentences: the weather and the future")
L.sentence("A cyclone will hit the coast tonight.", "আ সাইক্লোন উইল হিট দ্য কোস্ট টুনাইট", "আজ রাতে একটা ঘূর্ণিঝড় উপকূলে আঘাত হানবে।",
           "A very strong storm is going to reach the land by the sea this evening.",
           ("The radio says a cyclone will hit the coast tonight.", "রেডিও বলছে আজ রাতে একটা ঘূর্ণিঝড় উপকূলে আঘাত হানবে।",
            "The radio news says a very strong storm is going to reach the land by the sea this evening."))
L.sentence("The rain will stop in the afternoon.", "দ্য রেইন উইল স্টপ ইন দ্য আফটারনুন", "বিকেলে বৃষ্টি থামবে।",
           "After lunch the weather is going to be dry.",
           ("The forecast says the rain will stop in the afternoon.", "পূর্বাভাস বলছে বিকেলে বৃষ্টি থামবে।",
            "The weather news says that after lunch the weather is going to be dry."))
L.sentence("It will be foggy in the north.", "ইট উইল বি ফগি ইন দ্য নর্থ", "উত্তরাঞ্চলে কুয়াশা থাকবে।",
           "There is going to be thick cloud near the ground at the top of the country.",
           ("Tomorrow it will be foggy in the north.", "আগামীকাল উত্তরাঞ্চলে কুয়াশা থাকবে।",
            "Tomorrow there is going to be thick cloud near the ground at the top of the country."))
L.sentence("People won't go fishing tomorrow.", "পিপল ওন্ট গো ফিশিং টুমরো", "আগামীকাল মানুষ মাছ ধরতে যাবে না।",
           "Nobody is going to catch fish on the day after today.",
           ("Because of the storm, people won't go fishing tomorrow.", "ঝড়ের কারণে আগামীকাল মানুষ মাছ ধরতে যাবে না।",
            "Because of the storm, nobody is going to catch fish on the day after today."))
L.sentence("In ten years Dhaka will have more metro lines.", "ইন টেন ইয়ার্স ঢাকা উইল হ্যাভ মোর মেট্রো লাইনস",
           "দশ বছরে ঢাকায় আরও মেট্রো লাইন হবে।", "Ten years from now there are going to be more metro routes in Dhaka.",
           ("I think in ten years Dhaka will have more metro lines.", "আমার মনে হয় দশ বছরে ঢাকায় আরও মেট্রো লাইন হবে।",
            "My guess: ten years from now there are going to be more metro routes in Dhaka."))
L.sentence("Shall I carry your bag?", "শ্যাল আই ক্যারি ইওর ব্যাগ", "তোমার ব্যাগটা বয়ে দেব?", "Do you want me to take your bag for you?",
           ("It looks heavy. Shall I carry your bag?", "ভারী মনে হচ্ছে। তোমার ব্যাগটা বয়ে দেব?",
            "It seems to weigh a lot. Do you want me to take your bag for you?"))

# ------------------------------------------------------------------ grammar
L = U.lesson(
    "grammar", "ব্যাকরণ: will / won't — অনুমান, সিদ্ধান্ত, প্রস্তাব", "Grammar: will / won't — predictions, decisions, offers",
    explain=(
        "১) ভবিষ্যতের অনুমান: will + মূল রূপ। It will rain. Prices will go up। সব কর্তার সাথে will একই, পরে to বা -s নেই।\n"
        "২) না-বাচক: won't (= will not): It won't be cold। ছোট রূপ: I'll, you'll, she'll, it'll, we'll, they'll।\n"
        "৩) কথা বলার মুহূর্তে নেওয়া সিদ্ধান্ত: It's raining — I'll take an umbrella। (আগে থেকে ঠিক করা হলে going to, ইউনিট ৪)।\n"
        "৪) সাহায্যের প্রস্তাব ও প্রতিশ্রুতি: I'll help you. I'll call you tonight, I promise। প্রশ্নে প্রস্তাব: Shall I …? (Shall I open the window?)\n"
        "৫) অনুমান নরম করতে: I think … will …, … will probably …, I don't think … will …।\n"
        "৬) সাধারণ ভুল: 'It will rains' (ঠিক: It will rain), 'I will to go' (ঠিক: I will go), 'I will going' (ঠিক: I will go), "
        "'Tomorrow will rain' (ঠিক: It will rain tomorrow — ইংরেজিতে কর্তা it লাগবে)।",
        "1) Predictions about the future: will + base form. It will rain. Prices will go up. will is the same for every subject; no "
        "to and no -s after it.\n"
        "2) Negative: won't (= will not): It won't be cold. Short forms: I'll, you'll, she'll, it'll, we'll, they'll.\n"
        "3) Decisions made at the moment of speaking: It's raining — I'll take an umbrella. (Plans made before use going to, unit 4.)\n"
        "4) Offers and promises: I'll help you. I'll call you tonight, I promise. An offer as a question: Shall I …? (Shall I open "
        "the window?)\n"
        "5) Softer predictions: I think … will …, … will probably …, I don't think … will ….\n"
        "6) Common mistakes: 'It will rains' (right: It will rain), 'I will to go' (right: I will go), 'I will going' (right: I will "
        "go), 'Tomorrow will rain' (right: It will rain tomorrow — English needs the subject it)."),
    table=[["prediction", "will / won't + base form", "It will rain. It won't be cold."],
           ["quick decision", "I'll + base form", "It's raining. I'll take an umbrella."],
           ["offer", "I'll … · Shall I …?", "I'll help you. Shall I close the window?"]])
L.phrase("it will · it won't", "ইট উইল · ইট ওন্ট", "হবে · হবে না (অনুমান); will + মূল রূপ", "a prediction: will or will not + base form",
         ("It will be sunny, but it won't be hot.", "রোদ থাকবে, কিন্তু গরম পড়বে না।", "There is going to be sun, but the temperature will not be high."))
L.phrase("I'll · she'll · they'll", "আইল · শিল · দেইল", "will-এর ছোট রূপ: I will = I'll", "short forms of will",
         ("She'll be here at six.", "সে ছয়টায় এখানে আসবে।", "She is going to arrive here at six."))
L.phrase("Shall I …?", "শ্যাল আই", "আমি কি … করে দেব? (প্রস্তাব)", "an offer: do you want me to …?",
         ("Shall I call a doctor?", "আমি কি ডাক্তার ডাকব?", "Do you want me to phone a doctor?"))
L.phrase("I don't think it will …", "আই ডোন্ট থিংক ইট উইল", "আমার মনে হয় না … হবে", "my guess is that it will not …",
         ("I don't think it will rain today.", "আমার মনে হয় না আজ বৃষ্টি হবে।", "My guess is that there will not be rain today."))
L.gap("grammar", "শূন্যস্থানে ঠিক শব্দ লিখুন।", "Fill in the gap.", "It will ___ tomorrow. (rain)", ["rain"],
      "will + মূল রূপ, -s নয়।", "will + base form, no -s.")
L.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["Tomorrow will be rain.", "It will rain tomorrow.", "It will rains tomorrow."], 1,
      "কর্তা it + will + মূল রূপ।", "Subject it + will + base form.")
L.mcq("grammar", "এইমাত্র সিদ্ধান্ত — কোনটা ঠিক?", "A decision now — which is correct?", ["The phone is ringing. I'll answer it.",
      "The phone is ringing. I answer it tomorrow.", "The phone is ringing. I'm going to answered it."], 0,
      "কথা বলার মুহূর্তের সিদ্ধান্ত: I'll।", "A decision at the moment of speaking: I'll.")
L.gap("grammar", "শূন্যস্থানে ঠিক শব্দ লিখুন।", "Fill in the gap.", "___ I open the window? It's hot.", ["Shall"],
      "প্রস্তাব: Shall I …?", "An offer: Shall I …?")

# ------------------------------------------------------------------ reading
L = U.lesson(
    "reading", "পড়া: ঘূর্ণিঝড়ের সতর্কবার্তা", "Reading: a cyclone warning",
    text=("CYCLONE WARNING — Wednesday, 6 pm\nA strong cyclone is moving towards the coast of Bangladesh. It will probably hit "
          "the coast near Khulna and Barishal early on Thursday morning. The wind will be very strong, and there will be heavy "
          "rain and high water in the rivers.\nWhat should people do?\n- Listen to the radio or watch the TV news every hour.\n"
          "- Keep water, dry food, medicine, a torch and your phone charger in one bag.\n- When the warning signal goes up, go "
          "to the nearest cyclone shelter. Take old people, children and animals with you.\n- Fishing boats must come back to "
          "the coast today. They won't be safe at sea.\nThe cyclone will lose power over land on Thursday night. Schools on the "
          "coast will be closed on Thursday and Friday.",
          "ঘূর্ণিঝড়ের সতর্কবার্তা — বুধবার, সন্ধ্যা ৬টা\nএকটা শক্তিশালী ঘূর্ণিঝড় বাংলাদেশের উপকূলের দিকে আসছে। সম্ভবত বৃহস্পতিবার ভোরে খুলনা ও "
          "বরিশালের কাছে উপকূলে আঘাত হানবে। খুব জোরে বাতাস বইবে, ভারী বৃষ্টি হবে আর নদীতে পানি অনেক বাড়বে।\nমানুষের কী করা উচিত?\n"
          "- প্রতি ঘণ্টায় রেডিও শুনুন বা টিভির খবর দেখুন।\n- পানি, শুকনো খাবার, ওষুধ, টর্চ আর ফোনের চার্জার এক ব্যাগে রাখুন।\n"
          "- বিপদ সংকেত উঠলে সবচেয়ে কাছের আশ্রয়কেন্দ্রে যান। বয়স্ক মানুষ, শিশু ও পশুদের সাথে নিন।\n- মাছ ধরার নৌকাগুলোকে আজই উপকূলে ফিরতে হবে। "
          "সমুদ্রে তারা নিরাপদ থাকবে না।\nবৃহস্পতিবার রাতে স্থলভাগে ঘূর্ণিঝড়ের শক্তি কমে যাবে। উপকূলের স্কুলগুলো বৃহস্পতিবার ও শুক্রবার বন্ধ থাকবে।",
          "A strong cyclone will probably hit the coast near Khulna and Barishal early on Thursday, with strong wind, heavy rain and "
          "high rivers. Listen to the news, keep an emergency bag, go to the nearest shelter when the signal goes up, and bring "
          "boats back today. Coastal schools close on Thursday and Friday."))
L.adj("heavy rain", "হেভি রেইন", "ভারী বৃষ্টি", "a lot of rain in a short time",
      ("There will be heavy rain on Thursday.", "বৃহস্পতিবার ভারী বৃষ্টি হবে।", "A lot of rain is going to fall on Thursday."))
L.noun("torch", "টর্চ", "টর্চলাইট", "a small light that you carry, with batteries",
       ("Have a torch near your bed.", "বিছানার কাছে একটা টর্চ রাখুন।", "Put a small light with batteries close to your bed."), plural="torches")
L.adj("nearest", "নিয়ারেস্ট", "সবচেয়ে কাছের", "the closest of all",
      ("Where is the nearest pharmacy?", "সবচেয়ে কাছের ফার্মেসি কোথায়?", "Which pharmacy is the closest?"))
L.noun("signal", "সিগন্যাল", "সংকেত", "a sign or a light that gives a message",
       ("The storm signal is number seven today.", "আজ সাত নম্বর বিপদ সংকেত।", "The storm sign shows number seven today."), plural="signals")
L.tf("reading", "ঘূর্ণিঝড় সম্ভবত বুধবার রাতে আঘাত হানবে।", "The cyclone will probably hit on Wednesday night.", False,
     "early on Thursday morning — বৃহস্পতিবার ভোরে।", "early on Thursday morning.")
L.mcq("reading", "বিপদ সংকেত উঠলে মানুষ কী করবে?", "What should people do when the signal goes up?",
      ["go fishing", "go to the nearest cyclone shelter", "go to school"], 1,
      "go to the nearest cyclone shelter — সবচেয়ে কাছের আশ্রয়কেন্দ্রে।", "go to the nearest cyclone shelter.")
L.tf("reading", "উপকূলের স্কুল শুক্রবারও বন্ধ থাকবে।", "Schools on the coast will be closed on Friday too.", True,
     "closed on Thursday and Friday — দুই দিনই বন্ধ।", "closed on Thursday and Friday.")

# ------------------------------------------------------------------ listening
L = U.lesson(
    "listening", "শোনা: রেডিওর আবহাওয়ার খবর", "Listening: the weather on the radio",
    script=[
        ("A", "Good morning. Here is the weather for Saturday.", "শুভ সকাল। এবার শনিবারের আবহাওয়া।", "Good morning. This is the weather news for Saturday."),
        ("A", "In Dhaka it will be cloudy in the morning, and it will probably rain in the afternoon.",
         "ঢাকায় সকালে মেঘলা থাকবে, আর বিকেলে সম্ভবত বৃষ্টি হবে।", "Dhaka: clouds early, and very possibly rain after lunch."),
        ("A", "The top temperature will be thirty-two degrees.", "সর্বোচ্চ তাপমাত্রা হবে বত্রিশ ডিগ্রি।", "The highest temperature is going to be 32 degrees."),
        ("A", "In the north it will be foggy until ten o'clock, so drivers should be careful.",
         "উত্তরাঞ্চলে দশটা পর্যন্ত কুয়াশা থাকবে, তাই চালকদের সাবধান থাকা উচিত।", "In the north there is going to be fog until ten, so drivers must take care."),
        ("A", "In Chattogram and Cox's Bazar it will be windy, but there won't be a storm.",
         "চট্টগ্রাম ও কক্সবাজারে বাতাস থাকবে, তবে ঝড় হবে না।", "Chattogram and Cox's Bazar: strong wind, but there will not be a storm."),
        ("A", "On Sunday the weather will be dry and sunny everywhere.", "রবিবার সবখানে আবহাওয়া শুকনো আর রোদেলা থাকবে।",
         "On Sunday all parts of the country are going to have dry, bright weather."),
    ])
L.adj("careful", "কেয়ারফুল", "সাবধান, সতর্ক", "thinking about danger and doing things slowly and well",
      ("Be careful on the wet road.", "ভেজা রাস্তায় সাবধানে চলুন।", "Take care on the road when it is full of water."))
L.word("adv", "everywhere", "এভরিহোয়্যার", "সবখানে, সব জায়গায়", "in all places",
       ("After the rain there was water everywhere.", "বৃষ্টির পরে সবখানে পানি ছিল।", "After the rain all places had water."))
L.phrase("thirty-two degrees", "থার্টি-টু ডিগ্রিজ", "বত্রিশ ডিগ্রি (৩২°)", "a temperature of 32",
         ("Today it is thirty-two degrees in Dhaka.", "আজ ঢাকায় বত্রিশ ডিগ্রি।", "Today the temperature in Dhaka is 32."))
L.listen("শুনুন: শনিবার বিকেলে ঢাকায় কী হবে?", "Listen: what will happen in Dhaka on Saturday afternoon?",
         "In Dhaka it will be cloudy in the morning, and it will probably rain in the afternoon.",
         ["It will be sunny.", "It will probably rain.", "It will be foggy."], 1, "it will probably rain in the afternoon।",
         "it will probably rain in the afternoon.")
L.listen("শুনুন: সর্বোচ্চ তাপমাত্রা কত?", "Listen: what will the top temperature be?", "The top temperature will be thirty-two degrees.",
         ["22 degrees", "32 degrees", "30 degrees"], 1, "thirty-two degrees = ৩২ ডিগ্রি।", "thirty-two degrees = 32.")
L.listen("শুনুন: কক্সবাজারে কি ঝড় হবে?", "Listen: will there be a storm in Cox's Bazar?",
         "In Chattogram and Cox's Bazar it will be windy, but there won't be a storm.",
         ["Yes, there will.", "No, there won't.", "Maybe on Sunday."], 1, "there won't be a storm — ঝড় হবে না।", "there won't be a storm.")

# ------------------------------------------------------------------ writing
L = U.lesson(
    "writing", "লেখা: আবহাওয়ার জন্য পরিকল্পনা বদল", "Writing: changing plans because of the weather",
    task=("আগামীকাল আপনার বন্ধুর সাথে বেড়াতে যাওয়ার কথা, কিন্তু পূর্বাভাসে ঝড়বৃষ্টি। বন্ধুকে একটা মেসেজ লিখুন (প্রায় ৫০ শব্দ): পূর্বাভাসে "
          "কী বলছে (will/won't), পরিকল্পনা বদলানোর প্রস্তাব, অন্য একটা দিন বা কাজের প্রস্তাব (Shall we …?), আর একটা প্রতিশ্রুতি বা "
          "সাহায্যের প্রস্তাব (I'll …)।",
          "You and a friend planned a trip tomorrow, but the forecast says storms and rain. Write a message (about 50 words): what the "
          "forecast says (will/won't), suggest changing the plan, suggest another day or activity (Shall we …?), and make a promise or "
          "an offer (I'll …)."),
    min_words=50,
    checks=[(["forecast", "radio", "news"], "পূর্বাভাসের কথা", "You mentioned the forecast"),
            (["will rain", "will be", "won't be", "will probably"], "will/won't দিয়ে অনুমান", "A prediction with will/won't"),
            (["shall we", "let's", "why don't we"], "নতুন প্রস্তাব", "You suggested something new"),
            (["i'll", "i will"], "প্রতিশ্রুতি বা প্রস্তাব (I'll …)", "A promise or an offer (I'll …)"),
            (["tomorrow", "sunday", "saturday", "next week", "friday"], "দিনের কথা", "You named a day")],
    model=("Hi Mukta, the forecast says it will rain all day tomorrow, and there will be a strong wind. The river won't be safe for "
           "a boat trip. Shall we go on Sunday instead? It will be dry and sunny then. Tomorrow we can watch a film at my place. "
           "I'll make tea and pakora, I promise! Liton",
           "হাই মুক্তা, পূর্বাভাস বলছে আগামীকাল সারা দিন বৃষ্টি হবে, আর জোরে বাতাস বইবে। নৌকা ভ্রমণের জন্য নদী নিরাপদ থাকবে না। বরং রবিবার যাই? "
           "তখন শুকনো আর রোদেলা থাকবে। আগামীকাল আমার বাসায় একটা সিনেমা দেখতে পারি। আমি চা আর পাকোড়া বানাব, কথা দিচ্ছি! লিটন",
           "Liton tells Mukta that rain and strong wind make tomorrow's boat trip unsafe, suggests Sunday when it will be dry, and "
           "offers a film, tea and pakora at his place tomorrow."))
L.phrase("Shall we go on Sunday instead?", "শ্যাল উই গো অন সানডে ইনস্টেড", "বরং রবিবার যাই?", "What about Sunday as a new day for the trip?",
         ("It will rain tomorrow. Shall we go on Sunday instead?", "আগামীকাল বৃষ্টি হবে। বরং রবিবার যাই?",
          "There is going to be rain tomorrow. What about Sunday as a new day for the trip?"))
L.sentence("The river won't be safe for a boat.", "দ্য রিভার ওন্ট বি সেফ ফর আ বোট", "নৌকার জন্য নদী নিরাপদ থাকবে না।",
           "A boat trip on the river will not be free from danger.",
           ("Because of the storm, the river won't be safe for a boat.", "ঝড়ের কারণে নৌকার জন্য নদী নিরাপদ থাকবে না।",
            "Because of the storm, a boat trip on the river will not be free from danger."))

# ------------------------------------------------------------------ speaking
L = U.lesson(
    "speaking", "বলা: দশ বছর পরে আমার জীবন", "Speaking: my life in ten years",
    task=("জোরে বলুন: দশ বছর পরে আপনার জীবন ও শহর কেমন হবে তার চারটা অনুমান (will / won't), একটা অনুমান I think দিয়ে, একটা "
          "probably দিয়ে; তারপর পাশের মানুষকে একটা সাহায্যের প্রস্তাব দিন (Shall I …? / I'll …)।",
          "Say aloud: four predictions about your life and your city in ten years (will / won't), one with I think and one with "
          "probably; then make an offer of help to the person next to you (Shall I …? / I'll …)."),
    checks=[(["in ten years", "in 10 years", "in the future"], "ভবিষ্যতের সময় বলেছেন", "You named the future time"),
            (["will "], "will দিয়ে অনুমান", "A prediction with will"),
            (["won't", "will not"], "won't দিয়ে অনুমান", "A prediction with won't"),
            (["i think", "probably"], "I think / probably", "I think / probably"),
            (["shall i", "i'll help", "i'll carry", "i'll open", "i'll get"], "সাহায্যের প্রস্তাব", "An offer of help")],
    model=("In ten years I will have a good job in a bank. I think I will live in Chattogram. I won't live with my parents, but "
           "I will visit them every week. Dhaka will probably have more metro lines. Shall I open the window for you? It's hot.",
           "দশ বছর পরে আমার একটা ব্যাংকে ভালো চাকরি থাকবে। আমার মনে হয় আমি চট্টগ্রামে থাকব। মা-বাবার সাথে থাকব না, কিন্তু প্রতি সপ্তাহে তাঁদের "
           "দেখতে যাব। ঢাকায় সম্ভবত আরও মেট্রো লাইন হবে। আপনার জন্য জানালাটা খুলে দেব? গরম লাগছে।",
           "The speaker predicts a bank job, life in Chattogram, weekly visits to the parents and more metro lines in Dhaka, then "
           "offers to open the window."))
L.sentence("In ten years I will have a good job.", "ইন টেন ইয়ার্স আই উইল হ্যাভ আ গুড জব", "দশ বছর পরে আমার একটা ভালো চাকরি থাকবে।",
           "Ten years from now my work is going to be good.",
           ("I hope in ten years I will have a good job.", "আশা করি দশ বছর পরে আমার একটা ভালো চাকরি থাকবে।",
            "I want my work to be good ten years from now."))
L.sentence("Shall I open the window for you?", "শ্যাল আই ওপেন দ্য উইন্ডো ফর ইউ", "আপনার জন্য জানালাটা খুলে দেব?",
           "Do you want me to make the window open for you?",
           ("It's hot in here. Shall I open the window for you?", "এখানে গরম। আপনার জন্য জানালাটা খুলে দেব?",
            "It is hot in this room. Do you want me to make the window open for you?"))

# ------------------------------------------------------------------ unit test
T = U.test
T.mcq("vocab", "'forecast' মানে কী?", "What does 'forecast' mean?", ["পূর্বাভাস / what the weather will be", "বন্যা / a flood",
      "আশ্রয়কেন্দ্র / a shelter"], 0, "forecast = পূর্বাভাস।", "forecast = what the weather will be.")
T.mcq("vocab", "ঘূর্ণিঝড়ের সময় মানুষ যে নিরাপদ ভবনে যায় …", "The safe building people go to in a cyclone is a …",
      ["shelter", "forest", "coast"], 0, "shelter = আশ্রয়কেন্দ্র।", "shelter = a safe building.")
T.mcq("vocab", "'rubbish' কোথায় ফেলবেন?", "Where do you put 'rubbish'?", ["in the river", "in the bin", "on the road"], 1,
      "rubbish → bin (ডাস্টবিন)।", "rubbish → the bin.")
T.gap("grammar", "শূন্যস্থানে ঠিক শব্দ লিখুন।", "Fill in the gap.", "I think it ___ be very hot tomorrow.", ["will"],
      "অনুমান: will + be।", "Prediction: will + be.")
T.gap("grammar", "শূন্যস্থানে ঠিক শব্দ লিখুন।", "Fill in the gap.", "Don't worry, it ___ rain today. (negative)", ["won't", "will not"],
      "না-বাচক অনুমান: won't।", "Negative prediction: won't.")
T.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["She will comes tomorrow.", "She will come tomorrow.", "She will to come tomorrow."], 1,
      "will + মূল রূপ।", "will + base form.")
T.mcq("grammar", "প্রস্তাব — কোনটা ঠিক?", "An offer — which is correct?", ["Shall I help you?", "Will I helping you?", "Shall I to help you?"], 0,
      "প্রস্তাব: Shall I + মূল রূপ?", "An offer: Shall I + base form?")
T.listen("শুনুন: আগামীকাল আবহাওয়া কেমন হবে?", "Listen: what will the weather be like tomorrow?", "Tomorrow it will be cold and foggy in the morning.",
         ["hot and sunny", "cold and foggy", "wet and windy"], 1, "cold and foggy — ঠান্ডা আর কুয়াশা।", "cold and foggy.")
T.listen("শুনুন: লোকটা কী করবে বলে ঠিক করল?", "Listen: what does the man decide to do?", "It's raining again. OK, I'll take a rickshaw.",
         ["walk", "take a rickshaw", "take the metro"], 1, "I'll take a rickshaw — রিকশা নেবে।", "I'll take a rickshaw.")
T.listen("শুনুন: মেয়েটা কী প্রস্তাব দিল?", "Listen: what does the girl offer?", "You look tired. Shall I make you a cup of tea?",
         ["to make tea", "to call a doctor", "to open the window"], 0, "Shall I make you a cup of tea? — চা বানিয়ে দেবে।",
         "Shall I make you a cup of tea?")
T.tf("reading", "পড়ুন: 'Flood warning: water in the Jamuna will go up by 30 cm tonight.' — আজ রাতে যমুনার পানি বাড়বে।",
     "Read: 'Flood warning: water in the Jamuna will go up by 30 cm tonight.' — The water in the Jamuna will go up tonight.", True,
     "will go up — বাড়বে।", "will go up.")
T.mcq("reading", "পড়ুন: 'Sunday: dry and sunny. Monday: heavy rain.' — কবে ছাতা লাগবে?",
      "Read: 'Sunday: dry and sunny. Monday: heavy rain.' — When will you need an umbrella?", ["on Sunday", "on Monday", "on both days"], 1,
      "Monday: heavy rain — সোমবার ভারী বৃষ্টি।", "Monday: heavy rain.")
T.type("writing", "ইংরেজিতে লিখুন: 'আগামীকাল বৃষ্টি হবে।'", "Write in English: 'There is going to be rain the day after today.' (use will)",
       ["It will rain tomorrow.", "It will rain tomorrow", "Tomorrow it will rain."], "It will rain tomorrow — কর্তা it লাগবে।",
       "It will rain tomorrow — English needs it.")
T.order("writing", "শব্দ সাজিয়ে প্রশ্ন বানান।", "Put the words in order to make a question.",
        ["Shall", "I", "close", "the", "window?"], "Shall + I + মূল রূপ + বাকিটা?", "Shall + I + base form + the rest?")

if __name__ == "__main__":
    U.save()
