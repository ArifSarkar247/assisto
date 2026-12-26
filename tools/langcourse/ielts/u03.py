from enlib import Unit

U = Unit(3, "লিসেনিং: ম্যাপ, পথ ও বহুনির্বাচনী (Part 2-ধাঁচ)", "Listening: maps, directions and multiple choice (Part 2 style)",
         "একজন গাইডের বর্ণনা শুনে ম্যাপে জায়গা চিনতে পারবেন (to the left of, at the end of, opposite); পথ বোঝার ক্রিয়া বুঝবেন (go past, "
         "walk along, cross); বহুনির্বাচনী প্রশ্নে কাছাকাছি শোনানো ভুল উত্তর বাদ দিতে পারবেন।",
         "Follow a guide's talk and find places on a map (to the left of, at the end of, opposite); understand direction verbs (go past, "
         "walk along, cross); rule out wrong options that sound close in multiple-choice questions.")

# ------------------------------------------------------------------ vocab 1: places on a map
L = U.lesson("vocab", "শব্দ: ম্যাপের জায়গা", "Words: places on a map",
             intro=("Part 2-এ প্রায়ই একজন গাইড বা কর্মকর্তা কোনো পার্ক, জাদুঘর বা ক্যাম্পাসের বর্ণনা দেন। ম্যাপের শব্দগুলো আগে থেকে চিনুন।",
                    "In Part 2 a guide or an official often describes a park, a museum or a campus. Learn the map words first."))
L.noun("entrance", "এন্ট্রান্স", "প্রবেশপথ", "the door or gate where you go in",
       ("The main entrance is on Park Road.", "প্রধান প্রবেশপথ পার্ক রোডে।", "You go in from Park Road."), plural="entrances")
L.noun("exit", "এক্সিট", "বের হওয়ার পথ", "the door or gate where you go out",
       ("The exit is next to the cafe.", "বের হওয়ার পথ ক্যাফের পাশে।", "You go out close to the cafe."), plural="exits", forms=["cafe"])
L.noun("cafe", "ক্যাফে", "ক্যাফে, ছোট খাবারের দোকান", "a small place that sells drinks and light meals",
       ("Let's have tea at the cafe.", "চলো ক্যাফেতে চা খাই।", "We can drink tea at the little restaurant."), plural="cafes")
L.noun("gallery", "গ্যালারি", "প্রদর্শনী কক্ষ, গ্যালারি", "a room or a building where people look at art or old things",
       ("The photo gallery is upstairs.", "ছবির গ্যালারি ওপরতলায়।", "The room with photos is on the floor above."), plural="galleries",
       forms=["upstairs", "art"])
L.noun("car park", "কার পার্ক", "গাড়ি রাখার জায়গা", "an area where you can leave a car",
       ("The car park is behind the main building.", "গাড়ি রাখার জায়গা প্রধান ভবনের পেছনে।", "You can leave your car at the back of the main building."),
       plural="car parks")
L.noun("path", "পাথ", "হাঁটার পথ", "a narrow way for walking",
       ("Follow the path along the lake.", "লেকের পাশের পথ ধরে চলুন।", "Walk on the narrow way by the lake."), plural="paths",
       forms=["follow", "narrow"])
L.noun("bridge", "ব্রিজ", "সেতু", "a structure that goes over a river or a road",
       ("Cross the small bridge to the island.", "ছোট সেতুটা পার হয়ে দ্বীপে যান।", "Go over the little bridge to the island."), plural="bridges")
L.noun("toilet", "টয়লেট", "শৌচাগার", "a room with a toilet you can use",
       ("The toilets are near the exit.", "শৌচাগার বের হওয়ার পথের কাছে।", "You can find the toilets close to the exit."), plural="toilets")
L.noun("information desk", "ইনফরমেশন ডেস্ক", "তথ্যকেন্দ্র", "a place where staff answer visitors' questions",
       ("Ask at the information desk for a map.", "ম্যাপের জন্য তথ্যকেন্দ্রে জিজ্ঞেস করুন।", "Get a map from the help desk."),
       plural="information desks", forms=["staff", "visitors", "help"])
L.noun("garden", "গার্ডেন", "বাগান", "an area with plants and flowers",
       ("There is a rose garden in the middle.", "মাঝখানে একটা গোলাপ বাগান আছে।", "In the centre there are roses."), plural="gardens",
       forms=["rose", "roses", "flowers"])
L.noun("playground", "প্লেগ্রাউন্ড", "খেলার মাঠ (শিশুদের)", "a place with swings for children to play",
       ("The playground is to the left of the lake.", "খেলার মাঠ লেকের বাঁ দিকে।", "The children's play area is on the left side of the lake."),
       plural="playgrounds", forms=["swings"])
L.noun("staff", "স্টাফ", "কর্মী (সবাই মিলে)", "the people who work in a place",
       ("The staff wear green shirts.", "কর্মীরা সবুজ শার্ট পরেন।", "The people who work there have green shirts."), plural="-")
L.noun("visitor", "ভিজিটর", "দর্শনার্থী", "a person who comes to see a place",
       ("The museum has many visitors on Friday.", "শুক্রবার জাদুঘরে অনেক দর্শনার্থী আসেন।", "Lots of people come to see the museum on Friday."),
       plural="visitors")

# ------------------------------------------------------------------ vocab 2: position and direction
L = U.lesson("vocab", "শব্দ: অবস্থান ও দিক", "Words: position and direction",
             intro=("A1-এ next to, opposite শিখেছেন। এবার ম্যাপের জন্য লম্বা বাক্যাংশ: to the left of, at the end of, in the corner — আর চলার ক্রিয়া: go past, walk along।",
                    "At A1 you learnt next to and opposite. Now the longer map phrases: to the left of, at the end of, in the corner — and "
                    "movement verbs: go past, walk along."))
L.phrase("to the left of", "টু দ্য লেফট অফ", "… এর বাঁ দিকে", "on the left side of",
         ("The cafe is to the left of the entrance.", "ক্যাফে প্রবেশপথের বাঁ দিকে।", "The cafe is on the left side of the way in."))
L.phrase("to the right of", "টু দ্য রাইট অফ", "… এর ডান দিকে", "on the right side of",
         ("The gallery is to the right of the garden.", "গ্যালারি বাগানের ডান দিকে।", "The gallery is on the right side of the garden."))
L.phrase("at the end of", "অ্যাট দ্য এন্ড অফ", "… এর শেষ মাথায়", "where something finishes",
         ("The toilets are at the end of the path.", "শৌচাগার পথের শেষ মাথায়।", "You find the toilets where the path finishes."))
L.phrase("in the corner", "ইন দ্য কর্নার", "কোণায়", "where two sides meet",
         ("The shop is in the corner of the building.", "দোকানটা ভবনের কোণায়।", "The shop is where two walls of the building meet."), forms=["meet"])
L.phrase("in the middle of", "ইন দ্য মিডল অফ", "… এর মাঝখানে", "in the centre of",
         ("There is a fountain in the middle of the garden.", "বাগানের মাঝখানে একটা ফোয়ারা আছে।", "A fountain stands at the centre of the garden."),
         forms=["fountain", "centre", "stands"])
L.phrase("go past", "গো পাস্ট", "… পার হয়ে যাওয়া (পাশ দিয়ে)", "to walk by something and keep going",
         ("Go past the cafe and turn right.", "ক্যাফে পার হয়ে ডানে ঘুরুন।", "Walk by the cafe, then turn right."), forms=["turn"])
L.phrase("walk along", "ওয়াক অ্যালং", "… ধরে হাঁটা", "to walk from one end of a road or a path towards the other",
         ("Walk along the river for five minutes.", "পাঁচ মিনিট নদীর ধার ধরে হাঁটুন।", "Follow the river on foot for five minutes."), forms=["towards"])
L.verb("turn", "টার্ন", "ঘোরা, মোড় নেওয়া", "to change direction",
       ("Turn left at the bridge.", "সেতুর কাছে বাঁয়ে ঘুরুন।", "Change direction to the left at the bridge."),
       s3="turns", ing="turning", past="turned", forms=["direction"])
L.verb("close", "ক্লোজ", "বন্ধ করা, বন্ধ হওয়া", "to shut; to stop being open for people",
       ("The museum closes at five on Friday.", "শুক্রবার জাদুঘর পাঁচটায় বন্ধ হয়।", "The museum shuts at five on Friday."),
       s3="closes", ing="closing", past="closed", forms=["shuts", "shut"])
L.word("prep", "towards", "টুওয়ার্ডস", "… এর দিকে", "in the direction of",
       ("Walk towards the lake.", "লেকের দিকে হাঁটুন।", "Go in the direction of the lake."))
L.word("adv", "straight on", "স্ট্রেইট অন", "সোজা সামনে", "forward, without turning",
       ("Go straight on until you see the gate.", "গেট না দেখা পর্যন্ত সোজা চলুন।", "Keep walking forward up to the gate."), forms=["forward", "until"])
L.word("prep", "beside", "বিসাইড", "পাশে", "at the side of, next to",
       ("The bench is beside the tree.", "বেঞ্চটা গাছের পাশে।", "The seat is next to the tree."), forms=["bench"])
L.word("adv", "upstairs", "আপস্টেয়ার্স", "ওপরতলায়", "on a higher floor",
       ("The photo gallery is upstairs.", "ছবির গ্যালারি ওপরতলায়।", "The photo room is on the floor above."))
L.adj("located", "লোকেটেড", "অবস্থিত", "in a particular place",
      ("The museum is located in the old town.", "জাদুঘরটা পুরান শহরে অবস্থিত।", "You can find the museum in the old part of the city."),
      forms=["particular"])

# ------------------------------------------------------------------ phrases
L = U.lesson("phrases", "বাক্যাংশ: গাইডের কথা ও বহুনির্বাচনী", "Phrases: a guide's talk and multiple choice")
L.phrase("As you come in, …", "অ্যাজ ইউ কাম ইন", "ঢোকার সময়, … (ম্যাপের শুরুর বিন্দু)", "the starting point of a map description",
         ("As you come in, the ticket office is on your right.", "ঢুকতেই টিকিট অফিস আপনার ডানে।", "At the way in, the ticket office is on your right."),
         forms=["office"])
L.phrase("on your left", "অন ইওর লেফট", "আপনার বাঁ দিকে", "on the left side from where you stand",
         ("When you cross the bridge, the garden is on your left.", "সেতু পার হলে বাগান আপনার বাঁ দিকে।", "After the bridge, the garden is on the left side."))
L.phrase("You can't miss it.", "ইউ কান্ট মিস ইট", "চোখ এড়াবে না।", "It is very easy to find; you will not fail to see it.",
         ("The red building is opposite the gate. You can't miss it.", "লাল ভবনটা গেটের উল্টো দিকে। চোখ এড়াবে না।",
          "The red building faces the gate. You will not fail to see it."), forms=["faces", "fail"])
L.phrase("I'll start with …", "আইল স্টার্ট উইথ", "শুরু করছি … দিয়ে (বক্তা বিষয় বদলাচ্ছেন)", "the speaker begins a new point",
         ("I'll start with the opening times.", "শুরু করছি খোলার সময় দিয়ে।", "First, the speaker talks about when it is open."), forms=["opening", "times"])
L.phrase("Moving on to …", "মুভিং অন টু", "এবার … প্রসঙ্গে (নতুন অংশ শুরু)", "a signal that the next topic is starting",
         ("Moving on to the prices, children go free.", "এবার দামের কথা: শিশুদের টাকা লাগে না।", "Next, about the prices: children enter for free."))
L.phrase("This is a change from last year.", "দিস ইজ আ চেঞ্জ ফ্রম লাস্ট ইয়ার", "গত বছরের চেয়ে এটা নতুন বদল।", "Things are different now compared with last year.",
         ("The cafe now closes at six. This is a change from last year.", "ক্যাফে এখন ছয়টায় বন্ধ হয়। গত বছরের চেয়ে এটা নতুন বদল।",
          "The cafe shuts at six now; things are different compared with last year."), forms=["compared", "shuts"])
L.phrase("Most visitors think …, but …", "মোস্ট ভিজিটরস থিংক … বাট", "বেশিরভাগ দর্শনার্থী মনে করেন …, কিন্তু … (ফাঁদ: আসল উত্তর পরে)",
         "a trap: the real answer comes after but",
         ("Most visitors think the gallery is the best thing to see, but the garden is more popular.", "বেশিরভাগ মনে করেন গ্যালারি সেরা, কিন্তু বাগানটা বেশি জনপ্রিয়।",
          "People expect the gallery to be the favourite; in fact the garden is liked more."), forms=["expect", "favourite"])
L.phrase("free of charge", "ফ্রি অফ চার্জ", "বিনা মূল্যে", "with a price of zero",
         ("Entry for children is free of charge.", "শিশুদের প্রবেশ বিনা মূল্যে।", "Children go in for free."), forms=["entry"])

# ------------------------------------------------------------------ sentences
L = U.lesson("sentences", "বাক্য: ম্যাপের বর্ণনা", "Sentences: describing a map")
L.sentence("The cafe is located between the gallery and the lake.", "দ্য ক্যাফে ইজ লোকেটেড বিটুইন দ্য গ্যালারি অ্যান্ড দ্য লেক",
           "ক্যাফেটা গ্যালারি আর লেকের মাঝখানে অবস্থিত।", "You find the cafe in the space with the gallery on one side and the lake on the other.",
           ("On the map, the cafe is located between the gallery and the lake.", "ম্যাপে ক্যাফেটা গ্যালারি আর লেকের মাঝখানে অবস্থিত।",
            "On the map, the cafe sits with the gallery on one side and the lake on the other."), forms=["sits", "side", "space"])
L.sentence("Walk along the path and go past the playground.", "ওয়াক অ্যালং দ্য পাথ অ্যান্ড গো পাস্ট দ্য প্লেগ্রাউন্ড",
           "পথ ধরে হাঁটুন আর খেলার মাঠ পার হয়ে যান।", "Follow the path and walk by the children's play area.",
           ("First walk along the path and go past the playground.", "প্রথমে পথ ধরে হাঁটুন আর খেলার মাঠ পার হয়ে যান।",
            "First follow the path and walk by the children's play area."))
L.sentence("The toilets are at the end of the corridor.", "দ্য টয়লেটস আর অ্যাট দ্য এন্ড অফ দ্য করিডর", "শৌচাগার বারান্দার শেষ মাথায়।",
           "You find the toilets where the long hall finishes.",
           ("On the first floor, the toilets are at the end of the corridor.", "দোতলায়, শৌচাগার বারান্দার শেষ মাথায়।",
            "On the first floor, the toilets are where the long hall finishes."), forms=["corridor", "hall"])
L.sentence("The new gallery is opposite the main entrance.", "দ্য নিউ গ্যালারি ইজ অপজিট দ্য মেইন এন্ট্রান্স", "নতুন গ্যালারিটা প্রধান প্রবেশপথের ঠিক উল্টো দিকে।",
           "The new gallery faces the main way in.",
           ("You can't miss it: the new gallery is opposite the main entrance.", "চোখ এড়াবে না: নতুন গ্যালারিটা প্রধান প্রবেশপথের উল্টো দিকে।",
            "You will not fail to see it: the new gallery faces the main way in."))
L.sentence("Turn right at the fountain and the shop is on your left.", "টার্ন রাইট অ্যাট দ্য ফাউন্টেন অ্যান্ড দ্য শপ ইজ অন ইওর লেফট",
           "ফোয়ারার কাছে ডানে ঘুরলে দোকানটা আপনার বাঁ দিকে।", "After a right turn at the fountain, the shop is on the left side.",
           ("Walk straight on, turn right at the fountain and the shop is on your left.", "সোজা হাঁটুন, ফোয়ারার কাছে ডানে ঘুরুন, দোকানটা আপনার বাঁ দিকে।",
            "Go forward, take a right turn at the fountain, and the shop is on the left side."))
L.sentence("The car park is behind the information desk.", "দ্য কার পার্ক ইজ বিহাইন্ড দ্য ইনফরমেশন ডেস্ক", "গাড়ি রাখার জায়গা তথ্যকেন্দ্রের পেছনে।",
           "You can leave your car at the back of the help desk.",
           ("For drivers, the car park is behind the information desk.", "চালকদের জন্য: গাড়ি রাখার জায়গা তথ্যকেন্দ্রের পেছনে।",
            "For drivers: you can leave your car at the back of the help desk."))

# ------------------------------------------------------------------ grammar
L = U.lesson(
    "grammar", "ব্যাকরণ: অবস্থান ও দিক — is located, to the left of, go past", "Grammar: position and direction — is located, to the left of, go past",
    explain=(
        "১) অবস্থান বলার কাঠামো: জায়গা + is (located) + অবস্থানের শব্দ + জায়গা। The cafe is (located) to the left of the entrance। বাংলায় 'প্রবেশপথের বাঁ দিকে' — "
        "ইংরেজিতে ক্রম উল্টো: to the left of the entrance।\n"
        "২) of ভুলবেন না: in front of, to the left of, at the end of, in the middle of — কিন্তু next to, opposite, behind, between-এর পরে of নেই।\n"
        "৩) between A and B: The cafe is between the gallery and the lake (or নয়, and)।\n"
        "৪) চলার নির্দেশ হুকুমের রূপে: Go past …, Walk along …, Turn left at …, Cross …, Go straight on until …।\n"
        "৫) কৌশল: ম্যাপে আগে শুরুর বিন্দু (You are here / the entrance) খুঁজুন; বক্তা left/right বললে নিজেকে ম্যাপের ভেতরে হাঁটতে কল্পনা করুন।\n"
        "৬) সাধারণ ভুল: 'next of the bank' (ঠিক: next to the bank), 'opposite of the gate' (ঠিক: opposite the gate), 'between the lake or the cafe' "
        "(ঠিক: between the lake and the cafe)।",
        "1) To say where: place + is (located) + position word + place. The cafe is (located) to the left of the entrance. Bangla says "
        "'probeshpother bam dike'; English reverses it: to the left of the entrance.\n"
        "2) Do not forget of: in front of, to the left of, at the end of, in the middle of — but no of after next to, opposite, behind, "
        "between.\n"
        "3) between A and B: The cafe is between the gallery and the lake (and, not or).\n"
        "4) Directions use the imperative: Go past …, Walk along …, Turn left at …, Cross …, Go straight on until ….\n"
        "5) Strategy: find the starting point on the map first (You are here / the entrance); when the speaker says left or right, imagine "
        "yourself walking inside the map.\n"
        "6) Common mistakes: 'next of the bank' (right: next to the bank), 'opposite of the gate' (right: opposite the gate), 'between the "
        "lake or the cafe' (right: between the lake and the cafe)."),
    table=[["with of", "in front of · to the left of · at the end of", "The cafe is to the left of the entrance."],
           ["without of", "next to · opposite · behind · between … and …", "The shop is opposite the gate."],
           ["directions", "go past · walk along · turn left at · cross", "Go past the cafe and turn left at the bridge."]])
L.phrase("to the left of · at the end of", "টু দ্য লেফট অফ · অ্যাট দ্য এন্ড অফ", "of লাগে: … এর বাঁ দিকে, … এর শেষে", "position phrases that need of",
         ("The garden is to the left of the cafe.", "বাগানটা ক্যাফের বাঁ দিকে।", "The garden is on the left side of the cafe."))
L.phrase("next to · opposite · behind", "নেক্সট টু · অপজিট · বিহাইন্ড", "of লাগে না: পাশে, উল্টো দিকে, পেছনে", "position words used without of",
         ("The bank is opposite the post office.", "ব্যাংকটা পোস্ট অফিসের উল্টো দিকে।", "The bank faces the post office."))
L.phrase("between the lake and the cafe", "বিটুইন দ্য লেক অ্যান্ড দ্য ক্যাফে", "লেক আর ক্যাফের মাঝখানে (between … and …)", "in the space with the lake on one side and the cafe on the other",
         ("The playground is between the lake and the cafe.", "খেলার মাঠ লেক আর ক্যাফের মাঝখানে।", "The play area has the lake on one side and the cafe on the other."))
L.phrase("Go past … and turn left at …", "গো পাস্ট … অ্যান্ড টার্ন লেফট অ্যাট", "… পার হয়ে … এর কাছে বাঁয়ে ঘুরুন", "a direction with two steps",
         ("Go past the gallery and turn left at the fountain.", "গ্যালারি পার হয়ে ফোয়ারার কাছে বাঁয়ে ঘুরুন।", "Walk by the gallery, then turn to the left at the fountain."))
L.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["The shop is next of the bank.", "The shop is next to the bank.", "The shop is next the bank of."], 1,
      "next to — of নয়।", "next to — not of.")
L.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["The cafe is opposite of the gate.", "The cafe is opposite the gate.", "The cafe is opposite to of the gate."], 1,
      "opposite-এর পরে of নেই।", "No of after opposite.")
L.gap("grammar", "শূন্যস্থানে ঠিক শব্দ লিখুন।", "Fill in the gap.", "The toilets are at the end ___ the path.", ["of"],
      "at the end of।", "at the end of.")
L.gap("grammar", "শূন্যস্থানে ঠিক শব্দ লিখুন।", "Fill in the gap.", "The garden is between the gallery ___ the lake.", ["and"],
      "between … and …।", "between … and ….")

# ------------------------------------------------------------------ reading
L = U.lesson(
    "reading", "পড়া: পার্কের ম্যাপের নির্দেশিকা", "Reading: a park map guide",
    text=("RIVERSIDE HERITAGE PARK — VISITOR GUIDE\nAs you come in through the main entrance on Lake Road, the ticket office is on "
          "your right and the information desk is on your left. Walk straight on along the main path. The rose garden is in the middle "
          "of the park, and there is a fountain in its centre. To the left of the garden you will find the children's playground. The "
          "photo gallery is located at the end of the main path, opposite the cafe. To reach the island, cross the small bridge behind "
          "the gallery. The car park is behind the ticket office. Please note: this year the cafe closes at 6 pm, not 8 pm, and entry "
          "for children under five is free of charge.",
          "রিভারসাইড হেরিটেজ পার্ক — দর্শনার্থী গাইড\nলেক রোডের প্রধান প্রবেশপথ দিয়ে ঢুকতেই টিকিট অফিস আপনার ডানে আর তথ্যকেন্দ্র বাঁয়ে। প্রধান পথ ধরে সোজা হাঁটুন। "
          "গোলাপ বাগান পার্কের মাঝখানে, আর তার কেন্দ্রে একটা ফোয়ারা। বাগানের বাঁ দিকে শিশুদের খেলার মাঠ। ছবির গ্যালারি প্রধান পথের শেষ মাথায়, ক্যাফের উল্টো দিকে। "
          "দ্বীপে যেতে গ্যালারির পেছনের ছোট সেতুটা পার হন। গাড়ি রাখার জায়গা টিকিট অফিসের পেছনে। খেয়াল করুন: এ বছর ক্যাফে রাত ৮টায় নয়, সন্ধ্যা ৬টায় বন্ধ হয়, "
          "আর পাঁচ বছরের কম বয়সী শিশুদের প্রবেশ বিনা মূল্যে।",
          "A park guide: ticket office right and information desk left of the entrance; the rose garden with a fountain in the middle; the "
          "playground left of the garden; the gallery at the end of the main path opposite the cafe; a bridge behind the gallery to the "
          "island; parking behind the ticket office; the cafe closes at 6 pm this year; under-fives free."))
L.noun("ticket office", "টিকিট অফিস", "টিকিট অফিস", "the place where you buy tickets",
       ("The ticket office opens at nine.", "টিকিট অফিস নয়টায় খোলে।", "You can buy tickets from nine."), plural="ticket offices", forms=["opens"])
L.noun("fountain", "ফাউন্টেন", "ফোয়ারা", "a structure that sends water up into the air",
       ("Children love the fountain in the garden.", "বাচ্চারা বাগানের ফোয়ারাটা খুব ভালোবাসে।", "Kids like the water that goes up in the garden."),
       plural="fountains", forms=["structure"])
L.verb("reach", "রিচ", "পৌঁছানো", "to arrive at a place",
       ("To reach the island, cross the bridge.", "দ্বীপে পৌঁছাতে সেতুটা পার হন।", "Go over the bridge to get to the island."),
       s3="reaches", ing="reaching", past="reached")
L.phrase("Please note:", "প্লিজ নোট", "খেয়াল করুন: (জরুরি তথ্যের আগে)", "a signal that important information comes next",
         ("Please note: the cafe closes at six.", "খেয়াল করুন: ক্যাফে ছয়টায় বন্ধ হয়।", "Important: the cafe shuts at six."), forms=["shuts"])
L.tf("reading", "তথ্যকেন্দ্র প্রবেশপথ দিয়ে ঢুকলে ডান দিকে।", "The information desk is on your right as you come in.", False,
     "the information desk is on your left — বাঁ দিকে; ডানে টিকিট অফিস।", "the information desk is on your left; the ticket office is on the right.")
L.mcq("reading", "ছবির গ্যালারি কোথায়?", "Where is the photo gallery?",
      ["in the middle of the park", "at the end of the main path, opposite the cafe", "behind the ticket office"], 1,
      "at the end of the main path, opposite the cafe।", "at the end of the main path, opposite the cafe.")
L.tf("reading", "এ বছর ক্যাফে রাত ৮টায় বন্ধ হয়।", "This year the cafe closes at 8 pm.", False,
     "closes at 6 pm, not 8 pm — সন্ধ্যা ৬টায়।", "closes at 6 pm, not 8 pm.")

# ------------------------------------------------------------------ listening
L = U.lesson(
    "listening", "শোনা: জাদুঘরের গাইডের পরিচিতি (Part 2-ধাঁচ)", "Listening: a museum guide's introduction (Part 2 style)",
    script=[
        ("Guide", "Good morning, everyone, and welcome to the City Museum. I'll start with a few practical points.",
         "সবাইকে শুভ সকাল, সিটি জাদুঘরে স্বাগতম। শুরু করছি কয়েকটা দরকারি কথা দিয়ে।", "Good morning and welcome to the City Museum; first, some useful points."),
        ("Guide", "As you come in, the shop is on your right. The toilets are at the end of the corridor, next to the lift.",
         "ঢুকতেই দোকান আপনার ডানে। শৌচাগার বারান্দার শেষ মাথায়, লিফটের পাশে।", "At the way in the shop is on the right; the toilets are where the hall ends, by the lift."),
        ("Guide", "Moving on to the galleries. Most visitors think the river boats gallery is on the ground floor, but in fact it is upstairs.",
         "এবার গ্যালারির কথা। বেশিরভাগ দর্শনার্থী ভাবেন নদীর নৌকার গ্যালারি নিচতলায়, কিন্তু আসলে সেটা ওপরতলায়।", "Now the galleries: people expect the boats gallery downstairs, but it is on the floor above."),
        ("Guide", "The cafe is opposite the main entrance. This is a change from last year, when it was in the garden.",
         "ক্যাফে প্রধান প্রবেশপথের উল্টো দিকে। গত বছর এটা বাগানে ছিল, এটা নতুন বদল।", "The cafe faces the main way in; last year it was in the garden."),
        ("Guide", "Finally, the tour of the old town starts at eleven, not ten thirty, from the information desk.",
         "সবশেষে, পুরান শহরের ভ্রমণ সাড়ে দশটায় নয়, এগারোটায় শুরু হবে, তথ্যকেন্দ্র থেকে।", "Last, the old town tour begins at 11, from the help desk."),
    ])
L.noun("tour", "ট্যুর", "ঘুরে দেখা, ভ্রমণ (গাইডসহ)", "a visit to a place with a guide who explains things",
       ("The tour of the old town takes two hours.", "পুরান শহর ঘুরে দেখতে দুই ঘণ্টা লাগে।", "The guided visit of the old part of the city lasts two hours."),
       plural="tours", forms=["guided", "lasts"])
L.phrase("ground floor", "গ্রাউন্ড ফ্লোর", "নিচতলা", "the floor at street level",
         ("The shop is on the ground floor.", "দোকানটা নিচতলায়।", "The shop is at street level."), forms=["street", "level"])
L.phrase("in fact", "ইন ফ্যাক্ট", "আসলে", "really; used to show the true answer",
         ("Many people think it's far, but in fact it's very near.", "অনেকে ভাবেন দূরে, কিন্তু আসলে খুব কাছে।", "People expect a long way, but really it is close."))
L.listen("শুনুন: শৌচাগার কোথায়?", "Listen: where are the toilets?",
         "As you come in, the shop is on your right. The toilets are at the end of the corridor, next to the lift.",
         ["next to the shop", "at the end of the corridor, next to the lift", "upstairs"], 1,
         "at the end of the corridor, next to the lift।", "at the end of the corridor, next to the lift.")
L.listen("শুনুন: নৌকার গ্যালারি কোথায়?", "Listen: where is the river boats gallery?",
         "Moving on to the galleries. Most visitors think the river boats gallery is on the ground floor, but in fact it is upstairs.",
         ["on the ground floor", "upstairs", "in the garden"], 1, "but in fact it is upstairs — ফাঁদ: নিচতলা নয়।",
         "but in fact it is upstairs — ground floor is the trap.")
L.listen("শুনুন: ভ্রমণ কয়টায় শুরু?", "Listen: what time does the tour start?",
         "Finally, the tour of the old town starts at eleven, not ten thirty, from the information desk.", ["at 10:30", "at 11:00", "at 10:00"], 1,
         "at eleven, not ten thirty।", "at eleven, not ten thirty.")

# ------------------------------------------------------------------ writing
L = U.lesson(
    "writing", "লেখা: একটা জায়গার পথনির্দেশ", "Writing: directions to a place",
    task=("একজন বিদেশি বন্ধু আপনার এলাকার কোনো পার্ক, বাজার বা ক্যাম্পাসে আসবেন। তাঁকে প্রায় ৭০ শব্দের একটা মেসেজে পথ ও ম্যাপ বোঝান: কোথা থেকে শুরু, "
          "কোন পথ ধরে হাঁটবেন (walk along, go past, turn), আর তিনটা জায়গা কোথায় (to the left of, opposite, between … and …)।",
          "A friend from abroad is visiting a park, a market or a campus in your area. In a message of about 70 words explain the way and the "
          "map: where to start, which way to walk (walk along, go past, turn), and where three places are (to the left of, opposite, between … and …)."),
    min_words=70,
    checks=[(["as you come in", "from the", "start at", "when you arrive"], "শুরুর বিন্দু", "A starting point"),
            (["walk along", "go past", "turn left", "turn right", "go straight on", "cross"], "পথের নির্দেশ", "Directions"),
            (["to the left of", "to the right of", "at the end of", "in the middle of", "in front of"], "of-সহ অবস্থান", "A position with of"),
            (["opposite", "next to", "behind", "beside"], "of-ছাড়া অবস্থান", "A position without of"),
            (["between"], "between … and …", "between … and …")],
    model=("Hi Emma, here is how to find the Dhanmondi Lake park. Start at the main gate on Road 32. Walk along the lake path and go past "
           "the small cafe. Turn right at the bridge. The playground is to the left of the bridge, and there is a big tree in the middle "
           "of the garden. The public toilets are opposite the cafe, and the boat stand is between the bridge and the gallery. See you "
           "at the cafe at five! Rina",
           "হাই এমা, ধানমন্ডি লেকের পার্ক কীভাবে খুঁজবে বলছি। রোড ৩২-এর প্রধান গেট থেকে শুরু করো। লেকের পথ ধরে হাঁটো আর ছোট ক্যাফেটা পার হয়ে যাও। সেতুর কাছে ডানে ঘোরো। "
           "খেলার মাঠ সেতুর বাঁ দিকে, আর বাগানের মাঝখানে একটা বড় গাছ। সবার জন্য শৌচাগার ক্যাফের উল্টো দিকে, আর নৌকার ঘাট সেতু আর গ্যালারির মাঝখানে। "
           "পাঁচটায় ক্যাফেতে দেখা হবে! রিনা",
           "Rina gives Emma directions in a lake park: start at the main gate, walk along the lake past a cafe, turn right at the bridge, and "
           "find the playground, the toilets and the boat stand."),
    ai_feedback={"kind": "writing", "task": "t1"})
L.sentence("Start at the main gate on Road 32.", "স্টার্ট অ্যাট দ্য মেইন গেট অন রোড থার্টি-টু", "রোড ৩২-এর প্রধান গেট থেকে শুরু করুন।",
           "Begin at the big gate on Road 32.",
           ("To find the park, start at the main gate on Road 32.", "পার্ক খুঁজতে রোড ৩২-এর প্রধান গেট থেকে শুরু করুন।",
            "To find the park, begin at the big gate on Road 32."))
L.sentence("The boat stand is between the bridge and the gallery.", "দ্য বোট স্ট্যান্ড ইজ বিটুইন দ্য ব্রিজ অ্যান্ড দ্য গ্যালারি",
           "নৌকার ঘাট সেতু আর গ্যালারির মাঝখানে।", "You find the boats in the space with the bridge on one side and the gallery on the other.",
           ("On the map, the boat stand is between the bridge and the gallery.", "ম্যাপে নৌকার ঘাট সেতু আর গ্যালারির মাঝখানে।",
            "On the map, the boats wait with the bridge on one side and the gallery on the other."), forms=["stand", "wait"])

# ------------------------------------------------------------------ speaking
L = U.lesson(
    "speaking", "বলা: আপনার প্রিয় একটা জায়গার বর্ণনা", "Speaking: describe a place you like",
    task=("জোরে বলুন (প্রায় এক মিনিট): আপনার চেনা একটা পার্ক, বাজার বা ক্যাম্পাসের বর্ণনা দিন — কোথায় অবস্থিত, ঢুকলে কী দেখা যায়, তিনটা জায়গা কোথায় "
          "(অবস্থানের শব্দ দিয়ে), আর কেন জায়গাটা আপনার ভালো লাগে।",
          "Say aloud (about one minute): describe a park, a market or a campus you know — where it is located, what you see as you come in, "
          "where three places are (with position words) and why you like it."),
    checks=[(["located", "it's in", "it is in"], "কোথায় অবস্থিত", "Where it is located"),
            (["as you come in", "when you go in", "on your left", "on your right"], "ঢোকার পরের বর্ণনা", "What you see as you come in"),
            (["to the left of", "opposite", "next to", "between", "at the end of", "in the middle of", "behind"], "অবস্থানের শব্দ", "Position words"),
            (["because"], "কেন ভালো লাগে", "Why you like it"),
            (["there is", "there are"], "there is / there are", "there is / there are")],
    model=("I'd like to describe the botanical garden in Mirpur. It's located near the zoo. As you come in, there is a ticket office on your "
           "left. There is a big lake in the middle of the garden, and the rose garden is next to the lake. At the end of the main path "
           "there are very old trees. I like it because it's green and peaceful, and I can forget the city traffic.",
           "আমি মিরপুরের বোটানিক্যাল গার্ডেনের বর্ণনা দিতে চাই। এটা চিড়িয়াখানার কাছে অবস্থিত। ঢুকতেই বাঁ দিকে টিকিট অফিস। বাগানের মাঝখানে একটা বড় লেক, আর লেকের পাশে "
           "গোলাপ বাগান। প্রধান পথের শেষ মাথায় খুব পুরোনো গাছ। জায়গাটা ভালো লাগে কারণ সবুজ আর নিরিবিলি, শহরের যানজট ভুলে থাকা যায়।",
           "The speaker describes the botanical garden in Mirpur near the zoo: a ticket office on the left, a lake in the middle with roses "
           "beside it, old trees at the end of the path, and why it is calm and green."),
    ai_feedback={"kind": "speaking", "part": "p2"})
L.phrase("I'd like to describe …", "আইড লাইক টু ডিসক্রাইব", "আমি … এর বর্ণনা দিতে চাই", "a way to start talking about a place or a person",
         ("I'd like to describe a park in my city.", "আমি আমার শহরের একটা পার্কের বর্ণনা দিতে চাই।", "My talk is about a park in my city."),
         forms=["describe"])
L.sentence("There is a big lake in the middle of the garden.", "দেয়ার ইজ আ বিগ লেক ইন দ্য মিডল অফ দ্য গার্ডেন", "বাগানের মাঝখানে একটা বড় লেক আছে।",
           "A large area of water is at the centre of the garden.",
           ("In Mirpur, there is a big lake in the middle of the garden.", "মিরপুরে বাগানের মাঝখানে একটা বড় লেক আছে।",
            "In Mirpur, a large area of water is at the centre of the garden."))

# ------------------------------------------------------------------ unit test
T = U.test
T.mcq("vocab", "'entrance' মানে কী?", "What does 'entrance' mean?", ["প্রবেশপথ / the way in", "বের হওয়ার পথ / the way out", "সেতু / a bridge"], 0,
      "entrance = প্রবেশপথ।", "entrance = the way in.")
T.mcq("vocab", "'go past the cafe' মানে কী?", "What does 'go past the cafe' mean?", ["ক্যাফেতে ঢোকা / go in", "ক্যাফের পাশ দিয়ে এগিয়ে যাওয়া / walk by it",
      "ক্যাফেতে থামা / stop there"], 1, "go past = পাশ দিয়ে চলে যাওয়া।", "go past = walk by and keep going.")
T.mcq("vocab", "'free of charge' মানে কী?", "What does 'free of charge' mean?", ["বিনা মূল্যে / costing nothing", "খুব দামি / very expensive",
      "বন্ধ / closed"], 0, "free of charge = বিনা মূল্যে।", "free of charge = costing nothing.")
T.gap("grammar", "শূন্যস্থানে ঠিক শব্দ লিখুন।", "Fill in the gap.", "The cafe is to the left ___ the entrance.", ["of"],
      "to the left of।", "to the left of.")
T.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["The bank is opposite of the park.", "The bank is opposite the park.", "The bank opposite is of the park."], 1,
      "opposite-এর পরে of নেই।", "No of after opposite.")
T.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["The shop is between the cafe or the bank.", "The shop is between the cafe and the bank.",
      "The shop is between of the cafe and the bank."], 1, "between … and …।", "between … and ….")
T.gap("grammar", "শূন্যস্থানে ঠিক শব্দ লিখুন।", "Fill in the gap.", "Walk ___ the river path for five minutes.", ["along"],
      "walk along = ধরে হাঁটা।", "walk along = follow on foot.")
T.listen("শুনুন: দোকানটা কোথায়?", "Listen: where is the shop?", "The shop is in the corner, next to the exit.",
         ["in the middle", "in the corner, next to the exit", "upstairs"], 1, "in the corner, next to the exit।", "in the corner, next to the exit.")
T.listen("শুনুন: আসল উত্তর কোনটা?", "Listen: what is the real answer?", "Many people think the garden closes at seven, but in fact it closes at five.",
         ["at seven", "at five", "at six"], 1, "but in fact it closes at five — ফাঁদ: seven।", "but in fact it closes at five.")
T.listen("শুনুন: কোন দিকে ঘুরতে হবে?", "Listen: which way should you turn?", "Go past the fountain and turn right at the gallery.",
         ["left at the fountain", "right at the gallery", "left at the gallery"], 1, "turn right at the gallery।", "turn right at the gallery.")
T.tf("reading", "পড়ুন: 'The car park is behind the ticket office.' — গাড়ি রাখার জায়গা টিকিট অফিসের সামনে।",
     "Read: 'The car park is behind the ticket office.' — The car park is in front of the ticket office.", False,
     "behind = পেছনে।", "behind = at the back.")
T.mcq("reading", "পড়ুন: 'Entry is free for children under five.' — কার টাকা লাগবে না?",
      "Read: 'Entry is free for children under five.' — Who does not pay?", ["all children", "children under five", "adults over five"], 1,
      "children under five।", "children under five.")
T.type("writing", "ইংরেজিতে লিখুন: 'ক্যাফেটা প্রবেশপথের উল্টো দিকে।'", "Write in English: 'The cafe faces the way in.' (use opposite)",
       ["The cafe is opposite the entrance.", "The cafe is opposite the entrance.", "The cafe is opposite the entrance"],
       "opposite-এর পরে of নেই।", "No of after opposite.")
T.order("writing", "শব্দ সাজিয়ে বাক্য বানান।", "Put the words in order to make a sentence.",
        ["Go", "past", "the", "cafe", "and", "turn", "left."], "হুকুম + জায়গা + and + হুকুম।", "Imperative + place + and + imperative.")

if __name__ == "__main__":
    U.save()
