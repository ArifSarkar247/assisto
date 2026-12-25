import 'dart:async';

import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import 'package:provider/provider.dart';

import '../api.dart';
import '../ds/ds.dart';
import '../l10n/app_localizations.dart';
import '../payments/credits_out_sheet.dart' show CreditsOut, isOutOfCredits;
import '../state.dart';
import '../theme.dart';
import '../widgets/notif_models.dart' show notifLocalizeDigits;
import 'team_meeting_api.dart';

/// meet05 (mockup 05_meeting_minutes, owner yes 24 Dec): the meeting
/// summary — In short, Decisions, Tasks (who, by when, one-tap reminder),
/// open questions, the "Written by AI" line and Send to everyone.
///
/// Money rule (owner): the AI summary is priced through Profit Guard (>= 40 %
/// worst-case margin, server `minutes_price`) and the price is shown BEFORE
/// anything is charged: the host's button reads "Write summary · N credits"
/// with the balance under it, and when the balance is short the button
/// opens the credits sheet instead of calling the AI. A failed / cut
/// summary is never charged (server refunds; the page says so).
class MeetingMinutesScreen extends StatefulWidget {
  const MeetingMinutesScreen({
    super.key,
    required this.api,
    required this.meetingId,
    this.initial,
    this.meeting,
    this.onNeedCredits,
    this.onReminder,
  });

  final TeamMeetingApi api;
  final int meetingId;

  /// Gallery / tests: a ready GET minutes answer (skips the first load).
  final Map<String, dynamic>? initial;

  /// The meeting snapshot (title, date, length, people) when known.
  final Map<String, dynamic>? meeting;

  /// Tests: replaces the credits sheet.
  final Future<bool> Function(BuildContext context, int need)? onNeedCredits;

  /// Tests: replaces the reminder create (title, due) -> ok.
  final Future<bool> Function(String title, DateTime due)? onReminder;

  @override
  State<MeetingMinutesScreen> createState() => _MeetingMinutesScreenState();
}

class _MeetingMinutesScreenState extends State<MeetingMinutesScreen> {
  bool _loading = true;
  bool _failed = false;
  bool _writing = false;
  bool _sending = false;
  Map<String, dynamic> _data = const {};
  Map<String, dynamic>? _meeting;
  String? _line;
  final Set<int> _reminded = {};

  AppLocalizations get _t => AppLocalizations.of(context);
  String _d(String s) => notifLocalizeDigits(context, s);

  Map<String, dynamic>? get _minutes {
    final m = _data['minutes'];
    if (m is Map) return m.cast<String, dynamic>();
    // POST answers are the minutes row itself
    if (_data['short'] is String) return _data;
    return null;
  }

  bool get _isHost =>
      _data['is_host'] == true ||
      _meeting?['is_host'] == true ||
      _data['minutes_price'] != null;

  MinutesPrice? get _price =>
      MinutesPrice.of(_data['minutes_price']) ??
      MinutesPrice.of(_meeting?['minutes_price']);

  @override
  void initState() {
    super.initState();
    _meeting = widget.meeting;
    final init = widget.initial;
    if (init != null) {
      _data = init;
      _loading = false;
    } else {
      unawaited(_load());
    }
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _failed = false;
    });
    try {
      final r = await widget.api.minutes(widget.meetingId);
      Map<String, dynamic>? meet = _meeting;
      if (meet == null) {
        try {
          meet = await widget.api.get(widget.meetingId);
        } catch (_) {
          // best-effort: the meeting header (title / date / length) is
          // optional; the minutes themselves loaded and are shown
        }
      }
      if (!mounted) return;
      setState(() {
        _data = r;
        _meeting = meet;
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

  Future<void> _write() async {
    final p = _price;
    if (_writing) return;
    if (p != null && !p.affordable) {
      // never call the AI without the credits for the price shown
      final need = widget.onNeedCredits;
      final got = need != null
          ? await need(context, p.credits)
          : await CreditsOut.offer(
              context,
              screen: 'meeting_minutes',
              need: p.credits,
            );
      if (got && mounted) unawaited(_load());
      return;
    }
    setState(() {
      _writing = true;
      _line = null;
    });
    try {
      final r = await widget.api.writeMinutes(widget.meetingId);
      if (!mounted) return;
      if (r['ok'] == false || r['short'] is! String) {
        setState(() {
          _writing = false;
          _line = '${r['detail'] ?? _t.tmeetFailed}';
        });
        return;
      }
      final charged = (r['charged'] as num?)?.toInt() ?? 0;
      setState(() {
        _writing = false;
        _data = {..._data, 'minutes': r};
        _line = charged > 0 ? _t.tmeetCharged(_d('$charged')) : null;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() => _writing = false);
      if (isOutOfCredits(e) && p != null) {
        final need = widget.onNeedCredits;
        if (need != null) {
          await need(context, p.credits);
        } else {
          await CreditsOut.offer(
            context,
            screen: 'meeting_minutes',
            need: p.credits,
          );
        }
        return;
      }
      setState(
        () =>
            _line = e is ApiException && '${e.body?['detail'] ?? ''}'.isNotEmpty
            ? '${e.body?['detail']}'
            : _t.tmeetFailed,
      );
    }
  }

  Future<void> _send() async {
    final m = _minutes;
    if (m == null || _sending) return;
    setState(() => _sending = true);
    try {
      final r = await widget.api.sendMinutes(
        widget.meetingId,
        '${m['lang'] ?? 'bn'}',
      );
      if (!mounted) return;
      setState(() {
        _sending = false;
        _data = {
          ..._data,
          'minutes': {...m, ...r, 'sent': true},
        };
        _line = _t.tmeetSent;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _sending = false;
        _line = _t.tmeetFailed;
      });
    }
  }

  DateTime _dueOf(Map<String, dynamic> task) {
    final when = DateTime.tryParse('${task['when'] ?? ''}');
    final now = DateTime.now();
    if (when != null) {
      final at = DateTime(when.year, when.month, when.day, 9);
      if (at.isAfter(now)) return at;
    }
    final t = now.add(const Duration(days: 1));
    return DateTime(t.year, t.month, t.day, 9);
  }

  Future<void> _remind(int i, Map<String, dynamic> task) async {
    final title = '${task['what'] ?? ''}'.trim();
    if (title.isEmpty) return;
    final due = _dueOf(task);
    var ok = false;
    final hook = widget.onReminder;
    if (hook != null) {
      ok = await hook(title, due);
    } else {
      try {
        await context.read<AppState>().api.createItem('reminders', {
          'title': title,
          'due_at': due.toIso8601String(),
          'notes': '${_data['title'] ?? _meeting?['title'] ?? ''}',
        });
        ok = true;
      } catch (_) {
        ok = false;
      }
    }
    if (!mounted) return;
    setState(() {
      if (ok) _reminded.add(i);
    });
    ScaffoldMessenger.maybeOf(context)?.showSnackBar(
      SnackBar(content: Text(ok ? _t.tmeetReminderSet : _t.tmeetFailed)),
    );
  }

  // ------------------------------------------------------------ build
  @override
  Widget build(BuildContext context) {
    final t = _t;
    final m = _minutes;
    return Scaffold(
      appBar: AppBar(title: Text(t.tmeetMinutesTitle)),
      body: _loading
          ? ListView(
              padding: const EdgeInsets.all(Gap.lg),
              children: [DsSkeleton.card(lines: 3), DsSkeleton.card(lines: 4)],
            )
          : _failed
          ? Padding(
              padding: const EdgeInsets.all(Gap.lg),
              child: DsOfflineStrip(
                key: const Key('tmeet-min-failed'),
                label: t.tmeetLoadFailed,
                retryLabel: t.retry,
                onRetry: _load,
              ),
            )
          : ListView(
              key: const Key('tmeet-minutes'),
              padding: const EdgeInsets.fromLTRB(
                Gap.lg,
                Gap.sm,
                Gap.lg,
                Gap.xl,
              ),
              children: [
                _meta(),
                // the result line (credits used / sent / why it failed)
                // sits at the TOP, where it is seen without scrolling
                if (_line != null) ...[
                  const SizedBox(height: Gap.sm),
                  Semantics(
                    liveRegion: true,
                    child: Text(
                      _line!,
                      key: const Key('tmeet-min-line'),
                      style: Theme.of(context).textTheme.bodyMedium,
                    ),
                  ),
                ],
                const SizedBox(height: Gap.md),
                if (m == null) ..._none() else ..._body(m),
              ],
            ),
      bottomNavigationBar: _loading || _failed ? null : _bottom(m),
    );
  }

  Widget _meta() {
    final k = DsTokens.of(context);
    final meet = _meeting ?? const <String, dynamic>{};
    final title = '${_data['title'] ?? meet['title'] ?? ''}';
    final lang = Localizations.localeOf(context).languageCode;
    final start = DateTime.tryParse('${meet['started_at'] ?? ''}')?.toLocal();
    final end = DateTime.tryParse('${meet['ended_at'] ?? ''}')?.toLocal();
    final people = MeetingView(meet).peopleCount;
    final parts = <String>[
      if (title.isNotEmpty) title,
      if (start != null) _d(DateFormat('d MMM', lang).format(start)),
      if (start != null && end != null && end.isAfter(start))
        _t.tmeetMinutesLen(_d('${end.difference(start).inMinutes}')),
      if (people > 0) _t.tmeetPeople(_d('$people')),
    ];
    return Text(
      parts.join(' · '),
      key: const Key('tmeet-min-meta'),
      style: Theme.of(context).textTheme.bodyLarge?.copyWith(color: k.muted),
    );
  }

  List<Widget> _none() {
    final t = _t;
    final tx = Theme.of(context).textTheme;
    final p = _price;
    return [
      DsCard(
        child: Text(
          _isHost ? t.tmeetNoMinutesHost : t.tmeetNoMinutesGuest,
          key: const Key('tmeet-min-none'),
          style: tx.bodyLarge,
        ),
      ),
      if (_isHost && p != null) ...[
        const SizedBox(height: Gap.md),
        // the price BEFORE use (Profit Guard, >= 40 % worst-case margin)
        Text(
          t.tmeetPriceLine(_d('${p.credits}'), _d('${p.balance}')),
          key: const Key('tmeet-min-price'),
          style: tx.bodyMedium,
        ),
      ],
    ];
  }

  List<Widget> _body(Map<String, dynamic> m) {
    final t = _t;
    final k = DsTokens.of(context);
    final a = AssistoTokens.of(context);
    final tx = Theme.of(context).textTheme;
    List<String> strs(String key) => [
      for (final x in (m[key] is List ? m[key] as List : const []))
        if ('$x'.trim().isNotEmpty) '$x',
    ];
    final decisions = strs('decisions');
    final open = strs('open_questions');
    final tasks = [
      for (final x in (m['tasks'] is List ? m['tasks'] as List : const []))
        if (x is Map) x.cast<String, dynamic>(),
    ];
    final lang = Localizations.localeOf(context).languageCode;
    String whenOf(Map<String, dynamic> task) {
      final d = DateTime.tryParse('${task['when'] ?? ''}');
      if (d != null) return _d(DateFormat('d MMM', lang).format(d));
      return '${task['when_text'] ?? ''}';
    }

    return [
      DsCard(
        key: const Key('tmeet-min-short'),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(t.tmeetInShort, style: tx.titleMedium),
            const SizedBox(height: Gap.xs),
            Text('${m['short'] ?? ''}', style: tx.bodyLarge),
          ],
        ),
      ),
      if (decisions.isNotEmpty) ...[
        const SizedBox(height: Gap.lg),
        Text(t.tmeetDecisions, style: tx.titleMedium),
        const SizedBox(height: Gap.sm),
        DsCard(
          key: const Key('tmeet-min-decisions'),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              for (var i = 0; i < decisions.length; i++)
                Padding(
                  padding: const EdgeInsets.symmetric(vertical: Gap.xs),
                  child: Text(
                    '${_d('${i + 1}')}. ${decisions[i]}',
                    style: tx.bodyLarge,
                  ),
                ),
            ],
          ),
        ),
      ],
      if (tasks.isNotEmpty) ...[
        const SizedBox(height: Gap.lg),
        Text(t.tmeetTasks, style: tx.titleMedium),
        const SizedBox(height: Gap.sm),
        DsCard(
          key: const Key('tmeet-min-tasks'),
          child: Column(
            children: [
              for (var i = 0; i < tasks.length; i++) ...[
                if (i > 0) Divider(height: Gap.lg, color: k.border),
                Row(
                  children: [
                    DsAvatar(name: '${tasks[i]['who'] ?? '?'}', size: 40),
                    const SizedBox(width: Gap.md),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            '${tasks[i]['what'] ?? ''}',
                            style: tx.titleMedium,
                          ),
                          Text(
                            [
                              '${tasks[i]['who'] ?? ''}'.trim().isEmpty ||
                                      tasks[i]['who'] == null
                                  ? t.tmeetTaskNoOwner
                                  : '${tasks[i]['who']}',
                              if (whenOf(tasks[i]).isNotEmpty) whenOf(tasks[i]),
                            ].join(' · '),
                            style: tx.bodyMedium?.copyWith(color: k.muted),
                          ),
                        ],
                      ),
                    ),
                    IconButton(
                      key: Key('tmeet-min-remind-$i'),
                      tooltip: t.tmeetRemind,
                      icon: Icon(
                        _reminded.contains(i)
                            ? Icons.alarm_on_rounded
                            : Icons.alarm_add_rounded,
                        color: _reminded.contains(i) ? k.success : k.muted,
                      ),
                      onPressed: () => _remind(i, tasks[i]),
                    ),
                  ],
                ),
              ],
            ],
          ),
        ),
      ],
      if (open.isNotEmpty) ...[
        const SizedBox(height: Gap.lg),
        Text(t.tmeetOpenQ, style: tx.titleMedium),
        const SizedBox(height: Gap.sm),
        DsCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              for (final q in open)
                Padding(
                  padding: const EdgeInsets.symmetric(vertical: Gap.xs),
                  child: Text('• $q', style: tx.bodyLarge),
                ),
            ],
          ),
        ),
      ],
      const SizedBox(height: Gap.lg),
      Container(
        key: const Key('tmeet-min-ai'),
        padding: const EdgeInsets.all(Gap.lg),
        decoration: BoxDecoration(
          color: a.warningContainer,
          borderRadius: BorderRadius.circular(Radii.lg),
        ),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Icon(Icons.auto_awesome_rounded, color: a.onWarningContainer),
            const SizedBox(width: Gap.md),
            Expanded(
              child: Text(
                '${m['ai_badge'] ?? ''}'.isNotEmpty
                    ? '${m['ai_badge']}'
                    : t.tmeetAiBadge,
                style: tx.bodyLarge?.copyWith(color: a.onWarningContainer),
              ),
            ),
          ],
        ),
      ),
    ];
  }

  Widget? _bottom(Map<String, dynamic>? m) {
    final t = _t;
    final p = _price;
    Widget? button;
    if (m == null && _isHost) {
      button = DsButton(
        key: const Key('tmeet-min-write'),
        icon: p != null && !p.affordable
            ? Icons.bolt_rounded
            : Icons.auto_awesome_rounded,
        // the price is ON the button, before anything is charged
        label: p == null
            ? t.tmeetMinutesOpen
            : p.affordable
            ? t.tmeetWrite(_d('${p.credits}'))
            : t.tmeetNeedCredits,
        expand: true,
        busy: _writing,
        onPressed: _write,
      );
    } else if (m != null && _isHost && m['sent'] != true) {
      button = DsButton(
        key: const Key('tmeet-min-send'),
        icon: Icons.send_rounded,
        label: t.tmeetSendAll,
        expand: true,
        busy: _sending,
        onPressed: _send,
      );
    }
    if (button == null) return null;
    return SafeArea(
      top: false,
      child: Padding(
        padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.sm, Gap.lg, Gap.lg),
        child: button,
      ),
    );
  }
}
