// cctvprivacy (row 9, 14 Dec): the phone camera's side of PRIVACY zones —
// motion and people inside them never make an alert (the server blacks them
// out of every stored photo: backend core/tests_cctvprivacy.py).
import 'dart:typed_data';

import 'package:flutter_test/flutter_test.dart';

import 'package:assisto/cctv/phone_zone_watch.dart';
import 'package:assisto/shop_motion.dart';

const _leftHalf = [
  [0.0, 0.0],
  [0.5, 0.0],
  [0.5, 1.0],
  [0.0, 1.0],
];

Map<String, dynamic> _cfg(List<Map<String, dynamic>> zones) => {
      'cameras': [
        {
          'zones': {'v': 2, 'zones': zones}
        }
      ]
    };

void main() {
  test('privacy polygons are read from the config; other zones are not privacy', () {
    final w = PhoneZoneWatch()
      ..applyConfig(_cfg([
        {'id': 'z1', 'type': 'privacy', 'points': _leftHalf},
        {'id': 'z2', 'type': 'restricted', 'points': _leftHalf, 'opts': {'dwell_s': 30}},
        {'id': 'z3', 'type': 'privacy', 'points': [[0, 0], [1, 1]]}, // < 3 points
      ]));
    expect(w.privacy.length, 1);
    // a privacy zone is never a detection zone
    expect(w.rules.zones.every((z) => z.type != 'privacy'), isTrue);
  });

  test('cell mask follows the photo turn (0 / 90 / 180 / 270)', () {
    final polys = [_leftHalf];
    // no turn: left half of a 4 x 2 grid
    expect(privacyCellMask(polys, 4, 2, 0), Uint8List.fromList([1, 1, 0, 0, 1, 1, 0, 0]));
    // 180: the photo's left half is the raw frame's right half
    expect(privacyCellMask(polys, 4, 2, 180), Uint8List.fromList([0, 0, 1, 1, 0, 0, 1, 1]));
    // 90 clockwise: photo x = h-1-y -> photo's left half = raw BOTTOM row
    expect(privacyCellMask(polys, 4, 2, 90), Uint8List.fromList([0, 0, 0, 0, 1, 1, 1, 1]));
    // 270: photo x = y -> photo's left half = raw TOP row
    expect(privacyCellMask(polys, 4, 2, 270), Uint8List.fromList([1, 1, 1, 1, 0, 0, 0, 0]));
  });

  test('movement only inside the privacy area never becomes motion', () {
    final w = PhoneZoneWatch()..applyConfig(_cfg([{'id': 'p', 'type': 'privacy', 'points': _leftHalf}]));
    const fw = 320, fh = 240;
    Uint8List frame(int? k, {int x0 = 20}) {
      final b = Uint8List(fw * fh)..fillRange(0, fw * fh, 100);
      if (k != null) {
        for (var y = 80; y < 160; y++) {
          for (var x = x0 + 20 * k; x < x0 + 80 + 20 * k; x++) {
            b[y * fw + x] = 255;
          }
        }
      }
      return b;
    }

    // the same pipeline as phone_camera_screen._analyze
    bool run(MotionDetector d, {required bool mask, int x0 = 20}) {
      var any = false;
      for (final k in [null, 0, 1, 2, 3]) {
        final f = frame(k, x0: x0);
        final g = d.downsample(f, fw, fh, fw), p = d.pixelPlane(f, fw, fh, fw);
        d.countCells = mask ? w.motionCells(d.gridW, d.gridH, 0) : null;
        final r = d.feedGrid(g, plane: p);
        any |= r.motion;
      }
      return any;
    }

    expect(run(MotionDetector(), mask: false), isTrue, reason: 'the scene is real motion without the mask');
    expect(run(MotionDetector(), mask: true), isFalse);
    expect(run(MotionDetector(), mask: false, x0: 160), isTrue, reason: 'right walk unmasked');
    // the same walk in the RIGHT half still alerts with the mask on
    expect(run(MotionDetector(), mask: true, x0: 160), isTrue);
  });

  test('no privacy zone -> every cell counts; a zone -> its cells do not', () {
    final w = PhoneZoneWatch()..applyConfig(_cfg([]));
    expect(w.motionCells(4, 3, 0), isNull);
    final w2 = PhoneZoneWatch()..applyConfig(_cfg([{'id': 'p', 'type': 'privacy', 'points': _leftHalf}]));
    expect(w2.motionCells(4, 1, 0), [false, false, true, true]);
    expect(identical(w2.motionCells(4, 1, 0), w2.motionCells(4, 1, 0)), isTrue); // cached
    // a new config drops the old privacy zone
    w2.applyConfig(_cfg([]));
    expect(w2.motionCells(4, 1, 0), isNull);
  });

  test('person boxes centred in the privacy area are dropped', () {
    final w = PhoneZoneWatch()..applyConfig(_cfg([{'id': 'p', 'type': 'privacy', 'points': _leftHalf}]));
    final kept = w.dropPrivate([
      [0.1, 0.2, 0.3, 0.8, 0.9], // left: private
      [0.6, 0.2, 0.8, 0.8, 0.9], // right: kept
    ]);
    expect(kept, [
      [0.6, 0.2, 0.8, 0.8, 0.9]
    ]);
    expect(w.dropPrivate(null), isNull);
  });
}
