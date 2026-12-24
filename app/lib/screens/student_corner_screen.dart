import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../ads/ad_placements.dart' show AdExit, AdExitPlacement;
import '../l10n/app_localizations.dart';
import '../state.dart';
import '../theme.dart';
import '../ds/ds.dart';
import '../widgets/skeleton.dart';
import '../widgets/student_gpa_engine.dart';
import 'package:assisto/widgets/app_sheet.dart';
import '../services/error_kind.dart' show honestFailText; // qa2
import '../widgets/local_digits.dart'; // lifebar
import '../feature_flags.dart' show FeatureFlags; // p3guides
import 'student/study_timer_tab.dart'; // p3guides
import 'student/student_official_tab.dart'; // p3guides
import '../widgets/num_input.dart'; // savesweep

/// STUDENT CORNER — ADVANCED (#192, SPEC v2.1 §20).
///
/// Thin, honest tools for a Bangladeshi student, all computed on-device and
/// mirrored VERBATIM from backend/core/logic/student_corner.py:
///   • Class routine / timetable  — periods grouped by weekday, honest overlap
///     flag.
///   • Assignment / exam tracker   — due dates with HONEST overdue (from the
///     device clock; a done or undated item is never overdue).
///   • CGPA / result calculator    — credit-weighted GPA on the STANDARD
///     Bangladeshi 4.00 scale (UGC uniform grading), with the grade→point table
///     and every course's (point × credit) contribution shown transparently.
///   • Study-goal checklist        — done/total progress.
///
/// Honest states: welcome (first use) · loading · error. ZERO Bangla literals —
/// every string is an AppLocalizations getter; ৳ is a currency glyph only.
///
/// Persistence (generic api helpers, NO api.dart edit):
///   listItems('student/routine')     → [{id, day, start, end, subject, room}]
///   listItems('student/assignments') → [{id, title, kind, due_date, done}]
///   listItems('student/courses')     → [{id, title, credit, letter|marks}]
///   listItems('student/goals')       → [{id, title, done}]
/// create/update/deleteItem on the same paths; each row round-trips as
/// {id, ...data} through one flexible per-user JSON collection.
class StudentCornerScreen extends StatefulWidget {
  const StudentCornerScreen({super.key});
  @override
  State<StudentCornerScreen> createState() => _StudentCornerScreenState();
}

const String _routinePath = 'student/routine';
const String _assignPath = 'student/assignments';
const String _coursePath = 'student/courses';
const String _goalPath = 'student/goals';

class _StudentCornerScreenState extends State<StudentCornerScreen> {

  @override
  void dispose() {
    // OWNER ADS FINAL: leaving after a finished task -> exit placement
    AdExit.maybeShow(AdExitPlacement.studentAfterPractice);
    super.dispose();
  }
  List<Map<String, dynamic>> _routine = [];
  List<Map<String, dynamic>> _assignments = [];
  List<Map<String, dynamic>> _courses = [];
  List<Map<String, dynamic>> _goals = [];
  bool _loading = true, _error = false;
  Object? _failCause; // qa2: why it failed (5xx = our server, not the internet)

  @override
  void initState() {
    super.initState();
    _load();
  }

  bool _loadedOnce = false; // rel-40: a reload keeps the screen (and the open tab)
  bool _fromCopy = false; // design-1-batch-c: showing the phone's copy
  static const _copyKey = 'student_corner_cache_v1';

  Future<void> _saveCopy() async {
    try {
      await Settings.setString(_copyKey, jsonEncode({
        'routine': _routine,
        'assignments': _assignments,
        'courses': _courses,
        'goals': _goals,
      }));
    } catch (_) {/* best-effort: the copy is a convenience */}
  }

  Future<bool> _readCopy() async {
    try {
      final raw = await Settings.getString(_copyKey);
      if (raw == null || raw.isEmpty) return false;
      final m = jsonDecode(raw) as Map<String, dynamic>;
      List<Map<String, dynamic>> rows(String k) =>
          [for (final r in (m[k] as List? ?? const [])) Map<String, dynamic>.from(r as Map)];
      _routine = rows('routine');
      _assignments = rows('assignments');
      _courses = rows('courses');
      _goals = rows('goals');
      _loadedOnce = true;
      return true;
    } catch (_) {
      return false;
    }
  }

  Future<void> _load() async {
    setState(() {
      // rel-40: only the FIRST load shows the skeleton. A reload after an
      // edit / delete used to swap the whole screen out, so the tab the
      // student was on jumped back to the first one (Routine).
      _loading = !_loadedOnce;
      _error = false;
    });
    final api = context.read<AppState>().api;
    try {
      final res = await Future.wait([
        api.listItems(_routinePath),
        api.listItems(_assignPath),
        api.listItems(_coursePath),
        api.listItems(_goalPath),
      ]);
      _routine = res[0];
      _assignments = res[1];
      _courses = res[2];
      _goals = res[3];
      _loadedOnce = true;
      _fromCopy = false;
      _saveCopy();
    } catch (e) {
      _failCause = e;
      // design-1-batch-c: no internet -> the copy from the last visit (with
      // an honest strip) instead of a full-screen error
      if (!_loadedOnce && await _readCopy()) {
        _fromCopy = true;
      } else if (!_loadedOnce) {
        _error = true;
      } else {
        _fromCopy = true;
      }
    }
    if (mounted) setState(() => _loading = false);
  }

  bool get _empty =>
      _routine.isEmpty &&
      _assignments.isEmpty &&
      _courses.isEmpty &&
      _goals.isEmpty;

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final scheme = Theme.of(context).colorScheme;
    if (_loading) {
      return Scaffold(
        appBar: AppBar(title: Text(tr.studentTitle)),
        body: const SkeletonList(),
      );
    }
    if (_error) {
      return Scaffold(
        appBar: AppBar(title: Text(tr.studentTitle)),
        body: ListView(shrinkWrap: true, padding: const EdgeInsets.all(Gap.lg), children: [DsEmptyState(icon: Icons.cloud_off_rounded, danger: true, title: tr.loadFailed, benefit: honestFailText(tr, _failCause, otherwise: tr.studentLoadError), actionLabel: tr.retry, onAction: _load)]),
      );
    }
    // p3guides: with the official extras on, every tab (each has its own
    // empty state) is reachable from the first visit — timer + official dates
    // need no saved data.
    final extras = FeatureFlags.instance.isOn('official_corners');
    if (_empty && !extras) {
      return Scaffold(
        appBar: AppBar(title: Text(tr.studentTitle)),
        body: ListView(shrinkWrap: true, padding: const EdgeInsets.all(Gap.lg), children: [DsEmptyState(icon: Icons.school_rounded, title: tr.studentWelcomeTitle, benefit: tr.studentWelcomeBody, actionLabel: tr.studentAddCourse, onAction: () => _addCourse(context))]),
      );
    }
    return DefaultTabController(
      length: extras ? 6 : 4,
      child: Scaffold(
        appBar: AppBar(
          title: Text(tr.studentTitle),
          bottom: TabBar(isScrollable: true, tabs: [
            Tab(text: tr.studentTabRoutine),
            Tab(text: tr.studentTabTracker),
            Tab(text: tr.studentTabCgpa),
            Tab(text: tr.studentTabGoals),
            if (extras) Tab(text: tr.p3gTabTimer),
            if (extras) Tab(text: tr.p3gTabOfficial),
          ]),
        ),
        body: Column(children: [
          if (_fromCopy)
            DsOfflineStrip(label: tr.dbcStudentOffline, retryLabel: tr.retry, onRetry: _load),
          Expanded(child: TabBarView(children: [
          _RoutineTab(periods: _routine, onChanged: _load),
          _TrackerTab(items: _assignments, onChanged: _load),
          _CgpaTab(courses: _courses, onChanged: _load, onAdd: _addCourse),
          _GoalsTab(goals: _goals, onChanged: _load),
          if (extras) const StudyTimerTab(),
          if (extras) StudentOfficialTab(onSaved: _load),
        ])),
        ]),
      ),
    );
  }

  Future<void> _addCourse(BuildContext context) async {
    final changed = await _showCourseEditor(context, null);
    if (changed == true) await _load();
  }
}

// ======================= helpers =======================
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
      title: Text(tr.studentDeleteTitle),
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
  if (id is int) {
    try {
      await api.deleteItem(path, id);
    } catch (_) {
      // rel-40: offline / server error -> say so; the row stays (it was
      // never deleted). Before, the error escaped and nothing was said.
      if (context.mounted) _toast(context, tr.deleteFailed);
      return false;
    }
  }
  return true;
}

// ======================= ROUTINE =======================
class _RoutineTab extends StatelessWidget {
  final List<Map<String, dynamic>> periods;
  final Future<void> Function() onChanged;
  const _RoutineTab({required this.periods, required this.onChanged});

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final scheme = Theme.of(context).colorScheme;
    final days = StudentEngine.routineByDay(periods);
    return Scaffold(
      floatingActionButton: FloatingActionButton.extended(
        onPressed: () => _edit(context, null),
        icon: const Icon(Icons.add_rounded),
        label: Text(tr.studentAddPeriod),
      ),
      body: days.isEmpty
          ? ListView(shrinkWrap: true, padding: const EdgeInsets.all(Gap.lg), children: [DsEmptyState(icon: Icons.calendar_view_week_rounded, title: tr.studentRoutineEmptyTitle, benefit: tr.studentRoutineEmptyBody, actionLabel: tr.studentAddPeriod, onAction: () => _edit(context, null))])
          : RefreshIndicator(
              onRefresh: onChanged,
              child: ListView(
                padding: withNavBarInset(context, const EdgeInsets.fromLTRB(Gap.md, Gap.md, Gap.md, 96)),
                children: [
                  for (final d in days) ...[
                    Padding(
                      padding: const EdgeInsets.symmetric(vertical: Gap.sm),
                      child: Row(children: [
                        Text(_dayLabel(tr, d.key),
                            style: Theme.of(context)
                                .textTheme
                                .titleMedium
                                ?.copyWith(fontWeight: FontWeight.w700)),
                        // design-1-batch-c: today's day is marked
                        if (d.key == _todayKey()) ...[
                          const SizedBox(width: Gap.sm),
                          Container(
                            padding: const EdgeInsets.symmetric(horizontal: Gap.sm, vertical: Gap.xxs),
                            decoration: BoxDecoration(
                              color: scheme.ds.primarySoft,
                              borderRadius: BorderRadius.circular(DsRadius.chip),
                            ),
                            child: Text(tr.dbcToday,
                                style: Theme.of(context).textTheme.labelMedium?.copyWith(
                                    color: scheme.ds.primaryInk, fontWeight: FontWeight.w800)),
                          ),
                        ],
                        if (d.overlaps) ...[
                          const SizedBox(width: Gap.sm),
                          Icon(Icons.warning_amber_rounded,
                              size: 18, color: scheme.error),
                        ],
                      ]),
                    ),
                    for (final p in d.periods)
                      Padding(padding: const EdgeInsets.only(bottom: Gap.sm), child: DsCard(padding: EdgeInsets.zero, child: ListTile(
                          // design-1-batch-c: the start time leads the row
                          // (a clock icon before; the time hid in grey text)
                          leading: _timeBox(context, p),
                          title: Text(
                              p.subject.isEmpty ? tr.studentUntitled : p.subject,
                              maxLines: 1, overflow: TextOverflow.ellipsis,
                              style: Theme.of(context).textTheme.titleSmall?.copyWith(fontWeight: FontWeight.w700)),
                          subtitle: Text(ld(context, _periodSub(tr, p))),
                          trailing: IconButton(
                            icon: const Icon(Icons.delete_outline_rounded),
                            tooltip: tr.delete,
                            onPressed: () async {
                              if (await _confirmDelete(context, _routinePath,
                                  p.id, tr.studentDeletePeriodBody)) {
                                await onChanged();
                              }
                            },
                          ),
                          onTap: () => _edit(context, _rawOf(p.id)),
                        ))),
                  ],
                ],
              ),
            ),
    );
  }

  static const _weekKeys = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun'];
  String _todayKey() => _weekKeys[DateTime.now().weekday - 1];

  Widget _timeBox(BuildContext context, RoutinePeriod p) {
    final ds = Theme.of(context).colorScheme.ds;
    final tint = p.conflict ? ds.dangerInk : ds.primaryInk;
    return Container(
      constraints: const BoxConstraints(minWidth: 56),
      padding: const EdgeInsets.symmetric(horizontal: Gap.xs, vertical: Gap.xs),
      decoration: BoxDecoration(
        color: p.conflict ? ds.dangerBg : ds.primarySoft,
        borderRadius: BorderRadius.circular(DsRadius.small),
      ),
      child: Text(ld(context, p.start.isEmpty ? '—' : p.start),
          textAlign: TextAlign.center,
          style: Theme.of(context).textTheme.titleSmall?.copyWith(color: tint, fontWeight: FontWeight.w800)),
    );
  }

  Map<String, dynamic>? _rawOf(dynamic id) {
    for (final p in periods) {
      if (p['id'] == id) return p;
    }
    return null;
  }

  String _periodSub(AppLocalizations tr, RoutinePeriod p) {
    // design-1-batch-c: the start time is in the box on the left, so the
    // line says until when ("– 09:00") instead of repeating it
    final time = (p.start.isEmpty && p.end.isEmpty)
        ? tr.studentNoTime
        : (p.start.isNotEmpty
            ? '– ${p.end.isEmpty ? '—' : p.end}'
            : '— – ${p.end}');
    if (p.room.isEmpty) return time;
    return '$time · ${p.room}';
  }

  String _dayLabel(AppLocalizations tr, String key) {
    switch (key) {
      case 'sat':
        return tr.studentDaySat;
      case 'sun':
        return tr.studentDaySun;
      case 'mon':
        return tr.studentDayMon;
      case 'tue':
        return tr.studentDayTue;
      case 'wed':
        return tr.studentDayWed;
      case 'thu':
        return tr.studentDayThu;
      case 'fri':
        return tr.studentDayFri;
      default:
        return tr.studentDayOther;
    }
  }

  Future<void> _edit(BuildContext context, Map<String, dynamic>? existing) async {
    final changed = await showAppSheet<bool>(
      context: context,
      isScrollControlled: true,
      builder: (_) => _PeriodEditor(existing: existing),
    );
    if (changed == true) await onChanged();
  }
}

class _PeriodEditor extends StatefulWidget {
  final Map<String, dynamic>? existing;
  const _PeriodEditor({this.existing});
  @override
  State<_PeriodEditor> createState() => _PeriodEditorState();
}

class _PeriodEditorState extends State<_PeriodEditor> {
  late final TextEditingController _subject;
  late final TextEditingController _room;
  late final TextEditingController _start;
  late final TextEditingController _end;
  String _day = 'sat';
  bool _saving = false;

  @override
  void initState() {
    super.initState();
    final e = widget.existing;
    _subject = TextEditingController(text: (e?['subject'] ?? '').toString());
    _room = TextEditingController(text: (e?['room'] ?? '').toString());
    _start = TextEditingController(text: (e?['start'] ?? '').toString());
    _end = TextEditingController(text: (e?['end'] ?? '').toString());
    final d = e?['day'];
    if (d is String && StudentEngine.dayKeys.contains(d)) _day = d;
  }

  @override
  void dispose() {
    _subject.dispose();
    _room.dispose();
    _start.dispose();
    _end.dispose();
    super.dispose();
  }

  Future<void> _pickTime(TextEditingController c) async {
    final t = await showTimePicker(
        context: context, initialTime: TimeOfDay.now());
    if (t != null) {
      c.text =
          '${t.hour.toString().padLeft(2, '0')}:${t.minute.toString().padLeft(2, '0')}';
    }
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
                ? tr.studentAddPeriod
                : tr.studentEditPeriod,
            style: Theme.of(context).textTheme.titleLarge),
        const SizedBox(height: Gap.lg),
        DropdownButtonFormField<String>(
          initialValue: _day,
          decoration: InputDecoration(labelText: tr.studentDayLabel),
          items: [
            for (final k in StudentEngine.dayKeys)
              DropdownMenuItem(value: k, child: Text(_dayText(tr, k))),
          ],
          onChanged: (v) => setState(() => _day = v ?? 'sat'),
        ),
        const SizedBox(height: Gap.md),
        TextField(
          controller: _subject,
          decoration: InputDecoration(labelText: tr.studentSubjectLabel),
        ),
        const SizedBox(height: Gap.md),
        Row(children: [
          Expanded(
            child: TextField(
              controller: _start,
              readOnly: true,
              onTap: () => _pickTime(_start),
              decoration: InputDecoration(
                  labelText: tr.studentStartLabel,
                  suffixIcon: const Icon(Icons.schedule_rounded)),
            ),
          ),
          const SizedBox(width: Gap.md),
          Expanded(
            child: TextField(
              controller: _end,
              readOnly: true,
              onTap: () => _pickTime(_end),
              decoration: InputDecoration(
                  labelText: tr.studentEndLabel,
                  suffixIcon: const Icon(Icons.schedule_rounded)),
            ),
          ),
        ]),
        const SizedBox(height: Gap.md),
        TextField(
          controller: _room,
          decoration: InputDecoration(labelText: tr.studentRoomLabel),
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

  String _dayText(AppLocalizations tr, String k) {
    switch (k) {
      case 'sat':
        return tr.studentDaySat;
      case 'sun':
        return tr.studentDaySun;
      case 'mon':
        return tr.studentDayMon;
      case 'tue':
        return tr.studentDayTue;
      case 'wed':
        return tr.studentDayWed;
      case 'thu':
        return tr.studentDayThu;
      default:
        return tr.studentDayFri;
    }
  }

  Future<void> _save() async {
    final tr = AppLocalizations.of(context);
    final api = context.read<AppState>().api;
    setState(() => _saving = true);
    final body = {
      'day': _day,
      'subject': _subject.text.trim(),
      'room': _room.text.trim(),
      'start': _start.text.trim(),
      'end': _end.text.trim(),
    };
    try {
      final id = widget.existing?['id'];
      if (id is int) {
        await api.updateItem(_routinePath, id, body);
      } else {
        await api.createItem(_routinePath, body);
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

// ======================= TRACKER =======================
class _TrackerTab extends StatelessWidget {
  final List<Map<String, dynamic>> items;
  final Future<void> Function() onChanged;
  const _TrackerTab({required this.items, required this.onChanged});

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final board = StudentEngine.trackerBoard(items, DateTime.now());
    return Scaffold(
      floatingActionButton: FloatingActionButton.extended(
        onPressed: () => _edit(context, null),
        icon: const Icon(Icons.add_task_rounded),
        label: Text(tr.studentAddAssignment),
      ),
      body: board.all.isEmpty
          ? ListView(shrinkWrap: true, padding: const EdgeInsets.all(Gap.lg), children: [DsEmptyState(icon: Icons.assignment_rounded, title: tr.studentTrackerEmptyTitle, benefit: tr.studentTrackerEmptyBody, actionLabel: tr.studentAddAssignment, onAction: () => _edit(context, null))])
          : RefreshIndicator(
              onRefresh: onChanged,
              child: ListView(
                padding: withNavBarInset(context, const EdgeInsets.fromLTRB(Gap.md, Gap.md, Gap.md, 96)),
                children: [
                  if (board.overdueCount > 0)
                    _overdueBanner(context, board.overdueCount),
                  for (final s in board.all)
                    _TrackerCard(
                      status: s,
                      onToggle: () => _toggle(context, s),
                      onDelete: () async {
                        if (await _confirmDelete(context, _assignPath, s.id,
                            tr.studentDeleteAssignmentBody)) {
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

  Widget _overdueBanner(BuildContext context, int n) {
    final tr = AppLocalizations.of(context);
    final scheme = Theme.of(context).colorScheme;
    return Padding(padding: const EdgeInsets.only(bottom: Gap.md), child: DsCard(padding: const EdgeInsets.all(Gap.md), tone: DsTone.danger, child: Row(children: [
          Icon(Icons.warning_amber_rounded, color: scheme.onErrorContainer),
          const SizedBox(width: Gap.md),
          Expanded(
            child: Text(ld(context, tr.studentOverdueBanner(n)),
                style: AType.bodyMedium.copyWith(color: scheme.onErrorContainer)),
          ),
        ])));
  }

  Map<String, dynamic>? _rawOf(dynamic id) {
    for (final r in items) {
      if (r['id'] == id) return r;
    }
    return null;
  }

  Future<void> _toggle(BuildContext context, AssignmentStatus s) async {
    final api = context.read<AppState>().api;
    final raw = _rawOf(s.id);
    if (raw == null || raw['id'] is! int) return;
    try {
      await api.updateItem(_assignPath, raw['id'] as int, {
        'title': raw['title'],
        'kind': raw['kind'] ?? 'assignment',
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
      builder: (_) => _AssignmentEditor(existing: existing),
    );
    if (changed == true) await onChanged();
  }
}

class _TrackerCard extends StatelessWidget {
  final AssignmentStatus status;
  final VoidCallback onToggle;
  final VoidCallback onDelete;
  final VoidCallback onTap;
  const _TrackerCard(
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
          status.title.isEmpty ? tr.studentUntitled : status.title,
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
          const SizedBox(width: Gap.sm),
          Flexible(
            child: Text(
              status.kind == 'exam'
                  ? tr.studentKindExam
                  : status.kind == 'deadline' // p3guides
                      ? tr.p3gKindDeadline
                      : tr.studentKindAssignment,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: AType.bodyMedium.copyWith(color: scheme.onSurfaceVariant),
            ),
          ),
        ]),
        trailing: IconButton(
          icon: const Icon(Icons.delete_outline_rounded),
          tooltip: tr.delete,
          onPressed: onDelete,
        ),
        onTap: onTap,
      )));
  }

  (String, Color) _badge(
      AppLocalizations tr, ColorScheme scheme, AssignmentStatus s) {
    switch (s.state) {
      case 'done':
        return (tr.studentStateDone, scheme.primary);
      case 'overdue':
        return (tr.studentOverdueDays(-s.days!), scheme.error);
      case 'due_today':
        return (tr.studentDueToday, scheme.tertiary);
      case 'upcoming':
        return (tr.studentDueInDays(s.days!), scheme.secondary);
      default:
        return (tr.studentNoDue, scheme.onSurfaceVariant);
    }
  }
}

class _AssignmentEditor extends StatefulWidget {
  final Map<String, dynamic>? existing;
  const _AssignmentEditor({this.existing});
  @override
  State<_AssignmentEditor> createState() => _AssignmentEditorState();
}

class _AssignmentEditorState extends State<_AssignmentEditor> {
  late final TextEditingController _title;
  String _kind = 'assignment';
  DateTime? _due;
  bool _saving = false;

  @override
  void initState() {
    super.initState();
    final e = widget.existing;
    _title = TextEditingController(text: (e?['title'] ?? '').toString());
    if (e?['kind'] == 'exam' || e?['kind'] == 'deadline') _kind = e!['kind'] as String; // p3guides keeps deadlines
    _due = StudentEngine.parseDate(e?['due_date']);
  }

  @override
  void dispose() {
    _title.dispose();
    super.dispose();
  }

  Future<void> _pickDate() async {
    final now = DateTime.now();
    final d = await showDatePicker(
      context: context,
      initialDate: _due ?? now,
      firstDate: DateTime(now.year - 1),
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
                ? tr.studentAddAssignment
                : tr.studentEditAssignment,
            style: Theme.of(context).textTheme.titleLarge),
        const SizedBox(height: Gap.lg),
        TextField(
          controller: _title,
          decoration: InputDecoration(labelText: tr.studentTitleLabel),
        ),
        const SizedBox(height: Gap.md),
        if (_kind == 'deadline') // p3guides: a saved official deadline
          Align(
            alignment: AlignmentDirectional.centerStart,
            child: Chip(
                avatar: const Icon(Icons.event_rounded, size: 18),
                label: Text(tr.p3gKindDeadline)),
          )
        else
          SegmentedButton<String>(
            segments: [
              ButtonSegment(
                  value: 'assignment', label: Text(tr.studentKindAssignment)),
              ButtonSegment(value: 'exam', label: Text(tr.studentKindExam)),
            ],
            selected: {_kind},
            onSelectionChanged: (s) => setState(() => _kind = s.first),
          ),
        const SizedBox(height: Gap.md),
        ListTile(
          contentPadding: EdgeInsets.zero,
          leading: const Icon(Icons.event_rounded),
          title: Text(_due == null
              ? tr.studentNoDue
              : ld(context, StudentEngine.isoDate(_due!))),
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
      _toast(context, tr.studentTitleRequired);
      return;
    }
    setState(() => _saving = true);
    final body = {
      'title': _title.text.trim(),
      'kind': _kind,
      'due_date': _due == null ? null : StudentEngine.isoDate(_due!),
      'done': widget.existing?['done'] ?? false,
    };
    try {
      final id = widget.existing?['id'];
      if (id is int) {
        await api.updateItem(_assignPath, id, body);
      } else {
        await api.createItem(_assignPath, body);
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

// ======================= CGPA =======================
class _CgpaTab extends StatelessWidget {
  final List<Map<String, dynamic>> courses;
  final Future<void> Function() onChanged;
  final Future<void> Function(BuildContext) onAdd;
  const _CgpaTab(
      {required this.courses, required this.onChanged, required this.onAdd});

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final scheme = Theme.of(context).colorScheme;
    final r = StudentEngine.computeCgpa(courses);
    return Scaffold(
      floatingActionButton: FloatingActionButton.extended(
        onPressed: () => onAdd(context),
        icon: const Icon(Icons.add_rounded),
        label: Text(tr.studentAddCourse),
      ),
      body: RefreshIndicator(
        onRefresh: onChanged,
        child: ListView(
          padding: withNavBarInset(context, const EdgeInsets.fromLTRB(Gap.md, Gap.md, Gap.md, 96)),
          children: [
            // headline CGPA card
            DsHeroCard(padding: const EdgeInsets.all(Gap.lg), child: Column(children: [
                  Text(tr.studentCgpaLabel,
                      style: AType.bodyMedium.copyWith(color: scheme.ds.primaryInk)),
                  const SizedBox(height: Gap.xs),
                  Text(r.honest ? '—' : ld(context, r.cgpaDisplay),
                      style: Theme.of(context).textTheme.displaySmall?.copyWith(
                          color: scheme.ds.primaryInk,
                          fontWeight: FontWeight.w800)),
                  const SizedBox(height: Gap.xs),
                  Text(
                      r.honest
                          ? tr.studentCgpaNoGrade
                          : ld(context, tr.studentCreditsSummary(/* (band, credits) */
                              _bandText(tr, r.classBand), _fmtNum(r.gradedCredits))),
                      textAlign: TextAlign.center,
                      style: AType.bodyMedium.copyWith(color: scheme.ds.primaryInk)),
                ])),
            const SizedBox(height: Gap.md),
            if (courses.isEmpty)
              ListView(shrinkWrap: true, padding: const EdgeInsets.all(Gap.lg), children: [DsEmptyState(icon: Icons.calculate_rounded, title: tr.studentCgpaEmptyTitle, benefit: tr.studentCgpaEmptyBody, actionLabel: tr.studentAddCourse, onAction: () => onAdd(context))])
            else ...[
              // transparent per-course contribution
              for (final c in r.courses)
                Padding(padding: const EdgeInsets.only(bottom: Gap.sm), child: DsCard(padding: EdgeInsets.zero, child: ListTile(
                    title: Text(
                        c.title.isEmpty ? tr.studentUntitled : c.title,
                        maxLines: 1, overflow: TextOverflow.ellipsis),
                    subtitle: Text(ld(context, c.graded
                        ? tr.studentCourseMath(/* (contribution, credit, letter, point) */
                            c.contributionDisplay, _fmtNum(c.credit),
                            c.letter, c.pointDisplay)
                        : tr.studentCourseNoGrade(_fmtNum(c.credit)))),
                    trailing: Row(mainAxisSize: MainAxisSize.min, children: [
                      IconButton(
                        tooltip: AppLocalizations.of(context).edit,
                        icon: const Icon(Icons.edit_rounded),
                        onPressed: () => _edit(context, _rawOf(c)),
                      ),
                      IconButton(
                        tooltip: MaterialLocalizations.of(context).deleteButtonTooltip,
                        icon: const Icon(Icons.delete_outline_rounded),
                        onPressed: () async {
                          if (await _confirmDelete(context, _coursePath, c.id,
                              tr.studentDeleteCourseBody)) {
                            await onChanged();
                          }
                        },
                      ),
                    ]),
                  ))),
              const SizedBox(height: Gap.sm),
              _formulaNote(context, r),
            ],
            const SizedBox(height: Gap.md),
            _scaleTable(context),
          ],
        ),
      ),
    );
  }

  Map<String, dynamic>? _rawOf(CourseRow c) {
    for (final raw in courses) {
      if (raw['id'] == c.id) return raw;
    }
    return null;
  }

  Widget _formulaNote(BuildContext context, CgpaResult r) {
    final tr = AppLocalizations.of(context);
    final scheme = Theme.of(context).colorScheme;
    return Container(
      padding: const EdgeInsets.all(Gap.md),
      decoration: BoxDecoration(
        color: scheme.surfaceContainerHighest,
        borderRadius: BorderRadius.circular(Radii.md),
      ),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Text(tr.studentFormulaTitle,
            style: AType.bodyMedium.copyWith(fontWeight: FontWeight.w700)),
        const SizedBox(height: Gap.xs),
        Text(ld(context, tr.studentFormulaBody(/* (cgpa, credits, quality) */ r.cgpaDisplay,
            _fmtNum(r.gradedCredits), r.qualityPointsDisplay))),
      ]),
    );
  }

  Widget _scaleTable(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final scheme = Theme.of(context).colorScheme;
    return ExpansionTile(
      tilePadding: EdgeInsets.zero,
      title: Text(tr.studentScaleTitle,
          style: AType.bodyMedium.copyWith(fontWeight: FontWeight.w700)),
      subtitle: Text(tr.studentScaleSubtitle,
          style: AType.bodySmall.copyWith(color: scheme.onSurfaceVariant)),
      children: [
        Table(
          border: TableBorder.all(
              color: scheme.outlineVariant, borderRadius: BorderRadius.circular(Radii.xs)),
          columnWidths: const {0: FlexColumnWidth(2), 1: FlexColumnWidth(1), 2: FlexColumnWidth(1.4)},
          children: [
            TableRow(
              decoration: BoxDecoration(color: scheme.surfaceContainerHighest),
              children: [
                _cell(tr.studentScaleMarks, bold: true),
                _cell(tr.studentScaleGrade, bold: true),
                _cell(tr.studentScalePoint, bold: true),
              ],
            ),
            for (final row in StudentEngine.scaleRows)
              TableRow(children: [
                _cell(row.band),
                _cell(row.letter),
                _cell(row.pointDisplay),
              ]),
          ],
        ),
      ],
    );
  }

  Widget _cell(String s, {bool bold = false}) => Padding(
        padding: const EdgeInsets.all(Gap.sm),
        child: Text(s,
            style: AType.bodyMedium.copyWith(
                fontWeight: bold ? FontWeight.w700 : FontWeight.normal)),
      );

  Future<void> _edit(BuildContext context, Map<String, dynamic>? existing) async {
    final changed = await _showCourseEditor(context, existing);
    if (changed == true) await onChanged();
  }
}

Future<bool?> _showCourseEditor(
    BuildContext context, Map<String, dynamic>? existing) {
  return showAppSheet<bool>(
    context: context,
    isScrollControlled: true,
    builder: (_) => _CourseEditor(existing: existing),
  );
}

class _CourseEditor extends StatefulWidget {
  final Map<String, dynamic>? existing;
  const _CourseEditor({this.existing});
  @override
  State<_CourseEditor> createState() => _CourseEditorState();
}

class _CourseEditorState extends State<_CourseEditor> {
  late final TextEditingController _title;
  late final TextEditingController _credit;
  String? _letter;
  bool _saving = false;

  @override
  void initState() {
    super.initState();
    final e = widget.existing;
    _title = TextEditingController(text: (e?['title'] ?? '').toString());
    _credit = TextEditingController(text: (e?['credit'] ?? '').toString());
    final lt = (e?['letter'] ?? '').toString().toUpperCase();
    if (StudentEngine.letters.contains(lt)) _letter = lt;
  }

  @override
  void dispose() {
    _title.dispose();
    _credit.dispose();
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
                ? tr.studentAddCourse
                : tr.studentEditCourse,
            style: Theme.of(context).textTheme.titleLarge),
        const SizedBox(height: Gap.lg),
        TextField(
          controller: _title,
          decoration: InputDecoration(labelText: tr.studentCourseTitleLabel),
        ),
        const SizedBox(height: Gap.md),
        TextField(
          controller: _credit,
          keyboardType: const TextInputType.numberWithOptions(decimal: true),
          decoration: InputDecoration(labelText: tr.studentCreditLabel),
        ),
        const SizedBox(height: Gap.md),
        DropdownButtonFormField<String>(
          initialValue: _letter,
          decoration: InputDecoration(labelText: tr.studentGradeLabel),
          items: [
            for (final l in StudentEngine.letters)
              DropdownMenuItem(
                  value: l,
                  child: Text(ld(context, '$l  ·  ${StudentEngine.pointForLetter(l)}'))),
          ],
          onChanged: (v) => setState(() => _letter = v),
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
    final credit = parseNumInput(_credit.text.trim());
    if (_title.text.trim().isEmpty) {
      _toast(context, tr.studentTitleRequired);
      return;
    }
    if (credit == null || credit <= 0) {
      _toast(context, tr.studentCreditInvalid);
      return;
    }
    setState(() => _saving = true);
    final body = {
      'title': _title.text.trim(),
      'credit': credit,
      'letter': _letter,
    };
    try {
      final id = widget.existing?['id'];
      if (id is int) {
        await api.updateItem(_coursePath, id, body);
      } else {
        await api.createItem(_coursePath, body);
      }
      AdExit.taskDone(AdExitPlacement.studentAfterPractice);
      if (mounted) Navigator.pop(context, true);
    } catch (_) {
      if (mounted) {
        setState(() => _saving = false);
        _toast(context, tr.saveFailed);
      }
    }
  }
}

// ======================= GOALS =======================
class _GoalsTab extends StatelessWidget {
  final List<Map<String, dynamic>> goals;
  final Future<void> Function() onChanged;
  const _GoalsTab({required this.goals, required this.onChanged});

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final scheme = Theme.of(context).colorScheme;
    final p = StudentEngine.goalProgress(goals);
    return Scaffold(
      floatingActionButton: FloatingActionButton.extended(
        onPressed: () => _add(context),
        icon: const Icon(Icons.add_rounded),
        label: Text(tr.studentAddGoal),
      ),
      body: goals.isEmpty
          ? ListView(shrinkWrap: true, padding: const EdgeInsets.all(Gap.lg), children: [DsEmptyState(icon: Icons.checklist_rtl_rounded, title: tr.studentGoalsEmptyTitle, benefit: tr.studentGoalsEmptyBody, actionLabel: tr.studentAddGoal, onAction: () => _add(context))])
          : RefreshIndicator(
              onRefresh: onChanged,
              child: ListView(
                padding: withNavBarInset(context, const EdgeInsets.fromLTRB(Gap.md, Gap.md, Gap.md, 96)),
                children: [
                  DsCard(padding: const EdgeInsets.all(Gap.lg), child: Column(children: [
                        Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Text(ld(context, tr.studentGoalProgress(p.done, p.total)),
                                style: AType.bodyMedium.copyWith(
                                    fontWeight: FontWeight.w700)),
                            Text(ld(context, '${p.percent}%'),
                                style:
                                    AType.bodyMedium.copyWith(color: scheme.primary, fontWeight: FontWeight.w800, fontFeatures: AFonts.tabular)),
                          ],
                        ),
                        const SizedBox(height: Gap.sm),
                        ClipRRect(
                          borderRadius: BorderRadius.circular(Radii.pill),
                          child: LinearProgressIndicator(
                              value: p.total == 0 ? 0 : p.done / p.total,
                              minHeight: 8),
                        ),
                      ])),
                  const SizedBox(height: Gap.sm),
                  for (final g in goals)
                    Padding(padding: const EdgeInsets.only(bottom: Gap.sm), child: DsCard(padding: EdgeInsets.zero, child: ListTile(
                        leading: Checkbox(
                          value: g['done'] == true,
                          onChanged: (_) => _toggle(context, g),
                        ),
                        title: Text(
                          (g['title'] ?? '').toString().isEmpty
                              ? tr.studentUntitled
                              : g['title'].toString(),
                          style: AType.bodyMedium.copyWith(
                            decoration: g['done'] == true
                                ? TextDecoration.lineThrough
                                : TextDecoration.none,
                          ),
                        ),
                        trailing: IconButton(
                          tooltip: MaterialLocalizations.of(context).deleteButtonTooltip,
                          icon: const Icon(Icons.delete_outline_rounded),
                          onPressed: () async {
                            if (await _confirmDelete(context, _goalPath,
                                g['id'], tr.studentDeleteGoalBody)) {
                              await onChanged();
                            }
                          },
                        ),
                      ))),
                ],
              ),
            ),
    );
  }

  Future<void> _toggle(BuildContext context, Map<String, dynamic> g) async {
    final api = context.read<AppState>().api;
    if (g['id'] is! int) return;
    try {
      await api.updateItem(_goalPath, g['id'] as int,
          {'title': g['title'], 'done': g['done'] != true});
      await onChanged();
    } catch (_) {
      if (context.mounted) {
        _toast(context, AppLocalizations.of(context).saveFailed);
      }
    }
  }

  Future<void> _add(BuildContext context) async {
    final tr = AppLocalizations.of(context);
    final api = context.read<AppState>().api;
    final ctrl = TextEditingController();
    final text = await showDialog<String>(
      context: context,
      builder: (ctx) => AlertDialog(
        scrollable: true, // insets: 200% text / keyboard
        title: Text(tr.studentAddGoal),
        content: TextField(
          controller: ctrl,
          autofocus: true,
          decoration: InputDecoration(labelText: tr.studentGoalLabel),
        ),
        actions: [
          TextButton(
              onPressed: () => Navigator.pop(ctx), child: Text(tr.cancel)),
          FilledButton(
              onPressed: () => Navigator.pop(ctx, ctrl.text),
              child: Text(tr.save)),
        ],
      ),
    );
    if (text == null || text.trim().isEmpty) return;
    try {
      await api.createItem(_goalPath, {'title': text.trim(), 'done': false});
      await onChanged();
    } catch (_) {
      if (context.mounted) _toast(context, tr.saveFailed);
    }
  }
}

String _fmtNum(double v) {
  if (v == v.roundToDouble()) return v.toInt().toString();
  return v.toString();
}

String _bandText(AppLocalizations tr, String key) {
  switch (key) {
    case 'outstanding':
      return tr.studentBandOutstanding;
    case 'very_good':
      return tr.studentBandVeryGood;
    case 'satisfactory':
      return tr.studentBandSatisfactory;
    case 'needs_improvement':
      return tr.studentBandNeedsImprovement;
    default:
      return tr.studentCgpaNoGrade;
  }
}
