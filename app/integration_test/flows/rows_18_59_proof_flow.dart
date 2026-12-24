// ci/rows-18-59 (23 Dec): board rows 18 + 59 on the emulator, end to end,
// with the REAL app against the REAL in-runner server (e2e.yml groups
// start+callmoney / start+kidaudio). Host actions (modem SMS, SIM call,
// Notification access, shade taps, Home -> launcher) go through
// `REALITY_HOST <verb> <file>` -> tools/reality/run_flows.sh ->
// tools/reality/notif_host.py. Sample data only.
//
// Row 18 — after-call note + money from notifications:
//   cm1  bKash SMS at the emulator MODEM -> the phone's SMS app notifies ->
//        Assisto's NotificationListenerService (allow-list, OTP filter,
//        on-phone queue) -> "৳500 — save to khata?" prompt -> a real tap in
//        the shade -> review card (TrxID, amount) -> Income -> Save -> the
//        khata row on the SERVER (number masked, TrxID kept, source
//        notification); the same SMS again -> ONE card marked "maybe already
//        saved" (nothing saved twice); a bKash OTP -> no prompt at all.
//   cm2  a SIM call on the emulator (rings, answered, 12 s, hung up) ->
//        "Call ended — anything to remember?" -> a real tap -> the note
//        sheet ("this call was not recorded") -> typed words -> drafts ->
//        "Type a name" (a customer who is not in My Circle) -> Confirm -> the
//        due row on the SERVER; a reminder draft -> Confirm -> server.
//   Speeds are measured and written into the flow note (device clock):
//   SMS at the modem -> prompt posted, tap -> review card on screen,
//   Save -> server row; call hung up -> prompt; tap -> sheet; Confirm ->
//   server row.
//
// Row 59 — the child's emergency audio (THIS phone = the child A; the
// verified parent E is a second account on the server, seed_rows_18_59):
//   kau1 E asks (birth year) -> A confirms the year and agrees on the REAL
//        screen -> E tries to listen with NO emergency -> refused, and A sees
//        the refused try in its own log -> A holds SOS on the phone -> E asks
//        again -> the server's high-priority "listen" push (CI outbox = what
//        FCM delivers) reaches the app's foreground handler -> the VISIBLE
//        notice + Stop is in Android's notification list FIRST, then an
//        ordinary Circle voice call to E is on screen -> Stop on the
//        notification (a real tap in the shade) ends the session on the
//        server and the call on the phone; a second request is picked up by
//        a real RESUME (Home -> launcher) and E stops it; both are in A's
//        log; "I'm safe" -> refused (no emergency); A turns it off on the
//        phone -> refused (no consent). Never a silent path: every live
//        session must report notice_shown and the notice must be listed.
import 'dart:io';

import 'package:assisto/api.dart';
import 'package:assisto/push/push_service.dart' show PushService;
import 'package:assisto/screens/circle_call_screen.dart';
import 'package:assisto/screens/settings_screen.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import '../support/harness.dart';
import 'sos_journey_flow.dart' show holdSos, releaseSosFinger;

const _parentPhone = '01700000006'; // E (seed_reality "Reality Dipu")
const _trx = '9JK7AB12CD';
const _loanPerson = 'Karim Store';

// ------------------------------------------------------------ host verbs
int _hostN = 0;

/// `REALITY_HOST <verb> <file>`: the CI host runs adb and pushes the output
/// back as the ack file (tools/reality/run_flows.sh host_verb). Waits in
/// real time only (no pump): the app may be paused while the host works.
Future<Map<String, String>> _host(RFlow f, String verb, {int seconds = 150}) async {
  final file = '${f.r.id}_${verb}_${_hostN++}';
  final d = await f.tester.runAsync(() => f.h.outDir());
  final ack = File('${d!.path}/acks/$file');
  // ignore: avoid_print
  print('REALITY_HOST $verb $file');
  final out = await f.tester.runAsync(() async {
    final end = DateTime.now().add(Duration(seconds: seconds));
    while (DateTime.now().isBefore(end)) {
      if (await ack.exists()) {
        await Future<void>.delayed(const Duration(milliseconds: 400));
        return ack.readAsString();
      }
      await Future<void>.delayed(const Duration(milliseconds: 300));
    }
    return null;
  });
  if (out == null) throw TestFailure('the CI host never did "$verb" (no ack in ${seconds}s)');
  f.note('host $verb: ${out.trim().split('\n').join(' | ')}');
  final kv = <String, String>{};
  for (final l in out.split('\n')) {
    final i = l.indexOf('=');
    if (i > 0) kv.putIfAbsent(l.substring(0, i).trim(), () => l.substring(i + 1).trim());
  }
  return kv;
}

int _n(Map<String, String> kv, String k) => int.tryParse(kv[k] ?? '') ?? -1;

int _nowMs() => DateTime.now().millisecondsSinceEpoch;

String _ascii(String s) {
  final b = StringBuffer();
  for (final c in s.codeUnits) {
    b.writeCharCode(c >= 0x09E6 && c <= 0x09EF ? 0x30 + c - 0x09E6 : c);
  }
  return b.toString();
}

/// A widget whose key is a ValueKey<String> starting with [prefix].
Finder _keyPrefix(String prefix) => find.byWidgetPredicate((w) {
      final k = w.key;
      return k is ValueKey<String> && k.value.startsWith(prefix);
    });

/// Text (Bangla or ASCII digits) equal to [s] after digit folding.
Finder _textAscii(String s) =>
    find.byWidgetPredicate((w) => w is Text && w.data != null && _ascii(w.data!) == s);

Finder _textHas(String s) =>
    find.byWidgetPredicate((w) => w is Text && w.data != null && _ascii(w.data!).contains(s));

// ------------------------------------------------------------ row 18 bits
Future<void> _openCallMoneySettings(RFlow f) async {
  await f.backToHome();
  await f.pushScreen(const SettingsScreen(), settleSeconds: 3);
  final tile = find.byKey(const ValueKey('cmn_settings_tile'));
  await f.scrollTo(tile);
  await f.waitFor(tile, what: 'Settings -> after-call note & money tile');
  await f.tap(tile, settleSeconds: 2);
  await f.waitFor(find.byKey(const ValueKey('cmn_settings_list')), what: 'call note & money settings');
}

/// Turns one switch ON through its consent screen (only if it is off).
Future<void> _switchOn(RFlow f, String feature) async {
  final sw = find.byKey(ValueKey(feature == 'money' ? 'cmn_switch_money' : 'cmn_switch_call'));
  await f.scrollTo(sw);
  await f.waitFor(sw, what: '$feature switch');
  if (f.tester.widget<SwitchListTile>(sw).value) return;
  await f.tap(sw, settleSeconds: 2);
  final agree = find.byKey(ValueKey('cmn_agree_$feature'));
  if (await f.appears(find.byKey(ValueKey('cmn_consent_$feature')), seconds: 8)) {
    await f.shot('consent_$feature');
    await f.scrollTo(agree);
    await f.tap(agree, settleSeconds: 3);
  }
  await f.waitFor(find.byKey(const ValueKey('cmn_settings_list')), what: 'back on settings');
  await f.scrollTo(sw);
  if (!f.tester.widget<SwitchListTile>(sw).value) {
    throw TestFailure('$feature switch still OFF after the consent');
  }
}

Future<void> _accessAndListener(RFlow f, {required bool money, required bool call}) async {
  await f.step('Notification access granted (what the user does in Android Settings)', () async {
    final kv = await _host(f, 'cm_access');
    if (_n(kv, 'granted') < 1) throw TestFailure('Notification access not granted: $kv');
  });
  await f.step('Settings -> switch ON behind its consent screen', () async {
    await _openCallMoneySettings(f);
    if (money) await _switchOn(f, 'money');
    if (call) await _switchOn(f, 'call');
    // the Android access card says it is on (no trip to Android Settings)
    await f.waitFor(find.text(f.t.clnAccessOn), what: 'access card: on');
    await f.shot('settings_on');
  });
  await f.step('Android has bound Assisto\'s listener', () async {
    final kv = await _host(f, 'cm_live');
    if (_n(kv, 'listener_live') != 1) throw TestFailure('the listener is not bound: $kv');
  });
}

Future<List<Map<String, dynamic>>> _txns(RFlow f, ApiClient api) =>
    f.net(() => api.listItems('transactions'));

void registerCallMoneyProofFlows() {
  realityFlow('cm1_money_notif_review_save', 'Money',
      'Money from notifications: bKash SMS at the modem -> listener -> "৳500 — save to khata?" -> real tap -> review card -> Income -> Save -> server khata row (number masked, TrxID); same SMS again -> one card, flagged; OTP -> no prompt',
      (f) async {
    await f.home();
    final api = await f.h.backend();
    final speeds = <String, int>{};
    await _accessAndListener(f, money: true, call: false);

    await f.step('a bKash SMS arrives -> "৳500 — save to khata?" prompt', () async {
      final kv = await _host(f, 'cm_sms_bkash');
      if (_n(kv, 'found') != 1) throw TestFailure('no prompt for a real bKash payment: $kv');
      speeds['sms_to_prompt_posted_ms'] = _n(kv, 'posted_ms');
      speeds['sms_to_prompt_seen_ms'] = _n(kv, 'seen_ms');
      speeds['sms_app_posted_ms'] = _n(kv, 'sms_app_posted_ms');
    });

    late String rowKey;
    await f.step('tap the prompt in the shade -> the review card opens on it', () async {
      final kv = await _host(f, 'cm_tap_money');
      if (_n(kv, 'tapped') != 1) throw TestFailure('could not tap the prompt: $kv');
      final row = _keyPrefix('cmn_row_');
      await f.waitFor(row, seconds: 20, what: 'review card from the prompt');
      final seen = _nowMs();
      speeds['tap_to_card_ms_max'] = seen - _n(kv, 'tap_dev_ms_before');
      speeds['tap_to_card_ms_min'] = seen - _n(kv, 'tap_dev_ms_after');
      rowKey = (f.tester.widget(row.first).key as ValueKey<String>).value;
      final card = find.byKey(ValueKey(rowKey));
      expect(find.descendant(of: card, matching: _textHas('500')), findsWidgets);
      expect(find.descendant(of: card, matching: find.text(f.t.clnTrx(_trx))), findsOneWidget);
      if (find.descendant(of: card, matching: find.text(f.t.clnDuplicate)).evaluate().isNotEmpty) {
        throw TestFailure('a first payment is flagged as a duplicate');
      }
      await f.shot('review_card');
    });

    await f.step('Income -> Save -> the khata row is on the server', () async {
      final id = rowKey.substring('cmn_row_'.length);
      await f.tap(find.byKey(ValueKey('cmn_inc_$id')), settleSeconds: 0.5);
      final mark = f.httpMark;
      final t0 = _nowMs();
      await f.tester.tap(find.byKey(ValueKey('cmn_save_$id')));
      await f.waitFor(find.text(f.t.clnSaved), seconds: 20, what: '"saved" snackbar');
      speeds['save_to_snackbar_ms'] = _nowMs() - t0;
      Map<String, dynamic>? row;
      await f.eventually('the khata row on the server', () async {
        final l = await api.listItems('transactions');
        row = l.where((x) => '${x['ref']}' == _trx).firstOrNull;
        return row != null;
      }, seconds: 30);
      speeds['save_to_server_row_ms'] = _nowMs() - t0;
      final r = row!;
      if (double.tryParse('${r['amount']}') != 500 || r['kind'] != 'income' || r['source'] != 'notification') {
        throw TestFailure('wrong khata row: $r');
      }
      final note = '${r['note']}';
      if (note.contains('01712345678') || !note.contains('017*****678')) {
        throw TestFailure('the sender\'s number is not masked in the note: "$note"');
      }
      f.expectHttp('POST', '/transactions', since: mark);
      f.expectNoServerErrors(since: mark);
      await f.pumpFor(const Duration(seconds: 1));
      if (find.byKey(ValueKey(rowKey)).evaluate().isNotEmpty) throw TestFailure('saved card still listed');
      await f.shot('saved');
    });

    await f.step('the same SMS again -> ONE card, marked "maybe already saved"; Ignore -> still one row', () async {
      final kv = await _host(f, 'cm_sms_bkash_again');
      if (_n(kv, 'found') != 1) throw TestFailure('the listener stopped after the first save: $kv');
      await _openCallMoneySettings(f);
      final rev = find.byKey(const ValueKey('cmn_review'));
      await f.scrollTo(rev);
      await f.tap(rev, settleSeconds: 3);
      final row = _keyPrefix('cmn_row_');
      await f.waitFor(row, seconds: 15, what: 'the repeated payment card');
      if (row.evaluate().length != 1) throw TestFailure('${row.evaluate().length} cards for one payment');
      final key = (f.tester.widget(row.first).key as ValueKey<String>).value;
      expect(find.descendant(of: find.byKey(ValueKey(key)), matching: find.text(f.t.clnDuplicate)),
          findsOneWidget);
      await f.shot('duplicate_flagged');
      await f.tap(find.byKey(ValueKey('cmn_ignore_${key.substring('cmn_row_'.length)}')), settleSeconds: 2);
      final n = (await _txns(f, api)).where((x) => '${x['ref']}' == _trx).length;
      if (n != 1) throw TestFailure('$n khata rows for one TrxID');
    });

    await f.step('rel-17-18: the same TrxID from another phone / a resend -> still ONE row', () async {
      final r = (await _txns(f, api)).firstWhere((x) => '${x['ref']}' == _trx);
      final again = await f.net(() => api.createItem('transactions', {
            'account': r['account'], 'kind': 'income', 'amount': '500.00', 'category': '',
            'note': 'resend', 'date': r['date'], 'source': 'notification', 'ref': _trx.toLowerCase()}));
      if (again['id'] != r['id']) throw TestFailure('a second khata row ${again['id']} for TrxID $_trx');
      final n = (await _txns(f, api)).where((x) => '${x['ref']}'.toUpperCase() == _trx.toUpperCase()).length;
      if (n != 1) throw TestFailure('$n khata rows for one TrxID');
    });

    await f.step('a bKash OTP -> no prompt, nothing to review', () async {
      final kv = await _host(f, 'cm_sms_otp');
      if (_n(kv, 'found') != 0) throw TestFailure('an OTP made a money prompt: $kv');
      await _openCallMoneySettings(f);
      final rev = find.byKey(const ValueKey('cmn_review'));
      await f.scrollTo(rev);
      await f.tap(rev, settleSeconds: 3);
      await f.waitFor(find.byKey(const ValueKey('cmn_review_list')), what: 'review list');
      if (_keyPrefix('cmn_row_').evaluate().isNotEmpty) throw TestFailure('the OTP is waiting for review');
      await f.shot('otp_nothing');
    });
    f.note('SPEED ${speeds.entries.map((e) => '${e.key}=${e.value}').join(' ')}');
  }, timeout: const Duration(minutes: 8));

  realityFlow('cm2_callnote_sim_call', 'Personal',
      'After-call note: SIM call (rings, answered, 12 s, hung up) -> "Call ended — anything to remember?" -> real tap -> sheet (not recorded) -> words -> drafts -> type a name -> Confirm -> server due row (+ reminder)',
      (f) async {
    await f.home();
    final api = await f.h.backend();
    final speeds = <String, int>{};
    await _accessAndListener(f, money: false, call: true);
    await f.backToHome();

    await f.step('a SIM call ends -> prompt -> tap -> the note sheet opens', () async {
      final kv = await _host(f, 'cm_call_tap', seconds: 260);
      if (_n(kv, 'answered') != 1) f.note('the emulator call was not seen as answered: $kv');
      if (_n(kv, 'found') != 1) throw TestFailure('no "Call ended" prompt after a 12 s SIM call: $kv');
      speeds['hangup_to_prompt_posted_ms'] = _n(kv, 'posted_ms');
      speeds['hangup_to_prompt_seen_ms'] = _n(kv, 'seen_ms');
      if (_n(kv, 'tap_tapped') != 1) throw TestFailure('could not tap the prompt: $kv');
      final sheet = find.byKey(const ValueKey('cmn_callnote_sheet'));
      await f.waitFor(sheet, seconds: 20, what: 'after-call note sheet from the prompt');
      final seen = _nowMs();
      speeds['tap_to_sheet_ms_max'] = seen - _n(kv, 'tap_tap_dev_ms_before');
      speeds['tap_to_sheet_ms_min'] = seen - _n(kv, 'tap_tap_dev_ms_after');
      expect(find.text(f.t.clnNeverRecordedShort), findsOneWidget);
      expect(find.text(f.t.clnCallFrom(f.t.clnSrcSim)), findsOneWidget);
      await f.shot('callnote_sheet');
    });

    final mark = f.httpMark;
    await f.step('words -> drafts -> type a name (not in My Circle) -> Confirm -> server due row', () async {
      await f.tester.enterText(find.byKey(const ValueKey('cmn_callnote_text')),
          '$_loanPerson will pay 300 taka tomorrow');
      await f.pumpFor(const Duration(milliseconds: 500));
      await f.tap(find.byKey(const ValueKey('cmn_callnote_go')), settleSeconds: 1);
      await f.waitFor(find.byKey(const ValueKey('cmn_draft_0')), seconds: 30, what: 'drafts');
      await f.shot('drafts');
      final typeName = _keyPrefix('cmn_draft_person_type_');
      if (typeName.evaluate().isEmpty) throw TestFailure('no due draft for "will pay 300 taka"');
      final k = (f.tester.widget(typeName.first).key as ValueKey<String>).value;
      final i = k.substring('cmn_draft_person_type_'.length);
      await f.scrollTo(typeName.first);
      await f.tap(typeName.first, settleSeconds: 1);
      await f.waitFor(find.byKey(const ValueKey('cmn_name_field')), what: 'name dialog');
      await f.tester.enterText(find.byKey(const ValueKey('cmn_name_field')), _loanPerson);
      await f.tap(find.byKey(const ValueKey('cmn_name_ok')), settleSeconds: 1);
      final ok = find.byKey(ValueKey('cmn_draft_ok_$i'));
      await f.scrollTo(ok);
      final t0 = _nowMs();
      await f.tap(ok, settleSeconds: 0.5);
      Map<String, dynamic>? loan;
      await f.eventually('the due row on the server', () async {
        final l = await api.listItems('loans');
        loan = l.where((x) => '${x['person']}' == _loanPerson).firstOrNull;
        return loan != null;
      }, seconds: 30);
      speeds['confirm_to_server_row_ms'] = _nowMs() - t0;
      if (double.tryParse('${loan!['amount']}') != 300 || loan!['kind'] != 'given') {
        throw TestFailure('wrong due row: $loan');
      }
    });

    await f.step('a reminder draft (if offered) -> Confirm -> server; Done closes the sheet', () async {
      final time = _keyPrefix('cmn_draft_time_');
      if (time.evaluate().isNotEmpty) {
        final k = (f.tester.widget(time.first).key as ValueKey<String>).value;
        final i = k.substring('cmn_draft_time_'.length);
        final ok = find.byKey(ValueKey('cmn_draft_ok_$i'));
        await f.scrollTo(ok);
        await f.tap(ok, settleSeconds: 2);
        await f.eventually('the reminder on the server', () async {
          final l = await api.listItems('reminders');
          return l.any((x) => '${x['title']}'.contains(_loanPerson));
        }, seconds: 30);
      } else {
        f.note('no reminder draft offered');
      }
      // skip whatever is left, then Done
      for (final s in _keyPrefix('cmn_draft_skip_').evaluate().toList()) {
        await f.tap(find.byKey(s.widget.key!), settleSeconds: 0.5);
      }
      final done = find.byKey(const ValueKey('cmn_callnote_done'));
      await f.scrollTo(done);
      await f.shot('confirmed');
      await f.tap(done, settleSeconds: 2);
      if (find.byKey(const ValueKey('cmn_callnote_sheet')).evaluate().isNotEmpty) {
        throw TestFailure('the sheet did not close');
      }
      f.expectNoServerErrors(since: mark);
    });
    f.note('SPEED ${speeds.entries.map((e) => '${e.key}=${e.value}').join(' ')}');
  }, timeout: const Duration(minutes: 8));
}

// ------------------------------------------------------------ row 59
void registerKidAudioProofFlows() {
  realityFlow('kau1_child_emergency_audio', 'Family & safety',
      'Child emergency audio on the phone of the CHILD: consent on the real screen -> refused without emergency (visible in the log) -> SOS -> listen push -> visible notice FIRST + ordinary call -> Stop on the notification ends it (server + phone) -> resume path -> both in the log -> safe / off = refused',
      (f) async {
    await f.home();
    final api = await f.h.backend(); // A = this phone = the child
    final apiE = await f.net(() => f.h.backendAs(_parentPhone, 'reality-harness-e'));
    final year = DateTime.now().year - 10;
    final speeds = <String, int>{};
    late int cid;
    late int aId;

    // E's phone is "open" like a parent waiting for news: its in-app call
    // poll keeps it reachable, so the child's call RINGS at E (an
    // unreachable parent ends the call at once as "offline" — run 51240761422).
    Future<void> eOnline() async {
      try {
        await f.net(() => apiE.getJson('/circle/calls/incoming'));
      } catch (_) {}
    }

    Future<Map<String, dynamic>> listen() async {
      await eOnline();
      return f.net(() => apiE.postJsonRaw('/kid-audio/listen', {'consent_id': cid, 'channel': 'phone'}));
    }

    // raw: for use INSIDE f.eventually (already in runAsync — no f.net there)
    Future<Map<String, dynamic>> eRowRaw(int sid) async {
      try {
        await apiE.getJson('/circle/calls/incoming');
      } catch (_) {}
      final l = await apiE.getJson('/kid-audio/log');
      final rows = ((l['sessions'] as List?) ?? const []).cast<Map>();
      return Map<String, dynamic>.from(rows.firstWhere((x) => x['id'] == sid, orElse: () => const {}));
    }

    Future<Map<String, dynamic>> eRow(int sid) => f.net(() => eRowRaw(sid));

    int serverMs(Map<String, dynamic> row, String a, String b) {
      final x = DateTime.tryParse('${row[a] ?? ''}');
      final y = DateTime.tryParse('${row[b] ?? ''}');
      return x == null || y == null ? -1 : y.difference(x).inMilliseconds;
    }

    try {
      await f.step('the parent (E) asks for consent with the birth year', () async {
        final cfg = await f.net(() => apiE.getJson('/kid-audio/config'));
        final kids = ((cfg['children'] as List?) ?? const []).cast<Map>();
        if (cfg['enabled'] != true || kids.isEmpty) throw TestFailure('E sees no child: $cfg');
        aId = (kids.first['id'] as num).toInt();
        final r = await f.net(() => apiE.postJsonRaw('/kid-audio/consent', {'child_id': aId, 'birth_year': year}));
        if (r['ok'] != true) throw TestFailure('consent request failed: $r');
        cid = ((r['consent'] as Map)['id'] as num).toInt();
      });

      await f.step('the child confirms the year and agrees on the real screen', () async {
        await f.openRoute('kid_audio', settleSeconds: 4);
        final card = find.byKey(ValueKey('kau-child-$cid'));
        await f.scrollTo(card);
        await f.waitFor(card, what: 'the parent\'s request card');
        final dd = find.byKey(ValueKey('kau-confirm-year-$cid'));
        await f.scrollTo(dd);
        await f.tap(dd, settleSeconds: 1.5);
        await f.tap(_textAscii('$year').last, settleSeconds: 1.5);
        await f.shot('child_consent');
        final agree = find.byKey(ValueKey('kau-agree-$cid'));
        await f.scrollTo(agree);
        await f.tap(agree, settleSeconds: 3);
        f.expectHttp('POST', '/kid-audio/consent/$cid/agree');
        await f.eventually('consent active on the server', () async {
          final c = await apiE.getJson('/kid-audio/config');
          return ((c['consents'] as List?) ?? const []).cast<Map>()
              .any((x) => x['id'] == cid && x['active'] == true);
        });
      });

      await f.step('no emergency -> E is refused, and the child SEES the refused try', () async {
        final r = await listen();
        if (r['ok'] == true || r['reason'] != 'no_emergency') throw TestFailure('listen without emergency: $r');
        final sid0 = ((r['session'] as Map)['id'] as num).toInt();
        await f.openRoute('kid_audio', settleSeconds: 4);
        final row = find.byKey(ValueKey('kau-log-$sid0'));
        await f.scrollTo(row);
        await f.waitFor(row, what: 'the refused try in the child\'s log');
        expect(find.descendant(of: row, matching: find.textContaining(f.t.kauRNoEmergency)), findsOneWidget);
        await f.shot('refused_in_log');
      });

      await f.step('the child holds SOS on the phone -> E is alerted', () async {
        await f.openRoute('emergency');
        await holdSos(f);
        await f.waitFor(find.byKey(const ValueKey('sosat-ladder')), seconds: 30, what: 'SOS sent');
        await releaseSosFinger(f);
        await f.eventually('E received the active SOS', () async {
          final b = await apiE.getJson('/family/alerts');
          return ((b['received'] as List?) ?? const []).cast<Map>()
              .any((x) => x['kind'] == 'sos' && x['active'] == true);
        }, seconds: 30);
      });

      late int sid1;
      await f.step('E listens -> the listen push reaches the phone -> notice FIRST, then an ordinary call', () async {
        await f.backToHome();
        final since = ((await f.net(() => api.getJson('/ci-e2e/outbox?kind=none')))['now'] as num).toDouble();
        final t0 = _nowMs();
        final r = await listen();
        if (r['ok'] != true) throw TestFailure('listen during SOS refused: $r');
        sid1 = ((r['session'] as Map)['id'] as num).toInt();
        Map? push;
        await f.eventually('the server sent the listen push to the child', () async {
          final o = await api.getJson('/ci-e2e/outbox?kind=push&user=me&since=$since');
          push = ((o['rows'] as List?) ?? const []).cast<Map>().where((x) {
            final d = (x['data'] as Map?) ?? const {};
            return d['route'] == 'kid_audio' && d['event'] == 'listen' && '${d['session_id']}' == '$sid1';
          }).firstOrNull;
          return push != null;
        });
        if (push!['high'] != true) throw TestFailure('the listen push is not high priority: $push');
        // what FCM delivers while Assisto is open -> the SAME foreground handler
        PushService.instance.debugDeliverForeground({
          ...((push!['data'] as Map).map((k, v) => MapEntry('$k', v))),
          'kind': '${push!['push_kind'] ?? ''}',
          'title': '${push!['title'] ?? ''}',
          'body': '${push!['body'] ?? ''}',
        });
        await f.waitFor(find.byType(CircleCallScreen), seconds: 25, what: 'the ordinary call screen');
        speeds['push_to_call_screen_ms'] = _nowMs() - t0;
        final kv = await _host(f, 'kau_notice');
        if (_n(kv, 'found') != 1) throw TestFailure('the call is up but the notice is NOT listed: $kv');
        if (!RegExp('${RegExp.escape(f.t.kauStop)}|Stop').hasMatch(kv['actions'] ?? '')) {
          throw TestFailure('the notice has no Stop: $kv');
        }
        final row = await eRow(sid1);
        if (row['status'] != 'live' || row['notice_shown'] != true) {
          throw TestFailure('session not live with the notice: $row');
        }
        speeds['s1_request_to_live_server_ms'] = serverMs(row, 'requested_at', 'started_at');
        await f.shot('call_screen_with_notice');
      });

      await f.step('Stop on the notification (real tap) -> ended on the server and on the phone', () async {
        final t0 = _nowMs();
        final kv = await _host(f, 'kau_tap_stop');
        if (_n(kv, 'tapped') != 1) throw TestFailure('could not tap Stop: $kv');
        Map<String, dynamic> row = const {};
        await f.eventually('the session ended on the server', () async {
          row = await eRowRaw(sid1);
          return row['status'] == 'ended';
        }, seconds: 30);
        speeds['stop_to_server_end_ms'] = _nowMs() - t0;
        f.note('s1 ended: reason=${row['reason']} by=${row['ended_by']} seconds=${row['seconds']}');
        await f.eventually('the call screen closed', () async => find.byType(CircleCallScreen).evaluate().isEmpty,
            seconds: 30);
        speeds['stop_to_call_closed_ms'] = _nowMs() - t0;
        final n = await _host(f, 'kau_notice');
        if (_n(n, 'found') != 0) throw TestFailure('the notice is still up after Stop: $n');
      });

      late int sid2;
      await f.step('resume path: E asks again, the child opens Assisto -> notice + call; E stops it', () async {
        await f.backToHome();
        final r = await listen();
        if (r['ok'] != true) throw TestFailure('second listen refused: $r');
        sid2 = ((r['session'] as Map)['id'] as num).toInt();
        final kv = await _host(f, 'app_bgfg');
        await f.waitFor(find.byType(CircleCallScreen), seconds: 30, what: 'the call screen after a resume');
        speeds['resume_to_call_screen_ms'] = _nowMs() - _n(kv, 'front_dev_ms');
        final nk = await _host(f, 'kau_notice');
        if (_n(nk, 'found') != 1) throw TestFailure('resume: call without the notice: $nk');
        final row = await eRow(sid2);
        if (row['status'] != 'live' || row['notice_shown'] != true) throw TestFailure('resume: $row');
        speeds['s2_request_to_live_server_ms'] = serverMs(row, 'requested_at', 'started_at');
        await f.shot('resume_call');
        final t0 = _nowMs();
        final s = await f.net(() => apiE.postJsonRaw('/kid-audio/sessions/$sid2/event', {'event': 'stop'}));
        if (s['ok'] != true) throw TestFailure('E could not stop: $s');
        await f.eventually('the call screen closed after E stopped', () async =>
            find.byType(CircleCallScreen).evaluate().isEmpty, seconds: 40);
        speeds['parent_stop_to_call_closed_ms'] = _nowMs() - t0;
        await f.pumpFor(const Duration(seconds: 2));
        final n = await _host(f, 'kau_notice');
        if (_n(n, 'found') != 0) throw TestFailure('the notice is still up after E stopped: $n');
      });

      await f.step('the child\'s log shows both sessions', () async {
        await f.openRoute('kid_audio', settleSeconds: 4);
        for (final sid in [sid1, sid2]) {
          final row = find.byKey(ValueKey('kau-log-$sid'));
          await f.scrollTo(row);
          await f.waitFor(row, what: 'session $sid in the child\'s log');
        }
        await f.shot('child_log');
      });

      await f.step('"I\'m safe" -> no emergency -> refused', () async {
        await f.net(() => api.postJson('/family/sos/resolve'));
        final r = await listen();
        if (r['ok'] == true || r['reason'] != 'no_emergency') throw TestFailure('after I\'m safe: $r');
      });

      await f.step('the child turns it off on the phone -> refused (no consent)', () async {
        await f.openRoute('kid_audio', settleSeconds: 4);
        final off = find.byKey(ValueKey('kau-child-off-$cid'));
        await f.scrollTo(off);
        await f.tap(off, settleSeconds: 3);
        f.expectHttp('POST', '/kid-audio/consent/$cid/revoke');
        final r = await listen();
        if (r['ok'] == true || r['reason'] != 'no_consent') throw TestFailure('after turning off: $r');
      });
    } finally {
      try {
        await f.net(() => api.postJson('/family/sos/resolve'));
      } catch (_) {}
      f.note('SPEED ${speeds.entries.map((e) => '${e.key}=${e.value}').join(' ')}');
    }
  }, timeout: const Duration(minutes: 10));
}
