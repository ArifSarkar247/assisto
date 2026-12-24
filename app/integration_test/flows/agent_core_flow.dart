// e2e-16-20 (board row 16: Agent Core & personal agent, morning brief) —
// emulator E2E proof. Run by e2e.yml with group=start+agentvoice
// (settings_e2eproof + the seed_agent_voice seed: `agent_core` allow-listed
// for demo user A, A on a CI-only Premium row so 5 goals fit the day). The
// REAL app against the REAL server runner; only the model's words are the CI
// fake planner (backend/ci_e2e/fakes.py fake_agent_plan, marked "(CI)").
//
//   ag1  Goal -> tasks: type a goal -> "check the cost" card (before any
//        credit is spent) -> Run -> the agent sets the reminder AND writes
//        the note (server rows) -> the answer names them -> the reminder
//        shows in the Daily brief (morning/night)
//   ag2  Never without the user's OK: "delete my note" stops at an approval
//        card, the note is still there; Reject -> still there; a new run ->
//        Approve -> deleted (server)
//   ag3  Offline: backend unreachable -> the goal is NOT started, an honest
//        "queued" card; back online -> sent once (one reminder, not two)
//   ag4  rows-16-20: Bangla UI at 200% text (cost card, Run, Bangla answer,
//        no layout error); the model's plan is CUT at its output limit
//        (fake "CI-CUT") -> the task fails honestly, "nothing was charged",
//        the credit balance is unchanged (server), Try again -> the goal is
//        back on the cost card
//   ag5  rows-16-20: an approval cannot be bypassed: the other account
//        cannot approve it (403/404, note kept); Cancel the waiting task ->
//        a late "approve" through the API does nothing (expired, note kept)
//   ag6  agent-core-gaps: a customer-facing card in Bangla names the item:
//        "অর্ডার নিশ্চিত করো "CI Rina"" -> the COD card reads
//        "অর্ডার: #N — CI Rina, মোট ৳১,৫০০" (never "order_id: N");
//        Reject -> the order stays new, nothing pending
import 'dart:io';

import 'package:assisto/api.dart';
import 'package:assisto/config.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/screens/daily_brief_screen.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import '../support/harness.dart';

final _tag = 'K${DateTime.now().millisecondsSinceEpoch % 100000}';
final AppLocalizations _bn = lookupAppLocalizations(const Locale('bn'));

ApiClient _apiA(RFlow f) {
  final c = ApiClient.detached(f.app.api.token ?? '');
  c.lang = 'en';
  return c;
}

Finder _sees(String s) => find.byWidgetPredicate((w) =>
    (w is Text && (w.data ?? w.textSpan?.toPlainText() ?? '').contains(s)) ||
    (w is RichText && w.text.toPlainText().contains(s)) ||
    (w is SelectableText && (w.data ?? w.textSpan?.toPlainText() ?? '').contains(s)));

/// Ask the CI host (tools/reality/run_flows.sh) to block / unblock the test
/// backend for the phone (real TCP resets on the runner) and wait for its ack.
Future<void> _net(RFlow f, String arg) async {
  final file = 'ag_netspeed_${arg}_$_tag';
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

Future<List<Map<String, dynamic>>> _list(RFlow f, ApiClient api, String path) async =>
    [for (final r in await f.net(() => api.listItems(path))) r.cast<String, dynamic>()];

Future<int> _runs(RFlow f, ApiClient api) async =>
    ((await f.net(() => api.getJson('/agent-core/runs')))['runs'] as List).length;

/// Open the agent, type [goal], check the cost (estimate card), Run.
Future<void> _goal(RFlow f, String goal, String shot,
    {bool open = true, void Function()? onEstimate}) async {
  if (open) {
    await f.openRoute('agent_core', settleSeconds: 4);
  } else {
    final nt = find.byKey(const ValueKey('ac_new_task'));
    if (nt.evaluate().isNotEmpty) {
      await f.scrollToBuilt(nt, what: 'New task');
      await f.tap(nt, settleSeconds: 2);
    }
  }
  final input = await f.waitFor(find.byKey(const ValueKey('ac_goal_input')),
      seconds: 20, what: 'goal box');
  await f.tester.tap(input, warnIfMissed: false);
  await f.tester.enterText(input, goal);
  await f.pumpFor(const Duration(milliseconds: 500));
  final cost = find.byKey(const ValueKey('ac_check_cost'));
  await f.scrollToBuilt(cost, what: 'Check the cost');
  await f.tap(cost, settleSeconds: 2);
  await f.waitFor(find.byKey(const ValueKey('ac_estimate')), seconds: 20,
      what: 'cost estimate card (before anything runs)');
  await f.shot('$shot-estimate');
  onEstimate?.call();
  final run = find.byKey(const ValueKey('ac_run'));
  await f.scrollToBuilt(run, what: 'Run button');
  await f.tap(run, settleSeconds: 4);
}

String _answer(RFlow f) {
  final box = find.byKey(const ValueKey('ac_answer'));
  final st = find.descendant(of: box, matching: find.byType(SelectableText));
  if (st.evaluate().isEmpty) return '';
  final w = f.tester.widget<SelectableText>(st.first);
  return w.data ?? w.textSpan?.toPlainText() ?? '';
}

void registerAgentCoreFlows() {
  final remTitle = 'Pay the gas bill $_tag';
  final noteTitle = 'Gas card number $_tag';

  realityFlow('ag1_goal_to_tasks', 'Agent Core proof',
      'Goal -> cost card -> Run -> reminder + note made (server) -> answer names them -> reminder in the Daily brief',
      (f) async {
    await f.home();
    final api = _apiA(f);
    final mark = f.httpMark;
    final runs0 = await _runs(f, api);
    await f.step('type a goal, see the cost BEFORE it runs, Run', () async {
      await _goal(f, 'Remind me to "$remTitle" and write a note "$noteTitle"', 'ag1');
      f.expectHttp('POST', '/agent-core/goals', since: mark);
      await f.waitFor(find.byKey(const ValueKey('ac_answer')), seconds: 40, what: 'the answer');
      await f.shot('ag1-answer');
    });
    await f.step('server: the reminder AND the note exist; the answer names them', () async {
      final rem = (await _list(f, api, 'reminders')).where((r) => r['title'] == remTitle).toList();
      if (rem.length != 1) throw TestFailure('reminders titled "$remTitle": ${rem.length}');
      final due = DateTime.parse('${rem.first['due_at']}');
      if (!due.isAfter(DateTime.now())) throw TestFailure('reminder due in the past: $due');
      final notes = (await _list(f, api, 'notes')).where((n) => n['title'] == noteTitle);
      if (notes.length != 1) throw TestFailure('notes titled "$noteTitle": ${notes.length}');
      final a = _answer(f);
      if (!a.contains(remTitle) || !a.contains(noteTitle)) {
        throw TestFailure('the answer does not name both tasks: "$a"');
      }
      if (await _runs(f, api) != runs0 + 1) throw TestFailure('not exactly one new run');
      f.expectNoServerErrors(since: mark);
    });
    await f.step('the reminder is in the Daily brief', () async {
      await f.pushScreen(const DailyBriefScreen(), settleSeconds: 4);
      if (!await f.appears(_sees(remTitle), seconds: 15)) {
        // late at night the +15 min reminder can fall on tomorrow -> Night tab
        await f.tap(find.text(f.t.dbTabNight).first, settleSeconds: 2);
        await f.waitFor(_sees(remTitle), seconds: 15, what: 'the reminder in the brief');
        f.note('the reminder showed on the Night tab (due after midnight)');
      }
      await f.shot('ag1-daily-brief');
      await f.back();
    });
  }, timeout: const Duration(minutes: 5));

  realityFlow('ag2_approval_never_alone', 'Agent Core proof',
      '"Delete my note" stops at an approval card (note still there); Reject -> kept; new run -> Approve -> deleted',
      (f) async {
    await f.home();
    final api = _apiA(f);
    // self-contained: the note ag1 wrote, or a fresh one
    var note = (await _list(f, api, 'notes')).where((n) => n['title'] == noteTitle).toList();
    if (note.isEmpty) {
      await f.net(() => api.createItem('notes', {'title': noteTitle, 'body': 'e2e'}));
      note = (await _list(f, api, 'notes')).where((n) => n['title'] == noteTitle).toList();
    }
    final noteId = note.first['id'];
    Future<bool> exists() async =>
        (await _list(f, api, 'notes')).any((n) => n['id'] == noteId);
    Future<int> pendingId() async {
      final ap = ((await f.net(() => api.getJson('/agent-core/approvals')))['approvals'] as List)
          .cast<Map>();
      if (ap.length != 1) throw TestFailure('expected 1 pending approval, got ${ap.length}');
      return (ap.first['id'] as num).toInt();
    }

    final goal = 'Delete my note "$noteTitle"';
    await f.step('the agent STOPS at an approval card; the note is still there', () async {
      await _goal(f, goal, 'ag2');
      final id = await pendingId();
      await f.scrollToBuilt(find.byKey(ValueKey('ac_approval_$id')), seconds: 30,
          what: 'approval card');
      f.expectVisible(find.byKey(ValueKey('ac_approve_$id')), 'Approve button');
      f.expectVisible(find.byKey(ValueKey('ac_reject_$id')), 'Reject button');
      if (!await exists()) throw TestFailure('the note was deleted before any approval');
      // fix-1215: "Exactly what happens" names the note, never a raw "id: 2"
      final card = find.byKey(ValueKey('ac_approval_$id'));
      final raw = find.descendant(of: card, matching: find.textContaining(RegExp(r'^id: ')));
      if (raw.evaluate().isNotEmpty) throw TestFailure('the approval card shows a raw id');
      final named = find.descendant(of: card, matching: find.textContaining('“$noteTitle”'));
      if (named.evaluate().length < 2) {
        throw TestFailure('the details box does not name the note "$noteTitle"');
      }
      await f.shot('ag2-approval-card');
    });
    await f.step('Reject -> the note is kept, nothing pending', () async {
      final id = await pendingId();
      await f.tap(find.byKey(ValueKey('ac_reject_$id')), settleSeconds: 4);
      await f.eventually('server: approval rejected', () async =>
          ((await api.getJson('/agent-core/approvals'))['approvals'] as List).isEmpty);
      if (!await exists()) throw TestFailure('Reject still deleted the note');
      await f.pumpFor(const Duration(seconds: 3));
      await f.shot('ag2-rejected');
    });
    await f.step('ask again -> Approve -> the note is deleted', () async {
      await _goal(f, goal, 'ag2b', open: false);
      final id = await pendingId();
      final ok = find.byKey(ValueKey('ac_approve_$id'));
      await f.scrollToBuilt(ok, seconds: 30, what: 'Approve button');
      if (!await exists()) throw TestFailure('deleted before Approve');
      await f.tap(ok, settleSeconds: 4);
      // the probe runs inside eventually (already off the fake clock): no
      // f.net here (run 49486413360: the nested runAsync never answered)
      // inbox 015: a delete is held 10 s (Undo) before it reaches the server
      await f.eventually('server: the note is gone', () async =>
          !(await api.listItems('notes')).any((n) => n['id'] == noteId), seconds: 35);
      await f.pumpFor(const Duration(seconds: 3));
      await f.shot('ag2-approved');
    });
  }, timeout: const Duration(minutes: 5));

  realityFlow('ag3_offline_queued_once', 'Agent Core proof',
      'Backend unreachable -> goal NOT started, honest queued card; back online -> sent once (one reminder)',
      (f) async {
    await f.home();
    final api = _apiA(f);
    final title = 'Call the electrician $_tag';
    final runs0 = await _runs(f, api);
    await f.openRoute('agent_core', settleSeconds: 4);
    await f.waitFor(find.byKey(const ValueKey('ac_goal_input')), seconds: 20, what: 'goal box');
    await f.pumpFor(const Duration(seconds: 2)); // the cost estimate is loaded
    await f.step('backend down: Run -> honest "queued" card, nothing started', () async {
      await _net(f, 'block');
      try {
        await _goal(f, 'Remind me to "$title"', 'ag3', open: false);
        await f.waitFor(find.byKey(const ValueKey('ac_offline_queued')), seconds: 40,
            what: 'queued-offline card');
        await f.shot('ag3-queued');
      } finally {
        await _net(f, 'unblock');
      }
      if (await _runs(f, api) != runs0) throw TestFailure('a run started while offline');
    });
    await f.step('back online -> sent once: one run, one reminder', () async {
      final now = find.byKey(const ValueKey('ac_send_now'));
      if (await f.appears(now, seconds: 8)) {
        await f.tap(now, settleSeconds: 4);
      } else {
        f.note('the app sent the queued goal by itself when it saw the network again');
      }
      await f.waitFor(find.byKey(const ValueKey('ac_answer')), seconds: 40, what: 'the answer');
      // a second tap on "Send now" (if any is still on screen) must not double it
      if (now.evaluate().isNotEmpty) await f.tap(now, settleSeconds: 3);
      final rem = (await _list(f, api, 'reminders')).where((r) => r['title'] == title).length;
      if (rem != 1) throw TestFailure('reminders "$title": $rem (expected exactly 1)');
      if (await _runs(f, api) != runs0 + 1) throw TestFailure('not exactly one run');
      await f.shot('ag3-sent-once');
    });
  }, timeout: const Duration(minutes: 5));

  realityFlow('ag4_bangla_200_cut_not_charged', 'Agent Core proof',
      'Bangla UI at 200% text: cost card, Run, Bangla answer; a CUT AI plan -> honest failure, nothing charged (server balance), Try again',
      (f) async {
    await f.home();
    final api = _apiA(f);
    final title = 'গ্যাস বিল $_tag';
    try {
      await f.step('Bangla at 200% text: cost card -> Run -> Bangla answer, reminder made', () async {
        await f.net(() => f.app.setLocale(const Locale('bn'), syncServer: false));
        f.tester.platformDispatcher.textScaleFactorTestValue = 2.0;
        await f.pumpFor(const Duration(seconds: 2));
        await f.openRoute('agent_core', settleSeconds: 4);
        await f.waitFor(find.text(_bn.acTitle), seconds: 20, what: 'Bangla title');
        _noLayoutError(f, 'agent compose');
        await _goal(f, 'মনে করিয়ে দাও "$title"', 'ag4', open: false, onEstimate: () {
          f.expectVisible(find.text(_bn.acEstimateTitle), 'Bangla cost card title (before Run)');
          _noLayoutError(f, 'cost card');
        });
        await f.waitFor(find.byKey(const ValueKey('ac_answer')), seconds: 40, what: 'the answer');
        _noLayoutError(f, 'agent answer');
        final a = _answer(f);
        if (!RegExp('[ঀ-৿]').hasMatch(a.replaceAll(title, ''))) {
          throw TestFailure('the answer is not in Bangla: "$a"');
        }
        await f.shot('ag4-bangla-200-answer');
        final rem = (await _list(f, api, 'reminders')).where((r) => r['title'] == title);
        if (rem.length != 1) throw TestFailure('reminders "$title": ${rem.length}');
      });
      await f.step('the model\'s plan is cut -> honest failure, NOTHING charged, Try again', () async {
        final bal0 = await _balance(f, api);
        final runs0 = await _runs(f, api);
        final nt = find.byKey(const ValueKey('ac_new_task'));
        await f.scrollToBuilt(nt, what: 'New task');
        await f.tap(nt, settleSeconds: 2);
        await _goal(f, 'CI-CUT মনে করিয়ে দাও "$title ২"', 'ag4-cut', open: false);
        await f.scrollToBuilt(find.byKey(const ValueKey('ac_error_text')), seconds: 40,
            what: 'honest failure line');
        f.expectVisible(find.text(_bn.acNotCharged), '"nothing was charged" line');
        _noLayoutError(f, 'agent failure');
        await f.shot('ag4-cut-not-charged');
        final runs = ((await f.net(() => api.getJson('/agent-core/runs')))['runs'] as List)
            .cast<Map>();
        if (runs.length != runs0 + 1) throw TestFailure('not exactly one new run');
        final r = runs.first;
        if (r['state'] != 'failed' || r['credits'] != 0) {
          throw TestFailure('cut run: state ${r['state']} credits ${r['credits']}');
        }
        final bal1 = await _balance(f, api);
        if (bal1 != bal0) throw TestFailure('balance $bal0 -> $bal1 for a cut AI plan');
        final rem = (await _list(f, api, 'reminders')).where((x) => '${x['title']}'.contains('$title ২'));
        if (rem.isNotEmpty) throw TestFailure('a cut plan still made a reminder');
        final retry = find.byKey(const ValueKey('ac_retry'));
        await f.scrollToBuilt(retry, what: 'Try again');
        await f.tap(retry, settleSeconds: 3);
        await f.waitFor(find.byKey(const ValueKey('ac_estimate')), seconds: 20,
            what: 'the goal back on the cost card');
        f.expectVisible(_sees('CI-CUT'), 'the same goal kept');
        await f.shot('ag4-try-again');
      });
    } finally {
      f.tester.platformDispatcher.clearTextScaleFactorTestValue();
      await f.backToHome();
      await _english(f);
    }
  }, timeout: const Duration(minutes: 5));


  realityFlow('ag6_card_names_the_order', 'Agent Core proof',
      'Bangla: a COD-confirm card names the order (customer + total), never "order_id: N"; Reject -> order unchanged',
      (f) async {
    await f.home();
    final api = _apiA(f);
    // runs BEFORE ag5, whose opening _english() resets the UI language for
    // the voice flows (run 50880188229: va1 started in Bangla after ag6)
    try {
      await f.net(() => f.app.setLocale(const Locale('bn'), syncServer: false));
      await f.pumpFor(const Duration(seconds: 2));
      late int apId;
      await f.step('the agent stops at the COD card; the card names the order', () async {
        await _goal(f, 'অর্ডার নিশ্চিত করো "CI Rina"', 'ag6');
        await f.eventually('server: one pending approval', () async =>
            ((await api.getJson('/agent-core/approvals'))['approvals'] as List).length == 1);
        final ap = ((await f.net(() => api.getJson('/agent-core/approvals')))['approvals'] as List)
            .cast<Map>();
        if (ap.first['tool'] != 'orders.cod_confirm') {
          throw TestFailure('pending card is ${ap.first['tool']}, not orders.cod_confirm');
        }
        apId = (ap.first['id'] as num).toInt();
        final card = find.byKey(ValueKey('ac_approval_$apId'));
        await f.scrollToBuilt(card, seconds: 30, what: 'COD approval card');
        f.expectVisible(find.text(_bn.acApDetails), 'Bangla "what exactly happens" box');
        final raw = find.descendant(
            of: card, matching: find.textContaining(RegExp(r'(order_id|thread_id|^id): ')));
        if (raw.evaluate().isNotEmpty) throw TestFailure('the card shows a raw id');
        final named = find.descendant(
            of: card,
            matching: find.byWidgetPredicate((w) =>
                w is Text &&
                (w.data ?? '').startsWith('অর্ডার: #') &&
                (w.data ?? '').contains('CI Rina') &&
                (w.data ?? '').contains('মোট ৳১,৫০০')));
        if (named.evaluate().isEmpty) {
          throw TestFailure('the details box does not read "অর্ডার: #N — CI Rina, মোট ৳১,৫০০"');
        }
        await f.shot('ag6-cod-card-bn');
      });
      await f.step('Reject -> nothing pending, the run ends without sending', () async {
        await f.tap(find.byKey(ValueKey('ac_reject_$apId')), settleSeconds: 4);
        await f.eventually('server: approval rejected', () async =>
            ((await api.getJson('/agent-core/approvals'))['approvals'] as List).isEmpty);
        final r = (((await f.net(() => api.getJson('/agent-core/runs')))['runs'] as List)
                .cast<Map>())
            .first;
        if (r['state'] != 'done') throw TestFailure('rejected run state ${r['state']}');
        await f.pumpFor(const Duration(seconds: 2));
        await f.shot('ag6-rejected');
      });
    } finally {
      await f.backToHome();
      await _english(f);
    }
  }, timeout: const Duration(minutes: 5));

  realityFlow('ag5_approval_cannot_be_bypassed', 'Agent Core proof',
      'The other account cannot approve A\'s card; Cancel the waiting task -> a late approve does nothing (note kept)',
      (f) async {
    await f.home();
    await _english(f);
    final api = _apiA(f);
    final title = 'Locker code $_tag';
    await f.net(() => api.createItem('notes', {'title': title, 'body': 'e2e'}));
    final noteId = (await _list(f, api, 'notes')).firstWhere((n) => n['title'] == title)['id'];
    Future<bool> exists() async => (await _list(f, api, 'notes')).any((n) => n['id'] == noteId);
    late int apId;
    await f.step('the agent stops at an approval card', () async {
      await _goal(f, 'Delete my note "$title"', 'ag5');
      final ap = ((await f.net(() => api.getJson('/agent-core/approvals')))['approvals'] as List)
          .cast<Map>();
      if (ap.length != 1) throw TestFailure('expected 1 pending approval, got ${ap.length}');
      apId = (ap.first['id'] as num).toInt();
      await f.scrollToBuilt(find.byKey(ValueKey('ac_approval_$apId')), seconds: 30,
          what: 'approval card');
    });
    await f.step('the OTHER account approves it through the API -> refused, note kept', () async {
      final apiB = await f.h.backend(userB: true);
      // the error is caught INSIDE the runAsync (it swallows a throw -> null)
      final status = await f.net(() async {
        try {
          await apiB.postJson('/agent-core/approvals/$apId', {'decision': 'approve'});
          return 200;
        } on ApiException catch (e) {
          return e.status ?? -1;
        }
      });
      if (status != 403 && status != 404) throw TestFailure('B approving A\'s card: $status');
      if (!await exists()) throw TestFailure('the note was deleted by the other account');
      f.note('the other account got HTTP $status');
    });
    await f.step('Cancel the waiting task -> a late approve does nothing', () async {
      final cancel = find.byKey(const ValueKey('ac_cancel'));
      await f.scrollToBuilt(cancel, what: 'Cancel');
      await f.tap(cancel, settleSeconds: 4);
      await f.eventually('server: no pending approval', () async =>
          ((await api.getJson('/agent-core/approvals'))['approvals'] as List).isEmpty);
      final r = await f.net(() =>
          api.postJson('/agent-core/approvals/$apId', {'decision': 'approve'}));
      final st = (r['approval'] as Map)['status'];
      if (st == 'approved') throw TestFailure('a cancelled task\'s card was approved');
      await f.pumpFor(const Duration(seconds: 3));
      if (!await exists()) throw TestFailure('the note was deleted after Cancel');
      f.note('late approve -> approval status "$st", note kept');
      await f.shot('ag5-cancelled-kept');
    });
  }, timeout: const Duration(minutes: 5));

}

void _noLayoutError(RFlow f, String where) {
  final e = f.tester.takeException();
  if (e != null) throw TestFailure('layout error at 200% ($where): ${'$e'.split('\n').first}');
}

Future<int> _balance(RFlow f, ApiClient api) async =>
    ((await f.net(() => api.getJson('/credits/state')))['balance'] as num).toInt();

/// English again, on the phone AND the server profile (a later /me refresh
/// must not bring Bangla back — va5 run 49741012024 opened in Bangla).
Future<void> _english(RFlow f) async {
  f.tester.platformDispatcher.clearTextScaleFactorTestValue();
  await f.net(() => f.app.setLocale(const Locale('en')));
  await f.pumpFor(const Duration(seconds: 2));
}
