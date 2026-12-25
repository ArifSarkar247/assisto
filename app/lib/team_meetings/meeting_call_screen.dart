import 'dart:async';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api.dart' show ApiException;
import '../calls/call_avatar.dart';
import '../calls/call_data_prefs.dart';
import '../calls/call_keepalive.dart';
import '../calls/call_native.dart';
import '../calls/call_runtime.dart';
import '../calls/group_call_api.dart';
import '../calls/group_call_controller.dart';
import '../calls/group_mesh_media.dart' deferred as mesh;
import '../calls/media_ext.dart' show ScreenShareMedia, ScreenShareDenied;
import '../calls/screen_share.dart'
    show ScreenShareService, NativeScreenShareService;
import '../ds/ds.dart';
import '../l10n/app_localizations.dart';
import '../realtime/realtime_transport.dart' show RealtimeEvent;
import '../state.dart';
import '../theme.dart';
import '../widgets/notif_models.dart' show notifLocalizeDigits;
import 'meeting_minutes_screen.dart';
import 'meeting_notes.dart';
import 'team_meeting_api.dart';

/// meet05 (mockup 05_meeting_call, owner yes 24 Dec): a team meeting in
/// progress — the title, time and people line with the "AI notes on" chip
/// everyone sees, a 2-column grid (green border on whoever speaks, mic-off
/// icon, "+N more" beyond six), and Mic / Camera / Screen / Hand / Leave.
///
/// The live audio / video is the ordinary My Circle group call engine
/// (GroupCallController + the mesh media) on the meeting's `room_id`; the
/// room is opened by the server when the second person enters, so a host
/// alone sees the meeting and waits. The host also lets people in from the
/// waiting room here. The participant cap is the server's (measured).
class MeetingCallScreen extends StatefulWidget {
  const MeetingCallScreen({
    super.key,
    required this.api,
    required this.snapshot,
    this.controller,
    this.surface,
    this.events,
    this.sendRt,
    this.notesEngine,
    this.screenService,
    this.now,
  });

  final TeamMeetingApi api;

  /// The meeting snapshot the enter call returned.
  final Map<String, dynamic> snapshot;

  /// Gallery / tests: a pre-built (previewed) group call controller.
  final GroupCallController? controller;
  final GroupVideoSurface? surface;

  /// Tests: real-time events (null = the app transport).
  final Stream<RealtimeEvent>? events;

  /// Tests: rt/send (null = the app transport).
  final Future<void> Function(String topic, Map<String, dynamic> payload)?
  sendRt;

  final NotesEngine? notesEngine;
  final ScreenShareService? screenService;

  /// Tests / gallery: a fixed clock for the elapsed time.
  final DateTime Function()? now;

  @override
  State<MeetingCallScreen> createState() => _MeetingCallScreenState();
}

class _MeetingCallScreenState extends State<MeetingCallScreen> {
  late Map<String, dynamic> _snap = widget.snapshot;
  GroupCallController? _c;
  GroupVideoSurface? _surface;
  bool _owns = false;
  bool _starting = false;
  StreamSubscription<RealtimeEvent>? _evSub;
  Future<void> Function(String, Map<String, dynamic>)? _send;
  Timer? _poll;
  Timer? _ticker;
  Timer? _noticeTimer;
  String? _notice;
  bool _handUp = false;
  final Set<int> _hands = {};
  bool _wantMuted = false;
  bool _left = false;
  bool _keepAlive = false;
  MeetingNotesListener? _notes;
  ScreenShareService? _screenSvc;
  bool _screenOk = false;
  bool _sharing = false;
  StreamSubscription<String>? _screenStops;
  final DateTime _openedAt = DateTime.now();

  AppLocalizations get _t => AppLocalizations.of(context);
  MeetingView get _m => MeetingView(_snap);
  String _d(String s) => notifLocalizeDigits(context, s);

  @override
  void initState() {
    super.initState();
    final c = widget.controller;
    if (c != null) {
      _attach(c, widget.surface);
      // gallery / tests: a screen service given = this build can share
      if (widget.screenService != null) unawaited(_checkScreen());
      final ev = widget.events;
      if (ev != null) _evSub = ev.listen(_onRt);
      _send = widget.sendRt;
    } else {
      _owns = true;
      WidgetsBinding.instance.addPostFrameCallback((_) => _wire());
    }
    _ticker = Timer.periodic(const Duration(seconds: 1), (_) {
      if (mounted) setState(() {});
    });
  }

  void _wire() {
    if (!mounted) return;
    final ev = widget.events;
    if (ev != null) {
      _evSub = ev.listen(_onRt);
      _send = widget.sendRt;
    } else {
      try {
        final tr = CallRuntime.instance.transportFor(context.read<AppState>());
        _evSub = tr.events.listen(_onRt);
        _send =
            widget.sendRt ??
            (topic, p) async {
              await tr.send(topic, p);
            };
      } catch (_) {} // best-effort: no transport (tests) = no live events; the 5 s poll still runs
    }
    _poll = Timer.periodic(const Duration(seconds: 5), (_) => _refresh());
    _setupNotes();
    unawaited(_maybeStartCall());
  }

  // ------------------------------------------------------------ the call
  Future<void> _maybeStartCall() async {
    final room = _m.roomId;
    if (_c != null || _starting || room == null || _left || !_owns) return;
    _starting = true;
    final app = context.read<AppState>();
    final transport = CallRuntime.instance.transportFor(app);
    final api = GroupCallApi(app.api);
    final low = await CallDataPrefs.lowData();
    GroupMedia media;
    try {
      await mesh.loadLibrary();
      media = mesh.createGroupMeshMedia();
    } catch (_) {
      _starting = false;
      if (mounted) _say(_t.gcallMediaError);
      return;
    }
    if (!mounted || _left) {
      unawaited(media.dispose());
      return;
    }
    final c = GroupCallController(
      media: media,
      signaling: ApiGroupSignaling(api, transport),
      roomId: room,
      myId: app.user?.id ?? 0,
      video: _m.video,
      onMobileData: low,
      networkEvents: CallNative.networkChanges(),
    );
    _attach(c, media is GroupVideoSurface ? media as GroupVideoSurface : null);
    if (_m.video) unawaited(CallNative.keepScreenOn(true));
    await c.start();
    _starting = false;
    if (_wantMuted && !c.muted && c.isLive) await c.toggleMute();
    unawaited(_checkScreen());
  }

  void _attach(GroupCallController c, GroupVideoSurface? s) {
    _c = c;
    _surface = s;
    if (_owns) CallRuntime.instance.activeGroupRoomId = c.roomId;
    c.addListener(_onCall);
    s?.videoChanged.addListener(_onCall);
  }

  void _onCall() {
    final c = _c;
    if (c == null || !mounted) return;
    if (_owns && c.isLive && !_keepAlive) {
      _keepAlive = true;
      final t = _t;
      unawaited(
        CallKeepAlive.start(
          channelName: t.c2ChOngoing,
          title: _m.title.isNotEmpty ? _m.title : t.tmeetTitle,
          text: t.c2CallOngoingText,
          hangupLabel: t.c2CallHangup,
          onHangup: () async => _leaveOnly(),
        ),
      );
    }
    _syncNotes();
    setState(() {});
  }

  Future<void> _refresh() async {
    if (_left) return;
    try {
      final r = await widget.api.get(_m.id);
      if (!mounted || _left) return;
      setState(() => _snap = r);
      if (_m.state == 'ended' || _m.state == 'canceled') {
        await _closeAfterEnd();
        return;
      }
      unawaited(_maybeStartCall());
      _syncNotes();
    } catch (_) {
      // offline for a moment: the call itself goes on; next poll retries
    }
  }

  void _onRt(RealtimeEvent e) {
    final p = e.payload;
    final mid = (p['meeting_id'] as num?)?.toInt();
    if (mid != null && mid != _m.id) return;
    if (e.topic == 'meeting.state') {
      unawaited(_refresh());
    } else if (e.topic == 'meeting.hand') {
      final uid = (p['user_id'] as num?)?.toInt();
      if (uid == null) return;
      final up = p['up'] == true;
      setState(() => up ? _hands.add(uid) : _hands.remove(uid));
      if (up) {
        final who = _nameOf(uid);
        if (who.isNotEmpty) _say(_t.tmeetHandUp(who));
      }
    }
  }

  String _nameOf(int uid) {
    for (final p in _m.people) {
      if ((p['user_id'] as num?)?.toInt() == uid) return '${p['name'] ?? ''}';
    }
    return '';
  }

  // ------------------------------------------------------------ AI notes
  void _setupNotes() {
    if (!_m.aiNotes || !_owns) return;
    final lang = Localizations.localeOf(context).languageCode;
    final n = _notes = MeetingNotesListener(
      engine: widget.notesEngine ?? SpeechNotesEngine(),
      send: (text) async {
        await widget.api.note(_m.id, text);
      },
      localeId: lang == 'bn' ? 'bn_BD' : 'en_US',
    );
    n.addListener(() {
      if (mounted) setState(() {});
    });
    _syncNotes();
  }

  void _syncNotes() {
    final n = _notes;
    if (n == null) return;
    final c = _c;
    final muted = c?.muted ?? _wantMuted;
    unawaited(n.setActive(_m.aiNotes && _m.live && !muted && !_left));
  }

  // ------------------------------------------------------------ screen
  Future<void> _checkScreen() async {
    final c = _c;
    if (c == null || !_m.video || c.media is! ScreenShareMedia) return;
    final svc = _screenSvc = widget.screenService ?? NativeScreenShareService();
    bool ok;
    try {
      ok = await svc.available();
    } catch (_) {
      ok = false;
    }
    _screenStops ??= svc.stopRequests.listen((_) => unawaited(_stopShare()));
    if (mounted) setState(() => _screenOk = ok);
  }

  Future<void> _toggleShare() async {
    if (_sharing) {
      await _stopShare();
      return;
    }
    final c = _c;
    final svc = _screenSvc;
    if (c == null || svc == null || c.media is! ScreenShareMedia) return;
    final t = _t;
    final go = await showAppSheet<bool>(
      context: context,
      showDragHandle: true,
      builder: (ctx) => SafeArea(
        top: false,
        child: Padding(
          padding: const EdgeInsets.fromLTRB(Gap.lg, 0, Gap.lg, Gap.lg),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              DsSheetHeader(t.tmeetShareTitle),
              Text(t.tmeetShareBody, style: Theme.of(ctx).textTheme.bodyLarge),
              const SizedBox(height: Gap.sm),
              Text(t.csshConsentTip, style: Theme.of(ctx).textTheme.bodyMedium),
              const SizedBox(height: Gap.lg),
              DsButton(
                key: const Key('tmeet-share-go'),
                label: t.csshConsentGo,
                expand: true,
                onPressed: () => Navigator.of(ctx).pop(true),
              ),
              const SizedBox(height: Gap.sm),
              DsButton.secondary(
                label: t.csshConsentNo,
                expand: true,
                onPressed: () => Navigator.of(ctx).pop(false),
              ),
            ],
          ),
        ),
      ),
    );
    if (go != true || !mounted) return;
    final media = c.media as ScreenShareMedia;
    try {
      await media.startScreenShare(
        beforeCapture: () => svc.start(
          title: t.csshNotifTitle,
          body: t.csshNotifBody,
          stop: t.csshNotifStop,
        ),
      );
      if (mounted) setState(() => _sharing = true);
    } on ScreenShareDenied {
      await svc.stop();
      if (mounted) _say(t.csshDenied);
    } catch (_) {
      await svc.stop();
      if (mounted) _say(t.csshFailed);
    }
  }

  Future<void> _stopShare() async {
    final c = _c;
    if (!_sharing) return;
    _sharing = false;
    if (c != null && c.media is ScreenShareMedia) {
      await (c.media as ScreenShareMedia).stopScreenShare();
    }
    await _screenSvc?.stop();
    if (mounted) setState(() {});
  }

  // ------------------------------------------------------------ hand
  Future<void> _toggleHand() async {
    final up = !_handUp;
    setState(() => _handUp = up);
    if (up) _say(_t.tmeetHandMine);
    try {
      await _send?.call('meeting.hand', {'meeting_id': _m.id, 'up': up});
    } catch (_) {
      // best-effort: an older server without the meeting.hand topic — the
      // hand still shows on my own tile, nothing else depends on it
    }
  }

  // ------------------------------------------------------------ host
  Future<void> _waitingSheet() async {
    final t = _t;
    await showAppSheet<void>(
      context: context,
      showDragHandle: true,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setS) {
          final list = _m.waitingPeople;
          return SafeArea(
            top: false,
            child: Padding(
              padding: const EdgeInsets.fromLTRB(Gap.lg, 0, Gap.lg, Gap.lg),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  DsSheetHeader(t.tmeetWaitingN(_d('${list.length}'))),
                  for (final p in list)
                    Padding(
                      padding: const EdgeInsets.symmetric(vertical: Gap.xs),
                      // name on its own line, the two buttons wrap under
                      // it: nothing overflows at 360 dp / large text
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          Text(
                            '${p['name'] ?? ''}',
                            style: Theme.of(ctx).textTheme.titleMedium,
                          ),
                          Wrap(
                            alignment: WrapAlignment.end,
                            spacing: Gap.xs,
                            runSpacing: Gap.xs,
                            children: [
                              TextButton(
                                onPressed: () async {
                                  await _hostAct(false, p);
                                  setS(() {});
                                },
                                child: Text(t.tmeetDeny),
                              ),
                              FilledButton(
                                key: Key('tmeet-admit-${p['user_id']}'),
                                onPressed: () async {
                                  await _hostAct(true, p);
                                  setS(() {});
                                },
                                child: Text(t.tmeetAdmit),
                              ),
                            ],
                          ),
                        ],
                      ),
                    ),
                ],
              ),
            ),
          );
        },
      ),
    );
  }

  Future<void> _hostAct(bool admit, Map<String, dynamic> p) async {
    final uid = (p['user_id'] as num?)?.toInt() ?? 0;
    try {
      final r = admit
          ? await widget.api.admit(_m.id, uid)
          : await widget.api.deny(_m.id, uid);
      if (mounted) setState(() => _snap = r);
    } catch (e) {
      if (!mounted) return;
      final b = e is ApiException ? e.body : null;
      _say(
        b?['code'] == 'full'
            ? _t.tmeetFull(_d('${b?['max'] ?? _m.max}'))
            : _t.tmeetFailed,
      );
    }
  }

  // ------------------------------------------------------------ leave
  Future<void> _leave() async {
    if (!_m.isHost) {
      await _leaveOnly();
      return;
    }
    final t = _t;
    final r = await showAppSheet<String>(
      context: context,
      showDragHandle: true,
      builder: (ctx) => SafeArea(
        top: false,
        child: Padding(
          padding: const EdgeInsets.fromLTRB(Gap.lg, 0, Gap.lg, Gap.lg),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              DsButton.danger(
                key: const Key('tmeet-end-all'),
                icon: Icons.call_end_rounded,
                label: t.tmeetEndAll,
                expand: true,
                onPressed: () => Navigator.of(ctx).pop('end'),
              ),
              const SizedBox(height: Gap.sm),
              DsButton.secondary(
                key: const Key('tmeet-leave-only'),
                label: t.tmeetLeaveOnly,
                expand: true,
                onPressed: () => Navigator.of(ctx).pop('leave'),
              ),
              const SizedBox(height: Gap.sm),
              DsButton.secondary(
                label: t.cancel,
                expand: true,
                onPressed: () => Navigator.of(ctx).pop(),
              ),
            ],
          ),
        ),
      ),
    );
    if (r == 'end') {
      await _endAll();
    } else if (r == 'leave') {
      await _leaveOnly();
    }
  }

  Future<void> _hangUp() async {
    _left = true;
    _poll?.cancel();
    await _stopShare();
    await _notes?.setActive(false);
    try {
      await _c?.leave();
    } catch (_) {} // best-effort: the call is already ending; the server sweeps a dropped leg
    if (_keepAlive) unawaited(CallKeepAlive.stop());
    _keepAlive = false;
  }

  Future<void> _leaveOnly() async {
    await _hangUp();
    try {
      await widget.api.leave(_m.id);
    } catch (_) {} // best-effort: offline leave; the server marks me out when the call leg drops
    if (mounted) _close();
  }

  Future<void> _endAll() async {
    await _hangUp();
    Map<String, dynamic>? after;
    try {
      after = await widget.api.end(_m.id);
    } catch (_) {
      // the end did not reach the server: say so (the snackbar outlives
      // this page) instead of pretending the meeting ended
      if (mounted) {
        ScaffoldMessenger.maybeOf(context)
            ?.showSnackBar(SnackBar(content: Text(_t.tmeetFailed)));
      }
    }
    if (!mounted) return;
    if (_m.aiNotes) {
      await Navigator.of(context).pushReplacement(
        MaterialPageRoute<void>(
          builder: (_) => MeetingMinutesScreen(
            api: widget.api,
            meetingId: _m.id,
            meeting: after ?? _snap,
          ),
        ),
      );
    } else {
      _close();
    }
  }

  Future<void> _closeAfterEnd() async {
    if (_left) return;
    await _hangUp();
    if (!mounted) return;
    _say(_t.gcallEndedAll);
    await Future<void>.delayed(const Duration(milliseconds: 1500));
    if (mounted) _close();
  }

  /// Pop this page (Navigator.pop: the PopScope guard is for the back
  /// gesture only, never for our own Leave / End).
  void _close() {
    final nav = Navigator.of(context);
    if (nav.canPop()) nav.pop();
  }

  void _say(String msg) {
    _noticeTimer?.cancel();
    setState(() => _notice = msg);
    _noticeTimer = Timer(const Duration(seconds: 5), () {
      if (mounted) setState(() => _notice = null);
    });
  }

  @override
  void dispose() {
    _ticker?.cancel();
    _poll?.cancel();
    _noticeTimer?.cancel();
    _evSub?.cancel();
    _screenStops?.cancel();
    _notes?.dispose();
    final c = _c;
    _surface?.videoChanged.removeListener(_onCall);
    if (c != null) {
      c.removeListener(_onCall);
      if (_owns) {
        final rt = CallRuntime.instance;
        if (rt.activeGroupRoomId == c.roomId) rt.activeGroupRoomId = null;
        if (_sharing && c.media is ScreenShareMedia) {
          unawaited((c.media as ScreenShareMedia).stopScreenShare());
          unawaited(_screenSvc?.stop());
        }
        c.dispose();
        unawaited(CallNative.keepScreenOn(false));
        if (_keepAlive) unawaited(CallKeepAlive.stop());
      }
    }
    super.dispose();
  }

  // ------------------------------------------------------------ build
  @override
  Widget build(BuildContext context) {
    return PopScope(
      canPop: _left,
      onPopInvokedWithResult: (didPop, _) async {
        if (didPop) return;
        await _leave();
      },
      child: Scaffold(
        backgroundColor: Brand.ink,
        body: SafeArea(
          child: Column(
            children: [
              _top(),
              if (_sharing) _shareBar(),
              if (_m.isHost && _m.waitingPeople.isNotEmpty) _waitingBar(),
              if (_notice != null) _noticeBar(_notice!),
              if (_notes?.available == false) _noticeBar(_t.tmeetNotesOff),
              Expanded(child: _grid()),
              _controls(),
            ],
          ),
        ),
      ),
    );
  }

  Widget _top() {
    final t = _t;
    final c = _c;
    final since = c?.connectedAt ?? _m.startedAt ?? _openedAt;
    final s = (widget.now?.call() ?? DateTime.now())
        .difference(since)
        .inSeconds
        .clamp(0, 359999);
    // m:ss under an hour, h:mm:ss after (never "75:08")
    final h = s ~/ 3600;
    final mm = h > 0
        ? ((s ~/ 60) % 60).toString().padLeft(2, '0')
        : (s ~/ 60).toString().padLeft(2, '0');
    final ss = (s % 60).toString().padLeft(2, '0');
    final people = c != null && c.inCallCount > 0 ? c.inCallCount : _inside;
    return Padding(
      padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.md, Gap.lg, Gap.sm),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            _m.title,
            key: const Key('tmeet-call-title'),
            maxLines: 2,
            overflow: TextOverflow.ellipsis,
            style: AType.titleLarge.copyWith(color: CallInk.text),
          ),
          const SizedBox(height: Gap.xs),
          Wrap(
            crossAxisAlignment: WrapCrossAlignment.center,
            spacing: Gap.md,
            runSpacing: Gap.xs,
            children: [
              Text(
                '${_d(h > 0 ? '$h:$mm:$ss' : '$mm:$ss')} · ${t.tmeetPeople(_d('$people'))}',
                key: const Key('tmeet-call-status'),
                style: AType.bodyMedium.copyWith(color: CallInk.textSoft),
              ),
              if (_m.aiNotes)
                Container(
                  key: const Key('tmeet-ai-on'),
                  padding: const EdgeInsets.symmetric(
                    horizontal: Gap.sm,
                    vertical: Gap.xxs,
                  ),
                  decoration: BoxDecoration(
                    color: CallInk.chip,
                    borderRadius: BorderRadius.circular(Radii.pill),
                  ),
                  child: Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      const Icon(Icons.circle, size: 10, color: CallInk.poor),
                      const SizedBox(width: Gap.xs),
                      Text(
                        t.tmeetAiOn,
                        style: AType.labelLarge.copyWith(color: CallInk.text),
                      ),
                    ],
                  ),
                ),
            ],
          ),
        ],
      ),
    );
  }

  int get _inside =>
      _m.people.where((p) => p['in_call'] == true || p['is_me'] == true).length;

  Widget _shareBar() => Padding(
    padding: const EdgeInsets.fromLTRB(Gap.lg, 0, Gap.lg, Gap.sm),
    child: Material(
      color: Brand.dangerFill,
      borderRadius: BorderRadius.circular(Radii.md),
      child: InkWell(
        key: const Key('tmeet-share-stop'),
        borderRadius: BorderRadius.circular(Radii.md),
        onTap: _stopShare,
        child: Padding(
          padding: const EdgeInsets.all(Gap.md),
          child: Text(
            '${_t.csshSharingBar} · ${_t.csshStop}',
            style: AType.labelLarge.copyWith(color: CallInk.text),
          ),
        ),
      ),
    ),
  );

  Widget _waitingBar() => Padding(
    padding: const EdgeInsets.fromLTRB(Gap.lg, 0, Gap.lg, Gap.sm),
    child: Material(
      color: CallInk.glassHigh,
      borderRadius: BorderRadius.circular(Radii.md),
      child: InkWell(
        key: const Key('tmeet-waiting-bar'),
        borderRadius: BorderRadius.circular(Radii.md),
        onTap: _waitingSheet,
        child: Padding(
          padding: const EdgeInsets.all(Gap.md),
          child: Row(
            children: [
              const Icon(Icons.door_front_door_rounded, color: CallInk.text),
              const SizedBox(width: Gap.sm),
              Expanded(
                child: Text(
                  _t.tmeetWaitingN(_d('${_m.waitingPeople.length}')),
                  style: AType.bodyMedium.copyWith(color: CallInk.text),
                ),
              ),
              const SizedBox(width: Gap.sm),
              Flexible(
                child: Text(
                  _t.tmeetAdmit,
                  textAlign: TextAlign.end,
                  style: AType.labelLarge.copyWith(color: CallInk.good),
                ),
              ),
            ],
          ),
        ),
      ),
    ),
  );

  Widget _noticeBar(String msg) => Padding(
    padding: const EdgeInsets.fromLTRB(Gap.lg, 0, Gap.lg, Gap.sm),
    child: Container(
      width: double.infinity,
      padding: const EdgeInsets.all(Gap.md),
      decoration: BoxDecoration(
        color: CallInk.notice,
        borderRadius: BorderRadius.circular(Radii.md),
      ),
      child: Semantics(
        liveRegion: true,
        child: Text(msg, style: AType.bodyMedium.copyWith(color: CallInk.text)),
      ),
    ),
  );

  /// The people to draw: the call's tiles, or (alone, before the room
  /// opens) just me.
  List<GroupTile> get _tiles {
    final c = _c;
    if (c != null && c.tiles.isNotEmpty) {
      return c.tiles.where((x) => x.inCall || x.isMe).toList();
    }
    final me = context.read<AppState>().user;
    return [
      GroupTile(
        userId: me?.id ?? 0,
        name: me?.name ?? '',
        isMe: true,
        muted: _wantMuted,
      ),
    ];
  }

  // muted dark tints of the brand colours on the call canvas (white text
  // stays >= 4.5:1 on every one); tokens only, no raw colours
  static final List<Color> _tileColors = [
    for (final c in [
      Brand.blue,
      Brand.cyan,
      Brand.purple,
      CallInk.fair,
      Brand.green,
      Brand.danger,
    ])
      Color.lerp(Brand.ink, c, 0.38)!,
  ];

  Widget _grid() {
    var tiles = _tiles;
    // whoever speaks first and me next, so neither is ever in the "+N"
    final speaking = tiles.where((x) => x.speaking && !x.isMe).toList();
    final me = tiles.where((x) => x.isMe).toList();
    tiles = [...speaking, ...me, ...tiles.where((x) => !x.speaking && !x.isMe)];
    const shown = 6;
    final more = tiles.length > shown ? tiles.length - shown : 0;
    final list = tiles.take(shown).toList();
    final rows = (list.length + 1) ~/ 2;
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: Gap.sm),
      child: Column(
        key: const Key('tmeet-grid'),
        children: [
          for (var r = 0; r < rows; r++)
            Expanded(
              child: Row(
                children: [
                  for (var k = 0; k < 2; k++)
                    Expanded(
                      child: Padding(
                        padding: const EdgeInsets.all(Gap.xs),
                        child: r * 2 + k < list.length
                            ? _tile(list[r * 2 + k], r * 2 + k)
                            : const SizedBox.shrink(),
                      ),
                    ),
                ],
              ),
            ),
          if (more > 0)
            Padding(
              padding: const EdgeInsets.only(top: Gap.xs),
              child: Text(
                _t.tmeetMore(_d('$more')),
                key: const Key('tmeet-more'),
                style: AType.bodyMedium.copyWith(color: CallInk.textSoft),
              ),
            ),
        ],
      ),
    );
  }

  Widget _tile(GroupTile tile, int i) {
    final t = _t;
    final c = _c;
    final s = _surface;
    Widget? video;
    if (c != null && tile.isMe && c.cameraOn && s != null) {
      video = s.localView();
    } else if (c != null &&
        !tile.isMe &&
        tile.legId != null &&
        tile.camera &&
        s != null) {
      video = s.remoteView(tile.legId!);
    }
    final name = tile.isMe ? t.gcallYou : tile.name;
    final hand = tile.isMe ? _handUp : _hands.contains(tile.userId);
    final label = [
      name,
      if (tile.speaking) t.gcallSpeaking,
      if (tile.muted) t.gcallMicOff,
      if (hand) t.tmeetHand,
    ].join(', ');
    return Semantics(
      container: true,
      label: label,
      child: ExcludeSemantics(
        child: AnimatedContainer(
          key: Key('tmeet-tile-${tile.userId}'),
          duration: const Duration(milliseconds: 150),
          decoration: BoxDecoration(
            color: _tileColors[tile.userId.abs() % _tileColors.length],
            borderRadius: BorderRadius.circular(Radii.lg),
            border: Border.all(
              color: tile.speaking ? CallInk.good : Colors.transparent,
              width: 3,
            ),
          ),
          clipBehavior: Clip.antiAlias,
          child: LayoutBuilder(
            builder: (ctx, box) {
              final r = (box.biggest.shortestSide * 0.2)
                  .clamp(18.0, 52.0)
                  .toDouble();
              return Stack(
                fit: StackFit.expand,
                children: [
                  if (video != null)
                    video
                  else
                    Center(
                      child: CallAvatar(
                        name: name,
                        photoUrl: tile.photoUrl,
                        version: tile.photoV,
                        radius: r,
                      ),
                    ),
                  if (hand)
                    const Positioned(
                      top: Gap.sm,
                      right: Gap.sm,
                      child: Icon(
                        Icons.back_hand_rounded,
                        key: Key('tmeet-hand'),
                        color: CallInk.fair,
                      ),
                    ),
                  Positioned(
                    left: Gap.md,
                    right: Gap.sm,
                    bottom: Gap.sm,
                    child: Row(
                      children: [
                        Icon(
                          tile.muted
                              ? Icons.mic_off_rounded
                              : Icons.mic_rounded,
                          size: 20,
                          color: tile.muted ? CallInk.failure : CallInk.text,
                        ),
                        const SizedBox(width: Gap.xs),
                        Expanded(
                          child: Text(
                            name,
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: AType.titleMedium.copyWith(
                              color: CallInk.text,
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                ],
              );
            },
          ),
        ),
      ),
    );
  }

  Widget _controls() {
    final t = _t;
    final c = _c;
    final live = c != null && c.isLive;
    final muted = c?.muted ?? _wantMuted;
    final camOn = c?.cameraOn ?? false;
    return Padding(
      padding: const EdgeInsets.fromLTRB(Gap.sm, Gap.sm, Gap.sm, Gap.lg),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          _MeetBtn(
            key: const Key('tmeet-mic'),
            icon: muted ? Icons.mic_off_rounded : Icons.mic_rounded,
            label: t.tmeetMic,
            on: !muted,
            onTap: () async {
              if (c != null && c.isLive) {
                await c.toggleMute();
              } else {
                setState(() => _wantMuted = !_wantMuted);
              }
              _syncNotes();
            },
          ),
          if (_m.video)
            _MeetBtn(
              key: const Key('tmeet-camera'),
              icon: camOn ? Icons.videocam_rounded : Icons.videocam_off_rounded,
              label: t.tmeetCamera,
              on: camOn,
              onTap: c != null && c.isLive && !c.media.cameraUnavailable
                  ? c.toggleCamera
                  : null,
            ),
          // never a dead button: Screen shows only where this build can
          // share (video meeting + the declared media-projection service)
          if (_m.video && (_screenOk || _sharing))
            _MeetBtn(
              key: const Key('tmeet-screen'),
              icon: _sharing
                  ? Icons.stop_screen_share_rounded
                  : Icons.screen_share_rounded,
              label: t.tmeetScreen,
              on: _sharing,
              onTap: live ? _toggleShare : null,
            ),
          _MeetBtn(
            key: const Key('tmeet-hand-btn'),
            icon: Icons.back_hand_rounded,
            label: t.tmeetHand,
            on: _handUp,
            onTap: _toggleHand,
          ),
          _MeetBtn(
            key: const Key('tmeet-leave'),
            icon: Icons.call_end_rounded,
            label: t.tmeetLeave,
            on: false,
            danger: true,
            onTap: _leave,
          ),
        ],
      ),
    );
  }
}

/// One round control with its label under it (one TalkBack target). "On"
/// is a white disc with dark ink (Mic / Camera on, as in the mockup).
class _MeetBtn extends StatelessWidget {
  const _MeetBtn({
    super.key,
    required this.icon,
    required this.label,
    required this.on,
    required this.onTap,
    this.danger = false,
  });

  final IconData icon;
  final String label;
  final bool on;
  final bool danger;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final enabled = onTap != null;
    final bg = danger
        ? Brand.danger
        : on
        ? CallInk.text
        : CallInk.text.withValues(alpha: enabled ? 0.16 : 0.06);
    final fg = danger
        ? CallInk.text
        : on
        ? Brand.ink
        : CallInk.text.withValues(alpha: enabled ? 1 : 0.45);
    return Expanded(
      child: Semantics(
        button: true,
        enabled: enabled,
        toggled: danger ? null : on,
        label: label,
        onTap: onTap,
        excludeSemantics: true,
        child: GestureDetector(
          behavior: HitTestBehavior.opaque,
          onTap: onTap,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Material(
                color: bg,
                shape: const CircleBorder(),
                child: InkWell(
                  customBorder: const CircleBorder(),
                  onTap: onTap,
                  child: SizedBox(
                    width: 56,
                    height: 56,
                    child: Icon(icon, color: fg),
                  ),
                ),
              ),
              const SizedBox(height: Gap.xs),
              Text(
                label,
                textAlign: TextAlign.center,
                maxLines: 2,
                style: AType.bodySmall.copyWith(color: CallInk.textSoft),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
