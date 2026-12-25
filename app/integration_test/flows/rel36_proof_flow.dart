// rel36 (board row 36: Task manager, cost-time estimator, AI daily planner) —
// emulator E2E proof of the reliability fixes. Run by e2e.yml with the
// seed_rel36 seed (after seed_reality + seed_e2e): flags task_manager,
// ai_daily_planner, cost_estimator for A; A's task / estimate rows from
// earlier runs removed; planner prefs = the whole day; ONE open urgent task
// "দোকানের ভাড়া দেওয়া — জরুরি কাজ" (no project, no due). The REAL app against
// the REAL server, in Bangla; every result is read back from the server.
//
//   r36_1  a new list + a daily task due TODAY (date only, from the date
//          picker) -> no "মেয়াদ পেরিয়েছে" chip (bug: a date-only due read as
//          00:00 and was overdue all day); Done from the edit form -> the
//          server has exactly ONE next occurrence, due tomorrow (bug: the
//          form mutated the live task, so "became done" was never seen and
//          no copy was made)
//   r36_2  no network -> edit a task's title -> the honest "সংরক্ষণ হয়নি"
//          snackbar; the board, the saved cache and the reopened board keep
//          the OLD title (bug: the edit looked saved, then vanished); back
//          online the server still has the old title -> Retry -> saved once,
//          the board shows the new title
//   r36_3  estimator with Bangla digits -> the right ৳ total (bug: ৳০.০০);
//          Save tapped twice fast -> exactly ONE saved estimate on the server
//          (bug: two); the planner shows the seeded urgent task with no
//          server error; Bangla at 200 % text: estimator + planner, no overflow
//   r36_4  nai-3 contract analyzer AI read (seed: flag + test credits for A;
//          the CI fake AI answers): a Bangla contract -> the free rule scan ->
//          the AI card quotes FIRST (the dialog shows the server's price in
//          Bangla digits) -> confirm -> the answer starts with the "not legal
//          advice" line + a summary, charged EXACTLY the shown price; a CUT
//          answer -> whole sentences only, "no credits were used", balance
//          unchanged -> Continue at the price the message named -> the rest,
//          charged exactly that once. (The card is behind the key-seam gate
//          until the owner's yes; the flow opens the gate in-process.)
import 'dart:io';

import 'package:assisto/api.dart';
import 'package:assisto/config.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/feature_gates.dart' show debugShowKeySeams;
import 'package:assisto/screens/contract_analyzer_screen.dart';
import 'package:assisto/screens/cost_estimator_screen.dart';
import 'package:assisto/screens/day_planner_screen.dart';
import 'package:assisto/screens/task_manager_screen.dart';
import 'package:assisto/state.dart' show Settings;
import 'package:assisto/widgets/task_manager_model.dart' show tmStr;
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import '../support/harness.dart';

// the seed's constant (backend/ci_e2e/management/commands/seed_rel36.py)
const _seedTitle = 'দোকানের ভাড়া দেওয়া — জরুরি কাজ';

final _tag = DateTime.now().millisecondsSinceEpoch % 100000;
final AppLocalizations _bn = lookupAppLocalizations(const Locale('bn'));

Finder _sees(String s) => find.byWidgetPredicate((w) =>
    (w is Text && (w.data ?? w.textSpan?.toPlainText() ?? '').contains(s)) ||
    (w is RichText && w.text.toPlainText().contains(s)) ||
    (w is EditableText && w.controller.text.contains(s)));

const _bnDigits = ['০', '১', '২', '৩', '৪', '৫', '৬', '৭', '৮', '৯'];
String _bnNum(String s) {
  var o = s;
  for (var i = 0; i < 10; i++) {
    o = o.replaceAll('$i', _bnDigits[i]);
  }
  return o;
}

String _two(int v) => v.toString().padLeft(2, '0');
String _day(DateTime d) => '${d.year}-${_two(d.month)}-${_two(d.day)}';

ApiClient _apiA(RFlow f) => ApiClient.detached(f.app.api.token ?? '')..lang = 'bn';

/// A Task manager string in the app's current (Bangla) locale.
String _tm(RFlow f, String key) => tmStr(f.tester.element(find.byType(Scaffold).last), key);

Future<void> _bangla(RFlow f) async {
  if (f.app.locale?.languageCode != 'bn') {
    await f.net(() => f.app.setLocale(const Locale('bn'), syncServer: false));
    await f.pumpFor(const Duration(seconds: 2));
  }
}

Future<void> _english(RFlow f) async {
  f.tester.platformDispatcher.clearTextScaleFactorTestValue();
  await f.backToHome();
  await f.net(() => f.app.setLocale(const Locale('en'), syncServer: false));
  await f.pumpFor(const Duration(seconds: 2));
}

/// The app's own HTTP since [mark]: a 5xx is a failure; other 4xx are noted.
void _noServerError(RFlow f, int mark, String where) {
  final hits = f.h.recorder.hits.skip(mark).toList();
  final bad = hits.where((x) => x.status >= 500).toList();
  if (bad.isNotEmpty) {
    throw TestFailure('$where: server error ${bad.map((x) => '${x.method} ${x.path} ${x.status}').join(', ')}');
  }
  final four = hits.where((x) => x.status >= 400).map((x) => '${x.path} ${x.status}').toSet();
  if (four.isNotEmpty) f.note('$where 4xx: ${four.join(', ')}');
}

Future<bool> _reachable() async {
  final hc = HttpClient()..connectionTimeout = const Duration(seconds: 3);
  try {
    final req = await hc.getUrl(Uri.parse('${AppConfig.apiBase}/api/v1/features?fv=2'))
        .timeout(const Duration(seconds: 4));
    final res = await req.close().timeout(const Duration(seconds: 4));
    await res.drain<void>().timeout(const Duration(seconds: 4));
    return true;
  } catch (_) {
    return false;
  } finally {
    hc.close(force: true);
  }
}

/// CI host (tools/reality/run_flows.sh) blocks / unblocks the test backend.
Future<void> _net(RFlow f, String arg) async {
  final file = 'r36_netspeed_${arg}_${_tag}_${DateTime.now().millisecondsSinceEpoch % 100000}';
  final d = await f.tester.runAsync(() => f.h.outDir());
  final ack = File('${d!.path}/acks/$file');
  // ignore: avoid_print
  print('REALITY_NETSPEED $arg $file');
  final end = DateTime.now().add(const Duration(seconds: 40));
  while (DateTime.now().isBefore(end)) {
    await f.tester.pump(const Duration(milliseconds: 250));
    if (await f.tester.runAsync(() => ack.exists()) == true) break;
  }
  final off = arg == 'block';
  await f.eventually(off ? 'the backend is UNREACHABLE' : 'the backend answers again',
      () async => (await _reachable()) != off,
      seconds: off ? 30 : 60);
}

Future<void> _online(RFlow f) async {
  if (!await f.net(_reachable)) await _net(f, 'unblock');
}

Future<List<Map<String, dynamic>>> _tasksTitled(ApiClient api, String title) async =>
    (await api.listItems('tasks_items')).where((r) => '${r['title']}' == title).toList();

/// Open the Task manager and the list [pid]; returns once the board is up.
Future<void> _openList(RFlow f, int pid) async {
  await f.pushScreen(const TaskManagerScreen(), settleSeconds: 4);
  final card = find.byKey(ValueKey('tm-project-$pid'));
  await f.scrollToBuilt(card, seconds: 20, what: 'the list card');
  await f.tap(card, settleSeconds: 3);
  await f.waitFor(find.byKey(const ValueKey('tm-new-task')), seconds: 15, what: 'the list board');
}

void registerRel36ProofFlows() {
  // ------------------------------------------------------------ r36_1
  realityFlow('r36_1_task_edit_done_repeat_spawns_bn', 'Task manager',
      'New list + daily task due today (date only) -> no overdue chip; Done from the edit form -> exactly one next occurrence on the server, due tomorrow',
      (f) async {
    await f.home();
    await _online(f);
    await _bangla(f);
    final api = _apiA(f);
    final mark = f.httpMark;
    final listName = 'দোকানের কাজ $_tag';
    final title = 'বাজার করা $_tag';
    final today = _day(DateTime.now());
    late int pid, tid;
    await f.step('create a new list in Bangla', () async {
      await f.pushScreen(const TaskManagerScreen(), settleSeconds: 4);
      final fab = find.byKey(const ValueKey('tm-new-project'));
      if (fab.evaluate().isNotEmpty) {
        await f.tap(fab, settleSeconds: 2);
      } else {
        await f.tap(find.text(_tm(f, 'tmCreateFirstProject')).first, settleSeconds: 2);
      }
      await f.enter(listName, field: find.byKey(const ValueKey('tm-proj-name')));
      await f.tap(find.byKey(const ValueKey('tm-proj-save')), settleSeconds: 3);
      await f.eventually('the list is on the server', () async {
        final rows = await api.listItems('tasks_projects');
        final row = rows.where((r) => '${r['name']}' == listName).toList();
        if (row.length != 1) return false;
        pid = (row.single['id'] as num).toInt();
        return true;
      });
      final card = find.byKey(ValueKey('tm-project-$pid'));
      await f.scrollToBuilt(card, what: 'the new list card');
      await f.tap(card, settleSeconds: 3);
      await f.waitFor(find.byKey(const ValueKey('tm-new-task')), what: 'the list board');
    });
    await f.step('a daily task due TODAY (date only, from the date picker)', () async {
      await f.tap(find.byKey(const ValueKey('tm-new-task')), settleSeconds: 2);
      await f.enter(title, field: find.byKey(const ValueKey('tm-edit-title')));
      await f.tap(find.byKey(const ValueKey('tm-edit-due')), settleSeconds: 2);
      final dlg = find.byType(DatePickerDialog);
      await f.waitFor(dlg, what: 'the date picker');
      final ok = MaterialLocalizations.of(f.tester.element(dlg)).okButtonLabel;
      await f.tap(find.descendant(of: dlg, matching: find.text(ok)), settleSeconds: 2);
      await f.tap(find.byKey(const ValueKey('tm-repeat-daily')), settleSeconds: 1);
      await f.shot('r36-1-new-task');
      await f.tap(find.byKey(const ValueKey('tm-edit-save')), settleSeconds: 3);
      await f.eventually('the task is on the server', () async {
        final rows = await _tasksTitled(api, title);
        if (rows.length != 1) return false;
        tid = (rows.single['id'] as num).toInt();
        return true;
      });
      final row = (await f.net(() => _tasksTitled(api, title))).single;
      if (!'${row['due']}'.startsWith('${today}T00:00')) {
        throw TestFailure('not a date-only due today: ${row['due']}');
      }
      if (row['repeat'] != 'daily' || '${row['project_id']}' != '$pid') {
        throw TestFailure('repeat / list not saved: $row');
      }
    });
    await f.step('due today (date only) -> NOT overdue', () async {
      await f.waitFor(find.byKey(ValueKey('tm-task-$tid')), seconds: 15, what: 'the task on the board');
      if (find.byKey(ValueKey('tm-overdue-$tid')).evaluate().isNotEmpty) {
        throw TestFailure('a task due today (date only) shows the overdue chip');
      }
      if (_sees(_tm(f, 'tmOverdue')).evaluate().isNotEmpty) {
        throw TestFailure('"${_tm(f, 'tmOverdue')}" is on the board');
      }
      await f.shot('r36-1-board-not-overdue');
    });
    await f.step('Done from the edit form -> exactly ONE next occurrence, due tomorrow', () async {
      await f.tap(find.byKey(ValueKey('tm-task-$tid')), settleSeconds: 2);
      await f.tap(find.byKey(const ValueKey('tm-status-done')), settleSeconds: 1);
      await f.tap(find.byKey(const ValueKey('tm-edit-save')), settleSeconds: 3);
      final tomorrow = _day(DateTime.now().add(const Duration(days: 1)));
      await f.eventually('done + one next copy on the server', () async {
        final rows = await _tasksTitled(api, title);
        final done = rows.where((r) => r['id'] == tid && r['status'] == 'done');
        final next = rows.where((r) => r['id'] != tid);
        return done.length == 1 && next.length == 1;
      }, seconds: 30);
      await f.pumpFor(const Duration(seconds: 3));
      final rows = await f.net(() => _tasksTitled(api, title));
      final next = rows.where((r) => r['id'] != tid).toList();
      if (next.length != 1) throw TestFailure('next copies: ${next.length} ($rows)');
      final n = next.single;
      if (n['status'] != 'todo' || !'${n['due']}'.startsWith(tomorrow) || n['repeat'] != 'daily' ||
          '${n['project_id']}' != '$pid') {
        throw TestFailure('the next copy is wrong: $n');
      }
      final nid = (n['id'] as num).toInt();
      await f.waitFor(find.byKey(ValueKey('tm-task-$nid')), seconds: 10, what: 'the next copy on the board');
      if (find.byKey(ValueKey('tm-overdue-$nid')).evaluate().isNotEmpty) {
        throw TestFailure('the next copy is born overdue');
      }
      await f.shot('r36-1-next-copy');
    });
    _noServerError(f, mark, 'r36_1');
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 6));

  // ------------------------------------------------------------ r36_2
  realityFlow('r36_2_offline_edit_not_lost_or_faked', 'Task manager',
      'No network -> edit a task title -> honest not-saved snackbar, the board and the saved cache keep the old title; back online -> Retry saves once',
      (f) async {
    await f.home();
    await _online(f);
    await _bangla(f);
    final api = _apiA(f);
    final oldTitle = 'বিল জমা দেওয়া $_tag';
    final newTitle = 'বিদ্যুৎ বিল জমা দেওয়া $_tag';
    late int pid, tid;
    await f.step('a list with one task (server)', () async {
      final p = await f.net(() => api.createItem('tasks_projects', {'name': 'অফলাইন তালিকা $_tag'}));
      pid = (p['id'] as num).toInt();
      final t = await f.net(() => api.createItem('tasks_items', {
            'project_id': pid, 'title': oldTitle, 'status': 'todo', 'priority': 'normal',
            'due': '', 'progress': 0, 'repeat': '', 'est_min': 0}));
      tid = (t['id'] as num).toInt();
      await _openList(f, pid);
      await f.waitFor(find.byKey(ValueKey('tm-task-$tid')), seconds: 15, what: 'the task on the board');
    });
    final tile = find.byKey(ValueKey('tm-task-$tid'));
    late int patchMark;
    try {
      await f.step('no network: edit the title -> the honest "not saved" snackbar, old title kept', () async {
        await _net(f, 'block');
        await f.tap(tile, settleSeconds: 2);
        await f.enter(newTitle, field: find.byKey(const ValueKey('tm-edit-title')));
        await f.tap(find.byKey(const ValueKey('tm-edit-save')), settleSeconds: 2);
        await f.waitFor(find.text(_bn.lbWTmNotSaved), seconds: 45, what: 'the honest not-saved snackbar');
        await f.shot('r36-2-not-saved');
        if (find.descendant(of: tile, matching: find.text(oldTitle)).evaluate().isEmpty ||
            find.descendant(of: tile, matching: find.text(newTitle)).evaluate().isNotEmpty) {
          throw TestFailure('the board shows the unsaved title as if it were saved');
        }
        if (find.text(_tm(f, 'tmTaskSaved')).evaluate().isNotEmpty) {
          throw TestFailure('"${_tm(f, 'tmTaskSaved')}" shown for an edit that failed');
        }
      });
      await f.step('the saved cache and the reopened board still have the OLD title', () async {
        final cache = await f.net(() => Settings.getString('taskmgr_cache_v1')) ?? '';
        if (!cache.contains(oldTitle) || cache.contains(newTitle)) {
          throw TestFailure('the offline cache holds the unsaved title (it would show after a restart)');
        }
        await f.back(); // to the lists (the Task manager stays open)
        final card = find.byKey(ValueKey('tm-project-$pid'));
        await f.scrollToBuilt(card, what: 'the list card');
        await f.tap(card, settleSeconds: 3);
        await f.waitFor(tile, seconds: 10, what: 'the task after reopening');
        if (find.descendant(of: tile, matching: find.text(oldTitle)).evaluate().isEmpty) {
          throw TestFailure('the reopened board lost the task / shows another title');
        }
        await f.shot('r36-2-reopened-old-title');
      });
    } finally {
      await _net(f, 'unblock');
    }
    await f.step('back online: the server still has the old title (nothing faked)', () async {
      final rows = await f.net(() => api.listItems('tasks_items'));
      final row = rows.firstWhere((r) => r['id'] == tid,
          orElse: () => throw TestFailure('the task vanished from the server'));
      if (row['title'] != oldTitle) throw TestFailure('server title before Retry: ${row['title']}');
    });
    await f.step('Retry -> saved once, the server and the board have the new title', () async {
      patchMark = f.httpMark;
      final retry = find.text(_bn.retry).hitTestable();
      await f.waitFor(retry, seconds: 10, what: 'the snackbar Retry');
      await f.tap(retry, settleSeconds: 3);
      await f.eventually('the new title on the server', () async {
        final rows = await api.listItems('tasks_items');
        return rows.any((r) => r['id'] == tid && r['title'] == newTitle);
      });
      final patches = f.h.recorder.hits.skip(patchMark).where((x) =>
          x.method == 'PATCH' &&
          (x.path.endsWith('/tasks_items/$tid') || x.path.endsWith('/tasks_items/$tid/')) &&
          x.status >= 200 &&
          x.status < 300);
      if (patches.length != 1) throw TestFailure('saved ${patches.length} times');
      final rows = await f.net(() => api.listItems('tasks_items'));
      final same = rows.where((r) => r['title'] == newTitle || r['title'] == oldTitle).toList();
      if (same.length != 1) throw TestFailure('duplicate rows after Retry: $same');
      await f.waitFor(find.descendant(of: tile, matching: find.text(newTitle)), seconds: 10,
          what: 'the new title on the board');
      await f.shot('r36-2-retried');
    });
    _noServerError(f, patchMark, 'r36_2 after Retry');
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 6));

  // ------------------------------------------------------------ r36_3
  realityFlow('r36_3_estimator_bn_digits_save_once_planner', 'Task manager',
      'Estimator with Bangla digits -> correct ৳ total; Save tapped twice -> exactly one saved estimate; planner shows the seeded urgent task, no server error; 200% text no overflow',
      (f) async {
    await f.home();
    await _online(f);
    await _bangla(f);
    final api = _apiA(f);
    final mark = f.httpMark;
    final name = 'রং করার হিসাব $_tag';
    await f.step('Bangla digits: ২ × ৳৬২৫ -> total ৳১,২৫০.০০', () async {
      await f.pushScreen(const CostEstimatorScreen(), settleSeconds: 4);
      await f.enter(name, field: find.byKey(const ValueKey('ce-name')));
      await f.enter('রং', field: find.byKey(const ValueKey('ce-item-1')));
      await f.enter('২', field: find.byKey(const ValueKey('ce-qty-1')));
      await f.enter('৬২৫', field: find.byKey(const ValueKey('ce-unit-1')));
      await f.enter('৩০', field: find.byKey(const ValueKey('ce-min-1')));
      final total = find.byKey(const ValueKey('ce-total'));
      await f.scrollToBuilt(total, what: 'the total');
      final want = _bnNum('৳1,250.00');
      await f.waitFor(find.descendant(of: total, matching: _sees(want)), seconds: 5,
          what: 'the total $want');
      await f.shot('r36-3-estimate-bn');
    });
    await f.step('Save tapped twice fast -> exactly ONE saved estimate on the server', () async {
      final save = find.byKey(const ValueKey('ce-save'));
      await f.scrollToBuilt(save, what: 'Save');
      await f.tester.ensureVisible(save);
      await f.tester.pump();
      await f.tester.tap(save, warnIfMissed: false);
      await f.tester.pump(const Duration(milliseconds: 80));
      await f.tester.tap(save, warnIfMissed: false);
      await f.pumpFor(const Duration(seconds: 4));
      await f.eventually('the estimate is on the server', () async {
        final rows = await api.listItems('estimate/projects');
        return rows.any((r) => '${r['name']}' == name);
      });
      await f.pumpFor(const Duration(seconds: 2));
      final rows = await f.net(() => api.listItems('estimate/projects'));
      final mine = rows.where((r) => '${r['name']}' == name).toList();
      if (mine.length != 1) throw TestFailure('${mine.length} saved estimates for one double tap');
      final comps = (mine.single['components'] as List?) ?? const [];
      if (comps.isEmpty) throw TestFailure('the saved estimate has no lines');
      await f.shot('r36-3-saved-once');
    });
    await f.step('the planner today: the seeded urgent task, no server error', () async {
      await f.backToHome();
      final m = f.httpMark;
      await f.pushScreen(const DayPlannerScreen(), settleSeconds: 4);
      await f.scrollToBuilt(_sees(_seedTitle), seconds: 25, what: 'the seeded urgent task on the plan');
      f.expectHttp('GET', '/planner/today', since: m);
      final p = await f.net(() => api.getJson('/planner/today'));
      if (!'${p['blocks']}${p['unscheduled']}'.contains(_seedTitle)) {
        throw TestFailure('the server plan does not hold the seeded task');
      }
      _noServerError(f, m, 'planner');
      await f.shot('r36-3-planner');
    });
    await f.step('Bangla at 200 % text: estimator + planner, no overflow', () async {
      await f.backToHome();
      f.tester.platformDispatcher.textScaleFactorTestValue = 2.0;
      try {
        await f.pumpFor(const Duration(seconds: 1));
        await f.pushScreen(const CostEstimatorScreen(), settleSeconds: 4);
        final e1 = f.tester.takeException();
        if (e1 != null) throw TestFailure('estimator at 200%: $e1');
        await f.shot('r36-3-estimator-200');
        await f.backToHome();
        await f.pushScreen(const DayPlannerScreen(), settleSeconds: 4);
        await f.pumpFor(const Duration(seconds: 2));
        final e2 = f.tester.takeException();
        if (e2 != null) throw TestFailure('planner at 200%: $e2');
        await f.shot('r36-3-planner-200');
      } finally {
        f.tester.platformDispatcher.clearTextScaleFactorTestValue();
      }
    });
    _noServerError(f, mark, 'r36_3');
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 6));

  // ------------------------------------------------------------ r36_4
  realityFlow('r36_4_contract_ai_price_first_cut_free_bn', 'Contract analyzer',
      'Bangla contract -> free rule scan -> AI read priced FIRST (server quote in Bangla digits) -> confirm -> not-legal-advice line + summary, charged exactly the shown price; a cut answer -> whole sentences, not charged; Continue at the named price -> charged once',
      (f) async {
    await f.home();
    await _online(f);
    await _bangla(f);
    final api = _apiA(f);
    final mark = f.httpMark;
    final contract = 'ভাড়ার চুক্তি $_tag: বাড়িওয়ালা জনাব করিম ও ভাড়াটিয়া রিনা, মিরপুর, ঢাকা। '
        'মাসিক ভাড়া ১৮,০০০ টাকা, অগ্রিম ৫৪,০০০ টাকা। প্রতি বছর চুক্তি স্বয়ংক্রিয়ভাবে নবায়ন হবে। '
        'দেরিতে ভাড়া দিলে প্রতিদিন ৫০০ টাকা জরিমানা। বাড়িওয়ালা যেকোনো সময় নোটিশ ছাড়া চুক্তি বাতিল করতে পারবেন।';
    final cutContract = '$contract CUT-CI';
    Future<int> balance() async =>
        ((await f.net(() => api.getJson('/credits/state')))['balance'] as num).toInt();
    Future<int> quote(String text) async {
      final q = await f.net(() => api.postJson('/contract/ai', {'text': text, 'dry_run': true}));
      if (q['ai_state'] != 'quote') throw TestFailure('no quote: ${q['ai_state']}');
      return (q['credits_needed'] as num).toInt();
    }

    Future<void> openAndAnalyze(String text) async {
      await f.backToHome();
      await f.pushScreen(const ContractAnalyzerScreen(), settleSeconds: 3);
      await f.enter(text, label: _bn.caTextLabel);
      await f.tap(find.text(_bn.caAnalyze), settleSeconds: 2);
      final card = find.byKey(const Key('ca-deeper-ai'));
      await f.scrollToBuilt(card, seconds: 15, what: 'the AI read card');
    }

    Future<void> confirmPrice(int need) async {
      await f.tap(find.byKey(const Key('ca-deeper-ai')), settleSeconds: 3);
      await f.waitFor(find.byType(AlertDialog), seconds: 20, what: 'the price dialog');
      f.expectVisible(_sees(_bnNum('$need')), 'the server price $need in Bangla digits');
      await f.tap(find.descendant(of: find.byType(AlertDialog),
          matching: find.text(_bn.continueLabel)), settleSeconds: 2);
    }

    debugShowKeySeams = true;
    try {
      await f.step('price shown first -> confirm -> notice + summary, charged exactly that', () async {
        final need = await quote(contract);
        if (need < 10) throw TestFailure('price $need is below the 10-credit minimum');
        final before = await balance();
        await openAndAnalyze(contract);
        await confirmPrice(need);
        final ans = find.byKey(const Key('ca-deeper-answer'));
        await f.waitFor(ans, seconds: 45, what: 'the AI answer');
        final text = f.tester.widget<SelectableText>(ans).data ?? '';
        if (!text.startsWith('⚖️ এটা আইনি পরামর্শ নয়')) {
          throw TestFailure('the answer does not start with the not-legal-advice line');
        }
        if (!text.contains('সংক্ষেপে') || !text.contains('পরের ধাপ')) {
          throw TestFailure('no summary first / next step in the answer');
        }
        await f.eventually('charged exactly the shown price ($need)',
            () async => (await api.getJson('/credits/state'))['balance'] == before - need);
        await f.shot('r36-4-contract-answer');
      });
      await f.step('a CUT answer: whole sentences, not charged; Continue at the named price, charged once',
          () async {
        final need = await quote(cutContract);
        final before = await balance();
        await openAndAnalyze(cutContract);
        await confirmPrice(need);
        final note = find.byKey(const Key('ca-deeper-note'));
        await f.waitFor(note, seconds: 45, what: 'the cut message');
        final msg = f.tester.widget<Text>(note).data ?? '';
        if (!msg.contains('কোনো ক্রেডিট কাটা হয়নি') || !msg.contains('চালিয়ে যান')) {
          throw TestFailure('the cut message does not say "no credits" + Continue: $msg');
        }
        final shown = f.tester.widget<SelectableText>(find.byKey(const Key('ca-deeper-answer'))).data ?? '';
        if (!shown.trimRight().endsWith('।')) throw TestFailure('the cut answer ends mid-sentence');
        if (await balance() != before) throw TestFailure('a cut answer was charged');
        await f.shot('r36-4-contract-cut');
        final more = find.byKey(const Key('ca-deeper-continue'));
        await f.scrollToBuilt(more, seconds: 10, what: 'Continue');
        await f.tap(more, settleSeconds: 3);
        await f.eventually('the rest arrived', () async {
          final d = find.byKey(const Key('ca-deeper-answer'));
          return d.evaluate().isNotEmpty &&
              (f.tester.widget<SelectableText>(d).data ?? '').contains('পরের ধাপ');
        }, seconds: 45);
        if (find.byKey(const Key('ca-deeper-continue')).evaluate().isNotEmpty) {
          throw TestFailure('Continue still offered after the complete rest');
        }
        final spent = before - await balance();
        if (spent <= 0) throw TestFailure('the complete Continue answer was not charged');
        if (!msg.contains(_bnNum('$spent'))) {
          throw TestFailure('charged $spent, but the cut message named another price: $msg');
        }
        await f.shot('r36-4-contract-continue');
      });
    } finally {
      debugShowKeySeams = null;
    }
    _noServerError(f, mark, 'r36_4');
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 5));
}
