// lpteach: the teaching engine on the phone — one test per practice mode.
// Course path (order + locked steps), lesson card: Listen normal/slow (phone
// voice rate 0.9 / 0.5), Speak (pronunciation % + Bangla tip, honest "phone
// cannot hear German"), Write (word hidden while typing), quick check, Next
// only after the server passed the card; grammar intro + exercise; writing
// task checklist; unit test (every question type, unanswered warning, server
// result). Bangla digits, dark theme, 200 % font. Fake server only.
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:assisto/ads/ad_banner_slot.dart';
import 'package:assisto/ads/ad_rules.dart' show AdConfig;
import 'package:assisto/api.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/screens/lp2/teach/teach_api.dart';
import 'package:assisto/screens/lp2/teach/teach_lesson_screen.dart';
import 'package:assisto/screens/lp2/teach/teach_path_screen.dart';
import 'package:assisto/screens/lp2/teach/teach_test_screen.dart';
import 'package:assisto/state.dart';
import 'package:assisto/theme.dart';
import 'package:assisto/widgets/voice_input.dart';

import 'fake_api.dart';
import 'fake_lpteach.dart';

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

/// A microphone that "hears" [_heard] (or nothing, like a phone without a
/// German speech engine when [_works] is false). A NEW fake per screen —
/// every card owns (and disposes) its own microphone, as in the app.
String _heard = 'hallo';
bool _works = true;

class _FakeVoice extends VoiceDictation {
  _FakeVoice() : super(mode: 'en', learnLocale: 'de-DE');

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

final _spoken = <String>[];
final _ascii = RegExp(r'[0-9]');

Future<void> _show(WidgetTester t, Finder f) async {
  await t.scrollUntilVisible(f, 200, scrollable: find.byType(Scrollable).first);
  await t.pumpAndSettle();
}

Future<void> _openCard(WidgetTester t, {String lesson = 'de-a1-u01-l04'}) async {
  await t.pumpWidget(_app(TeachLessonScreen(lessonId: lesson, title: 'Words'), FakeApi(mode: FakeMode.data)));
  await t.pumpAndSettle();
}

void main() {
  setUp(() {
    SharedPreferences.setMockInitialValues({});
    AdBannerSlot.debugLoadConfig = () async =>
        AdConfig.fromJson({'plan': 'premium', 'paid': true, 'ads_enabled': false});
    _spoken.clear();
    fakeLpTeachReset();
    _heard = 'hallo';
    _works = true;
    debugTeachSpeak = (text, locale, rate) async {
      _spoken.add('$locale|$rate|$text');
      return 'ok';
    };
    debugTeachVoice = (_) => _FakeVoice();
  });
  tearDown(() {
    debugTeachSpeak = null;
    debugTeachVoice = null;
  });

  testWidgets('course path: lessons in order, done / now / locked, unit test locked, honest footer', (t) async {
    await t.pumpWidget(_app(const TeachPathScreen(), FakeApi(mode: FakeMode.data)));
    await t.pumpAndSettle();
    expect(find.text('German A1'), findsOneWidget);
    expect(find.textContaining('2 of 6 lessons done'), findsOneWidget);
    expect(find.text('4-day streak'), findsOneWidget);
    expect(find.text('Today 12/20 cards'), findsOneWidget);
    expect(find.text('Continue'), findsOneWidget); // the started lesson
    // a locked step explains itself instead of opening
    await _show(t, find.byKey(const ValueKey('lt-lesson-de-a1-u01-l08')));
    await t.tap(find.byKey(const ValueKey('lt-lesson-de-a1-u01-l08')));
    await t.pump();
    expect(find.textContaining('Lessons open one after another'), findsOneWidget);
    expect(find.textContaining('not an official exam result'), findsOneWidget);
  });

  testWidgets('free learner sees the full level ladder: A1 open, A2 Premium (locked), B1-C2 not ready yet', (t) async {
    await t.pumpWidget(_app(const TeachPathScreen(), FakeApi(mode: FakeMode.data)));
    await t.pumpAndSettle();
    for (final l in ['A1', 'A2', 'B1', 'B2', 'C1', 'C2']) {
      expect(find.byKey(ValueKey('lt-level-$l')), findsOneWidget, reason: l);
    }
    await t.tap(find.byKey(const ValueKey('lt-level-A2')));
    await t.pump();
    expect(find.textContaining('A2 is part of Premium'), findsOneWidget);
    await t.tap(find.byKey(const ValueKey('lt-level-C1')));
    await t.pump();
    expect(find.textContaining('C1 is not ready yet'), findsOneWidget);
    // still on A1: the locked levels did not open
    expect(find.text('German A1'), findsOneWidget);
    expect(lpTeachPosts, isEmpty);
  });

  testWidgets('lesson card shows German, Bangla pronunciation, Bangla AND English meaning and an example', (t) async {
    await _openCard(t);
    expect(find.text('Hallo!'), findsOneWidget);
    expect(find.text('Sounds like: হালো'), findsOneWidget);
    expect(find.text('হ্যালো!'), findsWidgets);
    expect(find.text('Hello!'), findsWidgets);
    expect(find.text('Hallo, ich bin Mina.'), findsOneWidget);
    expect(find.text('Hello, I am Mina.'), findsOneWidget);
  });

  testWidgets('Listen plays the phone voice at normal and slow speed', (t) async {
    await _openCard(t);
    await t.tap(find.byKey(const ValueKey('lt-listen-de-a1-u01-v01')));
    await t.pumpAndSettle();
    await t.tap(find.byKey(const ValueKey('lt-slow-de-a1-u01-v01')));
    await t.pumpAndSettle();
    expect(_spoken, ['de-DE|0.9|Hallo!', 'de-DE|0.5|Hallo!']);
  });

  testWidgets('Speak: pronunciation % and one Bangla tip; a good try passes the speak step', (t) async {
    _heard = 'wallo';
    await _openCard(t);
    await t.longPress(find.byKey(const Key('lp2-hold')));
    await t.pump(const Duration(milliseconds: 400));
    await t.pumpAndSettle();
    expect(find.byKey(const Key('lt-speak-feedback')), findsOneWidget);
    expect(find.text('Pronunciation 40%'), findsOneWidget);
    expect(find.byKey(const Key('lt-tip')), findsOneWidget);
    _heard = 'Hallo';
    await t.longPress(find.byKey(const Key('lp2-hold')));
    await t.pump(const Duration(milliseconds: 400));
    await t.pumpAndSettle();
    expect(find.text('Pronunciation 100%'), findsOneWidget);
    expect(find.text('Well said!'), findsOneWidget);
    final speaks = lpTeachPosts.where((p) => p['mode'] == 'speak').map((p) => p['value']).toList();
    expect(speaks, ['wallo', 'Hallo']);
  });

  testWidgets('a phone that cannot hear German is recorded as "not checked", never as a pass', (t) async {
    _heard = '';
    _works = false;
    await _openCard(t);
    await t.longPress(find.byKey(const Key('lp2-hold')));
    await t.pump(const Duration(milliseconds: 400));
    await t.pumpAndSettle();
    await t.tap(find.byKey(const ValueKey('lt-nospeech-de-a1-u01-v01')));
    await t.pumpAndSettle();
    expect(lpTeachPosts.last['value'], 'unavailable');
    expect(find.textContaining('Speaking was not checked'), findsOneWidget);
  });

  testWidgets('Write: the word hides while typing; wrong then right, checked by the server', (t) async {
    await _openCard(t);
    await t.tap(find.byKey(const ValueKey('lt-write-de-a1-u01-v01')));
    await t.pumpAndSettle();
    expect(find.text('• • •'), findsOneWidget); // hidden while writing
    await t.enterText(find.byKey(const ValueKey('lt-type-de-a1-u01-v01')), 'Halo');
    await _show(t, find.byKey(const ValueKey('lt-type-check-de-a1-u01-v01')));
    await t.tap(find.byKey(const ValueKey('lt-type-check-de-a1-u01-v01')));
    await t.pumpAndSettle();
    expect(find.text('Not yet. Listen again and try once more.'), findsOneWidget);
    await t.enterText(find.byKey(const ValueKey('lt-type-de-a1-u01-v01')), 'Hallo!');
    await t.tap(find.byKey(const ValueKey('lt-type-check-de-a1-u01-v01')));
    await t.pumpAndSettle();
    expect(find.text('Exactly right!'), findsOneWidget);
    expect(find.text('Hallo!'), findsWidgets); // shown again once written
  });

  testWidgets('quick check + Next only after the server passed the card (meaning, write, speak)', (t) async {
    _heard = 'Hallo';
    await _openCard(t);
    final next = find.byKey(const ValueKey('lt-next-de-a1-u01-v01'));
    await _show(t, find.byKey(const ValueKey('lt-check-de-a1-u01-v01-0')));
    await t.tap(find.byKey(const ValueKey('lt-check-de-a1-u01-v01-0'))); // wrong
    await t.pumpAndSettle();
    expect(find.textContaining('Not this one'), findsOneWidget);
    await t.tap(find.byKey(const ValueKey('lt-check-de-a1-u01-v01-1'))); // right
    await t.pumpAndSettle();
    await _show(t, next);
    expect(
      t.widget<Text>(find.descendant(of: next, matching: find.byType(Text))).data,
      'Meaning, write and speak first',
    );
    // write + speak
    await t.scrollUntilVisible(
      find.byKey(const ValueKey('lt-write-de-a1-u01-v01')),
      -200,
      scrollable: find.byType(Scrollable).first,
    );
    await t.tap(find.byKey(const ValueKey('lt-write-de-a1-u01-v01')));
    await t.pumpAndSettle();
    await t.enterText(find.byKey(const ValueKey('lt-type-de-a1-u01-v01')), 'Hallo!');
    await t.tap(find.byKey(const ValueKey('lt-type-check-de-a1-u01-v01')));
    await t.pumpAndSettle();
    await t.longPress(find.byKey(const Key('lp2-hold')));
    await t.pump(const Duration(milliseconds: 400));
    await t.pumpAndSettle();
    await _show(t, next);
    expect(t.widget<Text>(find.descendant(of: next, matching: find.byType(Text))).data, 'Next');
    await t.tap(next);
    await t.pumpAndSettle();
    expect(find.text('die Sprache'), findsOneWidget);
    expect(find.text('die · feminine'), findsOneWidget);
    expect(find.text('Plural: die Sprachen'), findsOneWidget);
  });

  testWidgets('grammar lesson: Bangla explanation first, then an exercise marked by the server', (t) async {
    await _openCard(t, lesson: 'de-a1-u01-l08');
    expect(find.text('Explained in Bangla'), findsOneWidget);
    expect(find.textContaining('sein is irregular'), findsOneWidget);
    await t.tap(find.byKey(const Key('lt-intro-start')));
    await t.pumpAndSettle();
    expect(find.text('Hallo!'), findsOneWidget); // the card
  });

  testWidgets('writing task: checklist from the server and a model answer', (t) async {
    await _openCard(t, lesson: 'de-a1-u01-l12');
    // card first; the task comes after it — jump by finishing nothing: the
    // task step is reachable only through the card, so test the task widget
    // through the lesson flow with a passed card
    _heard = 'die Sprache';
    await _show(t, find.byKey(const ValueKey('lt-check-de-a1-u01-n06-2')));
    await t.tap(find.byKey(const ValueKey('lt-check-de-a1-u01-n06-2')));
    await t.pumpAndSettle();
    await t.scrollUntilVisible(
      find.byKey(const ValueKey('lt-write-de-a1-u01-n06')),
      -200,
      scrollable: find.byType(Scrollable).first,
    );
    await t.tap(find.byKey(const ValueKey('lt-write-de-a1-u01-n06')));
    await t.pumpAndSettle();
    await t.enterText(find.byKey(const ValueKey('lt-type-de-a1-u01-n06')), 'die Sprache');
    await t.tap(find.byKey(const ValueKey('lt-type-check-de-a1-u01-n06')));
    await t.pumpAndSettle();
    await t.longPress(find.byKey(const Key('lp2-hold')));
    await t.pump(const Duration(milliseconds: 400));
    await t.pumpAndSettle();
    await _show(t, find.byKey(const ValueKey('lt-next-de-a1-u01-n06')));
    await t.tap(find.byKey(const ValueKey('lt-next-de-a1-u01-n06')));
    await t.pumpAndSettle();
    expect(find.text('Writing task'), findsOneWidget);
    await t.enterText(find.byKey(const Key('lt-task-text')), 'Ich heiße Rafi.');
    await t.pump();
    await t.tap(find.byKey(const Key('lt-task-check')));
    await t.pumpAndSettle();
    expect(find.text('Not yet — add the points that are still open.'), findsOneWidget);
    await t.enterText(find.byKey(const Key('lt-task-text')), 'Ich heiße Rafi. Ich komme aus Bangladesch.');
    await t.pump();
    await t.tap(find.byKey(const Key('lt-task-check')));
    await t.pumpAndSettle();
    expect(find.text('Done — you covered the points.'), findsOneWidget);
    expect(find.text('Model answer'), findsOneWidget);
  });

  testWidgets('unit test: every question type, unanswered warning, server result with explanations', (t) async {
    await t.pumpWidget(_app(const TeachTestScreen(unitId: 'de-a1-u01', title: 'Hello'), FakeApi(mode: FakeMode.data)));
    await t.pumpAndSettle();
    await t.tap(find.byKey(const Key('lt-test-start')));
    await t.pumpAndSettle();
    await t.tap(find.byKey(const ValueKey('lt-q-q1-opt-1'))); // mcq
    await t.tap(find.byKey(const Key('lt-test-next')));
    await t.pumpAndSettle();
    await t.tap(find.byKey(const ValueKey('lt-q-play-q2'))); // listen
    await t.pumpAndSettle();
    expect(_spoken.single, 'de-DE|0.9|Ich heiße Farzana Akter.');
    await t.tap(find.byKey(const ValueKey('lt-q-q2-opt-0')));
    await t.tap(find.byKey(const Key('lt-test-next')));
    await t.pumpAndSettle();
    await t.tap(find.byKey(const ValueKey('lt-q-q3-true'))); // true/false
    await t.tap(find.byKey(const Key('lt-test-next')));
    await t.pumpAndSettle();
    await t.enterText(find.byKey(const ValueKey('lt-q-q4-text')), 'bist'); // gap
    await t.tap(find.byKey(const Key('lt-test-next')));
    await t.pumpAndSettle();
    // word order: leave it unanswered -> warning
    await _show(t, find.byKey(const Key('lt-test-submit')));
    await t.tap(find.byKey(const Key('lt-test-submit')));
    await t.pumpAndSettle();
    expect(find.textContaining('Unanswered questions count as wrong'), findsOneWidget);
    await t.tap(find.text('Keep answering'));
    await t.pumpAndSettle();
    for (final w in ['Ich', 'wohne', 'in', 'Berlin.']) {
      await t.tap(find.byKey(ValueKey('lt-q-q5-tok-$w')));
      await t.pump();
    }
    await _show(t, find.byKey(const Key('lt-test-submit')));
    await t.tap(find.byKey(const Key('lt-test-submit')));
    await t.pumpAndSettle();
    expect(find.byKey(const Key('lt-test-score')), findsOneWidget);
    expect(find.text('100%'), findsOneWidget);
    expect(find.text('Passed! The next unit is open.'), findsOneWidget);
    final sent = lpTeachPosts.last['answers'] as Map;
    expect(sent['q5'], ['Ich', 'wohne', 'in', 'Berlin.']);
    expect(sent['q3'], true);
  });

  for (final dark in [false, true]) {
    testWidgets('Bangla path + card: Bangla digits only, 200 % font, dark=$dark', (t) async {
      await t.pumpWidget(
        _app(
          const TeachPathScreen(),
          FakeApi(mode: FakeMode.data, lang: 'bn'),
          lang: 'bn',
          dark: dark,
          scale: 2,
        ),
      );
      await t.pumpAndSettle();
      expect(t.takeException(), isNull);
      var texts = t.widgetList<Text>(find.byType(Text)).map((w) => w.data ?? '').toList();
      expect(
        texts.where((s) => _ascii.hasMatch(s.replaceAll(RegExp(r'\b[ABC][12]\b'), ''))),
        isEmpty,
        reason: texts.join(' | '),
      );
      await t.pumpWidget(
        _app(
          const TeachLessonScreen(lessonId: 'de-a1-u01-l04', title: 'শব্দ'),
          FakeApi(mode: FakeMode.data, lang: 'bn'),
          lang: 'bn',
          dark: dark,
          scale: 2,
        ),
      );
      await t.pumpAndSettle();
      expect(t.takeException(), isNull);
      texts = t.widgetList<Text>(find.byType(Text)).map((w) => w.data ?? '').toList();
      expect(texts.where(_ascii.hasMatch), isEmpty, reason: texts.join(' | '));
      expect(find.text('উচ্চারণ: হালো'), findsOneWidget);
    });
  }
}
