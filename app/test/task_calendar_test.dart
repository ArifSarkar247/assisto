// task-calendar (mockup 79, owner yes inbox 031): month / week calendar of a
// project's tasks by due date.
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/theme.dart';
import 'package:assisto/widgets/task_calendar.dart';
import 'package:assisto/widgets/task_manager_model.dart';

Widget _app(Widget home, {String lang = 'en', bool dark = false, double scale = 1}) => MaterialApp(
      locale: Locale(lang),
      supportedLocales: AppLocalizations.supportedLocales,
      localizationsDelegates: const [
        AppLocalizations.delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      theme: AssistoTheme.light,
      darkTheme: AssistoTheme.dark,
      themeMode: dark ? ThemeMode.dark : ThemeMode.light,
      builder: (ctx, w) =>
          MediaQuery(data: MediaQuery.of(ctx).copyWith(textScaler: TextScaler.linear(scale)), child: w!),
      home: Scaffold(body: home),
    );

final _now = DateTime(2027, 1, 8, 10); // a Friday
List<TaskItem> _tasks() => [
      TaskItem(id: 1, title: 'Book the van', due: '2027-01-08T00:00:00', status: kStatusDoing),
      TaskItem(id: 2, title: 'Hand over keys', due: '2027-01-08T15:00:00', assignee: 'Rina'),
      TaskItem(id: 3, title: 'Tell the landlord', due: '2027-01-05'),
      TaskItem(id: 4, title: 'No date task'),
    ];

void main() {
  test('month cells start on Saturday and cover the month', () {
    final cells = monthCells(DateTime(2027, 1, 1));
    expect(cells.length, 42);
    expect(cells.first.weekday, DateTime.saturday);
    expect(cells.contains(DateTime(2027, 1, 1)), isTrue);
    expect(cells.contains(DateTime(2027, 1, 31)), isTrue);
    expect(weekDays(DateTime(2027, 1, 8)).first, DateTime(2027, 1, 2));
  });

  test('tasks group by due day; tasks without a date are skipped', () {
    final m = tasksByDay(_tasks());
    expect(m[DateTime(2027, 1, 8)]!.length, 2);
    expect(m[DateTime(2027, 1, 5)]!.single.title, 'Tell the landlord');
    expect(m.values.expand((x) => x).any((t) => t.title == 'No date task'), isFalse);
  });

  testWidgets('pick a day, open a task, new task on that day, week view', (tester) async {
    await tester.binding.setSurfaceSize(const Size(360, 900));
    addTearDown(() => tester.binding.setSurfaceSize(null));
    TaskItem? opened;
    DateTime? newOn;
    await tester.pumpWidget(_app(TaskCalendarView(
        tasks: _tasks(), now: _now, onOpen: (t) => opened = t, onNewOn: (d) => newOn = d)));
    await tester.pumpAndSettle();
    expect(find.text('Book the van'), findsOneWidget); // today = 8 Jan selected
    expect(find.text('Hand over keys'), findsOneWidget);
    await tester.tap(find.byKey(const ValueKey('tm-cal-day-2027-1-5')));
    await tester.pumpAndSettle();
    expect(find.text('Tell the landlord'), findsOneWidget);
    expect(find.text('Book the van'), findsNothing);
    await tester.tap(find.text('Tell the landlord'));
    expect(opened?.id, 3);
    await tester.ensureVisible(find.byKey(const ValueKey('tm-cal-new-on-day')));
    await tester.tap(find.byKey(const ValueKey('tm-cal-new-on-day')));
    expect(newOn, DateTime(2027, 1, 5));
    await tester.tap(find.byKey(const ValueKey('tm-cal-week')));
    await tester.pumpAndSettle();
    expect(find.byKey(const ValueKey('tm-cal-week-2027-1-5')), findsOneWidget);
    expect(find.text('Tell the landlord'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets('Bangla, dark, 200% text: no overflow, Bangla digits', (tester) async {
    await tester.binding.setSurfaceSize(const Size(360, 1400));
    addTearDown(() => tester.binding.setSurfaceSize(null));
    await tester.pumpWidget(_app(
        TaskCalendarView(tasks: _tasks(), now: _now, onOpen: (_) {}, onNewOn: (_) {}),
        lang: 'bn', dark: true, scale: 2));
    await tester.pumpAndSettle();
    expect(tester.takeException(), isNull);
    final title = tester.widget<Text>(find.byKey(const ValueKey('tm-cal-day-title'))).data!;
    expect(RegExp(r'[0-9]').hasMatch(title), isFalse, reason: title);
  });
}
