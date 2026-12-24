import 'dart:async';
import 'package:flutter/material.dart';
import '../../ds/ds.dart';

import '../../l10n/app_localizations.dart';
import '../../theme.dart';
import 'agent_core_source.dart';

/// agent-core WP-APP: shared bits of the agent screens — Bangla digits,
/// times, run/step state labels, the risk chip and the approval card.
/// No Bangla literals here (language gate): Bangla digits are built from
/// code points.

bool acBn(BuildContext context) =>
    Localizations.localeOf(context).languageCode == 'bn';

/// '0'-'9' -> Bangla digits when [bn].
String acDigits(Object v, bool bn) {
  final s = '$v';
  if (!bn) return s;
  final b = StringBuffer();
  for (final c in s.codeUnits) {
    b.writeCharCode(c >= 0x30 && c <= 0x39 ? 0x09E6 + (c - 0x30) : c);
  }
  return b.toString();
}

String acNum(BuildContext context, int n) => acDigits(n, acBn(context));

/// "14:05" today, "28/10 14:05" on another day (local time, local digits).
String acTime(BuildContext context, DateTime? t, {DateTime? now}) {
  if (t == null) return '';
  final n = now ?? DateTime.now();
  String two(int v) => v.toString().padLeft(2, '0');
  final hm = '${two(t.hour)}:${two(t.minute)}';
  final sameDay = t.year == n.year && t.month == n.month && t.day == n.day;
  return acDigits(sameDay ? hm : '${t.day}/${t.month} $hm', acBn(context));
}

String acRunStateLabel(AppLocalizations t, String state) => switch (state) {
      'queued' => t.acStateQueued,
      'running' => t.acStateRunning,
      'waiting_approval' => t.acStateWaiting,
      'done' => t.acStateDone,
      'budget' => t.acStateBudget,
      'cancelled' => t.acStateCancelled,
      'expired' => t.acStateExpired,
      _ => t.acStateFailed,
    };

String acStepStateLabel(AppLocalizations t, String state) => switch (state) {
      'pending' => t.acStepStPending,
      'running' => t.acStepStRunning,
      'done' => t.acStepStDone,
      'waiting_approval' => t.acStepStApproval,
      'rejected' => t.acStepStRejected,
      'skipped' => t.acStepStSkipped,
      _ => t.acStepStFailed,
    };

IconData acStateIcon(String state) => switch (state) {
      'done' => Icons.check_circle_rounded,
      'queued' || 'pending' => Icons.schedule_rounded,
      'running' => Icons.autorenew_rounded,
      'waiting_approval' => Icons.front_hand_rounded,
      'cancelled' || 'skipped' || 'rejected' => Icons.block_rounded,
      'expired' => Icons.timer_off_rounded,
      _ => Icons.error_outline_rounded,
    };

/// Text/icon colour for a state (theme pairs, AA in light + dark).
/// design-1-batch-a: a detail line that is only an internal record number.
bool acIsRawIdKey(String key) {
  final k = key.trim().toLowerCase();
  return k == 'id' || k.endsWith('_id');
}

Color acStateColor(ColorScheme s, String state) => switch (state) {
      'done' => s.primary,
      'failed' || 'budget' || 'expired' => s.error,
      'waiting_approval' => s.tertiary,
      _ => s.onSurfaceVariant,
    };

String acRiskLabel(AppLocalizations t, String risk) => switch (risk) {
      'external' => t.acRiskExternal,
      'money' => t.acRiskMoney,
      'delete' => t.acRiskDelete,
      _ => t.acRiskOther,
    };

IconData acRiskIcon(String risk) => switch (risk) {
      'external' => Icons.send_rounded,
      'money' => Icons.payments_rounded,
      'delete' => Icons.delete_outline_rounded,
      _ => Icons.edit_rounded,
    };

/// A labelled pill: icon + text (never colour-only).
class AcPill extends StatelessWidget {
  final IconData icon;
  final String text;
  final Color bg, fg;
  const AcPill(
      {super.key, required this.icon, required this.text, required this.bg, required this.fg});

  @override
  Widget build(BuildContext context) => Container(
        padding: const EdgeInsets.symmetric(horizontal: Gap.sm, vertical: Gap.xs),
        decoration: BoxDecoration(color: bg, borderRadius: BorderRadius.circular(Radii.pill)),
        child: Row(mainAxisSize: MainAxisSize.min, children: [
          Icon(icon, size: 16, color: fg),
          const SizedBox(width: Gap.xs),
          Flexible(
              child: Text(text,
                  style: AType.bodySmall.copyWith(fontWeight: FontWeight.w600, color: fg))),
        ]),
      );
}

class AcRiskChip extends StatelessWidget {
  final String risk;
  const AcRiskChip(this.risk, {super.key});

  @override
  Widget build(BuildContext context) {
    final s = Theme.of(context).colorScheme;
    final strong = risk == 'money' || risk == 'delete';
    return AcPill(
        icon: acRiskIcon(risk),
        text: acRiskLabel(AppLocalizations.of(context), risk),
        bg: strong ? s.errorContainer : s.tertiaryContainer,
        fg: strong ? s.onErrorContainer : s.onTertiaryContainer);
  }
}

/// Centered message + optional action (empty / error / honest states).
class AcMessage extends StatelessWidget {
  final IconData icon;
  final String? title;
  final String body;
  final String? action;
  final VoidCallback? onAction;
  const AcMessage(
      {super.key,
      required this.icon,
      this.title,
      required this.body,
      this.action,
      this.onAction});

  @override
  Widget build(BuildContext context) {
    final s = Theme.of(context).colorScheme;
    return Padding(
      padding: const EdgeInsets.all(Gap.xl),
      child: Column(mainAxisSize: MainAxisSize.min, children: [
        Icon(icon, size: 40, color: s.onSurfaceVariant),
        const SizedBox(height: Gap.md),
        if (title != null) ...[
          Text(title!,
              textAlign: TextAlign.center,
              style: Theme.of(context).textTheme.titleMedium),
          const SizedBox(height: Gap.sm),
        ],
        Text(body,
            textAlign: TextAlign.center,
            style: AType.bodyMedium.copyWith(color: s.onSurfaceVariant, height: 1.4)),
        if (action != null && onAction != null) ...[
          const SizedBox(height: Gap.lg),
          DsButton.secondary(onPressed: onAction, label: action!),
        ],
      ]),
    );
  }
}

/// One pending approval: exactly what will be done, by which step, for which
/// task, what it costs, until when — and one-tap Approve / Reject.
/// Owner decision (inbox 015, mockup 32): what an approval does.
enum AcApAction { approve, delete, send }

/// A delete step (risk "delete" or a "*.delete" tool) or a step whose result
/// leaves the phone (risk "external") is named by its action and drawn as a
/// danger button; anything else keeps the plain Approve.
AcApAction acApActionOf(AcApproval ap) {
  if (ap.risk == 'delete' || ap.tool.endsWith('.delete')) return AcApAction.delete;
  if (ap.risk == 'external') return AcApAction.send;
  return AcApAction.approve;
}

class AcApprovalCard extends StatefulWidget {
  final AcApproval ap;
  final bool busy;
  final bool fromNotification;
  final DateTime? now;
  final VoidCallback onApprove, onReject;

  /// inbox 015: a delete / send is held this long after the tap, with Undo,
  /// before it reaches the server (the server cannot take a delete or a sent
  /// message back afterwards).
  final Duration holdFor;
  const AcApprovalCard(
      {super.key,
      required this.ap,
      required this.onApprove,
      required this.onReject,
      this.busy = false,
      this.fromNotification = false,
      this.now,
      this.holdFor = const Duration(seconds: 10)});

  @override
  State<AcApprovalCard> createState() => _AcApprovalCardState();
}

class _AcApprovalCardState extends State<AcApprovalCard> {
  Timer? _tick;
  int _left = 0; // seconds left in the Undo window; 0 = not holding

  AcApproval get ap => widget.ap;
  bool get busy => widget.busy;
  bool get fromNotification => widget.fromNotification;
  DateTime? get now => widget.now;
  VoidCallback get onReject => widget.onReject;

  @override
  void dispose() {
    _tick?.cancel();
    super.dispose();
  }

  void _approveTapped() {
    if (acApActionOf(ap) == AcApAction.approve || widget.holdFor <= Duration.zero) {
      widget.onApprove();
      return;
    }
    setState(() => _left = widget.holdFor.inSeconds.clamp(1, 600));
    _tick?.cancel();
    _tick = Timer.periodic(const Duration(seconds: 1), (tm) {
      if (!mounted) return tm.cancel();
      if (_left <= 1) {
        tm.cancel();
        setState(() => _left = 0);
        widget.onApprove();
      } else {
        setState(() => _left -= 1);
      }
    });
  }

  void _undo() {
    _tick?.cancel();
    setState(() => _left = 0);
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final s = Theme.of(context).colorScheme;
    final tt = Theme.of(context).textTheme;
    final expired = ap.expired(now ?? DateTime.now());
    // design-1-batch-a: a bare database number ("id: 42") tells a person
    // nothing; the title above already names the thing. Other lines stay.
    final shown = [
      for (final d in ap.details)
        if (!acIsRawIdKey(d.key)) d,
    ];
    final action = acApActionOf(ap);
    final to = ap.details
        .where((d) => d.key.trim().toLowerCase() == 'to')
        .map((d) => d.value)
        .firstOrNull ?? '';
    final approveLabel = switch (action) {
      AcApAction.delete => t.acApproveDelete,
      AcApAction.send => t.acApproveSend,
      AcApAction.approve => t.acApprove,
    };
    final approveIcon = switch (action) {
      AcApAction.delete => Icons.delete_outline_rounded,
      AcApAction.send => Icons.send_rounded,
      AcApAction.approve => Icons.check_rounded,
    };
    return Card(
      key: ValueKey('ac_approval_${ap.id}'),
      margin: const EdgeInsets.symmetric(vertical: Gap.sm),
      shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(Radii.lg),
          side: BorderSide(
              color: fromNotification ? s.primary : s.outlineVariant,
              width: fromNotification ? 2 : 1)),
      child: Padding(
        padding: const EdgeInsets.all(Gap.lg),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          if (fromNotification) ...[
            Text(t.acApFromNotif,
                style: AType.bodyMedium.copyWith(color: s.primary, fontWeight: FontWeight.w600)),
            const SizedBox(height: Gap.md),
          ],
          Wrap(spacing: Gap.sm, runSpacing: Gap.sm, children: [AcRiskChip(ap.risk)]),
          const SizedBox(height: Gap.md),
          Semantics(
              header: true,
              child: Text(ap.title, style: tt.titleMedium?.copyWith(fontWeight: FontWeight.w700))),
          // inbox 015: a send names exactly who receives it
          if (action == AcApAction.send && to.isNotEmpty) ...[
            const SizedBox(height: Gap.xs),
            Row(children: [
              Icon(Icons.person_outline_rounded, size: 18, color: s.onSurface),
              const SizedBox(width: Gap.xs),
              Expanded(
                  child: Text(t.acApSendTo(acDigits(to, acBn(context))),
                      key: ValueKey('ac_send_to_${ap.id}'),
                      style: AType.bodyMedium.copyWith(color: s.onSurface, fontWeight: FontWeight.w700))),
            ]),
          ],
          if (ap.goal.isNotEmpty) ...[
            const SizedBox(height: Gap.xs),
            Text(t.acApForGoal(ap.goal), style: AType.bodyMedium.copyWith(color: s.onSurfaceVariant)),
          ],
          if (ap.toolLabel.isNotEmpty) ...[
            const SizedBox(height: Gap.xs),
            Text(t.acApStep(ap.toolLabel), style: AType.bodyMedium.copyWith(color: s.onSurfaceVariant)),
          ],
          if (shown.isNotEmpty) ...[
            const SizedBox(height: Gap.md),
            Text(t.acApDetails, style: tt.labelLarge),
            const SizedBox(height: Gap.xs),
            Container(
              width: double.infinity,
              padding: const EdgeInsets.all(Gap.md),
              decoration: BoxDecoration(
                  color: s.surfaceContainerHighest,
                  borderRadius: BorderRadius.circular(Radii.md)),
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                for (final d in shown)
                  Padding(
                    padding: const EdgeInsets.symmetric(vertical: Gap.xxs),
                    child: Text('${d.key}: ${acDigits(d.value, acBn(context))}',
                        style: AType.bodyMedium.copyWith(color: s.onSurface)),
                  ),
              ]),
            ),
            if (ap.hasMasked) ...[
              const SizedBox(height: Gap.xs),
              Text(t.acApMaskedNote,
                  style: AType.bodySmall.copyWith(color: s.onSurfaceVariant)),
            ],
          ],
          const SizedBox(height: Gap.md),
          Row(children: [
            Icon(Icons.toll_rounded, size: 18, color: s.onSurfaceVariant),
            const SizedBox(width: Gap.xs),
            Expanded(
                child: Text(ap.credits > 0
                    ? t.acApCost(acNum(context, ap.credits))
                    : t.acApCostFree)),
          ]),
          const SizedBox(height: Gap.xs),
          Row(children: [
            Icon(expired ? Icons.timer_off_rounded : Icons.timer_outlined,
                size: 18, color: expired ? s.error : s.onSurfaceVariant),
            const SizedBox(width: Gap.xs),
            Expanded(
                child: Text(
                    expired ? t.acApExpired : t.acApExpires(acTime(context, ap.expiresAt)),
                    style: AType.bodyMedium.copyWith(color: expired ? s.error : null))),
          ]),
          const SizedBox(height: Gap.lg),
          // design-1-batch-a: the two answers as full-width buttons, Approve
          // first. inbox 015: a delete / send is a red button named by its
          // action ("Delete" / "Send") and waits 10 s with Undo.
          if (_left > 0) ...[
            Container(
              key: ValueKey('ac_hold_${ap.id}'),
              padding: const EdgeInsets.all(Gap.md),
              decoration: BoxDecoration(
                  color: s.ds.dangerBg, borderRadius: BorderRadius.circular(Radii.md)),
              child: Row(children: [
                Icon(Icons.timer_outlined, color: s.ds.dangerInk),
                const SizedBox(width: Gap.sm),
                Expanded(
                    child: Text(t.acHoldNote(acNum(context, _left)),
                        style: AType.bodyMedium.copyWith(color: s.ds.dangerInk))),
              ]),
            ),
            const SizedBox(height: Gap.sm),
            DsButton(
                buttonKey: ValueKey('ac_undo_${ap.id}'),
                onPressed: _undo,
                icon: Icons.undo_rounded,
                label: t.acHoldUndo,
                expand: true),
          ] else ...[
            action == AcApAction.approve
                ? DsButton(
                    buttonKey: ValueKey('ac_approve_${ap.id}'),
                    onPressed: expired ? null : _approveTapped,
                    busy: busy,
                    icon: approveIcon,
                    label: approveLabel,
                    expand: true)
                : DsButton.danger(
                    buttonKey: ValueKey('ac_approve_${ap.id}'),
                    onPressed: expired ? null : _approveTapped,
                    busy: busy,
                    icon: approveIcon,
                    label: approveLabel,
                    expand: true),
            const SizedBox(height: Gap.sm),
            DsButton.secondary(buttonKey: ValueKey('ac_reject_${ap.id}'), onPressed: busy ? null : onReject, icon: Icons.close_rounded, label: t.acReject, expand: true),
          ],
        ]),
      ),
    );
  }
}
