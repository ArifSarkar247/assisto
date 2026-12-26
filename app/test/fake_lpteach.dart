// lpteach: fake teaching-engine server for widget tests and the gallery.
// Mirrors backend/core/lp_teach.py answers (card checks, exercises, tasks,
// unit test start/submit). Sample content only.

final lpTeachPosts = <Map<String, dynamic>>[];

Map<String, dynamic> _x(String t, String bn, String en) => {'target': t, 'bn': bn, 'en': en};

final _items = <Map<String, dynamic>>[
  {
    'id': 'de-a1-u01-v01',
    'type': 'word',
    'pos': 'interj',
    'target': 'Hallo!',
    'pron_bn': 'হালো',
    'bn': 'হ্যালো!',
    'en': 'Hello!',
    'say': 'Hallo!',
    'write': 'Hallo!',
    'review': 'auto',
    'state': 'ok',
    'example': _x('Hallo, ich bin Mina.', 'হ্যালো, আমি মিনা।', 'Hello, I am Mina.'),
    'check': [
      {'bn': 'ধন্যবাদ', 'en': 'thank you'},
      {'bn': 'হ্যালো!', 'en': 'Hello!'},
      {'bn': 'বিদায়!', 'en': 'Bye!'},
      {'bn': 'না', 'en': 'no'},
    ],
  },
  {
    'id': 'de-a1-u01-n06',
    'type': 'word',
    'pos': 'noun',
    'gender': 'f',
    'plural': 'die Sprachen',
    'target': 'die Sprache',
    'pron_bn': 'ডি শপ্রাখে',
    'bn': 'ভাষা',
    'en': 'language',
    'say': 'die Sprache',
    'write': 'die Sprache',
    'review': 'auto',
    'state': 'ok',
    'example': _x('Die Sprache ist Deutsch.', 'ভাষাটা জার্মান।', 'The language is German.'),
    'check': [
      {'bn': 'শহর', 'en': 'city'},
      {'bn': 'দেশ', 'en': 'country'},
      {'bn': 'ভাষা', 'en': 'language'},
      {'bn': 'নাম', 'en': 'name'},
    ],
  },
];
const _right = {'de-a1-u01-v01': 1, 'de-a1-u01-n06': 2};

// English A1 sample cards (mockup 78), same shape as the server's.
final _enItems = <Map<String, dynamic>>[
  {
    'id': 'en-a1-u01-v03',
    'type': 'phrase',
    'pos': 'phrase',
    'target': 'Good morning!',
    'pron_bn': 'গুড মর্নিং',
    'bn': 'শুভ সকাল! (দুপুর ১২টার আগে)',
    'en': 'a greeting before 12 noon',
    'say': 'Good morning!',
    'write': 'Good morning!',
    'review': 'auto',
    'state': 'ok',
    'example': _x('Good morning, Mr Rahman!', 'শুভ সকাল, জনাব রহমান!', 'Hello, Mr Rahman (in the morning)!'),
    'check': [
      {'bn': 'শুভ রাত্রি!', 'en': 'said when you leave at night'},
      {'bn': 'শুভ সকাল! (দুপুর ১২টার আগে)', 'en': 'a greeting before 12 noon'},
      {'bn': 'ধন্যবাদ।', 'en': 'words that show you are grateful'},
      {'bn': 'দুঃখিত!', 'en': 'a word that says you feel bad about a mistake'},
    ],
  },
];

final Map<String, Map<String, bool>> _cards = {};

Map<String, dynamic> _progress() {
  final passed = _items.where((i) {
    final c = _cards[i['id']] ?? {};
    return c['check'] == true && c['write'] == true && (c['speak'] == true || c['speak_na'] == true);
  }).length;
  return {
    'cards_passed': passed,
    'cards': _items.length,
    'speak_unchecked': _cards.values.where((c) => c['speak_na'] == true).length,
    'exercises': 0,
    'exercises_answered': 0,
    'exercises_right': 0,
    'task_passed': null,
    'done': passed == _items.length,
  };
}

void fakeLpTeachReset() {
  _cards.clear();
  lpTeachPosts.clear();
}

Map<String, dynamic> fakeLpTeachSummary() => {
  'goal': 20,
  'goals': [10, 20, 30, 50],
  'today': 12,
  'met_today': false,
  'streak': 4,
  'best_streak': 9,
  'week': [
    for (var i = 6; i >= 0; i--) {'day': '2026-12-${24 - i}', 'cards': i == 0 ? 12 : 22, 'met': i != 0},
  ],
  'due': 8,
  'mistakes': 3,
  'learned': 57,
};

Map<String, dynamic> fakeLpTeachPath({bool bn = false}) => {
  'lang': 'de',
  'level': 'A1',
  'course': {
    'name': {'bn': 'জার্মান', 'en': 'German'},
    'scale': 'CEFR',
    'script': 'latin',
  },
  'units': [
    {
      'id': 'de-a1-u01',
      'unit': 1,
      'title': {'bn': 'হ্যালো! অক্ষর, শব্দের উচ্চারণ ও পরিচয়', 'en': 'Hello! Letters, sounds and introductions'},
      'can_do': {
        'bn': 'অক্ষর পড়তে, সালাম দিতে ও নিজের পরিচয় দিতে পারবেন।',
        'en': 'Read letters, greet people and introduce yourself.',
      },
      'lessons': [
        {
          'id': 'de-a1-u01-l01',
          'kind': 'letters',
          'title': {'bn': 'বর্ণমালা ১: A থেকে M', 'en': 'Alphabet 1: A to M'},
          'items': 13,
          'state': 'done',
          'checked': 13,
        },
        {
          'id': 'de-a1-u01-l02',
          'kind': 'letters',
          'title': {'bn': 'বর্ণমালা ২: N থেকে Z, ä ö ü ß', 'en': 'Alphabet 2: N to Z, ä ö ü ß'},
          'items': 17,
          'state': 'done',
          'checked': 17,
        },
        {
          'id': 'de-a1-u01-l04',
          'kind': 'vocab',
          'title': {'bn': 'শব্দ: সালাম ও বিদায়', 'en': 'Words: greetings and goodbyes'},
          'items': 12,
          'state': 'started',
          'checked': 5,
        },
        {
          'id': 'de-a1-u01-l08',
          'kind': 'grammar',
          'title': {'bn': 'ব্যাকরণ: sein, heißen, du আর Sie', 'en': 'Grammar: sein, heißen, du and Sie'},
          'items': 6,
          'state': 'locked',
          'checked': 0,
        },
        {
          'id': 'de-a1-u01-l12',
          'kind': 'speaking',
          'title': {'bn': 'বলা: নিজের পরিচয় দিন', 'en': 'Speaking: introduce yourself'},
          'items': 2,
          'state': 'locked',
          'checked': 0,
        },
      ],
      'test': {
        'best_pct': 0,
        'passed': false,
        'attempts': 0,
        'first_pct': null,
        'state': 'locked',
        'questions': 12,
        'pass_pct': 60,
      },
    },
    {
      'id': 'de-a1-u02',
      'unit': 2,
      'title': {'bn': 'সংখ্যা, বয়স, ফোন, ঠিকানা', 'en': 'Numbers, age, phone, address'},
      'can_do': {'bn': 'সংখ্যা, বয়স ও ঠিকানা বলতে পারবেন।', 'en': 'Say numbers, your age and your address.'},
      'lessons': [
        {
          'id': 'de-a1-u02-l01',
          'kind': 'vocab',
          'title': {'bn': 'শব্দ: সংখ্যা ০–১০০', 'en': 'Words: numbers 0–100'},
          'items': 12,
          'state': 'locked',
          'checked': 0,
        },
      ],
      'test': {
        'best_pct': 0,
        'passed': false,
        'attempts': 0,
        'first_pct': null,
        'state': 'locked',
        'questions': 14,
        'pass_pct': 60,
      },
    },
  ],
  'exams': [
    {
      'id': 'de-a1-exam-1',
      'title': {'bn': 'জার্মান A1 প্র্যাকটিস পরীক্ষা ১', 'en': 'German A1 practice exam 1'},
      'state': 'locked',
    },
  ],
  'counts': {'units': 12, 'lessons': 111, 'items': 760},
  'levels': [
    {'id': 'A1', 'live': true, 'premium': false, 'locked': false},
    {'id': 'A2', 'live': true, 'premium': true, 'locked': true},
    for (final l in ['B1', 'B2', 'C1', 'C2']) {'id': l, 'live': false, 'premium': true, 'locked': true},
  ],
  'summary': fakeLpTeachSummary(),
  'gates': {'premium': true, 'free_lessons_left_today': null},
  'audio': {
    'licence_en': "Spoken by the phone's own text-to-speech voice for German. No recorded or cloned human voice.",
    'licence_bn': 'ফোনের নিজের জার্মান টেক্সট-টু-স্পিচ কণ্ঠে বলা। কোনো মানুষের রেকর্ড করা বা নকল করা কণ্ঠ নয়।',
  },
  'stt_locale': 'de-DE',
  'tts_locale': 'de-DE',
  'practice_label': {
    'en': 'Practice score by Assisto — not an official exam result or certificate.',
    'bn': 'Assisto-র অনুশীলনের স্কোর — অফিসিয়াল পরীক্ষার ফল বা সার্টিফিকেট নয়।',
  },
};

Map<String, dynamic> fakeLpTeachLesson(String id) {
  // mockup 85: an IELTS-style preparation writing task (course "iel") with its AI feedback link
  if (id.startsWith('iel-')) {
    return {
      'unit': {
        'id': 'iel-p1-u07',
        'title': {'bn': 'রাইটিং টাস্ক ২: মতামতের রচনা', 'en': 'Writing Task 2: the opinion essay'},
      },
      'level': 'P1',
      'tts_locale': 'en-GB',
      'stt_locale': 'en-IN',
      'script_kind': 'latin',
      'progress': _progress(),
      'id': id,
      'kind': 'writing',
      'title': {'bn': 'লেখা: একটা টাস্ক ২ রচনা (প্রায় ২৫০ শব্দ)', 'en': 'Writing: a Task 2 essay (about 250 words)'},
      'task': {
        'bn': 'প্রশ্ন (Assisto-র লেখা): তরুণদের কি সামাজিক মাধ্যমে কম আর খেলাধুলা ও পরিবারের সাথে বেশি সময় কাটানো উচিত? প্রায় ২৫০ শব্দের রচনা লিখুন: ভূমিকা, দুটো মূল অনুচ্ছেদ, উপসংহার।',
        'en': "Question (written by Assisto): 'Some people think that young people should spend less time on social media and more time on sport and family. To what extent do you agree?' Write about 250 words.",
      },
      'min_words': 250,
      'checks': const [
        {'bn': 'নিজের অবস্থান', 'en': 'Your position'},
        {'bn': 'প্রথম মূল ভাব', 'en': 'A first main idea'},
        {'bn': 'বিপরীত মত', 'en': 'A contrast'},
        {'bn': 'উদাহরণ', 'en': 'An example'},
        {'bn': 'উপসংহার', 'en': 'A conclusion'},
      ],
      'model': {
        'target': 'Nowadays many teenagers spend several hours a day on their phones. I strongly agree that they should use social media less.',
        'bn': 'আজকাল অনেক কিশোর-কিশোরী দিনে কয়েক ঘণ্টা ফোনে কাটায়। আমি দৃঢ়ভাবে একমত যে তাদের সামাজিক মাধ্যম কম ব্যবহার করা উচিত।',
        'en': 'A model opening that agrees with the statement.',
      },
      'ai_feedback': const {'kind': 'writing', 'task': 't2', 'credits': 3},
      'affiliation_note': const {
        'bn': 'Assisto-র নিজের তৈরি অনুশীলন; IELTS-এর মালিক প্রতিষ্ঠানের সাথে সম্পর্কিত নয়।',
        'en': "Assisto's own practice; not affiliated with the IELTS test owners.",
      },
      'items': const [],
      'exercises': const [],
    };
  }
  if (id.startsWith('en-')) {
    return {
      'unit': {
        'id': 'en-a1-u01',
        'title': {'bn': 'হ্যালো! ইংরেজি ধ্বনি, সম্ভাষণ ও পরিচয়', 'en': 'Hello! English sounds, greetings and introductions'},
      },
      'level': 'A1',
      'tts_locale': 'en-GB',
      'stt_locale': 'en-IN',
      'script_kind': 'latin',
      'progress': _progress(),
      'id': id,
      'kind': 'vocab',
      'title': {'bn': 'শব্দ: সম্ভাষণ ও ভদ্রতা', 'en': 'Words: greetings and polite words'},
      'items': _enItems,
      'exercises': const [],
    };
  }
  final base = {
    'unit': {
      'id': 'de-a1-u01',
      'title': {'bn': 'হ্যালো!', 'en': 'Hello!'},
    },
    'level': 'A1',
    'tts_locale': 'de-DE',
    'stt_locale': 'de-DE',
    'script_kind': 'latin',
    'progress': _progress(),
  };
  if (id == 'de-a1-u01-l08') {
    return {
      ...base,
      'id': id,
      'kind': 'grammar',
      'title': {'bn': 'ব্যাকরণ: sein, heißen', 'en': 'Grammar: sein, heißen'},
      'explain': {
        'bn': '১) জার্মানে ক্রিয়ার শেষ অংশ কর্তা অনুযায়ী বদলায়: ich heiß-e, du heiß-t।\n২) sein অনিয়মিত: ich bin, du bist, er ist।',
        'en': '1) German verb endings change with the subject: ich heiß-e, du heiß-t.\n2) sein is irregular: ich bin, du bist, er ist.',
      },
      'table': [
        ['ich', 'bin', 'heiße'],
        ['du', 'bist', 'heißt'],
      ],
      'items': [_items[0]],
      'exercises': [
        {
          'id': 'de-a1-u01-g-x1',
          'type': 'gap',
          'skill': 'grammar',
          'prompt': {'bn': 'সঠিক রূপ লিখুন।', 'en': 'Write the correct form.'},
          'target': 'Ich ___ Rafi.',
        },
      ],
    };
  }
  if (id == 'de-a1-u01-l12') {
    return {
      ...base,
      'id': id,
      'kind': 'writing',
      'title': {'bn': 'লেখা: নিজের পরিচয়', 'en': 'Writing: introduce yourself'},
      'task': {'bn': 'নিজের নাম আর দেশ লিখুন।', 'en': 'Write your name and country.'},
      'min_words': 5,
      'checks': [
        {'bn': 'নাম বলেছেন', 'en': 'You said your name'},
        {'bn': 'দেশ বলেছেন', 'en': 'You said your country'},
      ],
      'model': _x(
        'Ich heiße Rafi. Ich komme aus Bangladesch.',
        'আমার নাম রাফি। আমি বাংলাদেশ থেকে এসেছি।',
        'My name is Rafi. I come from Bangladesh.',
      ),
      'items': [_items[1]],
      'exercises': const [],
    };
  }
  return {
    ...base,
    'id': id,
    'kind': 'vocab',
    'title': {'bn': 'শব্দ: সালাম ও বিদায়', 'en': 'Words: greetings and goodbyes'},
    'items': _items,
    'exercises': const [],
  };
}

final _test = {
  'attempt': 41,
  'minutes': 30,
  'expires_at': '2026-12-24T18:30:00+06:00',
  'pass_pct': 60,
  'questions': [
    {
      'id': 'q1',
      'type': 'mcq',
      'skill': 'vocab',
      'prompt': {'bn': "'Guten Abend!' মানে কী?", 'en': "What does 'Guten Abend!' mean?"},
      'options': ['Good morning!', 'Good evening!', 'Good night!'],
    },
    {
      'id': 'q2',
      'type': 'listen_mcq',
      'skill': 'listening',
      'prompt': {'bn': 'শুনুন: নাম কী?', 'en': 'Listen: what is the name?'},
      'tts': 'Ich heiße Farzana Akter.',
      'options': ['Farzana Akter', 'Nusrat Akter'],
    },
    {
      'id': 'q3',
      'type': 'tf',
      'skill': 'reading',
      'prompt': {'bn': 'জনাব ভেবার কোলনে থাকেন।', 'en': 'Mr Weber lives in Cologne.'},
    },
    {
      'id': 'q4',
      'type': 'gap',
      'skill': 'grammar',
      'prompt': {'bn': 'শূন্যস্থান পূরণ করুন।', 'en': 'Fill the gap.'},
      'target': 'Du ___ Anna.',
    },
    {
      'id': 'q5',
      'type': 'order',
      'skill': 'writing',
      'prompt': {'bn': 'শব্দ সাজান।', 'en': 'Put the words in order.'},
      'tokens': ['Berlin.', 'wohne', 'Ich', 'in'],
    },
  ],
  'practice_label': {
    'en': 'Practice score by Assisto — not an official exam result or certificate.',
    'bn': 'অনুশীলনের স্কোর।',
  },
};

Map<String, dynamic> fakeLpTeachExam({bool open = true, bool done = false}) => {
  'id': 'de-a1-exam-1',
  'level': 'A1',
  'title': {'bn': 'জার্মান A1 প্র্যাকটিস পরীক্ষা ১', 'en': 'German A1 practice exam 1'},
  'label': {
    'bn': 'প্র্যাকটিস পরীক্ষা — Assisto-র নিজের লেখা, অফিসিয়াল পরীক্ষা বা সার্টিফিকেট নয়',
    'en': 'Practice exam — written by Assisto, not an official exam or certificate',
  },
  'open': open,
  'modules': [
    {
      'id': 'hoeren',
      'skill': 'listening',
      'title': {'bn': 'শোনা', 'en': 'Listening'},
      'minutes': 20,
      'parts': 3,
      'questions': 15,
      'best_pct': done ? 80 : null,
      'done': done,
    },
    {
      'id': 'lesen',
      'skill': 'reading',
      'title': {'bn': 'পড়া', 'en': 'Reading'},
      'minutes': 25,
      'parts': 3,
      'questions': 15,
      'best_pct': done ? 73 : null,
      'done': done,
    },
    {
      'id': 'schreiben',
      'skill': 'writing',
      'title': {'bn': 'লেখা', 'en': 'Writing'},
      'minutes': 20,
      'parts': 2,
      'questions': 6,
      'best_pct': null,
      'done': false,
    },
    {
      'id': 'sprechen',
      'skill': 'speaking',
      'title': {'bn': 'বলা', 'en': 'Speaking'},
      'minutes': 15,
      'parts': 3,
      'questions': 3,
      'best_pct': null,
      'done': false,
    },
  ],
  'total_pct': null,
  'pass_pct': 60,
  'passed': false,
  'free_modules_left_week': null,
  'premium': true,
  'practice_label': {
    'en': 'Practice score by Assisto — not an official exam result or certificate.',
    'bn': 'Assisto-র অনুশীলনের স্কোর — অফিসিয়াল পরীক্ষার ফল বা সার্টিফিকেট নয়।',
  },
};

final fakeLpTeachExamRun = {
  'attempt': 77,
  'module': 'lesen',
  'skill': 'reading',
  'minutes': 25,
  'expires_at': '2026-12-24T18:45:00+06:00',
  'label': {'bn': 'প্র্যাকটিস পরীক্ষা — অফিসিয়াল নয়', 'en': 'Practice exam — not official'},
  'parts': [
    {
      'id': 'l1',
      'instructions': {'bn': 'লেখাটি পড়ুন। ঠিক না ভুল?', 'en': 'Read the text. True or false?'},
      'text': {'target': 'Liebe Laura, ich komme am Samstag um zehn Uhr. Bis bald, Mina'},
      'questions': [
        {
          'id': 'l1-1',
          'type': 'tf',
          'skill': 'reading',
          'prompt': {'bn': 'মিনা শনিবারে আসে।', 'en': 'Mina comes on Saturday.'},
        },
        {
          'id': 'l1-2',
          'type': 'mcq',
          'skill': 'reading',
          'prompt': {'bn': 'মিনা কখন আসে?', 'en': 'When does Mina come?'},
          'options': ['um neun Uhr', 'um zehn Uhr', 'um elf Uhr'],
        },
      ],
    },
    {
      'id': 's2',
      'instructions': {'bn': 'ছোট মেসেজ লিখুন।', 'en': 'Write a short message.'},
      'task': {
        'bn': 'শিক্ষককে লিখুন: আপনি অসুস্থ, আজ আসবেন না।',
        'en': 'Write to your teacher: you are ill and cannot come today.',
      },
      'checks': [
        {'bn': 'সম্বোধন', 'en': 'Greeting'},
        {'bn': 'কারণ', 'en': 'Reason'},
      ],
      'questions': const [],
    },
  ],
  'practice_label': {
    'en': 'Practice score by Assisto — not an official exam result or certificate.',
    'bn': 'অনুশীলনের স্কোর।',
  },
};

Map<String, dynamic>? fakeLpTeachGet(String path, {bool bn = false}) {
  final p = path.startsWith('/') ? path.substring(1) : path;
  if (!p.startsWith('lp/teach/')) return null;
  if (p == 'lp/teach/catalog') {
    return {
      'courses': [
        {
          'lang': 'de',
          'name': {'bn': 'জার্মান', 'en': 'German'},
          'scale': 'CEFR',
          'script': 'latin',
          'levels': [
            {'id': 'A1', 'units': 12, 'lessons': 111, 'items': 760},
          ],
        },
      ],
    };
  }
  if (p.startsWith('lp/teach/path/')) return fakeLpTeachPath(bn: bn);
  if (p.startsWith('lp/teach/lesson/')) return fakeLpTeachLesson(p.split('/').last);
  if (p.startsWith('lp/teach/summary/')) return fakeLpTeachSummary();
  if (p.startsWith('lp/teach/review/')) return {'items': _items, 'due': 2, 'summary': fakeLpTeachSummary()};
  if (p.startsWith('lp/teach/exam/')) return fakeLpTeachExam();
  if (p.startsWith('lp/teach/mistakes/')) {
    return {
      'items': [
        {
          ..._items[1],
          'wrong': 'die Sprach',
          'wrong_mode': 'write',
          'at': '2026-12-24T10:00:00+06:00',
          'fixes': 1,
          'fixes_needed': 3,
        },
      ],
      'count': 1,
    };
  }
  return {'ok': true};
}

Map<String, dynamic>? fakeLpTeachPost(String path, Map<String, dynamic> body) {
  final p = path.startsWith('/') ? path.substring(1) : path;
  if (!p.startsWith('lp/teach/')) return null;
  lpTeachPosts.add({'path': p, ...body});
  if (p == 'lp/teach/card') {
    final id = '${body['item_id']}';
    final item = _items.firstWhere((i) => i['id'] == id, orElse: () => _items.first);
    final c = _cards.putIfAbsent(id, () => {});
    final mode = body['mode'];
    final value = body['value'];
    final out = <String, dynamic>{'item_id': id, 'mode': mode};
    if (mode == 'check') {
      final ok = value == _right[id];
      c['check'] = (c['check'] ?? false) || ok;
      out.addAll({'ok': ok, 'right': _right[id]});
    } else if (mode == 'write') {
      final ok = '$value'.trim() == item['write'];
      final low = '$value'.trim().toLowerCase() == '${item['write']}'.toLowerCase();
      c['write'] = (c['write'] ?? false) || ok || low;
      out.addAll({'ok': ok || low, 'exact': ok, 'almost': false, 'tip': ok ? '' : (low ? 'capital' : 'different')});
    } else if (mode == 'speak') {
      if (value == 'unavailable') {
        c['speak_na'] = true;
        out.addAll({'ok': false, 'unavailable': true, 'pct': null});
      } else {
        final ok = '$value'.toLowerCase().replaceAll('!', '') == '${item['say']}'.toLowerCase().replaceAll('!', '');
        c['speak'] = (c['speak'] ?? false) || ok;
        out.addAll({
          'ok': ok,
          'pct': ok ? 100 : 40,
          'words': [
            for (final w in '${item['say']}'.split(' ')) {'w': w.toLowerCase().replaceAll('!', ''), 'ok': ok},
          ],
          'tip': ok ? null : {'bn': 'জার্মান w = বাংলা \'ভ\'।', 'en': 'German w sounds like English v.', 'id': 'w'},
        });
      }
    } else {
      out['ok'] = true;
    }
    final pr = _progress();
    final cc = _cards[id] ?? {};
    out['card_passed'] = cc['check'] == true && cc['write'] == true && (cc['speak'] == true || cc['speak_na'] == true);
    out['lesson'] = pr;
    return out;
  }
  if (p == 'lp/teach/exercise') {
    final ok = '${body['answer']}'.trim().toLowerCase() == 'bin';
    return {
      'ok': ok,
      'right': 'bin',
      'explain': {'bn': 'ich-এর সাথে bin।', 'en': 'With ich: bin.'},
      'lesson': _progress(),
    };
  }
  if (p == 'lp/teach/task') {
    final t = '${body['text']}'.toLowerCase();
    final hits = [t.contains('ich heiße') || t.contains('ich bin'), t.contains('ich komme aus')];
    final words = t.split(RegExp(r'\s+')).where((w) => w.isNotEmpty).length;
    return {
      'hits': hits,
      'words': words,
      'min_words': 5,
      'share': hits.where((h) => h).length / 2,
      'passed': hits.every((h) => h) && words >= 5,
      'checks': [
        {'bn': 'নাম বলেছেন', 'en': 'You said your name', 'ok': hits[0]},
        {'bn': 'দেশ বলেছেন', 'en': 'You said your country', 'ok': hits[1]},
      ],
      'model': _x(
        'Ich heiße Rafi. Ich komme aus Bangladesch.',
        'আমার নাম রাফি। আমি বাংলাদেশ থেকে এসেছি।',
        'My name is Rafi. I come from Bangladesh.',
      ),
      'lesson': {..._progress(), 'task_passed': hits.every((h) => h) && words >= 5},
    };
  }
  if (p.endsWith('/start') && p.startsWith('lp/teach/test/')) return _test;
  if (p.endsWith('/submit') && p.startsWith('lp/teach/test/')) {
    final a = (body['answers'] as Map?) ?? {};
    final key = {'q1': 1, 'q2': 0, 'q3': true, 'q4': 'bist'};
    final items = <Map<String, dynamic>>[];
    var right = 0;
    for (final q in (_test['questions'] as List)) {
      final id = '${(q as Map)['id']}';
      final ok = id == 'q5' ? (a[id] is List && (a[id] as List).join(' ') == 'Ich wohne in Berlin.') : a[id] == key[id];
      if (ok) right++;
      items.add({
        'id': id,
        'ok': ok,
        'your': a[id],
        'right': id == 'q5' ? 'Ich wohne in Berlin.' : '${key[id]}',
        'explain': {'bn': 'ব্যাখ্যা', 'en': 'Explanation'},
      });
    }
    final pct = (100 * right / 5).round();
    return {
      'attempt': 41,
      'score': right,
      'total': 5,
      'pct': pct,
      'passed': pct >= 60,
      'counted': true,
      'too_fast': false,
      'late': false,
      'pass_pct': 60,
      'items': items,
      'practice_label': _test['practice_label'],
    };
  }
  if (p.startsWith('lp/teach/exam/') && p.endsWith('/start')) return fakeLpTeachExamRun;
  if (p.startsWith('lp/teach/exam-attempt/')) {
    final a = (body['answers'] as Map?) ?? {};
    final r1 = a['l1-1'] == true, r2 = a['l1-2'] == 1;
    final txt = '${a['s2'] ?? ''}'.toLowerCase();
    final h = [txt.contains('liebe') || txt.contains('hallo'), txt.contains('krank')];
    final pts = txt.isEmpty ? 0.0 : 5 * (0.8 * h.where((x) => x).length / 2 + 0.2);
    final score = (r1 ? 1 : 0) + (r2 ? 1 : 0) + pts;
    return {
      'attempt': 77,
      'score': score,
      'total': 7,
      'pct': (100 * score / 7).round(),
      'passed': score / 7 >= 0.6,
      'counted': true,
      'too_fast': false,
      'late': false,
      'pass_pct': 60,
      'items': [
        {
          'id': 'l1-1',
          'ok': r1,
          'right': 'true',
          'explain': {'bn': 'Samstag = শনিবার।', 'en': 'Samstag = Saturday.'},
        },
        {
          'id': 'l1-2',
          'ok': r2,
          'right': 'um zehn Uhr',
          'explain': {'bn': 'um zehn Uhr = দশটায়।', 'en': 'um zehn Uhr = at ten.'},
        },
        {
          'id': 's2',
          'ok': h.every((x) => x),
          'points': pts,
          'max': 5,
          'words': txt.split(' ').length,
          'estimate': true,
          'checks': [
            {'bn': 'সম্বোধন', 'en': 'Greeting', 'ok': h[0]},
            {'bn': 'কারণ', 'en': 'Reason', 'ok': h[1]},
          ],
          'model': {
            'target': 'Liebe Frau Weber, ich bin krank und komme heute nicht. Viele Grüße, Rafi',
            'bn': 'প্রিয় মিসেস ভেবার, আমি অসুস্থ, আজ আসব না। শুভেচ্ছা, রাফি',
            'en': 'Dear Ms Weber, I am ill and will not come today. Best wishes, Rafi',
          },
        },
      ],
      'practice_label': fakeLpTeachExamRun['practice_label'],
    };
  }
  if (p.startsWith('lp/teach/goal/')) return {...fakeLpTeachSummary(), 'goal': body['goal']};
  return {'ok': true};
}
