import 'package:flutter_foreground_task/flutter_foreground_task.dart';

import 'call_log.dart';
import 'call_native.dart'; // callpip

/// play-fgs: id of the ongoing-call notification's "Hang up" button.
const String kCallHangupButton = 'call_hangup';

/// Task-isolate entry point for the call keep-alive: it only forwards the
/// notification's Hang up button to the app (the call lives in the app).
@pragma('vm:entry-point')
void callKeepAliveStartCallback() {
  FlutterForegroundTask.setTaskHandler(_CallKeepAliveHandler());
}

class _CallKeepAliveHandler extends TaskHandler {
  @override
  Future<void> onStart(DateTime timestamp, TaskStarter starter) async {}

  @override
  void onRepeatEvent(DateTime timestamp) {}

  @override
  Future<void> onDestroy(DateTime timestamp, bool isTimeout) async {}

  @override
  void onNotificationButtonPressed(String id) {
    if (id == kCallHangupButton) {
      FlutterForegroundTask.sendDataToMain(kCallHangupButton);
    }
  }
}

/// Keeps the microphone working when the user leaves the app during a call
/// (Android 11+ blocks background mic access without a foreground service).
/// Reuses the app's existing flutter_foreground_task service (declared in the
/// manifest with type microphone|location for voice SOS) with type
/// MICROPHONE only, started while Assisto is on screen (Android 14 rule) and
/// stopped when the call ends. If voice SOS already runs the service, the
/// mic is already covered and we leave it alone. Every step crash-guarded.
class CallKeepAlive {
  CallKeepAlive._();
  static bool _ours = false;
  static bool _busy = false;
  static bool _stopAsked = false;
  static const int serviceId = 4711;

  /// kidaudio: true while OUR ongoing-call notification is up (the child
  /// emergency audio contract checks it before any audio starts).
  static bool get isOurs => _ours;

  /// play-fgs: what the notification's Hang up button does (the call screen
  /// passes its own hang-up). Cleared on stop.
  static Future<void> Function()? _onHangup;

  /// rows-18-59 (emulator flow kau1, run 51244295402): the task isolate's
  /// sendDataToMain reaches the app ONLY through the port this registers.
  /// Nothing on the call path registered it (only Safe Journey / the train
  /// alarm did), so in a normal session the notification's Hang up — and
  /// the child's emergency-audio Stop — did nothing at all. Re-registering
  /// is safe: the data callbacks are kept.
  static void _port() {
    try {
      FlutterForegroundTask.initCommunicationPort();
    } catch (e) {
      callLog('keepalive#port', e);
    }
  }

  static void _onData(Object data) {
    if (data == kCallHangupButton) {
      final h = _onHangup;
      if (h != null) h().catchError((Object e) => callLog('keepalive#hangup', e));
    }
  }

  static Future<void> start({
    required String channelName,
    required String title,
    required String text,
    String hangupLabel = 'Hang up',
    Future<void> Function()? onHangup,
    String? returnLabel,
    DateTime? since,
  }) async {
    if (onHangup != null) _onHangup = onHangup;
    if (_ours) {
      // callpip: the call connected after the service started -> the
      // notification gets its running timer (once)
      if (since != null && _decoSince == null && _decoReturn != null) {
        _decoSince = since;
        await _decorate();
      }
      return;
    }
    if (_busy) return;
    _busy = true;
    _stopAsked = false;
    try {
      if (await FlutterForegroundTask.isRunningService) return; // SOS has it
      FlutterForegroundTask.init(
        androidNotificationOptions: AndroidNotificationOptions(
          channelId: channelId,
          channelName: channelName,
          channelImportance: NotificationChannelImportance.LOW,
          priority: NotificationPriority.LOW,
          onlyAlertOnce: true,
        ),
        iosNotificationOptions: const IOSNotificationOptions(),
        foregroundTaskOptions: ForegroundTaskOptions(
          eventAction: ForegroundTaskEventAction.nothing(),
          autoRunOnBoot: false,
          allowWakeLock: true,
          allowWifiLock: true,
        ),
      );
      final r = await FlutterForegroundTask.startService(
        serviceId: serviceId,
        serviceTypes: const [ForegroundServiceTypes.microphone],
        notificationTitle: title,
        notificationText: text,
        notificationButtons: [
          NotificationButton(id: kCallHangupButton, text: hangupLabel),
        ],
        callback: callKeepAliveStartCallback,
      );
      if (r is ServiceRequestSuccess) {
        _port();
        FlutterForegroundTask.removeTaskDataCallback(_onData);
        FlutterForegroundTask.addTaskDataCallback(_onData);
      }
      _ours = r is ServiceRequestSuccess;
      if (_ours && returnLabel != null) {
        _decoTitle = title;
        _decoText = text;
        _decoReturn = returnLabel;
        _decoEnd = hangupLabel;
        _decoSince = since;
        await _decorate();
      }
      if (_ours && _stopAsked) {
        _busy = false;
        await stop();
      }
    } catch (e) {
      callLog('keepalive#start', e);
    } finally {
      _busy = false;
    }
  }

  // callpip: "Return to call" + "End call" on OUR ongoing-call notification
  static String? _decoTitle, _decoText, _decoReturn, _decoEnd;
  static DateTime? _decoSince;

  static Future<void> _decorate() async {
    final ret = _decoReturn;
    if (!_ours || ret == null) return;
    try {
      await CallNative.decorateOngoing(
        id: serviceId,
        channelId: channelId,
        title: _decoTitle ?? '',
        text: _decoText ?? '',
        returnLabel: ret,
        endLabel: _decoEnd ?? 'End call',
        endButtonId: kCallHangupButton,
        since: _decoSince,
      );
    } catch (e) {
      callLog('keepalive#decorate', e);
    }
  }

  static const String channelId = 'assisto_call_ongoing';

  /// kidaudio: when ANOTHER service's notification (voice SOS / journey)
  /// carried the emergency-audio notice + Stop, [listenHangup] wires its
  /// forwarded Stop here and [stop] puts that notification back.
  static Future<void> Function()? _restoreForeign;

  static void listenHangup(Future<void> Function() onHangup,
      Future<void> Function() restore) {
    _onHangup = onHangup;
    _restoreForeign = restore;
    try {
      _port();
      FlutterForegroundTask.removeTaskDataCallback(_onData);
      FlutterForegroundTask.addTaskDataCallback(_onData);
    } catch (e) {
      callLog('keepalive#listen', e);
    }
  }

  static Future<void> stop() async {
    _onHangup = null;
    try {
      FlutterForegroundTask.removeTaskDataCallback(_onData);
    } catch (_) {}
    final restore = _restoreForeign;
    _restoreForeign = null;
    if (restore != null) {
      try {
        await restore();
      } catch (e) {
        callLog('keepalive#restore', e);
      }
    }
    if (_busy) _stopAsked = true;
    _decoTitle = _decoText = _decoReturn = _decoEnd = null;
    _decoSince = null;
    if (!_ours) return;
    _ours = false;
    try {
      await FlutterForegroundTask.stopService();
    } catch (e) {
      callLog('keepalive#stop', e);
    }
  }
}
