from enlib import Unit

U = Unit(9, "ফোন, ই-মেইল ও মেসেজ", "Phone, email and messages",
         "ফোনে নিজের পরিচয় দিয়ে কারো সাথে কথা বলতে চাইতে পারবেন, পরে ফোন করতে অনুরোধ করতে ও নম্বর দিতে পারবেন; "
         "ই-মেইল ঠিকানা জোরে বানান করে বলতে পারবেন; ছোট ই-মেইল ও মেসেজ লিখতে ও উত্তর দিতে পারবেন; "
         "এখন কী করছেন (am/is/are + -ing) আর প্রতিদিন কী করেন — দুটো আলাদা করে বলতে পারবেন।",
         "Say who you are on the phone and ask to speak to someone, ask them to call back and give your number; spell an "
         "email address aloud; write and answer short emails and messages; tell what you are doing now (am/is/are + -ing) "
         "apart from what you do every day.")

# ------------------------------------------------------------------ vocab 1: phone and messages
L = U.lesson("vocab", "শব্দ: ফোন ও মেসেজ", "Words: phone and messages",
             intro=("ফোন আর মেসেজের শব্দ — অফিস, দোকান, ডাক্তারের চেম্বার সব জায়গায় লাগে। call মানে ফোন করা, text মানে লিখে মেসেজ পাঠানো।",
                    "Words for phones and messages — you need them at the office, at a shop and at the doctor's. call means to "
                    "phone; text means to send a written message."))
L.verb("call", "কল", "ফোন করা", "to phone someone",
       ("Call me at eight.", "আমাকে আটটায় ফোন করো।", "Phone me at eight o'clock."), s3="calls", ing="calling", past="called")
L.noun("message", "মেসেজ", "বার্তা, মেসেজ", "a short piece of writing you send to someone",
       ("I have a message from my boss.", "আমার বসের কাছ থেকে একটা মেসেজ এসেছে।", "My boss wrote something to me."),
       plural="messages")
L.verb("send", "সেন্ড", "পাঠানো", "to make something go to another person",
       ("Send me a message, please.", "আমাকে একটা মেসেজ পাঠাও, দয়া করে।", "Please write to me on the phone."),
       s3="sends", ing="sending", past="sent")
L.verb("reply", "রিপ্লাই", "উত্তর দেওয়া (মেসেজ বা চিঠির)", "to answer a message or a letter",
       ("Please reply today.", "আজই দয়া করে উত্তর দিন।", "Write back to me today, please."),
       s3="replies", ing="replying", past="replied")
L.noun("mobile number", "মোবাইল নাম্বার", "মোবাইল নম্বর", "the digits you use to phone someone's mobile",
       ("My mobile number is new.", "আমার মোবাইল নম্বরটা নতুন।", "I have got a different phone number now."),
       plural="mobile numbers")
L.noun("voice message", "ভয়েস মেসেজ", "ভয়েস মেসেজ (রেকর্ড করা কথা)", "a short recording you leave for someone",
       ("She sends a voice message.", "সে একটা ভয়েস মেসেজ পাঠায়।", "She records her words and sends them."),
       plural="voice messages")
L.verb("answer", "আনসার", "(ফোন) ধরা, উত্তর দেওয়া", "to pick up a phone call or to say something back",
       ("He doesn't answer the phone.", "সে ফোন ধরে না।", "He never picks up when I phone."),
       s3="answers", ing="answering", past="answered")
L.adj("busy", "বিজি", "ব্যস্ত (ফোনের লাইনও)", "having a lot to do; for a phone, someone is already talking on it",
      ("Sorry, I am busy now.", "দুঃখিত, আমি এখন ব্যস্ত।", "Sorry, I have a lot to do at the moment."))
L.noun("battery", "ব্যাটারি", "ব্যাটারি, চার্জ", "the part that gives a phone its power",
       ("My phone has no battery.", "আমার ফোনে চার্জ নেই।", "My phone has no power left."), plural="batteries")
L.verb("charge", "চার্জ", "চার্জ দেওয়া", "to fill a phone battery with power",
       ("I charge my phone at night.", "আমি রাতে ফোন চার্জ দিই।", "My phone gets its power late in the day."),
       s3="charges", ing="charging", past="charged")
L.noun("contact", "কন্টাক্ট", "ফোনে রাখা নাম ও নম্বর (কন্টাক্ট)", "a person's name and number saved in your phone",
       ("Mina is in my contacts.", "মিনার নম্বর আমার ফোনে সেভ করা আছে।", "Mina's name and number are saved in my phone."),
       plural="contacts")
L.verb("text", "টেক্সট", "লিখে মেসেজ পাঠানো", "to send a short written message by phone",
       ("Text me after class.", "ক্লাসের পরে আমাকে মেসেজ দিও।", "Write to me on the phone when class ends."),
       s3="texts", ing="texting", past="texted")
L.noun("phone call", "ফোন কল", "ফোনকল", "a talk with someone on the phone",
       ("I have a phone call at ten.", "দশটায় আমার একটা ফোনকল আছে।", "Someone is going to phone me at ten."),
       plural="phone calls")

# ------------------------------------------------------------------ vocab 2: email
L = U.lesson("vocab", "শব্দ: ই-মেইল", "Words: email",
             intro=("ই-মেইল ঠিকানা জোরে বলার নিয়ম: @ = at, . = dot। যেমন mina.akter@mail.com বলুন: mina dot akter at mail dot com। "
                    "সব অক্ষর ছোট হাতের হলে বলতে পারেন 'all small letters'।",
                    "How to say an email address aloud: @ = at, . = dot. For mina.akter@mail.com say: mina dot akter at mail "
                    "dot com. If all letters are small you can say 'all small letters'."))
L.noun("email", "ইমেইল", "ই-মেইল", "a message you send on the internet", (
    "I read my emails every morning.", "আমি প্রতিদিন সকালে ই-মেইল পড়ি।", "Each morning I look at the messages in my inbox."),
    plural="emails")
L.noun("email address", "ইমেইল অ্যাড্রেস", "ই-মেইল ঠিকানা", "the name you use to get emails, with @ in it",
       ("Please write your email address here.", "দয়া করে এখানে আপনার ই-মেইল ঠিকানা লিখুন।", "Put the address for your emails in this box."),
       plural="email addresses")
L.word("prep", "at", "অ্যাট", "@ চিহ্নের ইংরেজি নাম (ই-মেইল ঠিকানায়)", "the word you say for the @ sign in an email address",
       ("We say at for @.", "@-এর জন্য আমরা বলি at।", "The sign @ is read as 'at'."))
L.noun("dot", "ডট", "ডট (ই-মেইল ঠিকানার বিন্দু)", "the small point in an email address, said aloud",
       ("Mina's address has two dots.", "মিনার ঠিকানায় দুটো ডট আছে।", "There are two points in Mina's address."), plural="dots")
L.noun("subject line", "সাবজেক্ট লাইন", "ই-মেইলের বিষয়ের লাইন (শিরোনাম)", "the short title at the top of an email",
       ("Write the subject line first.", "আগে বিষয়ের লাইনটা লিখুন।", "Begin with the short title of the email."),
       plural="subject lines")
L.verb("attach", "অ্যাটাচ", "সংযুক্ত করা (ফাইল বা ছবি)", "to add a file or a photo to an email",
       ("Please attach your photo.", "দয়া করে আপনার ছবি সংযুক্ত করুন।", "Add a picture of yourself to the email, please."),
       s3="attaches", ing="attaching", past="attached")
L.noun("document", "ডকুমেন্ট", "কাগজপত্র, ডকুমেন্ট", "a paper or file with important writing on it",
       ("Please attach the document.", "দয়া করে ডকুমেন্টটা সংযুক্ত করুন।", "Add the important paper to the email, please."),
       plural="documents")
L.noun("file", "ফাইল", "ফাইল", "a document or picture saved on a computer or phone",
       ("I attach the file to my email.", "আমি ফাইলটা ই-মেইলের সাথে সংযুক্ত করি।", "I add the document to my email."),
       plural="files")
L.verb("check", "চেক", "দেখা, যাচাই করা", "to look at something to see if it is right or new",
       ("I check my email every morning.", "আমি প্রতিদিন সকালে ই-মেইল দেখি।", "Each morning I look at my inbox."),
       s3="checks", ing="checking", past="checked")
L.noun("internet", "ইন্টারনেট", "ইন্টারনেট", "the network that links computers and phones all over the world",
       ("I check the internet every day.", "আমি প্রতিদিন ইন্টারনেট দেখি।", "Daily, I go online."))
L.verb("say", "সে", "বলা (কোনো কথা বা শব্দ)", "to speak words",
       ("How do you say @ in English?", "ইংরেজিতে @ কীভাবে বলে?", "What is the English word for @?"),
       s3="says", ing="saying", past="said")
L.noun("computer", "কম্পিউটার", "কম্পিউটার", "a machine for writing, the internet and work",
       ("I send emails from my computer.", "আমি কম্পিউটার থেকে ই-মেইল পাঠাই।", "My emails go out from my computer."),
       plural="computers")
L.noun("password", "পাসওয়ার্ড", "পাসওয়ার্ড, গোপন শব্দ", "a secret word that keeps your account safe",
       ("Never send your password to a friend.", "কখনো বন্ধুকেও আপনার পাসওয়ার্ড পাঠাবেন না।", "Do not share your password, not even with a friend."),
       plural="passwords")

# ------------------------------------------------------------------ phrases
L = U.lesson("phrases", "বাক্যাংশ: ফোনে কথা বলা", "Phrases: on the phone")
L.phrase("Hello, this is Rafi.", "হ্যালো, দিস ইজ রাফি", "হ্যালো, আমি রাফি বলছি।", "Hi, Rafi speaking on the phone.",
         ("Hello, this is Rafi from the office.", "হ্যালো, আমি অফিস থেকে রাফি বলছি।", "Hi, Rafi from the office speaking."))
L.phrase("Can I speak to Mr Rahman, please?", "ক্যান আই স্পিক টু মিস্টার রহমান, প্লিজ", "জনাব রহমানের সাথে কি একটু কথা বলতে পারি?",
         "Is Mr Rahman there for me to talk to?",
         ("Good morning. Can I speak to Mr Rahman, please?", "শুভ সকাল। জনাব রহমানের সাথে কি একটু কথা বলতে পারি?",
          "Hello. Is Mr Rahman there for me to talk to?"))
L.phrase("Please call me back.", "প্লিজ কল মি ব্যাক", "দয়া করে আমাকে পরে ফোন করবেন।", "Phone me again later, please.",
         ("I am busy now. Please call me back.", "আমি এখন ব্যস্ত। দয়া করে পরে ফোন করবেন।", "I have a lot to do now, so phone me again later."))
L.phrase("Sorry, wrong number.", "সরি, রং নাম্বার", "দুঃখিত, ভুল নম্বর।", "You phoned the wrong person by mistake.",
         ("Is this Karim? Sorry, wrong number.", "এটা কি করিম? দুঃখিত, ভুল নম্বর।", "Are you Karim? Sorry, I phoned the wrong person."))
L.phrase("Just a moment, please.", "জাস্ট আ মোমেন্ট, প্লিজ", "এক মিনিট, দয়া করে।", "Wait a short time, please.",
         ("Mr Rahman? Just a moment, please.", "জনাব রহমান? এক মিনিট, দয়া করে।", "You want Mr Rahman? Wait a short time, please."))
L.phrase("Can you hear me?", "ক্যান ইউ হিয়ার মি", "আমার কথা শুনতে পাচ্ছেন?", "Is my voice clear to you?",
         ("Hello? Can you hear me?", "হ্যালো? আমার কথা শুনতে পাচ্ছেন?", "Hello? Is my voice clear to you?"))
L.phrase("Can you speak slowly, please?", "ক্যান ইউ স্পিক স্লোলি, প্লিজ", "একটু আস্তে বলবেন, দয়া করে?", "Could you talk more slowly?",
         ("Sorry, can you speak slowly, please?", "দুঃখিত, একটু আস্তে বলবেন, দয়া করে?", "Sorry, could you talk more slowly?"))
L.phrase("I'll send you an email.", "আইল সেন্ড ইউ অ্যান ইমেইল", "আমি আপনাকে একটা ই-মেইল পাঠাব।", "You will get an email from me.",
         ("Thank you. I'll send you an email today.", "ধন্যবাদ। আজ আপনাকে একটা ই-মেইল পাঠাব।", "Thanks. You will get an email from me today."))
L.phrase("Thanks for your message.", "থ্যাংকস ফর ইওর মেসেজ", "আপনার মেসেজের জন্য ধন্যবাদ।", "I am happy you wrote to me.",
         ("Hi Nadia, thanks for your message.", "হাই নাদিয়া, তোমার মেসেজের জন্য ধন্যবাদ।", "Hello Nadia, I am happy you wrote to me."))
L.phrase("Talk to you later.", "টক টু ইউ লেটার", "পরে কথা হবে।", "We will speak again soon.",
         ("OK, bye. Talk to you later.", "আচ্ছা, বাই। পরে কথা হবে।", "Fine, goodbye. We will speak again soon."))

# ------------------------------------------------------------------ sentences
L = U.lesson("sentences", "বাক্য: ফোন ও ই-মেইলে", "Sentences: on the phone and by email")
L.sentence("Please write my email address on the form.", "প্লিজ রাইট মাই ইমেইল অ্যাড্রেস অন দ্য ফর্ম",
           "দয়া করে ফর্মে আমার ই-মেইল ঠিকানা লিখুন।", "Put my email address in the box on the form, please.",
           ("Please write my email address on the form today.", "দয়া করে আজ ফর্মে আমার ই-মেইল ঠিকানা লিখুন।",
            "Put my email address on the form today, please."))
L.sentence("I am calling about the meeting.", "আই অ্যাম কলিং অ্যাবাউট দ্য মিটিং", "আমি মিটিংয়ের ব্যাপারে ফোন করছি।",
           "The reason for my phone call is the meeting.",
           ("Hello, I am calling about the meeting on Monday.", "হ্যালো, আমি সোমবারের মিটিংয়ের ব্যাপারে ফোন করছি।",
            "Hi, the reason for my phone call is the Monday meeting."))
L.sentence("She is not answering her phone.", "শি ইজ নট আনসারিং হার ফোন", "সে ফোন ধরছে না।", "She does not pick up my calls now.",
           ("She is not answering her phone. She is busy.", "সে ফোন ধরছে না। সে ব্যস্ত।", "She does not pick up now; she has a lot to do."))
L.sentence("I am sending the file now.", "আই অ্যাম সেন্ডিং দ্য ফাইল নাউ", "আমি এখন ফাইলটা পাঠাচ্ছি।", "The file is on its way to you.",
           ("I am sending the file now. Please check it.", "আমি এখন ফাইলটা পাঠাচ্ছি। দয়া করে দেখে নিন।", "The file is on its way; please look at it."))
L.sentence("Please reply to my email today.", "প্লিজ রিপ্লাই টু মাই ইমেইল টুডে", "দয়া করে আজই আমার ই-মেইলের উত্তর দিন।",
           "Write back to me before tonight, please.",
           ("Please reply to my email today, Mr Hossain.", "জনাব হোসেন, দয়া করে আজই আমার ই-মেইলের উত্তর দিন।",
            "Mr Hossain, write back to me before tonight, please."))
L.sentence("My phone battery is low.", "মাই ফোন ব্যাটারি ইজ লো", "আমার ফোনের চার্জ কম।", "My phone needs power soon.",
           ("My phone battery is low, so I am charging it.", "আমার ফোনের চার্জ কম, তাই চার্জ দিচ্ছি।", "My phone needs power, so it is on the charger."))
L.sentence("I check my messages in the morning.", "আই চেক মাই মেসেজেস ইন দ্য মর্নিং", "আমি সকালে মেসেজ দেখি।",
           "Every morning I look at my messages.",
           ("I check my messages in the morning and at night.", "আমি সকালে আর রাতে মেসেজ দেখি।", "I look at my messages early and late in the day."))
L.sentence("He is talking on the phone right now.", "হি ইজ টকিং অন দ্য ফোন রাইট নাউ", "তিনি এখন ফোনে কথা বলছেন।",
           "At this moment he is in a phone call.",
           ("Mr Habib is talking on the phone right now.", "জনাব হাবিব এখন ফোনে কথা বলছেন।", "At this moment Mr Habib is in a phone call."))

# ------------------------------------------------------------------ grammar: present continuous
L = U.lesson(
    "grammar", "ব্যাকরণ: এখন চলছে — am/is/are + -ing", "Grammar: happening now — am/is/are + -ing",
    explain=(
        "১) বাংলায় 'করি' আর 'করছি' আলাদা। ইংরেজিতেও তাই: প্রতিদিন বা সবসময় যা করেন — সাধারণ বর্তমান (I call my mother every day); "
        "ঠিক এখন যা চলছে — am/is/are + ক্রিয়া-ing (I am calling my mother now)।\n"
        "২) দুটো অংশই লাগবে: be (am, is, are) আর -ing। 'I am work now' (-ing নেই) আর 'I working now' (am নেই) দুটোই ভুল। "
        "ঠিক: I am working now।\n"
        "৩) -ing বানানের নিয়ম: বেশিরভাগ ক্রিয়ায় শুধু -ing (call → calling); শেষে e থাকলে e বাদ (write → writing); "
        "ছোট শব্দে শেষ ব্যঞ্জন দুবার (sit → sitting); study → studying (y থাকে)।\n"
        "৪) না-বোধক: I'm not calling, she isn't calling, they aren't calling। প্রশ্ন: be আগে — Are you working? Is she sending the file?\n"
        "৫) know, like, want, understand — এগুলো মনের অবস্থা বোঝায়, সাধারণত -ing হয় না। 'I am knowing his number' ভুল — I know his number। "
        "বাংলায় 'আমি জানছি' বলি না, ইংরেজিতেও না।",
        "1) Bangla has 'kori' (I do) and 'korchhi' (I am doing). English is the same: for every day or always use the present "
        "simple (I call my mother every day); for right now use am/is/are + verb-ing (I am calling my mother now).\n"
        "2) You need both parts: be (am, is, are) and -ing. 'I am work now' (no -ing) and 'I working now' (no am) are both "
        "wrong. Correct: I am working now.\n"
        "3) -ing spelling: most verbs just add -ing (call → calling); drop a final e (write → writing); double the last "
        "consonant in short words (sit → sitting); study → studying (keep the y).\n"
        "4) Negative: I'm not calling, she isn't calling, they aren't calling. Question: be first — Are you working? Is she "
        "sending the file?\n"
        "5) know, like, want, understand describe the mind and usually take no -ing. 'I am knowing his number' is wrong — "
        "I know his number."),
    table=[["I", "am calling", "I'm not calling", "Am I calling?"],
           ["he / she / it", "is calling", "isn't calling", "Is she calling?"],
           ["you / we / they", "are calling", "aren't calling", "Are they calling?"]])
L.phrase("I am calling · she is calling", "আই অ্যাম কলিং · শি ইজ কলিং", "এখন চলছে: am/is/are + ক্রিয়া-ing (ফোন করছি, ফোন করছে)",
         "happening now: am, is or are + the verb with -ing",
         ("I am calling my mother now.", "আমি এখন মাকে ফোন করছি।", "At this moment I am on the phone to my mother."))
L.phrase("they are texting", "দে আর টেক্সটিং", "তারা এখন মেসেজ লিখছে", "a group doing something at this moment",
         ("They are texting their friends.", "তারা বন্ধুদের মেসেজ লিখছে।", "At the moment they are writing to their friends."))
L.phrase("I am not working · he isn't working", "আই অ্যাম নট ওয়ার্কিং · হি ইজন্ট ওয়ার্কিং",
         "না-বোধক: আমি এখন কাজ করছি না, সে কাজ করছে না — am not / isn't + -ing",
         "negative: am not or is not + the verb with -ing",
         ("I am not working today.", "আজ আমি কাজ করছি না।", "Today I am not at work."))
L.phrase("Are you working? · Is she sending …?", "আর ইউ ওয়ার্কিং · ইজ শি সেন্ডিং", "প্রশ্ন: Am/Is/Are আগে — তুমি কি কাজ করছ?",
         "questions: am, is or are comes first — Are you working?",
         ("Are you working now? Is she sending the file?", "তুমি কি এখন কাজ করছ? সে কি ফাইলটা পাঠাচ্ছে?",
          "Are you at work at the moment? Is the file coming from her?"))
L.phrase("every day · now", "এভরি ডে · নাউ", "প্রতিদিন (সাধারণ বর্তমান) আর এখন (-ing)", "present simple for habits, -ing for this moment",
         ("I call my mother every day, but now I am calling my boss.", "আমি প্রতিদিন মাকে ফোন করি, কিন্তু এখন বসকে ফোন করছি।",
          "My mother gets a call from me daily; at this moment I am phoning my boss."))
L.phrase("I know · I like · I want", "আই নো · আই লাইক · আই ওয়ান্ট", "এই ক্রিয়াগুলো সাধারণত -ing হয় না: I know (আমি জানি) — 'I am knowing' ভুল",
         "verbs like know, like and want usually stay in the simple form",
         ("I know her email address.", "আমি তার ই-মেইল ঠিকানা জানি।", "Her email address is known to me."))
L.gap("grammar", "write-এর সঠিক রূপ লিখুন।", "Write the correct form of write.", "Rafi is ___ an email now.", ["writing"],
      "is-এর পরে -ing; write-এর e বাদ দিয়ে writing।", "After is use -ing; drop the e: writing.")
L.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["I am work now.", "I working now.", "I am working now."], 2,
      "am + work-ing দুটোই লাগবে।", "You need both am and work-ing.")
L.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["I am knowing his number.", "I know his number.", "I knowing his number."], 1,
      "know সাধারণত -ing হয় না: I know।", "know usually takes no -ing: I know.")
L.order("grammar", "শব্দ সাজিয়ে প্রশ্ন বানান।", "Put the words in order to make a question.", ["Are", "you", "sending", "the", "file?"],
        "প্রশ্নে be (Are) প্রথমে, তারপর কর্তা, তারপর -ing।", "In a question be (Are) comes first, then the subject, then -ing.")

# ------------------------------------------------------------------ reading
L = U.lesson(
    "reading", "পড়া: নাদিয়ার ই-মেইল", "Reading: Nadia's email",
    text=("Subject: Meeting on Monday\n"
          "Dear Mr Hossain,\n"
          "Thank you for your message. I am sorry, but I am not in the office today. I am working at the Gazipur factory "
          "this week. I can come to the meeting on Monday at ten o'clock. I am attaching the file with the new prices. "
          "Please check it and reply to me. My mobile number is 01711 234567. You can call me after five.\n"
          "Best wishes,\n"
          "Nadia Islam",
          "বিষয়: সোমবারের মিটিং\n"
          "প্রিয় জনাব হোসেন,\n"
          "আপনার মেসেজের জন্য ধন্যবাদ। দুঃখিত, আজ আমি অফিসে নেই। এই সপ্তাহে আমি গাজীপুরের কারখানায় কাজ করছি। "
          "সোমবার দশটার মিটিংয়ে আমি আসতে পারব। নতুন দামের ফাইলটা সংযুক্ত করছি। দয়া করে দেখে আমাকে উত্তর দিন। "
          "আমার মোবাইল নম্বর 01711 234567। পাঁচটার পরে আমাকে ফোন করতে পারেন।\n"
          "শুভেচ্ছান্তে,\n"
          "নাদিয়া ইসলাম",
          "Nadia is at the Gazipur factory this week, so she is not in the office. She can come to the Monday meeting at "
          "ten, attaches a file with new prices and gives her number, 01711 234567, for calls after five."))
L.phrase("Dear Mr Hossain,", "ডিয়ার মিস্টার হোসেন", "প্রিয় জনাব হোসেন, (চিঠি বা ই-মেইলের শুরু)", "a polite way to begin an email to Mr Hossain",
         ("Dear Mr Hossain, thank you for your email.", "প্রিয় জনাব হোসেন, আপনার ই-মেইলের জন্য ধন্যবাদ।", "Mr Hossain, thanks for writing to me."))
L.phrase("Best wishes,", "বেস্ট উইশেস", "শুভেচ্ছান্তে, (ই-মেইলের শেষে, নামের আগে)", "a friendly way to end an email before your name",
         ("Best wishes, Nadia.", "শুভেচ্ছান্তে, নাদিয়া।", "Kind regards from Nadia."))
L.phrase("this week", "দিস উইক", "এই সপ্তাহে", "during the seven days we are in now",
         ("I am working in Gazipur this week.", "এই সপ্তাহে আমি গাজীপুরে কাজ করছি।", "For these seven days my work is in Gazipur."))
L.phrase("after five", "আফটার ফাইভ", "পাঁচটার পরে", "later than five o'clock",
         ("You can call me after five.", "পাঁচটার পরে আমাকে ফোন করতে পারেন।", "Phone me later than five o'clock."))
L.tf("reading", "নাদিয়া আজ অফিসে আছেন।", "Nadia is in the office today.", False,
     "লেখায় আছে: I am not in the office today।", "The text says: I am not in the office today.")
L.mcq("reading", "মিটিং কবে, কয়টায়?", "When is the meeting?", ["Monday at 10", "Sunday at 10", "Monday at 5"], 0,
      "the meeting on Monday at ten o'clock = সোমবার ১০টা।", "the meeting on Monday at ten o'clock.")
L.tf("reading", "নাদিয়া একটা ফাইল পাঠাচ্ছেন।", "Nadia is sending a file.", True,
     "I am attaching the file — তিনি ফাইল সংযুক্ত করছেন।", "I am attaching the file.")

# ------------------------------------------------------------------ listening
L = U.lesson(
    "listening", "শোনা: অফিসে ফোন", "Listening: a call to an office",
    script=[
        ("A", "Good morning, Star Computers. How can I help you?", "শুভ সকাল, স্টার কম্পিউটার্স। কীভাবে সাহায্য করতে পারি?",
         "Hello, Star Computers here. What do you need?"),
        ("B", "Hello, this is Arif Ahmed. Can I speak to Ms Begum, please?", "হ্যালো, আমি আরিফ আহমেদ বলছি। মিস বেগমের সাথে কি কথা বলতে পারি?",
         "Hi, Arif Ahmed speaking. Is Ms Begum there for me to talk to?"),
        ("A", "Sorry, she is in a meeting right now.", "দুঃখিত, তিনি এখন মিটিংয়ে আছেন।", "Sorry, at this moment she is in a meeting."),
        ("B", "OK. Can she call me back, please?", "আচ্ছা। তিনি কি আমাকে পরে ফোন করতে পারবেন?", "Fine. Could she phone me later?"),
        ("A", "Yes, of course. What is your number?", "হ্যাঁ, অবশ্যই। আপনার নম্বর কত?", "Certainly. Which number can she use?"),
        ("B", "It's 01819 456123.", "নম্বর 01819 456123।", "My number is 01819 456123."),
        ("A", "Sorry, can you say that again slowly?", "দুঃখিত, আবার একটু আস্তে বলবেন?", "Sorry, could you repeat it more slowly?"),
        ("B", "Zero one eight one nine, four five six, one two three.", "শূন্য এক আট এক নয়, চার পাঁচ ছয়, এক দুই তিন।",
         "The digits again, one by one."),
        ("A", "Thank you, Mr Ahmed. She is free after two o'clock.", "ধন্যবাদ, জনাব আহমেদ। দুইটার পরে তিনি ফ্রি থাকবেন।",
         "Thanks, Mr Ahmed. She has time later than two."),
    ])
L.phrase("How can I help you?", "হাউ ক্যান আই হেল্প ইউ", "কীভাবে সাহায্য করতে পারি?", "What do you need from me?",
         ("Good morning. How can I help you?", "শুভ সকাল। কীভাবে সাহায্য করতে পারি?", "Hello. What do you need from me?"))
L.phrase("right now", "রাইট নাউ", "ঠিক এখন", "at this exact moment",
         ("She is in a meeting right now.", "তিনি ঠিক এখন মিটিংয়ে আছেন।", "At this exact moment she is in a meeting."))
L.phrase("of course", "অফ কোর্স", "অবশ্যই", "yes, certainly",
         ("Can you help me? Yes, of course.", "আমাকে সাহায্য করবেন? হ্যাঁ, অবশ্যই।", "Will you help me? Yes, certainly."))
L.listen("শুনুন: আরিফ কার সাথে কথা বলতে চান?", "Listen: who does Arif want to speak to?",
         "Hello, this is Arif Ahmed. Can I speak to Ms Begum, please?", ["Ms Begum", "Ms Das", "Mr Rahman"], 0,
         "Can I speak to Ms Begum — মিস বেগমের সাথে।", "Can I speak to Ms Begum.")
L.listen("শুনুন: মিস বেগম এখন কোথায়?", "Listen: where is Ms Begum now?", "Sorry, she is in a meeting right now.",
         ["in a meeting", "at home", "on a bus"], 0, "she is in a meeting = তিনি মিটিংয়ে।", "she is in a meeting.")
L.listen("শুনুন: আরিফের নম্বর কোনটা?", "Listen: which is Arif's number?", "Zero one eight one nine, four five six, one two three.",
         ["01819 456123", "01918 456123", "01819 465123"], 0, "zero one eight one nine, four five six, one two three = 01819 456123।",
         "zero one eight one nine, four five six, one two three = 01819 456123.")

# ------------------------------------------------------------------ writing
L = U.lesson(
    "writing", "লেখা: শিক্ষক বা বসকে ছোট ই-মেইল", "Writing: a short email to a teacher or boss",
    task=("আপনার শিক্ষক বা বসকে একটা ছোট ই-মেইল লিখুন (প্রায় ৩০ শব্দ): Dear … দিয়ে শুরু করুন, আজ কেন আসতে পারছেন না বলুন, "
          "এখন কী করছেন (-ing দিয়ে) লিখুন, উত্তর দিতে বা ফোন করতে অনুরোধ করুন, আর Best wishes দিয়ে শেষ করুন।",
          "Write a short email (about 30 words) to your teacher or boss: start with Dear …, say why you cannot come today, "
          "say what you are doing now (with -ing), ask them to reply or call, and end with Best wishes."),
    min_words=30,
    checks=[(["dear"], "Dear দিয়ে শুরু করেছেন", "You started with Dear"),
            (["i am sending", "i am attaching", "i am writing", "i'm writing", "i am working", "i'm working", "i am staying",
              "i'm staying", "i am sending", "i'm sending"], "এখন কী করছেন লিখেছেন (-ing)", "You wrote what you are doing now (-ing)"),
            (["please reply", "please call", "call me", "reply to me"], "উত্তর বা ফোন করতে বলেছেন", "You asked for a reply or a call"),
            (["best wishes", "thank you", "thanks"], "শেষে শুভেচ্ছা দিয়েছেন", "You ended politely")],
    model=("Dear Ms Das,\nI am sorry, but I am not coming to class today. I am staying at home because I am ill. I am sending "
           "my homework with this email. Please reply and tell me the new lesson.\nBest wishes,\nRupa",
           "প্রিয় মিস দাস,\nদুঃখিত, আজ আমি ক্লাসে আসছি না। অসুস্থ বলে বাসায় আছি। এই ই-মেইলের সাথে আমার বাড়ির কাজ পাঠাচ্ছি। "
           "দয়া করে উত্তর দিয়ে নতুন পাঠটা জানাবেন।\nশুভেচ্ছান্তে,\nরুপা",
           "Rupa tells her teacher she is ill and at home, sends her homework and asks for the new lesson."))
L.sentence("I am writing to you about my class.", "আই অ্যাম রাইটিং টু ইউ অ্যাবাউট মাই ক্লাস", "আমার ক্লাসের ব্যাপারে আপনাকে লিখছি।",
           "This email is about my class.",
           ("Dear Ms Das, I am writing to you about my class.", "প্রিয় মিস দাস, আমার ক্লাসের ব্যাপারে আপনাকে লিখছি।",
            "Ms Das, this email is about my class."))
L.sentence("I am attaching my photo.", "আই অ্যাম অ্যাটাচিং মাই ফটো", "আমি আমার ছবি সংযুক্ত করছি।", "My picture comes with this email.",
           ("I am attaching my photo and my CV.", "আমি আমার ছবি আর সিভি সংযুক্ত করছি।", "My picture and my CV come with this email."))

# ------------------------------------------------------------------ speaking
L = U.lesson(
    "speaking", "বলা: অফিসে ফোন করে মেসেজ রাখুন", "Speaking: phone an office and leave a message",
    task=("জোরে বলুন, যেন অফিসে ফোন করছেন: নিজের পরিচয় দিন (This is …), কারো সাথে কথা বলতে চান, তিনি না থাকলে পরে ফোন করতে বলুন, "
          "নিজের নম্বর দিন, শেষে ধন্যবাদ দিয়ে বিদায় নিন।",
          "Say aloud, as if you are phoning an office: say who you are (This is …), ask to speak to someone, ask them to "
          "call you back, give your number, and say thank you and goodbye."),
    checks=[(["this is"], "পরিচয় দিয়েছেন (This is …)", "You said who you are (This is …)"),
            (["can i speak to", "may i speak to"], "কথা বলতে চেয়েছেন", "You asked to speak to someone"),
            (["call me back", "call back"], "পরে ফোন করতে বলেছেন", "You asked for a call back"),
            (["my number is", "number is"], "নম্বর দিয়েছেন", "You gave your number"),
            (["thank you", "thanks", "bye", "goodbye"], "ধন্যবাদ বা বিদায় বলেছেন", "You said thank you or goodbye")],
    model=("Hello, this is Sohel Rana. Can I speak to Mr Karim, please? Oh, he is busy. Can you ask him to call me back? "
           "My number is 01712 345678. Thank you. Goodbye.",
           "হ্যালো, আমি সোহেল রানা বলছি। জনাব করিমের সাথে কি কথা বলতে পারি? ও, তিনি ব্যস্ত। তাঁকে কি আমাকে পরে ফোন করতে বলবেন? "
           "আমার নম্বর 01712 345678। ধন্যবাদ। বিদায়।",
           "Sohel Rana phones for Mr Karim, who is busy, asks for a call back on 01712 345678 and says goodbye."))
L.phrase("Can you ask him to call me back?", "ক্যান ইউ আস্ক হিম টু কল মি ব্যাক", "আপনি কি তাঁকে আমাকে পরে ফোন করতে বলবেন?",
         "Could you tell him to phone me later?",
         ("He is busy? Can you ask him to call me back?", "তিনি ব্যস্ত? তাঁকে কি আমাকে পরে ফোন করতে বলবেন?",
          "He has a lot to do now? Could you tell him to phone me later?"))
L.sentence("My number is 01712 345678.", "মাই নাম্বার ইজ ০১৭১২ ৩৪৫৬৭৮",
           "আমার নম্বর 01712 345678।", "You can reach me on 01712 345678.",
           ("Please call me back. My number is 01712 345678.", "দয়া করে পরে ফোন করবেন। আমার নম্বর 01712 345678।",
            "Phone me later, please, on 01712 345678."))

# ------------------------------------------------------------------ unit test
T = U.test
T.mcq("vocab", "ই-মেইল ঠিকানায় @ কীভাবে বলে?", "How do you say @ in an email address?", ["dot", "at", "and"], 1,
      "@ = at, . = dot।", "@ = at, . = dot.")
T.mcq("vocab", "'reply' মানে কী?", "What does 'reply' mean?",
      ["উত্তর দেওয়া / to answer a message", "পাঠানো / to send", "চার্জ দেওয়া / to charge"], 0,
      "reply = মেসেজ বা চিঠির উত্তর দেওয়া।", "reply = to answer a message or a letter.")
T.mcq("vocab", "ফোনে চার্জ নেই। ইংরেজিতে কোনটা?", "Your phone has no power. Which word is it about?", ["battery", "password", "subject line"], 0,
      "battery = ব্যাটারি, চার্জ।", "battery = the part that gives a phone its power.")
T.gap("grammar", "be-এর সঠিক রূপ লিখুন।", "Write the correct form of be.", "She ___ sending a message now.", ["is"],
      "she + is + -ing।", "she + is + -ing.")
T.gap("grammar", "call-এর সঠিক রূপ লিখুন।", "Write the correct form of call.", "I am ___ my boss now.", ["calling"],
      "am-এর পরে -ing: calling।", "After am use -ing: calling.")
T.mcq("grammar", "কোনটা ঠিক?", "Which is correct?", ["They are text now.", "They texting now.", "They are texting now."], 2,
      "are + text-ing দুটোই লাগবে।", "You need both are and text-ing.")
T.mcq("grammar", "প্রতিদিনের অভ্যাস বোঝাতে কোনটা ঠিক?", "Which sentence is about every day?",
      ["I check my email every morning.", "I am checking my email every morning.", "I checking my email every morning."], 0,
      "প্রতিদিনের কাজে সাধারণ বর্তমান: I check।", "For a habit use the present simple: I check.")
T.listen("শুনুন: কে ফোন করছেন?", "Listen: who is calling?", "Hello, this is Mehedi from the bank. Can I speak to Mr Das?",
         ["Mehedi", "Mr Das", "Rafi"], 0, "this is Mehedi = আমি মেহেদি বলছি।", "this is Mehedi.")
T.listen("শুনুন: ই-মেইল ঠিকানাটা কোনটা?", "Listen: which is the email address?", "My email is rina dot das at mail dot com.",
         ["rina.das@mail.com", "rinadas@mail.com", "rina@das.mail.com"], 0, "dot = . আর at = @।", "dot = . and at = @.")
T.listen("শুনুন: তিনি কী চান?", "Listen: what does she want?", "I am busy now. Please call me back after six.",
         ["a call back after six", "an email now", "a voice message"], 0, "call me back after six = ছয়টার পরে ফোন।",
         "call me back after six.")
T.tf("reading", "পড়ুন: 'Hi Rafi, I am at the doctor's now. I can't answer the phone. Text me. Mina' — মিনা এখন ফোন ধরতে পারবে।",
     "Read: 'Hi Rafi, I am at the doctor's now. I can't answer the phone. Text me. Mina' — Mina can answer the phone now.", False,
     "I can't answer the phone = এখন ফোন ধরতে পারবে না।", "I can't answer the phone.")
T.mcq("reading", "পড়ুন: 'Subject: New prices. Dear Ms Rahman, I am attaching the file with the new prices.' — ফাইলে কী আছে?",
      "Read: 'Subject: New prices. Dear Ms Rahman, I am attaching the file with the new prices.' — What is in the file?",
      ["the new prices", "a photo", "a password"], 0, "the file with the new prices = নতুন দামের ফাইল।", "the file with the new prices.")
T.type("writing", "ইংরেজিতে লিখুন: 'দয়া করে আমাকে পরে ফোন করবেন।'", "Write in English: 'Please phone me later.' (use call … back)",
       ["Please call me back.", "Please call me back", "Call me back, please."], "Please call me back.", "Please call me back.")
T.order("writing", "শব্দ সাজিয়ে বাক্য বানান।", "Put the words in order to make a sentence.", ["I", "am", "sending", "the", "file", "now."],
        "কর্তা + am + -ing + বাকিটা।", "Subject + am + -ing + the rest.")

if __name__ == "__main__":
    U.save()
