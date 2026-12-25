import 'dart:async';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../calls/call_controller.dart';
import '../calls/call_runtime.dart';
import '../l10n/app_localizations.dart';
import '../realtime/realtime_transport.dart';
import '../state.dart';
import '../theme.dart';
import '../widgets/notif_models.dart' show notifLocalizeDigits;
import 'guide_marks.dart';
import 'remote_call_bridge.dart' show GuideMark;
import 'remote_support_api.dart';

/// remote support — 04_remote_helper (owner yes 24 Dec): the HELPER's page.
/// Her screen (from the 1:1 call she placed), "Viewing Mum's screen ·
/// 04:12", red marks he draws (tap = an arrow at that point, long-press =
/// a circle), the honest line "View and draw only. Mum can stop it any
/// time.", and Draw / Talk / Clear / End. He can never tap on her phone:
/// there is no such control anywhere (permanent owner rule).
class RemoteHelperView extends StatelessWidget {
  const RemoteHelperView({
    super.key,
    required this.name,
    required this.elapsed,
    required this.screen,
    required this.marks,
    required this.drawing,
    required this.talking,
    required this.covered,
    required this.onDraw,
    required this.onTalk,
    required this.onClear,
    required this.onEnd,
    required this.onMark,
    this.waiting = false,
  });

  final String name;
  final Duration elapsed;
  final Widget screen;
  final List<GuideMark> marks;
  final bool drawing;
  final bool talking;
  final bool covered;
  final bool waiting;
  final VoidCallback onDraw;
  final VoidCallback onTalk;
  final VoidCallback onClear;
  final VoidCallback onEnd;

  /// (kind, x, y) with x, y = 0..1 of HER screen.
  final void Function(String kind, double x, double y) onMark;

  static String clock(Duration d) {
    final m = d.inMinutes.remainder(100).toString().padLeft(2, '0');
    final s = d.inSeconds.remainder(60).toString().padLeft(2, '0');
    return '$m:$s';
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final pad = MediaQuery.paddingOf(context);
    return Scaffold(
      backgroundColor: Brand.ink,
      body: Padding(
        padding: EdgeInsets.only(top: pad.top, bottom: pad.bottom),
        child: Column(
          children: [
            Padding(
              padding: const EdgeInsets.fromLTRB(
                Gap.lg,
                Gap.md,
                Gap.lg,
                Gap.sm,
              ),
              child: Row(
                children: [
                  Container(
                    width: 12,
                    height: 12,
                    decoration: const BoxDecoration(
                      color: CallInk.poor,
                      shape: BoxShape.circle,
                    ),
                  ),
                  const SizedBox(width: Gap.sm),
                  Expanded(
                    child: Text(
                      notifLocalizeDigits(
                        context,
                        '${t.rsViewing(name)} · ${clock(elapsed)}',
                      ),
                      key: const Key('rs-helper-title'),
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                      style: AType.titleLarge.copyWith(
                        color: CallInk.text,
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                  ),
                  const Icon(
                    Icons.signal_cellular_alt_rounded,
                    color: CallInk.good,
                  ),
                ],
              ),
            ),
            Expanded(
              child: Padding(
                padding: const EdgeInsets.symmetric(horizontal: Gap.xl),
                child: Center(
                  child: AspectRatio(
                    aspectRatio: 9 / 18.5,
                    child: Container(
                      decoration: BoxDecoration(
                        color: Colors.white,
                        borderRadius: BorderRadius.circular(28),
                        border: Border.all(color: CallInk.textHint, width: 4),
                      ),
                      clipBehavior: Clip.antiAlias,
                      child: Column(
                        children: [
                          Expanded(
                            child: LayoutBuilder(
                              builder: (ctx, box) {
                                void mark(Offset p, String kind) {
                                  if (!drawing || covered || waiting) return;
                                  onMark(
                                    kind,
                                    (p.dx / box.maxWidth).clamp(0.0, 1.0),
                                    (p.dy / box.maxHeight).clamp(0.0, 1.0),
                                  );
                                }

                                return Semantics(
                                  label: t.rsViewing(name),
                                  hint: drawing ? t.rsDraw : null,
                                  child: GestureDetector(
                                    key: const Key('rs-helper-screen'),
                                    behavior: HitTestBehavior.opaque,
                                    onTapUp: (d) =>
                                        mark(d.localPosition, 'arrow'),
                                    onLongPressStart: (d) =>
                                        mark(d.localPosition, 'circle'),
                                    child: Stack(
                                      fit: StackFit.expand,
                                      children: [
                                        screen,
                                        if (waiting)
                                          _veil(
                                            t.rsHelperWaiting(name),
                                            Icons.hourglass_top_rounded,
                                          ),
                                        if (covered)
                                          _veil(
                                            t.rsHelperCovered,
                                            Icons.shield_rounded,
                                            key: const Key('rs-helper-covered'),
                                          ),
                                        GuideMarksLayer(marks: marks),
                                      ],
                                    ),
                                  ),
                                );
                              },
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
                ),
              ),
            ),
            Padding(
              padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.md, Gap.lg, 0),
              child: Container(
                padding: const EdgeInsets.all(Gap.md),
                decoration: BoxDecoration(
                  color: CallInk.glassHigh,
                  borderRadius: BorderRadius.circular(Radii.lg),
                ),
                child: Row(
                  children: [
                    const Icon(Icons.info_outline_rounded, color: CallInk.text),
                    const SizedBox(width: Gap.md),
                    Expanded(
                      child: Text(
                        t.rsHelperNote(name),
                        key: const Key('rs-helper-note'),
                        style: AType.bodyLarge.copyWith(color: CallInk.text),
                      ),
                    ),
                  ],
                ),
              ),
            ),
            Padding(
              padding: const EdgeInsets.fromLTRB(
                Gap.md,
                Gap.md,
                Gap.md,
                Gap.md,
              ),
              child: Row(
                mainAxisAlignment: MainAxisAlignment.spaceEvenly,
                children: [
                  _btn(
                    Icons.draw_rounded,
                    t.rsDraw,
                    onDraw,
                    on: drawing,
                    key: const Key('rs-draw'),
                  ),
                  _btn(
                    talking ? Icons.mic_rounded : Icons.mic_off_rounded,
                    t.rsTalk,
                    onTalk,
                    on: talking,
                    key: const Key('rs-talk'),
                  ),
                  _btn(
                    Icons.cleaning_services_rounded,
                    t.rsClear,
                    onClear,
                    key: const Key('rs-clear'),
                  ),
                  _btn(
                    Icons.call_end_rounded,
                    t.rsEnd,
                    onEnd,
                    danger: true,
                    key: const Key('rs-end'),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _veil(String text, IconData icon, {Key? key}) => Container(
    key: key,
    color: Brand.ink.withValues(alpha: 0.94),
    padding: const EdgeInsets.all(Gap.xl),
    alignment: Alignment.center,
    child: Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        Icon(icon, color: CallInk.text, size: 40),
        const SizedBox(height: Gap.md),
        Text(
          text,
          textAlign: TextAlign.center,
          style: AType.bodyLarge.copyWith(color: CallInk.text),
        ),
      ],
    ),
  );

  Widget _btn(
    IconData icon,
    String label,
    VoidCallback onTap, {
    bool on = false,
    bool danger = false,
    Key? key,
  }) {
    final bg = danger
        ? Brand.dangerFill
        : (on ? CallInk.glassHigh : CallInk.glass);
    return Expanded(
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Semantics(
            button: true,
            label: label,
            selected: on,
            child: Material(
              color: bg,
              shape: const CircleBorder(),
              child: InkWell(
                key: key,
                customBorder: const CircleBorder(),
                onTap: onTap,
                child: SizedBox.square(
                  dimension: 64,
                  child: Icon(icon, color: CallInk.text, size: 30),
                ),
              ),
            ),
          ),
          const SizedBox(height: Gap.xs),
          Text(
            label,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: AType.titleSmall.copyWith(
              color: CallInk.text,
              fontWeight: FontWeight.w700,
            ),
          ),
        ],
      ),
    );
  }
}

/// The live helper page: the session (server), the call that carries her
/// screen ([CallRuntime.currentCall] with that person) and his marks.
class RemoteHelperScreen extends StatefulWidget {
  const RemoteHelperScreen({
    super.key,
    required this.sessionId,
    this.api,
    this.screenView,
    this.initial,
    this.previewLive = false,
    this.previewMarks = const [],
  });

  /// Gallery: marks already drawn.
  final List<GuideMark> previewMarks;

  /// Gallery: draw [screenView] as her live screen (no call needed).
  final bool previewLive;

  final int sessionId;
  final RemoteSupportApi? api;

  /// Her screen picture (the live call's uncropped remote view). Null = the
  /// live call's own (found through CallRuntime).
  final Widget Function()? screenView;

  /// Tests / gallery: a ready snapshot.
  final Map<String, dynamic>? initial;

  @override
  State<RemoteHelperScreen> createState() => _RemoteHelperScreenState();
}

class _RemoteHelperScreenState extends State<RemoteHelperScreen> {
  Map<String, dynamic>? _s;
  final List<GuideMark> _marks = [];
  bool _drawing = true;
  bool _covered = false;
  Timer? _tick;
  StreamSubscription<RealtimeEvent>? _sub;
  late final RemoteSupportApi _api =
      widget.api ?? RemoteSupportApi(context.read<AppState>().api);

  CallController? get _call => CallRuntime.instance.currentCall;

  @override
  void initState() {
    super.initState();
    _s = widget.initial;
    _marks.addAll(widget.previewMarks);
    _covered = widget.initial?['covered'] == true;
    _tick = Timer.periodic(const Duration(seconds: 1), (_) {
      if (mounted) setState(() {});
    });
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted) return;
      if (widget.initial == null) unawaited(_load());
      if (widget.previewLive) return; // gallery: no live events
      try {
        final app = context.read<AppState>();
        _sub = CallRuntime.instance.transportFor(app).events.listen(_onEvent);
      } catch (_) {
        // best-effort: gallery / tests: no transport
      }
    });
  }

  @override
  void dispose() {
    _tick?.cancel();
    _sub?.cancel();
    super.dispose();
  }

  Future<void> _load() async {
    try {
      final s = await _api.get(widget.sessionId);
      if (!mounted) return;
      setState(() {
        _s = s;
        _covered = s['covered'] == true;
      });
      if ('${s['state']}' == 'closed') _leave();
    } catch (_) {
      // best-effort: the event stream / next action retries
    }
  }

  void _onEvent(RealtimeEvent e) {
    if ('${e.payload['session_id']}' != '${widget.sessionId}') return;
    if (e.topic == 'support.screen') {
      setState(() => _covered = e.payload['covered'] == true);
    } else if (e.topic == 'support.state') {
      unawaited(_load());
    }
  }

  void _leave() {
    if (mounted) Navigator.of(context).maybePop();
  }

  Future<void> _mark(String kind, double x, double y) async {
    setState(() {
      _marks.add(GuideMark(kind, x, y));
      if (_marks.length > 6) _marks.removeAt(0);
    });
    try {
      await _api.guide(widget.sessionId, kind, x: x, y: y);
    } catch (_) {
      // best-effort: shown here anyway; the next mark goes again
    }
  }

  Future<void> _clear() async {
    setState(_marks.clear);
    try {
      await _api.guide(widget.sessionId, 'clear');
    } catch (_) {} // best-effort: the mark shows here; the next one goes again
  }

  Future<void> _end() async {
    try {
      await _api.end(widget.sessionId);
    } catch (_) {} // best-effort: hanging up below ends the session too
    final c = _call;
    if (c != null && !c.isEnded) unawaited(c.hangup());
    _leave();
  }

  @override
  Widget build(BuildContext context) {
    final s = _s ?? const <String, dynamic>{};
    final other = (s['other'] as Map?)?.cast<String, dynamic>() ?? const {};
    final name = '${other['name'] ?? ''}';
    final since = DateTime.tryParse('${s['accepted_at'] ?? ''}');
    final elapsed = since == null
        ? Duration.zero
        : DateTime.now().difference(since.toLocal());
    final call = _call;
    final live = call != null && call.isLive;
    Widget screen = const ColoredBox(color: Colors.black);
    if (widget.screenView != null) {
      screen = widget.screenView!();
    } else if (live) {
      final v = CallRuntime.instance.remoteScreenView();
      if (v != null) screen = v;
    }
    return RemoteHelperView(
      name: name,
      elapsed: elapsed.isNegative ? Duration.zero : elapsed,
      screen: screen,
      marks: _marks,
      drawing: _drawing,
      talking: !(call?.muted ?? false),
      covered: _covered,
      waiting:
          !(widget.previewLive ||
              (call != null && call.isLive && call.remoteScreen)),
      onDraw: () => setState(() => _drawing = !_drawing),
      onTalk: () {
        final c = _call;
        if (c != null) unawaited(c.toggleMute().then((_) => setState(() {})));
      },
      onClear: _clear,
      onEnd: _end,
      onMark: _mark,
    );
  }
}
