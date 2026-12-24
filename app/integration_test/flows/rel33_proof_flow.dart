// rel-33 (board row 33: Probashi corner + Budget & Remittance) — emulator
// E2E proof of the reliability fixes. Run AFTER the seed_rel33 seed (flag
// budget_remittance allow-listed for A; A's Budget & Remittance rows wiped;
// first-visit guide done; one unpaid bill "CI বিদ্যুৎ বিল" ৳১,৪০০ due on the
// 31st). The REAL app against the REAL server, in Bangla; every saved value
// is read back from the server.
//
//   r33_1  Budget & Remittance in Bangla: a Saudi riyal entry by the full form
//          with Bangla digits (৫০০ × ৩২.৫) -> server 500 SAR / ৳16,250 dated
//          the Dhaka day; edit the amount to ৬০০ -> the server row's taka is
//          RECOMPUTED (৳19,500 — bug: the stale ৳16,250 was kept); the month
//          total on the server = the sum of its entries
//   r33_2  the bill: a double tap on "Mark paid" -> the server records ONE
//          expense of ৳১,৪০০ (bug: two); the previous month -> a spending of
//          ৳৭৭৭ lands in THAT month on the server, not today (bug: today)
//   r33_3  no network -> an entry saved -> "waiting to sync" (rmt_pending) and
//          the entry stays on the phone; Bangla at 200 % text, no overflow;
//          back online -> reopened -> synced exactly ONCE (server count 1),
//          the waiting card gone; reopened again -> still one
import 'dart:io';

import 'package:assisto/api.dart';
import 'package:assisto/config.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import '../support/harness.dart';

// the seed's constants (backend/ci_e2e/management/commands/seed_rel33.py)
const _billName = 'CI বিদ্যুৎ বিল';

final _tag = DateTime.now().millisecondsSinceEpoch % 100000;
final AppLocalizations _bn = lookupAppLocalizations(const Locale('bn'));

Finder _sees(String s) => find.byWidgetPredicate((w) =>
    (w is Text && (w.data ?? w.textSpan?.toPlainText() ?? '').contains(s)) ||
    (w is RichText && w.text.toPlainText().contains(s)) ||
    (w is EditableText && w.controller.text.contains(s)));

ApiClient _apiA(RFlow f) => ApiClient.detached(f.app.api.token ?? '')..lang = 'bn';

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
  final file = 'r33_netspeed_${arg}_${_tag}_${DateTime.now().millisecondsSinceEpoch % 100000}';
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

/// The server's (Asia/Dhaka) wall clock.
DateTime _dhakaNow() {
  final u = DateTime.now().toUtc().add(const Duration(hours: 6));
  return DateTime(u.year, u.month, u.day, u.hour, u.minute);
}

String _iso(DateTime d) =>
    '${d.year.toString().padLeft(4, '0')}-${d.month.toString().padLeft(2, '0')}-${d.day.toString().padLeft(2, '0')}';

String _monthKey(DateTime d) => '${d.year.toString().padLeft(4, '0')}-${d.month.toString().padLeft(2, '0')}';

double _num(Object? v) => double.tryParse('${v ?? ''}') ?? 0;

/// Open Budget & Remittance (drawer search, like a user) and wait for its tabs.
Future<void> _open(RFlow f) async {
  await f.openFeature(_bn.rmtTitle, 'remittance');
  await f.waitFor(find.text(_bn.rmtTabBudget), seconds: 20, what: 'Budget and Remittance tabs');
  await f.waitFor(find.byKey(const ValueKey('rmt_prev_month')), seconds: 25, what: 'the month loaded');
  if (await f.appears(find.text(_bn.rmtGotIt), seconds: 2)) {
    await f.tap(find.text(_bn.rmtGotIt), settleSeconds: 2);
  }
}

/// Pick a currency in the entry form's list.
Future<void> _currency(RFlow f, String label) async {
  await f.tap(find.byKey(const ValueKey('rmt_currency')), settleSeconds: 1.5);
  final item = find.text(label);
  await f.waitFor(item, what: 'currency "$label" in the list');
  await f.tester.tap(item.last, warnIfMissed: false);
  await f.pumpFor(const Duration(milliseconds: 1200));
}

Future<void> _type(RFlow f, String key, String text) async {
  final field = find.byKey(ValueKey(key));
  await f.scrollToBuilt(field, what: key);
  await f.tester.ensureVisible(field);
  await f.tester.enterText(field, text);
  await f.tester.pump(const Duration(milliseconds: 400));
}

Future<void> _save(RFlow f) async {
  final save = find.byKey(const ValueKey('rmt_save'));
  await f.scrollToBuilt(save, what: 'সেভ on the entry form');
  await f.tester.ensureVisible(save);
  await f.tap(save, settleSeconds: 3);
}

/// A's entries of [month] whose note carries [note] (server read).
Future<List<Map>> _entries(ApiClient api, String month, String note) async {
  final r = await api.getJson('/remit/entries?month=$month');
  return ((r['results'] as List?) ?? const []).cast<Map>().where((e) => '${e['note']}' == note).toList();
}

/// The server's "actual" of one family category in [month].
Future<double> _actual(ApiClient api, String month, String key) async {
  final r = await api.getJson('/remit/overview?month=$month');
  final lines = (((r['plan'] as Map?) ?? const {})['lines'] as List? ?? const []).cast<Map>();
  final l = lines.firstWhere((l) => l['key'] == key, orElse: () => const {});
  return _num(l['actual']);
}

void registerRel33ProofFlows() {
  // ------------------------------------------------------------ r33_1
  realityFlow('r33_1_remit_bn_digits_edit_foreign_dhaka', 'Budget and Remittance',
      'A Saudi riyal entry with Bangla digits -> server 500 SAR / 16,250 taka on the Dhaka day; edit the amount -> the server recomputes the taka (19,500); month total = its entries',
      (f) async {
    await f.home();
    await _online(f);
    await _bangla(f);
    final api = _apiA(f);
    final mark = f.httpMark;
    final note = 'r33 SAR $_tag';
    final today = _dhakaNow();
    final month = _monthKey(today);
    late int id;
    await f.step('the full form in Bangla: ৫০০ সৌদি রিয়াল × ৩২.৫ -> Save', () async {
      await _open(f);
      await f.shot('r33-1-month');
      await f.tap(find.byKey(const ValueKey('rmt_add')), settleSeconds: 2);
      await f.waitFor(find.text(_bn.rmtAddEntryTitle), what: 'the add-entry form');
      await _currency(f, _bn.rmtCurSAR);
      await _type(f, 'rmt_amount', '৫০০');
      await _type(f, 'rmt_rate', '৩২.৫');
      await f.waitFor(find.byKey(const ValueKey('rhb_conv')), what: 'the conversion line');
      if (_sees('১৬,২৫০').evaluate().isEmpty) throw TestFailure('the form did not compute ৳১৬,২৫০');
      await _type(f, 'rmt_note', note);
      await f.shot('r33-1-form-sar');
      await _save(f);
      f.expectHttp('POST', '/remit/entries', since: mark);
      await f.eventually('500 SAR = 16,250 taka on the server, dated the Dhaka day', () async {
        final rows = await _entries(api, month, note);
        if (rows.length != 1) return false;
        final e = rows.single;
        id = (e['id'] as num).toInt();
        return e['currency'] == 'SAR' && _num(e['amount']) == 500 && _num(e['taka']) == 16250 &&
            e['received_on'] == _iso(today);
      }, seconds: 30);
    });
    await f.step('edit the amount to ৬০০ -> the server recomputes the taka (৳১৯,৫০০)', () async {
      final tile = find.byKey(ValueKey('rmt_entry_$id'));
      await f.scrollToBuilt(tile, seconds: 20, what: 'the saved entry on the month');
      await f.tap(tile, settleSeconds: 2);
      await f.waitFor(find.text(_bn.rmtEditEntryTitle), what: 'the edit form');
      await _type(f, 'rmt_amount', '৬০০');
      await f.pumpFor(const Duration(seconds: 1));
      final taka = f.tester.widget<TextFormField>(find.byKey(const ValueKey('rmt_taka'))).controller?.text;
      if (taka != '19500') throw TestFailure('the form kept the old taka ($taka, want 19500)');
      await f.shot('r33-1-edit');
      final m2 = f.httpMark;
      await _save(f);
      f.expectHttp('PATCH', '/remit/entries/$id', since: m2);
      await f.eventually('the server row: 600 SAR = 19,500 taka (never the stale 16,250)', () async {
        final rows = await _entries(api, month, note);
        return rows.length == 1 && _num(rows.single['amount']) == 600 && _num(rows.single['taka']) == 19500;
      }, seconds: 30);
      await f.waitFor(_sees('১৯,৫০০'), seconds: 15, what: '৳১৯,৫০০ on the month');
      await f.shot('r33-1-after-edit');
    });
    await f.step('the month total on the server = the sum of its entries', () async {
      final o = await f.net(() => api.getJson('/remit/overview?month=$month'));
      final all = await f.net(() => api.getJson('/remit/entries?month=$month'));
      final sum = ((all['results'] as List?) ?? const []).cast<Map>().fold<double>(0, (s, e) => s + _num(e['taka']));
      if ((_num(o['received']) - sum).abs() > 0.001 || sum < 19500) {
        throw TestFailure('month total ${o['received']} vs entries $sum');
      }
      _noServerError(f, mark, 'r33_1');
    });
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 6));

  // ------------------------------------------------------------ r33_2
  realityFlow('r33_2_bill_paid_once_past_month_spend', 'Budget and Remittance',
      'A double tap on Mark paid -> the server has ONE expense of the bill; previous month -> a spending lands in THAT month on the server',
      (f) async {
    await f.home();
    await _online(f);
    await _bangla(f);
    final api = _apiA(f);
    final mark = f.httpMark;
    final now = _dhakaNow();
    final month = _monthKey(now);
    final prev = _monthKey(DateTime(now.year, now.month - 1));
    late int billId;
    await f.step('the bill on the Budget tab: double tap "পরিশোধ হয়েছে" -> ONE expense on the server', () async {
      final o = await f.net(() => api.getJson('/remit/overview?month=$month'));
      final bill = ((o['bills'] as List?) ?? const []).cast<Map>().firstWhere((b) => b['name'] == _billName,
          orElse: () => throw TestFailure('the seed bill is missing: ${o['bills']}'));
      if (bill['paid'] == true) throw TestFailure('the seed bill is already paid this month (seed_rel33 not run?)');
      billId = (bill['id'] as num).toInt();
      final before = await f.net(() => _actual(api, month, 'other'));
      await _open(f);
      await f.tap(find.descendant(of: find.byType(Tab), matching: find.text(_bn.rmtTabBudget)), settleSeconds: 3);
      final btn = find.byKey(ValueKey('rmt_bill_paid_$billId'));
      await f.scrollToBuilt(btn, seconds: 20, what: 'Mark paid on the bill');
      await f.tester.ensureVisible(btn);
      await f.tester.pump();
      // a double tap: two taps before the next frame
      await f.tester.tap(btn, warnIfMissed: false);
      await f.tester.tap(btn, warnIfMissed: false);
      await f.pumpFor(const Duration(seconds: 4));
      await f.eventually('the bill is paid this month on the server', () async {
        final o2 = await api.getJson('/remit/overview?month=$month');
        return ((o2['bills'] as List?) ?? const []).cast<Map>().any((b) => b['id'] == billId && b['paid'] == true);
      }, seconds: 30);
      await f.pumpFor(const Duration(seconds: 3)); // a second request would land by now
      final after = await f.net(() => _actual(api, month, 'other'));
      if ((after - before - 1400).abs() > 0.001) {
        throw TestFailure('expected ONE expense of 1,400 taka; the month\'s "other" went $before -> $after');
      }
      final calls = f.h.recorder.hits.skip(mark).where((x) => x.method == 'POST' && x.path.contains('/remit/bills/$billId/paid'));
      if (calls.length != 1) throw TestFailure('${calls.length} "Mark paid" requests (want 1)');
      // the month reloads after the tap (the list starts at its top again):
      // scroll down to the bill card
      await f.scrollToBuilt(find.text(_bn.rmtBillPaid), seconds: 20, what: 'the paid chip');
      await f.shot('r33-2-bill-paid');
      // back up to the month switcher (the list builds lazily)
      final sw = find.byKey(const ValueKey('rmt_prev_month'));
      for (var i = 0; i < 30 && sw.hitTestable().evaluate().isEmpty; i++) {
        final sc = find.byWidgetPredicate((w) =>
            w is Scrollable && axisDirectionToAxis(w.axisDirection) == Axis.vertical).hitTestable();
        if (sc.evaluate().isEmpty) break;
        await f.tester.drag(sc.first, const Offset(0, 400), warnIfMissed: false);
        await f.tester.pump(const Duration(milliseconds: 350));
      }
    });
    await f.step('the previous month: a spending of ৳৭৭৭ lands in THAT month', () async {
      final beforePrev = await f.net(() => _actual(api, prev, 'food'));
      final beforeNow = await f.net(() => _actual(api, month, 'food'));
      final back = find.byKey(const ValueKey('rmt_prev_month')).hitTestable();
      await f.scrollToBuilt(find.byKey(const ValueKey('rmt_prev_month')), what: 'the month switcher');
      await f.tap(back, settleSeconds: 3);
      final add = find.byKey(const ValueKey('rmt_spend_add'));
      await f.scrollToBuilt(add, seconds: 20, what: 'add a spending');
      await f.tester.ensureVisible(add);
      await f.tap(add, settleSeconds: 2);
      await f.tap(find.byKey(const ValueKey('rmt_spend_food')), settleSeconds: 1);
      await f.tester.enterText(find.byKey(const ValueKey('rmt_spend_amount')), '৭৭৭');
      await f.tester.pump(const Duration(milliseconds: 400));
      await f.shot('r33-2-spend-prev');
      await f.tap(find.byKey(const ValueKey('rmt_sheet_save')), settleSeconds: 3);
      await f.eventually('food +777 in $prev on the server', () async {
        return ((await _actual(api, prev, 'food')) - beforePrev - 777).abs() < 0.001;
      }, seconds: 30);
      final nowFood = await f.net(() => _actual(api, month, 'food'));
      if ((nowFood - beforeNow).abs() > 0.001) {
        throw TestFailure('the past-month spending was dated this month ($beforeNow -> $nowFood)');
      }
      _noServerError(f, mark, 'r33_2');
    });
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 6));

  // ------------------------------------------------------------ r33_3
  realityFlow('r33_3_offline_honest_no_loss', 'Budget and Remittance',
      'No network -> an entry saved waits on the phone (rmt_pending), nothing lost; Bangla 200% text no overflow; back online -> synced exactly once',
      (f) async {
    await f.home();
    await _online(f);
    await _bangla(f);
    final api = _apiA(f);
    final mark = f.httpMark;
    final note = 'r33 offline $_tag';
    final month = _monthKey(_dhakaNow());
    await f.step('no network: save ৳১,২৩৪ -> "waiting to sync" on the phone; 200 % text, no overflow', () async {
      await _open(f);
      await _net(f, 'block');
      try {
        await f.tap(find.byKey(const ValueKey('rmt_add')), settleSeconds: 2);
        await f.waitFor(find.text(_bn.rmtAddEntryTitle), what: 'the add-entry form');
        await _currency(f, _bn.rmtCurBDT);
        await _type(f, 'rmt_amount', '১২৩৪');
        await _type(f, 'rmt_note', note);
        await _save(f);
        await f.waitFor(find.byKey(const ValueKey('rmt_pending')), seconds: 60, what: 'the waiting-to-sync card');
        if (_sees('১,২৩৪').evaluate().isEmpty) throw TestFailure('the waiting entry is not shown');
        await f.shot('r33-3-offline-pending');
        // Bangla at 200 % text: the waiting card and the form, no overflow
        f.tester.platformDispatcher.textScaleFactorTestValue = 2.0;
        try {
          await f.pumpFor(const Duration(seconds: 2));
          final e1 = f.tester.takeException();
          if (e1 != null) throw TestFailure('month at 200%: $e1');
          await f.shot('r33-3-pending-200');
          await f.tap(find.byKey(const ValueKey('rmt_add')), settleSeconds: 2);
          final e2 = f.tester.takeException();
          if (e2 != null) throw TestFailure('entry form at 200%: $e2');
          await f.shot('r33-3-form-200');
          await f.back();
        } finally {
          f.tester.platformDispatcher.clearTextScaleFactorTestValue();
        }
        await f.pumpFor(const Duration(seconds: 1));
      } finally {
        await _net(f, 'unblock');
      }
      final rows = await f.net(() => _entries(api, month, note));
      if (rows.isNotEmpty) throw TestFailure('the offline entry reached the server while offline: $rows');
    });
    await f.step('back online: reopen -> synced exactly once, the waiting card gone', () async {
      await f.backToHome();
      await _open(f);
      await f.eventually('the offline entry on the server, exactly once', () async {
        final rows = await _entries(api, month, note);
        return rows.length == 1 && _num(rows.single['taka']) == 1234;
      }, seconds: 40);
      await f.pumpFor(const Duration(seconds: 2));
      if (find.byKey(const ValueKey('rmt_pending')).evaluate().isNotEmpty) {
        await f.backToHome();
        await _open(f);
      }
      if (find.byKey(const ValueKey('rmt_pending')).evaluate().isNotEmpty) {
        throw TestFailure('still "waiting to sync" after the entry reached the server');
      }
      await f.shot('r33-3-synced');
    });
    await f.step('reopen once more -> still ONE on the server (no double)', () async {
      await f.backToHome();
      await _open(f);
      await f.pumpFor(const Duration(seconds: 3));
      final rows = await f.net(() => _entries(api, month, note));
      if (rows.length != 1) throw TestFailure('${rows.length} copies on the server (want 1)');
      _noServerError(f, mark, 'r33_3');
    });
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 7));
}
