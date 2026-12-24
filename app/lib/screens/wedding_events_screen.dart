import 'package:flutter/material.dart';
import 'package:intl/intl.dart' show DateFormat; // design-1-batch-c
import 'package:provider/provider.dart';
import '../ads/ad_placements.dart' show AdExit, AdExitPlacement;
import '../l10n/app_localizations.dart';
import '../state.dart';
import '../theme.dart';
import '../ds/ds.dart';
import '../widgets/skeleton.dart';
import '../widgets/wedding_engine.dart';
import 'package:assisto/widgets/app_sheet.dart';
import '../services/error_kind.dart' show honestFailText; // qa2
import '../widgets/local_digits.dart'; // lifebar
import '../widgets/local_counter.dart'; // p3life
import '../widgets/money_circle_pick.dart' show CirclePickButton; // p3life
import 'life/life_common.dart' show shareLifeLink; // p3life
import 'life/life_wedding.dart'; // p3life
import '../widgets/num_input.dart'; // savesweep
import 'life/life_logic.dart' show earliestPickDate; // small-features

/// WEDDING & EVENTS — ADVANCED (#189, SPEC v2.1 §20).
///
/// A thin, honest event planner, all computed on-device and mirrored VERBATIM
/// from backend/core/logic/wedding_events.py:
///   • Guest list        — RSVP tally (yes/no/maybe/invited) + confirmed vs
///     expected head count (honest: 'maybe' is NOT counted as confirmed).
///   • Budget tracker     — per-category estimated vs actual (INTEGER POISHA),
///     totals, variance, and an HONEST over-budget warning. Holds no money.
///   • Task / vendor list — due dates with HONEST overdue (device clock; a done
///     or undated task is never overdue).
///   • Countdown          — whole days to the event date.
///
/// Honest states: welcome (first use) · loading · error. ZERO Bangla literals —
/// every string is an AppLocalizations getter; ৳ is a currency glyph only.
///
/// Persistence (generic api helpers, NO api.dart edit):
///   listItems('wedding/event')  → [{id, title, event_date}]  (single row)
///   listItems('wedding/guests') → [{id, name, rsvp, plus_ones}]
///   listItems('wedding/budget') → [{id, category, estimated, actual}]
///   listItems('wedding/tasks')  → [{id, title, vendor, due_date, done}]
/// create/update/deleteItem on the same paths; each row round-trips as
/// {id, ...data} through one flexible per-user JSON collection.
class WeddingEventsScreen extends StatefulWidget {
  const WeddingEventsScreen({super.key});
  @override
  State<WeddingEventsScreen> createState() => _WeddingEventsScreenState();
}

const String _eventPath = 'wedding/event';
const String _guestPath = 'wedding/guests';
const String _budgetPath = 'wedding/budget';
const String _taskPath = 'wedding/tasks';

class _WeddingEventsScreenState extends State<WeddingEventsScreen> {

  @override
  void dispose() {
    // OWNER ADS FINAL: leaving after a finished task -> exit placement
    AdExit.maybeShow(AdExitPlacement.planAfterSave);
    super.dispose();
  }
  List<Map<String, dynamic>> _event = [];
  List<Map<String, dynamic>> _guests = [];
  List<Map<String, dynamic>> _budget = [];
  List<Map<String, dynamic>> _tasks = [];
  bool _loading = true, _error = false;
  Object? _failCause; // qa2: why it failed (5xx = our server, not the internet)

  @override
  void initState() {
    super.initState();
    _load();
  }

  bool _loaded = false; // e2e-42-44: a refresh keeps the screen + its tab

  Future<void> _load() async {
    // e2e-42-44: only the FIRST load shows the skeleton. A refresh after a
    // save used to swap the whole screen for the skeleton, which rebuilt the
    // tabs and threw the host back to Overview after every guest / budget /
    // task save; a failed refresh keeps what is on screen and says so.
    setState(() {
      _loading = !_loaded;
      _error = false;
    });
    final api = context.read<AppState>().api;
    try {
      final res = await Future.wait([
        api.listItems(_eventPath),
        api.listItems(_guestPath),
        api.listItems(_budgetPath),
        api.listItems(_taskPath),
      ]);
      _event = res[0];
      _guests = res[1];
      _budget = res[2];
      _tasks = res[3];
      _loaded = true;
    } catch (e) {
      _failCause = e;
      if (_loaded) {
        if (mounted) {
          final tr = AppLocalizations.of(context);
          _toast(context, honestFailText(tr, e, otherwise: tr.weddingLoadError));
        }
      } else {
        _error = true;
      }
    }
    if (mounted) setState(() => _loading = false);
  }

  Map<String, dynamic>? get _eventRow => _event.isEmpty ? null : _event.first;

  bool get _empty =>
      _event.isEmpty &&
      _guests.isEmpty &&
      _budget.isEmpty &&
      _tasks.isEmpty;

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final scheme = Theme.of(context).colorScheme;
    if (_loading) {
      return Scaffold(
        appBar: AppBar(title: Text(tr.weddingTitle)),
        body: const SkeletonList(),
      );
    }
    if (_error) {
      return Scaffold(
        appBar: AppBar(title: Text(tr.weddingTitle)),
        body: ListView(shrinkWrap: true, padding: const EdgeInsets.all(Gap.lg), children: [DsEmptyState(icon: Icons.cloud_off_rounded, danger: true, title: tr.loadFailed, benefit: honestFailText(tr, _failCause, otherwise: tr.weddingLoadError), actionLabel: tr.retry, onAction: _load)]),
      );
    }
    if (_empty) {
      return Scaffold(
        appBar: AppBar(title: Text(tr.weddingTitle)),
        body: ListView(shrinkWrap: true, padding: const EdgeInsets.all(Gap.lg), children: [DsEmptyState(icon: Icons.celebration_rounded, title: tr.weddingWelcomeTitle, benefit: tr.weddingWelcomeBody, actionLabel: tr.weddingSetEvent, onAction: _editEvent)]),
      );
    }
    final ev = _eventRow;
    return DefaultTabController(
      length: 7,
      child: Scaffold(
        appBar: AppBar(
          title: Text(tr.weddingTitle),
          actions: [
            // p3life: Bangla invitation card designs -> image share
            IconButton(
              key: const ValueKey('wed-card'),
              icon: const Icon(Icons.mail_rounded),
              tooltip: tr.p3lCardTitle,
              onPressed: () => Navigator.of(context).push(MaterialPageRoute(
                  builder: (_) => InvitationCardScreen(event: ev))),
            ),
            // p3life: read-only link for family (My Circle / any app)
            if (ev != null && ev['id'] is int)
              IconButton(
                key: const ValueKey('wed-share'),
                icon: const Icon(Icons.share_rounded),
                tooltip: tr.p3lShareFamily,
                onPressed: () => shareLifeLink(context,
                    kind: 'event', id: ev['id'] as int,
                    title: '${ev['title'] ?? ''}'),
              ),
            IconButton(
              icon: const Icon(Icons.edit_calendar_rounded),
              tooltip: tr.weddingSetEvent,
              onPressed: _editEvent,
            ),
          ],
          bottom: TabBar(isScrollable: true, tabs: [
            Tab(text: tr.weddingTabOverview),
            Tab(text: tr.weddingTabGuests),
            Tab(text: tr.p3lTabSchedule),
            Tab(text: tr.weddingTabBudget),
            Tab(text: tr.p3lTabVendors),
            Tab(text: tr.p3lTabGifts),
            Tab(text: tr.weddingTabTasks),
          ]),
        ),
        body: TabBarView(children: [
          _OverviewTab(event: _eventRow, guests: _guests, budget: _budget,
              tasks: _tasks, onEditEvent: _editEvent),
          _GuestsTab(guests: _guests, onChanged: _load,
              eventTitle: '${ev?['title'] ?? ''}'),
          const WeddingScheduleTab(), // p3life
          _BudgetTab(rows: _budget, onChanged: _load),
          const WeddingVendorsTab(), // p3life
          const WeddingGiftsTab(), // p3life
          _TasksTab(tasks: _tasks, onChanged: _load),
        ]),
      ),
    );
  }

  Future<void> _editEvent() async {
    final changed = await showAppSheet<bool>(
      context: context,
      isScrollControlled: true,
      builder: (_) => SingleChildScrollView(child: _EventEditor(existing: _eventRow)), // p3life: 200% font
    );
    if (changed == true) await _load();
  }
}

// ======================= shared helpers =======================
void _toast(BuildContext context, String m) =>
    ScaffoldMessenger.of(context)
      ..clearSnackBars()
      ..showSnackBar(SnackBar(content: Text(m)));

Future<bool> _confirmDelete(
    BuildContext context, String path, dynamic id, String body) async {
  final tr = AppLocalizations.of(context);
  final scheme = Theme.of(context).colorScheme;
  final api = context.read<AppState>().api;
  final ok = await showDialog<bool>(
    context: context,
    builder: (ctx) => AlertDialog(
      scrollable: true, // insets: 200% text / keyboard
      title: Text(tr.weddingDeleteTitle),
      content: Text(body),
      actions: [
        TextButton(
            onPressed: () => Navigator.pop(ctx, false), child: Text(tr.cancel)),
        FilledButton(
          style: FilledButton.styleFrom(
              backgroundColor: scheme.error, foregroundColor: scheme.onError),
          onPressed: () => Navigator.pop(ctx, true),
          child: Text(tr.delete),
        ),
      ],
    ),
  );
  if (ok != true) return false;
  if (id is int) await api.deleteItem(path, id);
  return true;
}

// ======================= EVENT editor =======================
class _EventEditor extends StatefulWidget {
  final Map<String, dynamic>? existing;
  const _EventEditor({this.existing});
  @override
  State<_EventEditor> createState() => _EventEditorState();
}

class _EventEditorState extends State<_EventEditor> {
  late final TextEditingController _title;
  late final TextEditingController _venue; // p3life
  DateTime? _date;
  bool _saving = false;

  @override
  void initState() {
    super.initState();
    final e = widget.existing;
    _title = TextEditingController(text: (e?['title'] ?? '').toString());
    _venue = TextEditingController(text: (e?['venue'] ?? '').toString());
    _date = WeddingEngine.parseDate(e?['event_date']);
  }

  @override
  void dispose() {
    _title.dispose();
    _venue.dispose();
    super.dispose();
  }

  Future<void> _pickDate() async {
    final now = DateTime.now();
    final d = await showDatePicker(
      context: context,
      initialDate: _date ?? now,
      // small-features: an item dated before last year (an old overdue
      // task) broke the picker's initialDate >= firstDate rule
      firstDate: earliestPickDate(_date, now),
      lastDate: DateTime(now.year + 5),
    );
    if (d != null) setState(() => _date = d);
  }

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    return Padding(
      padding: EdgeInsets.only(
          left: Gap.lg,
          right: Gap.lg,
          top: Gap.lg,
          bottom: MediaQuery.of(context).viewInsets.bottom + Gap.lg),
      child: Column(mainAxisSize: MainAxisSize.min, children: [
        Text(tr.weddingSetEvent,
            style: Theme.of(context).textTheme.titleLarge),
        const SizedBox(height: Gap.lg),
        TextField(
          controller: _title,
          decoration: InputDecoration(labelText: tr.weddingEventNameLabel),
        ),
        const SizedBox(height: Gap.md),
        // p3life: venue (shown on the family link, RSVP page and card)
        TextField(
          key: const ValueKey('wed-venue'),
          controller: _venue,
          maxLength: 100,
          buildCounter: localCounter,
          decoration: InputDecoration(labelText: tr.p3lVenueLabel),
        ),
        ListTile(
          contentPadding: EdgeInsets.zero,
          leading: const Icon(Icons.event_rounded),
          title: Text(_date == null
              ? tr.weddingNoDate
              : ld(context, WeddingEngine.isoDate(_date!))),
          trailing: _date == null
              ? null
              : IconButton(
                  tooltip: MaterialLocalizations.of(context).clearButtonTooltip,
                  icon: const Icon(Icons.clear_rounded),
                  onPressed: () => setState(() => _date = null)),
          onTap: _pickDate,
        ),
        const SizedBox(height: Gap.lg),
        SizedBox(
          width: double.infinity,
          child: FilledButton(
            onPressed: _saving ? null : _save,
            child: Text(tr.save),
          ),
        ),
      ]),
    );
  }

  Future<void> _save() async {
    final tr = AppLocalizations.of(context);
    final api = context.read<AppState>().api;
    setState(() => _saving = true);
    final body = {
      'title': _title.text.trim(),
      'event_date': _date == null ? null : WeddingEngine.isoDate(_date!),
      'venue': _venue.text.trim(), // p3life
    };
    try {
      final id = widget.existing?['id'];
      if (id is int) {
        await api.updateItem(_eventPath, id, body);
      } else {
        await api.createItem(_eventPath, body);
      }
      AdExit.taskDone(AdExitPlacement.planAfterSave);
      if (mounted) Navigator.pop(context, true);
    } catch (_) {
      if (mounted) {
        setState(() => _saving = false);
        _toast(context, tr.saveFailed);
      }
    }
  }
}

// ======================= OVERVIEW =======================
class _OverviewTab extends StatelessWidget {
  final Map<String, dynamic>? event;
  final List<Map<String, dynamic>> guests;
  final List<Map<String, dynamic>> budget;
  final List<Map<String, dynamic>> tasks;
  final Future<void> Function() onEditEvent;
  const _OverviewTab(
      {required this.event,
      required this.guests,
      required this.budget,
      required this.tasks,
      required this.onEditEvent});

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final scheme = Theme.of(context).colorScheme;
    final cd = WeddingEngine.countdown(event?['event_date'], DateTime.now());
    final gs = WeddingEngine.guestSummary(guests);
    final bs = WeddingEngine.budgetSummary(budget);
    final tb = WeddingEngine.taskBoard(tasks, DateTime.now());
    final eventName = (event?['title'] ?? '').toString();
    return ListView(
      padding: withNavBarInset(context, const EdgeInsets.fromLTRB(Gap.md, Gap.md, Gap.md, Gap.xxl)),
      children: [
        // countdown hero
        DsHeroCard(padding: const EdgeInsets.all(Gap.xl), child: Column(children: [
              Text(
                  eventName.isEmpty ? tr.weddingYourEvent : eventName,
                  textAlign: TextAlign.center,
                  maxLines: 2,
                  overflow: TextOverflow.ellipsis,
                  style: AType.bodyMedium.copyWith(
                      color: scheme.ds.primaryInk,
                      fontWeight: FontWeight.w700)),
              const SizedBox(height: Gap.sm),
              Text(ld(context, _countdownBig(tr, cd)),
                  style: AFonts.figures(Theme.of(context).textTheme.displaySmall?.copyWith(
                      color: scheme.ds.primaryInk,
                      fontWeight: FontWeight.w800))),
              const SizedBox(height: Gap.xs),
              Text(ld(context, _countdownSub(tr, cd)),
                  textAlign: TextAlign.center,
                  style: AType.bodyMedium.copyWith(color: scheme.ds.primaryInk)),
              // design-1-batch-c: the date and the place on the hero (before
              // they were only inside the edit form)
              if (_whenWhere(context).isNotEmpty) ...[
                const SizedBox(height: Gap.sm),
                Row(mainAxisSize: MainAxisSize.min, children: [
                  Icon(Icons.event_rounded, size: 16, color: scheme.ds.primaryInk),
                  const SizedBox(width: Gap.xs),
                  Flexible(
                    child: Text(_whenWhere(context),
                        textAlign: TextAlign.center,
                        style: AType.bodyMedium.copyWith(
                            color: scheme.ds.primaryInk, fontWeight: FontWeight.w600)),
                  ),
                ]),
              ],
            ])),
        const SizedBox(height: Gap.md),
        Row(children: [
          Expanded(
            child: _StatCard(
              icon: Icons.groups_2_rounded,
              label: tr.weddingConfirmedGuests,
              value: gs.confirmedHeads.toString(),
              hint: tr.weddingExpectedGuests(gs.expectedHeads),
            ),
          ),
          const SizedBox(width: Gap.md),
          Expanded(
            child: _StatCard(
              icon: Icons.task_alt_rounded,
              label: tr.weddingOpenTasks,
              value: tb.all.where((t) => t.state != 'done').length.toString(),
              hint: tb.overdueCount > 0
                  ? tr.weddingOverdueTasks(tb.overdueCount)
                  : tr.weddingNoOverdue,
              tint: tb.overdueCount > 0 ? scheme.error : null,
            ),
          ),
        ]),
        if (!gs.empty) ...[
          const SizedBox(height: Gap.md),
          _rsvpCard(context, gs),
        ],
        if (tb.all.any((t) => t.state != 'done')) ...[
          const SizedBox(height: Gap.md),
          _nextTasksCard(context, tb),
        ],
        const SizedBox(height: Gap.md),
        // budget snapshot
        DsCard(padding: const EdgeInsets.all(Gap.lg), child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(tr.weddingBudgetSnapshot,
                    style: AType.bodyMedium.copyWith(fontWeight: FontWeight.w700)),
                const SizedBox(height: Gap.sm),
                // design-1-batch-c: spent vs planned as a bar; whole taka
                // without ".00"
                if (bs.totalEstimated > 0) ...[
                  ClipRRect(
                    borderRadius: BorderRadius.circular(DsRadius.chip),
                    child: LinearProgressIndicator(
                      value: (bs.totalActual / bs.totalEstimated).clamp(0, 1).toDouble(),
                      minHeight: 8,
                      backgroundColor: scheme.ds.border,
                      color: bs.overBudget ? scheme.ds.danger : Brand.success,
                    ),
                  ),
                  const SizedBox(height: Gap.sm),
                ],
                _kv(context, tr.weddingEstimated,
                    _money(bs.totalEstimated)),
                _kv(context, tr.weddingActual,
                    _money(bs.totalActual)),
                const Divider(),
                if (bs.overBudget)
                  _overBanner(context,
                      tr.weddingOverBy(_money(bs.overAmount)))
                else
                  _kv(context, tr.weddingRemaining,
                      _money(-bs.totalVariance),
                      good: true),
                const SizedBox(height: Gap.sm),
                Text(tr.weddingNoMoneyNote,
                    style: AType.bodySmall.copyWith(color: scheme.onSurfaceVariant)),
              ],
            )),
      ],
    );
  }

  static String _money(int poisha) =>
      WeddingEngine.fmtPoisha(poisha).replaceFirst(RegExp(r'\.00$'), '');

  String _whenWhere(BuildContext context) {
    final d = WeddingEngine.parseDate(event?['event_date']);
    final venue = '${event?['venue'] ?? ''}'.trim();
    final lang = Localizations.localeOf(context).languageCode;
    return [
      if (d != null) DateFormat('d MMM yyyy', lang).format(d),
      if (venue.isNotEmpty) venue,
    ].join(' · ');
  }

  /// design-1-batch-c: who answered what, as one bar + counts (before: only
  /// the confirmed head count).
  Widget _rsvpCard(BuildContext context, GuestSummary gs) {
    final tr = AppLocalizations.of(context);
    final ds = Theme.of(context).colorScheme.ds;
    final parts = <(String, int, Color)>[
      (tr.weddingRsvpYes, gs.counts['yes'] ?? 0, Brand.success),
      (tr.weddingRsvpMaybe, gs.counts['maybe'] ?? 0, Brand.warning),
      (tr.weddingRsvpInvited, gs.counts['invited'] ?? 0, ds.muted),
      (tr.weddingRsvpNo, gs.counts['no'] ?? 0, ds.danger),
    ];
    return DsCard(padding: const EdgeInsets.all(Gap.lg), child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      Text(tr.dbcWedGuestAnswers(ld(context, '${gs.total}')),
          style: AType.bodyMedium.copyWith(fontWeight: FontWeight.w700)),
      const SizedBox(height: Gap.sm),
      ClipRRect(
        borderRadius: BorderRadius.circular(DsRadius.chip),
        child: SizedBox(
          height: 10,
          child: Row(children: [
            for (final (_, n, c) in parts)
              if (n > 0) Expanded(flex: n, child: ColoredBox(color: c)),
          ]),
        ),
      ),
      const SizedBox(height: Gap.sm),
      Wrap(spacing: Gap.md, runSpacing: Gap.xs, children: [
        for (final (label, n, c) in parts)
          Row(mainAxisSize: MainAxisSize.min, children: [
            Container(width: 10, height: 10, decoration: BoxDecoration(color: c, shape: BoxShape.circle)),
            const SizedBox(width: Gap.xs),
            Text('$label ${ld(context, '$n')}', style: AType.bodySmall.copyWith(color: ds.text)),
          ]),
      ]),
    ]));
  }

  /// design-1-batch-c: the next three open jobs with their dates, overdue in
  /// red (before: only a count, the jobs were two tabs away).
  Widget _nextTasksCard(BuildContext context, TaskBoard tb) {
    final tr = AppLocalizations.of(context);
    final ds = Theme.of(context).colorScheme.ds;
    final open = tb.all.where((t) => t.state != 'done').take(3).toList();
    return DsCard(padding: const EdgeInsets.all(Gap.lg), child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      Text(tr.dbcWedNextJobs, style: AType.bodyMedium.copyWith(fontWeight: FontWeight.w700)),
      const SizedBox(height: Gap.xs),
      for (final t in open)
        Padding(
          padding: const EdgeInsets.symmetric(vertical: Gap.xs),
          child: Row(children: [
            Icon(t.state == 'overdue' ? Icons.error_outline_rounded : Icons.radio_button_unchecked_rounded,
                size: 18, color: t.state == 'overdue' ? ds.dangerInk : ds.muted),
            const SizedBox(width: Gap.sm),
            Expanded(
              child: Text(t.title,
                  maxLines: 2, overflow: TextOverflow.ellipsis,
                  style: AType.bodyMedium.copyWith(color: ds.text)),
            ),
            const SizedBox(width: Gap.sm),
            Text(ld(context, _dueText(tr, t)),
                style: AType.bodySmall.copyWith(
                    color: t.state == 'overdue' ? ds.dangerInk : ds.muted,
                    fontWeight: FontWeight.w700)),
          ]),
        ),
    ]));
  }

  String _dueText(AppLocalizations tr, TaskStatus t) {
    switch (t.state) {
      case 'overdue':
        return tr.weddingOverdueDays((t.days ?? 0).abs());
      case 'due_today':
        return tr.weddingDueToday;
      case 'upcoming':
        return tr.weddingDueInDays(t.days ?? 0);
      default:
        return tr.weddingNoDue;
    }
  }

  Widget _kv(BuildContext context, String k, String v, {bool good = false}) {
    final scheme = Theme.of(context).colorScheme;
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: Gap.xxs),
      child: Row(mainAxisAlignment: MainAxisAlignment.spaceBetween, children: [
        Flexible(child: Text(k, style: AType.bodyMedium.copyWith(color: scheme.onSurfaceVariant))),
        const SizedBox(width: Gap.sm),
        Flexible(
          child: Text(ld(context, v),
              textAlign: TextAlign.end,
              style: AType.bodyMedium.copyWith(
                  fontWeight: FontWeight.w700,
                  color: good ? scheme.primary : null)),
        ),
      ]),
    );
  }

  Widget _overBanner(BuildContext context, String msg) {
    final scheme = Theme.of(context).colorScheme;
    return Container(
      padding: const EdgeInsets.all(Gap.sm),
      decoration: BoxDecoration(
        color: scheme.errorContainer,
        borderRadius: BorderRadius.circular(Radii.sm),
      ),
      child: Row(children: [
        Icon(Icons.warning_amber_rounded,
            size: 18, color: scheme.onErrorContainer),
        const SizedBox(width: Gap.sm),
        Expanded(
          child: Text(ld(context, msg),
              style: AType.bodyMedium.copyWith(
                  color: scheme.onErrorContainer, fontWeight: FontWeight.w600)),
        ),
      ]),
    );
  }

  String _countdownBig(AppLocalizations tr, Countdown cd) {
    switch (cd.state) {
      case 'future':
        return cd.days.toString();
      case 'today':
        return tr.weddingToday;
      case 'past':
        return tr.weddingDone;
      default:
        return '—';
    }
  }

  String _countdownSub(AppLocalizations tr, Countdown cd) {
    switch (cd.state) {
      case 'future':
        return tr.weddingDaysToGo(cd.days!);
      case 'today':
        return tr.weddingBigDay;
      case 'past':
        return tr.weddingDaysAgo(cd.daysAgo!);
      default:
        return tr.weddingSetDatePrompt;
    }
  }
}

class _StatCard extends StatelessWidget {
  final IconData icon;
  final String label;
  final String value;
  final String hint;
  final Color? tint;
  const _StatCard(
      {required this.icon,
      required this.label,
      required this.value,
      required this.hint,
      this.tint});

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return DsCard(padding: const EdgeInsets.all(Gap.md), child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Icon(icon, color: tint ?? scheme.primary),
          const SizedBox(height: Gap.sm),
          Text(ld(context, value),
              style: Theme.of(context)
                  .textTheme
                  .headlineSmall
                  ?.copyWith(fontWeight: FontWeight.w800)),
          Text(label,
              maxLines: 2, // lifebar: 200% font
              overflow: TextOverflow.ellipsis,
              style: AType.bodyMedium.copyWith(color: scheme.onSurfaceVariant)),
          const SizedBox(height: Gap.xxs),
          Text(ld(context, hint),
              maxLines: 2,
              overflow: TextOverflow.ellipsis,
              style: AType.bodySmall.copyWith(color: tint ?? scheme.onSurfaceVariant)),
        ]));
  }
}

// ======================= GUESTS =======================
class _GuestsTab extends StatelessWidget {
  final List<Map<String, dynamic>> guests;
  final Future<void> Function() onChanged;
  final String eventTitle; // p3life: for the RSVP message
  const _GuestsTab({required this.guests, required this.onChanged, this.eventTitle = ''});

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final s = WeddingEngine.guestSummary(guests);
    return Scaffold(
      floatingActionButton: FloatingActionButton.extended(
        onPressed: () => _edit(context, null),
        icon: const Icon(Icons.person_add_alt_1_rounded),
        label: Text(tr.weddingAddGuest),
      ),
      body: guests.isEmpty
          ? ListView(shrinkWrap: true, padding: const EdgeInsets.all(Gap.lg), children: [DsEmptyState(icon: Icons.groups_2_rounded, title: tr.weddingGuestsEmptyTitle, benefit: tr.weddingGuestsEmptyBody, actionLabel: tr.weddingAddGuest, onAction: () => _edit(context, null))])
          : RefreshIndicator(
              onRefresh: onChanged,
              child: ListView(
                padding: withNavBarInset(context, const EdgeInsets.fromLTRB(Gap.md, Gap.md, Gap.md, 96)),
                children: [
                  DsCard(padding: const EdgeInsets.all(Gap.md), child: Wrap(
                        spacing: Gap.sm,
                        runSpacing: Gap.sm,
                        children: [
                          _chip(context, tr.weddingRsvpYes, s.counts['yes']!),
                          _chip(context, tr.weddingRsvpMaybe, s.counts['maybe']!),
                          _chip(context, tr.weddingRsvpNo, s.counts['no']!),
                          _chip(context, tr.weddingRsvpInvited,
                              s.counts['invited']!),
                        ],
                      )),
                  const SizedBox(height: Gap.sm),
                  for (final g in guests)
                    Padding(padding: const EdgeInsets.only(bottom: Gap.sm), child: DsCard(padding: EdgeInsets.zero, child: ListTile(
                        title: Text(
                            (g['name'] ?? '').toString().isEmpty
                                ? tr.weddingUnnamed
                                : g['name'].toString(),
                            maxLines: 1, overflow: TextOverflow.ellipsis),
                        subtitle: Text(ld(context, _guestSub(tr, g))),
                        trailing: Row(mainAxisSize: MainAxisSize.min, children: [
                          // p3life: the guest answers by themselves (no app)
                          if (g['id'] is int)
                            IconButton(
                              key: ValueKey('wed-rsvp-${g['id']}'),
                              tooltip: tr.p3lRsvpSend,
                              icon: const Icon(Icons.send_rounded),
                              onPressed: () => shareLifeLink(context,
                                  kind: 'guest', id: g['id'] as int,
                                  title: eventTitle,
                                  guestName: '${g['name'] ?? ''}',
                                  guestPhone: '${g['phone'] ?? ''}'),
                            ),
                          IconButton(
                            tooltip: MaterialLocalizations.of(context).deleteButtonTooltip,
                            icon: const Icon(Icons.delete_outline_rounded),
                            onPressed: () async {
                              if (await _confirmDelete(context, _guestPath,
                                  g['id'], tr.weddingDeleteGuestBody)) {
                                await onChanged();
                              }
                            },
                          ),
                        ]),
                        onTap: () => _edit(context, g),
                      ))),
                ],
              ),
            ),
    );
  }

  String _guestSub(AppLocalizations tr, Map<String, dynamic> g) {
    final rsvp = (g['rsvp'] ?? 'invited').toString();
    final plus = int.tryParse('${g['plus_ones'] ?? 0}') ?? 0;
    var rsvpText = _rsvpLabel(tr, rsvp);
    // p3life: say when the guest answered by themselves via the link
    if (g['rsvp_via'] == 'link') rsvpText = '$rsvpText (${tr.p3lRsvpByGuest})';
    return plus > 0 ? '$rsvpText · ${tr.weddingPlusOnes(plus)}' : rsvpText;
  }

  Widget _chip(BuildContext context, String label, int n) {
    return Chip(label: Text(ld(context, '$label  $n')));
  }

  Future<void> _edit(BuildContext context, Map<String, dynamic>? existing) async {
    final changed = await showAppSheet<bool>(
      context: context,
      isScrollControlled: true,
      builder: (_) => SingleChildScrollView(child: _GuestEditor(existing: existing, guests: guests)), // p3life: 200% font
    );
    if (changed == true) await onChanged();
  }
}

String _rsvpLabel(AppLocalizations tr, String r) {
  switch (r) {
    case 'yes':
      return tr.weddingRsvpYes;
    case 'no':
      return tr.weddingRsvpNo;
    case 'maybe':
      return tr.weddingRsvpMaybe;
    default:
      return tr.weddingRsvpInvited;
  }
}

class _GuestEditor extends StatefulWidget {
  final Map<String, dynamic>? existing;
  final List<Map<String, dynamic>> guests;
  const _GuestEditor({this.existing, required this.guests});
  @override
  State<_GuestEditor> createState() => _GuestEditorState();
}

class _GuestEditorState extends State<_GuestEditor> {
  late final TextEditingController _name;
  late final TextEditingController _plus;
  late final TextEditingController _phone; // p3life
  String _rsvp = 'invited';
  bool _saving = false;

  @override
  void initState() {
    super.initState();
    final e = widget.existing;
    _name = TextEditingController(text: (e?['name'] ?? '').toString());
    _plus = TextEditingController(text: (e?['plus_ones'] ?? '').toString());
    _phone = TextEditingController(text: (e?['phone'] ?? '').toString());
    final r = (e?['rsvp'] ?? 'invited').toString();
    if (WeddingEngine.rsvpStates.contains(r)) _rsvp = r;
  }

  @override
  void dispose() {
    _name.dispose();
    _plus.dispose();
    _phone.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    return Padding(
      padding: EdgeInsets.only(
          left: Gap.lg,
          right: Gap.lg,
          top: Gap.lg,
          bottom: MediaQuery.of(context).viewInsets.bottom + Gap.lg),
      child: Column(mainAxisSize: MainAxisSize.min, children: [
        Text(
            widget.existing == null
                ? tr.weddingAddGuest
                : tr.weddingEditGuest,
            style: Theme.of(context).textTheme.titleLarge),
        const SizedBox(height: Gap.lg),
        // p3life: one tap from My Circle (name + number)
        CirclePickButton(name: _name, phone: _phone),
        const SizedBox(height: Gap.sm),
        TextField(
          controller: _name,
          decoration: InputDecoration(labelText: tr.weddingGuestNameLabel),
        ),
        const SizedBox(height: Gap.md),
        TextField(
          key: const ValueKey('wed-guest-phone'),
          controller: _phone,
          keyboardType: TextInputType.phone,
          maxLength: 20,
          buildCounter: localCounter,
          decoration: InputDecoration(
              labelText: tr.p3lPhone, helperText: tr.p3lGuestPhoneHelp),
        ),
        const SizedBox(height: Gap.md),
        DropdownButtonFormField<String>(
          initialValue: _rsvp,
          isExpanded: true, // e2e-42-44: long Bangla labels at 200% text
          decoration: InputDecoration(labelText: tr.weddingRsvpLabel),
          items: [
            for (final r in WeddingEngine.rsvpStates)
              DropdownMenuItem(value: r, child: Text(_rsvpLabel(tr, r))),
          ],
          onChanged: (v) => setState(() => _rsvp = v ?? 'invited'),
        ),
        const SizedBox(height: Gap.md),
        TextField(
          controller: _plus,
          keyboardType: TextInputType.number,
          decoration: InputDecoration(labelText: tr.weddingPlusOnesLabel),
        ),
        const SizedBox(height: Gap.lg),
        SizedBox(
          width: double.infinity,
          child: FilledButton(
            onPressed: _saving ? null : _save,
            child: Text(tr.save),
          ),
        ),
      ]),
    );
  }

  Future<void> _save() async {
    final tr = AppLocalizations.of(context);
    final api = context.read<AppState>().api;
    final name = _name.text.trim();
    if (name.isEmpty) {
      _toast(context, tr.weddingNameRequired);
      return;
    }
    final dup = widget.guests.any((g) =>
        g['id'] != widget.existing?['id'] &&
        (g['name'] ?? '').toString().toLowerCase() == name.toLowerCase());
    if (dup) {
      _toast(context, tr.weddingDuplicateName);
      return;
    }
    setState(() => _saving = true);
    final body = <String, dynamic>{
      'name': name,
      'phone': _phone.text.trim(), // p3life
    };
    // e2e-42-44: the guest may have answered by the RSVP link while this
    // sheet was open (or the list was loaded) — a host edit of the name or
    // phone must never overwrite that answer with the stale one. The answer
    // is only sent when the host changed it here, and is then the host's.
    final ex = widget.existing;
    final plus = parseIntInput(_plus.text.trim()) ?? 0;
    final r0 = (ex?['rsvp'] ?? 'invited').toString();
    final oldRsvp = WeddingEngine.rsvpStates.contains(r0) ? r0 : 'invited';
    final oldPlus = int.tryParse('${ex?['plus_ones'] ?? 0}') ?? 0;
    // small-features: only what the host really changed is sent — changing
    // just "+ guests" no longer re-sends the stale answer over the guest's own
    if (ex == null || _rsvp != oldRsvp) {
      body['rsvp'] = _rsvp;
      if (ex != null) body['rsvp_via'] = 'host';
    }
    if (ex == null || plus != oldPlus) body['plus_ones'] = plus;
    try {
      final id = widget.existing?['id'];
      if (id is int) {
        await api.updateItem(_guestPath, id, body);
      } else {
        await api.createItem(_guestPath, body);
      }
      if (mounted) Navigator.pop(context, true);
    } catch (_) {
      if (mounted) {
        setState(() => _saving = false);
        _toast(context, tr.saveFailed);
      }
    }
  }
}

// ======================= BUDGET =======================
class _BudgetTab extends StatelessWidget {
  final List<Map<String, dynamic>> rows;
  final Future<void> Function() onChanged;
  const _BudgetTab({required this.rows, required this.onChanged});

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final scheme = Theme.of(context).colorScheme;
    final s = WeddingEngine.budgetSummary(rows);
    return Scaffold(
      floatingActionButton: FloatingActionButton.extended(
        onPressed: () => _edit(context, null),
        icon: const Icon(Icons.add_rounded),
        label: Text(tr.weddingAddBudget),
      ),
      body: rows.isEmpty
          ? ListView(shrinkWrap: true, padding: const EdgeInsets.all(Gap.lg), children: [DsEmptyState(icon: Icons.account_balance_wallet_rounded, title: tr.weddingBudgetEmptyTitle, benefit: tr.weddingBudgetEmptyBody, actionLabel: tr.weddingAddBudget, onAction: () => _edit(context, null))])
          : RefreshIndicator(
              onRefresh: onChanged,
              child: ListView(
                padding: withNavBarInset(context, const EdgeInsets.fromLTRB(Gap.md, Gap.md, Gap.md, 96)),
                children: [
                  Card(
                    color: s.overBudget ? scheme.errorContainer : null,
                    child: Padding(
                      padding: const EdgeInsets.all(Gap.lg),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Row(
                            mainAxisAlignment: MainAxisAlignment.spaceBetween,
                            children: [
                              Flexible(child: Text(tr.weddingEstimated)), // e2e-42-44: 200%
                              Flexible(child: Text(ld(context, WeddingEngine.fmtPoisha(s.totalEstimated)),
                                  textAlign: TextAlign.end,
                                  style: AType.bodyMedium.copyWith(
                                      fontWeight: FontWeight.w700))),
                            ],
                          ),
                          Row(
                            mainAxisAlignment: MainAxisAlignment.spaceBetween,
                            children: [
                              Flexible(child: Text(tr.weddingActual)),
                              Flexible(child: Text(ld(context, WeddingEngine.fmtPoisha(s.totalActual)),
                                  textAlign: TextAlign.end,
                                  style: AType.bodyMedium.copyWith(
                                      fontWeight: FontWeight.w700))),
                            ],
                          ),
                          const Divider(),
                          Row(children: [
                            Icon(
                                s.overBudget
                                    ? Icons.warning_amber_rounded
                                    : Icons.check_circle_outline_rounded,
                                color: s.overBudget
                                    ? scheme.onErrorContainer
                                    : scheme.primary),
                            const SizedBox(width: Gap.sm),
                            Expanded(
                              // e2e-42-44: Bangla digits like the rest of the card
                              child: Text(ld(context,
                                s.overBudget
                                    ? tr.weddingOverBy(WeddingEngine.fmtPoisha(
                                        s.overAmount))
                                    : tr.weddingRemainingAmt(
                                        WeddingEngine.fmtPoisha(
                                            -s.totalVariance))),
                                style: AType.bodyMedium.copyWith(
                                    fontWeight: FontWeight.w700,
                                    color: s.overBudget
                                        ? scheme.onErrorContainer
                                        : scheme.primary),
                              ),
                            ),
                          ]),
                        ],
                      ),
                    ),
                  ),
                  const SizedBox(height: Gap.sm),
                  for (final c in s.categories)
                    Padding(padding: const EdgeInsets.only(bottom: Gap.sm), child: DsCard(padding: EdgeInsets.zero, child: ListTile(
                        title: Text(_catLabel(tr, c.category)),
                        subtitle: Text(ld(context, tr.weddingEstVsAct(/* (actual, estimated) */
                            WeddingEngine.fmtPoisha(c.actual),
                            WeddingEngine.fmtPoisha(c.estimated)))),
                        trailing: Row(mainAxisSize: MainAxisSize.min, children: [
                          if (c.over)
                            Icon(Icons.warning_amber_rounded,
                                size: 18, color: scheme.error),
                          IconButton(
                            tooltip: MaterialLocalizations.of(context).deleteButtonTooltip,
                            icon: const Icon(Icons.delete_outline_rounded),
                            onPressed: () async {
                              if (await _confirmDelete(context, _budgetPath,
                                  _idOf(c.category), tr.weddingDeleteBudgetBody)) {
                                await onChanged();
                              }
                            },
                          ),
                        ]),
                        onTap: () => _edit(context, _rawOf(c.category)),
                      ))),
                ],
              ),
            ),
    );
  }

  // one row per category key in our generic store
  Map<String, dynamic>? _rawOf(String cat) {
    for (final r in rows) {
      if ((r['category'] ?? 'other').toString() == cat) return r;
    }
    return null;
  }

  dynamic _idOf(String cat) => _rawOf(cat)?['id'];

  Future<void> _edit(BuildContext context, Map<String, dynamic>? existing) async {
    final changed = await showAppSheet<bool>(
      context: context,
      isScrollControlled: true,
      builder: (_) => SingleChildScrollView(child: _BudgetEditor(existing: existing)), // e2e-42-44: 200% font
    );
    if (changed == true) await onChanged();
  }
}

String _catLabel(AppLocalizations tr, String key) {
  switch (key) {
    case 'venue':
      return tr.weddingCatVenue;
    case 'food':
      return tr.weddingCatFood;
    case 'decor':
      return tr.weddingCatDecor;
    case 'photography':
      return tr.weddingCatPhotography;
    case 'attire':
      return tr.weddingCatAttire;
    case 'gifts':
      return tr.weddingCatGifts;
    case 'transport':
      return tr.weddingCatTransport;
    case 'other':
      return tr.weddingCatOther;
    default:
      return key; // free-text category echoed verbatim
  }
}

class _BudgetEditor extends StatefulWidget {
  final Map<String, dynamic>? existing;
  const _BudgetEditor({this.existing});
  @override
  State<_BudgetEditor> createState() => _BudgetEditorState();
}

class _BudgetEditorState extends State<_BudgetEditor> {
  late final TextEditingController _estimated;
  late final TextEditingController _actual;
  String _category = 'venue';
  bool _saving = false;

  @override
  void initState() {
    super.initState();
    final e = widget.existing;
    _estimated =
        TextEditingController(text: _takaOf(e?['estimated']));
    _actual = TextEditingController(text: _takaOf(e?['actual']));
    final c = (e?['category'] ?? 'venue').toString();
    if (WeddingEngine.categoryKeys.contains(c)) _category = c;
  }

  // display stored poisha back as taka for editing
  String _takaOf(dynamic v) {
    if (v == null || v == '') return '';
    final p = WeddingEngine.toPoisha(v);
    if (p == 0) return '';
    return (p / 100).toStringAsFixed(2);
  }

  @override
  void dispose() {
    _estimated.dispose();
    _actual.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    return Padding(
      padding: EdgeInsets.only(
          left: Gap.lg,
          right: Gap.lg,
          top: Gap.lg,
          bottom: MediaQuery.of(context).viewInsets.bottom + Gap.lg),
      child: Column(mainAxisSize: MainAxisSize.min, children: [
        Text(
            widget.existing == null
                ? tr.weddingAddBudget
                : tr.weddingEditBudget,
            style: Theme.of(context).textTheme.titleLarge),
        const SizedBox(height: Gap.lg),
        DropdownButtonFormField<String>(
          initialValue: _category,
          isExpanded: true, // e2e-42-44: long Bangla labels at 200% text
          decoration: InputDecoration(labelText: tr.weddingCategoryLabel),
          items: [
            for (final k in WeddingEngine.categoryKeys)
              DropdownMenuItem(value: k, child: Text(_catLabel(tr, k))),
          ],
          onChanged: (v) => setState(() => _category = v ?? 'other'),
        ),
        const SizedBox(height: Gap.md),
        TextField(
          controller: _estimated,
          keyboardType: const TextInputType.numberWithOptions(decimal: true),
          decoration: InputDecoration(labelText: tr.weddingEstimatedLabel),
        ),
        const SizedBox(height: Gap.md),
        TextField(
          controller: _actual,
          keyboardType: const TextInputType.numberWithOptions(decimal: true),
          decoration: InputDecoration(labelText: tr.weddingActualLabel),
        ),
        const SizedBox(height: Gap.lg),
        SizedBox(
          width: double.infinity,
          child: FilledButton(
            onPressed: _saving ? null : _save,
            child: Text(tr.save),
          ),
        ),
      ]),
    );
  }

  Future<void> _save() async {
    final tr = AppLocalizations.of(context);
    final api = context.read<AppState>().api;
    // e2e-42-44: read the amount like every other money field (Bangla
    // digits, the taka sign, "/-"): WeddingEngine.toPoisha only knew Latin
    // digits and saved a Bangla-keyboard amount as ৳0 without a word.
    int? amount(TextEditingController c, String label) {
      final raw = c.text.trim();
      if (raw.isEmpty) return 0;
      final p = takaToPoishaInput(raw);
      if (p == null || p < 0) _toast(context, tr.p3lBadAmount(label));
      return (p == null || p < 0) ? null : p;
    }
    final est = amount(_estimated, tr.weddingEstimatedLabel);
    if (est == null) return;
    final act = amount(_actual, tr.weddingActualLabel);
    if (act == null) return;
    setState(() => _saving = true);
    // store INTEGER POISHA so the backend/engine read it back exactly
    final body = {
      'category': _category,
      'estimated': est,
      'actual': act,
    };
    try {
      final id = widget.existing?['id'];
      if (id is int) {
        await api.updateItem(_budgetPath, id, body);
      } else {
        await api.createItem(_budgetPath, body);
      }
      if (mounted) Navigator.pop(context, true);
    } catch (_) {
      if (mounted) {
        setState(() => _saving = false);
        _toast(context, tr.saveFailed);
      }
    }
  }
}

// ======================= TASKS =======================
class _TasksTab extends StatelessWidget {
  final List<Map<String, dynamic>> tasks;
  final Future<void> Function() onChanged;
  const _TasksTab({required this.tasks, required this.onChanged});

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final scheme = Theme.of(context).colorScheme;
    final board = WeddingEngine.taskBoard(tasks, DateTime.now());
    return Scaffold(
      floatingActionButton: FloatingActionButton.extended(
        onPressed: () => _edit(context, null),
        icon: const Icon(Icons.add_task_rounded),
        label: Text(tr.weddingAddTask),
      ),
      body: board.all.isEmpty
          ? ListView(shrinkWrap: true, padding: const EdgeInsets.all(Gap.lg), children: [DsEmptyState(icon: Icons.checklist_rounded, title: tr.weddingTasksEmptyTitle, benefit: tr.weddingTasksEmptyBody, actionLabel: tr.weddingAddTask, onAction: () => _edit(context, null))])
          : RefreshIndicator(
              onRefresh: onChanged,
              child: ListView(
                padding: withNavBarInset(context, const EdgeInsets.fromLTRB(Gap.md, Gap.md, Gap.md, 96)),
                children: [
                  if (board.overdueCount > 0)
                    Padding(padding: const EdgeInsets.only(bottom: Gap.md), child: DsCard(padding: const EdgeInsets.all(Gap.md), tone: DsTone.danger, child: Row(children: [
                          Icon(Icons.warning_amber_rounded,
                              color: scheme.onErrorContainer),
                          const SizedBox(width: Gap.md),
                          Expanded(
                            child: Text(
                                ld(context, tr.weddingOverdueBanner(board.overdueCount)),
                                style: AType.bodyMedium.copyWith(
                                    color: scheme.onErrorContainer)),
                          ),
                        ]))),
                  for (final s in board.all)
                    _TaskCard(
                      status: s,
                      onToggle: () => _toggle(context, s),
                      onDelete: () async {
                        if (await _confirmDelete(context, _taskPath, s.id,
                            tr.weddingDeleteTaskBody)) {
                          await onChanged();
                        }
                      },
                      onTap: () => _edit(context, _rawOf(s.id)),
                    ),
                ],
              ),
            ),
    );
  }

  Map<String, dynamic>? _rawOf(dynamic id) {
    for (final t in tasks) {
      if (t['id'] == id) return t;
    }
    return null;
  }

  Future<void> _toggle(BuildContext context, TaskStatus s) async {
    final api = context.read<AppState>().api;
    final raw = _rawOf(s.id);
    if (raw == null || raw['id'] is! int) return;
    try {
      await api.updateItem(_taskPath, raw['id'] as int, {
        'title': raw['title'],
        'vendor': raw['vendor'],
        'due_date': raw['due_date'],
        'done': !s.done,
      });
      await onChanged();
    } catch (_) {
      if (context.mounted) {
        _toast(context, AppLocalizations.of(context).saveFailed);
      }
    }
  }

  Future<void> _edit(BuildContext context, Map<String, dynamic>? existing) async {
    final changed = await showAppSheet<bool>(
      context: context,
      isScrollControlled: true,
      builder: (_) => SingleChildScrollView(child: _TaskEditor(existing: existing)), // e2e-42-44: 200% font
    );
    if (changed == true) await onChanged();
  }
}

class _TaskCard extends StatelessWidget {
  final TaskStatus status;
  final VoidCallback onToggle;
  final VoidCallback onDelete;
  final VoidCallback onTap;
  const _TaskCard(
      {required this.status,
      required this.onToggle,
      required this.onDelete,
      required this.onTap});

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final scheme = Theme.of(context).colorScheme;
    final (label, color) = _badge(tr, scheme, status);
    return Padding(padding: const EdgeInsets.only(bottom: Gap.sm), child: DsCard(padding: EdgeInsets.zero, child: ListTile(
        leading: Checkbox(value: status.done, onChanged: (_) => onToggle()),
        title: Text(
          status.title.isEmpty ? tr.weddingUntitledTask : status.title,
          maxLines: 2,
          overflow: TextOverflow.ellipsis,
          style: AType.bodyMedium.copyWith(
            decoration:
                status.done ? TextDecoration.lineThrough : TextDecoration.none,
          ),
        ),
        subtitle: Row(children: [
          Container(
            padding: const EdgeInsets.symmetric(horizontal: Gap.sm, vertical: Gap.xxs),
            decoration: BoxDecoration(
              color: color.withValues(alpha: 0.14),
              borderRadius: BorderRadius.circular(Radii.sm),
            ),
            child: Text(ld(context, label),
                style: AType.bodySmall.copyWith(color: color, fontWeight: FontWeight.w600)),
          ),
          if (status.vendor.isNotEmpty) ...[
            const SizedBox(width: Gap.sm),
            Flexible(
              child: Text(status.vendor,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: AType.bodyMedium.copyWith(color: scheme.onSurfaceVariant)),
            ),
          ],
        ]),
        trailing: IconButton(
          tooltip: MaterialLocalizations.of(context).deleteButtonTooltip,
          icon: const Icon(Icons.delete_outline_rounded),
          onPressed: onDelete,
        ),
        onTap: onTap,
      )));
  }

  (String, Color) _badge(
      AppLocalizations tr, ColorScheme scheme, TaskStatus s) {
    switch (s.state) {
      case 'done':
        return (tr.weddingStateDone, scheme.primary);
      case 'overdue':
        return (tr.weddingOverdueDays(-s.days!), scheme.error);
      case 'due_today':
        return (tr.weddingDueToday, scheme.tertiary);
      case 'upcoming':
        return (tr.weddingDueInDays(s.days!), scheme.secondary);
      default:
        return (tr.weddingNoDue, scheme.onSurfaceVariant);
    }
  }
}

class _TaskEditor extends StatefulWidget {
  final Map<String, dynamic>? existing;
  const _TaskEditor({this.existing});
  @override
  State<_TaskEditor> createState() => _TaskEditorState();
}

class _TaskEditorState extends State<_TaskEditor> {
  late final TextEditingController _title;
  late final TextEditingController _vendor;
  DateTime? _due;
  bool _saving = false;

  @override
  void initState() {
    super.initState();
    final e = widget.existing;
    _title = TextEditingController(text: (e?['title'] ?? '').toString());
    _vendor = TextEditingController(text: (e?['vendor'] ?? '').toString());
    _due = WeddingEngine.parseDate(e?['due_date']);
  }

  @override
  void dispose() {
    _title.dispose();
    _vendor.dispose();
    super.dispose();
  }

  Future<void> _pickDate() async {
    final now = DateTime.now();
    final d = await showDatePicker(
      context: context,
      initialDate: _due ?? now,
      // small-features: an item dated before last year (an old overdue
      // task) broke the picker's initialDate >= firstDate rule
      firstDate: earliestPickDate(_due, now),
      lastDate: DateTime(now.year + 5),
    );
    if (d != null) setState(() => _due = d);
  }

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    return Padding(
      padding: EdgeInsets.only(
          left: Gap.lg,
          right: Gap.lg,
          top: Gap.lg,
          bottom: MediaQuery.of(context).viewInsets.bottom + Gap.lg),
      child: Column(mainAxisSize: MainAxisSize.min, children: [
        Text(
            widget.existing == null
                ? tr.weddingAddTask
                : tr.weddingEditTask,
            style: Theme.of(context).textTheme.titleLarge),
        const SizedBox(height: Gap.lg),
        TextField(
          controller: _title,
          decoration: InputDecoration(labelText: tr.weddingTaskTitleLabel),
        ),
        const SizedBox(height: Gap.md),
        TextField(
          controller: _vendor,
          decoration: InputDecoration(labelText: tr.weddingVendorLabel),
        ),
        const SizedBox(height: Gap.md),
        ListTile(
          contentPadding: EdgeInsets.zero,
          leading: const Icon(Icons.event_rounded),
          title: Text(_due == null
              ? tr.weddingNoDue
              : ld(context, WeddingEngine.isoDate(_due!))),
          trailing: _due == null
              ? null
              : IconButton(
                  tooltip: MaterialLocalizations.of(context).clearButtonTooltip,
                  icon: const Icon(Icons.clear_rounded),
                  onPressed: () => setState(() => _due = null)),
          onTap: _pickDate,
        ),
        const SizedBox(height: Gap.md),
        SizedBox(
          width: double.infinity,
          child: FilledButton(
            onPressed: _saving ? null : _save,
            child: Text(tr.save),
          ),
        ),
      ]),
    );
  }

  Future<void> _save() async {
    final tr = AppLocalizations.of(context);
    final api = context.read<AppState>().api;
    if (_title.text.trim().isEmpty) {
      _toast(context, tr.weddingTaskTitleRequired);
      return;
    }
    setState(() => _saving = true);
    final body = {
      'title': _title.text.trim(),
      'vendor': _vendor.text.trim(),
      'due_date': _due == null ? null : WeddingEngine.isoDate(_due!),
      'done': widget.existing?['done'] ?? false,
    };
    try {
      final id = widget.existing?['id'];
      if (id is int) {
        await api.updateItem(_taskPath, id, body);
      } else {
        await api.createItem(_taskPath, body);
      }
      if (mounted) Navigator.pop(context, true);
    } catch (_) {
      if (mounted) {
        setState(() => _saving = false);
        _toast(context, tr.saveFailed);
      }
    }
  }
}
