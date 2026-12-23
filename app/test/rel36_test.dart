// rel36 (board row 36: Task manager, cost-time estimator, AI daily planner) —
// reliability fixes, proven without a network:
//   * the task editor edits a COPY: an offline / failed edit never looks
//     saved (the board keeps the saved title) and Retry saves it once;
//   * marking a repeating task Done FROM THE FORM spawns exactly one next
//     occurrence; a failed copy keeps the task saved and Retry creates only
//     the copy;
//   * a date-only due (00:00) is not overdue until its day ends;
//   * monthly repeats keep their anchor day (31 Jan -> 28 Feb -> 31 Mar);
//   * the estimator reads Bangla digits (was ৳0) and a double-tapped Save
//     creates one saved estimate.
import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:assisto/api.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/models.dart';
import 'package:assisto/screens/cost_estimator_screen.dart';
import 'package:assisto/screens/task_manager_screen.dart';
import 'package:assisto/state.dart';
import 'package:assisto/theme.dart';
import 'package:assisto/widgets/task_manager_model.dart';

import 'fake_api.dart';

String _two(int v) => v.toString().padLeft(2, '0');
String _day(DateTime d) => '${d.year}-${_two(d.month)}-${_two(d.day)}';

/// A small in-memory server for the two task collections + the estimator.
class _Api extends FakeApi {
  _Api() : super(mode: FakeMode.data, lang: 'en');

  final rows = <String, List<Map<String, dynamic>>>{
    'tasks_projects': [],
    'tasks_items': [],
    'estimate/projects': [],
  };
  bool failUpdates = false;
  bool failCreates = false;
  Completer<void>? createGate; // holds a create open (double-tap test)
  final creates = <String>[];
  final updates = <Map<String, dynamic>>[];
  var _id = 100;

  @override
  Future<List<Map<String, dynamic>>> listItems(String path) async {
    final r = rows[path];
    if (r == null) return super.listItems(path);
    return [for (final x in r) Map<String, dynamic>.from(x)];
  }

  @override
  Future<Map<String, dynamic>> createItem(String path, Map<String, dynamic> body) async {
    final r = rows[path];
    if (r == null) return super.createItem(path, body);
    if (createGate != null) await createGate!.future;
    if (failCreates) throw Exception('offline');
    creates.add(path);
    final row = {...body, 'id': ++_id};
    r.add(row);
    return Map<String, dynamic>.from(row);
  }

  @override
  Future<void> updateItem(String path, int id, Map<String, dynamic> body) async {
    final r = rows[path];
    if (r == null) return super.updateItem(path, id, body);
    if (failUpdates) throw Exception('offline');
    updates.add({...body, 'id': id});
    final i = r.indexWhere((x) => x['id'] == id);
    if (i >= 0) r[i] = {...r[i], ...body, 'id': id};
  }

  @override
  Future<Map<String, dynamic>> getJson(String path) async {
    if (path == '/tasks/shared') return {'lists': []};
    return super.getJson(path);
  }

  List<Map<String, dynamic>> get tasks => rows['tasks_items']!;
}

AppState _stub(ApiClient api) {
  final s = AppState();
  s.api = api;
  s.user = AppUser(
      id: 1, name: 'Arif', phone: '01700000000', email: '', autonomyLevel: 2, language: 'en');
  s.locale = const Locale('en');
  s.loading = false;
  return s;
}

Widget _app(AppState s, Widget home) => ChangeNotifierProvider<AppState>.value(
      value: s,
      child: MaterialApp(
        locale: const Locale('en'),
        supportedLocales: AppLocalizations.supportedLocales,
        localizationsDelegates: const [
          AppLocalizations.delegate,
          GlobalMaterialLocalizations.delegate,
          GlobalWidgetsLocalizations.delegate,
          GlobalCupertinoLocalizations.delegate,
        ],
        theme: AssistoTheme.light,
        home: home,
      ),
    );

Future<void> _settle(WidgetTester tester, [int n = 10]) async {
  for (var i = 0; i < n; i++) {
    await tester.pump(const Duration(milliseconds: 100));
  }
}

Future<void> _tapKey(WidgetTester tester, String key) async {
  final f = find.byKey(ValueKey(key));
  expect(f, findsOneWidget, reason: key);
  await tester.ensureVisible(f);
  await tester.pump();
  await tester.tap(f, warnIfMissed: false);
  await _settle(tester);
}

final AppLocalizations _en = lookupAppLocalizations(const Locale('en'));

void main() {
  setUp(() => SharedPreferences.setMockInitialValues({}));

  group('task model', () {
    test('copy keeps the id and every field', () {
      final t = TaskItem(
          id: 7,
          projectId: 3,
          title: 'Rent',
          description: 'Flat',
          assignee: 'Karim',
          status: kStatusDoing,
          priority: kPriorityUrgent,
          due: '2027-01-31T10:00',
          progress: 40,
          repeat: 'monthly',
          estMin: 60,
          assigneeUid: 9,
          repeatDay: 31);
      final c = t.copy();
      expect(identical(c, t), isFalse);
      expect(c.toJson(), t.toJson());
      expect(c.id, 7);
      c.title = 'Changed';
      expect(t.title, 'Rent');
    });

    test('a date-only due is not overdue until its day ends', () {
      final t = TaskItem(title: 'Bazar', due: '2026-11-03T00:00:00.000');
      expect(isOverdue(t, DateTime(2026, 11, 3, 9)), isFalse);
      expect(isOverdue(t, DateTime(2026, 11, 3, 23, 59, 59)), isFalse);
      expect(isOverdue(t, DateTime(2026, 11, 4)), isTrue);
      expect(isOverdue(TaskItem(title: 'd', due: '2026-11-03'), DateTime(2026, 11, 3, 20)), isFalse);
      // a timed due keeps its own moment
      expect(isOverdue(TaskItem(title: 'x', due: '2026-11-03T08:30'), DateTime(2026, 11, 3, 9)), isTrue);
      expect(isOverdue(TaskItem(title: 'x', due: '2026-11-02'), DateTime(2026, 11, 3, 9)), isTrue);
      expect(
          ProgressSummary.of([t, TaskItem(title: 'y', due: '2026-11-03T08:00')], DateTime(2026, 11, 3, 9))
              .overdue,
          1);
    });

    test('a daily date-only task done late spawns today (not overdue)', () {
      final t = TaskItem(id: 3, title: 'Bazar', repeat: 'daily', due: '2026-11-02T00:00:00.000',
          status: kStatusDone);
      final n = spawnNext(t, DateTime(2026, 11, 3, 9))!;
      expect(n.due, '2026-11-03T00:00');
      expect(isOverdue(n, DateTime(2026, 11, 3, 9)), isFalse);
    });

    test('monthly keeps its anchor day: 31 Jan -> 28 Feb -> 31 Mar -> 30 Apr', () {
      final jan = TaskItem(id: 1, title: 'Rent', repeat: 'monthly', due: '2027-01-31T10:00',
          status: kStatusDone);
      final feb = spawnNext(jan, DateTime(2027, 1, 31, 11))!;
      expect(feb.due, '2027-02-28T10:00');
      expect(feb.repeatDay, 31);
      final mar = spawnNext(feb..status = kStatusDone, DateTime(2027, 2, 28, 11))!;
      expect(mar.due, '2027-03-31T10:00');
      final apr = spawnNext(mar..status = kStatusDone, DateTime(2027, 3, 31, 11))!;
      expect(apr.due, '2027-04-30T10:00');
      expect(nextDue('2027-02-28T10:00', 'monthly'), '2027-03-28T10:00');
      expect(nextDue('2027-02-28T10:00', 'monthly', 31), '2027-03-31T10:00');
    });

    test('repeat_day round-trips through json', () {
      final j = TaskItem(title: 'Rent', repeat: 'monthly', due: '2027-02-28T10:00', repeatDay: 31)
          .toJson();
      expect(j['repeat_day'], 31);
      expect(TaskItem.fromJson({...j, 'id': 5}).repeatDay, 31);
      expect(TaskItem.fromJson({'title': 'x', 'repeat_day': 40}).repeatDay, isNull);
      expect(TaskItem.fromJson({'title': 'x', 'repeat_day': '12'}).repeatDay, 12);
      expect(kMaxTitleLen, 200);
      expect(kMaxDescLen, 4000);
    });
  });

  group('estimator number parsing', () {
    test('Bangla digits, commas and Tk read; garbage and negatives are 0', () {
      expect(ceToPoisha('১২৫০'), 125000); // 1250
      expect(ceToPoisha('1,250.50'), 125050);
      expect(ceToPoisha('Tk 99'), 9900);
      expect(ceToPoisha('-5'), 0);
      expect(ceToPoisha('abc'), 0);
      expect(ceToPoisha(''), 0);
      expect(ceToQty('২.৫'), 2.5); // 2.5
      expect(ceToQty('-1'), 0);
      expect(ceToInt('৩০'), 30); // 30
      expect(ceToInt('12.9'), 12);
      expect(ceToInt(null), 0);
    });
  });

  group('task manager screen', () {
    late _Api api;
    late String today;

    setUp(() {
      api = _Api();
      today = '${_day(DateTime.now())}T00:00:00.000';
      api.rows['tasks_projects']!.add({'id': 1, 'name': 'Shop'});
      api.tasks.add({
        'id': 10, 'project_id': 1, 'title': 'Old title', 'status': kStatusTodo,
        'priority': kPriorityNormal, 'due': today, 'repeat': 'daily', 'progress': 0,
      });
    });

    Future<void> openBoard(WidgetTester tester) async {
      tester.view.physicalSize = const Size(1000, 2400);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.reset);
      await tester.pumpWidget(_app(_stub(api), const TaskManagerScreen()));
      await _settle(tester);
      await _tapKey(tester, 'tm-project-1');
      expect(find.byKey(const ValueKey('tm-task-10')), findsOneWidget);
    }

    testWidgets('date-only due today: no overdue chip', (tester) async {
      await openBoard(tester);
      expect(find.byKey(const ValueKey('tm-overdue-10')), findsNothing);
    });

    testWidgets('offline edit is not faked; Retry saves it once', (tester) async {
      await openBoard(tester);
      api.failUpdates = true;
      await _tapKey(tester, 'tm-task-10');
      await tester.enterText(find.byKey(const ValueKey('tm-edit-title')), 'New title');
      await _tapKey(tester, 'tm-edit-save');
      expect(find.text(_en.lbWTmNotSaved), findsOneWidget);
      final tile = find.byKey(const ValueKey('tm-task-10'));
      expect(find.descendant(of: tile, matching: find.text('Old title')), findsOneWidget);
      expect(find.descendant(of: tile, matching: find.text('New title')), findsNothing);
      expect(api.updates, isEmpty);
      api.failUpdates = false;
      await tester.tap(find.text(_en.retry).last);
      await _settle(tester);
      expect(api.updates.length, 1);
      expect(api.tasks.single['title'], 'New title');
      expect(find.descendant(of: tile, matching: find.text('New title')), findsOneWidget);
    });

    testWidgets('Done from the form spawns exactly one next occurrence', (tester) async {
      await openBoard(tester);
      await _tapKey(tester, 'tm-task-10');
      await _tapKey(tester, 'tm-status-done');
      await _tapKey(tester, 'tm-edit-save');
      expect(api.updates.single['status'], kStatusDone);
      expect(api.creates, ['tasks_items']);
      final next = api.tasks.where((t) => t['id'] != 10).single;
      final tomorrow = DateTime.now().add(const Duration(days: 1));
      expect('${next['due']}', startsWith(_day(tomorrow)));
      expect(next['status'], kStatusTodo);
      expect(next['title'], 'Old title');
    });

    testWidgets('a failed next copy keeps the task saved; Retry creates only the copy',
        (tester) async {
      await openBoard(tester);
      api.failCreates = true;
      await _tapKey(tester, 'tm-task-10');
      await _tapKey(tester, 'tm-status-done');
      await _tapKey(tester, 'tm-edit-save');
      expect(api.updates.length, 1); // the task itself IS saved
      expect(api.tasks.length, 1);
      expect(find.text(_en.lbWTmNotSaved), findsOneWidget);
      api.failCreates = false;
      await tester.tap(find.text(_en.retry).last);
      await _settle(tester);
      expect(api.updates.length, 1); // not re-sent
      expect(api.creates, ['tasks_items']);
      expect(api.tasks.length, 2);
    });
  });

  group('estimator screen', () {
    testWidgets('Bangla digits total; a double-tapped Save makes ONE estimate', (tester) async {
      tester.view.physicalSize = const Size(800, 4000);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.reset);
      final api = _Api();
      await tester.pumpWidget(_app(_stub(api), const CostEstimatorScreen()));
      await _settle(tester);
      await tester.enterText(find.byKey(const ValueKey('ce-item-1')), 'Paint');
      await tester.enterText(find.byKey(const ValueKey('ce-qty-1')), '২'); // 2
      await tester.enterText(find.byKey(const ValueKey('ce-unit-1')), '৬২৫'); // 625
      await _settle(tester, 3);
      expect(
          find.descendant(
              of: find.byKey(const ValueKey('ce-total')), matching: find.text('৳1,250.00')),
          findsOneWidget);
      api.createGate = Completer<void>();
      final save = find.byKey(const ValueKey('ce-save'));
      await tester.ensureVisible(save);
      await tester.tap(save, warnIfMissed: false);
      await tester.pump(const Duration(milliseconds: 60));
      await tester.tap(save, warnIfMissed: false);
      await tester.pump(const Duration(milliseconds: 60));
      api.createGate!.complete();
      api.createGate = null;
      await _settle(tester);
      expect(api.rows['estimate/projects']!.length, 1);
      // Save again edits the SAME estimate
      await tester.tap(save, warnIfMissed: false);
      await _settle(tester);
      expect(api.rows['estimate/projects']!.length, 1);
    });
  });
}
