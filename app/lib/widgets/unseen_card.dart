// Destination card for the ADVANCED Unseen World module.
//
// Shows a category hero (no fake photo — tinted band + icon, with a verbatim
// photo-credit line when one exists), best time, how to get there, an APPROX
// cost range (always labelled "approx" + sourced), nearby spots, a practical
// tip, and a source attribution. Actions: save/wishlist, directions, share.
//
// Zero Bangla literals: proper nouns come from the dataset as romanized data;
// every label comes from AppLocalizations.

import 'package:flutter/material.dart';
import '../l10n/app_localizations.dart';
import '../theme.dart';
import 'unseen_data.dart';
import 'unseen_l10n.dart'; // lifebar
import 'local_digits.dart'; // lifebar

class UnseenCard extends StatefulWidget {
  final Destination dest;
  final String divisionLabel;
  final String catLabel;
  final String seasonLabel; // localized "Best time" window
  final double? distanceMeters; // null = no location
  final bool saved;
  final VoidCallback onToggleSave;
  final VoidCallback onDirections;
  final VoidCallback onShare;

  const UnseenCard({
    super.key,
    required this.dest,
    required this.divisionLabel,
    required this.catLabel,
    required this.seasonLabel,
    required this.distanceMeters,
    required this.saved,
    required this.onToggleSave,
    required this.onDirections,
    required this.onShare,
  });

  @override
  State<UnseenCard> createState() => _UnseenCardState();
}

class _UnseenCardState extends State<UnseenCard> {
  // design-1-batch-c: nearby + tip fold under "More" so one card no longer
  // fills the whole screen; the key facts stay on the card.
  bool _more = false;

  @override
  Widget build(BuildContext context) {
    final w = widget;
    final dest = w.dest;
    final t = AppLocalizations.of(context);
    final ds = Theme.of(context).colorScheme.ds;
    final tx = Theme.of(context).textTheme;
    final meta = catMeta(dest.cat);
    final bn = Localizations.localeOf(context).languageCode == 'bn';
    final u = uwText(t, dest, bn); // lifebar: Bangla prose in a Bangla UI
    final cost = t.unseenCostRange(uwMoney(dest.approxCostLow, bn), uwMoney(dest.approxCostHigh, bn));
    // design-1-batch-c (WCAG): white text sits on the category colour
    // darkened 45-62 %, so even the light cyan bands pass AA (>= 5.4:1).
    final top = Color.lerp(meta.tint, Colors.black, 0.45)!;
    final bottom = Color.lerp(meta.tint, Colors.black, 0.62)!;
    final hasMore = dest.nearby.isNotEmpty || u.tip.isNotEmpty;

    return Card(
      clipBehavior: Clip.antiAlias,
      margin: const EdgeInsets.only(bottom: Gap.md),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        // Category picture band — honest colour + a large category symbol,
        // never a made-up photo.
        Container(
          // min height (not fixed): grows with large fonts instead of clipping
          constraints: const BoxConstraints(minHeight: 112),
          width: double.infinity,
          decoration: BoxDecoration(
            gradient: LinearGradient(
              begin: Alignment.topLeft,
              end: Alignment.bottomRight,
              colors: [top, bottom],
            ),
          ),
          child: Stack(children: [
            PositionedDirectional(
              end: -12,
              bottom: -18,
              child: ExcludeSemantics(
                child: Icon(meta.icon, size: 112, color: Colors.white.withValues(alpha: 0.16)),
              ),
            ),
            Padding(
              padding: const EdgeInsets.fromLTRB(Gap.md, Gap.md, Gap.xs, Gap.md),
              child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Expanded(
                  child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                    Row(children: [
                      Icon(meta.icon, color: Colors.white, size: 16),
                      const SizedBox(width: Gap.xs),
                      Flexible(
                        child: Text('${w.catLabel}  •  ${w.divisionLabel}',
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: tx.labelMedium?.copyWith(color: Colors.white, fontWeight: FontWeight.w600)),
                      ),
                    ]),
                    const SizedBox(height: Gap.xs),
                    Text(u.name,
                        maxLines: 2,
                        overflow: TextOverflow.ellipsis,
                        style: tx.titleLarge?.copyWith(color: Colors.white, fontWeight: FontWeight.w800)),
                  ]),
                ),
                IconButton(
                  tooltip: w.saved ? t.unseenRemoveWishlist : t.unseenAddWishlist,
                  onPressed: w.onToggleSave,
                  style: IconButton.styleFrom(backgroundColor: Colors.white.withValues(alpha: 0.18)),
                  icon: Icon(w.saved ? Icons.bookmark_rounded : Icons.bookmark_border_rounded,
                      color: Colors.white),
                ),
              ]),
            ),
          ]),
        ),
        Padding(
          padding: const EdgeInsets.fromLTRB(Gap.md, Gap.md, Gap.md, 0),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            // the three facts people decide on, as chips
            Wrap(spacing: Gap.sm, runSpacing: Gap.sm, children: [
              _pill(context, Icons.event_available_rounded, w.seasonLabel, ds.primaryInk, ds.primarySoft),
              _pill(context, Icons.payments_rounded, cost, ds.successInk, ds.successBg),
              if (w.distanceMeters != null)
                _pill(context, Icons.near_me_rounded, t.unseenKmAway(_uwKm(w.distanceMeters!, bn)),
                    ds.text, ds.cardHighest),
            ]),
            const SizedBox(height: Gap.sm),
            _fact(context, Icons.event_rounded, t.unseenBestSeason, u.best),
            _fact(context, Icons.directions_bus_rounded, t.unseenHowToGet, u.how),
            if (_more) ...[
              if (dest.nearby.isNotEmpty) _fact(context, Icons.place_rounded, t.unseenNearby, u.near),
              _fact(context, Icons.lightbulb_outline_rounded, t.unseenTip, u.tip),
            ],
            if (hasMore)
              Align(
                alignment: AlignmentDirectional.centerStart,
                child: TextButton.icon(
                  onPressed: () => setState(() => _more = !_more),
                  icon: Icon(_more ? Icons.expand_less_rounded : Icons.expand_more_rounded, size: 18),
                  label: Text(_more ? t.dbcLess : t.dbcMoreNearbyTip),
                ),
              ),
            // Honest source (no photo is shown, so no photo credit line).
            Text('${t.unseenSource}: ${dest.source.label}',
                style: tx.bodySmall?.copyWith(color: ds.muted)),
          ]),
        ),
        Padding(
          padding: const EdgeInsets.fromLTRB(Gap.md, Gap.sm, Gap.md, Gap.md),
          child: Wrap(spacing: Gap.sm, runSpacing: Gap.sm, children: [
            FilledButton.tonalIcon(
                onPressed: w.onDirections,
                icon: const Icon(Icons.map_rounded, size: 18),
                label: Text(t.unseenDirections)),
            OutlinedButton.icon(
                onPressed: w.onShare,
                icon: const Icon(Icons.share_rounded, size: 18),
                label: Text(t.unseenShare)),
          ]),
        ),
      ]),
    );
  }

  Widget _pill(BuildContext context, IconData icon, String text, Color ink, Color bg) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: Gap.sm, vertical: Gap.xs),
      decoration: BoxDecoration(color: bg, borderRadius: BorderRadius.circular(DsRadius.chip)),
      child: Row(mainAxisSize: MainAxisSize.min, children: [
        Icon(icon, size: 15, color: ink),
        const SizedBox(width: Gap.xs),
        Flexible(
          child: Text(text,
              style: Theme.of(context).textTheme.labelMedium?.copyWith(color: ink, fontWeight: FontWeight.w700)),
        ),
      ]),
    );
  }

  /// design-1-batch-c: Text.rich (app font + the phone's text size) — the
  /// RichText before ignored both, so 200 % text stayed small.
  Widget _fact(BuildContext context, IconData icon, String label, String body) {
    final ds = Theme.of(context).colorScheme.ds;
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: Gap.xxs),
      child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Padding(
          padding: const EdgeInsets.only(top: 2),
          child: Icon(icon, size: 16, color: ds.primaryInk),
        ),
        const SizedBox(width: Gap.sm),
        Expanded(
          child: Text.rich(
            TextSpan(children: [
              TextSpan(text: '$label: ', style: const TextStyle(fontWeight: FontWeight.w700)),
              TextSpan(text: body),
            ]),
            style: Theme.of(context).textTheme.bodyMedium?.copyWith(color: ds.text),
          ),
        ),
      ]),
    );
  }
}

/// e2e-27-34: far places read "12,333 km" (grouped, no decimal); near
/// ones keep one decimal ("8.4 km").
String _uwKm(double m, bool bn) {
  final km = m / 1000;
  return km >= 100 ? uwMoney(km.round(), bn) : toLocalDigits(km.toStringAsFixed(1), bn);
}
