// cctv-c: RESTRICTED-ZONE intrusion on the PHONE used as a camera — the port
// of the Shop Box rules measured by cctv-b (edge/shopbox/shopbox/analyzer.py,
// tools/cctvacc/behave, owner_actions/CCTV_BENCH_24DEC_BN.md):
//
//   * foot point   a zone is drawn on the FLOOR, so a person is "in" it when
//                  the bottom-centre of the person box (where they stand) is
//                  inside — not the box centre (a far person's body drawn
//                  over the zone, or someone standing inside but tall);
//   * periodic     while a restricted zone is armed the person model also
//     check        runs every [kPhoneRestrictedCheckS] s WITHOUT motion (a
//                  far person is too small for the phone's motion grid);
//   * no reset     a frame where the model did not run leaves the zone's
//                  confirm count as it was (no observation is not "nobody
//                  there"); only a model run that sees nobody resets it;
//   * second look  a SMALL zone (<= [kRestrictedZoomMaxArea] of the picture)
//                  with no person in it gets one more model run on its own
//                  crop (zoomed to the model input) — a far person is too
//                  small on the full picture.
//
// Pure Dart (no Flutter, no plugins): phone_camera_screen.dart feeds it the
// person boxes of each model run; tools/cctvacc/behave/phone_replay.dart
// replays the bench's cached MEVA frames through this same class (CI).
// The constants equal cctv_thresholds.json["restricted"] (parity test
// app/test/phone_intrusion_test.dart, shared cases
// edge/shopbox/tests/fixtures/intrusion_cases.json).
//
// OFF SWITCH: the phone sends these alerts only when the camera's tuning has
// "phone_intrusion": true (server config), see [PhoneIntrusion.enabled].
import 'detect_rules.dart';

const kRestrictedZonePoint = 'foot';
const kRestrictedCheckS = 1.0; // Shop Box
const kPhoneRestrictedCheckS = 1.0; // the phone (bench: tools/cctvacc/behave)
const kRestrictedZoom = true;
const kRestrictedZoomMaxArea = 0.35;
const kRestrictedZoomPad = 0.15;
const kPhoneRestrictedConfirm = 2; // model runs in a row with a person in the zone
const kDetZoneIntrusion = 'zone_intrusion';

/// One restricted zone of the camera (0..1 on the alert photo).
class RestrictedZone {
  final String id;
  final List<List<double>> points;
  RestrictedZone(this.id, this.points);
}

/// The point(s) of a box that must be inside a zone. [mode]: 'foot'
/// (bottom-centre), 'centroid' (box centre, the old rule), 'grid' (2 of the
/// 9 grid points, the phone's other zone rules).
bool boxInRestricted(List<double> b, List<List<double>> poly, {String mode = kRestrictedZonePoint}) {
  if (b.length < 4 || poly.length < 3) return false;
  switch (mode) {
    case 'grid':
      return detBoxInZone(b, poly);
    case 'centroid':
      return detPointInPolygon((b[0] + b[2]) / 2.0, (b[1] + b[3]) / 2.0, poly);
    default:
      return detPointInPolygon((b[0] + b[2]) / 2.0, b[3], poly);
  }
}

/// The zoomed second look's crop [x1, y1, x2, y2] (0..1): the zone's bounding
/// box plus [pad] of its size on each side (shopbox zoomtile.zone_crop), or
/// null for a zone bigger than [maxArea] of the picture.
List<double>? restrictedCrop(List<List<double>> poly,
    {double pad = kRestrictedZoomPad, double maxArea = kRestrictedZoomMaxArea}) {
  if (poly.length < 3) return null;
  final b = polyBbox(poly);
  if ((b[2] - b[0]) * (b[3] - b[1]) > maxArea) return null;
  final px = (b[2] - b[0]) * pad, py = (b[3] - b[1]) * pad;
  double c(double v) => v < 0 ? 0.0 : (v > 1 ? 1.0 : v);
  return [c(b[0] - px), c(b[1] - py), c(b[2] + px), c(b[3] + py)];
}

/// Boxes found on a crop (0..1 of the crop) -> 0..1 of the whole picture.
List<List<double>> cropToFrame(List<List<double>> boxes, List<double> crop) {
  final sx = crop[2] - crop[0], sy = crop[3] - crop[1];
  return [
    for (final b in boxes)
      if (b.length >= 4)
        [crop[0] + b[0] * sx, crop[1] + b[1] * sy, crop[0] + b[2] * sx, crop[1] + b[3] * sy,
          if (b.length > 4) b[4]]
  ];
}

/// One model run on a crop of the same picture; boxes in WHOLE-picture
/// coordinates (null = could not run).
typedef ZoomRun = Future<List<List<double>>?> Function(List<double> crop);

class PhoneIntrusion {
  List<RestrictedZone> zones = [];
  bool enabled = false;
  String zonePoint;
  double checkS;
  bool zoom;
  int confirm;
  final Map<String, int> hits = {};
  double? lastCheck;
  // cost counters (the bench and the screen's stats)
  int checks = 0, zoomRuns = 0;

  PhoneIntrusion({
    this.zonePoint = kRestrictedZonePoint,
    this.checkS = kPhoneRestrictedCheckS,
    this.zoom = kRestrictedZoom,
    this.confirm = kPhoneRestrictedConfirm,
  });

  bool get active => enabled && zones.isNotEmpty;

  /// The restricted zones of a v2 zone config (every restricted zone — its
  /// dwell / crowd options are ZoneRules' business) + the off switch from
  /// the camera's tuning.
  void configure(Map? zoneConfig, {Map? tuning}) {
    final out = <RestrictedZone>[];
    for (final z in (zoneConfig?['zones'] as List? ?? const [])) {
      if (z is! Map || z['type'] != 'restricted') continue;
      final id = '${z['id'] ?? ''}';
      final pts = [
        for (final p in (z['points'] as List? ?? const []))
          if (p is List && p.length >= 2 && p[0] is num && p[1] is num)
            [(p[0] as num).toDouble().clamp(0.0, 1.0), (p[1] as num).toDouble().clamp(0.0, 1.0)]
      ];
      if (id.isNotEmpty && pts.length >= 3) out.add(RestrictedZone(id, pts));
    }
    zones = out;
    hits.removeWhere((k, _) => !zones.any((z) => z.id == k));
    if (tuning != null) enabled = tuning['phone_intrusion'] == true;
  }

  /// Run the person model now even without motion (a zone is armed and the
  /// last model run is [checkS] old).
  bool due(double t) => active && checkS > 0 && (lastCheck == null || t - lastCheck! >= checkS);

  /// The person boxes of ONE model run on the picture taken at [t]
  /// (null = the model could not run: nothing changes). [zoomRun] gives the
  /// small zones their second look. Returns the zone ids that alert now.
  Future<List<String>> onCheck(double t, List<List<double>>? boxes, {ZoomRun? zoomRun}) async {
    if (!active || boxes == null) return const [];
    lastCheck = t;
    checks++;
    final out = <String>[];
    for (final z in zones) {
      var inside = boxes.any((b) => boxInRestricted(b, z.points, mode: zonePoint));
      if (!inside && zoom && zoomRun != null) {
        final crop = restrictedCrop(z.points);
        if (crop != null) {
          zoomRuns++;
          List<List<double>>? zb;
          try {
            zb = await zoomRun(crop);
          } catch (_) {
            zb = null;
          }
          inside = (zb ?? const []).any((b) => boxInRestricted(b, z.points, mode: zonePoint));
        }
      }
      final h = inside ? (hits[z.id] ?? 0) + 1 : 0;
      hits[z.id] = h;
      if (inside && h >= confirm && out.isEmpty) out.add(z.id);
    }
    return out;
  }

  /// The alert's signals (shop_guard: a zone breach by a person).
  Map<String, dynamic> signals(String zoneId) => {
        'detector': 'yolox_nano_phone',
        'zone_breach': true,
        'zone': zoneId.length > 32 ? zoneId.substring(0, 32) : zoneId,
        'source': 'phone_camera',
      };
}
