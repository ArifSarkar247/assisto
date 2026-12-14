// theft-tag (14 Dec): "Find nearby" for a Bluetooth tag that is out of
// reach — a warmer/colder meter from the tag's own advertising signal
// (RSSI from short, spaced scans: Android silently blocks a 6th scan start
// within 30 s, so one 4 s scan + 2.5 s rest = at most 5 starts per 30 s).
// Pure logic here (unit-tested); the sheet lives in screens/itag/.

/// How near the tag seems, from weakest to strongest.
enum ItagNear { notFound, far, near, close, veryClose }

/// Thresholds for a typical cheap iTag (0 dBm TX) held by a person.
ItagNear itagNearFromRssi(double? rssi) {
  if (rssi == null) return ItagNear.notFound;
  if (rssi >= -60) return ItagNear.veryClose;
  if (rssi >= -72) return ItagNear.close;
  if (rssi >= -84) return ItagNear.near;
  return ItagNear.far;
}

enum ItagTrend { none, closer, farther, steady }

/// Smoothed RSSI (a single scan jumps ±6 dB) + trend between readings.
/// One missed scan keeps the last level (a tag can miss one window);
/// two misses in a row = "not found".
class ItagFinderState {
  double? _avg;
  double? _prev;
  int _misses = 0;
  int readings = 0;
  ItagTrend trend = ItagTrend.none;

  double? get rssi => _misses >= 2 ? null : _avg;
  ItagNear get near => itagNearFromRssi(rssi);

  /// Bars on the meter (0–4).
  int get bars => near.index;

  void add(int? reading) {
    readings++;
    if (reading == null) {
      _misses++;
      if (_misses >= 2) {
        _avg = null;
        _prev = null;
        trend = ItagTrend.none;
      }
      return;
    }
    _misses = 0;
    final r = reading.toDouble();
    _prev = _avg;
    // a big jump is believed at once (walked into the room); small ones are averaged
    _avg = (_avg == null || (r - _avg!).abs() >= 12) ? r : (_avg! * 0.4 + r * 0.6);
    final p = _prev;
    if (p == null) {
      trend = ItagTrend.none;
    } else if (_avg! - p >= 4) {
      trend = ItagTrend.closer;
    } else if (p - _avg! >= 4) {
      trend = ItagTrend.farther;
    } else {
      trend = ItagTrend.steady;
    }
  }
}
