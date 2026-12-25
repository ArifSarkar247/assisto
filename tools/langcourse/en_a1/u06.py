from enlib import Unit

U = Unit(6, "বাজারে: খাবার ও কেনাকাটা", "At the bazaar: food and shopping",
         "খাবার ও পানীয়ের নাম বলতে পারবেন, বাজারে দাম জিজ্ঞেস করতে ও টাকায় দাম বুঝতে পারবেন (How much is …?), ভদ্রভাবে জিনিস "
         "চাইতে পারবেন (Can I have …?), কেজি ও আধা কেজি বলতে পারবেন, আর গোনা যায় ও গোনা যায় না এমন শব্দের সাথে some, any, "
         "how much ও how many ঠিকভাবে ব্যবহার করতে পারবেন।",
         "Name food and drinks, ask for prices at the bazaar and understand prices in taka (How much is …?), ask for things "
         "politely (Can I have …?), say a kilo and half a kilo, and use some, any, how much and how many correctly with "
         "countable and uncountable words.")

# ------------------------------------------------------------------ vocab 1: food and drink
L = U.lesson("vocab", "শব্দ: খাবার ও পানীয়", "Words: food and drink",
             intro=("ভাত, মাছ, ডাল — প্রতিদিনের খাবারের ইংরেজি নাম শিখুন। খেয়াল করুন: rice, milk, sugar, tea, bread গোনা যায় না, "
                    "তাই এদের শেষে -s হয় না।",
                    "Rice, fish, dal — learn the English names of everyday food. Note: rice, milk, sugar, tea and bread are "
                    "uncountable, so they never take -s."))
L.noun("rice", "রাইস", "ভাত, চাল", "the grain we cook and eat with curry; the main food in Bangladesh",
       ("Rice is cheap today.", "আজ চালের দাম কম।", "Today you pay less for rice."))
L.noun("fish", "ফিশ", "মাছ", "an animal from the river or sea that we eat",
       ("I buy fish at the bazaar.", "আমি বাজার থেকে মাছ কিনি।", "I get fish from the market."), plural="fish")
L.noun("chicken", "চিকেন", "মুরগি, মুরগির মাংস", "a farm bird; also its meat",
       ("Chicken is expensive this week.", "এই সপ্তাহে মুরগির দাম বেশি।", "You pay a lot for chicken now."), plural="chickens")
L.noun("egg", "এগ", "ডিম", "a round food from a hen",
       ("Can I have twelve eggs, please?", "আমাকে বারোটা ডিম দেবেন, দয়া করে?", "Please may I buy a dozen eggs?"), plural="eggs")
L.noun("dal", "ডাল", "ডাল", "lentils, cooked like a thick soup",
       ("My mother cooks dal every day.", "আমার মা প্রতিদিন ডাল রান্না করেন।", "Mum makes lentil soup each day."))
L.noun("vegetable", "ভেজিটেবল", "সবজি", "a plant we cook or eat, like a potato or an onion",
       ("Fresh vegetables are good for you.", "তাজা সবজি আপনার জন্য ভালো।", "New green food from the farm is healthy."),
       plural="vegetables")
L.noun("potato", "পটেটো", "আলু", "a round vegetable from under the ground",
       ("Two kilos of potatoes, please.", "দুই কেজি আলু দিন, দয়া করে।", "I would like 2 kg of potatoes."), plural="potatoes")
L.noun("onion", "অনিয়ন", "পেঁয়াজ", "a vegetable with a strong smell that can make you cry",
       ("Onions are expensive now.", "এখন পেঁয়াজের দাম বেশি।", "You pay a lot for onions at the moment."), plural="onions")
L.noun("fruit", "ফ্রুট", "ফল", "food from a tree or plant, like a mango or a banana",
       ("I eat fruit after lunch.", "আমি দুপুরের খাবারের পরে ফল খাই।", "After my midday meal I have a mango or a banana."),
       plural="fruit")
L.noun("mango", "ম্যাঙ্গো", "আম", "a sweet yellow summer fruit",
       ("These mangoes are from Rajshahi.", "এই আমগুলো রাজশাহীর।", "This fruit comes from Rajshahi."), plural="mangoes")
L.noun("banana", "বানানা", "কলা", "a long yellow fruit",
       ("Six bananas, please.", "ছয়টা কলা দিন, দয়া করে।", "I would like half a dozen bananas."), plural="bananas")
L.noun("tea", "টি", "চা", "a hot drink made with leaves and water",
       ("I drink tea with milk and sugar.", "আমি দুধ-চিনি দিয়ে চা খাই।", "My tea has milk and sugar in it."))
L.noun("milk", "মিল্ক", "দুধ", "the white drink that comes from a cow",
       ("We need milk for the tea.", "চায়ের জন্য আমাদের দুধ লাগবে।", "We must get milk to make tea."))
L.noun("sugar", "সুগার", "চিনি", "the sweet white thing you put in tea",
       ("No sugar, please.", "চিনি দেবেন না, দয়া করে।", "Please give me my tea with no sugar."))
L.noun("bread", "ব্রেড", "পাউরুটি, রুটি", "food made from flour and baked in an oven",
       ("I eat bread and eggs for breakfast.", "আমি নাশতায় রুটি আর ডিম খাই।", "My morning meal is bread with eggs."))
L.verb("drink", "ড্রিংক", "পান করা, খাওয়া (পানীয়)", "to take water, tea or milk into your mouth",
       ("We drink tea in the evening.", "আমরা সন্ধ্যায় চা খাই।", "Each evening we have tea."), s3="drinks", ing="drinking", past="drank")

# ------------------------------------------------------------------ vocab 2: at the bazaar
L = U.lesson("vocab", "শব্দ: বাজারে কেনাকাটা", "Words: shopping at the bazaar",
             intro=("বাজারে দাম বলা হয় টাকায়, ওজন কেজিতে। ইংরেজিতে taka-র শেষে -s হয় না: fifty taka (fifty takas নয়)।",
                    "At the bazaar prices are in taka and weight is in kilos. In English taka takes no -s: fifty taka, "
                    "not fifty takas."))
L.noun("bazaar", "বাজার", "বাজার", "a place with many small shops where people buy food",
       ("I go to the bazaar on Friday.", "আমি শুক্রবারে বাজারে যাই।", "Each Friday I visit the market."), plural="bazaars")
L.noun("litre", "লিটার", "লিটার", "a measure for milk, water or oil",
       ("One litre of milk is ninety taka.", "এক লিটার দুধ নব্বই টাকা।", "You pay 90 taka for a litre of milk."), plural="litres")
L.phrase("half a kilo", "হাফ আ কিলো", "আধা কেজি", "five hundred grams",
         ("Half a kilo of onions, please.", "আধা কেজি পেঁয়াজ দিন, দয়া করে।", "I would like 500 grams of onions."))
L.noun("cup", "কাপ", "কাপ", "a small bowl with a handle for tea",
       ("Two cups of tea, please.", "দুই কাপ চা দিন, দয়া করে।", "I would like tea for two people."), plural="cups")
L.noun("note", "নোট", "টাকার নোট", "a piece of paper money",
       ("I only have a one thousand taka note.", "আমার কাছে শুধু এক হাজার টাকার নোট আছে।", "My smallest money is a 1,000 taka note."),
       plural="notes")
L.verb("sell", "সেল", "বিক্রি করা", "to give something to someone who pays you for it",
       ("This shop sells fish and chicken.", "এই দোকানে মাছ আর মুরগি বিক্রি হয়।", "You can get fish and chicken in this shop."),
       s3="sells", ing="selling", past="sold")
L.verb("cost", "কস্ট", "দাম হওয়া", "to have a price",
       ("Mangoes cost more in June.", "জুন মাসে আমের দাম বেশি হয়।", "In June you pay more for mangoes."),
       s3="costs", ing="costing", past="cost")
L.verb("need", "নিড", "দরকার হওয়া, লাগা", "to have to get something because you must have it",
       ("We need rice and dal.", "আমাদের চাল আর ডাল লাগবে।", "We must buy rice and dal."), s3="needs", ing="needing", past="needed")
L.adj("ripe", "রাইপ", "পাকা (ফল)", "ready to eat, soft and sweet",
      ("These bananas are ripe.", "এই কলাগুলো পাকা।", "This fruit is soft and ready to eat."))
L.adj("sweet", "সুইট", "মিষ্টি", "tasting like sugar",
      ("Mangoes from Rajshahi are very sweet.", "রাজশাহীর আম খুব মিষ্টি।", "Rajshahi mangoes taste like sugar."))
L.adj("fresh", "ফ্রেশ", "তাজা", "new and good, just from the farm or the river",
      ("Is the fish fresh?", "মাছটা কি তাজা?", "Did the fish come from the river today?"))
L.noun("bag", "ব্যাগ", "ব্যাগ, থলে", "a thing you carry your shopping in",
       ("Can I have a bag, please?", "আমাকে একটা ব্যাগ দেবেন, দয়া করে?", "Please may I get a bag to carry these?"), plural="bags")
L.noun("packet", "প্যাকেট", "প্যাকেট", "a small paper or plastic box or bag for food",
       ("Can I have a packet of tea?", "আমাকে এক প্যাকেট চা দেবেন?", "Please may I buy one pack of tea?"), plural="packets")
L.noun("dozen", "ডজন", "ডজন (১২টা)", "a group of twelve",
       ("A dozen eggs is one hundred and fifty taka.", "এক ডজন ডিম ১৫০ টাকা।", "Twelve eggs cost 150 taka."), plural="dozens")

# ------------------------------------------------------------------ phrases
L = U.lesson("phrases", "বাক্যাংশ: দাম জিজ্ঞেস করা ও দরদাম", "Phrases: asking prices and bargaining")
L.phrase("How much is this?", "হাউ মাচ ইজ দিস", "এটার দাম কত?", "What is the price of this?",
         ("Excuse me, how much is this fish?", "শুনছেন, এই মাছটার দাম কত?", "Sorry, what is the price of this fish?"))
L.phrase("How much are the mangoes?", "হাউ মাচ আর দ্য ম্যাঙ্গোজ", "আমগুলোর দাম কত?", "What do the mangoes cost?",
         ("How much are the mangoes today?", "আজ আমগুলোর দাম কত?", "What is the price of the mangoes now?"))
L.phrase("It's sixty taka a kilo.", "ইটস সিক্সটি টাকা আ কিলো", "কেজি ষাট টাকা।", "One kilogram costs 60 taka.",
         ("The onions? It's sixty taka a kilo.", "পেঁয়াজ? কেজি ষাট টাকা।", "The onions cost 60 taka per kilogram."))
L.phrase("Can I have some rice, please?", "ক্যান আই হ্যাভ সাম রাইস, প্লিজ", "আমাকে একটু ভাত দেবেন, দয়া করে?", "Please may I get some rice?",
         ("Can I have some rice and dal, please?", "আমাকে একটু ভাত আর ডাল দেবেন, দয়া করে?", "Please may I get some rice and dal?"))
L.phrase("Is that your best price?", "ইজ দ্যাট ইওর বেস্ট প্রাইস", "এটাই কি শেষ দাম?", "Can you give me a lower price than that?",
         ("Five hundred taka? Is that your best price?", "পাঁচশো টাকা? এটাই কি শেষ দাম?", "500 taka? Can you give me a lower price?"))
L.phrase("Can you make it cheaper?", "ক্যান ইউ মেক ইট চিপার", "একটু কমানো যায়?", "Can you lower the price a little? (bargaining)",
         ("It's a lot. Can you make it cheaper?", "অনেক দাম। একটু কমানো যায়?", "That is high. Can you lower the price?"))
L.phrase("Here's your change.", "হিয়ার্স ইওর চেঞ্জ", "এই নিন আপনার ফেরত টাকা।", "This is the money you get back.",
         ("Thank you. Here's your change.", "ধন্যবাদ। এই নিন আপনার ফেরত টাকা।", "Thanks. This is the money you get back."))
L.phrase("Anything else?", "এনিথিং এলস", "আর কিছু লাগবে?", "Do you want more things?",
         ("Anything else? No, thank you.", "আর কিছু লাগবে? না, ধন্যবাদ।", "Do you want more? Not today, thanks."))
L.phrase("I'd like half a kilo of dal.", "আইড লাইক হাফ আ কিলো অফ ডাল", "আমাকে আধা কেজি ডাল দিন।", "Please give me 500 grams of lentils.",
         ("I'd like half a kilo of dal and one kilo of rice.", "আমাকে আধা কেজি ডাল আর এক কেজি চাল দিন।",
          "Please give me 500 g of dal and 1 kg of rice."))
L.phrase("Do you have fresh fish?", "ডু ইউ হ্যাভ ফ্রেশ ফিশ", "আপনার কাছে কি তাজা মাছ আছে?", "Is there any fresh fish in your shop?",
         ("Do you have fresh fish today?", "আজ কি তাজা মাছ আছে?", "Is there fresh fish in your shop today?"))

# ------------------------------------------------------------------ sentences
L = U.lesson("sentences", "বাক্য: বাজারের কেনাকাটা", "Sentences: shopping at the bazaar")
L.sentence("I go to the bazaar every Friday.", "আই গো টু দ্য বাজার এভ্রি ফ্রাইডে", "আমি প্রতি শুক্রবার বাজারে যাই।",
           "Each Friday I visit the market.",
           ("I go to the bazaar every Friday with my friend Rafi.", "আমি প্রতি শুক্রবার বন্ধু রাফির সাথে বাজারে যাই।",
            "Each Friday my friend Rafi and I visit the market."))
L.sentence("We need some onions and potatoes.", "উই নিড সাম অনিয়নস অ্যান্ড পটেটোজ", "আমাদের কিছু পেঁয়াজ আর আলু লাগবে।",
           "We must buy a few onions and potatoes.",
           ("We need some onions and potatoes for dinner.", "রাতের খাবারের জন্য আমাদের কিছু পেঁয়াজ আর আলু লাগবে।",
            "We must buy a few onions and potatoes to cook the evening meal."))
L.sentence("There isn't any milk at home.", "দেয়ার ইজন্ট এনি মিল্ক অ্যাট হোম", "বাসায় একটুও দুধ নেই।", "We have no milk in the house.",
           ("There isn't any milk at home, so I buy some.", "বাসায় একটুও দুধ নেই, তাই আমি কিনি।", "We have no milk in the house, so I get some."))
L.sentence("Fish is expensive this week.", "ফিশ ইজ এক্সপেনসিভ দিস উইক", "এই সপ্তাহে মাছের দাম বেশি।", "You pay a lot for fish these days.",
           ("Fish is expensive this week, but chicken is cheap.", "এই সপ্তাহে মাছের দাম বেশি, কিন্তু মুরগি সস্তা।",
            "You pay a lot for fish these days, but little for chicken."))
L.sentence("I pay with bKash at the bazaar.", "আই পে উইথ বিকাশ অ্যাট দ্য বাজার", "আমি বাজারে বিকাশে টাকা দিই।",
           "In the market I use my bKash wallet for payments.",
           ("I pay with bKash at the bazaar and at the shop.", "আমি বাজারে আর দোকানে বিকাশে টাকা দিই।",
            "In the market and in shops I use my bKash wallet."))
L.sentence("How many eggs do you need?", "হাউ মেনি এগস ডু ইউ নিড", "আপনার কয়টা ডিম লাগবে?", "What number of eggs do you want?",
           ("How many eggs do you need this week?", "এই সপ্তাহে আপনার কয়টা ডিম লাগবে?", "What number of eggs do you want for this week?"))
L.sentence("How much rice do we have?", "হাউ মাচ রাইস ডু উই হ্যাভ", "আমাদের কতটুকু চাল আছে?", "What amount of rice is in the house?",
           ("How much rice do we have at home?", "বাসায় আমাদের কতটুকু চাল আছে?", "What amount of rice is in our house?"))
L.sentence("My mother buys fresh vegetables every morning.", "মাই মাদার বাইজ ফ্রেশ ভেজিটেবলস এভ্রি মর্নিং",
           "আমার মা প্রতিদিন সকালে তাজা সবজি কেনেন।", "Mum gets new vegetables from the market each morning.",
           ("My mother buys fresh vegetables every morning at the bazaar.", "আমার মা প্রতিদিন সকালে বাজার থেকে তাজা সবজি কেনেন।",
            "Mum gets new vegetables from the market each morning."))

# ------------------------------------------------------------------ grammar: countable / uncountable
L = U.lesson(
    "grammar", "ব্যাকরণ: গোনা যায় ও যায় না — some, any, how much, how many",
    "Grammar: countable and uncountable — some, any, how much, how many",
    explain=(
        "১) গোনা যায় এমন জিনিস (countable): an egg, two eggs; a mango, three mangoes। একটা হলে a/an, একের বেশি হলে শেষে -s/-es।\n"
        "২) গোনা যায় না এমন জিনিস (uncountable): rice, water, milk, sugar, tea, bread, money। এদের শেষে -s হয় না, আগে a/an বসে না। "
        "বাংলাভাষীদের সাধারণ ভুল: 'two rices', 'breads', 'a rice'। পরিমাণ বলতে মাপের শব্দ লাগে: a kilo of rice, a cup of tea, "
        "two kilos of sugar।\n"
        "৩) some = কিছু, হ্যাঁ-বোধক বাক্যে: I need some eggs. We have some milk.\n"
        "৪) any = কোনো / একটুও, না-বোধক বাক্যে ও প্রশ্নে: We don't have any sugar. Do you have any fish?\n"
        "৫) কয়টা (গোনা যায়) = How many + বহুবচন: How many eggs? কতটুকু (গোনা যায় না) = How much: How much rice? "
        "দাম জানতে How much is …? 'How much eggs' ভুল, 'How many eggs' ঠিক।\n"
        "৬) টাকা গোনার শব্দ হলেও taka-র শেষে -s হয় না: fifty taka।",
        "1) Countable things: an egg, two eggs; a mango, three mangoes. For one use a/an; for more than one add -s/-es.\n"
        "2) Uncountable things: rice, water, milk, sugar, tea, bread, money. They take no -s and no a/an. Common Bangla-"
        "speaker mistakes: 'two rices', 'breads', 'a rice'. To give an amount use a measure word: a kilo of rice, a cup of "
        "tea, two kilos of sugar.\n"
        "3) some = a number or an amount, in positive sentences: I need some eggs. We have some milk.\n"
        "4) any = in negative sentences and questions: We don't have any sugar. Do you have any fish?\n"
        "5) How many + plural for things you count: How many eggs? How much for things you measure: How much rice? "
        "For a price: How much is …? 'How much eggs' is wrong; 'How many eggs' is right.\n"
        "6) taka never takes -s: fifty taka."),
    table=[["countable", "an egg", "two eggs", "How many eggs?"],
           ["uncountable", "rice", "a kilo of rice", "How much rice?"],
           ["some / any", "I need some milk.", "We don't have any milk.", "Do you have any milk?"]])
L.phrase("an egg · two eggs", "অ্যান এগ · টু এগস", "একটা ডিম · দুটো ডিম (গোনা যায়)", "countable: a or an for one, -s for more",
         ("I eat an egg and two bananas.", "আমি একটা ডিম আর দুটো কলা খাই।", "I have one egg and a pair of bananas."))
L.phrase("rice · water · milk", "রাইস · ওয়াটার · মিল্ক", "চাল/ভাত · পানি · দুধ — এগুলো গোনা যায় না",
         "uncountable: these words stay without -s and without a/an",
         ("We need rice, water and milk.", "আমাদের চাল, পানি আর দুধ লাগবে।", "We must buy rice, water and milk."))
L.phrase("a kilo of rice · a cup of tea", "আ কিলো অফ রাইস · আ কাপ অফ টি", "এক কেজি চাল · এক কাপ চা (মাপের শব্দ দিয়ে)",
         "a measure word lets you count an uncountable thing",
         ("Can I have a cup of tea and a kilo of sugar?", "আমাকে এক কাপ চা আর এক কেজি চিনি দেবেন?",
          "Please may I get one cup of tea and one kg of sugar?"))
L.phrase("some milk · some eggs", "সাম মিল্ক · সাম এগস", "কিছু দুধ · কিছু ডিম (হ্যাঁ-বোধক বাক্যে)",
         "some: a number or amount, in positive sentences",
         ("I need some milk and some eggs.", "আমার কিছু দুধ আর কিছু ডিম লাগবে।", "I must buy a little milk and a few eggs."))
L.phrase("We don't have any sugar.", "উই ডোন্ট হ্যাভ এনি সুগার", "আমাদের কোনো চিনি নেই। (না-বোধক বাক্যে any)",
         "We have no sugar (any in a negative sentence).",
         ("Sorry, we don't have any sugar today.", "দুঃখিত, আজ আমাদের কোনো চিনি নেই।", "Sorry, there is no sugar in the shop today."))
L.phrase("How many eggs? · How much rice?", "হাউ মেনি এগস · হাউ মাচ রাইস", "কয়টা ডিম? · কতটুকু চাল?",
         "how many for things you count, how much for things you measure — How many eggs?",
         ("How many eggs and how much rice do you need?", "আপনার কয়টা ডিম আর কতটুকু চাল লাগবে?",
          "What number of eggs and what amount of rice do you want?"))
L.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["I want two breads.", "I want some bread.", "I want a bread."], 1,
      "bread গোনা যায় না — -s বা a বসে না; some bread ঠিক।", "bread is uncountable — no -s and no a; some bread is right.")
L.gap("grammar", "some না any? লিখুন।", "some or any? Write it.", "Do you have ___ fish today?", ["any"],
      "প্রশ্নে any: Do you have any fish?", "In a question use any: Do you have any fish?")
L.mcq("grammar", "খালি জায়গায় কোনটা বসবে? 'How ___ eggs do you need?'", "Which word fits? 'How ___ eggs do you need?'",
      ["much", "many", "any"], 1, "eggs গোনা যায় (বহুবচন), তাই How many।", "eggs are countable (plural), so How many.")
L.gap("grammar", "some না any? লিখুন।", "some or any? Write it.", "We need ___ onions for dinner.", ["some"],
      "হ্যাঁ-বোধক বাক্যে some।", "In a positive sentence use some.")

# ------------------------------------------------------------------ reading
L = U.lesson(
    "reading", "পড়া: কারওয়ান বাজারে কেনাকাটা", "Reading: shopping at Karwan Bazar",
    text=("Every Friday morning, Karim and his wife Shirin go to Karwan Bazar. They need food for the week. First they buy "
          "five kilos of rice and one kilo of dal. Rice is cheap this week, but onions are expensive. They buy half a kilo "
          "of onions and two kilos of potatoes. Then they go to the fish market. The fish is fresh, but it is very "
          "expensive. Karim asks, 'Can you make it cheaper?' The shopkeeper says, 'OK, five hundred taka.' They don't buy "
          "any chicken this week. Shirin pays with bKash.",
          "প্রতি শুক্রবার সকালে করিম আর তাঁর স্ত্রী শিরিন কারওয়ান বাজারে যান। তাঁদের সপ্তাহের খাবার লাগে। প্রথমে তাঁরা পাঁচ কেজি "
          "চাল আর এক কেজি ডাল কেনেন। এই সপ্তাহে চাল সস্তা, কিন্তু পেঁয়াজের দাম বেশি। তাঁরা আধা কেজি পেঁয়াজ আর দুই কেজি আলু "
          "কেনেন। তারপর মাছের বাজারে যান। মাছ তাজা, কিন্তু খুব দামি। করিম জিজ্ঞেস করেন, 'একটু কমানো যায়?' দোকানদার বলেন, "
          "'ঠিক আছে, পাঁচশো টাকা।' এই সপ্তাহে তাঁরা কোনো মুরগি কেনেন না। শিরিন বিকাশে টাকা দেন।",
          "Karim and Shirin shop at Karwan Bazar every Friday: rice and dal, a few onions and potatoes, and fresh fish after "
          "bargaining to 500 taka. They buy no chicken, and Shirin pays with bKash."))
L.verb("ask", "আস্ক", "জিজ্ঞেস করা", "to say a question to someone",
       ("Karim asks the price.", "করিম দাম জিজ্ঞেস করেন।", "Karim wants to know how much it costs."), s3="asks", ing="asking", past="asked")
L.word("adv", "first", "ফার্স্ট", "প্রথমে", "before everything else",
       ("First we buy rice, then fish.", "প্রথমে আমরা চাল কিনি, তারপর মাছ।", "We get rice before we get fish."))
L.noun("food", "ফুড", "খাবার", "things people eat",
       ("We buy food for the week.", "আমরা সপ্তাহের খাবার কিনি।", "We get enough to eat for seven days."))
L.noun("list", "লিস্ট", "তালিকা", "words written one under the other, like a shopping plan",
       ("Here is my list: rice, dal and eggs.", "এই আমার তালিকা: চাল, ডাল আর ডিম।", "This is what I must buy: rice, dal and eggs."),
       plural="lists")
L.tf("reading", "করিম আর শিরিন রবিবার বাজারে যান।", "Karim and Shirin go to the bazaar on Sunday.", False,
     "লেখায় আছে: Every Friday morning — প্রতি শুক্রবার।", "The text says: Every Friday morning.")
L.mcq("reading", "এই সপ্তাহে কোনটা সস্তা?", "What is cheap this week?", ["rice", "onions", "fish"], 0,
      "Rice is cheap this week, but onions are expensive।", "Rice is cheap this week, but onions are expensive.")
L.tf("reading", "তাঁরা এই সপ্তাহে মুরগি কেনেন না।", "They do not buy chicken this week.", True,
     "They don't buy any chicken this week — কোনো মুরগি কেনেন না।", "They don't buy any chicken this week.")

# ------------------------------------------------------------------ listening
L = U.lesson(
    "listening", "শোনা: ফলের দোকানে", "Listening: at the fruit stall",
    script=[
        ("A", "Good morning! How much are the mangoes?", "শুভ সকাল! আমগুলোর দাম কত?", "Morning! What is the price of the mangoes?"),
        ("B", "They are one hundred and twenty taka a kilo.", "কেজি একশো বিশ টাকা।", "They cost 120 taka per kilogram."),
        ("A", "That's too expensive. Can you make it cheaper?", "এটা বেশি দামি। একটু কমানো যায়?", "That price is high. Can you lower it?"),
        ("B", "OK, one hundred taka a kilo. How many kilos do you need?", "ঠিক আছে, কেজি একশো টাকা। কত কেজি লাগবে?",
         "Fine, 100 taka per kilogram. What weight do you want?"),
        ("A", "Two kilos, please. And do you have any bananas?", "দুই কেজি দিন। আর কলা আছে?", "Two kilograms. Are there bananas too?"),
        ("B", "Sorry, we don't have any bananas today. Anything else?", "দুঃখিত, আজ কোনো কলা নেই। আর কিছু লাগবে?",
         "Sorry, there are no bananas today. Do you want more?"),
        ("A", "No, thank you. Here you are, two hundred taka.", "না, ধন্যবাদ। এই নিন, দুইশো টাকা।", "Not today, thanks. Take this: 200 taka."),
        ("B", "Thank you. Have a nice day!", "ধন্যবাদ। আপনার দিন ভালো কাটুক!", "Thanks. I hope your day goes well!"),
    ])
L.phrase("Have a nice day!", "হ্যাভ আ নাইস ডে", "আপনার দিন ভালো কাটুক!", "I hope your day goes well!",
         ("Thank you, have a nice day!", "ধন্যবাদ, আপনার দিন ভালো কাটুক!", "Thanks, I hope your day goes well!"))
L.phrase("Two kilos, please.", "টু কিলোজ, প্লিজ", "দুই কেজি দিন, দয়া করে।", "I would like 2 kg.",
         ("Two kilos, please, and one bag.", "দুই কেজি দিন, আর একটা ব্যাগ।", "I would like 2 kg and a bag."))
L.phrase("one hundred and twenty", "ওয়ান হান্ড্রেড অ্যান্ড টুয়েন্টি", "একশো বিশ (১২০)", "the number 120",
         ("The mangoes are one hundred and twenty taka a kilo.", "আমের কেজি একশো বিশ টাকা।", "One kilogram of mangoes costs 120 taka."))
L.listen("শুনুন: দরদামের পরে আমের কেজি কত?", "Listen: after bargaining, how much is a kilo of mangoes?",
         "OK, one hundred taka a kilo. How many kilos do you need?", ["120 taka", "100 taka", "200 taka"], 1,
         "one hundred taka a kilo = কেজি ১০০ টাকা।", "one hundred taka a kilo = 100 taka.")
L.listen("শুনুন: ক্রেতা কত কেজি আম নেন?", "Listen: how many kilos of mangoes does the buyer take?",
         "Two kilos, please. And do you have any bananas?", ["one kilo", "two kilos", "half a kilo"], 1,
         "Two kilos = দুই কেজি।", "Two kilos.")
L.listen("শুনুন: আজ দোকানে কী নেই?", "Listen: what is there none of in the shop today?",
         "Sorry, we don't have any bananas today. Anything else?", ["mangoes", "bananas", "onions"], 1,
         "we don't have any bananas = কোনো কলা নেই।", "we don't have any bananas.")

# ------------------------------------------------------------------ writing
L = U.lesson(
    "writing", "লেখা: বাজারের জন্য মেসেজ", "Writing: a message about the bazaar",
    task=("পরিবারের একজনকে মেসেজ লিখুন: বাজার থেকে কী কী আনতে হবে (some দিয়ে), কতটুকু (kilo, half a kilo), বাসায় কী নেই (any দিয়ে), "
          "আর একটা জিনিসের দাম জিজ্ঞেস করতে বলুন। শেষে please আর ধন্যবাদ লিখুন।",
          "Write a message to someone in your family: what to buy at the bazaar (with some), how much (kilo, half a kilo), "
          "what there is none of at home (with any), and ask them to check one price. Use please and say thanks."),
    min_words=25,
    checks=[(["some"], "some ব্যবহার করেছেন", "You used some"),
            (["kilo", "half a kilo"], "পরিমাণ লিখেছেন (kilo)", "You wrote an amount (kilo)"),
            (["any"], "any ব্যবহার করেছেন", "You used any"),
            (["how much", "taka", "price"], "দামের কথা লিখেছেন", "You wrote about a price"),
            (["please"], "please লিখেছেন", "You wrote please")],
    model=("Hi Rafi, please go to the bazaar after work. We need some rice, two kilos of potatoes and half a kilo of onions. "
           "We don't have any milk, so please buy some. Ask how much the fish is. Thanks!",
           "হাই রাফি, কাজের পরে দয়া করে বাজারে যেও। আমাদের কিছু চাল, দুই কেজি আলু আর আধা কেজি পেঁয়াজ লাগবে। বাসায় একটুও দুধ নেই, "
           "তাই কিছু দুধ কিনো। মাছের দাম কত, জিজ্ঞেস কোরো। ধন্যবাদ!",
           "The message asks Rafi to buy rice, potatoes, onions and milk after work and to ask the price of fish."))
L.sentence("Please buy some milk and bread.", "প্লিজ বাই সাম মিল্ক অ্যান্ড ব্রেড", "দয়া করে কিছু দুধ আর পাউরুটি কিনবেন।",
           "Get a little milk and bread from the shop, please.",
           ("Please buy some milk and bread after work.", "কাজের পরে দয়া করে কিছু দুধ আর পাউরুটি কিনবেন।",
            "After your job, please get a little milk and bread."))
L.sentence("We don't have any eggs.", "উই ডোন্ট হ্যাভ এনি এগস", "আমাদের কোনো ডিম নেই।", "There are no eggs in the house.",
           ("We don't have any eggs, so please buy a dozen.", "আমাদের কোনো ডিম নেই, তাই দয়া করে এক ডজন কিনবেন।",
            "There are no eggs in the house, so please get twelve."))

# ------------------------------------------------------------------ speaking
L = U.lesson(
    "speaking", "বলা: দোকানে কেনাকাটা", "Speaking: buying at a shop",
    task=("আপনি বাজারে দোকানদারের সাথে কথা বলছেন — জোরে বলুন: সম্ভাষণ দিন, দুটো জিনিসের দাম জিজ্ঞেস করুন, ভদ্রভাবে কিনতে চান "
          "(Can I have … / I'd like …), কেজিতে পরিমাণ বলুন, শেষে ধন্যবাদ দিন।",
          "You are talking to a shopkeeper at the bazaar — say aloud: greet, ask the price of two things, ask politely to "
          "buy (Can I have … / I'd like …), give the amount in kilos, and say thank you."),
    checks=[(["good morning", "hello", "excuse me", "good afternoon", "good evening"], "সম্ভাষণ দিয়েছেন", "You greeted"),
            (["how much is", "how much are"], "দাম জিজ্ঞেস করেছেন", "You asked a price"),
            (["can i have", "i'd like", "i would like"], "ভদ্রভাবে চেয়েছেন", "You asked politely"),
            (["kilo"], "কেজিতে পরিমাণ বলেছেন", "You said an amount in kilos"),
            (["thank you", "thanks"], "ধন্যবাদ দিয়েছেন", "You said thank you")],
    model=("Good morning! How much are the potatoes? And how much is the fish? Can I have two kilos of potatoes, please? "
           "I'd like half a kilo of onions too. Here you are. Thank you!",
           "শুভ সকাল! আলুর দাম কত? আর মাছের দাম কত? আমাকে দুই কেজি আলু দেবেন? আধা কেজি পেঁয়াজও দিন। এই নিন। ধন্যবাদ!",
           "The speaker greets, asks two prices, buys potatoes and onions politely, pays and says thanks."))
L.phrase("Is this fish fresh?", "ইজ দিস ফিশ ফ্রেশ", "এই মাছটা কি তাজা?", "Was this fish caught today?",
         ("Excuse me, is this fish fresh?", "শুনছেন, এই মাছটা কি তাজা?", "Sorry, was this fish caught today?"))
L.sentence("I'd like one kilo of chicken.", "আইড লাইক ওয়ান কিলো অফ চিকেন", "আমাকে এক কেজি মুরগি দিন।",
           "Please give me 1 kg of chicken.",
           ("I'd like one kilo of chicken and a dozen eggs.", "আমাকে এক কেজি মুরগি আর এক ডজন ডিম দিন।",
            "Please give me 1 kg of chicken and twelve eggs."))

# ------------------------------------------------------------------ unit test
T = U.test
T.mcq("vocab", "'onion' মানে কী?", "What does 'onion' mean?",
      ["পেঁয়াজ / a vegetable with a strong smell", "আলু / a round vegetable from under the ground", "আম / a sweet yellow fruit"], 0,
      "onion = পেঁয়াজ।", "onion = a vegetable with a strong smell.")
T.mcq("vocab", "'half a kilo' কতটুকু?", "How much is 'half a kilo'?", ["500 g", "250 g", "1000 g"], 0,
      "half a kilo = আধা কেজি = ৫০০ গ্রাম।", "half a kilo = 500 grams.")
T.mcq("vocab", "দাম কম হলে ইংরেজিতে কী বলে?", "When the price is low, the thing is…", ["expensive", "cheap", "fresh"], 1,
      "cheap = সস্তা; expensive = দামি।", "cheap = costing little; expensive = costing a lot.")
T.mcq("grammar", "কোনটা ঠিক?", "Which is correct?",
      ["Can I have two rices?", "Can I have two kilos of rice?", "Can I have two kilo rice?"], 1,
      "rice গোনা যায় না, তাই মাপের শব্দ লাগে: two kilos of rice।", "rice is uncountable, so use a measure: two kilos of rice.")
T.gap("grammar", "much না many? লিখুন।", "much or many? Write it.", "How ___ is the fish?", ["much"],
      "দাম জানতে How much is …?", "To ask a price: How much is …?")
T.gap("grammar", "some না any? লিখুন।", "some or any? Write it.", "We don't have ___ milk.", ["any"],
      "না-বোধক বাক্যে any।", "In a negative sentence use any.")
T.mcq("grammar", "কোনটা ঠিক?", "Which is correct?",
      ["How much eggs do you need?", "How many eggs do you need?", "How many egg do you need?"], 1,
      "eggs গোনা যায়: How many + বহুবচন (eggs)।", "eggs are countable: How many + plural (eggs).")
T.listen("শুনুন: মুরগির কেজি কত?", "Listen: how much is a kilo of chicken?",
         "The chicken is two hundred and fifty taka a kilo.", ["150 taka", "250 taka", "205 taka"], 1,
         "two hundred and fifty = ২৫০।", "two hundred and fifty = 250.")
T.listen("শুনুন: কতটুকু চাল চাইছে?", "Listen: how much rice does she ask for?",
         "Can I have half a kilo of dal and two kilos of rice, please?", ["half a kilo", "one kilo", "two kilos"], 2,
         "two kilos of rice = দুই কেজি চাল; আধা কেজি হলো ডাল।", "two kilos of rice; half a kilo is the dal.")
T.listen("শুনুন: আজ কী নেই?", "Listen: what is there none of today?",
         "Sorry, we don't have any fresh fish today.", ["fish", "eggs", "milk"], 0,
         "we don't have any fresh fish = তাজা মাছ নেই।", "we don't have any fresh fish.")
T.tf("reading", "পড়ুন: 'Eggs: 150 taka a dozen. Milk: 90 taka a litre.' — এক ডজন ডিম ৯০ টাকা।",
     "Read: 'Eggs: 150 taka a dozen. Milk: 90 taka a litre.' — A dozen eggs is 90 taka.", False,
     "এক ডজন ডিম ১৫০ টাকা; ৯০ টাকা হলো এক লিটার দুধ।", "A dozen eggs is 150 taka; 90 taka is a litre of milk.")
T.mcq("reading", "পড়ুন: 'Shopping list: rice 5 kg, dal 1 kg, onions half a kilo.' — কতটুকু পেঁয়াজ?",
      "Read: 'Shopping list: rice 5 kg, dal 1 kg, onions half a kilo.' — How much onion?",
      ["5 kg", "1 kg", "half a kilo"], 2, "onions half a kilo = আধা কেজি পেঁয়াজ।", "onions: half a kilo.")
T.type("writing", "ইংরেজিতে লিখুন: 'এটার দাম কত?'", "Write in English: ask the price of this thing.",
       ["How much is this?", "How much is it?"], "How much is this?", "How much is this?")
T.order("writing", "শব্দ সাজিয়ে ভদ্র অনুরোধ বানান।", "Put the words in order to make a polite request.",
        ["Can", "I", "have", "some", "tea,", "please?"],
        "Can I have + জিনিস + please?", "Can I have + thing + please?")

if __name__ == "__main__":
    U.save()
