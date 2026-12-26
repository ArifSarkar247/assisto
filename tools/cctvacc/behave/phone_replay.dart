// cctv-c: the PHONE-as-camera replay of the behaviour bench (CI only).
// tools/cctvacc/behave/evaluate.py writes the cached MEVA frames (3 a second:
// the phone's motion decision `pm` = motion_gate.PhoneMotion, the person
// boxes above the phone's day / night score, the zone crop's boxes) and the
// settings; this script runs them through the phone's OWN intrusion code
// (app/lib/cctv/phone_intrusion.dart) inside a mirror of the phone camera
// screen's scheduling (phone_camera_screen.dart _analyze / _onMotion):
//
//   * motion -> a photo check at most every 5 s and not within the 60 s
//     person cool-down; a DAY person must be on the next photo too
//     (kPhoneDayConfirm) for the plain "person" alert;
//   * cctv-c: while a restricted zone is armed, the zone rule gets the boxes
//     of every model run, plus a model run on the current stream frame every
//     checkS seconds when no photo check ran; a small zone with nobody in it
//     gets its zoomed second look (one more model run).
//
//   dart tools/cctvacc/behave/phone_replay.dart in.json out.json
import 'dart:convert';
import 'dart:io';

import '../../../app/lib/cctv/phone_intrusion.dart';

const photoCheckS = 5.0; // phone_camera_screen.dart _lastCheck spacing
const personCoolS = 60.0; // _personCooldown
const zoneCoolS = 60.0; // the engine's person-type cool-down (bench)
const dayConfirm = 2; // kPhoneDayConfirm

List<List<double>> _boxes(Object? v) => [
      for (final b in (v as List? ?? const []))
        [for (final x in b as List) (x as num).toDouble()]
    ];

Future<Map<String, Object?>> replay(Map clip, Map st) async {
  final frames = (clip['frames'] as List).cast<Map>();
  final zone = [
    for (final p in clip['zone'] as List) [for (final x in p as List) (x as num).toDouble()]
  ];
  final intrusion = st['intrusion'] == true;
  final intr = PhoneIntrusion(
    zonePoint: '${st['zone_point'] ?? kRestrictedZonePoint}',
    checkS: ((st['check_s'] ?? kPhoneRestrictedCheckS) as num).toDouble(),
    zoom: st['zoom'] != false,
    confirm: ((st['confirm'] ?? kPhoneRestrictedConfirm) as num).toInt(),
    still: '${st['still'] ?? kPhoneRestrictedStill}',
  )
    ..enabled = intrusion
    ..zones = [RestrictedZone('z', zone)];
  final alerts = <List<Object>>[];
  double? lastAlert, lastPhoto, busyUntil;
  final zoneLast = <String, double>{};
  var photos = 0;

  Future<void> zoneRun(int i, double t) async {
    final fr = frames[i];
    final ids = await intr.onCheck(t, _boxes(fr['p']), zoomRun: (crop) async => _boxes(fr['pz']));
    for (final id in ids) {
      if (t - (zoneLast[id] ?? -1e9) >= zoneCoolS) {
        zoneLast[id] = t;
        alerts.add([t, kDetZoneIntrusion]);
      }
    }
  }

  for (var i = 0; i < frames.length; i++) {
    final fr = frames[i];
    final t = (fr['t'] as num).toDouble();
    if (busyUntil != null && t < busyUntil) continue;
    final moved = fr['pm'] == 1;
    var checked = false;
    if (moved &&
        (lastAlert == null || t - lastAlert >= personCoolS) &&
        (lastPhoto == null || t - lastPhoto >= photoCheckS)) {
      lastPhoto = t;
      photos++;
      checked = true;
      var boxes = _boxes(fr['p']);
      busyUntil = t + 0.3;
      if (boxes.isNotEmpty && fr['n'] != true && dayConfirm > 1) {
        final b2 = i + 1 < frames.length ? _boxes(frames[i + 1]['p']) : <List<double>>[];
        photos++;
        busyUntil = t + 0.6;
        if (b2.isEmpty) boxes = [];
      }
      final before = alerts.length;
      if (intrusion) await zoneRun(i, t);
      // a zone alert already covers this check (one photo, one clip)
      if (alerts.length == before && boxes.isNotEmpty) {
        alerts.add([t, 'person_detected']);
        lastAlert = t;
      }
    }
    if (!checked && intr.due(t)) await zoneRun(i, t);
  }
  final t0 = frames.isEmpty ? 0.0 : (frames.first['t'] as num).toDouble();
  final t1 = frames.isEmpty ? 0.0 : (frames.last['t'] as num).toDouble();
  return {
    'alerts': alerts,
    'photo_runs': photos,
    'zone_checks': intr.checks,
    'zoom_runs': intr.zoomRuns,
    'sec': t1 - t0,
  };
}

Future<void> main(List<String> args) async {
  final inp = jsonDecode(File(args[0]).readAsStringSync()) as Map;
  final out = <String, Object?>{};
  final settings = (inp['settings'] as Map).cast<String, Map>();
  for (final e in settings.entries) {
    final per = <String, Object?>{};
    for (final c in (inp['clips'] as List).cast<Map>()) {
      per['${c['id']}'] = await replay(c, e.value);
    }
    out[e.key] = per;
  }
  File(args[1]).writeAsStringSync(jsonEncode(out));
  stdout.writeln('phone replay: ${settings.length} settings x ${(inp['clips'] as List).length} clips');
}
