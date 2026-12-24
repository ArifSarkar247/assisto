// mock-02 (board rows 19/20): "Hey Assisto" self-test + wake history logic.
//  * the self-test run: 10 tries, heard / missed, grade;
//  * "I didn't say it" only nudges the threshold on this phone, capped;
//  * the battery number is an ESTIMATE with an honest floor ('<1%', '0%');
//  * history = native detections (time only) + this app's notes, 7 days;
//  * Assisto Voice after a wake-up writes the first command (or "nothing");
//  * Clear history and sign-out wipe it; tuning goes back to 0 on sign-out.
import 'dart:convert';
import 'dart:io';

import 'package:assisto/state.dart';
import 'package:assisto/voice/va_wake.dart';
import 'package:assisto/voice/va_wake_logic.dart';
import 'package:assisto/voice/voice_intents.dart' show VaAction;
import 'package:assisto/voice/wake_history.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

const _voice = MethodChannel('com.assisto/voice');

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  group('WakeSelfTestRun', () {
    test('10 tries, current moves on, counts and grade', () {
      final r = WakeSelfTestRun();
      expect(r.slots.first, WakeTry.current);
      expect(r.tryNo, 1);
      r.heardNow();
      r.heardNow();
      r.missedNow();
      expect(r.slots.take(4).toList(),
          [WakeTry.heard, WakeTry.heard, WakeTry.missed, WakeTry.current]);
      expect(r.tryNo, 4);
      for (var i = 0; i < 7; i++) {
        r.heardNow();
      }
      expect(r.done, isTrue);
      expect(r.heard, 9);
      expect(r.missed, 1);
      expect(r.grade, 'good');
      r.heardNow(); // ignored after the 10th try
      expect(r.heard, 9);
      expect(r.tryNo, 10);
    });

    test('grades: 6-8 ok, below 6 bad', () {
      WakeSelfTestRun run(int heard) {
        final r = WakeSelfTestRun();
        for (var i = 0; i < 10; i++) {
          i < heard ? r.heardNow() : r.missedNow();
        }
        return r;
      }

      expect(run(8).grade, 'ok');
      expect(run(6).grade, 'ok');
      expect(run(5).grade, 'bad');
      expect(run(10).grade, 'good');
    });

    test('result round-trips; junk is ignored', () {
      final r = WakeSelfTestResult(9, 10, 2, DateTime(2026, 12, 23, 21));
      final back = WakeSelfTestResult.fromJson(jsonDecode(jsonEncode(r.toJson())));
      expect(back!.heard, 9);
      expect(back.meters, 2);
      expect(WakeSelfTestResult.fromJson({'heard': 'x'}), isNull);
      expect(WakeSelfTestResult.fromJson(null), isNull);
    });
  });

  group('WakeTuning (local only, capped)', () {
    test('not me raises a step, me gives back half, never below 0 or above the cap', () {
      expect(WakeTuning.next(0, WakeVerdict.notMe), closeTo(0.006, 1e-9));
      expect(WakeTuning.next(0.006, WakeVerdict.me), closeTo(0.003, 1e-9));
      expect(WakeTuning.next(0, WakeVerdict.me), 0);
      var b = 0.0;
      for (var i = 0; i < 50; i++) {
        b = WakeTuning.next(b, WakeVerdict.notMe);
      }
      expect(b, WakeTuning.max);
      expect(WakeTuning.next(0.01, WakeVerdict.none), 0.01);
    });

    test('the native side caps and adds the nudge to the model threshold', () {
      final kt = File('android_overlay/app/src/main/kotlin/com/assisto/assisto/voice/WakeLog.kt')
          .readAsStringSync();
      expect(kt, contains('const val MAX_BIAS = 0.03f'));
      expect(kt, contains('(base + bias.coerceIn(0f, MAX_BIAS)).coerceAtMost(0.995f)'));
      final svc = File('android_overlay/app/src/main/kotlin/com/assisto/assisto/voice/WakeWordService.kt')
          .readAsStringSync();
      expect(svc, contains('WakeLog.effectiveThreshold(threshold, WakeLog.bias(this))'));
    });
  });

  group('owner conditions (inbox 003): 7 days, never audio', () {
    const kt = 'android_overlay/app/src/main/kotlin/com/assisto/assisto/voice';
    String code(String p) => File(p)
        .readAsStringSync()
        .split('\n')
        .where((l) => !l.trimLeft().startsWith('//') && !l.trimLeft().startsWith('*'))
        .join('\n');

    test('the native log keeps 7 days and prunes on every read and write', () {
      final log = code('$kt/WakeLog.kt');
      expect(log, contains('const val KEEP_MS = 7L * 24 * 3600_000L'));
      expect(WakeHistory.keep, const Duration(days: 7));
      // detected() and list() both go through pruned()
      expect(RegExp(r'pruned\(ctx, ').allMatches(log).length, greaterThanOrEqualTo(2));
      expect(log, contains('now - t < KEEP_MS'));
    });

    test('no audio is ever written to disk or sent: history code has no file / network / recorder path', () {
      final log = code('$kt/WakeLog.kt');
      final feed = code('$kt/WakeDebugFeed.kt');
      // a detection is logged from (context, test flag) only — no samples
      expect(log, contains('fun detected(ctx: Context, test: Boolean)'));
      expect(log.contains('ShortArray'), isFalse);
      expect(log.contains('ByteArray'), isFalse);
      // CI clips live in memory only (a queue), never in prefs or files
      expect(feed.contains('prefs'), isFalse);
      expect(feed.contains('SharedPreferences'), isFalse);
      for (final f in [
        'lib/voice/wake_history.dart',
        'lib/screens/wake_test_screen.dart',
        'lib/screens/wake_history_screen.dart',
      ]) {
        final d = code(f);
        for (final bad in [
          'dart:io', 'package:http', 'path_provider', 'File(', 'package:record', 'Recorder',
          'api.post', 'api.getJson', 'Uint8List',
        ]) {
          expect(d.contains(bad), isFalse, reason: '$f must not use $bad');
        }
      }
    });
  });

  group('WakeBattery (estimate)', () {
    test('labels', () {
      expect(WakeBattery.label(0, 0), '0%');
      expect(WakeBattery.label(30 * 60000, 1), '<1%');
      // 4 h 50 min + 4 wake-ups ~ 2 %
      expect(WakeBattery.label(17400000, 4), '≈2%');
      expect(WakeBattery.estimate(3600000, 0), closeTo(WakeBattery.pctPerHour, 1e-9));
    });
  });

  group('merge / group / stats', () {
    final now = DateTime(2026, 12, 23, 22);
    int ms(DateTime d) => d.millisecondsSinceEpoch;
    final native = <Map<Object?, Object?>>[
      {'id': ms(DateTime(2026, 12, 23, 8, 2)), 't': ms(DateTime(2026, 12, 23, 8, 2))},
      {'id': ms(DateTime(2026, 12, 23, 16, 5)), 't': ms(DateTime(2026, 12, 23, 16, 5))},
      {'id': ms(DateTime(2026, 12, 22, 9)), 't': ms(DateTime(2026, 12, 22, 9))},
      {'id': ms(DateTime(2026, 12, 10, 9)), 't': ms(DateTime(2026, 12, 10, 9))}, // > 7 days
      {'id': 'bad', 't': 1},
    ];
    final notes = {
      '${ms(DateTime(2026, 12, 23, 8, 2))}': <String, Object?>{'s': 'weather today', 'd': ''},
      '${ms(DateTime(2026, 12, 22, 9))}': <String, Object?>{'s': '', 'v': 'not_me'},
    };

    test('7-day window, notes applied, newest first', () {
      final ev = WakeHistory.merge(native, notes, now);
      expect(ev.length, 3);
      expect(ev.first.at, DateTime(2026, 12, 23, 16, 5));
      expect(ev.first.asks, isTrue);
      expect(ev[1].said, 'weather today');
      expect(ev[1].maybeWrong, isFalse);
      expect(ev[2].verdict, WakeVerdict.notMe);
      expect(ev[2].maybeWrong, isTrue);
      expect(ev[2].asks, isFalse);
    });

    test('grouped by day, newest day first; today counts', () {
      final ev = WakeHistory.merge(native, notes, now);
      final days = WakeDay.group(ev);
      expect(days.map((d) => d.day).toList(), [DateTime(2026, 12, 23), DateTime(2026, 12, 22)]);
      expect(days.first.events.length, 2);
      final s = WakeTodayStats.of(ev, now);
      expect(s.woke, 2);
      expect(s.maybeWrong, 1);
    });

    test('"Yes, me" is not maybe wrong', () {
      final e = WakeEvent(1, now, verdict: WakeVerdict.me);
      expect(e.maybeWrong, isFalse);
      expect(e.asks, isFalse);
    });
  });

  group('store on the phone (native mocked)', () {
    late List<Map<String, Object?>> log;
    late List<MethodCall> calls;
    var bias = 0.0;

    setUp(() {
      SharedPreferences.setMockInitialValues({});
      Settings.resetForTest();
      calls = [];
      bias = 0;
      log = [];
      TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
          .setMockMethodCallHandler(_voice, (c) async {
        calls.add(c);
        switch (c.method) {
          case 'wakeLog':
            return log;
          case 'wakeLogClear':
            log.clear();
            return null;
          case 'wakeSetBias':
            bias = ((c.arguments as Map)['bias'] as num).toDouble().clamp(0.0, 0.03).toDouble();
            return bias;
          case 'wakeStatus':
            return {'state': 'listening', 'bias': bias, 'detections': 0};
        }
        return null;
      });
    });

    tearDown(() {
      TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
          .setMockMethodCallHandler(_voice, null);
    });

    test('Assisto Voice after a wake-up: first command kept, with what it did', () async {
      final t = DateTime.now().millisecondsSinceEpoch - 5000;
      log.add({'id': t, 't': t});
      final id = await WakeHistory.claimRecent();
      expect(id, t);
      await WakeSession.begin(id);
      await WakeSession.said('call Ammu', VaAction.call, true);
      await WakeSession.said('second thing', VaAction.unknown, true); // ignored
      await WakeSession.end(); // nothing left to close
      final ev = await WakeHistory.load();
      expect(ev.single.said, 'call Ammu');
      expect(ev.single.done, 'call');
      // already followed up -> not claimed again
      expect(await WakeHistory.claimRecent(), isNull);
    });

    test('closed without a command -> "heard nothing"; old wake-ups are not claimed', () async {
      final old = DateTime.now().millisecondsSinceEpoch - 5 * 60000;
      log.add({'id': old, 't': old});
      expect(await WakeHistory.claimRecent(), isNull, reason: 'older than the claim window');
      final t = DateTime.now().millisecondsSinceEpoch - 1000;
      log.add({'id': t, 't': t});
      await WakeSession.begin(await WakeHistory.claimRecent());
      await WakeSession.end();
      final ev = await WakeHistory.load();
      expect(ev.first.id, t);
      expect(ev.first.heardSomething, isFalse);
      expect(ev.first.asks, isTrue);
      // a stray end() later must not overwrite anything
      await WakeHistory.saidAfter(t, 'late words');
      await WakeHistory.nothingAfter(t);
      expect((await WakeHistory.load()).first.said, 'late words');
    });

    test('"I didn\'t say it" saves the answer and nudges the threshold on the phone only', () async {
      final t = DateTime.now().millisecondsSinceEpoch - 1000;
      log.add({'id': t, 't': t});
      final got = await WakeHistory.answer(t, WakeVerdict.notMe);
      expect(got, closeTo(0.006, 1e-9));
      expect(calls.where((c) => c.method == 'wakeSetBias').length, 1);
      expect((await WakeHistory.load()).first.verdict, WakeVerdict.notMe);
      await WakeHistory.answer(t, WakeVerdict.me);
      expect(bias, closeTo(0.003, 1e-9));
    });

    test('a very long command is cut with an ellipsis (no wall of text kept)', () async {
      final t = DateTime.now().millisecondsSinceEpoch - 1000;
      log.add({'id': t, 't': t});
      await WakeHistory.saidAfter(t, 'x' * 500);
      final s = (await WakeHistory.load()).first.said;
      expect(s.length, 120);
      expect(s.endsWith('…'), isTrue);
    });

    test('Clear history wipes the native log and the notes; tuning stays', () async {
      final t = DateTime.now().millisecondsSinceEpoch - 1000;
      log.add({'id': t, 't': t});
      await WakeHistory.saidAfter(t, 'weather');
      await WakeHistory.answer(t, WakeVerdict.notMe);
      await WakeHistory.clear();
      expect(calls.map((c) => c.method), contains('wakeLogClear'));
      expect(await WakeHistory.load(), isEmpty);
      expect(await Settings.getString(WakeHistory.notesKey), isNull);
      expect(bias, greaterThan(0));
    });

    test('sign-out: history, notes, self-test result and tuning are gone', () async {
      final t = DateTime.now().millisecondsSinceEpoch - 1000;
      log.add({'id': t, 't': t});
      await WakeHistory.saidAfter(t, 'weather');
      await WakeHistory.saveSelfTest(WakeSelfTestResult(10, 10, 1, DateTime.now()));
      await WakeHistory.answer(t, WakeVerdict.notMe);
      await VaWake.signOut();
      expect(calls.map((c) => c.method), containsAll(['wakeStop', 'wakeLogClear']));
      expect(await WakeHistory.load(), isEmpty);
      expect(await WakeHistory.lastSelfTest(), isNull);
      expect(bias, 0);
    });

    test('owner condition: notes older than 7 days are deleted by themselves', () async {
      final old = DateTime.now().subtract(const Duration(days: 8)).millisecondsSinceEpoch;
      final fresh = DateTime.now().millisecondsSinceEpoch - 1000;
      await WakeHistory.saidAfter(old, 'old words');
      await WakeHistory.saidAfter(fresh, 'new words'); // any write prunes
      final raw = await Settings.getString(WakeHistory.notesKey);
      expect(raw, isNot(contains('old words')));
      expect(raw, contains('new words'));
      // and the native log of an 8-day-old wake-up never shows
      log.add({'id': old, 't': old});
      log.add({'id': fresh, 't': fresh});
      final ev = await WakeHistory.load();
      expect(ev.map((e) => e.id), [fresh]);
    });

    test('WakeStatus reads the new native fields', () {
      final s = WakeStatus.fromNative({
        'state': 'listening',
        'detections': 7,
        'bias': 0.012,
        'listenMsToday': 3600000,
      });
      expect(s.detections, 7);
      expect(s.bias, closeTo(0.012, 1e-9));
      expect(s.listenMsToday, 3600000);
      expect(WakeStatus.fromNative({'state': 'listening'}).detections, 0);
    });
  });
}
