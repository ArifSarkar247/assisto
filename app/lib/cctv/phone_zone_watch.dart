// cctvdet: the PHONE CAMERA's side of the zone detections — the glue between
// phone_camera_screen.dart (frames, person checks, ingest) and the shared
// rules (detect_rules.dart = the Shop Box's detect_rules.py).
//
//   * applyConfig(shop/config)   the owner's zones (gate / post / dwell) and
//                                the camera schedule, drawn on the picture
//   * onGrid(grid)               every frame (the 32 x 24 motion grid, ~0 ms):
//                                tamper every 30 s, the gate zone pictures
//                                every 5 s ("gate left open")
//   * needsCheck(t)              run the person model now even without motion
//                                (a post zone is armed / someone is in a zone)
//   * onBoxes(boxes)             the person boxes of THIS check -> detections
//
// Pure Dart; unit-tested in app/test/cctv_detect_engine_test.dart.
import 'dart:typed_data';

import 'detect_rules.dart';
import 'phone_intrusion.dart';

/// The motion grid turned like the alert photo (clockwise, as
/// phonecam_rec_logic.yuvToJpeg turns the frame by the sensor orientation),
/// so the zones drawn on the photo land on the same cells.
(Float64List, int, int) rotateGrid(Float64List g, int w, int h, int deg) {
  final r = ((deg % 360) + 360) % 360;
  if (r == 0) return (g, w, h);
  if (r == 180) {
    final out = Float64List(w * h);
    for (var y = 0; y < h; y++) {
      for (var x = 0; x < w; x++) {
        out[y * w + x] = g[(h - 1 - y) * w + (w - 1 - x)];
      }
    }
    return (out, w, h);
  }
  final nw = h, nh = w;
  final out = Float64List(nw * nh);
  for (var y = 0; y < nh; y++) {
    for (var x = 0; x < nw; x++) {
      out[y * nw + x] = r == 90 ? g[(h - 1 - x) * w + y] : g[x * w + (w - 1 - y)];
    }
  }
  return (out, nw, nh);
}

class PhoneZoneWatch {
  final ZoneRules rules = ZoneRules();
  final TamperCheck tamper = TamperCheck();
  /// cctv-c: restricted-zone intrusion (foot point, periodic check, zoomed
  /// second look) — off unless the camera's tuning says phone_intrusion.
  final PhoneIntrusion intrusion = PhoneIntrusion();
  final DateTime Function() now;
  double? lastCheck;
  double? _lastPatch;
  final Map<String, double> _cool = {};
  double cooldownS = 180;
  void Function(Map<String, Map<String, Object?>> refs)? onRefsChanged;

  PhoneZoneWatch({DateTime Function()? now}) : now = now ?? DateTime.now;

  bool get active => rules.zones.isNotEmpty;

  /// cctvprivacy: the owner's PRIVACY zones (0..1 on the alert photo).
  /// Movement and people inside them never make an alert on this phone; the
  /// server blacks them out of every stored photo (core/logic/cctv_privacy.py).
  List<List<List<double>>> privacy = const [];
  final Map<String, Uint8List> _maskCache = {};
  final Map<String, List<bool>> _boolCache = {};

  /// shop/config body -> the zones of this phone's camera.
  void applyConfig(Map? body) {
    for (final c in (body?['cameras'] as List? ?? const [])) {
      if (c is! Map) continue;
      final zc = (c['zones'] as Map?) ?? (c['zone_config'] as Map?);
      privacy = privacyPolys(zc);
      _maskCache.clear();
      _boolCache.clear();
      rules.configureFromJson(zc);
      intrusion.configure(zc, tuning: (c['tuning'] as Map?) ?? const {});
      final cd = (c['tuning'] as Map?)?['cooldown_s'];
      if (cd is num) cooldownS = cd.toDouble();
      return;
    }
  }

  double _t(DateTime d) => d.millisecondsSinceEpoch / 1000.0;

  (int, int) _local(DateTime d) => (d.weekday - 1, d.hour * 60 + d.minute);

  /// Every frame: the motion grid (luma, row-major). Returns the tamper /
  /// "gate left open" detections of this frame (usually none).
  List<Map<String, Object?>> onGrid(Float64List raw, int rw, int rh, {int rot = 0}) {
    final (grid, w, h) = rotateGrid(raw, rw, rh, rot);
    final d = now();
    final t = _t(d);
    final out = <Map<String, Object?>>[];
    final ints = <int>[];
    if (tamper.due(t) || (rules.gateZones().isNotEmpty &&
        (_lastPatch == null || t - _lastPatch! >= 5))) {
      for (final v in grid) {
        ints.add(v.round().clamp(0, 255).toInt());
      }
    }
    if (tamper.due(t) && ints.isNotEmpty) {
      final (g8, mean, std) = stillStats(ints, w, h);
      final kind = tamper.check(g8, mean, std, mean < 40, t);
      if (kind != null) out.add({'type': kDetCameraHealth, 'kind': kind});
    }
    final gates = rules.gateZones();
    if (gates.isNotEmpty && ints.isNotEmpty && (_lastPatch == null || t - _lastPatch! >= 5)) {
      _lastPatch = t;
      var sum = 0;
      for (final v in ints) {
        sum += v;
      }
      final night = sum / ints.length < 40;
      final patches = <String, List<double>>{};
      var changed = false;
      for (final z in gates) {
        final p = zonePatch(ints, w, h, z.points);
        patches[z.id] = p;
        if (rules.wantsRef(z.id)) {
          rules.setRef(z.id, p, night, t);
          changed = true;
        }
      }
      if (changed) onRefsChanged?.call(rules.refs());
      final (wd, mn) = _local(d);
      out.addAll(rules.step(t, wd, mn, null, night: night, patches: patches)
          .where((x) => x['type'] == kDetGateOpen));
    }
    return out.where(_allow).toList();
  }

  /// cctvprivacy: 1 = the raw-orientation cell (w x h, the sensor's frame
  /// before the photo's turn by [rot]) lies in a privacy zone. Cached.
  Uint8List privacyCells(int w, int h, int rot) {
    final key = '$w/$h/$rot';
    final hit = _maskCache[key];
    if (hit != null) return hit;
    final out = privacyCellMask(privacy, w, h, rot);
    _maskCache[key] = out;
    return out;
  }

  /// cctvprivacy: the motion grid cells that COUNT (false = in a privacy
  /// zone), for MotionDetector.countCells; null = no privacy zone.
  List<bool>? motionCells(int w, int h, int rot) {
    if (privacy.isEmpty) return null;
    final key = 'b$w/$h/$rot';
    final hit = _boolCache[key];
    if (hit != null) return hit;
    final m = privacyCells(w, h, rot);
    return _boolCache[key] = [for (final v in m) v == 0];
  }

  /// cctvprivacy: person boxes [x1, y1, x2, y2, ...] (0..1 on the photo)
  /// whose centre is in a privacy zone are dropped — never an alert.
  List<List<double>>? dropPrivate(List<List<double>>? boxes) {
    if (boxes == null || privacy.isEmpty) return boxes;
    return [
      for (final b in boxes)
        if (b.length < 4 ||
            !privacy.any((p) => detPointInPolygon((b[0] + b[2]) / 2, (b[1] + b[3]) / 2, p)))
          b
    ];
  }

  bool needsCheck() {
    if (!active) return false;
    final d = now();
    final (wd, mn) = _local(d);
    return rules.needsPersonCheck(_t(d), wd, mn, lastCheck);
  }

  /// The person boxes of one check (null = no model) -> detections.
  List<Map<String, Object?>> onBoxes(List<List<double>>? boxes, {bool night = false}) {
    if (!active) return const [];
    final d = now();
    final t = _t(d);
    lastCheck = t;
    final (wd, mn) = _local(d);
    return rules.step(t, wd, mn, boxes, night: night).where(_allow).toList();
  }

  bool _allow(Map<String, Object?> det) {
    final t = _t(now());
    final key = '${det['type']}/${det['zone'] ?? ''}';
    if (t - (_cool[key] ?? -1e9) < cooldownS) return false;
    _cool[key] = t;
    return true;
  }

  Map<String, dynamic> signals(Map<String, Object?> det, {required bool model}) =>
      detectionSignals(det, detector: model ? 'yolox_nano_phone' : 'android_frame_diff',
          source: 'phone_camera');
}

/// cctvprivacy: the privacy polygons of a v2 zone config (>= 3 points each).
List<List<List<double>>> privacyPolys(Map? zoneConfig) {
  final out = <List<List<double>>>[];
  for (final z in (zoneConfig?['zones'] as List? ?? const [])) {
    if (z is! Map || z['type'] != 'privacy') continue;
    final pts = [
      for (final p in (z['points'] as List? ?? const []))
        if (p is List && p.length >= 2 && p[0] is num && p[1] is num)
          [(p[0] as num).toDouble().clamp(0.0, 1.0), (p[1] as num).toDouble().clamp(0.0, 1.0)]
    ];
    if (pts.length >= 3) out.add(pts);
  }
  return out;
}

/// cctvprivacy: which cells of a raw (sensor-orientation) w x h grid fall in
/// a privacy polygon drawn on the photo, which is the raw frame turned
/// clockwise by [rot] (the same turn as [rotateGrid]).
Uint8List privacyCellMask(List<List<List<double>>> polys, int w, int h, int rot) {
  final out = Uint8List(w * h);
  if (polys.isEmpty) return out;
  final r = ((rot % 360) + 360) % 360;
  for (var y = 0; y < h; y++) {
    for (var x = 0; x < w; x++) {
      // the cell's centre on the turned photo, 0..1
      final (double px, double py) = switch (r) {
        90 => ((h - 1 - y + 0.5) / h, (x + 0.5) / w),
        180 => ((w - 1 - x + 0.5) / w, (h - 1 - y + 0.5) / h),
        270 => ((y + 0.5) / h, (w - 1 - x + 0.5) / w),
        _ => ((x + 0.5) / w, (y + 0.5) / h),
      };
      for (final p in polys) {
        if (detPointInPolygon(px, py, p)) {
          out[y * w + x] = 1;
          break;
        }
      }
    }
  }
  return out;
}
