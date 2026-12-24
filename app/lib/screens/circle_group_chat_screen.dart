import 'dart:async';
import '../widgets/skeleton.dart' show SkeletonList;
import 'dart:convert';
import 'dart:io';

import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:intl/intl.dart' show DateFormat; // circlemedia
import '../p3/assisto_card.dart'; // p3
import '../assisto_share/share_card.dart'; // share
import '../assisto_share/share_card_view.dart'; // share
import '../p3/assisto_card_view.dart';
import '../p3/assisto_intent.dart';
import '../p3/assisto_sheet.dart';
import '../p3/scam_banner.dart';
import '../p3/scam_guard.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';
import 'package:http/http.dart' as http;
import 'package:path_provider/path_provider.dart';
import 'package:share_plus/share_plus.dart';

import '../api.dart';
import '../config.dart';
import '../crypto/e2e.dart';
import '../messaging/link_open.dart'; // circlea
import '../messaging/linkify.dart'; // circlea
import '../messaging/link_preview_client.dart'; // finish1: group link previews
import '../widgets/circle_bubble.dart' show e2rWaitingText; // e2e-recover
import '../widgets/chat_jump_to_latest.dart'; // wa-polish
import '../crypto/group_decrypt.dart'; // e2e-groups
import '../crypto/history_reshare.dart'; // e2e-groups
import '../crypto/identity_vault.dart'; // e2e-recover
import '../crypto/plain_cache.dart'; // e2e-recover
import '../crypto/key_service.dart';
import '../l10n/app_localizations.dart';
import '../messenger_admin_api.dart';
import '../messenger_group_api.dart';
import '../state.dart';
import '../theme.dart';
import '../widgets/circle_group_poll.dart';
import '../messaging/receipt_bus.dart';
import '../messaging/view_once.dart'; // viewonce: groups
import '../messaging/echo_reconcile.dart'; // md2
import '../messaging/disappear_sweep.dart'; // e-gaps
import '../messaging/chat_actions.dart'; // chat-actions
import '../messaging/chat_lock.dart'; // e-gaps
import '../messaging/bubble_toggle.dart'; // bubbles
import '../messaging/msg_native.dart'; // bubbles
import '../messaging/forward.dart'; // md2
import '../services/action_feedback.dart';
import '../messaging/media/media_actions.dart'; // md1
import '../messaging/media/media_bubble.dart';
import '../messaging/media/media_descriptor.dart';
import '../messaging/media/media_outbox.dart';
import '../messaging/media/media_send.dart';
import '../messaging/media/album.dart'; // circlemedia
import '../messaging/media/album_viewer.dart'; // circlemedia
import '../messaging/media/photo_album_view.dart'; // circlemedia
import '../messaging/media/voice_hold_mic.dart'; // wa-polish2
import '../messaging/media/media_store.dart';
import '../widgets/circle_attach_sheet.dart';
import '../messaging/badges_bus.dart';
import '../messaging/chat_header.dart'; // t1-ticks
import '../messaging/date_separators.dart'; // t1-ticks
import '../messaging/bubble_grouping.dart'; // wa-polish2
import '../messaging/mc_version_gate.dart'; // t1-ticks
import '../messaging/c3_api.dart';
import '../messaging/msg_notify.dart';
import '../messaging/msg_ticks.dart';
import '../messaging/msg_widgets.dart';
import '../messaging/presence_label.dart';
import '../messaging/unread_store.dart';
import '../realtime/realtime_channel.dart';
import '../widgets/group_menu_media.dart';
import '../widgets/group_export.dart';
import '../widgets/group_menu_sheet.dart';
import '../widgets/msgr_mod_report_sheet.dart';
import 'circle_group_info_screen.dart';
import '../widgets/paywall_sheet.dart'; // p2-money
import '../calls/group_call_api.dart'; // group-calls
import '../calls/group_call_controller.dart' show GroupCallError; // group-calls
import '../calls/group_call_join_bar.dart'; // group-calls
import '../halaladz/hidden_admin.dart'; // hidden-admin
import 'group_call_screen.dart'; // group-calls
import '../messaging/chat_decor/chat_control.dart'; // cde-chat
import '../messaging/chat_decor/chat_themes.dart';
import '../messaging/chat_decor/decor_chat.dart';
import '../messaging/chat_decor/decor_sheets.dart';
import '../messaging/chat_decor/decor_store.dart';
import '../messaging/chat_decor/system_line.dart';
import '../messaging/media/media_prep.dart' show pickPhoto, MediaDraft;
import '../messaging/media/video_player_screen.dart' show openVideoPlayer; // mc-media2
import '../messaging/share/share_flow.dart'
    show isShareAttach, runShareAttach, shareBubbleBody, wireLiveLocation;
import '../messaging/share/share_payload.dart'
    show kShareKinds, mc2ForwardKind, mc2ForwardText, shareFallback;
import '../widgets/notif_models.dart' show notifLocalizeDigits;
import 'package:assisto/widgets/app_sheet.dart';
import '../offline/offline_store.dart'; // offline1st
import '../widgets/mess_group_card.dart'; // messv2
import '../messaging/outbox.dart'; // offline2
import '../services/error_kind.dart'; // offline2
import '../messaging/group_msg_actions.dart'; // gap-circle
import '../messaging/ai_reply/ai_reply.dart'; // ai-reply-core
import '../messaging/ai_reply/ai_reply_widgets.dart'; // ai-reply-core
import '../feature_flags.dart'; // ai-reply-core

/// End-to-end-encrypted GROUP chat (M2 item 7).
///
/// E2E FAN-OUT (software fallback): a group message is encrypted ONCE PER
/// RECIPIENT with crypto/e2e.dart (the pairwise fallback) and relayed as a
/// single envelope carrying a {recipient_id: {ciphertext,nonce}} map
/// (per_recipient). The server stores ciphertext only and never holds a group
/// key — exactly like 1:1. When OpenMLS lands it replaces fan-out with one
/// group ciphertext; the envelope shape is unchanged (see
/// core/logic/circle_groups.build_group_fanout + the E2E/GROUP-KEY statement).
///
/// Features wired here: post (announcements-only gate for members), @mentions,
/// reply, reactions, polls, pinned, leave, report, and the group voice/video
/// call launch (video requires a Premium initiator — reuses
/// core/logic/circle_calls.can_place_call via can_place_group_call).
///
/// Backend seam (integrator wires these — see MIGRATION NOTE in the report):
///   GET  /circle/groups/<id>/messages        -> ciphertext envelopes
///   POST /circle/groups/<id>/messages         -> send (per_recipient fan-out)
///   POST /circle/groups/<id>/messages/<m>/react
///   POST /circle/groups/<id>/messages/<m>/pin  (admin)
///   POST /circle/groups/<id>/leave
///   POST /circle/groups/<id>/report
///   POST /circle/groups/<id>/call              -> {kind: voice|video}
///   GET  /circle/groups/<id>/members           -> members (+role, +public_key)
class CircleGroupChatScreen extends StatefulWidget {
  final Map<String, dynamic> group;
  final IdentityKeyPair identity;
  final List<Map<String, dynamic>> circleMembers;

  /// bubbles: inside the floating bubble window — calls are replaced by
  /// "Open in Assisto" (calls run in the full app).
  final bool bubble;
  const CircleGroupChatScreen({
    super.key,
    required this.group,
    required this.identity,
    this.circleMembers = const [],
    this.bubble = false,
    this.initialDraft, // messv2: a mess month report to send (E2E)
  });

  /// messv2: prefilled composer text (the user reviews and taps Send; it is
  /// sealed like every group message).
  final String? initialDraft;

  @override
  State<CircleGroupChatScreen> createState() => _CircleGroupChatScreenState();
}

class _CircleGroupChatScreenState extends State<CircleGroupChatScreen> {
  final _e2e = SoftwareE2E();
  final _input = TextEditingController();
  final _inputFocus = FocusNode(); // db1
  // finish1: link previews in GROUP chats — built on this phone while typing,
  // sealed to every member with the text (per_recipient lp_ciphertext), so
  // Assisto never sees the link. Same opt-out as 1:1 (Settings > Messages).
  LinkPreviewData? _draftPreview;
  String? _draftUrl;
  String? _dismissedUrl;
  Timer? _previewDebounce;
  final Map<String, LinkPreviewData> _lpSent = {}; // my sends (id / cmid)
  final Map<String, LinkPreviewData?> _lpCache = {}; // id|ring -> decrypted
  final _scroll = ScrollController();

  List<Map<String, dynamic>> _messages = [];
  // ai-reply-core: groups are Suggest-only (the server enforces it)
  AiReplyState? _ai;
  List<String> _aiChips = const [];
  String _aiChipsFor = '';
  bool _aiLoading = false;
  String _aiNote = '';
  bool _aiHidden = false;
  List<Map<String, dynamic>> _members = [];
  bool _loading = true;
  bool _loadFailed = false; // §21 honest load error + retry
  bool _sending = false;
  // §21 failed-send: the last text that could not be sent, kept so the user can
  // resend without retyping. Null when the last send succeeded.
  String? _failedText;
  Map<String, dynamic>? _replyTo;
  Map<String, dynamic>? _editing; // gap-circle: my text being edited

  // Group ⋮ driven UI modes.
  bool _searching = false;
  String _searchQuery = '';
  bool _selecting = false;
  final Set<String> _selected = {};
  bool get _isFavourite => widget.group['favourite'] == true;

  // c3-msg: live typing (RealtimeChannel), seen on open, light poll while
  // open so ticks and new messages update without a manual refresh.
  final _rt = RealtimeChannel.instance;
  Timer? _poll;
  int get _gid => int.tryParse(_groupId) ?? 0;
  String get _chatKey => 'group:$_gid';

  // e2-keys item 2: reversed + paged, opens at the latest message or at the
  // "N unread messages" divider — never renders from the top.
  static const int _pageSize = 50;
  bool _hasMore = false;
  bool _loadingOlder = false;
  bool _loadedOnce = false;
  int _unreadAtOpen = 0;
  String? _firstUnreadId;
  bool _positioned = true;
  final GlobalKey _dividerKey = GlobalKey();

  // cde-chat (order 6 D + E): the group's shared theme + nicknames.
  late final DecorChat _decor =
      DecorChat(api: _api, chatKey: _chatKey, chatId: _gid, group: true);
  final Map<String, ChatControl?> _ctrlCache = {};
  Future<AiThemeOffer?>? _aiOffer;

  void _onDecor() {
    if (mounted) setState(() {});
  }

  @override
  void initState() {
    super.initState();
    _input.addListener(_onDraftForPreview); // finish1
    if ((widget.initialDraft ?? '').isNotEmpty) _input.text = widget.initialDraft!; // messv2
    DecorStore.instance.revision.addListener(_onDecor); // cde-chat
    if (_gid > 0) unawaited(_decor.load());
    MsgActiveChat.current = _chatKey;
    UnreadStore.instance.clear(_chatKey);
    unawaited(FlnMsgSink().cancel('group', _gid));
    unawaited(loadChatBubble('group', _gid).then((v) {
      if (mounted) setState(() => _bubbleOn = v); // bubbles: default ON
    }));
    _rt.acquire();
    _rt.states.addListener(_onRt);
    _scroll.addListener(_onScroll);
    // mc-media2: live locations from this phone update while Assisto is open
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) wireLiveLocation(_api);
    });
    ShareCardView.refreshAll(); // share: every card asks for its current state again
    _load().then((_) {
      _markSeen();
      unawaited(_aiLoad()); // ai-reply-core
    });
    _poll = Timer.periodic(const Duration(seconds: 8), (_) => _pollMessages());
    // md1: media sends of this group (progress ring) + decrypted-file dir.
    MediaOutbox.instance.identity ??= () async => widget.identity;
    MediaOutbox.instance.changes.addListener(_onMediaJobs);
    Outbox.instance.changes.addListener(_onOutbox); // offline2
    unawaited(_reloadQueued()); // offline2
    _mediaSentSub = MediaOutbox.instance.sent.listen((s) {
      if (s.chatKind == 'group' && s.chatId == _gid) unawaited(_pollMessages());
    });
    unawaited(_onMediaJobsAsync());
    unawaited(MediaDirs.root().then((_) {
      if (mounted) setState(() {});
    }, onError: (Object e) => KeyService.instance.log.add('md1 dir ${e.runtimeType}')));
    // x2-ticks: live ticks + instant refresh on a new message.
    _rcptSub = ReceiptBus.instance.updates.listen(_onReceipt);
    _newSub = ReceiptBus.instance.newMessages.listen((c) {
      if (c == _chatKey) unawaited(_pollMessages());
    });
  }

  // ---- md1: E2E media ----
  List<MediaJob> _mediaJobs = const [];
  StreamSubscription<MediaSent>? _mediaSentSub;
  // md2: my SENT messages whose server copy is not in the list yet (text
  // and finished media). Drawn until the row with the same id /
  // client_msg_id is listed, then dropped in that same frame — no flicker.
  List<Map<String, dynamic>> _echoes = const [];
  final SentEchoes _sentEchoes = SentEchoes();
  // decrypted plaintext per message (BigInt X25519 is slow on low-end
  // phones; never re-decrypt the same envelope on every frame)
  final Map<String, String> _ptCache = {};

  void _onMediaJobs() => unawaited(_onMediaJobsAsync());

  Future<void> _onMediaJobsAsync() async {
    final jobs = await MediaOutbox.instance.forChat('group', _gid);
    if (!mounted) return;
    final now = jobs.map((j) => j.id).toSet();
    setState(() {
      // md2: a finished job becomes its final bubble in the SAME frame.
      final have = _listedIds();
      for (final j in _mediaJobs) {
        if (now.contains(j.id)) continue;
        final s = MediaOutbox.instance.recentlySent[j.id];
        if (s == null || s.desc == null) continue; // cancelled: gone
        final lid = s.serverId.isNotEmpty ? s.serverId : j.id;
        if (have.contains(lid) || have.contains(j.id)) continue;
        if (s.control != null) _ctrlCache[lid] = ChatControl.fromJson(s.control); // cde-chat
        _addEcho({
          'id': lid,
          'client_msg_id': j.id,
          'mine': true,
          'content_type': s.desc!.kind,
          'md1_desc': s.desc,
          if (j.viewOnce) 'view_once': true, // viewonce: the "1" tile, never the photo
          'sender_id': _myUserId,
          'status': 'sent',
          'created_at': (s.at ?? j.at).toUtc().toIso8601String(),
        });
      }
      _mediaJobs = jobs;
    });
  }

  /// md2: forward a text / photo / voice / document to any chat (member or
  /// group). Media reuses the same blob + key — no re-upload.
  Future<void> _forward(Map<String, dynamic> msg) async {
    if (msg['view_once'] == true) return; // viewonce: never forwarded
    final media = _mediaOf(msg);
    final ct0 = '${msg['content_type'] ?? 'text'}';
    final dec1 = media != null ? media.encode() : _decryptForMe(msg);
    // share: a Share card forwards as its readable text, never the card JSON
    final dec0 = (dec1 != null && _shareCard(msg) != null) ? cardFallback(dec1) : dec1;
    final plain = dec0 == null || media != null ? dec0 : mc2ForwardText(ct0, dec0); // mc-media2
    if (plain == null || plain.isEmpty) return;
    List<ForwardTarget> targets;
    try {
      targets = await loadForwardTargets(_api);
    } catch (e) {
      if (mounted) showActionFailed(context, 'md2_fwd_targets', e);
      return;
    }
    if (!mounted) return;
    if (targets.isEmpty) {
      _toast(_t.grpActionFailed);
      return;
    }
    final pick = await pickForwardTarget(context, targets);
    if (pick == null || !mounted) return;
    final hops = (msg['forward_hops'] is int ? msg['forward_hops'] as int : 0) + 1;
    final payload = ForwardPayload(
        plaintext: plain,
        contentType: media?.kind ?? mc2ForwardKind(ct0),
        blobRef: media?.ref,
        hops: hops);
    final cmid = 'fwd-${DateTime.now().microsecondsSinceEpoch}';
    try {
      if (pick.isGroup) {
        final sid = await forwardToGroup(_api, widget.identity, pick.id, payload,
            e2e: _e2e, clientMsgId: cmid);
        if (pick.id == _gid && mounted) {
          setState(() => _addEcho({
                'id': sid.isEmpty ? cmid : sid,
                'client_msg_id': cmid,
                'mine': true,
                'content_type': payload.contentType,
                if (media != null) 'md1_desc': media else 'md2_plain': plain,
                'sender_id': _myUserId,
                'forwarded': true,
                'forward_hops': hops,
                'status': 'sent',
                'created_at': DateTime.now().toUtc().toIso8601String(),
              }));
          unawaited(_pollMessages());
        }
      } else {
        await forwardToMember(_api, widget.identity, pick, payload,
            e2e: _e2e, clientMsgId: cmid);
      }
      if (mounted) _toast(_t.c3Forwarded(pick.name));
    } catch (e) {
      if (mounted) showActionFailed(context, 'md2_forward', e);
    }
  }

  /// Every id AND client_msg_id in the fetched list.
  Set<String> _listedIds() => {
        for (final m in _messages) ...[
          '${m['id']}',
          if ('${m['client_msg_id'] ?? ''}'.isNotEmpty) '${m['client_msg_id']}',
        ]
      };

  // ---- offline2: group messages written offline ----------------------------
  // Encrypted per recipient when written, kept in the encrypted outbox, drawn
  // with the clock until the network is back; then sent in order (same
  // client_msg_id -> the server never stores one twice).
  List<OutboxItem> _queued = const [];

  void _onOutbox() => unawaited(_reloadQueued());

  Future<void> _reloadQueued() async {
    final now = await Outbox.instance.forChat('group', _gid);
    if (!mounted) return;
    final ids = now.map((i) => i.id).toSet();
    var sentSome = false;
    setState(() {
      for (final q in _queued) {
        if (ids.contains(q.id) || !Outbox.instance.recentlySent.contains(q.id)) continue;
        sentSome = true;
        // sent: an ordinary "sent" bubble until the server copy is listed
        _addEcho(_queuedRow(q, 'sent'));
      }
      _queued = now;
    });
    if (sentSome) unawaited(_pollMessages());
  }

  Map<String, dynamic> _queuedRow(OutboxItem q, String status) => {
        'id': q.id,
        'client_msg_id': q.id,
        'mine': true,
        'content_type': 'text',
        'md2_plain': q.text,
        'sender_id': _myUserId,
        'status': status,
        'created_at': q.at.toUtc().toIso8601String(),
      };

  void _addEcho(Map<String, dynamic> e) {
    _sentEchoes.track('${e['id']}', '${e['client_msg_id'] ?? ''}');
    _echoes = [..._echoes.where((x) => x['id'] != e['id']), e];
  }

  /// Drop the echoes whose server copy is now in [_messages].
  void _pruneEchoes() {
    if (_echoes.isEmpty) return;
    final ids = {for (final m in _messages) '${m['id']}'};
    final cmids = fetchedClientIds(_messages);
    final waiting = _sentEchoes.awaiting(ids: ids, cmids: cmids);
    _echoes = _echoes.where((e) => waiting.contains('${e['id']}')).toList();
  }

  bool get _canAttach => circleAttachKinds().isNotEmpty;

  Future<void> _attach() async {
    final kind = await showCircleAttachSheet(context);
    if (kind == null || !mounted) return;
    if (isShareAttach(kind)) {
      // mc-media2: location / live location / contact card (inline E2E)
      final sent = await runShareAttach(context, kind, chatKind: 'group', chatId: _gid);
      if (sent != null && mounted) unawaited(_pollMessages());
      return;
    }
    // circlemedia: gallery (many at once) / camera → album preview → album
    if (kind == CircleAttachKind.gallery || kind == CircleAttachKind.camera) {
      final jobs = await pickPreviewAndQueuePhotos(context, _api,
          camera: kind == CircleAttachKind.camera,
          chatKind: 'group',
          chatId: _gid,
          replyTo: _replyTo == null ? null : '${_replyTo!['id']}');
      if (jobs.isEmpty || !mounted) return;
      final ids = {for (final j in jobs) j.id};
      setState(() {
        _mediaJobs = [..._mediaJobs.where((j) => !ids.contains(j.id)), ...jobs];
        _replyTo = null;
      });
      return;
    }
    // calls-presence: "<name> is recording audio…" for the group
    final draft = await pickMediaDraft(context, _api, kind,
        onRecording: (on) => on
            ? _rt.recordingStarted('group', _gid)
            : _rt.recordingStopped('group', _gid));
    if (draft == null || !mounted) return;
    await _queueDraft(draft);
  }

  // wa-polish2: the composer mic (hold to record) — same voice-note path as
  // the attach sheet (recorder seam -> MediaDraft -> E2E media outbox).
  // (Not disposed: a finishing recording may still report after the pop.)
  final VoiceHoldController _voiceHold = VoiceHoldController();
  bool get _canVoice =>
      _canAttach && circleAttachKinds().contains(CircleAttachKind.voice);

  void _voiceSignal(bool on) => on
      ? _rt.recordingStarted('group', _gid)
      : _rt.recordingStopped('group', _gid);

  /// Mic tap: the hands-free recorder sheet (the attach sheet's voice note).
  Future<void> _recordHandsFree() async {
    final draft = await pickMediaDraft(context, _api, CircleAttachKind.voice,
        onRecording: _voiceSignal);
    if (draft == null || !mounted) return;
    await _queueDraft(draft);
  }

  Future<void> _queueDraft(MediaDraft draft) async {
    if (!mounted) return;
    final job = await confirmAndQueueMedia(context, draft,
        chatKind: 'group',
        chatId: _gid,
        replyTo: _replyTo == null ? null : '${_replyTo!['id']}');
    if (job == null || !mounted) return;
    setState(() {
      _mediaJobs = [..._mediaJobs.where((j) => j.id != job.id), job];
      _replyTo = null;
    });
  }

  // ---- viewonce: view-once in groups (each member opens once) ------------
  Widget _viewOnceItem(Map<String, dynamic> msg) {
    final mine = msg['mine'] == true;
    final id = '${msg['id'] ?? ''}';
    final opened = msg['view_once_opened'] == true || (!mine && ViewOnceStore.instance.isOpenedSync(id));
    final expired = msg['view_once_expired'] == true;
    final desc = (mine || opened || expired) ? null : _mediaOf(msg);
    final fg = Theme.of(context).colorScheme.onSurface;
    return Align(
      alignment: mine ? Alignment.centerRight : Alignment.centerLeft,
      child: Card(
        margin: const EdgeInsets.symmetric(vertical: Gap.xs),
        child: Padding(
          padding: const EdgeInsets.symmetric(horizontal: Gap.md, vertical: Gap.sm),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            mainAxisSize: MainAxisSize.min,
            children: [
              if (!mine)
                Text(_senderName(msg),
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: Theme.of(context)
                        .textTheme
                        .labelLarge
                        ?.copyWith(color: Theme.of(context).colorScheme.primary)),
              ViewOnceTile(
                key: ValueKey('e-vo-$id'),
                mine: mine,
                opened: opened,
                fg: fg,
                kind: '${msg['content_type'] ?? 'photo'}',
                openedAt: DateTime.tryParse('${msg['view_once_opened_at'] ?? ''}'),
                expired: expired,
                openCount: (msg['view_once_open_count'] as num?)?.toInt(),
                openTotal: (msg['view_once_total'] as num?)?.toInt(),
                onOpen: (_selecting || desc == null) ? null : () => _openGroupViewOnce(msg, desc),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Future<void> _openGroupViewOnce(Map<String, dynamic> msg, MediaDescriptor d) async {
    final id = '${msg['id'] ?? ''}';
    await openViewOnce(context,
        msgId: id, desc: d, deps: ViewOnceDeps.real((_) async {}, api: _api));
    if (!mounted) return;
    setState(() => msg['view_once_opened'] = true);
  }

  /// The media descriptor of a photo / voice / document message, decrypted
  /// on this phone (null for text or when it can't be decrypted here).
  MediaDescriptor? _mediaOf(Map<String, dynamic> msg) {
    final local = msg['md1_desc']; // md2: my finished send (local bubble)
    if (local is MediaDescriptor) return local;
    if (!kMd1Kinds.contains('${msg['content_type'] ?? 'text'}')) return null;
    final raw = _decryptRaw(msg);
    return raw == null ? null : MediaDescriptor.tryParse(raw);
  }

  void _openFile(File f, MediaDescriptor d) {
    if (d.kind == 'photo') {
      unawaited(openPhotoViewer(context, f, d));
    } else if (d.kind == 'document') {
      unawaited(openDocumentSheet(context, f, d));
    } else if (d.kind == 'video') {
      unawaited(openVideoPlayer(context, f, caption: d.caption)); // mc-media2
    }
  }

  // ---- x2-ticks ----
  StreamSubscription<ReceiptUpdate>? _rcptSub;
  StreamSubscription<String>? _newSub;
  bool _seenPending = false;

  /// hidden-admin: the server answered 403 use_official_profile for this
  /// group — this personal account is a hidden admin here. Stop "seen"
  /// (no error loop) and show the how-to-post note instead of the composer.
  bool _hiddenAdmin = false;

  void _enterHiddenAdmin() {
    _seenPending = false;
    if (_hiddenAdmin || !mounted) return;
    setState(() => _hiddenAdmin = true);
  }

  void _onReceipt(ReceiptUpdate u) {
    if (!mounted || u.chat != _chatKey) return;
    var changed = false;
    final next = [
      for (final m in _messages)
        if (m['mine'] == true && u.statuses['${m['id']}'] != null)
          () {
            final merged = mergeStatus(
                '${m['status'] ?? 'sent'}', u.statuses['${m['id']}']!);
            if (merged == '${m['status'] ?? 'sent'}') return m;
            changed = true;
            return {...m, 'status': merged};
          }()
        else
          m
    ];
    if (changed) setState(() => _messages = next);
  }

  /// Blue ✓✓ only when this chat is really on screen (route on top).
  bool get _visibleNow {
    if (!mounted) return false;
    final ls = WidgetsBinding.instance.lifecycleState;
    if (ls != null && ls != AppLifecycleState.resumed) return false;
    final route = ModalRoute.of(context);
    return route == null || route.isCurrent;
  }
  // ---- /x2-ticks ----

  @override
  void dispose() {
    unawaited(PlainCache.instance.persist()); // e2e-recover
    _ringWait?.cancel(); // e2e-groups
    _previewDebounce?.cancel(); // finish1
    _input.removeListener(_onDraftForPreview);
    DecorStore.instance.revision.removeListener(_onDecor); // cde-chat
    if (MsgActiveChat.current == _chatKey) MsgActiveChat.current = null;
    _poll?.cancel();
    MediaOutbox.instance.changes.removeListener(_onMediaJobs);
    Outbox.instance.changes.removeListener(_onOutbox); // offline2
    _mediaSentSub?.cancel();
    _rcptSub?.cancel(); // x2-ticks
    _newSub?.cancel();
    _rt.states.removeListener(_onRt);
    _rt.typing('group', _gid, 'stop');
    _rt.release();
    _input.dispose();
    _inputFocus.dispose(); // db1
    _scroll.dispose();
    super.dispose();
  }

  void _onRt() {
    if (mounted) setState(() {});
  }

  Future<void> _markSeen() async {
    if (_hiddenAdmin) return; // hidden-admin: the server refuses it; never retry
    // e-gaps: never "seen" behind the chat lock
    if (ChatLockStore.instance.isLockedSync(_chatKey) &&
        !ChatLockSession.isChatOpen(_chatKey)) {
      return;
    }
    if (!_visibleNow) {
      _seenPending = true; // x2-ticks: covered / backgrounded → not read yet
      return;
    }
    _seenPending = false;
    UnreadStore.instance.clear(_chatKey);
    try {
      await _api.c3ChatSeen('group', _gid);
      BadgesBus.instance.poke(); // b2-badges: home badge re-fetch
    } catch (e) {
      // hidden-admin: a refusal for this account is final for this chat.
      if (isUseOfficialProfile(e)) _enterHiddenAdmin();
      // Otherwise retried on the next poll tick / reopen; the local badge is
      // already 0.
    }
  }

  bool _pollBusy = false;
  Future<void> _pollMessages() async {
    if (_pollBusy || _loading || !mounted) return;
    final ls = WidgetsBinding.instance.lifecycleState;
    if (ls != null && ls != AppLifecycleState.resumed) return;
    _pollBusy = true;
    try {
      final msg = await _api
          .getJson('/circle/groups/$_groupId/messages?limit=$_pageSize');
      final next = _withOlder(((msg['results'] ?? msg['messages'] ?? []) as List)
          .cast<Map<String, dynamic>>());
      final known = _messages.map((m) => '${m['id']}').toSet();
      final fresh = next.any((m) => m['mine'] != true && !known.contains('${m['id']}'));
      final changed = next.length != _messages.length ||
          fresh ||
          [for (var i = 0; i < next.length && i < _messages.length; i++) i]
              .any((i) =>
              '${next[i]['status']}' != '${_messages[i]['status']}' ||
              // e2e-groups: a re-shared copy arrived for an old message
              '${(next[i]['copy'] as Map?)?['ciphertext']}' !=
                  '${(_messages[i]['copy'] as Map?)?['ciphertext']}' ||
              // mc-media2: a live location's newest point (in place)
              '${next[i]['nonce']}' != '${_messages[i]['nonce']}' ||
              // share: an edit or a delete of a message (a Share card too)
              '${next[i]['edited_at']}' != '${_messages[i]['edited_at']}' ||
              '${next[i]['deleted']}' != '${_messages[i]['deleted']}');
      // share: a TP / SL reply, edit or delete -> cards on screen re-ask
      if (changed && _shareCards.values.any((c) => c != null)) {
        ShareCardView.refetchVisible();
      }
      if (changed && mounted) {
        setState(() {
          _messages = next;
          _pruneEchoes(); // md2: same frame as the server copy appearing
        });
        _foldControls(); // cde-chat
        _askMissing(); // e2e-groups
        _aiOnNew(); // ai-reply-core
      }
      if (fresh || _seenPending) unawaited(_markSeen());
    } catch (_) {
    } finally {
      _pollBusy = false;
    }
  }

  ApiClient get _api => context.read<AppState>().api;
  AppLocalizations get _t => AppLocalizations.of(context);

  String get _groupId => '${widget.group['id']}';

  /// The current user's role in this group (admin|member). Defaults to member.
  String get _myRole => '${widget.group['my_role'] ?? 'member'}';

  bool get _announcementsOnly => widget.group['announcements_only'] == true;

  /// In announcements-only mode only admins may post (mirrors
  /// core/logic/circle_groups.can_post).
  bool get _canPost =>
      !_hiddenAdmin && (!_announcementsOnly || _myRole == 'admin');

  /// Keep the older pages already loaded (scroll-up) when the newest page
  /// is re-read.
  List<Map<String, dynamic>> _withOlder(List<Map<String, dynamic>> page) {
    if (page.isEmpty) return page;
    final oldest = int.tryParse('${page.first['id']}');
    if (oldest == null) return page;
    final ids = page.map((m) => '${m['id']}').toSet();
    final older = _messages.where((m) {
      final n = int.tryParse('${m['id']}');
      return n != null && n < oldest && !ids.contains('${m['id']}');
    }).toList();
    return [...older, ...page];
  }

  Future<void> _load() async {
    // e2e-recover: key ring + local plaintext cache, in parallel (never
    // delays the first frame); a rebuild re-opens what they unlock.
    final uid = context.read<AppState>().user?.id;
    final ringF = IdentityVault.instance.ring();
    unawaited(() async {
      try {
        final r = await ringF;
        await PlainCache.instance.warm(uid);
        if (!mounted) return;
        setState(() => _ring = r);
      } catch (_) {} // best-effort: key ring is optional, chat still opens
    }());
    // e2e-groups: "cannot open" is only trusted once the key ring was tried
    // (or a slow keystore gave up); then ask the other members' phones.
    void ready() {
      _ringWait?.cancel();
      if (_ringReady) return;
      _ringReady = true;
      if (mounted) _askMissing();
    }
    _ringWait ??= Timer(const Duration(seconds: 4), ready);
    unawaited(ringF.then((_) => ready(), onError: (_) => ready()));
    // offline1st: the newest page + members open AT ONCE from this phone's
    // encrypted copy (group E2E ciphertext as relayed); the network replaces it.
    final slot = OfflineStore.chatSlot('group', _groupId);
    var cachedShown = false; // offline2: a saved copy (even an empty one)
    if (!_loadedOnce && _messages.isEmpty) {
      final c = await OfflineStore.instance.read(uid, slot);
      if (c is Map && c['page'] is List && mounted && _messages.isEmpty) {
        List<Map<String, dynamic>> rows(Object? l) => (l is List ? l : const [])
            .whereType<Map>()
            .map((e) => e.cast<String, dynamic>())
            .toList();
        cachedShown = true;
        setState(() {
          _members = rows(c['members']);
          _messages = rows(c['page']);
          _hasMore = c['has_more'] == true;
          _loading = false;
        });
      }
    }
    // Spinner only on the very first load — a reload after send/react/pin
    // keeps the list on screen (no flash, no jump).
    if (mounted && !_loading && !_loadedOnce && _messages.isEmpty) {
      setState(() => _loading = true);
    }
    try {
      final mem = await _api.getJson('/circle/groups/$_groupId/members');
      _members = ((mem['results'] ?? mem['members'] ?? []) as List)
          .cast<Map<String, dynamic>>();
      final msg = await _api
          .getJson('/circle/groups/$_groupId/messages?limit=$_pageSize');
      final page = ((msg['results'] ?? msg['messages'] ?? []) as List)
          .cast<Map<String, dynamic>>();
      unawaited(OfflineStore.instance.write(uid, slot,
          {'members': _members, 'page': page, 'has_more': msg['has_more'] == true}));
      if (!_loadedOnce) {
        _messages = page;
        _hasMore = msg['has_more'] == true;
        final unseen = page.where((m) => m['unseen'] == true).toList();
        _unreadAtOpen = unseen.length;
        _firstUnreadId = unseen.isEmpty ? null : '${unseen.first['id']}';
        _p3UnreadFrom ??= _firstUnreadId; // p3: "summarize unread" anchor
        _positioned = _unreadAtOpen <= 3;
      } else {
        _messages = _withOlder(page);
      }
      _loadedOnce = true;
      _loadFailed = false;
      _pruneEchoes(); // md2
      _foldControls(); // cde-chat
      _askMissing(); // e2e-groups
    } catch (_) {
      // Keep any already-loaded messages visible; only flag the error so the
      // UI can offer Retry instead of silently showing an empty chat.
      // offline2: a saved copy is on screen (a new group may have no
      // messages yet) -> the composer stays, the Offline strip says the rest
      _loadFailed = _messages.isEmpty && !cachedShown;
    }
    if (mounted) {
      setState(() => _loading = false);
      if (!_positioned) {
        WidgetsBinding.instance
            .addPostFrameCallback((_) => unawaited(_placeAtDivider()));
      }
    }
  }

  /// My member id in this group, resolved from the roster (is_self) and falling
  /// back to the group-level my_member_id the backend attaches per viewer.
  String get _myMemberId {
    for (final m in _members) {
      if (m['is_self'] == true) return '${_idOf(m)}';
    }
    return '${widget.group['my_member_id'] ?? ''}';
  }

  /// Recipients = every ACTIVE member except me. Excludes my own roster row
  /// (is_self / my_member_id) rather than guessing by key_id, so I never
  /// encrypt a copy addressed to myself.
  List<Map<String, dynamic>> get _recipients {
    return _others
        .where((m) => '${m['public_key'] ?? ''}'.isNotEmpty)
        .toList();
  }

  /// Every other active member, with or without a published key.
  List<Map<String, dynamic>> get _others {
    final mine = _myMemberId;
    return _members
        .where((m) => m['is_self'] != true && '${_idOf(m)}' != mine)
        .toList();
  }

  /// e2-keys: re-read the roster (keys are LIVE from the per-user directory)
  /// and silently ask every keyless co-member's phone to publish. Never
  /// shown to the user.
  Future<void> _refreshRosterKeys() async {
    try {
      final mem = await _api
          .getJson('/circle/groups/$_groupId/members')
          .timeout(const Duration(seconds: 6));
      final next = ((mem['results'] ?? mem['members'] ?? []) as List)
          .cast<Map<String, dynamic>>();
      if (next.isNotEmpty) _members = next;
    } catch (_) {}
    for (final m in _others.where((m) => '${m['public_key'] ?? ''}'.isEmpty)) {
      final uid = m['user_id'];
      if (uid == null) continue;
      unawaited(_api
          .postJson('/circle/keys/request', {'user_id': uid})
          .then((_) {}, onError: (_) {}));
      KeyService.instance.log.add('group $_gid: asked member $uid for key');
    }
  }

  /// Encrypt [plaintext] ONCE PER RECIPIENT (fallback fan-out) and POST a single
  /// envelope with a per_recipient ciphertext map. The server stores ciphertext
  /// only. Mirrors core/logic/circle_groups.build_group_fanout.
  Future<bool> _send({String? resendText, bool asCard = false}) async {
    final text = resendText ?? _input.text.trim();
    // db1: Send on an empty box opens the keyboard instead of doing nothing.
    if (text.isEmpty && resendText == null && !_sending && _canPost) {
      _inputFocus.requestFocus();
      return false;
    }
    if (text.isEmpty || _sending || !_canPost) return false;
    // gap-circle: Send while editing = save the edit (re-sealed per member)
    if (_editing != null && resendText == null && !asCard) {
      return _applyEdit(_editing!, text);
    }
    _rt.typing('group', _gid, 'stop');
    // p3: "@Assisto …" is a command to Assisto, never sent to the group.
    final p3i = (resendText == null && !asCard) ? parseAssisto(text) : null;
    if (p3i != null) {
      setState(() {
        _input.clear();
        _p3HintShown = false;
      });
      unawaited(_openAssisto(intent: p3i));
      return false;
    }
    setState(() {
      _sending = true;
      _failedText = null;
      _unreadAtOpen = 0;
      _firstUnreadId = null;
    });
    // e2-keys: keys re-read before each send; keyless members are asked
    // silently. If NOBODY can be encrypted to yet, wait briefly for the
    // background publish instead of showing a key error.
    await _refreshRosterKeys();
    for (var i = 0; i < 3 && _recipients.isEmpty && _others.isNotEmpty; i++) {
      await Future<void>.delayed(const Duration(seconds: 3));
      if (!mounted) return false;
      await _refreshRosterKeys();
    }
    if (!mounted) return false;
    // §21: if there is no one to encrypt to, say so instead of a silent no-op.
    if (_others.isEmpty) {
      setState(() => _sending = false);
      _toast(_t.grpNoRecipients);
      return false;
    }
    if (_recipients.isEmpty) {
      // Still no key after the wait: the honest generic failed-send banner
      // (keeps the text, Retry) — never a key error.
      setState(() {
        _sending = false;
        if (!asCard) _failedText = text;
      });
      return false;
    }
    final perRecipient = <String, dynamic>{};
    final recipientIds = <int>[];
    var skipped = 0;
    // finish1: the draft's link preview, only for the link this text carries
    LinkPreviewData? pv;
    final dp = _draftPreview;
    if (!asCard && resendText == null && dp != null && dp.url == firstLink(text)) {
      pv = await previewForGroup(dp, _recipients.length);
      if (!mounted) return false;
    }
    final pvPlain = pv?.encode();
    for (final r in _recipients) {
      try {
        final pub = base64Decode('${r['public_key']}');
        final ct = _e2e.encrypt(
          self: widget.identity,
          recipientPublicKey: Uint8List.fromList(pub),
          plaintext: text,
        );
        final id = _idOf(r);
        recipientIds.add(id);
        perRecipient['$id'] = {
          'ciphertext': ct.ciphertextB64,
          'nonce': ct.nonceB64,
        };
        if (pvPlain != null) {
          try {
            final lp = _e2e.encrypt(
              self: widget.identity,
              recipientPublicKey: Uint8List.fromList(pub),
              plaintext: pvPlain,
            );
            (perRecipient['$id'] as Map<String, dynamic>)
              ..['lp_ciphertext'] = lp.ciphertextB64
              ..['lp_nonce'] = lp.nonceB64;
          } catch (_) {} // best-effort: the text still goes; only the card is skipped
        }
      } catch (_) {
        skipped++;
      }
    }
    // e2-keys: a member whose key is broken/missing is asked silently (see
    // _refreshRosterKeys) — logged, never a toast.
    if (skipped > 0) {
      KeyService.instance.log.add('group $_gid: skipped $skipped recipient(s)');
    }
    final mentions = asCard ? const <int>[] : _parseMentions(text);
    var ok = true;
    var queued = false; // offline2
    final cmid = 'local-${DateTime.now().microsecondsSinceEpoch}';
    final body = <String, dynamic>{
      'recipient_ids': recipientIds,
      'per_recipient': perRecipient,
      'sender_key_id': widget.identity.keyId,
      'scheme': _e2e.scheme,
      if (mentions.isNotEmpty) 'mentions': mentions,
      if (_replyTo != null && !asCard) 'reply_to': '${_replyTo!['id']}',
      'client_msg_id': cmid,
    };
    try {
      final res = await _api.postJson('/circle/groups/$_groupId/messages', body);
      // md2: the sent text stays on screen (my bubble) until the reload /
      // poll lists its server copy — never a frame where it is missing.
      final sid = '${res['id'] ?? ''}';
      if (pv != null) _lpSent[sid.isEmpty ? cmid : sid] = pv; // finish1
      if (mounted) {
        _addEcho({
          'id': sid.isEmpty ? cmid : sid,
          'client_msg_id': cmid,
          'mine': true,
          'content_type': 'text',
          'md2_plain': text,
          'sender_id': _myUserId,
          'status': 'sent',
          if (_replyTo != null && !asCard) 'reply_to': '${_replyTo!['id']}', // gap-circle
          'created_at': DateTime.now().toUtc().toIso8601String(),
        });
      }
    } catch (e) {
      ok = false;
      if (isUseOfficialProfile(e)) _enterHiddenAdmin(); // hidden-admin
      // offline2: NO ANSWER (offline, Wi-Fi <-> data, 5xx) is not the user's
      // problem — like the 1:1 chat the message waits with its clock in the
      // encrypted outbox and goes by itself. Only a REFUSAL (4xx) stays red.
      if (!asCard && failKindOf(e) != FailKind.refused) {
        final item = OutboxItem(
            id: cmid,
            chatKind: 'group',
            chatId: _gid,
            text: text,
            at: DateTime.now(),
            envelope: body);
        await Outbox.instance.add(item);
        queued = true;
        if (mounted) {
          setState(() {
            if (!_queued.any((q) => q.id == cmid)) _queued = [..._queued, item];
          });
          _toast(_t.circle2QueuedOffline);
        }
        unawaited(Outbox.instance.kick(onlyGroup: _gid));
      }
    }
    if (queued) {
      // the draft is done: it is in the queue (clock), not failed
      _input.clear();
      _replyTo = null;
      _failedText = null;
      _draftPreview = null;
      _dismissedUrl = null;
      if (mounted) setState(() => _sending = false);
      return true;
    }
    if (ok && !asCard) {
      _input.clear();
      _replyTo = null;
      _failedText = null;
      _draftPreview = null; // finish1
      _dismissedUrl = null;
    } else if (asCard) {
      // p3: a card never touches the draft / reply context
    } else {
      // §21 honest failed-send: keep the text so the user can resend, and
      // surface a failure banner (rendered above the composer).
      // hidden-admin: the note replaces the composer; the text stays typed.
      if (!_hiddenAdmin) _failedText = text;
    }
    if (mounted) setState(() => _sending = false);
    if (ok) await _load();
    return ok;
  }

  /// Parse @mentions into MEMBER IDS (never names leave the device as plaintext
  /// routing — the server only gets ids).
  ///
  /// A token is resolved only on an EXACT (case-insensitive) name match against
  /// the roster — never a startsWith prefix, which could mention the wrong
  /// member (e.g. "@Sa" hitting "Sabrina" instead of "Sadia"). If a token is
  /// ambiguous (matches >1 member) or matches none, it is left as plain text.
  ///
  /// Works today from typed "@Name" text. Later UX upgrade (not a stub): an
  /// inline @-picker that inserts the member id directly, removing name
  /// collisions.
  List<int> _parseMentions(String text) {
    final out = <int>[];
    final re = RegExp(r'@([^\s@]+)');
    for (final match in re.allMatches(text)) {
      final token = match.group(1)!.toLowerCase();
      if (token.isEmpty) continue;
      final matches = _members
          .where((m) => '${m['name'] ?? ''}'.toLowerCase() == token)
          .toList();
      if (matches.length != 1) continue; // skip ambiguous / unmatched
      final id = _idOf(matches.first);
      if (!out.contains(id)) out.add(id);
    }
    return out;
  }

  Future<void> _react(Map<String, dynamic> msg, String emoji) async {
    try {
      await _api.postJson(
          '/circle/groups/$_groupId/messages/${msg['id']}/react',
          {'emoji': emoji});
    } catch (e) {
      _fail(e);
    }
    await _load();
  }

  Future<void> _togglePin(Map<String, dynamic> msg) async {
    if (_myRole != 'admin') return; // admin-only (server re-enforces)
    final pinned = msg['pinned'] == true;
    try {
      await _api.postJson('/circle/groups/$_groupId/messages/${msg['id']}/pin',
          {'pin': !pinned});
    } catch (e) {
      _fail(e);
    }
    await _load();
  }

  /// group-calls (owner 17 Nov): a REAL group call — rings every member
  /// at once (FCM full-screen ring with the app closed); joins the call that
  /// is already on in this group instead of starting a second one. Audio is
  /// free; video needs Premium (the server says so, never a dead tap).
  bool _startingCall = false;
  final _joinBar = GlobalKey<GroupCallJoinBarState>();

  Future<void> _call(String kind) async {
    if (_startingCall || _gid <= 0) return;
    _startingCall = true;
    final t = _t;
    final messenger = ScaffoldMessenger.of(context);
    try {
      final body = await GroupCallApi(_api).startFromGroup(_gid, kind);
      if (!mounted) return;
      final room = (body['room_id'] as num?)?.toInt();
      if (room == null || body['live'] == false) {
        messenger.showSnackBar(SnackBar(content: Text(t.gcallNobodyReached)));
        return;
      }
      await Navigator.of(context).push(MaterialPageRoute(
          builder: (_) => GroupCallScreen(
              roomId: room,
              initial: body,
              video: body['kind'] == 'video',
              title: '${widget.group['name'] ?? ''}')));
      unawaited(_joinBar.currentState?.refresh());
    } on GroupCallError catch (e) {
      // hidden-admin: the refusal says how to call as the official profile.
      final hidden = e.status == 403 && e.message == kUseOfficialProfile;
      if (hidden) _enterHiddenAdmin();
      if (mounted) {
        messenger.showSnackBar(SnackBar(
            key: const Key('gcall-start-error'),
            content: Text(
                hidden ? t.hiddenAdminUseOfficial : groupErrorLine(t, e))));
      }
    } finally {
      _startingCall = false;
    }
  }

  /// group-calls: the "Join call" bar.
  Future<void> _joinCall(int room, String kind) async {
    await Navigator.of(context).push(MaterialPageRoute(
        builder: (_) => GroupCallScreen(
            roomId: room,
            video: kind == 'video',
            title: '${widget.group['name'] ?? ''}')));
    unawaited(_joinBar.currentState?.refresh());
  }

  Future<void> _createPoll() async {
    final poll = await showCircleGroupPollComposer(context);
    if (poll == null || !mounted) return;
    // The question + option labels are USER TEXT -> encrypted per recipient,
    // like a message. The server tallies by option INDEX only (never reads a
    // label). Backend contract (core/logic/circle_groups.new_poll): a
    // per-recipient map keyed by member id —
    //   question_ct : { "<member_id>": {ciphertext,nonce} }
    //   options_ct  : { "<member_id>": [ {ciphertext,nonce}, ... ] }  (index-aligned)
    // which the backend stores as the GroupPoll question_ct / options_ct JSON.
    final questionCt = <String, dynamic>{};
    final optionsCt = <String, dynamic>{};
    final recipientIds = <int>[];
    for (final r in _recipients) {
      try {
        final pub = Uint8List.fromList(base64Decode('${r['public_key']}'));
        final id = _idOf(r);
        recipientIds.add(id);
        final q = _e2e.encrypt(
            self: widget.identity,
            recipientPublicKey: pub,
            plaintext: poll.question);
        questionCt['$id'] = {'ciphertext': q.ciphertextB64, 'nonce': q.nonceB64};
        final opts = <Map<String, dynamic>>[];
        for (var i = 0; i < poll.options.length; i++) {
          final o = _e2e.encrypt(
              self: widget.identity,
              recipientPublicKey: pub,
              plaintext: poll.options[i]);
          opts.add({'ciphertext': o.ciphertextB64, 'nonce': o.nonceB64});
        }
        optionsCt['$id'] = opts;
      } catch (_) {} // best-effort: a member whose key cannot encrypt is skipped, same as the message fan-out
    }
    try {
      await _api.postJson('/circle/groups/$_groupId/polls', {
        'recipient_ids': recipientIds,
        'option_count': poll.options.length,
        'multi': poll.multi,
        'question_ct': questionCt,
        'options_ct': optionsCt,
        'sender_key_id': widget.identity.keyId,
      });
    } catch (e) {
      _fail(e);
    }
    await _load();
  }

  Future<void> _vote(Map<String, dynamic> poll, List<int> choices) async {
    try {
      await _api.postJson('/circle/groups/$_groupId/polls/${poll['id']}/vote',
          {'choices': choices});
    } catch (e) {
      _fail(e);
    }
    await _load();
  }

  int _idOf(Map<String, dynamic> m) {
    final raw = m['id'] ?? m['member_id'] ?? 0;
    if (raw is int) return raw;
    return int.tryParse('$raw') ?? 0;
  }

  void _openInfo() {
    Navigator.of(context).push(MaterialPageRoute(
      builder: (_) => CircleGroupInfoScreen(
        group: widget.group,
        identity: widget.identity,
        circleMembers: widget.circleMembers,
      ),
    )).then((_) => _load());
  }

  // -------------------------------------------------------------------------
  // GROUP CHAT ⋮ menu (group-flavoured mirror of the 1:1 chat ⋮). Every item
  // routes to a real handler below — no dead taps.
  // -------------------------------------------------------------------------
  bool? _bubbleOn; // bubbles: null = no bubbles on this phone

  // ai-reply-core ---------------------------------------------------------
  AiReplyApi get _aiApi => AiReplyApi(_api);

  Future<void> _aiLoad() async {
    if (_gid == 0 || !FeatureFlags.instance.isOn(kAiReplyFlag)) return;
    try {
      final s = await _aiApi.load(group: true, id: _gid);
      if (!mounted) return;
      setState(() => _ai = s);
      _aiOnNew();
    } catch (_) {}
  }

  Future<void> _aiOpenSheet() async {
    if (_gid == 0) return;
    await showAiReplySheet(context,
        api: _aiApi,
        chatId: _gid,
        group: true,
        name: '${widget.group['name'] ?? ''}',
        initial: _ai);
    if (!mounted) return;
    setState(() {
      _aiHidden = false;
      _aiChipsFor = '';
    });
    await _aiLoad();
  }

  /// Suggest chips for the newest text from someone else (decrypted here).
  void _aiOnNew() {
    final s = _ai;
    if (s == null || !s.enabled || !s.suggests || _messages.isEmpty) return;
    final last = _messages.last;
    final id = '${last['id']}';
    final text = (last['mine'] == true ||
            '${last['content_type'] ?? 'text'}' != 'text' ||
            '${last['deleted'] ?? ''}'.isNotEmpty)
        ? null
        : _decryptForMe(last);
    if (text == null || text.trim().isEmpty || isControlText(text)) {
      if (_aiChips.isNotEmpty || _aiNote.isNotEmpty) {
        setState(() {
          _aiChips = const [];
          _aiNote = '';
        });
      }
      return;
    }
    if (_aiChipsFor == id) return;
    _aiChipsFor = id;
    final ctx = <Map<String, String>>[];
    final from = (_messages.length - 5).clamp(0, _messages.length);
    for (final m in _messages.sublist(from, _messages.length - 1)) {
      if ('${m['content_type'] ?? 'text'}' != 'text') continue;
      final t = _decryptForMe(m);
      if (t == null || t.trim().isEmpty || isControlText(t)) continue;
      ctx.add({'from': m['mine'] == true ? 'me' : 'them', 'text': t.trim()});
    }
    setState(() {
      _aiLoading = true;
      _aiChips = const [];
      _aiNote = '';
    });
    unawaited(_aiApi.suggest(text: text, context: ctx, groupId: _gid).then((r) {
      if (!mounted || _aiChipsFor != id) return;
      setState(() {
        _aiLoading = false;
        _aiChips = r.suggestions;
        _aiNote = r.needsYou ? 'blocked' : (r.noCredits ? 'no_credits' : '');
      });
    }));
  }

  Future<void> _openMenu() async {
    final action =
        await showGroupMenuSheet(context,
            isFavourite: _isFavourite,
            bubbleOn: _bubbleOn,
            locked: ChatLockStore.instance.isLockedSync(_chatKey),
            aiReply: FeatureFlags.instance.isOn(kAiReplyFlag)); // ai-reply-core
    if (action == null || !mounted) return;
    switch (action) {
      case GroupMenuAction.aiReply: // ai-reply-core
        await _aiOpenSheet();
      case GroupMenuAction.bubble:
        final cur = _bubbleOn;
        if (cur == null) return;
        final next = await toggleChatBubble(context, 'group', _gid, cur);
        if (mounted) setState(() => _bubbleOn = next);
      case GroupMenuAction.groupInfo:
        _openInfo();
      case GroupMenuAction.groupMedia:
        Navigator.of(context).push(MaterialPageRoute(
            builder: (_) => GroupMediaScreen(groupId: _groupId)));
      case GroupMenuAction.search:
        setState(() => _searching = true);
      case GroupMenuAction.selectMessages:
        setState(() {
          _selecting = true;
          _selected.clear();
        });
      case GroupMenuAction.mute:
        await _chooseMute();
      case GroupMenuAction.disappearing:
        await _chooseDisappearing();
      case GroupMenuAction.chatTheme:
        await _chooseTheme();
      case GroupMenuAction.nicknames:
        await _nicknamesFlow();
      case GroupMenuAction.addToFavourites:
        await _toggleFavourite();
      case GroupMenuAction.exportChat:
        await _exportChat();
      case GroupMenuAction.lockChat:
        await toggleChatLock(context, _chatKey); // e-gaps
      case GroupMenuAction.sendCallLink:
        await _sendCallLink();
      case GroupMenuAction.scheduleCall:
        await _scheduleCall();
      case GroupMenuAction.newGroupCall:
        await _call('video'); // group video = Premium-gated at placement
      // p3: the E2E-safe @Assisto flow — shows exactly what is sent + its
      // credit cost and asks first (the old path sent every decrypted
      // message to the server without a notice).
      case GroupMenuAction.summarise:
        await _openAssisto(intent: const AssistoIntent(AssistoAction.summarize));
      case GroupMenuAction.makeReminder:
        await _openAssisto(intent: const AssistoIntent(AssistoAction.remind));
      case GroupMenuAction.translate:
        await _openAssisto(intent: const AssistoIntent(AssistoAction.translate));
      case GroupMenuAction.addMembers:
        _openInfo(); // add-members lives in Group info (circle-only, admin)
      case GroupMenuAction.exitGroup:
        await _exitGroup();
      case GroupMenuAction.reportGroup:
        await _reportGroup();
      case GroupMenuAction.clearChat:
        await _clearChat();
    }
  }

  void _toast(String msg) {
    if (!mounted) return;
    ScaffoldMessenger.of(context)
        .showSnackBar(SnackBar(content: Text(msg)));
  }

  /// Honest failure: the server's own reason when it gave one, else a
  /// generic "couldn't do that". Never a fake "pending".
  void _fail(Object e) {
    // hidden-admin: never show the raw code; say how to post instead.
    if (isUseOfficialProfile(e)) {
      _enterHiddenAdmin();
      _toast(_t.hiddenAdminUseOfficial);
      return;
    }
    _toast(e is ApiException && e.message.isNotEmpty
        ? e.message
        : _t.grpActionFailed);
  }

  Future<void> _chooseMute() async {
    final v = await showGroupOptionPicker(
      context,
      title: _t.grpMenuMute,
      current: '${widget.group['mute'] ?? 'off'}',
      options: [
        ('8h', _t.grpMute8h),
        ('1w', _t.grpMute1Week),
        ('always', _t.grpMuteAlways),
        if ('${widget.group['mute'] ?? 'off'}' != 'off')
          ('off', _t.msgGrpUnmute),
      ],
    );
    if (v == null) return;
    try {
      final r = await _api.groupSetMute(_groupId, v);
      setState(() => widget.group['mute'] = '${r['mute'] ?? v}');
      _toast(v == 'off' ? _t.msgGrpUnmuted : _t.grpMuted);
    } catch (e) {
      _fail(e);
    }
  }

  Future<void> _chooseDisappearing() async {
    // chat-actions (owner 26 Oct): admins set the group timer (server too)
    if (_myRole != 'admin') {
      _toast(_t.caGroupTimerAdminOnly);
      return;
    }
    final v = await showGroupOptionPicker(
      context,
      title: _t.grpMenuDisappearing,
      current: '${widget.group['disappearing'] ?? 'off'}',
      options: [
        ('off', _t.grpDisappearOff),
        ('24h', _t.grpDisappear24h),
        ('7d', _t.grpDisappear7d),
        ('90d', _t.grpDisappear90d),
      ],
    );
    if (v == null || v == '${widget.group['disappearing'] ?? 'off'}') return;
    try {
      await _api.groupSetDisappearing(_groupId, v);
      setState(() {
        widget.group['disappearing'] = v;
        widget.group['disappearing_since'] =
            v == 'off' ? null : DateTime.now().toUtc().toIso8601String();
      });
      // e-gaps: every member's phone shows "X turned on ..." (E2E line)
      await _sendControl(ChatControl.timer(_timerSecOf(v),
          at: DateTime.now().millisecondsSinceEpoch));
      _toast(_t.grpDisappearingSet);
    } catch (e) {
      _fail(e);
    }
  }

  // ---- e-gaps: the group's disappearing timer on THIS phone --------------
  static const _kTimerTokens = {'off': 0, '24h': 86400, '7d': 604800, '90d': 7776000};
  static int _timerSecOf(String token) => _kTimerTokens[token] ?? 0;
  static String _timerTokenOf(int sec) => sec <= 0
      ? 'off'
      : sec <= 86400
          ? '24h'
          : sec <= 604800
              ? '7d'
              : '90d';

  /// Register what this chat shows under the timer (its decrypted files /
  /// preview are wiped on this phone at expiry) and sweep what is due.
  Future<void> _trackDisappearing() async {
    final sec = _timerSecOf('${widget.group['disappearing'] ?? 'off'}');
    final since = DateTime.tryParse('${widget.group['disappearing_since'] ?? ''}');
    if (sec > 0 && since != null) {
      for (final m in _messages) {
        final id = '${m['id'] ?? ''}';
        final at = DateTime.tryParse('${m['created_at'] ?? ''}');
        if (int.tryParse(id) == null || at == null || at.isBefore(since)) continue;
        await DisappearSweep.instance.track(
            _chatKey, id, at.add(Duration(seconds: sec)), media: _mediaOf(m));
      }
    }
    await DisappearSweep.instance.sweep();
  }

  // ---- cde-chat: shared theme + nicknames ---------------------------------
  /// The theme / nickname control inside a message (null for normal ones).
  ChatControl? _controlOf(Map<String, dynamic> msg) {
    final id = '${msg['id']}';
    if (_ctrlCache.containsKey(id)) return _ctrlCache[id];
    if ('${msg['deleted'] ?? ''}' == 'everyone' || msg['md1_job'] != null) return null;
    final ct = '${msg['content_type'] ?? 'text'}';
    if (ct != 'text' && ct != 'photo') return null;
    final raw = msg['md2_plain'] != null ? '${msg['md2_plain']}' : _decryptRaw(msg);
    if (raw == null) return null; // not decrypted (yet) — ask again later
    return _ctrlCache[id] = ct == 'photo'
        ? controlInDescriptor(raw)
        : (isControlText(raw) ? decodeControl(raw) : null);
  }

  void _foldControls() {
    ChatControl? newestTimer;
    for (final m in _messages) {
      final c = _controlOf(m);
      if (c == null) continue;
      if (c.isTimer) {
        // e-gaps: the newest timer line is the group's timer now
        if (newestTimer == null || c.at > newestTimer.at) newestTimer = c;
        continue;
      }
      unawaited(_decor.fold('${m['id']}', c,
          mine: m['mine'] == true, photo: _mediaOf(m)));
    }
    final tok = newestTimer == null ? null : _timerTokenOf(newestTimer.sec);
    if (tok != null && tok != '${widget.group['disappearing'] ?? 'off'}' && mounted) {
      setState(() => widget.group['disappearing'] = tok);
    }
    unawaited(_trackDisappearing()); // e-gaps
  }

  /// A member's REAL name by user id (roster), for system lines.
  String _realNameOf(int uid) {
    for (final m in _members) {
      if ((m['user_id'] as num?)?.toInt() == uid) return '${m['name'] ?? ''}';
    }
    return '';
  }

  String _myRealName() {
    final n = (context.read<AppState>().user?.name ?? '').trim();
    return n.isEmpty ? _t.p3You : n;
  }

  String _describe(Map<String, dynamic> msg, ChatControl c) {
    final sid = (msg['sender_id'] as num?)?.toInt();
    final real = sid == null ? '' : _realNameOf(sid);
    return describeControl(_t, c,
        mine: msg['mine'] == true,
        actor: real.isNotEmpty ? real : '${msg['sender_name'] ?? ''}',
        myUid: _myUserId,
        senderUid: sid,
        nameOf: _realNameOf);
  }

  Future<void> _sendControl(ChatControl c, {String target = ''}) async {
    await _sendCard(encodeControl(
        c, controlFallbackLine(_t, c, myName: _myRealName(), targetName: target)));
  }

  void _decorFailed(DecorFailure f, String fallback) {
    if (!mounted) return;
    if (f.premium) {
      unawaited(PaywallSheet.show(context, PaywallReason.generic));
      return;
    }
    _toast(f.message.isNotEmpty ? f.message : fallback);
  }

  /// cde-chat: the REAL shared theme (replaces the old per-user colour
  /// picker that nothing ever drew — see .phaseB/CDE_NOTES.md).
  Future<void> _chooseTheme() async {
    _aiOffer ??= _decor.aiOffer();
    AiThemeOffer? ai;
    try {
      ai = await _aiOffer!.timeout(const Duration(seconds: 3));
    } catch (_) {
      ai = null;
    }
    if (!mounted) return;
    final cur = _decor.state.themeId;
    final pick = await showChatThemeSheet(context,
        currentId: cur,
        premium: _decor.premium,
        group: true,
        currentPhoto: _decor.photoFile(),
        aiAvailable: ai != null,
        aiCredits: ai == null ? '' : notifLocalizeDigits(context, '${ai.credits}'));
    if (pick == null || !mounted) return;
    if (pick.locked) {
      await PaywallSheet.show(context, PaywallReason.generic);
      return;
    }
    try {
      if (pick.id == 'custom') {
        final d = await pickPhoto(context, camera: false);
        if (d == null || !mounted) return;
        await _sendPhotoTheme(d, 'custom');
      } else if (pick.id == 'ai') {
        if (ai == null) return;
        final prompt = await showAiThemePrompt(context,
            credits: notifLocalizeDigits(context, '${ai.credits}'));
        if (prompt == null || prompt.trim().isEmpty || !mounted) return;
        final nav = Navigator.of(context);
        unawaited(showDialog<void>(
          context: context,
          barrierDismissible: false,
          builder: (ctx) => AlertDialog(
            content: Row(children: [
              const CircularProgressIndicator(),
              const SizedBox(width: Gap.lg),
              Expanded(child: Text(_t.cdeThemeAiMaking)),
            ]),
          ),
        ));
        MediaDraft d;
        try {
          d = await _decor.makeAiPicture(prompt, ai);
        } finally {
          nav.pop();
        }
        if (!mounted) return;
        await _sendPhotoTheme(d, 'ai');
      } else {
        if (pick.id == cur) return;
        final c = await _decor.setPreset(pick.id);
        if (mounted) setState(() {});
        await _sendControl(c);
      }
    } on DecorFailure catch (f) {
      _decorFailed(f, pick.id == 'ai' ? _t.cdeThemeAiFailed : _t.cdeThemeFailed);
    } catch (_) {
      if (mounted) _toast(pick.id == 'ai' ? _t.cdeThemeAiFailed : _t.cdeThemeFailed);
    }
  }

  Future<void> _sendPhotoTheme(MediaDraft d, String id) async {
    final job = await _decor.setPhoto(d, id: id);
    if (!mounted) return;
    setState(() => _mediaJobs = [..._mediaJobs.where((j) => j.id != job.id), job]);
  }

  Future<void> _nicknamesFlow() async {
    final st = _decor.state;
    final rows = <NickRow>[
      for (final m in _members)
        if (m['user_id'] is num)
          NickRow(
            slot: groupSlot((m['user_id'] as num).toInt()),
            uid: (m['user_id'] as num).toInt(),
            realName: '${m['name'] ?? ''}',
            nick: st.nick(groupSlot((m['user_id'] as num).toInt())),
            isMe: m['is_self'] == true,
          ),
    ];
    if (rows.isEmpty) return;
    final edit = await showNicknamesSheet(context, rows);
    if (edit == null || !mounted) return;
    final (row, name) = edit;
    if (name == row.nick) return;
    try {
      final c = await _decor.setNick(uid: row.uid, name: name);
      if (mounted) setState(() {});
      await _sendControl(c, target: row.isMe ? '' : row.realName);
    } on DecorFailure catch (f) {
      _decorFailed(f, _t.cdeNickFailed);
    } catch (_) {
      if (mounted) _toast(_t.cdeNickFailed);
    }
  }

  /// The message area in the group's shared theme.
  Widget _themed(Widget child) {
    final d = _decor.themeDef;
    if (d == null) return child;
    return ChatThemeScope(
      def: d,
      child: Theme(
        data: themedChatArea(Theme.of(context), d),
        child: ChatWallpaper(
            def: d, photo: d.isPhoto ? _decor.photoFile() : null, child: child),
      ),
    );
  }

  Future<void> _toggleFavourite() async {
    final next = !_isFavourite;
    try {
      await _api.groupSetFavourite(_groupId, next);
      setState(() => widget.group['favourite'] = next);
      _toast(next ? _t.grpFavouriteAdded : _t.grpFavouriteRemoved);
    } catch (e) {
      _fail(e);
    }
  }

  /// Export: the server returns a SIGNED link to a JSON file of what it holds
  /// (metadata + my own ciphertext envelopes); this device decrypts it and
  /// shares the readable .txt. Plaintext never goes back to the server.
  Future<void> _exportChat() async {
    try {
      final r = await _api.groupExport(_groupId);
      final url = '${r['url'] ?? ''}';
      if (url.isEmpty) {
        _toast(_t.grpActionFailed);
        return;
      }
      final res = await http.get(Uri.parse(
          url.startsWith('http') ? url : '${AppConfig.apiBase}$url'));
      if (res.statusCode != 200) {
        _toast(_t.grpActionFailed);
        return;
      }
      final data = jsonDecode(utf8.decode(res.bodyBytes)) as Map<String, dynamic>;
      final text = buildGroupExportText(
        data,
        myUserId: _myUserId,
        decrypt: _decryptExportEnvelope,
        labels: GroupExportLabels(
          header: _t.msgExportHeader,
          unreadable: _t.msgExportUnreadable,
          deleted: _t.msgExportDeleted,
          media: _t.msgExportMedia,
          you: _t.msgExportYou,
        ),
      );
      final dir = await getTemporaryDirectory();
      final f = File('${dir.path}/${exportFileName('${widget.group['name'] ?? ''}')}');
      await f.writeAsString(text);
      await Share.shareXFiles([XFile(f.path)]);
    } catch (e) {
      _fail(e);
    }
  }

  /// My User id (the roster row flagged is_self).
  int get _myUserId {
    for (final m in _members) {
      if (m['is_self'] == true) return (m['user_id'] as num?)?.toInt() ?? -1;
    }
    return -1;
  }

  String? _decryptExportEnvelope(
      Map<String, dynamic> env, int senderId, String senderKeyId) {
    try {
      // My own message: opened with MY key + the recipient's public key.
      final peerMember = env['peer_member_id'];
      Uint8List? pub;
      if (peerMember != null) {
        for (final m in _members) {
          if ('${m['member_id']}' == '$peerMember' && m['public_key'] != null) {
            pub = Uint8List.fromList(base64Decode('${m['public_key']}'));
          }
        }
      } else {
        pub = _senderPublicKey({'sender_id': senderId});
      }
      if (pub == null || env['ciphertext'] == null) return null;
      return _e2e.decrypt(
        self: widget.identity,
        senderPublicKey: pub,
        ct: Ciphertext(
          scheme: _e2e.scheme,
          ciphertextB64: '${env['ciphertext']}',
          nonceB64: '${env['nonce']}',
          senderKeyId: senderKeyId,
        ),
      );
    } catch (_) {
      return null;
    }
  }

  Future<void> _sendCallLink() async {
    try {
      final r = await _api.groupCallLink(_groupId);
      final url = '${r['url'] ?? ''}';
      if (url.isNotEmpty) {
        await Share.share(url);
      } else {
        _toast(_t.grpActionFailed);
      }
    } catch (e) {
      _fail(e);
    }
  }

  Future<void> _scheduleCall() async {
    final now = DateTime.now();
    final date = await showDatePicker(
      context: context,
      firstDate: now,
      lastDate: now.add(const Duration(days: 365)),
      initialDate: now,
    );
    if (date == null || !mounted) return;
    final time = await showTimePicker(
        context: context, initialTime: TimeOfDay.now());
    if (time == null) return;
    final at = DateTime(
        date.year, date.month, date.day, time.hour, time.minute);
    try {
      await _api.groupScheduleCall(_groupId, at: at.toUtc().toIso8601String());
      _toast(_t.grpCallScheduled);
    } catch (e) {
      _fail(e);
    }
  }

  Future<void> _exitGroup() async {
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        scrollable: true, // insets: 200% text / keyboard
        title: Text(_t.grpMenuExitGroup),
        content: Text(_t.circleGroupLeaveConfirm),
        actions: [
          TextButton(
              onPressed: () => Navigator.pop(ctx, false),
              child: Text(_t.cancel)),
          FilledButton(
              onPressed: () => Navigator.pop(ctx, true),
              child: Text(_t.grpMenuExitGroup)),
        ],
      ),
    );
    if (ok != true) return;
    try {
      final r = await _api.postJson('/circle/groups/$_groupId/leave', {});
      if (r['allowed'] == false || r['left'] == false) {
        _toast(_t.grpExitLastAdmin);
        return;
      }
      if (mounted) Navigator.of(context).pop();
    } on ApiException catch (e) {
      // LAST-ADMIN protection: the server answers 403 promote_before_leaving.
      if (e.status == 403) {
        _toast(_t.grpExitLastAdmin);
      } else {
        _fail(e);
      }
    } catch (e) {
      _fail(e);
    }
  }

  Future<void> _reportGroup() async {
    // Funnels into the ONE moderation engine (/moderation/report) — no private
    // report path. The sheet collects categories + note and submits.
    await MsgrReportSheet.show(
      context,
      targetKind: ModTargets.group,
      targetId: _groupId,
    );
  }

  Future<void> _clearChat() async {
    // chat-actions: WhatsApp confirm with "Keep starred messages"
    final keep = await showClearChatDialog(context);
    if (keep == null || !mounted) return;
    try {
      // Per-user marker on the server: hidden for me, kept for the others.
      await _api.clearChatFor(_chatKey, keepStarred: keep);
      await wipeChatLocally(_chatKey);
      if (mounted) {
        setState(() => _messages = keep
            ? _messages.where((m) => m['starred'] == true).toList()
            : []);
        _toast(_t.caChatCleared);
      }
    } catch (e) {
      _fail(e);
    }
  }

  // -------------------------------------------------------------------------
  // Select messages — multi-select then delete / forward / star / copy.
  // -------------------------------------------------------------------------
  void _toggleSelect(Map<String, dynamic> msg) {
    final id = '${msg['id']}';
    setState(() {
      if (_selected.contains(id)) {
        _selected.remove(id);
      } else {
        _selected.add(id);
      }
    });
  }

  void _exitSelect() => setState(() {
        _selecting = false;
        _selected.clear();
      });

  Future<void> _deleteSelected() async {
    if (_selected.isEmpty) return;
    // §21 confirm gate: deleting messages is destructive.
    final count = _selected.length;
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        scrollable: true, // insets: 200% text / keyboard
        title: Text(_t.grpConfirmDeleteMsgsTitle),
        content: Text(_t.grpConfirmDeleteMsgsBody('$count')),
        actions: [
          TextButton(
              onPressed: () => Navigator.pop(ctx, false),
              child: Text(_t.cancel)),
          FilledButton(
              onPressed: () => Navigator.pop(ctx, true),
              child: Text(_t.grpConfirmDelete)),
        ],
      ),
    );
    if (ok != true) return;
    var failed = 0;
    for (final id in _selected) {
      try {
        await _api
            .postJson('/circle/groups/$_groupId/messages/$id/delete', {});
      } catch (_) {
        failed++;
      }
    }
    _exitSelect();
    if (failed > 0) _toast(_t.grpActionFailed);
    await _load();
  }

  void _copySelected() {
    final text = _messages
        .where((m) => _selected.contains('${m['id']}'))
        .map((m) => cardFallback(_decryptForMe(m) ?? '')) // share / p3
        .where((s) => s.isNotEmpty)
        .join('\n');
    Clipboard.setData(ClipboardData(text: text));
    _exitSelect();
    _toast(_t.copy);
  }

  Future<void> _starSelected() async {
    var failed = 0;
    for (final id in _selected) {
      try {
        await _api.postJson(
            '/circle/groups/$_groupId/messages/$id/star', {'starred': true});
      } catch (_) {
        failed++;
      }
    }
    _exitSelect();
    _toast(failed > 0 ? _t.grpActionFailed : _t.grpStarred);
  }

  // In-chat search over already-decrypted text (client-side).
  List<Map<String, dynamic>> get _visible {
    if (!_searching || _searchQuery.trim().isEmpty) return _messages;
    final terms = _searchQuery.toLowerCase().trim().split(RegExp(r'\s+'));
    return _messages.where((m) {
      final hay = (_decryptForMe(m) ?? '').toLowerCase();
      return terms.every((tk) => hay.contains(tk));
    }).toList();
  }

  PreferredSizeWidget _normalAppBar() => AppBar(
        titleSpacing: 0,
        // t1-ticks: WhatsApp-standard header — name line 1, line 2 = member
        // names ("Rahim, Karim, You") or "Rahim is typing…"; tap -> info.
        title: GroupHeaderTitle(
          name: '${widget.group['name'] ?? ''}',
          memberNames: [
            for (final m in _members)
              if (m['is_self'] != true && '${_idOf(m)}' != _myMemberId)
                '${m['name'] ?? ''}'
          ],
          activity: presenceLabel(_t, _rt.stateOf('group', _gid),
              lang: Localizations.localeOf(context).languageCode,
              isGroup: true),
          avatar: HeaderInitialAvatar(
              name: '${widget.group['name'] ?? ''}', group: true),
          onTap: _openInfo,
          // chat-actions: the group's disappearing timer is on
          nameBadge: _timerSecOf('${widget.group['disappearing'] ?? 'off'}') > 0
              ? ChatTimerIcon(
                  seconds: _timerSecOf('${widget.group['disappearing'] ?? 'off'}'))
              : null,
        ),
        actions: [
          if (widget.bubble)
            IconButton(
              key: const Key('bbl-open-in-app'),
              tooltip: _t.bblOpenInApp,
              icon: const Icon(Icons.open_in_full_rounded),
              onPressed: () => MsgNative.openInApp('group', _gid),
            ),
          if (!widget.bubble) ...[
          IconButton(
            tooltip: _t.circleGroupVoiceCall,
            icon: const Icon(Icons.call_rounded),
            onPressed: () => _call('voice'),
          ),
          IconButton(
            tooltip: _t.circleGroupVideoCall,
            icon: const Icon(Icons.videocam_rounded),
            onPressed: () => _call('video'),
          ),
          ],
          IconButton(
            tooltip: _t.grpMenuMore,
            icon: const Icon(Icons.more_vert_rounded),
            onPressed: _openMenu,
          ),
        ],
      );

  PreferredSizeWidget _searchAppBar() => AppBar(
        leading: IconButton(
          icon: const Icon(Icons.arrow_back_rounded),
          tooltip: MaterialLocalizations.of(context).backButtonTooltip,
          onPressed: () => setState(() {
            _searching = false;
            _searchQuery = '';
          }),
        ),
        title: TextField(
          autofocus: true,
          decoration: InputDecoration(
              hintText: _t.grpMenuSearch, border: InputBorder.none),
          onChanged: (v) => setState(() => _searchQuery = v),
        ),
      );

  PreferredSizeWidget _selectAppBar() => AppBar(
        leading: IconButton(
          icon: const Icon(Icons.close_rounded),
          tooltip: MaterialLocalizations.of(context).closeButtonTooltip,
          onPressed: _exitSelect,
        ),
        title: Text(_t.grpSelectedCount('${_selected.length}')),
        actions: [
          IconButton(
            tooltip: _t.copy,
            icon: const Icon(Icons.copy_rounded),
            onPressed: _selected.isEmpty ? null : _copySelected,
          ),
          IconButton(
            tooltip: _t.grpStar,
            icon: const Icon(Icons.star_border_rounded),
            onPressed: _selected.isEmpty ? null : _starSelected,
          ),
          IconButton(
            tooltip: _t.grpDelete,
            icon: const Icon(Icons.delete_outline_rounded),
            onPressed: _selected.isEmpty ? null : _deleteSelected,
          ),
        ],
      );

  /// e-gaps: a locked chat opened from outside its folder asks first.
  @override
  Widget build(BuildContext context) =>
      ChatLockGate(chatKey: _chatKey, child: Builder(builder: _buildChat));

  Widget _buildChat(BuildContext context) {
    final pinned =
        _messages.where((m) => m['pinned'] == true).toList();
    return Scaffold(
      appBar: _selecting
          ? _selectAppBar()
          : _searching
              ? _searchAppBar()
              : _normalAppBar(),
      body: _loading
          ? const SkeletonList()
          : _loadFailed
              ? _errorRetry()
              : Column(
                  children: [
                    // design3 (2.0x font): the banners above the messages get
                    // at most a third of the screen and scroll inside it, so
                    // at big text the composer is never pushed off.
                    ConstrainedBox(
                      constraints: BoxConstraints(
                          maxHeight: MediaQuery.sizeOf(context).height / 3),
                      child: SingleChildScrollView(
                        child: Column(mainAxisSize: MainAxisSize.min, children: [
                          // t1-ticks: min-version gate (never blocks sending).
                          if (!_searching && _gid > 0)
                            McVersionBanner(api: _api, kind: 'group', chatId: _gid),
                          // messv2: the mess "Today" card (only on an active mess group)
                          if (!_searching && !_selecting && _gid > 0)
                            MessGroupCard(groupId: _gid),
                          // group-calls: a call is on in this group -> Join
                          if (!_searching && !_selecting && _gid > 0)
                            GroupCallJoinBar(
                                key: _joinBar,
                                load: () => GroupCallApi(_api).liveInGroup(_gid),
                                onJoin: (room, kind) =>
                                    unawaited(_joinCall(room, kind))),
                          if (pinned.isNotEmpty && !_searching && !_selecting)
                            _pinnedBar(pinned),
                          // share: a pinned Share card (the VIP offer) stays in view
                          if (!_searching && !_selecting && _sharePinOpen)
                            for (final m in pinned.reversed.take(1))
                              if (_shareCard(m) case final c?)
                                ShareCardView(
                                  key: ValueKey('share-pin-${m['id']}'),
                                  card: c,
                                  onLongPress: () => _showActions(m),
                                ),
                        ]),
                      ),
                    ),
                    Expanded(
                      child: Stack(children: [
                        Positioned.fill(
                            child: _themed(_messageList())), // cde-chat
                        // wa-polish: round "go to latest" + new-message count
                        if (!_selecting)
                          Positioned(
                            right: Gap.md,
                            bottom: Gap.md,
                            child: ChatJumpToLatest(
                              controller: _scroll,
                              incomingIds: _messages
                                  .where((m) => m['mine'] != true)
                                  .map((m) => '${m['id']}'),
                            ),
                          ),
                      ]),
                    ),
                    if (_failedText != null && !_searching && !_selecting)
                      _failedSendBanner(),
                    if (_replyTo != null && !_searching && !_selecting)
                      _replyPreview(),
                    if (_editing != null && !_searching && !_selecting)
                      _editBanner(), // gap-circle
                    if (!_searching && !_selecting) _composer(),
                  ],
                ),
    );
  }

  /// §21 load error: honest message + Retry (keeps any messages already shown).
  Widget _errorRetry() {
    final scheme = Theme.of(context).colorScheme;
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(Gap.xl),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(Icons.cloud_off_rounded,
                size: 48, color: scheme.onSurfaceVariant),
            const SizedBox(height: Gap.md),
            Text(_t.msgLoadFailed,
                textAlign: TextAlign.center,
                style: AType.bodyMedium.copyWith(color: scheme.onSurfaceVariant)),
            const SizedBox(height: Gap.lg),
            FilledButton.icon(
              icon: const Icon(Icons.refresh_rounded),
              onPressed: _load,
              label: Text(_t.grpRetry),
            ),
          ],
        ),
      ),
    );
  }

  /// §21 failed-send banner: shown when the last send failed. Offers Resend
  /// (re-encrypts + re-posts the kept text) so a transient failure is recoverable.
  Widget _failedSendBanner() {
    final scheme = Theme.of(context).colorScheme;
    final text = _failedText ?? '';
    return Material(
      color: scheme.errorContainer,
      child: Padding(
        padding: const EdgeInsets.symmetric(
            horizontal: Gap.lg, vertical: Gap.sm),
        child: Row(
          children: [
            Icon(Icons.error_outline_rounded,
                size: 18, color: scheme.onErrorContainer),
            const SizedBox(width: Gap.sm),
            Expanded(
              child: Text(_t.grpSendFailed,
                  style: AType.bodyMedium.copyWith(color: scheme.onErrorContainer)),
            ),
            TextButton(
              onPressed: _sending
                  ? null
                  : () => _send(resendText: text),
              child: Text(_t.grpSendRetry),
            ),
            IconButton(
              tooltip: _t.close,
              icon: Icon(Icons.close_rounded,
                  size: 18, color: scheme.onErrorContainer),
              onPressed: () => setState(() => _failedText = null),
            ),
          ],
        ),
      ),
    );
  }

  bool _sharePinOpen = true; // share: the pinned Share card is shown

  Widget _pinnedBar(List<Map<String, dynamic>> pinned) {
    final scheme = Theme.of(context).colorScheme;
    final hasShare = pinned.any((m) => _shareCard(m) != null); // share
    final bar = Container(
      width: double.infinity,
      color: scheme.secondaryContainer,
      padding: const EdgeInsets.symmetric(horizontal: Gap.lg, vertical: Gap.sm),
      child: Row(
        children: [
          const Icon(Icons.push_pin_rounded, size: 16),
          const SizedBox(width: Gap.sm),
          Expanded(
            child: Text(
              _t.circleGroupPinnedCount('${pinned.length}'),
              style: Theme.of(context).textTheme.labelLarge,
              overflow: TextOverflow.ellipsis,
            ),
          ),
          if (hasShare)
            Icon(_sharePinOpen ? Icons.expand_less_rounded : Icons.expand_more_rounded,
                size: 20),
        ],
      ),
    );
    if (!hasShare) return bar;
    return InkWell(
      key: const ValueKey('share-pin-toggle'),
      onTap: () => setState(() => _sharePinOpen = !_sharePinOpen),
      child: bar,
    );
  }

  Widget _messageList() {
    final searching = _searching && _searchQuery.trim().isNotEmpty;
    final have = _listedIds();
    final echoes = [
      for (final e in _echoes)
        if (!have.contains('${e['id']}') && !have.contains('${e['client_msg_id']}')) e
    ];
    final echoed = {for (final e in echoes) '${e['client_msg_id']}'};
    final items = [
      ..._visible,
      if (!searching) ...echoes,
      if (!searching) // offline2: written offline, waiting (clock)
        for (final q in _queued)
          if (!have.contains(q.id) && !echoed.contains(q.id)) _queuedRow(q, 'pending'),
      if (!searching)
        for (final j in _mediaJobs)
          if (!have.contains(j.id) && !echoed.contains(j.id))
            <String, dynamic>{
              'id': j.id,
              'md1_job': j,
              'mine': true,
              'created_at': j.at.toUtc().toIso8601String(),
            },
    ];
    if (items.isEmpty) {
      if (!_searching) {
        // t1-ticks: the E2E notice is the first history item, even when empty
        return Column(children: [
          const E2eNoticeChip(),
          Expanded(child: _emptyState()),
        ]);
      }
      return _emptyState();
    }
    return _historyList(items);
  }

  Widget _emptyState() {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(Gap.xl),
          // QA a6: match the 1:1 chat's empty state (icon + text).
          child: Column(mainAxisSize: MainAxisSize.min, children: [
            Icon(_searching ? Icons.search_off_rounded : Icons.forum_rounded,
                size: 44,
                color: Theme.of(context)
                    .colorScheme
                    .primary
                    .withValues(alpha: 0.7)),
            const SizedBox(height: Gap.md),
            Text(
                _searching ? _t.grpSearchNoResults : _t.circleGroupNoMessages,
                textAlign: TextAlign.center,
                style: AType.bodyMedium.copyWith(color: Theme.of(context).colorScheme.onSurfaceVariant)),
          ]),
        ),
      );
  }

  Widget _historyList(List<Map<String, dynamic>> items) {
    // e2-keys item 2: REVERSED — index 0 / offset 0 is the latest message,
    // so the group opens there without any scroll. Older pages are appended
    // at the end (= the top) on scroll-up, which keeps the position.
    final searching = _searching && _searchQuery.trim().isNotEmpty;
    final showDivider = !searching && _firstUnreadId != null && _unreadAtOpen > 0;
    // circlemedia: the items of an album fold into ONE bubble
    final rev = collapseAlbums<Map<String, dynamic>>(
            items.where((m) => !_p3Hidden(m)).toList(), // p3
            albumOf: _albumKeyOf,
            indexOf: (m) => _albumRefOf(m)?.index ?? 0,
            merge: (ms) => <String, dynamic>{...ms.first, 'cm_album': ms})
        .reversed
        .toList();
    // t1-ticks: date chips + floating date while scrolling, interleaved into
    // the newest-first rows; the E2E notice is the OLDEST item once the whole
    // history is loaded.
    final rows = insertDateSeparators<Map<String, dynamic>>(rev,
        (m) => DateTime.tryParse('${m['created_at'] ?? m['at'] ?? ''}'),
        newestFirst: true, e2eNotice: !_searching && !_hasMore);
    return Opacity(
      opacity: _positioned ? 1 : 0,
      child: ChatDateScope(child: ListView.builder(
        key: const Key('e2-group-list'),
        controller: _scroll,
        reverse: true,
        padding: const EdgeInsets.all(Gap.md),
        itemCount: rows.length + (_hasMore ? 1 : 0),
        itemBuilder: (_, i) {
          if (i >= rows.length) {
            return Padding(
              padding: const EdgeInsets.all(Gap.md),
              child: Center(
                child: _loadingOlder
                    ? const SizedBox(
                        width: 20,
                        height: 20,
                        child: CircularProgressIndicator(strokeWidth: 2))
                    : const SizedBox(height: 20),
              ),
            );
          }
          return buildChatRow<Map<String, dynamic>>(rows[i], (msg) {
            // wa-polish2: WhatsApp grouping — the sender's name only on the
            // first of a run of their messages, tight spacing in the run
            final item = _messageItem(msg,
                continued: !(showDivider && '${msg['id']}' == _firstUnreadId) &&
                    continuesOlderRow<Map<String, dynamic>>(rows, i,
                        senderOf: _runSender, atOf: _runAt));
            if (showDivider && '${msg['id']}' == _firstUnreadId) {
              // reversed: the divider sits ABOVE the first unread message
              return Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [_unreadDivider(), item],
              );
            }
            return item;
          });
        },
      )), // t1-ticks: /ChatDateScope
    );
  }

  Widget _unreadDivider() {
    final scheme = Theme.of(context).colorScheme;
    return Padding(
      key: _dividerKey,
      padding: const EdgeInsets.symmetric(vertical: Gap.sm),
      child: Container(
        color: scheme.surfaceContainerHighest,
        padding: const EdgeInsets.symmetric(vertical: Gap.xs, horizontal: Gap.md),
        child: Text(
          localDigits(_t.e2UnreadDivider(_unreadAtOpen),
              Localizations.localeOf(context).languageCode), // qa2
          key: const Key('e2-unread-divider'),
          textAlign: TextAlign.center,
          style: AType.labelMedium.copyWith(
              fontWeight: FontWeight.w600,
              color: scheme.onSurfaceVariant),
        ),
      ),
    );
  }

  /// Many unread: laid out hidden, jumped (no animation) so the divider is
  /// near the top, then shown — the user never sees a scroll.
  Future<void> _placeAtDivider() async {
    try {
      for (var i = 0; i < 40 && mounted; i++) {
        final ctx = _dividerKey.currentContext;
        if (ctx != null) {
          final ro = ctx.findRenderObject();
          if (ro != null) {
            final vp = RenderAbstractViewport.of(ro);
            final target = vp.getOffsetToReveal(ro, 0.92).offset;
            final pos = _scroll.position;
            _scroll.jumpTo(target.clamp(pos.minScrollExtent, pos.maxScrollExtent));
          }
          break;
        }
        if (!_scroll.hasClients) break;
        final pos = _scroll.position;
        if (pos.pixels >= pos.maxScrollExtent) break;
        _scroll.jumpTo((pos.pixels + pos.viewportDimension)
            .clamp(pos.minScrollExtent, pos.maxScrollExtent));
        await WidgetsBinding.instance.endOfFrame;
      }
    } catch (_) {}
    if (mounted) setState(() => _positioned = true);
  }

  void _onScroll() {
    if (!_scroll.hasClients || _loadingOlder || !_hasMore) return;
    final pos = _scroll.position;
    if (pos.pixels >= pos.maxScrollExtent - 600) unawaited(_loadOlder());
  }

  Future<void> _loadOlder() async {
    if (_loadingOlder || !_hasMore) return;
    final oldest = _messages
        .map((m) => int.tryParse('${m['id']}'))
        .whereType<int>()
        .fold<int?>(null, (a, b) => a == null || b < a ? b : a);
    if (oldest == null) return;
    setState(() => _loadingOlder = true);
    try {
      final r = await _api.getJson(
          '/circle/groups/$_groupId/messages?limit=$_pageSize&before=$oldest');
      final raw = ((r['results'] ?? r['messages'] ?? []) as List)
          .cast<Map<String, dynamic>>();
      final have = _messages.map((m) => '${m['id']}').toSet();
      final older = raw.where((m) => !have.contains('${m['id']}')).toList();
      if (!mounted) return;
      setState(() {
        _messages = [...older, ..._messages];
        _hasMore = r['has_more'] == true && older.isNotEmpty;
      });
    } catch (_) {
    } finally {
      if (mounted) setState(() => _loadingOlder = false);
    }
  }

  /// wa-polish2: who a bubble belongs to, for grouping; null for anything
  /// that is not a plain bubble (poll, send in progress, system line, card).
  String? _runSender(Map<String, dynamic> msg) {
    if (msg['md1_job'] != null || msg['kind'] == 'poll' || msg['poll'] != null) {
      return null;
    }
    if (_controlOf(msg) != null || _p3Card(msg) != null) return null;
    if (_shareCard(msg) != null) return null; // share
    if (msg['announcement'] == true) return null;
    if (msg['mine'] == true) return 'me';
    final sid = '${msg['sender_id'] ?? ''}';
    return sid.isEmpty ? null : 'u$sid';
  }

  DateTime? _runAt(Map<String, dynamic> msg) =>
      DateTime.tryParse('${msg['created_at'] ?? msg['at'] ?? ''}');

  // ---------------------------------------------------------- circlemedia
  AlbumRef? _albumRefOf(Map<String, dynamic> m) {
    final job = m['md1_job'];
    if (job is MediaJob) return job.album;
    return _mediaOf(m)?.album;
  }

  String? _albumKeyOf(Map<String, dynamic> m) {
    if ('${m['deleted'] ?? ''}'.isNotEmpty || m['view_once'] == true) return null;
    final job = m['md1_job'];
    if (job is MediaJob && (job.control != null || job.viewOnce)) return null;
    final a = _albumRefOf(m);
    if (a == null) return null;
    return '${m['mine'] == true ? 'me' : 'u${m['sender_id'] ?? ''}'}:${a.id}';
  }

  /// The picture items of a message (its album, or itself); null when it
  /// is not a photo / video message this phone can show.
  List<AlbumItem>? _pictureItems(Map<String, dynamic> msg) {
    if ('${msg['deleted'] ?? ''}' == 'everyone' || msg['view_once'] == true) return null;
    final members = (msg['cm_album'] as List?)?.cast<Map<String, dynamic>>() ?? [msg];
    final out = <AlbumItem>[];
    for (final m in members) {
      final job = m['md1_job'];
      if (job is MediaJob) {
        if (job.control != null || job.viewOnce) return null;
        if (job.kind != 'photo' && job.kind != 'video') return null;
        out.add(AlbumItem(id: job.id, job: job));
        continue;
      }
      final d = _mediaOf(m);
      if (d == null || (d.kind != 'photo' && d.kind != 'video')) return null;
      if (_controlOf(m) != null) return null;
      out.add(AlbumItem(id: '${m['id']}', desc: d));
    }
    return out;
  }

  Widget _pictureMessage(Map<String, dynamic> msg, List<AlbumItem> items,
      {bool continued = false}) {
    final scheme = Theme.of(context).colorScheme;
    final mine = msg['mine'] == true;
    final members = (msg['cm_album'] as List?)?.cast<Map<String, dynamic>>() ?? [msg];
    final selected = _selecting && _selected.contains('${msg['id']}');
    final job = msg['md1_job'];
    final caption = (job is MediaJob ? job.caption : (_decryptForMe(msg) ?? '')).trim();
    final header = <Widget>[
      if (!continued && !mine)
        Text(_senderName(msg),
            key: ValueKey('wa2-sender-${msg['id']}'),
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: Theme.of(context).textTheme.labelLarge?.copyWith(color: scheme.primary)),
      if (msg['forwarded'] == true)
        Row(mainAxisSize: MainAxisSize.min, children: [
          Icon(Icons.forward_rounded, size: 13, color: scheme.onSurfaceVariant),
          const SizedBox(width: Gap.xs),
          Text(
              ((msg['forward_hops'] as int?) ?? 0) >= 5
                  ? _t.circleForwardedMany
                  : _t.circleForwarded,
              style: AType.bodySmall.copyWith(
                  fontStyle: FontStyle.italic, color: scheme.onSurfaceVariant)),
        ]),
    ];
    final at = _runAt(msg);
    final descs = [for (final i in items) if (i.desc != null) i.desc!];
    return Align(
      alignment: mine ? Alignment.centerRight : Alignment.centerLeft,
      child: Padding(
        padding: EdgeInsets.only(top: continued ? Gap.xxs / 2 : Gap.sm, bottom: Gap.xxs / 2),
        child: GestureDetector(
          onLongPress: _selecting || job is MediaJob ? null : () => _showActions(msg),
          onTap: _selecting && job is! MediaJob ? () => _toggleSelect(msg) : null,
          child: Column(
            crossAxisAlignment: mine ? CrossAxisAlignment.end : CrossAxisAlignment.start,
            children: [
              PhotoBubbleShell(
                key: ValueKey('cm-bubble-${msg['id']}'),
                items: items,
                bg: selected ? scheme.primaryContainer : scheme.surfaceContainerHighest,
                fg: scheme.onSurface,
                header: header.isEmpty
                    ? null
                    : Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        mainAxisSize: MainAxisSize.min,
                        children: header),
                caption: caption.isEmpty ? null : _highlightMentions(caption),
                meta: PhotoMetaPill(children: [
                  if (at != null)
                    Text(DateFormat.Hm(Localizations.localeOf(context).languageCode)
                        .format(at.toLocal())),
                  if (mine && job is! MediaJob) ...[
                    const SizedBox(width: 3),
                    TickIcon(
                        tick: tickFrom('${msg['status'] ?? 'sent'}'),
                        baseColor: Colors.white,
                        size: 14),
                  ],
                ]),
                // qcircle: long-press one album photo → that item's actions
                onLongPressItem: (_selecting || job is MediaJob || members.length < 2)
                    ? null
                    : (i) => _showActions(members[i]),
                onOpen: _selecting
                    ? null
                    : (i, file) {
                        final d = items[i].desc;
                        if (d == null) return;
                        if (items.length == 1 && d.kind == 'video') {
                          _openFile(file, d); // straight to the player
                          return;
                        }
                        final pos = descs.indexOf(d);
                        unawaited(openAlbumViewer(context, descs,
                            initialIndex: pos < 0 ? 0 : pos, onForward: (k) {
                          final idx = items.indexWhere((x) => x.desc == descs[k]);
                          if (idx < 0) return;
                          Navigator.of(context).pop();
                          unawaited(_forward(members[idx]));
                        }));
                      },
              ),
              _reactionRow(msg),
            ],
          ),
        ),
      ),
    );
  }

  Widget _messageItem(Map<String, dynamic> msg, {bool continued = false}) {
    final job = msg['md1_job'];
    // cde-chat: theme / nickname changes are centred system lines
    if (job is MediaJob && job.control != null) {
      return ChatSystemLine(text: _t.cdeThemeSending, icon: Icons.palette_rounded);
    }
    final cc = _controlOf(msg);
    if (cc != null) {
      return ChatSystemLine(
          text: _describe(msg, cc),
          icon: cc.isTheme
              ? Icons.palette_rounded
              : cc.isTimer
                  ? Icons.timer_rounded
                  : Icons.badge_rounded);
    }
    // circlemedia: photos / videos / albums: edge-to-edge picture bubble
    final pics = _pictureItems(msg);
    if (pics != null) return _pictureMessage(msg, pics, continued: continued);
    if (job is MediaJob) {
      // md1: a send still on its way (progress ring + cancel / retry)
      return Align(
        alignment: Alignment.centerRight,
        child: Card(
          margin: const EdgeInsets.symmetric(vertical: Gap.xs),
          child: Padding(
            padding: const EdgeInsets.all(Gap.md),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              mainAxisSize: MainAxisSize.min,
              children: [
                MediaBubbleBody(
                    key: ValueKey('md1-job-${job.id}'),
                    job: job,
                    mine: true,
                    fg: Theme.of(context).colorScheme.onSurface),
                if (job.caption.isNotEmpty) Text(job.caption),
              ],
            ),
          ),
        ),
      );
    }
    // A poll message renders the poll widget; otherwise a decrypted text bubble.
    if (msg['kind'] == 'poll' || msg['poll'] != null) {
      final poll = (msg['poll'] as Map?)?.cast<String, dynamic>() ?? msg;
      return Padding(
        padding: const EdgeInsets.symmetric(vertical: Gap.xs),
        child: CircleGroupPollCard(
          poll: poll,
          onVote: (choices) => _vote(poll, choices),
        ),
      );
    }
    final dec = _decryptForMe(msg);
    final text = dec ?? '';
    // share: an Assisto Share bot card (server-driven layout, E2E like any message)
    final shc = _shareCard(msg);
    if (shc != null) {
      return ShareCardView(
        key: ValueKey('share-msg-${msg['id']}'),
        card: shc,
        onLongPress: _selecting ? null : () => _showActions(msg),
      );
    }
    // p3: an Assisto card (E2E like any message)
    final p3c = _p3Card(msg);
    if (p3c != null) {
      return AssistoCardView(
        card: p3c,
        mine: msg['mine'] == true,
        senderName: _senderName(msg),
        ledger: _p3Ledger,
        onAddReminder: (c) => acceptReminderCard(context, c, _p3MyName, _sendCard),
        onTick: (c, i, on) => sendTick(c, i, on, _p3MyName, _sendCard, _t),
        onLongPress: _selecting ? null : () => _showActions(msg),
      );
    }
    // viewonce: a view-once photo / video / voice — the dashed "1" tile only
    // (no caption, no file, no menu: nothing to copy / forward / save)
    if (msg['view_once'] == true && '${msg['deleted'] ?? ''}' != 'everyone') {
      return _viewOnceItem(msg);
    }
    final media = _mediaOf(msg); // md1
    // e2-keys: honest bubble when this device cannot decrypt it.
    final undecryptable = dec == null && '${msg['deleted'] ?? ''}' != 'everyone';
    final senderName = _senderName(msg);
    final announcement = msg['announcement'] == true;
    final selected = _selecting && _selected.contains('${msg['id']}');
    // p3: on-device scam warning under an incoming message
    final scam = (msg['mine'] == true || media != null || text.isEmpty ||
            kShareKinds.contains('${msg['content_type']}')) // mc-media2
        ? ScamVerdict.none
        : _p3Scam.putIfAbsent('${msg['id']}', () => checkScam(text));
    final mineMsg = msg['mine'] == true; // gap-circle
    final bubble = GestureDetector(
      onLongPress: _selecting ? null : () => _showActions(msg),
      onTap: _selecting ? () => _toggleSelect(msg) : null,
      child: Card(
        color: selected
            ? Theme.of(context).colorScheme.primaryContainer
            : announcement
                ? Theme.of(context).colorScheme.tertiaryContainer
                // gap-circle: my own messages look like mine (as in 1:1)
                : mineMsg
                    ? MsgPalette.outBubble(context)
                    : null,
        // wa-polish2: tight inside a run, air above a new sender's run;
        // gap-circle: mine sit on the right, others on the left
        margin: EdgeInsets.only(
            top: continued ? Gap.xxs / 2 : Gap.sm,
            bottom: Gap.xxs / 2,
            left: mineMsg ? Gap.xxxl : 0,
            right: mineMsg ? 0 : Gap.xxxl),
        child: Padding(
          padding: const EdgeInsets.all(Gap.md),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              if ((!continued && (!mineMsg || announcement)) ||
                  msg['pinned'] == true) ...[
              Row(
                children: [
                  if (announcement) ...[
                    const Icon(Icons.campaign_rounded, size: 16),
                    const SizedBox(width: Gap.xs),
                  ],
                  if (!continued && !mineMsg)
                  Flexible(
                    child: Text(senderName,
                      key: ValueKey('wa2-sender-${msg['id']}'),
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: Theme.of(context)
                          .textTheme
                          .labelLarge
                          ?.copyWith(
                              color: Theme.of(context).colorScheme.primary)),
                  ),
                  if (msg['pinned'] == true) ...[
                    const SizedBox(width: Gap.xs),
                    const Icon(Icons.push_pin_rounded, size: 12),
                  ],
                ],
              ),
              const SizedBox(height: Gap.xs),
              ],
              if (msg['forwarded'] == true && '${msg['deleted'] ?? ''}' != 'everyone')
                Padding(
                  // md2: the WhatsApp "Forwarded" label in groups too
                  padding: const EdgeInsets.only(bottom: Gap.xs),
                  child: Row(mainAxisSize: MainAxisSize.min, children: [
                    Icon(Icons.forward_rounded,
                        size: 13, color: Theme.of(context).colorScheme.onSurfaceVariant),
                    const SizedBox(width: Gap.xs),
                    Text(
                        ((msg['forward_hops'] as int?) ?? 0) >= 5
                            ? _t.circleForwardedMany
                            : _t.circleForwarded,
                        style: AType.bodySmall.copyWith(
                            fontStyle: FontStyle.italic,
                            color: Theme.of(context).colorScheme.onSurfaceVariant)),
                  ]),
                ),
              if (media != null)
                Padding(
                  padding: const EdgeInsets.only(bottom: Gap.xs),
                  child: MediaBubbleBody(
                    key: ValueKey('md1-${media.ref}'),
                    desc: media,
                    mine: msg['mine'] == true,
                    fg: Theme.of(context).colorScheme.onSurface,
                    onOpen: _selecting ? null : _openFile,
                  ),
                ),
              if (_quoteOf(msg) case final q?) _quoteBox(msg, q), // gap-circle
              if (groupMsgDeleted(msg))
                Text(_t.circleDeletedPlaceholder,
                    key: ValueKey('gapc-deleted-${msg['id']}'),
                    style: AType.bodyMedium.copyWith(
                        fontStyle: FontStyle.italic,
                        color: Theme.of(context).colorScheme.onSurfaceVariant))
              else if (undecryptable)
                Text(e2rWaitingText(_t, msg['mine'] == true ? '' : senderName),
                    key: const Key('e2-cant-decrypt'),
                    style: AType.bodyMedium.copyWith(fontStyle: FontStyle.italic,
                        color: Theme.of(context).colorScheme.onSurfaceVariant))
              else
                // mc-media2: a location / contact card instead of raw text
                shareBubbleBody('${msg['content_type'] ?? 'text'}', text,
                        mine: msg['mine'] == true,
                        fg: Theme.of(context).colorScheme.onSurface,
                        messageId: int.tryParse('${msg['id']}') == null ? null : '${msg['id']}') ??
                    _highlightMentions(text),
              // finish1: the sender's link preview, opened on this phone
              if (!undecryptable && _linkPreviewOf(msg) != null)
                Padding(
                  padding: const EdgeInsets.only(top: Gap.xs),
                  child: LinkPreviewCard(
                      key: ValueKey('grp-lp-${msg['id']}'),
                      data: _linkPreviewOf(msg)!,
                      fg: Theme.of(context).colorScheme.onSurface),
                ),
              _reactionRow(msg),
              // gap-circle: time (+ "edited", star) on every text bubble —
              // it was missing; c3-msg ticks on my own messages.
              _metaLine(msg),
            ],
          ),
        ),
      ),
    );
    if (!scam.flagged) return bubble;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      mainAxisSize: MainAxisSize.min,
      children: [bubble, ScamWarningBanner(verdict: scam)],
    );
  }

  /// finish1: build the preview for the first link while the user types
  /// (debounced, on this phone only, opt-out in Settings) — as in 1:1.
  void _onDraftForPreview() {
    final url = firstLink(_input.text);
    if (url == _draftUrl) return;
    _draftUrl = url;
    _previewDebounce?.cancel();
    if (url == null || url == _dismissedUrl) {
      if (_draftPreview != null) setState(() => _draftPreview = null);
      return;
    }
    _previewDebounce = Timer(const Duration(milliseconds: 600), () async {
      if (!await LinkPreviewPrefs.on()) return;
      final d = await fetchLinkPreview(url);
      if (!mounted || _draftUrl != url || url == _dismissedUrl) return;
      setState(() => _draftPreview = (d == null || d.isEmpty) ? null : d);
    });
  }

  /// finish1: the link preview sealed to me inside a group text (null when
  /// there is none or it cannot be opened here). Cached per key-ring size.
  LinkPreviewData? _linkPreviewOf(Map<String, dynamic> msg) {
    final id = '${msg['id'] ?? ''}';
    final mine = _lpSent[id] ?? _lpSent['${msg['client_msg_id'] ?? ''}'];
    if (mine != null) return mine;
    if ('${msg['deleted'] ?? ''}'.isNotEmpty ||
        '${msg['content_type'] ?? 'text'}' != 'text') {
      return null;
    }
    final per = msg['per_recipient'];
    if (per is! Map ||
        !per.values.any((v) => v is Map && '${v['lp_ciphertext'] ?? ''}'.isNotEmpty)) {
      return null;
    }
    final ck = '$id|${_ring.length}';
    if (_lpCache.containsKey(ck)) return _lpCache[ck];
    String? pt;
    for (final me in [
      widget.identity,
      ..._ring.where((k) => k.keyId != widget.identity.keyId),
    ]) {
      pt = _decryptUncached(msg, me, preview: true);
      if (pt != null) break;
    }
    return _lpCache[ck] = LinkPreviewData.tryDecode(pt);
  }

  /// Render @mentions with emphasis (over already-decrypted text).
  Widget _highlightMentions(String text) {
    // circlea: a message with a link gets tappable links (safe-link check,
    // all on this phone — group messages are end-to-end encrypted)
    if (firstLink(text) != null) {
      return LinkifiedText(text, style: Theme.of(context).textTheme.bodyMedium);
    }
    final spans = <TextSpan>[];
    final re = RegExp(r'(@[^\s@]+)');
    var last = 0;
    for (final m in re.allMatches(text)) {
      if (m.start > last) {
        spans.add(TextSpan(text: text.substring(last, m.start)));
      }
      spans.add(TextSpan(
        text: m.group(0),
        style: AType.titleSmall.copyWith(color: Theme.of(context).colorScheme.primary,
            fontWeight: FontWeight.w600),
      ));
      last = m.end;
    }
    if (last < text.length) spans.add(TextSpan(text: text.substring(last)));
    // circlea: Text.rich follows the phone's font size (RichText did not)
    return Text.rich(
      TextSpan(
        style: Theme.of(context).textTheme.bodyMedium,
        children: spans,
      ),
    );
  }

  Widget _reactionRow(Map<String, dynamic> msg) {
    final reactions =
        (msg['reactions'] as Map?)?.cast<String, dynamic>() ?? {};
    if (reactions.isEmpty) return const SizedBox.shrink();
    final counts = <String, int>{};
    for (final v in reactions.values) {
      counts['$v'] = (counts['$v'] ?? 0) + 1;
    }
    return Padding(
      padding: const EdgeInsets.only(top: Gap.xs),
      child: Wrap(
        spacing: Gap.xs,
        children: [
          for (final e in counts.entries)
            Chip(
              label: Text('${e.key} ${e.value}'),
              visualDensity: VisualDensity.compact,
              materialTapTargetSize: MaterialTapTargetSize.shrinkWrap,
            ),
        ],
      ),
    );
  }

  void _showActions(Map<String, dynamic> msg) {
    if (groupMsgDeleted(msg)) return; // gap-circle: a tombstone has no menu (as 1:1)
    showAppSheet(
      context: context,
      builder: (ctx) => SafeArea(
        // gap-circle: more actions now -> scrolls on small phones / 200% text
        child: SingleChildScrollView(
          child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Padding(
              padding: const EdgeInsets.all(Gap.md),
              child: Wrap(
                spacing: Gap.md,
                children: [
                  for (final e in _decor.themeDef?.reactions ??
                      const ['👍', '❤️', '😂', '😮', '😢', '🙏'])
                    InkWell(
                      customBorder: const CircleBorder(),
                      onTap: () {
                        Navigator.pop(ctx);
                        _react(msg, e);
                      },
                      // f3: a 48 dp tap target around each reaction
                      child: SizedBox(
                        width: Gap.xxxl,
                        height: Gap.xxxl,
                        child: Center(
                            child: Text(e, style: AType.headlineLarge)),
                      ),
                    ),
                ],
              ),
            ),
            ListTile(
              leading: const Icon(Icons.reply_rounded),
              title: Text(_t.circleReply),
              onTap: () {
                Navigator.pop(ctx);
                setState(() => _replyTo = msg);
              },
            ),
            ListTile(
              leading: const Icon(Icons.copy_rounded),
              title: Text(_t.copy),
              onTap: () {
                Clipboard.setData(ClipboardData(
                    text: cardFallback(shareFallback(_decryptForMe(msg) ?? ''))));
                Navigator.pop(ctx);
              },
            ),
            if ('${msg['deleted'] ?? ''}' != 'everyone' &&
                (_mediaOf(msg) != null || (_decryptForMe(msg) ?? '').isNotEmpty))
              ListTile(
                key: const Key('md2-group-forward'),
                leading: const Icon(Icons.forward_rounded),
                title: Text(_t.circleActionForward),
                onTap: () {
                  Navigator.pop(ctx);
                  unawaited(_forward(msg));
                },
              ),
            // gap-circle: star / edit / delete straight from the long-press
            if (groupMsgOnServer(msg) && !groupMsgDeleted(msg))
              ListTile(
                key: const Key('gapc-group-star'),
                leading: Icon(msg['starred'] == true
                    ? Icons.star_rounded
                    : Icons.star_outline_rounded),
                title: Text(msg['starred'] == true
                    ? _t.circleActionUnstar
                    : _t.circleActionStar),
                onTap: () {
                  Navigator.pop(ctx);
                  unawaited(_toggleStarOne(msg));
                },
              ),
            if (groupCanEdit(msg,
                isSpecial: _controlOf(msg) != null || _p3Card(msg) != null ||
                    _shareCard(msg) != null)) // share
              ListTile(
                key: const Key('gapc-group-edit'),
                leading: const Icon(Icons.edit_rounded),
                title: Text(_t.circleActionEdit),
                onTap: () {
                  Navigator.pop(ctx);
                  _startEdit(msg);
                },
              ),
            if (groupMsgOnServer(msg) && !groupMsgDeleted(msg))
              ListTile(
                key: const Key('gapc-group-delete-me'),
                leading: const Icon(Icons.delete_outline_rounded),
                title: Text(_t.circleActionDeleteMe),
                onTap: () {
                  Navigator.pop(ctx);
                  unawaited(_deleteOne(msg, 'me'));
                },
              ),
            if (groupCanDeleteEveryone(msg))
              ListTile(
                key: const Key('gapc-group-delete-everyone'),
                leading: Icon(Icons.delete_forever_rounded,
                    color: Theme.of(ctx).colorScheme.error),
                title: Text(_t.circleActionDeleteEveryone,
                    style: AType.bodyLarge
                        .copyWith(color: Theme.of(ctx).colorScheme.error)),
                onTap: () {
                  Navigator.pop(ctx);
                  unawaited(_deleteOne(msg, 'everyone'));
                },
              ),
            if (msg['mine'] == true)
              ListTile(
                key: const Key('c3-group-info'),
                leading: const Icon(Icons.info_outline_rounded),
                title: Text(_t.c3InfoTitle),
                onTap: () {
                  Navigator.pop(ctx);
                  showMessageInfoSheet(
                      context, () => _api.c3MessageInfo('${msg['id']}'));
                },
              ),
            if (_myRole == 'admin')
              ListTile(
                leading: Icon(msg['pinned'] == true
                    ? Icons.push_pin_rounded
                    : Icons.push_pin_outlined),
                title: Text(msg['pinned'] == true
                    ? _t.circleGroupUnpin
                    : _t.circleGroupPin),
                onTap: () {
                  Navigator.pop(ctx);
                  _togglePin(msg);
                },
              ),
          ],
        ),
        ),
      ),
    );
  }

  // ------------------------------------------------------------ gap-circle
  void _startEdit(Map<String, dynamic> msg) {
    final text = _decryptForMe(msg) ?? '';
    setState(() {
      _editing = msg;
      _replyTo = null;
      _input.text = text;
      _input.selection = TextSelection.collapsed(offset: text.length);
    });
    _inputFocus.requestFocus();
  }

  void _cancelEdit() => setState(() {
        _editing = null;
        _input.clear();
      });

  /// gap-circle: the new text is sealed again to every member (ciphertext
  /// only — the server never sees it) and replaces the old copies.
  Future<bool> _applyEdit(Map<String, dynamic> msg, String text) async {
    final id = '${msg['id']}';
    if (text == (_decryptForMe(msg) ?? '').trim()) {
      _cancelEdit(); // nothing changed
      return false;
    }
    setState(() => _sending = true);
    await _refreshRosterKeys();
    if (!mounted) return false;
    final per = <String, dynamic>{};
    for (final r in _recipients) {
      try {
        final pub = Uint8List.fromList(base64Decode('${r['public_key']}'));
        final ct = _e2e.encrypt(
            self: widget.identity, recipientPublicKey: pub, plaintext: text);
        per['${_idOf(r)}'] = {'ciphertext': ct.ciphertextB64, 'nonce': ct.nonceB64};
      } catch (_) {} // same best-effort fan-out as a send
    }
    if (per.isEmpty) {
      setState(() => _sending = false);
      _toast(_t.grpActionFailed);
      return false;
    }
    try {
      await _api.postJson('/circle/groups/$_groupId/messages/$id/edit',
          groupEditBody(per, widget.identity.keyId));  // ids = per keys
    } catch (e) {
      if (mounted) setState(() => _sending = false);
      if (e is ApiException && e.status == 403) {
        _toast(_t.gapcEditTooLate);
      } else {
        _fail(e);
      }
      return false;
    }
    PlainCache.instance.put(id, text);
    if (!mounted) return true;
    setState(() {
      _sending = false;
      _editing = null;
      _input.clear();
      _messages = [
        for (final m in _messages)
          '${m['id']}' == id
              ? {
                  ...m,
                  'per_recipient': per,
                  'edited_at': DateTime.now().toUtc().toIso8601String(),
                }
              : m,
      ];
    });
    await _load();
    return true;
  }

  Future<void> _deleteOne(Map<String, dynamic> msg, String scope) async {
    final everyone = scope == 'everyone';
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        scrollable: true, // insets: 200% text / keyboard
        title: Text(everyone
            ? _t.circleActionDeleteEveryone
            : _t.circleActionDeleteMe),
        content: Text(everyone
            ? _t.msgrMsgDeleteEveryoneConfirm
            : _t.gapcDeleteMeGroupConfirm),
        actions: [
          TextButton(
              onPressed: () => Navigator.pop(ctx, false),
              child: Text(_t.cancel)),
          FilledButton(
            key: const Key('gapc-delete-confirm'),
            style: everyone
                ? FilledButton.styleFrom(
                    backgroundColor: Theme.of(ctx).colorScheme.error,
                    foregroundColor: Theme.of(ctx).colorScheme.onError)
                : null,
            onPressed: () => Navigator.pop(ctx, true),
            child: Text(_t.delete),
          ),
        ],
      ),
    );
    if (ok != true || !mounted) return;
    final id = '${msg['id']}';
    final before = _messages;
    setState(() {
      _messages = everyone
          ? [
              for (final m in _messages)
                '${m['id']}' == id
                    ? {...m, 'deleted': 'everyone', 'reactions': const {}}
                    : m,
            ]
          : _messages.where((m) => '${m['id']}' != id).toList();
    });
    try {
      await _api.postJson(
          '/circle/groups/$_groupId/messages/$id/delete', {'scope': scope});
      _toast(everyone ? _t.msgrMsgDeletedEveryone : _t.msgrMsgDeletedMe);
    } catch (e) {
      if (!mounted) return;
      setState(() => _messages = before);
      _toast(everyone && e is ApiException && e.status == 403
          ? _t.caDeleteTooLate
          : _t.grpActionFailed);
      return;
    }
    await _load();
  }

  Future<void> _toggleStarOne(Map<String, dynamic> msg) async {
    final id = '${msg['id']}';
    final want = msg['starred'] != true;
    void mark(bool v) => setState(() => _messages = [
          for (final m in _messages)
            '${m['id']}' == id ? {...m, 'starred': v} : m,
        ]);
    mark(want);
    try {
      await _api.postJson(
          '/circle/groups/$_groupId/messages/$id/star', {'starred': want});
    } catch (_) {
      if (mounted) {
        mark(!want);
        _toast(_t.grpActionFailed);
      }
    }
  }

  String? _quoteOf(Map<String, dynamic> msg) => groupMsgDeleted(msg)
      ? null
      // share: a reply to a card quotes its readable text, never the JSON
      : groupReplyQuote(msg, _messages, (m) => switch (_decryptForMe(m)) {
                final d? => cardFallback(d),
                _ => null,
              },
          deletedText: _t.circleDeletedPlaceholder,
          mediaText: _t.msgrSetStorageMedia);

  Widget _quoteBox(Map<String, dynamic> msg, String quote) {
    final scheme = Theme.of(context).colorScheme;
    return Container(
      key: ValueKey('gapc-quote-${msg['id']}'),
      margin: const EdgeInsets.only(bottom: Gap.xs),
      padding: const EdgeInsets.fromLTRB(Gap.sm, Gap.xs, Gap.sm, Gap.xs),
      decoration: BoxDecoration(
        color: scheme.primary.withValues(alpha: 0.10),
        border: Border(left: BorderSide(color: scheme.primary, width: 3)),
        borderRadius: BorderRadius.circular(Radii.sm),
      ),
      child: Text(quote,
          maxLines: 2,
          overflow: TextOverflow.ellipsis,
          style: AType.bodySmall.copyWith(color: scheme.onSurface)),
    );
  }

  Widget _metaLine(Map<String, dynamic> msg) {
    final meta = Theme.of(context).colorScheme.onSurfaceVariant;
    final at = groupMsgAt(msg);
    final lang = Localizations.localeOf(context).languageCode;
    return Align(
      alignment: Alignment.centerRight,
      child: Wrap(
        crossAxisAlignment: WrapCrossAlignment.center,
        spacing: Gap.xs,
        children: [
          if (msg['starred'] == true)
            Icon(Icons.star_rounded, size: 12, color: meta),
          if ('${msg['edited_at'] ?? ''}'.isNotEmpty &&
              '${msg['edited_at']}' != 'null' &&
              !groupMsgDeleted(msg))
            Text(_t.circleEdited,
                key: ValueKey('gapc-edited-${msg['id']}'),
                style: AType.bodySmall.copyWith(color: meta)),
          if (at != null)
            Text(
                notifLocalizeDigits(
                    context, DateFormat.Hm(lang).format(at.toLocal())),
                key: ValueKey('gapc-time-${msg['id']}'),
                style: AType.bodySmall.copyWith(color: meta)),
          if (msg['mine'] == true)
            TickIcon(tick: tickFrom('${msg['status'] ?? 'sent'}'), baseColor: meta),
        ],
      ),
    );
  }

  Widget _editBanner() {
    final scheme = Theme.of(context).colorScheme;
    return Container(
      key: const Key('gapc-edit-banner'),
      color: scheme.surfaceContainerHighest,
      padding: const EdgeInsets.symmetric(horizontal: Gap.lg, vertical: Gap.sm),
      child: Row(
        children: [
          const Icon(Icons.edit_rounded, size: 16),
          const SizedBox(width: Gap.sm),
          Expanded(
            child: Text(
              '${_t.circleEditing}: ${_decryptForMe(_editing!) ?? ''}',
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
            ),
          ),
          IconButton(
            icon: const Icon(Icons.close_rounded, size: 18),
            tooltip: MaterialLocalizations.of(context).closeButtonTooltip,
            onPressed: _cancelEdit,
          ),
        ],
      ),
    );
  }

  Widget _replyPreview() {
    return Container(
      color: Theme.of(context).colorScheme.surfaceContainerHighest,
      padding: const EdgeInsets.symmetric(horizontal: Gap.lg, vertical: Gap.sm),
      child: Row(
        children: [
          const Icon(Icons.reply_rounded, size: 16),
          const SizedBox(width: Gap.sm),
          Expanded(
            child: Text(
              _decryptForMe(_replyTo!) ?? _t.circleReply,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
            ),
          ),
          IconButton(
            icon: const Icon(Icons.close_rounded, size: 18),
            tooltip: MaterialLocalizations.of(context).closeButtonTooltip,
            onPressed: () => setState(() => _replyTo = null),
          ),
        ],
      ),
    );
  }

  /// hidden-admin: shown instead of the composer — how to post as the
  /// official profile. Never an error banner, never a dead end.
  Widget _hiddenAdminNote() {
    return SafeArea(
      child: Container(
        key: const Key('hiddenAdminNote'),
        width: double.infinity,
        padding: const EdgeInsets.all(Gap.lg),
        alignment: Alignment.center,
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Icon(Icons.visibility_off_rounded, size: 18),
            const SizedBox(width: Gap.sm),
            Flexible(
              child: Text(_t.hiddenAdminUseOfficial,
                  style: AType.bodyMedium.copyWith(
                      color: Theme.of(context).colorScheme.onSurfaceVariant)),
            ),
          ],
        ),
      ),
    );
  }

  Widget _composer() {
    if (_hiddenAdmin) return _hiddenAdminNote();
    if (!_canPost) {
      return SafeArea(
        child: Container(
          width: double.infinity,
          padding: const EdgeInsets.all(Gap.lg),
          alignment: Alignment.center,
          child: Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Icon(Icons.campaign_rounded, size: 18),
              const SizedBox(width: Gap.sm),
              Flexible(
                child: Text(_t.circleGroupOnlyAdminsPost,
                    style: AType.bodyMedium.copyWith(color:
                            Theme.of(context).colorScheme.onSurfaceVariant)),
              ),
            ],
          ),
        ),
      );
    }
    return SafeArea(
      child: Column(mainAxisSize: MainAxisSize.min, children: [
      // ai-reply-core: Suggest chips (one tap sends; never automatic in groups)
      if (!_aiHidden && _ai != null && _ai!.enabled && _ai!.suggests &&
          _input.text.trim().isEmpty &&
          (_aiLoading || _aiChips.isNotEmpty || _aiNote.isNotEmpty))
        AiSuggestionStrip(
          suggestions: _aiChips,
          loading: _aiLoading,
          needsYou: _aiNote == 'blocked',
          noCredits: _aiNote == 'no_credits',
          onUnlock: _ai?.unlock == 'ad' ? _aiOpenSheet : null,
          onTap: (t) {
            setState(() => _aiChips = const []);
            unawaited(_send(resendText: t));
          },
          onClose: () => setState(() => _aiHidden = true),
        ),
      // finish1: the link preview that will go (sealed per member) with the text
      if (_draftPreview != null)
        Padding(
          padding: const EdgeInsets.fromLTRB(Gap.sm, Gap.xs, Gap.sm, 0),
          child: LinkPreviewCard(
            key: const Key('grp-draft-preview'),
            data: _draftPreview!,
            compact: true,
            onClose: () => setState(() {
              _dismissedUrl = _draftPreview?.url;
              _draftPreview = null;
            }),
          ),
        ),
      if (_p3HintShown)
        AssistoMentionHint(onTap: () {
          final i = parseAssisto(_input.text);
          setState(() {
            _input.clear();
            _p3HintShown = false;
          });
          unawaited(_openAssisto(intent: i));
        }),
      Padding(
        padding: const EdgeInsets.fromLTRB(Gap.sm, Gap.xs, Gap.sm, Gap.xs),
        child: Row(
          children: [
            // wa-polish2: while a held recording runs, the strip gets the
            // whole width (WhatsApp hides the other buttons too)
            ListenableBuilder(
              listenable: _voiceHold,
              builder: (_, __) => _voiceHold.active
                  ? const SizedBox(width: Gap.xs)
                  : Row(mainAxisSize: MainAxisSize.min, children: [
                      if (_canAttach)
                        IconButton(
                          key: const Key('md1-group-attach'),
                          tooltip: _t.circleAttach,
                          icon: const Icon(Icons.add_circle_outline_rounded),
                          onPressed: _attach,
                        ),
                      IconButton(
                        tooltip: _t.circleGroupCreatePoll,
                        icon: const Icon(Icons.poll_rounded),
                        onPressed: _createPoll,
                      ),
                    ]),
            ),
            Expanded(
              child: Stack(children: [
              TextField(
                controller: _input,
                focusNode: _inputFocus, // db1
                minLines: 1,
                maxLines: 4,
                textAlignVertical: TextAlignVertical.center, // a11y1
                textInputAction: TextInputAction.send,
                onSubmitted: (_) => _send(),
                onChanged: (v) {
                  // p3: show / hide the @Assisto hint as the user types
                  final hint = hasAssistoMention(v) || isTypingMention(v);
                  if (hint != _p3HintShown) setState(() => _p3HintShown = hint);
                  if (v.trimLeft().toLowerCase().startsWith('@assisto')) return;
                  _rt.typing('group', _gid, v.trim().isEmpty ? 'stop' : 'typing');
                },
                decoration: InputDecoration(
                  hintText: _t.circleGroupMessageHint,
                  border: const OutlineInputBorder(
                      borderRadius:
                          BorderRadius.all(Radius.circular(Radii.pill))),
                  // a11y1: 48 dp tall box (was 40).
                  constraints: const BoxConstraints(minHeight: kMinTap),
                  contentPadding: const EdgeInsets.symmetric(
                      horizontal: Gap.lg, vertical: Gap.sm),
                ),
              ),
              // wa-polish2: the held recording covers the box
              ListenableBuilder(
                listenable: _voiceHold,
                builder: (_, __) => _voiceHold.active
                    ? Positioned.fill(child: VoiceHoldStrip(controller: _voiceHold))
                    : const SizedBox.shrink(),
              ),
              ]),
            ),
            // p3: the Assisto button (same actions as typing "@Assisto")
            ListenableBuilder(
              listenable: _voiceHold,
              builder: (_, __) => _voiceHold.active
                  ? const SizedBox(width: Gap.xs)
                  : IconButton(
                      key: const ValueKey('p3-assisto-btn'),
                      icon: const Icon(Icons.auto_awesome_rounded),
                      tooltip: _t.p3Assisto,
                      onPressed: () => _openAssisto(),
                    ),
            ),
            // wa-polish2: empty box -> Mic (hold to record), text -> Send
            ValueListenableBuilder<TextEditingValue>(
              valueListenable: _input,
              builder: (_, v, __) => (_canVoice && !_sending && v.text.trim().isEmpty)
                  ? VoiceHoldMic(
                      controller: _voiceHold,
                      onTap: () => unawaited(_recordHandsFree()),
                      onRecording: _voiceSignal,
                      onDraft: _queueDraft,
                    )
                  : IconButton.filled(
                      tooltip: _t.send,
                      icon: _sending
                          ? const SizedBox(
                              width: 18,
                              height: 18,
                              child: CircularProgressIndicator(strokeWidth: 2))
                          : const Icon(Icons.send_rounded),
                      onPressed: _sending ? null : _send,
                    ),
            ),
          ],
        ),
      ),
      ]),
    );
  }

  // -------------------------------------------------------------------------
  // p3: @Assisto + cards + scam warning (.phaseB/P3_DESIGN.md)
  // -------------------------------------------------------------------------
  String? _p3UnreadFrom;
  bool _p3HintShown = false;
  final Map<String, AssistoCard?> _p3Cards = {};
  final Map<String, ScamVerdict> _p3Scam = {};

  String get _p3MyName {
    final n = (context.read<AppState>().user?.name ?? '').trim();
    return n.isEmpty ? _t.p3You : n;
  }

  AssistoCard? _p3Card(Map<String, dynamic> msg) {
    if ('${msg['deleted'] ?? ''}' == 'everyone' || _mediaOf(msg) != null) return null;
    final id = '${msg['id']}';
    if (_p3Cards.containsKey(id)) return _p3Cards[id];
    final dec = _decryptForMe(msg);
    if (dec == null) return null; // not decryptable yet: decide again later
    return _p3Cards[id] = isCardText(dec) ? decodeCard(dec) : null;
  }

  bool _p3Hidden(Map<String, dynamic> msg) => _p3Card(msg)?.hidden ?? false;

  // share: Assisto Share cards (docs/share_contract.md section 2)
  final Map<String, ShareCard?> _shareCards = {};

  ShareCard? _shareCard(Map<String, dynamic> msg) {
    if ('${msg['deleted'] ?? ''}' == 'everyone') return null;
    // share: an edited card message is read again
    final id = '${msg['id']}|${msg['edited_at'] ?? ''}';
    if (_shareCards.containsKey(id)) return _shareCards[id];
    final ct = '${msg['content_type'] ?? 'text'}';
    if (ct != 'card' && ct != 'text') return null;
    final dec = _decryptRaw(msg);
    if (dec == null) return null; // not decryptable yet: decide again later
    final c = decodeShareCard(dec, contentType: ct);
    // a "card" message this build cannot read -> honest plain card
    return _shareCards[id] = c ?? (ct == 'card' ? const ShareCard(kind: '') : null);
  }

  DateTime _p3At(Map<String, dynamic> m) =>
      DateTime.tryParse('${m['created_at'] ?? m['at'] ?? ''}') ?? DateTime.now();

  CardLedger get _p3Ledger => CardLedger.fold([
        for (final m in _messages)
          if (_p3Card(m) case final c?)
            CardEvent(c, _senderName(m), m['mine'] == true, _p3At(m)),
      ]);

  bool _p3Readable(Map<String, dynamic> m) {
    if (_mediaOf(m) != null || '${m['deleted'] ?? ''}' == 'everyone') return false;
    final d = _decryptForMe(m);
    return d != null && d.isNotEmpty && _p3Card(m) == null;
  }

  Map<String, String> _p3Line(Map<String, dynamic> m) => {
        'from': m['mine'] == true ? _p3MyName : _senderName(m),
        'text': _decryptForMe(m) ?? '',
      };

  AssistoChatPort get _p3Port => AssistoChatPort(
        isGroup: true,
        chatName: '${widget.group['name'] ?? ''}',
        myName: _p3MyName,
        memberNames: [
          for (final m in _members)
            if (m['is_self'] != true && '${_idOf(m)}' != _myMemberId &&
                '${m['name'] ?? ''}'.trim().isNotEmpty)
              '${m['name']}'
        ],
        unread: () {
          final from = _p3UnreadFrom;
          if (from == null) return const [];
          final i = _messages.indexWhere((m) => '${m['id']}' == from);
          if (i < 0) return const [];
          return [
            for (final m in _messages.skip(i))
              if (m['mine'] != true && _p3Readable(m)) _p3Line(m),
          ];
        },
        recent: () {
          final r = [for (final m in _messages) if (_p3Readable(m)) _p3Line(m)];
          return r.length > 40 ? r.sublist(r.length - 40) : r;
        },
        draft: () => _input.text,
        setDraft: (v) => setState(() {
          _input.text = v;
          _input.selection = TextSelection.collapsed(offset: v.length);
        }),
        lastIncoming: () {
          for (final m in _messages.reversed) {
            if (m['mine'] != true && _p3Readable(m)) return _decryptForMe(m) ?? '';
          }
          return '';
        },
        send: _sendCard,
      );

  Future<void> _openAssisto({AssistoIntent? intent}) async {
    if (!_canPost) return;
    await showAssistoMenu(context, _p3Port, intent: intent);
  }

  /// Send an Assisto card / event to the group: the same per-recipient E2E
  /// fan-out as a text message. The draft and reply context are untouched.
  Future<bool> _sendCard(String plaintext) =>
      _send(resendText: plaintext, asCard: true);

  String _senderName(Map<String, dynamic> msg) {
    final sid = '${msg['sender_id'] ?? ''}';
    // cde-chat: the group's nickname for this person first
    final uid = int.tryParse(sid);
    if (uid != null) {
      final nick = _decor.state.nick(groupSlot(uid));
      if (nick.isNotEmpty) return nick;
      final real = _realNameOf(uid);
      if (real.isNotEmpty) return real;
    }
    for (final m in _members) {
      if ('${_idOf(m)}' == sid) return '${m['name'] ?? ''}';
    }
    return '${msg['sender_name'] ?? ''}';
  }

  /// Decrypt the per-recipient blob addressed to me. The fallback fan-out ships
  /// a per_recipient map; my entry is keyed by my member id. On MLS this would
  /// be a single group ciphertext decrypted with the group key.
  /// Text of a message for display / copy / search: for md1 media the
  /// caption (never the descriptor with its file key).
  String? _decryptForMe(Map<String, dynamic> msg) {
    final local = msg['md1_desc']; // md2: local bubbles of my own sends
    if (local is MediaDescriptor) return local.caption;
    if (msg['md2_plain'] != null) return '${msg['md2_plain']}';
    final raw = _decryptRaw(msg);
    if (raw == null) return null;
    if (kMd1Kinds.contains('${msg['content_type'] ?? 'text'}')) {
      final d = MediaDescriptor.tryParse(raw);
      return d?.caption;
    }
    return raw;
  }

  // e2e-recover: every private key of this phone (current first).
  List<IdentityKeyPair> _ring = const [];
  bool _ringReady = false; // e2e-groups
  Timer? _ringWait; // e2e-groups: a slow keystore never blocks the ask

  /// e2e-groups: group messages this phone cannot open (not the original,
  /// not a re-shared copy, not the local cache) are reported to the other
  /// members' phones — they re-share them to my current key. Only once the
  /// key ring and the roster keys are known (else everything "fails" at
  /// open). Rate-limited in HistoryReshare; never shown, never throws.
  void _askMissing() {
    try {
      if (!_ringReady || !mounted) return;
      if (!_members.any((m) =>
          m['is_self'] != true && '${m['public_key'] ?? ''}'.isNotEmpty)) {
        return;
      }
      final ids = <String>[];
      for (final m in _messages) {
        final id = '${m['id'] ?? ''}';
        if (int.tryParse(id) == null) continue; // local echo
        if (m['md2_plain'] != null || m['md1_desc'] != null) continue;
        if ('${m['deleted'] ?? ''}' == 'everyone' || m['view_once'] == true) {
          continue;
        }
        if (m['kind'] == 'poll' || m['poll'] != null) continue;
        final kind = '${m['content_type'] ?? 'text'}';
        if (kind != 'text' && !kMd1Kinds.contains(kind) && !kShareKinds.contains(kind)) continue;
        if (_decryptRaw(m) == null) ids.add(id);
      }
      if (ids.isNotEmpty) {
        unawaited(HistoryReshare.instance.askGroup(_gid, ids));
      }
    } catch (_) {}
  }

  String? _decryptRaw(Map<String, dynamic> msg) {
    // mc-media2: a live location changes in place -> its nonce is in the key
    final ck = '${msg['id']}|${msg['deleted'] ?? ''}'
        '|${msg['edited_at'] ?? ''}' // gap-circle: an edit re-opens
        '${'${msg['content_type']}' == 'location' ? '|${msg['nonce']}' : ''}';
    final hit = _ptCache[ck];
    if (hit != null) return hit;
    // e2e-recover: every key of my key ring (old keys after a restore),
    // then this phone's cache of what it already opened once.
    String? pt;
    for (final me in [
      widget.identity,
      ..._ring.where((k) => k.keyId != widget.identity.keyId),
    ]) {
      pt = _decryptUncached(msg, me);
      if (pt != null) break;
    }
    final mid = '${msg['id'] ?? ''}';
    final gone = '${msg['deleted'] ?? ''}' == 'everyone' ||
        msg['view_once'] == true;
    // e2e-groups: the sender's / recipients' EARLIER keys (server history),
    // then the copy another member's phone re-shared to my current key.
    if (pt == null && !gone) {
      pt = GroupDecrypt.open(msg,
          ring: [
            widget.identity,
            ..._ring.where((k) => k.keyId != widget.identity.keyId),
          ],
          myMemberId: '${msg['my_member_id'] ?? _myMemberId}',
          myUserId: '$_myUserId',
          roster: _members);
    }
    if (pt == null && !gone) pt = PlainCache.instance.get(mid);
    if (pt != null && !gone && !descriptorIsViewOnce(pt)) {
      PlainCache.instance.put(mid, pt);
    }
    if (pt != null) _ptCache[ck] = pt;
    return pt;
  }

  String? _decryptUncached(Map<String, dynamic> msg, IdentityKeyPair me,
      {bool preview = false}) {
    // finish1: `preview` opens the sealed link preview of the same entry
    final ctKey = preview ? 'lp_ciphertext' : 'ciphertext';
    final nKey = preview ? 'lp_nonce' : 'nonce';
    try {
      final per = (msg['per_recipient'] as Map?)?.cast<String, dynamic>();
      // Resolve MY entry only: prefer the per-message my_member_id, else the
      // roster-derived id. NEVER fall back to another recipient's blob — that
      // is sealed to a different key and can only fail (and would be a privacy
      // smell). Fail to null loudly in debug so a mis-keyed fan-out is visible.
      final myId = '${msg['my_member_id'] ?? _myMemberId}';
      Map<String, dynamic>? blob;
      // c3-msg: MY OWN group message has no blob addressed to me (I never
      // encrypt to myself) — it used to render blank. ECDH is symmetric, so
      // any recipient's blob decrypts with THAT recipient's public key.
      if (msg['mine'] == true && per != null && per.isNotEmpty) {
        for (final e in per.entries) {
          final r = _members.firstWhere(
              (m) => '${_idOf(m)}' == e.key && '${m['public_key'] ?? ''}'.isNotEmpty,
              orElse: () => const {});
          if (r.isEmpty || e.value is! Map) continue;
          final b = (e.value as Map).cast<String, dynamic>();
          if (b[ctKey] == null) continue;
          final pt = _e2e.decrypt(
            self: me,
            senderPublicKey: Uint8List.fromList(base64Decode('${r['public_key']}')),
            ct: Ciphertext(
              scheme: '${msg['scheme'] ?? _e2e.scheme}',
              ciphertextB64: '${b[ctKey]}',
              nonceB64: '${b[nKey]}',
              senderKeyId: '${msg['sender_key_id'] ?? ''}',
            ),
          );
          if (pt != null) return pt;
        }
        return null;
      }
      if (per != null && per.isNotEmpty) {
        blob = (per[myId] as Map?)?.cast<String, dynamic>();
        if (blob == null && kDebugMode) {
          debugPrint(
              'circle_group_chat: no per_recipient blob for my_member_id=$myId '
              '(keys=${per.keys.toList()}) — dropping to null, not decrypting '
              "another recipient's envelope.");
        }
      } else {
        if (preview) return null; // previews ride the per-member map only
        blob = {
          'ciphertext': msg['ciphertext'],
          'nonce': msg['nonce'],
        };
      }
      if (blob == null || blob[ctKey] == null) return null;
      final senderPub = _senderPublicKey(msg);
      if (senderPub == null) return null;
      final pt = _e2e.decrypt(
        self: me,
        senderPublicKey: senderPub,
        ct: Ciphertext(
          scheme: '${msg['scheme'] ?? _e2e.scheme}',
          ciphertextB64: '${blob[ctKey]}',
          nonceB64: '${blob[nKey]}',
          senderKeyId: '${msg['sender_key_id'] ?? ''}',
        ),
      );
      return pt;
    } catch (_) {
      return null;
    }
  }

  Uint8List? _senderPublicKey(Map<String, dynamic> msg) {
    final sid = '${msg['sender_id'] ?? ''}';
    for (final m in _members) {
      // sender_id is a USER id; the roster carries it as user_id.
      if ('${m['user_id'] ?? _idOf(m)}' == sid && '${m['public_key'] ?? ''}'.isNotEmpty) {
        try {
          return Uint8List.fromList(base64Decode('${m['public_key']}'));
        } catch (_) {}
      }
    }
    return null;
  }
}
