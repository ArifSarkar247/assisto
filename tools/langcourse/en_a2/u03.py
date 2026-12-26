from enlib import Unit

U = Unit(3, "কেনাকাটা: পোশাক, ফোন ও তুলনা", "Shopping: clothes, phones and comparing",
         "দোকানে পোশাকের মাপ, রং ও দাম জিজ্ঞেস করতে পারবেন; দুটো বা বেশি জিনিস তুলনা করতে পারবেন (cheaper than, the best); "
         "দাম কমানোর অনুরোধ, জিনিস ফেরত বা বদলানোর সহজ কথা বলতে পারবেন।",
         "Ask about size, colour and price in a shop; compare two or more things (cheaper than, the best); ask for a lower "
         "price and say simply that you want to return or change something.")

# ------------------------------------------------------------------ vocab 1: clothes and colours
L = U.lesson("vocab", "শব্দ: পোশাক ও রং", "Words: clothes and colours",
             intro=("ইংরেজিতে রঙের নাম বিশেষণ, বসে জিনিসের আগে: a red shirt (একটা লাল শার্ট)। বাংলার মতো 'shirt red' নয়।",
                    "Colours are adjectives and come before the thing: a red shirt. Not 'shirt red'."))
L.noun("shirt", "শার্ট", "শার্ট", "a piece of clothing for the top of the body, with buttons",
       ("I bought a new shirt for Eid.", "আমি ঈদের জন্য একটা নতুন শার্ট কিনেছিলাম।", "I paid for a new top with buttons for Eid."),
       plural="shirts")
L.noun("trousers", "ট্রাউজারস", "প্যান্ট, ট্রাউজার", "clothing for the legs, from the waist to the feet",
       ("These trousers are too long.", "এই প্যান্টটা বেশি লম্বা।", "These leg clothes are longer than I need."), plural="-")
L.noun("shoes", "শুজ", "জুতা", "things you wear on your feet when you go out",
       ("My shoes are old and dirty.", "আমার জুতাজোড়া পুরোনো আর ময়লা।", "The things on my feet are worn and full of dirt."), plural="-")
L.noun("sari", "শাড়ি", "শাড়ি", "a long piece of cloth that many women in Bangladesh wear",
       ("My mother wears a sari every day.", "আমার মা প্রতিদিন শাড়ি পরেন।", "My mother puts on her long cloth daily."), plural="saris")
L.noun("jacket", "জ্যাকেট", "জ্যাকেট", "a short coat for cold weather",
       ("I need a warm jacket for the winter.", "শীতের জন্য আমার একটা গরম জ্যাকেট দরকার।", "For the cold season I want a short coat."),
       plural="jackets")
L.verb("wear", "ওয়্যার", "পরা (পোশাক)", "to have clothes on your body",
       ("She wore a green sari at the wedding.", "সে বিয়েতে সবুজ শাড়ি পরেছিল।", "She had a green sari on at the wedding."),
       s3="wears", ing="wearing", past="wore", forms=["wore", "worn"])
L.verb("try on", "ট্রাই অন", "পরে দেখা (মাপ মেলানো)", "to put on clothes in a shop to see if they are right",
       ("Can I try on this shirt?", "আমি কি এই শার্টটা পরে দেখতে পারি?", "Is it OK to put on this shirt and see?"),
       s3="tries on", ing="trying on", past="tried on", forms=["tried", "try"])
L.noun("size", "সাইজ", "মাপ, সাইজ", "how big or small something is",
       ("What size is this shirt?", "এই শার্টটার সাইজ কত?", "How big is this shirt?"), plural="sizes")
L.noun("colour", "কালার", "রং", "red, blue and green are examples of it",
       ("What colour do you want?", "আপনি কোন রং চান?", "Which shade would you like?"), plural="colours")
L.adj("red", "রেড", "লাল", "the colour of blood",
      ("Women wear red on Pohela Boishakh.", "পহেলা বৈশাখে মেয়েরা লাল পরে।", "On Pohela Boishakh women dress in the colour of blood."))
L.adj("white", "হোয়াইট", "সাদা", "the colour of milk",
      ("He wore a white shirt to the office.", "সে অফিসে সাদা শার্ট পরেছিল।", "He had a shirt the colour of milk at work."))
L.adj("blue", "ব্লু", "নীল", "the colour of the sky on a sunny day",
      ("I want the blue jacket, please.", "আমাকে নীল জ্যাকেটটা দিন।", "Please give me the jacket the colour of the sky."))
L.adj("green", "গ্রিন", "সবুজ", "the colour of grass and leaves",
      ("The tea gardens are very green.", "চা-বাগানগুলো খুব সবুজ।", "The tea gardens have the colour of fresh grass."))

# ------------------------------------------------------------------ vocab 2: comparing things
L = U.lesson("vocab", "শব্দ: তুলনার বিশেষণ ও ফোনের দোকান", "Words: adjectives for comparing and the phone shop",
             intro=("জিনিস তুলনা করতে বিশেষণ লাগে: heavy (ভারী), light (হালকা), modern (আধুনিক)। ফোন কেনার সময় screen, camera, "
                    "battery, warranty — এই শব্দগুলো সবসময় শুনবেন।",
                    "To compare things you need adjectives: heavy, light, modern. When you buy a phone you always hear screen, "
                    "camera, battery and warranty."))
L.adj("heavy", "হেভি", "ভারী", "weighing a lot, difficult to carry",
      ("This bag is very heavy.", "এই ব্যাগটা খুব ভারী।", "This bag weighs a lot."))
L.adj("modern", "মডার্ন", "আধুনিক", "new and using the latest ideas",
      ("Dhaka has many modern buildings.", "ঢাকায় অনেক আধুনিক ভবন আছে।", "There are lots of new-style buildings in Dhaka."))
L.adj("comfortable", "কামফর্টেবল", "আরামদায়ক", "nice to wear or to sit in",
      ("These shoes are very comfortable.", "এই জুতাজোড়া খুব আরামদায়ক।", "These shoes feel very nice on my feet."))
L.adj("good", "গুড", "ভালো (তুলনায়: better, the best)", "of a high level; the opposite of bad",
      ("This phone is good, but that one is better.", "এই ফোনটা ভালো, কিন্তু ওটা আরও ভালো।",
       "This phone is fine, but that one is of a higher level."), forms=["better", "best"])
L.adj("worse", "ওয়ার্স", "আরও খারাপ (খারাপ-এর তুলনামূলক রূপ)", "of a lower level; the comparative of bad",
      ("The traffic is worse today than yesterday.", "আজকের যানজট গতকালের চেয়েও খারাপ।",
       "The traffic jam is more serious today than the day before."), forms=["worse", "worst"])
L.noun("screen", "স্ক্রিন", "পর্দা, স্ক্রিন", "the flat glass part of a phone, TV or computer",
       ("This phone has a big screen.", "এই ফোনের স্ক্রিন বড়।", "The glass part of this phone is large."), plural="screens")
L.noun("camera", "ক্যামেরা", "ক্যামেরা", "a machine for taking photos",
       ("The camera on this phone is very good.", "এই ফোনের ক্যামেরা খুব ভালো।", "This phone takes great photos."), plural="cameras")
L.noun("warranty", "ওয়ারেন্টি", "ওয়ারেন্টি (মেরামতের নিশ্চয়তা)", "a promise to repair a thing for free for some time",
       ("The phone has a warranty for one year.", "ফোনটায় এক বছরের ওয়ারেন্টি আছে।",
        "The shop will repair the phone for free for twelve months."), plural="warranties")
L.noun("discount", "ডিসকাউন্ট", "ছাড়, মূল্যহ্রাস", "a lower price than usual",
       ("Is there a discount for students?", "ছাত্রদের জন্য কি ছাড় আছে?", "Do students get a lower price?"), plural="discounts")
L.noun("receipt", "রিসিট", "রসিদ, ক্যাশ মেমো", "a paper that shows what you bought and paid",
       ("Here is your receipt.", "এই যে আপনার রসিদ।", "This is the paper that shows your payment."),
       plural="receipts")
L.verb("compare", "কম্পেয়ার", "তুলনা করা", "to look at two things and see what is different",
       ("I compared the prices online.", "আমি অনলাইনে দামগুলো তুলনা করেছিলাম।", "I checked the different prices on the internet."),
       s3="compares", ing="comparing", past="compared")
L.noun("refund", "রিফান্ড", "টাকা ফেরত", "money that a shop gives back when you return a thing",
       ("Can I get a refund for these shoes?", "এই জুতাজোড়ার টাকা কি ফেরত পেতে পারি?", "Will the shop give my money back for these shoes?"),
       plural="refunds")
L.word("adv", "online", "অনলাইন", "ইন্টারনেটে, অনলাইনে", "on the internet",
       ("Many people shop online now.", "এখন অনেকে অনলাইনে কেনাকাটা করেন।", "A lot of people buy things on the internet today."))

# ------------------------------------------------------------------ phrases
L = U.lesson("phrases", "বাক্যাংশ: দোকানে কথা বলা", "Phrases: talking in a shop")
L.phrase("Can I help you?", "ক্যান আই হেল্প ইউ", "আপনাকে কীভাবে সাহায্য করতে পারি?", "What do you need? (said by a shop worker)",
         ("Good afternoon! Can I help you?", "শুভ বিকেল! আপনাকে কীভাবে সাহায্য করতে পারি?", "Good afternoon! What do you need?"))
L.phrase("I'm just looking.", "আইম জাস্ট লুকিং", "শুধু দেখছি।", "I want to see the things first; I may buy later.",
         ("Thanks, I'm just looking.", "ধন্যবাদ, শুধু দেখছি।", "Thanks, I want to see the things first."))
L.phrase("Do you have this in blue?", "ডু ইউ হ্যাভ দিস ইন ব্লু", "এটা কি নীল রঙে আছে?", "Is there the same thing in a blue colour?",
         ("I like this shirt. Do you have this in blue?", "শার্টটা পছন্দ হয়েছে। এটা কি নীল রঙে আছে?",
          "This shirt is nice. Is there the same one in a blue colour?"))
L.phrase("It's too small.", "ইটস টু স্মল", "এটা বেশি ছোট।", "The size is less than I need.",
         ("It's too small. Do you have a bigger size?", "এটা বেশি ছোট। বড় সাইজ আছে?", "The size is less than I need. Is there a larger one?"))
L.phrase("Can you give me a discount?", "ক্যান ইউ গিভ মি আ ডিসকাউন্ট", "একটু কম রাখা যায়?", "Could the price be lower for me?",
         ("It's very expensive. Can you give me a discount?", "অনেক বেশি দাম। একটু কম রাখা যায়?",
          "The price is high. Could it be lower for me?"))
L.phrase("I'll take it.", "আইল টেক ইট", "এটা নেব।", "I decide to buy it.",
         ("OK, two thousand taka. I'll take it.", "ঠিক আছে, দুই হাজার টাকা। এটা নেব।", "Fine, two thousand taka. I decide to buy it."))
L.phrase("Can I pay by card?", "ক্যান আই পে বাই কার্ড", "কার্ডে টাকা দেওয়া যাবে?", "Is it OK to use a bank card for the payment?",
         ("Can I pay by card or bKash?", "কার্ডে বা বিকাশে টাকা দেওয়া যাবে?", "Is it OK to use a bank card or bKash?"))
L.phrase("I'd like to change this.", "আইড লাইক টু চেঞ্জ দিস", "আমি এটা বদলাতে চাই।", "I want a different one for this thing.",
         ("I'd like to change this shirt. It's too big.", "আমি শার্টটা বদলাতে চাই। এটা বেশি বড়।",
          "I want a different shirt for this one. The size is more than I need."))

# ------------------------------------------------------------------ sentences
L = U.lesson("sentences", "বাক্য: দুটো জিনিসের তুলনা", "Sentences: comparing two things")
L.sentence("This phone is cheaper than that one.", "দিস ফোন ইজ চিপার দ্যান দ্যাট ওয়ান", "এই ফোনটা ওটার চেয়ে সস্তা।",
           "The price of this phone is lower than the other.",
           ("This phone is cheaper than that one, but the camera is worse.", "এই ফোনটা ওটার চেয়ে সস্তা, কিন্তু ক্যামেরা খারাপ।",
            "The price of this phone is lower than the other, but its camera is of a lower level."))
L.sentence("The blue shirt is more expensive.", "দ্য ব্লু শার্ট ইজ মোর এক্সপেনসিভ", "নীল শার্টটার দাম বেশি।",
           "The shirt in the blue colour costs more.",
           ("The blue shirt is more expensive than the white one.", "নীল শার্টটার দাম সাদাটার চেয়ে বেশি।",
            "The shirt in the blue colour costs more than the white one."))
L.sentence("This is the best phone in the shop.", "দিস ইজ দ্য বেস্ট ফোন ইন দ্য শপ", "এটা দোকানের সবচেয়ে ভালো ফোন।",
           "It is better than every other phone in the shop.",
           ("They say this is the best phone in the shop.", "ওরা বলে এটা দোকানের সবচেয়ে ভালো ফোন।",
            "People tell me it beats every other phone in the shop."))
L.sentence("New Market is cheaper than Gulshan.", "নিউ মার্কেট ইজ চিপার দ্যান গুলশান", "নিউ মার্কেট গুলশানের চেয়ে সস্তা।",
           "Things at New Market cost less than in Gulshan.",
           ("Clothes at New Market are cheaper than in Gulshan.", "নিউ মার্কেটে পোশাক গুলশানের চেয়ে সস্তা।",
            "Clothes at New Market cost less than in Gulshan."))
L.sentence("These shoes are more comfortable.", "দিজ শুজ আর মোর কামফর্টেবল", "এই জুতাজোড়া বেশি আরামদায়ক।",
           "My feet feel better in these shoes.",
           ("These shoes are more comfortable than my old shoes.", "এই জুতাজোড়া আমার পুরোনো জুতার চেয়ে বেশি আরামদায়ক।",
            "My feet feel better in these shoes than in my old pair."))
L.sentence("The bigger bag is heavier.", "দ্য বিগার ব্যাগ ইজ হেভিয়ার", "বড় ব্যাগটা বেশি ভারী।", "The large bag weighs more.",
           ("The bigger bag is heavier, so I'll take the small one.", "বড় ব্যাগটা বেশি ভারী, তাই ছোটটা নেব।",
            "The large bag weighs more, so my choice is the little one."))

# ------------------------------------------------------------------ grammar
L = U.lesson(
    "grammar", "ব্যাকরণ: তুলনা — cheaper than, the cheapest", "Grammar: comparatives and superlatives — cheaper than, the cheapest",
    explain=(
        "১) দুটো জিনিস তুলনা: ছোট বিশেষণে -er + than: cheap → cheaper than, small → smaller than। বাংলার 'চেয়ে' = than, "
        "আর than বসে দ্বিতীয় জিনিসের আগে: Rice is cheaper than fish।\n"
        "২) বানান: শেষে e থাকলে শুধু -r (nice → nicer); ব্যঞ্জন + y হলে -ier (heavy → heavier, easy → easier); "
        "ছোট শব্দে শেষ ব্যঞ্জন দুবার (big → bigger, hot → hotter)।\n"
        "৩) লম্বা বিশেষণে (দুই-তিন অংশ) more + বিশেষণ: more expensive, more comfortable, more modern।\n"
        "৪) সবার মধ্যে সবচেয়ে: the + -est (the cheapest, the biggest) অথবা the most + লম্বা বিশেষণ (the most expensive)।\n"
        "৫) অনিয়মিত: good → better → the best; bad → worse → the worst।\n"
        "৬) সাধারণ ভুল: 'more cheaper' (ঠিক: cheaper), 'more better' (ঠিক: better), 'cheaper then' (ঠিক: than), "
        "'the most cheapest' (ঠিক: the cheapest)।",
        "1) Comparing two things: short adjectives take -er + than: cheap → cheaper than, small → smaller than. Bangla 'cheye' = "
        "than, and than comes before the second thing: Rice is cheaper than fish.\n"
        "2) Spelling: after e add only -r (nice → nicer); consonant + y becomes -ier (heavy → heavier, easy → easier); short "
        "words double the last consonant (big → bigger, hot → hotter).\n"
        "3) Long adjectives use more: more expensive, more comfortable, more modern.\n"
        "4) The top one of all: the + -est (the cheapest, the biggest) or the most + a long adjective (the most expensive).\n"
        "5) Irregular: good → better → the best; bad → worse → the worst.\n"
        "6) Common mistakes: 'more cheaper' (right: cheaper), 'more better' (right: better), 'cheaper then' (right: than), "
        "'the most cheapest' (right: the cheapest)."),
    table=[["short", "-er than · the -est", "cheap → cheaper than → the cheapest; big → bigger → the biggest"],
           ["long", "more … than · the most …", "expensive → more expensive → the most expensive"],
           ["irregular", "learn by heart", "good → better → the best; bad → worse → the worst"]])
L.phrase("cheap · cheaper · the cheapest", "চিপ · চিপার · দ্য চিপেস্ট", "ছোট বিশেষণ: -er (চেয়ে বেশি), the -est (সবচেয়ে)",
         "short adjectives: add -er to compare two, the -est for the top one",
         ("Rice is cheaper than fish.", "চাল মাছের চেয়ে সস্তা।", "Rice costs less than fish."))
L.phrase("big, bigger · heavy, heavier", "বিগ · বিগার · হেভি · হেভিয়ার", "বানান: দুই ব্যঞ্জন (bigger), y → ier (heavier)",
         "spelling: double the last letter, or change y to ier",
         ("My new flat is bigger than the old one.", "আমার নতুন ফ্ল্যাট পুরোনোটার চেয়ে বড়।", "My new home is larger than my last home."))
L.phrase("more expensive · the most expensive", "মোর এক্সপেনসিভ · দ্য মোস্ট এক্সপেনসিভ", "লম্বা বিশেষণ: more (আরও), the most (সবচেয়ে)",
         "long adjectives: more to compare two, the most for the top one",
         ("Gulshan is the most expensive area in Dhaka.", "গুলশান ঢাকার সবচেয়ে দামি এলাকা।", "Gulshan costs more than every other part of Dhaka."))
L.phrase("good · better · the best", "গুড · বেটার · দ্য বেস্ট", "অনিয়মিত: ভালো → আরও ভালো → সবচেয়ে ভালো",
         "irregular forms of good",
         ("My mother makes the best dal.", "আমার মা সবচেয়ে ভালো ডাল রাঁধেন।", "Her dal beats all other dal."))
L.gap("grammar", "বন্ধনীর শব্দের তুলনামূলক রূপ লিখুন: (cheap)", "Write the comparative: (cheap)", "Bus tickets are ___ than train tickets.",
      ["cheaper"], "ছোট বিশেষণ + er: cheaper।", "Short adjective + er: cheaper.")
L.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["This bag is more cheaper.", "This bag is cheaper.", "This bag is cheapest than that."], 1,
      "cheaper-এর আগে more নয়।", "No more before cheaper.")
L.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["It is the most expensive phone.", "It is the expensivest phone.",
      "It is the more expensive phone of all."], 0, "লম্বা বিশেষণ: the most expensive।", "Long adjective: the most expensive.")
L.gap("grammar", "বন্ধনীর শব্দের সঠিক রূপ লিখুন: (good)", "Write the right form: (good)", "This camera is ___ than my old one.",
      ["better"], "good → better (অনিয়মিত)।", "good → better (irregular).")

# ------------------------------------------------------------------ reading
L = U.lesson(
    "reading", "পড়া: দুটো ফোনের বিজ্ঞাপন", "Reading: two phone adverts",
    text=("Phone A: 6.5-inch screen, 50-megapixel camera, 128 GB, battery for two days. Price: 18,500 taka. One-year "
          "warranty. Free delivery in Dhaka.\n"
          "Phone B: 6.7-inch screen, 108-megapixel camera, 256 GB, battery for one day. Price: 27,000 taka. Two-year "
          "warranty. 5% discount if you pay by card.\n"
          "Nadia is a student. She wants a phone for her online classes and she does not have much money. Phone A is cheaper "
          "and the battery is better. Phone B has a bigger screen and the best camera, but it is more expensive and heavier. "
          "In the end Nadia buys Phone A.",
          "ফোন A: ৬.৫ ইঞ্চি স্ক্রিন, ৫০ মেগাপিক্সেল ক্যামেরা, ১২৮ জিবি, দুই দিনের ব্যাটারি। দাম: ১৮,৫০০ টাকা। এক বছরের ওয়ারেন্টি। "
          "ঢাকায় ফ্রি ডেলিভারি।\n"
          "ফোন B: ৬.৭ ইঞ্চি স্ক্রিন, ১০৮ মেগাপিক্সেল ক্যামেরা, ২৫৬ জিবি, এক দিনের ব্যাটারি। দাম: ২৭,০০০ টাকা। দুই বছরের ওয়ারেন্টি। "
          "কার্ডে দিলে ৫% ছাড়।\n"
          "নাদিয়া একজন ছাত্রী। অনলাইন ক্লাসের জন্য তার একটা ফোন দরকার, আর তার কাছে বেশি টাকা নেই। ফোন A সস্তা আর ব্যাটারি ভালো। "
          "ফোন B-র স্ক্রিন বড় আর ক্যামেরা সবচেয়ে ভালো, কিন্তু দাম বেশি আর ভারী। শেষে নাদিয়া ফোন A কেনে।",
          "Phone A costs 18,500 taka, has a two-day battery and a one-year warranty. Phone B costs 27,000 taka, has a bigger "
          "screen, the best camera and a two-year warranty. Nadia, a student with little money, buys Phone A."))
L.noun("delivery", "ডেলিভারি", "পৌঁছে দেওয়া (হোম ডেলিভারি)", "bringing things you bought to your home",
       ("Delivery in Dhaka is free.", "ঢাকায় ডেলিভারি ফ্রি।", "They bring it to your home in Dhaka for free."), plural="deliveries")
L.adj("free", "ফ্রি", "বিনা মূল্যে, ফ্রি", "with a price of zero",
      ("The second bag is free.", "দ্বিতীয় ব্যাগটা ফ্রি।", "The second bag comes with a price of zero."))
L.phrase("if you pay by card", "ইফ ইউ পে বাই কার্ড", "কার্ডে টাকা দিলে", "when you use a bank card for the payment",
         ("You get a discount if you pay by card.", "কার্ডে টাকা দিলে ছাড় পাবেন।", "The price is lower when you use a bank card."))
L.sentence("She does not have much money.", "শি ডাজ নট হ্যাভ মাচ মানি", "তার কাছে বেশি টাকা নেই।",
           "Her money is not much.",
           ("Nadia is a student, so she does not have much money.", "নাদিয়া ছাত্রী, তাই তার কাছে বেশি টাকা নেই।",
            "Nadia studies, so her money is not much."), forms=["doesn't"])
L.tf("reading", "ফোন A ফোন B-র চেয়ে সস্তা।", "Phone A is cheaper than Phone B.", True,
     "১৮,৫০০ টাকা < ২৭,০০০ টাকা — তাই সত্য।", "18,500 taka is less than 27,000 taka — so true.")
L.mcq("reading", "কোন ফোনের ক্যামেরা সবচেয়ে ভালো?", "Which phone has the best camera?", ["Phone A", "Phone B", "They are the same."], 1,
      "Phone B has … the best camera (১০৮ মেগাপিক্সেল)।", "Phone B has … the best camera (108 megapixels).")
L.tf("reading", "ফোন B-র ব্যাটারি বেশি দিন চলে।", "Phone B's battery lasts longer.", False,
     "ফোন B-র ব্যাটারি এক দিন, ফোন A-র দুই দিন — তাই মিথ্যা।", "Phone B: one day; Phone A: two days — so false.")

# ------------------------------------------------------------------ listening
L = U.lesson(
    "listening", "শোনা: জ্যাকেটের দোকানে", "Listening: in a jacket shop",
    script=[
        ("A", "Good evening! Can I help you?", "শুভ সন্ধ্যা! আপনাকে কীভাবে সাহায্য করতে পারি?", "Good evening! What do you need?"),
        ("B", "Yes, I'm looking for a warm jacket for my son.", "জি, ছেলের জন্য একটা গরম জ্যাকেট খুঁজছি।",
         "Yes, I want a warm short coat for my boy."),
        ("A", "What size is he?", "ওর সাইজ কত?", "How big is he?"),
        ("B", "He's ten years old. Do you have this one in blue?", "ওর বয়স দশ। এটা কি নীল রঙে আছে?", "He is 10. Is there this one in a blue colour?"),
        ("A", "Yes, here you are. It's 1,800 taka.", "জি, এই নিন। দাম ১,৮০০ টাকা।", "Yes, take it. The price is 1,800 taka."),
        ("B", "That's expensive. The black one is cheaper. Can you give me a discount?",
         "দাম বেশি। কালোটা সস্তা। একটু কম রাখা যায়?", "The price is high. The black one costs less. Could you lower it?"),
        ("A", "OK, 1,600 taka for the blue one.", "ঠিক আছে, নীলটা ১,৬০০ টাকা।", "Fine, the blue one for 1,600 taka."),
        ("B", "Great. I'll take it. Can I pay by bKash?", "দারুণ। এটা নেব। বিকাশে দেওয়া যাবে?", "Good. I decide to buy it. Is bKash OK?"),
    ])
L.phrase("I'm looking for …", "আইম লুকিং ফর", "আমি … খুঁজছি", "I want to find …",
         ("I'm looking for a white shirt.", "আমি একটা সাদা শার্ট খুঁজছি।", "I want to find a shirt the colour of milk."))
L.adj("warm", "ওয়ার্ম", "গরম, উষ্ণ (আরামদায়ক গরম)", "a little hot in a nice way",
      ("This jacket is very warm.", "এই জ্যাকেটটা খুব গরম।", "This short coat keeps you nicely hot."))
L.phrase("Would you like a bag?", "উড ইউ লাইক আ ব্যাগ", "ব্যাগ লাগবে?", "Do you want something to carry it in?",
         ("Here is your shirt. Would you like a bag?", "এই যে আপনার শার্ট। ব্যাগ লাগবে?", "This is your shirt. Do you want something to carry it in?"))
L.listen("শুনুন: জ্যাকেটটা কার জন্য?", "Listen: who is the jacket for?", "Yes, I'm looking for a warm jacket for my son.",
         ["for her son", "for her husband", "for her daughter"], 0, "for my son — ছেলের জন্য।", "for my son.")
L.listen("শুনুন: শেষে নীল জ্যাকেটের দাম কত?", "Listen: what is the final price of the blue jacket?", "OK, 1,600 taka for the blue one.",
         ["1,800 taka", "1,600 taka", "1,060 taka"], 1, "1,600 taka for the blue one — ছাড়ের পরে।", "1,600 taka for the blue one, after the discount.")
L.listen("শুনুন: মহিলা কীভাবে টাকা দিতে চান?", "Listen: how does the woman want to pay?", "Great. I'll take it. Can I pay by bKash?",
         ["by card", "in cash", "by bKash"], 2, "তিনি বিকাশে টাকা দিতে চান।", "Can I pay by bKash?")

# ------------------------------------------------------------------ writing
L = U.lesson(
    "writing", "লেখা: দুটো জিনিসের তুলনা করে বন্ধুকে পরামর্শ", "Writing: compare two things for a friend",
    task=("আপনার বন্ধু একটা ফোন (বা মোটরসাইকেল, বা জুতা) কিনতে চায়। দুটো জিনিস তুলনা করে তাকে ৫-৭টি বাক্যে একটা মেসেজ লিখুন "
          "(প্রায় ৫০ শব্দ): দাম, মাপ বা ওজন, মান (better/the best), আর আপনার পরামর্শ — কোনটা কেন কিনবে।",
          "Your friend wants to buy a phone (or a motorbike, or shoes). Compare two of them in a message of 5-7 sentences "
          "(about 50 words): price, size or weight, quality (better/the best) and your advice — which one and why."),
    min_words=50,
    checks=[(["cheaper", "more expensive", "the cheapest"], "দামের তুলনা", "You compared the price"),
            (["than"], "than ব্যবহার করেছেন", "You used than"),
            (["better", "the best", "worse"], "মানের তুলনা (better/the best)", "You compared quality (better/the best)"),
            (["bigger", "smaller", "heavier", "lighter", "longer"], "মাপ বা ওজনের তুলনা", "You compared size or weight"),
            (["buy", "take", "i think"], "পরামর্শ দিয়েছেন", "You gave advice")],
    model=("Hi Rakib, I looked at two phones for you. Phone A is cheaper than Phone B, and the battery is better. Phone B has "
           "a bigger screen and the best camera, but it is heavier and more expensive. You are a student and you don't need "
           "a very good camera, so I think you should buy Phone A. See you soon, Joya",
           "হাই রাকিব, তোমার জন্য দুটো ফোন দেখেছি। ফোন A ফোন B-র চেয়ে সস্তা, আর ব্যাটারি ভালো। ফোন B-র স্ক্রিন বড় আর ক্যামেরা সবচেয়ে ভালো, "
           "কিন্তু ভারী আর দাম বেশি। তুমি ছাত্র, খুব ভালো ক্যামেরা লাগবে না, তাই আমার মনে হয় ফোন A কেনা উচিত। শিগগির দেখা হবে, জয়া",
           "Joya compares two phones for Rakib: A is cheaper with a better battery; B has a bigger screen and the best camera "
           "but is heavier and costs more. She advises Phone A."))
L.sentence("Phone A is cheaper than Phone B.", "ফোন এ ইজ চিপার দ্যান ফোন বি", "ফোন A ফোন B-র চেয়ে সস্তা।",
           "The first phone costs less than the second.",
           ("Phone A is cheaper than Phone B, and it is smaller.", "ফোন A ফোন B-র চেয়ে সস্তা, আর ছোট।",
            "The first phone costs less than the second, and its size is less."))
L.sentence("I think you should buy the black one.", "আই থিংক ইউ শুড বাই দ্য ব্ল্যাক ওয়ান", "আমার মনে হয় তোমার কালোটা কেনা উচিত।",
           "My advice is to get the black one.",
           ("I think you should buy the black one, because it is cheaper.", "আমার মনে হয় তোমার কালোটা কেনা উচিত, কারণ ওটা সস্তা।",
            "My advice is to get the black one, because the price is lower."))

# ------------------------------------------------------------------ speaking
L = U.lesson(
    "speaking", "বলা: দোকানে কেনাকাটা", "Speaking: buying something in a shop",
    task=("জোরে বলুন (আপনি ক্রেতা): একটা শার্ট বা শাড়ি চান বলুন, রং ও মাপ জিজ্ঞেস করুন, দাম জিজ্ঞেস করুন, দুটো জিনিস তুলনা করুন "
          "(cheaper/better), একটু কম রাখতে বলুন, আর শেষে 'I'll take it' বলে কীভাবে টাকা দেবেন জিজ্ঞেস করুন।",
          "Say aloud (you are the customer): say you want a shirt or a sari, ask about colour and size, ask the price, compare "
          "two things (cheaper/better), ask for a discount, and finish with 'I'll take it' and ask how you can pay."),
    checks=[(["i'm looking for", "i want", "i'd like"], "কী চান বলেছেন", "You said what you want"),
            (["do you have", "colour", "size", "in blue", "in red", "in white", "in green", "in black"], "রং বা মাপ জিজ্ঞেস করেছেন",
             "You asked about colour or size"),
            (["how much"], "দাম জিজ্ঞেস করেছেন", "You asked the price"),
            (["cheaper", "better", "more expensive", "bigger", "smaller"], "তুলনা করেছেন", "You compared"),
            (["discount", "i'll take it", "pay by", "pay with"], "ছাড়/কেনা/টাকা দেওয়ার কথা", "You asked for a discount or paid")],
    model=("Hello. I'm looking for a sari for my mother. Do you have this one in green? How much is it? Four thousand taka? "
           "The red one is cheaper, but the green one is better. Can you give me a discount? Three thousand five hundred? "
           "OK, I'll take it. Can I pay by card?",
           "হ্যালো। আমি মায়ের জন্য একটা শাড়ি খুঁজছি। এটা কি সবুজ রঙে আছে? দাম কত? চার হাজার টাকা? লালটা সস্তা, কিন্তু সবুজটা ভালো। "
           "একটু কম রাখা যায়? সাড়ে তিন হাজার? ঠিক আছে, এটা নেব। কার্ডে দেওয়া যাবে?",
           "The customer looks for a sari for her mother, asks for green, asks the price, compares red and green, gets a lower "
           "price and pays by card."))
L.phrase("It's a bit expensive.", "ইটস আ বিট এক্সপেনসিভ", "দামটা একটু বেশি।", "The price is slightly high.",
         ("Four thousand taka? It's a bit expensive.", "চার হাজার টাকা? দামটা একটু বেশি।", "Four thousand taka? The price is slightly high."))
L.sentence("The green one is better.", "দ্য গ্রিন ওয়ান ইজ বেটার", "সবুজটা বেশি ভালো।", "The one in the colour of grass is of a higher level.",
           ("The red one is cheaper, but the green one is better.", "লালটা সস্তা, কিন্তু সবুজটা বেশি ভালো।",
            "The red one costs less, but the one in the colour of grass is of a higher level."))

# ------------------------------------------------------------------ unit test
T = U.test
T.mcq("vocab", "'receipt' মানে কী?", "What does 'receipt' mean?", ["রসিদ / a paper that shows you paid", "ছাড় / a lower price",
      "মাপ / how big something is"], 0, "receipt = রসিদ।", "receipt = a paper that shows you paid.")
T.mcq("vocab", "দোকানে কাপড় পরে মাপ দেখাকে বলে …", "Putting on clothes in a shop to check them is …", ["try on", "wear out", "pick up"], 0,
      "try on = পরে দেখা।", "try on = put on in a shop to check.")
T.mcq("vocab", "'good'-এর 'সবচেয়ে' রূপ কোনটা?", "What is the superlative of 'good'?", ["the goodest", "the better", "the best"], 2,
      "good → better → the best।", "good → better → the best.")
T.gap("grammar", "বন্ধনীর শব্দের সঠিক রূপ লিখুন: (big)", "Write the right form: (big)", "Dhaka is ___ than Sylhet.", ["bigger"],
      "big → bigger (g দুবার)।", "big → bigger (double g).")
T.gap("grammar", "বন্ধনীর শব্দের সঠিক রূপ লিখুন: (expensive)", "Write the right form: (expensive)", "Gold is ___ expensive than silver.",
      ["more"], "লম্বা বিশেষণের আগে more।", "Long adjectives use more.")
T.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["Fish is more cheaper than meat.", "Fish is cheaper then meat.",
      "Fish is cheaper than meat."], 2, "cheaper + than।", "cheaper + than.")
T.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["It's the most cheapest shop.", "It's the cheapest shop.", "It's the more cheap shop."], 1,
      "the cheapest — more/most লাগে না।", "the cheapest — no more/most.")
T.listen("শুনুন: শার্টটার দাম কত?", "Listen: how much is the shirt?", "This shirt is nine hundred and fifty taka.",
         ["950 taka", "915 taka", "590 taka"], 0, "nine hundred and fifty = ৯৫০।", "nine hundred and fifty = 950.")
T.listen("শুনুন: লোকটা কোন রং চায়?", "Listen: which colour does the man want?", "This is nice, but do you have it in white?",
         ["black", "white", "blue"], 1, "do you have it in white? — সাদা।", "do you have it in white?")
T.listen("শুনুন: কোনটা বেশি আরামদায়ক?", "Listen: which ones are more comfortable?", "The brown shoes are cheaper, but the black ones are more comfortable.",
         ["the brown shoes", "the black shoes", "they are the same"], 1, "the black ones are more comfortable।",
         "the black ones are more comfortable.")
T.tf("reading", "পড়ুন: 'Shop A: 500 taka. Shop B: 450 taka.' — Shop B is cheaper than Shop A.",
     "Read: 'Shop A: 500 taka. Shop B: 450 taka.' — Shop B is cheaper than Shop A.", True,
     "৪৫০ টাকা < ৫০০ টাকা।", "450 taka is less than 500 taka.")
T.mcq("reading", "পড়ুন: 'SALE! 20% discount on all saris this week.' — এই সপ্তাহে কী হচ্ছে?",
      "Read: 'SALE! 20% discount on all saris this week.' — What is happening this week?",
      ["Saris are cheaper.", "Saris are free.", "Saris are more expensive."], 0, "20% discount = দাম কম।", "20% discount = lower prices.")
T.type("writing", "ইংরেজিতে লিখুন: 'এটার দাম কত?'", "Write in English: 'What is the price?' (start with How)",
       ["How much is it?", "How much is this?", "How much is it"], "How much is it?", "How much is it?")
T.order("writing", "শব্দ সাজিয়ে বাক্য বানান।", "Put the words in order to make a sentence.",
        ["This", "phone", "is", "better", "than", "that", "one."], "জিনিস + is + তুলনা + than + দ্বিতীয় জিনিস।",
        "Thing + is + comparative + than + second thing.")

if __name__ == "__main__":
    U.save()
