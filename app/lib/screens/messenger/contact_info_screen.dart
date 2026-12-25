import 'package:flutter/material.dart';
import '../../widgets/msgr_set_tiles.dart' show MsgrSetGroup;
import '../../ds/ds.dart';
import '../../widgets/skeleton.dart' show SkeletonList, StateMessage;
import 'package:provider/provider.dart';

import '../../widgets/msgr_avatar.dart';
import '../../api.dart';
import '../../calls/call_sound_tiles.dart';
import '../../l10n/app_localizations.dart';
import '../../messenger_chat_api.dart';
import '../../state.dart';
import '../../theme.dart';
import '../../widgets/notif_models.dart' show notifLocalizeDigits;
import '../../widgets/chat_menu_pickers.dart';
import '../../widgets/circle_relation.dart';
import '../../messaging/presence_label.dart';
import '../../messaging/connect_flow.dart'; // connect-flow
import '../../realtime/realtime_channel.dart';
import 'starred_messages_screen.dart';
import '../../services/error_kind.dart' show honestFailText; // qa2
import '../../crypto/e2e.dart'; // p3: profile note
import '../../crypto/key_service.dart';
import '../../p3/p3_api.dart';
import '../../p3/story_crypto.dart';
import '../../messaging/chat_decor/decor_store.dart'; // cde-chat
import '../../feature_flags.dart' show FeatureFlags; // remote support
import '../../remote_support/remote_support_hub_screen.dart'; // remote support

/// CONTACT INFO screen for a 1:1 chat (.phaseB/MESSENGER_UI_FULL.md §4).
///
/// Shows: photo, name, about, phone, media/links/docs, starred, mute, custom
/// notifications, disappearing, chat lock, encryption note, groups in common,
/// relationship (Connected circle), Block, Report. Original Assisto identity.
///
/// Facts come from GET /circle/<peer>/info (fields the owner hid are already
/// filtered server-side via circle_privacy.can_see_field). Each control is
/// LIVE or shows an honest "backend pending" state — NO dead taps. All copy is
/// AppLocalizations; zero Bangla here.
class ContactInfoScreen extends StatefulWidget {
  final Map<String, dynamic> member;

  /// Returns the last-five DECRYPTED messages (newest last) for a Report, built
  /// on-device by the chat screen (the server holds ciphertext only).
  final List<Map<String, dynamic>> Function()? decryptedLastFive;

  const ContactInfoScreen({
    super.key,
    required this.member,
    this.decryptedLastFive,
  });

  @override
  State<ContactInfoScreen> createState() => _ContactInfoScreenState();
}

class _ContactInfoScreenState extends State<ContactInfoScreen> {
  Map<String, dynamic> _info = const {};
  bool _loading = true;
  bool _loadFailed = false;
  Object? _failCause; // qa2: why it failed (5xx = our server, not the internet)

  // Local mirrors (confirmed from server payload on load).
  bool _muted = false;
  int _disappearingSec = 0;
  bool _blocked = false;
  String? _note; // p3: their 24 h profile note, decrypted on this phone

  ApiClient get _api => context.read<AppState>().api;
  AppLocalizations get _t => AppLocalizations.of(context);
  int get _peerId => (widget.member['id'] as int?) ?? 0;
  String get _name => '${widget.member['name'] ?? ''}';
  String get _nick {
    final id = widget.member['id'];
    final st = id == null ? null : DecorStore.instance.get('member:$id');
    if (st != null && (st.nickAt['peer'] ?? 0) > 0) return st.nick('peer');
    return '${widget.member['nickname'] ?? ''}'.trim();
  }

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final r = await _api.contactInfo(_peerId);
      _info = r;
      _muted = r['muted_until'] != null;
      _disappearingSec = (r['disappearing_sec'] as int?) ?? 0;
      _blocked = r['blocked'] == true;
      _loadFailed = false;
    } catch (e) {
      // Honest: show a retry, never a made-up profile.
      _loadFailed = true;
      _failCause = e;
    }
    if (mounted) setState(() => _loading = false);
    _loadNote();
  }

  /// p3: the contact's profile Note (E2E: my sealed copy, opened here).
  Future<void> _loadNote() async {
    try {
      final peer = int.tryParse('${widget.member['peer_user_id'] ?? ''}');
      final key = keyOf(widget.member);
      if (peer == null || key == null) return;
      final r = await _api.notes().timeout(const Duration(seconds: 8));
      Map<String, dynamic>? row;
      for (final n in ((r['notes'] ?? []) as List).cast<Map<String, dynamic>>()) {
        if ((n['author_id'] as num?)?.toInt() == peer) row = n;
      }
      if (row == null) return;
      final me = await KeyService.instance.identity().timeout(const Duration(seconds: 5));
      final txt = openSealed(e2e: SoftwareE2E(), me: me, senderKeys: [key], row: row);
      if (mounted && txt != null && txt.trim().isNotEmpty) setState(() => _note = txt.trim());
    } catch (_) {
      // a note is optional: the profile shows without it
    }
  }

  void _toast(String msg) => ScaffoldMessenger.of(context)
      .showSnackBar(SnackBar(content: Text(msg)));

  void _fail(Object e) => _toast(e is ApiException && e.message.isNotEmpty
      ? e.message
      : _t.grpActionFailed);

  // --- controls ---------------------------------------------------------
  Future<void> _toggleMute(bool on) async {
    if (!on) {
      try {
        await _api.setChatMute(_peerId, null);
        if (mounted) setState(() => _muted = false);
      } catch (e) {
        _fail(e);
      }
      return;
    }
    final d = await showMutePicker(context);
    if (d == null || !mounted) return;
    final until = d == Duration.zero
        ? DateTime.utc(2099).toIso8601String()
        : DateTime.now().toUtc().add(d).toIso8601String();
    try {
      await _api.setChatMute(_peerId, until);
      if (mounted) setState(() => _muted = true);
    } catch (e) {
      _fail(e);
    }
  }

  Future<void> _editDisappearing() async {
    final sec = await showDisappearingPicker(context, _disappearingSec);
    if (sec == null || !mounted) return;
    try {
      await _api.setDisappearing(_peerId, sec);
      if (mounted) setState(() => _disappearingSec = sec);
    } catch (e) {
      _fail(e);
    }
  }

  Future<void> _toggleBlock() async {
    final next = !_blocked;
    try {
      await _api.blockContact(_peerId, on: next);
      if (mounted) setState(() => _blocked = next);
    } catch (e) {
      _fail(e);
    }
  }

  Future<void> _report() async {
    final res = await showChatReportPicker(context);
    if (res == null || !mounted) return;
    final last5 = widget.decryptedLastFive?.call() ?? const [];
    try {
      await _api.reportLast5(
        peerId: _peerId,
        reason: res.reason,
        decryptedLastFive: last5,
      );
      if (res.alsoBlock) {
        await _api.blockContact(_peerId, on: true);
        if (mounted) setState(() => _blocked = true);
      }
      if (mounted) _toast(_t.msgrChatReportSent);
    } catch (e) {
      _fail(e);
    }
  }

  String _disappearingLabel(int sec) {
    switch (sec) {
      case 86400:
        return _t.msgrChatDisap24h;
      case 604800:
        return _t.msgrChatDisap7d;
      case 7776000:
        return _t.msgrChatDisap90d;
      default:
        return _t.msgrChatDisapOff;
    }
  }

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    final about = '${_info['about'] ?? ''}';
    final phone = '${_info['phone'] ?? ''}';
    final relation = '${_info['relation'] ?? widget.member['relation'] ?? 'friend'}';
    final mediaCount = (_info['media_count'] as int?) ?? 0;
    final linkCount = (_info['link_count'] as int?) ?? 0;
    final docCount = (_info['doc_count'] as int?) ?? 0;
    final starredCount = (_info['starred_count'] as int?) ?? 0;
    final groupsInCommon =
        ((_info['groups_in_common'] as List?) ?? const []).cast<dynamic>();
    final fingerprint = (_info['encryption'] is Map)
        ? '${_info['encryption']['fingerprint'] ?? ''}'
        : '';

    return Scaffold(
      appBar: AppBar(title: Text(_t.msgrChatContactInfo)),
      body: _loading
          ? const SkeletonList(count: 4)
          : _loadFailed
              ? StateMessage(
                  icon: Icons.cloud_off_rounded,
                  title: _t.msgrChatContactInfo,
                  message: honestFailText(_t, _failCause, otherwise: _t.msgLoadFailed),
                  action: DsButton(
                    icon: Icons.refresh_rounded,
                    label: _t.retry,
                    onPressed: () {
                      setState(() => _loading = true);
                      _load();
                    },
                  ),
                )
              : ListView(
              children: [
_header(scheme, about),
const SizedBox(height: Gap.sm),
// connect-flow: Message / Audio call / Video call right here
                // (accepted contacts; calls follow the usual free-call rules).
                if (ConnectFlow.isAccepted(widget.member) && !_blocked)
                  Padding(
                    padding: const EdgeInsets.symmetric(horizontal: Gap.md),
                    child: ConnectActions(
                      onMessage: () => Navigator.of(context).maybePop(),
                      onAudio: () =>
                          ConnectFlow.call(context, widget.member, 'voice'),
                      onVideo: () =>
                          ConnectFlow.call(context, widget.member, 'video'),
                    ),
                  ),
const SizedBox(height: Gap.sm),
MsgrSetGroup([
// p3: profile note (24 h)
                if (_note != null)
                  _tile(Icons.sticky_note_2_rounded, _t.p3NoteOnProfile, _note!),
// About / phone
                if (about.isNotEmpty)
                  _tile(Icons.info_outline_rounded, _t.msgrContactAbout, about),
if (phone.isNotEmpty)
                  _tile(Icons.phone_rounded, _t.msgrContactPhone, phone),
]),
MsgrSetGroup([
// Media / links / docs
                ListTile(
                  leading: const Icon(Icons.perm_media_rounded),
                  title: Text(_t.msgrContactMediaLinksDocs),
                  subtitle: Text(notifLocalizeDigits(context, '$mediaCount · $linkCount · $docCount')),
                ),
// Starred
                ListTile(
                  leading: const Icon(Icons.star_outline_rounded),
                  title: Text(_t.msgrContactStarred),
                  subtitle: Text(notifLocalizeDigits(context, '$starredCount')),
                  trailing: const Icon(Icons.chevron_right_rounded),
                  onTap: () => Navigator.of(context).push(MaterialPageRoute(
                      builder: (_) => StarredMessagesScreen(
                          members: [widget.member]))),
                ),
]),
MsgrSetGroup([
// Mute
                SwitchListTile(
                  secondary: const Icon(Icons.notifications_off_rounded),
                  title: Text(_t.msgrChatMute),
                  value: _muted,
                  onChanged: _toggleMute,
                ),
// Disappearing
                ListTile(
                  leading: const Icon(Icons.timer_rounded),
                  title: Text(_t.msgrChatDisappearing),
                  subtitle: Text(_disappearingLabel(_disappearingSec)),
                  trailing: const Icon(Icons.chevron_right_rounded),
                  onTap: _editDisappearing,
                ),
]),
MsgrSetGroup([
// Encryption note
                ListTile(
                  leading: Icon(Icons.verified_user_rounded,
                      color: scheme.primary),
                  title: Text(_t.msgrContactEncryption),
                  subtitle: Text(fingerprint.isEmpty
                      ? _t.msgrContactEncryptionHint
                      : fingerprint),
                ),
// Relationship (Connected circle)
                _tile(
                  Icons.diversity_3_rounded,
                  _t.msgrContactRelationship,
                  CircleRelation.labelFor(_t, relation,
                      custom: '${_info['custom_label'] ?? widget.member['custom_label'] ?? ''}'),
                ),
]),
// Groups in common
                if (groupsInCommon.isNotEmpty) ...[
Padding(
                    padding: const EdgeInsets.fromLTRB(
                        Gap.lg, Gap.sm, Gap.lg, Gap.xs),
                    child: Text(_t.msgrContactGroupsInCommon,
                        style: Theme.of(context).textTheme.labelLarge),
                  ),
MsgrSetGroup([
for (final g in groupsInCommon)
                    ListTile(
                      leading: const Icon(Icons.groups_rounded),
                      title: Text('${(g is Map ? g['name'] : g) ?? ''}'),
                    ),
]),
],
// remote support (mockup 04): see + draw arrows + talk — never control
                if (FeatureFlags.instance.isOn('remote_support'))
MsgrSetGroup([
ListTile(
                    key: const Key('rs-contact-row'),
                    leading: const Icon(Icons.support_agent_rounded),
                    title: Text(_t.rsHubTitle),
                    subtitle: Text(_t.rsContactSub(_name)),
                    trailing: const Icon(Icons.chevron_right_rounded),
                    onTap: () => Navigator.of(context).push(MaterialPageRoute(
                        builder: (_) => RemoteSupportHubScreen(
                            member: {...widget.member, ..._info}))),
                  ),
]),
// c2-calls: per-contact ringtone (the phone's own picker)
                if (_peerId > 0) ...[
MsgrSetGroup([
SoundPickTile(
                      kind: SoundPickKind.contact, chatId: '$_peerId'),
]),
],
MsgrSetGroup([
// Block / Report
                ListTile(
                  leading: Icon(Icons.block_rounded, color: scheme.error),
                  title: Text(_blocked ? _t.circleUnblock : _t.circleBlock,
                      style: AType.bodyLarge.copyWith(color: scheme.ds.dangerInk, fontWeight: FontWeight.w600)),
                  onTap: _toggleBlock,
                ),
ListTile(
                  leading: Icon(Icons.flag_rounded, color: scheme.error),
                  title: Text(_t.circleReport,
                      style: AType.bodyLarge.copyWith(color: scheme.ds.dangerInk, fontWeight: FontWeight.w600)),
                  onTap: _report,
                ),
]),
const SizedBox(height: Gap.xl),
],
            ),
    );
  }

  Widget _header(ColorScheme scheme, String about) {
    final photo = '${widget.member['photo_link'] ?? widget.member['photo'] ?? ''}';
    // the person = the soft DS hero (photo, name, nickname, last seen)
    return Padding(
      padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.md, Gap.lg, 0),
      child: DsHeroCard(
      child: Column(
        children: [
          // x2-ticks (A3): cached real photo (signed link resolved,
          // refreshed when the contact changes it), initials otherwise.
          MsgrAvatar(
            key: const Key('x2-info-avatar'),
            name: _name,
            radius: 44,
            photoUrl: photo,
            photoV: '${widget.member['photo_v'] ?? ''}',
          ),
          const SizedBox(height: Gap.md),
          Text(_name,
              style: AType.titleLarge.copyWith(color: scheme.ds.text, fontWeight: FontWeight.w800),
              textAlign: TextAlign.center),
          // cde-chat: the REAL name stays the title; the chat's nickname
          // is shown under it.
          if (_nick.isNotEmpty)
            Padding(
              padding: const EdgeInsets.only(top: Gap.xs),
              child: Text(_t.cdeNickInfo(_nick),
                  key: const Key('cde-info-nickname'),
                  textAlign: TextAlign.center,
                  style: AType.bodyMedium.copyWith(color: scheme.ds.muted)),
            ),
          // mr1: the same full last-seen line as the chat header (live;
          // hidden by privacy -> no line).
          ValueListenableBuilder<Map<String, RtChatState>>(
            valueListenable: RealtimeChannel.instance.states,
            builder: (ctx, _, __) {
              final p = presenceLabel(
                  _t, RealtimeChannel.instance.stateOf('member', _peerId),
                  lang: Localizations.localeOf(ctx).languageCode,
                  use24h: MediaQuery.of(ctx).alwaysUse24HourFormat);
              if (p == null || p.isEmpty) return const SizedBox.shrink();
              return Padding(
                padding: const EdgeInsets.only(top: Gap.xs),
                child: Text(p,
                    key: const Key('mr1-info-last-seen'),
                    textAlign: TextAlign.center,
                    style: AType.bodyMedium.copyWith(color: scheme.ds.muted)),
              );
            },
          ),
        ],
      ),
    ));
  }

  Widget _tile(IconData icon, String label, String value) => ListTile(
        leading: Icon(icon),
        title: Text(value),
        subtitle: Text(label),
      );
}
