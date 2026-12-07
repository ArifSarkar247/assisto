import 'package:flutter/material.dart';
import '../../widgets/msgr_channel_common.dart' show MsgrEmptyState;
import '../../ds/ds.dart';
import '../../widgets/skeleton.dart' show SkeletonList;
import 'package:provider/provider.dart';

import '../../api.dart';
import '../../crypto/e2e.dart';
import '../../l10n/app_localizations.dart';
import '../../messenger_admin_api.dart';
import '../../messenger_community_api.dart';
import '../../messenger_group_api.dart';
import '../../state.dart';
import '../../theme.dart';
import '../../widgets/msgr_community_card.dart';
import '../../widgets/msgr_mod_report_sheet.dart';
import '../../widgets/space_invite_sheet.dart'; // channels
import '../../messaging/chat_opener.dart'; // channels: open a group chat
import 'package:assisto/widgets/app_sheet.dart';
import 'community_members_screen.dart';
import 'community_message_requests_screen.dart';
import 'community_settings_screen.dart';
import '../../widgets/count_text.dart'; // cm-invite-count
import '../../ads/sponsor_widgets.dart' show SponsoredPostSlot; // p2-money
import '../../feature_gates.dart' show kCommunityAlertsBuilt; // f6
import '../../halaladz/hidden_admin.dart'; // hidden-admin

/// Assisto Messenger — COMMUNITY detail (Step 3, item 2).
///
/// Shows the Announcements group (admins post only) first, then the topic
/// groups. Admin controls — approve / reject join requests, set group rules,
/// set a size limit — are rendered ONLY when the viewer is an admin. The
/// server re-enforces every control (can_approve_join, set_group_rules,
/// set_group_size_limit, can_remove_community_member): a non-admin client that
/// renders a control anyway still cannot act, because the backend refuses.
///
/// Backend: GET /community/<id>/groups,
///          POST /community/join-request/<id>/approve|reject,
///          PATCH /community/group/<id> (rules/size/join_mode/announcements).
class CommunityDetailScreen extends StatefulWidget {
  final Map<String, dynamic> community;
  final IdentityKeyPair identity;

  const CommunityDetailScreen({
    super.key,
    required this.community,
    required this.identity,
  });

  @override
  State<CommunityDetailScreen> createState() => _CommunityDetailScreenState();
}

class _CommunityDetailScreenState extends State<CommunityDetailScreen> {
  bool _loading = true;
  bool _backendReady = true;
  bool _loadError = false;
  Map<String, dynamic>? _announcements;
  List<Map<String, dynamic>> _topics = [];

  /// Pending join requests across the community's groups (admins only).
  List<Map<String, dynamic>> _joinRequests = [];

  @override
  void initState() {
    super.initState();
    _load();
  }

  ApiClient get _api => context.read<AppState>().api;
  AppLocalizations get _t => AppLocalizations.of(context);
  String get _cid => '${widget.community['id']}';
  // channels: the server's answer wins over the map we were opened with.
  String? _role;
  bool get _isAdmin => (_role ?? widget.community['viewer_role']) == 'admin';
  final _busy = <String>{};
  bool _instantJoin = false; // hzteam

  Future<void> _load() async {
    if (mounted) setState(() => _loading = true);
    try {
      final r = await _api.communityGroups(_cid);
      final joined =
          ((r['joined'] ?? const []) as List).cast<Map<String, dynamic>>();
      final joinable =
          ((r['joinable'] ?? const []) as List).cast<Map<String, dynamic>>();
      final requested =
          ((r['requested'] ?? const []) as List).cast<Map<String, dynamic>>();
      // channels: remember my state per group (open chat / join / waiting).
      for (final g in joined) {
        g['_state'] = 'joined';
      }
      for (final g in joinable) {
        g['_state'] = 'joinable';
      }
      for (final g in requested) {
        g['_state'] = 'requested';
      }
      if (r['viewer_role'] != null) _role = '${r['viewer_role']}';
      // hzteam: a linked HalalAdz publisher joins the official groups at once
      final cv = r['community'];
      _instantJoin = cv is Map && cv['instant_join'] == true;
      final all = [...joined, ...requested, ...joinable];
      _announcements = all.firstWhere(
        (g) => '${g['kind'] ?? ''}' == 'announcements',
        orElse: () => <String, dynamic>{},
      );
      if (_announcements!.isEmpty) _announcements = null;
      _topics =
          all.where((g) => '${g['kind'] ?? ''}' != 'announcements').toList();
      _joinRequests =
          ((r['join_requests'] ?? const []) as List).cast<Map<String, dynamic>>();
      _backendReady = true;
      _loadError = false;
    } on ApiException {
      // A real request reached the server but failed — honest, retryable error.
      _backendReady = true;
      _loadError = true;
      _announcements = null;
      _topics = [];
      _joinRequests = [];
    } catch (_) {
      // No backend yet (offline / not wired) — friendly pending state.
      _backendReady = false;
      _loadError = false;
      _announcements = null;
      _topics = [];
      _joinRequests = [];
    }
    if (mounted) setState(() => _loading = false);
  }

  Future<void> _approve(Map<String, dynamic> req) async {
    final name = '${req['requester_name'] ?? ''}';
    final ok = await _confirm(
      title: _t.communityApprove,
      message: _t.communityApproveConfirm(name),
      confirmLabel: _t.communityApprove,
    );
    if (ok != true) return;
    try {
      await _api.joinRequestApprove('${req['id']}');
    } catch (_) {
      _toast(_t.communityActionFailed);
    }
    await _load();
  }

  Future<void> _reject(Map<String, dynamic> req) async {
    final name = '${req['requester_name'] ?? ''}';
    final ok = await _confirm(
      title: _t.communityReject,
      message: _t.communityRejectConfirm(name),
      confirmLabel: _t.communityReject,
      destructive: true,
    );
    if (ok != true) return;
    try {
      await _api.joinRequestReject('${req['id']}');
    } catch (_) {
      _toast(_t.communityActionFailed);
    }
    await _load();
  }

  /// Shared confirm gate for destructive / consequential actions (§21).
  Future<bool?> _confirm({
    required String title,
    required String message,
    required String confirmLabel,
    bool destructive = false,
  }) {
    return showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        scrollable: true, // insets: 200% text / keyboard
        title: Text(title),
        content: Text(message),
        actions: [
          TextButton(
              onPressed: () => Navigator.pop(ctx, false),
              child: Text(_t.cancel)),
          FilledButton(
            style: destructive
                ? Brand.dangerButton()
                : null,
            onPressed: () => Navigator.pop(ctx, true),
            child: Text(confirmLabel),
          ),
        ],
      ),
    );
  }

  Future<void> _editRules(Map<String, dynamic> group) async {
    final controller = TextEditingController(text: '${group['rules'] ?? ''}');
    final result = await showDialog<String>(
      context: context,
      builder: (ctx) => AlertDialog(
        scrollable: true, // insets: 200% text / keyboard
        title: Text(_t.communitySetRules),
        content: TextField(
          controller: controller,
          maxLines: 4,
          decoration: InputDecoration(hintText: _t.communityRulesHint),
        ),
        actions: [
          TextButton(
              onPressed: () => Navigator.pop(ctx), child: Text(_t.cancel)),
          FilledButton(
              onPressed: () => Navigator.pop(ctx, controller.text),
              child: Text(_t.save)),
        ],
      ),
    );
    if (result == null) return;
    try {
      await _api.communityGroupUpdate('${group['id']}', rules: result.trim());
    } catch (_) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(content: Text(AppLocalizations.of(context).grpActionFailed)));
      }
    }
    await _load();
  }

  Future<void> _editSizeLimit(Map<String, dynamic> group) async {
    final current = '${group['size_limit'] ?? ''}';
    final controller = TextEditingController(text: current);
    final result = await showDialog<String>(
      context: context,
      builder: (ctx) => AlertDialog(
        scrollable: true, // insets: 200% text / keyboard
        title: Text(_t.communitySetSizeLimit),
        content: TextField(
          controller: controller,
          keyboardType: TextInputType.number,
          decoration: InputDecoration(hintText: _t.communitySizeLimitHint),
        ),
        actions: [
          TextButton(
              onPressed: () => Navigator.pop(ctx), child: Text(_t.cancel)),
          FilledButton(
              onPressed: () => Navigator.pop(ctx, controller.text),
              child: Text(_t.save)),
        ],
      ),
    );
    final n = int.tryParse('${result ?? ''}'.trim());
    if (n == null) return;
    try {
      await _api.communityGroupUpdate('${group['id']}', sizeLimit: n);
    } catch (_) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(content: Text(AppLocalizations.of(context).grpActionFailed)));
      }
    }
    await _load();
  }

  void _openMembers() {
    Navigator.of(context).push(MaterialPageRoute(
      builder: (_) => CommunityMembersScreen(
        community: widget.community,
        identity: widget.identity,
      ),
    ));
  }

  // -------------------------------------------------------------------------
  // COMMUNITY detail ⋮ — only the actions that apply to this viewer.
  // -------------------------------------------------------------------------
  void _toast(String msg) {
    if (!mounted) return;
    ScaffoldMessenger.of(context)
        .showSnackBar(SnackBar(content: Text(msg)));
  }

  void _showInfo() {
    final desc = '${widget.community['description'] ?? ''}';
    showDialog(
      context: context,
      builder: (ctx) => AlertDialog(
        scrollable: true, // insets: 200% text / keyboard
        title: Text('${widget.community['name'] ?? _t.communityTitle}'),
        content: Text(desc.isEmpty ? _t.communityNoTopics : desc),
        actions: [
          TextButton(
              onPressed: () => Navigator.pop(ctx), child: Text(_t.close)),
        ],
      ),
    );
  }

  void _openSettings() {
    Navigator.of(context).push(MaterialPageRoute(
        builder: (_) => const CommunitySettingsScreen()));
  }

  void _openApprovals() {
    Navigator.of(context).push(MaterialPageRoute(
        builder: (_) =>
            CommunityMessageRequestsScreen(identity: widget.identity)));
  }

  Future<void> _leave() async {
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        scrollable: true, // insets: 200% text / keyboard
        title: Text(_t.communityLeave),
        content: Text(_t.communityLeaveConfirm),
        actions: [
          TextButton(
              onPressed: () => Navigator.pop(ctx, false),
              child: Text(_t.cancel)),
          FilledButton(
              onPressed: () => Navigator.pop(ctx, true),
              child: Text(_t.communityLeave)),
        ],
      ),
    );
    if (ok != true) return;
    try {
      final r = await _api.communityLeave(_cid);
      // LAST-ADMIN protection (can_leave_community): the last admin must hand
      // over first — surface the refusal and stay.
      if (r['left'] == false || r['allowed'] == false) {
        _toast(_t.communityLeaveLastAdmin);
        return;
      }
      if (mounted) Navigator.of(context).pop();
    } catch (e) {
      _toast(e is ApiException && e.message.isNotEmpty
          ? e.message
          : _t.communityActionFailed);
    }
  }

  /// channels: admins share the invite link + QR (joining asks an admin).
  Future<void> _invite() async {
    final t = _t;
    try {
      final j = await _api.communityInvite(_cid);
      final url = '${j['url'] ?? ''}';
      if (url.isEmpty || !mounted) return;
      await showAppSheet<void>(
        context: context,
        isScrollControlled: true,
        builder: (sheetCtx) => SpaceInviteSheet(
          url: url,
          title: t.chxInviteCommunityTitle,
          note: t.chxInviteCommunityNote,
          extra: TextButton.icon(
            onPressed: () async {
              Navigator.of(sheetCtx).pop();
              try {
                await _api.communityInviteReset(_cid);
                _toast(t.chxNewLinkToast);
              } catch (_) {
                _toast(t.communityActionFailed);
              }
            },
            icon: const Icon(Icons.autorenew_rounded),
            label: Text(t.chxNewLink),
          ),
        ),
      );
    } catch (_) {
      _toast(t.communityActionFailed);
    }
  }

  /// channels: admins add a topic group (open join or ask-first).
  Future<void> _addGroup() async {
    final t = _t;
    final name = TextEditingController();
    bool open = true;
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setD) => AlertDialog(
          scrollable: true,
          title: Text(t.chxAddGroup),
          content: Column(mainAxisSize: MainAxisSize.min, children: [
            TextField(
              key: const Key('chx-group-name'),
              controller: name,
              autofocus: true,
              decoration: InputDecoration(labelText: t.chxGroupName),
            ),
            SwitchListTile(
              contentPadding: EdgeInsets.zero,
              value: open,
              onChanged: (v) => setD(() => open = v),
              title: Text(t.chxGroupOpenJoin),
              subtitle: Text(open ? t.chxGroupOpenSub : t.chxGroupAskSub),
            ),
          ]),
          actions: [
            TextButton(
                onPressed: () => Navigator.pop(ctx, false),
                child: Text(_t.cancel)),
            FilledButton(
                onPressed: () => Navigator.pop(ctx, true),
                child: Text(t.chxCreate)),
          ],
        ),
      ),
    );
    final n = name.text.trim();
    name.dispose();
    if (ok != true || n.isEmpty) return;
    try {
      await _api.communityGroupCreate(_cid,
          name: n, joinMode: open ? 'open' : 'request');
      await _load();
    } catch (_) {
      _toast(t.communityActionFailed);
    }
  }

  Future<void> _joinGroup(Map<String, dynamic> g) async {
    final t = _t;
    final gid = '${g['id']}';
    setState(() => _busy.add(gid));
    try {
      final r = await _api.communityGroupJoin(gid);
      _toast('${r['action']}' == 'joined'
          ? t.communityJoinedNow
          : t.communityRequestSent);
      await _load();
    } on ApiException catch (e) {
      _toast(isUseOfficialProfile(e) // hidden-admin
          ? t.hiddenAdminUseOfficial
          : e.status == 429
              ? t.chxRateLimited
              : t.communityActionFailed);
    } catch (_) {
      _toast(t.communityActionFailed);
    } finally {
      if (mounted) setState(() => _busy.remove(gid));
    }
  }

  /// A joined group opens its real (end-to-end encrypted) group chat.
  Future<void> _openGroupChat(Map<String, dynamic> g) async {
    final cg = (g['circle_group_id'] as num?)?.toInt();
    if (cg == null) {
      _toast(_t.communityActionFailed);
      return;
    }
    await ChatOpener.open(Navigator.of(context), _api, 'group', cg);
  }

  Future<void> _report() async {
    await MsgrReportSheet.show(
      context,
      targetKind: ModTargets.community,
      targetId: _cid,
    );
  }

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return Scaffold(
      appBar: AppBar(
        title: Text('${widget.community['name'] ?? _t.communityTitle}'),
        actions: [
          IconButton(
            tooltip: _t.communityMembersTitle,
            icon: const Icon(Icons.people_outline_rounded),
            onPressed: _openMembers,
          ),
          PopupMenuButton<String>(
            tooltip: _t.grpMenuMore,
            onSelected: (v) {
              switch (v) {
                case 'info':
                  _showInfo();
                case 'members':
                  _openMembers();
                case 'settings':
                  _openSettings();
                case 'approve':
                  _openApprovals();
                case 'leave':
                  _leave();
                case 'report':
                  _report();
                case 'invite':
                  _invite();
                case 'add_group':
                  _addGroup();
              }
            },
            itemBuilder: (_) => [
              PopupMenuItem(value: 'info', child: Text(_t.communityInfo)),
              if (_isAdmin)
                PopupMenuItem(value: 'invite', child: Text(_t.chxInviteLink)),
              if (_isAdmin)
                PopupMenuItem(value: 'add_group', child: Text(_t.chxAddGroup)),
              PopupMenuItem(
                  value: 'members', child: Text(_t.communityMembersTitle)),
              // The server does not deliver or push community posts yet, so
              // an alert switch would change nothing. f6: hidden, not shown
              // disabled with "not yet".
              if (kCommunityAlertsBuilt)
              PopupMenuItem(
                enabled: false,
                value: 'notifications',
                child: ListTile(
                  contentPadding: EdgeInsets.zero,
                  enabled: false,
                  title: Text(_t.communityMuteNotifications),
                  subtitle: Text(_t.msgCommunityAlertsNotYet),
                ),
              ),
              // Admin-only actions appear only for an admin viewer.
              if (_isAdmin)
                PopupMenuItem(value: 'settings', child: Text(_t.communityEdit)),
              if (_isAdmin)
                PopupMenuItem(
                    value: 'approve', child: Text(_t.communityApproveRequests)),
              PopupMenuItem(value: 'leave', child: Text(_t.communityLeave)),
              PopupMenuItem(value: 'report', child: Text(_t.communityReport)),
            ],
          ),
        ],
      ),
      body: _loading
          ? const SkeletonList(count: 4)
          : _loadError
              ? _errorRetry(scheme)
              : RefreshIndicator(
              onRefresh: _load,
              child: ListView(
                padding: const EdgeInsets.only(bottom: Gap.xxl),
                children: [
                  // the community = the soft DS hero (name + what it is)
                  Padding(
                    padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.md, Gap.lg, 0),
                    child: DsHeroCard(
                      child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
                        DsAvatar(child: Icon(Icons.diversity_3_rounded, color: scheme.ds.primaryInk)),
                        const SizedBox(width: Gap.md),
                        Expanded(
                          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                            Text('${widget.community['name'] ?? _t.communityTitle}',
                                style: AType.titleLarge.copyWith(
                                    color: scheme.ds.text, fontWeight: FontWeight.w800)),
                            if ('${widget.community['description'] ?? ''}'.isNotEmpty)
                              Text('${widget.community['description']}',
                                  style: AType.bodyMedium.copyWith(color: scheme.ds.muted)),
                          ]),
                        ),
                      ]),
                    ),
                  ),
                  if (!_backendReady) _pending(scheme),
                  // hzteam: why the buttons say "Join" (not "Ask to join")
                  if (_instantJoin && !_isAdmin)
                    Padding(
                      key: const Key('cm-hz-instant'),
                      padding: const EdgeInsets.fromLTRB(
                          Gap.lg, 0, Gap.lg, Gap.sm),
                      child: Row(children: [
                        Icon(Icons.verified_rounded,
                            size: 18, color: scheme.ds.primaryInk),
                        const SizedBox(width: Gap.sm),
                        Expanded(
                          child: Text(_t.cmxHzInstantJoin,
                              style: AType.bodySmall
                                  .copyWith(color: scheme.ds.primaryInk)),
                        ),
                      ]),
                    ),
                  // join requests waiting for the admin come first
                  if (_isAdmin && _joinRequests.isNotEmpty) ...[
                    _header(_t.communityPendingRequests, scheme),
                    DsGroup(children: [for (final req in _joinRequests) _requestRow(req)]),
                  ],
                  if (_announcements != null) ...[
                    _header(_t.communityAnnouncementsGroup, scheme),
                    _groupCard(_announcements!, announcements: true),
                  ],
                  _header(_t.communityTopicGroups, scheme),
                  if (_topics.isEmpty)
                    Padding(
                      padding: const EdgeInsets.symmetric(horizontal: Gap.lg, vertical: Gap.xs),
                      child: DsCard(
                        child: Text(_t.communityNoTopics,
                            style: AType.bodyMedium.copyWith(color: scheme.ds.muted)),
                      ),
                    ),
                  for (final g in _topics) _groupCard(g),
                  // p2-money: "Sponsored" post at the end of a LARGE
                  // community (server-gated; nothing for admins / Premium).
                  if (!_isAdmin && int.tryParse(_cid) != null)
                    SponsoredPostSlot(
                        ctxKind: 'community', ctxId: int.parse(_cid)),
                ],
              ),
            ),
    );
  }

  Widget _header(String text, ColorScheme scheme) => Padding(
        padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.lg, Gap.lg, Gap.xs),
        child: Semantics(
          header: true,
          child: Text(text,
              style: AType.titleSmall.copyWith(color: scheme.ds.muted, fontWeight: FontWeight.w700)),
        ),
      );

  Widget _requestRow(Map<String, dynamic> req) {
    return ListTile(
      leading: DsAvatar(name: '${req['requester_name'] ?? ''}', size: 40),
      title: Text('${req['requester_name'] ?? ''}'),
      subtitle: Text(_t.communityWantsToJoin('${req['group_name'] ?? ''}')),
      trailing: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          IconButton(
            tooltip: _t.communityApprove,
            icon: const Icon(Icons.check_circle_outline_rounded),
            color: Theme.of(context).colorScheme.ds.successInk,
            onPressed: () => _approve(req),
          ),
          IconButton(
            tooltip: _t.communityReject,
            icon: const Icon(Icons.cancel_rounded),
            color: Theme.of(context).colorScheme.ds.dangerInk,
            onPressed: () => _reject(req),
          ),
        ],
      ),
    );
  }

  /// cm-invite-count (owner 6 Dec): a group's rules are visible right under
  /// its card (tap = the rules dialog, with Edit for admins), so a newcomer
  /// reads them before joining — not hidden behind the overflow menu.
  Widget _groupCard(Map<String, dynamic> g, {bool announcements = false}) {
    final card0 = _groupCardBody(g, announcements: announcements);
    // hzteam: the honest "the HalalAdz Help bot reads this group" line
    final card = g['bot_notice'] is Map ? _withBotNotice(card0, g) : card0;
    final rules = '${g['rules'] ?? ''}'.trim();
    if (rules.isEmpty) return card;
    final scheme = Theme.of(context).colorScheme;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      mainAxisSize: MainAxisSize.min,
      children: [
        card,
        Padding(
          padding: const EdgeInsets.fromLTRB(Gap.lg, 0, Gap.lg, Gap.sm),
          child: Semantics(
            button: true,
            label: _t.communityViewRules,
            child: InkWell(
              key: ValueKey('cm-rules-${g['id']}'),
              borderRadius: BorderRadius.circular(12),
              onTap: () => _viewRules(g),
              child: ConstrainedBox(
                constraints: const BoxConstraints(minHeight: 48),
                child: Padding(
                  padding: const EdgeInsets.symmetric(
                      horizontal: Gap.md, vertical: Gap.sm),
                  child: Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Icon(Icons.rule_rounded,
                          size: 18, color: scheme.ds.primaryInk),
                      const SizedBox(width: Gap.sm),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(_t.communityRulesTitle,
                                style: AType.labelMedium.copyWith(
                                    color: scheme.ds.primaryInk,
                                    fontWeight: FontWeight.w700)),
                            Text(rules,
                                style: AType.bodySmall
                                    .copyWith(color: scheme.ds.muted)),
                          ],
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ),
          ),
        ),
      ],
    );
  }

  /// hzteam: visible + honest — the bot is a member of this group only and
  /// reads its messages to answer questions.
  Widget _withBotNotice(Widget card, Map<String, dynamic> g) {
    final scheme = Theme.of(context).colorScheme;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      mainAxisSize: MainAxisSize.min,
      children: [
        card,
        Padding(
          key: ValueKey('cm-bot-${g['id']}'),
          padding: const EdgeInsets.fromLTRB(Gap.lg + Gap.md, 0, Gap.lg, Gap.sm),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Icon(Icons.smart_toy_outlined, size: 18, color: scheme.ds.muted),
              const SizedBox(width: Gap.sm),
              Expanded(
                child: Text(_t.cmxHzBotNotice,
                    style: AType.bodySmall.copyWith(color: scheme.ds.muted)),
              ),
            ],
          ),
        ),
      ],
    );
  }

  Widget _groupCardBody(Map<String, dynamic> g, {bool announcements = false}) {
    final state = '${g['_state'] ?? 'joined'}';
    if (state != 'joined') {
      final openJoin =
          _instantJoin || '${g['join_mode'] ?? 'request'}' == 'open';
      return MsgrCommunityCard(
        name: '${g['name'] ?? ''}',
        description: '${g['description'] ?? ''}',
        photoRef: g['photo_ref']?.toString(),
        countLabel: memberCountText(context, g['member_count']),
        trailing: state == 'requested'
            ? MsgrActionChip(
                label: _t.communityRequested,
                icon: Icons.hourglass_empty_rounded,
                muted: true)
            : MsgrActionChip(
                label: openJoin ? _t.communityJoin : _t.communityRequestToJoin,
                icon: openJoin ? Icons.add_rounded : Icons.outgoing_mail,
                onPressed: _busy.contains('${g['id']}')
                    ? null
                    : () => _joinGroup(g),
              ),
      );
    }
    final count = g['member_count'] ?? 0;
    final announcementsOnly =
        announcements || g['announcements_only'] == true;
    return MsgrCommunityCard(
      onTap: () => _openGroupChat(g),
      name: '${g['name'] ?? ''}',
      description: '${g['description'] ?? ''}',
      photoRef: g['photo_ref']?.toString(),
      countLabel: memberCountText(context, count),
      badge: announcementsOnly
          ? Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                Icon(Icons.campaign_rounded,
                    size: 14, color: Theme.of(context).colorScheme.ds.primaryInk),
                const SizedBox(width: 4),
                Flexible( // launchsweep: wraps at a big font
                  child: Text(_t.communityAdminsPostOnly,
                      style: AType.labelMedium.copyWith(
                          color: Theme.of(context).colorScheme.ds.primaryInk,
                          fontWeight: FontWeight.w700)),
                ),
              ],
            )
          : null,
      trailing: PopupMenuButton<String>(
        tooltip:
            _isAdmin ? _t.communityAdminControls : _t.communityViewRules,
        onSelected: (v) {
          if (v == 'view_rules') _viewRules(g);
          if (v == 'rules') _editRules(g);
          if (v == 'size') _editSizeLimit(g);
        },
        itemBuilder: (_) => [
          // Every member can READ the rules.
          PopupMenuItem(
              value: 'view_rules', child: Text(_t.communityViewRules)),
          // Admin-only edit controls.
          if (_isAdmin)
            PopupMenuItem(value: 'rules', child: Text(_t.communitySetRules)),
          if (_isAdmin)
            PopupMenuItem(
                value: 'size', child: Text(_t.communitySetSizeLimit)),
        ],
      ),
    );
  }

  Widget _pending(ColorScheme scheme) => Padding(
        padding: const EdgeInsets.all(Gap.lg),
        child: Text(_t.communityBackendPending,
            style: AType.bodyMedium.copyWith(color: scheme.ds.muted)),
      );

  /// Honest, retryable error state (§21): a real request failed — never hide it
  /// behind an empty list.
  Widget _errorRetry(ColorScheme scheme) => ListView(
        padding: const EdgeInsets.all(Gap.lg),
        children: [
          const SizedBox(height: Gap.xl),
          MsgrEmptyState(
            icon: Icons.cloud_off_rounded,
            title: _t.communityLoadError,
            body: '',
            action: DsButton(onPressed: _load, icon: Icons.refresh_rounded, label: _t.retry),
          ),
        ],
      );

  /// Read-only rules viewer — every member (not only admins) can READ the
  /// group's rules; admins additionally get the edit control elsewhere.
  void _viewRules(Map<String, dynamic> group) {
    final rules = '${group['rules'] ?? ''}'.trim();
    showDialog(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text(_t.communityRulesTitle),
        content: SingleChildScrollView(
          child: Text(
            rules.isEmpty ? _t.communityRulesEmpty : rules,
            style: rules.isEmpty
                ? AType.bodyMedium.copyWith(color: Theme.of(ctx).colorScheme.ds.muted)
                : null,
          ),
        ),
        actions: [
          if (_isAdmin)
            TextButton(
              onPressed: () {
                Navigator.pop(ctx);
                _editRules(group);
              },
              child: Text(_t.communitySetRules),
            ),
          TextButton(
              onPressed: () => Navigator.pop(ctx), child: Text(_t.close)),
        ],
      ),
    );
  }
}
