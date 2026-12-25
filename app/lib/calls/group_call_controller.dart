import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:flutter/widgets.dart' show Widget;

import 'call_controller.dart' show MediaLinkState, MediaOpenException;
import 'call_log.dart';

/// group-calls (owner order 17 Nov): a My Circle group call on this phone.
///
/// MESH: the server (core/views_group_calls.py) makes every PAIR of people in
/// the call one normal 1:1 call record — a "leg". This phone keeps one peer
/// connection per leg, all sending the SAME microphone (and camera) stream.
/// The leg's record CALLER sends the offer; the other side answers. Offers
/// carry a generation number `g` (answers and ICE echo it), so a re-offer
/// after a network change / a handed-over 1:1 call can never mix with an old
/// one. Pure Dart: no plugin here ([GroupMedia] is the WebRTC side,
/// [GroupSignaling] the server side), so all of it is unit tested.

/// What one leg measured (inbound = what I RECEIVE from that person).
class LegStats {
  const LegStats({
    this.audioPacketsIn,
    this.audioBytesIn,
    this.videoFramesDecoded,
    this.audioLevel,
    this.bytesSent,
    this.bytesReceived,
    this.audioPacketsLost,
    this.rttMs,
  });
  final int? audioPacketsIn;

  /// Inbound audio packets lost so far (cumulative) and the round trip of
  /// the pair in use — the weak-connection signal per person.
  final int? audioPacketsLost;
  final double? rttMs;
  final int? audioBytesIn;
  final int? videoFramesDecoded;

  /// 0..1 loudness of that person right now (inbound-rtp audioLevel).
  final double? audioLevel;
  final int? bytesSent;
  final int? bytesReceived;
}

class LegCandidate {
  const LegCandidate(this.legId, this.candidate);
  final int legId;
  final Map<String, dynamic> candidate;
}

class LegLink {
  const LegLink(this.legId, this.state);
  final int legId;
  final MediaLinkState state;
}

/// The WebRTC side: ONE local stream, one peer connection per leg.
abstract class GroupMedia {
  /// getUserMedia (mic, + camera for a video call). Throws
  /// [MediaOpenException].
  Future<void> open({required bool video});

  /// true when the camera could not start but the mic works.
  bool get cameraUnavailable;
  Future<void> addPeer(int legId, List<Map<String, dynamic>> iceServers,
      {required bool video});
  /// [iceRestart]: a re-offer on the SAME peer with fresh ICE credentials
  /// (new candidates on the phone's current network; DTLS and tracks kept).
  Future<Map<String, dynamic>> createOffer(int legId, {bool iceRestart = false});
  Future<Map<String, dynamic>> acceptOffer(
      int legId, Map<String, dynamic> offer);
  Future<void> setAnswer(int legId, Map<String, dynamic> answer);
  Future<void> addCandidate(int legId, Map<String, dynamic> c);
  Future<void> closePeer(int legId);
  Stream<LegCandidate> get localCandidates;
  Stream<LegLink> get linkStates;
  Future<LegStats> stats(int legId);
  Future<void> setMuted(bool muted);
  Future<void> setCameraEnabled(bool on);
  Future<void> switchCamera();
  Future<void> setSpeaker(bool on);

  /// Video send cap per leg (kbit/s) — low data on mobile / many people.
  Future<void> setVideoKbps(int kbps);

  /// gatefix-style evidence for one leg (SDP, transceivers, rtp counters):
  /// printed by the e2e proof when a pair fails. {} when not available.
  Future<Map<String, dynamic>> debugEvidence(int legId);
  Future<void> dispose();
}

/// Optional: video views (the WebRTC implementation has them).
abstract class GroupVideoSurface {
  /// Fires when a remote video starts / stops (repaint the grid).
  Listenable get videoChanged;
  Widget localView();
  Widget? remoteView(int legId);
  bool hasRemoteVideo(int legId);
}

/// The server side (REST + the shared rt/events queue).
abstract class GroupSignaling {
  Future<Map<String, dynamic>> snapshot(int roomId);
  Future<Map<String, dynamic>> join(int roomId, {int? callId});
  Future<void> leave(int roomId);
  Future<Map<String, dynamic>> invite(int roomId, List<int> userIds);
  Future<void> media(int roomId, {bool? muted, bool? camera});
  Future<void> signal(int legId, String kind, Map<String, dynamic> data);
  Future<void> event(int legId, String event, {bool? relayed});

  /// Every real-time event for me: {seq, topic, payload}.
  Stream<Map<String, dynamic>> get events;

  /// Retained call.signal events of one leg (an offer sent before this
  /// phone listened).
  Future<List<Map<String, dynamic>>> backlog(int legId);
  void setFast(bool on);
}

/// OPTIONAL hint a [GroupSignaling] may take (the app's [ApiGroupSignaling]
/// does; test fakes need not): the phone's network is back / changed — poll
/// the real-time queue NOW instead of waiting out an error backoff (8-15 s
/// after an outage), so the re-negotiation offers/answers are not late.
abstract class GroupNetworkHints {
  void networkChanged(String kind);
}

/// A refusal from the server: [code] full | unavailable | not_found |
/// call_ended | upgrade_required | no_people | network; [message] is the
/// server's own words in the user's language (may be empty).
class GroupCallError implements Exception {
  const GroupCallError(this.code, [this.message = '', this.status]);
  final String code;
  final String message;
  final int? status;
  @override
  String toString() => 'GroupCallError($code${status == null ? '' : ' $status'})';
}

enum GroupCallPhase { joining, live, ended }

enum GroupEndReason {
  none,
  left, // I tapped hang up
  ended, // everyone else left
  full, // 8 people already
  unavailable, // not allowed (block / not a member)
  mediaDenied,
  mediaError,
  network,
}

/// One person's tile.
class GroupTile {
  GroupTile({
    required this.userId,
    required this.name,
    this.photoUrl = '',
    this.photoV = '',
    this.state = 'joined',
    this.muted = false,
    this.camera = false,
    this.isMe = false,
    this.host = false,
  });
  final int userId;
  String name;
  String photoUrl;
  String photoV;

  /// ringing | joined | left | declined | missed
  String state;
  bool muted;
  bool camera;
  final bool isMe;
  bool host;
  bool speaking = false;

  /// world-class 14 Dec: this person's connection to me is weak right now
  /// (lost audio > 8 % over the last seconds, or round trip > 600 ms) — the
  /// tile says so instead of a silent freeze.
  bool weak = false;

  /// my leg with this person (null for me / not connected yet)
  int? legId;
  bool connected = false;

  bool get inCall => state == 'joined';
  bool get ringing => state == 'ringing';
}

class _Leg {
  _Leg(this.callId, this.peerId, this.offerer, this.adopted);
  final int callId;
  final int peerId;
  final bool offerer;

  /// a 1:1 call handed over to this group engine (its old offer is stale)
  final bool adopted;
  int gen = 0;
  bool peerReady = false;
  bool remoteSet = false;
  bool connected = false;
  bool reportedConnected = false;

  /// netswitch: the server was told this leg is reconnecting (its silent
  /// side then gets the 35 s reconnect grace instead of the 15 s heartbeat).
  bool reportedReconnect = false;
  bool closed = false;
  int restarts = 0;
  Timer? offerWait;

  /// netswitch: the answerer asked for an offer and none came yet -> ask
  /// again (a restart_request / offer lost on a dying network).
  Timer? askWait;

  /// netswitch: the gen of the offer that was an ICE restart on the same
  /// peer (null = a fresh peer) — its answer failing falls back to a rebuild.
  int? iceRestartGen;

  /// netswitch: when this leg's current peer was (re)built for a
  /// negotiation — a peer built after the last network change already
  /// gathers on the new network.
  DateTime? builtAt;

  /// speed-slow3: when this phone's current offer was sent, and the timer
  /// of a deferred re-offer (see 'restart_request').
  DateTime? offeredAt;
  Timer? reofferLater;

  /// disconnected (ICE) for [GroupCallController.recoverAfter] -> recover
  /// at once instead of waiting ~30 s for "failed".
  Timer? recover;

  /// fix-1215: every negotiation step of this leg (offer, answer, ICE,
  /// rebuild) runs ONE AT A TIME. A restart_request / recover / network
  /// re-offer used to run next to the first offer: the peer was rebuilt
  /// under it ("max-bundle ... no BUNDLE group") and the old answer was set
  /// on the fresh peer ("wrong state: stable") — the 18g flake.
  Future<void> ops = Future<void>.value();
  final List<Map<String, dynamic>> pending = [];
  final List<(DateTime, LegStats)> samples = [];
}

/// Strict media proof (the same bar as the 1:1 release gate): inbound
/// audio packets AND bytes keep growing across at least [window], and when
/// video is expected at least one frame was decoded.
@visibleForTesting
bool mediaFlowProven(List<(DateTime, LegStats)> samples,
    {bool expectVideo = false,
    Duration window = const Duration(seconds: 6)}) {
  if (samples.length < 2) return false;
  final last = samples.last;
  final lp = last.$2.audioPacketsIn, lb = last.$2.audioBytesIn;
  if (lp == null || lb == null) return false;
  // the newest sample at least [window] older than the last one
  (DateTime, LegStats)? base;
  for (final s in samples) {
    if (last.$1.difference(s.$1) >= window) base = s;
  }
  if (base == null) return false;
  final bp = base.$2.audioPacketsIn, bb = base.$2.audioBytesIn;
  if (bp == null || bb == null || lp <= bp || lb <= bb) return false;
  // packets grew at EVERY step (never stalled for a whole stats period)
  int? prev;
  for (final s in samples) {
    if (s.$1.isBefore(base.$1)) continue;
    final p = s.$2.audioPacketsIn;
    if (p == null) return false;
    if (prev != null && p <= prev) return false;
    prev = p;
  }
  // video: frames decoded AND still growing (gatefix 25f02670 bar)
  if (expectVideo) {
    final lf = last.$2.videoFramesDecoded ?? 0;
    final bf = base.$2.videoFramesDecoded ?? 0;
    if (lf <= 0 || lf <= bf) return false;
  }
  return true;
}

/// world-class 14 Dec: is this leg's connection weak right now? Over the
/// last ~3 samples: more than 8 % of the audio packets lost, or the round
/// trip above 600 ms (the 1:1 call's "poor" bar).
@visibleForTesting
bool legIsWeak(List<(DateTime, LegStats)> samples) {
  if (samples.length < 2) return false;
  final last = samples.last.$2;
  final r = last.rttMs;
  if (r != null && r > 600) return true;
  final base = samples[samples.length >= 4 ? samples.length - 4 : 0].$2;
  final dl = (last.audioPacketsLost ?? 0) - (base.audioPacketsLost ?? 0);
  final dr = (last.audioPacketsIn ?? 0) - (base.audioPacketsIn ?? 0);
  if (dl + dr <= 0) return false;
  return dl * 100 / (dl + dr) > 8;
}

/// The grid shape for [n] tiles: (columns, rows). 1 -> 1x1, 2 -> 1x2,
/// 3-4 -> 2x2, 5-6 -> 2x3, 7-8 -> 2x4.
(int, int) gridShape(int n) {
  if (n <= 1) return (1, 1);
  if (n == 2) return (1, 2);
  const cols = 2;
  return (cols, (n + cols - 1) ~/ cols);
}

class GroupCallController extends ChangeNotifier {
  GroupCallController({
    required this.media,
    required this.signaling,
    required this.roomId,
    required this.myId,
    this.video = false,
    this.answerCallId,
    this.adoptCallId,
    this.sinceSeq = 0,
    this.onMobileData = false,
    this.networkEvents,
    DateTime Function()? now,
    this.pollEvery = const Duration(seconds: 3),
    this.statsEvery = const Duration(seconds: 1),
    this.offerWait = const Duration(seconds: 4),
    this.repairAfter = const Duration(seconds: 10),
    this.quickRepairAfter = const Duration(seconds: 2),
    this.recoverAfter = const Duration(seconds: 4),
    this.netSettle = const Duration(milliseconds: 1500),
    this.maxRestarts = 3,
  }) : now = now ?? DateTime.now;

  final GroupMedia media;
  final GroupSignaling signaling;
  final int roomId;
  /// My user id (learned from the snapshot's `is_me` when 0).
  int myId;
  bool video;

  /// The group ring I answer (accepted by join).
  final int? answerCallId;

  /// A live 1:1 call handed over to this engine (Add person / upgrade).
  final int? adoptCallId;

  /// Events at or below this seq were before this engine (stale).
  int sinceSeq;
  /// Low-data mode: on mobile data (or the "Low-data calls" setting) video
  /// is capped at 150 kbps per person and 5+ people start camera-off.
  bool onMobileData;

  /// 'wifi' | 'cellular' | 'other' | 'lost' (CallNative.networkChanges).
  final Stream<String>? networkEvents;
  StreamSubscription<String>? _netSub;
  final DateTime Function() now;
  final Duration pollEvery;
  final Duration statsEvery;
  final Duration offerWait;
  final Duration repairAfter;

  /// gcall-net: the SERVER ended a leg while both people are still in the
  /// call (e.g. one phone lost its network for a while) -> ask for a fresh
  /// leg after this, not after [repairAfter] (calls2emu 50938493506: the
  /// 10 s wait was half of the 23 s reconnect after a 10 s drop).
  final Duration quickRepairAfter;
  Timer? _quickRepair;

  /// A leg stuck in "disconnected" this long is re-negotiated (ICE restart
  /// with a fresh peer) — poor network / Wi-Fi <-> data, not a dead call.
  final Duration recoverAfter;

  /// h1-nightly (calls2emu run 51623788349, gc3_netdrop 45.8 s > 30 s): when
  /// a phone comes back from a total drop its radios come up one by one and
  /// the OS reports cellular -> Wi-Fi -> cellular -> Wi-Fi within seconds.
  /// Each report re-negotiated EVERY leg at once, so every fresh offer /
  /// answer was thrown away by the next report before ICE could finish
  /// (answers g=1, g=2, g=3 all stuck "connecting") and only the 10 s full
  /// repair got the call back. Now the legs are re-negotiated ONCE, when the
  /// network has stopped changing for this long (a single switch costs at
  /// most this much extra).
  final Duration netSettle;
  Timer? _netTimer;
  bool _netBackPending = false;
  final int maxRestarts;

  GroupCallPhase phase = GroupCallPhase.joining;
  GroupEndReason endReason = GroupEndReason.none;
  String kind = 'voice';
  String groupName = '';
  int maxPeople = 8;
  int free = 7;
  String fullMessage = '';
  int videoKbps = 150;
  double dataMbPerMin = 0;
  bool muted = false;
  bool cameraOn = false;
  bool speakerOn = false;
  DateTime? connectedAt;
  final List<String> log = [];

  /// netswitch: the same entries as [log], each with the phone's clock
  /// (HH:MM:SS.mmm) so a slow recovery can be read step by step next to the
  /// other phones' logs and logcat. Ids and states only — no names, numbers
  /// or addresses.
  final List<String> timeline = [];

  void _log(String s) {
    log.add(s);
    final t = now();
    String two(int v) => v.toString().padLeft(2, '0');
    timeline.add('${two(t.hour)}:${two(t.minute)}:${two(t.second)}.'
        '${t.millisecond.toString().padLeft(3, '0')} $s');
  }

  final Map<int, GroupTile> _tiles = {};
  final Map<int, _Leg> _legs = {};
  final Set<int> _seen = {};
  final Map<int, DateTime> _missingSince = {};
  List<Map<String, dynamic>> _ice = const [];
  StreamSubscription<Map<String, dynamic>>? _evSub;
  StreamSubscription<LegCandidate>? _candSub;
  StreamSubscription<LegLink>? _linkSub;
  Timer? _poll;
  Timer? _statsTimer;
  Future<void> _chain = Future<void>.value();
  bool _refreshing = false;
  bool _refreshAgain = false;

  // gcall-net (calls2emu 50930311623): snapshots come from refresh(), the
  // invite reply, the repair join and start() — before, a snapshot fetched
  // EARLIER but applied LATER (its _apply interleaved with another) closed a
  // leg that a newer snapshot had just opened ("leg+12 … leg-12 … leg+12":
  // ~15 s more setup, a re-made peer right after "all connected"). Every
  // snapshot now takes a ticket when it is REQUESTED; applies run one at a
  // time, and one older than the last applied is dropped.
  int _snapTicket = 0;
  int _appliedTicket = 0;
  // a plain flag + waiters (no long-lived Future chain: a future made in one
  // zone and awaited in another hung the widget tests in FakeAsync)
  bool _applying = false;
  final List<Completer<void>> _applyWaiters = [];

  int _ticket() => ++_snapTicket;

  Future<void> _applyFresh(int ticket, Map<String, dynamic> s) async {
    while (_applying) {
      final w = Completer<void>();
      _applyWaiters.add(w);
      await w.future;
    }
    _applying = true;
    try {
      if (ticket < _appliedTicket) {
        _log('stale snapshot $ticket<$_appliedTicket');
        return;
      }
      _appliedTicket = ticket;
      await _apply(s);
    } catch (e) {
      callLog('group_call#21', e);
    } finally {
      _applying = false;
      if (_applyWaiters.isNotEmpty) _applyWaiters.removeAt(0).complete();
    }
  }
  DateTime? _lastRepair;
  bool _disposed = false;

  bool get isEnded => phase == GroupCallPhase.ended;
  bool get isLive => phase == GroupCallPhase.live;
  bool get isVideo => kind == 'video';

  /// Tiles: the other people first (joined, then ringing), me last.
  List<GroupTile> get tiles {
    final others = _tiles.values
        .where((t) => !t.isMe && (t.inCall || t.ringing))
        .toList()
      ..sort((a, b) {
        if (a.inCall != b.inCall) return a.inCall ? -1 : 1;
        return a.userId.compareTo(b.userId);
      });
    final me = _tiles[myId];
    return [...others, if (me != null) me];
  }

  /// People really in the call (me included).
  int get inCallCount => _tiles.values.where((t) => t.inCall).length;
  int get ringingCount => _tiles.values.where((t) => t.ringing).length;
  Set<int> get seatedUserIds => {
        for (final t in _tiles.values)
          if (t.inCall || t.ringing) t.userId
      };

  int? get activeSpeakerId {
    for (final t in _tiles.values) {
      if (t.speaking) return t.userId;
    }
    return null;
  }

  /// Leg ids (tests / the e2e proof).
  List<int> get legIds => _legs.keys.toList()..sort();
  int? legPeer(int legId) => _legs[legId]?.peerId;
  bool legConnected(int legId) => _legs[legId]?.connected ?? false;

  /// Strict proof per leg: media flows FROM that person to me.
  Map<int, bool> get mediaProof => {
        for (final l in _legs.values)
          l.peerId: mediaFlowProven(l.samples,
              expectVideo: isVideo && (_tiles[l.peerId]?.camera ?? false))
      };

  /// Evidence for every leg (e2e logs; never sent anywhere).
  Future<Map<int, Map<String, dynamic>>> evidence() async => {
        for (final id in legIds) id: await media.debugEvidence(id)
      };

  /// Bytes this call used on this phone (all legs).
  int get dataBytes {
    var n = 0;
    for (final l in _legs.values) {
      if (l.samples.isEmpty) continue;
      final s = l.samples.last.$2;
      n += (s.bytesSent ?? 0) + (s.bytesReceived ?? 0);
    }
    return n;
  }

  // ------------------------------------------------------------- lifecycle
  /// [initial]: the snapshot the start / invite call returned (else join).
  Future<void> start({Map<String, dynamic>? initial}) async {
    _log('start room=$roomId');
    signaling.setFast(true);
    _evSub = signaling.events.listen((e) {
      _chain = _chain.then((_) => _onEvent(e)).catchError((Object err) {
        callLog('group_call#1', err);
      });
    });
    var snap = initial;
    var startTicket = _ticket();
    final firstKind = '${initial?['kind'] ?? (video ? 'video' : 'voice')}';
    kind = firstKind;
    video = firstKind == 'video';
    try {
      await media.open(video: video);
    } on MediaOpenException catch (e) {
      await _end(e.denied ? GroupEndReason.mediaDenied : GroupEndReason.mediaError,
          tellServer: true);
      return;
    } catch (e) {
      callLog('group_call#2', e);
      await _end(GroupEndReason.mediaError, tellServer: true);
      return;
    }
    if (_disposed || isEnded) return;
    _log('media-open'); // speed-slow3: setup timeline
    cameraOn = video && !media.cameraUnavailable;
    speakerOn = video;
    _netSub = networkEvents?.listen(_onNetwork, onError: (_) {});
    _candSub = media.localCandidates.listen(_onLocalCandidate);
    _linkSub = media.linkStates.listen(_onLink);
    try {
      if (snap == null || adoptCallId != null || answerCallId != null) {
        startTicket = _ticket();
        snap = await signaling.join(roomId, callId: answerCallId);
        _log('joined'); // speed-slow3: setup timeline
      }
    } catch (e) {
      callLog('group_call#3', e);
      final code = _codeOf(e);
      await _end(
          code == 'full'
              ? GroupEndReason.full
              : code == 'unavailable' || code == 'not_found'
                  ? GroupEndReason.unavailable
                  : code == 'call_ended'
                      ? GroupEndReason.ended
                      : GroupEndReason.network,
          tellServer: false);
      return;
    }
    final seq = (snap['seq'] as num?)?.toInt();
    if (seq != null && seq > sinceSeq) sinceSeq = seq;
    // low data: 5+ people on mobile data start with the camera off
    final people = ((snap['seats_taken'] as num?)?.toInt() ?? 2);
    if (cameraOn && onMobileData && people >= 5) {
      cameraOn = false;
      await media.setCameraEnabled(false);
      unawaited(signaling.media(roomId, camera: false).catchError((_) {}));
    } else if (video) {
      unawaited(signaling.media(roomId, camera: cameraOn).catchError((_) {}));
    }
    phase = GroupCallPhase.live;
    await _applyFresh(startTicket, snap);
    _poll = Timer.periodic(pollEvery, (_) => unawaited(refresh()));
    _statsTimer = Timer.periodic(statsEvery, (_) => unawaited(_sampleStats()));
    _notify();
  }

  static String _codeOf(Object e) => e is GroupCallError ? e.code : '';

  /// Gallery / widget previews: show [snap] as a live call (no media, no
  /// server, no timers).
  @visibleForTesting
  void preview(Map<String, dynamic> snap) {
    phase = GroupCallPhase.live;
    kind = '${snap['kind'] ?? kind}';
    cameraOn = kind == 'video';
    unawaited(_apply(snap));
  }

  /// Re-read the room (poll, group.state, an unknown leg's event).
  Future<void> refresh() async {
    if (isEnded || _disposed) return;
    // gcall3: not before start() has the mic open and has joined — a room
    // event while getUserMedia is still running used to open a leg on a
    // peer with NO mic track (answer recvonly: the others never hear me;
    // CI 49631759857, a voice 1:1 handed over to a group call). start()
    // applies the fresh snapshot itself once the mic is open.
    if (phase == GroupCallPhase.joining) return;
    if (_refreshing) {
      _refreshAgain = true;
      return;
    }
    _refreshing = true;
    try {
      final t = _ticket();
      final s = await signaling.snapshot(roomId);
      await _applyFresh(t, s);
    } catch (e) {
      callLog('group_call#4', e);
      if (_codeOf(e) == 'not_found') {
        await _end(GroupEndReason.ended, tellServer: false);
      }
    } finally {
      _refreshing = false;
    }
    if (_refreshAgain && !isEnded) {
      _refreshAgain = false;
      await refresh();
    }
  }

  Future<void> _apply(Map<String, dynamic> s) async {
    if (isEnded) return;
    if (s['ice'] is Map && (s['ice'] as Map)['iceServers'] is List) {
      _ice = ((s['ice'] as Map)['iceServers'] as List)
          .whereType<Map>()
          .map((m) => m.cast<String, dynamic>())
          .toList();
    }
    kind = '${s['kind'] ?? kind}';
    groupName = '${s['group_name'] ?? groupName}';
    maxPeople = (s['max'] as num?)?.toInt() ?? maxPeople;
    free = (s['free'] as num?)?.toInt() ?? free;
    fullMessage = '${s['full_message'] ?? fullMessage}';
    final vk = (s['video_kbps'] as num?)?.toInt();
    if (vk != null && vk != videoKbps) {
      videoKbps = vk;
      if (isVideo) {
        unawaited(media
            .setVideoKbps(onMobileData ? (vk < 150 ? vk : 150) : vk)
            .catchError((_) {}));
      }
    }
    dataMbPerMin = (s['data_mb_per_min'] as num?)?.toDouble() ?? dataMbPerMin;
    if (s['live'] == false || s['state'] == 'ended') {
      await _end(GroupEndReason.ended, tellServer: false);
      return;
    }
    // tiles
    final seen = <int>{};
    for (final m in (s['members'] as List? ?? const []).whereType<Map>()) {
      final id = (m['user_id'] as num?)?.toInt();
      if (id == null) continue;
      if (m['is_me'] == true) myId = id;
      seen.add(id);
      final t = _tiles[id] ??= GroupTile(
          userId: id, name: '${m['name'] ?? ''}', isMe: id == myId);
      t
        ..name = '${m['name'] ?? t.name}'
        ..photoUrl = '${m['photo_url'] ?? ''}'
        ..photoV = '${m['photo_v'] ?? ''}'
        ..state = '${m['state'] ?? t.state}'
        ..muted = m['muted'] == true
        ..camera = m['camera'] == true
        ..host = m['host'] == true;
    }
    _tiles.removeWhere((id, _) => !seen.contains(id));
    final me = _tiles[myId];
    if (me != null && me.state != 'joined' && phase == GroupCallPhase.live) {
      await _end(GroupEndReason.left, tellServer: false);
      return;
    }
    // legs
    final live = <int>{};
    for (final l in (s['legs'] as List? ?? const []).whereType<Map>()) {
      final id = (l['call_id'] as num?)?.toInt();
      final peer = (l['peer_id'] as num?)?.toInt();
      if (id == null || peer == null) continue;
      live.add(id);
      if (!_legs.containsKey(id)) {
        // a newer leg with the same person replaces an old one
        for (final old in _legs.values.where((x) => x.peerId == peer).toList()) {
          await _closeLeg(old.callId);
        }
        await _openLeg(id, peer, l['offerer'] == true);
      }
    }
    for (final id in _legs.keys.toList()) {
      if (!live.contains(id)) await _closeLeg(id);
    }
    for (final t in _tiles.values) {
      final leg = _legs.values.where((l) => l.peerId == t.userId);
      t.legId = leg.isEmpty ? null : leg.first.callId;
      t.connected = leg.isNotEmpty && leg.first.connected;
    }
    _checkMissing();
    _notify();
  }

  /// A person in the call I have no leg with for [repairAfter] -> ask the
  /// server to (re)open my legs (idempotent).
  void _checkMissing() {
    if (!isLive) return;
    final t = now();
    var need = false;
    for (final tile in _tiles.values) {
      if (tile.isMe || !tile.inCall) {
        _missingSince.remove(tile.userId);
        continue;
      }
      if (tile.legId != null) {
        _missingSince.remove(tile.userId);
        continue;
      }
      final since = _missingSince[tile.userId] ??= t;
      if (t.difference(since) >= repairAfter) need = true;
    }
    final last = _lastRepair;
    if (need && (last == null || t.difference(last) >= repairAfter)) {
      _lastRepair = t;
      _log('repair');
      final tk = _ticket();
      unawaited(signaling
          .join(roomId)
          .then((s) => _applyFresh(tk, s))
          .catchError((Object e) {
        callLog('group_call#5', e);
      }));
    }
  }

  void _scheduleQuickRepair() {
    if (isEnded || _disposed) return;
    _quickRepair?.cancel();
    _quickRepair = Timer(quickRepairAfter, () {
      _quickRepair = null;
      if (isEnded || _disposed || !isLive) return;
      // the refresh after the "ended" event has updated the tiles by now:
      // only someone STILL in the call without a leg needs one
      final missing = _tiles.values
          .any((t) => !t.isMe && t.inCall && t.legId == null);
      if (!missing) return;
      _lastRepair = now();
      _log('repair quick');
      final tk = _ticket();
      unawaited(signaling
          .join(roomId)
          .then((s) => _applyFresh(tk, s))
          .catchError((Object e) {
        callLog('group_call#22', e);
      }));
    });
  }

  // ------------------------------------------------------------------ legs
  Future<void> _openLeg(int id, int peer, bool offerer) async {
    final leg = _Leg(id, peer, offerer, id == adoptCallId);
    _legs[id] = leg;
    _log('leg+$id peer=$peer ${offerer ? 'offer' : 'answer'}');
    try {
      await media.addPeer(id, _ice, video: isVideo);
      if (leg.closed || isEnded) {
        // speed-slow3: the leg was closed while its peer was being made
        // (legs now open side by side) — never leave a live peer (mic /
        // camera tracks) behind for it
        await media.closePeer(id);
        return;
      }
      leg.peerReady = true;
      _log('peer $id'); // speed-slow3: setup timeline
    } catch (e) {
      callLog('group_call#6', e);
      return;
    }
    // an offer / ICE sent before this phone listened
    for (var attempt = 0; attempt < 3 && !leg.closed && !isEnded; attempt++) {
      try {
        for (final e in await signaling.backlog(id)) {
          await _onEvent(e);
        }
        break;
      } catch (e) {
        // speed-slow3 (gc3_netdrop 51705427138): this read failing while the
        // network switched lost the offer that came before the leg (the
        // other side only re-offered ~12 s later, and the server swept the
        // leg). Try again shortly; the live poll keeps running meanwhile.
        callLog('group_call#7', e);
        if (attempt < 2) {
          await Future<void>.delayed(Duration(milliseconds: 500 * (attempt + 1)));
        }
      }
    }
    if (leg.closed) return;
    if (offerer) {
      await _serial(leg, () async {
        if (leg.gen == 0) await _sendOfferNow(leg);
      });
    } else if (!leg.remoteSet) {
      // the offerer sends its offer when it sees the leg; if none comes
      // (it went to a handed-over 1:1 screen, or was lost) ask for one.
      // A handed-over leg asks sooner: its old offer is gone for sure.
      leg.offerWait = Timer(
          leg.adopted ? const Duration(milliseconds: 1500) : offerWait, () {
        if (!leg.remoteSet && !leg.closed) _askOffer(leg);
      });
    }
  }

  /// netswitch: how many times the answerer asks for one offer before it
  /// leaves the leg to the recover / repair paths.
  static const _maxAsks = 3;
  static const _netReask = Duration(milliseconds: 1500);

  /// [net]: asked because THIS phone's network changed — the offerer may
  /// restart ICE on the same peer instead of building a fresh one.
  void _askOffer(_Leg leg, {int tries = 0, bool net = false}) {
    _log('ask-offer ${leg.callId}${tries > 0 ? ' again' : ''}');
    unawaited(signaling
        .signal(leg.callId, 'restart_request',
            {'g': leg.gen, if (net) 'ice': 1})
        .catchError((_) {}));
    // netswitch (gc3_netdrop): an ask sent the moment the network came back
    // can die with the old network's socket — and nothing asked again, so
    // the leg sat dead until the server ended it. No offer within
    // [offerWait] -> ask again (bounded).
    leg.askWait?.cancel();
    final g0 = leg.gen;
    // netswitch (e2e 51779100301): the first ask after a network change
    // goes out on a brand-new connection over the just-up network and took
    // 4.2 s to arrive (the re-ask on the warm connection: 0.2 s) -> a
    // network-change ask is repeated sooner. The offerer drops a repeat of
    // an ask it has just answered (the 2 s rule), so this never doubles work.
    final wait = net && offerWait > _netReask ? _netReask : offerWait;
    leg.askWait = Timer(wait, () {
      leg.askWait = null;
      if (leg.closed || leg.connected || isEnded || _disposed || _netLost) {
        return;
      }
      if (leg.gen != g0 || tries + 1 >= _maxAsks) return; // an offer came
      _askOffer(leg, tries: tries + 1, net: net);
    });
  }

  /// Run [fn] after every earlier negotiation step of [leg] (never two at
  /// once). Errors are logged, never break the queue.
  Future<void> _serial(_Leg leg, Future<void> Function() fn) {
    final next = leg.ops.then((_) => fn()).catchError((Object e) {
      callLog('group_call#19', e);
    });
    leg.ops = next;
    return next;
  }

  /// Only from inside [_serial] for this leg.
  ///
  /// [iceRestart] (netswitch): the other phone moved to a new network and
  /// this leg's peer is negotiated — restart ICE on it (no teardown, no new
  /// tracks, no new DTLS handshake: seconds less on a busy phone).
  Future<void> _sendOfferNow(_Leg leg, {bool iceRestart = false}) async {
    if (leg.closed || isEnded) return;
    leg.builtAt = now();
    if (leg.gen > 0 && !iceRestart) {
      // a fresh peer for every re-offer: no half-renegotiated state
      await _rebuildPeer(leg);
    }
    leg.gen++;
    leg.remoteSet = false;
    leg.pending.clear();
    leg.iceRestartGen = iceRestart ? leg.gen : null;
    try {
      final offer = await media.createOffer(leg.callId, iceRestart: iceRestart);
      await signaling.signal(leg.callId, 'offer',
          {...offer, 'g': leg.gen, if (iceRestart) 'r': 1});
      leg.offeredAt = now(); // sent (a failed send never blocks an ask)
      _log('offer ${leg.callId} g=${leg.gen}');
      if (iceRestart) _log('ice restart ${leg.callId} g=${leg.gen}');
    } catch (e) {
      callLog('group_call#8', e);
    }
  }

  Future<void> _rebuildPeer(_Leg leg) async {
    leg.peerReady = false;
    leg.connected = false;
    try {
      await media.closePeer(leg.callId);
      if (leg.closed || isEnded) return;
      await media.addPeer(leg.callId, _ice, video: isVideo);
      if (leg.closed || isEnded) {
        // gcall-net: the leg was closed while its peer was being rebuilt —
        // never leave a live peer (mic / camera tracks) behind for it
        await media.closePeer(leg.callId);
        return;
      }
      leg.peerReady = true;
    } catch (e) {
      callLog('group_call#9', e);
    }
  }

  Future<void> _closeLeg(int id) async {
    final leg = _legs.remove(id);
    if (leg == null) return;
    leg.closed = true;
    leg.offerWait?.cancel();
    leg.askWait?.cancel();
    leg.reofferLater?.cancel();
    leg.recover?.cancel();
    _log('leg-$id');
    try {
      await media.closePeer(id);
    } catch (e) {
      callLog('group_call#10', e);
    }
    final t = _tiles[leg.peerId];
    if (t != null) {
      t.legId = null;
      t.connected = false;
      t.speaking = false;
    }
  }

  // ---------------------------------------------------------------- events
  Future<void> _onEvent(Map<String, dynamic> e) async {
    if (isEnded || _disposed) return;
    final seq = (e['seq'] as num?)?.toInt();
    if (seq != null) {
      if (seq <= sinceSeq) return;
      if (!_seen.add(seq)) return;
    }
    final topic = '${e['topic'] ?? ''}';
    final p = (e['payload'] is Map)
        ? (e['payload'] as Map).cast<String, dynamic>()
        : const <String, dynamic>{};
    if (topic.startsWith('group.')) {
      if ((p['room_id'] as num?)?.toInt() != roomId) return;
      if (p['ended'] == true) {
        await _end(GroupEndReason.ended, tellServer: false);
        return;
      }
      unawaited(refresh());
      return;
    }
    if (topic != 'call.signal' && topic != 'call.state') return;
    final id = (p['call_id'] as num?)?.toInt();
    if (id == null) return;
    final leg = _legs[id];
    if (topic == 'call.state') {
      if (leg != null && p['phase'] == 'ended') {
        await _closeLeg(id);
        _scheduleQuickRepair();
        _notify();
      }
      // a ring I placed was answered / declined, or a leg I don't know
      if (p['room_id'] != null || leg != null) unawaited(refresh());
      return;
    }
    if (leg == null) {
      // a signal for a leg this phone has not opened yet: the snapshot
      // brings the leg, its backlog replays this signal
      if (seq != null) _seen.remove(seq);
      unawaited(refresh());
      return;
    }
    if (!leg.peerReady) {
      if (seq != null) _seen.remove(seq);
      return; // _openLeg replays the backlog once the peer exists
    }
    final kind = '${p['kind'] ?? ''}';
    final data = (p['data'] is Map)
        ? (p['data'] as Map).cast<String, dynamic>()
        : const <String, dynamic>{};
    // speed-slow3: queued on THIS leg's own strict order (_serial keeps the
    // arrival order), not awaited here — the one event chain of all legs
    // used to wait for this leg's slow step (an offer being made, an answer
    // being set up), so the other person's offer / ICE sat behind it (CI: an
    // offer answered ~5 s after it arrived).
    unawaited(_onSignal(leg, kind, data));
  }

  Future<void> _onSignal(_Leg leg, String kind, Map<String, dynamic> data) =>
      _serial(leg, () => _onSignalNow(leg, kind, data));

  Future<void> _onSignalNow(
      _Leg leg, String kind, Map<String, dynamic> data) async {
    if (leg.closed || isEnded) return;
    final g = (data['g'] as num?)?.toInt() ?? 0;
    switch (kind) {
      case 'offer':
      case 'restart_offer':
        if (leg.offerer) return; // roles come from the server: never glare
        if (g != 0 && g < leg.gen) return; // an older offer
        // netswitch: the SAME offer again (a signal resent after a network
        // switch) must not tear down the peer that is answering it
        if (g != 0 && g == leg.gen && leg.remoteSet) return;
        leg.offerWait?.cancel();
        leg.askWait?.cancel();
        _log('offer-in ${leg.callId} g=$g'); // speed-slow3: setup timeline
        leg.builtAt = now();
        // netswitch: an ICE restart of the session this peer holds is
        // answered on the same peer; anything else gets a fresh one
        final restart = (data['r'] == 1 || data['r'] == true) &&
            leg.remoteSet &&
            leg.peerReady &&
            g == leg.gen + 1;
        if (leg.remoteSet && !restart) await _rebuildPeer(leg);
        leg.gen = g;
        try {
          final ans = await media.acceptOffer(leg.callId, _sdp(data));
          leg.remoteSet = true;
          final body = {...ans, 'g': g};
          try {
            await signaling.signal(leg.callId, 'answer', body);
            _log('answer ${leg.callId} g=$g');
          } catch (e) {
            // speed-slow3 (gc3_netdrop): a failed answer send (the network
            // flapping right after it came back) was dropped silently — the
            // offerer waited for an answer that never came until a re-offer
            // (+8 s), and the offer's early ICE was never applied (the flush
            // below was skipped). Resend it; apply the ICE either way.
            callLog('group_call#23', e);
            _resendAnswer(leg, body, g);
          }
          await _flush(leg);
        } catch (e) {
          callLog('group_call#11', e);
        }
        return;
      case 'answer':
      case 'restart_answer':
        if (!leg.offerer || g != leg.gen || leg.remoteSet) return;
        _log('answer-in ${leg.callId} g=$g'); // speed-slow3: setup timeline
        try {
          await media.setAnswer(leg.callId, _sdp(data));
          leg.remoteSet = true;
          await _flush(leg);
        } catch (e) {
          callLog('group_call#12', e);
          // netswitch: the other phone answered the ICE restart from a
          // different peer -> a fresh peer for both, at once
          if (leg.iceRestartGen == g && !leg.closed && !isEnded) {
            _log('ice restart ${leg.callId} refused -> fresh peer');
            await _sendOfferNow(leg);
          }
        }
        return;
      case 'ice':
        if (g != 0 && g < leg.gen) return; // an older peer's candidate
        if (!leg.remoteSet || (g != 0 && g > leg.gen)) {
          leg.pending.add(data);
          return;
        }
        try {
          await media.addCandidate(leg.callId, data);
        } catch (e) {
          callLog('group_call#13', e);
        }
        return;
      case 'restart_request':
        if (!leg.offerer) return;
        // speed-slow3: the asker had not yet seen the offer this phone just
        // sent (its generation is older) — the offer is on its way. A handed-
        // over leg asks after 1.5 s, and making + sending the first offer
        // took ~3.6 s on the CI emulator: the re-offer rebuilt the peer and
        // started the whole negotiation again (+~2.5 s). Give the sent offer
        // the same wait an answerer gives an offer ([offerWait]); re-offer
        // only if no answer came by then. A real failure (same generation,
        // or an answer already set) still re-offers at once. The wait is
        // 3x [offerWait]: on a busy 2-core phone the asker can need ~10 s to
        // set up its answer (calls2emu 51755483674: re-offered after 4 s ->
        // the answerer started over and the server swept the leg at 20 s);
        // a truly lost offer is still re-sent well before that sweep.
        final sent = leg.offeredAt;
        if (g < leg.gen && !leg.remoteSet && sent != null &&
            now().difference(sent) < offerWait) {
          _log('reoffer-later ${leg.callId} g=${leg.gen}');
          final gen = leg.gen;
          leg.reofferLater?.cancel();
          leg.reofferLater = Timer(offerWait * 3, () {
            if (leg.closed || isEnded || leg.remoteSet || leg.gen != gen) return;
            unawaited(_serial(leg, () => _sendOfferNow(leg)));
          });
          return;
        }
        // netswitch: the asker had not seen my newest offer yet (its g is
        // older) and that offer is only moments old: it is on its way —
        // a second fresh peer now would only kill it (the asker asks again
        // after [offerWait] if it really got lost).
        final last = leg.offeredAt;
        if (g < leg.gen &&
            last != null &&
            now().difference(last) < const Duration(seconds: 2)) {
          _log('ask-offer ${leg.callId} g=$g skipped (offer g=${leg.gen} just sent)');
          return;
        }
        // netswitch: the asker's network changed and both hold the session
        // of my newest offer -> ICE restart on the same peer
        final ice = data['ice'] == 1 || data['ice'] == true;
        await _sendOfferNow(leg,
            iceRestart: ice &&
                g == leg.gen &&
                leg.gen > 0 &&
                leg.remoteSet &&
                leg.peerReady);
        return;
      default:
        return;
    }
  }

  /// speed-slow3: resend an answer whose send failed (0.7 / 1.4 / 2.1 s),
  /// outside the leg's queue. A duplicate is harmless: the offerer ignores an
  /// answer once one of that generation is set. Stops when the leg is gone,
  /// a newer offer came, or the pair is connected.
  void _resendAnswer(_Leg leg, Map<String, dynamic> body, int g,
      [int attempt = 0]) {
    if (attempt >= 3) return;
    Timer(Duration(milliseconds: 700 * (attempt + 1)), () {
      if (leg.closed || isEnded || _disposed || leg.gen != g || leg.connected) {
        return;
      }
      _log('resend answer ${leg.callId} g=$g');
      signaling.signal(leg.callId, 'answer', body).then((_) {},
          onError: (Object e) {
        callLog('group_call#24', e);
        _resendAnswer(leg, body, g, attempt + 1);
      });
    });
  }

  static Map<String, dynamic> _sdp(Map<String, dynamic> d) =>
      {'type': d['type'], 'sdp': d['sdp']};

  Future<void> _flush(_Leg leg) async {
    final keep = <Map<String, dynamic>>[];
    for (final c in List.of(leg.pending)) {
      final g = (c['g'] as num?)?.toInt() ?? 0;
      if (g != 0 && g < leg.gen) continue;
      if (g != 0 && g > leg.gen) {
        keep.add(c);
        continue;
      }
      try {
        await media.addCandidate(leg.callId, c);
      } catch (e) {
        callLog('group_call#14', e);
      }
    }
    leg.pending
      ..clear()
      ..addAll(keep);
  }

  void _onLocalCandidate(LegCandidate c) {
    final leg = _legs[c.legId];
    if (leg == null || isEnded) return;
    unawaited(signaling
        .signal(c.legId, 'ice', {...c.candidate, 'g': leg.gen})
        .catchError((_) {}));
  }

  void _onLink(LegLink l) {
    final leg = _legs[l.legId];
    if (leg == null || isEnded) return;
    _log('link ${l.legId} ${l.state.name}');
    switch (l.state) {
      case MediaLinkState.connected:
        leg.recover?.cancel();
        leg.recover = null;
        leg.askWait?.cancel();
        leg.askWait = null;
        leg.connected = true;
        leg.restarts = 0;
        leg.reportedReconnect = false;
        connectedAt ??= now();
        if (!leg.reportedConnected) {
          leg.reportedConnected = true;
          unawaited(signaling.event(leg.callId, 'connected').then((_) {},
              onError: (Object e) => callLog('group_call#15', e)));
        }
        break;
      case MediaLinkState.failed:
        leg.recover?.cancel();
        leg.recover = null;
        leg.connected = false;
        _reportReconnect(leg);
        if (leg.restarts >= maxRestarts) {
          // give this pair up; the server ends the leg and the repair path
          // opens a fresh one if both are still in the call
          unawaited(signaling.event(leg.callId, 'fail').then((_) {},
              onError: (Object _) {}));
          break;
        }
        leg.restarts++;
        _renegotiate(leg);
        break;
      case MediaLinkState.disconnected:
        leg.connected = false;
        _reportReconnect(leg);
        leg.recover ??= Timer(recoverAfter, () {
          leg.recover = null;
          if (leg.closed || leg.connected || isEnded) return;
          _log('recover ${leg.callId}');
          _renegotiate(leg);
        });
        break;
      default:
        break;
    }
    final t = _tiles[leg.peerId];
    if (t != null) t.connected = leg.connected;
    _notify();
  }

  /// netswitch (nightly-h6c gc3_netdrop, run 51717257380): a CONNECTED leg
  /// lost its media path. Tell the server ONCE, like the 1:1 call does
  /// ('reconnect' -> state reconnecting): the side that went silent (a phone
  /// whose network dropped) then gets the 35 s reconnect grace. Before, the
  /// server ended every leg of that phone at the 15 s heartbeat — B came
  /// back to no legs at all, and the fresh legs (repair, new offers, a 20 s
  /// connect deadline) took 37-46 s instead of one ICE restart.
  void _reportReconnect(_Leg leg) {
    if (!leg.reportedConnected || leg.reportedReconnect) return;
    leg.reportedReconnect = true;
    // connected again -> report it again (the server's state goes active)
    leg.reportedConnected = false;
    _log('reconnect ${leg.callId}');
    unawaited(signaling.event(leg.callId, 'reconnect').then((_) {},
        onError: (Object e) => callLog('group_call#25', e)));
  }

  /// One side re-negotiates a leg: the offerer sends a fresh offer (new
  /// peer, ICE restart), the answerer asks for one.
  void _renegotiate(_Leg leg, {bool net = false}) {
    if (leg.closed || isEnded) return;
    if (leg.offerer) {
      unawaited(_serial(leg, () => _sendOfferNow(leg)));
    } else {
      _askOffer(leg, net: net);
    }
  }

  String? _netKind;

  /// The phone lost its network mid-call (no Wi-Fi, no data).
  bool _netLost = false;

  /// netswitch: when the phone last reported a network event.
  DateTime? _netEventAt;

  void _onNetwork(String kind) {
    _netEventAt = now();
    if (kind == 'lost') {
      // gcall-net (21 Dec): remember the outage. Offers / 'fail' events sent
      // while offline are lost, so the legs must be re-negotiated when ANY
      // network comes back — also the SAME kind (Wi-Fi off -> Wi-Fi on), which
      // before this was "no change" and left the legs dead.
      _netLost = true;
      _log('net lost');
      return;
    }
    final back = _netLost;
    _netLost = false;
    final changed = back || (_netKind != null && _netKind != kind);
    _netKind = kind;
    final Object s = signaling;
    if (s is GroupNetworkHints) {
      try {
        s.networkChanged(kind);
      } catch (e) {
        callLog('group_call#20', e);
      }
    }
    final mobile = kind == 'cellular';
    if (mobile != onMobileData) {
      onMobileData = mobile;
      if (isVideo) {
        unawaited(media
            .setVideoKbps(mobile && videoKbps > 150 ? 150 : videoKbps)
            .catchError((_) {}));
      }
    }
    _log('net $kind');
    // world-class 14 Dec: Wi-Fi <-> mobile data — every leg's old network
    // path is gone; re-negotiate them all NOW (the 1:1 call does the same)
    // instead of a 10-30 s silent freeze until ICE gives up.
    if (changed && isLive) {
      _netBackPending = _netBackPending || back;
      _netTimer?.cancel();
      _netTimer = Timer(netSettle, () {
        _netTimer = null;
        final wasBack = _netBackPending;
        _netBackPending = false;
        if (_netLost || !isLive || isEnded || _disposed) return;
        _log('net settled ${_netKind ?? ''}');
        final netAt = _netEventAt;
        for (final leg in _legs.values.toList()) {
          // a fresh network = a fresh budget: restarts spent while offline
          // (every attempt failed to even leave the phone) do not count
          if (wasBack) leg.restarts = 0;
          // netswitch (e2e 51762349906: Wi-Fi -> data -> Wi-Fi): a leg whose
          // peer was built AFTER the last network event is already on this
          // network — another round would only throw that peer away (one
          // more ask -> offer -> answer, 3-5 s on a busy phone)
          final b = leg.builtAt;
          if (b != null && netAt != null && b.isAfter(netAt)) {
            _log('net fresh leg ${leg.callId}');
            continue;
          }
          _renegotiate(leg, net: true);
        }
      });
    }
    _notify();
  }

  // ----------------------------------------------------------------- stats
  /// Tests / the e2e proof: take one stats sample of every leg now.
  @visibleForTesting
  Future<void> sampleStatsNow() => _sampleStats();

  Future<void> _sampleStats() async {
    if (!isLive) return;
    final at = now();
    int? loudest;
    var changedWeak = false;
    var loudLevel = 0.04; // below this nobody is "speaking"
    for (final leg in _legs.values.toList()) {
      if (!leg.connected) continue;
      try {
        final s = await media.stats(leg.callId);
        leg.samples.add((at, s));
        if (leg.samples.length > 30) leg.samples.removeAt(0);
        final lv = s.audioLevel ?? 0;
        final tile = _tiles[leg.peerId];
        if (tile != null) {
          final w = legIsWeak(leg.samples);
          if (w != tile.weak) {
            tile.weak = w;
            changedWeak = true;
          }
        }
        if (lv > loudLevel && tile != null && !tile.muted) {
          loudLevel = lv;
          loudest = leg.peerId;
        }
      } catch (e) {
        callLog('group_call#16', e);
      }
    }
    var changed = changedWeak;
    for (final t in _tiles.values) {
      final sp = t.userId == loudest;
      if (t.speaking != sp) {
        t.speaking = sp;
        changed = true;
      }
    }
    if (changed) _notify();
  }

  // -------------------------------------------------------------- controls
  Future<void> toggleMute() async {
    muted = !muted;
    await media.setMuted(muted);
    _tiles[myId]?.muted = muted;
    unawaited(signaling.media(roomId, muted: muted).catchError((_) {}));
    _notify();
  }

  Future<void> toggleCamera() async {
    if (!isVideo || media.cameraUnavailable) return;
    cameraOn = !cameraOn;
    await media.setCameraEnabled(cameraOn);
    _tiles[myId]?.camera = cameraOn;
    unawaited(signaling.media(roomId, camera: cameraOn).catchError((_) {}));
    _notify();
  }

  Future<void> switchCamera() => media.switchCamera();

  Future<void> toggleSpeaker() async {
    speakerOn = !speakerOn;
    await media.setSpeaker(speakerOn);
    _notify();
  }

  /// Ring more people. Returns the server's per-person results
  /// ({user_id, ok, code}); the room is refreshed from the reply.
  Future<List<Map<String, dynamic>>> invite(List<int> userIds) async {
    final tk = _ticket();
    final body = await signaling.invite(roomId, userIds);
    await _applyFresh(tk, body);
    return ((body['results'] as List?) ?? const [])
        .whereType<Map>()
        .map((m) => m.cast<String, dynamic>())
        .toList();
  }

  /// The red button: leave; the others go on.
  Future<void> leave() => _end(GroupEndReason.left, tellServer: true);

  Future<void> _end(GroupEndReason reason, {required bool tellServer}) async {
    if (isEnded) return;
    phase = GroupCallPhase.ended;
    endReason = reason;
    _log('end ${reason.name}');
    _quickRepair?.cancel();
    _netTimer?.cancel();
    _poll?.cancel();
    _statsTimer?.cancel();
    await _evSub?.cancel();
    _evSub = null;
    await _netSub?.cancel();
    _netSub = null;
    signaling.setFast(false);
    final told = tellServer
        ? signaling.leave(roomId).catchError((Object e) {
            callLog('group_call#17', e);
          })
        : Future<void>.value();
    for (final id in _legs.keys.toList()) {
      await _closeLeg(id);
    }
    await _candSub?.cancel();
    await _linkSub?.cancel();
    try {
      await media.dispose();
    } catch (e) {
      callLog('group_call#18', e);
    }
    _notify();
    await told;
  }

  void _notify() {
    if (!_disposed) notifyListeners();
  }

  @override
  void dispose() {
    if (!isEnded) unawaited(leave());
    _disposed = true;
    _quickRepair?.cancel();
    _netTimer?.cancel();
    _poll?.cancel();
    _statsTimer?.cancel();
    super.dispose();
  }
}
