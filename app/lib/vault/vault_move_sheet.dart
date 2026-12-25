// vault-phone-first (owner decision 017) — the "move my documents to this
// phone" prompt, the delete-confirm dialog, the done note and the backup
// passphrase dialog. Design: owner_actions/mockups/77_vault_move_* — owner
// YES (inbox 027) with conditions: backup offered FIRST with a plain warning,
// "move without backup" still possible; the delete button in the danger
// style; a server copy goes only after the user's own confirm here.
import 'dart:async';

import 'package:flutter/material.dart';

import '../ds/ds.dart';
import '../l10n/app_localizations.dart';
import '../theme.dart' show AType, Gap;
import '../widgets/app_sheet.dart';
import '../widgets/ladder_common.dart' show fmtInt;
import 'vault_backup.dart' show kVaultPassphraseMin;

/// What the user picked on the prompt.
enum VaultMoveChoice { move, backupThenMove, withoutBackup }

/// The prompt. null = "Not now". With the backup OFF the backup is offered
/// FIRST, under a plain warning; "move without backup" stays possible.
Future<VaultMoveChoice?> showVaultMoveSheet(BuildContext context, {required int count, required bool backupOn}) {
  return showAppSheet<VaultMoveChoice>(
    context: context,
    isScrollControlled: true,
    showDragHandle: true,
    builder: (ctx) => StatefulBuilder(
      builder: (ctx, _) {
        final t = AppLocalizations.of(ctx);
        final ds = Theme.of(ctx).colorScheme.ds;
        return SingleChildScrollView(
          key: const Key('vault_move_sheet'),
          padding: const EdgeInsets.fromLTRB(Gap.lg, 0, Gap.lg, Gap.lg),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Container(
                    width: 44,
                    height: 44,
                    decoration: BoxDecoration(
                      color: ds.primarySoft,
                      borderRadius: BorderRadius.circular(DsRadius.card),
                    ),
                    child: Icon(Icons.phone_android_rounded, color: ds.primaryInk),
                  ),
                  const SizedBox(width: Gap.md),
                  Expanded(
                    child: Text(t.vpfMoveTitle, style: AType.titleLarge.copyWith(fontWeight: FontWeight.w800)),
                  ),
                ],
              ),
              const SizedBox(height: Gap.md),
              Text(t.vpfMoveBody(fmtInt(ctx, count)), style: AType.bodyMedium),
              const SizedBox(height: Gap.sm),
              for (final (icon, line) in [
                (Icons.lock_rounded, t.vpfMovePoint1),
                (Icons.wifi_off_rounded, t.vpfMovePoint2),
                (Icons.verified_user_rounded, t.vpfMovePoint3),
              ])
                Padding(
                  padding: const EdgeInsets.only(top: Gap.xs),
                  child: Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Icon(icon, size: 18, color: ds.primaryInk),
                      const SizedBox(width: Gap.sm),
                      Expanded(child: Text(line, style: AType.bodyMedium)),
                    ],
                  ),
                ),
              const SizedBox(height: Gap.md),
              if (!backupOn) ...[
                Container(
                  key: const Key('vault_move_no_backup_warn'),
                  padding: const EdgeInsets.all(Gap.md),
                  decoration: BoxDecoration(
                    color: ds.dangerBg,
                    border: Border.all(color: ds.dangerBorder),
                    borderRadius: BorderRadius.circular(DsRadius.card),
                  ),
                  child: Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Icon(Icons.warning_amber_rounded, color: ds.dangerInk),
                      const SizedBox(width: Gap.sm),
                      Expanded(
                        child: Text(t.vpfMoveBackupSub, style: AType.bodyMedium.copyWith(color: ds.dangerInk)),
                      ),
                    ],
                  ),
                ),
                const SizedBox(height: Gap.md),
                DsButton(
                  buttonKey: const Key('vault_move_with_backup'),
                  label: t.vpfMoveBackup,
                  icon: Icons.cloud_done_rounded,
                  expand: true,
                  onPressed: () => Navigator.pop(ctx, VaultMoveChoice.backupThenMove),
                ),
                const SizedBox(height: Gap.sm),
                DsButton.secondary(
                  buttonKey: const Key('vault_move_without_backup'),
                  label: t.vpfMoveWithoutBackup,
                  icon: Icons.phone_android_rounded,
                  expand: true,
                  onPressed: () => Navigator.pop(ctx, VaultMoveChoice.withoutBackup),
                ),
              ] else
                DsButton(
                  buttonKey: const Key('vault_move_now'),
                  label: t.vpfMoveNow,
                  icon: Icons.download_rounded,
                  expand: true,
                  onPressed: () => Navigator.pop(ctx, VaultMoveChoice.move),
                ),
              const SizedBox(height: Gap.xs),
              SizedBox(
                width: double.infinity,
                child: TextButton(
                  key: const Key('vault_move_not_now'),
                  onPressed: () => Navigator.pop(ctx),
                  child: Text(t.vpfNotNow),
                ),
              ),
            ],
          ),
        );
      },
    ),
  );
}

/// The user's OWN confirm before any server copy is deleted. true = delete.
Future<bool> showVaultDeleteServerDialog(BuildContext context, {required int count, required bool backupOn}) async {
  final ok = await showDialog<bool>(
    context: context,
    barrierDismissible: false,
    builder: (ctx) {
      final t = AppLocalizations.of(ctx);
      return AlertDialog(
        key: const Key('vault_move_delete_dialog'),
        scrollable: true,
        title: Text(t.vpfDeleteTitle),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(t.vpfDeleteBody(fmtInt(ctx, count))),
            if (!backupOn) ...[
              const SizedBox(height: Gap.sm),
              Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Icon(Icons.info_outline_rounded, size: 18),
                  const SizedBox(width: Gap.xs),
                  Expanded(child: Text(t.vpfDeleteNoBackupWarn, style: AType.bodySmall)),
                ],
              ),
            ],
          ],
        ),
        actions: [
          TextButton(
            key: const Key('vault_move_keep'),
            onPressed: () => Navigator.pop(ctx, false),
            child: Text(t.vpfKeepForNow),
          ),
          // owner 027: the destructive action in the app's danger style
          // (DsButton.danger = dangerFill / onDangerFill, AA in light + dark)
          DsButton.danger(
            buttonKey: const Key('vault_move_delete_yes'),
            label: t.vpfDeleteYes,
            icon: Icons.delete_forever_rounded,
            onPressed: () => Navigator.pop(ctx, true),
          ),
        ],
      );
    },
  );
  return ok == true;
}

/// After the server said "deleted": tell the user plainly.
Future<void> showVaultMovedDoneDialog(
  BuildContext context, {
  required int deleted,
  required bool backupOn,
  int failed = 0,
}) {
  return showDialog<void>(
    context: context,
    builder: (ctx) {
      final t = AppLocalizations.of(ctx);
      return AlertDialog(
        key: const Key('vault_move_done_dialog'),
        scrollable: true,
        icon: const Icon(Icons.check_circle_rounded),
        title: Text(t.vpfDoneTitle),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(backupOn ? t.vpfDeletedDoneBackup(fmtInt(ctx, deleted)) : t.vpfDeletedDone(fmtInt(ctx, deleted))),
            if (failed > 0) ...[
              const SizedBox(height: Gap.sm),
              Text(t.vpfMoveFailedSome(fmtInt(ctx, failed)), style: AType.bodySmall),
            ],
          ],
        ),
        actions: [FilledButton(onPressed: () => Navigator.pop(ctx), child: Text(t.ok))],
      );
    },
  );
}

/// Runs [work] behind a progress dialog the user cannot dismiss by accident.
Future<T> runVaultMoveProgress<T>(
  BuildContext context,
  int total,
  Future<T> Function(void Function(int done, int total) progress) work,
) async {
  final done = ValueNotifier<int>(0);
  final nav = Navigator.of(context);
  unawaited(
    showDialog<void>(
      context: context,
      barrierDismissible: false,
      builder: (ctx) {
        final t = AppLocalizations.of(ctx);
        return PopScope(
          canPop: false,
          child: AlertDialog(
            key: const Key('vault_move_progress'),
            content: ValueListenableBuilder<int>(
              valueListenable: done,
              builder: (ctx, d, _) => Row(
                children: [
                  const SizedBox(width: 24, height: 24, child: CircularProgressIndicator(strokeWidth: 2.5)),
                  const SizedBox(width: Gap.md),
                  Expanded(child: Text(t.vpfMoving(fmtInt(ctx, d), fmtInt(ctx, total)))),
                ],
              ),
            ),
          ),
        );
      },
    ),
  );
  try {
    return await work((d, _) => done.value = d);
  } finally {
    nav.pop();
    done.dispose();
  }
}

/// Choose the backup passphrase (twice). null = cancelled.
Future<String?> showVaultPassphraseDialog(BuildContext context, {bool restore = false}) {
  final a = TextEditingController(), b = TextEditingController();
  String? err;
  return showDialog<String>(
    context: context,
    builder: (ctx) => StatefulBuilder(
      builder: (ctx, setD) {
        final t = AppLocalizations.of(ctx);
        return AlertDialog(
          key: const Key('vault_pass_dialog'),
          scrollable: true,
          title: Text(restore ? t.vpfRestoreTitle : t.vpfPassTitle),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(restore ? t.vpfRestoreBody : t.vpfPassBody, style: AType.bodyMedium),
              const SizedBox(height: Gap.md),
              TextField(
                key: const Key('vault_pass_1'),
                controller: a,
                obscureText: true,
                autocorrect: false,
                enableSuggestions: false,
                decoration: InputDecoration(labelText: t.vpfPassLabel),
              ),
              if (!restore) ...[
                const SizedBox(height: Gap.sm),
                TextField(
                  key: const Key('vault_pass_2'),
                  controller: b,
                  obscureText: true,
                  autocorrect: false,
                  enableSuggestions: false,
                  decoration: InputDecoration(labelText: t.vpfPassAgain),
                ),
              ],
              if (err != null) ...[
                const SizedBox(height: Gap.sm),
                Text(err!, style: AType.bodySmall.copyWith(color: Theme.of(ctx).colorScheme.ds.dangerInk)),
              ],
            ],
          ),
          actions: [
            TextButton(onPressed: () => Navigator.pop(ctx), child: Text(t.cancel)),
            FilledButton(
              key: const Key('vault_pass_ok'),
              onPressed: () {
                final p = a.text;
                if (p.trim().length < kVaultPassphraseMin) {
                  setD(() => err = t.vpfPassShort);
                  return;
                }
                if (!restore && p != b.text) {
                  setD(() => err = t.vpfPassMismatch);
                  return;
                }
                Navigator.pop(ctx, p);
              },
              child: Text(restore ? t.vpfRestoreNow : t.vpfBackupTurnOn),
            ),
          ],
        );
      },
    ),
  );
}

/// Turning the backup off: keep or delete the server copies. null = cancel.
Future<bool?> showVaultBackupOffDialog(BuildContext context) {
  return showDialog<bool>(
    context: context,
    builder: (ctx) {
      final t = AppLocalizations.of(ctx);
      return AlertDialog(
        key: const Key('vault_backup_off_dialog'),
        scrollable: true,
        title: Text(t.vpfOffTitle),
        content: Text(t.vpfOffBody),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx), child: Text(t.cancel)),
          TextButton(
            key: const Key('vault_backup_off_keep'),
            onPressed: () => Navigator.pop(ctx, false),
            child: Text(t.vpfOffKeep),
          ),
          FilledButton(
            key: const Key('vault_backup_off_delete'),
            onPressed: () => Navigator.pop(ctx, true),
            child: Text(t.vpfOffDelete),
          ),
        ],
      );
    },
  );
}
