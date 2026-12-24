import 'package:flutter/material.dart';

import '../l10n/app_localizations.dart';
import '../ds/ds.dart';
import '../theme.dart';
import 'notif_models.dart';

/// Snooze choices surfaced by the ▸ menu. `custom` opens date+time pickers.
enum SnoozePreset { m15, h1, tomorrow, custom }

/// One reminder row: icon + title + when, and three actions —
/// Done · Snooze ▸ · Open. `overdue` tints the time chip (Missed section).
class NotifReminderCard extends StatelessWidget {
  final NotifReminder reminder;
  final bool overdue;
  final VoidCallback onDone;
  final void Function(SnoozePreset) onSnooze;
  final VoidCallback onOpen;

  const NotifReminderCard({
    super.key,
    required this.reminder,
    required this.onDone,
    required this.onSnooze,
    required this.onOpen,
    this.overdue = false,
  });

  /// design-1-6-55 (row 6): the icon says WHAT the reminder is about
  /// (medicine, a subscription, a meeting …) instead of one alarm clock for all.
  static IconData moduleIcon(String? module) {
    switch (module) {
      case 'medicine':
      case 'family':
      case 'family_care':
        return Icons.medication_rounded;
      case 'subscription':
      case 'subscriptions':
        return Icons.autorenew_rounded;
      case 'meeting':
      case 'meetings':
      case 'appointment':
      case 'calendar':
        return Icons.event_rounded;
      case 'loan':
      case 'money':
      case 'bills':
      case 'billing':
        return Icons.payments_rounded;
      case 'birthday':
      case 'birthdays':
        return Icons.cake_rounded;
      case 'document':
        return Icons.description_rounded;
      case 'todo':
        return Icons.task_alt_rounded;
      default:
        return Icons.alarm_rounded;
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final ds = DsTokens.of(context);
    final tx = Theme.of(context).textTheme;
    final title = pickText(context, reminder.title);
    final when = notifWhen(context, reminder.whenIso);
    final canOpen = (reminder.route ?? '').isNotEmpty;
    // design-1-6-55: overdue = AA-contrast danger ink (Brand.danger was
    // ~3.9:1 on white) + a coloured edge, not just red text.
    final accent = overdue ? ds.dangerInk : ds.primaryInk;

    return Padding(
      padding: const EdgeInsets.only(bottom: Gap.sm),
      child: DsSurface(
        onTap: canOpen ? onOpen : null,
        padding: EdgeInsets.zero,
        child: ClipRRect(
          borderRadius: BorderRadius.circular(DsRadius.card),
          child: IntrinsicHeight(
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Container(
                  width: 4,
                  color: overdue ? ds.dangerInk : Colors.transparent,
                ),
                Expanded(
                  child: Padding(
                    padding: const EdgeInsets.fromLTRB(
                      Gap.md,
                      Gap.md,
                      Gap.sm,
                      Gap.xs,
                    ),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Container(
                              height: 40,
                              width: 40,
                              decoration: BoxDecoration(
                                color: accent.withValues(
                                  alpha: ds.isDark ? 0.22 : 0.12,
                                ),
                                borderRadius: BorderRadius.circular(
                                  DsRadius.card,
                                ),
                              ),
                              child: Icon(
                                overdue
                                    ? Icons.notification_important_rounded
                                    : moduleIcon(
                                        reminder.source ?? reminder.module,
                                      ),
                                size: 22,
                                color: accent,
                              ),
                            ),
                            const SizedBox(width: Gap.md),
                            Expanded(
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Text(
                                    title.isEmpty
                                        ? t.notifReminderFallbackTitle
                                        : title,
                                    style: tx.titleSmall?.copyWith(
                                      fontWeight: FontWeight.w700,
                                      color: ds.text,
                                    ),
                                  ),
                                  if (when.isNotEmpty) ...[
                                    const SizedBox(height: 2),
                                    Row(
                                      children: [
                                        Icon(
                                          Icons.schedule_rounded,
                                          size: 14,
                                          color: overdue
                                              ? ds.dangerInk
                                              : ds.muted,
                                        ),
                                        const SizedBox(width: 4),
                                        Flexible(
                                          child: Text(
                                            when,
                                            style: tx.bodySmall?.copyWith(
                                              color: overdue
                                                  ? ds.dangerInk
                                                  : ds.muted,
                                              fontWeight: overdue
                                                  ? FontWeight.w600
                                                  : null,
                                              height: 1.3,
                                            ),
                                          ),
                                        ),
                                      ],
                                    ),
                                  ],
                                ],
                              ),
                            ),
                            // "Open" moved up here (the actions fit one line)
                            if (canOpen)
                              IconButton(
                                tooltip: t.notifOpen,
                                onPressed: onOpen,
                                icon: Icon(
                                  Icons.chevron_right_rounded,
                                  color: ds.muted,
                                ),
                              ),
                          ],
                        ),
                        const SizedBox(height: Gap.xs),
                        // actions line up under the text, not under the icon
                        Padding(
                          padding: const EdgeInsetsDirectional.only(
                            start: 40 + Gap.md - Gap.md,
                          ),
                          child: Wrap(
                            spacing: 0,
                            runSpacing: 0,
                            crossAxisAlignment: WrapCrossAlignment.center,
                            children: [
                              TextButton.icon(
                                onPressed: onDone,
                                icon: const Icon(
                                  Icons.check_circle_outline_rounded,
                                  size: 18,
                                ),
                                label: Text(t.notifDone),
                              ),
                              _SnoozeMenu(onSelected: onSnooze),
                            ],
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

/// "Snooze ▸" as a popup menu offering 15m · 1h · tomorrow · custom.
class _SnoozeMenu extends StatelessWidget {
  final void Function(SnoozePreset) onSelected;
  const _SnoozeMenu({required this.onSelected});

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    return PopupMenuButton<SnoozePreset>(
      onSelected: onSelected,
      tooltip: t.notifSnooze,
      itemBuilder: (_) => [
        PopupMenuItem(value: SnoozePreset.m15, child: Text(t.notifSnooze15m)),
        PopupMenuItem(value: SnoozePreset.h1, child: Text(t.notifSnooze1h)),
        PopupMenuItem(
          value: SnoozePreset.tomorrow,
          child: Text(t.notifSnoozeTomorrow),
        ),
        PopupMenuItem(
          value: SnoozePreset.custom,
          child: Text(t.notifSnoozeCustom),
        ),
      ],
      // a11y1: 48 dp tall hit area (no background, so nothing visible moves).
      child: ConstrainedBox(
        constraints: const BoxConstraints(minHeight: kMinTap),
        child: Padding(
          padding: const EdgeInsets.symmetric(
            horizontal: Gap.md,
            vertical: Gap.sm,
          ),
          child: Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Icon(Icons.snooze_rounded, size: 18),
              const SizedBox(width: Gap.xs),
              Text(t.notifSnooze),
              const Icon(Icons.arrow_drop_down_rounded, size: 20),
            ],
          ),
        ),
      ),
    );
  }
}
