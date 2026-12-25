// lpteach screens 60-63 (mockups, waiting for the yes): spaced-repetition
// review, mistakes notebook, practice exam (module run with timer, server
// result, writing scored as a labelled estimate), daily goal + streak.
// Bangla digits, dark theme, 200 % font. Fake server only.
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
import 'package:assisto/screens/lp2/teach/teach_exam_screen.dart';
import 'package:assisto/screens/lp2/teach/teach_goal_screen.dart';
import 'package:assisto/screens/lp2/teach/teach_path_screen.dart';
import 'package:assisto/screens/lp2/teach/teach_review_screen.dart';
import 'package:assisto/state.dart';
import 'package:assisto/theme.dart';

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

final _ascii = RegExp(r'[0-9]');

void main() {
  setUp(() {
    SharedPreferences.setMockInitialValues({});
    AdBannerSlot.debugLoadConfig = () async =>
        AdConfig.fromJson({'plan': 'premium', 'paid': true, 'ads_enabled': false});
    fakeLpTeachReset();
    debugTeachSpeak = (text, locale, rate) async => 'ok';
  });
  tearDown(() => debugTeachSpeak = null);

  testWidgets('path opens review, mistakes, goal and the practice exam', (t) async {
    await t.pumpWidget(_app(const TeachPathScreen(), FakeApi(mode: FakeMode.data)));
    await t.pumpAndSettle();
    expect(find.text('Review (8)'), findsOneWidget);
    expect(find.text('Mistakes (3)'), findsOneWidget);
    await t.scrollUntilVisible(
      find.byKey(const ValueKey('lt-exam-node-de-a1-exam-1')),
      300,
      scrollable: find.byType(Scrollable).first,
    );
    expect(find.text('Opens after you pass every unit test of this level.'), findsOneWidget);
  });

  testWidgets('review: due cards one by one, the meaning check goes to the server, then a summary', (t) async {
    await t.pumpWidget(_app(const TeachReviewScreen(), FakeApi(mode: FakeMode.data)));
    await t.pumpAndSettle();
    expect(find.text('Review · 2 due'), findsOneWidget);
    expect(find.text('Card 1 of 2'), findsOneWidget); // title and counter: the same list
    expect(find.text('Hallo!'), findsOneWidget);
    await t.scrollUntilVisible(
      find.byKey(const ValueKey('lt-check-de-a1-u01-v01-1')),
      200,
      scrollable: find.byType(Scrollable).first,
    );
    await t.tap(find.byKey(const ValueKey('lt-check-de-a1-u01-v01-1')));
    await t.pumpAndSettle();
    final p = lpTeachPosts.last;
    expect(p['lesson_id'], 'review');
    expect(p['mode'], 'check');
    await t.scrollUntilVisible(
      find.byKey(const ValueKey('lt-next-de-a1-u01-v01')),
      200,
      scrollable: find.byType(Scrollable).first,
    );
    await t.tap(find.byKey(const ValueKey('lt-next-de-a1-u01-v01')));
    await t.pumpAndSettle();
    expect(find.text('die Sprache'), findsOneWidget);
    await t.scrollUntilVisible(
      find.byKey(const ValueKey('lt-check-de-a1-u01-n06-0')),
      200,
      scrollable: find.byType(Scrollable).first,
    );
    await t.tap(find.byKey(const ValueKey('lt-check-de-a1-u01-n06-0'))); // wrong is allowed in review
    await t.pumpAndSettle();
    await t.scrollUntilVisible(
      find.byKey(const ValueKey('lt-next-de-a1-u01-n06')),
      200,
      scrollable: find.byType(Scrollable).first,
    );
    await t.tap(find.byKey(const ValueKey('lt-next-de-a1-u01-n06')));
    await t.pumpAndSettle();
    expect(find.byKey(const Key('lt-review-done')), findsOneWidget);
    expect(find.text('2 cards reviewed'), findsOneWidget);
  });

  testWidgets('mistakes notebook: what went wrong, progress to clear it, practise now', (t) async {
    await t.pumpWidget(_app(const TeachMistakesScreen(), FakeApi(mode: FakeMode.data)));
    await t.pumpAndSettle();
    expect(find.text('die Sprache'), findsOneWidget);
    expect(find.text('You wrote: die Sprach'), findsOneWidget);
    expect(find.text('Right in a row: 1 of 3'), findsOneWidget);
    await t.tap(find.byKey(const Key('lt-mistakes-practice')));
    await t.pumpAndSettle();
    expect(find.text('Practise mistakes'), findsOneWidget);
    expect(find.text('die Sprache'), findsOneWidget);
  });

  testWidgets('practice exam: modules with minutes, run one with a timer, server result, writing = estimate', (
    t,
  ) async {
    await t.pumpWidget(_app(const TeachExamScreen(examId: 'de-a1-exam-1'), FakeApi(mode: FakeMode.data)));
    await t.pumpAndSettle();
    expect(find.textContaining('not an official exam'), findsWidgets);
    expect(find.text('25 min · 3 parts · 15 questions'), findsOneWidget);
    await t.tap(find.byKey(const ValueKey('lt-exam-mod-lesen')));
    await t.pumpAndSettle();
    expect(find.byKey(const Key('lt-exam-timer')), findsOneWidget);
    await t.tap(find.byKey(const ValueKey('lt-q-l1-1-true')));
    await t.tap(find.byKey(const ValueKey('lt-q-l1-2-opt-1')));
    await t.pump();
    await t.scrollUntilVisible(
      find.byKey(const ValueKey('lt-exam-text-s2')),
      200,
      scrollable: find.byType(Scrollable).first,
    );
    await t.enterText(find.byKey(const ValueKey('lt-exam-text-s2')), 'Liebe Frau Weber, ich bin krank.');
    await t.scrollUntilVisible(find.byKey(const Key('lt-exam-submit')), 200, scrollable: find.byType(Scrollable).first);
    await t.tap(find.byKey(const Key('lt-exam-submit')));
    await t.pumpAndSettle();
    expect(find.byKey(const Key('lt-exam-score')), findsOneWidget);
    expect(find.text('100%'), findsOneWidget);
    expect(find.textContaining('Rule-based estimate'), findsOneWidget);
    final sent = lpTeachPosts.last['answers'] as Map;
    expect(sent['l1-1'], true);
    expect(sent['l1-2'], 1);
    expect(sent['s2'], 'Liebe Frau Weber, ich bin krank.');
    await t.tap(find.text('Back to the exam'));
    await t.pumpAndSettle();
  });

  testWidgets('daily goal: today vs goal, streak, 7 days, choosing a goal posts it', (t) async {
    await t.pumpWidget(_app(const TeachGoalScreen(), FakeApi(mode: FakeMode.data)));
    await t.pumpAndSettle();
    expect(find.text('8 more cards for today\'s goal'), findsOneWidget);
    expect(find.text('4-day streak'), findsOneWidget);
    expect(find.text('Best: 9 days'), findsOneWidget);
    // owner (inbox 016): the chosen goal looks SELECTED (filled), never disabled grey
    final chosen = t.widget<ChoiceChip>(find.byKey(const ValueKey('lt-goal-20')));
    expect(chosen.selected, isTrue);
    expect(chosen.onSelected, isNotNull, reason: 'a null onSelected paints the chip disabled');
    for (final g in [10, 30, 50]) {
      final c = t.widget<ChoiceChip>(find.byKey(ValueKey('lt-goal-$g')));
      expect(c.selected, isFalse);
      expect(c.onSelected, isNotNull);
    }
    final posts = lpTeachPosts.length;
    await t.tap(find.byKey(const ValueKey('lt-goal-20'))); // the chosen one: no change, no post
    await t.pumpAndSettle();
    expect(lpTeachPosts.length, posts);
    await t.scrollUntilVisible(
      find.byKey(const ValueKey('lt-goal-30')),
      200,
      scrollable: find.byType(Scrollable).first,
    );
    await t.tap(find.byKey(const ValueKey('lt-goal-30')));
    await t.pumpAndSettle();
    expect(lpTeachPosts.last['path'], 'lp/teach/goal/de');
    expect(lpTeachPosts.last['goal'], 30);
  });

  for (final dark in [false, true]) {
    testWidgets('Bangla screens 60-63: Bangla digits only, 200 % font, dark=$dark', (t) async {
      for (final w in <Widget>[
        const TeachReviewScreen(),
        const TeachMistakesScreen(),
        const TeachExamScreen(examId: 'de-a1-exam-1'),
        TeachExamModuleScreen(run: fakeLpTeachExamRun),
        const TeachGoalScreen(),
      ]) {
        await t.pumpWidget(
          _app(
            w,
            FakeApi(mode: FakeMode.data, lang: 'bn'),
            lang: 'bn',
            dark: dark,
            scale: 2,
          ),
        );
        await t.pumpAndSettle();
        expect(t.takeException(), isNull, reason: '${w.runtimeType}');
        final texts = t.widgetList<Text>(find.byType(Text)).map((x) => x.data ?? '').toList();
        expect(
          texts.where((s) => _ascii.hasMatch(s) && !RegExp(r'\bA[12]\b').hasMatch(s)),
          isEmpty,
          reason: '${w.runtimeType}: ${texts.join(' | ')}',
        );
        await t.pumpWidget(const SizedBox());
      }
    });
  }
}
