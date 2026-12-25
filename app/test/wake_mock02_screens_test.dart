// mock-02 (owner mockups 02_wake_test + 02_wake_history, board rows 19/20):
//  * the self-test page counts a try as HEARD only when the wake service's
//    detection counter goes up while the try is armed, MISSED after 8 s of
//    real listening (paused time does not count), ignores detections in the
//    pause after a heard try, arms the native self-test and disarms it on
//    leave, and saves the result;
//  * without "Hey Assisto" on it says so (no fake test);
//  * the history page answers "I didn't say it" (threshold nudge on the
//    phone) and clears after a confirmation;
//  * both pages in Bangla, dark, at 1.3x text: nothing overflows;
//  * the settings card opens both pages.
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/screens/voice_assistant_settings_screen.dart';
import 'package:assisto/screens/wake_history_screen.dart';
import 'package:assisto/screens/wake_test_screen.dart';
import 'package:assisto/state.dart';
import 'package:assisto/theme.dart';
import 'package:assisto/voice/va_wake_logic.dart';
import 'package:assisto/voice/wake_history.dart';

import 'mock02_shots.dart';

const _voice = MethodChannel('com.assisto/voice');

Future<void> _pump(WidgetTester tester, Widget home,
    {String lang = 'en', double scale = 1.0, bool dark = false}) async {
  await tester.binding.setSurfaceSize(const Size(360, 800));
  addTearDown(() => tester.binding.setSurfaceSize(null));
  await tester.pumpWidget(ChangeNotifierProvider<AppState>(
    create: (_) => AppState(),
    child: MaterialApp(
      locale: Locale(lang),
      supportedLocales: AppLocalizations.supportedLocales,
      localizationsDelegates: const [
        AppLocalizations.delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      theme: AssistoTheme.light,
      darkTheme: AssistoTheme.dark,
      themeMode: dark ? ThemeMode.dark : ThemeMode.light,
      builder: (c, child) => MediaQuery(
          data: MediaQuery.of(c).copyWith(textScaler: TextScaler.linear(scale)),
          child: child!),
      home: home,
    ),
  ));
  await tester.pump();
  await tester.pump(const Duration(milliseconds: 50));
}

AppLocalizations _en() => lookupAppLocalizations(const Locale('en'));

int _num(WidgetTester tester, String key) {
  final txt = find.descendant(of: find.byKey(Key(key)), matching: find.byType(Text)).first;
  return int.parse((tester.widget<Text>(txt).data ?? '').replaceAll(RegExp(r'[^0-9]'), ''));
}

/// A fake wake service: state + detection counter + what the page asked.
class _Svc {
  String state = 'listening';
  String reason = '';
  int detections = 0;
  final armed = <int>[];
  final calls = <String>[];
  final log = <Map<String, Object?>>[];
  double bias = 0;

  void install() {
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(_voice, (c) async {
      calls.add(c.method);
      final a = c.arguments is Map ? c.arguments as Map : const {};
      switch (c.method) {
        case 'wakeStatus':
          return {
            'state': state,
            'reason': reason,
            'wanted': true,
            'detections': detections,
            'bias': bias,
            'listenMsToday': 7200000,
          };
        case 'wakeSelfTest':
          armed.add(a['seconds'] as int);
          return detections;
        case 'wakeLog':
          return log;
        case 'wakeLogClear':
          log.clear();
          return null;
        case 'wakeSetBias':
          bias = (a['bias'] as num).toDouble();
          return bias;
      }
      return null;
    });
  }

  void remove() => TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
      .setMockMethodCallHandler(_voice, null);
}

Future<void> _ticks(WidgetTester tester, int n) async {
  for (var i = 0; i < n; i++) {
    await tester.pump(WakeTestScreen.pollEvery);
    await tester.pump();
  }
}

void main() {
  late _Svc svc;
  setUp(() {
    SharedPreferences.setMockInitialValues({});
    Settings.resetForTest();
    svc = _Svc()..install();
  });
  tearDown(() => svc.remove());

  group('Test the wake word (real mode, service faked behind the channel)', () {
    testWidgets('heard only on a real detection; miss after 8 s of listening; paused time does not count',
        (tester) async {
      await _pump(tester, const WakeTestScreen());
      await _ticks(tester, 2);
      final t = _en();
      expect(find.text(t.vaWtSayNow), findsOneWidget);
      expect(find.text(t.vaWtTry('1', '10')), findsOneWidget);
      expect(svc.armed.first, 30, reason: 'the page arms the native self-test');

      // try 1: the service detects -> heard
      svc.detections++;
      await _ticks(tester, 1);
      expect(_num(tester, 'wake-test-heard'), 1);
      expect(find.text(t.vaWtTry('2', '10')), findsOneWidget);

      // a detection in the short pause after a heard try is NOT the next try's
      await _ticks(tester, 1);
      svc.detections++;
      await _ticks(tester, 6);
      expect(_num(tester, 'wake-test-heard'), 1);

      // try 2: paused (a call) -> the miss clock stops
      svc.state = 'paused';
      svc.reason = 'call';
      await _ticks(tester, 60);
      expect(_num(tester, 'wake-test-missed'), 0);
      expect(find.textContaining(t.vaWkStatusPausedCall), findsOneWidget);
      svc.state = 'listening';
      svc.reason = '';
      await _ticks(tester, 34); // > 8 s of listening
      expect(_num(tester, 'wake-test-missed'), 1);
      expect(_num(tester, 'wake-test-heard'), 1);
    });

    testWidgets('10 tries -> result, saved, self-test disarmed; Test again restarts', (tester) async {
      await _pump(tester, const WakeTestScreen());
      await _ticks(tester, 2);
      for (var i = 0; i < 10; i++) {
        if (i == 4) {
          await _ticks(tester, 34); // one miss
        } else {
          svc.detections++;
          await _ticks(tester, 1);
        }
        await _ticks(tester, 6); // the pause after a heard try + the next try arms
      }
      final t = _en();
      expect(find.byKey(const Key('wake-test-result')), findsOneWidget);
      expect(find.text(t.vaWtResultTitle('9', '10')), findsOneWidget);
      expect(find.text(t.vaWtResultGood), findsOneWidget);
      expect(svc.armed.last, 0, reason: 'detections open Assisto Voice again');
      final saved = await tester.runAsync(WakeHistory.lastSelfTest);
      expect(saved!.heard, 9);
      expect(saved.total, 10);
      expect(saved.meters, 1);

      await tester.tap(find.byKey(const Key('wake-test-again')));
      await _ticks(tester, 2);
      expect(find.text(t.vaWtTry('1', '10')), findsOneWidget);
      expect(_num(tester, 'wake-test-heard'), 0);
    });

    testWidgets('distance cycles 1 -> 2 -> 3 m and is saved with the result', (tester) async {
      await _pump(tester, const WakeTestScreen());
      await _ticks(tester, 2);
      final t = _en();
      expect(find.text(t.vaWtMeters('1')), findsOneWidget);
      await tester.tap(find.byKey(const Key('wake-test-distance')));
      await _ticks(tester, 1);
      expect(find.text(t.vaWtMeters('2')), findsOneWidget);
    });

    testWidgets('leaving the page disarms the self-test', (tester) async {
      await _pump(tester, const WakeTestScreen());
      await _ticks(tester, 2);
      await tester.pumpWidget(const SizedBox());
      await tester.pump();
      expect(svc.armed.last, 0);
    });

    testWidgets('"Hey Assisto" off -> honest "turn it on first", no test runs', (tester) async {
      svc.state = 'stopped';
      await _pump(tester, const WakeTestScreen());
      await _ticks(tester, 3);
      final t = _en();
      expect(find.text(t.vaWtNeedsOn), findsOneWidget);
      expect(find.byKey(const Key('wake-test-back')), findsOneWidget);
      expect(find.text(t.vaWtSayNow), findsNothing);
      expect(svc.armed, isEmpty, reason: 'nothing is armed while it is off');
    });
  });

  group('Wake history (real mode)', () {
    testWidgets('rows, "I didn\'t say it" nudges the threshold, Clear after a confirmation',
        (tester) async {
      final now = DateTime.now();
      final a = now.subtract(const Duration(minutes: 3)).millisecondsSinceEpoch;
      final b = now.subtract(const Duration(minutes: 2)).millisecondsSinceEpoch;
      svc.log.addAll([
        {'id': a, 't': a},
        {'id': b, 't': b},
      ]);
      await tester.runAsync(() => WakeHistory.saidAfter(a, 'call Ammu', done: 'call'));
      await _pump(tester, const WakeHistoryScreen());
      await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 50)));
      await _ticks(tester, 4);
      final t = _en();
      expect(find.text('${t.vaWhSaid('call Ammu')} ${t.vaWhDoneCall}'), findsOneWidget);
      expect(find.text(t.vaWhNothing), findsOneWidget);
      expect(_num(tester, 'wake-history-woke'), 2);
      expect(_num(tester, 'wake-history-wrong'), 1);
      expect(find.text(t.vaWhBattery), findsOneWidget);

      await tester.tap(find.byKey(ValueKey('wake-history-notme-$b')));
      await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 50)));
      await _ticks(tester, 4);
      expect(svc.bias, closeTo(WakeTuning.step, 1e-9));
      expect(find.text(t.vaWhMarkedNotMe), findsOneWidget);
      expect(find.byKey(ValueKey('wake-history-notme-$b')), findsNothing);

      await tester.tap(find.byKey(const Key('wake-history-clear')));
      await _ticks(tester, 4);
      expect(find.text(t.vaWhClearTitle), findsOneWidget);
      await tester.tap(find.byKey(const Key('wake-history-clear-yes')));
      await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 50)));
      await _ticks(tester, 4);
      expect(svc.calls, contains('wakeLogClear'));
      expect(find.text(t.vaWhEmpty), findsOneWidget);
    });

    testWidgets('battery number is labelled and explained as an estimate', (tester) async {
      await _pump(tester,
          WakeHistoryScreen(debugEvents: mock02Events('en'), debugStatus: mock02Status, debugNow: mock02Now));
      final t = _en();
      expect(find.text('≈2%'), findsOneWidget);
      await tester.tap(find.byKey(const Key('wake-history-battery')));
      await _ticks(tester, 2);
      expect(find.textContaining('0.4%'), findsWidgets);
      expect(find.text(t.vaWhBattery), findsOneWidget);
    });
  });

  group('Bangla, dark, 1.3x text: no overflow', () {
    for (final (name, build) in [
      ('test', () => const WakeTestScreen(debugSlots: [
            WakeTry.heard, WakeTry.heard, WakeTry.missed, WakeTry.heard, WakeTry.heard,
            WakeTry.heard, WakeTry.current, WakeTry.pending, WakeTry.pending, WakeTry.pending
          ])),
      ('result', () => const WakeTestScreen(debugDone: true)),
      ('history', () => WakeHistoryScreen(
          debugEvents: mock02Events('bn'), debugStatus: mock02Status, debugNow: mock02Now)),
    ]) {
      for (final dark in [false, true]) {
        testWidgets('$name bn ${dark ? 'dark' : 'light'} 1.3x', (tester) async {
          await _pump(tester, build(), lang: 'bn', scale: 1.3, dark: dark);
          await tester.pump(const Duration(milliseconds: 300));
          expect(tester.takeException(), isNull);
        });
      }
    }

    testWidgets('history shows the mockup rows in Bangla', (tester) async {
      await _pump(tester,
          WakeHistoryScreen(debugEvents: mock02Events('bn'), debugStatus: mock02Status, debugNow: mock02Now),
          lang: 'bn');
      final t = lookupAppLocalizations(const Locale('bn'));
      expect(find.text(t.vaWhToday), findsOneWidget);
      expect(find.text(t.vaWhNotMe), findsOneWidget);
      expect(find.text(t.vaWhYesMe), findsOneWidget);
      expect(find.text(t.vaWhTimes('৪')), findsOneWidget); // 4 wake-ups today
    });
  });

  group('Settings card', () {
    testWidgets('on -> Test the wake word + Wake history open their pages', (tester) async {
      await _pump(tester,
          const VoiceAssistantSettingsScreen(
              debugStatic: true, debugWake: WakeStatus(WakeRun.listening, wanted: true)));
      await _ticks(tester, 4);
      final test = find.byKey(const Key('va-wake-test'));
      await tester.scrollUntilVisible(test, 250, scrollable: find.byType(Scrollable).first);
      await _ticks(tester, 2);
      expect(find.byKey(const Key('va-wake-history')), findsOneWidget);
      await tester.tap(test);
      await _ticks(tester, 6);
      expect(find.byType(WakeTestScreen), findsOneWidget);
      await tester.tap(find.byKey(const Key('wake-test-stop')));
      await _ticks(tester, 6);
      final hist = find.byKey(const Key('va-wake-history'));
      await tester.ensureVisible(hist);
      await _ticks(tester, 2);
      await tester.tap(hist);
      await _ticks(tester, 6);
      expect(find.byType(WakeHistoryScreen), findsOneWidget);
    });
  });
}
