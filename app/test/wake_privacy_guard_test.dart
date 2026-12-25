// e2e-19-54 (board row 19, PRIVACY): "Hey Assisto" wake word.
//
//  * OFF by default (nothing wanted, no disclosure accepted);
//  * sign-out / account deletion turns it OFF: the native microphone service
//    is stopped and the next account on this phone must say yes itself
//    (bug: the mic kept listening after sign-out and the next account
//    inherited the last one's yes);
//  * no audio leaves the phone before the wake word: the native service and
//    its engine have no network, upload or file-write path at all, and the
//    microphone buffer only ever goes into the on-device engine.
import 'dart:io';

import 'package:assisto/voice/va_wake.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

const _voice = MethodChannel('com.assisto/voice');
const _kt = 'android_overlay/app/src/main/kotlin/com/assisto/assisto/voice';

String _code(String path) => File(path)
    .readAsStringSync()
    .split('\n')
    .where((l) => !l.trimLeft().startsWith('//') && !l.trimLeft().startsWith('*'))
    .join('\n');

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  final calls = <String>[];

  setUp(() {
    calls.clear();
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(_voice, (c) async {
      calls.add(c.method);
      return null;
    });
  });

  tearDown(() {
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(_voice, null);
  });

  test('off by default: not wanted, no disclosure, not while locked', () async {
    SharedPreferences.setMockInitialValues({});
    expect(await VaWake.wanted(), isFalse);
    expect(await VaWake.disclosureAccepted(), isFalse);
    expect(await VaWake.lockedOk(), isFalse);
  });

  test('sign-out stops the mic service and forgets this account\'s yes', () async {
    SharedPreferences.setMockInitialValues({
      VaWake.prefKey: true,
      VaWake.disclosureKey: true,
      VaWake.lockedKey: true,
    });
    await VaWake.signOut();
    expect(calls, contains('wakeStop'));
    expect(await VaWake.wanted(), isFalse);
    expect(await VaWake.disclosureAccepted(), isFalse,
        reason: 'the next account must see the disclosure and say yes itself');
    expect(await VaWake.lockedOk(), isFalse);
  });

  test('sign-out never throws when the native half is missing', () async {
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(_voice, (c) async => throw PlatformException(code: 'x'));
    SharedPreferences.setMockInitialValues({VaWake.prefKey: true});
    await VaWake.signOut();
    expect(await VaWake.wanted(), isFalse);
  });

  test('AppState local sign-out calls VaWake.signOut', () {
    final s = File('lib/state.dart').readAsStringSync();
    final start = s.indexOf('Future<void> _signOutLocally()');
    expect(start, greaterThan(0));
    final body = s.substring(start, s.indexOf('Future<void> _step(', start));
    expect(body, contains('VaWake.signOut()'));
  });

  test('no audio leaves the phone before the wake word (code path)', () {
    final svc = _code('$_kt/WakeWordService.kt');
    final eng = _code('$_kt/OwwEngine.kt');
    for (final (name, code) in [('WakeWordService', svc), ('OwwEngine', eng)]) {
      for (final bad in [
        'java.net', 'HttpURLConnection', 'okhttp', 'Socket', 'URL(',
        'FileOutputStream', 'writeBytes', 'MediaRecorder(', 'setOutputFile',
        'sendBroadcast', 'putExtra("audio', 'ContentResolver',
      ]) {
        expect(code.contains(bad), isFalse, reason: '$name must not use $bad');
      }
    }
    // the only reader of the microphone is the 80 ms loop, and the only
    // consumer of what it reads is the on-device engine
    expect(RegExp(r'\.read\(').allMatches(svc).length, 1);
    expect(svc, contains('val n = rec.read(buf, 0, buf.size)'));
    final uses = RegExp(r'\bbuf\b').allMatches(svc).length;
    // declaration, the read, the silence check (2) and engine.push
    expect(uses, lessThanOrEqualTo(5), reason: 'the audio buffer is used somewhere new');
    expect(svc, contains('engine.push(buf, n)'));
    // the engine only READS files (the verified model)
    expect(eng.contains('FileInputStream'), isTrue);
  });

  test('mock-02: the wake history keeps the time only; CI audio is debug-only', () {
    final log = _code('$_kt/WakeLog.kt');
    final feed = _code('$_kt/WakeDebugFeed.kt');
    for (final (name, code) in [('WakeLog', log), ('WakeDebugFeed', feed)]) {
      for (final bad in [
        'java.net', 'HttpURLConnection', 'okhttp', 'Socket', 'URL(',
        'FileOutputStream', 'writeBytes', 'MediaRecorder', 'AudioRecord',
        'sendBroadcast', 'ContentResolver', 'File(',
      ]) {
        expect(code.contains(bad), isFalse, reason: '$name must not use $bad');
      }
    }
    // one history entry = its id + time, nothing else
    final puts = RegExp(r'\.put\("(\w+)"').allMatches(log).map((m) => m.group(1)).toSet();
    expect(puts, {'id', 't'});
    // a release build refuses every CI hook
    expect('return "refused:not_debuggable"'.allMatches(feed).length, 2);
    expect(feed, contains('FLAG_DEBUGGABLE'));
    final svc = _code('$_kt/WakeWordService.kt');
    expect(svc, contains('if (WakeDebugFeed.on) {'));
    // self-test detections are counted, never logged, never open Voice
    expect(log, contains('if (test) return'));
    expect(svc, contains('if (test) return'));
  });

  test('turning it off stops the service at once (native contract)', () {
    final svc = _code('$_kt/WakeWordService.kt');
    final stop = svc.substring(svc.indexOf('fun stop(ctx: Context)'));
    expect(stop.substring(0, 400), contains('stopService'));
    expect(stop.substring(0, 400), contains('putBoolean("wanted", false)'));
    // onDestroy ends the audio loop; the loop releases the recorder
    expect(svc, contains('alive = false'));
    expect(svc, contains('if (rec != null) releaseRec(rec)'));
    // while paused (battery saver, call, user pause) the mic is released
    expect(svc, contains('releaseRec(rec); rec = null; engine.reset()'));
  });
}
