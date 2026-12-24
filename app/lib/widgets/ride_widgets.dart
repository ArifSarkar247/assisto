import 'package:flutter/material.dart';
import '../theme.dart';
import '../ds/ds.dart';
import '../l10n/app_localizations.dart';
import 'ride_deeplink.dart';
import 'ride_store.dart';

/// Ride & food ADVANCED — reusable presentation widgets (SPEC v2.1 §21).
/// All copy comes from [AppLocalizations] (bilingual, zero Bangla in .dart).

/// Honest banner: we only open the provider's app; no booking, no payment.
class RideHonestNote extends StatelessWidget {
  const RideHonestNote({super.key});
  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final ds = DsTokens.of(context);
    // design-1-batch-d: DS soft panel + body text (was 12.5 px on a 7 % tint)
    return Container(
      padding: const EdgeInsets.all(Gap.md),
      decoration: BoxDecoration(
        color: ds.primarySoft,
        borderRadius: BorderRadius.circular(DsRadius.card),
      ),
      child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Icon(Icons.open_in_new_rounded, size: 18, color: ds.primaryInk),
        const SizedBox(width: Gap.sm),
        Expanded(
          child: Text(
            t.rideFoodDeepLinkNote,
            style: Theme.of(context).textTheme.bodyMedium?.copyWith(color: ds.text),
          ),
        ),
      ]),
    );
  }
}

/// Approximate-fare note. We NEVER compute or invent a number — this only tells
/// the user the real estimate appears inside the provider's own app.
class RideFareNote extends StatelessWidget {
  const RideFareNote({super.key});
  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final ds = DsTokens.of(context);
    return Padding(
      padding: const EdgeInsets.only(top: Gap.xs, bottom: Gap.sm),
      child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Icon(Icons.info_outline_rounded, size: 16, color: ds.muted),
        const SizedBox(width: Gap.xs),
        Expanded(
          child: Text(
            t.rideFoodFareApprox,
            style: Theme.of(context).textTheme.bodySmall?.copyWith(color: ds.muted),
          ),
        ),
      ]),
    );
  }
}

/// A section header row.
class RideSectionHeader extends StatelessWidget {
  final IconData icon;
  final String label;
  final Widget? trailing;
  const RideSectionHeader(
      {super.key, required this.icon, required this.label, this.trailing});
  @override
  Widget build(BuildContext context) {
    final ds = DsTokens.of(context);
    // design-1-batch-d: a round tinted icon + a real title (was a 15 px label)
    return Padding(
      padding: const EdgeInsets.only(bottom: Gap.sm),
      child: Row(children: [
        Container(
          width: 36,
          height: 36,
          decoration: BoxDecoration(color: ds.primarySoft, shape: BoxShape.circle),
          child: Icon(icon, size: 20, color: ds.primaryInk),
        ),
        const SizedBox(width: Gap.sm),
        Expanded(
          child: Text(label,
              style: Theme.of(context)
                  .textTheme
                  .titleMedium
                  ?.copyWith(fontWeight: FontWeight.w700, color: ds.text)),
        ),
        if (trailing != null) trailing!,
      ]),
    );
  }
}

/// A provider row that knows (best-effort) whether its app is installed, and
/// deep-links out with the trip/search prefilled. Shows an honest install chip.
class RideProviderTile extends StatelessWidget {
  final RideProvider provider;
  final InstallState install;
  final VoidCallback onOpen;
  const RideProviderTile({
    super.key,
    required this.provider,
    required this.install,
    required this.onOpen,
  });

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);

    String sub;
    switch (install) {
      case InstallState.installed:
        sub = t.rideFoodInstalled;
        break;
      case InstallState.notInstalled:
        sub = t.rideFoodNotInstalled;
        break;
      case InstallState.unknown:
        sub = t.rideFoodOpenInApp;
        break;
    }

    final ds = DsTokens.of(context);
    final tt = Theme.of(context).textTheme;
    final installed = install == InstallState.installed;
    // design-1-batch-d: the install state is a small coloured pill under the
    // name (green when the app is on the phone) and the Open button keeps
    // its own line at large text, so the name is never squeezed.
    final big = MediaQuery.textScalerOf(context).scale(10) > 14;
    final open = FilledButton.tonalIcon(
      style: FilledButton.styleFrom(minimumSize: const Size(48, 48)),
      icon: const Icon(Icons.open_in_new_rounded, size: 18),
      label: Text(t.rideFoodOpen),
      onPressed: onOpen,
    );
    final pill = Container(
      margin: const EdgeInsets.only(top: Gap.xxs),
      padding: const EdgeInsets.symmetric(horizontal: Gap.sm, vertical: Gap.xxs),
      decoration: BoxDecoration(
        color: installed ? ds.successBg : ds.cardAlt,
        borderRadius: BorderRadius.circular(DsRadius.chip),
      ),
      child: Row(mainAxisSize: MainAxisSize.min, children: [
        if (installed) ...[
          Icon(Icons.check_circle_rounded, size: 14, color: ds.successInk),
          const SizedBox(width: Gap.xs),
        ],
        Flexible(
          child: Text(sub,
              style: tt.labelMedium?.copyWith(color: installed ? ds.successInk : ds.muted)),
        ),
      ]),
    );
    final head = Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
      CircleAvatar(
        backgroundColor: ds.primarySoft,
        child: Icon(provider.icon, color: ds.primaryInk),
      ),
      const SizedBox(width: Gap.md),
      Expanded(
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text(provider.name, style: tt.titleSmall?.copyWith(fontWeight: FontWeight.w700, color: ds.text)),
          pill,
        ]),
      ),
      if (!big) ...[const SizedBox(width: Gap.sm), open],
    ]);
    return Card(
      margin: const EdgeInsets.only(bottom: Gap.sm),
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: onOpen,
        child: Padding(
          padding: const EdgeInsets.all(Gap.md),
          child: big
              ? Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
                  head,
                  const SizedBox(height: Gap.sm),
                  open,
                ])
              : head,
        ),
      ),
    );
  }
}

/// A saved-place chip (home/work/other) that prefills the destination field.
class RidePlaceChip extends StatelessWidget {
  final SavedPlace place;
  final VoidCallback onUse;
  final VoidCallback? onRemove;
  const RidePlaceChip(
      {super.key, required this.place, required this.onUse, this.onRemove});

  IconData get _icon {
    switch (place.kind) {
      case SavedPlace.home:
        return Icons.home_rounded;
      case SavedPlace.work:
        return Icons.work_outline_rounded;
      default:
        return Icons.place_rounded;
    }
  }

  @override
  Widget build(BuildContext context) {
    return InputChip(
      avatar: Icon(_icon, size: 18),
      label: Text(place.label),
      onPressed: onUse,
      onDeleted: onRemove,
      tooltip: place.address,
    );
  }
}

/// A recent-trip / saved-craving quick chip (string reuse).
class RideQuickChip extends StatelessWidget {
  final String label;
  final IconData icon;
  final VoidCallback onUse;
  final VoidCallback? onRemove;
  const RideQuickChip({
    super.key,
    required this.label,
    required this.icon,
    required this.onUse,
    this.onRemove,
  });
  @override
  Widget build(BuildContext context) {
    return InputChip(
      avatar: Icon(icon, size: 18),
      label: Text(label),
      onPressed: onUse,
      onDeleted: onRemove,
    );
  }
}

/// Loading skeleton for the provider list (state #2 of §21).
class RideLoading extends StatelessWidget {
  const RideLoading({super.key});
  @override
  Widget build(BuildContext context) {
    Widget bar() => const Padding(
          padding: EdgeInsets.only(bottom: Gap.sm),
          child: DsSkeleton(height: 56, radius: DsRadius.card),
        );
    return Column(children: [bar(), bar()]);
  }
}

/// Empty-state (no saved places / trips / cravings yet).
class RideEmpty extends StatelessWidget {
  final IconData icon;
  final String message;
  const RideEmpty({super.key, required this.icon, required this.message});
  @override
  Widget build(BuildContext context) {
    final ds = DsTokens.of(context);
    // design-1-batch-d: a dashed-feel soft row instead of loose grey text
    return Container(
      margin: const EdgeInsets.symmetric(vertical: Gap.xs),
      padding: const EdgeInsets.symmetric(horizontal: Gap.md, vertical: Gap.sm),
      decoration: BoxDecoration(
        color: ds.cardAlt,
        border: Border.all(color: ds.border),
        borderRadius: BorderRadius.circular(DsRadius.card),
      ),
      child: Row(children: [
        Icon(icon, size: 18, color: ds.muted),
        const SizedBox(width: Gap.sm),
        Expanded(
          child: Text(message,
              style: Theme.of(context).textTheme.bodyMedium?.copyWith(color: ds.muted)),
        ),
      ]),
    );
  }
}

/// Error-state (e.g. the open could not be handed off to any app/browser).
class RideError extends StatelessWidget {
  final String message;
  final VoidCallback? onRetry;
  const RideError({super.key, required this.message, this.onRetry});
  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final ds = DsTokens.of(context);
    // design-1-batch-d: AA danger ink on the DS danger panel (Brand.danger on
    // an 8 % tint was below 4.5:1)
    return Container(
      padding: const EdgeInsets.fromLTRB(Gap.md, Gap.sm, Gap.xs, Gap.sm),
      decoration: BoxDecoration(
        color: ds.dangerBg,
        border: Border.all(color: ds.dangerBorder),
        borderRadius: BorderRadius.circular(DsRadius.card),
      ),
      child: Row(children: [
        Icon(Icons.error_outline_rounded, size: 20, color: ds.dangerInk),
        const SizedBox(width: Gap.sm),
        Expanded(
          child: Text(message,
              style: Theme.of(context).textTheme.bodyMedium?.copyWith(color: ds.dangerInk)),
        ),
        if (onRetry != null)
          TextButton(onPressed: onRetry, child: Text(t.rideFoodRetry)),
      ]),
    );
  }
}
