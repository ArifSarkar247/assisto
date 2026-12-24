import 'dart:io' show Platform;

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../l10n/app_localizations.dart';
import '../notifications.dart';
import '../screens/battery_guidance_screen.dart';
import '../state.dart';
import '../ds/ds.dart';
import '../theme.dart';
import 'push_api.dart';
import 'push_notifier.dart';
import 'push_service.dart';
import '../widgets/notif_models.dart' show notifLocalizeDigits;

/// Settings → Notifications & calls. States the push situation HONESTLY:
/// whether this build has Firebase, whether the server has push keys, whether
/// Android lets us post notifications, and (Android 14+) how to allow
/// full-screen incoming calls.
class PushSettingsScreen extends StatefulWidget {
  const PushSettingsScreen({super.key, this.probe = true});

  /// false in widget tests/gallery: skip platform + network probes.
  final bool probe;

  @override
  State<PushSettingsScreen> createState() => _PushSettingsScreenState();
}

class _PushSettingsScreenState extends State<PushSettingsScreen> {
  bool? _permOn;
  bool? _serverOn;

  @override
  void initState() {
    super.initState();
    if (widget.probe) _load();
  }

  Future<void> _load() async {
    final perm = await Notifications.isEnabled();
    bool? server;
    try {
      final r = await context.read<AppState>().api.pushStatus();
      server = r['available'] == true;
    } catch (_) {
      server = null;
    }
    if (!mounted) return;
    setState(() {
      _permOn = perm;
      _serverOn = server;
    });
  }

  Future<void> _allow() async {
    final ok = await Notifications.requestPermission();
    if (!ok) await Notifications.openSettings();
    if (mounted) await _load();
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    return Scaffold(
      appBar: AppBar(title: Text(t.pushSetTitle)),
      body: ValueListenableBuilder<bool>(
        valueListenable: PushService.instance.available,
        builder: (context, buildOn, _) {
          final String deliveryBody;
          final bool deliveryOk;
          if (!buildOn) {
            deliveryBody = t.pushSetDeliveryOffBuild;
            deliveryOk = false;
          } else if (_serverOn == false) {
            deliveryBody = t.pushSetDeliveryOffServer;
            deliveryOk = false;
          } else {
            deliveryBody = t.pushSetDeliveryOn;
            deliveryOk = true;
          }
          final ds = DsTokens.of(context);
          final permOff = _permOn == false;
          // design-1-6-55 (row 6): one answer first — "are my notifications
          // working?" — then the two checks with an On/Off chip each, then
          // the optional set-up (calls, battery, what you get) under its own
          // heading. Every card and button of before is still here.
          final issues = (deliveryOk ? 0 : 1) + (permOff ? 1 : 0);
          final perm = _Card(
                icon: permOff
                    ? Icons.notifications_off_rounded
                    : Icons.check_circle_outline_rounded,
                tint: permOff ? ds.dangerInk : ds.successInk,
                title: t.pushSetPermTitle,
                body: permOff ? t.pushSetPermOff : t.pushSetPermOn,
                status: permOff ? t.pushSetStatusOff : t.pushSetStatusOn,
                action: permOff
                    ? DsButton(onPressed: _allow, label: t.pushSetAllow)
                    : null,
              );
          final delivery = _Card(
                icon: deliveryOk
                    ? Icons.notifications_active_rounded
                    : Icons.notifications_paused_rounded,
                tint: deliveryOk ? ds.successInk : Brand.warnInk(context),
                title: t.pushSetDeliveryTitle,
                body: deliveryBody,
                status: deliveryOk ? t.pushSetStatusOn : t.pushSetStatusOnOpen,
              );
          return ListView(
            padding: const EdgeInsets.all(Gap.lg),
            children: [
              _Summary(issues: issues),
              const SizedBox(height: Gap.lg),
              DsSectionHeader(t.pushSetSectionStatus),
              // designv2 page rule: a blocked permission is the urgent thing — first
              if (permOff) ...[perm, const SizedBox(height: Gap.md)],
              delivery,
              const SizedBox(height: Gap.md),
              if (!permOff) ...[perm, const SizedBox(height: Gap.md)],
              const SizedBox(height: Gap.sm),
              DsSectionHeader(t.pushSetSectionMore),
              _Card(
                icon: Icons.ring_volume_rounded,
                tint: ds.primaryInk,
                title: t.pushSetFsiTitle,
                body: t.pushSetFsiBody,
                action: DsButton.secondary(
                  onPressed: () async {
                    if (!widget.probe) return;
                    if (Platform.isAndroid) {
                      await PushNotifier.requestFullScreenIntent();
                    }
                  },
                  icon: Icons.open_in_new_rounded,
                  label: t.pushSetFsiOpen,
                ),
              ),
              const SizedBox(height: Gap.md),
              _Card(
                icon: Icons.battery_alert_rounded,
                tint: Brand.warnInk(context),
                title: t.pushSetBatteryTitle,
                body: t.pushSetBatteryBody,
                action: DsButton.secondary(
                  onPressed: () => Navigator.push(
                      context,
                      MaterialPageRoute(
                          builder: (_) => const BatteryGuidanceScreen())),
                  icon: Icons.battery_charging_full_rounded,
                  label: t.pushSetBatteryOpen,
                ),
              ),
              const SizedBox(height: Gap.md),
              _Card(
                icon: Icons.tune_rounded,
                tint: ds.primaryInk,
                title: t.pushSetChannelsTitle,
                body: t.pushSetChannelsBody,
                action: DsButton.secondary(
                  onPressed: () =>
                      widget.probe ? Notifications.openSettings() : null,
                  icon: Icons.settings_rounded,
                  label: t.pushSetOpenSystem,
                ),
              ),
            ],
          );
        },
      ),
    );
  }
}

/// design-1-6-55: the one-line answer at the top of the page.
class _Summary extends StatelessWidget {
  const _Summary({required this.issues});
  final int issues;

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final ds = DsTokens.of(context);
    final tx = Theme.of(context).textTheme;
    final ok = issues == 0;
    final ink = ok ? ds.successInk : Brand.warnInk(context);
    return Semantics(
      container: true,
      liveRegion: true,
      child: Container(
        key: const ValueKey('push_set_summary'),
        padding: const EdgeInsets.all(Gap.lg),
        decoration: BoxDecoration(
          color: ok
              ? ink.withValues(alpha: ds.isDark ? 0.16 : 0.10)
              : Brand.warning.withValues(alpha: ds.isDark ? 0.14 : 0.16),
          borderRadius: BorderRadius.circular(DsRadius.card),
          border: Border.all(color: ink.withValues(alpha: 0.45)),
        ),
        child: Row(children: [
          Icon(ok ? Icons.verified_rounded : Icons.info_rounded, color: ink, size: 36),
          const SizedBox(width: Gap.md),
          Expanded(
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text(
                ok
                    ? t.pushSetSummaryOk
                    : t.pushSetSummaryIssues(notifLocalizeDigits(context, '$issues')),
                style: tx.titleMedium?.copyWith(fontWeight: FontWeight.w800, color: ds.text),
              ),
              const SizedBox(height: 2),
              Text(
                ok ? t.pushSetSummaryOkBody : t.pushSetSummaryIssuesBody,
                style: tx.bodyMedium?.copyWith(color: ds.muted, height: 1.4),
              ),
            ]),
          ),
        ]),
      ),
    );
  }
}

class _Card extends StatelessWidget {
  const _Card({
    required this.icon,
    required this.tint,
    required this.title,
    required this.body,
    this.action,
    this.status,
  });

  /// design-1-6-55: a short On / Off chip next to the title (null = none).
  final String? status;

  final IconData icon;
  final Color tint;
  final String title;
  final String body;
  final Widget? action;

  @override
  Widget build(BuildContext context) {
    final ds = DsTokens.of(context);
    return DsCard(
      child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Container(
          width: 44,
          height: 44,
          decoration: BoxDecoration(
            color: tint.withValues(alpha: ds.isDark ? 0.22 : 0.12),
            borderRadius: BorderRadius.circular(DsRadius.card),
          ),
          child: Icon(icon, color: tint, size: 24),
        ),
        const SizedBox(width: Gap.md),
        Expanded(
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Expanded(
                child: Text(title,
                    style: Theme.of(context)
                        .textTheme
                        .titleMedium
                        ?.copyWith(fontWeight: FontWeight.w700, color: ds.text)),
              ),
              if (status != null) ...[
                const SizedBox(width: Gap.sm),
                Container(
                  margin: const EdgeInsets.only(top: 2),
                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 2),
                  decoration: BoxDecoration(
                    color: tint.withValues(alpha: ds.isDark ? 0.24 : 0.12),
                    borderRadius: BorderRadius.circular(DsRadius.chip),
                  ),
                  child: Text(status!,
                      style: Theme.of(context).textTheme.labelMedium?.copyWith(
                          fontWeight: FontWeight.w700, color: tint)),
                ),
              ],
            ]),
            const SizedBox(height: Gap.xs),
            Text(body,
                style: Theme.of(context).textTheme.bodyMedium?.copyWith(color: ds.muted, height: 1.4)),
            if (action != null) ...[
              const SizedBox(height: Gap.md),
              Align(alignment: AlignmentDirectional.centerStart, child: action!),
            ],
          ]),
        ),
      ]),
    );
  }
}
