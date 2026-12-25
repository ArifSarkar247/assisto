// vehicle-e2e2 (7 Dec): the second tracker family end to end on the emulator —
// a simulated Concox GT06N (the most common BD "GT06" relay tracker) speaking
// the real BINARY protocol (0x78 0x78 frames, CRC-ITU) over TCP to the
// runner's tracker server (10.0.2.2:5023; reality.yml only=vehicle):
//   login 0x01 -> the server's ACK bytes are checked -> GPS+LBS+ACC 0x22 ->
//   "First location" in the app -> live on the tracker screen -> SOS alarm 0x16
//   (server ACK + alert) -> engine cut while MOVING refused (nothing sent) ->
//   stopped -> the server's 0x80 "RELAY,1#" reaches the device -> 0x15
//   "Cut oil Success!" reply + 0x13 status (relay bit) -> app "confirmed" /
//   relay CUT -> restore "RELAY,0#".
import 'dart:async';
import 'dart:io';
import 'dart:typed_data';

import 'package:assisto/screens/vehicle_tracker_screen.dart';
import 'package:assisto/vehicle/veh_map.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import '../support/harness.dart';

const _host = String.fromEnvironment('REALITY_TRACKER_HOST', defaultValue: '10.0.2.2');
const _port = int.fromEnvironment('REALITY_TRACKER_PORT', defaultValue: 5023);
const _pin = '2468'; // seed_reality._vehicle (CI throw-away DB only)
const _name = 'Office Bike';
const _base = (23.79250, 90.40780); // Gulshan 1 (made-up sample place)

int _crcItu(List<int> data) {
  var crc = 0xFFFF;
  for (final b in data) {
    crc ^= b;
    for (var i = 0; i < 8; i++) {
      crc = (crc & 1) != 0 ? (crc >> 1) ^ 0x8408 : crc >> 1;
    }
  }
  return (~crc) & 0xFFFF;
}

String _hex(List<int> b) => b.map((x) => x.toRadixString(16).padLeft(2, '0')).join();

/// 15-digit IMEI with a valid Luhn check digit.
String _luhnImei(String p14) {
  var sum = 0;
  for (var i = 0; i < 14; i++) {
    var d = int.parse(p14[i]);
    if (i.isOdd) {
      d *= 2;
      if (d > 9) d -= 9;
    }
    sum += d;
  }
  return '$p14${(10 - sum % 10) % 10}';
}

/// A Concox GT06N. Answers 0x80 commands like the firmware (0x15 reply with
/// the server flag echoed, then a 0x13 status with the relay bit).
class _Gt06 {
  _Gt06(this.imei);
  final String imei;
  Socket? _s;
  final List<int> _buf = [];
  int _serial = 1;
  bool relayCut = false;
  bool ign = false;
  final List<int> acks = []; // protocol numbers the server ACKed
  final List<String> loginAckHex = [];
  final List<String> cmds = []; // "RELAY,1#"
  final List<String> cmdHex = [];

  static List<int> build(int proto, List<int> info, int serial) {
    final body = [5 + info.length, proto, ...info, (serial >> 8) & 0xFF, serial & 0xFF];
    final crc = _crcItu(body);
    return [0x78, 0x78, ...body, (crc >> 8) & 0xFF, crc & 0xFF, 0x0D, 0x0A];
  }

  Future<void> connect() async {
    _s = await Socket.connect(_host, _port, timeout: const Duration(seconds: 10));
    _s!.listen((data) {
      _buf.addAll(data);
      while (_buf.length >= 10) {
        final st = _buf.indexOf(0x78);
        if (st < 0 || st + 1 >= _buf.length) break;
        if (st > 0) _buf.removeRange(0, st);
        if (_buf[1] != 0x78) {
          _buf.removeAt(0);
          continue;
        }
        final len = _buf[2];
        if (_buf.length < len + 5) break;
        final fr = _buf.sublist(0, len + 5);
        _buf.removeRange(0, len + 5);
        final proto = fr[3];
        if (proto == 0x80) {
          final info = fr.sublist(4, fr.length - 6);
          final ln = info[0];
          final flag = info.sublist(1, 5);
          final text = String.fromCharCodes(info.sublist(5, 1 + ln));
          cmds.add(text);
          cmdHex.add(_hex(fr));
          final ok = text.startsWith('RELAY,1')
              ? 'Cut oil Success!'
              : (text.startsWith('RELAY,0') ? 'Restore fuel supply: Success!' : 'OK');
          if (text.startsWith('RELAY,1')) relayCut = true;
          if (text.startsWith('RELAY,0')) relayCut = false;
          final c = ok.codeUnits;
          _write(build(0x15, [4 + c.length, ...flag, ...c, 0x00, 0x02], _serial++));
          status();
        } else {
          acks.add(proto);
          if (proto == 0x01) loginAckHex.add(_hex(fr));
        }
      }
    }, onError: (_) {}, cancelOnError: true);
  }

  void _write(List<int> b) => _s?.add(b);

  void login() {
    final d = imei.padLeft(16, '0');
    _write(build(0x01, [for (var i = 0; i < 16; i += 2) int.parse(d.substring(i, i + 2), radix: 16)], _serial++));
  }

  List<int> _gpsBlock(DateTime at, double lat, double lng, double kmh, int course) {
    final a = at.toUtc();
    var flags = (course & 0x03FF) | (1 << 10) | (1 << 12); // north, east, valid
    final b = ByteData(8)
      ..setUint32(0, (lat.abs() * 1800000).round())
      ..setUint32(4, (lng.abs() * 1800000).round());
    return [
      a.year - 2000, a.month, a.day, a.hour, a.minute, a.second, 0xC9,
      ...b.buffer.asUint8List(), kmh.round().clamp(0, 255), (flags >> 8) & 0xFF, flags & 0xFF,
    ];
  }

  /// 0x22 GPS + LBS + ACC (realtime).
  void gps(DateTime at, double lat, double lng, double kmh, {int course = 0}) {
    _write(build(0x22, [
      ..._gpsBlock(at, lat, lng, kmh, course),
      0x01, 0xd6, 0x01, 0x00, 0x01, 0x00, 0x00, 0x01, // MCC 470, MNC 1, LAC, cell
      ign ? 1 : 0, 0, 1,
    ], _serial++));
  }

  /// 0x13 status / heartbeat: GPS tracking, ACC, relay bit, voltage level 4.
  void status() {
    final b = 0x40 | (ign ? 0x02 : 0) | (relayCut ? 0x80 : 0);
    _write(build(0x13, [b, 4, 4, 0, 2], _serial++));
  }

  /// 0x16 alarm (SOS).
  void sos(DateTime at, double lat, double lng) {
    final term = 0x40 | (ign ? 0x02 : 0);
    _write(build(0x16, [
      ..._gpsBlock(at, lat, lng, 0, 0),
      9, 0x01, 0xd6, 0x01, 0x00, 0x01, 0x00, 0x00, 0x01,
      term, 4, 4, 0x01, 0x02,
    ], _serial++));
  }

  Future<void> close() async {
    try {
      await _s?.close();
    } catch (_) {}
    _s?.destroy();
  }
}

void registerVehicleGt06Flows() {
  realityFlow('12g_vehicle_gt06', 'Family & safety',
      'Vehicle tracking (Concox GT06N binary): pair by IMEI -> login ACK -> live -> SOS alarm -> engine cut refused while moving -> stopped -> RELAY,1# at the device -> confirmed -> restore',
      timeout: const Duration(minutes: 10), (f) async {
    await f.home();
    // English like every train flow's start: a Bangla step in the flow before
    // (12v's bn-200% check) came back at this boot (run 49411616999)
    await f.app.setLocale(const Locale('en'), syncServer: false);
    await f.pumpFor(const Duration(seconds: 1));
    final api = await f.h.backend();
    final run = DateTime.now().millisecondsSinceEpoch % 100000000;
    final imei = _luhnImei('868120${run.toString().padLeft(8, '0')}');
    final dev = _Gt06(imei);
    late int tid;
    var last = DateTime.now().toUtc();
    DateTime stamp() {
      final n = DateTime.now().toUtc();
      var t = DateTime.utc(n.year, n.month, n.day, n.hour, n.minute, n.second);
      if (!t.isAfter(last)) t = last.add(const Duration(seconds: 1));
      return last = t;
    }

    Future<Map<String, dynamic>> tracker() => api.getJson('/vehicle/trackers/$tid');

    Future<void> listTo(Finder target, {bool up = false}) async {
      for (var i = 0; i < 40 && target.evaluate().isEmpty; i++) {
        final sc = find.descendant(
            of: find.byType(VehicleTrackerScreen),
            matching: find.byWidgetPredicate(
                (w) => w is Scrollable && axisDirectionToAxis(w.axisDirection) == Axis.vertical));
        if (sc.evaluate().isEmpty) break;
        final pos = f.tester.state<ScrollableState>(sc.first).position;
        final to = (pos.pixels + (up ? -300.0 : 300.0)).clamp(pos.minScrollExtent, pos.maxScrollExtent).toDouble();
        if (to == pos.pixels) break;
        pos.jumpTo(to);
        await f.tester.pump(const Duration(milliseconds: 300));
      }
      if (target.evaluate().isNotEmpty) {
        await f.tester.ensureVisible(target.first);
        await f.tester.pump(const Duration(milliseconds: 300));
      }
    }

    Future<void> openCut(String kind) async {
      final b = find.byKey(ValueKey(kind == 'engine_cut' ? 'veh-cut' : 'veh-restore'));
      await listTo(b);
      await f.tap(b, settleSeconds: 1);
      final dlg = find.byType(AlertDialog);
      await f.waitFor(dlg, what: 'confirm dialog');
      await f.tap(find.descendant(
          of: dlg, matching: find.text(kind == 'engine_cut' ? f.t.vehCutCta : f.t.vehRestoreCta)));
      final pin = find.descendant(of: find.byType(AlertDialog), matching: find.byType(EditableText));
      await f.waitFor(pin, what: 'Security PIN');
      await f.tester.enterText(pin.first, _pin);
      await f.pumpFor(const Duration(milliseconds: 300));
      await f.tap(find.text(f.t.securityContinue), settleSeconds: 2);
    }

    await f.step('pair the GT06N by IMEI; login ACK; first location', () async {
      await f.openRoute('vehicle_tracking');
      final cta = find.text(f.t.vehPairCta);
      await f.waitFor(cta, what: 'pair button');
      await f.tap(cta.first, settleSeconds: 2);
      // tracker-wizard: the CTA opens the 7-step wizard; this flow pairs by ID
      // through "Another model, or not sure" (the same sheet as before).
      final other = find.byKey(const ValueKey('tw-other-model'));
      await f.waitFor(other, what: 'wizard: another model / not sure');
      await f.tap(other, settleSeconds: 2);
      final brand = find.byKey(const ValueKey('veh-brand-concox'));
      await f.waitFor(brand, what: 'Concox brand chip');
      await f.tester.ensureVisible(brand);
      await f.tap(brand);
      await f.tester.enterText(find.byKey(const ValueKey('veh-pair-imei')), imei);
      await f.tester.enterText(find.byKey(const ValueKey('veh-pair-name')), _name);
      await f.pumpFor(const Duration(milliseconds: 500));
      final mark = f.httpMark;
      await f.tap(find.byKey(const ValueKey('veh-pair-submit')), settleSeconds: 3);
      f.expectHttp('POST', '/vehicle/trackers', since: mark);
      final r = await f.net(() => api.getJson('/vehicle/trackers'));
      final mine = ((r['trackers'] as List?) ?? const [])
          .cast<Map>()
          .where((t) => '${t['imei_tail']}' == imei.substring(11))
          .toList();
      if (mine.isEmpty) throw TestFailure('tracker not created: $r');
      tid = (mine.first['id'] as num).toInt();

      await f.net(() => dev.connect());
      dev.login();
      await f.eventually('login ACK from the server', () async => dev.loginAckHex.isNotEmpty, seconds: 15);
      // 78 78 05 01 <serial 00 01> <crc> 0d 0a — the exact GT06 ACK
      final ack = dev.loginAckHex.first;
      if (!ack.startsWith('787805010001') || !ack.endsWith('0d0a')) {
        throw TestFailure('login ACK bytes: $ack');
      }
      final t0 = DateTime.now();
      dev.gps(stamp(), _base.$1, _base.$2, 0);
      dev.status();
      await f.waitFor(find.text(f.t.v100SetupFirstFix), seconds: 40, what: 'first location on the setup screen');
      f.note('GT06 login ACK $ack; first fix -> screen ${DateTime.now().difference(t0).inMilliseconds}ms');
      await f.shot('gt06_first_fix');
      await f.tap(find.text(f.t.vehDone).last, settleSeconds: 2);
    });

    var moving = false;
    Future<void> ride() async {
      var k = 0;
      try {
        while (moving) {
          dev.gps(stamp(), _base.$1 + 0.0003 * (k % 4), _base.$2 + 0.0002 * (k % 3), 28, course: 45);
          k++;
          await Future<void>.delayed(const Duration(seconds: 2));
        }
      } catch (_) {}
    }

    await f.step('live on the tracker screen; SOS alarm reaches A', () async {
      final card = find.text(_name);
      await f.waitFor(card, seconds: 20, what: 'tracker card');
      await f.tap(card.first, settleSeconds: 3);
      await f.waitFor(find.byType(VehMap), seconds: 20, what: 'map');
      dev.ign = true;
      dev.status();
      moving = true;
      await f.net(() async => unawaited(ride()));
      await f.waitFor(find.textContaining(f.t.vehMovingAt('§').split('§').first.trim()),
          seconds: 40, what: 'Moving on screen');
      await f.shot('gt06_live');
      final before = dev.acks.where((p) => p == 0x16).length;
      dev.sos(stamp(), _base.$1, _base.$2);
      await f.eventually('server ACKed the 0x16 alarm', () async => dev.acks.where((p) => p == 0x16).length > before,
          seconds: 15);
      await f.eventually('SOS alert in the feed', () async {
        final r = await api.getJson('/notif/feed');
        return '${r['items']}'.contains('$_name: SOS button');
      }, seconds: 30);
    });

    await f.step('engine cut while moving: refused, nothing reaches the GT06', () async {
      await f.eventually('server sees it moving', () async {
        final x = await tracker();
        return ((x['live'] as Map?) ?? const {})['moving'] == true;
      }, seconds: 20);
      await openCut('engine_cut');
      final refused = find.byKey(const ValueKey('veh-refused-moving'));
      await f.waitFor(refused, seconds: 10, what: 'refusal (moving)');
      final txt = f.tester.widget<Text>(refused).data ?? '';
      if (txt != f.t.vehErrMoving && txt != f.t.v100ErrFewFixes) throw TestFailure('refusal text: $txt');
      await f.tap(find.byKey(const ValueKey('veh-hold-no')), settleSeconds: 2);
      await f.pumpFor(const Duration(seconds: 4));
      if (dev.cmds.any((c) => c.startsWith('RELAY'))) throw TestFailure('relay command while MOVING: ${dev.cmds}');
    });

    await f.step('stopped: RELAY,1# at the device, 0x15 reply -> confirmed, relay CUT', () async {
      moving = false;
      await f.pumpFor(const Duration(seconds: 3));
      await f.net(() async {
        for (var i = 0; i < 3; i++) {
          await Future<void>.delayed(const Duration(milliseconds: 1100));
          dev.gps(stamp(), _base.$1, _base.$2, 0);
        }
      });
      await f.eventually('stopped on the server', () async {
        final x = await tracker();
        return ((x['live'] as Map?) ?? const {})['moving'] == false;
      }, seconds: 15);
      await openCut('engine_cut');
      final fin = find.byKey(const ValueKey('veh-cut-final'));
      await f.waitFor(fin, seconds: 10, what: 'final confirmation (no hold offer when stopped)');
      await f.tap(fin, settleSeconds: 2);
      await f.eventually('RELAY,1# at the device', () async => dev.cmds.contains('RELAY,1#'), seconds: 30);
      f.note('0x80 command bytes ${dev.cmdHex.first}');
      final acked = find.textContaining(f.t.vehCmdStAcked);
      await listTo(acked);
      await f.waitFor(acked, seconds: 45, what: '"confirmed by tracker"');
      await f.waitFor(find.text(f.t.vehRelayCut), seconds: 20, what: 'relay state CUT');
      await f.shot('gt06_cut_confirmed');
    });

    await f.step('restore: RELAY,0# at the device, relay NORMAL', () async {
      await openCut('engine_restore');
      await f.eventually('RELAY,0# at the device', () async => dev.cmds.contains('RELAY,0#'), seconds: 30);
      await f.waitFor(find.text(f.t.vehRelayNormal), seconds: 45, what: 'relay state NORMAL');
      f.note('GT06 commands seen: ${dev.cmds}; ACKed protocols: ${dev.acks.toSet()}');
      await f.net(() => dev.close());
      await f.net(() => api.deleteJson('/vehicle/trackers/$tid'));
    });
  });
}
