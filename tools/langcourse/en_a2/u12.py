from enlib import Unit

U = Unit(12, "মানুষ, অনুভূতি ও গল্প বলা", "People, feelings and telling stories",
         "কোনো মানুষের চেহারা ও স্বভাব বর্ণনা করতে পারবেন; নিজের ও অন্যের অনুভূতির কথা বলতে পারবেন; একটা ছোট ঘটনা বা গল্প বলতে ও লিখতে "
         "পারবেন — কী চলছিল (past continuous) আর হঠাৎ কী ঘটল (past simple), when, while, suddenly, because, so দিয়ে জুড়ে।",
         "Describe what a person looks like and what they are like; talk about your own and other people's feelings; tell and write a "
         "short story — what was happening (past continuous) and what suddenly happened (past simple), joined with when, while, "
         "suddenly, because and so.")

# ------------------------------------------------------------------ vocab 1: appearance and character
L = U.lesson("vocab", "শব্দ: চেহারা ও স্বভাব", "Words: appearance and character",
             intro=("চেহারা (দেখতে কেমন): tall, slim, curly hair, a beard। স্বভাব (মানুষটা কেমন): honest, hard-working, funny। প্রশ্ন দুটো আলাদা: "
                    "What does he look like? (দেখতে কেমন?) — What is he like? (মানুষ হিসেবে কেমন?)",
                    "Appearance (how someone looks): tall, slim, curly hair, a beard. Character (what someone is like): honest, hard-working, "
                    "funny. Two different questions: What does he look like? — What is he like?"))
L.adj("strong", "স্ট্রং", "শক্তিশালী, শক্ত", "having a lot of power in the body",
      ("My uncle is very strong. He can carry fifty kilos.", "আমার চাচা খুব শক্তিশালী। তিনি পঞ্চাশ কেজি বইতে পারেন।",
       "My uncle has a lot of power. He can carry 50 kilos."))
L.adj("slim", "স্লিম", "ছিপছিপে, পাতলা (সুন্দর অর্থে)", "thin in a nice, healthy way",
      ("My sister is tall and slim.", "আমার বোন লম্বা আর ছিপছিপে।", "My sister is tall and thin in a healthy way."))
L.adj("curly", "কার্লি", "কোঁকড়া (চুল)", "with lots of curves",
      ("The baby has curly black hair.", "বাচ্চাটার কোঁকড়া কালো চুল।", "The baby's black hair has lots of curves."))
L.noun("beard", "বিয়ার্ড", "দাড়ি", "hair that grows on a man's face",
       ("My grandfather has a long white beard.", "আমার দাদার লম্বা সাদা দাড়ি।", "My grandfather has long white hair on his face."), plural="beards")
L.noun("glasses", "গ্লাসেস", "চশমা", "two pieces of glass in a frame that help you see",
       ("She wears glasses for reading.", "সে পড়ার সময় চশমা পরে।", "She puts on her reading lenses to read."), plural="-")
L.adj("hard-working", "হার্ড-ওয়ার্কিং", "পরিশ্রমী", "always working a lot and doing your best",
      ("Garment workers are very hard-working.", "পোশাক শ্রমিকেরা খুব পরিশ্রমী।", "Garment workers do a lot of work every day."))
L.adj("honest", "অনেস্ট", "সৎ", "always telling the truth",
      ("He is an honest man. He never tells lies.", "তিনি একজন সৎ মানুষ। কখনো মিথ্যা বলেন না।", "He never says what is false."),
      forms=["lies", "truth"])
L.adj("lazy", "লেজি", "অলস", "wanting to rest instead of working",
      ("My cousin is lazy. He sleeps until noon.", "আমার কাজিন অলস। দুপুর পর্যন্ত ঘুমায়।", "My cousin hates work. He stays in bed until midday."),
      forms=["noon"])
L.adj("shy", "শাই", "লাজুক", "a little afraid to talk to new people",
      ("Our new classmate is shy.", "আমাদের নতুন সহপাঠী লাজুক।", "Our new classmate is quiet with new people."))
L.adj("funny", "ফানি", "মজার, হাসির", "making people laugh",
      ("My grandfather tells funny stories.", "দাদা মজার গল্প বলেন।", "My grandfather's tales make us laugh."), forms=["stories", "story", "laugh"])
L.adj("polite", "পোলাইট", "ভদ্র, বিনয়ী", "speaking and acting in a kind, correct way",
      ("The children are very polite. They always say thank you.", "বাচ্চারা খুব ভদ্র। সবসময় ধন্যবাদ বলে।",
       "The children speak kindly. They always say thank you."))
L.adj("helpful", "হেল্পফুল", "সাহায্যকারী, উপকারী", "happy to help other people",
      ("Our neighbour is very helpful.", "আমাদের প্রতিবেশী খুব সাহায্যকারী।", "The man next door likes to help us."))
L.phrase("What does he look like?", "হোয়াট ডাজ হি লুক লাইক", "তিনি দেখতে কেমন?", "a question about how a person looks: tall, short, hair?",
         ("Your new teacher? What does he look like?", "তোমার নতুন শিক্ষক? তিনি দেখতে কেমন?", "Your new teacher? How does he look?"),
         forms=["look", "looks"])

# ------------------------------------------------------------------ vocab 2: feelings and story words
L = U.lesson("vocab", "শব্দ: অনুভূতি ও গল্পের শব্দ", "Words: feelings and story words",
             intro=("গল্প বলতে অনুভূতি আর ঘটনার শব্দ লাগে: worried (চিন্তিত), surprised (অবাক), suddenly (হঠাৎ), happen (ঘটা)।",
                    "To tell a story you need feelings and event words: worried, surprised, suddenly, happen."))
L.adj("angry", "অ্যাংগ্রি", "রাগান্বিত, রাগ", "feeling strongly that something is bad or unfair",
      ("My father was angry because I came home late.", "দেরি করে বাসায় আসায় বাবা রাগ করেছিলেন।", "My father was upset with me for coming home late."),
      forms=["upset"])
L.adj("worried", "ওয়ারিড", "চিন্তিত", "thinking that something bad may happen",
      ("My mother was worried when I didn't call.", "আমি ফোন না করায় মা চিন্তিত ছিলেন।", "My mother thought something bad happened when I didn't call."))
L.adj("surprised", "সারপ্রাইজড", "অবাক", "feeling that something is unexpected",
      ("I was surprised to see my old friend.", "পুরোনো বন্ধুকে দেখে আমি অবাক হয়েছিলাম।", "Seeing my old friend was a big surprise for me."),
      forms=["surprise"])
L.adj("proud", "প্রাউড", "গর্বিত", "happy about something good that you or your family did",
      ("My parents are proud of me.", "আমার মা-বাবা আমাকে নিয়ে গর্বিত।", "My mother and father are very happy with what I have done."))
L.adj("nervous", "নার্ভাস", "ঘাবড়ানো, নার্ভাস", "a little afraid before something important",
      ("I was nervous before my interview.", "ইন্টারভিউয়ের আগে আমি ঘাবড়ে গিয়েছিলাম।", "Before my interview I felt a little afraid."))
L.adj("lonely", "লোনলি", "একা, নিঃসঙ্গ", "sad because you are alone",
      ("My grandmother feels lonely in the village.", "গ্রামে আমার নানির একা লাগে।", "My grandmother is sad and alone in the village."), forms=["alone"])
L.word("adv", "suddenly", "সাডেনলি", "হঠাৎ", "quickly and by surprise",
       ("Suddenly the lights went out.", "হঠাৎ বাতিগুলো নিভে গেল।", "All at once the lights stopped."), forms=["out"])
L.word("conj", "while", "হোয়াইল", "যখন … চলছিল, ততক্ষণে", "during the time that",
       ("While I was cooking, the phone rang.", "আমি যখন রান্না করছিলাম, তখন ফোন বাজল।", "During my cooking, the phone made a sound."),
       forms=["rang", "ring"])
L.word("pron", "everyone", "এভরিওয়ান", "সবাই", "all the people",
       ("Everyone in my family likes fish.", "আমার পরিবারের সবাই মাছ পছন্দ করে।", "All the people in my family enjoy fish."))
L.verb("happen", "হ্যাপেন", "ঘটা", "to take place, often without a plan",
       ("What happened? Are you OK?", "কী হয়েছে? তুমি ঠিক আছ?", "What took place? Are you fine?"),
       s3="happens", ing="happening", past="happened")
L.noun("accident", "অ্যাক্সিডেন্ট", "দুর্ঘটনা", "something bad that happens by chance, like a crash",
       ("There was an accident on the highway.", "মহাসড়কে একটা দুর্ঘটনা ঘটেছিল।", "Two cars hit each other on the big road."),
       plural="accidents", forms=["highway"])
L.verb("fall", "ফল", "পড়ে যাওয়া", "to go down to the ground by accident",
       ("He fell off his bicycle in the rain.", "বৃষ্টিতে সে সাইকেল থেকে পড়ে গিয়েছিল।", "He went down to the ground from his bicycle in the rain."),
       s3="falls", ing="falling", past="fell", forms=["fallen", "off"])
L.verb("laugh", "লাফ", "হাসা", "to make a happy sound when something is funny",
       ("Everyone laughed at his joke.", "তার কৌতুকে সবাই হেসেছিল।", "His funny story made everyone happy and loud."),
       s3="laughs", ing="laughing", past="laughed", forms=["joke"])
L.verb("cry", "ক্রাই", "কাঁদা", "to have tears in your eyes because you are sad or hurt",
       ("The baby cried all night.", "বাচ্চাটা সারা রাত কেঁদেছিল।", "The baby had tears the whole night."),
       s3="cries", ing="crying", past="cried")

# ------------------------------------------------------------------ phrases
L = U.lesson("phrases", "বাক্যাংশ: মানুষ, অনুভূতি ও গল্পের মোড়", "Phrases: people, feelings and story turns")
L.phrase("What's your new teacher like?", "হোয়াটস ইওর নিউ টিচার লাইক", "তোমার নতুন শিক্ষক মানুষ হিসেবে কেমন?",
         "a question about a person's character: kind, funny, strict?",
         ("I haven't met him. What's your new teacher like?", "তাঁর সাথে আমার পরিচয় হয়নি। তোমার নতুন শিক্ষক মানুষ হিসেবে কেমন?",
          "I don't know him. Is your new teacher kind, funny or strict?"))
L.phrase("He has short black hair.", "হি হ্যাজ শর্ট ব্ল্যাক হেয়ার", "তার ছোট কালো চুল।", "His hair is black and cut close to the head.",
         ("My brother is tall and he has short black hair.", "আমার ভাই লম্বা, তার ছোট কালো চুল।", "My brother is tall; his hair is black and cut close to the head."))
L.phrase("She looks like her mother.", "শি লুকস লাইক হার মাদার", "সে দেখতে তার মায়ের মতো।", "Her face is very similar to her mother's.",
         ("Everyone says she looks like her mother.", "সবাই বলে সে দেখতে তার মায়ের মতো।", "Everyone says her face is very similar to her mother's."),
         forms=["similar"])
L.phrase("I was so worried!", "আই ওয়াজ সো ওয়ারিড", "আমি খুব চিন্তায় ছিলাম!", "I felt very afraid that something bad had happened!",
         ("Where were you? I was so worried!", "কোথায় ছিলে? আমি খুব চিন্তায় ছিলাম!", "Where were you? I felt very afraid for you!"))
L.phrase("I couldn't believe it!", "আই কুডন্ট বিলিভ ইট", "আমি বিশ্বাসই করতে পারছিলাম না!", "I could not think it was true!",
         ("He gave back my phone. I couldn't believe it!", "সে আমার ফোন ফেরত দিল। আমি বিশ্বাসই করতে পারছিলাম না!",
          "He returned my phone. It was too surprising; I could not believe it!"), forms=["believe"])
L.phrase("One day …", "ওয়ান ডে", "একদিন … (গল্পের শুরুতে)", "on a day in the past; a way to start a story",
         ("One day my mother found a lost child.", "একদিন আমার মা একটা হারিয়ে যাওয়া শিশুকে খুঁজে পেলেন।", "On a day in the past my mother found a child who was lost."))
L.phrase("because · so", "বিকজ · সো", "কারণ (কারণ বলতে) · তাই (ফল বলতে)", "words for a reason and a result",
         ("I was late because it was raining, so I took a rickshaw.", "বৃষ্টি হচ্ছিল বলে আমার দেরি হয়েছিল, তাই রিকশা নিলাম।",
          "Rain made me late, and for that reason I got a rickshaw."))
L.phrase("I'm proud of you!", "আইম প্রাউড অফ ইউ", "তোমাকে নিয়ে আমি গর্বিত!", "What you did makes me very happy!",
         ("You passed the exam! I'm proud of you!", "তুমি পরীক্ষায় পাস করেছ! তোমাকে নিয়ে আমি গর্বিত!", "You passed the exam! What you did makes me very happy!"))

# ------------------------------------------------------------------ sentences
L = U.lesson("sentences", "বাক্য: কী চলছিল, কী ঘটল", "Sentences: what was happening and what happened")
L.sentence("I was walking home when it started to rain.", "আই ওয়াজ ওয়াকিং হোম হোয়েন ইট স্টার্টেড টু রেইন",
           "আমি হেঁটে বাসায় ফিরছিলাম, এমন সময় বৃষ্টি শুরু হলো।", "On my way home on foot, the rain began.",
           ("Yesterday I was walking home when it started to rain.", "গতকাল আমি হেঁটে বাসায় ফিরছিলাম, এমন সময় বৃষ্টি শুরু হলো।",
            "Yesterday, on my way home on foot, the rain began."))
L.sentence("They were watching TV when the lights went out.", "দে ওয়্যার ওয়াচিং টিভি হোয়েন দ্য লাইটস ওয়েন্ট আউট",
           "তারা টিভি দেখছিল, এমন সময় বাতি নিভে গেল।", "In the middle of their TV programme, the power stopped.",
           ("They were watching TV when the lights went out. It was a power cut.", "তারা টিভি দেখছিল, এমন সময় বাতি নিভে গেল। বিদ্যুৎ চলে গিয়েছিল।",
            "In the middle of their TV programme, the power stopped. It was a power cut."), forms=["middle"])
L.sentence("While she was cooking, her son came home.", "হোয়াইল শি ওয়াজ কুকিং, হার সান কেইম হোম", "সে যখন রান্না করছিল, তখন তার ছেলে বাসায় এল।",
           "Her son arrived during her time in the kitchen.",
           ("While she was cooking, her son came home from school.", "সে যখন রান্না করছিল, তখন তার ছেলে স্কুল থেকে বাসায় এল।",
            "Her son arrived from school during her time in the kitchen."))
L.sentence("What were you doing at eight o'clock?", "হোয়াট ওয়্যার ইউ ডুয়িং অ্যাট এইট ও'ক্লক", "আটটার সময় তুমি কী করছিলে?",
           "Which activity were you in the middle of at eight?",
           ("I called you. What were you doing at eight o'clock?", "আমি তোমাকে ফোন করেছিলাম। আটটার সময় কী করছিলে?",
            "I phoned you. Which activity were you in the middle of at eight?"))
L.sentence("I wasn't listening, so I didn't hear the news.", "আই ওয়াজন্ট লিসনিং, সো আই ডিডন্ট হিয়ার দ্য নিউজ", "আমি শুনছিলাম না, তাই খবরটা শুনিনি।",
           "My mind was not on it, and for that reason the news did not reach me.",
           ("Sorry, I wasn't listening, so I didn't hear the news.", "দুঃখিত, আমি শুনছিলাম না, তাই খবরটা শুনিনি।",
            "Sorry, my mind was not on it, so the news did not reach me."), forms=["mind"])
L.sentence("My grandmother is the kindest person I know.", "মাই গ্র্যান্ডমাদার ইজ দ্য কাইন্ডেস্ট পার্সন আই নো", "আমার চেনা মানুষদের মধ্যে নানি সবচেয়ে দয়ালু।",
           "Of all the people in my life, my grandmother is the most kind.",
           ("My grandmother is the kindest person I know. She helps everyone.", "আমার চেনা মানুষদের মধ্যে নানি সবচেয়ে দয়ালু। তিনি সবাইকে সাহায্য করেন।",
            "Of all the people in my life, my grandmother is the most kind. She helps everyone."))

# ------------------------------------------------------------------ grammar
L = U.lesson(
    "grammar", "ব্যাকরণ: past continuous — was/were + -ing, when, while", "Grammar: past continuous — was/were + -ing, when, while",
    explain=(
        "১) অতীতের কোনো মুহূর্তে যা চলছিল: was / were + ক্রিয়া-ing। I was cooking. They were watching TV। বাংলায় 'করছিলাম, দেখছিল'।\n"
        "২) চলমান কাজের মাঝে হঠাৎ ঘটনা: চলমান অংশ past continuous, হঠাৎ ঘটনা past simple — I was walking home when it started to rain।\n"
        "৩) while + past continuous: While I was cooking, the phone rang। when সাধারণত ছোট ঘটনার আগে, while লম্বা চলমান কাজের আগে।\n"
        "৪) প্রশ্ন ও না-বাচক: What were you doing? I wasn't listening. Were they sleeping?\n"
        "৫) গল্প জোড়ার শব্দ: first, then, suddenly (হঠাৎ), because (কারণ), so (তাই), in the end (শেষে)।\n"
        "৬) সাধারণ ভুল: 'I was go' (ঠিক: I was going), 'When I was walking, it was starting to rain' (ঠিক: it started to rain), "
        "'They was playing' (ঠিক: They were playing)।",
        "1) What was in progress at a moment in the past: was / were + verb-ing. I was cooking. They were watching TV. Bangla: "
        "'korchhilam, dekhchhilo'.\n"
        "2) A sudden event in the middle of an action: the long action in the past continuous, the sudden event in the past simple — "
        "I was walking home when it started to rain.\n"
        "3) while + past continuous: While I was cooking, the phone rang. when usually comes before the short event, while before the "
        "long action.\n"
        "4) Questions and negatives: What were you doing? I wasn't listening. Were they sleeping?\n"
        "5) Story linkers: first, then, suddenly, because, so, in the end.\n"
        "6) Common mistakes: 'I was go' (right: I was going), 'When I was walking, it was starting to rain' (right: it started to "
        "rain), 'They was playing' (right: They were playing)."),
    table=[["in progress", "was / were + -ing", "I was cooking. They were watching TV."],
           ["interrupted", "past continuous + when + past simple", "I was walking home when it started to rain."],
           ["while", "while + past continuous", "While I was cooking, the phone rang."]])
L.phrase("I was cooking · they were watching", "আই ওয়াজ কুকিং · দে ওয়্যার ওয়াচিং", "চলছিল: was/were + -ing (রান্না করছিলাম, দেখছিল)",
         "in progress in the past: was or were + -ing",
         ("At nine o'clock I was cooking dinner.", "নয়টায় আমি রাতের খাবার রান্না করছিলাম।", "At nine I was in the middle of making dinner."))
L.phrase("… when it started to rain", "হোয়েন ইট স্টার্টেড টু রেইন", "… এমন সময় বৃষ্টি শুরু হলো (হঠাৎ ঘটনা: past simple)",
         "the sudden event, in the past simple",
         ("We were playing cricket when it started to rain.", "আমরা ক্রিকেট খেলছিলাম, এমন সময় বৃষ্টি শুরু হলো।", "In the middle of our cricket game, the rain began."))
L.phrase("While I was …", "হোয়াইল আই ওয়াজ", "আমি যখন … করছিলাম (লম্বা চলমান কাজ)", "during my long action",
         ("While I was sleeping, someone called me.", "আমি যখন ঘুমাচ্ছিলাম, তখন কেউ আমাকে ফোন করেছিল।", "During my sleep, a person phoned me."),
         forms=["someone"])
L.phrase("What were you doing?", "হোয়াট ওয়্যার ইউ ডুয়িং", "তুমি কী করছিলে?", "Which activity were you in the middle of?",
         ("I called at ten. What were you doing?", "আমি দশটায় ফোন করেছিলাম। কী করছিলে?", "I phoned at ten. Which activity were you in the middle of?"))
L.gap("grammar", "was বা were লিখুন।", "Write was or were.", "The children ___ playing in the park.", ["were"],
      "children = they → were।", "children = they → were.")
L.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["I was walk to the bus stop.", "I was walking to the bus stop.", "I were walking to the bus stop."], 1,
      "I + was + -ing।", "I + was + -ing.")
L.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["I was cooking when the phone rang.", "I cooked when the phone was ringing.",
      "I was cooking when the phone was ring."], 0, "চলমান কাজ: was cooking; হঠাৎ ঘটনা: rang।", "Long action: was cooking; sudden event: rang.")
L.gap("grammar", "শূন্যস্থানে ঠিক শব্দ লিখুন।", "Fill in the gap.", "___ I was waiting for the bus, I met Rafi.", ["While"],
      "লম্বা চলমান কাজের আগে While।", "While before the long action.")

# ------------------------------------------------------------------ reading
L = U.lesson(
    "reading", "পড়া: সৎ রিকশাচালক", "Reading: the honest rickshaw puller",
    text=("Last month something surprising happened to me. It was a Friday evening and it was raining hard. I was going home from "
          "work by rickshaw. While we were crossing Farmgate, my phone rang, and I answered it. Then I put the phone on the seat "
          "next to me. When we arrived at my house, I paid the rickshaw puller and ran inside because I was very wet.\n"
          "An hour later I was looking for my phone, but it wasn't in my bag. I was so worried! All my photos and my bKash account "
          "were on it. Suddenly someone knocked on the door. It was the rickshaw puller, Jamal. He was holding my phone. \"You "
          "forgot this on the seat,\" he said. I couldn't believe it! I wanted to give him five hundred taka, but he said no. He "
          "is the most honest man I have ever met.",
          "গত মাসে আমার সাথে একটা অবাক করা ঘটনা ঘটল। সেদিন শুক্রবার সন্ধ্যা, জোরে বৃষ্টি হচ্ছিল। আমি রিকশায় কাজ থেকে বাসায় ফিরছিলাম। আমরা যখন "
          "ফার্মগেট পার হচ্ছিলাম, আমার ফোন বাজল, আমি ধরলাম। তারপর ফোনটা পাশের সিটে রাখলাম। বাসায় পৌঁছে রিকশাচালককে ভাড়া দিয়ে দৌড়ে ভেতরে গেলাম, "
          "কারণ আমি খুব ভিজে গিয়েছিলাম।\nএক ঘণ্টা পরে আমি ফোন খুঁজছিলাম, কিন্তু ব্যাগে ছিল না। আমি খুব চিন্তায় পড়ে গেলাম! আমার সব ছবি আর "
          "বিকাশ অ্যাকাউন্ট ওতে ছিল। হঠাৎ কেউ দরজায় টোকা দিল। রিকশাচালক জামাল। তাঁর হাতে আমার ফোন। \"আপনি এটা সিটে ভুলে রেখে এসেছিলেন,\" "
          "তিনি বললেন। আমি বিশ্বাসই করতে পারছিলাম না! আমি তাঁকে পাঁচশো টাকা দিতে চাইলাম, কিন্তু তিনি নিলেন না। জীবনে যত মানুষ দেখেছি, "
          "তিনি তাঁদের মধ্যে সবচেয়ে সৎ।",
          "On a rainy Friday the writer left their phone on a rickshaw seat after a call. An hour later, while they were looking for it, "
          "the rickshaw puller, Jamal, knocked on the door with the phone and refused a reward. He is the most honest man they have met."))
L.noun("rickshaw puller", "রিকশা পুলার", "রিকশাচালক", "a person whose job is to drive a rickshaw",
       ("The rickshaw puller knew the way to my house.", "রিকশাচালক আমার বাসার পথ চিনতেন।", "The rickshaw driver knew the road to my home."),
       plural="rickshaw pullers")
L.verb("knock", "নক", "টোকা দেওয়া, দরজায় নক করা", "to hit a door with your hand so people inside hear",
       ("Someone knocked on the door at midnight.", "মাঝরাতে কেউ দরজায় টোকা দিয়েছিল।", "At twelve at night a person hit the door with a hand."),
       s3="knocks", ing="knocking", past="knocked", forms=["midnight", "someone"])
L.verb("hold", "হোল্ড", "ধরে রাখা, হাতে নেওয়া", "to have something in your hand",
       ("He was holding an umbrella.", "তাঁর হাতে একটা ছাতা ছিল।", "There was an umbrella in his hand."),
       s3="holds", ing="holding", past="held", forms=["held"])
L.verb("run", "রান", "দৌড়ানো", "to move very fast on your feet",
       ("I ran to the bus stop because I was late.", "দেরি হয়ে যাওয়ায় আমি দৌড়ে বাসস্ট্যান্ডে গিয়েছিলাম।", "I went fast on foot to the bus stop because of the time."),
       s3="runs", ing="running", past="ran", forms=["ran"])
L.tf("reading", "লেখক বৃষ্টির মধ্যে হেঁটে বাসায় ফিরছিলেন।", "The writer was walking home in the rain.", False,
     "I was going home from work by rickshaw — রিকশায়, হেঁটে নয়।", "I was going home from work by rickshaw — not on foot.")
L.mcq("reading", "লেখক ফোনটা কোথায় রেখেছিলেন?", "Where did the writer put the phone?", ["in the bag", "on the seat next to them", "in the house"], 1,
      "I put the phone on the seat next to me।", "I put the phone on the seat next to me.")
L.tf("reading", "জামাল পাঁচশো টাকা নেননি।", "Jamal didn't take the five hundred taka.", True,
     "I wanted to give him five hundred taka, but he said no।", "I wanted to give him five hundred taka, but he said no.")

# ------------------------------------------------------------------ listening
L = U.lesson(
    "listening", "শোনা: অফিসে দেরির কারণ", "Listening: why were you late?",
    script=[
        ("A", "Nabil, you're very late today! What happened?", "নাবিল, আজ তো অনেক দেরি! কী হয়েছিল?", "Nabil, you arrived after the right time today! What took place?"),
        ("B", "I'm so sorry. I was waiting for the bus when I saw an accident.", "খুব দুঃখিত। আমি বাসের জন্য অপেক্ষা করছিলাম, এমন সময় একটা দুর্ঘটনা দেখলাম।",
         "Very sorry. During my wait for the bus, I saw a crash."),
        ("A", "Oh no! Was anyone hurt?", "হায়! কেউ কি আঘাত পেয়েছিল?", "Oh dear! Did someone get hurt?"),
        ("B", "Yes. An old man was crossing the road and a motorbike hit him. He fell and hurt his leg.",
         "জি। একজন বয়স্ক মানুষ রাস্তা পার হচ্ছিলেন, এমন সময় একটা মোটরসাইকেল তাঁকে ধাক্কা দিল। তিনি পড়ে গিয়ে পায়ে ব্যথা পেলেন।",
         "Yes. An old man was on the road when a motorbike hit him. He went down and his leg was hurt."),
        ("A", "That's terrible. What did you do?", "খুব খারাপ। তুমি কী করলে?", "That is very bad. How did you help?"),
        ("B", "I called an ambulance and I stayed with him. He was very nervous, so I talked to him.",
         "আমি অ্যাম্বুলেন্স ডাকলাম আর তাঁর সাথে থাকলাম। তিনি খুব ঘাবড়ে গিয়েছিলেন, তাই তাঁর সাথে কথা বললাম।",
         "I phoned for an ambulance and waited with him. He was afraid, so I talked to him."),
        ("A", "You did the right thing. I'm proud of you.", "তুমি ঠিক কাজই করেছ। তোমাকে নিয়ে আমি গর্বিত।", "That was correct. What you did makes me happy."),
    ])
L.adj("terrible", "টেরিবল", "ভয়াবহ, খুব খারাপ", "very bad",
      ("The traffic was terrible this morning.", "আজ সকালে যানজট ভয়াবহ ছিল।", "The traffic jam was very bad this morning."))
L.noun("ambulance", "অ্যাম্বুলেন্স", "অ্যাম্বুলেন্স", "a car that takes sick or hurt people to hospital",
       ("Call an ambulance, please!", "দয়া করে একটা অ্যাম্বুলেন্স ডাকুন!", "Please phone for the hospital car!"), plural="ambulances")
L.phrase("You did the right thing.", "ইউ ডিড দ্য রাইট থিং", "তুমি ঠিক কাজই করেছ।", "What you did was correct.",
         ("You called the police? You did the right thing.", "তুমি পুলিশ ডেকেছ? ঠিক কাজই করেছ।", "You phoned the police? What you did was correct."),
         forms=["police"])
L.listen("শুনুন: নাবিল কী করছিল যখন দুর্ঘটনা দেখল?", "Listen: what was Nabil doing when he saw the accident?",
         "I'm so sorry. I was waiting for the bus when I saw an accident.", ["He was driving.", "He was waiting for the bus.", "He was eating."], 1,
         "I was waiting for the bus — বাসের জন্য অপেক্ষা করছিল।", "I was waiting for the bus.")
L.listen("শুনুন: বয়স্ক মানুষটার কোথায় ব্যথা লাগল?", "Listen: where did the old man get hurt?",
         "Yes. An old man was crossing the road and a motorbike hit him. He fell and hurt his leg.", ["his arm", "his leg", "his head"], 1,
         "hurt his leg — পায়ে।", "hurt his leg.")
L.listen("শুনুন: নাবিল কী করেছিল?", "Listen: what did Nabil do?",
         "I called an ambulance and I stayed with him. He was very nervous, so I talked to him.",
         ["He went to work.", "He called an ambulance and stayed.", "He called the police and left."], 1,
         "I called an ambulance and I stayed with him।", "I called an ambulance and I stayed with him.")

# ------------------------------------------------------------------ writing
L = U.lesson(
    "writing", "লেখা: একটা ছোট গল্প", "Writing: a short story",
    task=("একটা ছোট গল্প লিখুন (প্রায় ৭০ শব্দ), শিরোনাম: 'একটা অবাক করা দিন'। কখন ও কোথায়, কী চলছিল (was/were + -ing), হঠাৎ কী ঘটল "
          "(suddenly / when + past simple), আপনার অনুভূতি (worried, surprised, happy), আর শেষে কী হলো (in the end)। because বা so অন্তত একবার।",
          "Write a short story (about 70 words) called 'A surprising day': when and where, what was happening (was/were + -ing), what "
          "suddenly happened (suddenly / when + past simple), how you felt (worried, surprised, happy) and what happened in the end "
          "(in the end). Use because or so at least once."),
    min_words=70,
    checks=[(["was ", "were "], "past continuous / was-were", "Past continuous / was-were"),
            (["ing "], "-ing রূপ", "An -ing form"),
            (["suddenly", "when "], "হঠাৎ ঘটনা (suddenly/when)", "A sudden event (suddenly/when)"),
            (["worried", "surprised", "happy", "nervous", "angry", "scared", "proud"], "অনুভূতি", "A feeling"),
            (["in the end", "finally", "because", " so "], "শেষ বা কারণ/ফল", "An ending or because/so")],
    model=("A SURPRISING DAY\nLast winter I was visiting my grandmother in a village near Rangpur. It was a cold, foggy morning. We "
           "were drinking tea on the veranda when suddenly a car stopped in front of the house. I was surprised, because nobody in the "
           "village has a car. It was my uncle from Malaysia! He was coming home after eight years, and he didn't tell anyone. My "
           "grandmother started to cry because she was so happy. In the end we had a big lunch together.",
           "একটা অবাক করা দিন\nগত শীতে আমি রংপুরের কাছে একটা গ্রামে নানির বাসায় বেড়াচ্ছিলাম। সেদিন ঠান্ডা, কুয়াশাঢাকা সকাল। আমরা বারান্দায় চা খাচ্ছিলাম, "
           "এমন সময় হঠাৎ একটা গাড়ি বাসার সামনে থামল। আমি অবাক হলাম, কারণ গ্রামে কারও গাড়ি নেই। মালয়েশিয়া থেকে আমার মামা! আট বছর পর তিনি বাড়ি "
           "ফিরছিলেন, কাউকে কিছু বলেননি। নানি খুশিতে কেঁদে ফেললেন। শেষে আমরা সবাই মিলে বড় করে দুপুরের খাবার খেলাম।",
           "On a foggy winter morning at the grandmother's village, a car suddenly stopped outside: an uncle home from Malaysia after "
           "eight years, without telling anyone. The grandmother cried with joy and they had a big lunch."))
L.sentence("We were drinking tea when a car stopped.", "উই ওয়্যার ড্রিংকিং টি হোয়েন আ কার স্টপড", "আমরা চা খাচ্ছিলাম, এমন সময় একটা গাড়ি থামল।",
           "In the middle of our tea, a car came to a stop.",
           ("We were drinking tea on the veranda when a car stopped.", "আমরা বারান্দায় চা খাচ্ছিলাম, এমন সময় একটা গাড়ি থামল।",
            "In the middle of our tea on the veranda, a car came to a stop."), forms=["veranda"])
L.sentence("My grandmother cried because she was so happy.", "মাই গ্র্যান্ডমাদার ক্রাইড বিকজ শি ওয়াজ সো হ্যাপি", "নানি খুশিতে কেঁদে ফেললেন।",
           "Joy made my grandmother cry.",
           ("When she saw him, my grandmother cried because she was so happy.", "তাঁকে দেখে নানি খুশিতে কেঁদে ফেললেন।",
            "When she saw him, joy made my grandmother cry."), forms=["joy"])

# ------------------------------------------------------------------ speaking
L = U.lesson(
    "speaking", "বলা: যে মানুষটাকে আমি শ্রদ্ধা করি", "Speaking: a person I admire",
    task=("জোরে বলুন: আপনার শ্রদ্ধার একজন মানুষের কথা বলুন — কে (সম্পর্ক), দেখতে কেমন (দুটো কথা), মানুষ হিসেবে কেমন (দুটো বিশেষণ), আর "
          "একটা ছোট ঘটনা যেখানে তিনি কিছু করছিলেন এবং কিছু ঘটল (was … when …), শেষে কেন আপনি গর্বিত বা খুশি (because)।",
          "Say aloud: talk about a person you admire — who (relation), what they look like (two things), what they are like (two "
          "adjectives), and one short event where they were doing something and something happened (was … when …), and why you are "
          "proud or happy (because)."),
    checks=[(["my mother", "my father", "my teacher", "my grandmother", "my grandfather", "my sister", "my brother", "my friend", "my aunt", "my uncle"],
             "কে, তা বলেছেন", "You said who"),
            (["tall", "short", "slim", "hair", "beard", "glasses"], "চেহারা", "Appearance"),
            (["kind", "honest", "hard-working", "funny", "polite", "helpful", "strict", "friendly"], "স্বভাব", "Character"),
            (["was ", "were "], "অতীতের ঘটনা (was … when …)", "A past event (was … when …)"),
            (["because"], "because দিয়ে কারণ", "A reason with because")],
    model=("I want to talk about my mother. She is not very tall and she has long black hair and glasses. She is very kind and "
           "hard-working. One day she was coming home from the market when she saw a lost child. She stayed with him and called the "
           "police. In the end they found his parents. I'm proud of my mother because she always helps people.",
           "আমি আমার মায়ের কথা বলতে চাই। তিনি খুব লম্বা নন, তাঁর লম্বা কালো চুল আর চোখে চশমা। তিনি খুব দয়ালু আর পরিশ্রমী। একদিন তিনি বাজার থেকে "
           "বাসায় ফিরছিলেন, এমন সময় একটা হারিয়ে যাওয়া শিশুকে দেখলেন। তিনি তার সাথে থাকলেন আর পুলিশে ফোন করলেন। শেষে তার মা-বাবাকে পাওয়া গেল। "
           "মাকে নিয়ে আমি গর্বিত, কারণ তিনি সবসময় মানুষকে সাহায্য করেন।",
           "The speaker describes their kind, hard-working mother (long black hair, glasses), who once found a lost child on her way "
           "home from the market and stayed until his parents were found."))
L.sentence("She is very kind and hard-working.", "শি ইজ ভেরি কাইন্ড অ্যান্ড হার্ড-ওয়ার্কিং", "তিনি খুব দয়ালু আর পরিশ্রমী।",
           "She is good to people and always works a lot.",
           ("My mother is very kind and hard-working.", "আমার মা খুব দয়ালু আর পরিশ্রমী।", "My mother is good to people and always works a lot."))
L.sentence("I'm proud of my mother because she helps people.", "আইম প্রাউড অফ মাই মাদার বিকজ শি হেল্পস পিপল",
           "মাকে নিয়ে আমি গর্বিত, কারণ তিনি মানুষকে সাহায্য করেন।", "My mother makes me happy and full of respect because she is good to others.",
           ("I'm proud of my mother because she helps people every day.", "মাকে নিয়ে আমি গর্বিত, কারণ তিনি প্রতিদিন মানুষকে সাহায্য করেন।",
            "My mother makes me happy and full of respect because she is good to others every day."), forms=["respect", "others"])

# ------------------------------------------------------------------ unit test
T = U.test
T.mcq("vocab", "'honest' মানে কী?", "What does 'honest' mean?", ["সৎ / always telling the truth", "অলস / not wanting to work",
      "লাজুক / shy"], 0, "honest = সৎ।", "honest = always telling the truth.")
T.mcq("vocab", "পরীক্ষার আগে একটু ভয় লাগলে আপনি …", "If you feel a little afraid before an exam, you are …", ["proud", "nervous", "lazy"], 1,
      "nervous = ঘাবড়ানো।", "nervous = a little afraid.")
T.mcq("vocab", "'What does she look like?' কী জানতে চায়?", "What does 'What does she look like?' ask about?",
      ["তার চেহারা / her appearance", "তার স্বভাব / her character", "তার চাকরি / her job"], 0,
      "look like = দেখতে কেমন।", "look like = appearance.")
T.gap("grammar", "was বা were লিখুন।", "Write was or were.", "We ___ watching the match when the lights went out.", ["were"],
      "we → were।", "we → were.")
T.gap("grammar", "বন্ধনীর ক্রিয়ার সঠিক রূপ লিখুন: (rain)", "Write the right form: (rain)", "It was ___ when I left the office.", ["raining"],
      "was + -ing: raining।", "was + -ing: raining.")
T.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["They was sleeping.", "They were sleeping.", "They were sleep."], 1,
      "they + were + -ing।", "they + were + -ing.")
T.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["While I cooked, the phone was ring.", "While I was cooking, the phone rang.",
      "While I was cook, the phone rang."], 1, "While + was cooking; হঠাৎ ঘটনা rang।", "While + was cooking; sudden event rang.")
T.listen("শুনুন: মেয়েটার বাবা দেখতে কেমন?", "Listen: what does the girl's father look like?", "My father is tall and he has a grey beard.",
         ["short with glasses", "tall with a beard", "slim with curly hair"], 1, "tall … a grey beard — লম্বা, দাড়ি।", "tall … a grey beard.")
T.listen("শুনুন: ফোন বাজার সময় সে কী করছিল?", "Listen: what was he doing when the phone rang?", "I was having a shower when the phone rang.",
         ["having a shower", "having dinner", "sleeping"], 0, "I was having a shower — গোসল করছিল।", "I was having a shower.")
T.listen("শুনুন: মা কেমন অনুভব করছিলেন?", "Listen: how did the mother feel?", "My mother was very worried because I didn't call her.",
         ["proud", "worried", "angry"], 1, "very worried — খুব চিন্তিত।", "very worried.")
T.tf("reading", "পড়ুন: 'I was walking to school when I found a wallet. I took it to the police.' — সে মানিব্যাগটা নিজের কাছে রেখেছিল।",
     "Read: 'I was walking to school when I found a wallet. I took it to the police.' — He kept the wallet.", False,
     "I took it to the police — পুলিশের কাছে দিয়েছে।", "I took it to the police.")
T.mcq("reading", "পড়ুন: 'Tania is shy, but she is very funny with her friends.' — বন্ধুদের সাথে তানিয়া কেমন?",
      "Read: 'Tania is shy, but she is very funny with her friends.' — What is Tania like with her friends?", ["shy", "funny", "angry"], 1,
      "very funny with her friends।", "very funny with her friends.")
T.type("writing", "ইংরেজিতে লিখুন: 'আমি টিভি দেখছিলাম।'", "Write in English: 'I was in the middle of watching TV.' (start with I was)",
       ["I was watching TV.", "I was watching TV", "I was watching television."], "I was + watching + TV।", "I was + watching + TV.")
T.order("writing", "শব্দ সাজিয়ে বাক্য বানান।", "Put the words in order to make a sentence.",
        ["I", "was", "sleeping", "when", "you", "called."], "চলমান কাজ + when + হঠাৎ ঘটনা।", "Long action + when + sudden event.")

if __name__ == "__main__":
    U.save()
