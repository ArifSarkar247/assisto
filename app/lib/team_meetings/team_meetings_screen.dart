import 'dart:async';

import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import 'package:provider/provider.dart';
import 'package:share_plus/share_plus.dart';

import '../api.dart';
import '../ds/ds.dart';
import '../l10n/app_localizations.dart';
import '../state.dart';
import '../theme.dart';
import '../widgets/local_counter.dart' show localCounter;
import '../widgets/notif_models.dart' show notifLocalizeDigits;
import 'meeting_call_screen.dart';
import 'meeting_minutes_screen.dart';
import 'team_meeting_api.dart';

/// meet05 (mockup 05_meeting_lobby, owner yes 24 Dec): Team meetings —
/// New meeting / Join with code, today's meetings (badge, people, time,
/// host, link, Share link + Join), coming-up rows, the meeting settings
/// (waiting room, AI notes with the Profit-Guard price shown BEFORE use)
/// and the honest cap line straight from the server (people per meeting
/// the network can carry, measured; meeting length).
class TeamMeetingsScreen extends StatefulWidget {
  const TeamMeetingsScreen({super.key, this.api, this.now, this.initial});

  /// Tests / gallery: a fake API (null = the signed-in app's).
  final TeamMeetingApi? api;

  /// Tests / gallery: a fixed clock.
  final DateTime Function()? now;

  /// Gallery: a ready list answer (skips the first load).
  final Map<String, dynamic>? initial;

  @override
  State<TeamMeetingsScreen> createState() => _TeamMeetingsScreenState();
}

class _TeamMeetingsScreenState extends State<TeamMeetingsScreen> {
  late TeamMeetingApi _api;
  bool _loading = true;
  bool _failed = false;
  bool _busy = false;
  List<MeetingView> _rows = const [];
  int _max = 0;
  int _maxMinutes = 0;
  MinutesPrice? _price;

  // settings for the NEXT meeting this phone creates (or the next hosted,
  // not-yet-started meeting: then they are saved on it)
  bool _waitingRoom = true;
  bool _aiNotes = false;

  AppLocalizations get _t => AppLocalizations.of(context);
  DateTime _now() => (widget.now ?? DateTime.now)();
  String _d(String s) => notifLocalizeDigits(context, s);

  @override
  void initState() {
    super.initState();
    _api = widget.api ?? TeamMeetingApi(context.read<AppState>().api);
    final init = widget.initial;
    if (init != null) {
      _apply(init);
      _loading = false;
    } else {
      unawaited(_load());
    }
  }

  void _apply(Map<String, dynamic> r) {
    final list = r['meetings'] is List ? r['meetings'] as List : const [];
    _rows = [
      for (final x in list)
        if (x is Map) MeetingView(x.cast<String, dynamic>()),
    ];
    int n(Object? v) => v is num ? v.toInt() : int.tryParse('${v ?? ''}') ?? 0;
    _max = n(r['max']);
    _maxMinutes = n(r['max_minutes']);
    for (final m in _rows) {
      if (_max <= 0 && m.max > 0) _max = m.max;
      if (_maxMinutes <= 0 && m.maxMinutes > 0) _maxMinutes = m.maxMinutes;
    }
    _price = MinutesPrice.of(r['minutes_price']);
    for (final m in _rows) {
      _price ??= m.price;
    }
    final next = _nextHosted;
    if (next != null) {
      _waitingRoom = next.waitingRoom;
      _aiNotes = next.aiNotes;
    }
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _failed = false;
    });
    try {
      final r = await _api.list();
      if (!mounted) return;
      setState(() {
        _apply(r);
        _loading = false;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _loading = false;
        _failed = true;
      });
    }
  }

  /// The next meeting I host that has not started (its settings show).
  MeetingView? get _nextHosted {
    for (final m in _sorted) {
      if (m.isHost && m.state == 'scheduled') return m;
    }
    return null;
  }

  List<MeetingView> get _sorted {
    final open = _rows
        .where((m) => m.state == 'live' || m.state == 'scheduled')
        .toList();
    open.sort((a, b) {
      if (a.live != b.live) return a.live ? -1 : 1;
      final x = a.scheduledAt ?? a.startedAt ?? DateTime(2100);
      final y = b.scheduledAt ?? b.startedAt ?? DateTime(2100);
      return x.compareTo(y);
    });
    return open;
  }

  bool _isToday(MeetingView m) {
    if (m.live) return true;
    final at = m.scheduledAt;
    if (at == null) return true; // "start now" meetings
    final n = _now();
    return at.year == n.year && at.month == n.month && at.day == n.day;
  }

  void _say(String msg) {
    ScaffoldMessenger.maybeOf(context)
        ?.showSnackBar(SnackBar(content: Text(msg)));
  }

  String _errLine(Object e) {
    if (e is ApiException) {
      final b = e.body;
      if (b?['code'] == 'full') {
        final mx = b?['max'];
        return _t.tmeetFull(_d('${mx ?? _max}'));
      }
      final d = '${b?['detail'] ?? ''}';
      if (d.isNotEmpty) return d;
    }
    return _t.tmeetFailed;
  }

  // ------------------------------------------------------------ actions
  Future<void> _setSetting({bool? waitingRoom, bool? aiNotes}) async {
    final next = _nextHosted;
    final prevW = _waitingRoom, prevA = _aiNotes;
    setState(() {
      if (waitingRoom != null) _waitingRoom = waitingRoom;
      if (aiNotes != null) _aiNotes = aiNotes;
    });
    if (next == null) return; // kept for the next meeting I create
    try {
      final r = await _api.edit(next.id, {
        if (waitingRoom != null) 'waiting_room': waitingRoom,
        if (aiNotes != null) 'ai_notes': aiNotes,
      });
      if (!mounted) return;
      setState(() {
        _rows = [for (final m in _rows) m.id == next.id ? MeetingView(r) : m];
        _price = MeetingView(r).price ?? _price;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _waitingRoom = prevW;
        _aiNotes = prevA;
      });
      _say(_errLine(e));
    }
  }

  Future<void> _newMeeting() async {
    final made = await showAppSheet<Map<String, dynamic>>(
      context: context,
      isScrollControlled: true,
      showDragHandle: true,
      builder: (_) => _NewMeetingSheet(
        api: _api,
        waitingRoom: _waitingRoom,
        aiNotes: _aiNotes,
        now: _now,
      ),
    );
    if (made == null || !mounted) return;
    final m = MeetingView(made);
    setState(() => _rows = [m, ..._rows.where((x) => x.id != m.id)]);
    unawaited(_load());
  }

  Future<void> _joinCode() async {
    final r = await showAppSheet<Map<String, dynamic>>(
      context: context,
      isScrollControlled: true,
      showDragHandle: true,
      builder: (_) => _JoinCodeSheet(api: _api),
    );
    if (r == null || !mounted) return;
    final m = MeetingView(r);
    if (m.waiting) {
      await Navigator.of(context).push(
        MaterialPageRoute<void>(
          builder: (_) => MeetingWaitingScreen(api: _api, lobby: r),
        ),
      );
    } else {
      await _join(m);
    }
    if (mounted) unawaited(_load());
  }

  Future<void> _share(MeetingView m) async {
    await Share.share(_t.tmeetShareText(m.title, m.link, m.code));
  }

  Future<void> _join(MeetingView m) async {
    if (_busy) return;
    setState(() => _busy = true);
    try {
      final snap = await enterMeeting(context, _api, m.id);
      if (snap == null || !mounted) return;
      await Navigator.of(context).push(
        MaterialPageRoute<void>(
          builder: (_) => MeetingCallScreen(api: _api, snapshot: snap),
        ),
      );
    } catch (e) {
      if (mounted) _say(_errLine(e));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
    if (mounted) unawaited(_load());
  }

  void _openMinutes(MeetingView m) {
    Navigator.of(context).push(
      MaterialPageRoute<void>(
        builder: (_) => MeetingMinutesScreen(api: _api, meetingId: m.id),
      ),
    );
  }

  // ------------------------------------------------------------ build
  @override
  Widget build(BuildContext context) {
    final t = _t;
    return Scaffold(
      appBar: AppBar(title: Text(t.tmeetTitle)),
      body: RefreshIndicator(
        onRefresh: _load,
        child: ListView(
          key: const Key('tmeet-lobby'),
          padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.sm, Gap.lg, Gap.xl),
          children: [
            _topButtons(),
            const SizedBox(height: Gap.lg),
            ..._body(),
            const SizedBox(height: Gap.lg),
            _settings(),
            if (_max > 0) ...[
              const SizedBox(height: Gap.md),
              Text(
                t.tmeetCapLine(
                  _d('$_max'),
                  _d('${_maxMinutes > 0 ? _maxMinutes : 90}'),
                ),
                key: const Key('tmeet-cap'),
                style: Theme.of(context).textTheme.bodyMedium
                    ?.copyWith(color: DsTokens.of(context).muted),
              ),
            ],
          ],
        ),
      ),
    );
  }

  Widget _topButtons() {
    final t = _t;
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Expanded(
          child: DsButton(
            key: const Key('tmeet-new'),
            icon: Icons.video_call_rounded,
            label: t.tmeetNew,
            expand: true,
            onPressed: _newMeeting,
          ),
        ),
        const SizedBox(width: Gap.md),
        Expanded(
          child: DsButton.secondary(
            key: const Key('tmeet-join-code'),
            icon: Icons.keyboard_rounded,
            label: t.tmeetJoinCode,
            expand: true,
            onPressed: _joinCode,
          ),
        ),
      ],
    );
  }

  List<Widget> _body() {
    final t = _t;
    final tx = Theme.of(context).textTheme;
    if (_loading) {
      return [
        DsSkeleton.card(lines: 4),
        const SizedBox(height: Gap.md),
        DsSkeleton.card(lines: 2),
      ];
    }
    if (_failed) {
      return [
        DsOfflineStrip(
          key: const Key('tmeet-failed'),
          label: t.tmeetLoadFailed,
          retryLabel: t.retry,
          onRetry: _load,
        ),
      ];
    }
    final all = _sorted;
    final today = all.where(_isToday).toList();
    final later = all.where((m) => !_isToday(m)).toList();
    final done = _rows
        .where((m) => m.state == 'ended' && m.isHost)
        .take(3)
        .toList();
    if (all.isEmpty && done.isEmpty) {
      return [
        DsEmptyState(
          key: const Key('tmeet-empty'),
          icon: Icons.groups_rounded,
          title: t.tmeetEmpty,
          benefit: t.tmeetEmptyBody,
          actionLabel: t.tmeetNew,
          onAction: _newMeeting,
        ),
      ];
    }
    return [
      if (today.isNotEmpty) ...[
        Text(t.tmeetToday, style: tx.titleMedium),
        const SizedBox(height: Gap.sm),
        for (final m in today) ...[
          _featured(m),
          const SizedBox(height: Gap.md),
        ],
      ],
      if (later.isNotEmpty) ...[
        if (today.isEmpty) ...[
          Text(t.tmeetLater, style: tx.titleMedium),
          const SizedBox(height: Gap.sm),
        ],
        for (final m in later) ...[_row(m), const SizedBox(height: Gap.sm)],
      ],
      for (final m in done) ...[_doneRow(m), const SizedBox(height: Gap.sm)],
    ];
  }

  String _clock(DateTime d) =>
      _d(DateFormat.jm(Localizations.localeOf(context).languageCode).format(d));

  Widget _featured(MeetingView m) {
    final t = _t;
    final k = DsTokens.of(context);
    final a = AssistoTokens.of(context);
    final tx = Theme.of(context).textTheme;
    final badge = startsIn(m, _now());
    final at = m.scheduledAt ?? m.startedAt;
    final when = at == null
        ? ''
        : '${_clock(at)} – ${_clock(at.add(Duration(minutes: m.durationMin)))}';
    final meta = [
      if (when.isNotEmpty) when,
      if (m.isHost) t.tmeetHostYou,
    ].join(' · ');
    return DsCard(
      key: Key('tmeet-card-${m.id}'),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // the badge and the people count wrap at large text / narrow
          // cards (never cut, never overflow)
          Wrap(
            alignment: WrapAlignment.spaceBetween,
            spacing: Gap.sm,
            runSpacing: Gap.xs,
            children: [
              if (badge != null)
                _pill(
                  icon: badge.live ? Icons.circle : Icons.schedule_rounded,
                  label: badge.live
                      ? t.tmeetLiveNow
                      : t.tmeetInMin(_d('${badge.minutes}')),
                  bg: badge.live ? k.dangerBg : a.warningContainer,
                  fg: badge.live ? k.dangerInk : a.onWarningContainer,
                ),
              _pill(
                icon: Icons.groups_rounded,
                label: t.tmeetPeople(_d('${m.peopleCount}')),
                bg: k.cardAlt,
                fg: k.muted,
              ),
            ],
          ),
          const SizedBox(height: Gap.sm),
          Text(m.title, style: tx.titleLarge),
          if (meta.isNotEmpty)
            Text(meta, style: tx.bodyLarge?.copyWith(color: k.muted)),
          if (m.link.isNotEmpty) ...[
            const SizedBox(height: Gap.sm),
            Row(
              children: [
                Icon(Icons.link_rounded, size: 20, color: k.muted),
                const SizedBox(width: Gap.sm),
                Expanded(
                  child: Text(
                    m.link,
                    key: Key('tmeet-link-${m.id}'),
                    style: tx.bodyLarge?.copyWith(color: k.muted),
                  ),
                ),
              ],
            ),
          ],
          const SizedBox(height: Gap.md),
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Expanded(
                child: DsButton.secondary(
                  key: Key('tmeet-share-${m.id}'),
                  icon: Icons.share_rounded,
                  label: t.tmeetShareLink,
                  expand: true,
                  onPressed: () => _share(m),
                ),
              ),
              const SizedBox(width: Gap.md),
              Expanded(
                child: DsButton(
                  key: Key('tmeet-join-${m.id}'),
                  label: t.tmeetJoin, // mockup 05: "Join" for host and guests
                  expand: true,
                  busy: _busy,
                  onPressed: () => _join(m),
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _row(MeetingView m) {
    final t = _t;
    final k = DsTokens.of(context);
    final tx = Theme.of(context).textTheme;
    final at = m.scheduledAt;
    final day = at == null
        ? ''
        : _d(
            DateFormat.E(Localizations.localeOf(context).languageCode)
                .format(at),
          );
    return DsCard(
      key: Key('tmeet-row-${m.id}'),
      onTap: () => _join(m),
      child: Row(
        children: [
          Container(
            width: 48,
            height: 48,
            decoration: BoxDecoration(
              color: k.primarySoft,
              borderRadius: BorderRadius.circular(Radii.md),
            ),
            child: Icon(Icons.event_rounded, color: k.primary),
          ),
          const SizedBox(width: Gap.md),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  day.isEmpty ? m.title : '$day · ${m.title}',
                  style: tx.titleMedium,
                ),
                Text(
                  [
                    if (at != null) _clock(at),
                    t.tmeetPeople(_d('${m.peopleCount}')),
                  ].join(' · '),
                  style: tx.bodyMedium?.copyWith(color: k.muted),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _doneRow(MeetingView m) {
    final t = _t;
    final k = DsTokens.of(context);
    final tx = Theme.of(context).textTheme;
    return DsCard(
      key: Key('tmeet-done-${m.id}'),
      onTap: () => _openMinutes(m),
      child: Row(
        children: [
          Icon(Icons.summarize_rounded, color: k.primary),
          const SizedBox(width: Gap.md),
          Expanded(child: Text(m.title, style: tx.titleMedium)),
          Text(
            t.tmeetMinutesOpen,
            style: tx.labelLarge?.copyWith(color: k.primary),
          ),
        ],
      ),
    );
  }

  Widget _pill({
    required IconData icon,
    required String label,
    required Color bg,
    required Color fg,
  }) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: Gap.md, vertical: Gap.xs),
      decoration: BoxDecoration(
        color: bg,
        borderRadius: BorderRadius.circular(Radii.pill),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, size: 16, color: fg),
          const SizedBox(width: Gap.xs),
          Flexible(
            child: Text(
              label,
              style: Theme.of(context).textTheme.labelLarge
                  ?.copyWith(color: fg),
            ),
          ),
        ],
      ),
    );
  }

  Widget _settings() {
    final t = _t;
    final k = DsTokens.of(context);
    final tx = Theme.of(context).textTheme;
    final price = _price;
    Widget sw({
      required Key key,
      required String title,
      required List<String> subs,
      required bool value,
      required ValueChanged<bool> onChanged,
    }) {
      return MergeSemantics(
        child: Row(
          children: [
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(title, style: tx.titleMedium),
                  for (final s in subs)
                    Text(s, style: tx.bodyMedium?.copyWith(color: k.muted)),
                ],
              ),
            ),
            const SizedBox(width: Gap.md),
            Switch(key: key, value: value, onChanged: onChanged),
          ],
        ),
      );
    }

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(t.tmeetSettings, style: tx.titleMedium),
        if (_nextHosted == null)
          Text(
            t.tmeetSettingsNext,
            style: tx.bodyMedium?.copyWith(color: k.muted),
          ),
        const SizedBox(height: Gap.sm),
        DsCard(
          child: Column(
            children: [
              sw(
                key: const Key('tmeet-waiting-room'),
                title: t.tmeetWaitingRoom,
                subs: [t.tmeetWaitingRoomSub],
                value: _waitingRoom,
                onChanged: (v) => _setSetting(waitingRoom: v),
              ),
              Divider(height: Gap.xl, color: k.border),
              sw(
                key: const Key('tmeet-ai-notes'),
                title: t.tmeetAiNotes,
                subs: [
                  t.tmeetAiNotesSub,
                  // Profit Guard price shown BEFORE use (host only)
                  if (price != null)
                    t.tmeetAiNotesPrice(_d('${price.maxCredits}')),
                ],
                value: _aiNotes,
                onChanged: (v) => _setSetting(aiNotes: v),
              ),
            ],
          ),
        ),
      ],
    );
  }
}

/// Enter a meeting's call. With AI notes on, the notice is shown FIRST
/// (server 409 code=ai_notice) and the phone confirms it was seen. Returns
/// the snapshot, or null when the person said no.
Future<Map<String, dynamic>?> enterMeeting(
  BuildContext context,
  TeamMeetingApi api,
  int id,
) async {
  try {
    return await api.enter(id);
  } on ApiException catch (e) {
    final b = e.body;
    if (b?['code'] != 'ai_notice') rethrow;
    if (!context.mounted) return null;
    final t = AppLocalizations.of(context);
    final ok = await showAppSheet<bool>(
      context: context,
      showDragHandle: true,
      builder: (ctx) => SafeArea(
        top: false,
        child: Padding(
          padding: const EdgeInsets.fromLTRB(Gap.lg, 0, Gap.lg, Gap.lg),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              DsSheetHeader(t.tmeetAiNoticeTitle),
              Text(
                '${b?['notice'] ?? b?['detail'] ?? ''}',
                key: const Key('tmeet-ai-notice'),
                style: Theme.of(ctx).textTheme.bodyLarge,
              ),
              const SizedBox(height: Gap.lg),
              DsButton(
                key: const Key('tmeet-ai-notice-ok'),
                label: t.tmeetAiNoticeOk,
                expand: true,
                onPressed: () => Navigator.of(ctx).pop(true),
              ),
              const SizedBox(height: Gap.sm),
              DsButton.secondary(
                label: t.cancel,
                expand: true,
                onPressed: () => Navigator.of(ctx).pop(false),
              ),
            ],
          ),
        ),
      ),
    );
    if (ok != true) return null;
    return api.enter(id, aiNoticeSeen: true);
  }
}

class _NewMeetingSheet extends StatefulWidget {
  const _NewMeetingSheet({
    required this.api,
    required this.waitingRoom,
    required this.aiNotes,
    required this.now,
  });
  final TeamMeetingApi api;
  final bool waitingRoom;
  final bool aiNotes;
  final DateTime Function() now;

  @override
  State<_NewMeetingSheet> createState() => _NewMeetingSheetState();
}

class _NewMeetingSheetState extends State<_NewMeetingSheet> {
  final _title = TextEditingController();
  bool _video = true;
  DateTime? _at;
  bool _busy = false;
  String? _error;

  @override
  void dispose() {
    _title.dispose();
    super.dispose();
  }

  Future<void> _pick() async {
    final now = widget.now();
    final d = await showDatePicker(
      context: context,
      firstDate: DateTime(now.year, now.month, now.day),
      lastDate: now.add(const Duration(days: 365)),
      initialDate: _at ?? now,
    );
    if (d == null || !mounted) return;
    final tm = await showTimePicker(
      context: context,
      initialTime: TimeOfDay.fromDateTime(_at ?? now),
    );
    if (tm == null) return;
    setState(() => _at = DateTime(d.year, d.month, d.day, tm.hour, tm.minute));
  }

  Future<void> _create() async {
    final t = AppLocalizations.of(context);
    final title = _title.text.trim();
    if (title.isEmpty) {
      setState(() => _error = t.tmeetNameHint);
      return;
    }
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      final r = await widget.api.create(
        title: title,
        kind: _video ? 'video' : 'voice',
        scheduledAt: _at,
        waitingRoom: widget.waitingRoom,
        aiNotes: widget.aiNotes,
      );
      if (mounted) Navigator.of(context).pop(r);
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _busy = false;
        _error = e is ApiException && '${e.body?['detail'] ?? ''}'.isNotEmpty
            ? '${e.body?['detail']}'
            : t.tmeetFailed;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final at = _at;
    return SafeArea(
      top: false,
      child: Padding(
        padding: EdgeInsets.fromLTRB(
          Gap.lg,
          0,
          Gap.lg,
          Gap.lg + MediaQuery.viewInsetsOf(context).bottom,
        ),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            DsSheetHeader(t.tmeetNew),
            TextField(
              key: const Key('tmeet-new-title'),
              controller: _title,
              maxLength: 120,
              buildCounter: localCounter,
              textInputAction: TextInputAction.done,
              decoration: InputDecoration(labelText: t.tmeetNameHint),
            ),
            const SizedBox(height: Gap.sm),
            Wrap(
              spacing: Gap.sm,
              runSpacing: Gap.sm,
              children: [
                ChoiceChip(
                  label: Text(t.tmeetVideo),
                  selected: _video,
                  onSelected: (_) => setState(() => _video = true),
                ),
                ChoiceChip(
                  label: Text(t.tmeetVoice),
                  selected: !_video,
                  onSelected: (_) => setState(() => _video = false),
                ),
                ChoiceChip(
                  label: Text(t.tmeetNow),
                  selected: at == null,
                  onSelected: (_) => setState(() => _at = null),
                ),
                ChoiceChip(
                  key: const Key('tmeet-new-when'),
                  label: Text(
                    at == null
                        ? t.tmeetPickTime
                        : notifLocalizeDigits(
                            context,
                            DateFormat(
                              'd MMM, h:mm a',
                              Localizations.localeOf(context).languageCode,
                            ).format(at),
                          ),
                  ),
                  selected: at != null,
                  onSelected: (_) => _pick(),
                ),
              ],
            ),
            if (_error != null) ...[
              const SizedBox(height: Gap.sm),
              Text(
                _error!,
                style: Theme.of(context).textTheme.bodyMedium
                    ?.copyWith(color: DsTokens.of(context).dangerInk),
              ),
            ],
            const SizedBox(height: Gap.lg),
            DsButton(
              key: const Key('tmeet-new-create'),
              label: t.tmeetCreate,
              expand: true,
              busy: _busy,
              onPressed: _create,
            ),
          ],
        ),
      ),
    );
  }
}

class _JoinCodeSheet extends StatefulWidget {
  const _JoinCodeSheet({required this.api});
  final TeamMeetingApi api;

  @override
  State<_JoinCodeSheet> createState() => _JoinCodeSheetState();
}

class _JoinCodeSheetState extends State<_JoinCodeSheet> {
  final _code = TextEditingController();
  bool _busy = false;
  String? _error;

  @override
  void dispose() {
    _code.dispose();
    super.dispose();
  }

  Future<void> _go() async {
    final t = AppLocalizations.of(context);
    final raw = _code.text.trim();
    if (raw.isEmpty) return;
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      final r = await widget.api.joinCode(raw);
      if (mounted) Navigator.of(context).pop(r);
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _busy = false;
        _error = e is ApiException && '${e.body?['detail'] ?? ''}'.isNotEmpty
            ? '${e.body?['detail']}'
            : t.tmeetFailed;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    return SafeArea(
      top: false,
      child: Padding(
        padding: EdgeInsets.fromLTRB(
          Gap.lg,
          0,
          Gap.lg,
          Gap.lg + MediaQuery.viewInsetsOf(context).bottom,
        ),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            DsSheetHeader(t.tmeetJoinCode),
            TextField(
              key: const Key('tmeet-code'),
              controller: _code,
              textInputAction: TextInputAction.go,
              onSubmitted: (_) => _go(),
              decoration: InputDecoration(labelText: t.tmeetCodeHint),
            ),
            if (_error != null) ...[
              const SizedBox(height: Gap.sm),
              Text(
                _error!,
                key: const Key('tmeet-code-error'),
                style: Theme.of(context).textTheme.bodyMedium
                    ?.copyWith(color: DsTokens.of(context).dangerInk),
              ),
            ],
            const SizedBox(height: Gap.lg),
            DsButton(
              key: const Key('tmeet-code-go'),
              label: t.tmeetJoin,
              expand: true,
              busy: _busy,
              onPressed: _go,
            ),
          ],
        ),
      ),
    );
  }
}

/// Waiting room (the host has not let me in yet): polls the meeting and
/// opens the call as soon as I am admitted.
class MeetingWaitingScreen extends StatefulWidget {
  const MeetingWaitingScreen({
    super.key,
    required this.api,
    required this.lobby,
  });
  final TeamMeetingApi api;
  final Map<String, dynamic> lobby;

  @override
  State<MeetingWaitingScreen> createState() => _MeetingWaitingScreenState();
}

class _MeetingWaitingScreenState extends State<MeetingWaitingScreen> {
  Timer? _poll;
  late Map<String, dynamic> _lobby = widget.lobby;
  bool _gone = false;

  @override
  void initState() {
    super.initState();
    _poll = Timer.periodic(const Duration(seconds: 3), (_) => _check());
  }

  @override
  void dispose() {
    _poll?.cancel();
    super.dispose();
  }

  Future<void> _check() async {
    final id = MeetingView(_lobby).id;
    try {
      final r = await widget.api.get(id);
      if (!mounted || _gone) return;
      final m = MeetingView(r);
      if (m.waiting) {
        setState(() => _lobby = r);
        return;
      }
      if (m.live) {
        _gone = true;
        _poll?.cancel();
        final snap = await enterMeeting(context, widget.api, id);
        if (!mounted) return;
        if (snap == null) {
          Navigator.of(context).pop();
          return;
        }
        await Navigator.of(context).pushReplacement(
          MaterialPageRoute<void>(
            builder: (_) => MeetingCallScreen(api: widget.api, snapshot: snap),
          ),
        );
      }
    } catch (_) {
      // denied / removed (404) or offline: keep the honest waiting text;
      // the person can go back at any time
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final tx = Theme.of(context).textTheme;
    final m = MeetingView(_lobby);
    return Scaffold(
      appBar: AppBar(title: Text(m.title)),
      body: Center(
        child: Padding(
          padding: const EdgeInsets.all(Gap.xl),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const CircularProgressIndicator(),
              const SizedBox(height: Gap.lg),
              Text(
                t.tmeetWaitingTitle,
                key: const Key('tmeet-waiting'),
                textAlign: TextAlign.center,
                style: tx.titleMedium,
              ),
              if ('${_lobby['detail'] ?? ''}'.isNotEmpty)
                Text(
                  '${_lobby['detail']}',
                  textAlign: TextAlign.center,
                  style: tx.bodyMedium,
                ),
              if ('${_lobby['ai_notice'] ?? ''}'.isNotEmpty) ...[
                const SizedBox(height: Gap.md),
                Text(
                  '${_lobby['ai_notice']}',
                  textAlign: TextAlign.center,
                  style: tx.bodyMedium,
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }
}
