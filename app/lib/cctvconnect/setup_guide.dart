// cctv-d (owner order 029, mockup 87): step-by-step "how to add your camera"
// guides for the four brands people in Bangladesh buy most — Imou, EZVIZ,
// Dahua (DoLynk / DMSS) and Hikvision. Plain brand names in text only: no
// vendor logo, no vendor screenshot, no trademark art (our own icons).
//
// HIDDEN until the owner says yes to mockup 87: the entry points in
// cctv_connect_screen.dart show only when [kCctvSetupGuides] is true
// (build flag CCTV_SETUP_GUIDES) or a test / the gallery passes
// `showGuides: true`.
import 'package:flutter/material.dart';

import '../l10n/app_localizations.dart';
import '../screens/watchman/watchman_source.dart' show wmDigits;
import '../screens/watchman/watchman_widgets.dart' show wmLang;
import '../theme.dart';

// owner yes on mockup 87 (inbox 037): on by default; --dart-define=CCTV_SETUP_GUIDES=false turns it off
const bool kCctvSetupGuides = bool.fromEnvironment('CCTV_SETUP_GUIDES', defaultValue: true);

/// The guides, in the order shown.
const kSetupGuideBrands = ['imou', 'ezviz', 'dahua', 'hikvision'];

/// Which guide belongs to a Brand-cloud provider id (cctv_connect ORDER).
String? setupGuideFor(String providerId) => switch (providerId) {
      'imou' => 'imou',
      'ezviz' => 'ezviz',
      'dolynk' || 'dolynk_arc' => 'dahua',
      'hikconnect' => 'hikvision',
      _ => null,
    };

String setupGuideBrandName(String brand) => switch (brand) {
      'imou' => 'Imou',
      'ezviz' => 'EZVIZ',
      'dahua' => 'Dahua',
      _ => 'Hikvision',
    };

class GuideStep {
  final IconData icon;
  final String text;
  final String? hint; // a short extra line under the step (muted)
  const GuideStep(this.icon, this.text, [this.hint]);
}

/// The steps of one brand's guide (pure: the tests read them).
List<GuideStep> setupGuideSteps(AppLocalizations t, String brand) {
  switch (brand) {
    case 'ezviz':
      return [
        GuideStep(Icons.power_rounded, t.csgPower),
        GuideStep(Icons.wifi_rounded, t.csgWifiApp('EZVIZ'), t.csgWifi24),
        GuideStep(Icons.lock_open_rounded, t.csgEzvizEncryption),
        GuideStep(Icons.delete_outline_rounded, t.csgRemoveApp('EZVIZ'), t.csgKeepsWifi),
        GuideStep(Icons.qr_code_2_rounded, t.csgTypeCode('EZVIZ', t.crfSkCodeEzviz), t.csgPasteLabel),
        GuideStep(Icons.check_circle_outline_rounded, t.csgConnect),
      ];
    case 'dahua':
      return [
        GuideStep(Icons.power_rounded, t.csgPower),
        GuideStep(Icons.wifi_rounded, t.csgWifiApp('DMSS'), t.csgDahuaPassword),
        GuideStep(Icons.share_rounded, t.csgDahuaShare, t.csgDahuaShareHint),
        GuideStep(Icons.delete_outline_rounded, t.csgDahuaRemove, t.csgKeepsWifi),
        GuideStep(Icons.qr_code_2_rounded, t.csgDahuaType),
        GuideStep(Icons.check_circle_outline_rounded, t.csgConnect),
      ];
    case 'hikvision':
      return [
        GuideStep(Icons.power_rounded, t.csgHikPower),
        GuideStep(Icons.password_rounded, t.csgHikActivate, t.csgHikActivateHint),
        GuideStep(Icons.router_rounded, t.csgHikSameWifi),
        GuideStep(Icons.wifi_find_rounded, t.csgHikFind),
        GuideStep(Icons.check_circle_outline_rounded, t.csgHikLogin),
      ];
    default:
      return [
        GuideStep(Icons.power_rounded, t.csgPower),
        GuideStep(Icons.wifi_rounded, t.csgWifiApp('Imou Life'), t.csgWifi24),
        GuideStep(Icons.delete_outline_rounded, t.csgRemoveApp('Imou Life'), t.csgKeepsWifi),
        GuideStep(Icons.qr_code_2_rounded, t.csgTypeCode('Imou', t.crfSkCodeImou), t.csgPasteLabel),
        GuideStep(Icons.check_circle_outline_rounded, t.csgConnect),
      ];
  }
}

/// "If it does not work" lines of one brand.
List<String> setupGuideTroubles(AppLocalizations t, String brand) => [
      if (brand != 'hikvision') t.csgTroubleBound,
      if (brand != 'hikvision') t.csgTroubleCode,
      if (brand == 'hikvision') t.csgTroubleHikFind,
      t.csgTroubleOffline,
    ];

/// The list of the four guides (entry: Brand cloud screen, "How to add").
class CctvSetupGuideListScreen extends StatelessWidget {
  final void Function(String brand)? onOpen;
  const CctvSetupGuideListScreen({super.key, this.onOpen});

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final th = Theme.of(context);
    return Scaffold(
      appBar: AppBar(title: Text(t.csgListTitle)),
      body: ListView(
        key: const Key('csgList'),
        padding: const EdgeInsets.all(Gap.lg),
        children: [
          Text(t.csgListIntro, style: th.textTheme.bodyMedium),
          const SizedBox(height: Gap.md),
          for (final b in kSetupGuideBrands)
            Card(
              margin: const EdgeInsets.only(bottom: Gap.sm),
              child: ListTile(
                key: ValueKey('csgBrand-$b'),
                minVerticalPadding: Gap.md,
                leading: const Icon(Icons.videocam_rounded),
                title: Text(setupGuideBrandName(b)),
                subtitle: Text(b == 'hikvision' ? t.csgSubWifi : t.csgSubCloud),
                trailing: const Icon(Icons.chevron_right_rounded),
                onTap: () => onOpen != null
                    ? onOpen!(b)
                    : Navigator.of(context).push(MaterialPageRoute(
                        builder: (_) => CctvSetupGuideScreen(brand: b))),
              ),
            ),
        ],
      ),
    );
  }
}

/// One brand's guide. [onStart] = "Start adding" (the caller opens the
/// brand's link sheet / Find on Wi-Fi); null = the button just closes.
class CctvSetupGuideScreen extends StatelessWidget {
  final String brand;
  final VoidCallback? onStart;
  const CctvSetupGuideScreen({super.key, required this.brand, this.onStart});

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final th = Theme.of(context);
    final cs = th.colorScheme;
    final lang = wmLang(context);
    final steps = setupGuideSteps(t, brand);
    final name = setupGuideBrandName(brand);
    return Scaffold(
      appBar: AppBar(title: Text(t.csgTitle(name))),
      body: SafeArea(
        top: false,
        child: ListView(
          key: Key('csgGuide-$brand'),
          padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.md, Gap.lg, Gap.xl),
          children: [
            Text(brand == 'hikvision' ? t.csgIntroHik : t.csgIntro, style: th.textTheme.bodyLarge),
            const SizedBox(height: Gap.sm),
            Wrap(spacing: Gap.xs, runSpacing: Gap.xs, children: [
              _need(context, Icons.videocam_outlined, t.csgNeedCamera),
              _need(context, Icons.sticky_note_2_outlined, t.csgNeedSticker),
              _need(context, Icons.wifi_password_rounded, t.csgNeedWifi),
            ]),
            const SizedBox(height: Gap.lg),
            for (var i = 0; i < steps.length; i++)
              Padding(
                padding: const EdgeInsets.only(bottom: Gap.md),
                child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  CircleAvatar(
                    radius: 16,
                    backgroundColor: cs.primary,
                    child: Text(wmDigits(lang, i + 1),
                        style: th.textTheme.labelLarge
                            ?.copyWith(color: cs.onPrimary, fontWeight: FontWeight.w700)),
                  ),
                  const SizedBox(width: Gap.sm),
                  Expanded(
                    child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                      Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
                        Expanded(
                            child: Text(steps[i].text,
                                key: Key('csgStep$i'), style: th.textTheme.bodyLarge)),
                        const SizedBox(width: Gap.xs),
                        ExcludeSemantics(
                            child: Icon(steps[i].icon, size: 22, color: cs.primary)),
                      ]),
                      if (steps[i].hint != null)
                        Padding(
                          padding: const EdgeInsets.only(top: 2),
                          child: Text(steps[i].hint!,
                              style: th.textTheme.bodySmall?.copyWith(color: cs.onSurfaceVariant)),
                        ),
                    ]),
                  ),
                ]),
              ),
            Container(
              key: const Key('csgTrouble'),
              padding: const EdgeInsets.all(Gap.md),
              decoration: BoxDecoration(
                color: cs.surfaceContainerHighest,
                borderRadius: BorderRadius.circular(12),
              ),
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text(t.csgTroubleTitle,
                    style: th.textTheme.titleSmall?.copyWith(fontWeight: FontWeight.w700)),
                for (final line in setupGuideTroubles(t, brand))
                  Padding(
                    padding: const EdgeInsets.only(top: Gap.xs),
                    child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
                      Padding(
                        padding: const EdgeInsets.only(top: 2),
                        child: Icon(Icons.help_outline_rounded, size: 18, color: cs.onSurfaceVariant),
                      ),
                      const SizedBox(width: Gap.xs),
                      Expanded(child: Text(line, style: th.textTheme.bodyMedium)),
                    ]),
                  ),
              ]),
            ),
            const SizedBox(height: Gap.lg),
            FilledButton.icon(
              key: const Key('csgStart'),
              style: FilledButton.styleFrom(minimumSize: const Size(48, 52)),
              icon: const Icon(Icons.add_circle_outline_rounded),
              label: Text(t.csgStart),
              onPressed: () {
                if (onStart != null) {
                  onStart!();
                } else {
                  Navigator.of(context).maybePop();
                }
              },
            ),
          ],
        ),
      ),
    );
  }

  Widget _need(BuildContext context, IconData icon, String label) {
    final cs = Theme.of(context).colorScheme;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: Gap.sm, vertical: 6),
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: cs.outlineVariant),
      ),
      child: Row(mainAxisSize: MainAxisSize.min, children: [
        Icon(icon, size: 16, color: cs.onSurfaceVariant),
        const SizedBox(width: 4),
        Flexible(child: Text(label, style: Theme.of(context).textTheme.bodySmall)),
      ]),
    );
  }
}
