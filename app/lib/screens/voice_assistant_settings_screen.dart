import 'package:flutter/material.dart';
import '../ds/ds.dart';
import 'package:permission_handler/permission_handler.dart';
import 'package:provider/provider.dart';

import '../l10n/app_localizations.dart';
import '../state.dart';
import '../theme.dart';
import '../voice/va_actions.dart';
import '../widgets/voice_help_sheet.dart'; // aivoice
import 'package:assisto/widgets/app_sheet.dart';
import '../voice/va_native.dart';
import '../voice/va_wake.dart';
import '../voice/va_wake_logic.dart';
import '../voice/wake_history.dart';
import '../widgets/ladder_common.dart' show fmtInt;
import 'wake_disclosure_screen.dart';
import 'wake_history_screen.dart';
import 'wake_test_screen.dart';
import 'wake_oem_guide_screen.dart';

/// Assisto Voice settings: make Assisto the phone's default digital
/// assistant, the optional hands-free "Hey Assisto" wake word (k1-wake:
/// openWakeWord, on-device; OFF by default, prominent disclosure before the
/// first enable, sensitivity, pause, honest limits), and spoken replies.
class VoiceAssistantSettingsScreen extends StatefulWidget {
  /// Gallery/tests: skip native + network probes.
  final bool debugStatic;

  /// Gallery/tests: the wake-word state to render with [debugStatic]
  /// (default: model available, switched off).
  final WakeStatus? debugWake;

  /// Gallery/tests: whether the server "serves" the model (false = the
  /// card must stay hidden — NO SHOWPIECES).
  final bool debugModel;
  const VoiceAssistantSettingsScreen(
      {super.key,
      this.debugStatic = false,
      this.debugWake,
      this.debugModel = true});

  @override
  State<VoiceAssistantSettingsScreen> createState() =>
      _VoiceAssistantSettingsScreenState();
}


class _VoiceAssistantSettingsScreenState
    extends State<VoiceAssistantSettingsScreen> with WidgetsBindingObserver {
  bool? _isDefault; // null = unknown
  bool _native = false;
  bool _loaded = false;
  VaWakeConfig _cfg = const VaWakeConfig();
  WakeStatus _wake = WakeStatus.unknown;
  WakeLevel _level = WakeLevel.low;
  bool _lockedOk = false; // wakeword: listen while locked (consent)
  bool _engine = false;
  double? _progress; // model download
  String? _wakeError;
  bool _tts = true;
  bool _continue = false; // aivoice
  bool _busy = false;
  String _music = 'auto';
  List<String> _installed = const [];
  WakeSelfTestResult? _lastTest; // mock-02

  AppLocalizations get t => AppLocalizations.of(context);

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _load();
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) _load();
  }

  Future<void> _load() async {
    // speed359: the server config (GET /voice/config) is fetched WHILE the
    // phone's own answers come in (they used to wait for each other); same
    // values, same fallbacks (fetchConfig never throws: cached copy). The
    // gallery / test mode (debugStatic) still makes no request.
    final cfgF =
        widget.debugStatic ? null : VaWake.fetchConfig(context.read<AppState>().api);
    final tts = await Settings.getBool(VaWake.ttsKey, true);
    final cont = await Settings.getBool(VaWake.continueKey, false);
    final music = await Settings.getString(VaExecutor.musicPrefKey) ?? 'auto';
    final level = await VaWake.level();
    final lockedOk = await VaWake.lockedOk();
    final lastTest = await WakeHistory.lastSelfTest();
    if (widget.debugStatic) {
      if (mounted) {
        setState(() {
          _tts = tts;
          _continue = cont;
          _music = music;
          _level = level;
          _lockedOk = lockedOk;
          _lastTest = lastTest;
          _loaded = true;
          _engine = true;
          _cfg = widget.debugModel
              ? const VaWakeConfig(available: true, reason: '')
              : const VaWakeConfig();
          _wake = widget.debugWake ?? const WakeStatus(WakeRun.off);
        });
      }
      return;
    }
    final native = await VaNative.available();
    final isDef = native ? await VaNative.isDefaultAssistant() : null;
    final st = native ? await VaWake.status() : WakeStatus.unknown;
    final installed = native ? await VaNative.musicApps() : const <String>[];
    final cfg = await cfgF!;
    if (!mounted) return;
    setState(() {
      _tts = tts;
      _continue = cont;
      _music = music;
      _installed = installed;
      _native = native;
      _isDefault = isDef;
      _cfg = cfg;
      _wake = st;
      _level = level;
      _lockedOk = lockedOk;
      _lastTest = lastTest;
      _engine = native && st.run != WakeRun.engineMissing && st.run != WakeRun.unknown;
      _loaded = true;
    });
  }

  WakeBlock _block({required bool disclosure}) => VaWakeGate.check(
        modelAvailable: _cfg.available,
        serverReason: _cfg.reason,
        engineBundled: _engine,
        disclosureAccepted: disclosure,
      );

  Future<void> _toggleWake(bool on) async {
    if (_busy) return;
    if (!on) {
      setState(() => _busy = true);
      if (!widget.debugStatic) await VaWake.stop();
      if (mounted) setState(() => _busy = false);
      await _load();
      return;
    }
    // Prominent disclosure BEFORE the permission prompt (Play policy).
    if (!await VaWake.disclosureAccepted()) {
      if (!mounted) return;
      final ok = await WakeDisclosureScreen.show(context);
      if (!ok) return;
      await VaWake.acceptDisclosure();
    }
    if (_block(disclosure: true) != WakeBlock.none || !mounted) return;
    if (widget.debugStatic) {
      // gallery/tests: no plugins — show the "listening" state
      setState(() => _wake = const WakeStatus(WakeRun.listening, wanted: true));
      return;
    }
    setState(() {
      _busy = true;
      _wakeError = null;
    });
    try {
      final mic = await Permission.microphone.request();
      if (!mic.isGranted) {
        // e2e-19-54: "Don't ask again" made this a dead end (Android shows
        // no prompt any more) — the honest reason + one tap to app settings
        _micDenied();
        return;
      }
      try {
        await Permission.notification.request();
      } catch (_) {} // best-effort: optional; the wake listener works without it
      if (!mounted) return;
      final r = await VaWake.start(_cfg, _level, VaWake.texts(t),
          onProgress: (p) {
        if (mounted) setState(() => _progress = p);
      });
      if (r == 'running') return;
      _wakeError = switch (r) {
        'engine_missing' || null => t.vaWkStatusEngineMissing,
        'error:download' || 'error:model_hash' => t.vaWkDownloadFailed,
        _ => t.vaWkStatusError,
      };
      _snack(_wakeError!);
    } finally {
      if (mounted) {
        setState(() {
          _busy = false;
          _progress = null;
        });
      }
      await Future.delayed(const Duration(milliseconds: 600));
      await _load();
    }
  }

  Future<void> _setLevel(WakeLevel l) async {
    setState(() => _level = l);
    await VaWake.setLevel(l);
    if (widget.debugStatic || !_wake.isOn) return;
    // apply now: restart the listener with the new threshold
    await VaWake.start(_cfg, l, VaWake.texts(t));
    await _load();
  }

  /// wakeword: consent to listen while the phone is locked (OFF by default).
  Future<void> _setLockedOk(bool v) async {
    setState(() => _lockedOk = v);
    await VaWake.setLockedOk(v);
    if (widget.debugStatic || !_wake.isOn) return;
    await VaWake.start(_cfg, _level, VaWake.texts(t));
    await _load();
  }

  Future<void> _pause(bool pause) async {
    if (widget.debugStatic) return;
    if (pause) {
      await VaNative.wakePause(60);
    } else {
      await VaNative.wakeResume();
    }
    await Future.delayed(const Duration(milliseconds: 400));
    await _load();
  }

  void _micDenied() {
    if (!mounted) return;
    final m = ScaffoldMessenger.maybeOf(context);
    if (m == null) return;
    m.clearSnackBars();
    m.showSnackBar(SnackBar(
      key: const Key('va-wake-mic-denied'),
      content: Text(t.voiceNoPermission),
      duration: const Duration(seconds: 6),
      action: SnackBarAction(
          label: t.open,
          onPressed: () {
            openAppSettings().catchError((_) => false);
          }),
    ));
  }

  void _snack(String msg) {
    if (!mounted) return;
    ScaffoldMessenger.maybeOf(context)
        ?.showSnackBar(SnackBar(content: Text(msg)));
  }

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return Scaffold(
      appBar: AppBar(title: Text(t.vaSettingsTitle)),
      body: ListView(
        padding: withNavBarInset(context, const EdgeInsets.fromLTRB(Gap.lg, Gap.sm, Gap.lg, Gap.xxl)),
        children: [
          _defaultCard(scheme),
          const SizedBox(height: Gap.lg),
          if (_showWake) ...[
            _wakeCard(scheme),
            const SizedBox(height: Gap.lg),
          ],
          _ttsCard(scheme),
          const SizedBox(height: Gap.lg),
          _musicCard(scheme),
          const SizedBox(height: Gap.lg),
          _examplesCard(scheme),
        ],
      ),
    );
  }

  Widget _card(ColorScheme scheme,
      {required IconData icon,
      required String title,
      Widget? trailing,
      required List<Widget> children}) {
    return Card(
      elevation: 0,
      color: scheme.ds.cardHigh,
      shape:
          RoundedRectangleBorder(borderRadius: BorderRadius.circular(Radii.lg)),
      child: Padding(
        padding: const EdgeInsets.all(Gap.lg),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(children: [
              Container(
                width: 40,
                height: 40,
                decoration: BoxDecoration(
                    color: scheme.primary.withValues(alpha: 0.12),
                    shape: BoxShape.circle),
                child: Icon(icon, color: scheme.primary, size: 22),
              ),
              const SizedBox(width: Gap.md),
              Expanded(
                child: Text(title,
                    style: Theme.of(context)
                        .textTheme
                        .titleMedium
                        ?.copyWith(fontWeight: FontWeight.w700)),
              ),
              if (trailing != null) trailing,
            ]),
            const SizedBox(height: Gap.md),
            ...children,
          ],
        ),
      ),
    );
  }

  Widget _statusChip(ColorScheme scheme, String label, {required bool good}) {
    final bg = good ? Brand.success.withValues(alpha: 0.16) : scheme.ds.cardHighest;
    final fg = good
        ? AssistoTokens.of(context).success
        : scheme.ds.muted;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: Gap.md, vertical: 6),
      decoration: BoxDecoration(
          color: bg, borderRadius: BorderRadius.circular(Radii.pill)),
      child: Row(mainAxisSize: MainAxisSize.min, children: [
        Icon(good ? Icons.check_circle_rounded : Icons.info_outline_rounded, size: 16, color: fg),
        const SizedBox(width: 6),
        Flexible(
            child: Text(label,
                style: AType.bodyMedium.copyWith(color: fg, fontWeight: FontWeight.w600))),
      ]),
    );
  }

  Widget _step(ColorScheme scheme, int n, String text) => Padding(
        padding: const EdgeInsets.only(bottom: Gap.sm),
        child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Container(
            width: 24,
            height: 24,
            alignment: Alignment.center,
            decoration: BoxDecoration(
                color: scheme.ds.primarySoft, shape: BoxShape.circle),
            child: Text('$n',
                style: AType.bodySmall.copyWith(color: scheme.ds.primaryInk, fontWeight: FontWeight.w700)),
          ),
          const SizedBox(width: Gap.sm),
          Expanded(child: Text(text)),
        ]),
      );

  Widget _defaultCard(ColorScheme scheme) {
    final status = _isDefault == true
        ? _statusChip(scheme, t.vaDefIsDefault, good: true)
        : _statusChip(scheme,
            _isDefault == false ? t.vaDefNotDefault : t.vaDefUnknown,
            good: false);
    return _card(scheme,
        icon: Icons.assistant_rounded,
        title: t.vaDefTitle,
        children: [
          Text(t.vaDefBody2,
              style: AType.bodyMedium.copyWith(color: scheme.ds.muted)),
          const SizedBox(height: Gap.md),
          status,
          const SizedBox(height: Gap.md),
          _step(scheme, 1, t.vaDefStep1),
          _step(scheme, 2, t.vaDefStep2),
          _step(scheme, 3, t.vaDefStep3),
          Container(
            margin: const EdgeInsets.only(top: Gap.xs),
            padding: const EdgeInsets.all(Gap.md),
            decoration: BoxDecoration(
              color: scheme.ds.cardHighest,
              borderRadius: BorderRadius.circular(Radii.md),
            ),
            child: Text(
                '${t.vaDefColorOs}\n\n${t.vaDefSamsungNote}\n\n${t.vaDefXiaomiNote}\n\n${t.vaDefPowerNote}',
                style: AType.bodyMedium.copyWith(color: scheme.ds.muted)),
          ),
          const SizedBox(height: Gap.md),
          SizedBox(
            width: double.infinity,
            child: DsButton.secondary(onPressed: () async {
                if (!_native && !widget.debugStatic) return;
                final ok = await VaNative.openAssistantSettings();
                if (!ok) _snack(t.vaSettingsOpenFailed);
              }, icon: Icons.open_in_new_rounded, label: t.vaDefOpenSettings, expand: true),
          ),
          const SizedBox(height: Gap.sm),
          SizedBox(
            width: double.infinity,
            child: DsButton.secondary(onPressed: () async {
                // gallery/tests: no native half -> the honest "could not open" note
                final r = widget.debugStatic
                    ? null
                    : await VaNative.openPowerKeySettings();
                if (r == null || r == 'none') _snack(t.vaDefOpenFailed);
              }, icon: Icons.power_settings_new_rounded, label: t.vaDefPowerKey, expand: true),
          ),
        ]);
  }

  String _pausedUntilLabel(DateTime? at) => at == null
      ? ''
      : MaterialLocalizations.of(context)
          .formatTimeOfDay(TimeOfDay.fromDateTime(at));

  /// Status line of the wake card + whether it is a "good" state.
  (String, bool) _wakeNote() {
    if (!_loaded) return (t.vaWakeChecking, false);
    switch (_block(disclosure: true)) {
      case WakeBlock.modelPending:
        return (t.vaWkStatusPending, false);
      case WakeBlock.licencePending:
        return (t.vaWkStatusLicence, false);
      case WakeBlock.engineMissing:
        return (t.vaWkStatusEngineMissing, false);
      case WakeBlock.needsDisclosure:
      case WakeBlock.none:
        break;
    }
    if (_progress != null) return (t.vaWkStatusDownloading, false);
    final w = _wake;
    if (w.run == WakeRun.listening) return (t.vaWkStatusListening, true);
    if (w.run == WakeRun.paused) {
      return (
        switch (w.reason) {
          'user' => t.vaWkStatusPausedUser(_pausedUntilLabel(w.pausedUntil)),
          'battery' => t.vaWkStatusPausedBattery,
          'saver' => t.vaWkStatusPausedSaver,
          'locked' => t.vaWkStatusPausedLocked,
          'call' => t.vaWkStatusPausedCall,
          'mic_busy' => t.vaWkStatusPausedMic,
          _ => t.vaWkStatusPausedWake,
        },
        false
      );
    }
    if (w.needsRestart) return (t.vaWkStatusBlocked, false);
    if (w.run == WakeRun.error) return (_wakeError ?? t.vaWkStatusError, false);
    return (t.vaWkStatusOff, false);
  }

  Widget _note(ColorScheme scheme, IconData icon, String text) => Padding(
        padding: const EdgeInsets.only(bottom: Gap.sm),
        child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Icon(icon, size: 18, color: scheme.ds.muted),
          const SizedBox(width: Gap.sm),
          Expanded(
              child: Text(text,
                  style:
                      AType.bodyMedium.copyWith(color: scheme.ds.muted))),
        ]),
      );

  /// NO SHOWPIECES: the card shows only when the wake word has shipped AND
  /// this phone can really run it (server serves the model, native engine in
  /// this build) — or it is already on. Never a "coming soon" card.
  bool get _showWake =>
      VaWake.shipped &&
      _loaded &&
      (_wake.isOn ||
          {WakeBlock.none, WakeBlock.needsDisclosure}
              .contains(_block(disclosure: false)));

  Widget _wakeCard(ColorScheme scheme) {
    final on = _wake.isOn;
    final blocked = _block(disclosure: true) != WakeBlock.none;
    final (note, good) = _wakeNote();
    final levelSub = switch (_level) {
      WakeLevel.low => t.vaWkSensLowSub,
      WakeLevel.normal => t.vaWkSensNormalSub,
      WakeLevel.high => t.vaWkSensHighSub,
    };
    return _card(scheme,
        icon: Icons.hearing_rounded,
        title: t.vaWkTitle,
        trailing: _busy
            ? SizedBox(
                width: 24,
                height: 24,
                child: CircularProgressIndicator(
                    strokeWidth: 2, value: _progress))
            : Switch(
                key: const Key('va-wake-switch'),
                value: on,
                onChanged: blocked && !on ? null : _toggleWake,
              ),
        children: [
          Text(t.vaWkBody, style: AType.bodyMedium.copyWith(color: scheme.ds.muted)),
          const SizedBox(height: Gap.md),
          _statusChip(scheme, note, good: good),
          if (on) ...[
            const SizedBox(height: Gap.sm),
            Align(
              alignment: AlignmentDirectional.centerStart,
              child: _wake.run == WakeRun.paused && _wake.reason == 'user'
                  ? TextButton.icon(
                      onPressed: () => _pause(false),
                      icon: const Icon(Icons.play_arrow_rounded),
                      label: Text(t.vaWkResume))
                  : TextButton.icon(
                      onPressed: () => _pause(true),
                      icon: const Icon(Icons.pause_rounded),
                      label: Text(t.vaWkPause1h)),
            ),
            // mock-02: "Test the wake word" (10 tries, real detections)
            Align(
              alignment: AlignmentDirectional.centerStart,
              child: TextButton.icon(
                key: const Key('va-wake-test'),
                onPressed: _openTest,
                icon: const Icon(Icons.fact_check_rounded),
                label: Text(t.vaWtOpen),
              ),
            ),
            if (_lastTest != null)
              Padding(
                padding: const EdgeInsetsDirectional.only(start: Gap.md, bottom: Gap.xs),
                child: Text(
                    t.vaWtLast(fmtInt(context, _lastTest!.heard),
                        fmtInt(context, _lastTest!.total), fmtInt(context, _lastTest!.meters)),
                    key: const Key('va-wake-last-test'),
                    style: AType.bodyMedium.copyWith(color: scheme.ds.muted)),
              ),
          ],
          // mock-02: when it woke up (last 7 days, on this phone only)
          if (on || !blocked)
            Align(
              alignment: AlignmentDirectional.centerStart,
              child: TextButton.icon(
                key: const Key('va-wake-history'),
                onPressed: () => Navigator.push(
                    context,
                    MaterialPageRoute(
                        builder: (_) => widget.debugStatic
                            ? const WakeHistoryScreen(debugEvents: [])
                            : const WakeHistoryScreen())),
                icon: const Icon(Icons.history_rounded),
                label: Text(t.vaWhOpen),
              ),
            ),
          if (!blocked) ...[
            const SizedBox(height: Gap.md),
            Text(t.vaWkSensitivity,
                style: AType.bodyMedium.copyWith(fontWeight: FontWeight.w700)),
            const SizedBox(height: Gap.sm),
            SizedBox(
              width: double.infinity,
              child: SegmentedButton<WakeLevel>(
                showSelectedIcon: false,
                segments: [
                  ButtonSegment(value: WakeLevel.low, label: Text(t.vaWkSensLow)),
                  ButtonSegment(
                      value: WakeLevel.normal, label: Text(t.vaWkSensNormal)),
                  ButtonSegment(value: WakeLevel.high, label: Text(t.vaWkSensHigh)),
                ],
                selected: {_level},
                onSelectionChanged: _busy ? null : (v) => _setLevel(v.first),
              ),
            ),
            const SizedBox(height: Gap.xs),
            Text(levelSub,
                style: AType.bodyMedium.copyWith(color: scheme.ds.muted)),
          ],
          SwitchListTile(
            key: const Key('va-wake-locked'),
            contentPadding: EdgeInsets.zero,
            value: _lockedOk,
            title: Text(t.vaWkLockedSwitch,
                style: AType.bodyMedium.copyWith(fontWeight: FontWeight.w700)),
            subtitle: Text(t.vaWkLockedSwitchSub),
            onChanged: _busy ? null : _setLockedOk,
          ),
          const SizedBox(height: Gap.md),
          _note(scheme, Icons.lock_outline_rounded, t.vaWkPrivacy),
          _note(scheme, Icons.pause_circle_outline_rounded, t.vaWkAutoPause),
          _note(scheme, Icons.battery_alert_rounded, t.vaWkBatteryNote2),
          _note(scheme, Icons.screen_lock_portrait_rounded, t.vaWkLockedNote),
          _note(scheme, Icons.verified_user_rounded, t.vaWkLockRules),
          _note(scheme, Icons.restart_alt_rounded, t.vaWkRebootNote),
          Align(
            alignment: AlignmentDirectional.centerStart,
            child: TextButton.icon(
              onPressed: () => Navigator.push(
                  context,
                  MaterialPageRoute(
                      builder: (_) => WakeOemGuideScreen(
                          debugMaker: widget.debugStatic ? 'realme' : null))),
              icon: const Icon(Icons.battery_saver_rounded),
              label: Text(t.vaWkOemGuide),
            ),
          ),
        ]);
  }

  Future<void> _openTest() async {
    await Navigator.push(
        context,
        MaterialPageRoute(
            builder: (_) => widget.debugStatic
                ? const WakeTestScreen(debugStatus: WakeStatus(WakeRun.listening, wanted: true))
                : const WakeTestScreen()));
    final last = await WakeHistory.lastSelfTest();
    if (mounted) setState(() => _lastTest = last);
  }

  Widget _ttsCard(ColorScheme scheme) {
    return _card(scheme,
        icon: Icons.record_voice_over_rounded,
        title: t.vaTtsTitle,
        trailing: Switch(
          value: _tts,
          onChanged: (v) async {
            setState(() => _tts = v);
            await Settings.setBool(VaWake.ttsKey, v);
          },
        ),
        children: [
          Text(t.vaTtsBody, style: AType.bodyMedium.copyWith(color: scheme.ds.muted)),
          const SizedBox(height: Gap.sm),
          Align(
            alignment: AlignmentDirectional.centerStart,
            child: TextButton.icon(
              onPressed: () async {
                final ok = await VaNative.openTtsSettings();
                if (!ok) _snack(t.vaSettingsOpenFailed);
              },
              icon: const Icon(Icons.download_rounded),
              label: Text(t.vaTtsInstallBn),
            ),
          ),
          // aivoice: hands-free follow-up on the Assisto Voice screen.
          SwitchListTile(
            key: const ValueKey('va_continue_switch'),
            contentPadding: EdgeInsets.zero,
            value: _continue,
            title: Text(t.vaContinueTitle,
                style: AType.bodyMedium.copyWith(fontWeight: FontWeight.w700)),
            subtitle: Text(t.vaContinueBody),
            onChanged: (v) async {
              setState(() => _continue = v);
              await Settings.setBool(VaWake.continueKey, v);
            },
          ),
          Align(
            alignment: AlignmentDirectional.centerStart,
            child: TextButton.icon(
              key: const ValueKey('va_bangla_help'),
              onPressed: () => VoiceHelpSheet.show(context),
              icon: const Icon(Icons.help_outline_rounded),
              label: Text(t.vaBanglaHelp),
            ),
          ),
        ]);
  }

  Widget _musicCard(ColorScheme scheme) {
    final opts = <(String, String, String?)>[
      ('auto', t.vaMusicAuto, null),
      ('youtube', 'YouTube', VaNative.pkgYoutube),
      ('ytmusic', 'YouTube Music', VaNative.pkgYtMusic),
      ('spotify', 'Spotify', VaNative.pkgSpotify),
    ];
    return _card(scheme,
        icon: Icons.library_music_rounded,
        title: t.vaMusicTitle,
        children: [
          Text(t.vaMusicBody, style: AType.bodyMedium.copyWith(color: scheme.ds.muted)),
          const SizedBox(height: Gap.sm),
          RadioGroup<String>(
            groupValue: _music,
            onChanged: (v) async {
              if (v == null) return;
              setState(() => _music = v);
              await Settings.setString(VaExecutor.musicPrefKey, v);
            },
            child: Column(children: [
              for (final o in opts)
                RadioListTile<String>(
                  contentPadding: EdgeInsets.zero,
                  value: o.$1,
                  title: Text(o.$2),
                  subtitle: o.$3 == null
                      ? Text(t.vaMusicAutoSub)
                      : (widget.debugStatic
                          ? null
                          : Text(_installed.contains(o.$3)
                              ? t.vaMusicInstalled
                              : t.vaMusicNotInstalled)),
                ),
            ]),
          ),
          Text(t.vaMusicHonest,
              style: AType.bodyMedium.copyWith(color: scheme.ds.muted)),
        ]);
  }

  Widget _examplesCard(ColorScheme scheme) {
    final ex = [
      t.vaExCall,
      t.vaExSms,
      t.vaExYoutube,
      t.vaExSong,
      t.vaExAlarm,
      t.vaExTimer,
      t.vaExTorch,
      t.vaExMaps,
      t.vaExReminder,
      t.vaExExpense,
      t.vaExOpenApp,
      t.vaExSos,
    ];
    return _card(scheme,
        icon: Icons.tips_and_updates_rounded,
        title: t.vaTryTitle,
        children: [
          for (final e in ex)
            Padding(
              padding: const EdgeInsets.only(bottom: Gap.sm),
              child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Icon(Icons.mic_none_rounded, size: 18, color: scheme.primary),
                const SizedBox(width: Gap.sm),
                Expanded(child: Text('“$e”')),
              ]),
            ),
          const SizedBox(height: Gap.xs),
          Text(t.vaConfirmNote,
              style: AType.bodyMedium.copyWith(color: scheme.ds.muted)),
        ]);
  }
}
