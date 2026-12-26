// quranshikhi (24 Dec): Quran Shikhi on the teaching engine — one test per
// practice mode. Course path in Quran mode (level names, review / mistakes /
// goal, Quran wording, no daily limit), letter card (Arabic, pronunciation
// hidden until the learner tried, "under review", makhraj in Bangla AND
// English, shapes, an honest "no letter audio" line instead of a machine
// voice, tracing measured and sent to the server, recitation % + one Bangla
// tip, quick check, Next only after the server passed the card, no ad at the
// end), ayah card (QuranEnc meaning in both languages with the source,
// licensed recitation normal + 0.6x slow, build-the-ayah in the exact order),
// rule card, review, mistakes notebook, goal, entry, tracing score maths,
// Bangla + dark + 200 %. Fake server only; the Arabic is the Tanzil text
// copied from the generated course, and the only meaning text is the existing
// verbatim QuranEnc fixture (Al-Fatiha 1:1).
import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart' show RenderParagraph;
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:assisto/ads/ad_banner_slot.dart';
import 'package:assisto/ads/ad_rules.dart' show AdConfig;
import 'package:assisto/api.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/quran/quran_bilingual_api.dart' show QuranBilingualApi;
import 'package:assisto/screens/lp2/lp_ui.dart' show LpAdExit;
import 'package:assisto/screens/lp2/teach/quran/qs_bits.dart';
import 'package:assisto/screens/lp2/teach/quran/qs_entry.dart';
import 'package:assisto/screens/lp2/teach/quran/qs_review_screen.dart';
import 'package:assisto/screens/lp2/teach/quran/qs_trace.dart';
import 'package:assisto/screens/lp2/teach/teach_api.dart';
import 'package:assisto/screens/lp2/teach/teach_lesson_screen.dart';
import 'package:assisto/screens/lp2/teach/teach_path_screen.dart';
import 'package:assisto/state.dart';
import 'package:assisto/theme.dart';
import 'package:assisto/widgets/voice_input.dart';

import 'fake_api.dart';
import 'fake_quranshikhi.dart';

Widget _app(Widget child, ApiClient api, {String lang = 'en', bool dark = false, double scale = 1}) {
  final s = AppState();
  s.api = api;
  s.locale = Locale(lang);
  s.loading = false;
  return ChangeNotifierProvider<AppState>.value(
    value: s,
    child: MaterialApp(
      locale: Locale(lang),
      theme: dark ? AssistoTheme.dark : AssistoTheme.light,
      supportedLocales: AppLocalizations.supportedLocales,
      localizationsDelegates: const [
        AppLocalizations.delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      builder: (ctx, w) => MediaQuery(
        data: MediaQuery.of(ctx).copyWith(textScaler: TextScaler.linear(scale)),
        child: w!,
      ),
      home: child,
    ),
  );
}

/// A microphone that "hears" [_heard] (or nothing, like a phone without an
/// Arabic speech engine when [_works] is false). A NEW fake per screen —
/// every card owns (and disposes) its own microphone, as in the app.
String _heard = 'باء';
bool _works = true;

class _FakeVoice extends VoiceDictation {
  _FakeVoice() : super(mode: 'en', learnLocale: 'ar-SA');

  @override
  Future<void> start(
    BuildContext context,
    TextEditingController input, {
    Duration? pauseFor,
    bool quietNoMatch = false,
    bool explain = true,
  }) async {
    lastStartListened = _works;
    if (_works) input.text = _heard;
  }

  @override
  Future<void> stop() async {}
}

final _played = <String>[];
final _ascii = RegExp(r'[0-9]');

/// A vertical band in the middle of the measuring grid (cols 33-38, rows 10-62).
Future<List<bool>> _bandMask(String _) async {
  const n = kQsTraceGrid;
  return [for (var i = 0; i < n * n; i++) (i % n) >= 33 && (i % n) <= 38 && (i ~/ n) >= 10 && (i ~/ n) <= 62];
}

/// A straight stroke down the middle of the 280 px pad (= grid column 36).
List<Offset> get _midStroke => [for (var y = 40.0; y <= 240; y += 2) Offset(140, y)];

/// Bring [f] on screen: ensureVisible once it is built, else drag the list from
/// its left edge (never over the tracing pad, which takes finger drags).
Future<void> _show(WidgetTester t, Finder f) async {
  // down first, then back up (the target may be above the current position)
  for (var i = 0; i < 60; i++) {
    if (f.evaluate().isNotEmpty) {
      await t.ensureVisible(f.first);
      await t.pumpAndSettle();
      return;
    }
    await t.dragFrom(i < 30 ? const Offset(6, 400) : const Offset(6, 150), Offset(0, i < 30 ? -250 : 250));
    await t.pumpAndSettle();
  }
  fail('not found: $f');
}

/// Back to the top of the card (the Arabic and the pronunciation).
Future<void> _top(WidgetTester t) async {
  for (var i = 0; i < 12; i++) {
    await t.dragFrom(const Offset(6, 150), const Offset(0, 400));
    await t.pumpAndSettle();
  }
}

Future<void> _open(WidgetTester t, String lesson, {String lang = 'en', bool dark = false, double scale = 1}) async {
  await t.pumpWidget(
    _app(
      TeachLessonScreen(lessonId: lesson, title: 'Lesson'),
      FakeApi(mode: FakeMode.data),
      lang: lang,
      dark: dark,
      scale: scale,
    ),
  );
  await t.pumpAndSettle();
  final start = find.byKey(const Key('lt-intro-start'));
  if (start.evaluate().isNotEmpty) {
    await t.tap(start);
    await t.pumpAndSettle();
  }
}

List<Map<String, dynamic>> _posts(String mode) => [
  for (final p in qsPosts)
    if (p['mode'] == mode) p,
];

Future<void> _traceLetter(WidgetTester t, String id) async {
  await _show(t, find.byKey(ValueKey('lt-write-$id')));
  await t.tap(find.byKey(ValueKey('lt-write-$id')));
  await t.pumpAndSettle();
  await _show(t, find.byKey(const Key('qs-trace-pad')));
  t.state<QsTracePadState>(find.byType(QsTracePad)).debugAddStroke(_midStroke);
  await t.pump();
  await _show(t, find.byKey(const Key('qs-trace-check')));
  await t.tap(find.byKey(const Key('qs-trace-check')));
  await t.pumpAndSettle();
}

void main() {
  setUp(() {
    SharedPreferences.setMockInitialValues({});
    AdBannerSlot.debugLoadConfig = () async => AdConfig.fromJson({'plan': 'free', 'paid': false, 'ads_enabled': true});
    fakeQsReset();
    QuranBilingualApi.clearForTest();
    _played.clear();
    _heard = 'باء';
    _works = true;
    debugTeachVoice = (_) => _FakeVoice();
    debugQsTraceMask = _bandMask;
    debugQsPlay = (url, rate) async {
      _played.add('$rate|$url');
      return 'ok';
    };
  });
  tearDown(() {
    debugTeachVoice = null;
    debugQsTraceMask = null;
    debugQsPlay = null;
    debugQsGet = null;
  });

  testWidgets('Quran path: level names, review / mistakes / goal, Quran wording, no daily limit', (t) async {
    await t.pumpWidget(
      _app(
        const TeachPathScreen(lang: 'qur', level: 'Q1', levels: ['Q1', 'Q2', 'Q3', 'Q4']),
        FakeApi(mode: FakeMode.data),
      ),
    );
    await t.pumpAndSettle();
    expect(find.text('Quran Shikhi · Qaida'), findsOneWidget); // short title, never clipped
    expect(find.text('Qaida — letters, shapes, makhraj'), findsOneWidget); // full name on the chip
    expect(find.text('Tajweed'), findsOneWidget); // level chip by name, not "Q3"
    expect(find.text('Review (12)'), findsOneWidget);
    expect(find.text('Mistakes (3)'), findsOneWidget);
    expect(find.text('Goal: 20 a day'), findsOneWidget);
    expect(find.textContaining('free lesson'), findsNothing); // free course: no daily-limit chip
    expect(find.textContaining('Rule ·'), findsOneWidget); // grammar lessons are "Rule" here
    await _show(t, find.textContaining('compares letters only'));
    expect(find.textContaining('not a certificate or ijazah'), findsOneWidget);
  });

  testWidgets(
    'letter card: Arabic, pronunciation after trying, under review, makhraj both languages, shapes, honest audio line',
    (t) async {
      await _open(t, 'qur-q1-u01-l01');
      expect(find.byKey(const ValueKey('qs-target-qur-q1-u01-ba')), findsOneWidget);
      // read it yourself first: the Bangla pronunciation is hidden until then
      expect(find.byKey(const ValueKey('qs-pron-qur-q1-u01-ba')), findsNothing);
      expect(find.byKey(const Key('qs-under-review')), findsOneWidget);
      expect(find.text('Under review'), findsOneWidget);
      await t.tap(find.byKey(const ValueKey('qs-reveal-qur-q1-u01-ba')));
      await t.pumpAndSettle();
      expect(find.text('বা'), findsOneWidget);
      expect(find.text('হরফ বা — মাখরাজ: দুই ঠোঁট'), findsWidgets); // Bangla even in the English app
      expect(find.text('Letter Ba — makhraj: the lips'), findsWidgets);
      await _show(t, find.byKey(const ValueKey('qs-forms-qur-q1-u01-ba')));
      expect(find.byKey(const ValueKey('qs-forms-qur-q1-u01-ba')), findsOneWidget);
      expect(find.text('بـ'), findsOneWidget);
      await _show(t, find.textContaining('Makhraj: the lips. Press'));
      expect(find.textContaining('Makhraj: the lips. Press'), findsOneWidget);
      // no licensed letter recording -> an honest line, never a machine voice
      await _show(t, find.byKey(const Key('qs-no-audio')));
      expect(find.byKey(const Key('qs-no-audio')), findsOneWidget);
      expect(find.byKey(const Key('qs-listen')), findsNothing);
      await _show(t, find.byKey(const ValueKey('qs-example-qur-q1-u01-ba')));
      expect(find.text('رَبِّ'), findsOneWidget);
      expect(find.text('Surah 1 · Ayah 2'), findsOneWidget);
    },
  );

  testWidgets(
    'quick check (server decides), trace -> server, recite -> % + one Bangla tip; Next waits for the server',
    (t) async {
      await _open(t, 'qur-q1-u01-l01');
      await _show(t, find.byKey(const ValueKey('lt-check-qur-q1-u01-ba-0')));
      await t.tap(find.byKey(const ValueKey('lt-check-qur-q1-u01-ba-0')));
      await t.pumpAndSettle();
      expect(find.byKey(const Key('qs-try-again')), findsOneWidget);
      await t.tap(find.byKey(const ValueKey('lt-check-qur-q1-u01-ba-2')));
      await t.pumpAndSettle();
      await _top(t);
      expect(find.byKey(const ValueKey('qs-pron-qur-q1-u01-ba')), findsOneWidget); // revealed after the right reading
      await _traceLetter(t, 'qur-q1-u01-ba');
      final w = _posts('write').single['value'] as Map;
      expect(w['trace'], 100);
      expect(w['strokes'], 1);
      expect(find.byKey(const Key('qs-trace-result')), findsOneWidget);
      // recite: a different letter -> % + ONE Bangla tip + the honest note
      _heard = 'تاء';
      await _show(t, find.byKey(const Key('lp2-hold')));
      await t.longPress(find.byKey(const Key('lp2-hold')));
      await t.pump(const Duration(milliseconds: 400));
      await t.pumpAndSettle();
      await _show(t, find.byKey(const Key('lt-speak-feedback')));
      expect(find.byKey(const Key('lt-speak-feedback')), findsOneWidget);
      expect(find.byKey(const Key('lt-tip')), findsOneWidget);
      expect(find.byKey(const Key('qs-speak-note')), findsOneWidget);
      expect(find.textContaining('not a replacement for a teacher'), findsWidgets);
      await _show(t, find.byKey(const ValueKey('lt-next-qur-q1-u01-ba')));
      await t.dragFrom(const Offset(6, 400), const Offset(0, -150)); // away from the screen edge
      await t.pumpAndSettle();
      expect(find.text('Read, trace or build, and recite first'), findsOneWidget);
    },
  );

  testWidgets('a phone without Arabic speech: recorded as not checked; then Next — and no ad at the end', (t) async {
    _heard = '';
    _works = false;
    await _open(t, 'qur-q1-u01-l01');
    await _show(t, find.byKey(const ValueKey('lt-check-qur-q1-u01-ba-2')));
    await t.tap(find.byKey(const ValueKey('lt-check-qur-q1-u01-ba-2')));
    await t.pumpAndSettle();
    await _traceLetter(t, 'qur-q1-u01-ba');
    await _show(t, find.byKey(const Key('lp2-hold')));
    await t.longPress(find.byKey(const Key('lp2-hold')));
    await t.pump(const Duration(seconds: 1));
    await t.pumpAndSettle();
    await _show(t, find.byKey(const ValueKey('qs-nospeech-qur-q1-u01-ba')));
    await t.tap(find.byKey(const ValueKey('qs-nospeech-qur-q1-u01-ba')));
    await t.pumpAndSettle();
    expect(_posts('speak').single['value'], 'unavailable');
    await _show(t, find.byKey(const ValueKey('lt-next-qur-q1-u01-ba')));
    await t.dragFrom(const Offset(6, 400), const Offset(0, -150)); // away from the screen edge
    await t.pumpAndSettle();
    // a 'did not catch that' notice may sit over the bottom of the card — clear it
    t.state<ScaffoldMessengerState>(find.byType(ScaffoldMessenger).first).clearSnackBars();
    await t.pumpAndSettle();
    await t.tap(find.byKey(const ValueKey('lt-next-qur-q1-u01-ba')));
    await t.pumpAndSettle();
    expect(find.byKey(const Key('lt-done-title')), findsOneWidget);
    expect(find.byType(LpAdExit), findsNothing); // no ads on Quran screens
  });

  testWidgets(
    'ayah card: QuranEnc meaning in both languages with source, licensed recitation normal + slow, build the ayah',
    (t) async {
      await _open(t, 'qur-q4-u01-l01');
      expect(find.text('بِسْمِ ٱللَّهِ ٱلرَّحْمَـٰنِ ٱلرَّحِيمِ'), findsOneWidget);
      expect(find.text('Surah 1 · Ayah 1'), findsOneWidget);
      expect(find.byKey(const Key('qs-meaning-bn')), findsOneWidget);
      expect(find.byKey(const Key('qs-meaning-en')), findsOneWidget);
      expect(find.textContaining('QuranEnc.com · version 1.1.1'), findsOneWidget);
      expect(find.textContaining('QuranEnc.com · version 1.1.2'), findsOneWidget);
      // owner 25 Dec (mockup 74): every source line names QuranEnc.com exactly once
      for (final w in t.widgetList<Text>(find.textContaining('QuranEnc.com'))) {
        expect('QuranEnc.com'.allMatches(w.data ?? '').length, 1, reason: w.data);
      }
      await _show(t, find.byKey(const Key('qs-listen')));
      await t.tap(find.byKey(const Key('qs-listen')));
      await t.pumpAndSettle();
      await t.tap(find.byKey(const Key('qs-slow')));
      await t.pumpAndSettle();
      expect(_played.map((p) => p.split('|').first).toList(), ['1.0', '0.6']);
      expect(_played.every((p) => p.contains('verses.quran.foundation')), isTrue);
      expect(_posts('listen'), hasLength(2));
      // build it: tap the pieces in the exact order, right to left
      await _show(t, find.byKey(const ValueKey('lt-write-qur-q4-u01-s1a1')));
      await t.tap(find.byKey(const ValueKey('lt-write-qur-q4-u01-s1a1')));
      await t.pumpAndSettle();
      // the ayah is hidden while building it (scroll back up to the Arabic)
      await _top(t);
      expect(find.text('• • •'), findsOneWidget);
      // owner inbox 028: nothing gives the ayah away while it is built — no reading
      // (nor its reveal button), no reading choices; the licensed recitation stays
      expect(find.byKey(const ValueKey('qs-pron-hidden-qur-q4-u01-s1a1')), findsOneWidget);
      expect(find.byKey(const ValueKey('qs-pron-qur-q4-u01-s1a1')), findsNothing);
      expect(find.byKey(const ValueKey('qs-reveal-qur-q4-u01-s1a1')), findsNothing);
      expect(find.byKey(const Key('qs-listen')), findsOneWidget);
      await _show(t, find.byKey(const ValueKey('qs-check-hidden-qur-q4-u01-s1a1')));
      expect(find.byKey(const ValueKey('lt-check-qur-q4-u01-s1a1-0')), findsNothing);
      for (final i in const [0, 2, 1, 3]) {
        await _show(t, find.byKey(ValueKey('qs-tile-$i')));
        await t.tap(find.byKey(ValueKey('qs-tile-$i')));
        await t.pumpAndSettle();
      }
      await _show(t, find.byKey(const Key('qs-tiles-check')));
      await t.tap(find.byKey(const Key('qs-tiles-check')));
      await t.pumpAndSettle();
      expect(_posts('write').single['value'], ['بِسْمِ', 'ٱللَّهِ', 'ٱلرَّحْمَـٰنِ', 'ٱلرَّحِيمِ']);
      expect(find.text('Right — exactly as in the Quran text.'), findsOneWidget);
      // after Check everything is back
      await _show(t, find.byKey(const ValueKey('lt-check-qur-q4-u01-s1a1-0')));
      expect(find.byKey(const ValueKey('qs-check-hidden-qur-q4-u01-s1a1')), findsNothing);
      await _top(t);
      expect(find.byKey(const ValueKey('qs-pron-hidden-qur-q4-u01-s1a1')), findsNothing);
    },
  );

  testWidgets('no licensed recitation yet -> honest message, nothing played; meaning down -> honest + retry', (
    t,
  ) async {
    debugQsGet = (path) async => path.startsWith('/quran/qf/') ? {'ok': true, 'enabled': false} : {'ok': false};
    await _open(t, 'qur-q4-u01-l01');
    expect(find.byKey(const Key('qs-meaning-failed')), findsOneWidget);
    await _show(t, find.byKey(const Key('qs-listen')));
    await t.tap(find.byKey(const Key('qs-listen')));
    await t.pumpAndSettle();
    expect(_played, isEmpty);
    expect(find.textContaining("owner's Quran Foundation key"), findsOneWidget);
  });

  testWidgets('rule card: the rule explained in Bangla and English, quick check by rule name', (t) async {
    await t.pumpWidget(
      _app(const TeachLessonScreen(lessonId: 'qur-q3-u01-l04', title: 'Iqlab'), FakeApi(mode: FakeMode.data)),
    );
    await t.pumpAndSettle();
    expect(find.byKey(const Key('qs-rule-explain')), findsOneWidget);
    // owner 25 Dec: tajweed texts keep "under review" until a qualified teacher signs off
    expect(find.byKey(const Key('qs-rule-needs-teacher')), findsOneWidget);
    expect(find.text('Under review'), findsOneWidget);
    expect(find.textContaining('two-count ghunnah'), findsOneWidget);
    expect(find.textContaining('দুই মাত্রা গুন্নাহ'), findsOneWidget);
    await t.tap(find.byKey(const Key('lt-intro-start')));
    await t.pumpAndSettle();
    expect(find.text('ذَنۢبٍ'), findsOneWidget);
    await _show(t, find.text('Which rule is here?'));
    expect(find.text('Which rule is here?'), findsOneWidget);
  });

  testWidgets('review, mistakes notebook (what went wrong, 3 in a row), goal', (t) async {
    await t.pumpWidget(_app(const QsReviewScreen(lang: 'qur'), FakeApi(mode: FakeMode.data)));
    await t.pumpAndSettle();
    expect(find.byKey(const ValueKey('qs-review-card-qur-q1-u01-ba')), findsOneWidget);
    await _show(t, find.byKey(const ValueKey('lt-check-qur-q1-u01-ba-2')));
    await t.tap(find.byKey(const ValueKey('lt-check-qur-q1-u01-ba-2')));
    await t.pumpAndSettle();
    expect(_posts('check').single['lesson_id'], 'review');
    await _show(t, find.byKey(const ValueKey('lt-next-qur-q1-u01-ba')));
    await t.dragFrom(const Offset(6, 400), const Offset(0, -150)); // away from the screen edge
    await t.pumpAndSettle();
    await t.tap(find.byKey(const ValueKey('lt-next-qur-q1-u01-ba')));
    await t.pumpAndSettle();
    expect(find.byKey(const ValueKey('qs-review-card-qur-q3-u01-iqlab1')), findsOneWidget);

    await t.pumpWidget(_app(const QsMistakesScreen(lang: 'qur'), FakeApi(mode: FakeMode.data)));
    await t.pumpAndSettle();
    expect(find.text('The phone heard: دنب'), findsOneWidget);
    expect(find.text('The wrong reading was chosen'), findsOneWidget);
    expect(find.text('Right in a row: 1 of 3'), findsOneWidget);

    await t.pumpWidget(
      _app(
        Scaffold(
          body: Builder(
            builder: (c) => QsPathTools(lang: 'qur', summary: fakeQsSummary(), onChanged: () {}),
          ),
        ),
        FakeApi(mode: FakeMode.data),
      ),
    );
    await t.pumpAndSettle();
    await t.tap(find.byKey(const Key('qs-goal')));
    await t.pumpAndSettle();
    await t.tap(find.byKey(const ValueKey('qs-goal-30')));
    await t.pumpAndSettle();
    expect(qsPosts.last['path'], 'lp/teach/goal/qur');
    expect(qsPosts.last['goal'], 30);
  });

  testWidgets('entry: the course opens from the catalog (live levels only)', (t) async {
    await t.pumpWidget(_app(const QsEntryScreen(), FakeApi(mode: FakeMode.data)));
    await t.pumpAndSettle();
    expect(find.byKey(const Key('lt-path')), findsOneWidget);
    expect(find.text('Short surahs and full recitation'), findsOneWidget);
  });

  testWidgets('entry card on the Quran Shikhi home names the steps', (t) async {
    await t.pumpWidget(
      _app(const Scaffold(body: SingleChildScrollView(child: QsCourseEntryCard())), FakeApi(mode: FakeMode.data)),
    );
    await t.pumpAndSettle();
    expect(find.text('Step-by-step Quran course'), findsOneWidget);
    expect(find.textContaining('tajweed'), findsOneWidget);
    expect(find.textContaining('free, no ads'), findsOneWidget);
  });

  testWidgets('path at 200 % text in Bangla: the title is short and never clipped, no layout errors', (t) async {
    t.view.physicalSize = const Size(1080, 2400);
    t.view.devicePixelRatio = 3;
    addTearDown(t.view.reset);
    await t.pumpWidget(
      _app(
        const TeachPathScreen(lang: 'qur', level: 'Q1', levels: ['Q1', 'Q2', 'Q3', 'Q4']),
        FakeApi(mode: FakeMode.data),
        lang: 'bn',
        scale: 2,
      ),
    );
    await t.pumpAndSettle();
    expect(t.takeException(), isNull);
    final title = find.byKey(const Key('lt-path-title'));
    expect(t.widget<Text>(title).data, 'কুরআন শিখি · কায়দা');
    final rp = t.renderObject<RenderParagraph>(find.descendant(of: title, matching: find.byType(RichText)));
    expect(rp.didExceedMaxLines, isFalse); // nothing cut off
  });

  test('Arabic inside Bangla titles is bidi-isolated so a letter range reads ا → خ', () {
    final path = fakeQsPath();
    final u = (path['units'] as List).first as Map;
    final bn = (u['title'] as Map)['bn'] as String;
    expect(bn, 'হরফ \u2068ا\u2069–\u2068خ\u2069');
  });

  test('publisher names never repeat QuranEnc.com in the source line', () {
    expect(qsPublisher('QuranEnc.com (Encyclopedia of the Noble Quran)'), 'Encyclopedia of the Noble Quran');
    expect(qsPublisher('Noor International Center · QuranEnc.com'), 'Noor International Center');
    expect(qsPublisher('Noor International Center'), 'Noor International Center');
  });

  testWidgets('letters: no audio button and never a machine voice (Listen is a licensed recording only)', (t) async {
    final spoken = <String>[];
    debugTeachSpeak = (text, locale, rate) async {
      spoken.add(text);
      return 'ok';
    };
    addTearDown(() => debugTeachSpeak = null);
    await _open(t, 'qur-q1-u01-l01');
    await _show(t, find.byKey(const Key('qs-no-audio')));
    expect(find.byKey(const Key('qs-listen')), findsNothing);
    expect(find.byKey(const Key('qs-slow')), findsNothing);
    expect(find.textContaining('machine voice is never used'), findsOneWidget);
    expect(spoken, isEmpty);
    expect(_played, isEmpty);
  });

  test('tracing score: covering the letter = full marks, scribbling off it costs, nothing = 0', () async {
    final mask = await _bandMask('x');
    final good = qsScoreTrace(mask, [
      [for (var y = 10.0; y <= 62; y += 1) Offset(36, y)],
    ]);
    expect(good.pct, 100);
    final half = qsScoreTrace(mask, [
      [for (var y = 10.0; y <= 36; y += 1) Offset(36, y)],
    ]);
    expect(half.pct, lessThan(70));
    final scribble = qsScoreTrace(mask, [
      [for (var y = 10.0; y <= 62; y += 1) Offset(36, y)],
      [for (var x = 0.0; x < 72; x += 0.5) Offset(x, 2)],
      [for (var x = 0.0; x < 72; x += 0.5) Offset(x, 69)],
    ]);
    expect(scribble.pct, lessThan(good.pct));
    expect(qsScoreTrace(mask, const []).pct, 0);
  });

  testWidgets('Bangla, dark theme, 200 % text: Bangla digits, no layout errors', (t) async {
    t.view.physicalSize = const Size(1080, 2400);
    t.view.devicePixelRatio = 3;
    addTearDown(t.view.reset);
    await _open(t, 'qur-q4-u01-l01', lang: 'bn', dark: true, scale: 2);
    expect(t.takeException(), isNull);
    expect(find.text('সূরা ১ · আয়াত ১'), findsOneWidget);
    expect(find.text('যাচাই চলছে'), findsOneWidget);
    for (final w in t.widgetList<Text>(find.byType(Text))) {
      final s = w.data ?? '';
      // source lines carry the publishers' own names and licence (QuranEnc version, CC BY 3.0)
      if (RegExp(r'[ঀ-৿]').hasMatch(s) && !s.contains('QuranEnc') && !s.contains('CC BY')) {
        expect(_ascii.hasMatch(s), isFalse, reason: s);
      }
    }
  });
}
