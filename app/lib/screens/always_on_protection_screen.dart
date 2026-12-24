import 'dart:async' show unawaited;
import 'dart:io' show Platform;
import 'dart:typed_data' show Uint8List;

import 'package:flutter/foundation.dart' show defaultTargetPlatform, TargetPlatform;
import 'package:flutter/material.dart';
import 'package:flutter/services.dart' show MethodChannel;
import 'package:intl/intl.dart';
import 'package:permission_handler/permission_handler.dart';
import 'package:provider/provider.dart';

import '../antitheft_api.dart';
import '../api.dart';
import '../config.dart';
import '../l10n/app_localizations.dart';
import '../services/antitheft_resume.dart'; // at-heartbeat
import '../services/antitheft_service.dart';
import '../services/antitheft_logic.dart' show SnatchSensitivity; // flag-antitheft
import '../services/own_device_guard.dart'; // grab-guard
import 'battery_guidance_screen.dart';
import 'intruder_consent_screen.dart'; // at100
import '../services/intruder_snap.dart'; // at100
import '../widgets/at_disclosure.dart'; // at100
import '../services/security_guard.dart';
import '../state.dart';
import '../theme.dart';
import '../ds/ds.dart';
import '../widgets/skeleton.dart' show SkeletonList;
import '../widgets/false_alarm_button.dart';
import 'phone_safety_screen.dart';
import 'nominee_screen.dart'; // theftalerts
import '../services/error_report.dart';
import '../services/error_kind.dart' show honestFailText; // qa2

/// b6-antitheft — "Always-on protection" (the native Lost/Stolen engine).
///
/// The user turns this ON themselves (Security PIN). While on, an opt-in
/// foreground service reports heartbeats + events to the server; alerts go
/// ONLY to the owner and the family members the owner approves here. Turning
/// it OFF needs the Security PIN again (Section 8), so a thief who grabbed an
/// unlocked phone cannot silently switch protection off.
///
/// HONESTY: the "is it really running?" truth is the native [isRunning] check,
/// not a stored flag. Capabilities reported by the phone drive a plain-spoken
/// limits card (SIM number usually unreadable, airplane/power-off cannot be
/// blocked, background camera restricted on modern Android).
class AlwaysOnProtectionScreen extends StatefulWidget {
  const AlwaysOnProtectionScreen({super.key});

  @override
  State<AlwaysOnProtectionScreen> createState() =>
      _AlwaysOnProtectionScreenState();
}

class _AlwaysOnProtectionScreenState extends State<AlwaysOnProtectionScreen>
    with WidgetsBindingObserver {
  bool _loading = true;
  bool _failed = false;
  Object? _failCause; // qa2: why it failed (5xx = our server, not the internet)
  bool _busy = false;
  bool _running = false; // native foreground-service truth
  Map<String, dynamic> _state = const {};
  Map<String, dynamic> _caps = const {};
  // antitheft-nine: the instant lock (and the family's remote lock) needs
  // Assisto as device admin. Unknown / no channel = assume on (no false
  // warning); a real "false" shows the honest line + the button.
  static const _admin = MethodChannel('com.assisto/device_admin');
  bool _adminActive = true;

  ApiClient get _api => context.read<AppState>().api;

  bool get _enabled => _state['enabled'] == true;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    // at-falsealarm: the owner is handling his own phone on this screen —
    // no snatch detection while it is visible.
    AntiTheftService.setQuiet(true);
    _load();
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    AntiTheftService.setQuiet(false);
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState s) {
    if (s == AppLifecycleState.resumed) {
      AntiTheftService.setQuiet(true);
      _refreshRunning();
      _refreshAdmin(); // antitheft-nine: back from the system admin screen
    } else if (s == AppLifecycleState.paused ||
        s == AppLifecycleState.hidden ||
        s == AppLifecycleState.detached) {
      AntiTheftService.setQuiet(false);
    }
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _failed = false;
    });
    // rows-3-11 (speed): the phone's own answers (capabilities, engine
    // running?) are read WHILE the server answers — they were asked one
    // after the other, after the server. Read-only; same results.
    final capsF = AntiTheftService.capabilities()
        .then<Map<String, dynamic>>((c) => c, onError: (Object e) {
      // best-effort: unknown capabilities -> the screen shows the safe
      // defaults (camera option disabled with its reason).
      reportNonFatal('antitheft.capabilities', e);
      return const <String, dynamic>{};
    });
    final runningF = AntiTheftService.isRunning()..ignore();
    try {
      final st = await _api.engineState();
      // grab-guard: this is MY protected phone (own-device alert filter)
      unawaited(OwnDeviceGuard.rememberPhone(st['phone_id']));
      final Map<String, dynamic> caps = await capsF;
      var running = await runningF;
      // After a restart (or if the OS stopped it) the native engine still has
      // its scoped token: resume it now that the owner is looking at this
      // screen in the foreground. Never at app launch, only here.
      // at-heartbeat: resume = start with the stored token, NO SIM rebaseline
      // (the app-open path in main.dart does the same on every open).
      if (st['enabled'] == true && !running && mounted) {
        await AntiTheftService.resume(
            notif: AntiTheftResume.texts(AppLocalizations.of(context)));
        running = await AntiTheftService.isRunning();
      }
      // at100: the PIN dialogs show the visible "a wrong PIN takes a photo"
      // line only while the (consented) intruder photo is really on.
      unawaited(IntruderSnap.remember(
          st['enabled'] == true && st['intruder_photo'] == true));
      // antitheft-nine: off the critical path (a missing native channel
      // must never hold the screen in its loading state)
      unawaited(_refreshAdmin());
      if (!mounted) return;
      setState(() {
        _state = st;
        _caps = caps;
        _running = running;
        _loading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _failed = true;
        _failCause = e;
        _loading = false;
      });
    }
  }

  // antitheft-nine
  Future<void> _refreshAdmin() async {
    if (defaultTargetPlatform != TargetPlatform.android) return;
    try {
      final on = await _admin.invokeMethod<bool>('isAdminActive');
      if (on != null && mounted) setState(() => _adminActive = on);
    } catch (_) {/* no channel: keep the safe default */}
  }

  /// antitheft-nine: explain WHY (Play disclosure), then Android's own
  /// "Activate device admin app?" screen. Returns false on "Not now".
  Future<bool> _askAdmin() async {
    if (!await AtDisclosure.show(context, AtDisclosureKind.admin)) return false;
    if (!mounted) return false;
    final tr = AppLocalizations.of(context);
    try {
      await _admin.invokeMethod<bool>(
          'requestAdmin', {'explanation': tr.lostStolenConsentExplain});
    } catch (e) {
      reportNonFatal('antitheft.request_admin', e);
    }
    await _refreshAdmin();
    return true;
  }

  Future<void> _toggleSnatchLock(bool on) async {
    if (on && !_adminActive && defaultTargetPlatform == TargetPlatform.android) {
      if (!await _askAdmin() || !mounted) return;
    }
    await _saveSettings(snatchLock: on);
  }

  Future<void> _refreshRunning() async {
    final r = await AntiTheftService.isRunning();
    if (mounted) setState(() => _running = r);
  }

  void _snack(String m) {
    if (!mounted) return;
    ScaffoldMessenger.of(context)
      ..clearSnackBars()
      ..showSnackBar(SnackBar(content: Text(m)));
  }

  // ---- enable / disable --------------------------------------------------

  Future<void> _enable() async {
    final tr = AppLocalizations.of(context);
    if ((_state['has_pin'] ?? false) != true) {
      _snack(tr.atNeedsPinFirst);
      return;
    }
    final pin = await const SecurityGuard().askPin(context, tr);
    if (pin == null || pin.isEmpty || !mounted) return;
    setState(() => _busy = true);
    try {
      final caps = _caps.isEmpty ? await AntiTheftService.capabilities() : _caps;
      final resp = await _api.engineEnable(pin: pin, capabilities: caps);
      final st = resp['_status'] as int?;
      if (resp['ok'] != true || (st != null && st >= 400)) {
        _snack(resp['locked'] == true ? tr.securityLockedOut : tr.securityBadPin);
        return;
      }
      final token = '${resp['engine_token'] ?? ''}';
      if (token.isNotEmpty) {
        // The engine reports the phone's LAST location, so it needs the
        // while-in-use location permission (Android 14 refuses a location
        // foreground service without it; the native side then honestly
        // reports "not running"). Asked here, from the open app, once.
        try {
          // at100: prominent disclosure before Android's location prompt
          // (only when it is not granted yet)
          final granted = await Permission.locationWhenInUse.isGranted;
          if (!granted && mounted &&
              await AtDisclosure.show(context, AtDisclosureKind.location)) {
            await Permission.locationWhenInUse.request();
          }
        } catch (e) {
          // best-effort: a refused/absent permission is reported honestly by
          // the native side ("not running") on this same screen.
          reportNonFatal('antitheft.location_permission', e);
        }
        // Start the native foreground service (Android only; never throws).
        await AntiTheftService.start(
          engineToken: token,
          apiBase: AppConfig.apiBase + AppConfig.apiPrefix,
          config: (resp['config'] as Map?)?.cast<String, dynamic>() ?? const {},
          notif: AntiTheftResume.texts(tr),
          // at-falsealarm: switched ON now -> today's SIM(s) are the owner's.
          rebaseline: true,
        );
        await AntiTheftService.flushNow();
      }
      _snack(tr.atEnabledSnack);
      await _load();
      // at-heartbeat: a battery-optimised phone delays/stops check-ins — show
      // the battery guide once (never again on app open either).
      if (token.isNotEmpty && mounted) {
        await AntiTheftResume.maybeShowBatteryGuide(
            Navigator.of(context), () => const BatteryGuidanceScreen());
      }
    } catch (_) {
      _snack(tr.securityActionError);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _disable() async {
    final tr = AppLocalizations.of(context);
    // Confirm, then the Section-8 PIN gate (via SecurityGuard so biometric +
    // OTP are applied consistently with every other sensitive action).
    final sure = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        scrollable: true, // insets: 200% text / keyboard
        title: Text(tr.atDisableTitle),
        content: Text(tr.atDisableConfirm),
        actions: [
          TextButton(
              onPressed: () => Navigator.pop(ctx, false), child: Text(tr.cancel)),
          DsButton.danger(onPressed: () => Navigator.pop(ctx, true), label: tr.atTurnOff),
        ],
      ),
    );
    if (sure != true || !mounted) return;
    final pin = await const SecurityGuard().askPin(context, tr);
    if (pin == null || pin.isEmpty || !mounted) return;
    setState(() => _busy = true);
    try {
      final resp = await _api.engineDisable(pin: pin);
      IntruderSnap.after(resp); // at100: wrong PIN -> consented photo
      final st = resp['_status'] as int?;
      if (st == 423 || resp['state'] == 'blocked') {
        _snack(tr.securityBlockedFrozen);
        return;
      }
      if (resp['ok'] != true) {
        _snack(resp['locked'] == true ? tr.securityLockedOut : tr.securityBadPin);
        return;
      }
      await AntiTheftService.stop();
      _snack(tr.atDisabledSnack);
      await _load();
    } catch (_) {
      _snack(tr.securityActionError);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _saveSettings({
    bool? snatchLock,
    bool? intruderPhoto,
    int? intruderConsent,
    List<int>? alertIds,
    bool? nightGuard,
    String? homeWifi,
    String? wifiHash,
    bool? alertNominee,
    String? snatchSensitivity,
  }) async {
    final tr = AppLocalizations.of(context);
    final pin = await const SecurityGuard().askPin(context, tr);
    if (pin == null || pin.isEmpty || !mounted) return;
    setState(() => _busy = true);
    try {
      final resp = await _api.engineSettings(
        pin: pin,
        snatchLock: snatchLock,
        intruderPhoto: intruderPhoto,
        intruderConsent: intruderConsent,
        alertMemberIds: alertIds,
        nightGuard: nightGuard,
        homeWifi: homeWifi,
        wifiHash: wifiHash,
        alertNominee: alertNominee,
        snatchSensitivity: snatchSensitivity,
      );
      IntruderSnap.after(resp); // at100: wrong PIN -> consented photo
      if (resp['reason'] == 'no_wifi') {
        _snack(tr.at2HomeWifiNone);
      } else if (resp['reason'] == 'consent_required') {
        _snack(tr.at100IcNeeded);
      } else if (resp['ok'] == true) {
        // Hand the running engine its new settings. Best-effort, never throws.
        final cfg = resp['config'];
        if (cfg is Map) {
          await AntiTheftService.configure(cfg.cast<String, dynamic>());
        }
        await _load();
        if (snatchSensitivity != null) _snack(tr.fatSensSaved);
      } else {
        _snack(tr.securityBadPin);
      }
    } catch (_) {
      _snack(tr.securityActionError);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  /// at100: the intruder photo is OPT-IN and OPEN-APP ONLY. Turning it on
  /// first shows the full consent screen (what / when / not hidden / where /
  /// who / how long / delete), THEN asks for the camera permission, then the
  /// Security PIN saves it with the consent version (the server refuses it
  /// without). No device admin needed any more: the photo is taken only
  /// after wrong Security PINs typed inside Assisto.
  Future<void> _toggleIntruder(bool on) async {
    if (!on) return _saveSettings(intruderPhoto: false);
    final tr = AppLocalizations.of(context);
    final agree = await IntruderConsentScreen.ask(context);
    if (!agree || !mounted) return;
    var camOk = false;
    var blocked = false;
    try {
      final st = await Permission.camera.request();
      camOk = st.isGranted;
      blocked = st.isPermanentlyDenied;
    } catch (_) {
      camOk = false;
    }
    if (!mounted) return;
    if (!camOk) {
      // antitheft-nine: "Don't ask again" was a dead end — Android shows no
      // prompt any more, so offer the app's settings page.
      ScaffoldMessenger.of(context)
        ..clearSnackBars()
        ..showSnackBar(SnackBar(
          content: Text(tr.atIntruderNeedCamera),
          action: blocked
              ? SnackBarAction(label: tr.camPermOpenSettings, onPressed: openAppSettings)
              : null,
        ));
      return;
    }
    await _saveSettings(
        intruderPhoto: true,
        intruderConsent: IntruderConsentScreen.consentVersion);
  }

  // ---- build -------------------------------------------------------------

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    if (Platform.isIOS) {
      return Scaffold(
        appBar: AppBar(title: Text(tr.atTitle)),
        body: Center(
          child: Padding(
            padding: const EdgeInsets.all(Gap.lg),
            child: Text(tr.atAndroidOnly, textAlign: TextAlign.center),
          ),
        ),
      );
    }
    return Scaffold(
      appBar: AppBar(title: Text(tr.atTitle)),
      body: RefreshIndicator(
        onRefresh: _load,
        child: _loading
            ? const SkeletonList(count: 5)
            : _failed
                ? _errorState(tr)
                : _content(tr),
      ),
    );
  }

  // design3: DS error card (illustration + one retry button), scrollable
  // for pull-to-refresh
  Widget _errorState(AppLocalizations tr) => ListView(
        padding: const EdgeInsets.all(Gap.lg),
        children: [
          const SizedBox(height: Gap.xl),
          DsEmptyState(
            icon: Icons.cloud_off_rounded,
            danger: true,
            title: honestFailText(tr, _failCause, otherwise: tr.mlpLoadFailed),
            actionLabel: tr.retry,
            onAction: _load,
          ),
        ],
      );

  // ---- antitheft2: trusted contacts, location, Night guard ---------------

  /// Location permission asked from the open app; then the running engine
  /// re-declares its foreground type so it may read location.
  Future<void> _askLocation() async {
    // at100: prominent disclosure first (Play), then Android's prompt
    if (!await AtDisclosure.show(context, AtDisclosureKind.location)) return;
    try {
      final st = await Permission.locationWhenInUse.request();
      if (st.isPermanentlyDenied) {
        await openAppSettings();
      }
      final cfg = _state['config'];
      if (st.isGranted && cfg is Map) {
        await AntiTheftService.configure(cfg.cast<String, dynamic>());
        await AntiTheftService.flushNow();
      }
    } catch (e) {
      reportNonFatal('antitheft.location_permission', e);
    }
    if (mounted) await _load();
  }

  Future<void> _saveHomeWifi() async {
    final hash = await AntiTheftService.wifiHash();
    await _saveSettings(homeWifi: 'save_current', wifiHash: hash);
  }

  Widget _trustedContactCard(AppLocalizations tr, ColorScheme scheme) {
    final candidates = (_state['candidates'] as List?) ?? const [];
    final style = Theme.of(context).textTheme;
    return DsSurface(color: scheme.ds.dangerBg, padding: EdgeInsets.zero, child: Padding(
        padding: const EdgeInsets.all(Gap.md),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Icon(Icons.person_add_alt_1_rounded,
                    color: scheme.ds.dangerInk),
                const SizedBox(width: Gap.sm),
                Expanded(
                  child: Text(tr.at2NoContactTitle,
                      style: style.titleMedium
                          ?.copyWith(color: scheme.ds.dangerInk)),
                ),
              ],
            ),
            const SizedBox(height: Gap.xs),
            Text(tr.at2NoContactBody,
                style: style.bodyMedium
                    ?.copyWith(color: scheme.ds.dangerInk)),
            if (candidates.isEmpty) ...[
              const SizedBox(height: Gap.xs),
              Text(tr.at2NoContactCircle,
                  style: style.bodyMedium
                      ?.copyWith(color: scheme.ds.dangerInk)),
            ],
          ],
        ),
      ));
  }

  Widget _locationCard(AppLocalizations tr) {
    final loc = (_state['location'] as Map?) ?? const {};
    final perm = _caps['locationPermission'] ?? loc['permission'];
    final on = _caps['locationEnabled'] ?? loc['enabled'];
    final hasFix = loc['has_fix'] == true;
    final String msg;
    if (perm == false) {
      msg = tr.at2LocNoPerm;
    } else if (on == false) {
      msg = tr.at2LocOff;
    } else if (hasFix) {
      msg = tr.at2LocOk;
    } else {
      msg = tr.at2LocNoFix;
    }
    final fixAt = '${loc['last_fix_at'] ?? ''}';
    final acc = (loc['last_fix_acc'] as num?)?.round();
    return DsCard(padding: EdgeInsets.zero, child: Padding(
        padding: const EdgeInsets.all(Gap.sm),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            ListTile(
              leading: Icon(hasFix && perm != false
                  ? Icons.location_on_rounded
                  : Icons.location_off_rounded),
              title: Text(tr.at2LocTitle),
              subtitle: Text(msg),
            ),
            if (fixAt.isNotEmpty)
              Padding(
                padding: const EdgeInsets.symmetric(horizontal: Gap.md),
                child: Text(acc != null
                    ? tr.at2LocLast(_fmtWhen(fixAt), '$acc')
                    : tr.at2LocLastNoAcc(_fmtWhen(fixAt))),
              ),
            if (perm == false)
              Padding(
                padding: const EdgeInsets.all(Gap.sm),
                child: DsButton(onPressed: _busy ? null : _askLocation, icon: Icons.my_location_rounded, label: tr.at2LocAllow),
              ),
          ],
        ),
      ));
  }

  String _fmtWhen(String iso) {
    final d = DateTime.tryParse(iso);
    if (d == null) return iso;
    final lang = Localizations.localeOf(context).languageCode;
    return DateFormat('d MMM, h:mm a', lang).format(d.toLocal());
  }

  /// flag-antitheft: the owner's grab sensitivity (PIN-gated on save).
  Widget _sensitivityCard(AppLocalizations tr) {
    final cur = SnatchSensitivity.clean(_state['snatch_sensitivity'] as String?);
    Widget option(String value, String title, String body) {
      final on = cur == value;
      return Semantics(
        selected: on,
        inMutuallyExclusiveGroup: true,
        child: ListTile(
          minVerticalPadding: Gap.sm,
          leading: Icon(on
              ? Icons.radio_button_checked_rounded
              : Icons.radio_button_unchecked_rounded),
          title: Text(title),
          subtitle: Text(body),
          onTap: _busy || on
              ? null
              : () => _saveSettings(snatchSensitivity: value),
        ),
      );
    }

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(Gap.sm),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            ListTile(
              leading: const Icon(Icons.directions_run_rounded),
              title: Text(tr.fatSensTitle),
              subtitle: Text(tr.fatSensBody),
            ),
            option(SnatchSensitivity.low, tr.fatSensLow, tr.fatSensLowBody),
            option(SnatchSensitivity.normal, tr.fatSensNormal,
                tr.fatSensNormalBody),
            option(SnatchSensitivity.high, tr.fatSensHigh, tr.fatSensHighBody),
          ],
        ),
      ),
    );
  }

  Widget _nightGuardCard(AppLocalizations tr) {
    final count = (_state['home_wifi_count'] as num?)?.toInt() ?? 0;
    return DsCard(padding: EdgeInsets.zero, child: Padding(
        padding: const EdgeInsets.all(Gap.sm),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            SwitchListTile(
              value: _state['night_guard'] == true,
              title: Text(tr.at2NightTitle),
              subtitle: Text(tr.at2NightBody),
              onChanged: _busy ? null : (v) => _saveSettings(nightGuard: v),
            ),
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: Gap.md),
              child: Text(count > 0
                  ? tr.at2HomeWifiSaved(count)
                  : tr.at2HomeWifiNoneSaved),
            ),
            Padding(
              padding: const EdgeInsets.all(Gap.sm),
              child: Wrap(
                spacing: Gap.sm,
                runSpacing: Gap.xs,
                children: [
                  DsButton.secondary(onPressed: _busy ? null : _saveHomeWifi, icon: Icons.wifi_rounded, label: tr.at2HomeWifiSave),
                  if (count > 0)
                    TextButton(
                      style: TextButton.styleFrom(
                          minimumSize: const Size(48, 48)),
                      onPressed: _busy
                          ? null
                          : () => _saveSettings(homeWifi: 'clear'),
                      child: Text(tr.at2HomeWifiClear, softWrap: true),
                    ),
                ],
              ),
            ),
          ],
        ),
      ));
  }

  Widget _content(AppLocalizations tr) {
    final scheme = Theme.of(context).colorScheme;
    return ListView(
      padding: const EdgeInsets.all(Gap.md),
      children: [
        _statusCard(tr, scheme),
        const SizedBox(height: Gap.md),
        // antitheft2: alerts go to trusted contacts only — none set yet
        if (_enabled && _state['needs_trusted_contact'] == true) ...[
          _trustedContactCard(tr, scheme),
          const SizedBox(height: Gap.md),
        ],
        if (FalseAlarmButton.shouldShow(_state)) ...[
          DsCard(padding: EdgeInsets.zero, child: Padding(
              padding: const EdgeInsets.all(Gap.md),
              child: FalseAlarmButton(onCleared: _load),
            )),
          const SizedBox(height: Gap.md),
        ],
        _intro(tr),
        const SizedBox(height: Gap.md),
        if (_enabled) ...[
          _optionsCard(tr),
          const SizedBox(height: Gap.md),
          _alertMembersCard(tr),
          const SizedBox(height: Gap.md),
          _nomineeCard(tr),
          const SizedBox(height: Gap.md),
          _locationCard(tr),
          const SizedBox(height: Gap.md),
          _nightGuardCard(tr),
          const SizedBox(height: Gap.md),
          _sensitivityCard(tr), // flag-antitheft
          const SizedBox(height: Gap.md),
          _timelineLink(tr),
          const SizedBox(height: Gap.md),
        ],
        _limitsCard(tr, scheme),
        const SizedBox(height: Gap.md),
        _brandLockCard(tr, scheme),
        const SizedBox(height: Gap.xl),
      ],
    );
  }

  Widget _statusCard(AppLocalizations tr, ColorScheme scheme) {
    final on = _enabled;
    // When the server says ON but the native service is NOT running, say so
    // honestly (battery optimisation can kill it — guidance below).
    final degraded = on && !_running;
    // design3: OPAQUE tinted surfaces (a translucent tint let the card's
    // blue shadow through — the "on" card looked muddy) + AA inks
    final ds = DsTokens.of(context);
    final warnBg = Color.alphaBlend(Brand.warning.withValues(alpha: 0.14), ds.card);
    final bg = !on ? warnBg : (degraded ? warnBg : ds.successBg);
    final fg = !on
        ? Brand.warnInk(context)
        : (degraded ? Brand.warnInk(context) : ds.successInk);
    final title = !on
        ? tr.atStateOff
        : (degraded ? tr.atStateDegraded : tr.atStateOn);
    final body = !on
        ? tr.atStateOffBody
        : (degraded ? tr.atStateDegradedBody : tr.atStateOnBody2);
    return DsSurface(color: bg, padding: EdgeInsets.zero, child: Padding(
        padding: const EdgeInsets.all(Gap.md),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Icon(
                    !on
                        ? Icons.gpp_maybe_rounded
                        : (degraded ? Icons.warning_amber_rounded : Icons.verified_user_rounded),
                    color: fg,
                    size: 32),
                const SizedBox(width: Gap.sm),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(children: [
                        Flexible(
                          child: Text(title,
                              style: Theme.of(context)
                                  .textTheme
                                  .titleMedium
                                  ?.copyWith(color: fg, fontWeight: FontWeight.w700)),
                        ),
                        // design3: a gently pulsing dot while protection runs
                        if (on && !degraded) ...[
                          const SizedBox(width: Gap.sm),
                          DsStatusDot(color: ds.success),
                        ],
                      ]),
                      const SizedBox(height: Gap.xxs),
                      Text(body,
                          style: Theme.of(context).textTheme.bodySmall),
                    ],
                  ),
                ),
              ],
            ),
            const SizedBox(height: Gap.sm),
            Align(
              alignment: AlignmentDirectional.centerEnd,
              child: !on
                  ? DsButton(busy: _busy, onPressed: _enable, icon: Icons.shield_rounded, label: tr.atTurnOn)
                  : DsButton.secondary(busy: _busy, onPressed: _disable, icon: Icons.lock_open_rounded, label: tr.atTurnOff),
            ),
          ],
        ),
      ));
  }

  Widget _intro(AppLocalizations tr) => DsCard(padding: EdgeInsets.zero, child: Padding(
          padding: const EdgeInsets.all(Gap.md),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(tr.atIntroTitle,
                  style: Theme.of(context).textTheme.titleMedium),
              const SizedBox(height: Gap.xs),
              Text(tr.atIntroBody,
                  style: Theme.of(context).textTheme.bodyMedium),
              const SizedBox(height: Gap.sm),
              _bullet(tr.atFeatHeartbeat),
              _bullet(tr.atFeatSnatch),
              _bullet(tr.atFeatSim),
              _bullet(tr.atFeatOffline),
              _bullet(tr.atFeatIntruder),
            ],
          ),
        ));

  Widget _bullet(String t) => Padding(
        padding: const EdgeInsets.symmetric(vertical: Gap.xxs),
        child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
          const Text('•  '),
          Expanded(child: Text(t)),
        ]),
      );

  Widget _optionsCard(AppLocalizations tr) {
    final canCamera = _caps['canCamera'] != false; // null/true → allow attempt
    return DsCard(padding: EdgeInsets.zero, child: Padding(
        padding: const EdgeInsets.all(Gap.sm),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Padding(
              padding: const EdgeInsets.all(Gap.sm),
              child: Text(tr.atOptionsTitle,
                  style: Theme.of(context).textTheme.titleMedium),
            ),
            SwitchListTile(
              value: _state['snatch_lock'] == true,
              title: Text(tr.atOptSnatchLock),
              subtitle: Text(tr.atOptSnatchLockBody),
              onChanged: _busy
                  ? null
                  : (v) => _toggleSnatchLock(v),
            ),
            // antitheft-nine: ON but device admin is off -> honest line +
            // the way to fix it (no silent "lock" that never happens)
            if (_state['snatch_lock'] == true && !_adminActive)
              Padding(
                key: const Key('at9-admin-off'),
                padding: const EdgeInsets.fromLTRB(Gap.md, 0, Gap.md, Gap.sm),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(tr.atnineLockNeedsAdmin,
                        style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                            color: Theme.of(context).colorScheme.error)),
                    const SizedBox(height: Gap.xs),
                    OutlinedButton.icon(
                      key: const Key('at9-admin-on'),
                      style: OutlinedButton.styleFrom(minimumSize: const Size(48, 48)),
                      onPressed: _busy ? null : _askAdmin,
                      icon: const Icon(Icons.admin_panel_settings_outlined),
                      label: Text(tr.atnineTurnOnAdmin, softWrap: true),
                    ),
                  ],
                ),
              ),
            SwitchListTile(
              value: _state['intruder_photo'] == true && canCamera,
              title: Text(tr.atOptIntruder),
              subtitle: Text(canCamera
                  ? tr.at100OptIntruderBody
                  : tr.atOptIntruderBlocked),
              onChanged: (_busy || !canCamera)
                  ? null
                  : (v) => _toggleIntruder(v),
            ),
          ],
        ),
      ));
  }

  Widget _alertMembersCard(AppLocalizations tr) {
    final candidates = (_state['candidates'] as List?) ?? const [];
    final selected = ((_state['alert_member_ids'] as List?) ?? const [])
        .map((e) => int.tryParse('$e') ?? -1)
        .toSet();
    return DsCard(padding: EdgeInsets.zero, child: Padding(
        padding: const EdgeInsets.all(Gap.md),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(tr.atWhoAlertsTitle,
                style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: Gap.xxs),
            Text(tr.atWhoAlertsBody,
                style: Theme.of(context).textTheme.bodySmall),
            const SizedBox(height: Gap.sm),
            if (candidates.isEmpty)
              Text(tr.atNoCircle,
                  style: Theme.of(context).textTheme.bodyMedium)
            else
              ...candidates.whereType<Map>().map((m) {
                final id = int.tryParse('${m['id']}') ?? -1;
                return CheckboxListTile(
                  dense: true,
                  contentPadding: EdgeInsets.zero,
                  value: selected.contains(id),
                  title: Text('${m['name'] ?? ''}'),
                  onChanged: _busy
                      ? null
                      : (v) {
                          final next = {...selected};
                          if (v == true) {
                            next.add(id);
                          } else {
                            next.remove(id);
                          }
                          _saveSettings(alertIds: next.toList());
                        },
                );
              }),
          ],
        ),
      ));
  }

  /// theftalerts: the three theft alerts can also reach the owner's
  /// nominee(s) (view-only) — with an honest count of who really gets them,
  /// and a one-tap way to add a nominee when there is none.
  Widget _nomineeCard(AppLocalizations tr) {
    final saved = (_state['nominees_saved'] as num?)?.toInt() ?? 0;
    final reach = (_state['nominees_reachable'] as num?)?.toInt() ?? 0;
    final on = _state['alert_nominee'] == true;
    final text = Theme.of(context).textTheme;
    return DsCard(padding: EdgeInsets.zero, child: Padding(
        padding: const EdgeInsets.all(Gap.sm),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            SwitchListTile(
              key: const Key('ta-nominee-switch'),
              value: on,
              title: Text(tr.taNomineeTitle),
              subtitle: Text(tr.taNomineeBody),
              onChanged: _busy || saved == 0
                  ? null
                  : (v) => _saveSettings(alertNominee: v),
            ),
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: Gap.md),
              child: Text(
                  saved == 0
                      ? tr.taNomineeNone
                      : tr.taNomineeReach(reach, saved),
                  style: text.bodyMedium),
            ),
            if (saved == 0)
              Padding(
                padding: const EdgeInsets.all(Gap.sm),
                child: DsButton(buttonKey: const Key('ta-nominee-add'), onPressed: () async {
                    await Navigator.push(
                        context,
                        MaterialPageRoute(
                            builder: (_) => const NomineeScreen()));
                    if (mounted) await _load();
                  }, icon: Icons.person_add_alt_1_rounded, label: tr.taNomineeAdd),
              ),
            Padding(
              padding: const EdgeInsets.fromLTRB(Gap.md, Gap.xs, Gap.md, Gap.xs),
              child: Text(tr.taOwnerCopy, style: text.bodySmall),
            ),
          ],
        ),
      ));
  }

  Widget _timelineLink(AppLocalizations tr) => DsCard(padding: EdgeInsets.zero, child: ListTile(
          leading: const Icon(Icons.timeline_rounded),
          title: Text(tr.atTimelineTitle),
          subtitle: Text(tr.atTimelineBody),
          trailing: const Icon(Icons.chevron_right_rounded),
          onTap: () => Navigator.push(
            context,
            MaterialPageRoute(
                builder: (_) => const AntiTheftTimelineScreen()),
          ),
        ));

  Widget _limitsCard(AppLocalizations tr, ColorScheme scheme) {
    final sdk = int.tryParse('${_caps['sdk'] ?? ''}');
    final canReadSimNumber = _caps['canReadSimNumber'] == true;
    return DsSurface(color: scheme.ds.cardHighest, padding: EdgeInsets.zero, child: Padding(
        padding: const EdgeInsets.all(Gap.md),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(children: [
              const Icon(Icons.info_outline_rounded, size: 18),
              const SizedBox(width: Gap.xs),
              Expanded(
                child: Text(tr.atLimitsTitle,
                    style: Theme.of(context).textTheme.titleSmall),
              ),
            ]),
            const SizedBox(height: Gap.xs),
            _bullet(tr.atLimitOffline),
            _bullet(canReadSimNumber ? tr.atLimitSimReadable : tr.atLimitSim),
            _bullet(tr.taLimitCamera), // theftalerts: honest, no lock-screen photo
            _bullet(tr.taLimitUninstall),
            _bullet(tr.taLimitReset),
            _bullet(tr.atLimitBattery),
            if (sdk != null)
              Padding(
                padding: const EdgeInsets.only(top: Gap.xs),
                child: Text(tr.atAndroidVersion('$sdk'),
                    style: Theme.of(context).textTheme.bodySmall),
              ),
          ],
        ),
      ));
  }

  Widget _brandLockCard(AppLocalizations tr, ColorScheme scheme) => DsCard(padding: EdgeInsets.zero, child: ListTile(
          leading: const Icon(Icons.verified_user_rounded),
          title: Text(tr.atBrandLockTitle),
          subtitle: Text(tr.atBrandLockBody),
          trailing: const Icon(Icons.chevron_right_rounded),
          onTap: () => Navigator.push(
            context,
            MaterialPageRoute(builder: (_) => const PhoneSafetyScreen()),
          ),
        ));
}

/// The engine event timeline (owner or approved family). Honest empty/late
/// states; intruder photos streamed through a short-lived scoped link.
class AntiTheftTimelineScreen extends StatefulWidget {
  final int? phoneId;
  const AntiTheftTimelineScreen({super.key, this.phoneId});

  @override
  State<AntiTheftTimelineScreen> createState() =>
      _AntiTheftTimelineScreenState();
}

class _AntiTheftTimelineScreenState extends State<AntiTheftTimelineScreen> {
  bool _loading = true;
  bool _failed = false;
  Object? _failCause; // qa2: why it failed (5xx = our server, not the internet)
  Map<String, dynamic> _data = const {};

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _failed = false;
    });
    try {
      final d = await context
          .read<AppState>()
          .api
          .engineTimeline(phoneId: widget.phoneId);
      if (!mounted) return;
      setState(() {
        _data = d;
        _loading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _failed = true;
        _failCause = e;
        _loading = false;
      });
    }
  }

  String _fmt(dynamic iso) {
    final dt = DateTime.tryParse('${iso ?? ''}')?.toLocal();
    if (dt == null) return '';
    final locale = Localizations.localeOf(context).languageCode;
    return DateFormat('EEE d MMM, h:mm a', locale).format(dt);
  }

  IconData _icon(String kind) {
    switch (kind) {
      case 'snatch':
        return Icons.pan_tool_rounded;
      case 'sim_change':
        return Icons.sim_card_rounded;
      case 'offline':
        return Icons.signal_wifi_off_rounded;
      case 'online':
        return Icons.wifi_rounded;
      case 'low_battery':
        return Icons.battery_alert_rounded;
      case 'shutdown':
        return Icons.power_settings_new_rounded;
      case 'boot':
        return Icons.restart_alt_rounded;
      case 'failed_unlock':
      case 'intruder_photo':
        return Icons.lock_outline_rounded;
      case 'went_dark':
        return Icons.visibility_off_rounded;
      case 'admin_off': // theftalerts
        return Icons.gpp_bad_rounded;
      default:
        return Icons.history_rounded;
    }
  }

  String _label(AppLocalizations tr, String kind) {
    switch (kind) {
      case 'snatch':
        return tr.atKindSnatch;
      case 'snatch_cleared':
        return tr.atKindSnatchCleared;
      case 'sim_change':
        return tr.atKindSim;
      case 'offline':
        return tr.atKindOffline;
      case 'online':
        return tr.atKindOnline;
      case 'low_battery':
        return tr.atKindLowBattery;
      case 'shutdown':
        return tr.atKindShutdown;
      case 'boot':
        return tr.atKindBoot;
      case 'failed_unlock':
        return tr.atKindFailedUnlock;
      case 'intruder_photo':
        return tr.atKindIntruder;
      case 'went_dark':
        return tr.atKindWentDark;
      case 'admin_off': // theftalerts
        return tr.taKindAdminOff;
      default:
        return kind;
    }
  }

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    return Scaffold(
      appBar: AppBar(title: Text(tr.atTimelineTitle)),
      body: RefreshIndicator(
        onRefresh: _load,
        child: _loading
            ? const SkeletonList(count: 5)
            : _failed
                ? ListView(padding: const EdgeInsets.all(Gap.lg), children: [
                    const SizedBox(height: Gap.xxl),
                    Text(honestFailText(tr, _failCause, otherwise: tr.mlpLoadFailed), textAlign: TextAlign.center),
                    const SizedBox(height: Gap.md),
                    Center(
                        child: DsButton(onPressed: _load, label: tr.retry)),
                  ])
                : _content(tr),
      ),
    );
  }

  Widget _content(AppLocalizations tr) {
    final events = (_data['events'] as List?) ?? const [];
    final dark = _data['went_dark_at'];
    return ListView(
      padding: const EdgeInsets.all(Gap.md),
      children: [
        if (dark != null)
          DsSurface(color: Brand.warning.withValues(alpha: 0.14), padding: EdgeInsets.zero, child: Padding(
              padding: const EdgeInsets.all(Gap.md),
              child: Row(children: [
                Icon(Icons.visibility_off_rounded,
                    color: Brand.warnInk(context)),
                const SizedBox(width: Gap.sm),
                Expanded(child: Text(tr.atWentDarkBanner(_fmt(dark)))),
              ]),
            )),
        if (dark != null) const SizedBox(height: Gap.md),
        if (events.isEmpty)
          Padding(
            padding: const EdgeInsets.all(Gap.lg),
            child: Text(tr.atNoEvents, textAlign: TextAlign.center),
          )
        else
          ...events.whereType<Map>().map((e) => _eventTile(tr, e)),
      ],
    );
  }

  Widget _eventTile(AppLocalizations tr, Map e) {
    final kind = '${e['kind'] ?? ''}';
    final when = _fmt(e['at']);
    final late = e['late'] == true;
    final hasPhoto = e['has_photo'] == true;
    final id = int.tryParse('${e['id']}');
    // antitheft2: honest delivery line (who was told, or why not)
    final data = (e['data'] as Map?) ?? const {};
    final rc = (e['recipients'] as num?)?.toInt();
    String? info;
    if (e['held'] == true) {
      info = tr.at2Held;
    } else if (data['suppressed'] != null) {
      info = tr.at2Suppressed;
    } else if (data['no_recipients'] == true || rc == 0) {
      info = tr.at2NoOneTold;
    } else if (rc != null && rc > 0) {
      info = tr.at2SentTo(rc);
    }
    return DsCard(padding: EdgeInsets.zero, child: Column(
        children: [
          ListTile(
            leading: Icon(_icon(kind)),
            title: Text(_label(tr, kind)),
            subtitle: Text([late ? tr.atLateAt(when) : when, if (info != null) info]
                .join('\n')),
          ),
          if (hasPhoto && id != null)
            Padding(
              padding: const EdgeInsets.fromLTRB(Gap.md, 0, Gap.md, Gap.md),
              child: _IntruderThumb(eventId: id),
            ),
        ],
      ));
  }
}

class _IntruderThumb extends StatefulWidget {
  final int eventId;
  const _IntruderThumb({required this.eventId});

  @override
  State<_IntruderThumb> createState() => _IntruderThumbState();
}

class _IntruderThumbState extends State<_IntruderThumb> {
  Uint8List? _bytes;
  bool _loading = true;
  bool _failed = false;
  Object? _failCause; // qa2: why it failed (5xx = our server, not the internet)

  @override
  void initState() {
    super.initState();
    _fetch();
  }

  Future<void> _fetch() async {
    try {
      final api = context.read<AppState>().api;
      final link = await api.enginePhotoLink(widget.eventId);
      final url = '${link['url'] ?? ''}';
      if (url.isEmpty) throw Exception('no url');
      final bytes = await api.getBytes(url);
      if (!mounted) return;
      setState(() {
        _bytes = Uint8List.fromList(bytes);
        _loading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _loading = false;
        _failed = true;
        _failCause = e;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    if (_loading) {
      return const SizedBox(
          height: 120,
          child: Center(child: CircularProgressIndicator(strokeWidth: 2)));
    }
    if (_failed || _bytes == null) {
      return SizedBox(
          height: 120, child: Center(child: Text(honestFailText(tr, _failCause, otherwise: tr.mlpPhotoFailed))));
    }
    return ClipRRect(
      borderRadius: BorderRadius.circular(Radii.sm),
      child: Image.memory(_bytes!, fit: BoxFit.cover, height: 180,
          width: double.infinity),
    );
  }
}
