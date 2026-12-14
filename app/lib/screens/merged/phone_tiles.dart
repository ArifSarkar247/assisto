import 'package:flutter/material.dart';

import '../../l10n/app_localizations.dart';
import '../../services/antitheft_service.dart';
import '../../theme.dart';
import '../always_on_protection_screen.dart';
import '../lost_stolen_screen.dart';
import '../my_lost_phone_screen.dart';
import '../phone_safety_screen.dart';
import '../security_screen.dart';
import '../sell_my_phone_screen.dart';
import '../used_phone_check_screen.dart';
import 'service_sections_screen.dart';

/// svcclean — LOST PHONE (one tile): "My lost phone" (act now) first, then
/// "Lost or Stolen Pro" (protect before). Old routes `my_lost_phone` and
/// `lost_stolen` open this and then that section (see [ServiceSectionsScreen]).
class LostPhoneTileScreen extends StatelessWidget {
  final String? open;
  const LostPhoneTileScreen({super.key, this.open});

  /// The canonical route of this tile (ChatNav key kept from before).
  static const route = 'lost_stolen';

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    return ServiceSectionsScreen(
      title: t.svcLostPhone,
      intro: t.svcLostIntro,
      open: open,
      // design-1214: is this phone protected right now? (native truth)
      header: AntiTheftService.supported ? const _ProtectionStatus() : null,
      sections: [
        ServiceSection(
            id: 'my_lost_phone',
            urgent: true,
            icon: Icons.travel_explore_rounded,
            title: t.svcLostNowTitle,
            subtitle: t.svcLostNowSub,
            builder: (_) => const MyLostPhoneScreen()),
        ServiceSection(
            id: 'lost_stolen',
            icon: Icons.phonelink_lock_rounded,
            title: t.svcLostProtTitle,
            subtitle: t.svcLostProtSub,
            builder: (_) => const LostStolenScreen()),
      ],
    );
  }
}

/// design-1214: one honest status line at the top of the Lost phone tile —
/// "Always-on protection: on" (green) or "off" with ONE button to turn it on
/// (opens the real Always-on protection screen; re-checks on return).
class _ProtectionStatus extends StatefulWidget {
  const _ProtectionStatus();

  @override
  State<_ProtectionStatus> createState() => _ProtectionStatusState();
}

class _ProtectionStatusState extends State<_ProtectionStatus> {
  bool? _on; // null = still checking

  @override
  void initState() {
    super.initState();
    _check();
  }

  Future<void> _check() async {
    final r = await AntiTheftService.isRunning();
    if (mounted) setState(() => _on = r);
  }

  Future<void> _open() async {
    await Navigator.of(context).push(MaterialPageRoute(
        builder: (_) => const AlwaysOnProtectionScreen(),
        settings: const RouteSettings(name: 'always_on_protection')));
    await _check();
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final ds = DsTokens.of(context);
    final on = _on;
    if (on == null) return const SizedBox(height: 4);
    final fg = on ? ds.successInk : ds.primaryInk;
    return Semantics(
      container: true,
      child: Container(
        key: ValueKey(on ? 'svc-lost-status-on' : 'svc-lost-status-off'),
        padding: const EdgeInsets.all(Gap.md),
        decoration: BoxDecoration(
          color: on ? ds.successBg : ds.primarySoft,
          borderRadius: BorderRadius.circular(16),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Icon(on ? Icons.verified_user_rounded : Icons.gpp_maybe_rounded,
                    color: fg, size: 28),
                const SizedBox(width: Gap.sm),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(on ? t.svcLostStatusOn : t.svcLostStatusOff,
                          style: Theme.of(context).textTheme.titleMedium?.copyWith(
                              color: fg, fontWeight: FontWeight.w700)),
                      const SizedBox(height: 2),
                      Text(on ? t.svcLostStatusOnBody : t.svcLostStatusOffBody,
                          style: Theme.of(context)
                              .textTheme
                              .bodyMedium
                              ?.copyWith(color: ds.text)),
                    ],
                  ),
                ),
              ],
            ),
            const SizedBox(height: Gap.sm),
            Align(
              alignment: AlignmentDirectional.centerEnd,
              child: on
                  ? TextButton(
                      key: const ValueKey('svc-lost-status-manage'),
                      style: TextButton.styleFrom(minimumSize: const Size(48, 48)),
                      onPressed: _open,
                      child: Text(t.svcLostStatusManage),
                    )
                  : FilledButton.icon(
                      key: const ValueKey('svc-lost-status-turn-on'),
                      style: FilledButton.styleFrom(minimumSize: const Size(48, 48)),
                      icon: const Icon(Icons.shield_rounded),
                      onPressed: _open,
                      label: Text(t.svcLostStatusTurnOn),
                    ),
            ),
          ],
        ),
      ),
    );
  }
}

/// svcclean — PHONE SAFETY (one tile): Safety check-up, Ownership
/// protection, Sell my phone safely, Used phone check as sections. Old routes
/// `phone_safety`, `security`, `sell_phone`, `used_phone_check` land here.
class PhoneSafetyTileScreen extends StatelessWidget {
  final String? open;
  const PhoneSafetyTileScreen({super.key, this.open});

  static const route = 'phone_safety';

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    return ServiceSectionsScreen(
      title: t.svcPhoneSafety,
      intro: t.svcSafetyIntro,
      open: open,
      sections: [
        ServiceSection(
            id: 'phone_safety',
            icon: Icons.security_rounded,
            title: t.phoneSafetyTitle,
            subtitle: t.svcSafetyCheckSub,
            builder: (_) => const PhoneSafetyScreen()),
        ServiceSection(
            id: 'security',
            icon: Icons.shield_rounded,
            title: t.securityTitle,
            subtitle: t.svcSafetyOwnSub,
            builder: (_) => const SecurityScreen()),
        ServiceSection(
            id: 'sell_phone',
            icon: Icons.sell_rounded,
            title: t.upSellTitle,
            subtitle: t.svcSafetySellSub,
            builder: (_) => const SellMyPhoneScreen()),
        ServiceSection(
            id: 'used_phone_check',
            icon: Icons.phonelink_setup_rounded,
            title: t.upCheckTitle,
            subtitle: t.svcSafetyUsedSub,
            builder: (_) => const UsedPhoneCheckScreen()),
      ],
    );
  }
}
