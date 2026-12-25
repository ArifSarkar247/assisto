import 'dart:async';

import 'package:flutter/material.dart';

import '../ds/ds.dart';
import '../l10n/app_localizations.dart';
import '../theme.dart';
import '../voice/va_native.dart';
import '../voice/va_wake.dart';
import '../voice/va_wake_logic.dart';
import '../voice/wake_history.dart';
import '../widgets/ladder_common.dart' show fmtInt;

/// mock-02 (board row 19, owner mockup 02_wake_test): "Test the wake word".
/// The user says "Hey Assisto" 10 times; each try is HEARD only when the
/// real on-device wake service detected it (its detection counter went up
/// while this page armed the self-test), MISSED when 8 s of listening pass
/// without one. While the page is open a detection only beeps and ticks
/// here — Assisto Voice does not open and nothing goes into the history.
/// No audio leaves the phone (the service never records or uploads).
class WakeTestScreen extends StatefulWidget {
  /// Gallery/tests: render a fixed state with no native calls and no timers.
  /// [debugSlots] = the 10 tries (current one marked), [debugDone] = the
  /// result view.
  final List<WakeTry>? debugSlots;
  final bool debugDone;
  final WakeStatus? debugStatus;
  const WakeTestScreen(
      {super.key, this.debugSlots, this.debugDone = false, this.debugStatus});

  /// A try with no detection after this much LISTENING time is a miss.
  static const tryWindow = Duration(seconds: 8);

  /// Pause after a heard try so the tick can be seen (the service also
  /// holds ~1.2 s after a detection).
  static const afterHeard = Duration(milliseconds: 1000);

  /// How often the page reads the service's detection counter.
  static const pollEvery = Duration(milliseconds: 250);

  static const distances = [1, 2, 3];

  @override
  State<WakeTestScreen> createState() => _WakeTestScreenState();
}

class _WakeTestScreenState extends State<WakeTestScreen> {
  WakeSelfTestRun _run = WakeSelfTestRun();
  WakeStatus _st = WakeStatus.unknown;
  bool _checked = false;
  int _meters = 1;
  bool _finished = false;

  Timer? _poll;
  int? _countAtTry; // detection counter when the current try began
  Duration _listened = Duration.zero; // listening time inside the try
  Duration _gap = Duration.zero; // short pause left after a heard try
  int _ticksSinceArm = 1 << 20; // re-arm the native self-test every ~10 s

  bool get _debug => widget.debugSlots != null || widget.debugDone || widget.debugStatus != null;

  AppLocalizations get t => AppLocalizations.of(context);

  @override
  void initState() {
    super.initState();
    if (_debug) {
      final s = widget.debugSlots;
      if (s != null) {
        for (final r in s) {
          if (r == WakeTry.heard) _run.heardNow();
          if (r == WakeTry.missed) _run.missedNow();
        }
      }
      if (widget.debugDone) {
        _run = WakeSelfTestRun();
        for (var i = 0; i < WakeSelfTestRun.total; i++) {
          i == 2 ? _run.missedNow() : _run.heardNow();
        }
        _finished = true;
      }
      _st = widget.debugStatus ?? const WakeStatus(WakeRun.listening, wanted: true);
      _checked = true;
      return;
    }
    _poll = Timer.periodic(WakeTestScreen.pollEvery, (_) => _tick());
    _tick();
  }

  @override
  void dispose() {
    _poll?.cancel();
    if (!_debug) VaNative.wakeSelfTest(0); // detections open Assisto Voice again
    super.dispose();
  }

  bool get _listening => _st.run == WakeRun.listening;

  bool _busy = false;

  Future<void> _tick() async {
    if (_busy) return;
    _busy = true;
    try {
      await _step();
    } finally {
      _busy = false;
    }
  }

  Future<void> _step() async {
    final st = await VaWake.status();
    if (!mounted) return;
    setState(() {
      _st = st;
      _checked = true;
    });
    if (_finished || !st.isOn) return;
    // keep the self-test armed while the page is open (native expiry 30 s)
    if (++_ticksSinceArm >= 40) {
      _ticksSinceArm = 0;
      await VaNative.wakeSelfTest(30);
      if (!mounted) return;
    }
    if (_gap > Duration.zero) {
      _gap -= WakeTestScreen.pollEvery;
      return;
    }
    if (_countAtTry == null) {
      // a new try starts: what came before (or in the pause) never counts
      _countAtTry = st.detections;
      _listened = Duration.zero;
      return;
    }
    if (st.detections > _countAtTry!) {
      setState(() => _run.heardNow());
      _nextTry();
      _gap = WakeTestScreen.afterHeard;
      return;
    }
    // only time the service really listened counts toward a miss
    if (_listening) _listened += WakeTestScreen.pollEvery;
    if (_listened >= WakeTestScreen.tryWindow) {
      setState(() => _run.missedNow());
      _nextTry();
    }
  }

  void _nextTry() {
    _countAtTry = null;
    _listened = Duration.zero;
    if (_run.done) {
      _finished = true;
      VaNative.wakeSelfTest(0);
      WakeHistory.saveSelfTest(WakeSelfTestResult(
          _run.heard, WakeSelfTestRun.total, _meters, DateTime.now()));
    }
  }

  void _again() {
    setState(() {
      _run = WakeSelfTestRun();
      _finished = false;
      _countAtTry = null;
      _listened = Duration.zero;
      _gap = Duration.zero;
      _ticksSinceArm = 1 << 20;
    });
  }

  void _cycleDistance() {
    final d = WakeTestScreen.distances;
    setState(() => _meters = d[(d.indexOf(_meters) + 1) % d.length]);
  }

  String _pauseText(WakeStatus w) => switch (w.reason) {
        'battery' => t.vaWkStatusPausedBattery,
        'saver' => t.vaWkStatusPausedSaver,
        'locked' => t.vaWkStatusPausedLocked,
        'call' => t.vaWkStatusPausedCall,
        'mic_busy' => t.vaWkStatusPausedMic,
        'user' => t.vaWkNotifPausedUser,
        _ => t.vaWkStatusPausedWake,
      };

  @override
  Widget build(BuildContext context) {
    final ds = DsTokens.of(context);
    final off = _checked && !_st.isOn;
    return Scaffold(
      backgroundColor: ds.bg,
      appBar: AppBar(backgroundColor: ds.bg, title: Text(t.vaWtTitle)),
      body: !_checked
          ? const Center(child: CircularProgressIndicator())
          : off
              ? _needsOn(ds)
              : ListView(
                  key: const Key('wake-test-list'),
                  padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.xs, Gap.lg, Gap.xl),
                  children: _finished ? _result(ds) : _running(ds),
                ),
      bottomNavigationBar: off || !_checked
          ? null
          : Container(
              color: ds.bg,
              padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.sm, Gap.lg, Gap.md),
              child: SafeArea(
                top: false,
                child: _finished
                    ? Row(children: [
                        Expanded(
                          child: DsButton.secondary(
                              buttonKey: const Key('wake-test-done'),
                              label: t.vaWtDone,
                              expand: true,
                              onPressed: () => Navigator.maybePop(context)),
                        ),
                        const SizedBox(width: Gap.sm),
                        Expanded(
                          child: DsButton(
                              buttonKey: const Key('wake-test-again'),
                              label: t.vaWtAgain,
                              expand: true,
                              onPressed: _again),
                        ),
                      ])
                    : DsButton.secondary(
                        buttonKey: const Key('wake-test-stop'),
                        label: t.vaWtStop,
                        expand: true,
                        onPressed: () => Navigator.maybePop(context)),
              ),
            ),
    );
  }

  Widget _needsOn(DsTokens ds) => ListView(
        padding: const EdgeInsets.all(Gap.lg),
        children: [
          DsEmptyState(
            icon: Icons.hearing_disabled_rounded,
            title: t.vaWtNeedsOn,
            actionKey: const Key('wake-test-back'),
            actionLabel: t.vaWtBackToSettings,
            onAction: () => Navigator.maybePop(context),
          ),
          const SizedBox(height: Gap.md),
          _note(ds, Icons.lock_rounded, t.vaWtPrivacy, ok: true),
        ],
      );

  Widget _mic(DsTokens ds) => Center(
        child: AnimatedScale(
          scale: _listening ? 1.0 : 0.92,
          duration: const Duration(milliseconds: 220),
          child: Container(
            width: 148,
            height: 148,
            decoration: BoxDecoration(
              shape: BoxShape.circle,
              gradient: Brand.gradient,
              boxShadow: ds.primaryGlow,
            ),
            child: const Icon(Icons.mic_rounded, size: 64, color: Colors.white),
          ),
        ),
      );

  Widget _dots(DsTokens ds) => Semantics(
        label: '${t.vaWtHeard} ${fmtInt(context, _run.heard)}, '
            '${t.vaWtMissed} ${fmtInt(context, _run.missed)}',
        child: ExcludeSemantics(
          child: Wrap(
            key: const Key('wake-test-dots'),
            alignment: WrapAlignment.center,
            spacing: 6,
            runSpacing: 6,
            children: [
              for (final r in _run.slots)
                Container(
                  width: 24,
                  height: 24,
                  decoration: BoxDecoration(
                    shape: BoxShape.circle,
                    color: r == WakeTry.heard
                        ? ds.successBg
                        : r == WakeTry.missed
                            ? ds.dangerBg
                            : ds.cardAlt,
                    border: Border.all(
                        color: r == WakeTry.current
                            ? ds.primary
                            : r == WakeTry.pending
                                ? ds.border
                                : Colors.transparent,
                        width: r == WakeTry.current ? 2.5 : 1),
                  ),
                  child: r == WakeTry.heard || r == WakeTry.missed
                      ? Icon(r == WakeTry.heard ? Icons.check_rounded : Icons.close_rounded,
                          size: 16, color: r == WakeTry.heard ? ds.successInk : ds.dangerInk)
                      : null,
                ),
            ],
          ),
        ),
      );

  Widget _stats(DsTokens ds) => DsCard(
        child: Row(children: [
          _stat(ds, fmtInt(context, _run.heard), t.vaWtHeard,
              color: ds.successInk, key: const Key('wake-test-heard')),
          _stat(ds, fmtInt(context, _run.missed), t.vaWtMissed,
              color: ds.dangerInk, key: const Key('wake-test-missed')),
          Expanded(
            child: MergeSemantics(
                child: Tooltip(
              message: t.vaWtDistanceHint,
              child: InkWell(
                key: const Key('wake-test-distance'),
                borderRadius: BorderRadius.circular(DsRadius.small),
                onTap: _cycleDistance,
                child: ConstrainedBox(
                  constraints: const BoxConstraints(minHeight: kMinTap),
                  child: _statBody(ds, t.vaWtMeters(fmtInt(context, _meters)), t.vaWtDistance),
                ),
              ),
            )),
          ),
        ]),
      );

  List<Widget> _running(DsTokens ds) {
    final tx = Theme.of(context).textTheme;
    return [
      const SizedBox(height: Gap.sm),
      _mic(ds),
      const SizedBox(height: Gap.lg),
      Text(t.vaWtSayNow,
          textAlign: TextAlign.center,
          style: tx.titleLarge?.copyWith(color: ds.text, fontWeight: FontWeight.w700)),
      const SizedBox(height: Gap.xs),
      Text(
          t.vaWtTry(fmtInt(context, _run.tryNo), fmtInt(context, WakeSelfTestRun.total)),
          key: const Key('wake-test-try'),
          textAlign: TextAlign.center,
          style: tx.bodyMedium?.copyWith(color: ds.muted)),
      if (_st.run == WakeRun.paused && _st.reason != 'wake') ...[
        const SizedBox(height: Gap.md),
        _note(ds, Icons.pause_circle_outline_rounded,
            '${_pauseText(_st)} ${t.vaWtPaused}', warn: true),
        if (_st.reason == 'user')
          Align(
            alignment: AlignmentDirectional.centerStart,
            child: TextButton.icon(
                key: const Key('wake-test-resume'),
                onPressed: () => VaNative.wakeResume(),
                icon: const Icon(Icons.play_arrow_rounded),
                label: Text(t.vaWkResume)),
          ),
      ],
      const SizedBox(height: Gap.lg),
      _dots(ds),
      const SizedBox(height: Gap.lg),
      _stats(ds),
      const SizedBox(height: Gap.md),
      _note(ds, Icons.tips_and_updates_rounded, t.vaWtTip),
      const SizedBox(height: Gap.md),
      _note(ds, Icons.lock_rounded, t.vaWtPrivacy, ok: true),
    ];
  }

  List<Widget> _result(DsTokens ds) {
    final tx = Theme.of(context).textTheme;
    final advice = switch (_run.grade) {
      'good' => t.vaWtResultGood,
      'ok' => t.vaWtResultOk,
      _ => t.vaWtResultBad,
    };
    return [
      const SizedBox(height: Gap.sm),
      Center(
        child: Container(
          width: 96,
          height: 96,
          decoration: BoxDecoration(
              shape: BoxShape.circle,
              color: _run.grade == 'bad' ? ds.dangerBg : ds.successBg),
          child: Icon(
              _run.grade == 'bad' ? Icons.hearing_disabled_rounded : Icons.check_rounded,
              size: 48,
              color: _run.grade == 'bad' ? ds.dangerInk : ds.successInk),
        ),
      ),
      const SizedBox(height: Gap.lg),
      Text(
          t.vaWtResultTitle(
              fmtInt(context, _run.heard), fmtInt(context, WakeSelfTestRun.total)),
          key: const Key('wake-test-result'),
          textAlign: TextAlign.center,
          style: tx.titleLarge?.copyWith(color: ds.text, fontWeight: FontWeight.w700)),
      const SizedBox(height: Gap.lg),
      _dots(ds),
      const SizedBox(height: Gap.lg),
      _stats(ds),
      const SizedBox(height: Gap.md),
      _note(ds, Icons.tips_and_updates_rounded, advice),
      const SizedBox(height: Gap.md),
      _note(ds, Icons.lock_rounded, t.vaWtPrivacy, ok: true),
    ];
  }

  Widget _stat(DsTokens ds, String n, String label, {Color? color, Key? key}) =>
      Expanded(child: KeyedSubtree(key: key, child: _statBody(ds, n, label, color: color)));

  Widget _statBody(DsTokens ds, String n, String label, {Color? color}) {
    final tx = Theme.of(context).textTheme;
    return Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        mainAxisSize: MainAxisSize.min,
        children: [
          Text(n,
              style: tx.titleLarge
                  ?.copyWith(color: color ?? ds.text, fontWeight: FontWeight.w700)),
          Text(label, style: tx.bodySmall?.copyWith(color: ds.muted)),
        ]);
  }

  Widget _note(DsTokens ds, IconData icon, String text, {bool ok = false, bool warn = false}) {
    final tk = Theme.of(context).extension<AssistoTokens>();
    final (Color bg, Color ink) = ok
        ? (ds.successBg, ds.successInk)
        : warn
            ? (tk?.warningContainer ?? ds.cardAlt, Brand.warnInk(context))
            : (ds.primarySoft, ds.text);
    return Container(
      padding: const EdgeInsets.all(Gap.md),
      decoration:
          BoxDecoration(color: bg, borderRadius: BorderRadius.circular(DsRadius.card)),
      child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Icon(icon, size: 20, color: ink),
        const SizedBox(width: Gap.sm),
        Expanded(
            child: Text(text, style: Theme.of(context).textTheme.bodyMedium?.copyWith(color: ink))),
      ]),
    );
  }
}
