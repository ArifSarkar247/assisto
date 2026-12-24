// rows-18-59 regression (emulator flow kau1, e2e run 51244295402): the
// ongoing-call / emergency-audio notification's button lives in the
// foreground-task isolate, which hands the press to the app with
// FlutterForegroundTask.sendDataToMain. That only arrives when the app
// registered the communication port — and nothing on the call path did, so
// the child's "Stop" (and the call's "Hang up") did nothing on a phone where
// Safe Journey / the train alarm had not run first. A real tap on Stop in the
// emulator's shade left the session live on the server for 30 s.
import 'package:assisto/calls/call_keepalive.dart';
import 'package:flutter_foreground_task/flutter_foreground_task.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('Stop on a borrowed notification reaches the app (port registered)', () async {
    var stops = 0;
    CallKeepAlive.listenHangup(() async => stops++, () async {});
    // what the task isolate does when the notification button is pressed
    FlutterForegroundTask.sendDataToMain(kCallHangupButton);
    await Future<void>.delayed(const Duration(milliseconds: 100));
    expect(stops, 1, reason: 'the Stop press never reached the app');
    await CallKeepAlive.stop();
    // after stop the old handler is gone: a late press does nothing
    FlutterForegroundTask.sendDataToMain(kCallHangupButton);
    await Future<void>.delayed(const Duration(milliseconds: 100));
    expect(stops, 1);
  });

  test('other task data is not mistaken for Stop', () async {
    var stops = 0;
    CallKeepAlive.listenHangup(() async => stops++, () async {});
    FlutterForegroundTask.sendDataToMain('journey_tick');
    await Future<void>.delayed(const Duration(milliseconds: 100));
    expect(stops, 0);
    await CallKeepAlive.stop();
  });
}
