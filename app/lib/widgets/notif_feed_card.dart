import 'package:flutter/material.dart';

import '../ds/ds.dart';
import '../l10n/app_localizations.dart';
import '../theme.dart';
import 'notif_models.dart';

/// One feed event: type-icon + title + body + relative time, with an unseen
/// dot. Tapping deep-links to the source and marks it seen (handled by the
/// [onTap] the screen passes).
class NotifFeedCard extends StatelessWidget {
  final NotifEvent event;
  final VoidCallback onTap;

  const NotifFeedCard({super.key, required this.event, required this.onTap});

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    final vis = notifTypeVisual(event.type, scheme);
    final title = pickText(context, event.title);
    final body = pickText(context, event.body);
    final time = notifAgo(context, event.timeIso);

    final ds = DsTokens.of(context);
    final t = AppLocalizations.of(context);
    final tx = Theme.of(context).textTheme;
    // design-1-6-55 (row 6): a small type line on top ("Family alert"), the
    // time on the right of it (it was a third grey line under the text), the
    // unread dot next to the time; unread text in full colour, read muted.
    return Padding(
      padding: const EdgeInsets.only(bottom: Gap.sm),
      child: DsSurface(
        onTap: onTap,
        color: event.seen ? null : ds.primarySoft,
        padding: const EdgeInsets.fromLTRB(Gap.md, Gap.md, Gap.md, Gap.md),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Container(
              height: 44,
              width: 44,
              decoration: BoxDecoration(
                color: vis.tint.withValues(alpha: ds.isDark ? 0.22 : 0.12),
                shape: BoxShape.circle,
              ),
              child: Icon(vis.icon, color: vis.tint, size: 22),
            ),
            const SizedBox(width: Gap.md),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Expanded(
                        child: Text(
                          notifTypeLabel(t, event.type),
                          style: tx.labelMedium?.copyWith(
                            color: ds.muted,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                      ),
                      if (time.isNotEmpty) ...[
                        const SizedBox(width: Gap.sm),
                        Text(
                          time,
                          style: tx.labelMedium?.copyWith(
                            color: event.seen ? ds.muted : ds.primaryInk,
                            fontWeight: event.seen ? null : FontWeight.w700,
                          ),
                        ),
                      ],
                      if (!event.seen) ...[
                        const SizedBox(width: 6),
                        DsStatusDot(
                          color: ds.primary,
                          size: 10,
                          pulse: false,
                        ), // a list: static (cheap)
                      ],
                    ],
                  ),
                  const SizedBox(height: 2),
                  Text(
                    title,
                    style: tx.titleSmall?.copyWith(
                      color: ds.text,
                      fontWeight: event.seen
                          ? FontWeight.w600
                          : FontWeight.w800,
                    ),
                  ),
                  if (body.isNotEmpty) ...[
                    const SizedBox(height: 2),
                    Text(
                      body,
                      style: tx.bodyMedium?.copyWith(
                        color: event.seen ? ds.muted : ds.text,
                        height: 1.35,
                      ),
                    ),
                  ],
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}
