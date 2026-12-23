// priv-16-21-26-30 (board rows 16 / 21 / 26 PRIVACY, 26 / 30 RELIABILITY) —
// emulator E2E proof. Run by e2e.yml with group=start+privrows
// (settings_e2eproof + the seed_priv_rows seed: agent_core + booking_bot for
// A, B and D; A = a shop with the booking page "priv-salon"; D = a stranger in
// nobody's My Circle). The REAL app against the REAL server; only the model's
// words are CI fakes (backend/ci_e2e/fakes.py, marked "(CI)").
//
//   pv1 (21)  Care Call consent on the SERVER: B sets a call for A -> A
//             accepts in the app; the stranger D gets 404 on every id
//             endpoint (edit / delete / voice / answer / consent); A's phone
//             sending 30 made-up "Done" slots tells B NOTHING; A blocks B in
//             My Circle -> the server tick does not ring A, the call leaves
//             A's list and A's Care Call screen; unblock restores
//   pv2 (16)  Agent Core: "delete my note" stops at the approval card on the
//             phone; B and the stranger D get 404 on A's run / cancel /
//             feedback / approval (the note stays, the run still waits); D
//             naming A's run as "follow_up" continues nothing; a saved fact
//             is 404 for D; A rejects -> the note is kept
//   pv3 (26)  Booking: B books A's salon in the app API, the retry (lost
//             answer) is the SAME booking; D gets 404 on B's booking and on
//             A's business (by id); B never sees a phone number; a broken id
//             is a clean 4xx (was a 500); A's own booking screen shows B
//   pv4 (30)  Language companion: a role-play reply cut at the output limit
//             (fake "CUT-CI") shows whole sentences only (never "{" or a half
//             word) and costs NOTHING (server balance unchanged, refund
//             noted); the 8-language pack role-play too; a full reply works;
//             no network -> honest message, nothing charged
import 'dart:io';

import 'package:assisto/api.dart';
import 'package:assisto/config.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/screens/booking/booking_biz_screen.dart';
import 'package:assisto/screens/lp2/lp_life.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import '../support/harness.dart';

final _tag = DateTime.now().millisecondsSinceEpoch % 100000;
final AppLocalizations _bn = lookupAppLocalizations(const Locale('bn'));
final AppLocalizations _en = lookupAppLocalizations(const Locale('en'));
const _phoneD = '01700000004'; // "Reality Selim": in nobody's My Circle (seed_priv_rows)

Finder _sees(String s) => find.byWidgetPredicate((w) =>
    (w is Text && (w.data ?? w.textSpan?.toPlainText() ?? '').contains(s)) ||
    (w is RichText && w.text.toPlainText().contains(s)) ||
    (w is SelectableText && (w.data ?? w.textSpan?.toPlainText() ?? '').contains(s)));

Finder _text2(String en, String bn) =>
    find.byWidgetPredicate((w) => w is Text && (w.data == en || w.data == bn));

/// The role-play Send button, by its tooltip in either app language.
Finder _sendButton() => find.byWidgetPredicate(
    (w) => w is IconButton && (w.tooltip == _en.lp2Send || w.tooltip == _bn.lp2Send));

ApiClient _apiA(RFlow f) => ApiClient.detached(f.app.api.token ?? '')..lang = 'en';

List<Map<String, dynamic>> _rows(Map<String, dynamic> r, String key) =>
    ((r[key] ?? const []) as List).whereType<Map>().map((e) => e.cast<String, dynamic>()).toList();

int _uid(Map<String, dynamic> me) => ((me['id'] ?? (me['user'] as Map?)?['id']) as num).toInt();

/// The HTTP status of one call (200 = it went through). The error is caught
/// INSIDE the runAsync (f.net swallows a throw -> null).
Future<int> _code(RFlow f, Future<Object?> Function() call) async =>
    await f.net(() async {
      try {
        await call();
        return 200;
      } on ApiException catch (e) {
        return e.status ?? -1;
      } catch (_) {
        return -2;
      }
    });

Future<void> _all404(RFlow f, String who, Map<String, Future<Object?> Function()> calls) async {
  final bad = <String>[];
  for (final e in calls.entries) {
    final c = await _code(f, e.value);
    if (c != 404) bad.add('${e.key} -> $c');
  }
  if (bad.isNotEmpty) throw TestFailure('$who was not refused with 404: ${bad.join('; ')}');
  f.note('$who: ${calls.length} id endpoints -> 404');
}

Future<double> _now(ApiClient api) async =>
    ((await api.getJson('/ci-e2e/outbox?kind=none'))['now'] as num).toDouble();

Future<List<Map<String, dynamic>>> _pushes(ApiClient api, double since) async =>
    _rows(await api.getJson('/ci-e2e/outbox?since=$since&kind=push'), 'rows');

Future<int> _balance(ApiClient api) async =>
    ((await api.getJson('/credits/state'))['balance'] as num).toInt();

String _two(int n) => n.toString().padLeft(2, '0');
String _hhmm(DateTime d) => '${_two(d.hour)}:${_two(d.minute)}';

/// A Care Call slot key (the server's: the instant on the Dhaka clock).
String _slot(DateTime utc) {
  final d = utc.toUtc().add(const Duration(hours: 6));
  return '${d.year}${_two(d.month)}${_two(d.day)}${_two(d.hour)}${_two(d.minute)}';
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

/// block = the phone cannot reach the test backend (runner-side TCP reset);
/// unblock = back. Same channel as the bloodguide / agentvoice flows.
Future<void> _net(RFlow f, String arg) async {
  final file = 'priv_net_${arg}_${_tag}_${DateTime.now().millisecondsSinceEpoch % 100000}';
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

/// Open the agent, type [goal], check the cost, Run (as agent_core_flow).
Future<void> _goal(RFlow f, String goal) async {
  await f.openRoute('agent_core', settleSeconds: 4);
  final input = await f.waitFor(find.byKey(const ValueKey('ac_goal_input')),
      seconds: 20, what: 'goal box');
  await f.tester.tap(input, warnIfMissed: false);
  await f.tester.enterText(input, goal);
  await f.pumpFor(const Duration(milliseconds: 500));
  final cost = find.byKey(const ValueKey('ac_check_cost'));
  await f.scrollToBuilt(cost, what: 'Check the cost');
  await f.tap(cost, settleSeconds: 2);
  await f.waitFor(find.byKey(const ValueKey('ac_estimate')), seconds: 20, what: 'cost card');
  final run = find.byKey(const ValueKey('ac_run'));
  await f.scrollToBuilt(run, what: 'Run button');
  await f.tap(run, settleSeconds: 4);
}

void registerPrivRowsFlows() {
  // ------------------------------------------------------------ pv1 (21)
  realityFlow('pv1_carecall_consent_server_side_stranger_404_block_stops', 'Care Call',
      'Consent on the server: stranger 404 on every id endpoint, made-up Done slots tell the family nothing, blocking in My Circle stops the server ring and the phone list',
      (f) async {
    await f.home();
    final api = _apiA(f);
    final apiB = await f.h.backend(userB: true);
    final apiD = await f.net(() => f.h.backendAs(_phoneD, 'reality-harness-d'));
    final aId = _uid(await f.net(() => api.getJson('/me')));
    final bId = _uid(await f.net(() => apiB.getJson('/me')));
    final text = 'ওষুধ খাওয়ার সময় (PV $_tag)';
    late int ccId;
    late DateTime next;
    await f.step('B sets a Care Call for A (30 min ahead on A\'s clock)', () async {
      await f.net(() => api.postJson('/family/brain/ping',
          {'tz_offset_min': DateTime.now().timeZoneOffset.inMinutes}));
      for (final c in _rows(await f.net(() => apiB.getJson('/carecall')), 'sent')) {
        if ('${c['text']}'.contains('(PV ')) {
          await f.net(() => apiB.postJson('/carecall/${c['id']}/delete', {}));
        }
      }
      final at = DateTime.now().add(const Duration(minutes: 30));
      final r = await f.net(() => apiB.postJson('/carecall', {
            'receiver_id': aId, 'text': text, 'time': _hhmm(at), 'repeat': 'daily'}));
      ccId = ((r['care_call'] as Map)['id'] as num).toInt();
      next = DateTime.parse('${(r['care_call'] as Map)['next_at']}');
      // quiet hours far from now (a new link starts 22:00-07:00; the CI clock is UTC)
      final q = DateTime.now().add(const Duration(hours: 12));
      await f.net(() => api.postJson('/carecall/quiet',
          {'start': _hhmm(q), 'end': _hhmm(q.add(const Duration(minutes: 1)))}));
    });
    await f.step('A opens Care Call -> the invite -> Accept (consent in the app)', () async {
      await f.openRoute('carecall');
      final accept = _text2(_en.ccAccept, _bn.ccAccept);
      await f.waitFor(accept, seconds: 20, what: 'the consent invite');
      await f.tap(accept, settleSeconds: 3);
      await f.eventually('the server has the consent', () async =>
          _rows(await apiB.getJson('/carecall'), 'sent')
              .any((c) => c['id'] == ccId && c['link'] == 'accepted'));
      await f.openRoute('carecall', settleSeconds: 4);
      await f.scrollToBuilt(_sees('(PV $_tag)'), seconds: 20, what: 'the call in A\'s list');
      await f.shot('pv1-accepted-in-list');
    });
    await f.step('the stranger D: every id endpoint is 404, nothing changes', () async {
      await _all404(f, 'D', {
        'edit': () => apiD.postJson('/carecall/$ccId', {'text': 'x', 'time': '10:00', 'repeat': 'daily'}),
        'delete': () => apiD.postJson('/carecall/$ccId/delete', {}),
        'voice': () => apiD.getJson('/carecall/$ccId/voice'),
        'answer': () => apiD.postJson('/carecall/ack',
            {'care_call_id': ccId, 'slot': _slot(next), 'action': 'done'}),
        'consent': () => apiD.postJson('/carecall/consent', {'setter_id': bId, 'accept': false}),
      });
      // the receiver may not edit or delete the setter's call either
      await _all404(f, 'A (receiver)', {
        'edit': () => api.postJson('/carecall/$ccId', {'text': 'x', 'time': '10:00'}),
        'delete': () => api.postJson('/carecall/$ccId/delete', {}),
      });
      final sent = _rows(await f.net(() => apiB.getJson('/carecall')), 'sent')
          .firstWhere((c) => c['id'] == ccId);
      if (sent['text'] != text || sent['link'] != 'accepted') {
        throw TestFailure('the call changed: $sent');
      }
      final mineD = await f.net(() => apiD.getJson('/carecall'));
      if ('$mineD'.contains('(PV $_tag)')) throw TestFailure('D sees the call: $mineD');
      for (final p in ['01700000001', '01700000002', '1700000001', '1700000002']) {
        if ('${await f.net(() => apiB.getJson('/carecall'))}'.contains(p)) {
          throw TestFailure('a phone number is in the Care Call answer');
        }
      }
    });
    await f.step('30 made-up "Done" slots from A\'s phone tell B nothing', () async {
      final since = await f.net(() => _now(api));
      final acks = <Map<String, dynamic>>[
        for (var d = 1; d <= 30; d++)
          {'care_call_id': ccId, 'slot': _slot(next.subtract(Duration(days: d, minutes: 7))),
           'action': 'done'},
      ];
      final r = await f.net(() => api.postJson('/carecall/acks', {'acks': acks}));
      if (r['ok'] != true) throw TestFailure('the queue was not answered: $r');
      final far = await _code(f, () => api.postJson('/carecall/ack',
          {'care_call_id': ccId, 'slot': _slot(next.subtract(const Duration(days: 90))),
           'action': 'done'}));
      if (far != 400) throw TestFailure('a slot 90 days ago: HTTP $far (want 400)');
      await f.pumpFor(const Duration(seconds: 3));
      final told = (await f.net(() => _pushes(api, since)))
          .where((p) => p['user_id'] == bId && '${p['push_kind']}' == 'carecall_status')
          .toList();
      if (told.isNotEmpty) throw TestFailure('B got ${told.length} "confirmed" pushes for made-up slots');
      final feed = _rows(await f.net(() => apiB.getJson('/carecall')), 'feed')
          .where((x) => x['care_call_id'] == ccId).toList();
      if (feed.isNotEmpty) throw TestFailure('B\'s feed shows ${feed.length} fake confirmations');
      f.note('31 made-up answers -> 0 pushes to the family');
    });
    int? edge;
    try {
      await f.step('A blocks B in My Circle -> no ring from the server, gone from A\'s list + screen', () async {
        edge = (_rows(await f.net(() => api.getJson('/circle/members')), 'results')
            .firstWhere((m) => '${m['name']}'.contains('Karim'))['id'] as num).toInt();
        await f.net(() => api.postJson('/circle/$edge/controls', {'blocked': true}));
        final since = await f.net(() => _now(api));
        final mins = next.difference(DateTime.now()).inMinutes + 2;
        await f.net(() => api.postJson('/ci-e2e/tick', {'job': 'carecall_tick', 'advance_min': mins}));
        await f.pumpFor(const Duration(seconds: 3));
        final rang = (await f.net(() => _pushes(api, since)))
            .where((p) => p['user_id'] == aId && '${p['push_kind']}' == 'carecall' &&
                '${(p['data'] as Map?)?['care_call_id']}' == '$ccId')
            .toList();
        if (rang.isNotEmpty) throw TestFailure('A was rung ${rang.length}x after blocking B');
        final recv = _rows(await f.net(() => api.getJson('/carecall')), 'received');
        if (recv.any((c) => c['id'] == ccId)) throw TestFailure('the call is still in A\'s list');
        await f.openRoute('carecall', settleSeconds: 4);
        await f.pumpFor(const Duration(seconds: 2));
        if (_sees('(PV $_tag)').evaluate().isNotEmpty) {
          throw TestFailure('A\'s Care Call screen still shows the call (its alarm would ring)');
        }
        await f.shot('pv1-blocked-gone');
      });
    } finally {
      if (edge != null) {
        await f.net(() => api.postJson('/circle/$edge/controls', {'blocked': false}));
      }
      await f.net(() => apiB.postJson('/carecall/$ccId/delete', {}));
    }
  }, timeout: const Duration(minutes: 6));

  // ------------------------------------------------------------ pv2 (16)
  realityFlow('pv2_agent_approval_only_owner_cross_account_404', 'Agent Core',
      'Delete stops at the approval card; B and the stranger get 404 on run / cancel / feedback / approval (note kept); follow_up naming that run continues nothing; a saved fact is 404 for D; Reject keeps the note',
      (f) async {
    await f.home();
    final api = _apiA(f);
    final apiB = await f.h.backend(userB: true);
    final apiD = await f.net(() => f.h.backendAs(_phoneD, 'reality-harness-d'));
    final title = 'PV locker $_tag';
    await f.net(() => api.createItem('notes', {'title': title, 'body': 'e2e'}));
    final noteId = (await f.net(() => api.listItems('notes')))
        .firstWhere((n) => n['title'] == title)['id'];
    Future<bool> exists() async =>
        (await f.net(() => api.listItems('notes'))).any((n) => n['id'] == noteId);
    late int apId, runId;
    await f.step('"Delete my note" stops at the approval card on the phone', () async {
      await _goal(f, 'Delete my note "$title"');
      final ap = ((await f.net(() => api.getJson('/agent-core/approvals')))['approvals'] as List)
          .cast<Map>();
      if (ap.length != 1) throw TestFailure('expected 1 pending approval, got ${ap.length}');
      apId = (ap.first['id'] as num).toInt();
      runId = (ap.first['run'] as num).toInt();
      await f.scrollToBuilt(find.byKey(ValueKey('ac_approval_$apId')), seconds: 30,
          what: 'approval card');
      if (!await exists()) throw TestFailure('the note was deleted before any approval');
      await f.shot('pv2-approval-card');
    });
    await f.step('B and the stranger D: 404 on every id endpoint; nothing changes', () async {
      for (final e in {'B': apiB, 'D': apiD}.entries) {
        final c = e.value;
        await _all404(f, e.key, {
          'run': () => c.getJson('/agent-core/runs/$runId'),
          'cancel': () => c.postJson('/agent-core/runs/$runId/cancel', {}),
          'feedback': () => c.postJson('/agent-core/runs/$runId/feedback', {'value': -1}),
          'approve': () => c.postJson('/agent-core/approvals/$apId', {'decision': 'approve'}),
          'reject': () => c.postJson('/agent-core/approvals/$apId', {'decision': 'reject'}),
        });
        final runs = await f.net(() => c.getJson('/agent-core/runs'));
        if ('$runs'.contains(title)) throw TestFailure('${e.key} lists A\'s goal');
        final aps = await f.net(() => c.getJson('/agent-core/approvals'));
        if (_rows(aps, 'approvals').isNotEmpty) throw TestFailure('${e.key} sees an approval');
      }
      if (!await exists()) throw TestFailure('the note was deleted by another account');
      final run = await f.net(() => api.getJson('/agent-core/runs/$runId'));
      if (run['state'] != 'waiting_approval' || run['feedback'] != 0) {
        throw TestFailure('A\'s run changed: state=${run['state']} feedback=${run['feedback']}');
      }
    });
    await f.step('D names A\'s run as follow_up -> continues nothing, sees nothing', () async {
      final r = await f.net(() async {
        try {
          return await apiD.postJson('/agent-core/goals',
              {'text': 'and what about tomorrow?', 'follow_up': runId, 'client_id': 'pv2-$_tag'});
        } on ApiException catch (e) {
          return <String, dynamic>{'_status': e.status};
        }
      });
      if (r.containsKey('_status')) {
        f.note('D\'s goal refused (${r['_status']}) — nothing continued either');
      } else {
        if (r['follow_up'] != null) throw TestFailure('D continued run ${r['follow_up']}');
        if ('$r'.contains(title)) throw TestFailure('D\'s answer carries A\'s goal');
      }
      if (!await exists()) throw TestFailure('"undo"/follow-up touched A\'s note');
    });
    await f.step('a saved fact ("AI knows") is 404 for D', () async {
      final fact = await f.net(() => api.postJson('/agent-core/memory',
          {'type': 'person', 'label': 'PV Ammu', 'value': 'my mother'}));
      final fid = (fact['id'] as num).toInt();
      try {
        await _all404(f, 'D', {
          'read': () => apiD.getJson('/agent-core/memory/$fid'),
          'edit': () => apiD.patchJson('/agent-core/memory/$fid', {'value': 'changed'}),
          'delete': () => apiD.deleteJson('/agent-core/memory/$fid'),
          'confirm': () => apiD.postJson('/agent-core/memory/$fid/confirm', {}),
        });
        final mine = await f.net(() => api.getJson('/agent-core/memory/$fid'));
        if (mine['value'] != 'my mother') throw TestFailure('A\'s fact changed: $mine');
        final listD = await f.net(() => apiD.getJson('/agent-core/memory'));
        if ('$listD'.contains('PV Ammu')) throw TestFailure('D lists A\'s fact');
      } finally {
        await f.net(() => api.deleteJson('/agent-core/memory/$fid'));
      }
    });
    await f.step('A rejects on the phone -> the note is kept', () async {
      final rej = find.byKey(ValueKey('ac_reject_$apId'));
      await f.scrollToBuilt(rej, seconds: 20, what: 'Reject');
      await f.tap(rej, settleSeconds: 4);
      await f.eventually('server: approval rejected', () async =>
          ((await api.getJson('/agent-core/approvals'))['approvals'] as List).isEmpty);
      if (!await exists()) throw TestFailure('Reject still deleted the note');
      await f.shot('pv2-rejected-kept');
    });
  }, timeout: const Duration(minutes: 6));

  // ------------------------------------------------------------ pv3 (26)
  realityFlow('pv3_booking_retry_one_seat_cross_account_404', 'Booking bot',
      'B books the salon of A, the retry is the same booking; D gets 404 on that booking and on the business of A; no phone number for B; broken ids are 4xx; the shop screen of A shows B',
      (f) async {
    await f.home();
    final api = _apiA(f);
    final apiB = await f.h.backend(userB: true);
    final apiD = await f.net(() => f.h.backendAs(_phoneD, 'reality-harness-d'));
    late int svc, bid, bizId;
    late String start;
    await f.step('B books in the app API; the retry is the SAME booking (one seat)', () async {
      final page = await f.net(() => apiB.getJson('/booking/p/priv-salon'));
      if (page['taking_bookings'] != true) throw TestFailure('the salon is not taking bookings: $page');
      svc = ((page['services'] as List).first['id'] as num).toInt();
      final d = DateTime.now().toUtc().add(const Duration(hours: 6 + 24));
      final day = '${d.year}-${_two(d.month)}-${_two(d.day)}';
      final slots = _rows(await f.net(() =>
          apiB.getJson('/booking/p/priv-salon/slots?service=$svc&day=$day')), 'slots');
      if (slots.isEmpty) throw TestFailure('no free time tomorrow');
      start = '${slots[slots.length ~/ 2]['start']}';
      final r1 = await f.net(() => apiB.postJson('/booking/p/priv-salon/book',
          {'service': svc, 'start': start, 'note': 'PV $_tag'}));
      bid = (r1['id'] as num).toInt();
      bizId = ((r1['business'] as Map)['id'] as num).toInt();
      final r2 = await f.net(() => apiB.postJson('/booking/p/priv-salon/book',
          {'service': svc, 'start': start, 'note': 'PV $_tag'}));
      if (r2['id'] != bid || r2['already_booked'] != true) {
        throw TestFailure('the retry made booking ${r2['id']} (want $bid, already_booked)');
      }
      if (r1.containsKey('customer_phone') || r2.containsKey('customer_phone')) {
        throw TestFailure('the customer answer carries a phone field');
      }
      final mine = _rows(await f.net(() => apiB.getJson('/booking/mine')), 'upcoming')
          .where((b) => b['id'] == bid).toList();
      if (mine.length != 1) throw TestFailure('B lists ${mine.length} bookings (want 1)');
    });
    await f.step('the stranger D: 404 on B\'s booking and on A\'s business by id', () async {
      await _all404(f, 'D', {
        'cancel B\'s booking': () => apiD.postJson('/booking/mine/$bid/action', {'action': 'cancelled'}),
        'move B\'s booking': () => apiD.postJson('/booking/mine/$bid/action',
            {'action': 'reschedule', 'start': start}),
        'B\'s free times': () => apiD.getJson('/booking/mine/$bid/slots'),
        'A\'s page settings': () => apiD.getJson('/booking/biz?business=$bizId'),
        'A\'s booking list': () => apiD.getJson('/booking/biz/bookings?business=$bizId&scope=upcoming'),
        'A\'s booking': () => apiD.getJson('/booking/biz/bookings/$bid?business=$bizId'),
        'A\'s booking action': () => apiD.postJson('/booking/biz/bookings/$bid/action',
            {'business': bizId, 'action': 'cancelled'}),
        'A\'s blocked numbers': () => apiD.getJson('/booking/biz/blocks?business=$bizId'),
      });
      final mineD = await f.net(() => apiD.getJson('/booking/mine'));
      if (_rows(mineD, 'upcoming').any((b) => b['id'] == bid)) throw TestFailure('D lists B\'s booking');
      final still = _rows(await f.net(() => apiB.getJson('/booking/mine')), 'upcoming')
          .firstWhere((b) => b['id'] == bid);
      if (still['status'] != 'confirmed') throw TestFailure('B\'s booking changed: ${still['status']}');
    });
    await f.step('broken ids are a clean 4xx (were HTTP 500)', () async {
      for (final p in ['/booking/p/priv-salon/slots?service=abc', '/booking/p/priv-salon/days?service=1x']) {
        final c = await _code(f, () => apiB.getJson(p));
        if (c < 400 || c >= 500) throw TestFailure('$p -> HTTP $c');
      }
      final c = await _code(f, () => apiB.postJson('/booking/p/priv-salon/book',
          {'service': 'abc', 'start': start}));
      if (c != 400) throw TestFailure('book with service "abc" -> HTTP $c');
    });
    await f.step('A (the shop) sees B\'s booking on the phone, with the number only for the shop', () async {
      final mine = await f.net(() => api.getJson('/booking/biz/bookings/$bid'));
      if ('${mine['customer_phone'] ?? ''}'.isEmpty) throw TestFailure('the shop cannot see the number');
      await f.pushScreen(const BookingBizScreen(guide: false, initialTab: 1), settleSeconds: 4);
      await f.scrollToBuilt(_sees('Karim'), seconds: 25, what: 'B in the upcoming list');
      await f.shot('pv3-shop-upcoming');
      await f.net(() => api.postJson('/booking/biz/bookings/$bid/action', {'action': 'cancelled'}));
    });
  }, timeout: const Duration(minutes: 5));

  // ------------------------------------------------------------ pv4 (30)
  realityFlow('pv4_lp_cut_reply_whole_sentences_not_charged_offline_honest', 'Language companion',
      'A role-play reply cut at the limit shows whole sentences only and costs nothing (balance unchanged); the 8-language pack too; a full reply works; no network -> honest, nothing charged',
      (f) async {
    await f.home();
    final api = _apiA(f);
    late Map<String, dynamic> sc;
    await f.step('the cut reply through the API: whole sentences, refunded', () async {
      final life = _rows(await f.net(() => api.getJson('/lp/content/life')), 'items');
      if (life.isEmpty) throw TestFailure('no Life English scenarios');
      sc = life.first;
      final b0 = await f.net(() => _balance(api));
      final r = await f.net(() => api.postJson('/lp/life/roleplay',
          {'scenario_id': sc['id'], 'message': 'CUT-CI I want to open an account', 'history': []}));
      final b1 = await f.net(() => _balance(api));
      if (r['ai_state'] != 'used') throw TestFailure('ai_state ${r['ai_state']}: $r');
      final reply = '${r['reply']}';
      if (reply != 'Sure. Please show me your NID card (CI).') throw TestFailure('reply "$reply"');
      if (r['cut'] != true || r['credits_used'] != 0) throw TestFailure('not marked cut / charged: $r');
      if (b1 != b0) throw TestFailure('the cut reply cost ${b0 - b1} credits');
      f.note('cut reply -> "$reply", balance $b0 -> $b1, free=${r['free']}');
      // the 8-language pack role-play (Learn): same rule
      final p = await f.net(() => api.postJson('/learn/en/roleplay',
          {'scenario_id': 'airport', 'message': 'CUT-CI I am here for work.', 'history': []}));
      final b2 = await f.net(() => _balance(api));
      final pr = '${p['reply'] ?? ''}';
      if (pr.contains('{') || (pr.isNotEmpty && !pr.endsWith('.'))) throw TestFailure('pack reply "$pr"');
      if (p['ai_state'] == 'used' && (p['cut'] != true || p['credits_charged'] != 0)) {
        throw TestFailure('pack cut reply charged: $p');
      }
      if (b2 != b1) throw TestFailure('the pack cut reply cost ${b1 - b2} credits');
    });
    await f.step('on the phone: the cut reply shows whole sentences only, nothing charged', () async {
      final b0 = await f.net(() => _balance(api));
      await f.pushScreen(LpRolePlayScreen(scenario: sc), settleSeconds: 3);
      await f.tap(find.byKey(const Key('lp2-type')), settleSeconds: 1);
      final box = await f.waitFor(find.byType(TextField), what: 'the typing box');
      await f.tester.enterText(box.first, 'CUT-CI I want to open a savings account');
      await f.tap(_sendButton(), settleSeconds: 2);
      await f.waitFor(_sees('Please show me your NID card (CI).'), seconds: 30, what: 'the officer\'s reply');
      if (_sees('Then we can').evaluate().isNotEmpty || _sees('{"reply"').evaluate().isNotEmpty) {
        throw TestFailure('a cut half sentence / raw JSON is on screen');
      }
      await f.shot('pv4-cut-whole-sentences');
      final b1 = await f.net(() => _balance(api));
      if (b1 != b0) throw TestFailure('the cut reply on the phone cost ${b0 - b1} credits');
    });
    await f.step('a full reply works as before', () async {
      final box = find.byType(TextField);
      await f.tester.enterText(box.first, 'I would like a savings account please');
      await f.tap(_sendButton(), settleSeconds: 2);
      await f.waitFor(_sees('How can I help you today? (CI)'), seconds: 30, what: 'the full reply');
    });
    await f.step('no network: honest message, the line is not lost silently, nothing charged', () async {
      final b0 = await f.net(() => _balance(api));
      await _net(f, 'block');
      try {
        final box = find.byType(TextField);
        await f.tester.enterText(box.first, 'Where do I sign PV$_tag');
        await f.tap(_sendButton(), settleSeconds: 2);
        final end = DateTime.now().add(const Duration(seconds: 40));
        while (DateTime.now().isBefore(end) && _sees('PV$_tag').evaluate().isNotEmpty) {
          await f.tester.pump(const Duration(milliseconds: 250));
        }
        await f.pumpFor(const Duration(seconds: 2));
        if (_sees('PV$_tag').evaluate().isNotEmpty) {
          throw TestFailure('an unsent line stayed in the chat as if it was sent');
        }
        if (find.byType(LpRolePlayScreen).evaluate().isEmpty) throw TestFailure('the screen closed');
        await f.shot('pv4-offline-honest');
      } finally {
        await _net(f, 'unblock');
      }
      final b1 = await f.net(() => _balance(api));
      if (b1 != b0) throw TestFailure('offline cost ${b0 - b1} credits');
    });
  }, timeout: const Duration(minutes: 6));
}
