import 'dart:async';

import 'package:flutter/widgets.dart';

import '../calls/call_controller.dart';
import '../calls/call_log.dart';
import '../calls/media_ext.dart';
import '../calls/screen_share.dart';
import '../realtime/realtime_transport.dart';
import 'remote_support_api.dart';
import 'screen_guard.dart';

/// One pointer hint from the helper, drawn on HER phone (x, y = 0..1).
class GuideMark {
  const GuideMark(this.kind, this.x, this.y);
  final String kind; // arrow | circle | tap
  final double x;
  final double y;
}

/// remote support (mockup 04), HER side of the 1:1 call that carries her
/// screen. The call screen (CircleCallScreen with remoteSupportId) owns one:
///   * her "Yes, show" on 04_remote_ask WAS the consent sheet, so the call's
///     screen share starts at once when the call is live (Android's own
///     MediaProjection dialog still asks — every time);
///   * the call is linked to the session (it ends with the call);
///   * while she shares, [ScreenGuard] blacks out money / bank / password
///     apps (track disabled = black frames) and reports only "covered";
///   * the helper's arrows arrive as `support.guide` and are drawn by the
///     call screen while Assisto is visible ([marks]);
///   * stopping the share or ending the call ends the session.
/// See + draw arrows + talk ONLY — nothing here can tap for the helper.
class RemoteCallBridge extends ChangeNotifier {
  RemoteCallBridge({
    required this.sessionId,
    required this.call,
    required this.api,
    this.transport,
    ForegroundSource? source,
    ScreenShareController? share,
  }) : source = source ?? const NativeForegroundSource(),
       _share = share {
    call.addListener(_onCall);
    _sub = transport?.events.listen(_onEvent);
    _share?.addListener(_onShare);
    _onCall();
  }

  static final Expando<RemoteCallBridge> _byCall = Expando<RemoteCallBridge>(
    'remote-support',
  );

  /// The bridge of [call], if this call carries a remote-support screen
  /// (it outlives the call screen: minimize / PiP / re-open).
  static RemoteCallBridge? of(CallController call) {
    final b = _byCall[call];
    return b == null || b._disposed ? null : b;
  }

  /// Creates (once) the bridge for [call].
  static RemoteCallBridge register(
    CallController call, {
    required int sessionId,
    required RemoteSupportApi api,
    PollRealtimeTransport? transport,
  }) {
    final have = of(call);
    if (have != null) return have;
    final b = RemoteCallBridge(
      sessionId: sessionId,
      call: call,
      api: api,
      transport: transport,
    );
    _byCall[call] = b;
    return b;
  }

  final int sessionId;
  final CallController call;
  final RemoteSupportApi api;
  final PollRealtimeTransport? transport;
  final ForegroundSource source;
  ScreenShareController? _share;
  StreamSubscription<RealtimeEvent>? _sub;
  AppLifecycleListener? _life;

  ScreenGuard? guard;
  bool _linked = false;
  bool _started = false;
  bool _ended = false;
  bool _disposed = false;

  /// The helper's current marks (cleared by a "clear" hint).
  final List<GuideMark> marks = [];

  /// The call screen hands over the ONE screen-share controller of the call.
  void attachShare(ScreenShareController? ss) {
    if (identical(ss, _share)) return;
    _share?.removeListener(_onShare);
    _share = ss;
    ss?.addListener(_onShare);
    _onShare();
  }

  /// true = the call screen must NOT show its own consent sheet (her yes on
  /// the remote-support page already explained everything) — it confirms.
  bool get skipOwnConsent => true;

  void _onCall() {
    if (_disposed) return;
    final id = call.callId;
    if (!_linked && id != null && call.isLive) {
      _linked = true;
      unawaited(
        api.linkCall(sessionId, id).catchError((Object e) {
          callLog('remote_bridge#1', e);
          return <String, dynamic>{};
        }),
      );
    }
    if (call.isLive && !_started) {
      final ss = _share;
      if (ss != null && ss.state == ScreenShareState.idle) {
        _started = true;
        unawaited(ss.request());
      }
    }
    if (call.isEnded) {
      unawaited(_end());
      Future<void>.microtask(dispose); // the call is over: nothing to bridge
    }
  }

  void _onShare() {
    final ss = _share;
    if (ss == null || _disposed) return;
    if (ss.state == ScreenShareState.consent) {
      unawaited(ss.confirm()); // her yes was on 04_remote_ask
    } else if (ss.sharing) {
      _startGuard();
    } else if (ss.state == ScreenShareState.idle && guard != null) {
      // she stopped sharing (red bar, notification, Android): session over
      unawaited(_end());
    }
  }

  void _startGuard() {
    if (guard != null) return;
    final media = call.media;
    final g = ScreenGuard(
      source: source,
      setCovered: (c) async {
        if (media is ScreenCoverMedia) {
          await (media as ScreenCoverMedia).setScreenCovered(c);
        }
      },
      report: (c) => api.screenCovered(sessionId, c),
    );
    guard = g;
    _life = AppLifecycleListener(
      onStateChange: (s) {
        g.assistoInFront = s == AppLifecycleState.resumed;
        unawaited(g.check());
      },
    );
    unawaited(g.start());
    notifyListeners();
  }

  void _onEvent(RealtimeEvent e) {
    if (_disposed || !e.topic.startsWith('support.')) return;
    if ('${e.payload['session_id']}' != '$sessionId') return;
    if (e.topic == 'support.guide') {
      final kind = '${e.payload['kind'] ?? ''}';
      if (kind == 'clear') {
        marks.clear();
      } else {
        final x = (e.payload['x'] as num?)?.toDouble();
        final y = (e.payload['y'] as num?)?.toDouble();
        if (x == null || y == null) return;
        marks
          ..add(GuideMark(kind, x, y))
          ..removeRange(0, marks.length > 6 ? marks.length - 6 : 0);
      }
      notifyListeners();
    } else if (e.topic == 'support.state') {
      if ('${e.payload['state']}' == 'closed') {
        // the helper ended it (or the time is up): stop sharing at once
        unawaited(_share?.stop());
        unawaited(_end(callApi: false));
      }
    }
  }

  Future<void> _end({bool callApi = true}) async {
    if (_ended) return;
    _ended = true;
    await guard?.stop();
    if (callApi) {
      try {
        await api.end(sessionId);
      } catch (e) {
        callLog('remote_bridge#2', e);
      }
    }
    if (!_disposed) notifyListeners();
  }

  @override
  void dispose() {
    if (_disposed) return;
    _disposed = true;
    call.removeListener(_onCall);
    _share?.removeListener(_onShare);
    _sub?.cancel();
    _life?.dispose();
    guard?.dispose();
    if (!_ended) unawaited(_end());
    super.dispose();
  }
}
