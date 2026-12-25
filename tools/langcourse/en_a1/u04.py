from enlib import Unit

U = Unit(4, "বাসা ও আশপাশের জিনিস", "Home and things around me",
         "বাসার ঘর ও আসবাবের নাম বলতে পারবেন; কোথায় কী আছে বলতে ও জিজ্ঞেস করতে পারবেন (there is, there are); a, an, the ঠিক জায়গায় "
         "ব্যবহার করতে পারবেন; this, that, these, those দিয়ে কাছের ও দূরের জিনিস দেখাতে পারবেন; সহজ বিশেষণ দিয়ে বাসা বর্ণনা করতে পারবেন।",
         "Name the rooms and furniture in a home; say and ask what is where (there is, there are); use a, an and the in the right "
         "places; point to near and far things with this, that, these and those; describe a home with simple adjectives.")

# ------------------------------------------------------------------ vocab 1: home
L = U.lesson("vocab", "শব্দ: বাসা ও ঘর", "Words: the home and its rooms",
             intro=("ঢাকায় বেশিরভাগ মানুষ ফ্ল্যাটে থাকেন — ইংরেজিতে flat (আমেরিকায় apartment)। বাসার তলা = floor: "
                    "ground floor হলো নিচতলা, first floor হলো দোতলা (ব্রিটিশ নিয়ম, বাংলাদেশেও এভাবেই বলা হয়)।",
                    "Most people in Dhaka live in a flat (apartment in American English). A storey is a floor: the ground floor is at "
                    "street level and the first floor is one level up (the British way, also used in Bangladesh)."))
L.noun("house", "হাউস", "বাড়ি", "a building where a family lives", ("Our house is in Bogura.", "আমাদের বাড়ি বগুড়ায়।",
                                                                  "Our family home is in Bogura."), plural="houses")
L.noun("flat", "ফ্ল্যাট", "ফ্ল্যাট, বাসা (বড় বিল্ডিংয়ের ভেতরে)", "a home on one floor of a big building",
       ("We live in a flat in Mirpur.", "আমরা মিরপুরে একটা ফ্ল্যাটে থাকি।", "Our home is an apartment in Mirpur."), plural="flats")
L.noun("room", "রুম", "ঘর, রুম", "one part of a home with walls and a door", ("My room is very small.", "আমার ঘরটা খুব ছোট।",
                                                                           "The space where I sleep is tiny."), plural="rooms")
L.noun("bedroom", "বেডরুম", "শোবার ঘর", "a room where you sleep", ("There are two bedrooms in our flat.", "আমাদের ফ্ল্যাটে দুটো শোবার ঘর।",
                                                                  "Our flat has a pair of rooms for sleeping."), plural="bedrooms")
L.noun("kitchen", "কিচেন", "রান্নাঘর", "a room where you cook food", ("My mother is in the kitchen.", "আমার মা রান্নাঘরে।",
                                                                    "My mum is in the cooking room."), plural="kitchens")
L.noun("bathroom", "বাথরুম", "বাথরুম, গোসলখানা", "a room with a toilet and a shower", ("Where is the bathroom, please?", "বাথরুমটা কোথায়, দয়া করে?",
                                                                                     "Can you show me the toilet, please?"), plural="bathrooms")
L.noun("balcony", "ব্যালকনি", "বারান্দা", "a small open place outside a flat, above the street",
       ("I drink tea on the balcony.", "আমি বারান্দায় বসে চা খাই।", "I have my tea in the small open space outside."), plural="balconies")
L.noun("roof", "রুফ", "ছাদ", "the top of a building", ("Children play on the roof.", "বাচ্চারা ছাদে খেলে।", "The kids play at the top of the building."),
       plural="roofs")
L.noun("floor", "ফ্লোর", "তলা; মেঝে", "one level of a building; also the ground inside a room",
       ("Our flat is on the third floor.", "আমাদের ফ্ল্যাট চারতলায় (ব্রিটিশ গোনায় third floor)।", "Our home is three levels above the street."),
       plural="floors")
L.noun("lift", "লিফট", "লিফট", "a small room that carries people up and down a building",
       ("The lift is next to the door.", "লিফট দরজার পাশে।", "The elevator is beside the door."), plural="lifts")
L.noun("door", "ডোর", "দরজা", "what you open to go into a room or building", ("The door is big.", "দরজাটা বড়।", "The door is large."),
       plural="doors")
L.noun("window", "উইন্ডো", "জানালা", "a glass opening in a wall to let in light and air",
       ("My room has a big window.", "আমার ঘরে একটা বড় জানালা আছে।", "Lots of light comes into my room."), plural="windows")
L.noun("key", "কি", "চাবি", "a small metal thing that opens a lock", ("Where is the key?", "চাবিটা কোথায়?", "Have you seen the key?"),
       plural="keys")
L.noun("building", "বিল্ডিং", "বিল্ডিং, ভবন", "a structure with walls and a roof, such as a block of flats",
       ("Our building has ten floors.", "আমাদের বিল্ডিংটা দশতলা।", "Our block of flats is ten levels high."), plural="buildings")

# ------------------------------------------------------------------ vocab 2: things and adjectives
L = U.lesson("vocab", "শব্দ: জিনিসপত্র ও বর্ণনা", "Words: things and describing words")
L.noun("table", "টেবিল", "টেবিল", "a piece of furniture with a flat top and legs", ("The book is on the table.", "বইটা টেবিলের ওপর।",
                                                                                 "The book lies on top of the table."), plural="tables")
L.noun("chair", "চেয়ার", "চেয়ার", "a seat for one person, with a back", ("Please sit on this chair.", "দয়া করে এই চেয়ারে বসুন।",
                                                                      "Have a seat here, please."), plural="chairs")
L.noun("bed", "বেড", "খাট, বিছানা", "furniture you sleep on", ("My bed is very old.", "আমার খাটটা অনেক পুরনো।", "I have had my bed for many years."),
       plural="beds")
L.noun("fan", "ফ্যান", "পাখা, ফ্যান", "a machine that moves air to keep you cool", ("The fan is on.", "ফ্যানটা চলছে।", "The fan is running."),
       plural="fans")
L.noun("fridge", "ফ্রিজ", "ফ্রিজ", "a cold box in the kitchen for food", ("The milk is in the fridge.", "দুধ ফ্রিজে।", "The milk is in the cold box."),
       plural="fridges")
L.noun("TV", "টিভি", "টিভি", "a television, a screen for watching programmes", ("There is a TV in the living room.", "বসার ঘরে একটা টিভি আছে।",
                                                                                "The living room has a television."), plural="TVs")
L.noun("wardrobe", "ওয়ার্ডরোব", "আলমারি (কাপড় রাখার)", "a tall cupboard for clothes", ("My clothes are in the wardrobe.", "আমার কাপড় আলমারিতে।",
                                                                                      "I keep my clothes in the tall cupboard."), plural="wardrobes")
L.noun("book", "বুক", "বই", "pages with writing that you read", ("This is my English book.", "এটা আমার ইংরেজি বই।",
                                                                "I learn English from this book."), plural="books")
L.noun("pen", "পেন", "কলম", "a thing you write with", ("Can I have a pen, please?", "আমাকে একটা কলম দেবেন, দয়া করে?",
                                                    "Could you give me a pen, please?"), plural="pens")
L.noun("light", "লাইট", "বাতি, লাইট", "a lamp that makes a room bright", ("The light in the kitchen is new.", "রান্নাঘরের বাতিটা নতুন।",
                                                                        "The kitchen lamp was bought recently."), plural="lights")
L.adj("big", "বিগ", "বড়", "large in size", ("Our kitchen is big.", "আমাদের রান্নাঘর বড়।", "Our kitchen is large."))
L.adj("small", "স্মল", "ছোট", "little in size", ("The bathroom is small.", "বাথরুমটা ছোট।", "The bathroom is tiny."))
L.adj("clean", "ক্লিন", "পরিষ্কার", "free of dirt", ("My room is clean.", "আমার ঘর পরিষ্কার।", "My room is free of dirt."))
L.adj("dirty", "ডার্টি", "নোংরা, ময়লা", "with dirt on it", ("The floor is dirty.", "মেঝেটা নোংরা।", "There is dirt on the floor."))
L.adj("same", "সেইম", "একই", "exactly like another one; identical",
      ("We are in the same class.", "আমরা একই ক্লাসে পড়ি।", "We study in one class together."))
L.adj("different", "ডিফারেন্ট", "আলাদা, ভিন্ন", "unlike another one", ("Our rooms are different.", "আমাদের ঘরগুলো আলাদা রকম।",
                                                                       "Each of our rooms is unlike the others."))

# ------------------------------------------------------------------ phrases
L = U.lesson("phrases", "বাক্যাংশ: অতিথি ও বাসার প্রশ্ন", "Phrases: guests and questions about the home")
L.phrase("Come in, please.", "কাম ইন, প্লিজ", "ভেতরে আসুন।", "Please enter the house or room.",
         ("Hello, Mr Das! Come in, please.", "আসসালামু আলাইকুম, জনাব দাস! ভেতরে আসুন।", "Hi, Mr Das! Please enter."))
L.phrase("Please sit down.", "প্লিজ সিট ডাউন", "দয়া করে বসুন।", "Take a seat, please.",
         ("Please sit down. Tea?", "দয়া করে বসুন। চা খাবেন?", "Take a seat, please. Would you like some tea?"))
L.phrase("Your flat is very nice.", "ইওর ফ্ল্যাট ইজ ভেরি নাইস", "আপনার ফ্ল্যাটটা খুব সুন্দর।", "I really like your home.",
         ("Thank you! Your flat is very nice.", "ধন্যবাদ! আপনার ফ্ল্যাটটা খুব সুন্দর।", "Thanks! I really like your home."))
L.phrase("What is this?", "হোয়াট ইজ দিস", "এটা কী? (কাছের একটা জিনিস)", "Can you name this thing near me?",
         ("What is this? Is it a key?", "এটা কী? চাবি নাকি?", "Can you name this thing? Is it a key?"))
L.phrase("What are these?", "হোয়াট আর দিজ", "এগুলো কী? (কাছের একাধিক জিনিস)", "Can you name these things near me?",
         ("What are these? Are they your books?", "এগুলো কী? তোমার বই নাকি?", "Can you name these things? Do these books belong to you?"))
L.phrase("Is there a lift?", "ইজ দেয়ার আ লিফট", "লিফট আছে কি?", "Does the building have an elevator?",
         ("Your flat is on the fifth floor. Is there a lift?", "আপনার ফ্ল্যাট ছয়তলায়। লিফট আছে কি?", "Your home is high up. Does the building have an elevator?"))
L.phrase("Where is the bathroom?", "হোয়্যার ইজ দ্য বাথরুম", "বাথরুমটা কোথায়?", "Which way is the toilet?",
         ("Excuse me, where is the bathroom?", "মাফ করবেন, বাথরুমটা কোথায়?", "Sorry, which way is the toilet?"))
L.phrase("It's on the table.", "ইটস অন দ্য টেবিল", "ওটা টেবিলের ওপর।", "You can find it on top of the table.",
         ("Your phone? It's on the table.", "তোমার ফোন? ওটা টেবিলের ওপর।", "Looking for your phone? You can find it on top of the table."))
L.phrase("Please close the door.", "প্লিজ ক্লোজ দ্য ডোর", "দয়া করে দরজাটা বন্ধ করুন।", "Shut the door, please.",
         ("It's cold. Please close the door.", "ঠান্ডা লাগছে। দয়া করে দরজাটা বন্ধ করুন।", "I feel cold; shut the door, please."))
L.phrase("Turn off the light, please.", "টার্ন অফ দ্য লাইট, প্লিজ", "বাতিটা নিভিয়ে দিন, দয়া করে।", "Switch the lamp off, please.",
         ("Good night! Turn off the light, please.", "শুভ রাত্রি! বাতিটা নিভিয়ে দিন, দয়া করে।", "Sleep well! Switch the lamp off, please."))

# ------------------------------------------------------------------ sentences
L = U.lesson("sentences", "বাক্য: আমার বাসা", "Sentences: my home")
L.sentence("There is a big fridge in the kitchen.", "দেয়ার ইজ আ বিগ ফ্রিজ ইন দ্য কিচেন", "রান্নাঘরে একটা বড় ফ্রিজ আছে।",
           "The kitchen has a large fridge.", ("There is a big fridge in the kitchen, and it is new.", "রান্নাঘরে একটা বড় ফ্রিজ আছে, আর সেটা নতুন।",
                                               "The kitchen has a large, recently bought fridge."))
L.sentence("There are three rooms in our flat.", "দেয়ার আর থ্রি রুমস ইন আওয়ার ফ্ল্যাট", "আমাদের ফ্ল্যাটে তিনটা ঘর।",
           "Our flat has three rooms.", ("There are three rooms in our flat and one balcony.", "আমাদের ফ্ল্যাটে তিনটা ঘর আর একটা বারান্দা।",
                                         "Our flat has three rooms and a balcony."))
L.sentence("This is my bedroom and that is my brother's room.", "দিস ইজ মাই বেডরুম অ্যান্ড দ্যাট ইজ মাই ব্রাদার্স রুম",
           "এটা আমার শোবার ঘর আর ওটা আমার ভাইয়ের ঘর।", "Here is where I sleep, and over there is where my brother sleeps.",
           ("Look! This is my bedroom and that is my brother's room.", "দেখো! এটা আমার শোবার ঘর আর ওটা আমার ভাইয়ের ঘর।",
            "See? I sleep here, and my brother sleeps over there."))
L.sentence("These chairs are new, but that table is old.", "দিজ চেয়ার্স আর নিউ, বাট দ্যাট টেবিল ইজ ওল্ড",
           "এই চেয়ারগুলো নতুন, কিন্তু ওই টেবিলটা পুরনো।", "We bought the chairs here recently; the table over there is many years old.",
           ("These chairs are new, but that table is old and dirty.", "এই চেয়ারগুলো নতুন, কিন্তু ওই টেবিলটা পুরনো আর ময়লা।",
            "The chairs here are recent; the table there is old and has dirt on it."))
L.sentence("Our flat is on the fifth floor.", "আওয়ার ফ্ল্যাট ইজ অন দ্য ফিফথ ফ্লোর", "আমাদের ফ্ল্যাট ছয়তলায় (ব্রিটিশ গোনায় fifth floor)।",
           "Our home is five levels above the ground floor.", ("Our flat is on the fifth floor, and there is a lift.", "আমাদের ফ্ল্যাট ছয়তলায়, আর লিফট আছে।", "Our home is high up, and the building has an elevator."))
L.sentence("There isn't a lift in our building.", "দেয়ার ইজন্ট আ লিফট ইন আওয়ার বিল্ডিং", "আমাদের বিল্ডিংয়ে লিফট নেই।",
           "Our building has no elevator.", ("There isn't a lift in our building, and it has ten floors.", "আমাদের বিল্ডিংয়ে লিফট নেই, আর বিল্ডিংটা দশতলা।", "Our building has no elevator, and it is ten levels high."))
L.sentence("The kitchen is small but clean.", "দ্য কিচেন ইজ স্মল বাট ক্লিন", "রান্নাঘরটা ছোট, কিন্তু পরিষ্কার।", "The cooking room is tiny, yet it is free of dirt.",
           ("The kitchen is small but clean and nice.", "রান্নাঘরটা ছোট, কিন্তু পরিষ্কার আর সুন্দর।", "The cooking room is tiny, yet it is tidy and pleasant."))
L.sentence("We have the same TV.", "উই হ্যাভ দ্য সেইম টিভি", "আমাদের দুজনের একই টিভি।", "Our televisions are exactly alike.",
           ("Rafi and I have the same TV.", "রাফি আর আমার একই টিভি।", "Rafi's television and mine are exactly alike."))

# ------------------------------------------------------------------ grammar: articles, this/that, there is/are
L = U.lesson(
    "grammar", "ব্যাকরণ: a, an, the · this, that · there is, there are", "Grammar: a, an, the · this, that · there is, there are",
    explain=(
        "১) বাংলায় আর্টিকেল নেই ('আমার একটা বাসা আছে' বা শুধু 'বাসা আছে')। ইংরেজিতে একটা গোনা যায় এমন জিনিসের আগে "
        "সবসময় a বা an লাগে: I live in a flat। 'I live in flat' ভুল — এটাই বাংলাভাষীদের সবচেয়ে বড় ভুল।\n"
        "২) a না an — বানান নয়, প্রথম ধ্বনি দেখুন: ব্যঞ্জনধ্বনির আগে a (a book, a university), স্বরধ্বনির আগে an "
        "(an egg, an old chair, an hour)।\n"
        "৩) the = নির্দিষ্ট জিনিস, যেটা আমরা দুজনেই চিনি বা যেটা একটাই: There is a fan in my room. The fan is new। the sun, the kitchen (আমাদের বাসার রান্নাঘর)।\n"
        "৪) কাছে একটা: this; দূরে একটা: that; কাছে একাধিক: these; দূরে একাধিক: those। 'this chairs' ভুল — these chairs।\n"
        "৫) কিছু আছে বলতে: একটা হলে there is (There is a TV), একাধিক হলে there are (There are two beds)। "
        "না-বোধক: there isn't / there aren't; প্রশ্ন: Is there …? Are there …?\n"
        "৬) বাংলার মতো 'My room has a fan' বলা যায়, কিন্তু 'In my room have a fan' ভুল — বলুন There is a fan in my room।",
        "1) Bangla has no articles. In English one countable thing always needs a or an: I live in a flat. 'I live in flat' is "
        "wrong — this is the biggest mistake Bangla speakers make.\n"
        "2) a or an depends on the first sound, not the spelling: a before a consonant sound (a book, a university), an before a "
        "vowel sound (an egg, an old chair, an hour).\n"
        "3) the = the one we both know, or the only one: There is a fan in my room. The fan is new. the sun, the kitchen (in our home).\n"
        "4) One near: this; one far: that; more near: these; more far: those. 'this chairs' is wrong — these chairs.\n"
        "5) To say something exists: one thing — there is (There is a TV); more — there are (There are two beds). "
        "Negative: there isn't / there aren't; question: Is there …? Are there …?\n"
        "6) 'My room has a fan' is fine, but 'In my room have a fan' (word for word from Bangla) is wrong — say There is a fan in my room."),
    table=[["", "one", "more than one"], ["near", "this chair", "these chairs"], ["far", "that chair", "those chairs"],
           ["exists", "there is a chair", "there are two chairs"], ["consonant sound", "a chair", "—"], ["vowel sound", "an old chair", "—"]])
L.phrase("a table · an old table", "আ টেবিল · অ্যান ওল্ড টেবিল", "একটা টেবিল · একটা পুরনো টেবিল — স্বরধ্বনির আগে an",
         "a before a consonant sound, an before a vowel sound",
         ("I have a table and an old chair.", "আমার একটা টেবিল আর একটা পুরনো চেয়ার আছে।", "I own one table and one chair that is many years old."))
L.phrase("the kitchen · the sun", "দ্য কিচেন · দ্য সান", "রান্নাঘরটা (আমাদের) · সূর্য — the = নির্দিষ্ট বা একটাই",
         "the: the one we both know, or the only one",
         ("There is a fan in the kitchen. The fan is new.", "রান্নাঘরে একটা ফ্যান আছে। ফ্যানটা নতুন।", "The kitchen has a fan, and that fan was bought recently."))
L.phrase("this book · that book", "দিস বুক · দ্যাট বুক", "এই বই (কাছে) · ওই বই (দূরে)", "this: one thing near me; that: one thing far from me",
         ("This book is mine and that book is yours.", "এই বইটা আমার আর ওই বইটা তোমার।", "The book here belongs to me; the one over there belongs to you."))
L.phrase("these pens · those pens", "দিজ পেনস · দৌজ পেনস", "এই কলমগুলো (কাছে) · ওই কলমগুলো (দূরে)", "more than one: these (near), those (far)",
         ("These pens are new, but those pens are old.", "এই কলমগুলো নতুন, কিন্তু ওই কলমগুলো পুরনো।", "The pens here are recent; the pens over there are old."))
L.phrase("There is a bed.", "দেয়ার ইজ আ বেড", "একটা খাট আছে। (একটা জিনিস)", "One bed is in the room.",
         ("There is a bed in my room.", "আমার ঘরে একটা খাট আছে।", "My room has one bed."))
L.phrase("There are two beds.", "দেয়ার আর টু বেডস", "দুটো খাট আছে। (একাধিক জিনিস)", "The room has a pair of beds.",
         ("There are two beds in our bedroom.", "আমাদের শোবার ঘরে দুটো খাট আছে।", "Our bedroom has a pair of beds."))
L.gap("grammar", "a, an বা the লিখুন।", "Write a, an or the.", "I live in ___ flat in Badda.", ["a"],
      "একটা ফ্ল্যাট, প্রথমবার বলছি, ব্যঞ্জনধ্বনি f — তাই a।", "One flat, said for the first time, starting with a consonant sound — a.")
L.gap("grammar", "is বা are লিখুন।", "Write is or are.", "There ___ two windows in my room.", ["are"],
      "two windows = একাধিক, তাই there are।", "two windows = more than one, so there are.")
L.mcq("grammar", "কাছের দুটো চেয়ার দেখিয়ে — কোনটা ঠিক?", "Pointing at two chairs near you — which is correct?",
      ["This chairs are new.", "These chairs are new.", "These chair are new."], 1,
      "কাছে একাধিক = these, আর chairs বহুবচন।", "More than one near = these, and chairs is plural.")
L.order("grammar", "শব্দ সাজিয়ে বাক্য বানান।", "Put the words in order to make a sentence.", ["There", "is", "a", "fan", "in", "the", "kitchen."],
        "There is + a + জিনিস + জায়গা। 'In the kitchen have a fan' ভুল।", "There is + a + thing + place. 'In the kitchen have a fan' is wrong.")

# ------------------------------------------------------------------ reading
L = U.lesson(
    "reading", "পড়া: টু-লেট বিজ্ঞাপন", "Reading: a To-Let notice",
    text=("TO-LET. A nice flat in Dhanmondi, Road 8. The flat is on the fourth floor, and there is a lift. "
          "There are three bedrooms, two bathrooms, a big kitchen and a living room. There is also a small balcony. "
          "The rooms are clean and bright. There is gas and water all day. The rent is 35,000 taka a month. "
          "Families only, please. Call Mr Habib: 01712 345678.",
          "টু-লেট। ধানমন্ডি ৮ নম্বর রোডে একটা সুন্দর ফ্ল্যাট। ফ্ল্যাটটা পাঁচতলায় (ব্রিটিশ গোনায় fourth floor), লিফট আছে। "
          "তিনটা শোবার ঘর, দুটো বাথরুম, একটা বড় রান্নাঘর আর একটা বসার ঘর। একটা ছোট বারান্দাও আছে। "
          "ঘরগুলো পরিষ্কার আর আলো-ঝলমলে। সারাদিন গ্যাস ও পানি থাকে। ভাড়া মাসে ৩৫,০০০ টাকা। "
          "শুধু পরিবারের জন্য। যোগাযোগ: জনাব হাবিব, 01712 345678।",
          "A notice for a flat to rent in Dhanmondi: fourth floor with a lift, three bedrooms, two bathrooms, a big kitchen, a living "
          "room and a small balcony. The rent is 35,000 taka a month, for families only; call Mr Habib."))
L.phrase("To-Let", "টু-লেট", "ভাড়া দেওয়া হবে (বাসার গায়ে টাঙানো সাইনবোর্ড)", "a sign that says a home is free to rent (used in Bangladesh)",
         ("There is a To-Let sign on that building.", "ওই বিল্ডিংয়ে একটা টু-লেট সাইনবোর্ড আছে।", "That building shows a sign: a flat for rent."))
L.noun("rent", "রেন্ট", "বাসাভাড়া", "the money you pay every month to live in a home",
       ("The rent is 20,000 taka.", "ভাড়া ২০,০০০ টাকা।", "You pay 20,000 taka a month for the home."), plural="rents")
L.adj("bright", "ব্রাইট", "আলো-ঝলমলে", "full of light", ("My room is bright and clean.", "আমার ঘর আলো-ঝলমলে আর পরিষ্কার।",
                                                        "My room has lots of light and is free of dirt."))
L.noun("gas", "গ্যাস", "গ্যাস (রান্নার)", "the fuel for cooking that comes by pipe or in a cylinder",
       ("There is gas in the kitchen all day.", "রান্নাঘরে সারাদিন গ্যাস থাকে।", "You can cook at any hour; the fuel is there all the time."))
L.tf("reading", "ফ্ল্যাটে দুটো শোবার ঘর।", "The flat has two bedrooms.", False,
     "লেখায় আছে three bedrooms — তিনটা।", "The text says three bedrooms.")
L.mcq("reading", "ভাড়া কত?", "How much is the rent?", ["3,500 taka", "35,000 taka", "53,000 taka"], 1,
      "The rent is 35,000 taka a month।", "The rent is 35,000 taka a month.")
L.tf("reading", "বিল্ডিংয়ে লিফট আছে।", "There is a lift in the building.", True,
     "লেখায় আছে there is a lift।", "The text says there is a lift.")

# ------------------------------------------------------------------ listening
L = U.lesson(
    "listening", "শোনা: বন্ধুর নতুন ফ্ল্যাট", "Listening: a friend's new flat",
    script=[
        ("A", "Welcome to my new flat! Come in, please.", "আমার নতুন ফ্ল্যাটে স্বাগতম! ভেতরে আসো।", "I am happy you are here in my new home! Please enter."),
        ("B", "Thank you. Wow, it's very big!", "ধন্যবাদ। বাহ, অনেক বড়!", "Thanks. It is so large!"),
        ("A", "Yes, there are three rooms. This is the living room.", "হ্যাঁ, তিনটা ঘর। এটা বসার ঘর।", "Right, it has three rooms. Here we sit and relax."),
        ("B", "Is that your bedroom?", "ওটা কি তোমার শোবার ঘর?", "Do you sleep in that room?"),
        ("A", "No, that's my sister's room. My room is here, next to the kitchen.", "না, ওটা আমার বোনের ঘর। আমার ঘর এখানে, রান্নাঘরের পাশে।",
         "That one belongs to my sister; mine is here, beside the kitchen."),
        ("B", "Your room is very clean!", "তোমার ঘর তো খুব পরিষ্কার!", "There is no dirt at all in your room!"),
        ("A", "Thanks. Look, there is a small balcony too.", "ধন্যবাদ। দেখো, একটা ছোট বারান্দাও আছে।", "Thanks. See, the flat also has a little balcony."),
        ("B", "Nice! Is there a lift in the building?", "সুন্দর! বিল্ডিংয়ে লিফট আছে?", "Lovely! Does the building have an elevator?"),
        ("A", "Yes, there is. We are on the sixth floor.", "হ্যাঁ, আছে। আমরা সাততলায়।", "It does. Our home is six levels above the ground floor."),
    ])
L.word("interj", "Welcome!", "ওয়েলকাম", "স্বাগতম!", "a word to greet a guest who arrives",
       ("Welcome to our house!", "আমাদের বাড়িতে স্বাগতম!", "We are glad you have come to our home!"))
L.word("interj", "Wow!", "ওয়াও", "বাহ! (অবাক হলে)", "a word you say when you are surprised or impressed",
       ("Wow! Your flat is very big!", "বাহ! তোমার ফ্ল্যাটটা অনেক বড়!", "Amazing, your home is so large!"))
L.noun("living room", "লিভিং রুম", "বসার ঘর", "the room where a family sits, talks and watches TV",
       ("We watch TV in the living room.", "আমরা বসার ঘরে টিভি দেখি।", "We see programmes on the television in the sitting room."),
       plural="living rooms")
L.listen("শুনুন: ফ্ল্যাটে কয়টা ঘর?", "Listen: how many rooms are in the flat?", "Yes, there are three rooms. This is the living room.",
         ["two", "three", "four"], 1, "there are three rooms = তিনটা ঘর।", "there are three rooms.")
L.listen("শুনুন: রান্নাঘরের পাশে কার ঘর?", "Listen: whose room is next to the kitchen?",
         "No, that's my sister's room. My room is here, next to the kitchen.", ["his sister's room", "his own room", "his mother's room"], 1,
         "My room is here, next to the kitchen — তার নিজের ঘর।", "My room is here, next to the kitchen — his own room.")
L.listen("শুনুন: ফ্ল্যাটটা কততলায়?", "Listen: which floor is the flat on?", "Yes, there is. We are on the sixth floor.",
         ["the fourth floor", "the fifth floor", "the sixth floor"], 2, "sixth floor = ব্রিটিশ গোনায় ষষ্ঠ তলা (আমাদের সাততলা)।",
         "the sixth floor.")

# ------------------------------------------------------------------ writing
L = U.lesson(
    "writing", "লেখা: আমার বাসার বর্ণনা", "Writing: describe my home",
    task=("আপনার বাসা বা ফ্ল্যাট নিয়ে ৫-৬টি বাক্য লিখুন: কোথায়, কততলায়, কয়টা ঘর (there are), কোন ঘরে কী আছে (there is), "
          "আর বিশেষণ দিয়ে বর্ণনা (big, small, clean …)। a, an, the ভুলবেন না।",
          "Write 5-6 sentences about your home or flat: where it is, which floor, how many rooms (there are), what is in a room "
          "(there is), and describe it with adjectives (big, small, clean …). Do not forget a, an, the."),
    min_words=30,
    checks=[(["i live in", "my home", "my house", "my flat", "our flat", "our house"], "বাসা কোথায় লিখেছেন", "You wrote where your home is"),
            (["there is", "there's"], "there is ব্যবহার করেছেন", "You used there is"),
            (["there are"], "there are ব্যবহার করেছেন", "You used there are"),
            (["big", "small", "clean", "new", "old", "nice", "bright"], "বিশেষণ দিয়ে বর্ণনা করেছেন", "You described with adjectives"),
            (["the kitchen", "the bedroom", "the living room", "the bathroom", "my room", "my bedroom", "the balcony"], "একটা ঘরের কথা লিখেছেন", "You wrote about a room")],
    model=("I live in a flat in Mohammadpur. Our flat is on the second floor. There are three rooms and a small kitchen. "
           "There is a big window in my room, so it is very bright. The living room is small but clean.",
           "আমি মোহাম্মদপুরে একটা ফ্ল্যাটে থাকি। আমাদের ফ্ল্যাট তিনতলায় (second floor)। তিনটা ঘর আর একটা ছোট রান্নাঘর আছে। "
           "আমার ঘরে একটা বড় জানালা আছে, তাই ঘরটা খুব আলো-ঝলমলে। বসার ঘরটা ছোট, কিন্তু পরিষ্কার।",
           "A second-floor flat in Mohammadpur with three rooms and a small kitchen; the writer's room has a big window, and the living room is small but clean."))
L.sentence("My room is small but bright.", "মাই রুম ইজ স্মল বাট ব্রাইট", "আমার ঘরটা ছোট, কিন্তু আলো-ঝলমলে।", "My room is tiny, yet it has lots of light.",
           ("My room is small but bright, with a big window.", "আমার ঘরটা ছোট, কিন্তু বড় জানালার জন্য আলো-ঝলমলে।",
            "My room is tiny, yet a large window gives it lots of light."))
L.sentence("There is a TV in the living room.", "দেয়ার ইজ আ টিভি ইন দ্য লিভিং রুম", "বসার ঘরে একটা টিভি আছে।", "The sitting room has a television.",
           ("There is a TV in the living room and a fan.", "বসার ঘরে একটা টিভি আর একটা ফ্যান আছে।", "The sitting room has a television and a fan."))

# ------------------------------------------------------------------ speaking
L = U.lesson(
    "speaking", "বলা: ভিডিও কলে নিজের ঘর দেখান", "Speaking: show your room on a video call",
    task=("ভিডিও কলে একজন বন্ধুকে আপনার ঘর দেখাচ্ছেন — জোরে বলুন: এটা কোন ঘর, ঘরে কী কী আছে (there is, there are), "
          "this/that/these দিয়ে জিনিস দেখান, আর ঘরটা কেমন (big, small, clean …)।",
          "You are showing your room to a friend on a video call. Say aloud: which room it is, what is in it (there is, there are), "
          "point to things with this/that/these, and say what the room is like (big, small, clean …)."),
    checks=[(["this is my"], "ঘরের পরিচয় দিয়েছেন (This is my …)", "You named the room (This is my …)"),
            (["there is", "there's"], "there is বলেছেন", "You said there is"),
            (["there are"], "there are বলেছেন", "You said there are"),
            (["these", "those", "that"], "these/those/that দিয়ে দেখিয়েছেন", "You pointed with these/those/that"),
            (["big", "small", "clean", "new", "old", "same", "different", "bright"], "ঘরের বর্ণনা দিয়েছেন", "You described the room")],
    model=("Look, this is my room. It is small but very clean. There is a bed, a table and a chair. There are two windows. "
           "These books are for my English class, and that is my wardrobe.",
           "দেখো, এটা আমার ঘর। ছোট, কিন্তু খুব পরিষ্কার। একটা খাট, একটা টেবিল আর একটা চেয়ার আছে। দুটো জানালা আছে। "
           "এই বইগুলো আমার ইংরেজি ক্লাসের, আর ওটা আমার আলমারি।",
           "The speaker shows a small, clean room with a bed, a table, a chair and two windows, English books and a wardrobe."))
L.phrase("Look, this is my room.", "লুক, দিস ইজ মাই রুম", "দেখো, এটা আমার ঘর।", "See, here is the place where I sleep and study.",
         ("Look, this is my room. It is small.", "দেখো, এটা আমার ঘর। ছোট।", "See, here is my room; it is tiny."))
L.sentence("These two chairs are the same.", "দিজ টু চেয়ার্স আর দ্য সেইম", "এই দুটো চেয়ার একই রকম।", "The pair of chairs here look exactly alike.",
           ("These two chairs are the same, but the tables are different.", "এই দুটো চেয়ার একই রকম, কিন্তু টেবিলগুলো আলাদা।",
            "The chairs here are alike, but the tables are unlike each other."))

# ------------------------------------------------------------------ unit test
T = U.test
T.mcq("vocab", "'kitchen' মানে কী?", "What does 'kitchen' mean?", ["রান্নাঘর / a room for cooking", "শোবার ঘর / a room for sleeping",
                                                                  "বারান্দা / a small open place outside"], 0,
      "kitchen = রান্নাঘর।", "kitchen = a room for cooking.")
T.mcq("vocab", "কাপড় রাখার আলমারি ইংরেজিতে কী?", "What is a tall cupboard for clothes called?", ["fridge", "wardrobe", "balcony"], 1,
      "wardrobe = কাপড়ের আলমারি।", "wardrobe = a tall cupboard for clothes.")
T.mcq("vocab", "'clean'-এর উল্টো কোনটা?", "What is the opposite of 'clean'?", ["dirty", "bright", "small"], 0,
      "clean (পরিষ্কার) ↔ dirty (নোংরা)।", "clean ↔ dirty.")
T.gap("grammar", "a বা an লিখুন।", "Write a or an.", "There is ___ old fan in my room.", ["an"],
      "old স্বরধ্বনি দিয়ে শুরু, তাই an।", "old starts with a vowel sound, so an.")
T.gap("grammar", "is বা are লিখুন।", "Write is or are.", "There ___ a big fridge in the kitchen.", ["is"],
      "একটা ফ্রিজ, তাই there is।", "One fridge, so there is.")
T.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["I live in flat.", "I live in a flat.", "I live in an flat."], 1,
      "একটা ফ্ল্যাট = a flat; আর্টিকেল বাদ দেওয়া যাবে না।", "One flat = a flat; the article cannot be left out.")
T.mcq("grammar", "দূরের কয়েকটা বই দেখিয়ে — কোনটা ঠিক?", "Pointing at some books far from you — which is correct?",
      ["Those books are mine.", "That books are mine.", "These book are mine."], 0,
      "দূরে একাধিক = those।", "More than one, far away = those.")
T.listen("শুনুন: কয়টা বাথরুম?", "Listen: how many bathrooms are there?", "There are two bedrooms and one bathroom in my flat.",
         ["one", "two", "three"], 0, "one bathroom = একটা বাথরুম।", "one bathroom.")
T.listen("শুনুন: চাবিটা কোথায়?", "Listen: where is the key?", "Your key? It's on the table in the kitchen.",
         ["on the bed", "on the table", "in the wardrobe"], 1, "on the table = টেবিলের ওপর।", "on the table.")
T.listen("শুনুন: ঘরটা কেমন?", "Listen: what is the room like?", "My new room is big and very bright.", ["small and dark", "big and bright", "old and dirty"], 1,
         "big and very bright = বড় আর আলো-ঝলমলে।", "big and very bright.")
T.tf("reading", "পড়ুন: 'Flat for rent in Uttara. Two bedrooms, no lift, 18,000 taka.' — ফ্ল্যাটে লিফট আছে।",
     "Read: 'Flat for rent in Uttara. Two bedrooms, no lift, 18,000 taka.' — The flat has a lift.", False,
     "no lift = লিফট নেই।", "no lift.")
T.mcq("reading", "পড়ুন: 'Our flat has three rooms. My room is next to the balcony.' — ফ্ল্যাটে কয়টা ঘর?",
      "Read: 'Our flat has three rooms. My room is next to the balcony.' — How many rooms are in the flat?", ["2", "3", "4"], 1,
      "three rooms = তিনটা ঘর।", "three rooms.")
T.type("writing", "ইংরেজিতে লিখুন: 'আমার ঘরে একটা ফ্যান আছে।' (There is দিয়ে)", "Write in English with There is: 'My room has a fan.'",
       ["There is a fan in my room.", "There is a fan in my room"], "There is a fan in my room.", "There is a fan in my room.")
T.order("writing", "শব্দ সাজিয়ে প্রশ্ন বানান।", "Put the words in order to make a question.", ["Is", "there", "a", "lift?"],
        "প্রশ্নে is আগে: Is there …?", "In a question is comes first: Is there …?")

if __name__ == "__main__":
    U.save()
