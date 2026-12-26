// cctv-c: the PHONE camera's restricted-zone rule (lib/cctv/phone_intrusion.dart)
// = the Shop Box's (edge/shopbox/shopbox/analyzer.py, measured by cctv-b):
// same constants (cctv_thresholds.json["restricted"]), the same answers on the
// shared cases (edge/shopbox/tests/fixtures/intrusion_cases.json, also run by
// edge/shopbox/tests/test_cctvc_phone_parity.py), and the behaviours of
// edge/shopbox/tests/test_cctvb_zones.py.
import 'dart:convert';
import 'dart:io';

import 'package:assisto/cctv/phone_intrusion.dart';
import 'package:flutter_test/flutter_test.dart';

Map<String, dynamic> _json(String rel) {
  for (final base in ['..', '../..', '.']) {
    final f = File('$base/$rel');
    if (f.existsSync()) return jsonDecode(f.readAsStringSync()) as Map<String, dynamic>;
  }
  throw StateError('missing $rel');
}

List<List<double>> _poly(Object? v) => [
      for (final p in v as List) [for (final x in p as List) (x as num).toDouble()]
    ];

const floor = [
  [0.0, 0.6], [1.0, 0.6], [1.0, 1.0], [0.0, 1.0]
];
const wall = [
  [0.0, 0.0], [1.0, 0.0], [1.0, 0.62], [0.0, 0.62]
];
const door = [
  [0.40, 0.40], [0.60, 0.40], [0.60, 0.80], [0.40, 0.80]
];

PhoneIntrusion _on(List<List<double>> zone, {String point = 'foot', bool zoom = true}) =>
    PhoneIntrusion(zonePoint: point, zoom: zoom)
      ..configure({
        'zones': [
          {'id': 'z', 'type': 'restricted', 'points': zone}
        ]
      }, tuning: {'phone_intrusion': true});

/// Runs [n] model checks 1 s apart with the same boxes; the alert times.
Future<List<int>> _checks(PhoneIntrusion p, List<List<double>> boxes, int n,
    {ZoomRun? zoom}) async {
  final out = <int>[];
  for (var i = 0; i < n; i++) {
    if ((await p.onCheck(100.0 + i, boxes, zoomRun: zoom)).isNotEmpty) out.add(i);
  }
  return out;
}

void main() {
  final spec = _json('edge/shopbox/shopbox/cctv_thresholds.json');
  final cases = _json('edge/shopbox/tests/fixtures/intrusion_cases.json');

  test('constants equal the shared thresholds file', () {
    final r = spec['restricted'] as Map<String, dynamic>;
    expect(kRestrictedZonePoint, r['zone_point']);
    expect(kRestrictedCheckS, r['check_s']);
    expect(kPhoneRestrictedCheckS, r['phone_check_s']);
    expect(kRestrictedZoom, r['zoom']);
    expect(kRestrictedZoomMaxArea, r['zoom_max_area']);
    expect(kRestrictedZoomPad, r['zoom_pad']);
    expect(kPhoneRestrictedConfirm, r['phone_confirm']);
    // cctv-d: the never-moves check = stillspot.py
    expect(kRestrictedStill, r['still_mode']);
    expect(kStillMoveFrac, r['still_move_frac']);
    expect(kStillMatchFrac, r['still_match_frac']);
    expect(kStillGapS, r['still_gap_s']);
    expect(kPhoneRestrictedStill, r['phone_still_mode']);
    expect(PhoneIntrusion().still, 'off'); // measured: no gain on the phone
  });

  test('cctv-d: a still box on the zoomed look never alerts; a walking one does', () async {
    Future<List<String>> go(bool walk, {String still = 'zoom'}) async {
      final p = PhoneIntrusion(still: still)
        ..enabled = true
        ..zones = [RestrictedZone('z', door)];
      final out = <String>[];
      for (var i = 0; i < 8; i++) {
        final dx = walk ? 0.03 * (i % 2) : 0.0;
        out.addAll(await p.onCheck(i * 1.0, const [],
            zoomRun: (crop) async => [
                  [0.45 + dx, 0.5, 0.50 + dx, 0.7, 0.9]
                ]));
      }
      return out;
    }

    expect(await go(false), isEmpty);
    expect(await go(true), isNotEmpty);
    expect(await go(false, still: 'off'), isNotEmpty); // the old rule alerted
  });

  test('cctv-d: StillFilter = the Shop Box tracks (jitter, moved, forgotten)', () {
    final f = StillFilter();
    expect(f.update([[0.40, 0.40, 0.45, 0.55]], 0.0), [false]);
    expect(f.update([[0.401, 0.401, 0.451, 0.551]], 0.3), [false]);
    expect(f.update([[0.43, 0.40, 0.48, 0.55]], 0.6), [true]);
    expect(f.update([[0.43, 0.40, 0.48, 0.55]], 5.0), [true]);
    expect(f.update(const [], 11.0), isEmpty);
    expect(f.update([[0.40, 0.40, 0.45, 0.55]], 11.3), [false]);
  });

  test('inside answers equal the Shop Box on the shared cases', () {
    final zones = cases['zones'] as Map<String, dynamic>;
    for (final c in (cases['inside'] as List).cast<Map>()) {
      final poly = _poly(zones[c['zone']]);
      final box = [for (final x in c['box'] as List) (x as num).toDouble()];
      for (final mode in ['foot', 'centroid', 'grid']) {
        expect(boxInRestricted(box, poly, mode: mode), c[mode], reason: '$c $mode');
      }
    }
  });

  test('zoom crops equal the Shop Box on the shared cases', () {
    final zones = cases['zones'] as Map<String, dynamic>;
    for (final c in (cases['crops'] as List).cast<Map>()) {
      final got = restrictedCrop(_poly(zones[c['zone']]));
      final want = c['crop'] as List?;
      expect(got == null, want == null, reason: '$c');
      if (got != null) {
        for (var i = 0; i < 4; i++) {
          expect(got[i], closeTo((want![i] as num).toDouble(), 1e-6));
        }
      }
    }
  });

  test('off unless the camera tuning switches it on', () {
    final p = PhoneIntrusion()
      ..configure({
        'zones': [
          {'id': 'z', 'type': 'restricted', 'points': floor}
        ]
      }, tuning: const {});
    expect(p.active, isFalse);
    expect(p.due(1), isFalse);
    p.configure({
      'zones': [
        {'id': 'z', 'type': 'restricted', 'points': floor}
      ]
    }, tuning: {'phone_intrusion': true});
    expect(p.active, isTrue);
  });

  test('feet in a floor zone alert, but the box centre would not', () async {
    const person = [
      [0.40, 0.20, 0.50, 0.70, 0.9] // centre y 0.45 (above), feet y 0.70 (in)
    ];
    expect(await _checks(_on(floor), person, 4), isNotEmpty);
    expect(await _checks(_on(floor, point: 'centroid'), person, 4), isEmpty);
  });

  test('upper body over a zone with the feet outside is no intrusion', () async {
    const person = [
      [0.60, 0.30, 0.80, 0.90, 0.9] // centre y 0.60 (in), feet y 0.90 (out)
    ];
    expect(await _checks(_on(wall), person, 4), isEmpty);
    expect(await _checks(_on(wall, point: 'centroid'), person, 4), isNotEmpty);
  });

  test('the periodic check is due every checkS seconds without motion', () async {
    final p = _on(floor);
    expect(p.due(10.0), isTrue);
    await p.onCheck(10.0, const []);
    expect(p.due(10.5), isFalse);
    expect(p.due(10.0 + kPhoneRestrictedCheckS), isTrue);
  });

  test('frames without a model run keep the confirm count', () async {
    final p = _on(floor);
    const person = [
      [0.40, 0.30, 0.55, 0.75, 0.9]
    ];
    expect(await p.onCheck(1, person), isEmpty); // 1 of 2
    expect(await p.onCheck(1.5, null), isEmpty); // no model run: count kept
    expect(p.hits['z'], 1);
    expect(await p.onCheck(2, person), ['z']); // 2 of 2 -> alert
    expect(await p.onCheck(3, const []), isEmpty); // the model saw nobody: reset
    expect(p.hits['z'], 0);
  });

  test('a small zone gets a zoomed second look that finds a far person', () async {
    var zooms = 0;
    Future<List<List<double>>?> zoom(List<double> crop) async {
      zooms++;
      // the person found on the crop (0..1 of the crop) -> whole picture
      return cropToFrame([
        [0.35, 0.3, 0.65, 0.8, 0.9]
      ], crop);
    }

    expect(await _checks(_on(door), const [], 4, zoom: zoom), isNotEmpty);
    expect(zooms, greaterThan(0));
    expect(await _checks(_on(door, zoom: false), const [], 4, zoom: zoom), isEmpty);
    // a big zone never costs a second model run
    zooms = 0;
    await _checks(_on(floor), const [], 3, zoom: zoom);
    expect(zooms, 0);
  });

  test('the alert says a person broke into the zone (no identity)', () {
    final s = _on(floor).signals('z');
    expect(s, {'detector': 'yolox_nano_phone', 'zone_breach': true, 'zone': 'z', 'source': 'phone_camera'});
  });
}
