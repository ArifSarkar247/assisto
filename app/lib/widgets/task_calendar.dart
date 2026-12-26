// task-calendar (REMAINING_WORK new-7; owner yes inbox 031 on mockup 79 "as
// drawn"): the project's tasks on a month or week calendar by DUE date.
//
//   * List | Calendar switch lives on the project page (task_manager_screen);
//     this widget is the Calendar side.
//   * Month: a dot per task due that day (primary = nobody assigned / mine,
//     green = someone on the list is responsible), today ringed, a tap picks
//     the day and its tasks show below. Week: seven rows, each day's tasks.
//   * "New task on <day>" pre-fills the due date. Tasks without a due date
//     stay in the List view (said in the legend line).
//   * Pure UI over the TaskItem list the page already has — no new server
//     call. Strings live in task_manager_model's bilingual table (no Bangla
//     glyphs in this file); digits localized via tmNum / DateFormat(bn).
import 'package:flutter/material.dart';
import 'package:intl/intl.dart' show DateFormat;

import '../ds/ds.dart';
import '../theme.dart';
import 'bn_day_periods.dart' show appDateLocale;
import 'task_manager_model.dart';

enum TaskCalZoom { month, week }

DateTime tcDay(DateTime d) => DateTime(d.year, d.month, d.day);

/// Tasks by their due DAY (local). Tasks without a due date are skipped.
Map<DateTime, List<TaskItem>> tasksByDay(Iterable<TaskItem> tasks) {
  final out = <DateTime, List<TaskItem>>{};
  for (final t in tasks) {
    final d = tmParseDue(t.due);
    if (d == null) continue;
    (out[tcDay(d)] ??= []).add(t);
  }
  return out;
}

/// The 42 cells (6 weeks, Saturday first — the Bangladesh week) of [month].
List<DateTime> monthCells(DateTime month) {
  final first = DateTime(month.year, month.month, 1);
  // DateTime.weekday: Mon=1 .. Sun=7; Saturday-first offset:
  final offset = (first.weekday + 1) % 7; // Sat->0, Sun->1, ... Fri->6
  final start = first.subtract(Duration(days: offset));
  return [for (var i = 0; i < 42; i++) DateTime(start.year, start.month, start.day + i)];
}

/// The Saturday-first week containing [d].
List<DateTime> weekDays(DateTime d) {
  final day = tcDay(d);
  final offset = (day.weekday + 1) % 7;
  final start = day.subtract(Duration(days: offset));
  return [for (var i = 0; i < 7; i++) DateTime(start.year, start.month, start.day + i)];
}

class TaskCalendarView extends StatefulWidget {
  final List<TaskItem> tasks;
  final DateTime now;
  final void Function(TaskItem task) onOpen;
  final void Function(DateTime day) onNewOn;
  const TaskCalendarView({
    super.key,
    required this.tasks,
    required this.now,
    required this.onOpen,
    required this.onNewOn,
  });

  @override
  State<TaskCalendarView> createState() => _TaskCalendarViewState();
}

class _TaskCalendarViewState extends State<TaskCalendarView> {
  TaskCalZoom _zoom = TaskCalZoom.month;
  late DateTime _anchor = tcDay(widget.now);
  late DateTime _selected = tcDay(widget.now);

  void _shift(int dir) => setState(() {
        _anchor = _zoom == TaskCalZoom.month
            ? DateTime(_anchor.year, _anchor.month + dir, 1)
            : _anchor.add(Duration(days: 7 * dir));
      });

  @override
  Widget build(BuildContext context) {
    final byDay = tasksByDay(widget.tasks);
    final dayTasks = byDay[_selected] ?? const <TaskItem>[];
    final loc = appDateLocale(context);
    return ListView(
      key: const ValueKey('tm-calendar'),
      padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.sm, Gap.lg, 120),
      children: [
        Row(children: [
          Expanded(
            child: Text(
              _zoom == TaskCalZoom.month
                  ? DateFormat.yMMMM(loc).format(_anchor)
                  : tmStr(context, 'tmCalThisWeek'),
              style: AType.titleMedium.copyWith(fontWeight: FontWeight.w700),
            ),
          ),
          IconButton(
              key: const ValueKey('tm-cal-prev'),
              tooltip: tmStr(context, 'tmCalPrev'),
              onPressed: () => _shift(-1),
              icon: const Icon(Icons.chevron_left_rounded)),
          IconButton(
              key: const ValueKey('tm-cal-next'),
              tooltip: tmStr(context, 'tmCalNext'),
              onPressed: () => _shift(1),
              icon: const Icon(Icons.chevron_right_rounded)),
        ]),
        Wrap(spacing: Gap.sm, children: [
          ChoiceChip(
            key: const ValueKey('tm-cal-month'),
            label: Text(tmStr(context, 'tmCalMonth')),
            selected: _zoom == TaskCalZoom.month,
            onSelected: (_) => setState(() => _zoom = TaskCalZoom.month),
          ),
          ChoiceChip(
            key: const ValueKey('tm-cal-week'),
            label: Text(tmStr(context, 'tmCalWeek')),
            selected: _zoom == TaskCalZoom.week,
            onSelected: (_) => setState(() {
              _zoom = TaskCalZoom.week;
              _anchor = _selected;
            }),
          ),
        ]),
        const SizedBox(height: Gap.sm),
        if (_zoom == TaskCalZoom.month) ...[
          _month(context, byDay, loc),
          const SizedBox(height: Gap.md),
          Text(
            '${DateFormat.MMMMEEEEd(loc).format(_selected)} — '
            '${tmStrNum(context, 'tmCalTasksN', dayTasks.length)}',
            key: const ValueKey('tm-cal-day-title'),
            style: AType.titleSmall.copyWith(fontWeight: FontWeight.w700),
          ),
          const SizedBox(height: Gap.xs),
          if (dayTasks.isEmpty)
            Padding(
              padding: const EdgeInsets.symmetric(vertical: Gap.sm),
              child: Text(tmStr(context, 'tmCalNoTasks'),
                  style: AType.bodyMedium.copyWith(color: Theme.of(context).colorScheme.ds.muted)),
            )
          else
            for (final t in dayTasks) _taskRow(context, t),
          const SizedBox(height: Gap.sm),
          Text(tmStr(context, 'tmCalLegend'),
              style: AType.bodySmall.copyWith(color: Theme.of(context).colorScheme.ds.muted)),
          const SizedBox(height: Gap.md),
          DsButton(
            key: const ValueKey('tm-cal-new-on-day'),
            label: tmStrName(context, 'tmCalNewOn', DateFormat.MMMd(loc).format(_selected)),
            icon: Icons.add_rounded,
            expand: true,
            onPressed: () => widget.onNewOn(_selected),
          ),
        ] else
          _week(context, byDay, loc),
      ],
    );
  }

  Widget _month(BuildContext context, Map<DateTime, List<TaskItem>> byDay, String loc) {
    final scheme = Theme.of(context).colorScheme;
    final cells = monthCells(_anchor);
    final today = tcDay(widget.now);
    final heads = [for (var i = 0; i < 7; i++) DateFormat.E(loc).format(cells[i])];
    return DsCard(
      padding: const EdgeInsets.all(Gap.sm),
      child: Column(children: [
        Row(children: [
          for (final h in heads)
            Expanded(
                child: Text(h,
                    textAlign: TextAlign.center,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: AType.labelSmall.copyWith(color: scheme.ds.muted))),
        ]),
        for (var r = 0; r < 6; r++)
          Row(children: [
            for (var k = 0; k < 7; k++)
              Expanded(child: _cell(context, cells[r * 7 + k], byDay, today)),
          ]),
      ]),
    );
  }

  Widget _cell(BuildContext context, DateTime d, Map<DateTime, List<TaskItem>> byDay, DateTime today) {
    final scheme = Theme.of(context).colorScheme;
    final inMonth = d.month == _anchor.month;
    final sel = d == _selected;
    final isToday = d == today;
    final list = byDay[d] ?? const <TaskItem>[];
    return InkWell(
      key: ValueKey('tm-cal-day-${d.year}-${d.month}-${d.day}'),
      borderRadius: BorderRadius.circular(Radii.md),
      onTap: () => setState(() {
        _selected = d;
        if (!inMonth) _anchor = DateTime(d.year, d.month, 1);
      }),
      child: SizedBox(
        height: 48,
        child: Column(mainAxisAlignment: MainAxisAlignment.center, children: [
          Container(
            width: 30,
            height: 26,
            alignment: Alignment.center,
            decoration: BoxDecoration(
              color: sel ? scheme.primary : null,
              border: isToday && !sel ? Border.all(color: scheme.primary) : null,
              borderRadius: BorderRadius.circular(13),
            ),
            child: Text(tmNum(context, d.day),
                style: AType.bodySmall.copyWith(
                    color: sel ? scheme.onPrimary : (inMonth ? scheme.onSurface : scheme.ds.muted),
                    fontWeight: sel ? FontWeight.w700 : null)),
          ),
          const SizedBox(height: 2),
          Row(mainAxisAlignment: MainAxisAlignment.center, children: [
            for (final t in list.take(3))
              Container(
                width: 5,
                height: 5,
                margin: const EdgeInsets.symmetric(horizontal: 1),
                decoration: BoxDecoration(
                    color: t.assignee.trim().isEmpty ? scheme.primary : Brand.success,
                    shape: BoxShape.circle),
              ),
          ]),
        ]),
      ),
    );
  }

  Widget _week(BuildContext context, Map<DateTime, List<TaskItem>> byDay, String loc) {
    final days = weekDays(_anchor);
    final scheme = Theme.of(context).colorScheme;
    return Column(children: [
      for (final d in days)
        Padding(
          padding: const EdgeInsets.only(bottom: Gap.sm),
          child: DsCard(
            key: ValueKey('tm-cal-week-${d.year}-${d.month}-${d.day}'),
            padding: const EdgeInsets.all(Gap.md),
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text(DateFormat.MMMEd(loc).format(d),
                  style: AType.titleSmall.copyWith(fontWeight: FontWeight.w700)),
              const SizedBox(height: Gap.xs),
              if ((byDay[d] ?? const []).isEmpty)
                Text(tmStr(context, 'tmCalNoTasks'),
                    style: AType.bodyMedium.copyWith(color: scheme.ds.muted))
              else
                for (final t in byDay[d]!) _taskRow(context, t, dense: true),
            ]),
          ),
        ),
    ]);
  }

  Widget _taskRow(BuildContext context, TaskItem t, {bool dense = false}) {
    final scheme = Theme.of(context).colorScheme;
    final done = t.status == kStatusDone;
    return ListTile(
      key: ValueKey('tm-cal-task-${t.id ?? t.title}'),
      contentPadding: EdgeInsets.zero,
      dense: dense,
      onTap: () => widget.onOpen(t),
      leading: Icon(done ? Icons.check_circle_rounded : Icons.radio_button_unchecked_rounded,
          color: done ? Brand.success : scheme.primary),
      title: Text(t.title,
          maxLines: 2,
          overflow: TextOverflow.ellipsis,
          style: done ? AType.bodyLarge.copyWith(decoration: TextDecoration.lineThrough) : null),
      subtitle: Text(t.assignee.trim().isEmpty ? statusLabel(context, t.status)
          : '${statusLabel(context, t.status)} · ${t.assignee}'),
    );
  }
}
