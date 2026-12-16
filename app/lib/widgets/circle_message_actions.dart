import 'package:flutter/material.dart';

import '../l10n/app_localizations.dart';
import '../theme.dart';
import 'package:assisto/widgets/app_sheet.dart';

/// The set of actions a user can take on a single message (long-press menu):
/// reply, react, copy, forward, star, pin, edit (own + in window), delete.
/// Mirrors core/logic/circle_messaging.py semantics; the screen wires the
/// callbacks. No Bangla literals here (labels via AppLocalizations).
enum CircleMsgAction { reply, react, copy, forward, star, pin, edit, deleteMe, deleteEveryone, info, moreReactions, copyLink, openLink }

/// A compact emoji strip shown above the long-press action sheet. The emoji are
/// unicode graphemes (NOT Bangla text), allowed as quick-reaction tokens.
// c3-msg order (WhatsApp): 😂 ❤️ 👍 😮 😢 🙏, then "+" for more.
const List<String> kQuickReactions = ['\u{1F602}', '\u{2764}\u{FE0F}', '\u{1F44D}', '\u{1F62E}', '\u{1F622}', '\u{1F64F}'];

/// Shows the long-press menu for a message. Returns the chosen action, or a
/// reaction emoji via [onReact] (handled inline so the sheet can close fast).
Future<CircleMsgAction?> showCircleMessageActions(
  BuildContext context, {
  required bool mine,
  required bool canEdit,
  required bool isStarred,
  required bool isPinned,
  required bool canDeleteEveryone,
  required ValueChanged<String> onReact,
  bool showInfo = false,
  List<String>? reactions, // cde-chat: the chat theme's own quick emoji
  // e-gaps: a view-once photo — no copy / forward / star / pin
  bool protectedContent = false,
  // circlea: the message holds a link -> "Copy link" + "Open link"
  bool hasLink = false,
}) {
  final t = AppLocalizations.of(context);
  return showAppSheet<CircleMsgAction>(
    context: context,
    showDragHandle: true,
    isScrollControlled: true,
    builder: (ctx) => SafeArea(
      child: SingleChildScrollView(
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          // Quick-reaction strip.
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: Gap.md, vertical: Gap.sm),
            child: Row(
              mainAxisAlignment: MainAxisAlignment.spaceAround,
              children: [
                // e2e-48-50: at 200% text the 6 emoji + "more" overflowed
                // the sheet by 117 px (Bangla, emulator) — each emoji now
                // shrinks to fit its share of the row instead.
                for (final e in reactions ?? kQuickReactions)
                  Flexible(
                    child: FittedBox(
                      fit: BoxFit.scaleDown,
                      child: InkResponse(
                        onTap: () {
                          onReact(e);
                          Navigator.pop(ctx);
                        },
                        radius: 28,
                        child: Padding(
                          padding: const EdgeInsets.all(Gap.xs),
                          child: Text(e, style: const TextStyle(fontSize: 26)),
                        ),
                      ),
                    ),
                  ),
                IconButton(
                  key: const Key('c3-react-more'),
                  tooltip: t.c3ReactMore,
                  icon: const Icon(Icons.add_reaction_rounded),
                  onPressed: () =>
                      Navigator.pop(ctx, CircleMsgAction.moreReactions),
                ),
              ],
            ),
          ),
          const Divider(height: 1),
          _tile(ctx, Icons.reply_rounded, t.circleActionReply, CircleMsgAction.reply),
          if (!protectedContent) ...[
            _tile(ctx, Icons.copy_rounded, t.copy, CircleMsgAction.copy),
            if (hasLink) ...[
              _tile(ctx, Icons.link_rounded, t.claCopyLink, CircleMsgAction.copyLink),
              _tile(ctx, Icons.open_in_new_rounded, t.claOpenLink, CircleMsgAction.openLink),
            ],
            _tile(ctx, Icons.forward_rounded, t.circleActionForward, CircleMsgAction.forward),
            _tile(ctx, isStarred ? Icons.star_rounded : Icons.star_border_rounded,
                isStarred ? t.circleActionUnstar : t.circleActionStar, CircleMsgAction.star),
            _tile(ctx, isPinned ? Icons.push_pin_rounded : Icons.push_pin_outlined,
                isPinned ? t.circleActionUnpin : t.circleActionPin, CircleMsgAction.pin),
          ],
          if (mine && canEdit)
            _tile(ctx, Icons.edit_rounded, t.circleActionEdit, CircleMsgAction.edit),
          if (showInfo)
            _tile(ctx, Icons.info_outline_rounded, t.c3InfoTitle, CircleMsgAction.info),
          _tile(ctx, Icons.delete_outline_rounded, t.circleActionDeleteMe, CircleMsgAction.deleteMe),
          if (mine && canDeleteEveryone)
            _tile(ctx, Icons.delete_forever_rounded, t.circleActionDeleteEveryone,
                CircleMsgAction.deleteEveryone,
                danger: true),
        ],
      ),
      ),
    ),
  );
}

Widget _tile(BuildContext ctx, IconData icon, String label, CircleMsgAction a,
    {bool danger = false}) {
  final color = danger ? Theme.of(ctx).colorScheme.error : null;
  return ListTile(
    dense: true,
    leading: Icon(icon, color: color),
    title: Text(label, style: TextStyle(color: color)),
    onTap: () => Navigator.pop(ctx, a),
  );
}

/// A small pill that renders the aggregated reactions under a bubble.
class CircleReactionChips extends StatelessWidget {
  /// Ordered {emoji: count}.
  final Map<String, int> counts;
  final VoidCallback? onTap;
  const CircleReactionChips({super.key, required this.counts, this.onTap});

  @override
  Widget build(BuildContext context) {
    if (counts.isEmpty) return const SizedBox.shrink();
    final scheme = Theme.of(context).colorScheme;
    return GestureDetector(
      onTap: onTap,
      child: Wrap(
        spacing: Gap.xs,
        children: [
          for (final e in counts.entries)
            Container(
              padding: const EdgeInsets.symmetric(horizontal: Gap.sm, vertical: 2),
              decoration: BoxDecoration(
                color: scheme.surfaceContainerHighest,
                borderRadius: BorderRadius.circular(Radii.pill),
                border: Border.all(color: scheme.outlineVariant),
              ),
              child: Text(
                e.value > 1 ? '${e.key} ${e.value}' : e.key,
                style: const TextStyle(fontSize: 12),
              ),
            ),
        ],
      ),
    );
  }
}
