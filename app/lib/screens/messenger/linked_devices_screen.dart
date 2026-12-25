import 'package:flutter/material.dart';
import '../../widgets/msgr_channel_common.dart' show MsgrEmptyState;
import '../../ds/ds.dart';
import '../../widgets/skeleton.dart' show SkeletonList;
import 'package:provider/provider.dart';

import '../../api.dart';
import '../../l10n/app_localizations.dart';
import '../../messenger_hub_api.dart';
import '../../state.dart';
import '../../theme.dart';
import 'package:assisto/widgets/app_sheet.dart';
import '../../services/error_kind.dart' show serverFailText; // qa2
import '../../widgets/notif_models.dart' show notifAgo; // circle-extras
import '../../widgets/money_digits.dart' show moneyDigitsFor;
import 'link_phone_sheet.dart'; // circle-extras

/// MY CIRCLE HUB ⋮ → Linked devices (SPEC §2).
///
/// circle-extras (row 50): "Link a phone" shows a real QR + 8-character code
/// for a SECOND PHONE (its sign-in page → "Link to my main phone"); the list
/// shows each linked phone with its last use; "Log out" signs that phone out
/// at once (server revokes its session). Chats stay end-to-end encrypted:
/// the key ring is sealed to the new phone on this phone.
///
/// Degrades to honest loading / empty / error states while the backend agent
/// finishes the endpoints — no dead taps.
class LinkedDevicesScreen extends StatefulWidget {
  const LinkedDevicesScreen({super.key});

  @override
  State<LinkedDevicesScreen> createState() => _LinkedDevicesScreenState();
}

class _LinkedDevicesScreenState extends State<LinkedDevicesScreen> {
  bool _loading = true;
  bool _failed = false;
  Object? _failCause; // qa2: why it failed (5xx = our server, not the internet)
  List<Map<String, dynamic>> _devices = [];

  @override
  void initState() {
    super.initState();
    _load();
  }

  ApiClient get _api => context.read<AppState>().api;
  AppLocalizations get _t => AppLocalizations.of(context);

  Future<void> _load({bool silent = false}) async {
    if (!silent) {
      setState(() {
        _loading = true;
        _failed = false;
      });
    }
    try {
      _devices = (await _api.hubLinkedDevices())
          .where((d) => d['revoked'] != true)
          .toList();
      _failed = false;
    } catch (e) {
      _devices = [];
      _failed = true;
      _failCause = e;
    }
    if (mounted) setState(() => _loading = false);
  }

  /// circle-extras: the real QR + 8-character code, live status, confirm
  /// with the SAME 6 digits as the new phone, then the key ring is sealed
  /// on this phone to the new phone's one-time key (lib/crypto/device_link).
  Future<void> _startLink() async {
    final linked = await showAppSheet<String>(
      context: context,
      showDragHandle: true,
      isScrollControlled: true,
      builder: (_) => LinkPhoneSheet(api: _api),
    );
    if (!mounted) return;
    if (linked != null) _snack(_t.dlkLinkedOk(linked));
    final before = _devices.length;
    await _load();
    // e2e-48-50: the server registers the new phone when IT picks up the
    // keys (a few seconds after "Link this phone"). Before, the list said
    // "No linked devices" right after a successful link. Re-check briefly.
    for (var i = 0; linked != null && i < 10 && mounted && _devices.length <= before; i++) {
      await Future<void>.delayed(const Duration(seconds: 2));
      if (!mounted) return;
      await _load(silent: true);
    }
  }

  Future<void> _logout(Map<String, dynamic> d) async {
    final t = _t;
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        scrollable: true, // insets: 200% text / keyboard
        title: Text(t.msgrLinkedLogoutTitle),
        content: Text(t.dlkUnlinkBody),
        actions: [
          TextButton(
              onPressed: () => Navigator.pop(ctx, false),
              child: Text(MaterialLocalizations.of(ctx).cancelButtonLabel)),
          FilledButton(
            style: FilledButton.styleFrom(
                backgroundColor: Theme.of(ctx).colorScheme.error),
            onPressed: () => Navigator.pop(ctx, true),
            child: Text(t.msgrLinkedLogout),
          ),
        ],
      ),
    );
    if (ok != true || !mounted) return;
    final id = '${d['id'] ?? d['device_id'] ?? ''}';
    setState(() => _devices.removeWhere(
        (x) => '${x['id'] ?? x['device_id'] ?? ''}' == id));
    try {
      await _api.hubRevokeDevice(id);
    } catch (_) {
      // Revert on failure so we never silently lie about the state.
      if (mounted) _load();
    }
  }

  void _snack(String m) =>
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(m)));

  @override
  Widget build(BuildContext context) {
    final t = _t;
    return Scaffold(
      appBar: AppBar(title: Text(t.msgrLinkedTitle)),
      body: _loading
          ? const SkeletonList(count: 4)
          : Column(children: [
              // linking a device = the main action, as the soft DS hero
              Padding(
                padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.md, Gap.lg, Gap.sm),
                child: DsHeroCard(
                padding: const EdgeInsets.symmetric(vertical: Gap.sm),
                child: ListTile(
                  key: const Key('dlk-start'),
                  leading: DsAvatar(child: Icon(Icons.qr_code_2_rounded,
                      color: Theme.of(context).colorScheme.ds.primaryInk)),
                  title: Text(t.msgrLinkDevice,
                      style: AType.titleMedium.copyWith(fontWeight: FontWeight.w700)),
                  subtitle: Text(t.dlkHeroSub),
                  trailing: const Icon(Icons.chevron_right_rounded),
                  onTap: _startLink,
                ),
              )),
              Expanded(
                child: _failed
                    ? _error()
                    : _devices.isEmpty
                        ? _empty()
                        : RefreshIndicator(
                            onRefresh: _load,
                            // design-1-batch-e: a counted header, the linked
                            // phones as one DS group, then the encryption
                            // promise under the list (it was only in the sheet)
                            child: ListView(children: [
                              Padding(
                                padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.sm, Gap.lg, 0),
                                child: DsSectionHeader(t.dlkListHeader(
                                    moneyDigitsFor(context, '${_devices.length}'))),
                              ),
                              DsGroup(children: [for (final d in _devices) _row(d)]),
                              _promise(),
                            ]),
                          ),
              ),
            ]),
    );
  }

  Widget _row(Map<String, dynamic> d) {
    final t = _t;
    final ds = Theme.of(context).colorScheme.ds;
    final tx = Theme.of(context).textTheme;
    final name = '${d['name'] ?? ''}'.trim();
    final plat = '${d['platform_label'] ?? d['platform'] ?? ''}';
    // circle-extras: "5 min ago" with Bangla digits (was a raw ISO string)
    final lastIso = '${d['last_active'] ?? ''}';
    final last = notifAgo(context, lastIso.isEmpty ? '${d['linked_at'] ?? ''}' : lastIso);
    final linkedAgo = notifAgo(context, '${d['linked_at'] ?? ''}');
    final current = d['current'] == true;
    // design-1-batch-e: "active now" (green dot) when used in the last 15 min
    final lastDt = DateTime.tryParse(lastIso)?.toLocal();
    final activeNow = lastDt != null &&
        DateTime.now().difference(lastDt) < const Duration(minutes: 15);
    final id = d['device_id'] ?? d['id'];
    return Padding(
      key: ValueKey('dlk-row-$id'),
      padding: const EdgeInsets.symmetric(horizontal: Gap.lg, vertical: Gap.md),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
          DsAvatar(size: 44, child: Icon(_deviceIcon(d), size: 22, color: ds.primaryInk)),
          const SizedBox(width: Gap.md),
          Expanded(
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text(name.isEmpty ? (plat.isEmpty ? t.dlkUnnamedPhone : plat) : name,
                  style: tx.titleMedium?.copyWith(color: ds.text, fontWeight: FontWeight.w700)),
              if (current)
                Text(t.dlkThisPhone, style: tx.bodyMedium?.copyWith(color: ds.primaryInk)),
              const SizedBox(height: Gap.xxs),
              Text(
                [
                  if (name.isNotEmpty && plat.isNotEmpty) plat,
                  if (linkedAgo.isNotEmpty) t.dlkLinkedAgo(linkedAgo),
                ].join(' · '),
                style: tx.bodyMedium?.copyWith(color: ds.muted),
              ),
              const SizedBox(height: Gap.xxs),
              Row(children: [
                if (activeNow) ...[
                  DsStatusDot(color: ds.success, size: 8, pulse: false),
                  const SizedBox(width: Gap.xs + Gap.xxs),
                ],
                Flexible(
                  child: Text(
                    activeNow
                        ? t.dlkActiveNow
                        : (last.isEmpty ? '' : '${t.msgrLinkedLastActive}: $last'),
                    style: tx.bodyMedium?.copyWith(
                        color: activeNow ? ds.successInk : ds.muted,
                        fontWeight: activeNow ? FontWeight.w600 : null),
                  ),
                ),
              ]),
            ]),
          ),
        ]),
        if (!current)
          Padding(
            padding: const EdgeInsets.only(left: 44 + Gap.md, top: Gap.xs),
            // the sign-out is a red action with its own icon (it was a
            // blue text link, the colour of "open")
            child: TextButton.icon(
              key: ValueKey('dlk-unlink-$id'),
              style: TextButton.styleFrom(
                foregroundColor: ds.dangerInk,
                padding: const EdgeInsets.symmetric(horizontal: Gap.sm),
                minimumSize: const Size(kMinTap, kMinTap),
              ),
              onPressed: () => _logout(d),
              icon: const Icon(Icons.logout_rounded, size: 18),
              label: Text(t.msgrLinkedLogout),
            ),
          ),
      ]),
    );
  }

  /// Tablet / computer / web / phone icon from the name + platform.
  IconData _deviceIcon(Map<String, dynamic> d) {
    final s = '${d['name'] ?? ''} ${d['platform'] ?? ''} ${d['kind'] ?? ''}'.toLowerCase();
    if (s.contains('tab') || s.contains('ipad')) return Icons.tablet_android_rounded;
    if (s.contains('web') || s.contains('browser')) return Icons.language_rounded;
    if (s.contains('windows') || s.contains('mac') || s.contains('desktop') ||
        s.contains('linux')) {
      return Icons.computer_rounded;
    }
    return Icons.smartphone_rounded;
  }

  /// The encryption promise, always visible under the list.
  Widget _promise() {
    final ds = Theme.of(context).colorScheme.ds;
    return Padding(
      padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.md, Gap.lg, Gap.xl),
      child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Icon(Icons.lock_outline_rounded, size: 18, color: ds.successInk),
        const SizedBox(width: Gap.sm),
        Expanded(
          child: Text(_t.dlkHonest,
              style: Theme.of(context).textTheme.bodyMedium?.copyWith(color: ds.muted)),
        ),
      ]),
    );
  }

  // design-1-batch-e: the empty state explains HOW (3 numbered steps) —
  // the "Link a phone" action is the hero card above (it was there twice).
  Widget _empty() {
    final t = _t;
    final ds = Theme.of(context).colorScheme.ds;
    final tx = Theme.of(context).textTheme;
    Widget step(int n, String s) => Padding(
          padding: const EdgeInsets.only(bottom: Gap.md),
          child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
            DsStepNumber(n),
            const SizedBox(width: Gap.md),
            Expanded(child: Text(s, style: tx.bodyLarge?.copyWith(color: ds.text))),
          ]),
        );
    return ListView(padding: const EdgeInsets.all(Gap.lg), children: [
      MsgrEmptyState(
        icon: Icons.devices_rounded,
        title: t.msgrLinkedEmptyTitle,
        body: t.dlkEmptyBody,
      ),
      const SizedBox(height: Gap.lg),
      DsCard(
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text(t.dlkHowTitle,
              style: tx.titleMedium?.copyWith(color: ds.text, fontWeight: FontWeight.w700)),
          const SizedBox(height: Gap.md),
          step(1, t.dlkHow1),
          step(2, t.dlkHow2),
          step(3, t.dlkHow3),
        ]),
      ),
      _promise(),
    ]);
  }

  Widget _error() {
    final t = _t;
    return ListView(padding: const EdgeInsets.all(Gap.lg), children: [
      const SizedBox(height: Gap.xl),
      MsgrEmptyState(
        icon: Icons.cloud_off_rounded,
        title: t.msgrHubLoadFailed,
        body: serverFailText(t, _failCause) ?? '',
        action: DsButton(onPressed: _load, icon: Icons.refresh_rounded, label: t.msgrRetry),
      ),
    ]);
  }

}
