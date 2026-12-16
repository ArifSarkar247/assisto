import '../ads/ad_banner_slot.dart' show AdBannerSlot;
import '../notiflisten/ai_reply_notif_screens.dart' show openAiReplyNotifSettings; // ai-reply-notif
import '../feature_flags.dart' show FeatureFlags; // feature-flags
import 'dart:io';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:path_provider/path_provider.dart';
import 'package:open_filex/open_filex.dart';
import 'package:intl/intl.dart';

import '../state.dart';
import '../admin_flags_api.dart';
import '../config.dart';
import '../models.dart';
import '../services/home_widget_service.dart';
import '../messenger_admin_api.dart';
import '../l10n/app_localizations.dart';
import '../widgets/elderly_mode.dart';
import '../widgets/settings_language.dart';
import '../widgets/settings_voice.dart';
import '../widgets/settings_theme.dart';
import '../widgets/account_mode_ui.dart' show AccountModeSettingsTile; // acctmode
import '../widgets/settings_autonomy.dart';
import '../widgets/founder_badge.dart';
import '../feedback/feedback_sheet.dart';
import 'owner_analytics_screen.dart';
import 'name_about_screen.dart';
import 'about_screen.dart';
import 'subscriptions_screen.dart';
import 'battery_guidance_screen.dart';
import 'ring_checklist_screen.dart'; // ring-everywhere
import 'missing/missing_optin_screen.dart'; // missing
import 'in_progress_screen.dart';
import 'legal_screen.dart';
import 'messenger/admin_moderation_screen.dart';
import 'messenger/admin_users_screen.dart';
import 'admin/cost_flags_screen.dart';
import 'admin/server_address_screen.dart';
import 'admin/owner_pnl_screen.dart';
import 'admin/discover_manager_screen.dart';
import 'credits_screen.dart';
import 'otp/email_verify_screen.dart'; // smsotp
import 'account_security_screen.dart'; // recovery
import '../otp_api.dart' show ApiOtpBackend; // smsotp
import '../push/push_settings_screen.dart';
import '../widgets/storage_meter.dart';
import 'messenger/moderation_policy_screen.dart';
import 'messenger/messenger_profile_screen.dart';
import 'blood/blood_donor_entry.dart'; // finish1
import '../widgets/msgr_avatar.dart';
// Wave-D batch-4: Action Center (replaces the old audit tile target) + Offline.
import 'action_center_screen.dart';
import 'offline_status_screen.dart';
import '../widgets/offline_strings.dart';
// Section-21 support surfaces: in-app update check (#180) + support center (#181).
import 'app_update_screen.dart';
import 'support_center_screen.dart';
import '../halaladz/halaladz_tile.dart'; // halaladz
// Section-20 advanced: accessibility mode (#200) + digital security check-up (#198).
import 'accessibility_mode_screen.dart';
import 'trust_page_screen.dart';
import 'encrypted_backup_screen.dart';
import 'security_checkup_screen.dart';
import 'delete_account_screen.dart';
import 'voice_assistant_settings_screen.dart';
import '../ds/ds.dart';
import '../theme.dart';
import '../feature_gates.dart' show kMedicalFeaturesAllowed;
import '../ads/ad_privacy_tile.dart';
import 'fall_detect_screen.dart';
import '../perf/low_data.dart' show LowDataTile; // faststart
import '../notiflisten/callmoney_screens.dart'; // callmoney
import '../services/action_feedback.dart'; // db1
import '../services/data_export.dart'; // framebar
import '../play_update.dart'; // framebar
import '../api.dart' show ApiException; // framebar
import 'offers_screens.dart' show OffersSettingsScreen; // p2-money
import '../feature_gates.dart' show kSourcePermissionsEnforced; // f6


/// m2-reality: flip to true once the server-address override is actually
/// applied by AppConfig (see the hidden tile below).
const bool _kServerSwapWired = false;

class SettingsScreen extends StatelessWidget {
  const SettingsScreen({super.key});

  /// framebar: the JSON export goes to the share sheet (Files / Drive /
  /// email) — before, it sat in the app's private folder the user could
  /// never open, behind a raw-JSON dialog.
  Future<void> _export(BuildContext context) async {
    final app = context.read<AppState>();
    final messenger = ScaffoldMessenger.of(context);
    final t = AppLocalizations.of(context);
    try {
      final ok = await DataExport.run(app.api.exportRaw,
          subject: t.fbExportShareSubject);
      messenger.showSnackBar(SnackBar(
          content: Text(ok ? t.fbExportReady : t.fbExportShareFailed)));
    } catch (e) {
      messenger.showSnackBar(SnackBar(
          content: Text(e is ApiException ? t.qaActionFailed : t.otpErrNetwork)));
    }
  }

  Future<void> _downloadOpen(BuildContext context, String path, String filename) async {
    final app = context.read<AppState>();
    final messenger = ScaffoldMessenger.of(context);
    try {
      final bytes = await app.api.getBytes(path);
      final dir = await getTemporaryDirectory();
      final f = File('${dir.path}/$filename');
      await f.writeAsBytes(bytes);
      await OpenFilex.open(f.path);
    } catch (e) {
      messenger.showSnackBar(SnackBar(content: Text(AppLocalizations.of(context).qaActionFailed)));
    }
  }

  Future<void> _invite(BuildContext context) async {
    final app = context.read<AppState>();
    try {
      final inv = await app.api.invite();
      if (!context.mounted) return;
      showDialog(context: context, builder: (_) => AlertDialog(
        scrollable: true, // insets: 200% text / keyboard
        title: Text(AppLocalizations.of(context).inviteCodeTitle),
        content: Column(mainAxisSize: MainAxisSize.min, children: [
          SelectableText(inv['code'] ?? '',
              style: AType.headlineMedium.copyWith(fontWeight: FontWeight.bold)),
          const SizedBox(height: Gap.sm),
          Text(AppLocalizations.of(context).peopleJoinedCount(inv['invited'] ?? 0)),
          const SizedBox(height: Gap.sm),
          SelectableText(inv['share_text'] ?? '', textAlign: TextAlign.center),
        ]),
        actions: [TextButton(onPressed: () => Navigator.pop(context), child: Text(AppLocalizations.of(context).ok))]));
    } catch (e) {
      showActionFailed(context, 'settings.invite', e); // db1
    }
  }

  // The old one-tap instant delete is gone. Everything now routes through the
  // secure, multi-factor, cancellable, theft-safe DeleteAccountScreen (which
  // schedules a Play-compliant 7-day-grace deletion server-side and never
  // calls AppState.deleteAccount()'s instant local wipe).
  void _deleteAccount(BuildContext context) {
    Navigator.push(context,
        MaterialPageRoute(builder: (_) => const DeleteAccountScreen()));
  }

  @override
  Widget build(BuildContext context) {
    final app = context.watch<AppState>();
    final t = AppLocalizations.of(context);
    final u = app.user;
    // framebar: Play's update prompt lives HERE (once per app run), never on
    // the home screen. No-op off the Play build / when nothing is waiting.
    WidgetsBinding.instance
        .addPostFrameCallback((_) => PlayUpdate.promptIfAvailable());
    return Scaffold(
      // banners-everywhere (owner 26 Oct): one bottom banner, Free only
      bottomNavigationBar: const AdBannerSlot(screen: 'settings'),
      appBar: AppBar(title: Text(t.settingsTitle)),
      body: ListView(
        children: [
          // Pending-deletion banner (secure delete flow). If an account
          // deletion is scheduled, surface a "this wasn't me" entry point at the
          // very TOP so the owner can cancel during the grace period.
          _DeletePendingBanner(),
          // Prominent profile card at the very TOP (OWNER UI FIX v2 §4) — the
          // profile card was removed from the sidebar; it lives here and in the
          // Messenger hub-settings. It now opens the ADVANCED profile editor
          // (photo / name / bio / phone / per-field privacy) — SPEC v2.1 §21,
          // #98 — instead of the info-only "About the name" screen.
          Padding(
            padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.lg, Gap.lg, Gap.sm),
            child: Card(
              clipBehavior: Clip.antiAlias,
              child: ListTile(
                contentPadding:
                    const EdgeInsets.symmetric(horizontal: Gap.lg, vertical: 10),
                leading: MsgrAvatar(
                  name: u?.name ?? '',
                  photoUrl: u?.photoUrl ?? '',
                  radius: 28,
                ),
                title: Text(
                    u?.name.isNotEmpty == true
                        ? u!.name
                        : AppLocalizations.of(context).you,
                    style: AType.titleMedium.copyWith(fontWeight: FontWeight.w700),
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis),
                subtitle: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Text(
                        [u?.phone, u?.email]
                            .where((e) => e != null && e.isNotEmpty)
                            .join(' · '),
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis),
                    // f1-founders: owner-granted Founding Member badge.
                    if (u?.isFounder == true) ...[
                      const SizedBox(height: 6),
                      const FounderBadge(dense: true),
                    ],
                  ],
                ),
                trailing: const Icon(Icons.edit_rounded),
                onTap: () => Navigator.push(
                    context,
                    MaterialPageRoute(
                        builder: (_) => const MessengerProfileScreen())),
              ),
            ),
          ),
          // finish1 (owner final 2 Nov): "I am a blood donor" (flag blood_donors)
          const BloodDonorSwitchTile(),
          DsGroup(children: [
            const SettingsLanguageSection(),
          ]),
          DsGroup(children: [
            // Settings -> Voice: the only voice-language override (Auto default).
            const SettingsVoiceSection(),
          ]),
          DsGroup(children: [
            const SettingsThemeSection(),
            // faststart (owner 10 Nov): Low-data mode (pictures + calls)
            const LowDataTile(),
          ]),
          DsGroup(children: [
            // acctmode (owner 2 Nov): accounts mode personal / business / both —
            // changes only which money/business modules the menu lists.
            if (FeatureFlags.instance.isOn('money') &&
                FeatureFlags.instance.isOn('business'))
              const AccountModeSettingsTile(),
            // Elderly simple-mode toggle (SPEC §29). Sits near Appearance/Safety
            // (accessibility). Turning ON runs the parent-permission gate + an
            // enter confirm; OFF runs an exit confirm. Popping to root makes the
            // root route-swap re-resolve so the new home shows immediately.
            ElderlyModeTile(
              onChanged: (_) =>
                  Navigator.of(context).popUntil((r) => r.isFirst),
            ),
            // #200 True accessibility mode — large text, high contrast, reduce
            // motion, simplified layout, screen-reader hints, haptics. Sits in the
            // accessibility cluster next to Elderly simple-mode.
            ListTile(
              leading: const Icon(Icons.accessibility_new_rounded),
              title: Text(t.a11yTitle),
              subtitle: Text(t.a11yTileSub),
              onTap: () => Navigator.push(context,
                  MaterialPageRoute(builder: (_) => const AccessibilityModeScreen())),
            ),
            // a6: push — Notifications & calls (delivery status, permission,
            // Android 14 full-screen calls, battery hint).
            ListTile(
              leading: const Icon(Icons.notifications_active_rounded),
              title: Text(t.pushSetTitle),
              subtitle: Text(t.pushSetTileSub),
              onTap: () => Navigator.push(context,
                  MaterialPageRoute(builder: (_) => const PushSettingsScreen())),
            ),
            // Part 3: Assisto Voice — default digital assistant, optional
            // "Hey Assisto" wake word (off by default), spoken replies.
            if (FeatureFlags.instance.isOn('voice_assistant')) // feature-flags
            ListTile(
              leading: const Icon(Icons.graphic_eq_rounded),
              title: Text(t.vaSettingsTitle),
              subtitle: Text(t.vaSettingsTileSub),
              onTap: () => Navigator.push(context,
                  MaterialPageRoute(builder: (_) => const VoiceAssistantSettingsScreen())),
            ),
            // callmoney: after-call note + money from notifications (consent first)
            if (FeatureFlags.instance.isOn('reminders') || FeatureFlags.instance.isOn('money'))
            ListTile(
              key: const ValueKey('cmn_settings_tile'),
              leading: const Icon(Icons.notifications_active_rounded),
              title: Text(t.clnSettingsTitle),
              subtitle: Text(t.clnSettingsTileSub),
              onTap: () => Navigator.push(context,
                  MaterialPageRoute(builder: (_) => const CallMoneySettingsScreen())),
            ),
            // ai-reply-notif: suggested replies in chat notifications (consent first)
            if (FeatureFlags.instance.isOn('ai_reply_notif'))
            ListTile(
              key: const ValueKey('arn_settings_tile'),
              leading: const Icon(Icons.quickreply_rounded),
              title: Text(t.arnTitle),
              subtitle: Text(t.arnTileSub),
              onTap: () => openAiReplyNotifSettings(context),
            ),
          ]),
          DsGroup(children: [
            const _SafetySection(),
            // #198 Digital security check-up — a guided self-audit + security
            // score. Lives with Safety (protection) settings.
            ListTile(
              leading: const Icon(Icons.verified_user_rounded),
              title: Text(t.secTitle),
              subtitle: Text(t.secTileSub),
              onTap: () => Navigator.push(context,
                  MaterialPageRoute(builder: (_) => const SecurityCheckupScreen())),
            ),
            // recovery (owner Part 8): phone + email, password, signed-in
            // devices, "this was not me", family confirmations.
            ListTile(
              key: const Key('settings-account-security'),
              leading: const Icon(Icons.manage_accounts_rounded),
              title: Text(t.acsecTitle),
              subtitle: Text(t.acsecTileSub),
              onTap: () => Navigator.push(context,
                  MaterialPageRoute(builder: (_) => const AccountSecurityScreen())),
            ),
            // smsotp: a verified email = backup for sign-in codes when SMS fails
            ListTile(
              key: const Key('settings-email-codes'),
              leading: const Icon(Icons.alternate_email_rounded),
              title: Text(t.smsotpEmailTile),
              subtitle: Text(t.smsotpEmailTileSub),
              onTap: () => Navigator.push(
                  context,
                  MaterialPageRoute(
                      builder: (_) => EmailVerifyScreen(
                          backend: ApiOtpBackend(context.read<AppState>().api)))),
            ),
            // #201 Trust / proof page — the app's honest integrity statement
            // (what Assisto does and never does). Lives with the safety/trust tiles.
            ListTile(
              leading: const Icon(Icons.shield_rounded),
              title: Text(t.trustTitle),
              subtitle: Text(t.trustTileSub),
              onTap: () => Navigator.push(context,
                  MaterialPageRoute(builder: (_) => const TrustPageScreen())),
            ),
          ]),
          DsGroup(children: [
            const SettingsAutonomySection(),
          ]),
          DsGroup(children: [
            // Wave-D batch-4: the audit-log tile now opens the ADVANCED Action
            // Center (Pending approvals + Done/audit log, autonomy-tied). The
            // Action Center's Done tab reads the same GET /audit source the old
            // AuditScreen used, so this is a strict superset — no lost function.
            ListTile(
              leading: const Icon(Icons.receipt_long_rounded),
              title: Text(AppLocalizations.of(context).auditLogTile),
              onTap: () => Navigator.push(context,
                  MaterialPageRoute(builder: (_) => const ActionCenterScreen())),
            ),
            ListTile(
              leading: const Icon(Icons.cloud_off_rounded),
              title: Text(oStr(context, 'offTitle')),
              subtitle: Text(oStr(context, 'offAvailableOffline')),
              onTap: () => Navigator.push(context,
                  MaterialPageRoute(builder: (_) => const OfflineStatusScreen())),
            ),
            // e2e-51-38: owner analytics is the OWNER's dashboard — the entry
            // is shown only when the server says this account is the owner
            // (fail-closed probe); everyone else never sees it
            _OwnerOnly(
              child: ListTile(
                key: const ValueKey('settings_owner_analytics'),
                leading: const Icon(Icons.insights_rounded),
                title: Text(AppLocalizations.of(context).analyticsTitle),
                onTap: () => Navigator.push(context,
                    MaterialPageRoute(builder: (_) => const OwnerAnalyticsScreen())),
              ),
            ),
            ListTile(
              leading: const Icon(Icons.badge_rounded),
              title: Text(AppLocalizations.of(context).nameAboutTitle),
              onTap: () => Navigator.push(context,
                  MaterialPageRoute(builder: (_) => const NameAboutScreen())),
            ),
            ListTile(
              leading: const Icon(Icons.download_rounded),
              title: Text(AppLocalizations.of(context).exportDataTile),
              subtitle: Text(AppLocalizations.of(context).exportDataSubtitle),
              onTap: () => _export(context),
            ),
            // #197 Encrypted backup & phone transfer — passphrase-encrypted bundle
            // (reuses the SoftwareE2E crypto); local works no-key, Drive = seam.
            ListTile(
              leading: const Icon(Icons.enhanced_encryption_rounded),
              title: Text(AppLocalizations.of(context).bkTitle),
              subtitle: Text(AppLocalizations.of(context).bkTileSub),
              onTap: () => Navigator.push(context,
                  MaterialPageRoute(builder: (_) => const EncryptedBackupScreen())),
            ),
            ListTile(
              leading: const Icon(Icons.table_chart_rounded),
              title: Text(AppLocalizations.of(context).exportExcelTile),
              onTap: () => _downloadOpen(context, '/export/excel', 'assisto-export.xlsx'),
            ),
            ListTile(
              leading: const Icon(Icons.picture_as_pdf_rounded),
              title: Text(AppLocalizations.of(context).exportPdfTile),
              onTap: () => _downloadOpen(context, '/export/pdf', 'assisto-export.pdf'),
            ),
          ]),
          DsGroup(children: [
            // Business Model Build 3 — credits + an always-visible storage meter.
            ListTile(
              leading: const Icon(Icons.bolt_rounded),
              title: Text(t.creditsTitle),
              subtitle: Text(t.creditsSettingsSub),
              onTap: () => Navigator.push(context,
                  MaterialPageRoute(builder: (_) => const CreditsScreen())),
            ),
            Padding(
              padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.xs, Gap.lg, Gap.sm),
              child: StorageMeter(
                onBuyStorage: () => Navigator.push(context,
                    MaterialPageRoute(builder: (_) => const CreditsScreen())),
              ),
            ),
            // p2-money: brand offers by interest (categories, mute brands,
            // offer notifications max N/day).
            if (FeatureFlags.instance.isOn('offers')) // feature-flags
            ListTile(
              key: const Key('settings-offers'),
              leading: const Icon(Icons.local_offer_rounded),
              title: Text(t.p2OffersTitle),
              subtitle: Text(t.p2OffersSettingsSub),
              onTap: () => Navigator.push(context,
                  MaterialPageRoute(builder: (_) => const OffersSettingsScreen())),
            ),
            // missing: nearby safety alerts opt-in (Missing person alert)
            if (FeatureFlags.instance.isOn('missing_alert')) // feature-flags
            ListTile(
              key: const Key('settings-nearby-alerts'),
              leading: const Icon(Icons.person_search_rounded),
              title: Text(t.maOptinTitle),
              subtitle: Text(t.maOptinSettingsSub),
              onTap: () => Navigator.push(context,
                  MaterialPageRoute(builder: (_) => const MissingOptinScreen())),
            ),
            if (FeatureFlags.instance.isOn('subscriptions')) // feature-flags
            ListTile(
              leading: const Icon(Icons.autorenew_rounded),
              title: Text(t.subscriptions),
              subtitle: Text(t.subscriptionsHint),
              onTap: () => Navigator.push(context,
                  MaterialPageRoute(builder: (_) => const SubscriptionsScreen())),
            ),
            // ring-everywhere: the call ring checklist (badge while missing)
            ListTile(
              key: const Key('settings-ring-check'),
              leading: const RingCheckBadge(child: Icon(Icons.ring_volume_rounded)),
              title: Text(AppLocalizations.of(context).ringCheckTitle),
              subtitle: Text(AppLocalizations.of(context).ringCheckTileSub),
              onTap: () => Navigator.push(context,
                  MaterialPageRoute(builder: (_) => const RingChecklistScreen())),
            ),
            ListTile(
              leading: const Icon(Icons.battery_charging_full_rounded),
              title: Text(AppLocalizations.of(context).oemGuideTitle),
              subtitle: Text(AppLocalizations.of(context).oemGuideTileSub),
              onTap: () => Navigator.push(context,
                  MaterialPageRoute(builder: (_) => const BatteryGuidanceScreen())),
            ),
            // #196 Home-screen widget — enable/disable the native AppWidget that
            // shows the next reminder + today's count. Self-contained; a failure
            // never breaks Settings.
            const _HomeWidgetTile(),
            // f6 (no showpieces): saved on the server but no ingest path checks
            // these switches yet, so the tile is hidden (feature_gates.dart).
            if (kSourcePermissionsEnforced)
            ListTile(
              leading: const Icon(Icons.tune_rounded),
              title: Text(AppLocalizations.of(context).inputSourcePermissions),
              subtitle: Text(AppLocalizations.of(context).inputSourceSubtitle),
              onTap: () => Navigator.push(context,
                  MaterialPageRoute(builder: (_) => SourcesScreen())),
            ),
            ListTile(
              leading: const Icon(Icons.pending_actions_rounded),
              title: Text(AppLocalizations.of(context).inProgress),
              onTap: () => Navigator.push(context,
                  MaterialPageRoute(builder: (_) => const InProgressScreen())),
            ),
          ]),
          DsGroup(children: [
            _MsgrSettingsSection(),
          ]),
          DsGroup(children: [
            ListTile(
              leading: const Icon(Icons.gavel_rounded),
              title: Text(AppLocalizations.of(context).legalTitle),
              onTap: () => Navigator.push(context,
                  MaterialPageRoute(builder: (_) => const LegalScreen())),
            ),
            // L3: Google UMP "Ad privacy choices" — renders nothing unless UMP
            // says the privacy-options entry point is required.
            const AdPrivacyTile(),
            // f1-founders: Send feedback / report a problem — a sheet over
            // this screen (screenshot captured first, removable).
            ListTile(
              key: const Key('settings-feedback'),
              leading: const Icon(Icons.rate_review_rounded),
              title: Text(t.fbTile),
              subtitle: Text(t.fbTileSub),
              onTap: () => FeedbackSheet.open(context, route: 'settings'),
            ),
            // halaladz: Link HalalAdz account (drawn only when the server has it on)
            const HalalAdzSettingsTile(),
            ListTile(
              leading: const Icon(Icons.support_agent_rounded),
              title: Text(AppLocalizations.of(context).supportReportTile),
              onTap: () => Navigator.push(context,
                  MaterialPageRoute(builder: (_) => const SupportCenterScreen())),
            ),
            // l1-launch: no self-update tile in the Google Play build.
            // staging: the test app updates through App Tester only.
            if (!AppConfig.playStore && !AppConfig.staging)
            ListTile(
              leading: const Icon(Icons.system_update_rounded),
              title: Text(AppLocalizations.of(context).updateTile),
              subtitle: Text(AppLocalizations.of(context).updateTileSubtitle),
              onTap: () => Navigator.push(context,
                  MaterialPageRoute(builder: (_) => const AppUpdateScreen())),
            ),
            ListTile(
              leading: const Icon(Icons.card_giftcard_rounded),
              title: Text(AppLocalizations.of(context).inviteFriendsTile),
              onTap: () => _invite(context),
            ),
            ListTile(
              leading: Icon(Icons.delete_forever_rounded,
                  color: Theme.of(context).colorScheme.error),
              title: Text(AppLocalizations.of(context).delAcctTile,
                  style: Theme.of(context).textTheme.bodyLarge?.copyWith(color: Theme.of(context).colorScheme.error)),
              subtitle: Text(AppLocalizations.of(context).delAcctTileSub),
              onTap: () => _deleteAccount(context),
            ),
          ]),
          DsGroup(children: [
            ListTile(
              leading: const Icon(Icons.logout_rounded),
              title: Text(AppLocalizations.of(context).logout),
              onTap: () => app.logout(),
            ),
          ]),
          Padding(
            padding: EdgeInsets.all(Gap.lg),
            child: Text(
              AppLocalizations.of(context).privacyNotice,
              style: AType.bodySmall.copyWith(color: Theme.of(context).colorScheme.ds.muted),
            ),
          ),
          // Version info lives ONLY here, deep in Settings → About (owner rule:
          // nothing version-related on the home screen, sidebar, or elsewhere).
          ListTile(
            leading: const Icon(Icons.info_outline_rounded),
            title: Text(AppLocalizations.of(context).aboutTitle),
            trailing: const Icon(Icons.chevron_right_rounded),
            onTap: () => Navigator.of(context).push(
              MaterialPageRoute(builder: (_) => const AboutScreen()),
            ),
          ),
          const SizedBox(height: Gap.xl),
        ],
      ),
    );
  }
}

/// Top-of-Settings banner that appears ONLY when an account deletion is
/// scheduled (secure delete flow). It one-taps into [DeleteAccountScreen]'s
/// pending state where the owner can cancel ("this wasn't me") before the
/// grace period ends. Self-contained + crash-guarded: any error renders
/// nothing, so it can never break Settings.
class _DeletePendingBanner extends StatefulWidget {
  @override
  State<_DeletePendingBanner> createState() => _DeletePendingBannerState();
}

class _DeletePendingBannerState extends State<_DeletePendingBanner> {
  DateTime? _effectiveAt;
  bool _pending = false;

  @override
  void initState() {
    super.initState();
    _check();
  }

  Future<void> _check() async {
    try {
      final st = await context.read<AppState>().api.accountDeleteStatus();
      if (!mounted) return;
      if ('${st['state']}' == 'pending') {
        setState(() {
          _pending = true;
          _effectiveAt = DateTime.tryParse('${st['effective_at']}')?.toLocal();
        });
      }
    } catch (_) {
      // ignore — banner simply does not show.
    }
  }

  @override
  Widget build(BuildContext context) {
    if (!_pending) return const SizedBox.shrink();
    final t = AppLocalizations.of(context);
    final when = _effectiveAt == null
        ? ''
        : DateFormat.yMMMMd(Localizations.localeOf(context).toLanguageTag())
            .format(_effectiveAt!);
    return Padding(
      padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.md, Gap.lg, 0),
      child: DsSurface(color: AssistoTokens.of(context).warning.withValues(alpha: 0.14),
        padding: EdgeInsets.zero,
        child: ListTile(
          leading: Icon(Icons.schedule_rounded, color: AssistoTokens.of(context).warning),
          title: Text(t.delAcctScheduledTitle),
          subtitle: Text(t.delAcctScheduledBody(when)),
          trailing: TextButton(
            onPressed: () => Navigator.push(
                context,
                MaterialPageRoute(
                    builder: (_) => const DeleteAccountScreen())),
            key: const Key('settings-cancel-deletion'),
            child: Text(t.delAcctCancelDeletion),
          ),
        ),
      ),
    );
  }
}

/// Messenger section of Settings: policy pages (always visible, so anyone can
/// read the content/community/18+ policies) plus the moderation tools, which
/// are gated behind [ApiClientModerationApi.moderationWhoAmI] so only
/// (from the MessengerAdminApi extension) operators/owners ever see the queue
/// + user-management links.
/// e2e-51-38: renders [child] only for the owner (GET /admin/flags?probe=1,
/// fail-closed: 403 / offline / any error = hidden).
class _OwnerOnly extends StatefulWidget {
  const _OwnerOnly({required this.child});
  final Widget child;

  @override
  State<_OwnerOnly> createState() => _OwnerOnlyState();
}

class _OwnerOnlyState extends State<_OwnerOnly> {
  bool _owner = false;

  @override
  void initState() {
    super.initState();
    context.read<AppState>().api.adminFlagsCanManage().then((ok) {
      if (mounted && ok) setState(() => _owner = true);
    });
  }

  @override
  Widget build(BuildContext context) =>
      _owner ? widget.child : const SizedBox.shrink();
}

class _MsgrSettingsSection extends StatefulWidget {
  @override
  State<_MsgrSettingsSection> createState() => _MsgrSettingsSectionState();
}

class _MsgrSettingsSectionState extends State<_MsgrSettingsSection> {
  bool? _isOperator;

  @override
  void initState() {
    super.initState();
    _checkRole();
  }

  Future<void> _checkRole() async {
    bool ok = false;
    try {
      ok = await context.read<AppState>().api.moderationWhoAmI();
    } catch (_) {}
    if (mounted) setState(() => _isOperator = ok);
  }

  void _open(Widget screen) => Navigator.push(
      context, MaterialPageRoute(builder: (_) => screen));

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.sm, Gap.lg, Gap.xs),
          child: Text(t.bbl2SettingsCircleSection,
              style: Theme.of(context)
                  .textTheme
                  .labelLarge
                  ?.copyWith(color: Theme.of(context).colorScheme.primary)),
        ),
        // Moderation tools — operators/owners only.
        if (_isOperator == true) ...[
          ListTile(
            leading: const Icon(Icons.shield_rounded),
            title: Text(t.settingsMsgrAdminTools),
            subtitle: Text(t.settingsMsgrAdminToolsSub),
            onTap: () => _open(const AdminModerationScreen()),
          ),
          ListTile(
            leading: const Icon(Icons.manage_accounts_rounded),
            title: Text(t.settingsMsgrUsers),
            onTap: () => _open(const AdminUsersScreen()),
          ),
          // #178 Cost kill-switch & feature flags (owner/superuser).
          ListTile(
            leading: const Icon(Icons.toggle_on_rounded),
            title: Text(t.costFlagsTile),
            subtitle: Text(t.costFlagsTileSub),
            onTap: () => _open(const CostFlagsScreen()),
          ),
          // Business Model Build 3 — owner P&L dashboard (revenue vs cost,
          // margin per feature, break-even, profit-guard). Owner-only; gated by
          // the same operator probe and re-checked server-side (403 -> owner
          // only state).
          ListTile(
            leading: const Icon(Icons.query_stats_rounded),
            title: Text(t.pnlTile),
            subtitle: Text(t.pnlTileSub),
            onTap: () => _open(const OwnerPnlScreen()),
          ),
          // d1-discover: owner Discover manager (home spotlight cards, sponsors,
          // reports). Same operator probe; the server re-checks superuser.
          ListTile(
            leading: const Icon(Icons.view_carousel_rounded),
            title: Text(t.discoverMgrTile),
            subtitle: Text(t.discoverMgrTileSub),
            onTap: () => _open(const DiscoverManagerScreen()),
          ),
          // #179 Server-address swap (owner/admin) — HIDDEN by the reality
          // audit (m2-reality): nothing reads the saved override (api.dart uses
          // the compile-time AppConfig.apiBase), yet the screen promised it
          // "takes effect after an app relaunch". Re-show this tile only when
          // AppConfig reads ServerConfig.effectiveBase() at startup.
          if (_kServerSwapWired)
            ListTile(
              leading: const Icon(Icons.dns_rounded),
              title: Text(t.srvTile),
              subtitle: Text(t.srvTileSub),
              onTap: () => _open(const ServerAddressScreen()),
            ),
        ],
        // Policies — visible to everyone.
        ListTile(
          leading: const Icon(Icons.policy_rounded),
          title: Text(t.msgrModPolicyContentTitle),
          onTap: () => _open(const ModerationPolicyScreen(
              kind: MsgrModPolicyKind.contentPolicy)),
        ),
        ListTile(
          leading: const Icon(Icons.handshake_rounded),
          title: Text(t.msgrModPolicyGuidelinesTitle),
          onTap: () => _open(const ModerationPolicyScreen(
              kind: MsgrModPolicyKind.communityGuidelines)),
        ),
        ListTile(
          leading: const Icon(Icons.no_adult_content_rounded),
          title: Text(t.msgrModPolicyAdultTitle),
          onTap: () => _open(const ModerationPolicyScreen(
              kind: MsgrModPolicyKind.adultContent)),
        ),
      ],
    );
  }
}

class AuditScreen extends StatefulWidget {
  const AuditScreen({super.key});
  @override
  State<AuditScreen> createState() => _AuditScreenState();
}

class _AuditScreenState extends State<AuditScreen> {
  late Future<List<AuditEntry>> _future;

  @override
  void initState() {
    super.initState();
    _future = context.read<AppState>().api.audit();
  }

  @override
  Widget build(BuildContext context) {
    final fmt = DateFormat('d MMM, h:mm a');
    return Scaffold(
      appBar: AppBar(title: Text(AppLocalizations.of(context).auditScreenTitle)),
      body: FutureBuilder<List<AuditEntry>>(
        future: _future,
        builder: (ctx, snap) {
          if (snap.connectionState != ConnectionState.done) {
            return const Center(child: CircularProgressIndicator());
          }
          if (snap.hasError) {
            return Center(
                child: Padding(
              padding: const EdgeInsets.all(Gap.xl),
              child: Text(AppLocalizations.of(context).loadFailedOffline(snap.error ?? ''),
                  textAlign: TextAlign.center),
            ));
          }
          final items = snap.data ?? [];
          if (items.isEmpty) {
            return Center(child: Text(AppLocalizations.of(context).auditEmpty));
          }
          return ListView.separated(
            itemCount: items.length,
            separatorBuilder: (_, __) => const Divider(height: 1),
            itemBuilder: (_, i) {
              final a = items[i];
              return ListTile(
                dense: true,
                leading: const Icon(Icons.check_circle_outline_rounded, size: 20),
                title: Text(a.action),
                subtitle: Text(fmt.format(a.createdAt.toLocal())),
              );
            },
          );
        },
      ),
    );
  }
}

// ---------------- per-source permissions ----------------
class SourcesScreen extends StatefulWidget {
  SourcesScreen({super.key});
  @override
  State<SourcesScreen> createState() => _SourcesScreenState();
}

class _SourcesScreenState extends State<SourcesScreen> {
  List<Map<String, dynamic>> _sources = [];
  bool _loading = true;
  static Map<String, String> _labels(AppLocalizations t) => {
    'photo': t.sourcePhoto,
    'share': t.sourceShare,
    'voice': t.sourceVoice,
    'notification': t.sourceNotification,
  };

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final s = await context.read<AppState>().api.sources();
      setState(() {
        _sources = s;
        _loading = false;
      });
    } catch (_) {
      setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final app = context.read<AppState>();
    return Scaffold(
      appBar: AppBar(title: Text(AppLocalizations.of(context).inputSourcePermissions)),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : ListView(
              children: [
                Padding(
                  padding: EdgeInsets.all(Gap.lg),
                  child: Text(AppLocalizations.of(context).inputSourceHint,
                      style: AType.bodyMedium.copyWith(color: Theme.of(context).colorScheme.ds.muted)),
                ),
                for (final s in _sources)
                  SwitchListTile(
                    title: Text(_labels(AppLocalizations.of(context))[s['source']] ?? s['source']),
                    value: s['enabled'] == true,
                    onChanged: (v) async {
                      setState(() => s['enabled'] = v);
                      try {
                        await app.api.toggleSource(s['source'], v);
                      } catch (e) {
                        // db1: put the switch back and say so.
                        if (!mounted) return;
                        setState(() => s['enabled'] = !v);
                        showActionFailed(context, 'sources.toggle', e);
                      }
                    },
                  ),
              ],
            ),
    );
  }
}

// ---------------- support / bug report ----------------
class SupportScreen extends StatefulWidget {
  const SupportScreen({super.key});
  @override
  State<SupportScreen> createState() => _SupportScreenState();
}

class _SupportScreenState extends State<SupportScreen> {
  final _msg = TextEditingController();
  String _kind = 'support';
  bool _sending = false;
  bool _sent = false;

  @override
  void dispose() {
    _msg.dispose();
    super.dispose();
  }

  Future<void> _send() async {
    if (_msg.text.trim().isEmpty) {
      showNeedInput(context); // db1: was a dead tap
      return;
    }
    setState(() => _sending = true);
    try {
      await context.read<AppState>().api
          .sendSupport(_kind, _msg.text.trim(), AppConfig.appVersionLabel);
      setState(() => _sent = true);
    } catch (e) {
      showActionFailed(context, 'support.send', e); // db1
    } finally {
      setState(() => _sending = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text(AppLocalizations.of(context).supportScreenTitle)),
      body: _sent
          ? Center(
              child: Padding(
                padding: EdgeInsets.all(Gap.xl),
                child: Column(mainAxisSize: MainAxisSize.min, children: [
                  Icon(Icons.check_circle_rounded,
                      color: AssistoTokens.of(context).success, size: 56),
                  SizedBox(height: Gap.md),
                  Text(AppLocalizations.of(context).supportThanks, textAlign: TextAlign.center),
                ]),
              ),
            )
          : ListView(
              padding: const EdgeInsets.all(Gap.lg),
              children: [
                SegmentedButton<String>(
                  segments: [
                    ButtonSegment(value: 'support', label: Text(AppLocalizations.of(context).supportSegment)),
                    ButtonSegment(value: 'bug', label: Text(AppLocalizations.of(context).bugSegment)),
                  ],
                  selected: {_kind},
                  onSelectionChanged: (s) => setState(() => _kind = s.first),
                ),
                const SizedBox(height: 14),
                TextField(
                  controller: _msg,
                  maxLines: 6,
                  decoration: InputDecoration(
                      labelText: AppLocalizations.of(context).yourMessageLabel, alignLabelWithHint: true),
                ),
                const SizedBox(height: 14),
                FilledButton(
                  onPressed: _sending ? null : _send,
                  child: Padding(
                    padding: const EdgeInsets.symmetric(vertical: 10),
                    child: _sending
                        ? const SizedBox(
                            height: 20, width: 20,
                            child: CircularProgressIndicator(strokeWidth: 2))
                        : Text(AppLocalizations.of(context).send),
                  ),
                ),
              ],
            ),
    );
  }
}


/// Safety settings: accident/fall detection (configurable countdown) + a note
/// about per-medicine reminder follow-up. OFF by default; clear bn/en text.
class _SafetySection extends StatefulWidget {
  const _SafetySection();
  @override
  State<_SafetySection> createState() => _SafetySectionState();
}

class _SafetySectionState extends State<_SafetySection> {
  late bool _fall;
  late double _sec;

  @override
  void initState() {
    super.initState();
    final u = context.read<AppState>().user;
    _fall = u?.fallDetect ?? false;
    _sec = (u?.fallCountdownSec ?? 120).toDouble().clamp(30, 600);
  }

  Future<void> _save() async {
    final ok = await context.read<AppState>().saveProfile(
        {'fall_detect': _fall, 'fall_countdown_sec': _sec.round()});
    // q1-seams: never a silent failure — the switch must not look saved when
    // the server kept the old value.
    if (!ok && mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text(AppLocalizations.of(context).saveFailed)));
    }
  }

  @override
  Widget build(BuildContext context) {
    final en = context.watch<AppState>().locale?.languageCode == 'en';
    final t = AppLocalizations.of(context);
    final mins = (_sec / 60);
    final label = _sec < 60
        ? '${_sec.round()} ${t.sec}'
        : '${mins.toStringAsFixed(mins % 1 == 0 ? 0 : 1)} ${t.min}';
    return Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      Padding(
        padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.sm, Gap.lg, 0),
        child: Text(t.safety,
            style: AType.bodyMedium.copyWith(fontWeight: FontWeight.bold)),
      ),
      // NO SHOWPIECES: no fall sensor engine yet -> no fall switch.
      if (FallDetectScreen.engineShipped)
      SwitchListTile(
        value: _fall,
        onChanged: (v) {
          setState(() => _fall = v);
          _save();
        },
        title: Text(t.accidentFallDetection),
        subtitle: Text(t.onAStrongImpactAn,
            style: AType.bodySmall),
        isThreeLine: true,
      ),
      if (_fall && FallDetectScreen.engineShipped)
        Padding(
          padding: const EdgeInsets.fromLTRB(Gap.lg, 0, Gap.lg, Gap.sm),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text(t.timeToRespondValue(label),
                style: AType.bodySmall),
            Slider(
              value: _sec,
              min: 30,
              max: 600,
              divisions: 19,
              label: label,
              onChanged: (v) => setState(() => _sec = v),
              onChangeEnd: (_) => _save(),
            ),
            Text(t.n30Sec10MinDefault,
                style: AType.labelSmall.copyWith(color: Theme.of(context).colorScheme.ds.muted)),
          ]),
        ),
      // play-nomed: medicine follow-up note only where medicines exist.
      if (kMedicalFeaturesAllowed)
      ListTile(
        leading: const Icon(Icons.medication_rounded),
        title: Text(t.medicineReminderFollowUp),
        subtitle: Text(t.setPerMedicineReRemind,
            style: AType.bodySmall),
        isThreeLine: true,
      ),
    ]);
  }
}

/// #196 Home-screen widget toggle. Persists the enabled flag and pushes the
/// current snapshot on enable / clears it on disable. Reads reminders from
/// [AppState]. All copy via AppLocalizations — no literals.
class _HomeWidgetTile extends StatefulWidget {
  const _HomeWidgetTile();
  @override
  State<_HomeWidgetTile> createState() => _HomeWidgetTileState();
}

class _HomeWidgetTileState extends State<_HomeWidgetTile> {
  bool _enabled = false;
  bool _loaded = false;

  @override
  void initState() {
    super.initState();
    HomeWidgetService.isEnabled().then((v) {
      if (mounted) setState(() {
            _enabled = v;
            _loaded = true;
          });
    });
  }

  HomeWidgetLabels _labels(AppLocalizations t) => HomeWidgetLabels(
        emptyTitle: t.hwEmptyTitle,
        emptyBody: t.hwEmptyBody,
        todayLabel: t.hwTodayLabel,
      );

  Future<void> _toggle(bool v) async {
    final t = AppLocalizations.of(context);
    final app = context.read<AppState>();
    setState(() => _enabled = v);
    await HomeWidgetService.setEnabled(v);
    if (v) {
      await HomeWidgetService.refresh(app, labels: _labels(t));
    } else {
      await HomeWidgetService.clear(_labels(t));
    }
    if (mounted) {
      ScaffoldMessenger.of(context)
        ..clearSnackBars()
        ..showSnackBar(SnackBar(
            content: Text(v ? t.hwEnabledToast : t.hwDisabledToast)));
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    // iOS: no widget extension is shipped. NO SHOWPIECES: hide the tile
    // entirely (no "coming soon" row, no toggle that would do nothing).
    if (!HomeWidgetService.isSupported) return const SizedBox.shrink();
    return SwitchListTile(
      secondary: const Icon(Icons.widgets_rounded),
      value: _enabled,
      onChanged: _loaded ? _toggle : null,
      title: Text(t.hwTile),
      subtitle: Text(t.hwTileSub, style: AType.bodySmall),
      isThreeLine: true,
    );
  }
}
