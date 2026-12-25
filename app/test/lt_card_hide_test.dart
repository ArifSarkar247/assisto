// lpteach (owner inbox 028): "write from memory" must not give the answer
// away. While the word is hidden the Bangla pronunciation, the plural, the
// "say" word and the example (text AND its audio button) are hidden too; the
// card's own Listen / Slow stay. After the learner presses Check they all come
// back. German and English cards (the Quran card: quranshikhi_course_test).
// Also: the lesson bar agrees with the card counter ("card 1 of 1" = full).
// Fake server only.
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
import 'package:assisto/state.dart';
import 'package:assisto/theme.dart';
import 'package:assisto/widgets/voice_input.dart';

import 'fake_api.dart';
import 'fake_lpteach.dart';

Widget _app(Widget child, ApiClient api) {
  final s = AppState();
  s.api = api;
  s.locale = const Locale('en');
  s.loading = false;
  return ChangeNotifierProvider<AppState>.value(
    value: s,
    child: MaterialApp(
      locale: const Locale('en'),
      theme: AssistoTheme.light,
      supportedLocales: AppLocalizations.supportedLocales,
      localizationsDelegates: const [
        AppLocalizations.delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      home: child,
    ),
  );
}

class _SilentVoice extends VoiceDictation {
  _SilentVoice() : super(mode: 'en', learnLocale: 'en-GB');

  @override
  Future<void> start(
    BuildContext context,
    TextEditingController input, {
    Duration? pauseFor,
    bool quietNoMatch = false,
    bool explain = true,
  }) async {
    lastStartListened = false;
  }

  @override
  Future<void> stop() async {}
}

Future<void> _show(WidgetTester t, Finder f) async {
  await t.scrollUntilVisible(f, 200, scrollable: find.byType(Scrollable).first);
  await t.pumpAndSettle();
}

Future<void> _top(WidgetTester t) async {
  for (var i = 0; i < 8; i++) {
    await t.dragFrom(const Offset(6, 150), const Offset(0, 400));
    await t.pumpAndSettle();
  }
}

void main() {
  setUp(() {
    SharedPreferences.setMockInitialValues({});
    AdBannerSlot.debugLoadConfig = () async =>
        AdConfig.fromJson({'plan': 'premium', 'paid': true, 'ads_enabled': false});
    fakeLpTeachReset();
    debugTeachSpeak = (text, locale, rate) async => 'ok';
    debugTeachVoice = (_) => _SilentVoice();
  });
  tearDown(() {
    debugTeachSpeak = null;
    debugTeachVoice = null;
  });

  final cases = [
    (lesson: 'de-a1-u01-l04', id: 'de-a1-u01-v01', target: 'Hallo!', example: 'Hallo, ich bin Mina.', wrong: 'Halo'),
    (
      lesson: 'en-a1-u01-l04',
      id: 'en-a1-u01-v03',
      target: 'Good morning!',
      example: 'Good morning, Mr Rahman!',
      wrong: 'Good mornin',
    ),
  ];
  for (final c in cases) {
    testWidgets('${c.lesson}: nothing gives the word away until Check, then it all comes back', (t) async {
      await t.pumpWidget(_app(TeachLessonScreen(lessonId: c.lesson, title: 'Words'), FakeApi(mode: FakeMode.data)));
      await t.pumpAndSettle();
      // before writing: everything is there
      expect(find.text(c.target), findsOneWidget);
      expect(find.byKey(ValueKey('lt-pron-${c.id}')), findsOneWidget);
      expect(find.text(c.example), findsOneWidget);

      await t.tap(find.byKey(ValueKey('lt-write-${c.id}')));
      await t.pumpAndSettle();
      await _top(t);
      // while writing from memory: hidden
      expect(find.text('• • •'), findsOneWidget);
      expect(find.text(c.target), findsNothing);
      expect(find.byKey(ValueKey('lt-pron-${c.id}')), findsNothing);
      expect(find.byKey(ValueKey('lt-pron-hidden-${c.id}')), findsOneWidget);
      // the card's own Listen / Slow stay
      expect(find.byKey(ValueKey('lt-listen-${c.id}')), findsOneWidget);
      expect(find.byKey(ValueKey('lt-slow-${c.id}')), findsOneWidget);
      await _show(t, find.byKey(ValueKey('lt-example-hidden-${c.id}')));
      expect(find.text(c.example), findsNothing);
      expect(find.byKey(ValueKey('lt-example-${c.id}')), findsNothing);
      expect(find.byKey(ValueKey('lt-example-listen-${c.id}')), findsNothing);

      // press Check (a wrong try still counts as "checked")
      await _top(t);
      await _show(t, find.byKey(ValueKey('lt-type-${c.id}')));
      await t.enterText(find.byKey(ValueKey('lt-type-${c.id}')), c.wrong);
      await _show(t, find.byKey(ValueKey('lt-type-check-${c.id}')));
      await t.tap(find.byKey(ValueKey('lt-type-check-${c.id}')));
      await t.pumpAndSettle();
      await _show(t, find.byKey(ValueKey('lt-example-${c.id}')));
      expect(find.text(c.example), findsOneWidget);
      expect(find.byKey(ValueKey('lt-example-listen-${c.id}')), findsOneWidget);
      expect(find.byKey(ValueKey('lt-example-hidden-${c.id}')), findsNothing);
      await _top(t);
      expect(find.byKey(ValueKey('lt-pron-${c.id}')), findsOneWidget);
      expect(find.byKey(ValueKey('lt-pron-hidden-${c.id}')), findsNothing);
      expect(find.text('• • •'), findsNothing);
    });
  }

  group('lesson bar agrees with the counter', () {
    test('the done screen is not a step; the last step is full', () {
      // 1 card + done
      expect(ltLessonBarValue(0, 2), 1.0);
      expect(ltLessonBarValue(1, 2), 1.0);
      expect(ltLessonBarStep(0, 2), 1);
      // 4 cards + done: card k of 4 = k/4
      expect(ltLessonBarValue(0, 5), 0.25);
      expect(ltLessonBarValue(1, 5), 0.5);
      expect(ltLessonBarValue(3, 5), 1.0);
      expect(ltLessonBarValue(4, 5), 1.0);
      expect(ltLessonBarStep(4, 5), 4);
      expect(ltLessonBarValue(0, 1), 1.0);
    });

    testWidgets('"Card 1 of 1" shows a full bar (was half)', (t) async {
      await t.pumpWidget(
        _app(const TeachLessonScreen(lessonId: 'en-a1-u01-l04', title: 'Words'), FakeApi(mode: FakeMode.data)),
      );
      await t.pumpAndSettle();
      expect(find.text('Card 1 of 1'), findsOneWidget);
      final bar = t.widget<LinearProgressIndicator>(find.byKey(const Key('lt-lesson-bar')));
      expect(bar.value, 1.0);
    });

    testWidgets('"Card 1 of 2" shows half', (t) async {
      await t.pumpWidget(
        _app(const TeachLessonScreen(lessonId: 'de-a1-u01-l04', title: 'Words'), FakeApi(mode: FakeMode.data)),
      );
      await t.pumpAndSettle();
      expect(find.text('Card 1 of 2'), findsOneWidget);
      final bar = t.widget<LinearProgressIndicator>(find.byKey(const Key('lt-lesson-bar')));
      expect(bar.value, 0.5);
    });
  });
}
