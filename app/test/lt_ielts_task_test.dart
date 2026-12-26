// IELTS-style preparation task (mockup 85, YES with conditions, owner inbox 035):
// the question in English first with the Bangla help behind "Explain in Bangla"
// ("বাংলায় বুঝুন"); the AI feedback button shows the live server price and is
// disabled while the answer box is empty; a live word counter (Bangla digits in
// Bangla); the "not affiliated" line. Fake server only.
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:assisto/ads/ad_banner_slot.dart';
import 'package:assisto/ads/ad_rules.dart' show AdConfig;
import 'package:assisto/ds/ds.dart' show DsButton;
import 'package:assisto/api.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/screens/lp2/teach/teach_api.dart';
import 'package:assisto/screens/lp2/teach/teach_lesson_screen.dart';
import 'package:assisto/state.dart';
import 'package:assisto/theme.dart';
import 'package:assisto/widgets/voice_input.dart';

import 'fake_api.dart';
import 'fake_lpteach.dart';

Widget _app(Widget child, ApiClient api, {String lang = 'en'}) {
  final s = AppState();
  s.api = api;
  s.locale = Locale(lang);
  s.loading = false;
  return ChangeNotifierProvider<AppState>.value(
    value: s,
    child: MaterialApp(
      locale: Locale(lang),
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

  Widget screen() => const TeachLessonScreen(lessonId: 'iel-p1-u07-l09', title: 'Task 2', debugAtTask: true);

  testWidgets('English question first, Bangla help behind the toggle, priced AI button, live word count', (t) async {
    await t.pumpWidget(_app(screen(), FakeApi(mode: FakeMode.data)));
    await t.pumpAndSettle();
    expect(find.byKey(const Key('lt-task-en')), findsOneWidget);
    expect(find.textContaining('To what extent do you agree?'), findsOneWidget);
    expect(find.byKey(const Key('lt-task-bn')), findsNothing);
    await t.tap(find.byKey(const Key('lt-task-bangla')));
    await t.pumpAndSettle();
    expect(find.byKey(const Key('lt-task-bn')), findsOneWidget);
    await _show(t, find.byKey(const Key('lt-task-ai')));
    expect(find.text('AI feedback · 3 credits'), findsOneWidget);
    expect(t.widget<DsButton>(find.byKey(const Key('lt-task-ai'))).onPressed, isNull);
    expect(find.text('0 words · at least 250'), findsOneWidget);
    await t.enterText(find.byKey(const Key('lt-task-text')), 'Young people use phones a lot');
    await t.pumpAndSettle();
    expect(find.text('6 words · at least 250'), findsOneWidget);
    expect(t.widget<DsButton>(find.byKey(const Key('lt-task-ai'))).onPressed, isNotNull);
    await _show(t, find.byKey(const Key('lt-task-affiliation')));
    expect(find.text("Assisto's own practice; not affiliated with the IELTS test owners."), findsOneWidget);
  });

  testWidgets('Bangla: the toggle says বাংলায় বুঝুন, the price and the word count use Bangla digits', (t) async {
    await t.pumpWidget(_app(screen(), FakeApi(mode: FakeMode.data, lang: 'bn'), lang: 'bn'));
    await t.pumpAndSettle();
    expect(find.text('বাংলায় বুঝুন'), findsOneWidget);
    await t.enterText(find.byKey(const Key('lt-task-text')), 'Young people use phones a lot');
    await t.pumpAndSettle();
    await _show(t, find.byKey(const Key('lt-task-ai')));
    expect(find.text('AI মতামত · ৩ ক্রেডিট'), findsOneWidget);
    expect(find.textContaining('৬'), findsWidgets);
  });

  testWidgets('without the AI feedback the button is not there', (t) async {
    await t.pumpWidget(_app(
        const TeachLessonScreen(lessonId: 'iel-p1-u07-l09', title: 'Task 2', debugAtTask: true, showAiFeedback: false),
        FakeApi(mode: FakeMode.data)));
    await t.pumpAndSettle();
    expect(find.byKey(const Key('lt-task-ai')), findsNothing);
  });
}
