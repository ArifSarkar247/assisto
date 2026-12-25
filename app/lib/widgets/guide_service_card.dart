// Expandable service card for the ADVANCED Government / Service Guide.
// Renders one GuideService as a how-to card: steps, required-documents
// checklist, fee (always with a "verify on portal" chip), where/office,
// processing time, the official link, common mistakes, and a source +
// disclaimer footer. Includes a bookmark toggle and a "what do I need" button
// that opens the checklist-only sheet.
//
// All user-facing copy comes from AppLocalizations (t.guide*). The only text
// rendered directly is server/cache CONTENT (localised bn/en by the backend),
// so there are no Bangla literals in this file.

import 'package:flutter/material.dart';
import '../l10n/app_localizations.dart';
import '../theme.dart';
import 'guide_data.dart';
import 'local_digits.dart'; // p3guides
import 'adaptive_button_pair.dart'; // design3

/// Opens [url] in the external browser if non-empty. Kept dependency-free:
/// uses url_launcher only if present via a late import at the call site; here
/// we expose a callback so the screen owns the launch (keeps this widget pure).
typedef GuideLaunch = void Function(String url);

class GuideServiceCard extends StatelessWidget {
  final GuideService service;
  final bool bookmarked;
  final VoidCallback onToggleBookmark;
  final GuideLaunch onOpenLink;
  final VoidCallback onWhatDoINeed;
  final bool initiallyExpanded;
  // p3guides: tickable documents checklist (indexes into service.docs),
  // persisted by the screen. Null callback = read-only rows.
  final Set<int> checkedDocs;
  final ValueChanged<int>? onToggleDoc;

  const GuideServiceCard({
    super.key,
    required this.service,
    required this.bookmarked,
    required this.onToggleBookmark,
    required this.onOpenLink,
    required this.onWhatDoINeed,
    this.initiallyExpanded = false,
    this.checkedDocs = const {},
    this.onToggleDoc,
  });

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final scheme = Theme.of(context).colorScheme;
    final meta = guideCatMeta(service.category);

    return Card(
      clipBehavior: Clip.antiAlias,
      child: ExpansionTile(
        initiallyExpanded: initiallyExpanded,
        tilePadding: const EdgeInsets.symmetric(horizontal: Gap.lg, vertical: Gap.xs),
        childrenPadding: const EdgeInsets.fromLTRB(Gap.lg, 0, Gap.lg, Gap.lg),
        leading: Container(
          height: 42,
          width: 42,
          decoration: BoxDecoration(
            color: meta.tint.withValues(alpha: 0.14),
            borderRadius: BorderRadius.circular(12),
          ),
          child: Icon(guideServiceIcon(service), color: meta.tint),
        ),
        title: Text(service.name,
            style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700)),
        // design-1-batch-c: what is inside before opening ("5 steps · 6
        // papers", and how many papers are ready); the domain is grey text,
        // not link-blue (it was not a link in the closed card).
        subtitle: Padding(
          padding: const EdgeInsets.only(top: Gap.xxs),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text(
              [
                if (service.steps.isNotEmpty) tr.dbcGuideSteps(ld(context, service.steps.length)),
                if (service.docs.isNotEmpty)
                  checkedDocs.isEmpty
                      ? tr.dbcGuidePapers(ld(context, service.docs.length))
                      : tr.dbcGuidePapersReady(
                          ld(context, checkedDocs.where((i) => i < service.docs.length).length),
                          ld(context, service.docs.length)),
              ].join(' · '),
              style: Theme.of(context).textTheme.bodySmall?.copyWith(
                  color: scheme.ds.text, fontWeight: FontWeight.w600),
            ),
            if (service.portal.isNotEmpty)
              // a domain must never break mid-word: one line, scale to fit
              FittedBox(
                fit: BoxFit.scaleDown,
                alignment: AlignmentDirectional.centerStart,
                child: Row(mainAxisSize: MainAxisSize.min, children: [
                  Icon(Icons.language_rounded, size: 13, color: scheme.ds.muted),
                  const SizedBox(width: Gap.xxs),
                  Text(service.portal,
                      maxLines: 1,
                      style: Theme.of(context).textTheme.bodySmall?.copyWith(color: scheme.ds.muted)),
                ]),
              ),
          ]),
        ),
        trailing: IconButton(
          tooltip: bookmarked ? tr.guideRemoveBookmark : tr.guideSave,
          icon: Icon(bookmarked ? Icons.bookmark_rounded : Icons.bookmark_border_rounded,
              color: bookmarked ? scheme.primary : scheme.onSurfaceVariant),
          onPressed: onToggleBookmark,
        ),
        children: [
          // ---- quick actions row ----
          // design3 (2.0x): side by side (stacked at big text), labels wrap
          if (service.url.isNotEmpty)
            AdaptiveButtonPair(
              first: OutlinedButton.icon(
                onPressed: onWhatDoINeed,
                icon: const Icon(Icons.checklist_rtl_rounded, size: 18),
                label: Text(tr.guideWhatDoINeed, textAlign: TextAlign.center),
              ),
              second: FilledButton.tonalIcon(
                onPressed: () => onOpenLink(service.url),
                icon: const Icon(Icons.open_in_new_rounded, size: 18),
                label: Text(tr.guideOfficialSite, textAlign: TextAlign.center),
              ),
            )
          else
            SizedBox(
              width: double.infinity,
              child: OutlinedButton.icon(
                onPressed: onWhatDoINeed,
                icon: const Icon(Icons.checklist_rtl_rounded, size: 18),
                label: Text(tr.guideWhatDoINeed, textAlign: TextAlign.center),
              ),
            ),
          const SizedBox(height: Gap.md),

          // ---- steps ----
          _Section(icon: Icons.format_list_numbered_rounded, title: tr.guideSteps),
          for (int i = 0; i < service.steps.length; i++)
            _StepRow(index: i + 1, text: service.steps[i]),

          // ---- required documents checklist ----
          if (service.docs.isNotEmpty) ...[
            const SizedBox(height: Gap.md),
            _Section(icon: Icons.fact_check_rounded, title: tr.guideRequiredDocs),
            if (onToggleDoc == null)
              for (final d in service.docs) _CheckRow(text: d)
            else ...[
              Text(
                tr.p3gDocsReady(
                    ld(context, checkedDocs.where((i) => i < service.docs.length).length),
                    ld(context, service.docs.length)),
                style: AType.bodySmall.copyWith(color: scheme.onSurfaceVariant),
              ),
              for (int i = 0; i < service.docs.length; i++)
                CheckboxListTile(
                  key: ValueKey('p3g-doc-${service.key}-$i'),
                  contentPadding: EdgeInsets.zero,
                  controlAffinity: ListTileControlAffinity.leading,
                  value: checkedDocs.contains(i),
                  onChanged: (_) => onToggleDoc!(i),
                  title: Text(service.docs[i], style: const TextStyle(height: 1.35)),
                ),
            ],
          ],

          // ---- fee / office / time facts ----
          const SizedBox(height: Gap.md),
          _FactRow(
            icon: Icons.payments_rounded,
            label: tr.guideFees,
            value: service.fee,
            verifyNote: service.verifyFee ? tr.guideVerifyOnPortal : null,
            tint: scheme,
          ),
          if (service.office.isNotEmpty)
            _FactRow(
              icon: Icons.place_rounded,
              label: tr.guideWhereOffice,
              value: service.office,
              tint: scheme,
            ),
          if (service.time.isNotEmpty)
            _FactRow(
              icon: Icons.schedule_rounded,
              label: tr.guideProcessingTime,
              value: service.time,
              verifyNote: service.verifyTime ? tr.guideVerifyOnPortal : null,
              tint: scheme,
            ),

          // ---- p3guides: official fees / sources / last checked ----
          if (!service.official.isEmpty) ...[
            const SizedBox(height: Gap.md),
            _OfficialBox(official: service.official, onOpenLink: onOpenLink),
          ],

          // ---- common mistakes ----
          if (service.mistakes.isNotEmpty) ...[
            const SizedBox(height: Gap.md),
            _Section(
                icon: Icons.warning_amber_rounded,
                title: tr.guideCommonMistakes,
                tint: scheme.error),
            for (final m in service.mistakes)
              _BulletRow(text: m, color: scheme.error),
          ],

          // ---- source + disclaimer ----
          const SizedBox(height: Gap.md),
          _DisclaimerBox(
            source: service.source,
            disclaimer:
                service.disclaimer.isEmpty ? tr.guideDisclaimer : service.disclaimer,
          ),
        ],
      ),
    );
  }
}

class _Section extends StatelessWidget {
  final IconData icon;
  final String title;
  final Color? tint;
  const _Section({required this.icon, required this.title, this.tint});
  @override
  Widget build(BuildContext context) {
    final c = tint ?? Theme.of(context).colorScheme.onSurface;
    return Padding(
      padding: const EdgeInsets.only(bottom: Gap.xs),
      child: Row(children: [
        Icon(icon, size: 17, color: c),
        const SizedBox(width: Gap.sm),
        Flexible( // p3guides: wraps at 200% font
          child: Text(title,
              style: TextStyle(fontWeight: FontWeight.w700, fontSize: 13.5, color: c)),
        ),
      ]),
    );
  }
}

class _StepRow extends StatelessWidget {
  final int index;
  final String text;
  const _StepRow({required this.index, required this.text});
  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 3),
      child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Container(
          height: 22,
          width: 22,
          alignment: Alignment.center,
          decoration: BoxDecoration(
            color: scheme.ds.primarySoft, // designv2: AA for the number (dark 4.9:1)
            shape: BoxShape.circle,
          ),
          child: Text(ld(context, index), // p3guides: Bangla digits in bn
              style: TextStyle(
                  fontSize: 12, fontWeight: FontWeight.w700, color: scheme.primary)),
        ),
        const SizedBox(width: Gap.md),
        Expanded(child: Text(text, style: const TextStyle(height: 1.35))),
      ]),
    );
  }
}

class _CheckRow extends StatelessWidget {
  final String text;
  const _CheckRow({required this.text});
  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 3),
      child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Icon(Icons.check_circle_outline_rounded, size: 18, color: scheme.secondary),
        const SizedBox(width: Gap.md),
        Expanded(child: Text(text, style: const TextStyle(height: 1.35))),
      ]),
    );
  }
}

class _BulletRow extends StatelessWidget {
  final String text;
  final Color color;
  const _BulletRow({required this.text, required this.color});
  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 3),
      child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Padding(
          padding: const EdgeInsets.only(top: 6),
          child: Icon(Icons.circle_rounded, size: 6, color: color),
        ),
        const SizedBox(width: Gap.md),
        Expanded(child: Text(text, style: const TextStyle(height: 1.35))),
      ]),
    );
  }
}

class _FactRow extends StatelessWidget {
  final IconData icon;
  final String label;
  final String value;
  final String? verifyNote;
  final ColorScheme tint;
  const _FactRow({
    required this.icon,
    required this.label,
    required this.value,
    required this.tint,
    this.verifyNote,
  });
  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 5),
      child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Icon(icon, size: 18, color: tint.onSurfaceVariant),
        const SizedBox(width: Gap.md),
        Expanded(
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text(label,
                style: TextStyle(
                    fontSize: 12, fontWeight: FontWeight.w700, color: tint.onSurfaceVariant)),
            const SizedBox(height: 1),
            Text(value, style: const TextStyle(height: 1.3)),
            if (verifyNote != null)
              Padding(
                padding: const EdgeInsets.only(top: 3),
                child: Row(children: [
                  Icon(Icons.verified_rounded, size: 13, color: tint.tertiary),
                  const SizedBox(width: 4),
                  Flexible(
                    child: Text(verifyNote!,
                        style: TextStyle(
                            fontSize: 11.5,
                            fontStyle: FontStyle.italic,
                            color: tint.tertiary)),
                  ),
                ]),
              ),
          ]),
        ),
      ]),
    );
  }
}

class _DisclaimerBox extends StatelessWidget {
  final String source;
  final String disclaimer;
  const _DisclaimerBox({required this.source, required this.disclaimer});
  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(Gap.md),
      decoration: BoxDecoration(
        color: scheme.surfaceContainerHighest,
        borderRadius: BorderRadius.circular(12),
      ),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        if (source.isNotEmpty)
          Text(source,
              style: TextStyle(
                  fontSize: 12, fontWeight: FontWeight.w600, color: scheme.onSurfaceVariant)),
        if (source.isNotEmpty) const SizedBox(height: 4),
        Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Icon(Icons.info_outline_rounded, size: 15, color: scheme.onSurfaceVariant),
          const SizedBox(width: 6),
          Expanded(
            child: Text(disclaimer,
                style: TextStyle(
                    fontSize: 12, height: 1.35, color: scheme.onSurfaceVariant)),
          ),
        ]),
      ]),
    );
  }
}

/// p3guides: published fee table (only numbers the government published) or
/// an honest "open the official fee page", plus official sources and the date
/// Assisto last checked them.
class _OfficialBox extends StatelessWidget {
  final GuideOfficial official;
  final GuideLaunch onOpenLink;
  const _OfficialBox({required this.official, required this.onOpenLink});

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final scheme = Theme.of(context).colorScheme;
    final muted = AType.bodySmall.copyWith(color: scheme.onSurfaceVariant);
    return Container(
      key: const ValueKey('p3g-official'),
      width: double.infinity,
      padding: const EdgeInsets.all(Gap.md),
      decoration: BoxDecoration(
        border: Border.all(color: scheme.outlineVariant),
        borderRadius: BorderRadius.circular(Radii.md),
      ),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        if (official.published) ...[
          Text(tr.p3gPublishedFee,
              style: AType.titleSmall.copyWith(fontWeight: FontWeight.w700)),
          const SizedBox(height: Gap.xs),
          for (final f in official.fees)
            Padding(
              padding: const EdgeInsets.symmetric(vertical: Gap.xxs),
              child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Expanded(flex: 3, child: Text(f.label, style: AType.bodyMedium)),
                const SizedBox(width: Gap.sm),
                Flexible(
                  flex: 2,
                  child: Text(f.amount,
                      textAlign: TextAlign.end,
                      style: AType.bodyMedium.copyWith(fontWeight: FontWeight.w700)),
                ),
              ]),
            ),
          if (official.feeBasis.isNotEmpty)
            Padding(
              padding: const EdgeInsets.only(top: Gap.xs),
              child: Text(official.feeBasis, style: muted),
            ),
        ] else ...[
          Text(tr.p3gNoGuessedFee, style: AType.bodyMedium),
          if (official.feeNote.isNotEmpty)
            Padding(
              padding: const EdgeInsets.only(top: Gap.xs),
              child: Text(official.feeNote, style: muted),
            ),
        ],
        if (official.feePage.isNotEmpty) ...[
          const SizedBox(height: Gap.sm),
          OutlinedButton.icon(
            key: const ValueKey('p3g-fee-page'),
            onPressed: () => onOpenLink(official.feePage),
            icon: const Icon(Icons.receipt_long_rounded, size: 18),
            label: Text(tr.p3gOfficialFeePage),
          ),
        ],
        if (official.sources.isNotEmpty) ...[
          const SizedBox(height: Gap.sm),
          Text(tr.p3gOfficialSources,
              style: AType.labelLarge.copyWith(fontWeight: FontWeight.w700)),
          for (final l in official.sources)
            Align(
              alignment: AlignmentDirectional.centerStart,
              child: TextButton.icon(
                onPressed: () => onOpenLink(l.url),
                icon: const Icon(Icons.open_in_new_rounded, size: 16),
                label: Text(l.label, textAlign: TextAlign.start),
              ),
            ),
        ],
        if (official.checked.isNotEmpty) ...[
          const SizedBox(height: Gap.xs),
          Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Icon(Icons.event_available_rounded, size: 16, color: scheme.onSurfaceVariant),
            const SizedBox(width: Gap.xs),
            Flexible(
              child: Text(tr.p3gLastChecked(ld(context, p3gDate(official.checked))),
                  key: const ValueKey('p3g-checked'), style: muted),
            ),
          ]),
        ],
      ]),
    );
  }
}

/// '2026-11-03' -> '03/11/2026' (day first, as Bangladesh writes dates).
String p3gDate(String iso) {
  final p = iso.split('-');
  if (p.length != 3) return iso;
  return '${p[2]}/${p[1]}/${p[0]}';
}
