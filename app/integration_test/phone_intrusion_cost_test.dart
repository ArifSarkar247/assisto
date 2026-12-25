// cctv-c — what the phone camera's restricted-zone rule COSTS, measured ON A
// 2 GB EMULATOR (.github/workflows/phonecam-cost.yml): the real native
// person model (GuardBoxChannel.kt, YOLOX-Nano, SHA-256 checked download)
// and the real stream-frame -> JPEG step the periodic check uses.
// Built as a PROFILE APK, started with `am start` (no VM service). Prints
//   PHONE_COST {"step":..,"n":..,"p50_ms":..,"p90_ms":..}
// per step and PHONE_COST_DONE {...} at the end; the workflow turns them
// into the cost table (x the model runs per second from the bench replay,
// tools/cctvacc/behave/phone_replay.dart).
//
// Steps (each 30 runs after 3 warm-up runs):
//   yuv_jpeg      one 640x480 YUV420 stream frame -> JPEG in an isolate
//                 (phone_camera_screen.dart _intrusionCheck, compute(_yuvJob))
//   detect_full   the person model on that JPEG (the periodic zone check)
//   detect_crop   the model on a small zone's crop of it (the second look)
//   rule          PhoneIntrusion.onCheck itself (geometry only)
import 'dart:convert';
import 'dart:math';
import 'dart:typed_data';

import 'package:flutter/foundation.dart' show compute;
import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';

import 'package:assisto/cashguard/guard_box_model.dart';
import 'package:assisto/cctv/phone_intrusion.dart';
import 'package:assisto/phonecam/phonecam_rec_logic.dart';

void _emit(String tag, Map<String, Object?> m) {
  // ignore: avoid_print
  print('$tag ${jsonEncode(m)}');
}

Uint8List? _yuvJob(Map<String, Object> f) => yuvToJpeg(f);

Map<String, Object> _frame(Random rnd) {
  const w = 640, h = 480;
  final y = Uint8List(w * h);
  for (var j = 0; j < h; j++) {
    for (var i = 0; i < w; i++) {
      y[j * w + i] = ((i * 255 ~/ w + j * 255 ~/ h) ~/ 2 + rnd.nextInt(24)).clamp(0, 255);
    }
  }
  final u = Uint8List((w ~/ 2) * (h ~/ 2))..fillRange(0, (w ~/ 2) * (h ~/ 2), 120);
  final v = Uint8List((w ~/ 2) * (h ~/ 2))..fillRange(0, (w ~/ 2) * (h ~/ 2), 136);
  return {'w': w, 'h': h, 'y': y, 'u': u, 'v': v, 'yRow': w, 'uvRow': w ~/ 2, 'uvPix': 1, 'rot': 90};
}

Map<String, Object?> _stats(String step, List<double> ms) {
  final s = [...ms]..sort();
  double q(double p) => s.isEmpty ? 0 : s[((s.length - 1) * p).round()];
  return {
    'step': step,
    'n': s.length,
    'p50_ms': double.parse(q(.5).toStringAsFixed(1)),
    'p90_ms': double.parse(q(.9).toStringAsFixed(1)),
    'max_ms': double.parse(q(1).toStringAsFixed(1)),
  };
}

Future<List<double>> _time(int n, Future<void> Function() f) async {
  for (var i = 0; i < 3; i++) {
    await f();
  }
  final out = <double>[];
  for (var i = 0; i < n; i++) {
    final sw = Stopwatch()..start();
    await f();
    out.add(sw.elapsedMicroseconds / 1000.0);
  }
  return out;
}

void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();

  testWidgets('phone restricted-zone check: cost per model run', (tester) async {
    final summary = <String, Object?>{};
    final rnd = Random(7);
    final frame = _frame(rnd);
    Uint8List? jpeg;
    final yj = await _time(30, () async => jpeg = await compute(_yuvJob, frame));
    summary['yuv_jpeg'] = _stats('yuv_jpeg', yj);
    _emit('PHONE_COST', summary['yuv_jpeg'] as Map<String, Object?>);
    summary['jpeg_bytes'] = jpeg?.length;

    final full = await guardPersonDetector();
    final crop = await guardCropDetector();
    summary['model'] = full != null && crop != null;
    if (full != null && crop != null && jpeg != null) {
      final pic = jpeg!;
      final df = await _time(30, () async => await full(pic));
      summary['detect_full'] = _stats('detect_full', df);
      _emit('PHONE_COST', summary['detect_full'] as Map<String, Object?>);
      final c = restrictedCrop(const [
        [0.40, 0.40], [0.60, 0.40], [0.60, 0.80], [0.40, 0.80]
      ])!;
      final dc = await _time(30, () async => await crop(pic, c));
      summary['detect_crop'] = _stats('detect_crop', dc);
      summary['native_crop_ms'] = lastCropMs;
      _emit('PHONE_COST', summary['detect_crop'] as Map<String, Object?>);
    }
    final p = PhoneIntrusion()
      ..configure({
        'zones': [
          {'id': 'door', 'type': 'restricted', 'points': [[0.4, 0.4], [0.6, 0.4], [0.6, 0.8], [0.4, 0.8]]},
          {'id': 'floor', 'type': 'restricted', 'points': [[0.0, 0.6], [1.0, 0.6], [1.0, 1.0], [0.0, 1.0]]},
        ]
      }, tuning: {'phone_intrusion': true});
    var t = 0.0;
    final boxes = [
      for (var i = 0; i < 6; i++) [0.1 * i, 0.2, 0.1 * i + 0.08, 0.7, 0.8]
    ];
    final rule = await _time(200, () async {
      t += 1;
      await p.onCheck(t, boxes);
    });
    summary['rule'] = _stats('rule', rule);
    _emit('PHONE_COST', summary['rule'] as Map<String, Object?>);
    _emit('PHONE_COST_DONE', summary);
    expect(summary['yuv_jpeg'], isNotNull);
  }, timeout: const Timeout(Duration(minutes: 15)));
}
