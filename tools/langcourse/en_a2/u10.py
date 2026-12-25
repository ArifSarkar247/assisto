from enlib import Unit

U = Unit(10, "সেবা ও দাওয়াত: ব্যাংক, মোবাইল ব্যাংকিং ও ভদ্র অনুরোধ", "Services and invitations: banks, mobile money and polite requests",
         "ব্যাংক বা মোবাইল ব্যাংকিং এজেন্টের কাছে টাকা তোলা, জমা ও পাঠানোর সহজ কথা বলতে পারবেন; ভদ্রভাবে অনুরোধ ও প্রস্তাব করতে পারবেন "
         "(Could you …? Would you like …? I'd like …); দাওয়াত দিতে, দাওয়াত গ্রহণ করতে বা ভদ্রভাবে না বলতে পারবেন; প্রতারণা থেকে বাঁচার সতর্কবার্তা পড়তে পারবেন।",
         "Talk simply about taking out, putting in and sending money at a bank or a mobile money agent; make polite requests and "
         "offers (Could you …? Would you like …? I'd like …); invite people, accept an invitation or say no politely; read a "
         "warning about fraud.")

# ------------------------------------------------------------------ vocab 1: bank and mobile money
L = U.lesson("vocab", "শব্দ: ব্যাংক ও মোবাইল ব্যাংকিং", "Words: the bank and mobile money",
             intro=("ব্যাংক ও মোবাইল ব্যাংকিংয়ের শব্দ: account (হিসাব), cash (নগদ টাকা), withdraw (তোলা), deposit (জমা), balance (জমা টাকার পরিমাণ)। "
                    "মনে রাখুন: PIN আর OTP কাউকে কখনো বলবেন না।",
                    "Words for banks and mobile money: account, cash, withdraw, deposit, balance. Remember: never tell anyone your PIN or OTP."))
L.noun("account", "অ্যাকাউন্ট", "ব্যাংক হিসাব, অ্যাকাউন্ট", "an arrangement with a bank to keep your money there",
       ("I'd like to open an account.", "আমি একটা অ্যাকাউন্ট খুলতে চাই।", "I want to start keeping my money at this bank."), plural="accounts")
L.noun("cash", "ক্যাশ", "নগদ টাকা", "money in notes and coins",
       ("Do you have any cash?", "তোমার কাছে কি নগদ টাকা আছে?", "Are there any notes or coins in your pocket?"), plural="-",
       forms=["coins", "pocket"])
L.verb("withdraw", "উইথড্র", "(টাকা) তোলা", "to take money out of an account",
       ("I withdrew five thousand taka from the ATM.", "আমি এটিএম থেকে পাঁচ হাজার টাকা তুলেছিলাম।", "I took five thousand taka out of the cash machine."),
       s3="withdraws", ing="withdrawing", past="withdrew", forms=["withdrawn"])
L.verb("deposit", "ডিপোজিট", "(টাকা) জমা দেওয়া", "to put money into an account",
       ("She deposits her salary every month.", "সে প্রতি মাসে তার বেতন জমা দেয়।", "Each month she puts her pay into the bank."),
       s3="deposits", ing="depositing", past="deposited")
L.noun("balance", "ব্যালেন্স", "জমা টাকার পরিমাণ, ব্যালেন্স", "how much money is in your account now",
       ("Please check your balance on the app.", "দয়া করে অ্যাপে আপনার ব্যালেন্স দেখুন।", "Please look at how much money you have on the app."),
       plural="balances", forms=["app"])
L.verb("transfer", "ট্রান্সফার", "(টাকা) পাঠানো, স্থানান্তর করা", "to move money from one account to another",
       ("I transferred the rent to the landlord.", "আমি বাড়িওয়ালার অ্যাকাউন্টে ভাড়া পাঠিয়েছি।", "I moved the rent money to the owner's account."),
       s3="transfers", ing="transferring", past="transferred")
L.noun("fee", "ফি", "খরচ, চার্জ, ফি", "money you pay for a service",
       ("The cash out fee is small.", "ক্যাশ আউটের খরচ কম।", "You pay a little money to take cash out."), plural="fees")
L.noun("agent", "এজেন্ট", "এজেন্ট (মোবাইল ব্যাংকিংয়ের দোকান)", "a shop person who helps you put in or take out mobile money",
       ("There is a bKash agent near the bus stop.", "বাসস্ট্যান্ডের কাছে একজন বিকাশ এজেন্ট আছেন।", "A mobile money shop is close to the bus stop."),
       plural="agents")
L.noun("branch", "ব্রাঞ্চ", "শাখা (ব্যাংকের)", "one office of a bank in a town or an area",
       ("The bank has a branch in Farmgate.", "ব্যাংকটার ফার্মগেটে একটা শাখা আছে।", "The bank has an office in Farmgate."), plural="branches")
L.noun("ATM", "এটিএম", "এটিএম (টাকা তোলার মেশিন)", "a machine in the street that gives you cash",
       ("Is there an ATM near here?", "এখানে কাছে কি কোনো এটিএম আছে?", "Is a cash machine close to this place?"), plural="ATMs")
L.noun("OTP", "ওটিপি", "এককালীন গোপন কোড (OTP)", "a secret number sent to your phone that works one time",
       ("Never tell anyone your OTP.", "কখনো কাউকে আপনার OTP বলবেন না।", "Never give your one-time secret number to another person."), plural="OTPs")
L.adj("secret", "সিক্রেট", "গোপন", "known only by you",
      ("Your PIN is secret.", "আপনার পিন গোপন।", "Only you know your PIN."))
L.noun("fraud", "ফ্রড", "প্রতারণা, জালিয়াতি", "a trick to take money from people",
       ("Phone fraud is common now.", "এখন ফোনে প্রতারণা প্রায়ই হয়।", "Tricks on the phone to take money happen a lot now."), plural="-")

# ------------------------------------------------------------------ vocab 2: invitations and celebrations
L = U.lesson("vocab", "শব্দ: দাওয়াত ও অনুষ্ঠান", "Words: invitations and celebrations",
             intro=("বিয়ে, জন্মদিন, আকিকা বা ইফতারের দাওয়াত — ইংরেজিতে invite, invitation, guest, party। হ্যাঁ বলতে accept, না বলতে say no politely।",
                    "Weddings, birthdays, naming ceremonies or iftar invitations — in English: invite, invitation, guest, party. To say yes: "
                    "accept; to say no: say no politely."))
L.verb("invite", "ইনভাইট", "দাওয়াত দেওয়া, আমন্ত্রণ জানানো", "to ask someone to come to a party or an event",
       ("We invited all our neighbours to the party.", "আমরা সব প্রতিবেশীকে পার্টিতে দাওয়াত দিয়েছিলাম।", "We asked all the people next door to come to the party."),
       s3="invites", ing="inviting", past="invited")
L.noun("invitation", "ইনভিটেশন", "দাওয়াত, আমন্ত্রণপত্র", "a letter or a message that asks you to come to an event",
       ("Thank you for the invitation.", "দাওয়াতের জন্য ধন্যবাদ।", "Thanks for asking me to come."), plural="invitations")
L.noun("guest", "গেস্ট", "অতিথি, মেহমান", "a person you invite to your home or an event",
       ("We have guests for dinner tonight.", "আজ রাতে আমাদের বাসায় মেহমান খাবেন।", "Some invited people are eating with us this evening."),
       plural="guests")
L.noun("party", "পার্টি", "পার্টি, অনুষ্ঠান", "a time when people meet to eat, talk and have fun",
       ("My son's birthday party is on Friday.", "আমার ছেলের জন্মদিনের পার্টি শুক্রবার।", "The fun meal for my boy's birthday is on Friday."),
       plural="parties")
L.verb("accept", "অ্যাক্সেপ্ট", "গ্রহণ করা", "to say yes to an offer or an invitation",
       ("I'm happy to accept your invitation.", "আপনার দাওয়াত গ্রহণ করতে পেরে আমি খুশি।", "I'm glad to say yes to your invitation."),
       s3="accepts", ing="accepting", past="accepted")
L.noun("reception", "রিসেপশন", "বিয়ের অনুষ্ঠান (বউভাত/রিসেপশন)", "a big party after a wedding",
       ("The reception is at a community centre.", "রিসেপশন একটা কমিউনিটি সেন্টারে।", "The big wedding party is in a hall."),
       plural="receptions", forms=["community"])
L.noun("iftar", "ইফতার", "ইফতার", "the meal at sunset when people stop fasting in Ramadan",
       ("Would you like to come for iftar on Friday?", "শুক্রবার ইফতারে আসবেন?", "Do you want to join our sunset meal in Ramadan on Friday?"),
       plural="-")
L.noun("anniversary", "অ্যানিভার্সারি", "বার্ষিকী", "the same date every year after an important event",
       ("It's my parents' wedding anniversary today.", "আজ আমার মা-বাবার বিবাহবার্ষিকী।", "My parents got married on this date in an earlier year."),
       plural="anniversaries")
L.phrase("Congratulations!", "কনগ্র্যাচুলেশনস", "অভিনন্দন!", "what you say when someone has good news",
         ("You got the job? Congratulations!", "তুমি চাকরিটা পেয়েছ? অভিনন্দন!", "You have the job? Well done!"))
L.verb("arrive late", "অ্যারাইভ লেট", "দেরিতে পৌঁছানো", "to come after the right time",
       ("Sorry, I arrived late because of the traffic.", "দুঃখিত, যানজটের কারণে আমার দেরি হয়েছে।", "Sorry, the traffic made me come after the right time."),
       s3="arrives late", ing="arriving late", past="arrived late")
L.adj("available", "অ্যাভেইলেবল", "সময় আছে এমন; পাওয়া যায় এমন", "free to do something; also, possible to get",
      ("I'm busy on Friday, but I'm available on Saturday.", "শুক্রবার আমি ব্যস্ত, তবে শনিবার সময় দিতে পারব।", "Friday is full for me, but Saturday is open."))
L.noun("dress code", "ড্রেস কোড", "পোশাকের নিয়ম", "the kind of clothes people must wear at an event",
       ("The dress code is traditional.", "পোশাকের নিয়ম ঐতিহ্যবাহী (দেশি) পোশাক।", "People must wear traditional clothes."), plural="dress codes",
       forms=["traditional"])

# ------------------------------------------------------------------ phrases
L = U.lesson("phrases", "বাক্যাংশ: ভদ্র অনুরোধ, প্রস্তাব ও উত্তর", "Phrases: polite requests, offers and answers")
L.phrase("Could you help me, please?", "কুড ইউ হেল্প মি, প্লিজ", "দয়া করে আমাকে একটু সাহায্য করবেন?", "Will you give me a hand, please?",
         ("Excuse me. Could you help me, please?", "মাফ করবেন। দয়া করে আমাকে একটু সাহায্য করবেন?", "Sorry to disturb you. Will you give me a hand?"))
L.phrase("I'd like to send some money.", "আইড লাইক টু সেন্ড সাম মানি", "আমি কিছু টাকা পাঠাতে চাই।", "I want to transfer money, please.",
         ("Good morning. I'd like to send some money to Khulna.", "শুভ সকাল। আমি খুলনায় কিছু টাকা পাঠাতে চাই।",
          "Good morning. I want to transfer money to Khulna, please."))
L.phrase("Would you like some tea?", "উড ইউ লাইক সাম টি", "একটু চা খাবেন?", "Do you want a cup of tea?",
         ("Please sit down. Would you like some tea?", "বসুন। একটু চা খাবেন?", "Please take a seat. Do you want a cup of tea?"))
L.phrase("Would you like to join us?", "উড ইউ লাইক টু জয়েন আস", "আপনি কি আমাদের সাথে যোগ দেবেন? (দাওয়াত)", "Do you want to come with us?",
         ("We're having a party on Friday. Would you like to join us?", "শুক্রবার আমাদের একটা পার্টি। আপনি কি যোগ দেবেন?",
          "There is a party at our home on Friday. Do you want to come?"))
L.phrase("I'd love to.", "আইড লাভ টু", "অবশ্যই আসব, খুব ভালো লাগবে।", "Yes, with pleasure.",
         ("Would you like to come to the wedding? I'd love to.", "বিয়েতে আসবে? অবশ্যই আসব।", "Do you want to come to the wedding? Yes, with pleasure."))
L.phrase("I'm sorry, I can't.", "আইম সরি, আই কান্ট", "দুঃখিত, আমি পারব না।", "a polite no",
         ("I'm sorry, I can't. I'm busy on Friday.", "দুঃখিত, আমি পারব না। শুক্রবার আমি ব্যস্ত।", "A polite no: Friday is full for me."))
L.phrase("Could I see your NID, please?", "কুড আই সি ইওর এনআইডি, প্লিজ", "দয়া করে আপনার এনআইডি দেখতে পারি?", "May I look at your national ID card?",
         ("To open an account, could I see your NID, please?", "অ্যাকাউন্ট খুলতে দয়া করে আপনার এনআইডি দেখতে পারি?",
          "To open an account, may I look at your national ID card?"), forms=["national"])
L.phrase("Sure, here it is.", "শিওর, হিয়ার ইট ইজ", "অবশ্যই, এই নিন।", "Yes, take it.",
         ("Can I see your ticket? Sure, here it is.", "আপনার টিকিটটা দেখতে পারি? অবশ্যই, এই নিন।", "Can I look at your ticket? Yes, take it."))

# ------------------------------------------------------------------ sentences
L = U.lesson("sentences", "বাক্য: ব্যাংকে ও দাওয়াতে", "Sentences: at the bank and invitations")
L.sentence("I'd like to withdraw ten thousand taka.", "আইড লাইক টু উইথড্র টেন থাউজ্যান্ড টাকা", "আমি দশ হাজার টাকা তুলতে চাই।",
           "I want to take ten thousand taka out of my account.",
           ("Good morning. I'd like to withdraw ten thousand taka.", "শুভ সকাল। আমি দশ হাজার টাকা তুলতে চাই।",
            "Good morning. I want to take ten thousand taka out of my account."))
L.sentence("Could you write your account number here?", "কুড ইউ রাইট ইওর অ্যাকাউন্ট নাম্বার হিয়ার", "দয়া করে এখানে আপনার অ্যাকাউন্ট নম্বর লিখবেন?",
           "Will you put the number of your account in this box?",
           ("Thank you. Could you write your account number here?", "ধন্যবাদ। দয়া করে এখানে আপনার অ্যাকাউন্ট নম্বর লিখবেন?",
            "Thanks. Will you put the number of your account in this box?"))
L.sentence("Would you like to come to my sister's wedding?", "উড ইউ লাইক টু কাম টু মাই সিস্টার'স ওয়েডিং", "আমার বোনের বিয়েতে আসবেন?",
           "Do you want to come to the party when my sister gets married?",
           ("It's on 20 December. Would you like to come to my sister's wedding?", "২০ ডিসেম্বর। আমার বোনের বিয়েতে আসবেন?",
            "On 20 December. Do you want to come to the party when my sister gets married?"))
L.sentence("Thank you for inviting me.", "থ্যাংক ইউ ফর ইনভাইটিং মি", "আমাকে দাওয়াত দেওয়ার জন্য ধন্যবাদ।", "It is kind of you to ask me to come.",
           ("Thank you for inviting me. I'd love to come.", "আমাকে দাওয়াত দেওয়ার জন্য ধন্যবাদ। অবশ্যই আসব।",
            "It is kind of you to ask me. I will come with pleasure."))
L.sentence("I'm afraid I can't come on Friday.", "আইম আফ্রেইড আই কান্ট কাম অন ফ্রাইডে", "দুঃখিত, শুক্রবার আমি আসতে পারব না।",
           "Sadly, coming on Friday is not possible for me.",
           ("I'm afraid I can't come on Friday. I have to work.", "দুঃখিত, শুক্রবার আমি আসতে পারব না। আমার কাজ আছে।",
            "Sadly, Friday is not possible for me. My job keeps me busy."))
L.sentence("Never share your PIN with anyone.", "নেভার শেয়ার ইওর পিন উইথ এনিওয়ান", "কখনো কারও সাথে আপনার পিন শেয়ার করবেন না।",
           "Your PIN must stay secret; do not tell it to any person.",
           ("Never share your PIN with anyone on the phone.", "ফোনে কখনো কারও সাথে আপনার পিন শেয়ার করবেন না।",
            "Do not tell your PIN to any person on the phone."))

# ------------------------------------------------------------------ grammar
L = U.lesson(
    "grammar", "ব্যাকরণ: ভদ্র অনুরোধ ও প্রস্তাব — Could you, Would you like, I'd like", "Grammar: polite requests and offers — Could you, Would you like, I'd like",
    explain=(
        "১) অনুরোধ: Can you …? (সাধারণ) → Could you …? (আরও ভদ্র) + মূল রূপ। Could you help me, please? নিজের জন্য অনুমতি: Can I …? / "
        "Could I …? / May I …? (May I come in?)।\n"
        "২) কিছু চাওয়া: I'd like (= I would like) + জিনিস: I'd like a cup of tea। কাজ চাওয়া: I'd like to + মূল রূপ: I'd like to open an account।\n"
        "৩) প্রস্তাব: Would you like + জিনিস? (Would you like some tea?) — দাওয়াত: Would you like to + মূল রূপ? (Would you like to come?)\n"
        "৪) উত্তর: হ্যাঁ — Yes, please. / I'd love to. / Of course. / Sure. না (ভদ্রভাবে) — No, thank you. / I'm sorry, I can't. / "
        "I'm afraid I can't … — আর একটা কারণ বলুন।\n"
        "৫) বাংলায় 'দিন তো', 'করেন তো' সরাসরি শোনায় ঠিক আছে, কিন্তু ইংরেজিতে please আর Could you না বললে রূঢ় শোনায়।\n"
        "৬) সাধারণ ভুল: 'Would you like come?' (ঠিক: Would you like to come?), 'I would like to a tea' (ঠিক: I'd like a tea), "
        "'Could you to help me?' (ঠিক: Could you help me?), 'Do you like some tea?' (প্রস্তাবে ঠিক: Would you like some tea?)।",
        "1) Requests: Can you …? (normal) → Could you …? (more polite) + base form. Could you help me, please? Asking permission: Can "
        "I …? / Could I …? / May I …? (May I come in?).\n"
        "2) Asking for a thing: I'd like (= I would like) + a thing: I'd like a cup of tea. Asking to do something: I'd like to + base "
        "form: I'd like to open an account.\n"
        "3) Offers: Would you like + a thing? (Would you like some tea?) — invitations: Would you like to + base form? (Would you like to "
        "come?)\n"
        "4) Answers: yes — Yes, please. / I'd love to. / Of course. / Sure. A polite no — No, thank you. / I'm sorry, I can't. / I'm afraid "
        "I can't … — and give a reason.\n"
        "5) Direct Bangla ('din to', 'koren to') sounds fine in Bangla, but in English it sounds rude without please and Could you.\n"
        "6) Common mistakes: 'Would you like come?' (right: Would you like to come?), 'I would like to a tea' (right: I'd like a tea), "
        "'Could you to help me?' (right: Could you help me?), 'Do you like some tea?' (as an offer, right: Would you like some tea?)."),
    table=[["request", "Could you + base form?", "Could you help me, please?"],
           ["want", "I'd like + thing · I'd like to + base", "I'd like a tea. I'd like to send money."],
           ["offer / invitation", "Would you like + thing / to + base?", "Would you like some tea? Would you like to come?"]])
L.phrase("Could you …?", "কুড ইউ", "দয়া করে … করবেন? (ভদ্র অনুরোধ)", "a polite request: will you …, please?",
         ("Could you speak more slowly, please?", "দয়া করে আরেকটু আস্তে বলবেন?", "Will you talk in a slower way, please?"))
L.phrase("May I come in?", "মে আই কাম ইন", "ভেতরে আসতে পারি?", "Is it OK for me to enter?",
         ("Good morning, sir. May I come in?", "শুভ সকাল, স্যার। ভেতরে আসতে পারি?", "Good morning, sir. Is it OK for me to enter?"))
L.phrase("I'd like … · I'd like to …", "আইড লাইক · আইড লাইক টু", "আমি … চাই (ভদ্রভাবে)", "a polite way to say I want",
         ("I'd like a cup of tea, please.", "আমি এক কাপ চা চাই, দয়া করে।", "One tea for me, please."))
L.phrase("Would you like …?", "উড ইউ লাইক", "আপনি কি … নেবেন / করবেন? (প্রস্তাব)", "a polite offer: do you want …?",
         ("Would you like some fruit?", "একটু ফল খাবেন?", "Can I give you some fruit?"))
L.gap("grammar", "শূন্যস্থানে ঠিক শব্দ লিখুন।", "Fill in the gap.", "Would you like ___ come to my party?", ["to"],
      "দাওয়াত: Would you like to + মূল রূপ।", "Invitation: Would you like to + base form.")
L.mcq("grammar", "চা দেওয়ার প্রস্তাব — কোনটা ঠিক?", "Offering tea — which is correct?", ["Do you like some tea?", "Would you like some tea?",
      "Would you like to some tea?"], 1, "প্রস্তাব: Would you like + জিনিস?", "Offer: Would you like + a thing?")
L.mcq("grammar", "কোনটা সবচেয়ে ভদ্র?", "Which is the most polite?", ["Give me the form.", "Could you give me the form, please?",
      "You give me form."], 1, "Could you … please? = ভদ্র অনুরোধ।", "Could you … please? = a polite request.")
L.mcq("grammar", "দাওয়াতে ভদ্রভাবে না — কোনটা?", "A polite no to an invitation — which one?", ["No. I don't want.",
      "I'm sorry, I can't. I'm working on Friday.", "No come."], 1, "দুঃখ প্রকাশ + কারণ।", "Say sorry + give a reason.")

# ------------------------------------------------------------------ reading
L = U.lesson(
    "reading", "পড়া: মোবাইল ব্যাংকিংয়ের প্রতারণা থেকে সাবধান", "Reading: be careful of mobile money fraud",
    text=("BE CAREFUL! MOBILE MONEY FRAUD\nEvery month thousands of people in Bangladesh lose money to phone fraud. Here is "
          "how it often happens.\nYou get a call. A man says: \"I'm calling from your bank. There is a problem with your account. "
          "Could you tell me the OTP on your phone, please?\" Or a message says: \"Sorry, I sent 5,000 taka to your number by "
          "mistake. Would you like to send it back?\"\nWhat should you do?\n- Never share your PIN or OTP with anyone. A real "
          "bank or a real agent will never ask for it.\n- Check your balance on the app before you send any money back.\n- If you "
          "are not sure, end the call and phone the official helpline of your bank or mobile money company. The number is on "
          "the back of your card or in the app.\n- Tell your family, especially older people, about these tricks.",
          "সাবধান! মোবাইল ব্যাংকিং প্রতারণা\nপ্রতি মাসে বাংলাদেশে হাজার হাজার মানুষ ফোন-প্রতারণায় টাকা হারান। সাধারণত যেভাবে হয়:\n"
          "আপনার কাছে একটা কল আসে। একজন বলে: \"আমি আপনার ব্যাংক থেকে বলছি। আপনার অ্যাকাউন্টে একটা সমস্যা হয়েছে। দয়া করে আপনার ফোনে আসা "
          "OTP-টা বলবেন?\" অথবা একটা মেসেজ আসে: \"দুঃখিত, ভুল করে আপনার নম্বরে ৫,০০০ টাকা পাঠিয়েছি। ফেরত পাঠাবেন?\"\nকী করবেন?\n"
          "- কখনো কারও সাথে পিন বা OTP শেয়ার করবেন না। আসল ব্যাংক বা আসল এজেন্ট কখনো এটা চাইবে না।\n- কোনো টাকা ফেরত পাঠানোর আগে অ্যাপে "
          "ব্যালেন্স দেখুন।\n- নিশ্চিত না হলে কল কেটে দিন এবং আপনার ব্যাংক বা মোবাইল ব্যাংকিং কোম্পানির অফিসিয়াল হেল্পলাইনে ফোন করুন। নম্বরটা "
          "কার্ডের পেছনে বা অ্যাপে আছে।\n- পরিবারের সবাইকে, বিশেষ করে বয়স্কদের, এই প্রতারণার কথা জানান।",
          "Fraudsters call pretending to be the bank and ask for your OTP, or send a message saying they sent money by mistake. Never "
          "share your PIN or OTP, check your balance in the app, call the official helpline if unsure, and warn older family members."))
L.phrase("by mistake", "বাই মিস্টেক", "ভুল করে", "without wanting to; in error",
         ("I sent the money to the wrong number by mistake.", "আমি ভুল করে ভুল নম্বরে টাকা পাঠিয়েছিলাম।", "In error I sent the money to another number."),
         forms=["wrong"])
L.noun("helpline", "হেল্পলাইন", "হেল্পলাইন (সাহায্যের ফোন নম্বর)", "a phone number you call for help",
       ("Call the helpline on the back of your card.", "কার্ডের পেছনে লেখা হেল্পলাইনে ফোন করুন।", "Phone the help number on the back of your card."),
       plural="helplines")
L.adj("real", "রিয়েল", "আসল, সত্যিকারের", "true; what it says it is",
      ("A real bank will never ask for your PIN.", "আসল ব্যাংক কখনো আপনার পিন চাইবে না।", "A true bank will never want your PIN."))
L.noun("trick", "ট্রিক", "কৌশল, ফাঁদ", "something you do to make people believe what is false",
       ("This message is a trick. Don't answer it.", "এই মেসেজটা একটা ফাঁদ। উত্তর দেবেন না।", "This message is false. Don't reply to it."),
       plural="tricks")
L.tf("reading", "আসল ব্যাংক ফোন করে OTP চাইতে পারে।", "A real bank can call you and ask for your OTP.", False,
     "A real bank … will never ask for it — কখনো চাইবে না।", "A real bank … will never ask for it.")
L.mcq("reading", "নিশ্চিত না হলে কী করবেন?", "What should you do if you are not sure?",
      ["send the money back at once", "end the call and phone the official helpline", "tell the caller your PIN"], 1,
      "end the call and phone the official helpline।", "end the call and phone the official helpline.")
L.mcq("reading", "হেল্পলাইনের নম্বর কোথায় পাবেন?", "Where can you find the helpline number?",
      ["in the caller's message", "on the back of your card or in the app", "from the agent's friend"], 1,
      "The number is on the back of your card or in the app।", "The number is on the back of your card or in the app.")

# ------------------------------------------------------------------ listening
L = U.lesson(
    "listening", "শোনা: ব্যাংকের কাউন্টারে", "Listening: at the bank counter",
    script=[
        ("A", "Good morning. How can I help you?", "শুভ সকাল। কীভাবে সাহায্য করতে পারি?", "Good morning. What do you need?"),
        ("B", "Good morning. I'd like to open a savings account, please.", "শুভ সকাল। আমি একটা সঞ্চয়ী অ্যাকাউন্ট খুলতে চাই।",
         "Good morning. I want to start a savings account, please."),
        ("A", "Of course. Could I see your NID and two photos, please?", "অবশ্যই। দয়া করে আপনার এনআইডি আর দুটো ছবি দেখতে পারি?",
         "Sure. Please show me your national ID and two photos."),
        ("B", "Sure, here they are.", "অবশ্যই, এই নিন।", "Yes, take them."),
        ("A", "Thank you. Could you fill in this form and sign here?", "ধন্যবাদ। দয়া করে এই ফর্মটা পূরণ করে এখানে সই করবেন?",
         "Thanks. Will you complete this form and put your name here?"),
        ("B", "OK. Is there a fee?", "ঠিক আছে। কোনো খরচ আছে?", "Fine. Do I pay anything?"),
        ("A", "No, there's no fee, but you have to deposit at least five hundred taka today.",
         "না, কোনো খরচ নেই, তবে আজ কমপক্ষে পাঁচশো টাকা জমা দিতে হবে।", "Opening is free, but today you must put in 500 taka or more."),
        ("B", "That's fine. Would you like the money now?", "ঠিক আছে। টাকাটা কি এখন দেব?", "Good. Do you want the money now?"),
    ])
L.noun("savings account", "সেভিংস অ্যাকাউন্ট", "সঞ্চয়ী হিসাব", "a bank account for keeping money you save",
       ("I put a little money into my savings account every month.", "প্রতি মাসে আমি সঞ্চয়ী হিসাবে কিছু টাকা রাখি।",
        "Each month I put some money into the bank to keep it."), plural="savings accounts")
L.phrase("at least", "অ্যাট লিস্ট", "কমপক্ষে", "this number or more",
         ("You have to deposit at least five hundred taka.", "কমপক্ষে পাঁচশো টাকা জমা দিতে হবে।", "You must put in five hundred taka or more."))
L.phrase("here they are", "হিয়ার দে আর", "এই নিন (একাধিক জিনিস)", "take them (said when you give several things)",
         ("Your photos? Yes, here they are.", "আপনার ছবি? জি, এই নিন।", "Your photos? Yes, take them."))
L.listen("শুনুন: লোকটা কী করতে চায়?", "Listen: what does the man want to do?", "Good morning. I'd like to open a savings account, please.",
         ["send money", "open a savings account", "withdraw cash"], 1, "I'd like to open a savings account।", "I'd like to open a savings account.")
L.listen("শুনুন: কী কী দেখাতে হবে?", "Listen: what must he show?", "Of course. Could I see your NID and two photos, please?",
         ["his NID and two photos", "his passport", "his ATM card"], 0, "your NID and two photos — এনআইডি ও দুটো ছবি।", "your NID and two photos.")
L.listen("শুনুন: আজ কমপক্ষে কত জমা দিতে হবে?", "Listen: how much must he deposit today?",
         "No, there's no fee, but you have to deposit at least five hundred taka today.", ["50 taka", "500 taka", "5,000 taka"], 1,
         "at least five hundred taka = কমপক্ষে ৫০০ টাকা।", "at least five hundred taka.")

# ------------------------------------------------------------------ writing
L = U.lesson(
    "writing", "লেখা: দাওয়াতের উত্তর", "Writing: replying to an invitation",
    task=("আপনার সহকর্মী তাঁর ভাইয়ের বিয়ের দাওয়াত দিয়েছেন (শুক্রবার সন্ধ্যা ৭টা, একটা কমিউনিটি সেন্টারে)। উত্তর লিখুন (প্রায় ৫০ শব্দ): ধন্যবাদ দিন, "
          "দাওয়াত গ্রহণ করুন (I'd love to come), একটা প্রশ্ন করুন (Could you tell me …?), একটা প্রস্তাব দিন (Would you like me to …? বা "
          "I'll …) আর অভিনন্দন জানান।",
          "Your colleague has invited you to his brother's wedding (Friday, 7 pm, at a community centre). Write a reply (about 50 words): "
          "thank him, accept (I'd love to come), ask one question (Could you tell me …?), make an offer (Would you like me to …? or I'll …) "
          "and say congratulations."),
    min_words=50,
    checks=[(["thank you for", "thanks for"], "ধন্যবাদ", "You said thank you"),
            (["i'd love to", "i would love to", "i'm happy to come", "i will come", "i'll come"], "দাওয়াত গ্রহণ", "You accepted"),
            (["could you", "can you"], "ভদ্র প্রশ্ন/অনুরোধ", "A polite question"),
            (["would you like", "i'll", "shall i"], "একটা প্রস্তাব", "An offer"),
            (["congratulations"], "অভিনন্দন", "Congratulations")],
    model=("Dear Shahin,\nThank you for inviting me to your brother's wedding. I'd love to come! Could you tell me the address of "
           "the community centre? Is there a dress code? I'll come at seven with my wife. Would you like me to bring anything? "
           "Congratulations to your brother and his family!\nBest wishes,\nKamal",
           "প্রিয় শাহীন,\nতোমার ভাইয়ের বিয়েতে দাওয়াত দেওয়ার জন্য ধন্যবাদ। অবশ্যই আসব! কমিউনিটি সেন্টারের ঠিকানাটা বলবে? পোশাকের কোনো নিয়ম আছে? "
           "আমি স্ত্রীকে নিয়ে সাতটায় আসব। কিছু নিয়ে আসব? তোমার ভাই আর তাঁর পরিবারকে অভিনন্দন!\nশুভেচ্ছা,\nকামাল",
           "Kamal thanks Shahin, accepts the wedding invitation, asks for the address and the dress code, says he will come at seven "
           "with his wife, offers to bring something and congratulates the family."))
L.sentence("I'd love to come!", "আইড লাভ টু কাম", "অবশ্যই আসব!", "Yes, with pleasure; I will be there!",
           ("Thank you for the invitation. I'd love to come!", "দাওয়াতের জন্য ধন্যবাদ। অবশ্যই আসব!", "Thanks for asking me. I will be there with pleasure!"))
L.sentence("Would you like me to bring anything?", "উড ইউ লাইক মি টু ব্রিং এনিথিং", "আমি কি কিছু নিয়ে আসব?", "Do you want me to come with something?",
           ("I'll come at seven. Would you like me to bring anything?", "আমি সাতটায় আসব। কিছু নিয়ে আসব?", "I'll be there at seven. Do you want me to come with something?"))

# ------------------------------------------------------------------ speaking
L = U.lesson(
    "speaking", "বলা: দাওয়াত দেওয়া ও অনুরোধ করা", "Speaking: inviting and asking politely",
    task=("জোরে বলুন: একজন বন্ধুকে আপনার বাসায় ইফতার বা জন্মদিনের পার্টিতে দাওয়াত দিন (Would you like to come …?), দিন ও সময় বলুন; "
          "বন্ধুর কাছে একটা ভদ্র অনুরোধ করুন (Could you …?); তারপর বন্ধুর দাওয়াতে একবার হ্যাঁ (I'd love to) আর একবার ভদ্র না "
          "(I'm sorry, I can't … ) বলুন কারণসহ।",
          "Say aloud: invite a friend to iftar or a birthday party at your home (Would you like to come …?) and give the day and time; "
          "make a polite request to your friend (Could you …?); then answer your friend's invitations once with yes (I'd love to) and "
          "once with a polite no (I'm sorry, I can't …) with a reason."),
    checks=[(["would you like to come", "would you like to join"], "দাওয়াত দিয়েছেন", "You invited"),
            (["on friday", "on saturday", "at seven", "at six", "o'clock", "on "], "দিন/সময় বলেছেন", "You gave the day/time"),
            (["could you", "can you"], "ভদ্র অনুরোধ", "A polite request"),
            (["i'd love to", "i would love to"], "হ্যাঁ বলেছেন", "You said yes"),
            (["i'm sorry, i can't", "i'm afraid i can't", "sorry, i can't"], "ভদ্রভাবে না বলেছেন", "You said no politely")],
    model=("Hi Mitu! We're having iftar at my home on Friday at six. Would you like to come? Could you bring your mother too? "
           "A picnic on Saturday? I'd love to! A cricket match on Sunday? I'm sorry, I can't. I have to work on Sunday.",
           "হাই মিতু! শুক্রবার ছয়টায় আমার বাসায় ইফতার। তুমি কি আসবে? তোমার মাকেও নিয়ে আসতে পারবে? শনিবার পিকনিক? অবশ্যই যাব! রবিবার ক্রিকেট ম্যাচ? "
           "দুঃখিত, পারব না। রবিবার আমার কাজ আছে।",
           "The speaker invites Mitu to iftar on Friday at six and asks her to bring her mother, accepts a Saturday picnic and politely "
           "refuses a Sunday cricket match because of work."))
L.noun("picnic", "পিকনিক", "পিকনিক, বনভোজন", "a meal that you eat outside, in a park or by a river",
       ("Our office picnic is in January.", "আমাদের অফিসের পিকনিক জানুয়ারিতে।", "Our office meal outside is in January."), plural="picnics")
L.sentence("We're having iftar at my home on Friday.", "উইআর হ্যাভিং ইফতার অ্যাট মাই হোম অন ফ্রাইডে", "শুক্রবার আমার বাসায় ইফতার।",
           "On Friday there is a sunset meal at my house.",
           ("We're having iftar at my home on Friday. Would you like to come?", "শুক্রবার আমার বাসায় ইফতার। আসবেন?",
            "On Friday there is a sunset meal at my house. Do you want to join us?"))

# ------------------------------------------------------------------ unit test
T = U.test
T.mcq("vocab", "'withdraw' মানে কী?", "What does 'withdraw' mean?", ["টাকা তোলা / take money out", "টাকা জমা দেওয়া / put money in",
      "টাকা ধার করা / borrow money"], 0, "withdraw = টাকা তোলা।", "withdraw = take money out.")
T.mcq("vocab", "কখনো কাউকে কী বলবেন না?", "What should you never tell anyone?", ["your name", "your PIN", "your city"], 1,
      "PIN ও OTP গোপন।", "Your PIN and OTP are secret.")
T.mcq("vocab", "যাকে দাওয়াত দেওয়া হয় সে একজন …", "A person you invite is a …", ["guest", "agent", "tenant"], 0,
      "guest = অতিথি।", "guest = a person you invite.")
T.gap("grammar", "শূন্যস্থানে ঠিক শব্দ লিখুন।", "Fill in the gap.", "I'd like ___ open an account.", ["to"],
      "I'd like to + মূল রূপ।", "I'd like to + base form.")
T.gap("grammar", "শূন্যস্থানে ঠিক শব্দ লিখুন।", "Fill in the gap.", "___ you help me, please? (polite)", ["Could", "Can"],
      "ভদ্র অনুরোধ: Could you …?", "Polite request: Could you …?")
T.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["Would you like come?", "Would you like to come?", "Would you like coming?"], 1,
      "Would you like to + মূল রূপ।", "Would you like to + base form.")
T.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["Could you to sign here?", "Could you sign here, please?", "Could you signing here?"], 1,
      "Could you + মূল রূপ।", "Could you + base form.")
T.listen("শুনুন: মহিলা কত টাকা পাঠাতে চান?", "Listen: how much money does the woman want to send?", "I'd like to send three thousand taka to my mother.",
         ["300 taka", "3,000 taka", "30,000 taka"], 1, "three thousand = ৩,০০০।", "three thousand = 3,000.")
T.listen("শুনুন: লোকটা দাওয়াতে কী বলল?", "Listen: what does the man say to the invitation?", "I'm sorry, I can't. I'm going to Sylhet that day.",
         ["Yes, he'll come.", "No, he can't come.", "He'll come late."], 1, "I'm sorry, I can't — আসতে পারবে না।", "I'm sorry, I can't.")
T.listen("শুনুন: মেয়েটা কী প্রস্তাব দিল?", "Listen: what does the girl offer?", "You look cold. Would you like a cup of hot tea?",
         ["a cup of tea", "a jacket", "some water"], 0, "Would you like a cup of hot tea? — চা।", "Would you like a cup of hot tea?")
T.tf("reading", "পড়ুন: 'Bank open: Sunday to Thursday, 10 am to 4 pm.' — শুক্রবার ব্যাংক খোলা।",
     "Read: 'Bank open: Sunday to Thursday, 10 am to 4 pm.' — The bank is open on Friday.", False,
     "Sunday to Thursday — শুক্রবার বন্ধ।", "Sunday to Thursday — closed on Friday.")
T.mcq("reading", "পড়ুন: 'Please join us for Mina's birthday party, Saturday 5 pm. Please reply by Thursday.' — কবের মধ্যে উত্তর দিতে হবে?",
      "Read: 'Please join us for Mina's birthday party, Saturday 5 pm. Please reply by Thursday.' — When must you reply?",
      ["by Thursday", "by Saturday", "by 5 pm"], 0, "Please reply by Thursday।", "Please reply by Thursday.")
T.type("writing", "ইংরেজিতে লিখুন: 'একটু চা খাবেন?' (Would you like …?)", "Write in English: 'Do you want some tea?' (start with Would you like)",
       ["Would you like some tea?", "Would you like a cup of tea?", "Would you like tea?"], "Would you like some tea?", "Would you like some tea?")
T.order("writing", "শব্দ সাজিয়ে প্রশ্ন বানান।", "Put the words in order to make a question.",
        ["Could", "you", "sign", "here,", "please?"], "Could + you + মূল রূপ + please?", "Could + you + base form + please?")

if __name__ == "__main__":
    U.save()
