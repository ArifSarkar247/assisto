// quranshikhi: fake Quran Shikhi course server (lang "qur") for widget tests
// and the gallery. Mirrors backend/core/lp_teach.py + lp_course_quran.py
// answers. Card text is copied from the generated course
// (backend/core/data/courses/qur) — the Arabic is the Tanzil text verbatim.

final qsPosts = <Map<String, dynamic>>[];

const _letterCheckPrompt = {'bn': 'এটি কী?', 'en': 'What is this?'};
const _pronPrompt = {
  'bn': 'কীভাবে পড়বেন? সঠিক বাংলা উচ্চারণ বাছুন।',
  'en': 'How is it read? Pick the right Bangla reading.',
};

final qsItems = <String, Map<String, dynamic>>{
  'qur-q1-u01-ba': {
    'id': 'qur-q1-u01-ba',
    'type': 'letter',
    'pos': 'letter',
    'target': 'ب',
    'pron_bn': 'বা',
    'bn': 'হরফ বা — মাখরাজ: দুই ঠোঁট',
    'en': 'Letter Ba — makhraj: the lips',
    'example': {
      'target': 'رَبِّ',
      'pron_bn': 'রব্‌',
      'quran': {
        's': 1,
        'a': 2,
        'w': [2, 2],
      },
    },
    'note': {
      'bn': 'মাখরাজ: দুই ঠোঁট। দুই ঠোঁটের ভেজা অংশ একসাথে চেপে ছেড়ে দিন — বাংলা "ব"-এর মতো, কিন্তু পরিষ্কার।',
      'en': 'Makhraj: the lips. Press the wet inner parts of both lips together and release, like a clear "b".',
    },
    'say': 'باء',
    'write': 'ب',
    'check': [
      {'bn': 'লাম-আলিফ — একসাথে বিশেষ রূপ', 'en': 'Lam-alif — a special joined shape'},
      {'bn': 'ظ-এর উপরে একটি নুকতা', 'en': 'ظ has one dot above'},
      {'bn': 'হরফ বা — মাখরাজ: দুই ঠোঁট', 'en': 'Letter Ba — makhraj: the lips'},
      {'bn': 'ইয়া — শব্দের শুরুতে', 'en': 'Ya — at the start of a word'},
    ],
    'forms': {'isolated': 'ب', 'final': 'ـب', 'initial': 'بـ', 'medial': 'ـبـ'},
    'audio': {'kind': 'none'},
    'write_mode': 'trace',
    'check_kind': 'letter',
    'check_prompt': _letterCheckPrompt,
    'pron_review': 'under_review',
    'review': 'auto',
    'state': 'ok',
  },
  'qur-q4-u01-s1a1': {
    'id': 'qur-q4-u01-s1a1',
    'type': 'ayah',
    'pos': 'q',
    'target': 'بِسْمِ ٱللَّهِ ٱلرَّحْمَـٰنِ ٱلرَّحِيمِ',
    'pron_bn': 'বিস্‌মিল্লা-হির্‌ রহ্‌মা-নির্‌ রাহী--ম্‌',
    'say': 'بِسْمِ ٱللَّهِ ٱلرَّحْمَـٰنِ ٱلرَّحِيمِ',
    'write': 'بِسْمِ ٱللَّهِ ٱلرَّحْمَـٰنِ ٱلرَّحِيمِ',
    'check': [
      {'bn': 'মিং শার্‌রিল্‌ ওয়াস্‌ওয়া-সিল্‌ খঁন্না--স্‌', 'en': 'মিং শার্‌রিল্‌ ওয়াস্‌ওয়া-সিল্‌ খঁন্না--স্‌'},
      {'bn': 'বিস্‌মিল্লা-হির্‌ রহ্‌মা-নির্‌ রাহী--ম্‌', 'en': 'বিস্‌মিল্লা-হির্‌ রহ্‌মা-নির্‌ রাহী--ম্‌'},
      {'bn': 'ওয়াওয়াজাদাকা ‘আ--’ইলাং ফা’আগ্‌না-', 'en': 'ওয়াওয়াজাদাকা ‘আ--’ইলাং ফা’আগ্‌না-'},
      {'bn': 'ওয়াক্বা-লাল্‌ ইংসা-নু মা- লাহা-', 'en': 'ওয়াক্বা-লাল্‌ ইংসা-নু মা- লাহা-'},
    ],
    'quran': {'s': 1, 'a': 1},
    'audio': {'kind': 'qf_ayah', 's': 1, 'a': 1},
    'write_mode': 'tiles',
    'check_kind': 'pron',
    'check_prompt': _pronPrompt,
    'pron_review': 'under_review',
    'tiles': ['بِسْمِ', 'ٱلرَّحْمَـٰنِ', 'ٱللَّهِ', 'ٱلرَّحِيمِ'],
    'review': 'auto',
    'state': 'ok',
  },
  'qur-q3-u01-iqlab1': {
    'id': 'qur-q3-u01-iqlab1',
    'type': 'word',
    'pos': 'q',
    'target': 'ذَنۢبٍ',
    'pron_bn': 'যাঁম্‌ব্‌',
    'bn': 'ইকলাব — ب-এর আগে নূন হয় মীম',
    'en': 'Iqlab — before ب the nun becomes mim',
    'say': 'ذَنۢبٍ',
    'write': 'ذَنۢبٍ',
    'check': [
      {'bn': 'ইকলাব — ب-এর আগে নূন হয় মীম', 'en': 'Iqlab — before ب the nun becomes mim'},
      {'bn': 'চাঁদের হরফ — ل পড়া হয়', 'en': 'Moon letter — the ل is read'},
      {'bn': 'বড় কলকলা — থামার সময় জোরালো ধাক্কা', 'en': 'Strong qalqalah — a stronger bounce when stopping'},
      {
        'bn': 'মাদ্দে মুনফাসিল — পরের শব্দে হামযা, ৪–৫ মাত্রা',
        'en': 'Madd munfasil — hamza in the next word, 4-5 counts',
      },
    ],
    'quran': {
      's': 81,
      'a': 9,
      'w': [1, 1],
    },
    'rule': 'iqlab',
    'audio': {'kind': 'qf_ayah', 's': 81, 'a': 9},
    'write_mode': 'tiles',
    'check_kind': 'rule',
    'check_prompt': {'bn': 'এখানে কোন নিয়ম?', 'en': 'Which rule is here?'},
    'pron_review': 'under_review',
    'tiles': ['نۢ', 'بٍ', 'ذَ'],
    'review': 'auto',
    'state': 'ok',
  },
};
const _right = {'qur-q1-u01-ba': 2, 'qur-q4-u01-s1a1': 1, 'qur-q3-u01-iqlab1': 0};
const _order = {
  'qur-q4-u01-s1a1': ['بِسْمِ', 'ٱللَّهِ', 'ٱلرَّحْمَـٰنِ', 'ٱلرَّحِيمِ'],
  'qur-q3-u01-iqlab1': ['ذَ', 'نۢ', 'بٍ'],
};
const _lessonOf = {
  'qur-q1-u01-l01': ['qur-q1-u01-ba'],
  'qur-q4-u01-l01': ['qur-q4-u01-s1a1'],
  'qur-q3-u01-l04': ['qur-q3-u01-iqlab1'],
};

final Map<String, Map<String, bool>> _cards = {};

void fakeQsReset() {
  _cards.clear();
  qsPosts.clear();
}

const qsSpeakNote = {
  'bn': 'ফোনের আরবি ভয়েস-চেনা শুধু হরফ মেলায় — যবর/যের/পেশ, মাদ্দের দৈর্ঘ্য, গুন্নাহ, কলকলা বা মাখরাজের সূক্ষ্মতা বোঝে না। এই নম্বর অনুশীলনের মাপ, শিক্ষকের বিকল্প নয়।',
  'en': 'The phone\'s Arabic speech recognition matches LETTERS only — it cannot judge harakat, madd length, ghunnah, qalqalah or makhraj. The number is a practice measure, not a replacement for a teacher.',
};

Map<String, dynamic> _progress(String lessonId) {
  final ids = _lessonOf[lessonId] ?? const <String>[];
  final passed = ids.where((i) {
    final c = _cards[i] ?? {};
    return c['check'] == true && c['write'] == true && (c['speak'] == true || c['speak_na'] == true);
  }).length;
  return {
    'cards_passed': passed,
    'cards': ids.length,
    'speak_unchecked': ids.where((i) => _cards[i]?['speak_na'] == true).length,
    'exercises': 0,
    'exercises_answered': 0,
    'exercises_right': 0,
    'task_passed': null,
    'done': passed == ids.length && ids.isNotEmpty,
  };
}

Map<String, dynamic> fakeQsSummary() => {
  'goal': 20,
  'today': 7,
  'met_today': false,
  'streak': 4,
  'best_streak': 9,
  'week': [3, 20, 22, 0, 18, 25, 7],
  'due': 12,
  'mistakes': 3,
  'learned': 64,
};

const _levelNames = {
  'Q1': {'bn': 'কায়দা — হরফ, রূপ, মাখরাজ', 'en': 'Qaida — letters, shapes, makhraj'},
  'Q2': {'bn': 'হরকত ও পড়ার চিহ্ন', 'en': 'Harakat and reading marks'},
  'Q3': {'bn': 'তাজবীদ', 'en': 'Tajweed'},
  'Q4': {'bn': 'ছোট সূরা ও পূর্ণ তিলাওয়াত', 'en': 'Short surahs and full recitation'},
};

Map<String, dynamic> fakeQsPath() => {
  'lang': 'qur',
  'level': 'Q1',
  'course': {
    'name': {'bn': 'কুরআন শিখি', 'en': 'Quran Shikhi'},
    'scale': 'QURAN',
    'script': 'arabic',
    'level_names': _levelNames,
  },
  'units': [
    {
      'id': 'qur-q1-u01',
      'unit': 1,
      'title': {'bn': 'হরফ \u2068ا\u2069–\u2068خ\u2069', 'en': 'Letters \u2068ا\u2069–\u2068خ\u2069'},
      'can_do': {
        'bn': '\u2068ا\u2069 থেকে \u2068خ\u2069 পর্যন্ত হরফ চিনতে, নাম বলতে, আঁকতে ও মাখরাজ বলতে পারি।',
        'en': 'I can recognise, name, trace and place (makhraj) the letters \u2068ا\u2069 to \u2068خ\u2069.',
      },
      'lessons': [
        {
          'id': 'qur-q1-u01-l01',
          'kind': 'letters',
          'title': {'bn': 'হরফ \u2068ا\u2069 থেকে \u2068خ\u2069', 'en': 'Letters \u2068ا\u2069 to \u2068خ\u2069'},
          'items': 7,
          'state': 'done',
          'checked': 7,
        },
        {
          'id': 'qur-q1-u01-l02',
          'kind': 'letters',
          'title': {'bn': 'হরফের রূপ — শুরু, মাঝে, শেষে', 'en': 'Letter shapes — start, middle, end'},
          'items': 16,
          'state': 'started',
          'checked': 5,
        },
        {
          'id': 'qur-q1-u01-l03',
          'kind': 'grammar',
          'title': {'bn': 'মাখরাজ — কোথা থেকে আওয়াজ', 'en': 'Makhraj — where each sound comes from'},
          'items': 7,
          'state': 'locked',
          'checked': 0,
        },
        {
          'id': 'qur-q1-u01-l04',
          'kind': 'speaking',
          'title': {'bn': 'বলা: হরফের নাম ক্রমে', 'en': 'Speaking: the letter names in order'},
          'items': 3,
          'state': 'locked',
          'checked': 0,
        },
      ],
      'test': {
        'state': 'locked',
        'best_pct': 0,
        'first_pct': null,
        'attempts': 0,
        'passed': false,
        'questions': 12,
        'pass_pct': 70,
      },
    },
  ],
  'exams': [
    {
      'id': 'qur-q1-exam-1',
      'title': {'bn': 'কুরআন শিখি — কায়দা অনুশীলন যাচাই', 'en': 'Quran Shikhi — Qaida practice check'},
      'state': 'locked',
    },
  ],
  'counts': {'units': 5, 'lessons': 20, 'items': 168},
  'summary': fakeQsSummary(),
  'gates': {'premium': false, 'free_lessons_left_today': null, 'free_course': true},
  'audio': {
    'licence_bn': 'কুরআনের শব্দ ও আয়াত: Quran Foundation-এর প্রতি-আয়াত তিলাওয়াত; হরফ ও অক্ষর: এখনো অডিও নেই।',
    'licence_en':
        'Quran words and ayat: the Quran Foundation per-ayah recitation; letters and syllables: no audio yet.',
  },
  'practice_label': {
    'bn': 'Assisto-র অনুশীলন কোর্স — কোনো সনদ বা ইজাযাহ নয়, যোগ্য শিক্ষকের বিকল্পও নয়।',
    'en': 'Practice course by Assisto — not a certificate or ijazah, and not a replacement for a qualified teacher.',
  },
};

Map<String, dynamic> fakeQsLesson(String id) {
  final ids = _lessonOf[id] ?? const ['qur-q1-u01-ba'];
  final kind = id == 'qur-q4-u01-l01' ? 'ayat' : (id == 'qur-q3-u01-l04' ? 'grammar' : 'letters');
  return {
    'id': id,
    'kind': kind,
    'title': {'bn': 'পাঠ', 'en': 'Lesson'},
    if (kind == 'letters')
      'intro': {
        'bn': 'প্রতিটি হরফ বড় করে দেখুন, নাম ও মাখরাজ পড়ুন, আঙুল দিয়ে হরফটা আঁকুন আর নাম জোরে বলুন।',
        'en': 'Look at each letter, read its name and makhraj, trace it with your finger and say its name aloud.',
      },
    if (kind == 'grammar')
      'explain': {
        'bn': 'ن সাকিন বা তানবীনের পরে ب এলে ن-কে "ম" পড়ুন, ঠোঁট আলতো বন্ধ রেখে দুই মাত্রা গুন্নাহ।',
        'en': 'Before ب the ن is read as "m" with lightly closed lips and a two-count ghunnah.',
      },
    'items': [for (final i in ids) qsItems[i]],
    'exercises': const [],
    'unit': {
      'id': 'qur-q1-u01',
      'title': {'bn': 'হরফ', 'en': 'Letters'},
    },
    'level': 'Q1',
    'progress': _progress(id),
    'stt_locale': 'ar-SA',
    'tts_locale': 'ar-SA',
    'script_kind': 'arabic',
    'rtl': true,
    'speak_note': qsSpeakNote,
    'pron_review': {'bn': 'যাচাই চলছে', 'en': 'Under review'},
    'trace_pass': 70,
  };
}

bool _isQs(String p) =>
    p.startsWith('lp/teach/') &&
    (p.contains('/qur') || p.contains('qur-') || p == 'lp/teach/card' || p == 'lp/teach/catalog');

Map<String, dynamic>? fakeQsGet(String path) {
  final p = path.startsWith('/') ? path.substring(1) : path;
  if (!p.startsWith('lp/teach/') || !(p.contains('/qur') || p.contains('qur-'))) return null;
  if (p.startsWith('lp/teach/path/')) return fakeQsPath();
  if (p.startsWith('lp/teach/lesson/')) return fakeQsLesson(p.split('/').last);
  if (p.startsWith('lp/teach/summary/')) return fakeQsSummary();
  if (p.startsWith('lp/teach/review/')) {
    return {
      'items': [qsItems['qur-q1-u01-ba'], qsItems['qur-q3-u01-iqlab1']],
      'due': 2,
      'summary': fakeQsSummary(),
    };
  }
  if (p.startsWith('lp/teach/mistakes/')) {
    return {
      'items': [
        {
          ...qsItems['qur-q3-u01-iqlab1']!,
          'wrong': 'دنب',
          'wrong_mode': 'speak',
          'at': '2026-12-24T10:00:00+06:00',
          'fixes': 1,
          'fixes_needed': 3,
        },
        {
          ...qsItems['qur-q1-u01-ba']!,
          'wrong': '',
          'wrong_mode': 'check',
          'at': '2026-12-24T09:00:00+06:00',
          'fixes': 0,
          'fixes_needed': 3,
        },
      ],
      'count': 2,
    };
  }
  return {'ok': true};
}

/// Catalog with BOTH courses (German + Quran Shikhi) — used when a test opts in.
Map<String, dynamic> fakeQsCatalog() => {
  'courses': [
    {
      'lang': 'qur',
      'name': {'bn': 'কুরআন শিখি', 'en': 'Quran Shikhi'},
      'scale': 'QURAN',
      'script': 'arabic',
      'levels': [
        {'id': 'Q1', 'units': 5, 'lessons': 20, 'items': 168},
        {'id': 'Q2', 'units': 6, 'lessons': 32, 'items': 305},
        {'id': 'Q3', 'units': 6, 'lessons': 34, 'items': 152},
        {'id': 'Q4', 'units': 6, 'lessons': 29, 'items': 176},
      ],
    },
  ],
};

Map<String, dynamic>? fakeQsPost(String path, Map<String, dynamic> body) {
  final p = path.startsWith('/') ? path.substring(1) : path;
  if (!_isQs(p)) return null;
  if (p == 'lp/teach/card') {
    final id = '${body['item_id']}';
    if (!id.startsWith('qur-')) return null;
    qsPosts.add({'path': p, ...body});
    final item = qsItems[id]!;
    final c = _cards.putIfAbsent(id, () => {});
    final mode = body['mode'];
    final value = body['value'];
    final lesson = '${body['lesson_id']}';
    final out = <String, dynamic>{'item_id': id, 'mode': mode};
    if (mode == 'check') {
      final ok = value == _right[id];
      c['check'] = (c['check'] ?? false) || ok;
      out.addAll({'ok': ok, 'right': _right[id]});
      if (lesson == 'review') out.addAll({'box': ok ? 2 : 0, 'due': '2026-12-26'});
    } else if (mode == 'write') {
      bool ok;
      if (item['write_mode'] == 'trace') {
        final m = value is Map ? value : const {};
        ok = ((m['trace'] as num?) ?? 0) >= 70 && ((m['strokes'] as num?) ?? 0) >= 1;
        out['trace'] = m['trace'];
      } else {
        ok = value is List && value.join('|') == (_order[id] ?? const []).join('|');
      }
      c['write'] = (c['write'] ?? false) || ok;
      out.addAll({'ok': ok, 'exact': ok, 'almost': false, 'tip': ok ? '' : 'order'});
    } else if (mode == 'speak') {
      if (value == 'unavailable') {
        c['speak_na'] = true;
        out.addAll({'ok': false, 'unavailable': true, 'pct': null});
      } else {
        final ok = '$value' == '${item['say']}' || '$value' == 'باء';
        c['speak'] = (c['speak'] ?? false) || ok;
        out.addAll({
          'ok': ok,
          'pct': ok ? 100 : 33,
          'words': [
            for (final w in '${item['say']}'.split(' ')) {'w': w, 'ok': ok},
          ],
          'tip': ok
              ? null
              : {
                  'bn': 'বা: দুই ঠোঁটের ভেজা অংশ একসাথে চেপে ছেড়ে দিন — বাংলা "ব"-এর মতো, কিন্তু পরিষ্কার।',
                  'en': 'Ba: Press the wet inner parts of both lips together and release, like a clear "b".',
                  'id': 'ب',
                },
        });
      }
    } else {
      out['ok'] = true;
    }
    final passed = c['check'] == true && c['write'] == true && (c['speak'] == true || c['speak_na'] == true);
    out['card_passed'] = passed;
    out['lesson'] = _progress(lesson);
    return out;
  }
  if (p.startsWith('lp/teach/goal/qur')) {
    qsPosts.add({'path': p, ...body});
    return {...fakeQsSummary(), 'goal': body['goal']};
  }
  return null;
}
