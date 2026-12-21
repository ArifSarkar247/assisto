import 'dart:async';
import 'dart:math';

import 'package:flutter/foundation.dart';
import '../api.dart' show ApiException;
import '../audio/audio_route_service.dart' show AudioRoute, isHeadset;
import '../services/error_kind.dart';
import 'call_log.dart';
import 'call_net_policy.dart';
import 'call_video_profile.dart'; // calls-quality

export '../audio/audio_route_service.dart' show AudioRoute;
export 'call_net_policy.dart' show MediaPlan, CallNetPolicy, NetTier;

/// REAL 1:1 call state machine (c2-calls). Pure Dart: media, signalling and
/// sounds are injected, so it is unit-tested with fakes and driven in the app
/// by flutter_webrtc ([WebRtcCallMedia]) + the server ([ApiCallSignaling]).
///
/// Phases (mirrors backend core/logic/call_signal.py):
///   starting -> calling -> ringing -> accepted -> connected (<-> reconnecting)
///   -> ended(reason)
/// The caller hears ringback ONLY in `ringing` (the callee's phone confirmed
/// it rings). `connected` is entered ONLY when ICE really connects — there is
/// no other path to it. A media failure ends the call as `failed` / `media`.
enum CallPhase {
  starting,
  calling,
  ringing,
  accepted,
  connected,
  reconnecting,
  ended
}

/// Why a call ended (server end_reason + client-only reasons).
enum CallEndReason {
  none,
  hangup,
  noAnswer,
  busy,
  declined,
  offline,
  canceled,
  failed,
  lost,
  // client-side
  connectFailed, // x1: never reached ICE connected within the timeout
  mediaDenied, // mic / camera permission refused
  mediaError, // getUserMedia / RTCPeerConnection failed
  serverBusy, // TURN/box throttled
  unavailable, // callee switched off calls / blocked (neutral)
  upgrade, // video needs Premium (server gate)
  network, // could not reach our server
  serverError, // rt2: our server ANSWERED with a 5xx (not the user's internet)
}

CallEndReason endReasonFromServer(String s) {
  switch (s) {
    case 'hangup':
      return CallEndReason.hangup;
    case 'no_answer':
      return CallEndReason.noAnswer;
    case 'busy':
      return CallEndReason.busy;
    case 'declined':
      return CallEndReason.declined;
    case 'offline':
      return CallEndReason.offline;
    case 'canceled':
      return CallEndReason.canceled;
    case 'failed':
      return CallEndReason.failed;
    case 'lost':
      return CallEndReason.lost;
    default:
      return s.isEmpty ? CallEndReason.none : CallEndReason.hangup;
  }
}

CallPhase phaseFromServer(String s) {
  switch (s) {
    case 'calling':
      return CallPhase.calling;
    case 'ringing':
      return CallPhase.ringing;
    case 'accepted':
      return CallPhase.accepted;
    case 'connected':
      return CallPhase.connected;
    case 'reconnecting':
      return CallPhase.reconnecting;
    default:
      return CallPhase.ended;
  }
}

enum CallQuality { unknown, good, fair, poor }

/// b1-calls: one getStats() sample of the pair in use. Every field is
/// optional (an OEM libwebrtc may not report it); only reported numbers are
/// judged, so a missing value can never make a call look bad.
class MediaStats {
  const MediaStats(
      {this.rttMs,
      this.lossPct,
      this.jitterMs,
      this.availableKbps,
      this.relayed = false,
      this.bytesSent,
      this.bytesReceived,
      this.audioPacketsIn,
      this.audioBytesIn,
      this.videoFramesDecoded,
      this.videoFramesEncoded,
      this.videoPacketsSent});
  final double? rttMs;
  final double? lossPct;
  final double? jitterMs;

  /// availableOutgoingBitrate of the selected candidate pair (kbit/s).
  final double? availableKbps;
  final bool relayed;

  /// callsbar: bytes sent / received on the transport so far (cumulative,
  /// all media + RTCP) — "this call used ~X MB". null = not reported.
  final int? bytesSent;
  final int? bytesReceived;

  /// gatefix: what actually ARRIVED from the other side (inbound-rtp,
  /// cumulative): audio packets / payload bytes and decoded video frames.
  /// Media flowing, not just ICE connected. null = not reported.
  final int? audioPacketsIn;
  final int? audioBytesIn;
  final int? videoFramesDecoded;

  /// gatefix: my OUTBOUND video (outbound-rtp): frames encoded, packets sent.
  final int? videoFramesEncoded;
  final int? videoPacketsSent;

  CallQuality get quality => qualityFor();

  /// Good / Fair / Poor (WhatsApp-like thresholds). Video needs more
  /// bandwidth than voice before it is called "good".
  CallQuality qualityFor({bool video = false}) {
    final r = rttMs, l = lossPct, j = jitterMs, b = availableKbps;
    if (r == null && l == null && j == null && b == null) {
      return CallQuality.unknown;
    }
    if ((l ?? 0) > 8 ||
        (r ?? 0) > 600 ||
        (j ?? 0) > 100 ||
        (b != null && b < (video ? 150 : 24))) {
      return CallQuality.poor;
    }
    if ((l ?? 0) > 2.5 ||
        (r ?? 0) > 300 ||
        (j ?? 0) > 40 ||
        (b != null && b < (video ? 400 : 48))) {
      return CallQuality.fair;
    }
    return CallQuality.good;
  }
}

/// b1-calls: where the call audio plays ([AudioRoute] lives in
/// lib/audio/audio_route_service.dart — the ONE app-wide route owner). Ids
/// match flutter_webrtc's audiooutput deviceIds (Twilio AudioSwitch kinds).

AudioRoute? audioRouteFromId(String id) => switch (id) {
      'earpiece' => AudioRoute.earpiece,
      'speaker' => AudioRoute.speaker,
      'bluetooth' => AudioRoute.bluetooth,
      'wired-headset' => AudioRoute.wired,
      _ => null,
    };

String audioRouteId(AudioRoute r) => switch (r) {
      AudioRoute.earpiece => 'earpiece',
      AudioRoute.speaker => 'speaker',
      AudioRoute.bluetooth => 'bluetooth',
      AudioRoute.wired => 'wired-headset',
    };

/// b1-calls voice <-> video switch (WhatsApp-style request + accept).
///   none       — nothing pending
///   requesting — I asked; waiting for the other person (times out)
///   incoming   — they asked; my screen shows Accept / Not now
///   switching  — accepted; camera opening + SDP renegotiation
enum VideoUpgrade { none, requesting, incoming, switching }

/// One short, honest in-call message (the screen shows it for a few
/// seconds). [CallController.noticeSeq] increments on every new notice.
enum CallNotice {
  none,
  videoDeclined, // they tapped "Not now"
  videoNoAnswer, // no reply within the timeout
  videoFailed, // renegotiation failed -> stayed on voice
  videoPremium, // the server gate: my plan can't start video
  cameraBlocked, // my camera permission off / camera busy
  remoteSwitchedToVoice, // they turned video off for both
  reconnected, // the network came back
  // callsbar: audio-only fallback (my uplink can't carry video right now)
  videoPausedNet, // my video paused for the weak network; voice goes on
  videoResumedNet, // my video is back
  lowDataOn, // low-data call mode switched on (by me or the other person)
  lowDataOff,
}

/// callsbar: OPTIONAL media capabilities (the app's WebRtcCallMedia has
/// them; test fakes and the broken-library fallback need not). Checked with
/// `is`, so every existing [CallMedia] keeps compiling.
abstract class AdaptiveCallMedia {
  /// Cap OUR senders (Opus + video bitrate / fps / scale, video on/off on
  /// the wire) and remember the Opus cap for the next local SDP.
  Future<void> applyPlan(MediaPlan plan);

  /// Gather ONLY TURN relay candidates from the next ICE restart on (the
  /// fallback when direct / reflexive paths keep failing). false = could
  /// not (no TURN in the config).
  Future<bool> forceRelay();
}

/// The server refused a mid-call video request (plan gate). Thrown by
/// [CallSignaling.signal] for kind `video_request`.
class CallUpgradeRequired implements Exception {
  const CallUpgradeRequired();
}

/// ICE / peer-connection state as the media layer reports it.
enum MediaLinkState {
  idle,
  connecting,
  connected,
  disconnected,
  failed,
  closed
}

class MediaOpenException implements Exception {
  MediaOpenException(this.denied, [this.detail = '']);
  final bool denied;
  final String detail;
  @override
  String toString() => 'MediaOpenException(denied: $denied, $detail)';
}

/// The media side (flutter_webrtc in the app, a fake in tests).
abstract class CallMedia {
  /// getUserMedia (audio, + camera for video). Throws [MediaOpenException].
  Future<void> open({required bool video});
  Future<void> createPeer(List<Map<String, dynamic>> iceServers);
  Future<Map<String, dynamic>> createOffer({bool iceRestart = false});
  Future<Map<String, dynamic>> acceptOffer(Map<String, dynamic> offer);
  Future<void> setAnswer(Map<String, dynamic> answer);
  Future<void> addCandidate(Map<String, dynamic> c);
  Stream<Map<String, dynamic>> get localCandidates;
  Stream<MediaLinkState> get linkState;
  Future<void> setMuted(bool muted);
  Future<void> setCameraEnabled(bool on);
  Future<void> switchCamera();
  Future<void> setSpeaker(bool on);
  Future<MediaStats> stats();
  Future<void> dispose();

  /// b1-calls: true when [open] (video) could NOT start the camera but the
  /// microphone works — the call goes on with the camera off (WhatsApp
  /// behaviour) instead of failing (reality run 39946885424: the CI
  /// emulator's camera refused, so the whole video call ended as a failure).
  bool get cameraUnavailable;

  /// b1-calls voice -> video: open the camera and attach it to the existing
  /// peer connection (reuses the video transceiver; renegotiation follows).
  /// Throws [MediaOpenException] when the camera can't start.
  Future<void> startVideo();

  /// calls-camfast: after [startVideo] — true when the camera went onto a
  /// video m-line that was already negotiated as send-capable (a camera-less
  /// VIDEO call keeps one), so the other phone gets the picture without a
  /// renegotiation; false = renegotiate as before.
  bool get videoSendReady;

  /// b1-calls video -> voice: stop the camera; no renegotiation needed (the
  /// sender just stops sending). Remote video views are cleared too.
  Future<void> stopVideo();

  /// Audio outputs available right now (always at least earpiece/speaker on
  /// a phone). Empty = unknown (the screen then offers a plain toggle).
  Future<List<AudioRoute>> audioRoutes();
  Future<void> setAudioRoute(AudioRoute r);

  /// audioroute: the route in use, every time it changes (a headset
  /// connected / disconnected mid-call, the user's pick). The call goes on —
  /// the peer connection is never touched by a route change.
  Stream<AudioRoute> get routeChanges;

  /// audioroute: the call switched voice <-> video (a video call prefers the
  /// loudspeaker over the earpiece; a headset still wins).
  Future<void> setVideoMode(bool on);
}

/// Server signalling + call events (ApiCallSignaling in the app).
abstract class CallSignaling {
  /// POST /circle/<member>/call. Returns the server body. [clientCallId] is
  /// the idempotency key of THIS tap: the server returns the same call for a
  /// repeated request (x1-calls), never a second "busy" record.
  Future<Map<String, dynamic>> place(int memberId, String kind,
      {String? clientCallId});

  /// POST /circle/calls/<id>/event {event:'answer'} (callee).
  Future<Map<String, dynamic>> accept(int callId);
  Future<Map<String, dynamic>> event(int callId, String event, {bool? relayed});
  /// Relay a call.signal. Throws [CallUpgradeRequired] when the server's plan
  /// gate refuses a `video_request`.
  Future<void> signal(int callId, String kind, Map<String, dynamic> data);
  Future<Map<String, dynamic>> status(int callId);

  /// The ICE config + throttle decision (GET /rtc/turn). null = unknown.
  Future<Map<String, dynamic>?> rtcConfig();

  /// call.state + call.signal events for [callId] (live, from the transport).
  Stream<Map<String, dynamic>> events(int callId);

  /// Signals for [callId] that arrived before we listened (callee offer).
  Future<List<Map<String, dynamic>>> backlog(int callId);

  /// Ask the transport for fast polling while this call lives.
  void setFast(bool on);
}

/// Sounds + small platform hooks (native channel in the app).
/// circle2: OPTIONAL hints a [CallSignaling] may take (the app's
/// [ApiCallSignaling] does; test fakes need not). The controller checks with
/// `is` so existing signalings keep compiling.
abstract class RealtimeHints {
  /// Media is connected and quiet (true) / setting up or reconnecting
  /// (false): the shared real-time loop may relax from 0.3 s to 0.8 s.
  void setSteady(bool on);

  /// The phone's network changed ('wifi' | 'cellular' | 'other' | 'lost'):
  /// poll the real-time queue now instead of waiting out an error backoff.
  void networkChanged(String kind);
}

abstract class CallSounds {
  Future<void> startRingback();
  Future<void> stopRingback();
  Future<void> playBusy();
  Future<void> playDeclined();
  Future<void> playEnded();
  Future<void> stopAll();
  Future<void> setProximity(bool on);
}

class CallController extends ChangeNotifier {
  CallController({
    required this.media,
    required this.signaling,
    required this.sounds,
    required this.video,
    required this.outgoing,
    this.memberId,
    this.callId,
    this.now = DateTime.now,
    this.statusEvery = const Duration(seconds: 4),
    this.reconnectGrace = const Duration(seconds: 2),
    this.reconnectGiveUp = const Duration(seconds: 30),
    this.statsEvery = const Duration(seconds: 2),
    this.connectTimeout = const Duration(seconds: 20),
    this.upgradeTimeout = const Duration(seconds: 30),
    this.renegTimeout = const Duration(seconds: 15),
    this.restartEvery = const Duration(seconds: 6),
    this.setupRetryDelays = defaultSetupRetryDelays,
    this.networkEvents,
    this.onSetupFailure,
    String? clientCallId,
    bool lowData = false,
    CallNetPolicy? netPolicy,
    this.relayAfterKicks = 2,
    this.onQualityReport,
  })  : clientCallId = clientCallId ?? newClientCallId(),
        videoOn = video,
        lowData = lowData,
        netPolicy = netPolicy ??
            CallNetPolicy(
                lowData: lowData,
                // calls-quality: the same capture decision the camera opens with
                hd: CallVideoProfile.capture == VideoCapture.hd720);

  /// calls-presence (owner 24 Oct "Call server busy — try again"): every
  /// call-setup step (rtc config, placing, accepting) is retried SILENTLY on
  /// a throttled answer, a 5xx or a network error / timeout — 3 tries within
  /// ~6 s — before the user sees an honest "Weak network" / "Server problem".
  static const defaultSetupRetryDelays = [
    Duration(milliseconds: 1500),
    Duration(milliseconds: 3000),
  ];

  /// Waits between setup tries (tries = length + 1). Tests pass zeros.
  final List<Duration> setupRetryDelays;

  /// calls-presence: the phone's default network changed ('wifi', 'cellular',
  /// 'other') or was lost ('lost') — Wi-Fi <-> mobile data. A live call goes
  /// to "Reconnecting…" and restarts ICE at once instead of waiting for ICE
  /// to notice; it is never dropped for the switch itself.
  final Stream<String>? networkEvents;

  /// calls-presence: a setup step failed for good after its silent retries
  /// (step: rtc_config | place | accept; code: throttled | server | network)
  /// — the app reports it for Owner Admin -> Call health (best effort).
  final void Function(String step, String code, int? callId)? onSetupFailure;

  /// callsbar: called ONCE when a call that connected ends, with what this
  /// phone measured ([qualityReport]) — the app posts it to
  /// circle/calls/<id>/quality (best effort). Works even when the call ended
  /// while minimized (no call screen on top).
  final void Function(int callId, Map<String, dynamic> report)?
      onQualityReport;
  bool _reportSent = false;

  /// Silent setup retries used by this call (debug + tests).
  int setupRetries = 0;

  final CallMedia media;
  final CallSignaling signaling;
  final CallSounds sounds;
  final bool video;

  /// true = this phone is the CALLER (offerer). Starts as "I tapped call";
  /// becomes false when the server merges a glare (both called each other
  /// at once) into the peer's call, where this phone is the callee.
  bool outgoing;

  /// true when the server merged this tap into the peer's ringing call.
  bool merged = false;

  /// Idempotency key of this placement (one per tap / Call again).
  final String clientCallId;

  /// A1-d: not connected within this after accept -> a real "fail" on both
  /// sides (server ends the call, both screens say "Couldn't connect").
  final Duration connectTimeout;
  final int? memberId;
  int? callId;
  final DateTime Function() now;
  final Duration statusEvery;
  final Duration reconnectGrace;
  final Duration reconnectGiveUp;
  final Duration statsEvery;

  /// b1: how long a voice->video request waits for the other person.
  final Duration upgradeTimeout;

  /// b1: how long the caller waits for the renegotiation answer.
  final Duration renegTimeout;

  /// b1: while reconnecting, the ICE restart (caller) / restart request
  /// (callee) is repeated this often until media is back or we give up.
  final Duration restartEvery;

  CallPhase phase = CallPhase.starting;
  CallEndReason endReason = CallEndReason.none;
  bool turnAvailable = false;
  bool muted = false;
  late bool speakerOn = video;
  late bool cameraOn = video;
  bool frontCamera = true;
  bool remoteCameraOn = true;

  /// b1: the other person's microphone (from their `media` signal).
  bool remoteMicOn = true;

  /// b1: the call is in VIDEO mode right now ([video] is how it started).
  bool videoOn;
  VideoUpgrade upgrade = VideoUpgrade.none;

  /// b1: the latest in-call notice (+ a counter so the same notice twice is
  /// still shown twice).
  CallNotice notice = CallNotice.none;
  int noticeSeq = 0;

  /// b1: the audio output in use and what is available (route picker).
  late AudioRoute route = video ? AudioRoute.speaker : AudioRoute.earpiece;
  List<AudioRoute> routes = const [];

  CallQuality quality = CallQuality.unknown;
  MediaStats lastStats = const MediaStats();
  bool relayed = false;

  // ---- callsbar: poor networks -------------------------------------------
  /// The bitrate / audio-only-fallback policy (one sample per stats poll).
  final CallNetPolicy netPolicy;

  /// MY "Low-data calls" choice (the screen persists it).
  bool lowData;

  /// The other phone asked for low data (its `media` signal) — both
  /// directions then use the low-data caps.
  bool remoteLowData = false;

  /// The other phone paused ITS video because its network is weak.
  bool remoteVideoPausedNet = false;

  /// callpip: the other person left their app (their camera is paused, the
  /// call goes on) — the screen says so instead of a plain "camera off".
  bool remoteAway = false;

  /// circle-screenshare: the other person is sharing their screen (their
  /// video is drawn uncropped) / I am sharing mine.
  bool remoteScreen = false;
  bool screenSharing = false;

  /// TURN-only (relay) ICE was forced after repeated failures.
  bool relayForced = false;

  /// ICE restarts during reconnecting before relay is forced.
  final int relayAfterKicks;
  int _reconnectKicks = 0;
  MediaPlan? appliedPlan;
  bool? _sentNetPaused;

  /// Measured over the call (the end-of-call quality report).
  int reconnects = 0;
  double? worstRttMs, worstLossPct, worstJitterMs, minAvailableKbps;
  int dataBytes = 0;

  /// The last network kind the phone reported ('wifi' | 'cellular' | …).
  String lastNetKind = '';

  /// MY video is off the wire right now because of the network.
  bool get videoPausedForNet => videoOn && netPolicy.pausedForNetwork;

  /// Seconds my video was paused for the network (stats period x samples).
  int get videoPausedSeconds =>
      netPolicy.pausedSamplesTotal * statsEvery.inSeconds;

  bool get effectiveLowData => lowData || remoteLowData;
  DateTime? connectedAt;
  Map<String, dynamic>? upgradePrompt;

  final List<String> log = []; // event trace (debug + tests)

  StreamSubscription<Map<String, dynamic>>? _evSub;
  StreamSubscription<Map<String, dynamic>>? _candSub;
  StreamSubscription<MediaLinkState>? _linkSub;
  StreamSubscription<AudioRoute>? _routeSub;
  Timer? _statusTimer;
  Timer? _statsTimer;
  Timer? _reconnectTimer;
  Timer? _giveUpTimer;
  Timer? _connectTimer;
  Timer? _upgradeTimer;
  Timer? _renegTimer;
  Timer? _restartTimer;
  bool _wasReconnecting = false;
  Future<void> _evChain = Future<void>.value();
  bool _started = false;
  bool _peerReady = false;
  int _preConnectRestarts = 0;

  /// calls-quality (calls2emu 44261908414, Wi-Fi -> mobile data): two ICE
  /// restarts in quick succession; the answer to the OLD offer was applied
  /// to the new one (wrong ICE credentials -> 8 s frozen video until the
  /// next restart) and the real answer then failed ("wrong state: stable").
  /// Every restart offer carries a number the callee echoes; an answer for
  /// an older offer is dropped. Callees without the echo (older apps) still
  /// work: an answer with no number is applied as before.
  int restartSeq = 0;
  final List<Map<String, dynamic>> _early = [];
  bool _remoteSet = false;
  bool _offerHandled = false;
  bool _disposed = false;
  final List<Map<String, dynamic>> _pendingCandidates = [];
  final Set<int> _seenSeq = {};
  List<Map<String, dynamic>> _ice = const [];

  bool get isEnded => phase == CallPhase.ended;
  bool get isLive =>
      phase == CallPhase.connected || phase == CallPhase.reconnecting;

  /// wa-polish: when the call ended — the talk time freezes here, so the
  /// "Call ended · 04:07" summary never keeps counting.
  DateTime? endedAt;

  Duration get elapsed => connectedAt == null
      ? Duration.zero
      : (endedAt ?? now()).difference(connectedAt!);

  /// wa-polish: how long we actually talked (null = never connected).
  Duration? get talkTime => connectedAt == null ? null : elapsed;

  void _set(CallPhase p) {
    if (_disposed || phase == p || phase == CallPhase.ended) return;
    final prev = phase;
    phase = p;
    log.add('phase:${p.name}');
    _onPhase(prev, p);
    notifyListeners();
  }

  /// Random idempotency key (no extra dependency).
  static String newClientCallId() {
    final r = Random.secure();
    return List<String>.generate(
        16, (_) => r.nextInt(256).toRadixString(16).padLeft(2, '0')).join();
  }

  bool _steadyHint = false;

  /// circle2: tell the shared loop whether the call is connected and quiet.
  void _hintSteady(bool on) {
    if (on == _steadyHint) return;
    _steadyHint = on;
    final Object s = signaling;
    if (s is RealtimeHints) {
      try {
        s.setSteady(on);
      } catch (e) {
        callLog('call_controller#30', e);
      }
    }
  }

  void _armConnectTimer() {
    if (_connectTimer != null || connectedAt != null || isEnded) return;
    _connectTimer = Timer(connectTimeout, () {
      if (connectedAt == null && !isEnded) {
        log.add('connect-timeout');
        unawaited(_hangupWith('fail', CallEndReason.connectFailed));
      }
    });
  }

  void _onPhase(CallPhase prev, CallPhase p) {
    if (p == CallPhase.accepted) _armConnectTimer();
    _hintSteady(p == CallPhase.connected);
    if (outgoing) {
      if (p == CallPhase.ringing) {
        unawaited(sounds.startRingback());
      } else {
        unawaited(sounds.stopRingback()); // idempotent
      }
    }
    if (p == CallPhase.connected && connectedAt == null) {
      connectedAt = now();
      _connectTimer?.cancel();
      if (!videoOn && !speakerOn) unawaited(sounds.setProximity(true));
      _statsTimer ??=
          Timer.periodic(statsEvery, (_) => unawaited(_pollStats()));
    }
  }

  // ------------------------------------------------------------------ start
  /// Caller: place the call. Callee: accept [callId]. Runs ONCE per
  /// controller — rebuilds, route events or a second tap can never place a
  /// second call (x1-calls root cause: the call was POSTed twice).
  Future<void> start() async {
    if (_started || _disposed) {
      log.add('start-ignored');
      return;
    }
    _started = true;
    signaling.setFast(true);
    _watchNetwork();
    try {
      var cfg = await signaling.rtcConfig();
      for (var i = 0;
          cfg != null &&
              cfg['throttled'] == true &&
              i < setupRetryDelays.length &&
              !isEnded;
          i++) {
        setupRetries++;
        log.add('retry:rtc_config:${i + 1}');
        await Future<void>.delayed(setupRetryDelays[i]);
        if (isEnded) return;
        cfg = await signaling.rtcConfig();
      }
      if (isEnded) return;
      if (cfg != null && cfg['throttled'] == true) {
        _reportSetup('rtc_config', 'throttled');
        await _finish(CallEndReason.serverBusy);
        return;
      }
      final turnIce = ((cfg?['ice_servers'] ?? const []) as List)
          .whereType<Map>()
          .map((e) => e.cast<String, dynamic>())
          .toList();
      turnAvailable = cfg?['configured'] == true && turnIce.isNotEmpty;
      if (outgoing) {
        await _startOutgoing(turnIce);
      } else {
        await _startIncoming(turnIce);
      }
    } on MediaOpenException catch (e) {
      log.add('media-open-failed:${e.denied}');
      await _hangupWith('fail',
          e.denied ? CallEndReason.mediaDenied : CallEndReason.mediaError);
    } catch (e) {
      log.add('start-failed:$e');
      if (!isEnded) {
        // rt2: a 5xx while placing/accepting is OUR server, never the user's
        // internet (reality run 39859999833: POST /circle/1/call 500 showed
        // "Couldn't reach Assisto. Please check your internet").
        await _hangupWith(
            'fail',
            callId == null
                ? (isServerFailure(e)
                    ? CallEndReason.serverError
                    : CallEndReason.network)
                : (isServerFailure(e)
                    ? CallEndReason.serverError
                    : CallEndReason.mediaError));
      }
    }
  }

  List<Map<String, dynamic>> _iceFrom(
      Map<String, dynamic> body, List<Map<String, dynamic>> turnIce) {
    if (turnIce.isNotEmpty) return turnIce;
    final ice = body['ice'];
    if (ice is Map && ice['iceServers'] is List) {
      return (ice['iceServers'] as List)
          .whereType<Map>()
          .map((e) => e.cast<String, dynamic>())
          .toList();
    }
    return const [
      {
        'urls': ['stun:stun.l.google.com:19302']
      }
    ];
  }

  Future<void> _startOutgoing(List<Map<String, dynamic>> turnIce) async {
    // the SAME client_call_id on every try: the server returns the same call
    // for a repeated POST (x1 idempotency), so a retry never rings twice.
    final r = await _retrying(
        'place',
        () => signaling.place(memberId!, video ? 'video' : 'voice',
            clientCallId: clientCallId));
    if (isEnded) return;
    if (r['allowed'] == false) {
      if (r['upgrade_required'] == true) {
        upgradePrompt = (r['prompt'] as Map?)?.cast<String, dynamic>() ?? {};
        return _finish(CallEndReason.upgrade);
      }
      return _finish(CallEndReason.unavailable);
    }
    callId = (r['call_id'] as num?)?.toInt();
    if (callId == null) return _finish(CallEndReason.network);
    log.add('placed:$callId');
    if (r['merged'] == true && r['role'] == 'callee') {
      // glare: the peer called me at the same moment — the server joined me
      // to THEIR call as its callee (already accepted). Never "busy".
      merged = true;
      outgoing = false;
      log.add('merged:$callId');
      return _startIncoming(turnIce, accepted: r);
    }
    _listen();
    final p = phaseFromServer('${r['phase'] ?? 'calling'}');
    if (p == CallPhase.ended) {
      return _finish(endReasonFromServer('${r['end_reason'] ?? ''}'));
    }
    _set(p);
    _ice = _iceFrom(r, turnIce);
    // Open the mic/camera while it rings, then pre-send the offer so the
    // call connects the moment the callee accepts.
    await media.open(video: video);
    _afterOpen();
    if (await _endedDuringSetup()) return;
    // audioroute (owner 28 Oct): NO setSpeaker here. It forced the built-in
    // earpiece over a connected Bluetooth / wired headset. The route service
    // (opened by media.open) already picked headset > earpiece/speaker.
    _watchRoute();
    await media.createPeer(_ice);
    if (await _endedDuringSetup()) return;
    _wireMedia();
    await _applyPlan(netPolicy.plan);
    final offer = await media.createOffer();
    if (await _endedDuringSetup()) return;
    await signaling.signal(callId!, 'offer', offer);
    log.add('offer-sent');
    await _peerUp();
  }

  /// The call ended (hang-up, server end, timeout) while the mic / peer
  /// connection was still being created: release them NOW, so no mic stays
  /// open and no TURN allocation leaks (coturn counts allocations per user).
  Future<bool> _endedDuringSetup() async {
    if (!isEnded) return false;
    log.add('setup-after-end:released');
    await _closeMedia();
    return true;
  }

  /// b1: a video call whose camera could not start goes on as "camera off"
  /// (the mic works) instead of failing the whole call.
  void _afterOpen() {
    if (video && media.cameraUnavailable) {
      cameraOn = false;
      log.add('camera-unavailable');
      _notify(CallNotice.cameraBlocked);
    }
  }

  /// The peer connection exists: replay signals that arrived before it.
  Future<void> _peerUp() async {
    _peerReady = true;
    final early = List<Map<String, dynamic>>.from(_early)
      ..sort((a, b) => ((a['seq'] as num?) ?? 0).compareTo((b['seq'] as num?) ?? 0));
    _early.clear();
    for (final e in early) {
      await _onEvent(e, replay: true);
    }
  }

  Future<void> _startIncoming(List<Map<String, dynamic>> turnIce,
      {Map<String, dynamic>? accepted}) async {
    final id = callId;
    if (id == null) return _finish(CallEndReason.network);
    _listen();
    final Map<String, dynamic> r = accepted ??
        await _retrying<Map<String, dynamic>>(
            'accept', () => signaling.accept(id));
    if (isEnded) return;
    // group-calls: a ring INTO a group call (the screen moves to the group
    // call screen, which adopts this call as one leg)
    final rid = (r['room_id'] as num?)?.toInt();
    if (rid != null && rid != roomId) {
      roomId = rid;
      if (!_disposed) notifyListeners();
    }
    final p = phaseFromServer('${r['phase'] ?? ''}');
    if (p == CallPhase.ended ||
        p == CallPhase.calling ||
        p == CallPhase.ringing) {
      // already over (caller hung up, rang out) — never fake a connect
      return _finish(p == CallPhase.ended
          ? endReasonFromServer('${r['end_reason'] ?? ''}')
          : CallEndReason.failed);
    }
    _set(CallPhase.accepted);
    _ice = _iceFrom(r, turnIce);
    await media.open(video: video);
    _afterOpen();
    if (await _endedDuringSetup()) return;
    // audioroute (owner 28 Oct): NO setSpeaker here. It forced the built-in
    // earpiece over a connected Bluetooth / wired headset. The route service
    // (opened by media.open) already picked headset > earpiece/speaker.
    _watchRoute();
    await media.createPeer(_ice);
    if (await _endedDuringSetup()) return;
    _wireMedia();
    await _applyPlan(netPolicy.plan);
    for (final s in await signaling.backlog(id)) {
      _early.add(s);
    }
    await _peerUp();
  }

  /// A transient setup failure worth a silent retry: our server answered 5xx
  /// / 429, or never answered (socket, DNS, TLS, timeout). A 4xx refusal is
  /// final (validation, gate, not found) and is never retried.
  static bool isTransientSetupError(Object e) {
    if (e is MediaOpenException || e is CallUpgradeRequired) return false;
    if (failKindOf(e) == FailKind.refused) {
      return e is ApiException && e.status == 429;
    }
    return true;
  }

  Future<T> _retrying<T>(String step, Future<T> Function() fn) async {
    for (var i = 0;; i++) {
      try {
        return await fn();
      } catch (e) {
        if (isEnded || !isTransientSetupError(e)) rethrow;
        if (i >= setupRetryDelays.length) {
          _reportSetup(step, isServerFailure(e) ? 'server' : 'network');
          rethrow;
        }
        setupRetries++;
        log.add('retry:$step:${i + 1}');
        await Future<void>.delayed(setupRetryDelays[i]);
        if (isEnded) rethrow;
      }
    }
  }

  bool _setupReported = false;
  void _reportSetup(String step, String code) {
    if (_setupReported) return;
    _setupReported = true;
    log.add('setup-failed:$step:$code');
    try {
      onSetupFailure?.call(step, code, callId);
    } catch (e) {
      callLog('call_controller#21', e);
    }
  }

  // ------------------------------------------------- network switch (Wi-Fi)
  StreamSubscription<String>? _netSub;

  void _watchNetwork() {
    final s = networkEvents;
    if (s == null || _netSub != null) return;
    _netSub = s.listen(onNetworkChanged, onError: (Object e) {
      callLog('call_controller#22', e);
    });
  }

  /// The phone switched networks (or lost its network). Live call ->
  /// "Reconnecting…" now + ICE restart (repeated every [restartEvery] until
  /// media is back; given up only after [reconnectGiveUp]). Before connect,
  /// the caller restarts ICE once on a NEW network (fresh candidates).
  void onNetworkChanged(String kind) {
    if (isEnded || _disposed) return;
    log.add('net:$kind');
    if (kind != 'lost') lastNetKind = kind;
    // circle2: the shared loop may be deep in its error backoff (it was 8-15
    // s) — poll now so the other phone's restart offer/answer is not late.
    final Object s = signaling;
    if (kind != 'lost' && s is RealtimeHints) {
      try {
        s.networkChanged(kind);
      } catch (e) {
        callLog('call_controller#31', e);
      }
    }
    if (phase == CallPhase.connected) {
      _reconnectTimer?.cancel();
      _beginReconnect();
      return;
    }
    if (phase == CallPhase.reconnecting) {
      if (kind != 'lost') _kickRestart();
      return;
    }
    if (kind != 'lost' &&
        outgoing &&
        phase == CallPhase.accepted &&
        _peerReady &&
        connectedAt == null) {
      unawaited(restartIce());
    }
  }

  void _listen() {
    // b1: events are handled ONE AT A TIME in arrival order — a
    // `video_accept` (camera opens) must finish before the `reneg_offer`
    // that follows it is answered.
    _evSub ??= signaling.events(callId!).listen((e) {
      _evChain = _evChain.then((_) => _onEvent(e)).catchError((Object err) {
        callLog('call_controller#13', err);
      });
    });
    _statusTimer ??=
        Timer.periodic(statusEvery, (_) => unawaited(_pollStatus()));
  }

  void _wireMedia() {
    _candSub ??= media.localCandidates.listen((c) {
      final id = callId;
      if (id == null || isEnded) return;
      unawaited(signaling.signal(id, 'ice', c).catchError((_) {}));
    });
    _linkSub ??= media.linkState.listen(_onLink);
  }

  // ----------------------------------------------------------------- events
  Future<void> _onEvent(Map<String, dynamic> e, {bool replay = false}) async {
    if (_disposed) return;
    final topic = '${e['topic'] ?? ''}';
    if (topic == 'call.signal' && !_peerReady && !replay) {
      // A1-c: an offer / ICE candidate that arrives before our peer
      // connection exists is queued, never dropped or applied to nothing.
      _early.add(e);
      return;
    }
    final seq = (e['seq'] as num?)?.toInt();
    if (seq != null && !_seenSeq.add(seq)) return;
    final p = (e['payload'] is Map)
        ? (e['payload'] as Map).cast<String, dynamic>()
        : const <String, dynamic>{};
    if (topic == 'call.state') return _onServerState(p);
    if (topic == 'group.upgrade') {
      // gcall-net: my call became a group call — hand over NOW (the screen
      // listens for roomId), not at the next status poll
      final rid = (p['room_id'] as num?)?.toInt();
      if (rid != null && rid != roomId && !isEnded) {
        roomId = rid;
        log.add('room:$rid');
        if (!_disposed) notifyListeners();
      }
      return;
    }
    if (topic != 'call.signal') return;
    final kind = '${p['kind'] ?? ''}';
    final data = (p['data'] is Map)
        ? (p['data'] as Map).cast<String, dynamic>()
        : const <String, dynamic>{};
    log.add('signal:$kind');
    try {
      switch (kind) {
        case 'offer':
        case 'restart_offer':
          if (outgoing) return;
          if (kind == 'offer' && _offerHandled) return;
          _offerHandled = true;
          final ans = await media.acceptOffer(data);
          _remoteSet = true;
          await _flushCandidates();
          final rseq = data['rseq'];
          await signaling.signal(
              callId!,
              kind == 'offer' ? 'answer' : 'restart_answer',
              rseq == null ? ans : {...ans, 'rseq': rseq});
          if (kind == 'restart_offer') unawaited(_checkAlive());
          log.add('${kind == 'offer' ? 'answer' : 'restart_answer'}-sent');
          break;
        case 'answer':
        case 'restart_answer':
          if (!outgoing) return;
          if (kind == 'restart_answer') {
            final rseq = data['rseq'];
            if (rseq is num && rseq.toInt() != restartSeq) {
              log.add('restart_answer-stale:$rseq');
              return;
            }
          }
          await media.setAnswer(data);
          if (kind == 'restart_answer') unawaited(_checkAlive());
          _remoteSet = true;
          await _flushCandidates();
          break;
        case 'ice':
          if (_remoteSet) {
            await media.addCandidate(data);
          } else {
            _pendingCandidates.add(data);
          }
          break;
        case 'media':
          remoteCameraOn = data['camera'] != false;
          remoteMicOn = data['mic'] != false;
          remoteVideoPausedNet = data['net_paused'] == true;
          remoteAway = data['away'] == true; // callpip
          remoteScreen = data['screen'] == true; // circle-screenshare
          final rl = data['low_data'] == true;
          if (rl != remoteLowData) {
            final before = effectiveLowData;
            remoteLowData = rl;
            if (effectiveLowData != before) {
              netPolicy.lowData = effectiveLowData;
              await _applyPlan(netPolicy.plan);
              _notify(effectiveLowData
                  ? CallNotice.lowDataOn
                  : CallNotice.lowDataOff);
            }
          }
          notifyListeners();
          break;
        // ---- b1-calls: voice <-> video + reconnect -----------------------
        case 'video_request':
          await _onVideoRequest();
          break;
        case 'video_accept':
          await _onVideoAccepted();
          break;
        case 'video_decline':
          _onVideoDeclined('${data['reason'] ?? ''}');
          break;
        case 'video_cancel':
          if (upgrade == VideoUpgrade.incoming) {
            _setUpgrade(VideoUpgrade.none);
          }
          break;
        case 'video_off':
          await _onRemoteVideoOff();
          break;
        case 'reneg_offer':
          if (outgoing) return;
          final ans = await media.acceptOffer(data);
          _remoteSet = true;
          await signaling.signal(callId!, 'reneg_answer', ans);
          log.add('reneg_answer-sent');
          if (upgrade == VideoUpgrade.switching) {
            _setUpgrade(VideoUpgrade.none);
          }
          break;
        case 'reneg_answer':
          if (!outgoing) return;
          await media.setAnswer(data);
          _renegTimer?.cancel();
          _renegTimer = null;
          if (upgrade == VideoUpgrade.switching) {
            _setUpgrade(VideoUpgrade.none);
          }
          break;
        case 'reneg_request':
          // the callee opened its camera late: the caller re-offers
          if (outgoing && isLive) await _renegotiate();
          break;
        case 'restart_request':
          // the callee's network changed first: the caller restarts ICE
          if (outgoing && isLive) unawaited(restartIce());
          break;
      }
    } catch (err) {
      log.add('signal-error:$kind:$err');
      if (isLive && kind.startsWith('reneg_')) {
        // the video switch could not be negotiated: honest fallback to voice
        await _videoFailedBackToVoice();
      } else if (!isLive) {
        await _hangupWith('fail', CallEndReason.mediaError);
      }
    }
  }

  Future<void> _flushCandidates() async {
    final list = List<Map<String, dynamic>>.from(_pendingCandidates);
    _pendingCandidates.clear();
    for (final c in list) {
      try {
        await media.addCandidate(c);
      } catch (e) {
        callLog('call_controller#1', e);
      }
    }
  }

  void _onServerState(Map<String, dynamic> s) {
    // group-calls: this call became (or is) part of a group call — the
    // screen hands it over to the group call screen ([handover]).
    final rid = (s['room_id'] as num?)?.toInt();
    if (rid != null && rid != roomId) {
      roomId = rid;
      log.add('room:$rid');
      if (!_disposed) notifyListeners();
    }
    final p = phaseFromServer('${s['phase'] ?? ''}');
    if (p == CallPhase.ended) {
      var reason = endReasonFromServer('${s['end_reason'] ?? ''}');
      if (connectedAt == null &&
          (reason == CallEndReason.failed || reason == CallEndReason.lost) &&
          phase.index >= CallPhase.accepted.index) {
        reason = CallEndReason.connectFailed; // answered, never connected
      }
      unawaited(_finish(reason));
      return;
    }
    // The server never moves us INTO connected — only our own ICE does.
    if (p == CallPhase.connected || p == CallPhase.reconnecting) return;
    if (p.index > phase.index && phase != CallPhase.ended) _set(p);
  }

  Future<void> _pollStatus() async {
    final id = callId;
    if (id == null || isEnded) return;
    try {
      final s = await signaling.status(id);
      _onServerState(s);
    } catch (e) {
      callLog('call_controller#2', e);
    }
  }

  /// calls-quality: the last ICE link state the media reported.
  MediaLinkState? _lastLink;

  /// calls-quality (calls2emu 44287325219, mobile data -> Wi-Fi back): the
  /// network event put the call in "Reconnecting" and restarted ICE, but
  /// the old path never broke — ICE stayed connected, so no "connected"
  /// event ever came and the healthy call was hung up as "lost" after the
  /// give-up timer. While reconnecting, a link that is still up AND media
  /// bytes still arriving means the call is fine: back to connected.
  @visibleForTesting
  Duration aliveProbe = const Duration(milliseconds: 1500);

  Timer? _aliveTimer;

  Future<void> _checkAlive() async {
    if (phase != CallPhase.reconnecting || isEnded) return;
    if (_lastLink != MediaLinkState.connected || _aliveTimer != null) return;
    try {
      final a = await media.stats();
      if (isEnded || _disposed) return;
      _aliveTimer = Timer(aliveProbe, () async {
        _aliveTimer = null;
        try {
          if (phase != CallPhase.reconnecting || isEnded || _disposed) return;
          if (_lastLink != MediaLinkState.connected) return;
          final b = await media.stats();
          final got = (b.bytesReceived ?? 0) - (a.bytesReceived ?? 0);
          if (got > 0 && phase == CallPhase.reconnecting && !isEnded) {
            log.add('reconnect:media-flowing');
            _onLink(MediaLinkState.connected);
          }
        } catch (e) {
          callLog('call_controller#40', e);
        }
      });
    } catch (e) {
      callLog('call_controller#40', e);
    }
  }

  void _onLink(MediaLinkState s) {
    if (isEnded) return;
    _lastLink = s;
    log.add('link:${s.name}');
    switch (s) {
      case MediaLinkState.connected:
        _reconnectTimer?.cancel();
        _giveUpTimer?.cancel();
        _giveUpTimer = null;
        _restartTimer?.cancel();
        _restartTimer = null;
        final first = connectedAt == null;
        final back = phase == CallPhase.reconnecting || _wasReconnecting;
        _wasReconnecting = false;
        if (phase == CallPhase.reconnecting ||
            phase.index < CallPhase.connected.index) {
          phase = CallPhase.accepted; // allow the forward move below
        }
        _set(CallPhase.connected);
        if (back) _notify(CallNotice.reconnected);
        unawaited(_reportConnected(first));
        // b1: my mic / camera state survives a reconnect (and a callee that
        // joined muted / camera-off tells the other side at once).
        if (back || muted || (videoOn && !cameraOn)) {
          unawaited(_sendMediaState());
        }
        break;
      case MediaLinkState.disconnected:
        if (!isLive) return;
        _reconnectTimer?.cancel();
        _reconnectTimer = Timer(reconnectGrace, _beginReconnect);
        break;
      case MediaLinkState.failed:
        if (isLive) {
          _beginReconnect();
        } else if (outgoing && _preConnectRestarts < 1) {
          // first ICE attempt failed before connecting: one ICE restart
          // (fresh candidates incl. TURN/TCP) inside the 20 s window.
          _preConnectRestarts++;
          unawaited(restartIce());
        } else if (outgoing && _preConnectRestarts < 2 && _canForceRelay) {
          // callsbar: the restart failed too — try TURN relay ONLY (UDP,
          // TCP and TLS 443-style) once more inside the same window.
          _preConnectRestarts++;
          unawaited(_relayThenRestart());
        } else {
          // the 20 s connect timer turns this into a real fail on both sides
          _armConnectTimer();
        }
        break;
      default:
        break;
    }
  }

  Future<void> _reportConnected(bool first) async {
    try {
      final st = await media.stats();
      relayed = relayed || st.relayed;
      lastStats = st;
      quality = st.qualityFor(video: videoOn);
    } catch (e) {
      callLog('call_controller#3', e);
    }
    try {
      await signaling.event(callId!, 'connected', relayed: relayed);
    } catch (e) {
      callLog('call_controller#4', e);
    }
    if (!first) notifyListeners();
  }

  void _beginReconnect() {
    if (isEnded || phase == CallPhase.reconnecting) return;
    if (phase != CallPhase.connected) return;
    phase = CallPhase.reconnecting;
    reconnects++;
    _reconnectKicks = 0;
    log.add('phase:reconnecting');
    _hintSteady(false); // circle2: back to 0.3 s while media is down
    notifyListeners();
    unawaited(signaling
        .event(callId!, 'reconnect')
        .catchError((_) => <String, dynamic>{}));
    _wasReconnecting = true;
    _kickRestart();
    // b1: keep trying while the network settles (the first restart offer is
    // often lost while the phone is between Wi-Fi and mobile data).
    _restartTimer?.cancel();
    _restartTimer = Timer.periodic(restartEvery, (_) {
      if (phase == CallPhase.reconnecting) {
        unawaited(_checkAlive());
        _kickRestart();
      } else {
        _restartTimer?.cancel();
        _restartTimer = null;
      }
    });
    _giveUpTimer?.cancel();
    _giveUpTimer = Timer(reconnectGiveUp, () {
      if (phase == CallPhase.reconnecting) {
        log.add('reconnect-gave-up');
        // honest: the call was up and the connection could not come back
        unawaited(_hangupWith('fail', CallEndReason.lost));
      }
    });
  }

  /// Caller: a fresh ICE-restart offer. Callee: ask the caller for one (only
  /// the caller offers, so the two phones never collide).
  void _kickRestart() {
    _reconnectKicks++;
    if (_reconnectKicks > relayAfterKicks && _canForceRelay) {
      // callsbar: restarts on the normal paths keep failing — gather TURN
      // relay candidates only (both phones: the callee's next answer too).
      unawaited(_relayThenRestart());
      return;
    }
    if (outgoing) {
      unawaited(restartIce());
    } else if (callId != null) {
      unawaited(signaling
          .signal(callId!, 'restart_request', const {})
          .catchError((Object e) => callLog('call_controller#14', e)));
      log.add('restart_request-sent');
    }
  }

  /// Network changed: the CALLER restarts ICE (one side only, no glare).
  Future<void> restartIce() async {
    if (!outgoing || isEnded || callId == null) return;
    try {
      final offer = await media.createOffer(iceRestart: true);
      final seq = ++restartSeq;
      await signaling.signal(callId!, 'restart_offer', {...offer, 'rseq': seq});
      log.add('restart_offer-sent');
    } catch (e) {
      log.add('restart-failed:$e');
    }
  }

  bool get _canForceRelay =>
      !relayForced && turnAvailable && media is AdaptiveCallMedia;

  /// callsbar: TURN-relay-only ICE, then the usual restart (caller offers;
  /// the callee asks the caller).
  Future<void> _relayThenRestart() async {
    if (isEnded || relayForced) return;
    final m = media;
    if (m is! AdaptiveCallMedia) return;
    relayForced = true;
    try {
      final ok = await (m as AdaptiveCallMedia).forceRelay();
      log.add('relay-forced:$ok');
    } catch (e) {
      callLog('call_controller#40', e);
    }
    if (isEnded) return;
    if (outgoing) {
      await restartIce();
    } else if (callId != null) {
      unawaited(signaling
          .signal(callId!, 'restart_request', const {})
          .catchError((Object e) => callLog('call_controller#41', e)));
      log.add('restart_request-sent');
    }
  }

  /// callsbar: cap our senders (no-op for media without the capability).
  Future<void> _applyPlan(MediaPlan p) async {
    final m = media;
    if (m is! AdaptiveCallMedia || isEnded) return;
    if (appliedPlan == p) return;
    appliedPlan = p;
    log.add('plan:$p');
    try {
      await (m as AdaptiveCallMedia).applyPlan(p);
    } catch (e) {
      callLog('call_controller#42', e);
    }
  }

  /// "Low-data calls" switched in the call (the screen persists the choice).
  /// Applies to both directions at once: my caps now, the other phone's via
  /// the `media` signal.
  Future<void> setLowData(bool on) async {
    if (lowData == on) return;
    final before = effectiveLowData;
    lowData = on;
    netPolicy.lowData = effectiveLowData;
    log.add('low-data:$on');
    if (effectiveLowData != before) {
      _notify(effectiveLowData ? CallNotice.lowDataOn : CallNotice.lowDataOff);
    }
    notifyListeners();
    await _applyPlan(netPolicy.plan);
    unawaited(_sendMediaState());
  }

  void _track(MediaStats st) {
    double? worse(double? a, double? b, bool max) {
      if (b == null) return a;
      if (a == null) return b;
      return max ? (b > a ? b : a) : (b < a ? b : a);
    }

    worstRttMs = worse(worstRttMs, st.rttMs, true);
    worstLossPct = worse(worstLossPct, st.lossPct, true);
    worstJitterMs = worse(worstJitterMs, st.jitterMs, true);
    minAvailableKbps = worse(minAvailableKbps, st.availableKbps, false);
    final b = (st.bytesSent ?? 0) + (st.bytesReceived ?? 0);
    if (b > dataBytes) dataBytes = b;
  }

  /// callsbar test seam: one stats poll now (the timer is seconds apart).
  @visibleForTesting
  Future<void> debugPollStats() => _pollStats();

  Future<void> _pollStats() async {
    if (!isLive) return;
    try {
      final st = await media.stats();
      relayed = relayed || st.relayed;
      lastStats = st;
      _track(st);
      var changed = false;
      final q = st.qualityFor(video: videoOn);
      if (q != quality) {
        quality = q;
        changed = true;
      }
      // callsbar: bitrate caps + audio-only fallback (media connected only;
      // a reconnecting link's numbers say nothing about the new path)
      if (phase == CallPhase.connected) {
        netPolicy.lowData = effectiveLowData;
        final step = netPolicy.onSample(st,
            sendingVideo: videoOn &&
                cameraOn &&
                !cameraPausedBg &&
                !media.cameraUnavailable);
        await _applyPlan(step.plan);
        if (step.paused) _notify(CallNotice.videoPausedNet);
        if (step.resumed) _notify(CallNotice.videoResumedNet);
        final np = netPolicy.pausedForNetwork && videoOn;
        if (_sentNetPaused != np && (_sentNetPaused != null || np)) {
          _sentNetPaused = np;
          changed = true;
          unawaited(_sendMediaState());
        }
      }
      if (changed) notifyListeners();
    } catch (e) {
      callLog('call_controller#5', e);
    }
  }

  /// callsbar: what this phone measured, for POST circle/calls/<id>/quality
  /// (numbers only; no media, no content). null = the call never connected.
  Map<String, dynamic>? qualityReport() {
    final talk = talkTime;
    if (talk == null) return null;
    int? r(double? v) => v?.round();
    return {
      'video': video || videoOn,
      'low_data': effectiveLowData,
      'relayed': relayed,
      'net': lastNetKind,
      if (worstRttMs != null) 'rtt_ms': r(worstRttMs),
      if (worstLossPct != null)
        'loss_pct': double.parse(worstLossPct!.toStringAsFixed(2)),
      if (worstJitterMs != null) 'jitter_ms': r(worstJitterMs),
      if (minAvailableKbps != null) 'min_kbps': r(minAvailableKbps),
      'talk_s': talk.inSeconds,
      'data_kb': (dataBytes / 1024).round(),
      'video_paused_s': videoPausedSeconds,
      'reconnects': reconnects,
    };
  }

  void _sendQualityReport() {
    final id = callId, cb = onQualityReport;
    if (_reportSent || id == null || cb == null) return;
    final r = qualityReport();
    if (r == null) return;
    _reportSent = true;
    try {
      cb(id, r);
    } catch (e) {
      callLog('call_controller#43', e);
    }
  }

  /// callsbar: the call had a visible problem (always ask for a rating).
  bool get hadProblem =>
      reconnects > 0 ||
      netPolicy.pausedSamplesTotal > 0 ||
      (worstLossPct ?? 0) > 8 ||
      (worstRttMs ?? 0) > 600;

  // --------------------------------------------------------------- controls
  Future<void> toggleMute() async {
    muted = !muted;
    notifyListeners();
    try {
      await media.setMuted(muted);
    } catch (e) {
      callLog('call_controller#6', e);
    }
    unawaited(_sendMediaState());
  }

  Future<void> toggleSpeaker() async {
    speakerOn = !speakerOn;
    // speaker off -> back to the headset when one is connected
    final headset = routes.where(isHeadset).toList();
    route = speakerOn
        ? AudioRoute.speaker
        : (headset.contains(AudioRoute.bluetooth)
            ? AudioRoute.bluetooth
            : headset.isNotEmpty
                ? headset.first
                : AudioRoute.earpiece);
    notifyListeners();
    try {
      await media.setSpeaker(speakerOn);
    } catch (e) {
      callLog('call_controller#7', e);
    }
    if (!videoOn) unawaited(sounds.setProximity(isLive && !speakerOn));
  }

  /// audioroute: the route service switched (headset connected or gone,
  /// or a pick confirmed). Only the UI state follows — never the media.
  void _watchRoute() {
    _routeSub ??= media.routeChanges.listen((r) {
      if (_disposed || isEnded) return;
      if (route == r) return;
      route = r;
      speakerOn = r == AudioRoute.speaker;
      log.add('route-changed:${r.name}');
      unawaited(refreshRoutes());
      if (!videoOn) {
        unawaited(sounds.setProximity(isLive && r == AudioRoute.earpiece));
      }
      notifyListeners();
    }, onError: (Object e) => callLog('call_controller#33', e));
  }

  /// b1: what the route picker offers right now (earpiece / speaker /
  /// Bluetooth / wired). Never throws; empty = unknown.
  Future<List<AudioRoute>> refreshRoutes() async {
    try {
      routes = await media.audioRoutes();
    } catch (e) {
      callLog('call_controller#15', e);
      routes = const [];
    }
    if (!_disposed) notifyListeners();
    return routes;
  }

  /// b1: the route picker chose [r].
  Future<void> setRoute(AudioRoute r) async {
    route = r;
    speakerOn = r == AudioRoute.speaker;
    notifyListeners();
    try {
      await media.setAudioRoute(r);
    } catch (e) {
      callLog('call_controller#16', e);
    }
    // the proximity sensor blanks the screen only at the ear
    if (!videoOn) {
      unawaited(sounds.setProximity(isLive && r == AudioRoute.earpiece));
    }
  }

  Future<void> toggleCamera() async {
    if (!videoOn) return;
    final on = !cameraOn;
    if (on && media.cameraUnavailable) {
      // the camera never opened (busy / refused at start): open it now and
      // let the other side receive it (renegotiation through the caller).
      if (!await _openCamera()) return;
      cameraOn = true;
      notifyListeners();
      // calls-camfast: the m-line already sends -> no reneg round trips (the
      // media-state signal below tells the other screen to show the picture)
      if (media.videoSendReady) {
        log.add('camera-on:replace-track');
      } else {
        await _renegotiateOrAsk();
      }
      unawaited(_sendMediaState());
      return;
    }
    cameraOn = on;
    notifyListeners();
    try {
      await media.setCameraEnabled(cameraOn);
    } catch (e) {
      callLog('call_controller#8', e);
    }
    await _sendMediaState();
  }

  // ------------------------------------- callpip: camera in the background
  /// true while MY camera is released because Assisto went to the background
  /// without picture-in-picture (Android blocks the camera there; Assisto has
  /// no camera foreground service — Play policy). [cameraOn] (the user's own
  /// choice) is untouched, so it comes back by itself.
  bool cameraPausedBg = false;

  /// [CallRuntime] calls this from the app lifecycle (decision:
  /// call_pip.dart shouldPauseCameraBg / shouldResumeCameraBg).
  Future<void> setBackgroundCameraPause(bool pause) async {
    if (_disposed || isEnded) return;
    if (pause == cameraPausedBg) return;
    // circle-screenshare: leaving Assisto is the point of sharing — the
    // screen must keep going (stopVideo would not blank it, but the camera
    // pause would also tell the other phone "camera off")
    if (pause && screenSharing) return;
    if (pause && (!videoOn || !cameraOn || media.cameraUnavailable)) return;
    cameraPausedBg = pause;
    log.add(pause ? 'camera-bg-pause' : 'camera-bg-resume');
    notifyListeners();
    if (pause) {
      // first tell the other phone (avatar at once), then free the camera
      await _sendMediaState();
      try {
        await media.stopVideo();
      } catch (e) {
        callLog('call_controller#pip1', e);
      }
      return;
    }
    // switched to voice or turned off meanwhile: nothing to re-open
    if (!videoOn || !cameraOn || isEnded || _disposed) {
      await _sendMediaState();
      return;
    }
    if (await _openCamera()) {
      if (!frontCamera) {
        // startVideo opens the front camera; keep the user's back camera
        try {
          await media.switchCamera();
        } catch (e) {
          callLog('call_controller#pip2', e);
          frontCamera = true;
        }
      }
    } else {
      // could not get the camera back: honest "camera off" (the user can
      // tap the camera button to try again) — never a frozen frame
      cameraOn = false;
    }
    if (!_disposed) notifyListeners();
    await _sendMediaState();
  }

  Future<void> switchCamera() async {
    if (!videoOn) return;
    try {
      await media.switchCamera();
      frontCamera = !frontCamera;
      notifyListeners();
    } catch (e) {
      callLog('call_controller#9', e);
    }
  }

  // ------------------------------------------------- b1: voice <-> video
  void _notify(CallNotice n) {
    notice = n;
    noticeSeq++;
    log.add('notice:${n.name}');
    if (!_disposed) notifyListeners();
  }

  void _setUpgrade(VideoUpgrade u) {
    if (upgrade == u) return;
    upgrade = u;
    log.add('upgrade:${u.name}');
    if (u == VideoUpgrade.none || u == VideoUpgrade.switching) {
      _upgradeTimer?.cancel();
      _upgradeTimer = null;
    }
    if (!_disposed) notifyListeners();
  }

  /// My mic / camera / mode, so the other screen shows "mic off" and the
  /// camera-off placeholder. Old builds read only `camera`.
  Future<void> _sendMediaState() async {
    final id = callId;
    if (id == null || isEnded) return;
    try {
      await signaling.signal(id, 'media', {
        // callpip: a camera paused because I left Assisto is OFF for the
        // other phone (it shows my avatar, never a frozen frame)
        // circle-screenshare: a shared screen is video on the wire too
        'camera': (videoOn && cameraOn && !cameraPausedBg) || screenSharing,
        'mic': !muted,
        'video': videoOn,
        // callsbar: low-data for both directions + "my video is paused for
        // a weak network" (the other screen says so instead of a frozen
        // picture). Old builds ignore both keys.
        'low_data': lowData,
        'net_paused': videoPausedForNet,
        // callpip: I left Assisto (camera paused, back by itself). Sent
        // only while true (old builds / exact-state readers unchanged).
        if (cameraPausedBg) 'away': true,
        // circle-screenshare: sent only while sharing (old builds ignore it)
        if (screenSharing) 'screen': true,
      });
    } catch (e) {
      callLog('call_controller#18', e);
    }
  }

  /// Ask to switch this voice call to video (the other person must accept).
  Future<void> requestVideo() async {
    if (!isLive || videoOn || upgrade != VideoUpgrade.none) return;
    _setUpgrade(VideoUpgrade.requesting);
    try {
      await signaling.signal(callId!, 'video_request', const {});
      log.add('video_request-sent');
    } on CallUpgradeRequired {
      _setUpgrade(VideoUpgrade.none);
      _notify(CallNotice.videoPremium);
      return;
    } catch (e) {
      callLog('call_controller#19', e);
      _setUpgrade(VideoUpgrade.none);
      _notify(CallNotice.videoFailed);
      return;
    }
    if (upgrade != VideoUpgrade.requesting) return; // answered already
    _upgradeTimer?.cancel();
    _upgradeTimer = Timer(upgradeTimeout, () {
      if (upgrade != VideoUpgrade.requesting || isEnded) return;
      log.add('video-request-timeout');
      _setUpgrade(VideoUpgrade.none);
      _notify(CallNotice.videoNoAnswer);
      unawaited(signaling
          .signal(callId!, 'video_cancel', const {})
          .catchError((Object e) => callLog('call_controller#20', e)));
    });
  }

  /// I withdraw my pending request ("Cancel" on the waiting banner).
  Future<void> cancelVideoRequest() async {
    if (upgrade != VideoUpgrade.requesting) return;
    _setUpgrade(VideoUpgrade.none);
    try {
      await signaling.signal(callId!, 'video_cancel', const {});
    } catch (e) {
      callLog('call_controller#21', e);
    }
  }

  Future<void> _onVideoRequest() async {
    if (!isLive) return;
    if (videoOn) {
      // already on video (a late duplicate): just say yes again
      await signaling.signal(callId!, 'video_accept', const {});
      return;
    }
    if (upgrade == VideoUpgrade.requesting) {
      // we BOTH asked at the same moment: that is a yes from both sides
      log.add('video-request-glare');
      await acceptVideo();
      return;
    }
    if (upgrade != VideoUpgrade.none) return;
    _setUpgrade(VideoUpgrade.incoming);
    _upgradeTimer?.cancel();
    _upgradeTimer = Timer(upgradeTimeout, () {
      if (upgrade != VideoUpgrade.incoming || isEnded) return;
      _setUpgrade(VideoUpgrade.none);
      unawaited(signaling
          .signal(callId!, 'video_decline', const {'reason': 'timeout'})
          .catchError((Object e) => callLog('call_controller#22', e)));
    });
  }

  /// "Accept" on the in-call prompt (or the both-asked case above).
  Future<void> acceptVideo() async {
    if (!isLive || videoOn) return;
    if (upgrade != VideoUpgrade.incoming &&
        upgrade != VideoUpgrade.requesting) {
      return;
    }
    _setUpgrade(VideoUpgrade.switching);
    if (!await _openCamera()) {
      _setUpgrade(VideoUpgrade.none);
      await signaling
          .signal(callId!, 'video_decline', const {'reason': 'camera'})
          .catchError((Object e) => callLog('call_controller#23', e));
      return;
    }
    try {
      await signaling.signal(callId!, 'video_accept', const {});
    } catch (e) {
      callLog('call_controller#24', e);
    }
    await _enterVideoMode();
    if (outgoing) await _renegotiate();
  }

  /// "Not now" on the prompt.
  Future<void> declineVideo() async {
    if (upgrade != VideoUpgrade.incoming) return;
    _setUpgrade(VideoUpgrade.none);
    try {
      await signaling
          .signal(callId!, 'video_decline', const {'reason': 'declined'});
    } catch (e) {
      callLog('call_controller#25', e);
    }
  }

  Future<void> _onVideoAccepted() async {
    if (upgrade != VideoUpgrade.requesting || videoOn) return;
    _setUpgrade(VideoUpgrade.switching);
    if (!await _openCamera()) {
      // they said yes but my camera can't start: stay on voice for both
      _setUpgrade(VideoUpgrade.none);
      await signaling
          .signal(callId!, 'video_off', const {})
          .catchError((Object e) => callLog('call_controller#26', e));
      return;
    }
    await _enterVideoMode();
    if (outgoing) await _renegotiate();
  }

  void _onVideoDeclined(String reason) {
    if (upgrade != VideoUpgrade.requesting) return;
    _setUpgrade(VideoUpgrade.none);
    _notify(switch (reason) {
      'timeout' => CallNotice.videoNoAnswer,
      'camera' => CallNotice.videoFailed,
      _ => CallNotice.videoDeclined,
    });
  }

  Future<bool> _openCamera() async {
    try {
      await media.startVideo();
      return true;
    } on MediaOpenException catch (e) {
      log.add('camera-open-failed:${e.denied}');
      _notify(CallNotice.cameraBlocked);
      return false;
    } catch (e) {
      callLog('call_controller#27', e);
      _notify(CallNotice.cameraBlocked);
      return false;
    }
  }

  Future<void> _enterVideoMode() async {
    videoOn = true;
    cameraOn = true;
    frontCamera = true;
    try {
      await media.setVideoMode(true);
    } catch (e) {
      callLog('call_controller#34', e);
    }
    // a video call plays on the speaker (or the headset), like WhatsApp
    if (route == AudioRoute.earpiece) {
      speakerOn = true;
      route = AudioRoute.speaker;
      try {
        await media.setSpeaker(true);
      } catch (e) {
        callLog('call_controller#28', e);
      }
    }
    unawaited(sounds.setProximity(false));
    log.add('video-mode:on');
    notifyListeners();
    unawaited(_sendMediaState());
  }

  // --------------------------------------------- circle-screenshare (1:1)
  /// The screen-share controller started / stopped sharing. [renegotiate] =
  /// a video sender was ADDED (no camera before): the caller re-offers (the
  /// callee asks it). Stopping puts a FRESH camera back when the camera is on
  /// (Android may have taken it while Assisto was in the background).
  Future<void> setScreenSharing(bool on, {bool renegotiate = false}) async {
    if (_disposed || isEnded) return;
    if (screenSharing == on && !renegotiate) return;
    screenSharing = on;
    log.add(on ? 'screen-share:on' : 'screen-share:off');
    notifyListeners();
    if (on && renegotiate) {
      await _renegotiateOrAsk();
      // the new sender's encodings exist only after the answer: caps again
      _screenCapTimer?.cancel();
      _screenCapTimer = Timer(const Duration(seconds: 3), _reapplyPlan);
    }
    if (!on && videoOn && cameraOn && !media.cameraUnavailable && !isEnded) {
      if (!await _openCamera()) cameraOn = false;
      if (!_disposed) notifyListeners();
    }
    await _sendMediaState();
  }

  Timer? _screenCapTimer;

  void _reapplyPlan() {
    _screenCapTimer = null;
    final m = media, p = appliedPlan;
    if (m is! AdaptiveCallMedia || p == null || isEnded) return;
    unawaited((m as AdaptiveCallMedia).applyPlan(p).catchError((Object e) {
      callLog('call_controller#ss1', e);
    }));
  }

  /// The CALLER renegotiates (it is the only offerer — no glare). The callee
  /// asks the caller with `reneg_request`.
  Future<void> _renegotiateOrAsk() async {
    if (outgoing) {
      await _renegotiate();
    } else {
      try {
        await signaling.signal(callId!, 'reneg_request', const {});
      } catch (e) {
        callLog('call_controller#29', e);
      }
    }
  }

  Future<void> _renegotiate() async {
    final id = callId;
    if (id == null || isEnded) return;
    try {
      final offer = await media.createOffer();
      await signaling.signal(id, 'reneg_offer', offer);
      log.add('reneg_offer-sent');
    } catch (e) {
      log.add('reneg-failed:$e');
      await _videoFailedBackToVoice();
      return;
    }
    _renegTimer?.cancel();
    _renegTimer = Timer(renegTimeout, () {
      _renegTimer = null;
      if (isEnded) return;
      log.add('reneg-timeout');
      unawaited(_videoFailedBackToVoice());
    });
  }

  Future<void> _videoFailedBackToVoice() async {
    if (isEnded) return;
    _setUpgrade(VideoUpgrade.none);
    await _leaveVideoMode();
    _notify(CallNotice.videoFailed);
    try {
      await signaling.signal(callId!, 'video_off', const {});
    } catch (e) {
      callLog('call_controller#30', e);
    }
  }

  Future<void> _leaveVideoMode() async {
    if (!videoOn) return;
    videoOn = false;
    cameraOn = false;
    remoteCameraOn = true;
    try {
      await media.stopVideo();
    } catch (e) {
      callLog('call_controller#31', e);
    }
    try {
      await media.setVideoMode(false);
    } catch (e) {
      callLog('call_controller#35', e);
    }
    log.add('video-mode:off');
    notifyListeners();
  }

  /// "Switch to voice": instant, for BOTH people (no question asked).
  Future<void> switchToVoice() async {
    if (!videoOn || isEnded) return;
    _renegTimer?.cancel();
    _renegTimer = null;
    _setUpgrade(VideoUpgrade.none);
    await _leaveVideoMode();
    try {
      await signaling.signal(callId!, 'video_off', const {});
    } catch (e) {
      callLog('call_controller#32', e);
    }
    unawaited(_sendMediaState());
  }

  Future<void> _onRemoteVideoOff() async {
    _renegTimer?.cancel();
    _renegTimer = null;
    final was = videoOn || upgrade != VideoUpgrade.none;
    _setUpgrade(VideoUpgrade.none);
    await _leaveVideoMode();
    if (was) _notify(CallNotice.remoteSwitchedToVoice);
  }

  /// group-calls: the group call this call belongs to (server `room_id`).
  int? roomId;

  /// group-calls: stop THIS phone's 1:1 media WITHOUT ending the call on the
  /// server — the same call goes on as one leg of the group call engine
  /// (GroupCallController adopts it). No tone, no hang-up event.
  Future<void> handover() async {
    if (isEnded) return;
    log.add('handover');
    await _finish(CallEndReason.hangup, tone: false);
  }

  /// The red button. Before connect: caller cancels; callee hangs up.
  Future<void> hangup() => _hangupWith(
      isLive || !outgoing ? 'hangup' : 'cancel', CallEndReason.hangup);

  Future<void> _hangupWith(String event, CallEndReason reason) async {
    if (isEnded) return;
    final id = callId;
    // A1-h: tell the server FIRST (the other phone ends within one poll),
    // then release our media.
    final told = id == null
        ? Future<void>.value()
        : signaling.event(id, event).then<void>((_) {}, onError: (Object e) {
            callLog('call_controller#10', e);
          });
    await _finish(reason, tone: event == 'fail');
    await told;
  }

  Future<void> _finish(CallEndReason reason, {bool tone = true}) async {
    if (phase == CallPhase.ended) return;
    endReason = reason;
    phase = CallPhase.ended;
    endedAt = now();
    log.add('ended:${reason.name}');
    // calls-quality: the next call opens its camera at 480p after a weak uplink
    final up = netPolicy.uplinkKbps;
    if (up != null && videoOn) CallVideoProfile.lastUplinkKbps = up;
    _stopTimers();
    _hintSteady(false);
    signaling.setFast(false);
    try {
      await sounds.stopAll();
      await sounds.setProximity(false);
    } catch (e) {
      callLog('call_controller#11', e);
    }
    await _closeMedia();
    _sendQualityReport();
    if (!_disposed) notifyListeners();
    // the caller hears WHY it ended (generated tones; never blocks the UI)
    if (tone && outgoing) {
      final Future<void> Function()? play = switch (reason) {
        CallEndReason.busy => sounds.playBusy,
        CallEndReason.declined => sounds.playDeclined,
        CallEndReason.hangup || CallEndReason.upgrade => null,
        _ => sounds.playEnded,
      };
      if (play != null) unawaited(play().catchError((_) {}));
    }
  }

  Future<void> _closeMedia() async {
    await _candSub?.cancel();
    await _linkSub?.cancel();
    await _routeSub?.cancel();
    _candSub = null;
    _linkSub = null;
    _routeSub = null;
    try {
      await media.dispose();
    } catch (e) {
      callLog('call_controller#12', e);
    }
  }

  void _stopTimers() {
    _upgradeTimer?.cancel();
    _screenCapTimer?.cancel(); // circle-screenshare
    _renegTimer?.cancel();
    _restartTimer?.cancel();
    _connectTimer?.cancel();
    _statusTimer?.cancel();
    _statsTimer?.cancel();
    _reconnectTimer?.cancel();
    _giveUpTimer?.cancel();
    _aliveTimer?.cancel(); // calls-quality
    _aliveTimer = null;
    _evSub?.cancel();
    _evSub = null;
    _netSub?.cancel();
    _netSub = null;
  }

  @override
  void dispose() {
    if (!isEnded) {
      unawaited(hangup());
    }
    _disposed = true;
    _stopTimers();
    super.dispose();
  }
}
