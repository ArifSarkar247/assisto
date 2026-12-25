from enlib import Unit

U = Unit(12, "অবসর, পছন্দ-অপছন্দ ও গত সপ্তাহান্ত", "Free time, likes and last weekend",
         "অবসরে কী করেন বলতে ও জিজ্ঞেস করতে পারবেন; like, love, hate দিয়ে পছন্দ-অপছন্দ বলতে পারবেন; বন্ধুকে সহজভাবে দাওয়াত দিতে, "
         "দাওয়াত নিতে বা ভদ্রভাবে না বলতে পারবেন; was / were দিয়ে গতকাল ও গত সপ্তাহান্তে কোথায় ছিলেন, কেমন ছিল বলতে পারবেন।",
         "Say and ask what you do in your free time; say what you like, love and hate; invite a friend and accept or say no "
         "politely; use was / were to say where you were yesterday and last weekend and how it was.")

# ------------------------------------------------------------------ vocab 1: hobbies
L = U.lesson("vocab", "শব্দ: খেলা ও শখ", "Words: games and hobbies",
             intro=("বাংলাদেশে অবসর মানেই ক্রিকেট, ফুটবল, টিভি, গান, রান্না। ইংরেজিতে শখের কথা বলতে প্রায়ই -ing রূপ লাগে: "
                    "cooking, singing, reading। খেলার আগে play বসে: play cricket — 'play the cricket' নয়।",
                    "In Bangladesh free time often means cricket, football, TV, songs and cooking. For hobbies English often uses the "
                    "-ing form: cooking, singing, reading. Sports take play: play cricket — without 'the'."))
L.noun("free time", "ফ্রি টাইম", "অবসর, ফাঁকা সময়", "the hours away from work or study",
       ("What do you do in your free time?", "অবসরে তুমি কী করো?", "How do you spend the hours after work or study?"))
L.noun("hobby", "হবি", "শখ", "something you enjoy doing in your free time",
       ("My hobby is gardening.", "আমার শখ বাগান করা।", "In my free time I enjoy working with plants."), plural="hobbies")
L.noun("cricket", "ক্রিকেট", "ক্রিকেট", "a bat-and-ball game, very popular in Bangladesh",
       ("We play cricket in the evening.", "আমরা সন্ধ্যায় ক্রিকেট খেলি।", "After the day ends we have a bat-and-ball game."))
L.noun("football", "ফুটবল", "ফুটবল", "a game where two teams kick a ball",
       ("My brother plays football at school.", "আমার ভাই স্কুলে ফুটবল খেলে।", "My brother kicks a ball with a team at school."))
L.noun("game", "গেম", "খেলা", "an activity with rules that you play for fun",
       ("I play games on my phone.", "আমি ফোনে গেম খেলি।", "I have fun with games on my mobile."), plural="games")
L.noun("music", "মিউজিক", "গান-বাজনা, সংগীত", "sounds like songs that people enjoy",
       ("I love Bangla music.", "আমি বাংলা গান খুব ভালোবাসি।", "Bangla songs are my favourite sounds."))
L.noun("song", "সং", "গান", "words and music that you sing",
       ("I love this song.", "এই গানটা আমার খুব প্রিয়।", "This piece of music is my big joy."), plural="songs")
L.noun("film", "ফিল্ম", "সিনেমা, ছবি", "a story you watch on a screen; Americans say movie",
       ("We watch a film on Friday.", "আমরা শুক্রবার একটা সিনেমা দেখি।", "On Friday we see a movie."), plural="films")
L.noun("programme", "প্রোগ্রাম", "অনুষ্ঠান (টিভি বা রেডিওর)", "a show on television or radio",
       ("My father watches a cricket programme on TV.", "আমার বাবা টিভিতে ক্রিকেটের একটা অনুষ্ঠান দেখেন।",
        "My father sees a cricket show on television."), plural="programmes")
L.noun("park", "পার্ক", "পার্ক, উদ্যান", "a green public place with grass and trees",
       ("Children play in the park.", "বাচ্চারা পার্কে খেলে।", "Kids have fun in the green public place."), plural="parks")
L.noun("bicycle", "বাইসাইকেল", "সাইকেল", "a machine with two wheels that you ride with your feet",
       ("I ride my bicycle to the park.", "আমি সাইকেল চালিয়ে পার্কে যাই।", "I use my two-wheeler to get to the park."), plural="bicycles")
L.noun("gardening", "গার্ডেনিং", "বাগান করা", "growing plants and flowers as a hobby",
       ("My mother loves gardening.", "আমার মা বাগান করতে খুব ভালোবাসেন।", "My mother enjoys growing plants."))
L.adj("popular", "পপুলার", "জনপ্রিয়", "liked by many people",
      ("Cricket is very popular in Bangladesh.", "বাংলাদেশে ক্রিকেট খুব জনপ্রিয়।", "Many people in Bangladesh like cricket."))
L.adj("interesting", "ইন্টারেস্টিং", "মজার, আকর্ষণীয়", "it makes you want to know more",
      ("This film is very interesting.", "এই সিনেমাটা খুব আকর্ষণীয়।", "This movie keeps my attention."))

# ------------------------------------------------------------------ vocab 2: action words
L = U.lesson("vocab", "শব্দ: পছন্দ ও অবসরের কাজ", "Words: likes and free-time actions",
             intro=("like (পছন্দ করা), love (খুব ভালোবাসা), hate (একদম অপছন্দ) — এগুলোর পরে কোনো জিনিস বা -ing রূপ বসে: "
                    "I like tea. I love cooking. সাথে কয়েকটা কাজের শব্দ শিখুন: play, watch, read, cook, sing, visit।",
                    "like, love and hate are followed by a thing or an -ing form: I like tea. I love cooking. Also learn some action "
                    "words: play, watch, read, cook, sing, visit."))
L.verb("like", "লাইক", "পছন্দ করা", "to think something is nice",
       ("I like cricket.", "আমি ক্রিকেট পছন্দ করি।", "Cricket is nice for me."), s3="likes", ing="liking", past="liked")
L.verb("love", "লাভ", "খুব ভালোবাসা, খুব পছন্দ করা", "to like something very much",
       ("My sister loves singing.", "আমার বোন গান গাইতে খুব ভালোবাসে।", "Singing makes my sister very happy."),
       s3="loves", ing="loving", past="loved")
L.verb("hate", "হেট", "একদম অপছন্দ করা", "to dislike something very much",
       ("I hate boring films.", "একঘেয়ে সিনেমা আমার একদম অপছন্দ।", "Dull movies make me very unhappy."),
       s3="hates", ing="hating", past="hated")
L.verb("enjoy", "এনজয়", "উপভোগ করা", "to have a good time doing something",
       ("We enjoy watching cricket.", "আমরা ক্রিকেট দেখা উপভোগ করি।", "We have a good time when we see cricket."), s3="enjoys", ing="enjoying", past="enjoyed")
L.verb("play", "প্লে", "খেলা", "to take part in a game or sport",
       ("They play football on Friday.", "তারা শুক্রবার ফুটবল খেলে।", "On Friday they have a football game."),
       s3="plays", ing="playing", past="played")
L.verb("watch", "ওয়াচ", "দেখা (টিভি, খেলা)", "to look at something for some time",
       ("I watch TV in the evening.", "আমি সন্ধ্যায় টিভি দেখি।", "After the day ends I look at the television."),
       s3="watches", ing="watching", past="watched")
L.verb("read", "রিড", "পড়া", "to look at words and understand them",
       ("I read in my free time.", "অবসরে আমি পড়ি।", "I look at books when I have time off."),
       s3="reads", ing="reading", past="read")
L.verb("draw", "ড্র", "ছবি আঁকা", "to make a picture with a pen or a pencil",
       ("I like drawing at home.", "বাসায় ছবি আঁকতে আমার ভালো লাগে।", "Making pictures at home is fun for me."),
       s3="draws", ing="drawing", past="drew")
L.verb("sing", "সিং", "গান গাওয়া", "to make music with your voice",
       ("She can sing Bangla songs.", "ও বাংলা গান গাইতে পারে।", "She is able to perform songs in Bangla."),
       s3="sings", ing="singing", past="sang")
L.verb("listen", "লিসেন", "শোনা", "to pay attention to sounds or music",
       ("I listen to music on the bus.", "আমি বাসে গান শুনি।", "On the bus I have songs in my ears."),
       s3="listens", ing="listening", past="listened")
L.adj("boring", "বোরিং", "একঘেয়ে, বিরক্তিকর", "dull, so you want it to end",
      ("This game is boring.", "এই খেলাটা একঘেয়ে।", "This game is dull."))
L.noun("fun", "ফান", "মজা", "a good, happy time",
       ("Cricket is great fun.", "ক্রিকেট দারুণ মজার।", "Playing cricket gives a very happy time."))
L.word("adv", "yesterday", "ইয়েস্টারডে", "গতকাল", "the day before today",
       ("I was at home yesterday.", "গতকাল আমি বাসায় ছিলাম।", "The day before today I stayed in my house."))
L.word("adj", "last", "লাস্ট", "গত, আগের", "the one just before this one",
       ("We were in Sylhet last year.", "গত বছর আমরা সিলেটে ছিলাম।", "The year before this one we stayed in Sylhet."))

# ------------------------------------------------------------------ phrases
L = U.lesson("phrases", "বাক্যাংশ: অবসর, দাওয়াত ও গতকাল", "Phrases: free time, invitations and yesterday")
L.phrase("What do you do in your free time?", "হোয়াট ডু ইউ ডু ইন ইওর ফ্রি টাইম", "অবসরে আপনি কী করেন?",
         "How do you spend your hours off?",
         ("Hi, Joya! What do you do in your free time?", "হাই জয়া! অবসরে তুমি কী করো?", "Hello, Joya! How do you spend your hours off?"))
L.phrase("Do you like cricket?", "ডু ইউ লাইক ক্রিকেট", "আপনি কি ক্রিকেট পছন্দ করেন?", "Is cricket nice for you?",
         ("Rakib, do you like cricket?", "রাকিব, তুমি কি ক্রিকেট পছন্দ করো?", "Rakib, is cricket nice for you?"))
L.phrase("Yes, I do.", "ইয়েস, আই ডু", "হ্যাঁ, করি। (Do you …? প্রশ্নের ছোট উত্তর)", "a short yes answer to a 'Do you …?' question",
         ("Do you like football? Yes, I do.", "তুমি কি ফুটবল পছন্দ করো? হ্যাঁ, করি।", "Is football nice for you? It is."))
L.phrase("No, I don't.", "নো, আই ডোন্ট", "না, করি না।", "a short answer that means you do not",
         ("Do you like cooking? No, I don't.", "তুমি কি রান্না পছন্দ করো? না, করি না।", "Is cooking nice for you? No, it is not."))
L.phrase("Would you like to come?", "উড ইউ লাইক টু কাম", "তুমি কি আসতে চাও? (ভদ্র দাওয়াত)", "a polite way to invite someone?",
         ("We are playing cricket. Would you like to come?", "আমরা ক্রিকেট খেলছি। তুমি কি আসতে চাও?",
          "We have a cricket game now. Do you want to join us?"))
L.phrase("Let's play football!", "লেটস প্লে ফুটবল", "চলো ফুটবল খেলি!", "an idea to play football together",
         ("It's Friday. Let's play football!", "আজ শুক্রবার। চলো ফুটবল খেলি!", "It is Friday, so how about a football game together!"))
L.phrase("That sounds great!", "দ্যাট সাউন্ডস গ্রেট", "দারুণ হবে!", "a happy yes to an idea",
         ("Let's watch a film! That sounds great!", "চলো একটা সিনেমা দেখি! দারুণ হবে!", "How about a movie? What a good idea!"))
L.phrase("Sorry, I'm busy.", "সরি, আইম বিজি", "দুঃখিত, আমি ব্যস্ত।", "a polite reason to refuse an invitation",
         ("Would you like to come? Sorry, I'm busy.", "তুমি কি আসতে চাও? দুঃখিত, আমি ব্যস্ত।", "Do you want to join? I am afraid I have work."))
L.phrase("Where were you yesterday?", "হোয়্যার ওয়্যার ইউ ইয়েস্টারডে", "গতকাল তুমি কোথায় ছিলে?", "In which place were you the day before today?",
         ("Rafi, where were you yesterday?", "রাফি, গতকাল তুমি কোথায় ছিলে?", "Rafi, in which place were you the day before today?"))
L.phrase("How was your weekend?", "হাউ ওয়াজ ইওর উইকেন্ড", "তোমার সপ্তাহান্ত কেমন কাটল?", "Did you have good days off?",
         ("Good morning! How was your weekend?", "শুভ সকাল! সপ্তাহান্ত কেমন কাটল?", "Hello! Did you have good days off?"))

# ------------------------------------------------------------------ sentences
L = U.lesson("sentences", "বাক্য: পছন্দ ও গত সপ্তাহান্ত", "Sentences: likes and last weekend")
L.sentence("I love watching cricket on TV.", "আই লাভ ওয়াচিং ক্রিকেট অন টিভি", "টিভিতে ক্রিকেট দেখতে আমি খুব ভালোবাসি।",
           "Seeing cricket on television makes me very happy.",
           ("I love watching cricket on TV with my father.", "বাবার সাথে টিভিতে ক্রিকেট দেখতে আমি খুব ভালোবাসি।",
            "Seeing cricket on television with my father makes me very happy."))
L.sentence("My brother hates cooking.", "মাই ব্রাদার হেটস কুকিং", "রান্না করা আমার ভাইয়ের একদম অপছন্দ।", "Making food is something my brother really dislikes.",
           ("My brother hates cooking, but he likes reading.", "রান্না করা আমার ভাইয়ের একদম অপছন্দ, কিন্তু পড়তে পছন্দ করে।",
            "My brother dislikes making food, but he enjoys books."))
L.sentence("My sister likes reading.", "মাই সিস্টার লাইকস রিডিং", "আমার বোন পড়তে পছন্দ করে।", "Books are nice for my sister.",
           ("My sister likes reading in the evening.", "আমার বোন সন্ধ্যায় পড়তে পছন্দ করে।", "Books are nice for my sister after the day ends."))
L.sentence("We play football in the park.", "উই প্লে ফুটবল ইন দ্য পার্ক", "আমরা পার্কে ফুটবল খেলি।", "Our football games happen in the park.",
           ("We play football in the park on Friday.", "আমরা শুক্রবার পার্কে ফুটবল খেলি।", "Our football games happen in the park on Friday."))
L.sentence("I was at home yesterday.", "আই ওয়াজ অ্যাট হোম ইয়েস্টারডে", "গতকাল আমি বাসায় ছিলাম।", "The day before today I stayed in my house.",
           ("I was sick, so I was at home yesterday.", "আমি অসুস্থ ছিলাম, তাই গতকাল বাসায় ছিলাম।",
            "I was ill, so the day before today I stayed in my house."))
L.sentence("We were in Cox's Bazar last weekend.", "উই ওয়্যার ইন কক্সেস বাজার লাস্ট উইকেন্ড", "গত সপ্তাহান্তে আমরা কক্সবাজারে ছিলাম।",
           "Our trip on the days off before this week was to Cox's Bazar.",
           ("We were in Cox's Bazar last weekend. It was great!", "গত সপ্তাহান্তে আমরা কক্সবাজারে ছিলাম। দারুণ ছিল!",
            "Our trip on the days off before this week was to Cox's Bazar, and it was lovely!"))
L.sentence("The film was very interesting.", "দ্য ফিল্ম ওয়াজ ভেরি ইন্টারেস্টিং", "সিনেমাটা খুব আকর্ষণীয় ছিল।", "The movie kept my attention.",
           ("We watched a film yesterday. The film was very interesting.", "আমরা গতকাল একটা সিনেমা দেখেছি। সিনেমাটা খুব আকর্ষণীয় ছিল।",
            "We saw a movie the day before today, and it kept our attention."))
L.sentence("Would you like to visit the zoo on Friday?", "উড ইউ লাইক টু ভিজিট দ্য জু অন ফ্রাইডে", "শুক্রবার তুমি কি চিড়িয়াখানায় যেতে চাও?",
           "Do you want to go to the zoo with me on Friday?",
           ("Nadia, would you like to visit the zoo on Friday?", "নাদিয়া, শুক্রবার তুমি কি চিড়িয়াখানায় যেতে চাও?",
            "Nadia, do you want to go to the zoo with me on Friday?"))

# ------------------------------------------------------------------ grammar: like + -ing, was / were
L = U.lesson(
    "grammar", "ব্যাকরণ: like + -ing আর was / were", "Grammar: like + -ing and was / were",
    explain=(
        "১) like, love, hate, enjoy-এর পরে কোনো জিনিস বা ক্রিয়ার -ing রূপ: I like cricket. I like playing cricket. "
        "'I like play cricket' ভুল।\n"
        "২) বাংলায় 'আমি ক্রিকেট পছন্দ করি' — তাই অনেকে লেখেন 'I am like cricket'। এটা ভুল: like নিজেই ক্রিয়া, সাথে am লাগে না — I like cricket।\n"
        "৩) he/she-এর সাথে -s: She likes singing. প্রশ্ন ও না-বোধকে do/does: Do you like tea? Yes, I do. / No, I don't. "
        "He doesn't like cooking.\n"
        "৪) দাওয়াত: Would you like to come? (would like-এর পরে to + ক্রিয়া)। Let's + ক্রিয়া: Let's play football! "
        "উত্তর: That sounds great! বা Sorry, I'm busy.\n"
        "৫) অতীতে be: am/is → was, are → were। I was, he was, she was, it was; we were, you were, they were। "
        "Yesterday I was at home. We were in Cox's Bazar last weekend।\n"
        "৬) বাংলায় সময় বোঝাতে 'গতকাল' বললেই চলে, ক্রিয়া একই থাকে; তাই 'Yesterday I am at home' ভুল হয়ে যায়। yesterday, last week, "
        "last weekend থাকলে ইংরেজিতে was/were লাগবেই। প্রশ্ন: Were you at home? Was it fun?",
        "1) After like, love, hate and enjoy use a thing or the -ing form of a verb: I like cricket. I like playing cricket. "
        "'I like play cricket' is wrong.\n"
        "2) Bangla says 'ami cricket pochhondo kori', so many learners write 'I am like cricket'. That is wrong: like is the verb "
        "itself and needs no am — I like cricket.\n"
        "3) With he/she add -s: She likes singing. Questions and negatives use do/does: Do you like tea? Yes, I do. / No, I don't. "
        "He doesn't like cooking.\n"
        "4) Invitations: Would you like to come? (would like + to + verb). Let's + verb: Let's play football! "
        "Answers: That sounds great! or Sorry, I'm busy.\n"
        "5) be in the past: am/is → was, are → were. I was, he was, she was, it was; we were, you were, they were. "
        "Yesterday I was at home. We were in Cox's Bazar last weekend.\n"
        "6) Bangla can keep the same verb and just say 'yesterday', so 'Yesterday I am at home' is a common mistake. With yesterday, "
        "last week or last weekend English needs was/were. Questions: Were you at home? Was it fun?"),
    table=[["I / he / she / it", "was", "wasn't", "Was he at home?"], ["we / you / they", "were", "weren't", "Were you at home?"],
           ["like / love / hate / enjoy", "+ thing", "I like cricket.", ""], ["like / love / hate / enjoy", "+ verb-ing", "I like playing cricket.", ""]])
L.phrase("I like playing · She likes reading", "আই লাইক প্লেয়িং · শি লাইকস রিডিং", "like + ক্রিয়ার -ing রূপ; he/she-এর সাথে likes",
         "like + the -ing form; with he or she use likes",
         ("I like playing cricket and she likes reading.", "আমি ক্রিকেট খেলতে পছন্দ করি আর ও পড়তে পছন্দ করে।",
          "Cricket is fun for me and books are fun for her."))
L.phrase("love · like · hate", "লাভ · লাইক · হেট", "খুব ভালোবাসি · পছন্দ করি · একদম অপছন্দ করি", "from liking a thing very much to disliking it very much",
         ("I love music, I like films and I hate boring games.", "আমি গান খুব ভালোবাসি, সিনেমা পছন্দ করি আর একঘেয়ে খেলা একদম অপছন্দ করি।",
          "Music is my big joy, movies are nice and dull games are the worst."))
L.phrase("Do you like …? · Yes, I do. · No, I don't.", "ডু ইউ লাইক · ইয়েস, আই ডু · নো, আই ডোন্ট", "আপনি কি … পছন্দ করেন? · হ্যাঁ, করি। · না, করি না।",
         "asking about likes, with a short yes or no answer?",
         ("Do you like gardening? No, I don't.", "তুমি কি বাগান করতে পছন্দ করো? না, করি না।", "Is gardening nice for you? No, it is not."))
L.phrase("I was · he was · it was", "আই ওয়াজ · হি ওয়াজ · ইট ওয়াজ", "আমি ছিলাম · সে ছিল · এটা ছিল", "the past of am and is: was",
         ("I was at home and it was fun.", "আমি বাসায় ছিলাম, আর ভালোই লেগেছে।", "I stayed in my house and had a good time."))
L.phrase("we were · they were · you were", "উই ওয়্যার · দে ওয়্যার · ইউ ওয়্যার", "আমরা ছিলাম · তারা ছিল · তুমি ছিলে", "the past of are: were",
         ("We were at the park and they were at the zoo.", "আমরা পার্কে ছিলাম আর ওরা চিড়িয়াখানায় ছিল।",
          "We spent time in the park and the others were at the zoo."))
L.phrase("Was it …? · Were you …?", "ওয়াজ ইট · ওয়্যার ইউ", "প্রশ্ন: এটা কি … ছিল? · তুমি কি … ছিলে?", "past questions: was or were comes first?",
         ("Were you at the park? Was it fun?", "তুমি কি পার্কে ছিলে? মজা হয়েছিল?", "Did you spend time in the park? Did you have a good time?"))
L.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["I like play cricket.", "I like playing cricket.", "I am like cricket."], 1,
      "like-এর পরে -ing: I like playing cricket। 'I am like' ভুল — like নিজেই ক্রিয়া।",
      "After like use -ing: I like playing cricket. 'I am like' is wrong — like is already the verb.")
L.gap("grammar", "was বা were লিখুন।", "Write was or were.", "Yesterday we ___ at the bazaar.", ["were"],
      "we-এর সাথে অতীতে were।", "we takes were in the past.")
L.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["Yesterday I am at home.", "Yesterday I was at home.", "Yesterday I were at home."], 1,
      "yesterday = অতীত; I-এর সাথে was।", "yesterday = the past; I takes was.")
L.order("grammar", "শব্দ সাজিয়ে প্রশ্ন বানান।", "Put the words in order to make a question.", ["Do", "you", "like", "cooking?"],
        "প্রশ্নে Do প্রথমে, তারপর কর্তা, তারপর like আর -ing রূপ।", "In a question Do comes first, then the subject, then like and the -ing form.")

# ------------------------------------------------------------------ reading
L = U.lesson(
    "reading", "পড়া: নাবিলের সপ্তাহান্ত", "Reading: Nabil's weekend",
    text=("Hi Selim,\nHow are you? Last weekend I was in Cox's Bazar with my family. The weather was hot, but the sea was beautiful. "
          "On Friday we were on the beach all day. My father and my brother played football on the sand. My mother and my sister "
          "took a lot of photos. I don't like swimming in the sea, so I read a book. In the evening we were very tired, "
          "but it was great fun. Would you like to come with us next time?\nNabil",
          "হাই সেলিম,\nকেমন আছ? গত সপ্তাহান্তে আমি পরিবারের সাথে কক্সবাজারে ছিলাম। আবহাওয়া গরম ছিল, কিন্তু সমুদ্র খুব সুন্দর ছিল। "
          "শুক্রবার আমরা সারাদিন সৈকতে ছিলাম। বাবা আর ভাই বালিতে ফুটবল খেলেছে। মা আর বোন অনেক ছবি তুলেছে। "
          "সমুদ্রে সাঁতার কাটা আমার পছন্দ না, তাই আমি একটা বই পড়েছি। সন্ধ্যায় আমরা খুব ক্লান্ত ছিলাম, "
          "কিন্তু দারুণ মজা হয়েছে। পরের বার তুমি কি আমাদের সাথে আসতে চাও?\nনাবিল",
          "Nabil tells Selim about his weekend in Cox's Bazar: on Friday the family was on the beach, his father and brother "
          "played football, he read a book because he does not like swimming in the sea, and he invites Selim next time."))
L.noun("beach", "বিচ", "সমুদ্রসৈকত", "the sandy land next to the sea",
       ("We were on the beach all day.", "আমরা সারাদিন সৈকতে ছিলাম।", "We spent the whole day on the sand by the sea."), plural="beaches")
L.noun("sea", "সি", "সমুদ্র", "the very big area of salt water",
       ("We swam in the sea at Cox's Bazar.", "আমরা কক্সবাজারে সমুদ্রে সাঁতার কেটেছি।", "We went into the salt water at Cox's Bazar."), plural="seas")
L.noun("sand", "স্যান্ড", "বালি", "the tiny yellow grains on a beach",
       ("The children played on the sand.", "বাচ্চারা বালিতে খেলেছে।", "The kids had fun on the beach ground."))
L.adj("tired", "টায়ার্ড", "ক্লান্ত", "needing rest or sleep",
      ("In the evening we were very tired.", "সন্ধ্যায় আমরা খুব ক্লান্ত ছিলাম।", "At the end of the day we needed rest."))
L.tf("reading", "নাবিল গত সপ্তাহান্তে সিলেটে ছিল।", "Nabil was in Sylhet last weekend.", False,
     "লেখায় আছে: Last weekend I was in Cox's Bazar — কক্সবাজারে।", "The text says: Last weekend I was in Cox's Bazar.")
L.mcq("reading", "সৈকতে নাবিল কী করেছে?", "What did Nabil do on the beach?", ["He played football.", "He read a book.", "He swam in the sea."], 1,
      "I don't like swimming in the sea, so I read a book — সে বই পড়েছে।", "I don't like swimming in the sea, so I read a book.")
L.tf("reading", "সন্ধ্যায় সবাই ক্লান্ত ছিল, তবে মজা হয়েছে।", "In the evening they were tired, but it was fun.", True,
     "In the evening we were very tired, but it was great fun।", "In the evening we were very tired, but it was great fun.")

# ------------------------------------------------------------------ listening
L = U.lesson(
    "listening", "শোনা: ক্রিকেটের দাওয়াত", "Listening: an invitation to cricket",
    script=[
        ("A", "Hi, Sakib! What do you do on Fridays?", "হাই সাকিব! শুক্রবার তুমি কী করো?", "Hello, Sakib! How do you spend Friday?"),
        ("B", "I usually watch TV or play games on my phone.", "আমি সাধারণত টিভি দেখি বা ফোনে গেম খেলি।",
         "Most weeks I look at the television or use phone games."),
        ("A", "Do you like cricket?", "তুমি কি ক্রিকেট পছন্দ করো?", "Is cricket nice for you?"),
        ("B", "Yes, I do. I love playing cricket!", "হ্যাঁ, করি। ক্রিকেট খেলতে আমি খুব ভালোবাসি!", "Yes. Playing cricket is my big joy!"),
        ("A", "We play in the park on Friday afternoon. Would you like to come?", "আমরা শুক্রবার বিকেলে পার্কে খেলি। তুমি কি আসতে চাও?",
         "Our game is in the park on Friday after lunch. Do you want to join?"),
        ("B", "That sounds great! What time?", "দারুণ হবে! কয়টায়?", "What a good idea! At what time?"),
        ("A", "At four o'clock. Last Friday we were twelve players.", "চারটায়। গত শুক্রবার আমরা বারোজন খেলোয়াড় ছিলাম।",
         "At four. The Friday before, there were twelve of us."),
        ("B", "Great. See you on Friday!", "দারুণ। শুক্রবার দেখা হবে!", "Good. We will meet on Friday!"),
    ])
L.word("adv", "usually", "ইউজুয়ালি", "সাধারণত", "most of the time",
       ("I usually read in the evening.", "আমি সাধারণত সন্ধ্যায় পড়ি।", "Most evenings I read."))
L.noun("player", "প্লেয়ার", "খেলোয়াড়", "a person who plays a game or sport",
       ("My brother is a good football player.", "আমার ভাই একজন ভালো ফুটবল খেলোয়াড়।", "My brother plays football well."), plural="players")
L.phrase("What time?", "হোয়াট টাইম", "কয়টায়?", "At which hour?",
         ("Let's meet tomorrow. What time?", "চলো কাল দেখা করি। কয়টায়?", "How about meeting the next day? At which hour?"))
L.listen("শুনুন: সাকিব শুক্রবারে সাধারণত কী করে?", "Listen: what does Sakib usually do on Fridays?",
         "I usually watch TV or play games on my phone.", ["He plays football.", "He watches TV or plays phone games.", "He reads books."], 1,
         "watch TV or play games on my phone = টিভি দেখি বা ফোনে গেম খেলি।", "watch TV or play games on my phone.")
L.listen("শুনুন: খেলা কোথায়?", "Listen: where is the game?", "We play in the park on Friday afternoon. Would you like to come?",
         ["at school", "on the beach", "in the park"], 2, "in the park = পার্কে।", "in the park.")
L.listen("শুনুন: খেলা কয়টায়?", "Listen: what time is the game?", "At four o'clock. Last Friday we were twelve players.",
         ["at four o'clock", "at two o'clock", "at twelve o'clock"], 0, "At four o'clock = চারটায়; twelve হলো খেলোয়াড়ের সংখ্যা।",
         "At four o'clock; twelve is the number of players.")

# ------------------------------------------------------------------ writing
L = U.lesson(
    "writing", "লেখা: আমার অবসর ও গত সপ্তাহান্ত", "Writing: my free time and last weekend",
    task=("বন্ধুকে ৫–৬ বাক্যের ছোট বার্তা লিখুন: অবসরে কী করতে ভালোবাসেন (I like / I love + -ing), কী একদম পছন্দ নয় "
          "(I don't like / I hate), গত সপ্তাহান্তে কোথায় ছিলেন আর কেমন ছিল (was / were), শেষে বন্ধুকে দাওয়াত দিন (Would you like to …?)।",
          "Write a 5–6 sentence message to a friend: what you like doing in your free time (I like / I love + -ing), what you do not "
          "like (I don't like / I hate), where you were last weekend and how it was (was / were), and invite your friend (Would you like to …?)."),
    min_words=30,
    checks=[(["i like", "i love", "i enjoy"], "পছন্দের কথা লিখেছেন", "You wrote what you like"),
            (["i don't like", "i do not like", "i hate"], "অপছন্দের কথা লিখেছেন", "You wrote what you do not like"),
            (["i was", "we were"], "was / were লিখেছেন", "You used was / were"),
            (["last weekend", "yesterday", "last friday", "last week"], "অতীতের সময় লিখেছেন", "You wrote a past time"),
            (["would you like to", "let's"], "দাওয়াত দিয়েছেন", "You invited your friend")],
    model=("Hi Rupa, in my free time I love cooking and I like reading. I don't like watching TV. Last weekend I was in Sylhet "
           "with my family. The tea gardens were beautiful and it was great fun. Would you like to cook with me on Friday? Mukta",
           "হাই রুপা, অবসরে আমি রান্না করতে খুব ভালোবাসি আর পড়তে পছন্দ করি। টিভি দেখা আমার পছন্দ না। গত সপ্তাহান্তে আমি পরিবারের সাথে "
           "সিলেটে ছিলাম। চা-বাগানগুলো খুব সুন্দর ছিল, দারুণ মজা হয়েছে। শুক্রবার তুমি কি আমার সাথে রান্না করতে চাও? মুক্তা",
           "Mukta tells Rupa she loves cooking and reading but not TV, says she was in Sylhet last weekend, and invites Rupa to cook on Friday."))
L.sentence("In my free time I love cooking.", "ইন মাই ফ্রি টাইম আই লাভ কুকিং", "অবসরে আমি রান্না করতে খুব ভালোবাসি।",
           "Making food is my big joy when I have time off.",
           ("In my free time I love cooking for my friends.", "অবসরে আমি বন্ধুদের জন্য রান্না করতে খুব ভালোবাসি।",
            "When I have time off, making food for my friends is my big joy."))
L.sentence("I don't like watching TV.", "আই ডোন্ট লাইক ওয়াচিং টিভি", "টিভি দেখা আমার পছন্দ না।", "Television is not fun for me.",
           ("I don't like watching TV, but I like reading.", "টিভি দেখা আমার পছন্দ না, কিন্তু পড়তে পছন্দ করি।",
            "Television is not fun for me, but books are."))

# ------------------------------------------------------------------ speaking
L = U.lesson(
    "speaking", "বলা: বন্ধুকে দাওয়াত দিন", "Speaking: invite a friend",
    task=("জোরে বলুন: বন্ধুকে জিজ্ঞেস করুন সে কী পছন্দ করে (Do you like …?), নিজের শখ বলুন (I love …ing), গত সপ্তাহান্তে কোথায় ছিলেন "
          "বলুন (I was …), তারপর দাওয়াত দিন (Would you like to …? / Let's …!)।",
          "Say aloud: ask your friend what they like (Do you like …?), say your hobby (I love …ing), say where you were last weekend "
          "(I was …), then invite your friend (Would you like to …? / Let's …!)."),
    checks=[(["do you like"], "Do you like …? জিজ্ঞেস করেছেন", "You asked Do you like …?"),
            (["i love", "i like", "i enjoy"], "নিজের শখ বলেছেন", "You said your hobby"),
            (["i was", "we were"], "was / were বলেছেন", "You used was / were"),
            (["would you like to", "let's"], "দাওয়াত দিয়েছেন", "You invited your friend")],
    model=("Hi Rakib! Do you like football? I love playing football. Last weekend I was at the park with my brother. "
           "It was great fun. Would you like to play with us on Friday? Let's meet at four!",
           "হাই রাকিব! তুমি কি ফুটবল পছন্দ করো? আমি ফুটবল খেলতে খুব ভালোবাসি। গত সপ্তাহান্তে আমি ভাইয়ের সাথে পার্কে ছিলাম। "
           "দারুণ মজা হয়েছে। শুক্রবার তুমি কি আমাদের সাথে খেলতে চাও? চলো চারটায় দেখা করি!",
           "The speaker asks Rakib about football, says he loves it, was at the park last weekend, and invites Rakib to play on Friday at four."))
L.phrase("Let's meet at four!", "লেটস মিট অ্যাট ফোর", "চলো চারটায় দেখা করি!", "an idea to see each other at four o'clock",
         ("That sounds great! Let's meet at four!", "দারুণ হবে! চলো চারটায় দেখা করি!", "Good idea! How about seeing each other at four o'clock!"))
L.sentence("It was great fun.", "ইট ওয়াজ গ্রেট ফান", "দারুণ মজা হয়েছিল।", "We had a really good time.",
           ("We were at the zoo. It was great fun.", "আমরা চিড়িয়াখানায় ছিলাম। দারুণ মজা হয়েছিল।", "We spent time at the zoo and had a really good time."))

# ------------------------------------------------------------------ unit test
T = U.test
T.mcq("vocab", "'hobby' মানে কী?", "What does 'hobby' mean?", ["শখ / something you enjoy in free time", "কাজ / your job",
                                                              "খেলোয়াড় / a person who plays"], 0,
      "hobby = শখ।", "hobby = something you enjoy doing in your free time.")
T.mcq("vocab", "কোন শব্দের মানে 'একদম অপছন্দ করা'?", "Which word means 'dislike very much'?",
      ["love", "enjoy", "hate"], 2, "hate = একদম অপছন্দ করা; love ও enjoy পছন্দের শব্দ।", "hate = dislike very much; love and enjoy are positive.")
T.mcq("vocab", "'yesterday' মানে কী?", "What does 'yesterday' mean?", ["আগামীকাল / the next day", "গতকাল / the day before today",
                                                                    "আজ / this day"], 1,
      "yesterday = গতকাল।", "yesterday = the day before today.")
T.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["She like singing.", "She likes singing.", "She is like singing."], 1,
      "she-এর সাথে likes, আর পরে -ing।", "she takes likes, then the -ing form.")
T.gap("grammar", "was বা were লিখুন।", "Write was or were.", "My parents ___ in Rajshahi last week.", ["were"],
      "my parents = they, তাই were।", "my parents = they, so were.")
T.gap("grammar", "was বা were লিখুন।", "Write was or were.", "The film ___ boring.", ["was"],
      "the film = it, তাই was।", "the film = it, so was.")
T.mcq("grammar", "দাওয়াত দিতে কোনটা ঠিক?", "Which invitation is correct?",
      ["Would you like come?", "Would you like to come?", "Would you like coming?"], 1,
      "would like-এর পরে to + ক্রিয়া: Would you like to come?", "After would like use to + verb: Would you like to come?")
T.listen("শুনুন: মেয়েটি কী করতে ভালোবাসে?", "Listen: what does the girl love doing?", "I love singing, but I hate cooking.",
         ["cooking", "singing", "reading"], 1, "I love singing = গান গাইতে ভালোবাসি; cooking সে একদম পছন্দ করে না।",
         "I love singing; she hates cooking.")
T.listen("শুনুন: গতকাল ছেলেটি কোথায় ছিল?", "Listen: where was the boy yesterday?", "Yesterday I was at my grandmother's house in Bogura.",
         ["at school", "in Bogura", "at the park"], 1, "at my grandmother's house in Bogura = বগুড়ায় নানির বাড়িতে।",
         "at his grandmother's house in Bogura.")
T.listen("শুনুন: লোকটা কী বলে?", "Listen: what does the man say?", "Sorry, I'm busy on Friday. Let's play on Saturday!",
         ["Yes, Friday is fine.", "He is busy on Friday.", "He doesn't like cricket."], 1,
         "Sorry, I'm busy on Friday = শুক্রবার সে ব্যস্ত; তাই শনিবার খেলতে বলে।", "He is busy on Friday, so he asks to play on Saturday.")
T.tf("reading", "পড়ুন: 'Mitu loves gardening. She doesn't like football.' — মিতু ফুটবল পছন্দ করে।",
     "Read: 'Mitu loves gardening. She doesn't like football.' — Mitu likes football.", False,
     "She doesn't like football = সে ফুটবল পছন্দ করে না।", "She doesn't like football.")
T.mcq("reading", "পড়ুন: 'Last Friday we were at the zoo. It was fun, but we were very tired.' — তারা কেমন ছিল?",
      "Read: 'Last Friday we were at the zoo. It was fun, but we were very tired.' — How were they?",
      ["very tired", "sick", "busy"], 0, "we were very tired = খুব ক্লান্ত ছিলাম।", "we were very tired.")
T.type("writing", "ইংরেজিতে লিখুন: 'আমি ক্রিকেট খেলতে পছন্দ করি।' (like + -ing)", "Write in English with like + -ing: say that playing cricket is fun for you.",
       ["I like playing cricket.", "I like playing cricket"], "I like playing cricket.", "I like playing cricket.")
T.order("writing", "শব্দ সাজিয়ে বাক্য বানান।", "Put the words in order to make a sentence.", ["I", "was", "at", "home", "yesterday."],
        "কর্তা (I) + was + জায়গা + সময় (yesterday)।", "Subject (I) + was + place + time (yesterday).")

if __name__ == "__main__":
    U.save()
