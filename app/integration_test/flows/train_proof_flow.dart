// train-e2e — the Train Tracker V2 END TO END on the emulator (board row 41,
// the owner's flagship). Runs ONLY in .github/workflows/train-e2e.yml
// (REALITY_ONLY=start,trainproof) against the throw-away Django
// (settings_e2eproof + a real Redis) AFTER the API proof
// (tools/e2e/train_e2e_driver.py: latency, payload, trust numbers).
//
// The real app UI, the real server, Rangpur Express 771 on its real OSM line.
// backend/ci_e2e/train_sim.py moves the TRAIN modules' clock so 771 runs
// "now" whatever the hour, and generates rider points; every point, check-in
// and text still goes through the real /train endpoints from this phone.
//
//   tp1  771 / 772 in the list (number, English name, Bangla digits), times
//   tp2  3 riders (mock=false) -> "Live", "3 passengers sharing live", speed,
//        "3 riders live", the next station + ETA; the timeline between the
//        right stations; an off-the-line rider and a mock rider rejected
//        (trust drops) and still "3"
//   tp3  riders stop -> "N min ago" -> "Predicted — not live" (learned
//        delay) -> "Timetable"
//   tp4  a pasted 16318 reply (2 people) -> the train moves to that station
//   tp5  station check-in: 1st "counts when one more agrees", 2nd agrees ->
//        accepted, a phone 55 km away -> not counted
//   tp6  no network (real airplane mode) -> the list from the phone's pack ->
//        the train page labelled "Offline: mobile tower + timetable" /
//        "Offline: timetable estimate"; a station report made offline is
//        kept on the phone ("waiting to send"); network back -> the page
//        returns to the server BY ITSELF (no tap) and the saved report
//        reaches the server (a 2nd person agreeing -> accepted)
//   tp8  mock-21: the "as of / from where" line (GPS / usual delay /
//        timetable) + the bold time AT a searched station
//   tp9  mock-01: rider points only for confirmed reports, the page, redeem
//   tp10 mock-01: a trip plan edited together (two accounts, undo, split)
// Every step: screenshots in English AND Bangla. All riders/texts are
// made-up sample data. The `train_tracker` switch stays OFF (A is a preview
// tester only).
import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:assisto/api.dart';
import 'package:assisto/config.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/screens/train/dest_alarm_screen.dart'; // train-real
import 'package:assisto/screens/life/travel_shared_screen.dart'; // mock-01
import 'package:assisto/screens/train/train_line_view.dart';
import 'package:assisto/screens/train/train_paste_screen.dart';
import 'package:assisto/screens/train/train_tracker_screen.dart';
import 'package:assisto/train/train_offline.dart' show TrainOutbox, trainDhakaToday;
import 'package:assisto/train/dest_alarm_service.dart'; // train-real

import '../support/harness.dart';

const _no = '771';
const _riderPhones = ['01999000101', '01999000102', '01999000103'];
const _riderPassword = 'ci-train-rider-sample'; // made-up CI-only accounts (seed_train_e2e)
final _bn = lookupAppLocalizations(const Locale('bn'));
final _tag = (DateTime.now().millisecondsSinceEpoch % 100000).toString();

String _date = '';
Map<String, dynamic> _g = const {};
final List<String> _tokens = [];
Map<String, dynamic>? _offStation; // tp6: the station reported while offline
String? _offDate; // tp6: the service date of that offline page

// ---------------------------------------------------------------- helpers
ApiClient _api(RFlow f) {
  final c = ApiClient.detached(f.app.api.token ?? '');
  c.lang = 'en';
  return c;
}

Future<Map<String, dynamic>> _sim(RFlow f, Map<String, dynamic> body) =>
    f.net(() => _api(f).postJson('/ci-e2e/train-sim', body));

final Map<int, ApiClient> _riders = {};

/// A made-up rider's own session — signed in as its OWN device id (a
/// sign-in from the app's device id would replace the app's session).
Future<ApiClient> _rider(RFlow f, int i) async {
  final have = _riders[i];
  if (have != null) return have;
  final appDevice = AppConfig.deviceId;
  AppConfig.deviceId = 'train-e2e-rider-$i';
  final String tok;
  try {
    tok = await f.net(() async =>
        (await ApiClient().login(identifier: _riderPhones[i], password: _riderPassword)).token);
  } finally {
    AppConfig.deviceId = appDevice;
  }
  final c = ApiClient.detached(tok);
  c.lang = 'en';
  return _riders[i] = c;
}

Finder _k(String k) => find.byKey(ValueKey(k));

Finder _sees(String s) => find.byWidgetPredicate((w) {
      if (w is Text) return (w.data ?? w.textSpan?.toPlainText() ?? '').contains(s);
      if (w is RichText) return w.text.toPlainText().contains(s);
      return false;
    });

String _bnD(String s) =>
    s.replaceAllMapped(RegExp(r'\d'), (m) => '০১২৩৪৫৬৭৮৯'[int.parse(m[0]!)]);

AppLocalizations _t(RFlow f, bool bn) => bn ? _bn : f.t;

String _d(bool bn, String s) => bn ? _bnD(s) : s;

Map<String, dynamic> _m(Object? v) => Map<String, dynamic>.from((v ?? const {}) as Map);

Future<void> _lang(RFlow f, String code) async {
  // syncServer:false — a synced 'bn' came back at the next flow's boot (run
  // 44210347275: tp2 started in Bangla and missed the English "Today" chip)
  await f.app.setLocale(Locale(code), syncServer: false);
  await f.pumpFor(const Duration(seconds: 2));
}

/// Both languages of the current screen: en shot, bn shot, back to en.
Future<void> _shots(RFlow f, String name, {Future<void> Function(bool bn)? check}) async {
  if (check != null) await check(false);
  await f.shot('${name}_en');
  await _lang(f, 'bn');
  try {
    if (check != null) await check(true);
    await f.shot('${name}_bn');
  } finally {
    await _lang(f, 'en');
  }
}

Finder _chip(String label) => find.descendant(of: _k('tr2_fresh'), matching: find.text(label));

Future<void> _openList(RFlow f) async {
  if (find.byType(TrainTrackerScreen).evaluate().isNotEmpty &&
      find.byType(TrainLiveScreen).evaluate().isEmpty) {
    return;
  }
  try {
    await f.openFromDrawer(f.t.sjlNameTrain);
    await f.waitFor(find.byType(TrainTrackerScreen), seconds: 8, what: 'train list (drawer)');
  } catch (e) {
    f.note('drawer path: $e — pushed the list');
    await f.backToHome();
    await f.pushScreen(const TrainTrackerScreen());
  }
  await f.waitFor(find.byType(TrainTrackerScreen), what: 'train list');
}

Future<void> _search(RFlow f, String q) async {
  final field = find.descendant(of: find.byType(TrainSearchPanel), matching: find.byType(TextField));
  await f.waitFor(field, what: 'train search box');
  await f.tester.enterText(field.first, q);
  await f.pumpFor(const Duration(seconds: 3));
}

/// The 771 row -> the train page for [_date] (the day chip the user taps).
Future<void> _openLive(RFlow f) async {
  final live = find.byType(TrainLiveScreen);
  if (live.evaluate().isNotEmpty) {
    await f.back();
    await f.pumpFor(const Duration(seconds: 1));
  }
  await _openList(f);
  await _search(f, _no);
  // train-real: the list's "Today" is Dhaka's date (the emulator runs on UTC)
  final day = DateTime.parse(_date).difference(DateTime.parse(trainDhakaToday())).inDays;
  final chip = day < 0 ? f.t.trYesterday : (day > 0 ? f.t.trTomorrow : f.t.trToday);
  await f.tap(find.text(chip).first, settleSeconds: 2);
  final row = find.textContaining('$_no · ');
  await f.waitFor(row, seconds: 20, what: 'the 771 row');
  await f.tap(row.first, settleSeconds: 3);
  if (!await f.appears(live, seconds: 10)) {
    f.note('row tap did not open the train page (ad gate?) — pushed it');
    await f.pushScreen(TrainLiveScreen(no: _no, date: _date));
  }
  await f.waitFor(_k('tr2_fresh'), seconds: 30, what: 'the freshness chip');
}

Future<void> _waitChip(RFlow f, String label, {double seconds = 40}) async {
  if (await f.appears(_chip(label), seconds: 8)) return;
  await _openLive(f); // a fresh load instead of waiting for the 30 s poll
  await f.waitFor(_chip(label), seconds: seconds, what: 'chip "$label"');
}

Future<bool> _reachable() async {
  final u = Uri.parse(AppConfig.apiBase);
  try {
    final s = await Socket.connect(u.host, u.hasPort ? u.port : (u.scheme == 'https' ? 443 : 80),
        timeout: const Duration(seconds: 2));
    s.destroy();
    return true;
  } catch (_) {
    return false;
  }
}

/// Move the emulator's GPS (host: adb emu geo fix) and wait for the ack.
Future<void> _geo(RFlow f, double lat, double lng) async {
  final file = 'geo_tp_${_tag}_${DateTime.now().millisecondsSinceEpoch % 100000}';
  final d = await f.tester.runAsync(() => f.h.outDir());
  final ack = File('${d!.path}/acks/$file');
  // ignore: avoid_print
  print('REALITY_GEO ${lat.toStringAsFixed(6)} ${lng.toStringAsFixed(6)} $file');
  final end = DateTime.now().add(const Duration(seconds: 30));
  while (DateTime.now().isBefore(end)) {
    await f.tester.pump(const Duration(milliseconds: 250));
    if (await f.tester.runAsync(() => ack.exists()) == true) break;
  }
  await f.pumpFor(const Duration(seconds: 2));
}

/// Ask the CI host to switch airplane mode (adb, tools/reality/run_flows.sh).
Future<void> _airplane(RFlow f, bool on) async {
  final file = 'net_${on ? 'off' : 'on'}_tp_$_tag';
  final d = await f.tester.runAsync(() => f.h.outDir());
  final ack = File('${d!.path}/acks/$file');
  // ignore: avoid_print
  print('REALITY_NET ${on ? 'off' : 'on'} $file');
  final end = DateTime.now().add(const Duration(seconds: 40));
  while (DateTime.now().isBefore(end)) {
    await f.tester.pump(const Duration(milliseconds: 250));
    if (await f.tester.runAsync(() => ack.exists()) == true) break;
  }
  await f.eventually(on ? 'backend unreachable (airplane on)' : 'backend reachable again',
      () async => (await _reachable()) != on,
      seconds: on ? 30 : 90);
}


// ---------------------------------------------------------------- train-real
/// Screen OFF, GPS onto the stop, wait for the alarm to wake the phone; the
/// host's record (power, top activity, full-screen notification, alarm
/// audio, a screenshot) comes back as the ack. See tools/reality/run_flows.sh.
Future<Map<String, String>> _alarmScreenOff(RFlow f, double lat, double lng) async {
  final file = 'tp7_alarm_screen_off_$_tag';
  final d = await f.tester.runAsync(() => f.h.outDir());
  final ack = File('${d!.path}/acks/$file');
  // ignore: avoid_print
  print('REALITY_ALARMOFF ${lat.toStringAsFixed(6)} ${lng.toStringAsFixed(6)} $file');
  final end = DateTime.now().add(const Duration(seconds: 260));
  while (DateTime.now().isBefore(end)) {
    await f.tester.pump(const Duration(milliseconds: 500));
    if (await f.tester.runAsync(() => ack.exists()) == true) break;
  }
  final String txt =
      await f.tester.runAsync<String>(() async => await ack.exists() ? await ack.readAsString() : '') ?? '';
  final out = <String, String>{};
  for (final line in txt.split('\n')) {
    final i = line.indexOf('=');
    if (i > 0) out[line.substring(0, i).trim()] = line.substring(i + 1).trim();
  }
  (f.r.steps.isNotEmpty ? f.r.steps.last : null)?.shots.add('$file.png');
  return out;
}

// ---------------------------------------------------------------- flows
void registerTrainProofFlows() {
  realityFlow('tp1_data_771_772', 'Train Tracker', 'Rangpur Express 771/772 in the list: number, English name, Bangla digits, official times (bn + en)',
      (f) async {
    await _lang(f, 'en');
    await f.step('the list from the drawer, search 771', () async {
      await _openList(f);
      await _search(f, _no);
      await f.waitFor(find.text('$_no · Rangpur Express'), seconds: 20, what: '771 · Rangpur Express');
      await f.waitFor(_sees(f.t.trDepArr('09:10', '19:00')), what: '771 times 09:10 -> 19:00');
      await f.shot('search_771_en');
    });
    await f.step('search by the English name: both directions', () async {
      await _search(f, 'Rangpur Express');
      await f.waitFor(find.text('772 · Rangpur Express'), seconds: 20, what: '772 row');
      await f.waitFor(_sees(f.t.trDepArr('20:00', '06:00')), what: '772 times 20:00 -> 06:00');
      await f.shot('search_name_en');
    });
    await f.step('Bangla: search ৭৭১', () async {
      await _lang(f, 'bn');
      try {
        await _search(f, '৭৭১');
        await f.waitFor(find.text('৭৭১ · রংপুর এক্সপ্রেস'), seconds: 20, what: '৭৭১ · রংপুর এক্সপ্রেস');
        await f.shot('search_771_bn');
      } finally {
        await _lang(f, 'en');
      }
    });
  }, timeout: const Duration(minutes: 5));

  realityFlow('tp2_live_three_riders', 'Train Tracker', '3 riders on the real line -> Live, 3 sharing, speed, next station ETA, timeline between the right stations; off-line + mock riders rejected, trust drops (bn + en)',
      (f) async {
    await _lang(f, 'en');
    await f.step('fake clock: 771 between Natore and Santahar now', () async {
      final c = await _sim(f, {
        'op': 'clock',
        'no': _no,
        'minutes_after_dep': 300,
        'device_today': trainDhakaToday(),
      });
      _date = '${c['date']}';
      f.note('service date $_date, train clock ${c['now']}');
    });
    await f.step('3 riders ping through /train/ping (mock=false)', () async {
      _g = await _sim(f, {'op': 'riders', 'no': _no, 'date': _date, 'minutes': 6, 'delay_min': 10});
      final riders = (_g['riders'] as List).cast<List>();
      _tokens.clear();
      for (var k = 0; k < riders.length; k++) {
        final api = await _rider(f, k);
        final tr = await f.net(() => api.postJson('/train/$_no/trip', {'date': _date}));
        _tokens.add('${tr['token']}');
        final r = await f.net(() => api.postJson('/train/ping', {'token': _tokens[k], 'points': riders[k]}));
        expect((r['accepted'] as num).toInt(), greaterThanOrEqualTo(riders[k].length - 1),
            reason: 'rider $k: $r');
      }
    });
    final e = _m(_g['expect']);
    await f.step('the timeline: between the right stations (server line)', () async {
      final v = await f.net(() => _api(f).getJson('/train/$_no/live?date=$_date'));
      final line = _m(v['line']);
      final st = (line['stations'] as List).cast<Map>();
      final here = '${st[(line['now_index'] as num).toInt()]['id']}';
      final next = '${st[(line['next_index'] as num).toInt()]['id']}';
      expect(here, _m(e['prev'])['id'], reason: 'last station passed');
      expect(next, _m(e['next'])['id'], reason: 'next station');
      expect(v['sharers'], 3);
    });
    await f.step('the train page: Live, 3 sharing, speed, next station + ETA', () async {
      await _openLive(f);
      await _shots(f, 'live', check: (bn) async {
        final t = _t(f, bn);
        await f.waitFor(_chip(t.tr2FreshLive), seconds: 30, what: 'chip Live');
        await f.waitFor(find.text(_d(bn, t.sjtSharingMany('3'))), what: '3 passengers sharing live');
        await f.scrollTo(_k('tr2_next'));
        await f.waitFor(_k('tr2_next'), what: 'next station badge');
        await f.waitFor(_sees(_d(bn, t.tr2RidersLive('3'))), what: '3 riders live on the train');
        final unit = t.tr2Speed('#').split('#').last.trim(); // "km/h" | Bangla unit
        await f.waitFor(
            find.descendant(of: _k('tr2_train_facts'), matching: _sees(unit)), what: 'speed ($unit)');
        final next = _m(e['next']);
        await f.waitFor(_sees('${bn ? next['bn'] : next['en']}'), what: 'the next station by name');
        // its ETA in DHAKA time (run 44210347275 showed the phone's UTC: 08:02 for 14:02)
        final v = await f.net(() => _api(f).getJson('/train/$_no/live?date=$_date'));
        final line = _m(v['line']);
        final st = (line['stations'] as List).cast<Map>()[(line['next_index'] as num).toInt()];
        await f.waitFor(_sees(_d(bn, '≈ ${trainHm('${st['eta']}')}')), what: 'next ETA in Dhaka time');
      });
    });
    await f.step('outliers: off the line + mock location rejected, trust drops, still 3', () async {
      final o = _m(_g['outlier']);
      final api = _api(f);
      for (final kind in ['off_line', 'mock']) {
        final tr = await f.net(() => api.postJson('/train/$_no/trip', {'date': _date}));
        final r = await f.net(() => api.postJson('/train/ping', {'token': tr['token'], 'points': o[kind]}));
        expect(r['accepted'], 0, reason: '$kind: $r');
        expect(_m(r['reasons'])[kind], isNotNull, reason: '$kind: $r');
      }
      final st = await _sim(f, {'op': 'state', 'no': _no, 'date': _date});
      final trust = [for (final t in st['trips'] as List) (t['trust'] as num).toDouble()];
      expect(trust.length, 5);
      expect(trust[3], lessThan(0.6), reason: 'off-line rider trust $trust');
      expect(trust[4], lessThan(trust[3]), reason: 'mock rider trust $trust');
      expect(st['in_redis'], isTrue);
      f.note('trust after outliers: $trust');
      await _openLive(f);
      await f.waitFor(find.text(f.t.sjtSharingMany('3')), what: 'still 3 passengers');
      await f.shot('outliers_still_3_en');
    });
  }, timeout: const Duration(minutes: 8));

  realityFlow('tp3_freshness_ladder', 'Train Tracker', 'Riders stop -> "N min ago" -> "Predicted — not live" (learned delay) -> "Timetable" (bn + en)',
      (f) async {
    await _lang(f, 'en');
    if (_date.isEmpty) f.skip('tp2 did not set the train clock');
    await f.step('riders stop, 4 minutes pass -> "N min ago"', () async {
      for (var k = 0; k < _tokens.length; k++) {
        final api = await _rider(f, k);
        await f.net(() => api.postJson('/train/trip/stop', {'token': _tokens[k]}));
      }
      await _sim(f, {'op': 'advance', 'no': _no, 'date': _date, 'minutes': 4});
      await _openLive(f);
      await _shots(f, 'stale', check: (bn) async {
        final t = _t(f, bn);
        final any = find.descendant(
            of: _k('tr2_fresh'),
            matching: find.byWidgetPredicate((w) =>
                w is Text &&
                [for (var n = 1; n <= 30; n++) '$n'].any((n) => (w.data ?? '') == _d(bn, t.tr2FreshAgo(n)))));
        await f.waitFor(any, seconds: 30, what: '"N min ago"');
      });
    });
    await f.step('16 minutes: the live state expired -> learned delay "Predicted"', () async {
      await _sim(f, {'op': 'learn', 'no': _no, 'date': _date, 'weeks': 4, 'delay_min': 16});
      final a = await _sim(f, {'op': 'advance', 'no': _no, 'date': _date, 'minutes': 12});
      expect(a['mode'], 'predicted', reason: '$a');
      await _waitChip(f, f.t.tr2FreshPredicted);
      await _shots(f, 'predicted', check: (bn) async {
        await f.waitFor(_chip(_t(f, bn).tr2FreshPredicted), what: 'chip Predicted');
      });
    });
    await f.step('nothing learned -> "Timetable", estimated', () async {
      await _sim(f, {'op': 'forget', 'no': _no});
      await _waitChip(f, f.t.tr2FreshTimetable);
      await _shots(f, 'timetable', check: (bn) async {
        await f.waitFor(_chip(_t(f, bn).tr2FreshTimetable), what: 'chip Timetable');
        await f.waitFor(find.text(_t(f, bn).sjtEstimated), what: 'estimated from the timetable');
      });
    });
  }, timeout: const Duration(minutes: 7));

  realityFlow('tp4_paste_16318', 'Train Tracker', 'A pasted 16318 reply (2 people agree) moves the train to that station (bn + en)',
      (f) async {
    await _lang(f, 'en');
    if (_date.isEmpty) f.skip('tp2 did not set the train clock');
    late Map<String, dynamic> x;
    await f.step('someone else already shared the same reply', () async {
      x = await _sim(f, {'op': 'text16318', 'no': _no, 'date': _date, 'delay_min': 12});
      final b = await _rider(f, 2);
      final r = await f.net(() => b.postJson('/train/text', {'text': x['text'], 'source': 'paste'}));
      expect(r['status'], 'pending', reason: '$r');
    });
    await f.step('paste it in the app: preview, send -> "updated for everyone"', () async {
      await _openLive(f);
      await f.scrollTo(_k('tr2_paste_open'));
      await f.tap(_k('tr2_paste_open'), settleSeconds: 2);
      await f.waitFor(find.byType(TrainPasteScreen), what: 'paste screen');
      await f.tester.enterText(find.descendant(of: _k('tr2_paste_box'), matching: find.byType(EditableText)).first,
          '${x['text']}');
      await f.pumpFor(const Duration(seconds: 2));
      await f.waitFor(_k('tr2_paste_preview'), what: 'what the app understood');
      await f.waitFor(_sees('${_m(x['station'])['en']}'), what: 'the station in the preview');
      await f.shot('paste_preview_en');
      await _lang(f, 'bn');
      try {
        await f.shot('paste_preview_bn');
        await f.tap(_k('tr2_paste_send'), settleSeconds: 3);
        // the key sits ON the result Text (matchRoot), run 44223303054
        await f.waitFor(
            find.descendant(
                of: _k('tr2_paste_result'), matching: find.text(_bn.tr2TextApplied), matchRoot: true),
            seconds: 20,
            what: 'applied (bn)');
        await f.shot('paste_applied_bn');
      } finally {
        await _lang(f, 'en');
      }
    });
    await f.step('the train page follows the report', () async {
      final n = await f.net(() => _api(f).getJson('/train/$_no/now?date=$_date'));
      expect(n['mode'], 'reported', reason: '$n');
      expect((n['ch'] as num).toDouble(), greaterThanOrEqualTo((_m(x['station'])['ch'] as num) - 200));
      await _openLive(f);
      await _shots(f, 'reported');
    });
  }, timeout: const Duration(minutes: 6));

  realityFlow('tp5_station_checkin', 'Train Tracker', 'Station check-in: 1 report waits, 2 agreeing are accepted, a phone 55 km away is not counted (bn + en)',
      (f) async {
    await _lang(f, 'en');
    if (_date.isEmpty) f.skip('tp2 did not set the train clock');
    late Map<String, dynamic> next;
    await f.step('tap the next station on the timeline -> sheet (bn + en)', () async {
      final v = await f.net(() => _api(f).getJson('/train/$_no/live?date=$_date'));
      final line = _m(v['line']);
      next = _m((line['stations'] as List)[(line['next_index'] as num).toInt()]);
      await _openLive(f);
      final name = find.descendant(of: find.byType(TrainLineView), matching: find.text('${next['en']}'));
      await f.scrollTo(name);
      await f.tap(name.first, settleSeconds: 2);
      await f.waitFor(_k('tr2_station_sheet'), what: 'station sheet');
      await f.shot('checkin_sheet_en');
    });
    await f.step('"reached here" -> waits for one more person', () async {
      // the phone ~5 km from the station: not "near" (500 m), not "far" (40 km)
      // — a fix (if the app may read one) and no fix both mean "wait for one more"
      await _geo(f, (next['lat'] as num).toDouble() + 0.045, (next['lng'] as num).toDouble());
      await f.tap(_k('tr2_ci_reached'), settleSeconds: 0.5);
      await f.waitFor(find.text(f.t.tr2CheckinPending), seconds: 15, what: 'pending snackbar');
      final mine = await f.net(() => _api(f).getJson('/train/$_no/now?date=$_date'));
      expect(_m(mine['checkins'])['${next['id']}'], isNull, reason: 'one report alone never counts');
      await f.shot('checkin_pending_en');
    });
    await f.step('a second person agrees -> accepted; 55 km away -> not counted', () async {
      final r1 = await _rider(f, 0);
      final a = await f.net(() => r1.postJson('/train/$_no/checkin',
          {'date': _date, 'station_id': next['id'], 'kind': 'reached'}));
      expect(a['status'], 'accepted', reason: '$a');
      final r2 = await _rider(f, 1);
      final lat = (next['lat'] as num).toDouble() + 0.5, lng = (next['lng'] as num).toDouble();
      final far = await f.net(() => r2.postJson('/train/$_no/checkin',
          {'date': _date, 'station_id': next['id'], 'kind': 'reached', 'lat': lat, 'lng': lng, 'acc': 15}));
      expect(far['status'], 'rejected', reason: '$far');
      expect(far['reason'], 'far_from_station');
      final n = await f.net(() => _api(f).getJson('/train/$_no/now?date=$_date'));
      expect(_m(n['checkins'])['${next['id']}'], 2, reason: '$n');
    });
    await f.step('the station sheet in Bangla', () async {
      await _openLive(f);
      await _lang(f, 'bn');
      try {
        final name =
            find.descendant(of: find.byType(TrainLineView), matching: find.text('${next['bn']}'));
        await f.scrollTo(name);
        await f.tap(name.first, settleSeconds: 2);
        await f.waitFor(_k('tr2_station_sheet'), what: 'station sheet (bn)');
        await f.waitFor(find.text(_bn.tr2CheckinReached), what: 'Bangla "reached here"');
        await f.shot('checkin_sheet_bn');
        await f.tester.tapAt(const Offset(20, 60));
        await f.pumpFor(const Duration(seconds: 1));
      } finally {
        await _lang(f, 'en');
      }
    });
  }, timeout: const Duration(minutes: 6));

  realityFlow('tp6_offline_pack', 'Train Tracker', 'No network (real airplane mode): the list from the phone pack (station search by the old name Bogra -> time at Bogura) -> the train page labelled tower / timetable estimate, official Dhaka times on a UTC phone (bn + en)',
      (f) async {
    await _lang(f, 'en');
    if (_date.isEmpty) f.skip('tp2 did not set the train clock');
    await f.step('download every timetable to the phone', () async {
      if (find.byType(TrainLiveScreen).evaluate().isNotEmpty) await f.back();
      await _openList(f);
      await _search(f, _no);
      await f.scrollTo(_k('tr2_offline_card'));
      if (_k('tr2_offline_ready').evaluate().isEmpty) {
        await f.tap(_k('tr2_offline_get'), settleSeconds: 3);
      }
      await f.waitFor(_k('tr2_offline_ready'), seconds: 40, what: 'offline pack saved');
      await f.shot('offline_ready_en');
    });
    try {
      await f.step('airplane mode: the list still finds 771 (from the pack)', () async {
        await _airplane(f, true);
        await _search(f, '');
        await _search(f, _no);
        await f.waitFor(_k('tr2_list_offline'), seconds: 20, what: 'offline strip on the list');
        await f.waitFor(find.textContaining('$_no · '), what: '771 row offline');
        await _shots(f, 'offline_list');
        // train-real: offline station search = the time AT that station,
        // also by the old English name (the pack's other names)
        await _search(f, 'Bogra');
        // mock-21: the bold "At Bogura: 15:41" line (was the grey "at Bogura · Leaves 15:41")
        await f.scrollToBuilt(find.text(f.t.trAtStationTime('Bogura', '15:41')),
            seconds: 30, what: 'offline "Bogra" -> At Bogura: 15:41');
        await f.shot('offline_station_search_en');
        await _search(f, _no);
        await f.waitFor(find.textContaining('$_no · '), what: '771 row offline');
      });
      await f.step('the train page: offline estimate, labelled', () async {
        final row = find.textContaining('$_no · ');
        await f.tap(row.first, settleSeconds: 3);
        if (!await f.appears(find.byType(TrainLiveScreen), seconds: 10)) {
          await f.pushScreen(TrainLiveScreen(no: _no, date: _date));
        }
        await f.waitFor(_k('tr2_offline_body'), seconds: 40, what: 'offline train page');
        await _shots(f, 'offline_page', check: (bn) async {
          final t = _t(f, bn);
          final label = find.descendant(
              of: _k('tr2_fresh'),
              matching: find.byWidgetPredicate(
                  (w) => w is Text && (w.data == t.tr2FreshOfflineTt || w.data == t.tr2FreshTower)));
          await f.waitFor(label, what: 'offline label (tower / timetable)');
        });
      });
      await f.step('offline timeline: the official Dhaka times on a phone set to ${DateTime.now().timeZoneName}', () async {
        // train-real: the offline estimate used the phone's own zone — on a
        // UTC phone (this emulator) Bogura's 15:36 showed as 21:36
        final lv = f.tester.widget<TrainLineView>(find.byType(TrainLineView).first);
        final st = [for (final x in (lv.line['stations'] as List? ?? const [])) _m(x)];
        final b = st.firstWhere((x) => x['id'] == 'bogura', orElse: () => const <String, dynamic>{});
        if (b.isEmpty) throw TestFailure('Bogura not on the offline timeline');
        f.note('phone zone ${DateTime.now().timeZoneName}; Bogura sched ${b['sched']} -> ${trainHm('${b['sched']}')}');
        expect(trainHm('${b['sched']}'), '15:36', reason: 'official arrival at Bogura');
      });
      await f.step('offline: report "train left" at a station -> kept on the phone', () async {
        final lv = f.tester.widget<TrainLineView>(find.byType(TrainLineView).first);
        final st = [for (final x in (lv.line['stations'] as List? ?? const [])) _m(x)];
        final ni = (lv.line['next_index'] as num?)?.toInt() ?? -1;
        Finder nameOf(Map<String, dynamic> s) =>
            find.descendant(of: find.byType(TrainLineView), matching: find.text('${s['en']}'));
        // the offline estimate runs on the phone's real clock (771 may not be
        // running now): its next station, else the first one on screen
        final pick = (ni >= 0 && ni < st.length && nameOf(st[ni]).evaluate().isNotEmpty)
            ? st[ni]
            : st.firstWhere((s) => nameOf(s).evaluate().isNotEmpty, orElse: () => const <String, dynamic>{});
        if (pick.isEmpty) throw TestFailure('no station on the offline page');
        // the service date THIS page reports for (the list's day chip; it can
        // differ from the CI clock's _date — run 49411622877)
        _offDate = f.tester.widget<TrainLiveScreen>(find.byType(TrainLiveScreen).first).date;
        _offStation = pick;
        // the phone ~5 km from that station (not "near", not "far"): the app
        // attaches its GPS fix; run 49418715049 reported Kamalapur from the
        // tp5 position far away -> rightly "far_from_station"
        if (pick['lat'] is num && pick['lng'] is num) {
          await _geo(f, (pick['lat'] as num).toDouble() + 0.045, (pick['lng'] as num).toDouble());
        }
        await f.scrollTo(nameOf(pick));
        await f.tap(nameOf(pick).first, settleSeconds: 2);
        await f.waitFor(_k('tr2_station_sheet'), what: 'station sheet (offline)');
        await f.tap(_k('tr2_ci_left'), settleSeconds: 0.5);
        await f.waitFor(find.text(f.t.tr2Queued), seconds: 15, what: '"saved, sent later" (offline)');
        await f.waitFor(_k('tr2_outbox'), seconds: 10, what: 'the waiting count on the page');
        if (TrainOutbox.I.value < 1) throw TestFailure('outbox empty after an offline report');
        await _shots(f, 'offline_report_queued');
        f.note('offline report kept: station ${pick['id']} (${pick['en']}), date $_offDate (clock $_date), outbox ${TrainOutbox.I.value}');
      });
    } finally {
      await _airplane(f, false);
    }
    await f.step('network back: the page returns BY ITSELF, the saved report reaches the server', () async {
      final t0 = DateTime.now();
      var back = false;
      while (DateTime.now().difference(t0).inSeconds < 75) {
        await f.tester.pump(const Duration(milliseconds: 500));
        if (_k('tr2_offline_body').evaluate().isEmpty &&
            _k('tr2_fresh').evaluate().isNotEmpty &&
            TrainOutbox.I.value == 0) {
          back = true;
          break;
        }
      }
      final secs = DateTime.now().difference(t0).inSeconds;
      if (!back) {
        throw TestFailure('after ${secs}s: offline page ${_k('tr2_offline_body').evaluate().isNotEmpty}, '
            'outbox ${TrainOutbox.I.value}');
      }
      await _shots(f, 'back_online');
      final s = _offStation;
      if (s == null) throw TestFailure('no offline report was made (previous step failed)');
      // a second person reports the same: accepted ONLY if the phone's saved
      // report (sent on reconnect) is on the server
      final r3 = await _rider(f, 2);
      final a = await f.net(() => r3.postJson('/train/$_no/checkin',
          {'date': _offDate ?? _date, 'station_id': s['id'], 'kind': 'left'}));
      expect(a['status'], 'accepted', reason: 'the offline report never reached the server: $a');
      f.note('network back -> online page + outbox sent in ${secs}s (no tap); 2nd report -> ${a['status']}');
    });
  }, timeout: const Duration(minutes: 9));

  // train-real (owner 6 Dec): the REAL user path end to end — search the
  // station I am at -> pick my train -> where is it now, honestly "as of"
  // + from what -> set the get-off alarm -> fall asleep (screen OFF) -> the
  // alarm wakes the phone near the stop. Bangla digits on every screen.
  realityFlow('tp7_user_path_alarm', 'Train Tracker', 'Real user path: search station (also the old name Bogra) -> time AT that station -> pick train -> live position + delay -> get-off alarm rings with the SCREEN OFF (bn + en, Bangla digits)',
      (f) async {
    await _lang(f, 'en');
    late Map<String, dynamic> next, prev;
    await f.step('train running now with 3 riders (fake clock + real /train/ping)', () async {
      final c = await _sim(f, {
        'op': 'clock',
        'no': _no,
        'minutes_after_dep': 300,
        'device_today': trainDhakaToday(),
      });
      _date = '${c['date']}';
      final g = await _sim(f, {'op': 'riders', 'no': _no, 'date': _date, 'minutes': 6, 'delay_min': 10});
      final riders = (g['riders'] as List).cast<List>();
      for (var k = 0; k < riders.length; k++) {
        final api = await _rider(f, k);
        final tr = await f.net(() => api.postJson('/train/$_no/trip', {'date': _date}));
        final r = await f.net(() => api.postJson('/train/ping', {'token': tr['token'], 'points': riders[k]}));
        expect((r['accepted'] as num).toInt(), greaterThanOrEqualTo(riders[k].length - 1));
      }
    });
    await f.step('search the station I am at: Bogura -> trains with the time THERE', () async {
      await _openList(f);
      await _search(f, 'Bogura');
      // mock-21: the bold "At Bogura: 15:41" line under 771's own "Leaves
      // 09:10 · arrives 19:00" (before: one grey "at Bogura · Leaves 15:41")
      // (771 is several rows down: the list is in clock order at Bogura)
      await f.scrollToBuilt(find.text(f.t.trAtStationTime('Bogura', '15:41')),
          seconds: 30, what: '"At Bogura: 15:41"');
      expect(f.tester.widget<Text>(_k('tr2_times_$_no')).data, f.t.trDepArr('09:10', '19:00'));
      // the old English name finds the same station and time
      await _search(f, 'Bogra');
      await f.scrollToBuilt(find.text(f.t.trAtStationTime('Bogura', '15:41')),
          seconds: 30, what: '"Bogra" -> At Bogura: 15:41');
      await f.shot('station_search_en');
      await _lang(f, 'bn');
      try {
        await _search(f, '\u09ac\u0997\u09c1\u09a1\u09bc\u09be'); // Bogura as a Bangla keyboard types it (\u09a1+\u09bc)
        await f.scrollToBuilt(_k('tr2_at_$_no'), seconds: 30, what: 'Bangla station search');
        await f.waitFor(find.descendant(of: _k('tr2_at_$_no'), matching: _sees('\u09e7\u09eb:\u09ea\u09e7'), matchRoot: true),
            what: 'Bangla digits for 15:41');
        await f.shot('station_search_bn');
      } finally {
        await _lang(f, 'en');
      }
    });
    await f.step('pick the train -> live + delay', () async {
      await _search(f, 'Bogura');
      final day = DateTime.parse(_date).difference(DateTime.parse(trainDhakaToday())).inDays;
      await f.tap(find.text(day < 0 ? f.t.trYesterday : (day > 0 ? f.t.trTomorrow : f.t.trToday)).first,
          settleSeconds: 2);
      await f.scrollToBuilt(_k('tr2_times_$_no'), seconds: 30, what: 'the 771 row');
      await f.tap(_k('tr2_times_$_no'), settleSeconds: 3);
      if (!await f.appears(find.byType(TrainLiveScreen), seconds: 10)) {
        f.note('row tap did not open the train page (ad gate?) — pushed it');
        await f.pushScreen(TrainLiveScreen(no: _no, date: _date));
      }
      final v = await f.net(() => _api(f).getJson('/train/$_no/live?date=$_date'));
      final line = _m(v['line']);
      final st = (line['stations'] as List).cast<Map>();
      next = _m(st[(line['next_index'] as num).toInt()]);
      prev = _m(st[(line['now_index'] as num).toInt()]);
      await _shots(f, 'live_delay', check: (bn) async {
        final t = _t(f, bn);
        await f.waitFor(_chip(t.tr2FreshLive), seconds: 30, what: 'chip Live');
        await f.waitFor(_sees(_d(bn, t.sjtLateChip('${v['delay_min']}'))), what: 'the delay');
      });
    });
    await f.step('get-off alarm for the next station (from the timeline)', () async {
      // the phone at the last station passed: the alarm watches the leg from here
      await _geo(f, (prev['lat'] as num).toDouble(), (prev['lng'] as num).toDouble());
      final name = find.descendant(of: find.byType(TrainLineView), matching: find.text('${next['en']}'));
      await f.scrollTo(name);
      await f.tap(name.first, settleSeconds: 2);
      await f.waitFor(_k('tr2_station_sheet'), what: 'station sheet');
      await f.tap(_k('tr2_ci_alarm'), settleSeconds: 3);
      await f.waitFor(find.byType(DestAlarmScreen), what: 'get-off alarm screen');
      await f.scrollTo(_k('da_start'));
      await f.shot('alarm_setup_en');
      await f.tap(_k('da_start'), settleSeconds: 3);
      if (await f.appears(_k('tr2_alarm_ask'), seconds: 5)) {
        await f.tap(_k('tr2_alarm_no'), settleSeconds: 2); // "help other riders?" — no
      }
      await f.eventually('the alarm is watching',
          () async => DestAlarmController.I.value.phase == DestAlarmPhase.watching, seconds: 20);
      final tgt = DestAlarmController.I.value.plan!.target;
      f.note('alarm for "${tgt.name}"; service=${DestAlarmController.I.value.serviceOn}');
      await f.shot('alarm_watching_en');
    });
    try {
      await f.step('screen OFF, the train reaches the stop -> the alarm wakes the phone', () async {
        final tgt = DestAlarmController.I.value.plan!.target;
        final rec = await _alarmScreenOff(f, tgt.lat, tgt.lng);
        f.note('host: $rec');
        expect(rec['before'], contains('Asleep'), reason: 'the screen was really off: $rec');
        expect(int.tryParse(rec['woke_after_s'] ?? '0') ?? 0, greaterThan(0),
            reason: 'the alarm turned the screen on: $rec');
        expect(int.tryParse(rec['alarm_notif'] ?? '0') ?? 0, greaterThan(0), reason: 'alarm notification: $rec');
        if ((int.tryParse(rec['alarm_audio'] ?? '0') ?? 0) == 0) {
          f.note('no ALARM-stream player seen (emulator runs -noaudio) — sound proven on the real phone');
        }
        await f.eventually('the alarm is ringing',
            () async => DestAlarmController.I.value.phase == DestAlarmPhase.ringing, seconds: 30);
      });
      await f.step('the ringing screen (bn + en, Bangla digits) -> "I am awake" stops it', () async {
        if (find.byType(DestAlarmScreen).evaluate().isEmpty) {
          await f.pushScreen(const DestAlarmScreen());
        }
        await _shots(f, 'alarm_ringing', check: (bn) async {
          await f.waitFor(find.text(_t(f, bn).trImAwake), seconds: 20, what: '"I am awake"');
        });
        await f.tap(find.text(f.t.trImAwake).first, settleSeconds: 2);
        await f.eventually('"I am awake" stops the alarm',
            () async => DestAlarmController.I.value.phase == DestAlarmPhase.off, seconds: 15);
      });
    } finally {
      await f.net(() => DestAlarmController.I.stop());
    }
  }, timeout: const Duration(minutes: 9));

  // ------------------------------------------------------------ mock-01-21
  // Owner mockups 21 (as-of line, station time) and 01 (rider points, a trip
  // plan edited together). Real app, real server; made-up riders and trips.
  realityFlow('tp8_asof_station_time', 'Train Tracker', 'Mockup 21: the grey "as of / from where" line under the chips — 3 riders\' GPS in Dhaka time -> usual delay "Estimate" -> official timetable — and the bold "At Bogura: 15:41" line on a station search (bn + en, Bangla digits)',
      (f) async {
    await _lang(f, 'en');
    final toks = <String>[];
    await f.step('train running now with 3 riders (fake clock + real /train/ping)', () async {
      final c = await _sim(f, {
        'op': 'clock',
        'no': _no,
        'minutes_after_dep': 300,
        'device_today': trainDhakaToday(),
      });
      _date = '${c['date']}';
      final g = await _sim(f, {'op': 'riders', 'no': _no, 'date': _date, 'minutes': 6, 'delay_min': 10});
      final riders = (g['riders'] as List).cast<List>();
      for (var k = 0; k < riders.length; k++) {
        final api = await _rider(f, k);
        final tr = await f.net(() => api.postJson('/train/$_no/trip', {'date': _date}));
        toks.add('${tr['token']}');
        final r = await f.net(() => api.postJson('/train/ping', {'token': toks[k], 'points': riders[k]}));
        expect((r['accepted'] as num).toInt(), greaterThanOrEqualTo(riders[k].length - 1));
      }
    });
    await f.step('the train page: "As of HH:MM · GPS from 3 riders" in Dhaka time', () async {
      await _openLive(f);
      final v = await f.net(() => _api(f).getJson('/train/$_no/live?date=$_date'));
      final a = _m(v['asof']);
      expect(a['kind'], 'gps', reason: '$a');
      expect(a['n'], 3, reason: '$a');
      final hm = trainHm('${a['at']}');
      f.note('newest rider point ${a['at']} -> Dhaka $hm (phone zone ${DateTime.now().timeZoneName})');
      await _shots(f, 'asof_gps', check: (bn) async {
        final t = _t(f, bn);
        await f.waitFor(
            find.descendant(of: _k('mao_line'), matching: find.text(_d(bn, t.maoGps(hm, '3'))), matchRoot: true),
            seconds: 30,
            what: 'as-of line: GPS from 3 riders at $hm');
        // under the freshness chip
        expect(f.tester.getTopLeft(_k('mao_line')).dy, greaterThan(f.tester.getTopLeft(_k('tr2_fresh')).dy));
      });
    });
    await f.step('riders stop, the live state expires -> "Estimate · the usual delay on this day, not live"', () async {
      for (var k = 0; k < toks.length; k++) {
        final api = await _rider(f, k);
        await f.net(() => api.postJson('/train/trip/stop', {'token': toks[k]}));
      }
      await _sim(f, {'op': 'learn', 'no': _no, 'date': _date, 'weeks': 4, 'delay_min': 16});
      final a = await _sim(f, {'op': 'advance', 'no': _no, 'date': _date, 'minutes': 16});
      expect(a['mode'], 'predicted', reason: '$a');
      await _waitChip(f, f.t.tr2FreshPredicted);
      await _shots(f, 'asof_predicted', check: (bn) async {
        await f.waitFor(
            find.descendant(of: _k('mao_line'), matching: find.text(_t(f, bn).maoPredicted), matchRoot: true),
            what: 'as-of line: usual delay, not live');
      });
    });
    await f.step('nothing learned -> "Estimate · the official timetable, not live"', () async {
      await _sim(f, {'op': 'forget', 'no': _no});
      await _waitChip(f, f.t.tr2FreshTimetable);
      await f.waitFor(
          find.descendant(of: _k('mao_line'), matching: find.text(f.t.maoTimetable), matchRoot: true),
          what: 'as-of line: official timetable');
      await f.shot('asof_timetable_en');
    });
    await f.step('station search: grey own times + the bold "At Bogura: 15:41" (bn + en)', () async {
      await f.back();
      await _openList(f);
      await _search(f, 'Bogura');
      await f.scrollToBuilt(find.text(f.t.trAtStationTime('Bogura', '15:41')),
          seconds: 30, what: '"At Bogura: 15:41"');
      expect(f.tester.widget<Text>(_k('tr2_times_$_no')).data, f.t.trDepArr('09:10', '19:00'),
          reason: "771's own times stay grey above the station line");
      final bold = f.tester.widget<Text>(_k('tr2_at_$_no'));
      expect(bold.style?.fontWeight, FontWeight.w700);
      expect(f.tester.getTopLeft(_k('tr2_at_$_no')).dy, greaterThan(f.tester.getTopLeft(_k('tr2_times_$_no')).dy));
      await f.shot('station_time_en');
      await _lang(f, 'bn');
      try {
        await _search(f, 'বগুড়া');
        await f.scrollToBuilt(_k('tr2_at_$_no'), seconds: 30, what: 'Bangla station search');
        await f.waitFor(
            find.descendant(of: _k('tr2_at_$_no'), matching: _sees('১৫:৪১'), matchRoot: true),
            what: 'Bangla "15:41" on the bold line');
        final txt = f.tester.widget<Text>(_k('tr2_at_$_no')).data ?? '';
        expect(RegExp(r'[0-9]').hasMatch(txt), isFalse, reason: txt);
        await f.shot('station_time_bn');
      } finally {
        await _lang(f, 'en');
      }
    });
  }, timeout: const Duration(minutes: 8));

  realityFlow('tp9_rider_points', 'Train Tracker', 'Mockup 01: rider points only for CONFIRMED reports — a check-in another rider agrees with earns +10, a far one is listed "not counted" with 0; the page (balance, this month, how you earned them); redeem 100 -> 10 AI credits once (bn + en)',
      (f) async {
    await _lang(f, 'en');
    if (_date.isEmpty) f.skip('no train clock (tp8 did not run)');
    late Map<String, dynamic> st1, st2;
    await f.step('my check-in + another rider agrees -> +10; 55 km away -> 0 (server)', () async {
      final v = await f.net(() => _api(f).getJson('/train/$_no/live?date=$_date'));
      // stations with a position (passing stations on the line may have none)
      final st = [
        for (final x in (_m(v['line'])['stations'] as List? ?? const []))
          if (_m(x)['lat'] is num && _m(x)['lng'] is num) _m(x)
      ];
      if (st.length < 3) throw TestFailure('fewer than 3 stations with a position: ${st.length}');
      st1 = st[1];
      st2 = st[2];
      f.note('check-in at ${st1['id']}, far report at ${st2['id']}');
      final me = _api(f);
      final a = await f.net(() => me.postJson('/train/$_no/checkin', {
            'date': _date, 'station_id': st1['id'], 'kind': 'left',
            'lat': st1['lat'], 'lng': st1['lng'], 'acc': 10,
          }));
      expect(a['status'], 'accepted', reason: 'at the station: $a');
      expect(a['points'], 0, reason: 'no points until someone else agrees: $a');
      final r1 = await _rider(f, 0);
      final b = await f.net(() => r1.postJson('/train/$_no/checkin',
          {'date': _date, 'station_id': st1['id'], 'kind': 'left'}));
      expect(b['points'], 10, reason: '$b');
      final far = await f.net(() => me.postJson('/train/$_no/checkin', {
            'date': _date, 'station_id': st2['id'], 'kind': 'left',
            'lat': (st2['lat'] as num) + 0.5, 'lng': st2['lng'], 'acc': 10,
          }));
      expect(far['reason'], 'far_from_station', reason: '$far');
      final page = await f.net(() => me.getJson('/train/points/mine'));
      final h = [for (final x in page['history'] as List) _m(x)];
      final ok = h.firstWhere((x) => x['kind'] == 'checkin_match' && x['st_en'] == st1['en'],
          orElse: () => const <String, dynamic>{});
      expect(ok['points'], 10, reason: '$h');
      expect(h.any((x) => x['kind'] == 'checkin_far' && x['points'] == 0), isTrue, reason: '$h');
      expect(page['money'], false);
      f.note('points ${page['points']} (month ${page['month']}), ${h.length} lines');
    });
    await f.step('the page from the train list (bn + en)', () async {
      if (find.byType(TrainLiveScreen).evaluate().isNotEmpty) await f.back();
      await _openList(f);
      await f.scrollTo(_k('mtp_open'));
      await f.tap(_k('mtp_open'), settleSeconds: 2);
      await f.waitFor(_k('mtp_points'), seconds: 20, what: 'my points');
      await _shots(f, 'points', check: (bn) async {
        final t = _t(f, bn);
        await f.waitFor(find.text(t.mtpCheckin), what: '"Station check-in (confirmed)"');
        await f.waitFor(find.text(t.mtpNotCounted), what: '"Check-in not counted"');
        await f.waitFor(_sees('${bn ? st1['bn'] : st1['en']}'), what: 'the station on my line');
        await f.waitFor(find.text(_d(bn, '+10')), what: '+10');
        await f.scrollTo(_k('mtp_trust')); // the last card: below the fold
        await f.waitFor(find.text(t.mtpTrust), what: 'the honesty note');
      });
    });
    await f.step('redeem: 100 sample confirmed points -> 10 AI credits, once', () async {
      final before = await _sim(f, {'op': 'points', 'n': 100, 'ref': 'tp9_$_tag'});
      await f.back();
      await f.tap(_k('mtp_open'), settleSeconds: 2);
      await f.waitFor(_k('mtp_points'), seconds: 20, what: 'my points (reloaded)');
      await f.scrollTo(_k('mtp_redeem'));
      await f.tap(_k('mtp_redeem'), settleSeconds: 2);
      await f.waitFor(find.text(f.t.mtpRedeemDone('10')), seconds: 15, what: '"10 AI credits added"');
      await f.shot('points_redeemed_en');
      final after = await _sim(f, {'op': 'circle', 'phone': _riderPhones[2]});
      expect((after['ai_credits'] as num) - (before['ai_credits'] as num), 10,
          reason: 'credits before ${before['ai_credits']} after ${after['ai_credits']}');
      final page = await f.net(() => _api(f).getJson('/train/points/mine'));
      expect(page['points'], (before['points'] as num) - 100, reason: '$page');
      // a second tap cannot redeem the rest (under 100 now)
      final again = await f.net(() async {
        try {
          return await _api(f).postJson('/train/points/redeem');
        } on ApiException catch (e) {
          return {'status': e.status, 'reason': e.reason};
        }
      });
      expect(again['status'], 400, reason: '$again');
    });
  }, timeout: const Duration(minutes: 6));

  realityFlow('tp10_travel_shared', 'Travel planner', 'Mockup 01: a trip plan edited together — A adds a My Circle person in the app, B changes a time from B\'s phone, A sees "B changed: … 11:00 → 12:00" and taps Undo (back for everyone, B sees who undid it), costs split with integer taka, a stranger gets 404 (bn + en)',
      (f) async {
    await _lang(f, 'en');
    late int id, cid;
    late String riderName;
    String iso(DateTime d) =>
        '${d.year}-${d.month.toString().padLeft(2, '0')}-${d.day.toString().padLeft(2, '0')}';
    final d0 = DateTime.parse(trainDhakaToday()).add(const Duration(days: 2));
    await f.step('A and a made-up rider are in each other\'s My Circle; A starts a plan', () async {
      final c = await _sim(f, {'op': 'circle', 'phone': _riderPhones[0]});
      cid = (c['circle_member_id'] as num).toInt();
      riderName = '${c['peer_name']}';
      final r = await f.net(() => _api(f).postJson('/travel/shared', {
            'title': "Cox's Bazar (sample $_tag)",
            'start': iso(d0),
            'end': iso(d0.add(const Duration(days: 2))),
            'items': [
              {'day': iso(d0), 'time': '07:30', 'title': 'bus from Dhaka', 'kind': 'bus'},
              {'day': iso(d0.add(const Duration(days: 2))), 'time': '11:00', 'title': 'hotel check-out', 'kind': 'hotel'},
            ],
          }));
      id = (r['id'] as num).toInt();
      f.note('plan $id, circle edge $cid ($riderName)');
    });
    await f.step('A adds the person from My Circle in the app', () async {
      await f.pushScreen(SharedTripScreen(tripId: id));
      await f.waitFor(_k('mts_people'), seconds: 20, what: 'the plan');
      await f.tap(_k('mts_add_person'), settleSeconds: 2);
      await f.waitFor(_k('cv-circle-$cid'), seconds: 20, what: 'the rider in the My Circle picker');
      await f.shot('plan_pick_person_en');
      await f.tap(_k('cv-circle-$cid'), settleSeconds: 3);
      await f.waitFor(find.text(f.t.mtsEditing('2')), seconds: 20, what: '"2 people editing together"');
      await f.shot('plan_two_people_en');
    });
    await f.step('B moves the check-out 11:00 -> 12:00 from B\'s phone; A sees who changed what', () async {
      final b = await _rider(f, 0);
      final p = await f.net(() => b.getJson('/travel/shared/$id'));
      final it = _m((p['items'] as List).firstWhere((x) => (x as Map)['title'] == 'hotel check-out'));
      final r = await f.net(() =>
          b.postJson('/travel/shared/$id/items/${it['id']}', {'time': '12:00', 'version': it['version']}));
      expect(r['ok'], true);
      await f.back();
      await f.pushScreen(SharedTripScreen(tripId: id));
      await _shots(f, 'plan_changed', check: (bn) async {
        final t = _t(f, bn);
        final from = bn ? 'সকাল ১১:০০' : '11:00'; // "সকাল ১১:০০"
        final to = bn ? 'দুপুর ১২:০০' : '12:00'; // "দুপুর ১২:০০"
        await f.waitFor(
            find.descendant(
                of: _k('mts_pending_text'),
                matching: find.text(_d(bn, t.mtsChanged(riderName, 'hotel check-out $from → $to'))),
                matchRoot: true),
            seconds: 20,
            what: '"$riderName changed: hotel check-out 11:00 → 12:00"');
      });
    });
    await f.step('A taps Undo -> 11:00 again for everyone; B sees who undid it', () async {
      await f.tap(_k('mts_undo'), settleSeconds: 3);
      await f.eventually('the banner is gone', () async => _k('mts_pending').evaluate().isEmpty, seconds: 15);
      final b = await _rider(f, 0);
      final p = await f.net(() => b.getJson('/travel/shared/$id'));
      final it = _m((p['items'] as List).firstWhere((x) => (x as Map)['title'] == 'hotel check-out'));
      expect(it['time'], '11:00', reason: '$it');
      final pend = _m(p['pending']);
      expect((pend['action'], _m(pend['actor'])['me']), ('undo', false), reason: '$pend');
      await f.shot('plan_undone_en');
    });
    await f.step('costs: B paid 6,000; A adds 3,000 in the app -> total 9,000, each 4,500, B gets 1,500', () async {
      final b = await _rider(f, 0);
      await f.net(() => b.postJson('/travel/shared/$id/costs', {'label': 'hotel', 'amount': '6000'}));
      await f.back();
      await f.pushScreen(SharedTripScreen(tripId: id));
      await f.scrollTo(_k('mts_add_cost'));
      await f.tap(_k('mts_add_cost'), settleSeconds: 2);
      await f.tester.enterText(_k('mts_c_label'), 'bus');
      await f.tester.enterText(_k('mts_c_amount'), '3000');
      await f.pumpFor(const Duration(milliseconds: 500));
      await f.scrollTo(_k('mts_c_save'));
      await f.tap(_k('mts_c_save'), settleSeconds: 3);
      final p = await f.net(() => _api(f).getJson('/travel/shared/$id'));
      final sp = _m(p['split']);
      expect((sp['total'], sp['each'], _m(sp['top'])['gets']), (900000, 450000, 150000), reason: '$sp');
      await f.scrollTo(_k('mts_split'));
      await _shots(f, 'plan_split', check: (bn) async {
        final t = _t(f, bn);
        await f.waitFor(find.text(_d(bn, '৳9,000')), what: 'total');
        await f.waitFor(find.text(_d(bn, '৳4,500')), what: 'each');
        await f.waitFor(find.text(t.mtsGets(riderName)), what: '"$riderName gets"');
      });
    });
    await f.step('privacy: someone outside the plan gets 404', () async {
      final x = await _rider(f, 2);
      final code = await f.net(() async {
        try {
          await x.getJson('/travel/shared/$id');
          return 200;
        } on ApiException catch (e) {
          return e.status ?? 0;
        }
      });
      expect(code, 404);
    });
  }, timeout: const Duration(minutes: 7));
}
