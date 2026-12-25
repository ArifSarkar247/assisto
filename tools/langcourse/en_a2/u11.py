from enlib import Unit

U = Unit(11, "রান্না ও রেস্তোরাঁ: পরিমাণ ও রেসিপি", "Cooking and eating out: amounts and recipes",
         "একটা সহজ রেসিপি ধাপে ধাপে বুঝতে ও বলতে পারবেন (first, then, after that, finally); পরিমাণ বলতে পারবেন (a lot of, a few, "
         "a little, too much, enough); রেস্তোরাঁয় মেনু পড়ে খাবার অর্ডার দিতে, কিছু চাইতে ও সমস্যার কথা ভদ্রভাবে বলতে পারবেন।",
         "Understand and give a simple recipe step by step (first, then, after that, finally); talk about amounts (a lot of, a few, a "
         "little, too much, enough); read a menu, order food in a restaurant, ask for things and politely say what is wrong.")

# ------------------------------------------------------------------ vocab 1: cooking
L = U.lesson("vocab", "শব্দ: রান্নাঘরে", "Words: in the kitchen",
             intro=("রেসিপিতে হুকুমের রূপ থাকে: Cut the onions. Add some salt. Fry for five minutes। এই ক্রিয়া আর উপকরণগুলো শিখুন।",
                    "Recipes use the imperative: Cut the onions. Add some salt. Fry for five minutes. Learn these verbs and ingredients."))
L.noun("curry", "কারি", "তরকারি, ঝোল", "meat, fish or vegetables cooked with spices in a sauce",
       ("My mother makes a very good fish curry.", "আমার মা খুব ভালো মাছের তরকারি রাঁধেন।", "My mother cooks fish with spices very well."),
       plural="curries")
L.noun("salt", "সল্ট", "লবণ", "the white thing that makes food taste salty",
       ("Add a little salt to the rice.", "ভাতে একটু লবণ দিন।", "Put some of the white seasoning in the rice."), plural="-")
L.noun("oil", "অয়েল", "তেল", "a liquid from plants that you cook with",
       ("Put two spoons of oil in a pan.", "একটা প্যানে দুই চামচ তেল দিন।", "Use two spoons of cooking liquid in a pan."), plural="-")
L.noun("spice", "স্পাইস", "মসলা", "a powder or a seed that gives food a strong taste",
       ("Bangladeshi food has a lot of spices.", "বাংলাদেশি খাবারে অনেক মসলা থাকে।", "Our food has many strong-tasting powders and seeds."),
       plural="spices")
L.noun("garlic", "গার্লিক", "রসুন", "a small white plant with a strong smell, used in cooking",
       ("Cut the garlic into small pieces.", "রসুন ছোট ছোট টুকরা করে কাটুন।", "Make the garlic into little bits."), plural="-")
L.noun("chilli", "চিলি", "মরিচ", "a small green or red vegetable that is very hot",
       ("I don't like too many chillies.", "আমি বেশি মরিচ পছন্দ করি না।", "Too many hot chillies are not for me."), plural="chillies")
L.noun("meat", "মিট", "মাংস", "the parts of an animal that people eat, like beef or chicken",
       ("We eat a lot of meat on Eid.", "ঈদে আমরা অনেক মাংস খাই।", "On Eid our meals have lots of beef and chicken."), plural="-",
       forms=["beef"])
L.verb("cut", "কাট", "কাটা", "to make into pieces with a knife",
       ("Cut the potatoes into four pieces.", "আলুগুলো চার টুকরা করে কাটুন।", "Make each potato into four bits with a knife."),
       s3="cuts", ing="cutting", past="cut", forms=["knife", "pieces", "piece"])
L.verb("fry", "ফ্রাই", "ভাজা", "to cook in hot oil",
       ("Fry the onions until they are brown.", "পেঁয়াজ বাদামি না হওয়া পর্যন্ত ভাজুন।", "Cook the onions in hot oil until they change colour."),
       s3="fries", ing="frying", past="fried", forms=["brown", "until"])
L.verb("boil", "বয়েল", "সেদ্ধ করা, ফোটানো", "to cook in very hot water",
       ("Boil the eggs for ten minutes.", "ডিমগুলো দশ মিনিট সেদ্ধ করুন।", "Cook the eggs in very hot water for ten minutes."),
       s3="boils", ing="boiling", past="boiled")
L.verb("add", "অ্যাড", "যোগ করা, দেওয়া", "to put one thing with another",
       ("Add the dal and two cups of water.", "ডাল আর দুই কাপ পানি দিন।", "Put in the dal with two cups of water."),
       s3="adds", ing="adding", past="added")
L.verb("mix", "মিক্স", "মেশানো", "to put things together and move them round",
       ("Mix the rice and the dal well.", "চাল আর ডাল ভালো করে মেশান।", "Put the rice and the dal together and move them round."),
       s3="mixes", ing="mixing", past="mixed")
L.noun("pan", "প্যান", "প্যান, কড়াই", "a metal pot for cooking",
       ("Put the pan on the gas.", "প্যানটা চুলায় বসান।", "Put the cooking pot on the gas."), plural="pans")
L.noun("spoon", "স্পুন", "চামচ", "a small thing you use to eat or stir food",
       ("Add one spoon of sugar.", "এক চামচ চিনি দিন।", "Put in a spoonful of sugar."), plural="spoons", forms=["spoonful"])

# ------------------------------------------------------------------ vocab 2: the restaurant
L = U.lesson("vocab", "শব্দ: রেস্তোরাঁয়", "Words: in the restaurant",
             intro=("রেস্তোরাঁয় menu দেখে order দিন। খাওয়া শেষে বলুন: Can I have the bill, please? (বিল কথাটা ইউনিট ৯-এ শিখেছেন)।",
                    "In a restaurant look at the menu and order. At the end say: Can I have the bill, please? (bill is from unit 9)."))
L.noun("menu", "মেনু", "মেনু, খাবারের তালিকা", "a list of the food in a restaurant and the prices",
       ("Could I see the menu, please?", "মেনুটা দেখতে পারি?", "May I look at the list of food and prices?"), plural="menus")
L.noun("waiter", "ওয়েটার", "ওয়েটার, পরিবেশক", "a person who brings food to the tables in a restaurant",
       ("The waiter brought our food quickly.", "ওয়েটার তাড়াতাড়ি আমাদের খাবার এনেছিলেন।", "The man who serves the tables came with our meal fast."),
       plural="waiters", forms=["quickly"])
L.verb("order", "অর্ডার", "অর্ডার দেওয়া, খাবার চাওয়া", "to ask for food or drinks in a restaurant",
       ("We ordered chicken biryani and two lassis.", "আমরা মুরগির বিরিয়ানি আর দুটো লাচ্ছি অর্ডার দিয়েছিলাম।", "We asked for chicken biryani and two yoghurt drinks."),
       s3="orders", ing="ordering", past="ordered", forms=["biryani", "lassis", "lassi"])
L.adj("delicious", "ডেলিশাস", "খুব সুস্বাদু", "tasting very good",
      ("This biryani is delicious!", "এই বিরিয়ানিটা খুব মজা!", "This biryani tastes very good!"))
L.adj("hungry", "হাংরি", "ক্ষুধার্ত", "wanting to eat",
      ("I'm very hungry. Let's eat!", "আমার খুব খিদে পেয়েছে। চলো খাই!", "I want food now. We can eat!"))
L.adj("thirsty", "থার্স্টি", "তৃষ্ণার্ত", "wanting to drink",
      ("It's hot and I'm thirsty.", "গরম, আর আমার তেষ্টা পেয়েছে।", "The weather is hot and I want a drink."))
L.noun("plate", "প্লেট", "প্লেট, থালা", "a flat dish that you put food on",
       ("Could I have another plate, please?", "আরেকটা প্লেট দেবেন?", "May I have one more dish, please?"), plural="plates")
L.noun("glass", "গ্লাস", "গ্লাস", "a cup made of glass for water or juice",
       ("Two glasses of water, please.", "দুই গ্লাস পানি দিন।", "Water for two, please."), plural="glasses")
L.adj("vegetarian", "ভেজিটেরিয়ান", "নিরামিষ, নিরামিষভোজী", "made only from plants, eggs or milk",
      ("Do you have any vegetarian dishes?", "আপনাদের কি কোনো নিরামিষ খাবার আছে?", "Is there any food made only from plants?"), forms=["dishes", "dish"])
L.noun("takeaway", "টেকঅ্যাওয়ে", "পার্সেল (নিয়ে যাওয়ার খাবার)", "food that you buy in a restaurant and eat at home",
       ("Is it for here or takeaway?", "এখানে খাবেন, নাকি পার্সেল?", "Will you eat it in the restaurant or at home?"), plural="takeaways")
L.noun("dessert", "ডেজার্ট", "মিষ্টান্ন, শেষপাতের মিষ্টি", "sweet food after the main meal",
       ("For dessert we had mishti doi.", "শেষপাতে আমরা মিষ্টি দই খেয়েছিলাম।", "After the main meal we ate sweet yoghurt."), plural="desserts",
       forms=["mishti", "doi"])
L.adj("salty", "সল্টি", "নোনতা, লবণ বেশি", "with a lot of salt",
      ("Excuse me, my soup is too salty.", "শুনছেন, আমার স্যুপে লবণ বেশি।", "Sorry, my soup has too much salt."), forms=["soup"])
L.noun("tip", "টিপ", "বকশিশ", "extra money you give to a waiter for good service",
       ("We left a tip of fifty taka.", "আমরা পঞ্চাশ টাকা বকশিশ দিয়েছিলাম।", "We gave the waiter fifty taka extra."), plural="tips")

# ------------------------------------------------------------------ phrases
L = U.lesson("phrases", "বাক্যাংশ: অর্ডার দেওয়া ও রেসিপির ধাপ", "Phrases: ordering and recipe steps")
L.phrase("A table for four, please.", "আ টেবল ফর ফোর, প্লিজ", "চারজনের জন্য একটা টেবিল দিন।", "We need a place for four people to eat.",
         ("Good evening. A table for four, please.", "শুভ সন্ধ্যা। চারজনের জন্য একটা টেবিল দিন।", "Good evening. We need a place for four people to eat."))
L.phrase("Are you ready to order?", "আর ইউ রেডি টু অর্ডার", "অর্ডার দেবেন?", "Do you know what you want to eat?",
         ("Good evening. Are you ready to order?", "শুভ সন্ধ্যা। অর্ডার দেবেন?", "Good evening. Do you know what you want to eat?"))
L.phrase("I'll have the chicken curry.", "আইল হ্যাভ দ্য চিকেন কারি", "আমি মুরগির তরকারি নেব।", "My order is the chicken curry.",
         ("I'll have the chicken curry and rice, please.", "আমি মুরগির তরকারি আর ভাত নেব।", "My order is the chicken curry with rice, please."))
L.phrase("Can I have the bill, please?", "ক্যান আই হ্যাভ দ্য বিল, প্লিজ", "বিলটা দেবেন?", "Will you bring the paper with the price, please?",
         ("That was delicious. Can I have the bill, please?", "খুব মজা হয়েছে। বিলটা দেবেন?", "That tasted great. Will you bring the paper with the price?"))
L.phrase("Not too spicy, please.", "নট টু স্পাইসি, প্লিজ", "বেশি ঝাল দেবেন না।", "Please do not make it very hot.",
         ("The beef curry, but not too spicy, please.", "গরুর মাংসের তরকারি, কিন্তু বেশি ঝাল দেবেন না।", "The beef curry, but please do not make it very hot."))
L.phrase("First … Next … Finally …", "ফার্স্ট … নেক্সট … ফাইনালি", "প্রথমে … এরপর … সবশেষে …", "words for the steps of a recipe in order",
         ("First cut the onions. Next fry them. Finally add the rice.", "প্রথমে পেঁয়াজ কাটুন। এরপর ভাজুন। সবশেষে চাল দিন।",
          "Step one, cut the onions; step two, fry them; last step, put in the rice."))
L.phrase("for five minutes", "ফর ফাইভ মিনিটস", "পাঁচ মিনিট ধরে", "during a time of five minutes",
         ("Fry the garlic for five minutes.", "রসুন পাঁচ মিনিট ধরে ভাজুন।", "Cook the garlic in hot oil for a time of five minutes."))
L.phrase("Enjoy your meal!", "এনজয় ইওর মিল", "খাবার উপভোগ করুন!", "I hope you like the food!",
         ("Here is your biryani. Enjoy your meal!", "এই যে আপনার বিরিয়ানি। খাবার উপভোগ করুন!", "This is your biryani. I hope you like the food!"))

# ------------------------------------------------------------------ sentences
L = U.lesson("sentences", "বাক্য: পরিমাণ বলা", "Sentences: talking about amounts")
L.sentence("We need a lot of rice for the party.", "উই নিড আ লট অফ রাইস ফর দ্য পার্টি", "পার্টির জন্য আমাদের অনেক চাল লাগবে।",
           "Many kilos of rice are necessary for the party.",
           ("Fifty guests are coming, so we need a lot of rice for the party.", "পঞ্চাশজন মেহমান আসছেন, তাই পার্টির জন্য আমাদের অনেক চাল লাগবে।",
            "Fifty guests are coming, so many kilos of rice are necessary for the party."))
L.sentence("Add a few green chillies.", "অ্যাড আ ফিউ গ্রিন চিলিজ", "কয়েকটা কাঁচা মরিচ দিন।", "Put in three or four green chillies.",
           ("Add a few green chillies and some salt.", "কয়েকটা কাঁচা মরিচ আর একটু লবণ দিন।", "Put in three or four green chillies and some salt."))
L.sentence("Put a little oil in the pan.", "পুট আ লিটল অয়েল ইন দ্য প্যান", "প্যানে একটু তেল দিন।", "Use a small amount of oil in the pan.",
           ("First put a little oil in the pan.", "প্রথমে প্যানে একটু তেল দিন।", "First use a small amount of oil in the pan."))
L.sentence("There is too much salt in the dal.", "দেয়ার ইজ টু মাচ সল্ট ইন দ্য ডাল", "ডালে লবণ বেশি হয়ে গেছে।",
           "The dal is too salty; the amount of salt is more than right.",
           ("I can't eat it. There is too much salt in the dal.", "খেতে পারছি না। ডালে লবণ বেশি হয়ে গেছে।",
            "I can't eat it. The dal is too salty."), forms=["salty"])
L.sentence("There are too many people in the restaurant.", "দেয়ার আর টু মেনি পিপল ইন দ্য রেস্টুরেন্ট", "রেস্তোরাঁয় অনেক বেশি মানুষ।",
           "The restaurant is too full.",
           ("Let's go. There are too many people in the restaurant.", "চলো যাই। রেস্তোরাঁয় অনেক বেশি মানুষ।", "We can leave. The restaurant is too full."))
L.sentence("We don't have enough plates.", "উই ডোন্ট হ্যাভ ইনাফ প্লেটস", "আমাদের যথেষ্ট প্লেট নেই।", "The plates are not enough for everyone.",
           ("Ten guests are coming and we don't have enough plates.", "দশজন মেহমান আসছেন, আর আমাদের যথেষ্ট প্লেট নেই।",
            "Ten guests are coming and the number of plates is not enough."))

# ------------------------------------------------------------------ grammar
L = U.lesson(
    "grammar", "ব্যাকরণ: a lot of, a few, a little, too much, enough", "Grammar: a lot of, a few, a little, too much, enough",
    explain=(
        "১) অনেক: a lot of / lots of — গোনা যায় ও যায় না দুটোতেই: a lot of onions, a lot of rice। প্রশ্ন ও না-বাচকে much / many: "
        "We don't have much rice. Are there many people?\n"
        "২) কয়েকটা / একটু: a few + গোনা যায় এমন বহুবচন (a few chillies, a few people); a little + গোনা যায় না এমন (a little salt, a little oil)।\n"
        "৩) বেশি হয়ে গেছে (খারাপ): too much + গোনা যায় না (too much salt); too many + গোনা যায় (too many people)।\n"
        "৪) যথেষ্ট: enough + বিশেষ্য (enough plates, enough water) — কিন্তু বিশেষণের পরে: big enough, hot enough।\n"
        "৫) রেসিপির ধাপ: First, Next / Then, After that, Finally + হুকুমের রূপ (Cut, Add, Fry)।\n"
        "৬) সাধারণ ভুল: 'a few rice' (ঠিক: a little rice), 'too much people' (ঠিক: too many people), 'enough big' (ঠিক: big enough), "
        "'There are a lot of …' লিখতে পারেন, কিন্তু বলার সময় 'a lot of'-এর পরে বহুবচন খেয়াল করুন।",
        "1) Many / much: a lot of / lots of — with both countable and uncountable: a lot of onions, a lot of rice. In questions and "
        "negatives also much / many: We don't have much rice. Are there many people?\n"
        "2) Some, a small amount: a few + countable plural (a few chillies, a few people); a little + uncountable (a little salt, a "
        "little oil).\n"
        "3) More than is good: too much + uncountable (too much salt); too many + countable (too many people).\n"
        "4) Enough: enough + noun (enough plates, enough water) — but after an adjective: big enough, hot enough.\n"
        "5) Recipe steps: First, Next / Then, After that, Finally + the imperative (Cut, Add, Fry).\n"
        "6) Common mistakes: 'a few rice' (right: a little rice), 'too much people' (right: too many people), 'enough big' (right: big "
        "enough); after 'a lot of' check the plural."),
    table=[["countable", "a few · too many · many", "a few chillies, too many people, many plates"],
           ["uncountable", "a little · too much · much", "a little salt, too much oil, much rice"],
           ["both", "a lot of · enough", "a lot of onions, a lot of rice, enough water, enough plates"]])
L.phrase("a few onions · a little salt", "আ ফিউ অনিয়নস · আ লিটল সল্ট", "কয়েকটা (গোনা যায়) · একটু (গোনা যায় না)",
         "a small number of countable things, a small amount of uncountable things",
         ("Buy a few onions and a little garlic.", "কয়েকটা পেঁয়াজ আর একটু রসুন কেনো।", "Get three or four onions and some garlic."))
L.phrase("too much oil · too many chillies", "টু মাচ অয়েল · টু মেনি চিলিজ", "বেশি তেল · বেশি মরিচ (প্রয়োজনের চেয়ে বেশি)",
         "more than is good, for amounts or numbers",
         ("This curry has too many chillies.", "এই তরকারিতে মরিচ বেশি হয়ে গেছে।", "This curry is too hot; the number of chillies is too high."))
L.phrase("enough water · hot enough", "ইনাফ ওয়াটার · হট ইনাফ", "যথেষ্ট পানি · যথেষ্ট গরম (বিশেষণের পরে enough)",
         "as much as you need; after an adjective, enough comes second",
         ("Is the oil hot enough?", "তেল কি যথেষ্ট গরম হয়েছে?", "Is the oil at the right temperature now?"))
L.phrase("a lot of · lots of", "আ লট অফ · লটস অফ", "অনেক (গোনা যায় ও যায় না — দুটোতেই)", "a big number or amount",
         ("Bangladeshis eat lots of fish.", "বাংলাদেশিরা অনেক মাছ খান।", "People in Bangladesh eat a big amount of fish."))
L.gap("grammar", "a few বা a little লিখুন।", "Write a few or a little.", "Add ___ salt.", ["a little"],
      "লবণ গোনা যায় না → a little।", "Salt is uncountable → a little.")
L.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["There are too much people.", "There are too many people.", "There is too many people."], 1,
      "people গোনা যায় → too many।", "people is countable → too many.")
L.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["The room is enough big.", "The room is big enough.", "The room is enough of big."], 1,
      "বিশেষণের পরে enough: big enough।", "enough after an adjective: big enough.")
L.gap("grammar", "too much বা too many লিখুন।", "Write too much or too many.", "Don't put ___ sugar in my tea.", ["too much"],
      "চিনি গোনা যায় না → too much।", "Sugar is uncountable → too much.")

# ------------------------------------------------------------------ reading
L = U.lesson(
    "reading", "পড়া: সহজ খিচুড়ির রেসিপি", "Reading: an easy khichuri recipe",
    text=("EASY KHICHURI (for 4 people)\nYou need: 2 cups of rice, 1 cup of moong dal, 2 onions, a few green chillies, a little "
          "garlic and ginger, 1 spoon of turmeric, salt, 3 spoons of oil and 6 cups of water.\n"
          "First wash the rice and the dal. Next cut the onions and the chillies. Then put the oil in a big pan and fry the onions "
          "for five minutes. After that add the garlic, the ginger and the turmeric and mix well. Add the rice and the dal, and fry "
          "everything for two minutes. Then add the water and the salt. Cook on a low heat for about 25 minutes. Don't add too much "
          "water, or the khichuri will be too soft. Finally add the green chillies.\nServe it hot with fried eggs or beef curry. It "
          "is perfect on a rainy day!",
          "সহজ খিচুড়ি (৪ জনের জন্য)\nযা লাগবে: ২ কাপ চাল, ১ কাপ মুগ ডাল, ২টা পেঁয়াজ, কয়েকটা কাঁচা মরিচ, একটু রসুন আর আদা, ১ চামচ হলুদ, লবণ, "
          "৩ চামচ তেল আর ৬ কাপ পানি।\nপ্রথমে চাল আর ডাল ধুয়ে নিন। এরপর পেঁয়াজ আর মরিচ কাটুন। তারপর একটা বড় প্যানে তেল দিয়ে পেঁয়াজ পাঁচ মিনিট ভাজুন। "
          "এরপর রসুন, আদা আর হলুদ দিয়ে ভালো করে মেশান। চাল আর ডাল দিয়ে সব দুই মিনিট ভাজুন। তারপর পানি আর লবণ দিন। কম আঁচে প্রায় ২৫ মিনিট রান্না করুন। "
          "বেশি পানি দেবেন না, নইলে খিচুড়ি বেশি নরম হয়ে যাবে। সবশেষে কাঁচা মরিচ দিন।\nডিম ভাজা বা গরুর মাংসের সাথে গরম গরম পরিবেশন করুন। বৃষ্টির দিনে একদম উপযুক্ত!",
          "A khichuri recipe for four: wash rice and moong dal, fry onions, add garlic, ginger and turmeric, fry the rice and dal, add "
          "water and salt, cook on a low heat for about 25 minutes (not too much water), add green chillies and serve hot."))
L.noun("ginger", "জিঞ্জার", "আদা", "a root with a hot taste, used in cooking and tea",
       ("Ginger tea is good for a cold.", "ঠান্ডা লাগলে আদা-চা ভালো।", "Tea with this hot root helps when you have a cold."), plural="-")
L.noun("turmeric", "টারমারিক", "হলুদ (মসলা)", "a yellow spice used in most Bangladeshi curries",
       ("Add a spoon of turmeric to the curry.", "তরকারিতে এক চামচ হলুদ দিন।", "Put a spoonful of the yellow spice in the curry."), plural="-")
L.adj("soft", "সফট", "নরম", "easy to press",
      ("The rice is too soft.", "ভাতটা বেশি নরম হয়ে গেছে।", "The rice is easy to press; it is cooked too long."))
L.verb("serve", "সার্ভ", "পরিবেশন করা", "to give food to people at a meal",
       ("Serve the khichuri hot.", "খিচুড়ি গরম গরম পরিবেশন করুন।", "Give people the khichuri while it is hot."),
       s3="serves", ing="serving", past="served", forms=["khichuri"])
L.tf("reading", "খিচুড়িতে ৬ কাপ পানি লাগে।", "The khichuri needs 6 cups of water.", True,
     "6 cups of water — উপকরণের তালিকায় আছে।", "6 cups of water — in the list.")
L.mcq("reading", "পেঁয়াজ কতক্ষণ ভাজতে হবে?", "How long do you fry the onions?", ["two minutes", "five minutes", "25 minutes"], 1,
      "fry the onions for five minutes।", "fry the onions for five minutes.")
L.mcq("reading", "বেশি পানি দিলে কী হবে?", "What happens if you add too much water?",
      ["The khichuri will be too soft.", "The khichuri will be too spicy.", "The khichuri will be cold."], 0,
      "or the khichuri will be too soft।", "or the khichuri will be too soft.")

# ------------------------------------------------------------------ listening
L = U.lesson(
    "listening", "শোনা: রেস্তোরাঁয় অর্ডার", "Listening: ordering in a restaurant",
    script=[
        ("A", "Good evening. Are you ready to order?", "শুভ সন্ধ্যা। অর্ডার দেবেন?", "Good evening. Do you know what you want to eat?"),
        ("B", "Yes. I'll have the beef tehari, but not too spicy, please.", "জি। আমি গরুর মাংসের তেহারি নেব, কিন্তু বেশি ঝাল দেবেন না।",
         "Yes. My order is the beef tehari, with only a little chilli, please."),
        ("C", "And I'd like the vegetable khichuri. Is there any meat in it?", "আর আমি সবজি খিচুড়ি চাই। এতে কি মাংস আছে?",
         "And my choice is the vegetable khichuri. Does it have meat?"),
        ("A", "No, it's vegetarian. Would you like anything to drink?", "না, এটা নিরামিষ। কিছু পান করবেন?", "No, it has no meat or fish. Do you want a drink?"),
        ("B", "Two glasses of borhani and a bottle of water, please.", "দুই গ্লাস বোরহানি আর এক বোতল পানি দিন।", "Borhani for two and one bottle of water, please."),
        ("A", "Sorry, we haven't got enough borhani tonight. Would you like lassi?", "দুঃখিত, আজ রাতে যথেষ্ট বোরহানি নেই। লাচ্ছি নেবেন?",
         "Sorry, the borhani is nearly finished tonight. Do you want lassi?"),
        ("B", "OK, two lassis. And can we have the bill at the end, please?", "ঠিক আছে, দুটো লাচ্ছি। আর শেষে বিলটা দেবেন?",
         "Fine, lassi for two. And please bring the price paper at the end."),
    ])
L.noun("bottle", "বটল", "বোতল", "a tall glass or plastic thing for water or drinks",
       ("A bottle of water is twenty taka.", "এক বোতল পানি বিশ টাকা।", "Water in a plastic container costs twenty taka."), plural="bottles")
L.phrase("anything to drink", "এনিথিং টু ড্রিংক", "পান করার মতো কিছু", "any drink",
         ("Would you like anything to drink?", "কিছু পান করবেন?", "Do you want a drink?"))
L.phrase("at the end", "অ্যাট দ্য এন্ড", "শেষে", "when everything else is finished",
         ("We had tea at the end of the meal.", "খাওয়ার শেষে আমরা চা খেয়েছিলাম।", "When the meal was finished we had tea."))
L.listen("শুনুন: প্রথম লোকটা কী অর্ডার দিল?", "Listen: what does the first man order?",
         "Yes. I'll have the beef tehari, but not too spicy, please.", ["chicken biryani", "beef tehari", "vegetable khichuri"], 1,
         "I'll have the beef tehari।", "I'll have the beef tehari.")
L.listen("শুনুন: সবজি খিচুড়িতে কি মাংস আছে?", "Listen: is there meat in the vegetable khichuri?",
         "No, it's vegetarian. Would you like anything to drink?", ["Yes, a little.", "No, it's vegetarian.", "Yes, chicken."], 1,
         "No, it's vegetarian — নিরামিষ।", "No, it's vegetarian.")
L.listen("শুনুন: শেষে তারা কী পান করবে?", "Listen: what will they drink in the end?",
         "OK, two lassis. And can we have the bill at the end, please?", ["borhani", "lassi", "tea"], 1,
         "two lassis — বোরহানি শেষ, তাই লাচ্ছি।", "two lassis — there is not enough borhani.")

# ------------------------------------------------------------------ writing
L = U.lesson(
    "writing", "লেখা: আমার প্রিয় খাবারের রেসিপি", "Writing: a recipe for my favourite dish",
    task=("আপনার প্রিয় একটা সহজ খাবারের রেসিপি লিখুন (প্রায় ৬০ শব্দ): কী কী লাগবে (a few, a little, পরিমাণসহ), তারপর ধাপগুলো "
          "(First, Next, Then, After that, Finally) হুকুমের রূপে, আর একটা সতর্কতা (Don't add too much …)।",
          "Write a recipe for a simple dish you love (about 60 words): what you need (a few, a little, with amounts), then the steps "
          "(First, Next, Then, After that, Finally) in the imperative, and one warning (Don't add too much …)."),
    min_words=60,
    checks=[(["you need", "ingredients"], "উপকরণের তালিকা", "A list of what you need"),
            (["a few", "a little", "cups", "spoon"], "পরিমাণ লিখেছেন", "You gave amounts"),
            (["first"], "First দিয়ে শুরু", "You started with First"),
            (["then", "next", "after that"], "ধাপের শব্দ", "Step words"),
            (["too much", "too many", "enough"], "too much / enough", "too much / enough")],
    model=("EGG CURRY (for 2)\nYou need: 4 eggs, 2 onions, a few green chillies, a little garlic, 1 spoon of turmeric, salt and 2 "
           "spoons of oil.\nFirst boil the eggs for ten minutes. Next cut the onions. Then fry the onions in the oil. After that add "
           "the garlic, the turmeric and a little water. Add the eggs and cook for five minutes. Don't add too much salt. Finally add "
           "the chillies and serve with rice.",
           "ডিমের তরকারি (২ জনের জন্য)\nযা লাগবে: ৪টা ডিম, ২টা পেঁয়াজ, কয়েকটা কাঁচা মরিচ, একটু রসুন, ১ চামচ হলুদ, লবণ আর ২ চামচ তেল।\n"
           "প্রথমে ডিমগুলো দশ মিনিট সেদ্ধ করুন। এরপর পেঁয়াজ কাটুন। তারপর তেলে পেঁয়াজ ভাজুন। এরপর রসুন, হলুদ আর একটু পানি দিন। ডিমগুলো দিয়ে "
           "পাঁচ মিনিট রান্না করুন। বেশি লবণ দেবেন না। সবশেষে মরিচ দিয়ে ভাতের সাথে পরিবেশন করুন।",
           "An egg curry for two: boil the eggs, cut and fry the onions, add garlic, turmeric and a little water, cook the eggs for five "
           "minutes, go easy on the salt and serve with rice and chillies."))
L.sentence("Boil the eggs for ten minutes.", "বয়েল দ্য এগস ফর টেন মিনিটস", "ডিমগুলো দশ মিনিট সেদ্ধ করুন।",
           "Cook the eggs in very hot water for a time of ten minutes.",
           ("First boil the eggs for ten minutes.", "প্রথমে ডিমগুলো দশ মিনিট সেদ্ধ করুন।", "Step one: cook the eggs in very hot water for ten minutes."))
L.sentence("Don't add too much salt.", "ডোন্ট অ্যাড টু মাচ সল্ট", "বেশি লবণ দেবেন না।", "Do not put in more salt than is good.",
           ("Taste the curry, and don't add too much salt.", "তরকারিটা চেখে দেখুন, আর বেশি লবণ দেবেন না।",
            "Taste the curry, and do not put in more salt than is good."))

# ------------------------------------------------------------------ speaking
L = U.lesson(
    "speaking", "বলা: রেস্তোরাঁয় খাবার অর্ডার", "Speaking: ordering food in a restaurant",
    task=("জোরে বলুন (আপনি অতিথি): কতজনের টেবিল চান বলুন, মেনু চান, একটা প্রধান খাবার ও একটা পানীয় অর্ডার দিন (I'll have … / I'd like …), "
          "ঝাল বা লবণ নিয়ে একটা অনুরোধ করুন (not too spicy / a little …), একটা সমস্যা ভদ্রভাবে বলুন, আর শেষে বিল চান।",
          "Say aloud (you are the guest): ask for a table for a number of people, ask for the menu, order a main dish and a drink "
          "(I'll have … / I'd like …), make one request about chilli or salt (not too spicy / a little …), politely mention one problem, "
          "and ask for the bill."),
    checks=[(["a table for"], "টেবিল চেয়েছেন", "You asked for a table"),
            (["menu"], "মেনু চেয়েছেন", "You asked for the menu"),
            (["i'll have", "i'd like", "i would like"], "অর্ডার দিয়েছেন", "You ordered"),
            (["not too spicy", "a little", "too much", "too many"], "পরিমাণ নিয়ে অনুরোধ", "A request about amounts"),
            (["the bill"], "বিল চেয়েছেন", "You asked for the bill")],
    model=("Good evening. A table for two, please. Could we see the menu? I'll have the chicken biryani, but not too spicy, please. "
           "And I'd like a glass of borhani. Excuse me, there isn't enough salt in my soup. Could I have a little salt? Thank you. "
           "Can I have the bill, please?",
           "শুভ সন্ধ্যা। দুজনের জন্য একটা টেবিল দিন। মেনুটা দেখতে পারি? আমি মুরগির বিরিয়ানি নেব, কিন্তু বেশি ঝাল দেবেন না। আর এক গ্লাস বোরহানি চাই। "
           "শুনছেন, আমার স্যুপে লবণ কম হয়েছে। একটু লবণ দেবেন? ধন্যবাদ। বিলটা দেবেন?",
           "The guest asks for a table for two and the menu, orders chicken biryani (not too spicy) and borhani, asks for a little salt "
           "for the soup and asks for the bill."))
L.sentence("There isn't enough salt in my soup.", "দেয়ার ইজন্ট ইনাফ সল্ট ইন মাই স্যুপ", "আমার স্যুপে যথেষ্ট লবণ নেই।",
           "The salt in my soup is not enough.",
           ("Excuse me, there isn't enough salt in my soup.", "শুনছেন, আমার স্যুপে যথেষ্ট লবণ নেই।", "Sorry, my soup does not have the right amount of salt."))
L.phrase("Could we see the menu?", "কুড উই সি দ্য মেনু", "মেনুটা দেখতে পারি?", "Please may we look at the list of food?",
         ("Good evening. Could we see the menu?", "শুভ সন্ধ্যা। মেনুটা দেখতে পারি?", "Good evening. Please may we look at the list of food?"))

# ------------------------------------------------------------------ unit test
T = U.test
T.mcq("vocab", "'fry' মানে কী?", "What does 'fry' mean?", ["ভাজা / cook in hot oil", "সেদ্ধ করা / cook in hot water", "কাটা / cut"], 0,
      "fry = তেলে ভাজা।", "fry = cook in hot oil.")
T.mcq("vocab", "রেস্তোরাঁয় খাবারের তালিকাকে বলে …", "The list of food in a restaurant is the …", ["bill", "menu", "tip"], 1,
      "menu = খাবারের তালিকা।", "menu.")
T.mcq("vocab", "খিদে পেলে আপনি …", "When you want to eat, you are …", ["thirsty", "hungry", "full"], 1,
      "hungry = ক্ষুধার্ত।", "hungry = wanting to eat.")
T.gap("grammar", "a few বা a little লিখুন।", "Write a few or a little.", "I need ___ eggs for the cake.", ["a few"],
      "ডিম গোনা যায় → a few।", "Eggs are countable → a few.")
T.gap("grammar", "too much বা too many লিখুন।", "Write too much or too many.", "There are ___ chillies in this curry!", ["too many"],
      "মরিচ গোনা যায় → too many।", "Chillies are countable → too many.")
T.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["Add a few oil.", "Add a little oil.", "Add a many oil."], 1,
      "তেল গোনা যায় না → a little।", "Oil is uncountable → a little.")
T.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["Is the water enough hot?", "Is the water hot enough?", "Is enough the water hot?"], 1,
      "বিশেষণের পরে enough।", "enough after the adjective.")
T.listen("শুনুন: কয় মিনিট ভাজতে হবে?", "Listen: how many minutes should you fry it?", "Fry the onions for about seven minutes.",
         ["five minutes", "seven minutes", "seventeen minutes"], 1, "about seven minutes — প্রায় সাত মিনিট।", "about seven minutes.")
T.listen("শুনুন: মহিলা কী অর্ডার দিলেন?", "Listen: what does the woman order?", "I'll have the fish curry and a little rice, please.",
         ["chicken curry", "fish curry", "beef curry"], 1, "I'll have the fish curry।", "I'll have the fish curry.")
T.listen("শুনুন: খাবারে কী সমস্যা?", "Listen: what is wrong with the food?", "Excuse me, there's too much salt in my dal.",
         ["It's cold.", "There's too much salt.", "It's too spicy."], 1, "too much salt — লবণ বেশি।", "too much salt.")
T.tf("reading", "পড়ুন: 'Menu — Chicken biryani 250 taka. Beef tehari 220 taka.' — তেহারি বিরিয়ানির চেয়ে সস্তা।",
     "Read: 'Menu — Chicken biryani 250 taka. Beef tehari 220 taka.' — The tehari is cheaper than the biryani.", True,
     "২২০ টাকা < ২৫০ টাকা।", "220 taka is less than 250 taka.")
T.mcq("reading", "পড়ুন: 'First wash the rice. Then boil it for 15 minutes.' — চাল ধোয়ার পরে কী করবেন?",
      "Read: 'First wash the rice. Then boil it for 15 minutes.' — What do you do after washing the rice?",
      ["fry it", "boil it", "cut it"], 1, "Then boil it।", "Then boil it.")
T.type("writing", "ইংরেজিতে লিখুন: 'বিলটা দেবেন?' (Can I have …)", "Write in English: 'Please bring the price paper.' (start with Can I have)",
       ["Can I have the bill, please?", "Can I have the bill please?", "Can I have the bill?"], "Can I have the bill, please?", "Can I have the bill, please?")
T.order("writing", "শব্দ সাজিয়ে বাক্য বানান।", "Put the words in order to make a sentence.",
        ["Add", "a", "little", "salt", "to", "the", "rice."], "হুকুম + a little + জিনিস + বাকিটা।", "Imperative + a little + thing + the rest.")

if __name__ == "__main__":
    U.save()
